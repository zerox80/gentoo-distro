from disks import (
    ESP, LINUX, automounted_usb_ssd, disk, inventory, part, usb_ssd,
    windows_bitlocker_disk, windows_plain_disk,
)
from diskguard import Firmware, Scenario, evaluate
from oboro_installer.choices import (
    build_request, choices_for, confirmations_for, disk_summary, selectable, untouched,
)
from oboro_installer.engine import request_from_raw

NVME = "/dev/nvme0n1"
USB = "/dev/sdb"
GIB = 1024**3
UEFI = Firmware.UEFI


def keys(choices):
    return [c.key for c in choices]


def test_an_external_disk_offers_only_the_isolated_installation(laptop):
    assert keys(choices_for(laptop, USB, UEFI, 0)) == ["isolated"]


def test_the_running_medium_cannot_be_chosen(laptop):
    assert not selectable(laptop.disk("/dev/sdc"))
    assert choices_for(laptop, "/dev/sdc", UEFI, 0) == []
    assert "installation medium" in disk_summary(laptop.disk("/dev/sdc"))


def test_the_system_disk_says_what_it_is_in_use_for():
    host = inventory(disk("sda", 500, "sata", [
        part("sda1", 500, "btrfs", LINUX, mountpoints=["/", "/home"])])).disk("/dev/sda")
    assert not selectable(host)
    assert "running now" in disk_summary(host) and "/home" in disk_summary(host)


def test_a_usb_disk_the_desktop_mounted_can_be_chosen_and_says_it_is_unmounted():
    inv = inventory(windows_bitlocker_disk(), automounted_usb_ssd())
    ssd = inv.disk(USB)
    assert selectable(ssd)
    assert "unmounted before installing" in disk_summary(ssd)
    offered = choices_for(inv, USB, UEFI, 0)
    assert keys(offered) == ["replace:/dev/sdb1", "isolated"]
    choice = offered[-1]
    needed = {c.key for c in confirmations_for(inv, USB, choice)}
    assert needed == {"erase"}
    verdict = evaluate(inv, request_from_raw(build_request(USB, choice, needed), UEFI))
    assert verdict.allowed


def test_a_partition_the_desktop_mounted_may_be_replaced_one_in_use_may_not():
    esp = part("sda1", 0.5, "vfat", ESP)
    mounted = inventory(disk("sda", 500, "sata", [
        esp, part("sda2", 100, "ext4", LINUX, mountpoints=["/run/media/liveuser/old"])]))
    assert "replace:/dev/sda2" in keys(choices_for(mounted, "/dev/sda", UEFI, 0))
    used = inventory(disk("sda", 500, "sata", [
        esp, part("sda2", 100, "ext4", LINUX, mountpoints=["/var"])]))
    assert choices_for(used, "/dev/sda", UEFI, 0) == []   # the whole disk is in use
    other = inventory(disk("sdb", 500, "sata", [esp, part("sdb2", 100, "ext4", LINUX)]),
                      disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX, mountpoints=["/var"])]))
    assert "replace:/dev/sdb2" in keys(choices_for(other, "/dev/sdb", UEFI, 0))


def test_windows_disk_lists_the_gentle_ways_before_erasing():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    assert keys(choices_for(inv, NVME, UEFI, 60 * GIB)) == ["free-space", f"replace:{NVME}p5", "whole-disk"]


def test_no_free_space_no_free_space_choice():
    inv = inventory(windows_bitlocker_disk())
    assert keys(choices_for(inv, NVME, UEFI, 2 * GIB)) == ["whole-disk"]


def test_windows_partitions_are_never_offered_for_replacement():
    inv = inventory(windows_bitlocker_disk(free_linux=True), windows_plain_disk("sda"))
    offered = keys(choices_for(inv, NVME, UEFI, 0)) + keys(choices_for(inv, "/dev/sda", UEFI, 0))
    assert [k for k in offered if k.startswith("replace:")] == [f"replace:{NVME}p5"]


def test_bios_offers_no_installation_alongside():
    inv = inventory(disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)]))
    assert keys(choices_for(inv, "/dev/sda", Firmware.BIOS, 300 * GIB)) == ["whole-disk"]


