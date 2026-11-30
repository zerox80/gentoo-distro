import pytest

from disks import (
    LINUX, automounted_usb_ssd, disk, inventory, part, usb_ssd, windows_bitlocker_disk,
    windows_plain_disk,
)
from diskguard import (
    Firmware, InstallRequest, Operation, OpKind, SafetyViolation, Scenario,
    check_operations, evaluate, lock_commands, protection_plan, unlock_commands,
)

NVME = "/dev/nvme0n1"
USB = "/dev/sdb"
ESP_TYPE = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"


def codes(messages):
    return {m.split(":", 1)[0] for m in messages}


# --- installing on an external SSD: the rest of the machine is untouchable ---

def test_isolated_install_on_empty_usb_ssd_is_allowed_without_any_confirmation(laptop):
    verdict = evaluate(laptop, InstallRequest(Scenario.ISOLATED, USB))
    assert verdict.allowed
    assert "bitlocker-present" in codes(verdict.warnings)


def test_isolated_install_write_blocks_every_other_disk_and_the_firmware(laptop):
    plan = protection_plan(laptop, InstallRequest(Scenario.ISOLATED, USB))
    locked = set(plan.readonly_devices)
    assert {NVME, f"{NVME}p1", f"{NVME}p2", f"{NVME}p3", f"{NVME}p4"} <= locked
    assert not any(dev.startswith(USB) for dev in locked)
    assert plan.lock_firmware_variables
    assert plan.backup_esps == ()
    assert NVME in plan.backup_partition_tables


def test_isolated_install_may_not_write_elsewhere_or_touch_boot_entries(laptop):
    req = InstallRequest(Scenario.ISOLATED, USB)
    ok = [Operation(OpKind.NEW_TABLE, USB), Operation(OpKind.CREATE, USB)]
    assert check_operations(laptop, req, ok) == []
    bad = [
        Operation(OpKind.WRITE_FILES, f"{NVME}p1"),  # the internal ESP
        Operation(OpKind.FORMAT, f"{NVME}p3"),
        Operation(OpKind.NVRAM),
    ]
    assert codes(check_operations(laptop, req, bad)) == {"cross-disk-write", "nvram-forbidden"}
    assert len(check_operations(laptop, req, bad)) == 3


def test_external_disk_cannot_be_installed_in_a_mode_that_touches_the_computer(laptop):
    for scenario in (Scenario.WHOLE_DISK, Scenario.ALONGSIDE):
        verdict = evaluate(laptop, InstallRequest(scenario, USB, recovery_key_confirmed=True))
        assert "external-needs-isolated" in codes(verdict.blockers)


def test_erasing_a_disk_with_data_needs_confirmation_of_that_very_disk():
    inv = inventory(windows_bitlocker_disk(), usb_ssd(empty=False))
    assert "erase-not-confirmed" in codes(evaluate(inv, InstallRequest(Scenario.ISOLATED, USB)).blockers)
    wrong = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=NVME)
    assert "erase-not-confirmed" in codes(evaluate(inv, wrong).blockers)
    right = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB)
    assert evaluate(inv, right).allowed


def test_the_disk_we_run_from_is_never_a_target(laptop):
    verdict = evaluate(laptop, InstallRequest(Scenario.ISOLATED, "/dev/sdc", confirmed_erase_of="/dev/sdc"))
    assert "target-in-use" in codes(verdict.blockers)
    assert "installation medium" in " ".join(verdict.blockers)


def test_the_host_system_disk_is_never_a_target():
    host = disk("sda", 500, "sata", [
        part("sda1", 1, "vfat", mountpoints=["/boot/efi"]),
        part("sda2", 499, "btrfs", LINUX, mountpoints=["/", "/home"]),
    ])
    verdict = evaluate(inventory(host), InstallRequest(Scenario.WHOLE_DISK, "/dev/sda",
                                                       confirmed_erase_of="/dev/sda"))
    assert "target-in-use" in codes(verdict.blockers)
    assert "/home" in " ".join(verdict.blockers)


