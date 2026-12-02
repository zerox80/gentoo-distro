"""Restore points: a snapshot of the system taken before each update.

The installer puts the system on btrfs in the subvolume ``@`` and user data
in ``@home``. A restore point is a writable snapshot of ``@`` under
``@snapshots``; ``@home`` is not part of it, so going back to a restore point
never touches the user's files. Each restore point gets an entry in the boot
menu and starts with the kernel it was taken with.

Going back is two steps. Starting a restore point from the boot menu only
runs it. ``keep`` then makes it the system for good: the current ``@`` is set
aside under ``@snapshots`` and the restore point becomes the new ``@``.

An encrypted system starts from a /boot partition of its own, which GRUB can
read without the password; the snapshot's /boot is then empty. There each
restore point keeps a copy of the kernel it was taken with under
/boot/oboro-restore/<name>, its boot entry starts that, and keeping it puts
that kernel back in place of the newer ones its modules do not fit.

A system the TPM opens starts from signed unified kernel images, whose
command line (with the subvolume to start) is part of the signature. There a
restore point keeps an image of its own, made when it is taken with the
kernel of that moment and its subvolume (secureboot restore-uki), and its boot
entry chainloads that. Keeping it unpacks the kernel and initramfs again and
has the system's images made anew (secureboot unpack-uki, refresh).

That /boot partition is not encrypted: whoever has the switched-off computer
can put anything there, symbolic links included, and this code runs as root
inside the opened system. So nothing under /boot is followed through a
symbolic link, only regular files are read or copied, a file is written as a
new one and renamed into place, and a file name is used only when it is one
of the few this code knows (``KERNEL_FILE``, ``INITRD_FILE``, ``UKI_PATTERN``).
That holds for GRUB's own menu too: grub-mkconfig is never handed the file on
/boot, which it would write through a link (``make_boot_menu``).
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import stat
import tempfile
import time
from pathlib import Path

SNAPSHOTS = "@snapshots"
PREFIX = "update-"
KEEP = 3
TOP = Path("/run/oboro-updater/top")
MOUNT_OPTIONS = "subvolid=5,nosuid,nodev,noexec"
CMDLINE_FILE = Path("/proc/cmdline")
SUBMENU_ID = "oboro-restore"
# The running system's /boot; on a partition of its own when encrypted.
BOOT = Path("/boot")
RESTORE_DIR = "oboro-restore"
# Where grub-mkconfig writes the boot menu before it is put on /boot: a
# directory of root's own, inside the system.
MENU_WORK = Path("/run/oboro-updater")
# The tool that signs the boot chain and makes unified kernel images, and
# what it was set up with.
SECUREBOOT_TOOL = "/usr/libexec/distro/secureboot"
SECUREBOOT_CONFIG = Path("/etc/oboro/secureboot/config")
# What a file name on /boot may be. Such names go into GRUB's menu, and
# anything else (a space, a quote, "$(") would be GRUB script there.
_VERSION = r"[A-Za-z0-9][A-Za-z0-9._+-]*"
UKI_PATTERN = re.compile(rf"oboro-{_VERSION}\.efi")
KERNEL_FILE = re.compile(rf"(?:kernel|vmlinuz)-{_VERSION}")
INITRD_FILE = re.compile(rf"initramfs-{_VERSION}\.img|initrd\.img-{_VERSION}|intel-uc\.img|amd-uc\.img")
# The names the updater gives restore points; nothing else is one.
RESTORE_NAME = re.compile(rf"{PREFIX}\d{{8}}-\d{{6}}")
# Updater files that describe the moment of the snapshot, not the restore point.
LEFTOVERS = ("var/lib/oboro-updater/state.json",)


class SnapshotError(Exception):
    pass


# --- pure helpers ------------------------------------------------------------

def parse_root(findmnt_line: str) -> dict | None:
    """``findmnt -n -o SOURCE,FSTYPE,UUID /`` -> device, subvolume, type, UUID."""
    fields = findmnt_line.split()
    if len(fields) != 3:
        return None
    match = re.match(r"^(?P<device>[^\[]+)(?:\[(?P<subvol>[^\]]*)\])?$", fields[0])
    if not match:
        return None
    return {
        "device": match["device"],
        "subvol": (match["subvol"] or "").lstrip("/"),
        "fstype": fields[1],
        "uuid": fields[2],
    }


def running_snapshot(root: dict | None) -> str | None:
    """Name of the restore point the system was started from, if any."""
    if root and root["subvol"].startswith(SNAPSHOTS + "/"):
        return root["subvol"].split("/", 1)[1]
    return None


def snapshot_name(when: time.struct_time) -> str:
    return PREFIX + time.strftime("%Y%m%d-%H%M%S", when)


def label(name: str) -> str:
    """'update-20261128-140355' -> '2026-11-28 14:03'."""
    match = re.match(rf"^{PREFIX}(\d{{4}})(\d\d)(\d\d)-(\d\d)(\d\d)\d\d$", name)
    return "{}-{}-{} {}:{}".format(*match.groups()) if match else name


def fstab_for(text: str, subvol: str) -> str:
    """fstab with the root entry pointing at ``subvol``. A system started from
    a snapshot would otherwise be told by its own fstab that it is ``@``."""
    lines = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 4 and not line.lstrip().startswith("#") and fields[1] == "/":
            fields[3] = re.sub(r"subvol=[^,]+", f"subvol={subvol}", fields[3])
            line = "  ".join(fields)
        lines.append(line)
    return "\n".join(lines) + "\n"


def kernel_args(cmdline: str) -> list[str]:
    """The running kernel's arguments, minus the ones that name the root."""
    skip = ("BOOT_IMAGE=", "root=", "rootflags=", "initrd=")
    return [a for a in cmdline.split() if not a.startswith(skip) and a not in ("ro", "rw")]


