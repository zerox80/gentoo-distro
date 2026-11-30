import pytest

from disks import ESP, LINUX, disk, inventory, part, usb_ssd, windows_bitlocker_disk
from diskguard import Firmware, InstallRequest, OpKind, Scenario, check_operations
from oboro_installer.layout import MIN_ROOT_BYTES, Labels, LayoutError, plan_layout

NVME = "/dev/nvme0n1"
USB = "/dev/sdb"
LABELS = Labels("t35t")
GIB = 1024**3


def kinds(layout):
    return [op.kind for op in layout.operations]


def test_isolated_layout_creates_esp_and_root_on_the_target_only(laptop):
    req = InstallRequest(Scenario.ISOLATED, USB)
    layout = plan_layout(laptop, req, LABELS)
    (argv, script), = layout.commands
    assert argv[0] == "sfdisk" and argv[-1] == USB
    assert "label: gpt" in script
    assert f'name="{LABELS.esp}"' in script and f'name="{LABELS.root}"' in script
    assert layout.creates_esp and layout.reuse_esp is None
    assert OpKind.NVRAM not in kinds(layout)
    assert check_operations(laptop, req, list(layout.operations)) == []


def test_whole_disk_layout_registers_a_firmware_entry():
    inv = inventory(disk("sda", 500, "sata"))
    layout = plan_layout(inv, InstallRequest(Scenario.WHOLE_DISK, "/dev/sda"), LABELS)
    assert OpKind.NVRAM in kinds(layout) and OpKind.BOOT_CODE not in kinds(layout)


def test_bios_layout_has_a_bios_boot_partition_and_no_esp():
    inv = inventory(disk("sda", 500, "sata"))
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/sda", firmware=Firmware.BIOS)
    layout = plan_layout(inv, req, LABELS)
    script = layout.commands[0][1]
    assert LABELS.bios in script and LABELS.esp not in script
    assert not layout.creates_esp and OpKind.BOOT_CODE in kinds(layout)
    assert check_operations(inv, req, list(layout.operations)) == []


def test_alongside_uses_free_space_and_the_existing_esp():
    inv = inventory(windows_bitlocker_disk())
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    layout = plan_layout(inv, req, LABELS, largest_free_bytes=200 * GIB)
    (argv, script), = layout.commands
    assert argv[0] == "sgdisk" and script is None and argv[-1] == NVME
    assert "--largest-new=0" in argv
    assert not any(a.startswith("--new=") for a in argv)      # no second ESP
    assert not any(a.startswith(("--zap", "--delete", "--clear")) or a in ("-o", "-Z", "-z", "-d") for a in argv)
    assert layout.reuse_esp == f"{NVME}p1" and not layout.creates_esp
    assert check_operations(inv, req, list(layout.operations)) == []


def test_alongside_without_enough_free_space_says_how_to_get_it():
    inv = inventory(windows_bitlocker_disk())
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    for free in (None, 0, MIN_ROOT_BYTES - 1):
        with pytest.raises(LayoutError, match="from inside Windows"):
            plan_layout(inv, req, LABELS, largest_free_bytes=free)


def test_alongside_can_replace_a_released_partition_without_touching_the_table():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({f"{NVME}p5"}))
    layout = plan_layout(inv, req, LABELS, root_partition=f"{NVME}p5")
    assert layout.commands == ()
    assert layout.reuse_root == f"{NVME}p5" and layout.reuse_esp == f"{NVME}p1"
    assert check_operations(inv, req, list(layout.operations)) == []


@pytest.mark.parametrize("victim", ["p1", "p2", "p3", "p4"])
def test_windows_partitions_are_never_accepted_as_root(victim):
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    with pytest.raises(LayoutError, match="not released"):
        plan_layout(inv, req, LABELS, root_partition=NVME + victim)


def test_root_partition_must_be_on_the_target_disk():
    inv = inventory(windows_bitlocker_disk(), usb_ssd(empty=False))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({"/dev/sdb1"}))
    with pytest.raises(LayoutError, match="not a partition of"):
        plan_layout(inv, req, LABELS, root_partition="/dev/sdb1")


def test_alongside_creates_an_esp_only_when_the_disk_has_none():
    data_disk = disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)])
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda")
    layout = plan_layout(inventory(data_disk), req, LABELS, largest_free_bytes=300 * GIB)
    argv = layout.commands[0][0]
    assert layout.creates_esp and any(a.startswith("--new=0:0:+") for a in argv)


def test_two_esps_on_one_disk_are_refused():
    odd = disk("sda", 500, "sata", [part("sda1", 0.5, "vfat", ESP), part("sda2", 0.5, "vfat", ESP)])
    with pytest.raises(LayoutError, match="more than one"):
        plan_layout(inventory(odd), InstallRequest(Scenario.ALONGSIDE, "/dev/sda"), LABELS,
                    largest_free_bytes=300 * GIB)