def test_a_disk_the_desktop_mounted_is_a_valid_target_with_a_warning():
    inv = inventory(windows_bitlocker_disk(), automounted_usb_ssd())
    req = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB)
    verdict = evaluate(inv, req)
    assert verdict.allowed
    assert "target-mounted" in codes(verdict.warnings)
    assert "/run/media/liveuser/Data" in " ".join(verdict.warnings)


def test_a_desktop_mounted_partition_can_still_be_replaced_alongside():
    mounted = disk("sda", 500, "sata", [
        part("sda1", 0.5, "vfat", ESP_TYPE),
        part("sda2", 100, "ext4", LINUX, mountpoints=["/run/media/liveuser/old"]),
    ])
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", replace_partitions=frozenset({"/dev/sda2"}))
    assert evaluate(inventory(mounted), req).allowed
    system = disk("sda", 500, "sata", [
        part("sda1", 0.5, "vfat", ESP_TYPE),
        part("sda2", 100, "ext4", LINUX, mountpoints=["/var"]),
    ])
    assert "target-in-use" in codes(evaluate(inventory(system), req).blockers)


def test_unknown_and_read_only_targets_are_rejected(laptop):
    assert not evaluate(laptop, InstallRequest(Scenario.ISOLATED, "/dev/sdz")).allowed
    inv = inventory(disk("sdb", 100, "usb", ro=True))
    assert "target-read-only" in codes(evaluate(inv, InstallRequest(Scenario.ISOLATED, USB)).blockers)


# --- wiping the Windows disk only ever happens on purpose --------------------

def test_erasing_the_windows_disk_needs_every_confirmation(laptop):
    verdict = evaluate(laptop, InstallRequest(Scenario.WHOLE_DISK, NVME))
    assert codes(verdict.blockers) == {
        "erase-not-confirmed", "windows-would-be-destroyed", "bitlocker-key-unconfirmed",
    }
    half = InstallRequest(Scenario.WHOLE_DISK, NVME, confirmed_erase_of=NVME, recovery_key_confirmed=True)
    assert codes(evaluate(laptop, half).blockers) == {"windows-would-be-destroyed"}
    full = InstallRequest(Scenario.WHOLE_DISK, NVME, confirmed_erase_of=NVME,
                          confirmed_destroy_windows=True, recovery_key_confirmed=True)
    assert evaluate(laptop, full).allowed


def test_second_internal_disk_next_to_bitlocker_needs_the_recovery_key():
    inv = inventory(windows_bitlocker_disk(), disk("nvme1n1", 931, "nvme"))
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/nvme1n1")
    assert codes(evaluate(inv, req).blockers) == {"bitlocker-key-unconfirmed"}
    assert evaluate(inv, InstallRequest(Scenario.WHOLE_DISK, "/dev/nvme1n1", recovery_key_confirmed=True)).allowed
    plan = protection_plan(inv, req)
    assert NVME in plan.readonly_devices and not plan.lock_firmware_variables


# --- dual boot on the same disk ---------------------------------------------

@pytest.fixture
def dualboot():
    """BitLocker Windows plus a 200 GiB ext4 partition the user wants to reuse."""
    return inventory(windows_bitlocker_disk(free_linux=True))


def test_alongside_bitlocker_requires_the_recovery_key(dualboot):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, replace_partitions=frozenset({f"{NVME}p5"}))
    assert codes(evaluate(dualboot, req).blockers) == {"bitlocker-key-unconfirmed"}
    confirmed = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                               replace_partitions=frozenset({f"{NVME}p5"}))
    verdict = evaluate(dualboot, confirmed)
    assert verdict.allowed and "bitlocker-no-chainload" in codes(verdict.warnings)


