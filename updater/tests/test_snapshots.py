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
    assert 'menuentry "Before the update of 2026-11-28 14:03" --unrestricted --id oboro-update-20261128-140355' in cfg
    # A boot menu locked against editing (a system the TPM opens) still starts them.
    assert 'submenu "Oboro OS restore points" --unrestricted' in cfg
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


# --- an encrypted system: the kernels are on a /boot partition of its own ----------

import pytest  # noqa: E402

KERNEL = "6.18.9-gentoo-dist-bin"     # the kernel the fixtures in conftest.py install

BOOT_UUID = "6c1b3e44-0000-4000-8000-0000000000b0"


@pytest.fixture
def encrypted(btrfs, paths, monkeypatch):
    boot = paths / "bootpart"
    (boot / "grub").mkdir(parents=True)
    (boot / f"kernel-{KERNEL}").write_text("kernel")
    (boot / f"initramfs-{KERNEL}.img").write_text("initramfs")
    (boot / "intel-uc.img").write_text("microcode")
    for name in (f"kernel-{KERNEL}", f"initramfs-{KERNEL}.img"):
        (btrfs.top / "@/boot" / name).unlink()          # the subvolume's /boot is a mount point
    (btrfs.top / f"@/lib/modules/{KERNEL}").mkdir(parents=True)
    monkeypatch.setattr(snapshots, "BOOT", boot)
    btrfs.boot_uuid = BOOT_UUID
    return boot


def test_a_restore_point_keeps_its_kernel_on_the_boot_partition(btrfs, encrypted):
    snaps = snapshots.Snapshots(btrfs)
    assert snaps.create("update-20261201-100000")
    kept = encrypted / "oboro-restore/update-20261201-100000"
    assert sorted(p.name for p in kept.iterdir()) == sorted([f"kernel-{KERNEL}", f"initramfs-{KERNEL}.img",
                                                              "intel-uc.img"])
    cfg = (encrypted / "grub/custom.cfg").read_text()
    assert f"search --no-floppy --fs-uuid --set=root {BOOT_UUID}" in cfg and "insmod ext2" in cfg
    assert (f"linux /oboro-restore/update-20261201-100000/kernel-{KERNEL} root=UUID={UUID} ro "
            "rootflags=subvol=@snapshots/update-20261201-100000") in cfg
    assert not (btrfs.top / "@/boot/grub/custom.cfg").exists()


def test_the_boot_menu_of_an_encrypted_system_keeps_its_arguments(btrfs, encrypted, paths):
    (paths / "cmdline").write_text(f"BOOT_IMAGE=/kernel-{KERNEL} root=UUID={UUID} ro rootflags=subvol=@ "
                                   "rd.luks.name=abc=oboro-root rd.vconsole.keymap=de quiet")
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    cfg = (encrypted / "grub/custom.cfg").read_text()
    assert "rd.luks.name=abc=oboro-root rd.vconsole.keymap=de quiet" in cfg


def test_pruned_and_discarded_restore_points_take_their_kernel_with_them(btrfs, encrypted):
    snaps = snapshots.Snapshots(btrfs)
    names = [f"update-2026120{i}-100000" for i in range(1, 6)]
    for name in names:
        snaps.create(name)
    snaps.prune()
    left = sorted(p.name for p in (encrypted / "oboro-restore").iterdir())
    assert left == names[-3:]
    snaps.discard(names[-1])
    assert sorted(p.name for p in (encrypted / "oboro-restore").iterdir()) == names[-3:-1]


def test_keeping_a_restore_point_puts_its_kernel_back_and_drops_the_newer_one(btrfs, encrypted):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    # The update then installed a newer kernel, with its modules in @ only.
    newer = "6.18.12-gentoo-dist-bin"
    (encrypted / f"kernel-{newer}").write_text("new kernel")
    (encrypted / f"initramfs-{newer}.img").write_text("new initramfs")
    (encrypted / f"kernel-{KERNEL}").unlink()
    (encrypted / f"initramfs-{KERNEL}.img").unlink()
    (btrfs.top / f"@/lib/modules/{newer}").mkdir(parents=True)
    snaps.keep("update-20261201-100000")
    names = {p.name for p in encrypted.iterdir()}
    assert f"kernel-{KERNEL}" in names and f"initramfs-{KERNEL}.img" in names
    assert f"kernel-{newer}" not in names and f"initramfs-{newer}.img" not in names
    assert btrfs.ran(f"grub-mkconfig -o {encrypted}/grub/grub.cfg")


def test_without_a_boot_partition_nothing_is_copied(btrfs, paths, monkeypatch):
    monkeypatch.setattr(snapshots, "BOOT", paths / "no-boot-partition")
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    assert not (paths / "no-boot-partition").exists()
    assert "@snapshots/update-20261201-100000/boot/kernel-" in btrfs.read("@/boot/grub/custom.cfg")
