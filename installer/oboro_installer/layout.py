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

# GPT type codes as sfdisk/sgdisk understand them.
SFDISK_ESP = "U"
SFDISK_BIOS_BOOT = "21686148-6449-6E6F-744E-656564454649"
SFDISK_LINUX_ROOT = "4F68BCE3-E8CD-4DB1-96E7-FBCAF984B709"
SGDISK_LINUX_ROOT = "8304"
SGDISK_ESP = "ef00"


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


def plan_layout(
    inv: Inventory,
    req: InstallRequest,
    labels: Labels,
    *,
    root_partition: str | None = None,
    largest_free_bytes: int | None = None,
) -> Layout:
    """Partition layout for the request.

    ``root_partition`` selects "replace this partition" in an alongside
    installation; without it the largest free region of the disk is used, and
    ``largest_free_bytes`` must say how big that region is.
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

    if root_partition is not None:
        part = inv.partition(root_partition)
        if part is None or part.disk != target.path:
            raise LayoutError(f"{root_partition} is not a partition of {target.path}")
        if root_partition not in req.replace_partitions:
            raise LayoutError(f"{root_partition} was not released for replacement")
        if part.size < MIN_ROOT_BYTES:
            raise LayoutError(f"{root_partition} is smaller than {MIN_ROOT_BYTES} bytes")
        if reuse_esp is None:
            raise LayoutError(f"{target.path} has no EFI system partition to boot from")
        ops.append(Operation(OpKind.FORMAT, root_partition))
        reuse_root = root_partition
    else:
        needed = MIN_ROOT_BYTES + (0 if reuse_esp else ESP_SIZE_MIB * 1024**2)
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
    )
