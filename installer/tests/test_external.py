"""An external disk next to what is on it, and a size of the user's own for
the new system: the rest of the disk, or of its free space, stays free."""
import pytest

from disks import ESP, LINUX, MS_DATA, disk, inventory, part, windows_bitlocker_disk
from diskguard import (
    Firmware, InstallRequest, OpKind, Scenario, check_operations, evaluate, protection_plan,
)
from diskguard.bootloader import plan_grub_install
from oboro_installer import helper
from oboro_installer.choices import (
    build_request, can_encrypt, choices_for, confirmations_for, recommended, size_range,
    untouched_items,
)
from oboro_installer.engine import parse_largest_free_region, request_from_raw
from oboro_installer.layout import (
    BOOT_SIZE_MIB, ESP_SIZE_MIB, MIN_ROOT_BYTES, Labels, LayoutError, free_region_max, plan_layout,
    whole_disk_max,
)

USB = "/dev/sdb"
NVME = "/dev/nvme0n1"
UEFI = Firmware.UEFI
GIB = 1024**3
MIB = 1024**2
LABELS = Labels("e5e5")


def keys(offered):
    return [c.key for c in offered]


def blank_and_exfat():
    """A 2 TB SSD in a USB enclosure, prepared on another computer: 400 GB
    left without a file system for Linux, the rest exFAT for data."""
    return disk("sdb", 1863, "usb", [
        part("sdb1", 372.5, None, MS_DATA),
        part("sdb2", 1490, "exfat", MS_DATA),
    ], hotplug=True)


def exfat_and_free():
    """The same SSD with only the exFAT partition: 400 GB unallocated behind it."""
    return disk("sdb", 1863, "usb", [part("sdb1", 1490, "exfat", MS_DATA)], hotplug=True)


# --- what is offered ----------------------------------------------------------

def test_an_external_disk_with_free_space_offers_it_first_and_keeps_the_rest():
    inv = inventory(windows_bitlocker_disk(), exfat_and_free())
    offered = choices_for(inv, USB, UEFI, 372 * GIB)
    assert keys(offered) == ["free-space", "replace:/dev/sdb1", "isolated"]
    free = offered[0]
    assert free.scenario is Scenario.ISOLATED_ALONGSIDE and not free.erases_disk
    assert recommended(inv.disk(USB), offered, 372 * GIB) == "free-space"
    # Nothing to tick: nothing is erased, and with BitLocker on the other disk
    # no recovery key either, because nothing outside this disk changes.
    assert confirmations_for(inv, USB, free) == []
    items = untouched_items(inv, USB, free)
    assert {"kind": "firmware"} in items
    assert {"kind": "partitions", "partitions": ["/dev/sdb1"]} in items
    assert {"kind": "disk", "disk": NVME} in items
    verdict = evaluate(inv, request_from_raw(build_request(USB, free, set()), UEFI))
    assert verdict.allowed, verdict.blockers


def test_a_partition_left_without_a_file_system_is_recommended_and_the_exfat_kept():
    inv = inventory(blank_and_exfat())
    offered = choices_for(inv, USB, UEFI, 0)
    assert keys(offered) == ["replace:/dev/sdb1", "replace:/dev/sdb2", "isolated"]
    assert recommended(inv.disk(USB), offered, 0) == "replace:/dev/sdb1"
    blank = offered[0]
    assert blank.scenario is Scenario.ISOLATED_ALONGSIDE
    assert "EFI system partition is made" in blank.detail
    needed = {c.key for c in confirmations_for(inv, USB, blank)}
    assert needed == {"partition"}
    req = request_from_raw(build_request(USB, blank, needed), UEFI)
    assert req.replace_partitions == {"/dev/sdb1"}
    assert evaluate(inv, req).allowed
    assert can_encrypt(inv, USB, blank, 0)
    assert {"kind": "partitions", "partitions": ["/dev/sdb2"]} in untouched_items(inv, USB, blank)


