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
    assert "rd.luks.options=discard,tpm2-device=auto" in engine.encryption_args("U", "de", tpm=True)


def test_the_boot_menu_is_locked_with_a_password_nobody_knows():
    first, second = engine.grub_lock_lines(), engine.grub_lock_lines()
    assert first[0].startswith('GRUB_USERS="oboro;0;pbkdf2;grub.pbkdf2.sha512.10000.')
    assert first[0] != second[0]          # a new random password each time
    assert "GRUB_UNRESTRICTED_ACCESS_LEVEL=0" in first
    assert {"GRUB_DISABLE_BOOTNEXT=true", "GRUB_OBORO_BOOTNEXT=true"} <= set(first)


def test_the_tpm_is_offered_only_where_it_protects():
    encrypted = {"encrypt": True, "scenario": "whole-disk"}
    assert install.tpm_problems(encrypted, sb=True, tpm=True) == []
    assert install.tpm_problems({"scenario": "whole-disk"}, sb=True, tpm=True) == ["tpm-needs-encryption"]
    assert install.tpm_problems({**encrypted, "scenario": "isolated"}, sb=True, tpm=True) == ["tpm-isolated"]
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


def test_verify_finds_an_editable_menu_and_a_key_others_can_read(tmp_path, monkeypatch):
    target = tmp_path / "target"
    key = target / engine.TPM_KEY
    key.parent.mkdir(parents=True)
    key.write_bytes(b"k" * 64)
    os.chmod(key, 0o444)
    monkeypatch.setattr(engine, "TARGET", target)
    monkeypatch.setattr(engine, "TPM_KEY_STAGE", tmp_path / "gone")
    monkeypatch.setattr(engine, "run", lambda argv, **kw: "")
    state = {"root_device": "/dev/nvme0n1p3"}
    crypttab = "oboro-root UUID=U none luks,discard,tpm2-device=auto\n"
    locked = ('set superusers="oboro"\nexport superusers\n'
              "menuentry 'Oboro OS' --class gnu-linux --class os $menuentry_id_option 'gnulinux-simple-U' "
              "--unrestricted {\n  linux /kernel rd.luks.options=discard,tpm2-device=auto\n}\n")
    problems = engine._verify_tpm_unlock(state, crypttab, locked)
    assert problems == [f"/{engine.TPM_KEY} is missing or readable by others than root"]
    os.chmod(key, 0o400)
    assert engine._verify_tpm_unlock(state, crypttab, locked) == []
    editable = locked.replace('set superusers="oboro"\n', "").replace("--unrestricted ", "")
    assert set(engine._verify_tpm_unlock(state, crypttab, editable)) == {
        "the boot menu can be edited", "the boot menu's entries ask for a password"}


def stat_mode(path: Path) -> int:
    return path.stat().st_mode & 0o777