def test_isolated_install_needs_no_confirmation_on_an_empty_disk(laptop):
    choice, = choices_for(laptop, USB, UEFI, 0)
    assert confirmations_for(laptop, USB, choice) == []
    raw = build_request(USB, choice, set())
    assert evaluate(laptop, request_from_raw(raw, UEFI)).allowed


def test_every_confirmation_is_needed_before_the_windows_disk_is_erased(laptop):
    choice = choices_for(laptop, NVME, UEFI, 0)[-1]
    needed = {c.key for c in confirmations_for(laptop, NVME, choice)}
    assert needed == {"erase", "windows", "recovery-key"}
    for missing in needed:
        raw = build_request(NVME, choice, needed - {missing})
        assert not evaluate(laptop, request_from_raw(raw, UEFI)).allowed, missing
    assert evaluate(laptop, request_from_raw(build_request(NVME, choice, needed), UEFI)).allowed


def test_replacing_a_partition_releases_exactly_that_partition():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    choice = next(c for c in choices_for(inv, NVME, UEFI, 0) if c.root_partition)
    needed = {c.key for c in confirmations_for(inv, NVME, choice)}
    assert needed == {"partition", "recovery-key"}
    request = request_from_raw(build_request(NVME, choice, needed), UEFI)
    assert request.scenario is Scenario.ALONGSIDE
    assert request.replace_partitions == frozenset({f"{NVME}p5"})
    assert evaluate(inv, request).allowed
    # Without the tick the partition is not released at all.
    assert "root_partition" not in build_request(NVME, choice, {"recovery-key"})


def test_summary_names_what_stays_untouched(laptop):
    choice, = choices_for(laptop, USB, UEFI, 0)
    lines = untouched(laptop, USB, choice)
    assert any(NVME in line and "write-protected" in line for line in lines)
    assert any("firmware boot entries" in line for line in lines)
    assert not any("/dev/sdc" in line for line in lines)   # the live medium is not listed


# --- optional software -------------------------------------------------------

MANIFEST = {
    "multimedia": {"title": "Additional media formats", "description": "Plays more.", "packages": ["a/b"]},
    "nvidia-current": {"title": "NVIDIA graphics driver", "description": "Not open source.", "packages": ["x/y"]},
    "nvidia-580": {"title": "NVIDIA graphics driver (580 series)", "description": "Older.", "packages": ["x/y"]},
}


def test_without_nvidia_hardware_no_driver_is_offered():
    from oboro_installer.choices import extras_for
    offered = extras_for(MANIFEST, None)
    assert [(e.key, e.preselected) for e in offered] == [("multimedia", False)]


def test_detected_driver_comes_first_and_preselected_media_formats_stay_a_choice():
    from oboro_installer.choices import extras_for
    from oboro_installer.hardware import DriverOffer
    offer = DriverOffer("nvidia-580", "NVIDIA GeForce GTX 1060 6GB", "detected in this computer")
    offered = extras_for(MANIFEST, offer)
    assert [(e.key, e.preselected) for e in offered] == [("nvidia-580", True), ("multimedia", False)]
    assert "GTX 1060" in offered[0].detail


def test_card_without_a_matching_driver_offers_none():
    from oboro_installer.choices import extras_for
    from oboro_installer.hardware import DriverOffer
    offered = extras_for(MANIFEST, DriverOffer(None, "NVIDIA GeForce GTX 650", "too old"))
    assert [e.key for e in offered] == ["multimedia"]


def test_medium_without_extras_offers_nothing():
    from oboro_installer.choices import extras_for
    assert extras_for({}, None) == []


def test_picked_extras_are_part_of_the_request(laptop):
    choice, = choices_for(laptop, USB, UEFI, 0)
    assert build_request(USB, choice, set(), ["multimedia"])["extras"] == ["multimedia"]
    assert "extras" not in build_request(USB, choice, set(), [])


def test_erasing_a_disk_whose_esp_may_start_windows_elsewhere_asks_the_windows_question():
    inv = inventory(windows_plain_disk("sda"), disk("nvme1n1", 931, "nvme", [
        part("nvme1n1p1", 1, "vfat", ESP), part("nvme1n1p2", 900, "ext4", LINUX)]))
    target = "/dev/nvme1n1"
    choice = next(c for c in choices_for(inv, target, UEFI, 0) if c.key == "whole-disk")
    needed = {c.key: c.text for c in confirmations_for(inv, target, choice)}
    assert set(needed) == {"erase", "windows"}
    assert "EFI system partition" in needed["windows"] and "another disk" in needed["windows"]
    for missing in needed:
        raw = build_request(target, choice, set(needed) - {missing})
        assert not evaluate(inv, request_from_raw(raw, UEFI)).allowed, missing
    assert evaluate(inv, request_from_raw(build_request(target, choice, set(needed)), UEFI)).allowed


