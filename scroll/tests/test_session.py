import os
from pathlib import Path

from oboro_scroll.session import Session, parse_unit_environment, probe, shell_pids

SHIM_ENV = {
    "LD_PRELOAD": "/usr/lib64/liblibinput_scroll_shim.so",
    "SCROLL_SCALE_Y": "0.4",
    "SCROLL_CONFIG_FILE": "/home/ada/.config/libinput-scroll-shim/settings.conf",
}
WITH_SHIM = "7f00-7f01 r-xp 00000000 fe:00 42  /usr/lib64/liblibinput_scroll_shim.so\n"
WITHOUT = "7f00-7f01 r-xp 00000000 fe:00 41  /usr/lib64/libinput.so.10.13.0\n"


def process(proc: Path, pid: int, comm: str, maps: str | None = WITHOUT, environ: dict | None = None):
    """A process as /proc shows it. No ``maps`` or ``environ``: not readable."""
    directory = proc / str(pid)
    directory.mkdir(parents=True)
    (directory / "comm").write_text(comm + "\n")
    if maps is not None:
        (directory / "maps").write_text(maps)
    if environ is not None:
        (directory / "environ").write_bytes(
            b"".join(f"{k}={v}".encode() + b"\0" for k, v in environ.items()))
    (proc / "meminfo").write_text("")                    # /proc is not only processes
    return directory


def never():
    raise AssertionError("the unit was asked although the shell could be read")


def test_the_shell_with_the_shim(tmp_path):
    process(tmp_path, 1200, "gnome-shell", WITH_SHIM, SHIM_ENV)
    process(tmp_path, 1300, "nautilus", WITH_SHIM, {"SCROLL_SCALE_Y": "9"})
    session = probe(tmp_path, fallback=never)
    assert session.loaded is True
    assert session.environment == SHIM_ENV
    assert session.config_file == Path("/home/ada/.config/libinput-scroll-shim/settings.conf")
    assert session.live is True


def test_a_shell_without_the_shim(tmp_path):
    process(tmp_path, 1200, "gnome-shell", WITHOUT, {"HOME": "/home/ada"})
    session = probe(tmp_path, fallback=never)
    assert session.loaded is False
    assert session.config_file is None
    assert session.live is False


def test_no_shell_at_all_asks_the_unit(tmp_path):
    process(tmp_path, 1300, "sway", WITHOUT, {})
    session = probe(tmp_path, fallback=lambda: dict(SHIM_ENV))
    assert session.loaded is False
    assert session.environment == SHIM_ENV       # still says where the file is and what the defaults are
    assert session.live is False


def test_a_shell_that_may_not_be_looked_into(tmp_path):
    process(tmp_path, 1200, "gnome-shell", maps=None, environ=None)
    session = probe(tmp_path, fallback=lambda: dict(SHIM_ENV))
    assert session.loaded is None
    assert session.environment == SHIM_ENV
    assert session.live is None                          # cannot be told, so nobody is warned


def test_a_nested_shell_without_the_shim_does_not_hide_the_real_one(tmp_path):
    process(tmp_path, 900, "gnome-shell", WITHOUT, {"NESTED": "1"})
    process(tmp_path, 1200, "gnome-shell", WITH_SHIM, SHIM_ENV)
    session = probe(tmp_path, fallback=never)
    assert session.loaded is True
    assert session.environment == SHIM_ENV


def test_the_shell_of_someone_else_is_not_ours(tmp_path):
    process(tmp_path, 1200, "gnome-shell", WITH_SHIM, SHIM_ENV)
    assert shell_pids(tmp_path) == [1200]
    assert shell_pids(tmp_path, uid=os.getuid() + 1) == []
    assert probe(tmp_path, uid=os.getuid() + 1, fallback=dict).loaded is False


def test_a_shim_without_a_settings_file_is_not_live():
    # Preloaded by hand with fixed values: the file is never read.
    fixed = Session(loaded=True, environment={"LD_PRELOAD": "x.so", "SCROLL_SCALE_Y": "0.5"})
    assert fixed.live is False
    assert Session(loaded=True, environment=SHIM_ENV).live is True
    assert Session(loaded=None, environment={}).live is None


def test_the_environment_of_a_unit_as_systemctl_prints_it():
    assert parse_unit_environment(
        "LD_PRELOAD=/usr/lib64/liblibinput_scroll_shim.so SCROLL_SCALE_Y=0.4 "
        "SCROLL_CONFIG_FILE=/home/ada/.config/libinput-scroll-shim/settings.conf\n") == SHIM_ENV
    assert parse_unit_environment('"NAME=Ada Lovelace" EMPTY= A=b=c') == \
        {"NAME": "Ada Lovelace", "EMPTY": "", "A": "b=c"}
    assert parse_unit_environment("") == {}
    assert parse_unit_environment('"unfinished') == {}