def test_alongside_on_bios_is_refused():
    inv = inventory(disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)]))
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", firmware=Firmware.BIOS)
    with pytest.raises(LayoutError, match="UEFI"):
        plan_layout(inv, req, LABELS, largest_free_bytes=300 * GIB)


def test_free_space_listing_is_parsed_from_the_numeric_rows():
    from oboro_installer.engine import parse_largest_free
    listing = """Unpartitioned space out/windows.img: 18.73 GiB, 20109590528 bytes, 39276544 sectors
Units: sectors of 1 * 512 = 512 bytes
Sector size (logical/physical): 512 bytes / 512 bytes

   Start      End  Sectors        Size
    2048     4095     2048     1048576
25733120 65009663 39276544 20109590528
"""
    assert parse_largest_free(listing) == 20109590528
    assert parse_largest_free("") == 0
    assert parse_largest_free("Unpartitioned space /dev/sda: 0 B, 0 bytes, 0 sectors\n") == 0


def test_free_space_on_an_mbr_disk_is_refused_because_sgdisk_would_not_save():
    from disks import mbr_linux_disk
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda")
    for inv in (inventory(mbr_linux_disk()), inventory(mbr_linux_disk(with_esp=True))):
        with pytest.raises(LayoutError, match="MBR partition table"):
            plan_layout(inv, req, LABELS, largest_free_bytes=300 * GIB)


def test_replacing_a_partition_on_an_mbr_disk_needs_no_table_change():
    from disks import mbr_linux_disk
    inv = inventory(mbr_linux_disk(with_esp=True))
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", replace_partitions=frozenset({"/dev/sda1"}))
    layout = plan_layout(inv, req, LABELS, root_partition="/dev/sda1")
    assert layout.commands == () and layout.reuse_esp == "/dev/sda3"


# --- an encrypted system: /boot of its own, the root in LUKS ---------------------

from oboro_installer.layout import BOOT_SIZE_MIB  # noqa: E402


def test_an_encrypted_whole_disk_gets_esp_boot_and_root_in_that_order():
    inv = inventory(disk("sda", 500, "sata"))
    layout = plan_layout(inv, InstallRequest(Scenario.WHOLE_DISK, "/dev/sda"), LABELS, encrypt=True)
    script = layout.commands[0][1]
    lines = [l for l in script.splitlines() if "name=" in l]
    assert [LABELS.esp in lines[0], LABELS.boot in lines[1], LABELS.root in lines[2]] == [True] * 3
    assert f"size={BOOT_SIZE_MIB}MiB" in lines[1] and layout.encrypt


def test_an_encrypted_bios_install_has_bios_boot_boot_and_root():
    inv = inventory(disk("sda", 500, "sata"))
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/sda", firmware=Firmware.BIOS)
    script = plan_layout(inv, req, LABELS, encrypt=True).commands[0][1]
    assert script.index(LABELS.bios) < script.index(LABELS.boot) < script.index(LABELS.root)


def test_an_unencrypted_install_has_no_boot_partition():
    inv = inventory(disk("sda", 500, "sata"))
    layout = plan_layout(inv, InstallRequest(Scenario.WHOLE_DISK, "/dev/sda"), LABELS)
    assert LABELS.boot not in layout.commands[0][1] and not layout.encrypt


def test_encrypted_next_to_windows_puts_boot_and_root_into_the_free_space():
    inv = inventory(windows_bitlocker_disk())
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    layout = plan_layout(inv, req, LABELS, largest_free_bytes=200 * GIB, encrypt=True)
    argv = layout.commands[0][0]
    assert argv.index(f"--change-name=0:{LABELS.boot}") < argv.index("--largest-new=0")
    assert not any(a.startswith(("--delete", "--zap", "--clear")) for a in argv)
    assert check_operations(inv, req, list(layout.operations)) == []


def test_encryption_needs_room_for_boot_as_well():
    inv = inventory(windows_bitlocker_disk())
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True)
    just_enough_unencrypted = MIN_ROOT_BYTES
    plan_layout(inv, req, LABELS, largest_free_bytes=just_enough_unencrypted)
    with pytest.raises(LayoutError, match="no free region"):
        plan_layout(inv, req, LABELS, largest_free_bytes=just_enough_unencrypted, encrypt=True)


