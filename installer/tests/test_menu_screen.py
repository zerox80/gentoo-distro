"""/etc/grub.d/05_oboro_screen, run for real in a sandbox: the script with its
paths moved under a temporary directory and GRUB's library replaced by a
stand-in.

It hands GRUB one file from /boot to read as a picture. /boot is not
encrypted, so it is that one file, a regular one, and only beside our theme."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "build/rootfs-overlay/etc/grub.d/05_oboro_screen"
THEME = "/boot/grub/themes/oboro"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="needs sh")

# What the script uses of grub-mkconfig_lib.
LIBRARY = r'''
grub_probe=true
is_path_readable_by_grub() { [ -r "$1" ]; }
make_system_path_relative_to_its_root() { echo "/grub/themes/oboro/${1##*/}"; }
prepare_grub_to_access_device() { echo "search --no-floppy --fs-uuid --set=root 1234"; }
'''


class Boot:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.theme = tmp / THEME.lstrip("/")
        self.theme.mkdir(parents=True)
        (self.theme / "theme.txt").write_text("title-text: \"\"\n")
        (self.theme / "starting.png").write_bytes(b"\x89PNG")
        (tmp / "lib").mkdir()
        (tmp / "lib/grub-mkconfig_lib").write_text(LIBRARY)
        script = SCRIPT.read_text()
        assert THEME in script
        (tmp / "05_oboro_screen").write_text(script.replace(THEME, str(self.theme)))

    def menu(self, theme: str | None = None) -> str:
        env = {**os.environ, "pkgdatadir": str(self.tmp / "lib"),
               "GRUB_THEME": str(self.theme / "theme.txt") if theme is None else theme}
        result = subprocess.run(["sh", str(self.tmp / "05_oboro_screen")], capture_output=True, text=True, env=env)
        assert result.returncode == 0, result.stderr
        return result.stdout


@pytest.fixture
def boot(tmp_path):
    return Boot(tmp_path)


def test_the_terminal_gets_the_menus_picture(boot):
    lines = [l.strip() for l in boot.menu().splitlines()]
    assert "search --no-floppy --fs-uuid --set=root 1234" in lines
    assert 'background_image -m stretch "/grub/themes/oboro/starting.png"' in lines
    # Only where the graphical menu is in use: a text menu has no picture.
    assert lines.index('if [ "$theme" != "" ]; then') < lines.index("insmod png") < lines.index("fi")


def test_another_theme_or_none_gets_nothing(boot):
    assert boot.menu(theme="/boot/grub/themes/starfield/theme.txt") == ""
    assert boot.menu(theme="") == ""


def test_without_the_picture_nothing_is_printed(boot):
    (boot.theme / "starting.png").unlink()
    assert boot.menu() == ""


def test_a_link_in_place_of_the_picture_is_not_followed(boot, tmp_path):
    """Whoever has the switched-off computer can put a link on /boot; GRUB is
    not told to read whatever it points at."""
    elsewhere = tmp_path / "elsewhere.png"
    elsewhere.write_bytes(b"\x89PNG")
    (boot.theme / "starting.png").unlink()
    (boot.theme / "starting.png").symlink_to(elsewhere)
    assert boot.menu() == ""
    (boot.theme / "starting.png").unlink()
    (boot.theme / "starting.png").write_bytes(b"\x89PNG")
    (boot.theme / "theme.txt").unlink()
    (boot.theme / "theme.txt").symlink_to(elsewhere)
    assert boot.menu() == ""