def boot_files(names: list[str]) -> tuple[str, list[str]] | None:
    """Newest kernel in a /boot listing and the initrds that go with it,
    microcode first."""
    def version_key(name: str):
        return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", name)]

    kernels = sorted((n for n in names if KERNEL_FILE.fullmatch(n) and not n.endswith(".old")),
                     key=version_key)
    if not kernels:
        return None
    kernel = kernels[-1]
    version = kernel.split("-", 1)[1]
    initrds = [n for n in ("intel-uc.img", "amd-uc.img") if n in names]
    for candidate in (f"initramfs-{version}.img", f"initrd.img-{version}"):
        if candidate in names:
            initrds.append(candidate)
            break
    return kernel, initrds


def uki_mode(config: Path | None = None) -> bool:
    """Whether the system starts from unified kernel images (secureboot install --uki)."""
    try:
        text = (config or SECUREBOOT_CONFIG).read_text()
    except OSError:
        return False
    return any(line.strip() == "UKI=yes" for line in text.splitlines())


def uki_file(names: list[str]) -> str | None:
    """The kernel image in a restore point's directory, if there is one."""
    found = sorted(n for n in names if UKI_PATTERN.fullmatch(n))
    return found[-1] if found else None


def custom_cfg(uuid: str, entries: list[dict], args: list[str], boot_uuid: str | None = None) -> str:
    """GRUB's custom.cfg with one boot entry per restore point, newest first.
    ``entries``: {"name", "kernel", "initrds"}, or {"name", "uki"} for a
    signed kernel image that carries its own command line. With ``boot_uuid``
    the kernels are on that /boot partition, under oboro-restore/<name>;
    otherwise in the snapshot itself."""
    lines = ["# Written by the Oboro OS updater; replaced whenever restore points change."]
    if not entries:
        return lines[0] + "\n"
    lines.append(f'submenu "Oboro OS restore points" --unrestricted --id {SUBMENU_ID} {{')
    for entry in entries:
        if boot_uuid:
            base = f"/{RESTORE_DIR}/{entry['name']}"
            modules, search = ["part_gpt", "ext2"], boot_uuid
        else:
            base = f"/{SNAPSHOTS}/{entry['name']}/boot"
            modules, search = ["part_gpt", "btrfs"], uuid
        subvol = f"{SNAPSHOTS}/{entry['name']}"
        lines += [
            # --unrestricted: a boot menu locked against editing (a system
            # the TPM opens) still starts its restore points.
            f'menuentry "Before the update of {label(entry["name"])}" --unrestricted --id oboro-{entry["name"]} {{',
            *(f"    insmod {m}" for m in modules),
            f"    search --no-floppy --fs-uuid --set=root {search}",
            # The menu goes and a line says what is being done while the
            # kernel is read, as for the system's own entries (09_oboro_uki).
            "    clear",
            "    echo 'Loading the restore point ...'",
        ]
        if entry.get("uki"):
            # The image knows its subvolume; nothing is passed to it.
            lines.append(f"    chainloader {base}/{entry['uki']}")
        else:
            lines.append(f"    linux {base}/{entry['kernel']} root=UUID={uuid} ro rootflags=subvol={subvol} "
                         + " ".join(args))
            if entry["initrds"]:
                lines.append("    initrd " + " ".join(f"{base}/{i}" for i in entry["initrds"]))
        lines.append("}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def to_prune(names: list[str], keep: int = KEEP, running: str | None = None) -> list[str]:
    """Restore points beyond the newest ``keep``. The one the system is running
    from is never among them: it cannot be deleted from under itself."""
    ours = sorted(n for n in names if n.startswith(PREFIX))
    doomed = ours[:-keep] if keep else ours
    return [n for n in doomed if n != running]


# --- files on /boot, which anyone can change while the computer is off ---------

def _open_dir(base: Path, relative: str | Path = "", create: bool = False) -> int:
    """A directory under ``base``, opened without following a symbolic link
    on the way. ``base`` itself (the mount point) is trusted. With
    ``create``, missing directories are made. The caller closes it."""
    fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in Path(relative).parts:
            if part in (".", "..", "/"):
                raise OSError(f"{part!r} is not a directory name")
            if create:
                try:
                    os.mkdir(part, 0o755, dir_fd=fd)
                except FileExistsError:
                    pass
            new = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = new
        return fd
    except BaseException:
        os.close(fd)
        raise


def regular_files(directory: Path, base: Path) -> list[str]:
    """The names of the regular files in a directory under ``base``: no
    symbolic links, no directories. Empty where there is no such directory."""
    try:
        fd = _open_dir(base, directory.relative_to(base))
    except (FileNotFoundError, NotADirectoryError):
        return []
    try:
        return sorted(name for name in os.listdir(fd)
                      if stat.S_ISREG(os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode))
    finally:
        os.close(fd)


def _put(directory_fd: int, name: str, write) -> None:
    """A file ``name`` in a directory, written by ``write(fd)`` to a new
    temporary file that is then renamed over it. Renaming replaces a symbolic
    link of that name instead of following it."""
    temporary = f".{name}.{secrets.token_hex(6)}.new"
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600,
                 dir_fd=directory_fd)
    try:
        try:
            write(fd)
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(temporary, name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
    except BaseException:
        try:
            os.unlink(temporary, dir_fd=directory_fd)
        except OSError:
            pass
        raise


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view):]