def test_a_windows_disk_still_gets_its_own_wording():
    inv = inventory(windows_plain_disk("sda"))
    choice = next(c for c in choices_for(inv, "/dev/sda", UEFI, 0) if c.key == "whole-disk")
    texts = {c.key: c.text for c in confirmations_for(inv, "/dev/sda", choice)}
    assert "deletes the Windows installation" in texts["windows"]


def test_an_external_disk_with_an_esp_and_bitlocker_elsewhere_asks_for_the_recovery_key():
    inv = inventory(windows_bitlocker_disk(), disk("sdb", 465, "usb", [
        part("sdb1", 1, "vfat", ESP), part("sdb2", 464, "ext4", LINUX)], hotplug=True))
    replace, erase = choices_for(inv, USB, UEFI, 0)
    assert (replace.key, erase.key) == ("replace:/dev/sdb2", "isolated")
    needed = {c.key for c in confirmations_for(inv, USB, erase)}
    assert needed == {"erase", "windows", "recovery-key"}
    assert evaluate(inv, request_from_raw(build_request(USB, erase, needed), UEFI)).allowed
    # Next to what is on it, the ESP Windows may start from is kept as it is.
    needed = {c.key for c in confirmations_for(inv, USB, replace)}
    assert needed == {"partition"}
    assert evaluate(inv, request_from_raw(build_request(USB, replace, needed), UEFI)).allowed


def test_free_space_is_offered_on_gpt_disks_only():
    from disks import mbr_linux_disk
    gpt = inventory(disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)]))
    assert keys(choices_for(gpt, "/dev/sda", UEFI, 300 * GIB)) == ["free-space", "whole-disk"]
    mbr = inventory(mbr_linux_disk())
    assert keys(choices_for(mbr, "/dev/sda", UEFI, 300 * GIB)) == ["whole-disk"]
    assert "MBR partition table" in disk_summary(mbr.disk("/dev/sda"))
    assert "MBR" not in disk_summary(gpt.disk("/dev/sda"))


def test_replacing_a_partition_stays_possible_on_an_mbr_disk_with_an_esp():
    from disks import mbr_linux_disk
    mbr = inventory(mbr_linux_disk(with_esp=True))
    assert keys(choices_for(mbr, "/dev/sda", UEFI, 300 * GIB)) == ["replace:/dev/sda1", "whole-disk"]


def test_an_external_mbr_disk_can_only_be_erased_and_says_why():
    stick = inventory(disk("sdb", 64, "usb", [part("sdb1", 40, "vfat", "0xc")], hotplug=True, table="dos"))
    assert "MBR partition table" in disk_summary(stick.disk("/dev/sdb"))
    assert keys(choices_for(stick, USB, UEFI, 24 * GIB)) == ["isolated"]


def test_a_disk_too_small_for_the_system_is_greyed_out_with_the_reason():
    inv = inventory(windows_bitlocker_disk(), disk("sdb", 7.4, "usb", [
        part("sdb1", 7.4, "vfat", "0xc")], hotplug=True))
    stick = inv.disk(USB)
    assert not selectable(stick)
    assert "too small" in disk_summary(stick) and "20.0 GiB" in disk_summary(stick)
    assert choices_for(inv, USB, UEFI, 0) == []


def test_a_disk_of_the_minimum_size_is_offered():
    inv = inventory(disk("sdb", 20, "usb", hotplug=True))
    assert selectable(inv.disk(USB))
    assert keys(choices_for(inv, USB, UEFI, 0)) == ["isolated"]


def test_the_size_limits_agree_with_each_other():
    from diskguard import MIN_TARGET_DISK_BYTES
    from oboro_installer.layout import ESP_SIZE_MIB, MIN_ROOT_BYTES
    # A disk that passes must hold the ESP and a root partition the layout accepts.
    assert MIN_ROOT_BYTES + ESP_SIZE_MIB * 1024**2 <= MIN_TARGET_DISK_BYTES


