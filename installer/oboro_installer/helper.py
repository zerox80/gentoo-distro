"""The installer's privileged half, which its window talks to.

The window (installer/app) runs as the live session's user and starts this
helper as root (``sudo -n /usr/libexec/oboro-installer/helper``). They speak
JSON, one object per line:

    window -> helper   {"id": 1, "method": "scan", "params": {...}}
    helper -> window   {"id": 1, "result": {...}}
                       {"id": 1, "error": {"code": "...", "message": "..."}}
                       {"event": "progress", ...}      during an installation

Everything the helper says is data: codes and facts that the window words in
the user's language. Nothing it is told is trusted: the disk side of a
request is judged again by diskguard, the settings by system.check_settings,
and the drive must still be the one the user saw (its identity).

One helper at a time: the first one holds a lock for as long as it lives, and
a second one only answers that an installation is running. A helper whose
window goes away in the middle of an installation finishes the installation
(stopping half way would leave a disk that starts nothing) and then exits;
one whose window goes away before that cleans up and exits at once.
"""
from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import threading
import traceback
from pathlib import Path

from diskguard import Disk, Firmware, Inventory, evaluate, scan
from diskguard.inventory import Partition

from . import catalog, choices, engine, hardware, install, passphrase, shrink, system
from .layout import BOOT_SIZE_MIB, ESP_SIZE_MIB, MIN_ROOT_BYTES

LOCK_FILE = engine.STATE_DIR / "session.lock"
MIB = 1024**2
LINUX_FILESYSTEMS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "jfs", "reiserfs", "bcachefs"}


class HelperError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


# --- what the window is told about the disks -----------------------------------

def partition_role(part: Partition) -> str:
    if part.is_esp:
        return "esp"
    if part.is_msr:
        return "msr"
    if part.is_bitlocker:
        return "bitlocker"
    if part.is_windows_recovery:
        return "recovery"
    if part.is_windows_data:
        return "windows"
    fstype = part.fstype.lower()
    if fstype in LINUX_FILESYSTEMS:
        return "linux"
    if fstype == "swap":
        return "swap"
    if fstype:
        return "data"
    return "unknown"


