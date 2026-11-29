"""diskguard - the installer's rules for not harming existing systems.

Pure Python, standard library only. See policy.py for the rules themselves.
"""
from .bootloader import BootloaderPlan, plan_grub_install
from .inventory import Disk, Inventory, Partition, from_lsblk_json, scan
from .policy import (
    MIN_TARGET_DISK_BYTES,
    Firmware,
    InstallRequest,
    Operation,
    OpKind,
    ProtectionPlan,
    SafetyViolation,
    Scenario,
    Verdict,
    check_operations,
    evaluate,
    lock_commands,
    protection_plan,
    unlock_commands,
)

__all__ = [
    "BootloaderPlan", "Disk", "Firmware", "InstallRequest", "Inventory",
    "MIN_TARGET_DISK_BYTES", "Operation", "OpKind", "Partition", "ProtectionPlan",
    "SafetyViolation",
    "Scenario", "Verdict", "check_operations", "evaluate", "from_lsblk_json",
    "lock_commands", "plan_grub_install", "protection_plan", "scan",
    "unlock_commands",
]
