"""What gets partitioned, as data.

Pure functions: an :class:`InstallRequest` and an inventory go in, the list of
partitioning commands and the matching :class:`Operation` list come out. The
operations are what ``diskguard.check_operations`` judges before anything runs.

New partitions are found again by their GPT partition name, so nothing here
has to guess whether the kernel will call them ``sdb1`` or ``nvme0n1p1``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from diskguard import Firmware, InstallRequest, Inventory, Operation, OpKind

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

MIB = 1024**2
SECTOR = 512
ALIGN = 2048                # sectors: 1 MiB
# What a partition table takes from a disk that is erased: the first MiB
# (protective MBR, GPT header and entries, alignment) and the backup GPT at
# the end, rounded up to a MiB.
TABLE_OVERHEAD = 2 * MIB


class LayoutError(Exception):
    """The request cannot be turned into a partition layout."""


def whole_disk_max(disk_size: int) -> int:
    """The most the new system can take of a disk that is erased."""
    return (disk_size - TABLE_OVERHEAD) // MIB * MIB


def align_up(sector: int) -> int:
    return -(-sector // ALIGN) * ALIGN


def free_region_max(first: int, last: int) -> int:
    """The most the new system can take of a free region (sectors, both
    inclusive): from its first MiB boundary to its end, in whole MiB."""
    return max(0, (last - align_up(first) + 1) * SECTOR) // MIB * MIB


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
    oboro_size: int | None = None,
    free_region: tuple[int, int] | None = None,
) -> Layout:
    """Partition layout for the request.

    ``root_partition`` selects "replace this partition" next to what is
    there; without it the largest free region of the disk is used, and
    ``largest_free_bytes`` must say how big that region is.

    ``encrypt`` adds a /boot partition in front of the root partition. To
    replace a partition then, it is deleted and the two are made in its place:
    ``root_region`` is its (number, first sector, last sector). The same is
    done for an external disk without an EFI system partition: one is made in
    the partition's place as well.

    ``shrink`` makes room by shortening a partition: it keeps its start, its
    number, type and identifier, and the new partitions fill what it gave up.

    ``oboro_size`` is how much the new system takes in all (its ESP when it
    makes one, /boot, the root), in bytes, when the user picked less than the
    whole disk or the whole free region; the rest stays unallocated. Into free
    space it needs ``free_region``: the (first, last) sector of that region.
    """
    target = inv.disk(req.target_disk)
    if target is None:
        raise LayoutError(f"{req.target_disk} is not a disk")
    uefi = req.firmware is Firmware.UEFI
    if oboro_size is not None and (oboro_size <= 0 or oboro_size % MIB):
        raise LayoutError(f"{oboro_size} is not a whole number of MiB")

    if req.scenario.erases_target:
        lines = ["label: gpt"]
        if uefi:
            lines.append(f'size={ESP_SIZE_MIB}MiB, type={SFDISK_ESP}, name="{labels.esp}"')
            used_mib = ESP_SIZE_MIB
        else:
            lines.append(f'size=1MiB, type={SFDISK_BIOS_BOOT}, name="{labels.bios}"')
            used_mib = 1
        if encrypt:
            lines.append(f'size={BOOT_SIZE_MIB}MiB, type={SFDISK_LINUX_FS}, name="{labels.boot}"')
            used_mib += BOOT_SIZE_MIB
        notes: list[str] = []
        if oboro_size is None:
            lines.append(f'type={SFDISK_LINUX_ROOT}, name="{labels.root}"')
        else:
            root_mib = oboro_size // MIB - used_mib
            if root_mib * MIB < MIN_ROOT_BYTES:
                raise LayoutError(f"{oboro_size} bytes leave less than {MIN_ROOT_BYTES} for the root")
            if oboro_size > whole_disk_max(target.size):
                raise LayoutError(f"{oboro_size} bytes do not fit on {target.path}")
            lines.append(f'size={root_mib}MiB, type={SFDISK_LINUX_ROOT}, name="{labels.root}"')
            notes.append(f"the new system takes {oboro_size} bytes; the rest stays unallocated")
        script = "\n".join(lines) + "\n"
        command = ("sfdisk", "--wipe", "always", "--wipe-partitions", "always", target.path)
        ops = [Operation(OpKind.NEW_TABLE, target.path), Operation(OpKind.CREATE, target.path)]
        if not uefi:
            ops.append(Operation(OpKind.BOOT_CODE, target.path))
        elif not req.scenario.isolated:
            ops.append(Operation(OpKind.NVRAM))
        return Layout(
            commands=((command, script),),
            operations=tuple(ops),
            labels=labels,
            creates_esp=uefi,
            encrypt=encrypt,
            notes=tuple(notes),
        )

    # --- next to what is there: alongside, or on an external disk ----------
    if not uefi:
        raise LayoutError("an installation alongside other systems needs UEFI")
    esps = target.esps
    if len(esps) > 1:
        raise LayoutError(f"{target.path} has more than one EFI system partition")
    reuse_esp = esps[0].path if esps else None

    commands: list[tuple[tuple[str, ...], str | None]] = []
    ops: list[Operation] = []
    notes = []

    boot_bytes = BOOT_SIZE_MIB * MIB if encrypt else 0
    esp_bytes = 0 if reuse_esp else ESP_SIZE_MIB * MIB
    if shrink is not None:
        return _shrink_layout(inv, req, labels, target, reuse_esp, shrink, encrypt)
    if root_partition is not None:
        part = inv.partition(root_partition)
        if part is None or part.disk != target.path:
            raise LayoutError(f"{root_partition} is not a partition of {target.path}")
        if root_partition not in req.replace_partitions:
            raise LayoutError(f"{root_partition} was not released for replacement")
        if reuse_esp is None and not req.scenario.isolated:
            # Next to an internal system its ESP is shared; a second one is never made.
            raise LayoutError(f"{target.path} has no EFI system partition to boot from")
        if part.size < MIN_ROOT_BYTES + boot_bytes + esp_bytes:
            raise LayoutError(
                f"{root_partition} is smaller than {MIN_ROOT_BYTES + boot_bytes + esp_bytes} bytes")
        if not encrypt and reuse_esp is not None:
            ops.append(Operation(OpKind.FORMAT, root_partition))
            reuse_root = root_partition
        else:
            # The ESP an external disk lacks, /boot and the encrypted root take
            # the partition's place, between the same two sectors: everything
            # around it stays where it is.
            if target.table != "gpt":
                what = "an encrypted system" if encrypt else "an EFI system partition"
                raise LayoutError(
                    f"{target.path} uses a {target.table_label} partition table; {what} "
                    "in place of a partition needs GPT")
            if root_region is None:
                raise LayoutError(f"the position of {root_partition} is unknown")
            number, first, last = root_region
            pieces: list[tuple[int, str, str]] = []           # (sectors, typecode, name)
            if reuse_esp is None:
                pieces.append((ESP_SIZE_MIB * MIB // SECTOR, SGDISK_ESP, labels.esp))
                notes.append(f"the disk had no EFI system partition; one is made in place of "
                             f"{root_partition}")
            if encrypt:
                pieces.append((BOOT_SIZE_MIB * MIB // SECTOR, SGDISK_LINUX_FS, labels.boot))
            sgdisk = ["sgdisk", f"--delete={number}"]
            cursor = first
            for index, (sectors, typecode, name) in enumerate(pieces):
                # The first piece keeps the number of the partition it replaces.
                slot = number if index == 0 else 0
                sgdisk += [f"--new={slot}:{cursor}:{cursor + sectors - 1}",
                           f"--typecode={slot}:{typecode}", f"--change-name={slot}:{name}"]
                cursor += sectors
            sgdisk += [f"--new=0:{cursor}:{last}", f"--typecode=0:{SGDISK_LINUX_ROOT}",
                       f"--change-name=0:{labels.root}", target.path]
            commands.append((tuple(sgdisk), None))
            ops += [Operation(OpKind.DELETE, root_partition), Operation(OpKind.CREATE, target.path)]
            reuse_root = None
    else:
        needed = MIN_ROOT_BYTES + boot_bytes + esp_bytes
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
        if reuse_esp is None:
            notes.append("the disk had no EFI system partition; one is created")
        sgdisk = ["sgdisk"]
        if oboro_size is None:
            if reuse_esp is None:
                sgdisk += [
                    f"--new=0:0:+{ESP_SIZE_MIB}M",
                    f"--typecode=0:{SGDISK_ESP}",
                    f"--change-name=0:{labels.esp}",
                ]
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
        else:
            # The front part of the free region, at sectors worked out here:
            # the rest of the region stays free.
            if free_region is None:
                raise LayoutError(f"the position of the free space on {target.path} is unknown")
            if oboro_size < needed:
                raise LayoutError(f"{oboro_size} bytes are less than the {needed} the system needs")
            if oboro_size > free_region_max(*free_region):
                raise LayoutError(f"{oboro_size} bytes do not fit into the free space of {target.path}")
            cursor = align_up(free_region[0])
            end = cursor + oboro_size // SECTOR - 1
            if reuse_esp is None:
                sectors = ESP_SIZE_MIB * MIB // SECTOR
                sgdisk += [f"--new=0:{cursor}:{cursor + sectors - 1}", f"--typecode=0:{SGDISK_ESP}",
                           f"--change-name=0:{labels.esp}"]
                cursor += sectors
            if encrypt:
                sectors = BOOT_SIZE_MIB * MIB // SECTOR
                sgdisk += [f"--new=0:{cursor}:{cursor + sectors - 1}",
                           f"--typecode=0:{SGDISK_LINUX_FS}", f"--change-name=0:{labels.boot}"]
                cursor += sectors
            sgdisk += [f"--new=0:{cursor}:{end}", f"--typecode=0:{SGDISK_LINUX_ROOT}",
                       f"--change-name=0:{labels.root}", target.path]
            notes.append(f"the new system takes {oboro_size} bytes; the rest stays unallocated")
        commands.append((tuple(sgdisk), None))
        ops.append(Operation(OpKind.CREATE, target.path))
        reuse_root = None

    if reuse_esp is not None:
        ops.append(Operation(OpKind.WRITE_FILES, reuse_esp))
    if not req.scenario.isolated:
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
    cursor = align_up(new_last + 1)
    pieces: list[tuple[int, str, str]] = []           # (sectors, typecode, name)
    if reuse_esp is None:
        pieces.append((ESP_SIZE_MIB * MIB // SECTOR, SGDISK_ESP, labels.esp))
    if encrypt:
        pieces.append((BOOT_SIZE_MIB * MIB // SECTOR, SGDISK_LINUX_FS, labels.boot))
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
    if not req.scenario.isolated:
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
