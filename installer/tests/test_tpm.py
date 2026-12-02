"""Opening an encrypted system with the TPM: what the installer decides and writes."""
import hashlib
import os
import re
from pathlib import Path

from oboro_installer import engine, install


def tpm(tmp_path: Path, version: str = "2", device: bool = True) -> tuple[Path, Path]:
    sysfs = tmp_path / "tpm0"
    sysfs.mkdir(parents=True)
    (sysfs / "tpm_version_major").write_text(version + "\n")
    dev = tmp_path / "tpmrm0"
    if device:
        dev.write_text("")
    return sysfs, dev


def test_only_a_tpm_2_counts(tmp_path):
    assert engine.has_tpm2(*tpm(tmp_path / "a"))
    assert not engine.has_tpm2(*tpm(tmp_path / "b", version="1"))
    assert not engine.has_tpm2(*tpm(tmp_path / "c", device=False))
    assert not engine.has_tpm2(tmp_path / "none", tmp_path / "none")


def test_grub_password_hash_is_what_grub_mkpasswd_pbkdf2_prints():
    salt = bytes(range(64))
    line = engine.grub_password_hash("secret", salt=salt)
    assert re.fullmatch(r"grub\.pbkdf2\.sha512\.10000\.[0-9A-F]{128}\.[0-9A-F]{128}", line)
    assert line.split(".")[4] == salt.hex().upper()
    assert line.split(".")[5] == hashlib.pbkdf2_hmac("sha512", b"secret", salt, 10000, 64).hex().upper()


def test_the_initramfs_asks_the_tpm_first_only_when_chosen():
    plain = engine.encryption_args("U", "de")
    assert "rd.luks.options=discard" in plain and not any("tpm2" in a for a in plain)
    # With the TPM, the key of the opened volume goes into PCR 15, which ends
    # what the TPM gives out for this start.
    assert ("rd.luks.options=discard,tpm2-device=auto,tpm2-measure-pcr=yes"
            in engine.encryption_args("U", "de", tpm=True))
    assert engine.crypt_options(False) == "discard"


def test_the_kernel_images_start_the_system_and_never_a_shell():
    luks = engine.encryption_args("L", "fr", tpm=True)
    line = engine.uki_cmdline(luks, ["nvidia-drm.modeset=1"])
    words = line.split()
    # The root is the opened volume: a file system that only carries the
    # root's UUID (on a stick, say) is never taken for it.
    assert words[:3] == ["root=/dev/mapper/oboro-root", "ro", "rootflags=subvol=@"]
    assert not any(w.startswith("root=UUID=") for w in words)
    assert "rd.luks.name=L=oboro-root" in words and "rd.vconsole.keymap=fr" in words
    assert "nvidia-drm.modeset=1" in words and "quiet" in words
    # The start shows systemd's lines from the kernel's start, without the
    # kernel's own chatter, and no start screen in front of them.
    assert {"loglevel=3", "fbcon=nodefer", "systemd.show_status=true"} <= set(words)
    assert "splash" not in words
    # With a console= of its own, systemd-stub adds none (a serial one, with a login).
    assert "console=tty0" in words
    # A shell in the initramfs would run while the TPM still gives the key out.
    assert {"rd.shell=0", "rd.emergency=reboot"} <= set(words)
    # So would a resumed hibernation image; and no swap partition is taken
    # for its type, where the memory of the opened system would go in the clear.
    assert {"noresume", "systemd.gpt_auto=0", "rd.systemd.gpt_auto=0"} <= set(words)
    assert "lockdown=integrity" not in words           # only with Secure Boot on
    assert "\n" not in line


def test_with_secure_boot_the_kernel_locks_itself_down():
    words = engine.uki_cmdline(engine.encryption_args("L", "fr", tpm=True), [], lockdown=True).split()
    assert {"lockdown=integrity", "module.sig_enforce=1", "noresume"} <= set(words)


def test_the_boot_menu_is_locked_with_a_password_nobody_knows():
    first, second = engine.grub_lock_lines(), engine.grub_lock_lines()
    assert first[0].startswith('GRUB_USERS="oboro;0;pbkdf2;grub.pbkdf2.sha512.10000.')
    assert first[0] != second[0]          # a new random password each time
    assert "GRUB_UNRESTRICTED_ACCESS_LEVEL=0" in first
    # Exported, or grub-mkconfig would not hand it to /etc/grub.d/32_oboro_bootnext.
    assert {"GRUB_DISABLE_BOOTNEXT=true", "export GRUB_OBORO_BOOTNEXT=true"} <= set(first)


