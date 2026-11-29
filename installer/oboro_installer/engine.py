"""Carries out the disk side of an installation.

The order is fixed and every stage re-checks the rules in ``diskguard``:

    prepare      check the request, back up, write-block everything that must
                 survive, partition, format, mount the target
    mount_api    make the target usable as a chroot (after the system is copied)
    extras       add optional software from the installation medium
    bootloader   write fstab, install and configure GRUB
    finish       unmount, verify that protected partitions and firmware boot
                 entries are what they were, remove the write blocks

``abort`` unmounts and unlocks after a failure at any point.

Nothing here decides *whether* something may be written; that is diskguard's
job. This module only refuses to continue when diskguard says no.
"""
from __future__ import annotations

import json
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from diskguard import (
    Firmware,
    InstallRequest,
    Inventory,
    Scenario,
    check_operations,
    evaluate,
    lock_commands,
    plan_grub_install,
    protection_plan,
    scan,
    unlock_commands,
)
from diskguard.policy import ProtectionPlan

from .layout import Labels, Layout, plan_layout

STATE_DIR = Path("/run/oboro-installer")
REQUEST_FILE = STATE_DIR / "request.json"
STATE_FILE = STATE_DIR / "state.json"
LOG_FILE = STATE_DIR / "install.log"
TARGET = Path("/mnt/oboro-target")
# Optional software as binary packages, on the installation medium beside the
# live system. See build/build-extras.sh.
EXTRAS_SOURCE = Path("/run/initramfs/live/oboro-extras")
BOOTLOADER_ID = "oboro"
BTRFS_OPTIONS = "noatime,compress=zstd:1"


class InstallError(Exception):
    """The installation cannot continue. The message is shown to the user."""


# --- small helpers ---------------------------------------------------------

def log(message: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as handle:
        handle.write(f"{time.strftime('%H:%M:%S')} {message}\n")


def run(argv, *, stdin: str | None = None, check: bool = True) -> str:
    """Run a command, log it, return its stdout."""
    argv = [str(a) for a in argv]
    log("$ " + " ".join(argv))
    result = subprocess.run(argv, input=stdin, capture_output=True, text=True)
    for stream in (result.stdout, result.stderr):
        if stream.strip():
            log(stream.rstrip())
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()[-1:] or [""]
        raise InstallError(f"{argv[0]} failed ({result.returncode}): {detail[0]}")
    return result.stdout


def detect_firmware() -> Firmware:
    return Firmware.UEFI if Path("/sys/firmware/efi").is_dir() else Firmware.BIOS


def load_request(path: Path = REQUEST_FILE) -> tuple[InstallRequest, dict]:
    """Read the request the user confirmed. The firmware type is never taken
    from the file; it is what this machine actually booted with."""
    try:
        raw = json.loads(Path(path).read_text())
        request = request_from_raw(raw, detect_firmware())
    except (OSError, KeyError, ValueError) as exc:
        raise InstallError(f"no valid installation request in {path}: {exc}") from exc
    return request, raw


def request_from_raw(raw: dict, firmware: Firmware) -> InstallRequest:
    """The request as diskguard judges it. A partition chosen as the new root
    counts as released for replacement, and only that one does."""
    replace = set(raw.get("replace_partitions", []))
    if raw.get("root_partition"):
        replace.add(raw["root_partition"])
    return InstallRequest(
        scenario=Scenario(raw["scenario"]),
        target_disk=raw["target_disk"],
        firmware=firmware,
        confirmed_erase_of=raw.get("confirmed_erase_of"),
        confirmed_destroy_windows=bool(raw.get("confirmed_destroy_windows", False)),
        recovery_key_confirmed=bool(raw.get("recovery_key_confirmed", False)),
        replace_partitions=frozenset(replace),
        target_identity=raw.get("target_identity"),
    )


def save_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError) as exc:
        raise InstallError("the disk has not been prepared") from exc


def _plan_from_state(state: dict) -> ProtectionPlan:
    return ProtectionPlan(
        readonly_devices=tuple(state["readonly_devices"]),
        lock_firmware_variables=state["lock_firmware_variables"],
    )


