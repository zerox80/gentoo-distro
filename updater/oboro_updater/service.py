"""The updater's work: looking for updates and installing them.

``check`` refreshes the package information and lists what is pending.
``apply`` installs it in phases: restore point, download, install, finish.
The phase is written to disk before it starts. If the machine is switched off
in the middle, ``apply(resume=True)`` at the next start redoes that phase and
goes on from there. Every phase is safe to repeat: packages that are already
up to date are skipped, and a package cut off half-way is installed again.
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import time
from pathlib import Path

from . import emerge, flatpak, snapshots, state

LOCK_FILE = Path("/run/oboro-updater/lock")
# Secure Boot: set up by the installer on UEFI (usr/libexec/distro/secureboot).
SECUREBOOT_TOOL = "/usr/libexec/distro/secureboot"
SECUREBOOT_CONFIG = Path("/etc/oboro/secureboot/config")
DOWNLOAD_ATTEMPTS = 6
DOWNLOAD_RETRY_SECONDS = 30


RESTORE_POINT_NOTE = ("This is a restore point. Updates are installed from the normal system, "
                      "so restart first.")
# What a failed download looks like when the cause is the network and not Portage.
_OFFLINE = re.compile(r"unreachable|resolve host|name resolution|timed out|connection (?:refused|reset)"
                      r"|fetch failed|couldn't download|error fetching", re.IGNORECASE)


class UpdateError(Exception):
    """An update step failed in a way the user should be told about."""


# Portage ends a conflict report with a pointer to the handbook; the lines
# before it say what the conflict is.
_BOILERPLATE = re.compile(r"^(For more information about|section of the Gentoo Linux|https://wiki\.gentoo\.org)")


def tail(output: str, lines: int = 6) -> str:
    """The last few lines of a command's output, for an error message."""
    kept = [l for l in output.strip().splitlines() if l.strip() and not _BOILERPLATE.match(l)]
    return "\n".join(kept[-lines:])


def run_logged(argv: list[str], on_line=None) -> tuple[int, str]:
    """Run a command, append its output to the log, return (code, output)."""
    state.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    output: list[str] = []
    with open(state.LOG_FILE, "a") as log:
        log.write(f"\n[{state.now()}] $ {' '.join(argv)}\n")
        log.flush()
        try:
            process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, text=True, errors="replace")
        except OSError as exc:
            log.write(f"{exc}\n")
            return 127, str(exc)
        for line in process.stdout:
            log.write(line)
            output.append(line)
            if on_line:
                on_line(line.rstrip("\n"))
        code = process.wait()
        log.write(f"[exit {code}]\n")
    return code, "".join(output)


def newest_kernel(modules_dir: Path = Path("/lib/modules")) -> str | None:
    def key(name: str):
        return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]
    try:
        names = sorted((p.name for p in modules_dir.iterdir() if p.is_dir()), key=key)
    except OSError:
        return None
    return names[-1] if names else None


def running_kernel() -> str:
    return os.uname().release