def test_the_tpm_is_offered_only_where_it_protects():
    encrypted = {"encrypt": True, "scenario": "whole-disk"}
    assert install.tpm_problems(encrypted, sb=True, tpm=True) == []
    assert install.tpm_problems({"scenario": "whole-disk"}, sb=True, tpm=True) == ["tpm-needs-encryption"]
    # An external disk too: the key stays in this computer's TPM, the disk
    # alone or in another computer asks for the password.
    assert install.tpm_problems({**encrypted, "scenario": "isolated"}, sb=True, tpm=True) == []
    assert install.tpm_problems({**encrypted, "scenario": "isolated-alongside"}, sb=True, tpm=True) == []
    assert install.tpm_problems(encrypted, sb=True, tpm=False) == ["tpm-missing"]
    assert install.tpm_problems(encrypted, sb=False, tpm=True) == ["tpm-needs-secure-boot"]
    # Opened by the TPM and logged in by itself: open to anyone who switches it on.
    assert install.tpm_problems(encrypted, sb=True, tpm=True, autologin=True) == ["tpm-autologin"]


def test_the_enrolment_key_leaves_memory_for_the_target_readable_by_root_only(tmp_path, monkeypatch):
    stage = tmp_path / "run/tpm-enrol.key"
    stage.parent.mkdir()
    target = tmp_path / "target"
    monkeypatch.setattr(engine, "TPM_KEY_STAGE", stage)
    monkeypatch.setattr(engine, "TARGET", target)
    commands = []
    monkeypatch.setattr(engine, "run", lambda argv, **kw: commands.append(([str(a) for a in argv], kw)) or "")
    engine._add_tpm_enrol_key("/dev/nvme0n1p3", "Zyklus-Yeti-42")
    key = stage.read_bytes()
    assert len(key) == 64 and stat_mode(stage) == 0o400
    argv, kw = commands[0]
    assert argv == ["cryptsetup", "luksAddKey", "--batch-mode", "--key-file=-", "/dev/nvme0n1p3", str(stage)]
    assert kw["stdin"] == "Zyklus-Yeti-42"          # the password never as an argument
    engine._keep_tpm_enrol_key()
    kept = target / engine.TPM_KEY
    assert kept.read_bytes() == key and stat_mode(kept) == 0o400 and stat_mode(kept.parent) == 0o700
    assert not stage.exists()


def tpm_target(tmp_path: Path, monkeypatch) -> Path:
    target = tmp_path / "target"
    key = target / engine.TPM_KEY
    key.parent.mkdir(parents=True)
    key.write_bytes(b"k" * 64)
    os.chmod(key, 0o400)
    for name, mode in ((engine.PCR_PUBLIC_KEY, 0o644), (engine.PCR_PRIVATE_KEY, 0o600),
                       (engine.PCR_SYSTEM_PUBLIC_KEY, 0o644), (engine.PCR_SYSTEM_PRIVATE_KEY, 0o600)):
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("key")
        os.chmod(path, mode)
    (target / "etc/grub.d").mkdir(parents=True)
    store = target / engine.UKI_STORE
    store.mkdir(parents=True)
    os.chmod(store, 0o700)
    monkeypatch.setattr(engine, "TARGET", target)
    monkeypatch.setattr(engine, "TPM_KEY_STAGE", tmp_path / "gone")
    monkeypatch.setattr(engine, "run", lambda argv, **kw: "")
    return target


CRYPTTAB = "oboro-root UUID=U none luks,discard,tpm2-device=auto,tpm2-measure-pcr=yes\n"
CMDLINE = engine.uki_cmdline(engine.encryption_args("U", "de", tpm=True), [])
LOCKED = ('set superusers="oboro"\nexport superusers\n'
          "menuentry 'Oboro OS' --class oboro --class gnu-linux --class os --unrestricted $menuentry_id_option "
          "'oboro-uki' {\n\tsearch --no-floppy --fs-uuid --set=root B\n"
          "\tchainloader /oboro-uki/oboro-7.3.6-gentoo-dist-bin.efi\n}\n")


def test_verify_accepts_a_locked_menu_of_signed_images(tmp_path, monkeypatch):
    tpm_target(tmp_path, monkeypatch)
    assert engine._verify_tpm_unlock({"root_device": "/dev/nvme0n1p3"}, CRYPTTAB, LOCKED, CMDLINE) == []


def test_verify_finds_an_editable_menu_and_a_key_others_can_read(tmp_path, monkeypatch):
    target = tpm_target(tmp_path, monkeypatch)
    state = {"root_device": "/dev/nvme0n1p3"}
    os.chmod(target / engine.TPM_KEY, 0o444)
    assert engine._verify_tpm_unlock(state, CRYPTTAB, LOCKED, CMDLINE) == [
        f"/{engine.TPM_KEY} is missing or readable by others than root"]
    os.chmod(target / engine.TPM_KEY, 0o400)
    editable = LOCKED.replace('set superusers="oboro"\n', "").replace("--unrestricted ", "")
    assert set(engine._verify_tpm_unlock(state, CRYPTTAB, editable, CMDLINE)) == {
        "the boot menu can be edited", "the boot menu's entries ask for a password"}


