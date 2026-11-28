import time

from oboro_updater import snapshots

UUID = "99038f15-f694-4156-b8ea-bfe17924531d"


def test_root_on_the_system_subvolume():
    root = snapshots.parse_root(f"/dev/sda2[/@] btrfs {UUID}")
    assert root == {"device": "/dev/sda2", "subvol": "@", "fstype": "btrfs", "uuid": UUID}
    assert snapshots.running_snapshot(root) is None


def test_root_started_from_a_restore_point():
    root = snapshots.parse_root(f"/dev/nvme0n1p5[/@snapshots/update-20261128-140355] btrfs {UUID}")
    assert snapshots.running_snapshot(root) == "update-20261128-140355"


def test_root_that_is_not_a_subvolume_and_garbage():
    assert snapshots.parse_root(f"/dev/sda2 ext4 {UUID}")["subvol"] == ""
    assert snapshots.parse_root("") is None
    assert snapshots.running_snapshot(None) is None


def test_names_sort_by_time_and_read_as_dates():
    name = snapshots.snapshot_name(time.strptime("2026-11-28 14:03:55", "%Y-%m-%d %H:%M:%S"))
    assert name == "update-20261128-140355"
    assert snapshots.label(name) == "2026-11-28 14:03"
    assert snapshots.label("something-else") == "something-else"


FSTAB = """# Written by the installer.
UUID=abc  /      btrfs  subvol=@,noatime,compress=zstd:1      0 0
UUID=abc  /home  btrfs  subvol=@home,noatime,compress=zstd:1  0 0
UUID=1234-ABCD  /boot/efi  vfat  umask=0077  0 2
"""


def test_only_the_root_entry_of_fstab_is_repointed():
    changed = snapshots.fstab_for(FSTAB, "@snapshots/update-1")
    lines = changed.splitlines()
    assert "subvol=@snapshots/update-1,noatime,compress=zstd:1" in lines[1]
    assert "subvol=@home," in lines[2] and lines[3].split()[1] == "/boot/efi"
    assert lines[0] == "# Written by the installer."
    # ... and back again when a restore point becomes the system.
    assert "subvol=@,noatime" in snapshots.fstab_for(changed, "@").splitlines()[1]


def test_kernel_arguments_keep_everything_but_the_root():
    cmdline = ("BOOT_IMAGE=/@/boot/kernel-6.18.65-gentoo-dist-bin root=UUID=abc ro "
               "rootflags=subvol=@ quiet modprobe.blacklist=nouveau rd.driver.blacklist=nouveau")
    assert snapshots.kernel_args(cmdline) == ["quiet", "modprobe.blacklist=nouveau", "rd.driver.blacklist=nouveau"]


def test_newest_kernel_and_its_initrds_are_found():
    names = ["grub", "kernel-6.18.9-gentoo-dist-bin", "kernel-6.18.65-gentoo-dist-bin",
             "kernel-6.18.65-gentoo-dist-bin.old", "initramfs-6.18.65-gentoo-dist-bin.img",
             "initramfs-6.18.9-gentoo-dist-bin.img", "amd-uc.img", "intel-uc.img"]
    kernel, initrds = snapshots.boot_files(names)
    assert kernel == "kernel-6.18.65-gentoo-dist-bin"       # 65 is newer than 9
    assert initrds == ["intel-uc.img", "amd-uc.img", "initramfs-6.18.65-gentoo-dist-bin.img"]
    assert snapshots.boot_files(["grub", "efi"]) is None


def test_boot_menu_lists_restore_points_with_their_own_kernels():
    entries = [{"name": "update-20261128-140355", "kernel": "kernel-6.18.65", "initrds": ["initramfs-6.18.65.img"]},
               {"name": "update-20261120-090000", "kernel": "kernel-6.18.60", "initrds": []}]
    cfg = snapshots.custom_cfg(UUID, entries, ["quiet"])
    assert f'--id {snapshots.SUBMENU_ID}' in cfg
    assert 'menuentry "Before the update of 2026-11-28 14:03" --id oboro-update-20261128-140355' in cfg
    assert (f"linux /@snapshots/update-20261128-140355/boot/kernel-6.18.65 root=UUID={UUID} ro "
            "rootflags=subvol=@snapshots/update-20261128-140355 quiet") in cfg
    assert "initrd /@snapshots/update-20261128-140355/boot/initramfs-6.18.65.img" in cfg
    assert cfg.count("menuentry ") == 2 and cfg.count("initrd ") == 1
    assert cfg.count("{") == cfg.count("}")


def test_no_restore_points_no_submenu():
    assert "submenu" not in snapshots.custom_cfg(UUID, [], ["quiet"])


def test_only_the_newest_restore_points_are_kept():
    names = [f"update-2026110{i}-120000" for i in range(1, 6)] + ["replaced-20261101-000000"]
    assert snapshots.to_prune(names, keep=3) == ["update-20261101-120000", "update-20261102-120000"]
    assert snapshots.to_prune(names[:2], keep=3) == []


def test_the_note_about_a_running_update_is_not_part_of_a_restore_point():
    assert "var/lib/oboro-updater/state.json" in snapshots.LEFTOVERS
