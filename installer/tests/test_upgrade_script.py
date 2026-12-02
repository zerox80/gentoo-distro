"""scripts/upgrade-to-0.8.8.sh: what it carries is what the system has, and
what it makes of a kernel command line.

The script brings an installed 0.8.6 or 0.8.7 to the start of 0.8.8. It
carries copies of two of the system's files; were they to drift from the
files a new installation gets, an upgraded system would differ from an
installed one."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from oboro_installer import engine

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/upgrade-to-0.8.8.sh"
OVERLAY = REPO / "build/rootfs-overlay"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def carried(end: str) -> str:
    """What the script writes from the here-document that ends with ``end``."""
    text = SCRIPT.read_text()
    start = text.index(f"<< '{end}'\n") + len(f"<< '{end}'\n")
    return text[start:text.index(f"\n{end}\n", start) + 1]


def show(line: str) -> str:
    result = subprocess.run(["bash", str(SCRIPT), "--show", line], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_it_carries_the_systems_own_files():
    assert carried("OBORO_UKI_END") == (OVERLAY / "etc/grub.d/09_oboro_uki").read_text()
    assert carried("OBORO_THEME_END") == (OVERLAY / "usr/share/grub/themes/oboro/theme.txt").read_text()


def test_a_command_line_of_0_8_7_becomes_what_the_installer_writes_now():
    luks = engine.encryption_args("L", "de", tpm=True)
    now = engine.uki_cmdline(luks, ["nvidia-drm.modeset=1"], lockdown=True)
    was = now.replace(" ".join(engine.START_SHOWN), "splash loglevel=3 video=efifb:nobgrt")
    assert was != now and "splash" in was.split()
    assert show(was) == now
    # And GRUB's, for a system that is not encrypted.
    assert show("quiet splash loglevel=3 video=efifb:nobgrt") == "quiet " + " ".join(engine.START_SHOWN)


def test_done_twice_it_changes_nothing():
    once = show("root=/dev/mapper/oboro-root ro quiet splash loglevel=3 video=efifb:nobgrt console=tty0")
    assert show(once) == once


def test_what_someone_added_stays():
    line = show("root=UUID=1 ro quiet splash loglevel=3 video=efifb:nobgrt mitigations=auto nvidia-drm.modeset=1")
    assert line.split()[:3] == ["root=UUID=1", "ro", "quiet"]
    assert {"mitigations=auto", "nvidia-drm.modeset=1"} <= set(line.split())
    assert "splash" not in line.split() and "video=efifb:nobgrt" not in line.split()


def test_without_quiet_the_lines_are_shown_all_the_same():
    """Whoever took "quiet" out sees the kernel's messages too; systemd's lines come with them."""
    assert show("root=UUID=1 ro").split()[-3:] == list(engine.START_SHOWN)


def test_it_writes_to_boot_only_through_the_updaters_code():
    """/boot is not encrypted: a link left there must not be written through.
    The menu and the theme go there by the updater's own functions."""
    text = SCRIPT.read_text()
    assert "snapshots.make_boot_menu(run)" in text and "snapshots.write_text_file(boot / theme" in text
    assert "grub-mkconfig -o" not in text
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("#", "say ", "die ")):
            continue
        assert "> /boot/" not in stripped and "/boot/grub/grub.cfg" not in stripped, line