def test_another_linux_found_by_os_prober_is_no_bare_kernel_of_ours(tmp_path, monkeypatch):
    tpm_target(tmp_path, monkeypatch)
    other = (LOCKED + "### BEGIN /etc/grub.d/30_os-prober ###\n"
             "menuentry 'Fedora Linux' --class gnu-linux {\n\tlinux /vmlinuz root=UUID=F\n\tinitrd /initramfs.img\n}\n"
             "### END /etc/grub.d/30_os-prober ###\n")
    assert engine._verify_tpm_unlock({"root_device": "/dev/nvme0n1p3"}, CRYPTTAB, other, CMDLINE) == []


def test_verify_finds_what_would_let_the_boot_partition_open_the_disk(tmp_path, monkeypatch):
    target = tpm_target(tmp_path, monkeypatch)
    state = {"root_device": "/dev/nvme0n1p3"}
    # A bare kernel in the menu: started with whatever /boot says.
    bare = LOCKED.replace("\tchainloader /oboro-uki/oboro-7.3.6-gentoo-dist-bin.efi\n",
                          "\tlinux /kernel-7.3.6 root=UUID=R\n\tinitrd /initramfs-7.3.6.img\n")
    assert set(engine._verify_tpm_unlock(state, CRYPTTAB, bare, CMDLINE)) == {
        "the boot menu starts bare kernels", "the boot menu starts no kernel image"}
    # 10_linux back, a PCR key others can read, an initramfs that may open a shell.
    (target / "etc/grub.d/10_linux").write_text("#!/bin/sh\n")
    os.chmod(target / engine.PCR_PRIVATE_KEY, 0o644)
    shell = CMDLINE.replace(" rd.shell=0", "")
    loose = "oboro-root UUID=U none luks,discard,tpm2-device=auto\n"
    assert set(engine._verify_tpm_unlock(state, loose, LOCKED, shell)) == {
        "/etc/crypttab lacks tpm2-measure-pcr=yes",
        "the kernel images' command line lacks rd.shell=0",
        "GRUB's 10_linux is still there; it makes entries for bare kernels",
        f"/{engine.PCR_PRIVATE_KEY} is missing or readable by others than root",
    }


def stat_mode(path: Path) -> int:
    return path.stat().st_mode & 0o777


def test_the_root_is_found_by_its_volume_not_by_its_uuid(tmp_path, monkeypatch):
    target = tpm_target(tmp_path, monkeypatch)
    state = {"root_device": "/dev/nvme0n1p3"}
    by_uuid = CMDLINE.replace("root=/dev/mapper/oboro-root", "root=UUID=R")
    assert set(engine._verify_tpm_unlock(state, CRYPTTAB, LOCKED, by_uuid)) == {
        "the kernel images' command line does not take the root from /dev/mapper/oboro-root",
        "the kernel images' command line finds the root by its UUID",
    }
    # The initramfs the images are made with is kept for root only.
    os.chmod(target / engine.UKI_STORE, 0o755)
    assert engine._verify_tpm_unlock(state, CRYPTTAB, LOCKED, CMDLINE) == [
        f"/{engine.UKI_STORE} is missing or readable by others than root"]


def test_fstab_mounts_an_encrypted_system_from_the_opened_volume():
    assert engine.fstab_lines("R", encrypted=True) == [
        "/dev/mapper/oboro-root  /      btrfs  subvol=@,noatime,compress=zstd:1      0 0",
        "/dev/mapper/oboro-root  /home  btrfs  subvol=@home,noatime,compress=zstd:1  0 0",
    ]
    assert all(line.startswith("UUID=R ") for line in engine.fstab_lines("R", encrypted=False))


def test_the_unpacked_initramfs_is_kept_inside_the_encrypted_system(tmp_path, monkeypatch):
    target = tmp_path / "target"
    for version in ("7.3.6-gentoo-dist-bin", "6.1.0-gone"):
        (target / "boot").mkdir(parents=True, exist_ok=True)
        (target / "boot" / f"initramfs-{version}.img").write_bytes(version.encode())
    (target / "boot/initramfs-live.img").write_bytes(b"live")
    modules = target / "lib/modules/7.3.6-gentoo-dist-bin"
    modules.mkdir(parents=True)
    (modules / "vmlinuz").write_bytes(b"kernel")
    monkeypatch.setattr(engine, "TARGET", target)
    engine._keep_initramfs_for_images()
    store = target / engine.UKI_STORE
    assert sorted(p.name for p in store.iterdir()) == ["initramfs-7.3.6-gentoo-dist-bin.img"]
    assert (store / "initramfs-7.3.6-gentoo-dist-bin.img").read_bytes() == b"7.3.6-gentoo-dist-bin"
    assert stat_mode(store) == 0o700 and stat_mode(store / "initramfs-7.3.6-gentoo-dist-bin.img") == 0o600


def test_with_the_tpm_the_account_password_is_held_to_the_disk_passwords_length():
    from oboro_installer import system
    assert system.check_password_for_tpm("Zyklus-Yeti-42") == []
    assert system.check_password_for_tpm("abc1234") == ["password-short"]
    assert system.check_password_for_tpm("") == []        # "password-empty" says that already