@pytest.mark.parametrize("victim, code", [
    ("p1", "protected-partition"),   # ESP
    ("p2", "protected-partition"),   # Microsoft reserved
    ("p3", "bitlocker-partition"),   # BitLocker C:
    ("p4", "protected-partition"),   # Windows recovery
])
def test_windows_partitions_can_never_be_replaced_alongside(dualboot, victim, code):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({NVME + victim}))
    assert code in codes(evaluate(dualboot, req).blockers)


def test_bitlocker_volume_is_never_shrunk(dualboot):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         shrink_partitions=frozenset({f"{NVME}p3"}))
    assert "bitlocker-resize" in codes(evaluate(dualboot, req).blockers)


def test_plain_ntfs_may_be_shrunk_when_the_user_asks_for_it():
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda3"}))
    assert evaluate(inv, req).allowed
    ops = [Operation(OpKind.RESIZE, "/dev/sda3"), Operation(OpKind.CREATE, "/dev/sda")]
    assert check_operations(inv, req, ops) == []


def test_partitions_of_another_disk_cannot_be_released(dualboot):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({"/dev/sdb1"}))
    assert "foreign-partition" in codes(evaluate(dualboot, req).blockers)


def test_alongside_operations_are_limited_to_free_space_and_released_partitions(dualboot):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({f"{NVME}p5"}))
    allowed = [
        Operation(OpKind.FORMAT, f"{NVME}p5"),
        Operation(OpKind.DELETE, f"{NVME}p5"),
        Operation(OpKind.CREATE, NVME),
        Operation(OpKind.WRITE_FILES, f"{NVME}p1"),  # our own directory on the ESP
        Operation(OpKind.NVRAM),
    ]
    assert check_operations(dualboot, req, allowed) == []
    forbidden = [
        Operation(OpKind.NEW_TABLE, NVME),
        Operation(OpKind.FORMAT, f"{NVME}p1"),       # never format the shared ESP
        Operation(OpKind.RESIZE, f"{NVME}p1"),
        Operation(OpKind.DELETE, f"{NVME}p2"),
        Operation(OpKind.FORMAT, f"{NVME}p3"),
        Operation(OpKind.RESIZE, f"{NVME}p3"),
        Operation(OpKind.WRITE_FILES, f"{NVME}p3"),
        Operation(OpKind.DELETE, f"{NVME}p4"),
        Operation(OpKind.BOOT_CODE, NVME),
        Operation(OpKind.FORMAT, "/dev/sdb1"),
    ]
    violations = check_operations(dualboot, req, forbidden)
    assert len(violations) == len(forbidden)


def test_released_esp_is_still_not_formatted(dualboot):
    # Even if a broken UI put the ESP on the release list, the last gate holds.
    req = InstallRequest(Scenario.ALONGSIDE, NVME, replace_partitions=frozenset({f"{NVME}p1"}))
    assert check_operations(dualboot, req, [Operation(OpKind.FORMAT, f"{NVME}p1")]) != []


def test_alongside_protection_locks_kept_partitions_and_backs_up_the_esp(dualboot):
    req = InstallRequest(Scenario.ALONGSIDE, NVME, recovery_key_confirmed=True,
                         replace_partitions=frozenset({f"{NVME}p5"}))
    plan = protection_plan(dualboot, req)
    assert set(plan.readonly_devices) == {f"{NVME}p2", f"{NVME}p3", f"{NVME}p4"}
    assert plan.backup_esps == (f"{NVME}p1",)
    assert not plan.lock_firmware_variables


def test_bios_dual_boot_with_windows_is_refused():
    inv = inventory(windows_plain_disk())
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", firmware=Firmware.BIOS)
    assert "bios-dualboot-unsupported" in codes(evaluate(inv, req).blockers)


def test_erase_scenarios_reject_alongside_only_options(laptop):
    req = InstallRequest(Scenario.ISOLATED, USB, replace_partitions=frozenset({f"{NVME}p3"}))
    assert "request-inconsistent" in codes(evaluate(laptop, req).blockers)