def test_an_external_disk_with_an_esp_that_starts_windows_keeps_it():
    inv = inventory(disk("sdb", 465, "usb", [
        part("sdb1", 0.25, "vfat", ESP), part("sdb2", 300, "ntfs", MS_DATA)], hotplug=True))
    # NTFS is never replaced, and 165 GiB are free behind it.
    assert keys(choices_for(inv, USB, UEFI, 165 * GIB)) == ["free-space", "isolated"]


def test_next_to_what_is_on_an_external_disk_needs_uefi_and_gpt():
    inv = inventory(exfat_and_free())
    assert keys(choices_for(inv, USB, Firmware.BIOS, 372 * GIB)) == ["isolated"]
    mbr = inventory(disk("sdb", 1863, "usb", [part("sdb1", 1490, "exfat", "0x7")],
                         hotplug=True, table="dos"))
    assert keys(choices_for(mbr, USB, UEFI, 372 * GIB)) == ["isolated"]


def test_too_little_free_space_or_too_small_a_partition_is_not_offered():
    inv = inventory(disk("sdb", 120, "usb", [
        part("sdb1", 100, "exfat", MS_DATA), part("sdb2", 16.5, None, MS_DATA)], hotplug=True))
    # 16.5 GiB hold the root but not the ESP the disk lacks; 3 GiB free hold nothing.
    assert keys(choices_for(inv, USB, UEFI, 3 * GIB)) == ["replace:/dev/sdb1", "isolated"]


# --- the rules ----------------------------------------------------------------

def test_an_external_disk_may_not_be_installed_alongside_with_a_boot_entry():
    inv = inventory(exfat_and_free())
    verdict = evaluate(inv, InstallRequest(Scenario.ALONGSIDE, USB))
    assert any(b.startswith("external-needs-isolated") for b in verdict.blockers)


def test_isolated_alongside_is_for_external_disks_only():
    inv = inventory(windows_bitlocker_disk())
    verdict = evaluate(inv, InstallRequest(Scenario.ISOLATED_ALONGSIDE, NVME, recovery_key_confirmed=True))
    assert any(b.startswith("isolated-alongside-internal") for b in verdict.blockers)


def test_isolated_alongside_never_touches_firmware_variables_or_kept_partitions():
    inv = inventory(windows_bitlocker_disk(), blank_and_exfat())
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB, replace_partitions=frozenset({"/dev/sdb1"}))
    assert check_operations(inv, req, [OpKind_nvram()]) == [
        "nvram-forbidden: an isolated installation never changes firmware boot entries"]
    from diskguard import Operation
    assert check_operations(inv, req, [Operation(OpKind.FORMAT, "/dev/sdb2")]) == [
        "format-forbidden: /dev/sdb2"]
    assert check_operations(inv, req, [Operation(OpKind.NEW_TABLE, USB)])[0].startswith("table-rewrite")
    plan = protection_plan(inv, req)
    assert plan.lock_firmware_variables
    assert "/dev/sdb2" in plan.readonly_devices and "/dev/sdb1" not in plan.readonly_devices
    assert NVME in plan.readonly_devices


def OpKind_nvram():
    from diskguard import Operation
    return Operation(OpKind.NVRAM)


def test_the_boot_loader_goes_to_the_removable_path_without_a_boot_entry():
    inv = inventory(blank_and_exfat())
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB, replace_partitions=frozenset({"/dev/sdb1"}))
    plan = plan_grub_install(inv, req, esp_device="/dev/sdb1", esp_mountpoint="/boot/efi",
                             boot_directory="/boot", bootloader_id="oboro", secure_boot=True)
    assert "--removable" in plan.argv and not plan.writes_firmware_entry and not plan.enrol_key
    assert plan.loader_directory == "EFI/BOOT"


# --- the layout ---------------------------------------------------------------

