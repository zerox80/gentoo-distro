"""Copying the system image, and the progress it reports."""
import sys
from pathlib import Path

import pytest

from oboro_installer import unpack


def test_bare_numbers_are_progress_and_other_lines_are_not():
    assert unpack.parse_percentages("42\n") == 42
    assert unpack.parse_percentages("  100 ") == 100
    assert unpack.parse_percentages("0") == 0
    assert unpack.parse_percentages("101") is None
    assert unpack.parse_percentages("created 2 files") is None
    assert unpack.parse_percentages("Parallel unsquashfs: Using 14 processors") is None
    assert unpack.parse_percentages("") is None


def test_the_command_leaves_out_the_efi_partition_and_selinux_labels():
    argv = unpack.unsquashfs_argv(Path("/img"), Path("/mnt/t"))
    assert argv[:2] == ["unsquashfs", "-force"]
    assert argv[argv.index("-dest") + 1] == "/mnt/t"
    assert "-percentage" in argv
    assert argv[argv.index("-xattrs-exclude") + 1] == r"^security\.selinux$"
    # Options first, then the image, then what is left out.
    assert argv.index("-excludes") < argv.index("/img") < argv.index("boot/efi")
    assert argv[-1] == "boot/efi"


def fake(tmp_path, script):
    path = tmp_path / "fake-unsquashfs"
    path.write_text(f"#!{sys.executable}\n{script}")
    path.chmod(0o755)
    return [str(path)]


def test_progress_is_reported_once_per_step_and_ends_at_one(tmp_path):
    image = tmp_path / "squashfs.img"
    image.write_bytes(b"x")
    argv = fake(tmp_path, "print('Parallel unsquashfs: Using 4 processors')\n"
                          "for p in (0, 0, 10, 50, 50, 99, 100): print(p, flush=True)\n"
                          "print('created 3 files')\n")
    seen, logged = [], []
    unpack.unpack(tmp_path / "t", seen.append, logged.append, source=image, argv=argv)
    assert seen == [0.0, 0.1, 0.5, 0.99, 1.0, 1.0]
    assert any("created 3 files" in line for line in logged)


def test_a_failure_says_why(tmp_path):
    image = tmp_path / "squashfs.img"
    image.write_bytes(b"x")
    argv = fake(tmp_path, "import sys\nprint('5')\nprint('write_file: failed to write: No space left on device')\nsys.exit(2)\n")
    with pytest.raises(unpack.UnpackError, match="No space left"):
        unpack.unpack(tmp_path / "t", lambda f: None, lambda line: None, source=image, argv=argv)


def test_a_missing_image_stops_before_anything_runs(tmp_path):
    with pytest.raises(unpack.UnpackError, match="not there"):
        unpack.unpack(tmp_path / "t", lambda f: None, lambda line: None,
                      source=tmp_path / "missing.img", argv=["false"])
