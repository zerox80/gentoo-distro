import shutil
import time
from pathlib import Path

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
    # Each clears the menu and says what it does before it reads its kernel.
    lines = cfg.splitlines()
    assert cfg.count("    clear\n    echo 'Loading the restore point ...'\n") == 2
    assert lines[lines.index("    clear") + 2].startswith("    linux ")


def test_no_restore_points_no_submenu():
    assert "submenu" not in snapshots.custom_cfg(UUID, [], ["quiet"])


def test_only_the_newest_restore_points_are_kept():
    names = [f"update-2026110{i}-120000" for i in range(1, 6)] + ["replaced-20261101-000000"]
    assert snapshots.to_prune(names, keep=3) == ["update-20261101-120000", "update-20261102-120000"]
    assert snapshots.to_prune(names[:2], keep=3) == []


def test_the_note_about_a_running_update_is_not_part_of_a_restore_point():
    assert "var/lib/oboro-updater/state.json" in snapshots.LEFTOVERS


# --- an encrypted system: the kernels are on a /boot partition of its own ----------

import os  # noqa: E402
import stat  # noqa: E402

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
    assert (encrypted / "grub/grub.cfg").read_text() == btrfs.MENU


def test_without_a_boot_partition_nothing_is_copied(btrfs, paths, monkeypatch):
    monkeypatch.setattr(snapshots, "BOOT", paths / "no-boot-partition")
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    assert not (paths / "no-boot-partition").exists()
    assert "@snapshots/update-20261201-100000/boot/kernel-" in btrfs.read("@/boot/grub/custom.cfg")


# --- a system the TPM opens: signed kernel images, one per restore point ---------

@pytest.fixture
def ukis(encrypted, paths, monkeypatch):
    config = paths / "etc/oboro/secureboot/config"
    config.parent.mkdir(parents=True)
    config.write_text("ESP=/boot/efi\nID=oboro\nUKI=yes\n")
    monkeypatch.setattr(snapshots, "SECUREBOOT_CONFIG", config)
    return encrypted


def test_the_tool_says_whether_the_system_starts_from_kernel_images(tmp_path):
    config = tmp_path / "config"
    assert not snapshots.uki_mode(config)
    config.write_text("ESP=/boot/efi\nUKI=no\n")
    assert not snapshots.uki_mode(config)
    config.write_text("ESP=/boot/efi\nUKI=yes\n")
    assert snapshots.uki_mode(config)
    assert snapshots.uki_file(["kernel-6.18.9", "oboro-6.18.9.efi", "notes"]) == "oboro-6.18.9.efi"
    assert snapshots.uki_file(["kernel-6.18.9"]) is None


def test_a_kernel_image_entry_is_chainloaded_with_nothing_passed_to_it():
    entries = [{"name": "update-20261128-140355", "uki": "oboro-6.18.65.efi"}]
    cfg = snapshots.custom_cfg(UUID, entries, ["quiet", "init=/bin/sh"], boot_uuid=BOOT_UUID)
    assert ("    clear\n    echo 'Loading the restore point ...'\n"
            "    chainloader /oboro-restore/update-20261128-140355/oboro-6.18.65.efi\n") in cfg
    # The image carries its own command line, the subvolume included.
    assert "linux " not in cfg and "initrd " not in cfg and "init=/bin/sh" not in cfg
    assert cfg.count("{") == cfg.count("}")


def test_a_restore_point_gets_a_kernel_image_of_its_own(btrfs, ukis):
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    assert btrfs.ran(f"{snapshots.SECUREBOOT_TOOL} restore-uki update-20261201-100000 "
                     "@snapshots/update-20261201-100000")
    kept = ukis / "oboro-restore/update-20261201-100000"
    assert [p.name for p in kept.iterdir()] == [f"oboro-{KERNEL}.efi"]      # no bare kernel
    cfg = (ukis / "grub/custom.cfg").read_text()
    assert f"chainloader /oboro-restore/update-20261201-100000/oboro-{KERNEL}.efi" in cfg
    assert "linux " not in cfg


def test_a_bare_kernel_kept_from_before_is_no_boot_entry_any_more(btrfs, ukis):
    old = ukis / "oboro-restore/update-20261101-100000"
    old.mkdir(parents=True)
    (old / f"kernel-{KERNEL}").write_text("kernel")
    btrfs.restore_point("update-20261101-100000")
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    cfg = (ukis / "grub/custom.cfg").read_text()
    assert "update-20261101-100000" not in cfg and "update-20261201-100000" in cfg


def test_keeping_a_restore_point_unpacks_its_image_and_makes_the_system_images_anew(btrfs, ukis):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    btrfs.running = "@snapshots/update-20261201-100000"       # started from the boot menu
    snaps.keep("update-20261201-100000")
    image = ukis / f"oboro-restore/update-20261201-100000/oboro-{KERNEL}.efi"
    assert btrfs.ran(f"{snapshots.SECUREBOOT_TOOL} unpack-uki {image}")
    # Every image anew, from the kept system's own kernels and initramfs.
    refresh = btrfs.calls.index(f"{snapshots.SECUREBOOT_TOOL} refresh --all")
    assert refresh < btrfs.calls.index(btrfs.ran("grub-mkconfig -o ")[0])
    assert (ukis / "grub/grub.cfg").read_text() == btrfs.MENU


