"""What the scroll shim reads, and how its settings file is changed.

The rules are the shim's own (``src/lib.rs`` at the commit the ebuild pins):

* The process environment gives the fallback values, read once.
* The file named by ``SCROLL_CONFIG_FILE`` overrides them, one ``KEY=value``
  per line. Blank lines and lines starting with ``#`` are skipped, and so are
  settings the shim does not know.
* One line it cannot read (no ``=``, a scale that is not a finite number, a
  switch that is not 0, 1, true or false) makes it ignore the whole file and
  keep what it had.
* A scroll value is multiplied by the scale of its axis and by the scale of
  the device it comes from.

Changing a setting touches the line of that setting and nothing else, so
comments and settings this program does not know stay where they are.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Mapping

# Setting -> field of Settings.
SCALES = {
    "SCROLL_SCALE": "scale",
    "SCROLL_SCALE_X": "scale_x",
    "SCROLL_SCALE_Y": "scale_y",
    "SCROLL_SCALE_WHEEL": "scale_wheel",
    "SCROLL_SCALE_FINGER": "scale_finger",
    "SCROLL_SCALE_CONTINUOUS": "scale_continuous",
}
SWITCHES = {
    "SCROLL_DISABLE": "disable",
    "SCROLL_DEBUG": "debug",
}
KEYS = (*SCALES, *SWITCHES)

# What Rust's f64 parser takes, without "inf" and "nan": the shim drops those.
_NUMBER = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")


def parse_scale(text: str) -> float | None:
    """A scale as the shim reads it: a finite number, or None."""
    if not _NUMBER.match(text):
        return None
    value = float(text)
    return value if math.isfinite(value) else None


def parse_switch(text: str) -> bool | None:
    """A switch as the shim reads it from the file: 0, 1, false or true."""
    lowered = text.lower()
    if lowered not in ("0", "1", "false", "true"):
        return None
    return lowered in ("1", "true")


def format_scale(value: float) -> str:
    """A scale as it is written to the file. Raises ValueError for anything
    the shim would refuse to read."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"not a number: {value!r}")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"not a finite number: {value!r}")
    return repr(value)


@dataclass(frozen=True)
class Settings:
    """The values the shim works with. None means "not set": an axis then
    uses the base scale and a device is not scaled on top."""

    scale: float = 1.0
    scale_x: float | None = None
    scale_y: float | None = None
    scale_wheel: float | None = None
    scale_finger: float | None = None
    scale_continuous: float | None = None
    disable: bool = False
    debug: bool = False

    @classmethod
    def from_environment(cls, environment: Mapping[str, str]) -> Settings:
        """The fallback values, from the environment of the process the shim
        is loaded into. What cannot be read counts as not set."""
        values: dict = {}
        for key, field in SCALES.items():
            value = parse_scale(environment.get(key, ""))
            if value is not None:
                values[field] = value
        for key, field in SWITCHES.items():
            values[field] = environment.get(key, "").lower() in ("1", "true")
        return cls(**values)

    @property
    def vertical(self) -> float:
        return self.scale if self.scale_y is None else self.scale_y

    @property
    def horizontal(self) -> float:
        return self.scale if self.scale_x is None else self.scale_x

    @property
    def wheel(self) -> float:
        return 1.0 if self.scale_wheel is None else self.scale_wheel

    @property
    def finger(self) -> float:
        return 1.0 if self.scale_finger is None else self.scale_finger

    @property
    def continuous(self) -> float:
        return 1.0 if self.scale_continuous is None else self.scale_continuous

    def multiplier(self, axis: str, source: str | None = None) -> float:
        """What a scroll value is multiplied by. ``axis`` is "vertical" or
        "horizontal"; ``source`` is "wheel", "finger", "continuous" or None
        for a device the shim cannot tell apart."""
        if self.disable:
            return 1.0
        by_source = {"wheel": self.wheel, "finger": self.finger, "continuous": self.continuous}
        return getattr(self, axis) * by_source.get(source, 1.0)


