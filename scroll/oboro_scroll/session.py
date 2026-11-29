"""What the running desktop gave the scroll shim.

The shim lives inside GNOME Shell: that is the process that reads libinput's
events. Its fallback values and the name of its settings file come from that
process's environment, which the package sets in a drop-in for the shell's
systemd unit. A program started from a terminal has none of it in its own
environment, so it is looked up where the shim is.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

SHELL = "gnome-shell"
LIBRARY = "liblibinput_scroll_shim"
SHELL_UNIT = "org.gnome.Shell@wayland.service"


@dataclass(frozen=True)
class Session:
    # Whether the shim is mapped into the user's GNOME Shell. None: there is
    # a shell, but this program may not look into it.
    loaded: bool | None = None
    # The environment of that shell, or of its unit where the shell's own
    # cannot be read. Empty if neither could be found out.
    environment: dict[str, str] = field(default_factory=dict)

    @property
    def config_file(self) -> Path | None:
        """The settings file the shim was told to follow."""
        name = self.environment.get("SCROLL_CONFIG_FILE")
        return Path(name) if name else None

    @property
    def live(self) -> bool | None:
        """Whether a change to the settings file reaches a running shim.
        None if that cannot be told."""
        if self.loaded is False:
            return False
        if self.environment and self.config_file is None:
            return False                    # loaded, but with fixed values from its environment
        return self.loaded


def shell_pids(proc: Path = Path("/proc"), uid: int | None = None) -> list[int]:
    """The GNOME Shell processes of this user."""
    uid = os.getuid() if uid is None else uid
    pids = []
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid == uid and (entry / "comm").read_text().strip() == SHELL:
                pids.append(int(entry.name))
        except OSError:
            continue                        # gone in the meantime, or not ours to read
    return sorted(pids)


def _mapped(proc: Path, pid: int) -> bool | None:
    try:
        return LIBRARY in (proc / str(pid) / "maps").read_text(errors="replace")
    except OSError:
        return None


def _environ(proc: Path, pid: int) -> dict[str, str] | None:
    try:
        data = (proc / str(pid) / "environ").read_bytes()
    except OSError:
        return None
    environment = {}
    for item in data.split(b"\0"):
        name, equals, value = item.decode(errors="replace").partition("=")
        if equals:
            environment[name] = value
    return environment


def parse_unit_environment(text: str) -> dict[str, str]:
    """The value of a unit's ``Environment`` property as systemctl prints it:
    assignments separated by spaces, quoted where they contain one."""
    try:
        items = shlex.split(text)
    except ValueError:
        return {}
    environment = {}
    for item in items:
        name, equals, value = item.partition("=")
        if equals:
            environment[name] = value
    return environment


def unit_environment() -> dict[str, str]:
    """What systemd would give the shell, for when the shell cannot be asked."""
    try:
        result = subprocess.run(
            ["systemctl", "--user", "show", "--property=Environment", "--value", SHELL_UNIT],
            capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return {}
    return parse_unit_environment(result.stdout) if result.returncode == 0 else {}


def probe(proc: Path = Path("/proc"), uid: int | None = None, fallback=unit_environment) -> Session:
    pids = shell_pids(proc, uid)
    if not pids:
        return Session(loaded=False, environment=fallback())
    mapped = {pid: _mapped(proc, pid) for pid in pids}
    # A second shell without the shim (a nested one, say) does not count.
    pids.sort(key=lambda pid: mapped[pid] is not True)
    if mapped[pids[0]] is True:
        loaded = True
    else:
        loaded = None if None in mapped.values() else False
    for pid in pids:
        environment = _environ(proc, pid)
        if environment is not None:
            return Session(loaded=loaded, environment=environment)
    return Session(loaded=loaded, environment=fallback())