def test_replacing_a_partition_of_an_external_disk_without_esp_makes_one_in_its_place():
    inv = inventory(blank_and_exfat())
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB, replace_partitions=frozenset({"/dev/sdb1"}))
    first, last = 2048, 2048 + int(372.5 * GIB) // 512 - 1
    layout = plan_layout(inv, req, LABELS, root_partition="/dev/sdb1", root_region=(1, first, last))
    (argv, stdin), = layout.commands
    esp_end = first + ESP_SIZE_MIB * MIB // 512 - 1
    assert argv == ("sgdisk", "--delete=1",
                    f"--new=1:{first}:{esp_end}", "--typecode=1:ef00", f"--change-name=1:{LABELS.esp}",
                    f"--new=0:{esp_end + 1}:{last}", "--typecode=0:8304",
                    f"--change-name=0:{LABELS.root}", USB)
    assert stdin is None and layout.creates_esp and layout.reuse_esp is None
    assert [op.kind for op in layout.operations] == [OpKind.DELETE, OpKind.CREATE]
    assert check_operations(inv, req, list(layout.operations)) == []


def test_an_encrypted_system_in_place_of_a_partition_gets_esp_boot_and_root():
    inv = inventory(blank_and_exfat())
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB, replace_partitions=frozenset({"/dev/sdb1"}))
    layout = plan_layout(inv, req, LABELS, root_partition="/dev/sdb1", encrypt=True,
                         root_region=(1, 2048, 2048 + int(372.5 * GIB) // 512 - 1))
    argv = layout.commands[0][0]
    names = [a.split(":", 1)[1] for a in argv if a.startswith("--change-name")]
    assert names == [LABELS.esp, LABELS.boot, LABELS.root]
    assert layout.encrypt and check_operations(inv, req, list(layout.operations)) == []


def test_an_external_partition_is_formatted_in_place_when_the_disk_has_an_esp():
    inv = inventory(disk("sdb", 465, "usb", [
        part("sdb1", 0.25, "vfat", ESP), part("sdb2", 200, "ext4", LINUX)], hotplug=True))
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB, replace_partitions=frozenset({"/dev/sdb2"}))
    layout = plan_layout(inv, req, LABELS, root_partition="/dev/sdb2")
    assert layout.commands == () and layout.reuse_root == "/dev/sdb2" and layout.reuse_esp == "/dev/sdb1"
    assert [op.kind for op in layout.operations] == [OpKind.FORMAT, OpKind.WRITE_FILES]
    assert check_operations(inv, req, list(layout.operations)) == []


def test_an_internal_disk_without_esp_still_cannot_have_a_partition_replaced():
    inv = inventory(disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)]))
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", replace_partitions=frozenset({"/dev/sda1"}))
    with pytest.raises(LayoutError, match="no EFI system partition"):
        plan_layout(inv, req, LABELS, root_partition="/dev/sda1", root_region=(1, 2048, 9999999))


def test_a_size_of_its_own_on_a_disk_that_is_erased_leaves_the_rest_free():
    inv = inventory(disk("sdb", 1863, "usb", hotplug=True))
    req = InstallRequest(Scenario.ISOLATED, USB)
    layout = plan_layout(inv, req, LABELS, oboro_size=400 * 1024 * MIB)
    script = layout.commands[0][1]
    assert f'size={400 * 1024 - ESP_SIZE_MIB}MiB, type=4F68BCE3' in script
    assert "unallocated" in layout.notes[0]
    encrypted = plan_layout(inv, req, LABELS, oboro_size=400 * 1024 * MIB, encrypt=True)
    assert f'size={400 * 1024 - ESP_SIZE_MIB - BOOT_SIZE_MIB}MiB' in encrypted.commands[0][1]
    # Without a size the root takes the rest, as before.
    assert "size=" not in plan_layout(inv, req, LABELS).commands[0][1].splitlines()[-1]


@pytest.mark.parametrize("size", [MIN_ROOT_BYTES, 2000 * GIB, 400 * GIB + 1])
def test_a_size_that_does_not_fit_is_refused(size):
    inv = inventory(disk("sdb", 1863, "usb", hotplug=True))
    with pytest.raises(LayoutError):
        plan_layout(inv, InstallRequest(Scenario.ISOLATED, USB), LABELS, oboro_size=size)


