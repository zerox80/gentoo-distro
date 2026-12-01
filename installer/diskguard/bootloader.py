"""How the boot loader is installed without touching anyone else's.

Three things break a neighbouring Windows in practice, and each is ruled out
here rather than left to defaults:

* writing to an ESP on a disk that is not the target,
* overwriting the shared fallback loader ``EFI/BOOT/BOOTX64.EFI``,
* chain-loading a BitLocker-protected Windows from our boot menu.

A fourth one is asking the user to switch Secure Boot off: that alone makes a
BitLocker Windows ask for its recovery key. So on UEFI the system always starts
through shim, which Microsoft signed and every PC with Secure Boot accepts.
shim starts a GRUB that this machine signs with a key of its own, and that key
is enrolled in shim's list (MOK) once, at the first start, by the person at the
computer. Secure Boot, the firmware's keys and Windows' boot files stay as
they are.
"""
from __future__ import annotations

from dataclasses import dataclass

from .inventory import Inventory
from .policy import Firmware, InstallRequest, SafetyViolation, Scenario


# Puts shim, MokManager and a GRUB signed with this machine's key on the ESP,
# and signs the kernels. Writes no firmware variable. See
# build/rootfs-overlay/usr/libexec/distro/secureboot.
SECUREBOOT_TOOL = "/usr/libexec/distro/secureboot"
# What shim is called in a directory of its own; in the removable media path
# it is EFI/BOOT/BOOTX64.EFI.
SHIM_NAME = "shimx64.efi"


@dataclass(frozen=True)
class BootloaderPlan:
    # The one call, inside the installed system, that installs the boot loader.
    argv: tuple[str, ...]
    writes_firmware_entry: bool
    # Whether os-prober may add other systems to the boot menu.
    probe_other_systems: bool
    notes: tuple[str, ...] = ()
    # UEFI: the firmware's path of what the boot entry starts (shim), when
    # one is written.
    loader: str = ""
    # UEFI: where shim and GRUB go, relative to the ESP.
    loader_directory: str = ""
    # Ask shim to enrol this machine's key at the next start (mokutil
    # --import). Only with Secure Boot on. In isolated mode too: shim's
    # request is then the one firmware variable written.
    enrol_key: bool = False


def plan_grub_install(
    inv: Inventory,
    req: InstallRequest,
    *,
    esp_device: str,
    esp_mountpoint: str,
    boot_directory: str,
    bootloader_id: str,
    secure_boot: bool = False,
    uki: bool = False,
) -> BootloaderPlan:
    """Plan the installation of the boot loader.

    ``inv`` must be a fresh scan taken *after* partitioning, so that a newly
    created ESP is known. ``esp_device`` is the partition mounted at
    ``esp_mountpoint`` inside the target system. For BIOS it is ignored and
    GRUB goes to the target disk. ``secure_boot`` says whether this computer
    was started with Secure Boot on. ``uki``: the system starts from signed
    unified kernel images, and GRUB can start nothing else (an encrypted
    system); UEFI only."""
    target = inv.disk(req.target_disk)
    if target is None:
        raise SafetyViolation(f"{req.target_disk} is not a disk")

    notes: list[str] = []
    # A BitLocker Windows unlocks only when the firmware starts it directly.
    probe = not inv.has_bitlocker
    if not probe:
        notes.append("Windows is left out of the boot menu because of BitLocker")

    if req.firmware is Firmware.BIOS:
        if uki:
            raise SafetyViolation("unified kernel images need UEFI")
        if req.scenario.keeps_partitions and target.has_windows:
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

    argv = [SECUREBOOT_TOOL, "install", f"--esp={esp_mountpoint}"]
    if uki:
        argv.append("--uki")
    if req.scenario.isolated:
        # The disk carries its own ESP. The fallback path makes it bootable on
        # any machine from the firmware boot menu, and no boot entry is stored
        # in this computer's firmware. With Secure Boot on, this computer is
        # asked to enrol the key at its next start, as for an internal disk:
        # shim's request is the one variable written. Any other computer
        # enrols it from the disk itself (it lies at the top of its ESP).
        argv.append("--removable")
        notes.append("boot from the firmware boot menu; no boot entry is created")
        if secure_boot:
            notes.append("the key of this machine is enrolled at the next start")
        return BootloaderPlan(
            argv=tuple(argv),
            writes_firmware_entry=False,
            probe_other_systems=probe,
            notes=tuple(notes),
            loader_directory="EFI/BOOT",
            enrol_key=secure_boot,
        )

    # Own directory on the ESP, own firmware entry. The fallback loader and
    # everything under EFI/Microsoft stay exactly as they are.
    if not bootloader_id or bootloader_id.upper() in ("BOOT", "MICROSOFT") or "/" in bootloader_id:
        raise SafetyViolation(f"{bootloader_id!r} is not a directory of our own on the ESP")
    argv.append(f"--id={bootloader_id}")
    if secure_boot:
        notes.append("the key of this machine is enrolled at the next start")
    return BootloaderPlan(
        argv=tuple(argv),
        writes_firmware_entry=True,
        probe_other_systems=probe,
        notes=tuple(notes),
        loader=f"\\EFI\\{bootloader_id}\\{SHIM_NAME}",
        loader_directory=f"EFI/{bootloader_id}",
        enrol_key=secure_boot,
    )
