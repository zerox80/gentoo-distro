"""What gets partitioned, as data.

Pure functions: an :class:`InstallRequest` and an inventory go in, the list of
partitioning commands and the matching :class:`Operation` list come out. The
operations are what ``diskguard.check_operations`` judges before anything runs.

New partitions are found again by their GPT partition name, so nothing here
has to guess whether the kernel will call them ``sdb1`` or ``nvme0n1p1``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from diskguard import Firmware, InstallRequest, Inventory, Operation, OpKind, Scenario

ESP_SIZE_MIB = 1024
MIN_ROOT_BYTES = 16 * 1024**3
# An encrypted system starts from a /boot of its own, outside the encrypted
# volume: GRUB reads the keyboard through the firmware, which knows only the
# US layout, so the password is asked for once, by the initramfs, with the
# layout the system was installed with. Room for the running kernel, the one
# before it and those of three restore points, each with its initramfs.
BOOT_SIZE_MIB = 2048

# GPT type codes as sfdisk/sgdisk understand them.
SFDISK_ESP = "U"
SFDISK_BIOS_BOOT = "21686148-6449-6E6F-744E-656564454649"
SFDISK_LINUX_ROOT = "4F68BCE3-E8CD-4DB1-96E7-FBCAF984B709"
SGDISK_LINUX_ROOT = "8304"
SGDISK_ESP = "ef00"
SFDISK_LINUX_FS = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
SGDISK_LINUX_FS = "8300"


class LayoutError(Exception):
    """The request cannot be turned into a partition layout."""


@dataclass(frozen=True)
class Labels:
    """GPT partition names of this installation; ``token`` makes them unique."""

    token: str

    @property
    def esp(self) -> str:
        return f"oboro-esp-{self.token}"

    @property
    def root(self) -> str:
        return f"oboro-root-{self.token}"

    @property
    def bios(self) -> str:
        return f"oboro-bios-{self.token}"

    @property
    def boot(self) -> str:
        return f"oboro-boot-{self.token}"


@dataclass(frozen=True)
class Layout:
    # Commands that change the partition table, in order. ``stdin`` is fed to
    # the command when present (sfdisk scripts).
    commands: tuple[tuple[tuple[str, ...], str | None], ...]
    operations: tuple[Operation, ...]
    labels: Labels
    # An existing ESP that is reused (alongside), or None when one is created.
    reuse_esp: str | None = None
    # An existing partition that becomes the root file system (alongside).
    reuse_root: str | None = None
    creates_esp: bool = False
    notes: tuple[str, ...] = field(default=())
    # Encrypted: a /boot partition of its own is made (found by labels.boot),
    # and the root partition holds a LUKS volume.
    encrypt: bool = False
    # Made room by shrinking a partition: (partition, file system, new size in
    # bytes). The engine shrinks the file system first; the commands then
    # shorten the partition and make the new ones behind it.
    shrink: tuple[str, str, int] | None = None


@dataclass(frozen=True)
class Shrink:
    """A partition to shrink: where it is and how big it becomes."""
    partition: str
    number: int
    first: int          # first sector
    last: int           # last sector
    new_size: int       # bytes, a multiple of 1 MiB
    fstype: str


def plan_layout(
    inv: Inventory,
    req: InstallRequest,
    labels: Labels,
    *,
    root_partition: str | None = None,
    largest_free_bytes: int | None = None,
    encrypt: bool = False,
    root_region: tuple[int, int, int] | None = None,
    shrink: Shrink | None = None,
) -> Layout:
    """Partition layout for the request.

    ``root_partition`` selects "replace this partition" in an alongside
    installation; without it the largest free region of the disk is used, and
    ``largest_free_bytes`` must say how big that region is.

    ``encrypt`` adds a /boot partition in front of the root partition. To
    replace a partition then, it is deleted and the two are made in its place:
    ``root_region`` is its (number, first sector, last sector).

    ``shrink`` makes room by shortening a partition: it keeps its start, its
    number, type and identifier, and the new partitions fill what it gave up.
    """
    target = inv.disk(req.target_disk)
    if target is None:
        raise LayoutError(f"{req.target_disk} is not a disk")
    uefi = req.firmware is Firmware.UEFI

    if req.scenario in (Scenario.WHOLE_DISK, Scenario.ISOLATED):
        lines = ["label: gpt"]
        if uefi:
            lines.append(f'size={ESP_SIZE_MIB}MiB, type={SFDISK_ESP}, name="{labels.esp}"')
        else:
            lines.append(f'size=1MiB, type={SFDISK_BIOS_BOOT}, name="{labels.bios}"')
        if encrypt:
            lines.append(f'size={BOOT_SIZE_MIB}MiB, type={SFDISK_LINUX_FS}, name="{labels.boot}"')
        lines.append(f'type={SFDISK_LINUX_ROOT}, name="{labels.root}"')
        script = "\n".join(lines) + "\n"
        command = ("sfdisk", "--wipe", "always", "--wipe-partitions", "always", target.path)
        ops = [Operation(OpKind.NEW_TABLE, target.path), Operation(OpKind.CREATE, target.path)]
        if not uefi:
            ops.append(Operation(OpKind.BOOT_CODE, target.path))
        elif req.scenario is Scenario.WHOLE_DISK:
            ops.append(Operation(OpKind.NVRAM))
        return Layout(
            commands=((command, script),),
            operations=tuple(ops),
            labels=labels,
            creates_esp=uefi,
            encrypt=encrypt,
        )

    # --- alongside ---------------------------------------------------------
    if not uefi:
        raise LayoutError("an installation alongside other systems needs UEFI")
    esps = target.esps
    if len(esps) > 1:
        raise LayoutError(f"{target.path} has more than one EFI system partition")
    reuse_esp = esps[0].path if esps else None

    commands: list[tuple[tuple[str, ...], str | None]] = []
    ops: list[Operation] = []
    notes: list[str] = []

    boot_bytes = BOOT_SIZE_MIB * 1024**2 if encrypt else 0
    if shrink is not None:
        return _shrink_layout(inv, req, labels, target, reuse_esp, shrink, encrypt)
    if root_partition is not None:
        part = inv.partition(root_partition)
        if part is None or part.disk != target.path:
            raise LayoutError(f"{root_partition} is not a partition of {target.path}")
        if root_partition not in req.replace_partitions:
            raise LayoutError(f"{root_partition} was not released for replacement")
        if part.size < MIN_ROOT_BYTES + boot_bytes:
            raise LayoutError(f"{root_partition} is smaller than {MIN_ROOT_BYTES + boot_bytes} bytes")
        if reuse_esp is None:
            raise LayoutError(f"{target.path} has no EFI system partition to boot from")
        if not encrypt:
            ops.append(Operation(OpKind.FORMAT, root_partition))
            reuse_root = root_partition
        else:
            # /boot and the encrypted root take the partition's place, between
            # the same two sectors: everything around it stays where it is.
            if target.table != "gpt":
                raise LayoutError(
                    f"{target.path} uses a {target.table_label} partition table; an encrypted "
                    "system in place of a partition needs GPT")
            if root_region is None:
                raise LayoutError(f"the position of {root_partition} is unknown")
            number, first, last = root_region
            sectors = BOOT_SIZE_MIB * 1024**2 // 512
            commands.append(((
                "sgdisk",
                f"--delete={number}",
                f"--new={number}:{first}:{first + sectors - 1}",
                f"--typecode={number}:{SGDISK_LINUX_FS}",
                f"--change-name={number}:{labels.boot}",
                f"--new=0:{first + sectors}:{last}",
                f"--typecode=0:{SGDISK_LINUX_ROOT}",
                f"--change-name=0:{labels.root}",
                target.path,
            ), None))
            ops += [Operation(OpKind.DELETE, root_partition), Operation(OpKind.CREATE, target.path)]
            reuse_root = None
    else:
        needed = MIN_ROOT_BYTES + boot_bytes + (0 if reuse_esp else ESP_SIZE_MIB * 1024**2)
        if largest_free_bytes is None or largest_free_bytes < needed:
            raise LayoutError(
                f"{target.path} has no free region of at least {needed} bytes; "
                "shrink a partition first (a BitLocker volume from inside Windows)"
            )
        if target.table != "gpt":
            # sgdisk would only change the table in memory and not save it.
            raise LayoutError(
                f"{target.path} uses a {target.table_label} partition table; installing "
                "next to what is there needs GPT, and the installer never converts one"
            )
        sgdisk: list[str] = ["sgdisk"]
        if reuse_esp is None:
            sgdisk += [
                f"--new=0:0:+{ESP_SIZE_MIB}M",
                f"--typecode=0:{SGDISK_ESP}",
                f"--change-name=0:{labels.esp}",
            ]
            notes.append("the disk had no EFI system partition; one is created")
        if encrypt:
            sgdisk += [
                f"--new=0:0:+{BOOT_SIZE_MIB}M",
                f"--typecode=0:{SGDISK_LINUX_FS}",
                f"--change-name=0:{labels.boot}",
            ]
        sgdisk += [
            "--largest-new=0",
            f"--typecode=0:{SGDISK_LINUX_ROOT}",
            f"--change-name=0:{labels.root}",
            target.path,
        ]
        commands.append((tuple(sgdisk), None))
        ops.append(Operation(OpKind.CREATE, target.path))
        reuse_root = None

    if reuse_esp is not None:
        ops.append(Operation(OpKind.WRITE_FILES, reuse_esp))
    ops.append(Operation(OpKind.NVRAM))
    return Layout(
        commands=tuple(commands),
        operations=tuple(ops),
        labels=labels,
        reuse_esp=reuse_esp,
        reuse_root=reuse_root,
        creates_esp=reuse_esp is None,
        notes=tuple(notes),
        encrypt=encrypt,
    )


SECTOR = 512
ALIGN = 2048                # sectors: 1 MiB


def _shrink_layout(inv: Inventory, req: InstallRequest, labels: Labels, target, reuse_esp: str | None,
                   shrink: Shrink, encrypt: bool) -> Layout:
    part = inv.partition(shrink.partition)
    if part is None or part.disk != target.path:
        raise LayoutError(f"{shrink.partition} is not a partition of {target.path}")
    if shrink.partition not in req.shrink_partitions:
        raise LayoutError(f"{shrink.partition} was not released for shrinking")
    if target.table != "gpt":
        raise LayoutError(f"{target.path} uses a {target.table_label} partition table; "
                          "making room on it needs GPT")
    if shrink.new_size % (ALIGN * SECTOR) or shrink.new_size <= 0:
        raise LayoutError(f"{shrink.new_size} is not a whole number of MiB")
    new_last = shrink.first + shrink.new_size // SECTOR - 1
    if new_last >= shrink.last:
        raise LayoutError(f"{shrink.partition} would not get smaller")
    cursor = -(-(new_last + 1) // ALIGN) * ALIGN
    pieces: list[tuple[int, str, str]] = []           # (sectors, typecode, name)
    if reuse_esp is None:
        pieces.append((ESP_SIZE_MIB * 1024**2 // SECTOR, SGDISK_ESP, labels.esp))
    if encrypt:
        pieces.append((BOOT_SIZE_MIB * 1024**2 // SECTOR, SGDISK_LINUX_FS, labels.boot))
    room = (shrink.last - cursor + 1) * SECTOR
    needed = MIN_ROOT_BYTES + sum(n for n, _, _ in pieces) * SECTOR
    if room < needed:
        raise LayoutError(f"shrinking {shrink.partition} leaves {room} bytes; {needed} are needed")

    sgdisk: list[str] = ["sgdisk"]
    for sectors, typecode, name in pieces:
        sgdisk += [f"--new=0:{cursor}:{cursor + sectors - 1}", f"--typecode=0:{typecode}",
                   f"--change-name=0:{name}"]
        cursor += sectors
    sgdisk += [f"--new=0:{cursor}:{shrink.last}", f"--typecode=0:{SGDISK_LINUX_ROOT}",
               f"--change-name=0:{labels.root}", target.path]
    commands = (
        # Only the size changes: start, type, identifier and name stay.
        (("sfdisk", "--no-reread", "--no-tell-kernel", "-N", str(shrink.number), target.path),
         f",{shrink.new_size // SECTOR}\n"),
        (tuple(sgdisk), None),
    )
    ops = [Operation(OpKind.RESIZE, shrink.partition), Operation(OpKind.CREATE, target.path)]
    if reuse_esp is not None:
        ops.append(Operation(OpKind.WRITE_FILES, reuse_esp))
    ops.append(Operation(OpKind.NVRAM))
    return Layout(
        commands=commands,
        operations=tuple(ops),
        labels=labels,
        reuse_esp=reuse_esp,
        creates_esp=reuse_esp is None,
        encrypt=encrypt,
        shrink=(shrink.partition, shrink.fstype, shrink.new_size),
        notes=(f"{shrink.partition} is shrunk to {shrink.new_size} bytes",),
    )
