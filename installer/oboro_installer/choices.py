"""What the disk wizard offers, as data.

Pure functions between the inventory and the wizard's pages: which ways of
installing make sense for a disk, which confirmations each one needs, and the
request that results. The wizard only draws what this module returns, and the
request is judged again by diskguard before anything is written.
"""
from __future__ import annotations

from dataclasses import dataclass

from diskguard import MIN_TARGET_DISK_BYTES, Disk, Firmware, Inventory, Scenario
from diskguard.inventory import Partition
from diskguard.policy import SHRINKABLE_FILESYSTEMS

from .layout import BOOT_SIZE_MIB, ESP_SIZE_MIB, MIB, MIN_ROOT_BYTES, whole_disk_max
from .shrink import GIB, Split


@dataclass(frozen=True)
class Choice:
    key: str
    scenario: Scenario
    title: str
    detail: str
    root_partition: str | None = None
    erases_disk: bool = False
    # Making room: the partition that is shrunk and how its space can be shared.
    shrink_partition: str | None = None
    split: Split | None = None


@dataclass(frozen=True)
class Confirmation:
    key: str  # "erase", "windows", "partition" or "recovery-key"
    text: str
    # For "windows": "this-disk" when Windows itself is on the disk to be
    # erased, "boot-files" when only its boot files may be. The window words
    # each one in the user's language.
    reason: str = ""


@dataclass(frozen=True)
class Extra:
    key: str
    title: str
    detail: str
    preselected: bool


def extras_for(manifest: dict, driver) -> list[Extra]:
    """Optional software to offer. ``driver`` is the hardware module's offer
    for this machine, or None. A driver for hardware that is present comes
    first and is preselected; everything else is the user's choice."""
    out: list[Extra] = []
    if driver is not None and driver.component in manifest:
        entry = manifest[driver.component]
        out.append(Extra(
            key=driver.component,
            title=entry["title"],
            detail=f"{driver.device_name}: {driver.reason}. {entry['description']}",
            preselected=True,
        ))
    for key, entry in manifest.items():
        if key.startswith("nvidia-"):
            continue  # drivers are only offered for hardware that is present
        out.append(Extra(key, entry["title"], entry["description"], False))
    return out


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.0f} {unit}" if unit in ("B", "KiB") else f"{value:.1f} {unit}"
        value /= 1024
    return ""


def disk_name(disk: Disk) -> str:
    return f"{disk.model or 'Disk'} ({human_size(disk.size)}, {disk.path})"


def disk_summary(disk: Disk) -> str:
    """One line about a disk for the list the user picks from."""
    facts = ["External" if disk.is_external else "Internal"]
    if disk.is_in_use:
        facts.append(disk.in_use_reason)
        return " · ".join(facts)
    if too_small(disk):
        facts.append(f"too small, at least {human_size(MIN_TARGET_DISK_BYTES)} are needed")
        return " · ".join(facts)
    if disk.has_bitlocker:
        facts.append("contains Windows with BitLocker")
    elif disk.has_windows:
        facts.append("contains Windows")
    elif disk.has_data:
        facts.append("contains data")
    else:
        facts.append("empty")
    if disk.partitions and disk.table != "gpt":
        facts.append(f"{disk.table_label} partition table: its free space cannot be used")
    if disk.user_mounts:
        facts.append("mounted by the desktop, unmounted before installing")
    return " · ".join(facts)


def too_small(disk: Disk) -> bool:
    """Too small to hold the system, whichever way it is installed. Calamares
    only checks that *some* disk is big enough, so this one has to."""
    return disk.size < MIN_TARGET_DISK_BYTES


def selectable(disk: Disk) -> bool:
    return not disk.is_in_use and not disk.read_only and not too_small(disk)