def test_with_kernel_images_a_restore_point_is_kept_only_from_itself(btrfs, ukis):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    # From the current system its images would be made from the current
    # system's kernels and initramfs, not the restore point's.
    with pytest.raises(snapshots.SnapshotError, match="start it from the boot menu"):
        snaps.keep("update-20261201-100000")
    assert "@.new" not in btrfs.top_level() and not btrfs.ran("unpack-uki")


# --- /boot is not encrypted: what someone with the switched-off computer leaves there

def test_the_boot_menu_is_written_as_a_new_file_never_through_a_link(btrfs, ukis, paths):
    # custom.cfg pointing at the secureboot tool's configuration, which the
    # tool reads as root: written through the link, the menu would land there.
    config = paths / "etc/oboro/secureboot/config"
    before = config.read_text()
    (ukis / "grub/custom.cfg").symlink_to(config)
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    assert config.read_text() == before
    menu = ukis / "grub/custom.cfg"
    assert not menu.is_symlink() and "update-20261201-100000" in menu.read_text()
    assert [p.name for p in (ukis / "grub").iterdir() if p.name.startswith(".")] == []


def test_a_linked_grub_directory_is_not_written_into(btrfs, ukis, paths):
    elsewhere = paths / "etc/elsewhere"
    elsewhere.mkdir(parents=True)
    shutil.rmtree(ukis / "grub")
    (ukis / "grub").symlink_to(elsewhere)
    with pytest.raises(snapshots.SnapshotError):
        snapshots.Snapshots(btrfs).create("update-20261201-100000")
    assert list(elsewhere.iterdir()) == []


def test_file_names_that_are_not_kernel_names_never_reach_the_menu(btrfs, encrypted):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    kept = encrypted / "oboro-restore/update-20261201-100000"
    # The audit's file name: a slash cannot be in a name, printf makes one.
    for name in ("kernel-zzz$(sh $(printf \\057boot\\057p))", "kernel-zzz a", "oboro-x$(id).efi",
                 "kernel-zzz\nlinux x"):
        (kept / name).write_text("planted")
    snaps.prune()
    cfg = (encrypted / "grub/custom.cfg").read_text()
    assert "$(" not in cfg and "zzz" not in cfg
    assert f"linux /oboro-restore/update-20261201-100000/kernel-{KERNEL} " in cfg


def test_a_linked_kernel_in_boot_is_not_kept_with_a_restore_point(btrfs, encrypted, paths):
    secret = paths / "etc/shadow"
    secret.parent.mkdir(parents=True, exist_ok=True)
    secret.write_text("root:secret")
    (encrypted / "kernel-99.0-gentoo-dist-bin").symlink_to(secret)       # "newest" kernel
    snapshots.Snapshots(btrfs).create("update-20261201-100000")
    kept = encrypted / "oboro-restore/update-20261201-100000"
    assert sorted(p.name for p in kept.iterdir()) == sorted([f"kernel-{KERNEL}", f"initramfs-{KERNEL}.img",
                                                              "intel-uc.img"])
    assert not any("root:secret" in p.read_text() for p in kept.iterdir())


def test_keeping_copies_regular_files_only(btrfs, encrypted, paths):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    secret = paths / "etc/key"
    secret.parent.mkdir(parents=True, exist_ok=True)
    secret.write_text("disk key")
    kept = encrypted / "oboro-restore/update-20261201-100000"
    (kept / f"initramfs-k.img").symlink_to(secret)
    (encrypted / f"initramfs-{KERNEL}.img").unlink()
    (encrypted / f"initramfs-{KERNEL}.img").symlink_to(paths / "etc/target-of-a-write")
    snaps.keep("update-20261201-100000")
    assert not (encrypted / "initramfs-k.img").exists()
    assert not (paths / "etc/target-of-a-write").exists()
    copied = encrypted / f"initramfs-{KERNEL}.img"
    assert not copied.is_symlink() and copied.read_text() == "initramfs"


def test_with_kernel_images_keeping_takes_nothing_but_the_image(btrfs, ukis, paths):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    kept = ukis / "oboro-restore/update-20261201-100000"
    secret = paths / "etc/oboro/luks/tpm-enrol.key"
    secret.parent.mkdir(parents=True)
    secret.write_text("disk key")
    (kept / "initramfs-k.img").symlink_to(secret)
    (kept / f"kernel-{KERNEL}").write_text("a bare kernel")
    btrfs.running = "@snapshots/update-20261201-100000"
    snaps.keep("update-20261201-100000")
    assert not (ukis / "initramfs-k.img").exists()
    # Unpacked from the signed image, never copied from beside it.
    assert (ukis / f"kernel-{KERNEL}").read_text() == "kernel from the image"
    assert btrfs.ran(f"{snapshots.SECUREBOOT_TOOL} unpack-uki {kept}/oboro-{KERNEL}.efi")