def load_extras_manifest(source: Path = EXTRAS_SOURCE) -> dict:
    """What optional software this medium carries; empty if it carries none."""
    try:
        return json.loads((source / "extras.json").read_text())
    except (OSError, ValueError):
        return {}


def check_extras(selected: list[str], manifest: dict) -> None:
    missing = [name for name in selected if name not in manifest]
    if missing:
        raise InstallError(
            "this installation medium does not carry: " + ", ".join(missing))


def _table_entries(disk: str) -> dict[str, dict]:
    """Partition table of a disk as {node: {start, size, type, uuid}}."""
    out = run(["sfdisk", "--json", disk], check=False)
    try:
        parts = json.loads(out)["partitiontable"].get("partitions", [])
    except (ValueError, KeyError):
        return {}
    return {
        p["node"]: {k: p.get(k) for k in ("start", "size", "type", "uuid")} for p in parts
    }


def _firmware_entries() -> list[str]:
    """Boot entries and boot order as the firmware stores them."""
    out = run(["efibootmgr"], check=False)
    return sorted(l.strip() for l in out.splitlines() if re.match(r"Boot(Order|[0-9A-Fa-f]{4})", l))


_BOOT_ENTRY = re.compile(r"Boot([0-9A-Fa-f]{4})\*?\s+([^\t]*?)\s*(?:\t|$)")


def _remove_new_firmware_entry(before: list[str]) -> str:
    """Take back the firmware boot entry a boot loader step added before it
    failed, and the place it took at the front of the boot order. Only an entry
    of ours that was not there at the start is removed; the rest of the
    firmware's entries are left as they are. Never raises. Returns a sentence
    for the message to the user, or an empty string."""
    try:
        known = {m.group(1).upper() for line in before if (m := _BOOT_ENTRY.match(line))}
        order_before = next((l for l in before if l.startswith("BootOrder:")), None)
        removed = False
        for line in _firmware_entries():
            entry = _BOOT_ENTRY.match(line)
            if entry and entry.group(1).upper() not in known and entry.group(2) == BOOTLOADER_ID:
                run(["efibootmgr", "--delete-bootnum", "--bootnum", entry.group(1)], check=False)
                removed = True
        order_now = next((l for l in _firmware_entries() if l.startswith("BootOrder:")), None)
        if order_before and order_now != order_before:
            order = order_before.split(":", 1)[1].strip()
            run(["efibootmgr", "--bootorder", order], check=False)
            removed = True
        if removed:
            return ("The firmware boot entry that the installer had added was removed again, "
                    "and the boot order is as it was.")
    except Exception as exc:  # noqa: BLE001 - this runs while another failure is being handled
        log(f"could not take back the firmware boot entry: {exc}")
        return ("The installer may have added a boot entry to this computer's firmware. If the "
                "computer no longer starts Windows, choose it in the firmware's boot menu.")
    return ""


def _lock(state: dict) -> None:
    """Apply the write blocks and make sure the kernel really enforces them."""
    for command in lock_commands(_plan_from_state(state)):
        run(command)
    for device in state["readonly_devices"]:
        if run(["blockdev", "--getro", device]).strip() != "1":
            raise InstallError(f"{device} could not be write-protected")


def largest_free_bytes(disk: str) -> int:
    """Size of the largest unallocated region, from ``sfdisk --list-free``.

    Its table rows are "start end sectors bytes"; only rows made of numbers
    are read, so the header lines are skipped whatever they say."""
    out = run(["sfdisk", "--list-free", "--bytes", disk], check=False)
    return parse_largest_free(out)


def parse_largest_free(listing: str) -> int:
    sizes = []
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) == 4 and all(f.isdigit() for f in fields):
            sizes.append(int(fields[3]))
    return max(sizes, default=0)


def _settle(disk: str) -> None:
    run(["partprobe", disk], check=False)
    run(["udevadm", "settle", "--timeout=30"], check=False)


def _find_by_label(disk: str, label: str) -> str:
    for _ in range(10):
        inv = scan()
        target = inv.disk(disk)
        if target:
            for part in target.partitions:
                if part.label == label:
                    return part.path
        time.sleep(1)
        _settle(disk)
    raise InstallError(f"the new partition {label} did not appear on {disk}")