def shrink_candidates(disk: Disk) -> list[Partition]:
    """Partitions whose file system could give room to a new system: Windows
    on NTFS without BitLocker, a Linux on ext2/3/4 or btrfs. Never the ESP,
    Microsoft's reserved or recovery partitions, and none that is mounted."""
    if disk.is_external or disk.table != "gpt" or len(disk.esps) > 1:
        return []
    return [p for p in disk.partitions
            if p.fstype.lower() in SHRINKABLE_FILESYSTEMS and not p.is_bitlocker
            and not (p.is_esp or p.is_msr or p.is_windows_recovery)
            and not p.mountpoints and p.size >= MIN_ROOT_BYTES + 10 * GIB]


def oboro_min_bytes(disk: Disk) -> int:
    """The smallest share for the new system on this disk, unencrypted."""
    return MIN_ROOT_BYTES + (0 if disk.esps else ESP_SIZE_MIB * 1024**2)


def choices_for(inv: Inventory, disk_path: str, firmware: Firmware, free_bytes: int,
                splits: dict[str, Split] | None = None) -> list[Choice]:
    """Ways of installing to this disk, the least destructive one first.
    ``splits`` are the partitions that can be shrunk to make room, with how
    their space can be shared (see the helper's scan)."""
    disk = inv.disk(disk_path)
    if disk is None or not selectable(disk):
        return []

    uefi = firmware is Firmware.UEFI
    if disk.is_external:
        return _external_choices(disk, uefi, free_bytes)

    out: list[Choice] = []
    if disk.has_data and uefi and len(disk.esps) <= 1:
        needed = MIN_ROOT_BYTES + (0 if disk.esps else ESP_SIZE_MIB * 1024**2)
        # Free space is claimed with sgdisk, which only works on a GPT disk.
        if free_bytes >= needed and disk.table == "gpt":
            out.append(Choice(
                key="free-space",
                scenario=Scenario.ALONGSIDE,
                title="Install next to what is there",
                detail=f"Uses the {human_size(free_bytes)} of unallocated space on this "
                       "disk. Every existing partition is kept as it is.",
            ))
        for part in disk.partitions:
            split = (splits or {}).get(part.path)
            if split is None:
                continue
            out.append(Choice(
                key=f"shrink:{part.path}",
                scenario=Scenario.ALONGSIDE,
                title=f"Make room next to what is on {part.path}",
                detail=f"{part.path} ({part.fstype}) is made smaller and keeps every file; "
                       f"{human_size(split.recommended)} go to the new system.",
                shrink_partition=part.path,
                split=split,
            ))
        if disk.esps:
            for part in disk.partitions:
                if part.is_protected or part.is_in_use or part.size < MIN_ROOT_BYTES:
                    continue
                out.append(Choice(
                    key=f"replace:{part.path}",
                    scenario=Scenario.ALONGSIDE,
                    title=f"Replace {part.path}",
                    detail=f"{part.fstype or 'unknown contents'}, {human_size(part.size)}. "
                           "This partition is erased; every other partition is kept.",
                    root_partition=part.path,
                ))
    out.append(Choice(
        key="whole-disk",
        scenario=Scenario.WHOLE_DISK,
        title="Erase the whole disk" if disk.has_data else "Use the whole disk",
        detail="Everything on this disk is removed and the disk is used for Oboro OS."
               if disk.has_data else "The disk is empty and will be used completely.",
        erases_disk=True,
    ))
    return out


def _external_choices(disk: Disk, uefi: bool, free_bytes: int) -> list[Choice]:
    """An external disk is always installed isolated: nothing outside it is
    written, and it starts from the firmware's boot menu. Next to what is on
    it (UEFI and GPT: it starts through the removable media path of its ESP,
    made where it has none), or erased as a whole."""
    out: list[Choice] = []
    if disk.has_data and uefi and len(disk.esps) <= 1 and disk.table == "gpt":
        esp_bytes = 0 if disk.esps else ESP_SIZE_MIB * 1024**2
        if free_bytes >= MIN_ROOT_BYTES + esp_bytes:
            out.append(Choice(
                key="free-space",
                scenario=Scenario.ISOLATED_ALONGSIDE,
                title="Install next to what is on this disk",
                detail=f"Uses the {human_size(free_bytes)} of unallocated space on this external "
                       "disk. Every partition on it is kept, and the disks inside this computer "
                       "and its firmware settings are not changed.",
            ))
        for part in disk.partitions:
            if part.is_protected or part.is_in_use or part.size < MIN_ROOT_BYTES + esp_bytes:
                continue
            out.append(Choice(
                key=f"replace:{part.path}",
                scenario=Scenario.ISOLATED_ALONGSIDE,
                title=f"Replace {part.path}",
                detail=f"{part.fstype or 'unknown contents'}, {human_size(part.size)}. This "
                       "partition is erased; every other partition on the disk is kept."
                       + ("" if disk.esps else " A small EFI system partition is made in its place too."),
                root_partition=part.path,
            ))
    out.append(Choice(
        key="isolated",
        scenario=Scenario.ISOLATED,
        title="Use this external disk",
        detail="The system and its boot loader go on this disk only. The disks "
               "inside this computer and its firmware settings are not changed, "
               "and the disk also starts on other computers.",
        erases_disk=True,
    ))
    return out


