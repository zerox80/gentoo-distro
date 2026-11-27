"""How the boot loader is installed without touching anyone else's.

Three things break a neighbouring Windows in practice, and each is ruled out
here rather than left to defaults:

* writing to an ESP on a disk that is not the target,
* overwriting the shared fallback loader ``EFI/BOOT/BOOTX64.EFI``,
* chain-loading a BitLocker-protected Windows from our boot menu.
"""
from __future__ import annotations

from dataclasses import dataclass

from .inventory import Inventory
from .policy import Firmware, InstallRequest, SafetyViolation, Scenario


@dataclass(frozen=True)
class BootloaderPlan:
    argv: tuple[str, ...]
    writes_firmware_entry: bool
    # Whether os-prober may add other systems to the boot menu.
    probe_other_systems: bool
    notes: tuple[str, ...] = ()


def plan_grub_install(
    inv: Inventory,
    req: InstallRequest,
    *,
    esp_device: str,
    esp_mountpoint: str,
    boot_directory: str,
    bootloader_id: str,
) -> BootloaderPlan:
    """Build the one ``grub-install`` call for this installation.

    ``inv`` must be a fresh scan taken *after* partitioning, so that a newly
    created ESP is known. ``esp_device`` is the partition mounted at
    ``esp_mountpoint`` inside the target system. For BIOS it is ignored and
    GRUB goes to the target disk."""
    target = inv.disk(req.target_disk)
    if target is None:
        raise SafetyViolation(f"{req.target_disk} is not a disk")

    notes: list[str] = []
    # A BitLocker Windows unlocks only when the firmware starts it directly.
    probe = not inv.has_bitlocker
    if not probe:
        notes.append("Windows is left out of the boot menu because of BitLocker")

    if req.firmware is Firmware.BIOS:
        if req.scenario is Scenario.ALONGSIDE and target.has_windows:
            raise SafetyViolation("BIOS boot code would overwrite the Windows MBR")
        return BootloaderPlan(
            argv=(
                "grub-install",
                "--target=i386-pc",
                f"--boot-directory={boot_directory}",
                target.path,
            ),
            writes_firmware_entry=False,
            probe_other_systems=probe,
            notes=tuple(notes),
        )

    owner = inv.disk_of(esp_device)
    if owner is None:
        raise SafetyViolation(f"{esp_device} is not a known partition")
    if owner.path != target.path:
        raise SafetyViolation(
            f"the ESP {esp_device} is on {owner.path}, not on the target disk "
            f"{target.path}; the boot loader never goes to another disk"
        )

    argv = [
        "grub-install",
        "--target=x86_64-efi",
        f"--efi-directory={esp_mountpoint}",
        f"--boot-directory={boot_directory}",
    ]
    if req.scenario is Scenario.ISOLATED:
        # The disk carries its own ESP. The fallback path makes it bootable on
        # any machine from the firmware boot menu, and no boot entry is stored
        # in this computer's firmware.
        argv += ["--removable", "--no-nvram"]
        writes_entry = False
        notes.append("boot from the firmware boot menu; no boot entry is created")
    else:
        # Own directory on the ESP, own firmware entry. The fallback loader and
        # everything under EFI/Microsoft stay exactly as they are.
        argv.append(f"--bootloader-id={bootloader_id}")
        writes_entry = True

    return BootloaderPlan(
        argv=tuple(argv),
        writes_firmware_entry=writes_entry,
        probe_other_systems=probe,
        notes=tuple(notes),
    )