def release_user_mounts(disk_path: str) -> Inventory:
    """Unmount what the desktop mounted from the target disk (a plugged-in USB
    disk is mounted automatically) and return a fresh scan of the machine.

    Writing to a disk with a mounted file system corrupts that file system, and
    the write block on the kept partitions would turn the desktop's next write
    into an I/O error. So this stops the installation if a mount cannot be
    undone, with the reason ``umount`` gave, and if the disk is in use by the
    running system after all."""
    inv = scan()
    disk = inv.disk(disk_path)
    if disk is None:
        raise InstallError(f"{disk_path} is no longer there")
    if disk.is_in_use:
        raise InstallError(f"{disk_path} is {disk.in_use_reason}")
    if disk.user_mounts:
        # Innermost first, so that a mount inside another one goes before it.
        for mountpoint in sorted(disk.user_mounts, key=lambda m: m.count("/"), reverse=True):
            run(["umount", mountpoint])
        inv = scan()
        disk = inv.disk(disk_path)
    if disk is None or disk.all_mountpoints:
        left = ", ".join(disk.all_mountpoints) if disk else disk_path
        raise InstallError(f"{disk_path} is still mounted ({left}); unmount it and try again")
    return inv


def _uuid(device: str) -> str:
    value = run(["blkid", "-s", "UUID", "-o", "value", device]).strip()
    if not value:
        raise InstallError(f"{device} has no file system UUID")
    return value


# --- backup ----------------------------------------------------------------

def new_backup_dir() -> Path:
    """A directory for this run's backup, never one that already exists. A
    retry after a failure must not overwrite what the first run saved: the first
    run's tables are the ones from before anything was written."""
    root = STATE_DIR / "backup"
    root.mkdir(parents=True, exist_ok=True)
    # The time stamp keeps the directories in the order they were made.
    return Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%dT%H%M%S-"), dir=root))


def _save_table(disk: str, run_dir: Path, required: bool) -> None:
    """Save a disk's partition table. For the disk about to be written, a dump
    that fails or comes back empty stops the installation. Other disks are
    write-protected anyway; an unreadable one must not stop an installation
    onto a different disk."""
    try:
        dump = run(["sfdisk", "--dump", disk])
        if not re.search(r"^label:\s*\S+", dump, re.MULTILINE):
            raise InstallError(f"sfdisk --dump {disk} printed no partition table")
    except InstallError as exc:
        if required:
            raise InstallError(
                f"the partition table of {disk} could not be saved, so nothing was "
                f"written: {exc}") from exc
        log(f"partition table of {disk} not saved ({exc}); the disk is write-protected")
        return
    (run_dir / f"{Path(disk).name}.sfdisk").write_text(dump)


def _save_esp(esp: str, inv: Inventory, run_dir: Path) -> None:
    """Save the files of an EFI system partition, mounted read-only."""
    part = inv.partition(esp)
    if part is not None and not part.fstype:
        log(f"{esp} has no file system; there are no files to save")
        return
    mnt = STATE_DIR / "esp-backup"
    mnt.mkdir(exist_ok=True)
    run(["mount", "-o", "ro", esp, mnt])
    try:
        run(["tar", "-C", mnt, "-cf", run_dir / f"esp-{Path(esp).name}.tar", "."])
    finally:
        run(["umount", mnt])


def backup_before_writing(plan: ProtectionPlan, inv: Inventory, target_path: str) -> Path:
    """Save the partition tables and the ESP files the plan asks for, into a
    fresh directory. Returns it."""
    run_dir = new_backup_dir()
    for disk in plan.backup_partition_tables:
        _save_table(disk, run_dir, required=disk == target_path)
    for esp in plan.backup_esps:
        _save_esp(esp, inv, run_dir)
    return run_dir


def backup_note(run_dir: Path) -> str:
    return (f"The partition tables from before the installation were saved in {run_dir}. "
            "That folder is in memory and is gone when the computer restarts, so copy "
            "it somewhere safe first if you may need it.")


# --- stages ----------------------------------------------------------------