class Updater:
    def __init__(self, run=run_logged, sleep=time.sleep):
        self.run = run
        self.sleep = sleep
        self.snapshots = snapshots.Snapshots(lambda argv: run(argv))
        self.status = state.load_status()
        self.server_unreachable = False
        self.flatpak_updated = False        # set by the last phase of an installation

    def _running_snapshot(self) -> str | None:
        return snapshots.running_snapshot(self.snapshots.root())

    def _restart_needed(self) -> bool:
        """A newer kernel is installed than the one running. Worked out afresh
        each time: after the restart it has to turn false by itself."""
        newest = newest_kernel()
        return bool(newest and newest != running_kernel())

    def _kept_this_boot(self) -> str | None:
        """The restore point that was made the system since this start."""
        boot_id = state.boot_id()
        saved = state.read_json(state.KEPT_FILE)
        if boot_id and saved.get("boot_id") == boot_id:
            return saved.get("snapshot") or "unknown"
        return None

    # --- status ---------------------------------------------------------------

    def publish(self, **changes) -> None:
        self.status.update(changes)
        state.write_json(state.STATUS_FILE, self.status)

    def _progress(self, phase_message: str):
        def on_line(line: str) -> None:
            found = emerge.parse_progress(line)
            if found:
                step, current, total, item = found
                self.publish(message=phase_message,
                             progress={"current": current, "total": total, "item": item, "step": step})
        return on_line

    def _lock(self):
        LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
        handle = open(LOCK_FILE, "w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise UpdateError("the updater is already running") from None
        return handle

    # --- looking --------------------------------------------------------------

    def _pending(self) -> tuple[list[dict], str | None]:
        """What Portage would change, and an error if it cannot work it out.
        With a conflict Portage lists the packages and still exits 1: that list
        is not something that can be installed."""
        code, output = self.run(emerge.pretend_argv())
        self.server_unreachable = emerge.UNREACHABLE in output
        updates = [u.as_dict() for u in emerge.parse_pretend(output)]
        if code != 0:
            return updates, tail(output) or "Portage could not work out the updates"
        return updates, None

    def check(self, sync: bool = True) -> dict:
        lock = self._lock()
        try:
            running = self._running_snapshot()
            if running:
                # A restore point is the system as it was. Its list of pending
                # updates would be installed into the wrong subvolume.
                self.publish(phase="idle", message=RESTORE_POINT_NOTE, progress=None, error=None,
                             running_snapshot=running)
                return self.status
            self.publish(phase="checking", message="Looking for updates", progress=None, error=None,
                         notes=[], restart_required=self._restart_needed())
            synced = True
            if sync:
                code, _ = self.run(["emerge", "--sync", "--quiet"])
                synced = code == 0
            system, error = self._pending()
            if error:
                system = []
            if not error and (not synced or (sync and self.server_unreachable)):
                # Without the servers there is no telling what is new. Saying
                # "up to date" now would be a guess; the last result is kept.
                self.publish(phase="failed", progress=None, message="",
                             error="The update servers could not be reached. "
                                   "Is this computer online?")
                return self.status

            notes = []
            code, output = self.run(flatpak.list_argv())
            if code == 0:
                apps = flatpak.parse_updates(output)
            else:
                # Not being able to look is not the same as there being nothing.
                apps = self.status["updates"].get("flatpak", [])
                notes.append("Flatpak applications could not be checked.")

            firmware = []
            code, output = self.run(["fwupdmgr", "get-updates", "--json", "--no-unreported-check"])
            if code == 0:
                try:
                    for device in json.loads(output).get("Devices", []):
                        for release in device.get("Releases", [])[:1]:
                            firmware.append({"name": device.get("Name", "Device"),
                                             "new": release.get("Version", "")})
                except ValueError:
                    pass

            updates = {"system": system, "flatpak": apps, "firmware": firmware}
            # Firmware is shown but not installed here, so it is not "ready".
            installable = len(system) + len(apps)
            self.publish(
                phase="failed" if error else ("ready" if installable else "idle"),
                message="", error=error, updates=updates, checked_at=state.now(),
                running_snapshot=None, kept_snapshot=self._kept_this_boot(),
                failed_packages=[], notes=notes,
            )
            state.write_json(state.LAST_CHECK_FILE, self.status)
            return self.status
        finally:
            lock.close()

    # --- installing -----------------------------------------------------------

    def apply(self, resume: bool = False) -> dict:
        lock = self._lock()
        try:
            saved = state.read_json(state.STATE_FILE) if resume else {}
            if resume and not saved:
                return self.status          # nothing was interrupted
            if self._running_snapshot():
                # A restore point is the state from before the update. It never
                # carries on with the update it exists to undo, and an update
                # started from it would land in the wrong subvolume.
                if resume:
                    state.STATE_FILE.unlink(missing_ok=True)
                    return self.status
                raise UpdateError(RESTORE_POINT_NOTE)
            if not resume and not state.pending_count(self.status):
                # Nothing was offered (firmware is only listed). Making a
                # restore point for that would push an older one out.
                self.publish(phase="idle", message="There is nothing to install.", progress=None,
                             error=None)
                return self.status
            work = saved or {"started_at": state.now(), "snapshot": None, "phase": None}
            start = state.PHASES.index(state.next_phase(work.get("phase")))
            self.publish(error=None, failed_packages=work.get("failed_packages", []), notes=[],
                         finished_at=None, snapshot=work.get("snapshot"))
            try:
                for phase in state.PHASES[start:]:
                    # Recorded first: after a power cut this is the phase to redo.
                    work["phase"] = phase
                    state.write_json(state.STATE_FILE, work, mode=0o600)
                    getattr(self, f"_phase_{phase}")(work, resume)
            except (UpdateError, OSError) as exc:
                # An OSError is a full or failing disk. Left uncaught it would end
                # the run with the status still on "downloading", and every
                # restart would resume that phase and fail the same way unseen.
                if not isinstance(exc, UpdateError):
                    exc = UpdateError(f"The update could not go on: {exc.strerror or exc}")
                try:
                    state.STATE_FILE.unlink(missing_ok=True)
                except OSError:
                    pass
                self.publish(phase="failed", error=str(exc), progress=None, message="")
                return self.status
            state.STATE_FILE.unlink(missing_ok=True)

            notes = []
            system, error = self._pending()
            if error and not system:
                notes.append("What is still pending could not be worked out.")
            self.status["updates"]["system"] = system
            if self.flatpak_updated:
                self.status["updates"]["flatpak"] = []
            self.publish(phase="done", progress=None, finished_at=state.now(),
                         restart_required=self._restart_needed(), message="", notes=notes)
            state.write_json(state.LAST_CHECK_FILE, self.status)
            return self.status
        finally:
            lock.close()

    def _phase_snapshot(self, work: dict, resume: bool) -> None:
        self.publish(phase="snapshot", message="Creating a restore point", progress=None)
        name = work.get("snapshot")
        if name and self.snapshots.exists(name):
            return                          # taken before the interruption
        name = snapshots.snapshot_name(time.localtime())
        try:
            created = self.snapshots.create(name)
        except snapshots.SnapshotError as exc:
            raise UpdateError(f"The restore point could not be created: {exc}") from exc
        work["snapshot"] = name if created else None
        state.write_json(state.STATE_FILE, work, mode=0o600)
        self.publish(snapshot=work["snapshot"])

    def _phase_downloading(self, work: dict, resume: bool) -> None:
        self.publish(phase="downloading", message="Downloading updates", progress=None)
        # Right after a restart the network may not be up yet.
        attempts = DOWNLOAD_ATTEMPTS if resume else 1
        for attempt in range(attempts):
            code, output = self.run(emerge.fetch_argv(), self._progress("Downloading updates"))
            if code == 0:
                self._prune_restore_points()
                return
            if attempt + 1 < attempts:
                self.publish(message="Waiting for the network")
                self.sleep(DOWNLOAD_RETRY_SECONDS)
        # Nothing was installed. The restore point taken for this attempt
        # describes the system as it still is, so it is not worth keeping;
        # otherwise every failed attempt would push an older one out.
        self._discard_restore_point(work)
        if _OFFLINE.search(output):
            raise UpdateError("The updates could not be downloaded. Is this computer online?\n"
                              + tail(output))
        raise UpdateError("The updates could not be downloaded:\n" + tail(output))

    def _phase_installing(self, work: dict, resume: bool) -> None:
        self.publish(phase="installing", message="Installing updates", progress=None)
        code, output = self.run(emerge.install_argv(), self._progress("Installing updates"))
        failed = emerge.parse_failed(output)
        if code != 0 and not failed:
            if not emerge.merged_count(output):
                raise UpdateError("The updates could not be installed:\n" + tail(output))
            # Something was installed and the summary was not recognised.
            # Stopping here would skip the finishing steps for what was installed.
            failed = ["Some packages"]
        work["failed_packages"] = failed
        state.write_json(state.STATE_FILE, work, mode=0o600)
        self.publish(failed_packages=failed)

    def _phase_finishing(self, work: dict, resume: bool) -> None:
        self.publish(phase="finishing", message="Finishing", progress=None)
        self.run(["emerge", "--ask=n", "--getbinpkg", "--quiet-build=y", "--color=n",
                  "@preserved-rebuild"])
        code, _ = self.run(flatpak.update_argv())
        self.flatpak_updated = code == 0
        if not self.flatpak_updated:
            self.publish(failed_packages=[*work.get("failed_packages", []), "Flatpak applications"])
        # With Secure Boot on, a kernel or GRUB that is not signed with this
        # computer's key does not start. Kernels are signed as they are
        # installed; this signs any that slipped through, and renews GRUB and
        # shim on the ESP when their packages changed.
        if SECUREBOOT_CONFIG.exists():
            code, output = self.run([SECUREBOOT_TOOL, "refresh"])
            if code != 0:
                self.publish(failed_packages=[*work.get("failed_packages", []), "Secure Boot signatures"])
        # A new kernel only starts once the boot menu knows about it.
        if Path("/boot/grub/grub.cfg").exists():
            self.run(["grub-mkconfig", "-o", "/boot/grub/grub.cfg"])

    # --- restore points -------------------------------------------------------

    def _prune_restore_points(self) -> None:
        try:
            self.snapshots.prune()
        except snapshots.SnapshotError:
            pass                            # too many restore points are no reason to stop

    def _discard_restore_point(self, work: dict) -> None:
        name = work.get("snapshot")
        if not name:
            return
        try:
            self.snapshots.discard(name)
        except snapshots.SnapshotError:
            return                          # left behind; the next update prunes it
        work["snapshot"] = None
        self.publish(snapshot=None)

    def keep_snapshot(self, name: str | None = None) -> str:
        lock = self._lock()
        try:
            if self._kept_this_boot():
                raise UpdateError("A restore point was already kept since this start. "
                                  "Restart to finish.")
            # Recorded before the work: if the machine stops half-way, a second
            # try in this start must not set aside what the first one produced.
            state.write_json(state.KEPT_FILE, {"boot_id": state.boot_id(), "at": state.now(),
                                               "snapshot": name or self._running_snapshot()})
            try:
                kept = self.snapshots.keep(name)
            except Exception:
                state.KEPT_FILE.unlink(missing_ok=True)     # nothing changed; may be tried again
                raise
            self.publish(message=f"The restore point of {snapshots.label(kept)} is now the "
                                 "system. Restart to finish.", restart_required=True,
                         kept_snapshot=kept)
            return kept
        finally:
            lock.close()

    def boot(self) -> None:
        """Housekeeping at every start."""
        self.snapshots.clear_boot_once()
        kept = self._kept_this_boot()
        self.publish(running_snapshot=self._running_snapshot(), kept_snapshot=kept,
                     restart_required=bool(kept) or self._restart_needed())