def test_an_encrypted_system_replaces_a_partition_between_its_own_two_sectors():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({f"{NVME}p5"}))
    first, last = 100_000_000, 100_000_000 + 200 * GIB // 512 - 1
    layout = plan_layout(inv, req, LABELS, root_partition=f"{NVME}p5", encrypt=True,
                         root_region=(5, first, last))
    (argv, _), = layout.commands
    boot_end = first + BOOT_SIZE_MIB * 1024**2 // 512 - 1
    assert "--delete=5" in argv and f"--new=5:{first}:{boot_end}" in argv
    assert f"--new=0:{boot_end + 1}:{last}" in argv
    assert layout.reuse_root is None and layout.reuse_esp == f"{NVME}p1"
    assert check_operations(inv, req, list(layout.operations)) == []


def test_only_the_released_partition_may_be_deleted_for_an_encrypted_system():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({f"{NVME}p5"}))
    layout = plan_layout(inv, req, LABELS, root_partition=f"{NVME}p5", encrypt=True,
                         root_region=(5, 1, 2))
    # The plan deletes p5; the rules would refuse the same for a Windows partition.
    assert kinds(layout) .count(OpKind.DELETE) == 1
    from diskguard import Operation
    assert check_operations(inv, req, [Operation(OpKind.DELETE, f"{NVME}p3")])


def test_replacing_with_encryption_needs_gpt_and_the_position():
    from disks import mbr_linux_disk
    inv = inventory(mbr_linux_disk(with_esp=True))
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", replace_partitions=frozenset({"/dev/sda1"}))
    with pytest.raises(LayoutError, match="needs GPT"):
        plan_layout(inv, req, LABELS, root_partition="/dev/sda1", encrypt=True, root_region=(1, 1, 2))
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    req = InstallRequest(Scenario.ALONGSIDE, NVME, replace_partitions=frozenset({f"{NVME}p5"}))
    with pytest.raises(LayoutError, match="position"):
        plan_layout(inv, req, LABELS, root_partition=f"{NVME}p5", encrypt=True)


# --- making room by shrinking a partition --------------------------------------------

from oboro_installer.layout import Shrink  # noqa: E402

FIRST, LAST = 2099200, 2099200 + 400 * GIB // 512 - 1


def _shrink(new_gib, partition="/dev/sda3", number=3):
    return Shrink(partition=partition, number=number, first=FIRST, last=LAST,
                  new_size=new_gib * GIB, fstype="ntfs")


def test_shrinking_keeps_the_partition_where_it_is_and_fills_what_it_gave_up():
    from disks import windows_plain_disk
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda3"}))
    layout = plan_layout(inv, req, LABELS, shrink=_shrink(200))
    (sfdisk, size), (sgdisk, _) = layout.commands
    assert sfdisk[:2] == ("sfdisk", "--no-reread") and "-N" in sfdisk and sfdisk[-1] == "/dev/sda"
    assert size == f",{200 * GIB // 512}\n"                       # the size only: start and type stay
    new_last = FIRST + 200 * GIB // 512 - 1
    assert f"--new=0:{new_last + 1}:{LAST}" in sgdisk           # already on a MiB boundary
    assert f"--change-name=0:{LABELS.root}" in sgdisk
    assert layout.reuse_esp == "/dev/sda1" and layout.shrink == ("/dev/sda3", "ntfs", 200 * GIB)
    assert kinds(layout)[:2] == [OpKind.RESIZE, OpKind.CREATE]
    assert check_operations(inv, req, list(layout.operations)) == []


def test_shrinking_for_an_encrypted_system_puts_boot_first():
    from disks import windows_plain_disk
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda3"}))
    sgdisk = plan_layout(inv, req, LABELS, shrink=_shrink(200), encrypt=True).commands[1][0]
    assert sgdisk.index(f"--change-name=0:{LABELS.boot}") < sgdisk.index(f"--change-name=0:{LABELS.root}")


def test_shrinking_a_disk_without_esp_makes_one_in_the_room():
    data = disk("sda", 500, "sata", [part("sda1", 450, "ext4", LINUX)])
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda1"}))
    layout = plan_layout(inventory(data), req, LABELS, shrink=_shrink(200, "/dev/sda1", 1))
    sgdisk = layout.commands[1][0]
    assert layout.creates_esp and f"--change-name=0:{LABELS.esp}" in sgdisk


def test_shrinking_needs_room_and_a_released_partition():
    from disks import windows_plain_disk
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda3"}))
    with pytest.raises(LayoutError, match="leaves"):
        plan_layout(inv, req, LABELS, shrink=_shrink(390))
    with pytest.raises(LayoutError, match="not released"):
        plan_layout(inv, InstallRequest(Scenario.ALONGSIDE, "/dev/sda"), LABELS, shrink=_shrink(200))
    with pytest.raises(LayoutError, match="would not get smaller"):
        plan_layout(inv, req, LABELS, shrink=_shrink(401))