def prepare(request_file: Path = REQUEST_FILE) -> dict:
    req, raw = load_request(request_file)
    inv = scan()

    verdict = evaluate(inv, req)
    if not verdict.allowed:
        raise InstallError("installation refused: " + "; ".join(verdict.blockers))
    # Found out now rather than after the disk has been written.
    check_extras(list(raw.get("extras", [])), load_extras_manifest())

    root_partition = raw.get("root_partition")
    free = None
    if req.scenario is Scenario.ALONGSIDE and not root_partition:
        free = largest_free_bytes(req.target_disk)
    labels = Labels(secrets.token_hex(4))
    layout: Layout = plan_layout(
        inv, req, labels, root_partition=root_partition, largest_free_bytes=free
    )
    violations = check_operations(inv, req, list(layout.operations))
    if violations:
        raise InstallError("installation refused: " + "; ".join(violations))

    # Before the first read-only block, backup or write: a mounted file system
    # on the target would be damaged by all three. From here on the picture of
    # the machine is the one taken after the unmount.
    inv = release_user_mounts(req.target_disk)

    plan = protection_plan(inv, req)
    target = inv.disk(req.target_disk)

    # What must be identical afterwards: every partition we do not create or
    # replace ourselves, on every disk.
    protected: dict[str, dict] = {}
    for disk in inv.disks:
        entries = _table_entries(disk.path)
        if disk.path == target.path:
            if req.scenario is not Scenario.ALONGSIDE:
                continue
            entries.pop(layout.reuse_root or "", None)
        protected.update(entries)

    run_dir = backup_before_writing(plan, inv, target.path)

    uefi = req.firmware is Firmware.UEFI
    state = {
        "request": raw,
        "firmware": req.firmware.value,
        "target_disk": target.path,
        "readonly_devices": list(plan.readonly_devices),
        "lock_firmware_variables": plan.lock_firmware_variables and uefi,
        "protected": protected,
        "firmware_entries": _firmware_entries() if uefi else None,
        "locked": False,
        "target_root": str(TARGET),
        "backup_dir": str(run_dir),
    }
    save_state(state)

    state["locked"] = True
    save_state(state)
    _lock(state)

    # From the first write on, the backup is all that is left of the old tables.
    # It is in memory, so a failure has to say where it is and that it will not
    # survive a restart.
    try:
        _write_target(state, layout, labels, target.path)
    except InstallError as exc:
        raise InstallError(f"{exc}\n\n{backup_note(run_dir)}") from exc
    return state


def _write_target(state: dict, layout: Layout, labels: Labels, target_path: str) -> None:
    """Partition, format and mount the target; adds what it made to ``state``."""
    uefi = state["firmware"] == Firmware.UEFI.value
    # --- partition ---------------------------------------------------------
    for argv, stdin in layout.commands:
        run(argv, stdin=stdin)
    _settle(target_path)
    # Re-reading a partition table recreates the partition devices and with
    # them their read-only flag, so the blocks are put in place again.
    _lock(state)
    root = layout.reuse_root or _find_by_label(target_path, labels.root)
    esp = None
    if uefi:
        esp = layout.reuse_esp or _find_by_label(target_path, labels.esp)

    # --- format ------------------------------------------------------------
    # A desktop session mounts the new partitions of a plugged-in disk as soon
    # as they appear, and mkfs refuses a mounted device.
    release_user_mounts(target_path)
    if layout.creates_esp:
        run(["mkfs.vfat", "-F", "32", "-n", "OBORO_EFI", esp])
    run(["wipefs", "--all", root])
    run(["mkfs.btrfs", "--force", "--label", "oboro", root])

    # --- mount -------------------------------------------------------------
    top = STATE_DIR / "btrfs-top"
    top.mkdir(exist_ok=True)
    run(["mount", root, top])
    try:
        run(["btrfs", "subvolume", "create", top / "@"])
        run(["btrfs", "subvolume", "create", top / "@home"])
    finally:
        run(["umount", top])
    TARGET.mkdir(parents=True, exist_ok=True)
    run(["mount", "-o", f"subvol=@,{BTRFS_OPTIONS}", root, TARGET])
    (TARGET / "home").mkdir(exist_ok=True)
    run(["mount", "-o", f"subvol=@home,{BTRFS_OPTIONS}", root, TARGET / "home"])
    if esp:
        (TARGET / "boot/efi").mkdir(parents=True, exist_ok=True)
        run(["mount", "-o", "umask=0077", esp, TARGET / "boot/efi"])

    state.update(root_device=root, esp_device=esp, root_uuid=_uuid(root),
                 esp_uuid=_uuid(esp) if esp else None, mounted=True)
    save_state(state)


