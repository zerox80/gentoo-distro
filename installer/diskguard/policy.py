"""The installer's safety rules, as pure functions.

Nothing in this module touches a device. It answers three questions from an
:class:`~diskguard.inventory.Inventory` and the user's request:

* ``evaluate``          - may this installation start at all?
* ``check_operations``  - is every planned partition operation allowed?
* ``protection_plan``   - which devices get write-blocked while we install?

The rules exist so that an existing Windows (with or without BitLocker) or any
other system survives every installation the user did not explicitly aim at it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .inventory import Disk, Inventory

# File systems the installer may shrink to make room: XFS cannot shrink at all,
# and a BitLocker volume only from inside Windows.
SHRINKABLE_FILESYSTEMS = frozenset({"ntfs", "ext2", "ext3", "ext4", "btrfs"})

# Smallest disk that is erased and used completely (whole disk, external disk).
# The installer offers no smaller disk, and diskguard refuses one. It must
# cover the installer's ESP and minimum root partition (see
# oboro_installer.layout).
MIN_TARGET_DISK_BYTES = 20 * 1024**3


class SafetyViolation(Exception):
    """Raised when code asks for something the rules forbid outright."""


class Scenario(Enum):
    # Wipe one internal disk and use all of it. Registers a firmware boot entry.
    WHOLE_DISK = "whole-disk"
    # Install into free space or onto chosen partitions next to other systems.
    ALONGSIDE = "alongside"
    # Wipe one disk and keep *everything* on it, boot loader included. No other
    # disk and no firmware setting is written: unplug the disk and the machine
    # is exactly what it was before. One of the two ways for external disks.
    ISOLATED = "isolated"
    # The other way for an external disk: next to what is on it. Like ISOLATED
    # nothing outside the disk is written and it starts from the firmware's
    # boot menu; like ALONGSIDE only free space and the partition the user
    # released are used, every other partition on the disk stays.
    ISOLATED_ALONGSIDE = "isolated-alongside"

    @property
    def erases_target(self) -> bool:
        """The whole target disk is erased and partitioned anew."""
        return self in (Scenario.WHOLE_DISK, Scenario.ISOLATED)

    @property
    def keeps_partitions(self) -> bool:
        """Partitions on the target disk survive unless released one by one."""
        return self in (Scenario.ALONGSIDE, Scenario.ISOLATED_ALONGSIDE)

    @property
    def isolated(self) -> bool:
        """Nothing outside the target disk is written, no firmware variable
        either: the disk carries its boot loader in the removable media path."""
        return self in (Scenario.ISOLATED, Scenario.ISOLATED_ALONGSIDE)


class Firmware(Enum):
    UEFI = "uefi"
    BIOS = "bios"


@dataclass(frozen=True)
class InstallRequest:
    scenario: Scenario
    target_disk: str
    firmware: Firmware = Firmware.UEFI
    # Erasing a disk that holds data needs the user to confirm that exact disk.
    confirmed_erase_of: str | None = None
    # Erasing a disk that holds Windows needs a second, separate confirmation.
    confirmed_destroy_windows: bool = False
    # With BitLocker around, the user must confirm they hold the recovery key.
    recovery_key_confirmed: bool = False
    # Next to what is there only: existing partitions the user chose to give up.
    replace_partitions: frozenset[str] = frozenset()
    # Next to what is there only: the partition the user chose to shrink to make room (one
    # at most; NTFS without BitLocker, ext2/3/4 or btrfs).
    shrink_partitions: frozenset[str] = frozenset()
    # The drive the user saw and confirmed (``Disk.identity``). Several minutes
    # can pass between the confirmation and the first write, and a /dev name
    # goes to another drive if the first one is unplugged and another plugged
    # in. None: the request does not say, and only the name is checked.
    target_identity: str | None = None


@dataclass(frozen=True)
class Verdict:
    blockers: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def allowed(self) -> bool:
        return not self.blockers


class OpKind(Enum):
    NEW_TABLE = "new-table"     # replace the partition table of a disk
    CREATE = "create"           # new partition in free space of a disk
    DELETE = "delete"
    FORMAT = "format"
    RESIZE = "resize"
    WRITE_FILES = "write-files"  # mount read-write and add files
    BOOT_CODE = "boot-code"      # BIOS boot code in the MBR of a disk
    NVRAM = "nvram"              # create or change a firmware boot entry


@dataclass(frozen=True)
class Operation:
    kind: OpKind
    device: str = ""  # disk or partition path; empty for NVRAM


@dataclass(frozen=True)
class ProtectionPlan:
    """What gets locked for the duration of the installation."""

    # Passed to ``blockdev --setro``: the kernel then refuses every write to
    # them, whichever tool tries.
    readonly_devices: tuple[str, ...] = ()
    # Remount efivarfs read-only so that no tool can add a boot entry.
    lock_firmware_variables: bool = False
    # Disks whose partition table is saved before the first write.
    backup_partition_tables: tuple[str, ...] = ()
    # ESPs whose files are saved before we add our own directory.
    backup_esps: tuple[str, ...] = ()
    reasons: tuple[str, ...] = field(default=(), compare=False)


def _gib(size: int) -> str:
    return f"{size / 1024**3:.1f} GiB"


def evaluate(inv: Inventory, req: InstallRequest) -> Verdict:
    """Decide whether the installation may start. Blockers stop it; warnings
    must be shown to the user before the summary page."""
    blockers: list[str] = []
    warnings: list[str] = []

    target = inv.disk(req.target_disk)
    if target is None:
        return Verdict(blockers=(f"target-missing: {req.target_disk} is not a disk",))

    if target.is_in_use:
        blockers.append(f"target-in-use: {target.path} is {target.in_use_reason}")
    elif target.user_mounts:
        # Mounted by the desktop (a plugged-in USB disk): the installer
        # unmounts it first and stops if that fails.
        warnings.append(
            f"target-mounted: {target.path} is mounted at "
            f"{', '.join(target.user_mounts)}; it is unmounted before installing"
        )
    if req.target_identity is not None and target.identity != req.target_identity:
        blockers.append(
            f"target-changed: {target.path} is not the drive that was chosen; another "
            "drive has taken its place. Start the installer again"
        )
    if target.read_only:
        blockers.append(f"target-read-only: {target.path} cannot be written")

    if target.is_external and not req.scenario.isolated:
        blockers.append(
            f"external-needs-isolated: {target.path} is an external disk and must be "
            "installed in isolated mode, so that this computer stays untouched"
        )
    if req.scenario is Scenario.ISOLATED_ALONGSIDE and not target.is_external:
        # An internal disk shares its ESP with the system that is there, and
        # the removable media path in it may be that system's fallback loader.
        blockers.append(
            f"isolated-alongside-internal: {target.path} is an internal disk; installing "
            "next to what is on it registers a boot entry of its own instead"
        )

    if req.scenario.erases_target:
        if target.has_data and req.confirmed_erase_of != target.path:
            blockers.append(
                f"erase-not-confirmed: {target.path} holds data and its erasure "
                "was not confirmed for exactly this disk"
            )
        if target.has_windows and not req.confirmed_destroy_windows:
            blockers.append(
                f"windows-would-be-destroyed: {target.path} contains Windows; "
                "erasing it needs a separate confirmation"
            )
        elif inv.may_boot_other_windows(target) and not req.confirmed_destroy_windows:
            blockers.append(
                f"windows-boot-at-risk: {target.path} holds an EFI system partition "
                "and Windows on another disk may start from it; erasing it can stop "
                "that Windows from starting, so it needs the same separate confirmation"
            )
        if target.size < MIN_TARGET_DISK_BYTES:
            # Found out now: otherwise the disk is erased, and the copy of the
            # system then fails with "no space left".
            blockers.append(
                f"target-too-small: {target.path} is {_gib(target.size)}; at least "
                f"{_gib(MIN_TARGET_DISK_BYTES)} are needed for the system"
            )
        if req.replace_partitions or req.shrink_partitions:
            blockers.append(
                "request-inconsistent: replace/shrink lists only apply to an "
                "installation alongside other systems"
            )

    if req.scenario.keeps_partitions:
        blockers.extend(_alongside_blockers(inv, req, target))

    # BitLocker ties Windows' disk key to the measured boot path. Whenever we
    # change something Windows can notice (its own disk, or the firmware boot
    # entries), the user must hold the recovery key *before* we start. An
    # isolated installation next to what is on its disk keeps the ESP there.
    touches_boot_config = not req.scenario.isolated or (
        req.scenario.erases_target and inv.may_boot_other_windows(target))
    if inv.has_bitlocker:
        if touches_boot_config and not req.recovery_key_confirmed:
            blockers.append(
                "bitlocker-key-unconfirmed: a BitLocker volume exists; confirm "
                "that the recovery key is at hand before installing"
            )
        warnings.append(
            "bitlocker-present: keep the BitLocker recovery key within reach. "
            "Changing firmware settings such as Secure Boot makes Windows ask for it."
        )
        warnings.append(
            "bitlocker-no-chainload: Windows is not added to the boot menu, "
            "because starting it through another boot loader triggers BitLocker "
            "recovery. Start Windows from the firmware boot menu instead."
        )

    return Verdict(tuple(blockers), tuple(warnings))


def _alongside_blockers(inv: Inventory, req: InstallRequest, target: Disk) -> list[str]:
    blockers: list[str] = []
    if req.firmware is Firmware.BIOS and target.has_windows:
        blockers.append(
            "bios-dualboot-unsupported: installing next to Windows on a BIOS "
            "machine would overwrite the Windows boot code in the MBR"
        )
    if not req.replace_partitions and target.table != "gpt":
        # Free space is claimed with sgdisk, which silently refuses to save on a
        # disk that is not GPT unless told to convert it. We never do that.
        blockers.append(
            f"table-not-gpt: {target.path} uses a {target.table_label} partition "
            "table; installing next to what is there needs GPT, and the installer "
            "never converts a partition table"
        )
    for path in sorted(req.replace_partitions | req.shrink_partitions):
        part = inv.partition(path)
        if part is None or part.disk != target.path:
            blockers.append(f"foreign-partition: {path} is not on {target.path}")
    for path in sorted(req.replace_partitions):
        part = inv.partition(path)
        if part and (part.is_esp or part.is_msr or part.is_windows_recovery):
            blockers.append(f"protected-partition: {path} can never be replaced")
        elif part and part.is_bitlocker:
            blockers.append(
                f"bitlocker-partition: {path} is BitLocker encrypted and is not "
                "replaced in an installation alongside Windows"
            )
        elif part and part.is_in_use:
            blockers.append(f"partition-in-use: {path} is mounted")
    if len(req.shrink_partitions) > 1 or (req.shrink_partitions and req.replace_partitions):
        blockers.append("request-inconsistent: one partition is shrunk at a time, and none is "
                        "shrunk while another is replaced")
    for path in sorted(req.shrink_partitions):
        part = inv.partition(path)
        if part and part.is_bitlocker:
            blockers.append(
                f"bitlocker-resize: {path} is BitLocker encrypted and can only "
                "be shrunk from inside Windows (Disk Management)"
            )
        elif part and (part.is_esp or part.is_msr or part.is_windows_recovery):
            blockers.append(f"protected-partition: {path} is never shrunk")
        elif part and part.fstype.lower() not in SHRINKABLE_FILESYSTEMS:
            blockers.append(f"shrink-unsupported: {path} holds {part.fstype or 'no known file system'}, "
                            "which cannot be shrunk")
        elif part and part.mountpoints:
            blockers.append(f"partition-in-use: {path} is mounted")
    return blockers


def check_operations(
    inv: Inventory, req: InstallRequest, operations: list[Operation]
) -> list[str]:
    """Return one violation per forbidden operation; empty means all clear.

    This is the last gate before anything is written: the list of pending
    partition jobs is checked against the rules, independent of how the
    partitioning UI arrived at them."""
    violations: list[str] = []
    target = inv.disk(req.target_disk)
    if target is None:
        return [f"target-missing: {req.target_disk}"]

    for op in operations:
        if op.kind is OpKind.NVRAM:
            if req.scenario.isolated:
                violations.append(
                    "nvram-forbidden: an isolated installation never changes "
                    "firmware boot entries"
                )
            continue

        owner = inv.disk_of(op.device)
        if owner is None or owner.path != target.path:
            violations.append(
                f"cross-disk-write: {op.kind.value} on {op.device}, which is not "
                f"on the target disk {target.path}"
            )
            continue

        if req.scenario.erases_target:
            # The whole target disk was confirmed for erasure in evaluate().
            if op.kind is OpKind.BOOT_CODE and req.firmware is Firmware.UEFI:
                violations.append("boot-code-on-uefi: no MBR boot code on UEFI")
            continue

        # Next to what is there: only free space and explicitly released
        # partitions.
        part = inv.partition(op.device)
        if op.kind is OpKind.NEW_TABLE:
            violations.append(
                f"table-rewrite: {op.device} keeps other systems; its partition "
                "table is never replaced"
            )
        elif op.kind is OpKind.BOOT_CODE:
            if target.has_windows:
                violations.append(f"boot-code-over-windows: {op.device}")
        elif op.kind is OpKind.CREATE:
            if part is not None:
                violations.append(f"create-on-partition: {op.device} is not a disk")
        elif part is None:
            violations.append(f"unknown-partition: {op.kind.value} on {op.device}")
        elif op.kind is OpKind.WRITE_FILES:
            # The shared ESP may receive our own directory, nothing else may.
            if not (part.is_esp or part.path in req.replace_partitions):
                violations.append(f"write-to-foreign-partition: {op.device}")
        elif op.kind is OpKind.RESIZE:
            if part.path not in req.shrink_partitions or part.is_bitlocker:
                violations.append(f"resize-forbidden: {op.device}")
        elif op.kind in (OpKind.DELETE, OpKind.FORMAT):
            if part.path not in req.replace_partitions or part.is_protected:
                violations.append(f"{op.kind.value}-forbidden: {op.device}")
    return violations


def protection_plan(inv: Inventory, req: InstallRequest) -> ProtectionPlan:
    """Write-blocks and backups to put in place before the first write.

    The blocks are enforced by the kernel, so they hold even if the partitioner
    or the boot loader installer has a bug or is pointed at the wrong disk."""
    target = inv.disk(req.target_disk)
    if target is None:
        raise SafetyViolation(f"{req.target_disk} is not a disk")

    readonly: list[str] = []
    reasons: list[str] = []
    for disk in inv.disks:
        if disk.path == target.path or disk.read_only:
            continue
        readonly.append(disk.path)
        readonly.extend(p.path for p in disk.partitions if not p.read_only)
        reasons.append(f"{disk.path}: not the target disk")

    # An ESP is saved whatever the installation does to it: shared, it gets our
    # directory; erased, it may be what a Windows on another disk starts from.
    backup_esps = [p.path for p in target.esps]
    if req.scenario.keeps_partitions:
        released = req.replace_partitions | req.shrink_partitions
        for part in target.partitions:
            if not part.is_esp and part.path not in released and not part.read_only:
                readonly.append(part.path)
                reasons.append(f"{part.path}: existing partition that is kept")

    return ProtectionPlan(
        readonly_devices=tuple(readonly),
        lock_firmware_variables=req.scenario.isolated,
        backup_partition_tables=tuple(d.path for d in inv.disks if d.partitions),
        backup_esps=tuple(backup_esps),
        reasons=tuple(reasons),
    )


def lock_commands(plan: ProtectionPlan) -> list[list[str]]:
    cmds = [["blockdev", "--setro", dev] for dev in plan.readonly_devices]
    if plan.lock_firmware_variables:
        cmds.append(["mount", "-o", "remount,ro", "/sys/firmware/efi/efivars"])
    return cmds


def unlock_commands(plan: ProtectionPlan) -> list[list[str]]:
    """Only devices we locked ourselves are released again."""
    cmds = [["blockdev", "--setrw", dev] for dev in plan.readonly_devices]
    if plan.lock_firmware_variables:
        cmds.append(["mount", "-o", "remount,rw", "/sys/firmware/efi/efivars"])
    return cmds