def segments(disk: Disk, table: dict | None) -> list[dict]:
    """The disk from start to end: partitions where they are and the free
    space between them, for the picture of the disk. ``table`` is what
    ``sfdisk --json`` printed, or None for a disk without a partition table."""
    by_node = {part.path: part for part in disk.partitions}
    pt = (table or {}).get("partitiontable") or {}
    sector = int(pt.get("sectorsize") or 512)
    total_sectors = max(1, disk.size // sector)
    entries = sorted(pt.get("partitions", []), key=lambda e: int(e.get("start", 0)))
    if not entries and not disk.partitions:
        kind = "filesystem" if disk.fstype else "free"
        return [{"kind": kind, "start": 0, "size": disk.size, "fstype": disk.fstype}]
    first = int(pt.get("firstlba") or 2048)
    last = int(pt.get("lastlba") or total_sectors - 1)
    min_gap = MIB // sector
    out: list[dict] = []
    cursor = first

    def free(start: int, end: int) -> None:
        if end - start >= min_gap:
            out.append({"kind": "free", "start": start * sector, "size": (end - start) * sector})

    for entry in entries:
        start, size = int(entry.get("start", 0)), int(entry.get("size", 0))
        free(cursor, start)
        node = entry.get("node", "")
        part = by_node.get(node)
        out.append({
            "kind": "partition",
            "path": node,
            "start": start * sector,
            "size": size * sector,
            "fstype": part.fstype if part else "",
            "label": part.label if part else "",
            "role": partition_role(part) if part else "unknown",
            "mounted": bool(part and part.mountpoints),
        })
        cursor = max(cursor, start + size)
    free(cursor, last + 1)
    if not entries:
        # lsblk knows partitions sfdisk could not list (it needs root): show
        # them one after another, without the free space.
        out = [{"kind": "partition", "path": p.path, "start": 0, "size": p.size, "fstype": p.fstype,
                "label": p.label, "role": partition_role(p), "mounted": bool(p.mountpoints)}
               for p in disk.partitions]
    return out


def describe_choice(inv: Inventory, disk: Disk, choice: choices.Choice, free_bytes: int,
                    firmware: Firmware) -> dict:
    part = inv.partition(choice.root_partition) if choice.root_partition else None
    encryptable = choices.can_encrypt(inv, disk.path, choice, free_bytes)
    size = choices.size_range(disk, choice, firmware, free_bytes, encryptable)
    return {
        "key": choice.key,
        "scenario": choice.scenario.value,
        "root_partition": choice.root_partition,
        "erases_disk": choice.erases_disk,
        "free_bytes": free_bytes if choice.key == "free-space" else None,
        "partition_size": part.size if part else None,
        "partition_fstype": part.fstype if part else None,
        "creates_esp": firmware is Firmware.UEFI and (choice.erases_disk or not disk.esps),
        # Making room: the partition shrunk, what is on it, and the sizes the
        # window offers on its slider (bytes for the new system).
        "shrink_partition": choice.shrink_partition,
        "shrink_role": partition_role(inv.partition(choice.shrink_partition))
        if choice.shrink_partition and inv.partition(choice.shrink_partition) else None,
        "split": None if choice.split is None else {
            "size": choice.split.size, "keep_min": choice.split.keep_min,
            "min": choice.split.oboro_min, "max": choice.split.oboro_max,
            "recommended": choice.split.recommended,
        },
        # How much the new system may take in all, when the user can pick
        # less than the whole disk or the whole free space ("oboro_size" in
        # the request; the rest stays unallocated). None: nothing to pick.
        "size": None if size is None else {"min": size[0], "max": size[1]},
        # Room for an encrypted system: /boot of its own beside the root.
        "can_encrypt": encryptable,
        "confirmations": [{"key": c.key, "reason": c.reason}
                          for c in choices.confirmations_for(inv, disk.path, choice)],
        "untouched": choices.untouched_items(inv, disk.path, choice),
    }


def describe_disk(inv: Inventory, disk: Disk, firmware: Firmware, free_bytes: int,
                  table: dict | None, splits: dict | None = None,
                  blocked: list[dict] | None = None) -> dict:
    offered = choices.choices_for(inv, disk.path, firmware, free_bytes, splits)
    return {
        "path": disk.path,
        "model": disk.model,
        "size": disk.size,
        "identity": disk.identity,
        "external": disk.is_external,
        "transport": disk.transport,
        "table": disk.table,
        "selectable": choices.selectable(disk),
        "in_use": disk.is_in_use,
        "in_use_reason": disk.in_use_reason if disk.is_in_use else "",
        "live_medium": disk.is_live_medium,
        "too_small": choices.too_small(disk),
        "read_only": disk.read_only,
        "has_windows": disk.has_windows,
        "has_bitlocker": disk.has_bitlocker,
        "has_data": disk.has_data,
        "user_mounted": bool(disk.user_mounts),
        "free_bytes": free_bytes,
        "segments": segments(disk, table),
        "choices": [describe_choice(inv, disk, c, free_bytes, firmware) for c in offered],
        "recommended": choices.recommended(disk, offered, free_bytes),
        # Partitions that could have made room and cannot now, and why
        # ("windows-hibernated", "ntfs-needs-check", "no-room", ...).
        "shrink_blocked": blocked or [],
    }


def describe_extras(manifest: dict, driver: hardware.DriverOffer | None) -> dict:
    offered = choices.extras_for(manifest, driver)
    return {
        "offered": [{
            "key": e.key,
            "title": manifest.get(e.key, {}).get("title", e.title),
            "description": manifest.get(e.key, {}).get("description", e.detail),
            "preselected": e.preselected,
        } for e in offered],
        "driver": None if driver is None else {
            "component": driver.component, "device_name": driver.device_name,
            "code": driver.code, "series": driver.series, "reason": driver.reason,
        },
    }


def shrink_offers(disk: Disk, smallest) -> tuple[dict, list[dict]]:
    """Which partitions of a disk can make room, and how far: ``smallest``
    says how small a file system can get (engine.smallest_size) or raises
    shrink.ShrinkError with the reason."""
    splits: dict[str, shrink.Split] = {}
    blocked: list[dict] = []
    for part in choices.shrink_candidates(disk):
        try:
            need = smallest(part.path, part.fstype)
        except shrink.ShrinkError as exc:
            blocked.append({"partition": part.path, "code": exc.code})
            continue
        split = shrink.split_for(part.size, need, choices.oboro_min_bytes(disk))
        if split is None:
            blocked.append({"partition": part.path, "code": "no-room"})
        else:
            splits[part.path] = split
    return splits, blocked


def describe(inv: Inventory, firmware: Firmware, free_for, table_for, manifest: dict,
             driver: hardware.DriverOffer | None, smallest=None) -> dict:
    disks = []
    for disk in inv.disks:
        selectable = choices.selectable(disk)
        free = free_for(disk.path) if selectable else 0
        table = table_for(disk.path) if disk.partitions else None
        splits, blocked = ({}, [])
        if selectable and smallest is not None and firmware is Firmware.UEFI:
            splits, blocked = shrink_offers(disk, smallest)
        disks.append(describe_disk(inv, disk, firmware, free, table, splits, blocked))
    return {
        "firmware": firmware.value,
        "disks": disks,
        "has_windows": inv.has_windows,
        "has_bitlocker": inv.has_bitlocker,
        "extras": describe_extras(manifest, driver),
        "min_disk_bytes": choices.MIN_TARGET_DISK_BYTES,
        "min_root_bytes": MIN_ROOT_BYTES,
        "esp_bytes": ESP_SIZE_MIB * MIB,
        "boot_bytes": BOOT_SIZE_MIB * MIB,
    }


def verdict_codes(messages) -> list[dict]:
    """diskguard's "code: detail" sentences as {code, detail}."""
    out = []
    for message in messages:
        code, _, detail = message.partition(":")
        out.append({"code": code.strip(), "detail": detail.strip()})
    return out


# --- the helper itself ------------------------------------------------------------

class Helper:
    def __init__(self, out, *, distro_name: str = "Oboro OS", distro_version: str = ""):
        self.out = out
        self.write_lock = threading.Lock()
        self.inventory: Inventory | None = None
        self.firmware = engine.detect_firmware()
        self.install_thread: threading.Thread | None = None
        self.finished: dict | None = None
        self.distro_name = distro_name
        self.distro_version = distro_version
        self.lock_handle = None
        self.already_running = False

    # --- wire ---
    def send(self, message: dict) -> None:
        line = json.dumps(message, ensure_ascii=False)
        with self.write_lock:
            self.out.write(line + "\n")
            self.out.flush()

    def take_lock(self) -> bool:
        engine.STATE_DIR.mkdir(parents=True, exist_ok=True)
        handle = open(LOCK_FILE, "w")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            self.already_running = True
            return False
        self.lock_handle = handle
        return True

    def clean_up_after_a_killed_session(self) -> None:
        """A session that was killed leaves its state behind, and with it
        mounts and write blocks that are still in place: undo them before the
        state is forgotten."""
        state = engine.STATE_FILE
        if state.exists() and '"verified": true' not in state.read_text():
            for problem in engine.abort():
                engine.log(f"cleanup: {problem}")
        for path in (engine.REQUEST_FILE, engine.STATE_FILE):
            try:
                path.unlink()
            except FileNotFoundError:
                pass

    def handle_line(self, line: str) -> str:
        """Answer one request. Returns its method."""
        try:
            message = json.loads(line)
            if not isinstance(message, dict):
                raise ValueError("not an object")
        except ValueError:
            self.send({"id": None, "error": {"code": "bad-message", "message": "not JSON"}})
            return ""
        ident = message.get("id")
        method = str(message.get("method", ""))
        params = message.get("params") or {}
        engine.log(f"helper: {method}")  # never the parameters: they hold the password
        try:
            if self.already_running and method not in ("hello", "quit"):
                raise HelperError("already-running")
            handler = getattr(self, f"do_{method.replace('-', '_')}", None)
            if handler is None:
                raise HelperError("unknown-method", method)
            result = handler(params)
            self.send({"id": ident, "result": result})
            # An installation starts only once its "started" answer is out, so
            # that the window hears of it before its first progress report.
            if self.install_thread is not None and not self.install_thread.is_alive() \
                    and self.finished is None and method == "install":
                self.install_thread.start()
        except HelperError as exc:
            self.send({"id": ident, "error": {"code": exc.code, "message": exc.message}})
        except Exception as exc:  # noqa: BLE001 - the window must always get an answer
            engine.log("helper: " + traceback.format_exc())
            self.send({"id": ident, "error": {"code": "internal", "message": str(exc)}})
        return method

    # --- methods ---
    def do_hello(self, _params) -> dict:
        meminfo = Path("/proc/meminfo")
        ram = 0
        try:
            for line in meminfo.read_text().splitlines():
                if line.startswith("MemTotal:"):
                    ram = int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            pass
        return {
            "protocol": 1,
            "already_running": self.already_running,
            "distro_name": self.distro_name,
            "distro_version": self.distro_version,
            "firmware": self.firmware.value,
            # Whether this computer runs with Secure Boot on (UEFI only).
            "secure_boot": self.firmware is Firmware.UEFI and engine.secure_boot_enabled(),
            # Whether a TPM 2.0 is there to open an encrypted system without
            # its password (only offered with Secure Boot on).
            "tpm2": self.firmware is Firmware.UEFI and engine.has_tpm2(),
            "ram_bytes": ram,
            "taken_names": sorted(system.names_in_use(Path("/"))),
            # Whether a password for the disk can be made here: five words
            # and their QR code (generate-passphrase).
            "passphrase_generator": passphrase.available(),
            "installing": self.install_thread is not None and self.install_thread.is_alive(),
        }

    def do_generate_passphrase(self, _params) -> dict:
        """A password for the disk, for whoever has none in mind, and its QR
        code. It goes to the window in this answer only: handle_line logs the
        method's name, never an answer."""
        try:
            words = passphrase.generate()
            return {"passphrase": words, "words": passphrase.WORDS, "qr": passphrase.qr(words)}
        except passphrase.Unavailable as exc:
            raise HelperError("no-passphrase-generator", str(exc)) from exc

    def do_catalog(self, params) -> dict:
        return catalog.catalog(str(params.get("locale") or catalog.DEFAULT_LOCALE))

    def do_scan(self, _params) -> dict:
        self.inventory = scan()
        manifest = engine.load_extras_manifest()
        driver = None
        if manifest:
            # The VM tests pretend hardware there (see live-setup); nothing
            # else ever creates that directory.
            fake = Path("/run/oboro-fake-sysfs")
            sysfs = fake if fake.is_dir() else Path(os.environ.get("OBORO_FAKE_SYSFS", "/sys"))
            supported = hardware.load_supported(engine.EXTRAS_SOURCE / "nvidia-supported-gpus.json")
            driver = hardware.nvidia_offer(hardware.pci_devices(sysfs), supported, set(manifest))

        def table_for(path: str) -> dict | None:
            out = engine.run(["sfdisk", "--json", path], check=False)
            try:
                return json.loads(out)
            except ValueError:
                return None

        return describe(self.inventory, self.firmware, engine.largest_free_bytes, table_for,
                        manifest, driver, smallest=engine.smallest_size)

    def _request(self, params) -> dict:
        raw = params.get("request")
        if not isinstance(raw, dict):
            raise HelperError("bad-request", "no request")
        return raw

    def do_check(self, params) -> dict:
        raw = self._request(params)
        if self.inventory is None:
            self.inventory = scan()
        try:
            request = engine.request_from_raw(raw, self.firmware)
        except (KeyError, ValueError) as exc:
            raise HelperError("bad-request", str(exc)) from exc
        verdict = evaluate(self.inventory, request)
        return {"allowed": verdict.allowed, "blockers": verdict_codes(verdict.blockers),
                "warnings": verdict_codes(verdict.warnings)}

    def do_check_settings(self, params) -> dict:
        try:
            settings = system.settings_from_raw(params.get("settings") or {})
        except system.SettingsError as exc:
            return {"problems": exc.codes}
        # With "encrypt": also the disk's password, judged with the layout
        # it will be typed with at every start.
        request = {"encrypt": True} if params.get("encrypt") else {}
        return {"problems": install.check(request, settings, str(params.get("password", "")),
                                          passphrase=str(params.get("passphrase", "")))}

    def do_set_live_timezone(self, params) -> dict:
        """The clock of the live session follows the zone that was picked."""
        zone = str(params.get("timezone", ""))
        if not catalog.zone_exists(zone):
            raise HelperError("timezone-unknown", zone)
        done = subprocess.run(["timedatectl", "set-timezone", zone], capture_output=True, text=True)
        return {"ok": done.returncode == 0}

    def do_install(self, params) -> dict:
        if self.install_thread is not None:
            raise HelperError("already-installing")
        raw = self._request(params)
        try:
            settings = system.settings_from_raw(params.get("settings") or {})
        except system.SettingsError as exc:
            raise HelperError("settings-invalid", ", ".join(exc.codes)) from exc
        password = str(params.get("password", ""))
        passphrase = str(params.get("passphrase", "")) if raw.get("encrypt") else None
        problems = install.check(raw, settings, password, passphrase=passphrase)
        if problems:
            raise HelperError("settings-invalid", ", ".join(problems))

        def work() -> None:
            try:
                state = install.run(raw, settings, password, self.send,
                                    distributor=self.distro_name, passphrase=passphrase)
                self.finished = {"ok": True}
                self.send({"event": "finished", "ok": True,
                           "backup_dir": state.get("backup_dir"),
                           "extras": state.get("extras_installed", []),
                           # {"enabled", "enrolment": queued|from-disk|none,
                           #  "code" when queued}
                           "secure_boot": state.get("secure_boot")})
            except install.StepFailed as exc:
                self.finished = {"ok": False}
                self.send({"event": "finished", "ok": False, "step": exc.step,
                           "message": exc.message, "log": str(engine.LOG_FILE)})

        self.install_thread = threading.Thread(target=work, name="install", daemon=False)
        return {"started": True}

    def do_log(self, _params) -> dict:
        try:
            lines = engine.LOG_FILE.read_text(errors="replace").splitlines()[-200:]
        except OSError:
            lines = []
        return {"path": str(engine.LOG_FILE), "lines": lines}

    def do_poweroff(self, _params) -> dict:
        """Switch the computer off at the end: the installation medium can
        only be taken out safely once it is off, and the next start, from the
        new system, is the person's own."""
        if self.install_thread is not None and self.install_thread.is_alive():
            raise HelperError("installing")
        subprocess.Popen(["systemctl", "poweroff"])
        return {"ok": True}

    def do_quit(self, _params) -> dict:
        return {"ok": True}

    # --- lifetime ---
    def serve(self, stdin) -> int:
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            if self.handle_line(line) == "quit":
                break
        if self.install_thread is not None:
            self.install_thread.join()
        elif not self.already_running:
            # The window went away before any installation: nothing may stay
            # mounted or write-protected.
            if engine.STATE_FILE.exists() and '"verified": true' not in engine.STATE_FILE.read_text():
                engine.abort()
        return 0


def _read_os_release() -> tuple[str, str]:
    name, version = "Oboro OS", ""
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            key, _, value = line.partition("=")
            value = value.strip().strip('"')
            if key == "NAME":
                name = value
            elif key == "VERSION_ID":
                version = value
    except OSError:
        pass
    return name, version


def main() -> int:
    # The protocol owns the original standard output. Everything else that
    # would print there (a library, a child process) goes to standard error,
    # which the window keeps in a log.
    protocol = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    name, version = _read_os_release()
    helper = Helper(protocol, distro_name=name, distro_version=version)
    if helper.take_lock():
        helper.clean_up_after_a_killed_session()
    return helper.serve(sys.stdin)


if __name__ == "__main__":
    sys.exit(main())
