"""The installer's launcher script, read as text.

It is not run here: it works on /run, starts the wizard and Calamares and can
unmount disks. What these tests keep in place is the order of its steps.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

SESSION = (Path(__file__).resolve().parents[2]
           / "build/rootfs-overlay/usr/libexec/oboro-installer/session")


def commands():
    """The script's lines without comments and blanks, with their text."""
    lines = [line.strip() for line in SESSION.read_text().splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def first(containing):
    found = [i for i, line in enumerate(commands()) if containing in line]
    assert found, f"no line with {containing!r}"
    return found[0]


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
def test_the_script_is_valid_bash():
    done = subprocess.run(["bash", "-n", str(SESSION)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_a_second_session_stops_before_it_touches_anything():
    lines = commands()
    take = first("flock")
    assert lines[take].startswith("if ! flock --nonblock")
    refused = lines[take:lines.index("fi", take)]
    assert any(line.startswith("exit") for line in refused)

    # Everything that changes or removes what a running session depends on
    # comes after the lock was taken.
    for word in ("rm -f", "abort", "oboro_install.py 2>", "calamares"):
        assert first(word) > take, word


def test_the_lock_stays_with_the_session_for_as_long_as_it_lives():
    # Held on a descriptor that the programs started below inherit, so that
    # it lasts as long as Calamares does and is let go by a crash.
    opened = first("exec 9>")
    assert "session.lock" in commands()[opened]
    assert opened < first("flock --nonblock 9")


def test_the_wizards_messages_are_kept_and_still_shown():
    line = commands()[first("oboro_install.py 2>")]
    assert "tee -a" in line and "wizard.log" in line and ">&2" in line


def test_the_cleanup_after_calamares_is_still_there():
    lines = commands()
    after = lines[first("calamares"):]
    assert any('"verified": true' in line for line in after)
    assert any(line.endswith("abort") for line in after)