# --- room for an encrypted system --------------------------------------------------

def test_encryption_needs_room_for_boot_beside_the_root():
    from oboro_installer.choices import Choice, can_encrypt
    from oboro_installer.layout import BOOT_SIZE_MIB, MIN_ROOT_BYTES
    from diskguard import Scenario
    inv = inventory(windows_bitlocker_disk())
    free = Choice("free-space", Scenario.ALONGSIDE, "", "")
    boot = BOOT_SIZE_MIB * 1024**2
    assert not can_encrypt(inv, "/dev/nvme0n1", free, MIN_ROOT_BYTES)
    assert can_encrypt(inv, "/dev/nvme0n1", free, MIN_ROOT_BYTES + boot)
    whole = Choice("whole-disk", Scenario.WHOLE_DISK, "", "", erases_disk=True)
    assert can_encrypt(inv, "/dev/nvme0n1", whole, 0)


# --- making room, and the recommendation -------------------------------------------

from oboro_installer import helper, shrink as shrinking  # noqa: E402
from oboro_installer.choices import choices_for, recommended, shrink_candidates  # noqa: E402

GIB = 1024**3


def _windows_400():
    from disks import windows_plain_disk
    return inventory(windows_plain_disk())


def test_plain_windows_is_offered_to_make_room_and_that_is_recommended():
    inv = _windows_400()
    disk = inv.disk("/dev/sda")
    splits, blocked = helper.shrink_offers(disk, lambda path, fstype: 120 * GIB)
    assert list(splits) == ["/dev/sda3"] and blocked == []
    offered = choices_for(inv, "/dev/sda", Firmware.UEFI, 0, splits)
    shrink = next(c for c in offered if c.key == "shrink:/dev/sda3")
    assert shrink.split.recommended == 200 * GIB
    assert recommended(disk, offered, 0) == "shrink:/dev/sda3"
    # Erasing is never what is recommended for a disk with data.
    assert recommended(disk, [c for c in offered if c.key == "whole-disk"], 0) is None


def test_a_hibernated_windows_says_why_it_cannot_make_room():
    disk = _windows_400().disk("/dev/sda")

    def smallest(path, fstype):
        raise shrinking.ShrinkError("windows-hibernated")

    splits, blocked = helper.shrink_offers(disk, smallest)
    assert splits == {} and blocked == [{"partition": "/dev/sda3", "code": "windows-hibernated"}]


def test_a_full_windows_has_no_room_to_give():
    disk = _windows_400().disk("/dev/sda")
    splits, blocked = helper.shrink_offers(disk, lambda path, fstype: 390 * GIB)
    assert splits == {} and blocked[0]["code"] == "no-room"


def test_bitlocker_and_windows_own_partitions_are_never_candidates():
    disk = inventory(windows_bitlocker_disk()).disk("/dev/nvme0n1")
    assert shrink_candidates(disk) == []


def test_enough_free_space_is_recommended_over_shrinking():
    inv = _windows_400()
    disk = inv.disk("/dev/sda")
    splits, _ = helper.shrink_offers(disk, lambda path, fstype: 120 * GIB)
    offered = choices_for(inv, "/dev/sda", Firmware.UEFI, 80 * GIB, splits)
    assert recommended(disk, offered, 80 * GIB) == "free-space"
    offered = choices_for(inv, "/dev/sda", Firmware.UEFI, 20 * GIB, splits)
    assert recommended(disk, offered, 20 * GIB) == "shrink:/dev/sda3"


def test_shrinking_asks_for_a_backup_and_puts_the_partition_in_the_request():
    inv = _windows_400()
    splits, _ = helper.shrink_offers(inv.disk("/dev/sda"), lambda path, fstype: 120 * GIB)
    choice = next(c for c in choices_for(inv, "/dev/sda", Firmware.UEFI, 0, splits) if c.split)
    keys = [c.key for c in confirmations_for(inv, "/dev/sda", choice)]
    assert "backup" in keys and "erase" not in keys and "partition" not in keys
    assert "shrink_partition" not in build_request("/dev/sda", choice, set())
    assert build_request("/dev/sda", choice, {"backup"})["shrink_partition"] == "/dev/sda3"