# --- locking ----------------------------------------------------------------

def test_lock_and_unlock_are_symmetric(laptop):
    plan = protection_plan(laptop, InstallRequest(Scenario.ISOLATED, USB))
    lock, unlock = lock_commands(plan), unlock_commands(plan)
    assert len(lock) == len(unlock) == len(plan.readonly_devices) + 1
    assert ["blockdev", "--setro", NVME] in lock
    assert ["blockdev", "--setrw", NVME] in unlock
    assert lock[-1][:3] == ["mount", "-o", "remount,ro"]


def test_devices_that_were_already_read_only_are_left_alone():
    inv = inventory(disk("sda", 100, "sata", ro=True), disk("sdb", 100, "usb"))
    plan = protection_plan(inv, InstallRequest(Scenario.ISOLATED, USB))
    assert plan.readonly_devices == ()


def test_protection_plan_for_a_missing_disk_raises(laptop):
    with pytest.raises(SafetyViolation):
        protection_plan(laptop, InstallRequest(Scenario.ISOLATED, "/dev/sdz"))


# --- erasing the ESP that may start a Windows on another disk ------------------

def windows_and_a_linux_disk(second_has_esp=True, second_name="nvme1n1", second_tran="nvme"):
    parts = [part(f"{second_name}p1", 1, "vfat", ESP_TYPE)] if second_has_esp else []
    parts.append(part(f"{second_name}p2", 900, "ext4", LINUX))
    return inventory(windows_plain_disk("sda"), disk(second_name, 931, second_tran, parts))


def test_erasing_a_disk_with_an_esp_needs_the_windows_confirmation_when_windows_is_elsewhere():
    inv = windows_and_a_linux_disk()
    target = "/dev/nvme1n1"
    req = InstallRequest(Scenario.WHOLE_DISK, target, confirmed_erase_of=target)
    assert codes(evaluate(inv, req).blockers) == {"windows-boot-at-risk"}
    confirmed = InstallRequest(Scenario.WHOLE_DISK, target, confirmed_erase_of=target,
                               confirmed_destroy_windows=True)
    assert evaluate(inv, confirmed).allowed


def test_the_same_holds_for_an_external_disk_that_holds_an_esp():
    inv = windows_and_a_linux_disk(second_name="sdb", second_tran="usb")
    req = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB)
    assert codes(evaluate(inv, req).blockers) == {"windows-boot-at-risk"}
    assert evaluate(inv, InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB,
                                        confirmed_destroy_windows=True)).allowed


def test_no_windows_confirmation_without_an_esp_or_without_windows_elsewhere():
    no_esp = windows_and_a_linux_disk(second_has_esp=False)
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/nvme1n1", confirmed_erase_of="/dev/nvme1n1")
    assert evaluate(no_esp, req).allowed
    linux_only = inventory(disk("nvme1n1", 931, "nvme", [
        part("nvme1n1p1", 1, "vfat", ESP_TYPE), part("nvme1n1p2", 900, "ext4", LINUX)]))
    assert evaluate(linux_only, req).allowed


def test_a_disk_that_holds_windows_itself_gets_the_windows_message_only_once():
    inv = inventory(windows_plain_disk("sda"))
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/sda", confirmed_erase_of="/dev/sda")
    assert codes(evaluate(inv, req).blockers) == {"windows-would-be-destroyed"}


def test_with_bitlocker_erasing_that_esp_also_needs_the_recovery_key_even_when_isolated():
    inv = inventory(windows_bitlocker_disk(), disk("sdb", 465, "usb", [
        part("sdb1", 1, "vfat", ESP_TYPE), part("sdb2", 464, "ext4", LINUX)], hotplug=True))
    req = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB, confirmed_destroy_windows=True)
    assert codes(evaluate(inv, req).blockers) == {"bitlocker-key-unconfirmed"}
    assert evaluate(inv, InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB,
                                        confirmed_destroy_windows=True,
                                        recovery_key_confirmed=True)).allowed