def mount_api() -> None:
    """Mount /dev, /proc, /sys and /run into the target. Done after the system
    has been copied, so that the copy does not have to step around them."""
    load_state()
    for name in ("dev", "sys"):
        run(["mount", "--rbind", f"/{name}", TARGET / name])
        # Without this, unmounting the target would unmount the host's own.
        run(["mount", "--make-rslave", TARGET / name])
    run(["mount", "-t", "proc", "proc", TARGET / "proc"])
    run(["mount", "--bind", "/run", TARGET / "run"])
    run(["mount", "--make-slave", TARGET / "run"])


def install_extras() -> list[str]:
    """Install the optional software the user picked into the target, from
    the binary packages on the installation medium. Returns what was added."""
    state = load_state()
    selected = list(state["request"].get("extras", []))
    if not selected:
        return []
    manifest = load_extras_manifest()
    check_extras(selected, manifest)

    # Portage wants to write into its package directory, and the medium is
    # read-only, so the packages are copied into the target for the duration.
    stage = TARGET / "var/tmp/oboro-extras"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(EXTRAS_SOURCE, stage)
    kernel_args: list[str] = []
    try:
        atoms: list[str] = []
        for name in selected:
            entry = manifest[name]
            atoms += entry["packages"]
            kernel_args += entry.get("kernel_args", [])
            if entry.get("mask"):
                # Keeps a legacy driver series from being "updated" to one
                # that no longer supports the card.
                mask = TARGET / "etc/portage/package.mask"
                mask.mkdir(parents=True, exist_ok=True)
                (mask / f"oboro-{name}").write_text(entry["mask"] + "\n")
            if entry.get("modprobe"):
                conf = TARGET / "etc/modprobe.d"
                conf.mkdir(parents=True, exist_ok=True)
                (conf / f"oboro-{name}.conf").write_text(entry["modprobe"] + "\n")
        # Only packages from the medium, nothing from the network. They are
        # unsigned local builds, trusted like the live system beside them.
        run(["chroot", TARGET, "env", "PKGDIR=/var/tmp/oboro-extras",
             "FEATURES=-getbinpkg -binpkg-request-signature",
             "emerge", "--usepkgonly", "--quiet", "--color=n", *atoms])
    finally:
        shutil.rmtree(stage, ignore_errors=True)

    record = TARGET / "var/lib/oboro-installer"
    record.mkdir(parents=True, exist_ok=True)
    (record / "extras").write_text("\n".join(selected) + "\n")
    state["extras_installed"] = selected
    state["kernel_args"] = sorted(set(kernel_args))
    save_state(state)
    return selected


def _request_from_state(state: dict) -> InstallRequest:
    return request_from_raw(state["request"], Firmware(state["firmware"]))