def test_a_size_of_its_own_in_free_space_starts_at_its_first_mib():
    inv = inventory(exfat_and_free())
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB)
    region = (3124758528 + 100, 3907029134)             # the 372 GiB behind the exFAT
    layout = plan_layout(inv, req, LABELS, largest_free_bytes=372 * GIB, free_region=region,
                         oboro_size=100 * GIB)
    argv = layout.commands[0][0]
    start = -(-region[0] // 2048) * 2048
    esp_end = start + ESP_SIZE_MIB * MIB // 512 - 1
    assert f"--new=0:{start}:{esp_end}" in argv
    assert f"--new=0:{esp_end + 1}:{start + 100 * GIB // 512 - 1}" in argv
    assert "--largest-new=0" not in argv
    assert [op.kind for op in layout.operations] == [OpKind.CREATE]
    assert check_operations(inv, req, list(layout.operations)) == []
    with pytest.raises(LayoutError, match="do not fit"):
        plan_layout(inv, req, LABELS, largest_free_bytes=372 * GIB, free_region=region,
                    oboro_size=free_region_max(*region) + MIB)
    with pytest.raises(LayoutError, match="position of the free space"):
        plan_layout(inv, req, LABELS, largest_free_bytes=372 * GIB, oboro_size=100 * GIB)


def test_the_size_range_matches_what_the_layout_accepts():
    inv = inventory(disk("sdb", 1863, "usb", hotplug=True), exfat_and_free())
    whole, = choices_for(inv, USB, UEFI, 0)
    smallest, largest = size_range(inv.disk(USB), whole, UEFI, 0, encryptable=True)
    assert largest == whole_disk_max(inv.disk(USB).size)
    req = InstallRequest(Scenario.ISOLATED, USB)
    for size in (smallest, largest):
        for encrypt in (False, True):
            plan_layout(inv, req, LABELS, oboro_size=size, encrypt=encrypt)

    ext = inventory(exfat_and_free())
    region = (3124758528 + 7, 3907029134)
    free_bytes = (region[1] - region[0] + 1) * 512
    choice = choices_for(ext, USB, UEFI, free_bytes)[0]
    smallest, largest = size_range(ext.disk(USB), choice, UEFI, free_bytes, encryptable=True)
    assert largest <= free_region_max(*region)
    req = InstallRequest(Scenario.ISOLATED_ALONGSIDE, USB)
    for size in (smallest, largest):
        for encrypt in (False, True):
            plan_layout(ext, req, LABELS, largest_free_bytes=free_bytes, free_region=region,
                        oboro_size=size, encrypt=encrypt)


def test_a_partition_that_is_replaced_has_no_size_to_pick():
    inv = inventory(blank_and_exfat())
    replace = choices_for(inv, USB, UEFI, 0)[0]
    assert size_range(inv.disk(USB), replace, UEFI, 0, encryptable=True) is None


def test_the_helper_tells_the_window_the_range():
    inv = inventory(exfat_and_free())
    target = inv.disk(USB)
    free = 372 * GIB
    described = [helper.describe_choice(inv, target, c, free, UEFI)
                 for c in choices_for(inv, USB, UEFI, free)]
    by_key = {d["key"]: d for d in described}
    assert by_key["free-space"]["scenario"] == "isolated-alongside"
    assert by_key["free-space"]["size"] == {
        "min": MIN_ROOT_BYTES + (BOOT_SIZE_MIB + ESP_SIZE_MIB) * MIB, "max": free - MIB}
    assert by_key["replace:/dev/sdb1"]["size"] is None
    assert by_key["replace:/dev/sdb1"]["creates_esp"] is True
    assert by_key["isolated"]["size"]["max"] == whole_disk_max(target.size)


def test_the_largest_free_region_is_read_with_its_position():
    listing = """Disk /dev/sdb: 1.82 TiB, 2000398934016 bytes, 3907029168 sectors
Units: sectors of 1 * 512 = 512 bytes

      Start        End    Sectors         Size
       2048       4095       2048      1048576
 3124758528 3907029134  782270607 400522550784
"""
    assert parse_largest_free_region(listing) == (3124758528, 3907029134, 400522550784)
    assert parse_largest_free_region("nothing free\n") is None