def write_file(path: Path, data: bytes, base: Path, mode: int = 0o644) -> None:
    """Write ``path`` (under ``base``) as a new file."""
    fd = _open_dir(base, path.parent.relative_to(base))

    def write(out: int) -> None:
        os.fchmod(out, mode)
        _write_all(out, data)
    try:
        _put(fd, path.name, write)
    finally:
        os.close(fd)


def write_text_file(path: Path, text: str, base: Path) -> None:
    """Write ``path`` (under ``base``) as a new file, mode 0644."""
    write_file(path, text.encode(), base)


def make_boot_menu(run, existing_only: bool = False) -> bool:
    """GRUB's menu (/boot/grub/grub.cfg) made anew by grub-mkconfig. True when
    it was written; False where there is none to make: no /boot/grub, or with
    ``existing_only`` no grub.cfg in it. ``run(argv) -> (returncode, output)``.

    grub-mkconfig is never given the file on /boot. It writes its result with
    ``cat > grub.cfg``, which goes through a symbolic link: with a link left
    in that place on the unencrypted /boot, root would write the menu into
    whatever file of the opened system the link names. It writes into a
    directory of root's own instead, and what it made is put on /boot as a
    new file renamed into place, which replaces a link and never follows one.
    A menu that could not be made leaves the one that is there."""
    try:
        directory = _open_dir(BOOT, "grub")
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise SnapshotError(f"{BOOT / 'grub'} is not a directory of its own, the boot menu is not "
                            f"written there: {exc}") from exc
    try:
        if existing_only:
            try:
                os.stat("grub.cfg", dir_fd=directory, follow_symlinks=False)
            except FileNotFoundError:
                return False
    finally:
        os.close(directory)
    work = None
    try:
        MENU_WORK.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="grub-", dir=MENU_WORK))      # mode 0700
        made = work / "grub.cfg"
        code, output = run(["grub-mkconfig", "-o", str(made)])
        if code != 0:
            last = (output.strip().splitlines() or ["no output"])[-1]
            raise SnapshotError(f"grub-mkconfig failed: {last}")
        menu = made.read_bytes()
        if not menu.strip():
            raise SnapshotError("grub-mkconfig made an empty boot menu")
        # Mode 0600, as grub-mkconfig leaves it: it can hold a password's hash.
        write_file(BOOT / "grub/grub.cfg", menu, BOOT, mode=0o600)
    except OSError as exc:
        raise SnapshotError(f"the boot menu could not be written: {exc}") from exc
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
    return True


