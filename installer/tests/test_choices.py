from conftest import LINUX, disk, inventory, part, usb_ssd, windows_bitlocker_disk, windows_plain_disk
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
    assert "running now" in disk_summary(laptop.disk("/dev/sdc"))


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