def test_a_linked_restore_directory_is_removed_as_a_link(btrfs, encrypted, paths):
    snaps = snapshots.Snapshots(btrfs)
    precious = paths / "etc/precious"
    precious.mkdir(parents=True)
    (precious / "file").write_text("keep me")
    (encrypted / "oboro-restore").mkdir()
    (encrypted / "oboro-restore/update-20261201-100000").symlink_to(precious)
    btrfs.restore_point("update-20261201-100000")
    snaps.discard("update-20261201-100000")
    assert (precious / "file").read_text() == "keep me"
    assert not (encrypted / "oboro-restore/update-20261201-100000").exists()


def test_a_directory_with_a_kernels_name_does_not_stop_keeping(btrfs, encrypted):
    snaps = snapshots.Snapshots(btrfs)
    snaps.create("update-20261201-100000")
    (encrypted / "initramfs-0.0.1-planted.img").mkdir()
    snaps.keep("update-20261201-100000")
    assert (encrypted / "grub/grub.cfg").read_text() == btrfs.MENU


# --- GRUB's own menu: made inside the system, put on /boot as a new file -----------

def test_grub_mkconfig_is_never_given_the_file_on_boot(btrfs, encrypted, paths):
    assert snapshots.make_boot_menu(btrfs)
    (call,) = btrfs.ran("grub-mkconfig")
    written = Path(call.split()[-1])
    assert written.name == "grub.cfg" and paths / "run/menu" in written.parents
    assert encrypted not in written.parents
    # ... and nothing is left of where it wrote.
    assert list((paths / "run/menu").iterdir()) == []
    menu = encrypted / "grub/grub.cfg"
    assert menu.read_text() == btrfs.MENU and stat.S_IMODE(menu.stat().st_mode) == 0o600


def test_a_link_in_place_of_the_boot_menu_is_replaced_and_not_written_through(btrfs, encrypted, paths):
    """Someone with the switched-off computer leaves grub.cfg as a link to a
    script root runs later (grub-mkconfig runs everything in /etc/grub.d)."""
    script = paths / "etc/grub.d/41_custom"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/sh\nexec tail -n +3 $0\n")
    script.chmod(0o755)
    (encrypted / "grub/grub.cfg").symlink_to(script)
    assert snapshots.make_boot_menu(btrfs, existing_only=True)
    assert script.read_text() == "#!/bin/sh\nexec tail -n +3 $0\n"
    menu = encrypted / "grub/grub.cfg"
    assert not menu.is_symlink() and menu.read_text() == btrfs.MENU


def test_a_boot_menu_directory_that_is_a_link_is_refused(btrfs, encrypted, paths):
    elsewhere = paths / "etc/grub.d"
    elsewhere.mkdir(parents=True)
    shutil.rmtree(encrypted / "grub")
    (encrypted / "grub").symlink_to(elsewhere)
    with pytest.raises(snapshots.SnapshotError, match="not a directory of its own"):
        snapshots.make_boot_menu(btrfs)
    assert list(elsewhere.iterdir()) == [] and not btrfs.ran("grub-mkconfig")


def test_a_menu_that_could_not_be_made_leaves_the_one_that_is_there(btrfs, encrypted):
    (encrypted / "grub/grub.cfg").write_text("the menu the system starts from\n")
    btrfs.fail["grub-mkconfig"] = "Generating grub configuration file ...\nerror: syntax error.\n"
    with pytest.raises(snapshots.SnapshotError) as refused:
        snapshots.make_boot_menu(btrfs)
    assert str(refused.value) == "grub-mkconfig failed: error: syntax error."
    assert (encrypted / "grub/grub.cfg").read_text() == "the menu the system starts from\n"
    # An empty one is no menu either.
    btrfs.fail.clear()

    def empty(argv, on_line=None):
        Path(argv[2]).write_text("")
        return 0, ""
    with pytest.raises(snapshots.SnapshotError, match="empty"):
        snapshots.make_boot_menu(empty)
    assert (encrypted / "grub/grub.cfg").read_text() == "the menu the system starts from\n"
    assert [n for n in os.listdir(encrypted / "grub") if n.endswith(".new")] == []


def test_no_menu_is_made_where_there_is_none(btrfs, encrypted, paths, monkeypatch):
    # A system without a menu of GRUB's yet: the updater's finishing step leaves it.
    assert snapshots.make_boot_menu(btrfs, existing_only=True) is False
    assert not (encrypted / "grub/grub.cfg").exists()
    # No /boot/grub at all.
    monkeypatch.setattr(snapshots, "BOOT", paths / "no-such-boot")
    assert snapshots.make_boot_menu(btrfs) is False
    assert not btrfs.ran("grub-mkconfig")