def bootloader(distributor: str = "Oboro OS") -> dict:
    state = load_state()
    req = _request_from_state(state)

    fstab = [
        "# Written by the installer.",
        f"UUID={state['root_uuid']}  /      btrfs  subvol=@,{BTRFS_OPTIONS}      0 0",
        f"UUID={state['root_uuid']}  /home  btrfs  subvol=@home,{BTRFS_OPTIONS}  0 0",
    ]
    if state["esp_uuid"]:
        fstab.append(f"UUID={state['esp_uuid']}  /boot/efi  vfat  umask=0077  0 2")
    (TARGET / "etc/fstab").write_text("\n".join(fstab) + "\n")

    # A fresh look at the disks: the new ESP exists only now.
    plan = plan_grub_install(
        scan(), req,
        esp_device=state["esp_device"] or "",
        esp_mountpoint="/boot/efi",
        boot_directory="/boot",
        bootloader_id=BOOTLOADER_ID,
    )

    defaults = TARGET / "etc/default/grub"
    existing = defaults.read_text() if defaults.exists() else ""
    marker = "# --- written by the installer ---"
    block = "\n".join([
        marker,
        f'GRUB_DISTRIBUTOR="{distributor}"',
        "GRUB_TIMEOUT=5",
        'GRUB_CMDLINE_LINUX_DEFAULT="' + " ".join(["quiet", *state.get("kernel_args", [])]) + '"',
        # With BitLocker present, Windows must be started by the firmware.
        f"GRUB_DISABLE_OS_PROBER={'false' if plan.probe_other_systems else 'true'}",
    ]) + "\n"
    defaults.write_text(existing.split(marker)[0].rstrip("\n") + "\n\n" + block)

    try:
        run(["chroot", TARGET, *plan.argv])
        run(["chroot", TARGET, "grub-mkconfig", "-o", "/boot/grub/grub.cfg"])
    except InstallError as exc:
        # grub-install has already put its entry first in the firmware's boot
        # order. Without a menu file it starts into a bare prompt, and the
        # computer no longer starts Windows by itself.
        note = _remove_new_firmware_entry(state["firmware_entries"]) \
            if plan.writes_firmware_entry and state.get("firmware_entries") else ""
        raise InstallError(f"{exc}\n\n{note}" if note else str(exc)) from exc

    state["bootloader"] = {
        "argv": list(plan.argv),
        "writes_firmware_entry": plan.writes_firmware_entry,
        "probe_other_systems": plan.probe_other_systems,
    }
    save_state(state)
    return state


def _release(state: dict) -> list[str]:
    """Unmount the target and remove the write blocks. Never raises."""
    problems: list[str] = []
    if TARGET.is_mount() or any(TARGET.glob("*")):
        run(["sync"], check=False)
        try:
            run(["umount", "--recursive", TARGET])
        except InstallError as exc:
            problems.append(str(exc))
    if state.get("locked"):
        for command in unlock_commands(_plan_from_state(state)):
            try:
                run(command)
            except InstallError as exc:
                problems.append(str(exc))
        state["locked"] = False
        save_state(state)
    return problems


def finish() -> dict:
    """Close the installation and prove that nothing else was changed."""
    state = load_state()

    # Keep the backups and the log with the installed system.
    keep = TARGET / "var/lib/oboro-installer"
    kept = True
    try:
        keep.mkdir(parents=True, exist_ok=True)
        shutil.copytree(STATE_DIR / "backup", keep / "backup", dirs_exist_ok=True)
        shutil.copy(LOG_FILE, keep / "install.log")
    except OSError as exc:
        kept = False
        log(f"could not keep the backups: {exc}")

    findings: list[str] = []
    # Checked while the write blocks are still in place.
    now: dict[str, dict] = {}
    for disk in {d.path for d in scan().disks}:
        now.update(_table_entries(disk))
    for node, before in state["protected"].items():
        if now.get(node) != before:
            findings.append(f"partition {node} changed: {before} -> {now.get(node)}")
    if state["request"]["scenario"] == Scenario.ISOLATED.value and state["firmware_entries"] is not None:
        if _firmware_entries() != state["firmware_entries"]:
            findings.append("firmware boot entries changed during an isolated installation")

    findings += _release(state)
    state["verified"] = not findings
    state["findings"] = findings
    save_state(state)
    if findings:
        # The target is unmounted by now: the copy beside the installed system
        # cannot be reached from here. The one in memory can, and is the one to
        # name; it is gone when the computer restarts.
        run_dir = Path(state.get("backup_dir") or STATE_DIR / "backup")
        message = ("the installation finished, but a safety check failed: " + "; ".join(findings)
                   + f".\n\n{backup_note(run_dir)}")
        if kept:
            message += " A second copy is in /var/lib/oboro-installer/backup of the installed system."
        raise InstallError(message)
    return state


def abort() -> list[str]:
    """Undo what can be undone after a failure: unmount and unlock."""
    try:
        state = load_state()
    except InstallError:
        return []
    return _release(state)
