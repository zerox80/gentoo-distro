import json

from oboro_installer.hardware import PciDevice, load_supported, nvidia_offer, pci_devices

ALL = {"nvidia-current", "nvidia-580", "multimedia"}

# Shaped like NVIDIA's supported-gpus.json.
SUPPORTED = {"chips": [
    {"devid": "0x2504", "name": "NVIDIA GeForce RTX 3060", "features": ["dlss"]},
    {"devid": "0x1C03", "name": "NVIDIA GeForce GTX 1060 6GB", "legacybranch": "580.xx"},
    {"devid": "0x0FC6", "name": "NVIDIA GeForce GTX 650", "legacybranch": "470.xx"},
    {"devid": "0x1F95", "name": "NVIDIA GeForce GTX 1650 Ti", "subdevid": "0x1111"},
    {"devid": "0x1F95", "name": "NVIDIA GeForce GTX 1650 Ti with Max-Q Design", "subdevid": "0x2222"},
    {"devid": "broken", "name": "ignored"},
    {"name": "also ignored"},
]}


def chips(tmp_path):
    path = tmp_path / "supported-gpus.json"
    path.write_text(json.dumps(SUPPORTED))
    return load_supported(path)


def gpu(device, vendor=0x10DE, device_class=0x030000, slot="0000:01:00.0"):
    return PciDevice(slot, vendor, device, device_class)


def test_current_card_gets_the_current_driver(tmp_path):
    offer = nvidia_offer([gpu(0x2504)], chips(tmp_path), ALL)
    assert offer.component == "nvidia-current" and "RTX 3060" in offer.device_name


def test_card_dropped_by_the_current_driver_gets_the_580_series(tmp_path):
    offer = nvidia_offer([gpu(0x1C03)], chips(tmp_path), ALL)
    assert offer.component == "nvidia-580" and "GTX 1060" in offer.device_name


def test_very_old_card_is_left_to_the_open_source_driver(tmp_path):
    offer = nvidia_offer([gpu(0x0FC6)], chips(tmp_path), ALL)
    assert offer.component is None and "470.xx" in offer.reason


def test_unknown_card_is_not_given_a_driver_on_a_guess(tmp_path):
    offer = nvidia_offer([gpu(0xFFFF)], chips(tmp_path), ALL)
    assert offer.component is None and "not in the driver's list" in offer.reason


def test_no_nvidia_card_no_offer(tmp_path):
    intel = gpu(0x9A49, vendor=0x8086)
    nvidia_audio = gpu(0x228B, device_class=0x040300)      # HDMI audio of a GeForce
    assert nvidia_offer([intel, nvidia_audio], chips(tmp_path), ALL) is None


def test_laptop_with_intel_and_nvidia_is_offered_the_nvidia_driver(tmp_path):
    devices = [gpu(0x9A49, vendor=0x8086, slot="0000:00:02.0"), gpu(0x1F95, device_class=0x030200)]
    assert nvidia_offer(devices, chips(tmp_path), ALL).component == "nvidia-current"


def test_driver_missing_from_the_medium_is_not_offered(tmp_path):
    offer = nvidia_offer([gpu(0x1C03)], chips(tmp_path), {"nvidia-current", "multimedia"})
    assert offer.component is None and "not on this installation medium" in offer.reason


def test_missing_or_broken_list_means_no_offer(tmp_path):
    assert load_supported(tmp_path / "nope.json") == {}
    (tmp_path / "bad.json").write_text("{not json")
    assert load_supported(tmp_path / "bad.json") == {}
    assert nvidia_offer([gpu(0x2504)], {}, ALL).component is None


def test_pci_devices_are_read_from_sysfs(tmp_path):
    for slot, vendor, device, cls in (("0000:00:02.0", "0x8086", "0x9a49", "0x030000"),
                                      ("0000:01:00.0", "0x10de", "0x2504", "0x030000")):
        d = tmp_path / "bus/pci/devices" / slot
        d.mkdir(parents=True)
        (d / "vendor").write_text(vendor + "\n")
        (d / "device").write_text(device + "\n")
        (d / "class").write_text(cls + "\n")
    (tmp_path / "bus/pci/devices/0000:02:00.0").mkdir()          # unreadable device
    found = pci_devices(tmp_path)
    assert [(d.vendor, d.device, d.is_display) for d in found] == [(0x8086, 0x9A49, True), (0x10DE, 0x2504, True)]
