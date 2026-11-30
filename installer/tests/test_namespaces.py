"""Copies of the target that other mount namespaces keep after it is unmounted."""
import os
from pathlib import Path

from oboro_installer import engine

TARGET = "/mnt/oboro-target"


def process(proc: Path, pid: str, namespace: str, mounts: list[str], comm: str = "svc") -> None:
    d = proc / pid
    (d / "ns").mkdir(parents=True)
    os.symlink(f"mnt:[{namespace}]", d / "ns/mnt")
    (d / "comm").write_text(comm + "\n")
    lines = [f"{i} 1 0:{i} / {m} rw - {fs} {src} rw" for i, (m, fs, src) in enumerate(mounts, 30)]
    (d / "mountinfo").write_text("\n".join(lines) + "\n")


def machine(tmp_path: Path) -> Path:
    proc = tmp_path / "proc"
    root = [("/", "btrfs", "/dev/sda2")]
    target = [(TARGET, "btrfs", "/dev/mapper/oboro-root"), (f"{TARGET}/dev", "devtmpfs", "devtmpfs")]
    process(proc, "self", "1", root)                       # the installer: unmounted already
    process(proc, "1", "1", root, "systemd")               # its namespace too
    process(proc, "780", "2", root + target, "systemd-resolve")
    process(proc, "781", "2", root + target, "systemd-resolve")   # same namespace
    process(proc, "856", "3", root + [(f"{TARGET}/dev", "devtmpfs", "devtmpfs")], "systemd-logind")
    process(proc, "900", "4", root, "upowerd")             # nothing of the target
    process(proc, "901", "5", root + [(TARGET + "-old", "ext4", "/dev/sdb1")], "other")
    return proc


def test_one_process_per_namespace_that_still_has_the_target(tmp_path):
    assert engine.namespaces_with(Path(TARGET), machine(tmp_path)) == ["780", "856"]


def test_the_diagnostic_names_who_holds_the_encrypted_volume(tmp_path):
    proc = machine(tmp_path)
    assert engine.mounted_elsewhere("/dev/mapper/oboro-root", proc) == [
        f"systemd-resolve (780) has it at {TARGET}"]


def test_the_copies_are_detached_in_their_own_namespace(monkeypatch):
    commands = []
    monkeypatch.setattr(engine, "namespaces_with", lambda mountpoint: ["780", "856"])
    monkeypatch.setattr(engine, "run", lambda argv, **kw: commands.append([str(a) for a in argv]) or "")
    engine._unmount_copies()
    assert commands == [
        ["nsenter", f"--mount=/proc/{pid}/ns/mnt", "umount", "--recursive", "--lazy", str(engine.TARGET)]
        for pid in ("780", "856")]