@pytest.mark.parametrize("scenario, name, tran", [
    (Scenario.WHOLE_DISK, "nvme1n1", "nvme"),
    (Scenario.ISOLATED, "sdb", "usb"),
])
def test_the_esp_of_an_erased_disk_is_backed_up_first(scenario, name, tran):
    inv = windows_and_a_linux_disk(second_name=name, second_tran=tran)
    plan = protection_plan(inv, InstallRequest(scenario, f"/dev/{name}"))
    assert plan.backup_esps == (f"/dev/{name}p1",)
    no_esp = windows_and_a_linux_disk(second_has_esp=False)
    assert protection_plan(no_esp, InstallRequest(Scenario.WHOLE_DISK, "/dev/nvme1n1")).backup_esps == ()


# --- installing into free space needs a GPT disk ------------------------------

def test_free_space_on_an_mbr_disk_is_refused_not_converted():
    from disks import mbr_linux_disk
    inv = inventory(mbr_linux_disk())
    verdict = evaluate(inv, InstallRequest(Scenario.ALONGSIDE, "/dev/sda"))
    assert codes(verdict.blockers) == {"table-not-gpt"}
    assert "MBR" in verdict.blockers[0] and "never converts" in verdict.blockers[0]


def test_free_space_on_a_disk_with_an_unknown_table_type_is_refused_too():
    raw = disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)], table="")
    verdict = evaluate(inventory(raw), InstallRequest(Scenario.ALONGSIDE, "/dev/sda"))
    assert codes(verdict.blockers) == {"table-not-gpt"} and "unknown" in verdict.blockers[0]


def test_free_space_on_a_gpt_disk_is_fine():
    inv = inventory(disk("sda", 500, "sata", [part("sda1", 100, "ext4", LINUX)]))
    assert evaluate(inv, InstallRequest(Scenario.ALONGSIDE, "/dev/sda")).allowed


def test_replacing_a_partition_never_touches_the_table_so_mbr_is_fine():
    from disks import mbr_linux_disk
    inv = inventory(mbr_linux_disk(with_esp=True))
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", replace_partitions=frozenset({"/dev/sda1"}))
    assert evaluate(inv, req).allowed


def test_erasing_a_whole_mbr_disk_is_fine():
    from disks import mbr_linux_disk
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/sda", confirmed_erase_of="/dev/sda")
    assert evaluate(inventory(mbr_linux_disk()), req).allowed


# --- a disk that is erased must be big enough for the system ------------------

def stick(size_gib, name="sdb"):
    return inventory(windows_bitlocker_disk(), disk(name, size_gib, "usb", [
        part(f"{name}1", size_gib, "vfat", "0xc")], hotplug=True))


def test_an_8_gb_stick_is_refused_before_it_is_erased():
    req = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB)
    verdict = evaluate(stick(7.4), req)
    assert codes(verdict.blockers) == {"target-too-small"}
    assert "7.4 GiB" in verdict.blockers[0] and "20.0 GiB" in verdict.blockers[0]


def test_the_smallest_disk_that_is_accepted_is_exactly_the_minimum():
    req = InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB)
    assert evaluate(stick(20), req).allowed
    assert "target-too-small" in codes(evaluate(stick(20 - 1 / 1024), req).blockers)


def test_an_internal_whole_disk_install_needs_the_minimum_too():
    inv = inventory(disk("sda", 16, "sata", [part("sda1", 16, "ext4", LINUX)]))
    req = InstallRequest(Scenario.WHOLE_DISK, "/dev/sda", confirmed_erase_of="/dev/sda")
    assert codes(evaluate(inv, req).blockers) == {"target-too-small"}
    empty = inventory(disk("sda", 16, "sata"))
    assert codes(evaluate(empty, InstallRequest(Scenario.WHOLE_DISK, "/dev/sda")).blockers) == {"target-too-small"}


