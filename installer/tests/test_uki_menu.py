"""/etc/grub.d/09_oboro_uki, run for real in a sandbox: the script with its
paths moved under a temporary directory and GRUB's library replaced by a
stand-in.

What it prints becomes GRUB's menu, and it reads the names of the images from
/boot, which is not encrypted: whoever has the switched-off computer can leave
anything there. Only the images the tool makes may get an entry."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "build/rootfs-overlay/etc/grub.d/09_oboro_uki"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None, reason="needs sh")

# What the script uses of grub-mkconfig_lib.
LIBRARY = r'''
grub_probe=true
version_sort() { LC_ALL=C sort -V "$@"; }
make_system_path_relative_to_its_root() { echo "/oboro-uki"; }
prepare_grub_to_access_device() { echo "search --no-floppy --fs-uuid --set=root 1234"; }
grub_add_tab() { sed -e 's/^/\t/'; }
grub_quote() { sed "s/'/'\\\\''/g"; }
'''


class Boot:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.images = tmp / "boot/oboro-uki"
        self.images.mkdir(parents=True)
        (tmp / "etc/oboro/secureboot").mkdir(parents=True)
        (tmp / "etc/oboro/secureboot/config").write_text("ESP=/boot/efi\nUKI=yes\n")
        (tmp / "lib").mkdir()
        (tmp / "lib/grub-mkconfig_lib").write_text(LIBRARY)
        script = SCRIPT.read_text()
        for path in ("/etc/oboro/", "/boot/oboro-uki"):
            assert path in script
            script = script.replace(path, f"{tmp}{path}")
        (tmp / "09_oboro_uki").write_text(script)

    def image(self, version: str) -> Path:
        path = self.images / f"oboro-{version}.efi"
        path.write_text("a signed image")
        return path

    def menu(self) -> str:
        result = subprocess.run(["sh", str(self.tmp / "09_oboro_uki")], capture_output=True, text=True,
                                env={**os.environ, "pkgdatadir": str(self.tmp / "lib")})
        assert result.returncode == 0, result.stderr
        return result.stdout


@pytest.fixture
def boot(tmp_path):
    return Boot(tmp_path)


def test_every_image_gets_an_entry_the_newest_first(boot):
    boot.image("6.18.9-gentoo-dist")
    boot.image("6.18.65-gentoo-dist")
    boot.image("7.0.0_rc1+next-gentoo-r1-dist")
    lines = [l.strip() for l in boot.menu().splitlines() if "chainloader" in l]
    assert lines == ["chainloader /oboro-uki/oboro-7.0.0_rc1+next-gentoo-r1-dist.efi",
                     "chainloader /oboro-uki/oboro-6.18.65-gentoo-dist.efi",
                     "chainloader /oboro-uki/oboro-6.18.9-gentoo-dist.efi"]
    menu = boot.menu()
    assert menu.count("menuentry ") == 3 and menu.count("{") == menu.count("}") == 3
    # The first is the default, the others are named by their kernel.
    assert "$menuentry_id_option 'oboro-uki' {" in menu
    assert "menuentry 'Oboro OS (Linux 6.18.9-gentoo-dist)'" in menu


def test_an_entry_says_what_it_does_before_it_starts_its_image(boot):
    """Reading and checking an image takes seconds: the menu goes first and a
    line stands there, not a menu that looks stuck."""
    boot.image("6.18.9-gentoo-dist")
    entry = [l.strip() for l in boot.menu().splitlines()]
    at = entry.index("clear")
    assert entry[at + 1] == "echo 'Loading Oboro OS ...'"
    assert entry[at + 2] == "chainloader /oboro-uki/oboro-6.18.9-gentoo-dist.efi"


def test_without_images_or_without_the_setting_nothing_is_printed(boot):
    assert boot.menu() == ""
    boot.image("6.18.9-gentoo-dist")
    (boot.tmp / "etc/oboro/secureboot/config").write_text("ESP=/boot/efi\nUKI=no\n")
    assert boot.menu() == ""


PLANTED = ["oboro-99`cd${IFS}..;cd${IFS}..;cd${IFS}boot;sh${IFS}p`.efi",      # a command for the shell
           "oboro-99$(reboot).efi", "oboro-99;halt.efi", "oboro-99 init=sh.efi", "oboro-99'x.efi",
           'oboro-99"x.efi', "oboro-99{x}.efi", "oboro-99\nlinux.efi", "oboro-.efi", "oboro--x.efi",
           "oboro-.hidden.efi", "oboro-99\\x.efi"]


@pytest.mark.parametrize("name", PLANTED)
def test_a_name_that_is_more_than_a_name_gets_no_entry(boot, name):
    """A file left on /boot under a name that GRUB or a shell would read as a
    command: the menu must come out as if it were not there."""
    boot.image("6.18.9-gentoo-dist")
    expected = boot.menu()
    (boot.images / name).write_text("planted")
    assert boot.menu() == expected


@pytest.mark.parametrize("name", PLANTED[:3])
def test_such_a_name_is_not_taken_from_a_pipe_either(boot, name):
    """The tool's cleanup used to pass over what is neither a file nor a link,
    so a pipe with such a name stayed on /boot for good."""
    boot.image("6.18.9-gentoo-dist")
    expected = boot.menu()
    os.mkfifo(boot.images / name)
    assert boot.menu() == expected


def test_only_regular_files_are_images(boot):
    real = boot.image("6.18.9-gentoo-dist")
    expected = boot.menu()
    # A link (to an image, even), a pipe and a directory with an image's name.
    (boot.images / "oboro-6.18.99-gentoo-dist.efi").symlink_to(real)
    os.mkfifo(boot.images / "oboro-6.18.98-gentoo-dist.efi")
    (boot.images / "oboro-6.18.97-gentoo-dist.efi").mkdir()
    assert boot.menu() == expected


def test_a_link_in_place_of_the_directory_is_not_looked_into(boot):
    elsewhere = boot.tmp / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "oboro-6.18.9-gentoo-dist.efi").write_text("an image somewhere else")
    boot.images.rmdir()
    boot.images.symlink_to(elsewhere)
    assert boot.menu() == ""