def copy_regular_file(source: Path, target: Path, base: Path) -> None:
    """Copy a regular file under ``base`` to another place under it, with its
    mode and time. A symbolic link, a device or a directory is refused."""
    source_dir = _open_dir(base, source.parent.relative_to(base))
    try:
        fd_in = os.open(source.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=source_dir)
    finally:
        os.close(source_dir)
    try:
        info = os.fstat(fd_in)
        if not stat.S_ISREG(info.st_mode):
            raise OSError(f"{source} is not a regular file")
        target_dir = _open_dir(base, target.parent.relative_to(base), create=True)

        def write(out: int) -> None:
            os.fchmod(out, stat.S_IMODE(info.st_mode))
            while chunk := os.read(fd_in, 1 << 20):
                _write_all(out, chunk)
            os.utime(out, ns=(info.st_atime_ns, info.st_mtime_ns))
        try:
            _put(target_dir, target.name, write)
        finally:
            os.close(target_dir)
    finally:
        os.close(fd_in)


def remove_tree(path: Path, base: Path) -> None:
    """Remove a directory under ``base`` with what is in it. Where a symbolic
    link stands in its place, only the link goes."""
    try:
        parent = _open_dir(base, path.parent.relative_to(base))
    except OSError:
        return
    try:
        if stat.S_ISLNK(os.stat(path.name, dir_fd=parent, follow_symlinks=False).st_mode):
            os.unlink(path.name, dir_fd=parent)
        else:
            shutil.rmtree(path.name, dir_fd=parent)
    except OSError:
        pass
    finally:
        os.close(parent)


# --- operations (need root) --------------------------------------------------

