import pytest

from conftest import ESP, disk, inventory, part, windows_bitlocker_disk, windows_plain_disk
from diskguard import Firmware, InstallRequest, SafetyViolation, Scenario, plan_grub_install

NVME = "/dev/nvme0n1"
USB = "/dev/sdb"
KW = dict(esp_mountpoint="/boot/efi", boot_directory="/boot", bootloader_id="distro")


def installed_usb_ssd():
    """The USB SSD after partitioning: its own ESP plus the root file system."""
    return disk("sdb", 465, "usb", [part("sdb1", 1, "vfat", ESP), part("sdb2", 464, "btrfs")], hotplug=True)


def test_external_install_boots_from_its_own_esp_and_leaves_the_firmware_alone():
    inv = inventory(windows_bitlocker_disk(), installed_usb_ssd())
    plan = plan_grub_install(inv, InstallRequest(Scenario.ISOLATED, USB), esp_device="/dev/sdb1", **KW)
    assert "--removable" in plan.argv and "--no-nvram" in plan.argv
    assert not any(a.startswith("--bootloader-id") for a in plan.argv)
    assert not plan.writes_firmware_entry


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
    assert "--bootloader-id=distro" in plan.argv and plan.writes_firmware_entry


def test_dual_boot_uses_its_own_directory_and_never_the_fallback_loader():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    plan = plan_grub_install(inv, req, esp_device=f"{NVME}p1", **KW)
    assert "--bootloader-id=distro" in plan.argv
    assert not {"--removable", "--force-extra-removable", "--no-nvram"} & set(plan.argv)
    assert plan.writes_firmware_entry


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