class Document:
    """The lines of a settings file."""

    def __init__(self, text: str = ""):
        self.lines = text.split("\n")
        if self.lines[-1] == "":           # the end of the last line, not a line of its own
            self.lines.pop()

    def text(self) -> str:
        return "".join(line + "\n" for line in self.lines)

    def _entries(self):
        """(index, name, value) of every line that sets something. The name
        is None for a line that is neither a comment nor ``name=value``."""
        for index, raw in enumerate(self.lines):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            name, equals, value = line.partition("=")
            yield (index, name.strip(), value.strip()) if equals else (index, None, "")

    def names(self) -> set[str]:
        """The settings the file has a line for, known to the shim or not."""
        return {name for _index, name, _value in self._entries() if name is not None}

    def problems(self) -> list[int]:
        """Indexes of the lines the shim cannot read. One is enough for it to
        ignore the whole file."""
        found = []
        for index, name, value in self._entries():
            if (name is None
                    or name in SCALES and parse_scale(value) is None
                    or name in SWITCHES and parse_switch(value) is None):
                found.append(index)
        return found

    def apply(self, base: Settings = Settings()) -> Settings:
        """The settings this file gives on top of ``base``, as the shim
        computes them. Lines it cannot read are left out, which is what the
        file says once ``repair`` has been through it."""
        values: dict = {}
        for _index, name, value in self._entries():
            if name in SCALES and (scale := parse_scale(value)) is not None:
                values[SCALES[name]] = scale
            elif name in SWITCHES and (switch := parse_switch(value)) is not None:
                values[SWITCHES[name]] = switch
        return replace(base, **values)

    def set(self, key: str, value) -> None:
        """Set a scale to a number or a switch to True or False. The line
        that decides the setting today, the last one, is rewritten; without
        one, a line is added at the end."""
        if key in SCALES:
            line = f"{key}={format_scale(value)}"
        elif key in SWITCHES:
            if not isinstance(value, bool):
                raise ValueError(f"{key} is on or off, not {value!r}")
            line = f"{key}={int(value)}"
        else:
            raise ValueError(f"not a setting of the scroll shim: {key!r}")
        last = None
        for index, name, _value in self._entries():
            if name == key:
                last = index
        if last is None:
            self.lines.append(line)
        else:
            self.lines[last] = line

    def unset(self, *keys: str) -> None:
        """Remove every line that sets one of ``keys``."""
        drop = {index for index, name, _value in self._entries() if name in keys}
        self.lines = [line for index, line in enumerate(self.lines) if index not in drop]

    def repair(self) -> int:
        """Turn the lines the shim cannot read into comments, so that it
        accepts the file again and nothing is lost. Returns how many."""
        broken = self.problems()
        for index in broken:
            self.lines[index] = "# " + self.lines[index]
        return len(broken)


def default_path(environment: Mapping[str, str] = os.environ) -> Path:
    """Where Oboro OS points the shim: systemd's ``%E`` for a user."""
    base = environment.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return Path(base) / "libinput-scroll-shim" / "settings.conf"


class Store:
    """The settings file of one user.

    Every change reads the file again first: it may have been edited by hand
    since, and the shim re-reads it at any moment, so what is written is
    always the whole file, put in place with a rename."""

    def __init__(self, path: Path, base: Settings = Settings()):
        self.path = Path(path)
        self.base = base                    # what applies where the file says nothing

    def read_text(self) -> str | None:
        """The file as it is; None if there is none."""
        try:
            return self.path.read_text(encoding="utf-8", errors="replace")
        except FileNotFoundError:
            return None

    def load(self) -> Document:
        return Document(self.read_text() or "")

    def settings(self) -> Settings:
        return self.load().apply(self.base)

    def write_text(self, text: str | None) -> None:
        """Put ``text`` in place of the file. With nothing to say there is no
        file: that is the state in which the shim uses its defaults."""
        if not text:
            self.path.unlink(missing_ok=True)
            return
        # A settings file kept elsewhere and linked here stays a link.
        target = Path(os.path.realpath(self.path))
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{os.getpid()}.tmp")
        try:
            with open(temporary, "w", encoding="utf-8", errors="replace") as file:
                file.write(text)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)

    def change(self, values: Mapping[str, object]) -> Document:
        """Set scales and switches. A line the shim cannot read is commented
        out on the way: with it in the file, the change would do nothing."""
        document = self.load()
        document.repair()
        for key, value in values.items():
            document.set(key, value)
        self.write_text(document.text())
        return document

    def repair(self) -> int:
        document = self.load()
        repaired = document.repair()
        if repaired:
            self.write_text(document.text())
        return repaired

    def reset(self) -> str | None:
        """Back to the defaults: every setting of the shim leaves the file,
        and the file goes if nothing else was in it. Returns what the file
        held before, for ``restore``."""
        before = self.read_text()
        document = Document(before or "")
        document.unset(*KEYS)
        document.repair()
        self.write_text(document.text())
        return before

    def restore(self, text: str | None) -> None:
        """Undo a reset: put back what ``reset`` returned."""
        self.write_text(text)