class Snapshots:
    def __init__(self, run):
        """``run(argv) -> (returncode, output)``."""
        self.run = run

    def _do(self, argv) -> str:
        code, output = self.run([str(a) for a in argv])
        if code != 0:
            raise SnapshotError(f"{argv[0]} failed: {output.strip().splitlines()[-1:] or ['']}")
        return output

    def _delete(self, path: Path) -> None:
        """Remove a subvolume that is no longer needed. systemd creates
        subvolumes of its own inside a running system (/var/lib/machines), so
        the removal has to include nested ones. Failing to clean up is not a
        reason to fail an update."""
        self.run(["btrfs", "subvolume", "delete", "--recursive", str(path)])

    def root(self) -> dict | None:
        code, output = self.run(["findmnt", "-n", "-o", "SOURCE,FSTYPE,UUID", "/"])
        root = parse_root(output.strip()) if code == 0 else None
        return root if root and root["fstype"] == "btrfs" else None

    def _mount_top(self, root: dict) -> Path:
        TOP.mkdir(parents=True, exist_ok=True)
        if not TOP.is_mount():
            # The top level holds complete copies of older systems, setuid
            # programs included. It is only ever looked at and edited here, so
            # nobody may run anything from it while it is mounted.
            self._do(["mount", "-o", MOUNT_OPTIONS, root["device"], TOP])
        return TOP

    def _unmount_top(self) -> None:
        if TOP.is_mount():
            self.run(["umount", str(TOP)])

    def boot_partition(self) -> dict | None:
        """The /boot partition of an encrypted system: {"device", "uuid"}. None
        where /boot is part of the system's own subvolume."""
        code, output = self.run(["findmnt", "-n", "-o", "SOURCE,FSTYPE,UUID", "--mountpoint", str(BOOT)])
        fields = output.split()
        if code != 0 or len(fields) != 3 or fields[1] == "btrfs":
            return None
        return {"device": fields[0], "uuid": fields[2]}

    def _copy_kernel(self, name: str) -> None:
        """Keep the kernel the restore point was taken with on /boot, where
        GRUB reads it without the disk's password. With unified kernel images:
        an image of its own, made for the restore point's subvolume."""
        if uki_mode():
            self._do([SECUREBOOT_TOOL, "restore-uki", name, f"{SNAPSHOTS}/{name}"])
            return
        files = boot_files(regular_files(BOOT, BOOT))
        if not files:
            raise SnapshotError("there is no kernel in /boot to keep with the restore point")
        kernel, initrds = files
        for file in (kernel, *initrds):
            copy_regular_file(BOOT / file, BOOT / RESTORE_DIR / name / file, BOOT)

    def _drop_kernel(self, name: str) -> None:
        if RESTORE_NAME.fullmatch(name):
            remove_tree(BOOT / RESTORE_DIR / name, BOOT)

    def _put_kernel_back(self, top: Path, name: str) -> None:
        """After keeping a restore point on an encrypted system: its kernel goes
        back into /boot, kernels whose modules the kept system does not have
        go, and the boot menu is made again."""
        source = BOOT / RESTORE_DIR / name
        uki = uki_mode()
        for file in regular_files(source, BOOT) if RESTORE_NAME.fullmatch(name) else []:
            if uki:
                # Only its image, which the tool takes only with this
                # computer's signature on it: its kernel and initramfs go into
                # the system, whose images are made anew below with its own
                # command line. Nothing else there is wanted, images are never
                # made from /boot.
                if UKI_PATTERN.fullmatch(file):
                    self._do([SECUREBOOT_TOOL, "unpack-uki", source / file])
            elif KERNEL_FILE.fullmatch(file) or INITRD_FILE.fullmatch(file):
                copy_regular_file(source / file, BOOT / file, BOOT)
        modules = top / "@/lib/modules"
        present = {p.name for p in modules.iterdir()} if modules.is_dir() else set()
        # Kernels whose modules the kept system does not have, and their
        # initramfs. Unlinked, never followed: a link goes, not what it names.
        for file in os.listdir(BOOT):
            match = re.fullmatch(r"(?:kernel|vmlinuz)-(.+)|initramfs-(.+)\.img|initrd\.img-(.+)", file)
            version = next((v for v in match.groups() if v is not None), None) if match else None
            if version and not file.endswith(".old") and version not in present:
                try:
                    (BOOT / file).unlink(missing_ok=True)
                except OSError:
                    pass                    # a directory of that name, say: not ours to remove
        if uki:
            # All of them anew: an image newer than what the kept system has
            # may come from the system it replaces.
            self._do([SECUREBOOT_TOOL, "refresh", "--all"])
        make_boot_menu(self.run)

    def _names(self, top: Path) -> list[str]:
        directory = top / SNAPSHOTS
        return sorted(p.name for p in directory.iterdir()) if directory.is_dir() else []

    def _write_menu(self, top: Path, root: dict) -> None:
        # A full or failing disk is exactly when this goes wrong. It has to come
        # out as a SnapshotError: the callers decide what that means for the
        # update, and an OSError would pass them all and end the run half done.
        try:
            partition = self.boot_partition()
            uki = uki_mode() and partition is not None
            entries = []
            for name in sorted((n for n in self._names(top) if RESTORE_NAME.fullmatch(n)), reverse=True):
                if partition:
                    names = regular_files(BOOT / RESTORE_DIR / name, BOOT)
                else:
                    boot = top / SNAPSHOTS / name / "boot"
                    names = [p.name for p in boot.iterdir()] if boot.is_dir() else []
                if uki:
                    # Only an image made for the restore point: a bare kernel
                    # kept from before cannot start any more.
                    image = uki_file(names)
                    if image:
                        entries.append({"name": name, "uki": image})
                    continue
                files = boot_files(names) if names else None
                if files:
                    entries.append({"name": name, "kernel": files[0], "initrds": files[1]})
            args = kernel_args(CMDLINE_FILE.read_text())
            text = custom_cfg(root["uuid"], entries, args, boot_uuid=partition["uuid"] if partition else None)
            # As a new file, renamed into place: never through a link someone
            # left there (to the secureboot tool's configuration, say).
            base = BOOT if partition else top / "@/boot"
            if (base / "grub").is_dir():
                write_text_file(base / "grub/custom.cfg", text, base)
        except OSError as exc:
            raise SnapshotError(f"the boot menu entries could not be written: {exc}") from exc

    def exists(self, name: str) -> bool:
        root = self.root()
        if root is None:
            return False
        try:
            return (self._mount_top(root) / SNAPSHOTS / name).is_dir()
        finally:
            self._unmount_top()

    def create(self, name: str) -> bool:
        """Snapshot the running system. Returns False where that is not
        possible (root is not btrfs); the update then goes ahead without.
        Old restore points are not removed here, see ``prune``."""
        root = self.root()
        if root is None or not root["subvol"]:
            return False
        if running_snapshot(root):
            raise SnapshotError("a restore point is running; it is not the system to snapshot")
        try:
            top = self._mount_top(root)
            if not (top / SNAPSHOTS).is_dir():
                self._do(["btrfs", "subvolume", "create", top / SNAPSHOTS])
            target = top / SNAPSHOTS / name
            if not target.is_dir():
                self._do(["btrfs", "subvolume", "snapshot", top / root["subvol"], target])
                try:
                    fstab = target / "etc/fstab"
                    fstab.write_text(fstab_for(fstab.read_text(), f"{SNAPSHOTS}/{name}"))
                    # The snapshot is taken while an update is under way and would
                    # carry the note that says so. Started from the boot menu, the
                    # restore point must not try to finish that update.
                    for leftover in LEFTOVERS:
                        (target / leftover).unlink(missing_ok=True)
                    if self.boot_partition():
                        self._copy_kernel(name)
                except (OSError, SnapshotError) as exc:
                    # Never leave a restore point that would boot with the wrong
                    # fstab, or that has no kernel to start.
                    self._delete(target)
                    self._drop_kernel(name)
                    if isinstance(exc, SnapshotError):
                        raise
                    raise SnapshotError(f"the restore point could not be prepared: {exc}") from exc
            self._write_menu(top, root)
            self._do(["sync"])
        finally:
            self._unmount_top()
        return True

    def prune(self) -> None:
        """Remove restore points beyond the newest few. Done once an update is
        really going ahead, so that attempts that fail early cost nothing."""
        root = self.root()
        if root is None:
            return
        try:
            top = self._mount_top(root)
            for old in to_prune(self._names(top), running=running_snapshot(root)):
                self._delete(top / SNAPSHOTS / old)
                self._drop_kernel(old)
            self._write_menu(top, root)
        finally:
            self._unmount_top()

    def discard(self, name: str) -> None:
        """Remove one restore point, for an update that stopped before it
        changed anything."""
        if not name.startswith(PREFIX):
            raise SnapshotError(f"{name} is not a restore point")
        root = self.root()
        if root is None:
            return
        if running_snapshot(root) == name:
            raise SnapshotError("the restore point that is running cannot be removed")
        try:
            top = self._mount_top(root)
            if (top / SNAPSHOTS / name).is_dir():
                self._delete(top / SNAPSHOTS / name)
                self._drop_kernel(name)
                self._write_menu(top, root)
        finally:
            self._unmount_top()

    def keep(self, name: str | None = None) -> str:
        """Make a restore point the permanent system. Without a name: the one
        the system is running from. Takes effect at the next start.

        The replacement is built next to ``@`` first. ``@`` is only moved once
        it is complete, and put back if anything goes wrong after that: GRUB
        and the boot menu live in ``@``, so a machine without one cannot start.
        """
        root = self.root()
        if root is None:
            raise SnapshotError("the system is not on btrfs")
        name = name or running_snapshot(root)
        if not name:
            raise SnapshotError("no restore point was named and none is running")
        # Kernel images are made from the kernels and initramfs of the system
        # that runs (never from /boot): only a restore point that is running
        # has its own at hand.
        if uki_mode() and self.boot_partition() and name != running_snapshot(root):
            raise SnapshotError("on this system a restore point is kept from itself: start it "
                                "from the boot menu and keep it there")
        try:
            top = self._mount_top(root)
            source = top / SNAPSHOTS / name
            if not source.is_dir():
                raise SnapshotError(f"there is no restore point {name}")
            current, new = top / "@", top / "@.new"
            if new.exists():
                self._delete(new)           # left by an attempt that was cut off
            try:
                self._do(["btrfs", "subvolume", "snapshot", source, new])
                fstab = new / "etc/fstab"
                fstab.write_text(fstab_for(fstab.read_text(), "@"))
            except (SnapshotError, OSError) as exc:
                if new.exists():
                    self._delete(new)
                if isinstance(exc, SnapshotError):
                    raise
                raise SnapshotError(f"the new system could not be prepared: {exc}") from exc

            replaced = None
            if current.exists():
                replaced = top / SNAPSHOTS / ("replaced-" + time.strftime("%Y%m%d-%H%M%S"))
                try:
                    current.rename(replaced)
                except OSError as exc:
                    self._delete(new)
                    raise SnapshotError(f"the system could not be set aside: {exc}") from exc
            try:
                new.rename(current)
            except OSError as exc:
                if replaced is not None:
                    try:
                        replaced.rename(current)
                    except OSError as back:
                        raise SnapshotError(f"the system is at {replaced}, not at {current}: {back}") from back
                self._delete(new)
                raise SnapshotError(f"the restore point could not be put in place: {exc}") from exc

            # Done. What follows is housekeeping; a failure here must not be
            # reported as if keeping had failed.
            try:
                if replaced is not None:
                    # Only the system just set aside is kept; older ones go.
                    for old in self._names(top):
                        if old.startswith("replaced-") and old != replaced.name:
                            self._delete(top / SNAPSHOTS / old)
                if self.boot_partition():
                    self._put_kernel_back(top, name)
                self._write_menu(top, root)
                self.clear_boot_once(top)
                self._do(["sync"])
            except (OSError, SnapshotError):
                pass
        finally:
            self._unmount_top()
        return name

    def clear_boot_once(self, top: Path | None = None) -> None:
        """Forget a one-time boot choice. GRUB cannot write to btrfs, so a
        "start this entry once" would otherwise be used at every start."""
        root = self.root()
        if root is None:
            return
        mounted_here = top is None
        try:
            top = top or self._mount_top(root)
            env = BOOT / "grub/grubenv" if self.boot_partition() else top / "@/boot/grub/grubenv"
            # grub-editenv writes through a link; a link is left alone.
            if env.is_file() and not env.is_symlink() and not env.parent.is_symlink() \
                    and b"next_entry=" in env.read_bytes():
                self.run(["grub-editenv", str(env), "unset", "next_entry"])
        finally:
            if mounted_here:
                self._unmount_top()

    def boot_once(self, name: str) -> None:
        """Start a restore point at the next boot (and only that one)."""
        self._do(["grub-reboot", f"{SUBMENU_ID}>oboro-{name}"])
