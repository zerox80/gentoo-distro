import pytest

from disks import ESP, disk, inventory, part, windows_bitlocker_disk, windows_plain_disk
from diskguard import Firmware, InstallRequest, SafetyViolation, Scenario, plan_grub_install
from diskguard.bootloader import SECUREBOOT_TOOL

NVME = "/dev/nvme0n1"
USB = "/dev/sdb"
KW = dict(esp_mountpoint="/boot/efi", boot_directory="/boot", bootloader_id="distro")


def installed_usb_ssd():
    """The USB SSD after partitioning: its own ESP plus the root file system."""
    return disk("sdb", 465, "usb", [part("sdb1", 1, "vfat", ESP), part("sdb2", 464, "btrfs")], hotplug=True)


def test_external_install_boots_from_its_own_esp_and_leaves_the_firmware_alone():
    inv = inventory(windows_bitlocker_disk(), installed_usb_ssd())
    plan = plan_grub_install(inv, InstallRequest(Scenario.ISOLATED, USB), esp_device="/dev/sdb1", **KW)
    assert plan.argv[0] == SECUREBOOT_TOOL and "--removable" in plan.argv
    assert not any(a.startswith("--id") for a in plan.argv)
    assert not plan.writes_firmware_entry and not plan.loader
    assert plan.loader_directory == "EFI/BOOT"


def test_boot_loader_is_never_put_on_the_internal_esp_for_an_external_install():
    # The classic way installers break a dual boot: root on the USB disk,
    # boot loader on the first ESP they find.
    inv = inventory(windows_bitlocker_disk(), installed_usb_ssd())
    with pytest.raises(SafetyViolation, match="never goes to another disk"):
        plan_grub_install(inv, InstallRequest(Scenario.ISOLATED, USB), esp_device=f"{NVME}p1", **KW)


def test_second_internal_disk_does_not_borrow_the_windows_esp():
    second = disk("nvme1n1", 931, "nvme", [part("nvme1n1p1", 1, "vfat", ESP), part("nvme1n1p2", 930, "btrfs")])
    inv = inventory(windows_bitlocker_disk(), second)
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/nvme1n1", recovery_key_confirmed=True)
    with pytest.raises(SafetyViolation):
        plan_grub_install(inv, req, esp_device=f"{NVME}p1", **KW)
    plan = plan_grub_install(inv, req, esp_device="/dev/nvme1n1p1", **KW)
    assert "--id=distro" in plan.argv and plan.writes_firmware_entry


def test_dual_boot_uses_its_own_directory_and_never_the_fallback_loader():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    plan = plan_grub_install(inv, req, esp_device=f"{NVME}p1", **KW)
    assert "--id=distro" in plan.argv
    assert not {"--removable", "--force-extra-removable"} & set(plan.argv)
    assert plan.writes_firmware_entry
    assert plan.loader_directory == "EFI/distro"


def test_bitlocker_windows_is_kept_out_of_the_boot_menu():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    assert not plan_grub_install(inv, req, esp_device=f"{NVME}p1", **KW).probe_other_systems


def test_unencrypted_windows_may_appear_in_the_boot_menu():
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda")
    assert plan_grub_install(inv, req, esp_device="/dev/sda1", **KW).probe_other_systems


def test_unknown_esp_is_rejected():
    inv = inventory(windows_bitlocker_disk(), installed_usb_ssd())
    with pytest.raises(SafetyViolation):
        plan_grub_install(inv, InstallRequest(Scenario.ISOLATED, USB), esp_device="/dev/sdx1", **KW)


def test_bios_install_goes_to_the_target_disk_only():
    inv = inventory(windows_plain_disk(), installed_usb_ssd())
    req = InstallRequest(Scenario.ISOLATED, USB, firmware=Firmware.BIOS)
    plan = plan_grub_install(inv, req, esp_device="", **KW)
    assert plan.argv[-1] == USB and "--target=i386-pc" in plan.argv


def test_bios_boot_code_is_never_written_over_windows():
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", firmware=Firmware.BIOS)
    with pytest.raises(SafetyViolation):
        plan_grub_install(inv, req, esp_device="", **KW)


# --- Secure Boot ---------------------------------------------------------------

def test_the_boot_entry_starts_shim_from_our_own_directory():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    plan = plan_grub_install(inv, req, esp_device=f"{NVME}p1", **KW)
    assert plan.loader == "\\EFI\\distro\\shimx64.efi"


def test_with_secure_boot_on_the_key_is_enrolled_at_the_next_start():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    assert plan_grub_install(inv, req, esp_device=f"{NVME}p1", secure_boot=True, **KW).enrol_key
    assert not plan_grub_install(inv, req, esp_device=f"{NVME}p1", secure_boot=False, **KW).enrol_key


def test_an_isolated_installation_asks_this_computer_for_the_key_and_writes_no_boot_entry():
    # With Secure Boot on, the computer that installs is asked to enrol the
    # key at its next start, as for an internal disk; no boot entry is
    # written. Other computers enrol it from the disk.
    inv = inventory(windows_bitlocker_disk(), installed_usb_ssd())
    for scenario in (Scenario.ISOLATED, Scenario.ISOLATED_ALONGSIDE):
        plan = plan_grub_install(inv, InstallRequest(scenario, USB), esp_device="/dev/sdb1",
                                 secure_boot=True, **KW)
        assert plan.enrol_key and not plan.writes_firmware_entry
        assert not plan_grub_install(inv, InstallRequest(scenario, USB), esp_device="/dev/sdb1",
                                     secure_boot=False, **KW).enrol_key


@pytest.mark.parametrize("name", ["BOOT", "boot", "Microsoft", "", "a/b"])
def test_the_boot_loader_never_takes_a_directory_that_belongs_to_others(name):
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    kw = dict(KW, bootloader_id=name)
    with pytest.raises(SafetyViolation):
        plan_grub_install(inv, req, esp_device=f"{NVME}p1", **kw)


def test_bios_has_no_secure_boot_steps():
    inv = inventory(windows_plain_disk(), installed_usb_ssd())
    req = InstallRequest(Scenario.ISOLATED, USB, firmware=Firmware.BIOS)
    plan = plan_grub_install(inv, req, esp_device="", secure_boot=True, **KW)
    assert plan.argv[0] == "grub-install" and not plan.enrol_key and not plan.loader


def test_a_system_the_tpm_opens_asks_for_unified_kernel_images():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    plan = plan_grub_install(inv, req, esp_device=f"{NVME}p1", secure_boot=True, uki=True, **KW)
    assert "--uki" in plan.argv and plan.argv[:2] == ("/usr/libexec/distro/secureboot", "install")
    assert "--uki" not in plan_grub_install(inv, req, esp_device=f"{NVME}p1", secure_boot=True, **KW).argv


def test_unified_kernel_images_need_uefi():
    inv = inventory(windows_plain_disk(), installed_usb_ssd())
    req = InstallRequest(Scenario.ISOLATED, USB, firmware=Firmware.BIOS)
    with pytest.raises(SafetyViolation):
        plan_grub_install(inv, req, esp_device="", uki=True, **KW)