def size_range(disk: Disk, choice: Choice, firmware: Firmware, free_bytes: int,
               encryptable: bool) -> tuple[int, int] | None:
    """How much of the disk, or of its free space, the new system may take in
    all (its own ESP, /boot, the root), as (smallest, largest) in bytes; None
    for a choice that has no size to pick (a partition replaced is used as it
    is, making room has a share of its own). The largest is what the choice
    takes when nothing is picked. The smallest leaves room for the /boot of an
    encrypted system wherever one can be had, so that encryption, which is
    picked later, always fits."""
    boot = BOOT_SIZE_MIB * MIB if encryptable else 0
    if choice.erases_disk:
        first = ESP_SIZE_MIB * MIB if firmware is Firmware.UEFI else MIB
        smallest, largest = MIN_ROOT_BYTES + boot + first, whole_disk_max(disk.size)
    elif choice.key == "free-space":
        # The region's start may lie before its first MiB boundary.
        smallest = MIN_ROOT_BYTES + boot + (0 if disk.esps else ESP_SIZE_MIB * MIB)
        largest = max(0, free_bytes // MIB * MIB - MIB)
    else:
        return None
    return (smallest, largest) if smallest < largest else None


def recommended(disk: Disk, offered: list[Choice], free_bytes: int) -> str | None:
    """The choice the window marks as recommended, if any. Never one that
    erases data: next to what is there, with free space where there is
    enough of it (nothing is changed), else by making room where that gives
    the new system more, else in a partition that holds no file system at
    all (one made for it beforehand). An empty disk is simply used."""
    keys = {c.key for c in offered}
    if "isolated" in keys and not disk.has_data:
        return "isolated"
    if not disk.has_data:
        return "whole-disk" if "whole-disk" in keys else None
    shrinks = [c for c in offered if c.split]
    best = max(shrinks, key=lambda c: c.split.recommended, default=None)
    if "free-space" in keys and (best is None or free_bytes >= min(best.split.recommended, 64 * GIB)):
        return "free-space"
    if best is not None:
        return best.key
    if "free-space" in keys:
        return "free-space"
    sizes = {p.path: p.size for p in disk.partitions if not p.fstype}
    blank = [c for c in offered if c.root_partition in sizes]
    return max(blank, key=lambda c: sizes[c.root_partition]).key if blank else None


def can_encrypt(inv: Inventory, disk_path: str, choice: Choice, free_bytes: int) -> bool:
    """Whether this way of installing leaves room for an encrypted system: a
    /boot partition of its own beside the encrypted root."""
    disk = inv.disk(disk_path)
    if disk is None:
        return False
    boot = BOOT_SIZE_MIB * 1024**2
    if choice.erases_disk:
        return True                     # MIN_TARGET_DISK_BYTES leaves room for both
    if choice.split:
        return choice.split.oboro_max >= choice.split.oboro_min + boot
    if choice.root_partition:
        part = inv.partition(choice.root_partition)
        # The partition is replaced by two (three on an external disk without
        # an ESP), which needs a GPT table.
        esp = 0 if disk.esps else ESP_SIZE_MIB * 1024**2
        return bool(part) and part.size >= MIN_ROOT_BYTES + boot + esp and disk.table == "gpt"
    needed = MIN_ROOT_BYTES + boot + (0 if disk.esps else ESP_SIZE_MIB * 1024**2)
    return free_bytes >= needed


def confirmations_for(inv: Inventory, disk_path: str, choice: Choice) -> list[Confirmation]:
    """What the user has to tick before this choice may go ahead."""
    disk = inv.disk(disk_path)
    needed: list[Confirmation] = []
    if choice.erases_disk and disk.has_data:
        needed.append(Confirmation("erase", f"Erase everything on {disk_name(disk)}"))
    boot_files_at_risk = choice.erases_disk and inv.may_boot_other_windows(disk)
    if choice.erases_disk and disk.has_windows:
        needed.append(Confirmation("windows", "This deletes the Windows installation on this disk",
                                   reason="this-disk"))
    elif boot_files_at_risk:
        # Same key as above: one separate "Windows" confirmation, whichever it is.
        needed.append(Confirmation(
            "windows",
            "This disk holds an EFI system partition that Windows on another disk may "
            "start from. Erasing it can stop that Windows from starting", reason="boot-files"))
    if choice.root_partition:
        needed.append(Confirmation("partition", f"Erase the partition {choice.root_partition}"))
    if choice.shrink_partition:
        # Shrinking keeps every file, and is still what nobody should do
        # without a copy of what matters.
        needed.append(Confirmation("backup", f"My important files on {choice.shrink_partition} are backed up"))
    if inv.has_bitlocker and (not choice.scenario.isolated or boot_files_at_risk):
        needed.append(Confirmation(
            "recovery-key", "I have the BitLocker recovery key for Windows at hand"))
    return needed


def build_request(disk_path: str, choice: Choice, ticked: set[str],
                  extras: list[str] | None = None) -> dict:
    """The request file's contents. Only what was ticked is confirmed."""
    raw = {
        "scenario": choice.scenario.value,
        "target_disk": disk_path,
        "confirmed_erase_of": disk_path if "erase" in ticked else None,
        "confirmed_destroy_windows": "windows" in ticked,
        "recovery_key_confirmed": "recovery-key" in ticked,
    }
    if choice.root_partition and "partition" in ticked:
        raw["root_partition"] = choice.root_partition
    if choice.shrink_partition and "backup" in ticked:
        raw["shrink_partition"] = choice.shrink_partition
    if extras:
        raw["extras"] = list(extras)
    return raw


def untouched_items(inv: Inventory, disk_path: str, choice: Choice) -> list[dict]:
    """What stays exactly as it is, as data for the window to word:
    ``{"kind": "disk", "disk": path}`` for every other disk, which is
    write-protected during the installation, ``{"kind": "firmware"}`` when the
    firmware's boot entries are not touched, and ``{"kind": "partitions",
    "partitions": [...]}`` for the partitions kept on the target disk."""
    items: list[dict] = []
    for disk in inv.disks:
        if disk.path == disk_path or disk.is_in_use:
            continue
        items.append({"kind": "disk", "disk": disk.path})
    if choice.scenario.isolated:
        items.append({"kind": "firmware"})
    target = inv.disk(disk_path)
    if choice.scenario.keeps_partitions and target:
        kept = [p.path for p in target.partitions if p.path != choice.root_partition]
        if kept:
            items.append({"kind": "partitions", "partitions": kept})
    return items


def untouched(inv: Inventory, disk_path: str, choice: Choice) -> list[str]:
    """What stays exactly as it is, for the summary before the go-ahead."""
    lines = []
    for disk in inv.disks:
        if disk.path == disk_path or disk.is_in_use:
            continue
        lines.append(f"{disk_name(disk)}: write-protected during the installation")
    if choice.scenario.isolated:
        lines.append("This computer's firmware boot entries: not changed")
    target = inv.disk(disk_path)
    if choice.scenario.keeps_partitions and target:
        kept = [p.path for p in target.partitions if p.path != choice.root_partition]
        if kept:
            lines.append("Kept on this disk: " + ", ".join(kept))
    return lines