def test_an_empty_card_reader_is_not_a_disk_to_install_to():
    reader = inventory(disk("sdb", 0, "usb", hotplug=True, rm=True))
    assert "target-too-small" in codes(evaluate(reader, InstallRequest(Scenario.ISOLATED, USB)).blockers)


def test_the_size_rule_is_about_erasing_not_about_free_space():
    # Alongside has its own check on the free region (see layout).
    inv = inventory(disk("sda", 18, "sata", [part("sda1", 1, "ext4", LINUX)]))
    assert "target-too-small" not in codes(evaluate(inv, InstallRequest(Scenario.ALONGSIDE, "/dev/sda")).blockers)


def test_a_request_for_a_drive_is_refused_for_another_drive_at_the_same_name():
    usb = disk("sdb", 465, "usb", [part("sdb1", 465, "exfat", LINUX)], hotplug=True)
    usb.update(serial="DRIVE-A", model="Portable SSD")
    machine = inventory(windows_bitlocker_disk(), usb)
    identity = machine.disk(USB).identity

    same = evaluate(machine, InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB,
                                            target_identity=identity))
    assert same.allowed

    usb.update(serial="DRIVE-B")
    other = evaluate(inventory(windows_bitlocker_disk(), usb),
                     InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB,
                                    target_identity=identity))
    assert "target-changed" in codes(other.blockers)

    # A request that does not say which drive keeps being judged by its name.
    unnamed = evaluate(inventory(windows_bitlocker_disk(), usb),
                       InstallRequest(Scenario.ISOLATED, USB, confirmed_erase_of=USB))
    assert unnamed.allowed


# --- shrinking to make room ---------------------------------------------------------

def _linux_disk(fstype="ext4", mounted=None):
    from disks import ESP, LINUX, disk, part
    return inventory(disk("sda", 500, "sata", [
        part("sda1", 1, "vfat", ESP), part("sda2", 499, fstype, LINUX, mountpoints=mounted)]))


@pytest.mark.parametrize("fstype", ["ext4", "ext3", "btrfs", "ntfs"])
def test_a_linux_or_plain_windows_file_system_may_be_shrunk(fstype):
    inv = _linux_disk(fstype)
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda2"}))
    assert evaluate(inv, req).allowed
    ops = [Operation(OpKind.RESIZE, "/dev/sda2"), Operation(OpKind.CREATE, "/dev/sda")]
    assert check_operations(inv, req, ops) == []


def test_xfs_cannot_be_shrunk():
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda2"}))
    assert "shrink-unsupported" in codes(evaluate(_linux_disk("xfs"), req).blockers)


def test_the_esp_and_a_mounted_partition_are_never_shrunk():
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda1"}))
    assert "protected-partition" in codes(evaluate(_linux_disk(), req).blockers)
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda2"}))
    assert "partition-in-use" in codes(evaluate(_linux_disk(mounted=["/"]), req).blockers)


def test_one_partition_is_shrunk_at_a_time_and_none_while_another_is_replaced():
    from disks import ESP, LINUX, disk, part
    inv = inventory(disk("sda", 500, "sata", [part("sda1", 1, "vfat", ESP), part("sda2", 200, "ext4", LINUX),
                                              part("sda3", 299, "ext4", LINUX)]))
    two = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda2", "/dev/sda3"}))
    assert "request-inconsistent" in codes(evaluate(inv, two).blockers)
    mixed = InstallRequest(Scenario.ALONGSIDE, "/dev/sda", shrink_partitions=frozenset({"/dev/sda2"}),
                           replace_partitions=frozenset({"/dev/sda3"}))
    assert "request-inconsistent" in codes(evaluate(inv, mixed).blockers)


def test_a_partition_that_is_not_released_is_never_resized():
    req = InstallRequest(Scenario.ALONGSIDE, "/dev/sda")
    assert check_operations(_linux_disk(), req, [Operation(OpKind.RESIZE, "/dev/sda2")])
