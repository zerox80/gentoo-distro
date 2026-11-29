"""Talking to Portage: the commands and how to read what they print."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

# One definition of "update everything", shared by looking and doing, so that
# what is shown is what gets installed.
WORLD = [
    "--update", "--deep", "--newuse", "--with-bdeps=n",
    "--getbinpkg", "--binpkg-respect-use=y",
    "--autounmask=n", "--color=n",
    "@world",
]


# Printed by emerge when it cannot get the list of ready-made packages. It
# then goes on with what it has, which looks like "nothing new".
UNREACHABLE = "Error fetching binhost package info"


def pretend_argv() -> list[str]:
    return ["emerge", "--pretend", "--verbose", *WORLD]


def fetch_argv() -> list[str]:
    return ["emerge", "--fetchonly", *WORLD]


def install_argv() -> list[str]:
    # One failing package must not stop the rest; it is reported at the end.
    return ["emerge", "--keep-going=y", "--quiet-build=y", "--ask=n", *WORLD]


@dataclass(frozen=True)
class Update:
    name: str          # category/package
    new: str           # version that will be installed
    old: str           # installed version, empty for a new dependency
    action: str        # "update", "new", "reinstall" or "downgrade"
    binary: bool       # ready-made package, or built on this machine
    size_kib: int      # download size

    def as_dict(self) -> dict:
        return asdict(self)


_ENTRY = re.compile(r"^\[(binary|ebuild)\s+([^\]]*)\]\s+(\S+)(.*)$")
_VERSIONED = re.compile(r"^(?P<name>.+?)-(?P<version>\d[^-]*(?:-r\d+)?(?:-\d+)?)$")
_OLD = re.compile(r"^\s*\[([^\]\s]+)\]")
_SIZE = re.compile(r"([\d,]+)\s+KiB\s*$")


def _split(atom: str) -> tuple[str, str]:
    """'cat/pkg-1.2-r1:0/3::gentoo' -> ('cat/pkg', '1.2-r1')."""
    atom = atom.split("::", 1)[0].split(":", 1)[0]
    match = _VERSIONED.match(atom)
    return (match["name"], match["version"]) if match else (atom, "")


def parse_pretend(output: str) -> list[Update]:
    """The list of pending changes from ``emerge --pretend --verbose``."""
    updates = []
    for line in output.splitlines():
        match = _ENTRY.match(line)
        if not match:
            continue
        kind, flags, atom, rest = match.groups()
        name, new = _split(atom)
        old_match = _OLD.match(rest)
        old = _split(name + "-" + old_match.group(1))[1] if old_match else ""
        if "D" in flags:
            action = "downgrade"
        elif "U" in flags:
            action = "update"
        elif "N" in flags:
            action = "new"
        else:
            action = "reinstall"
        size = _SIZE.search(rest)
        updates.append(Update(
            name=name, new=new, old=old, action=action, binary=kind == "binary",
            size_kib=int(size.group(1).replace(",", "")) if size else 0,
        ))
    return updates


_PROGRESS = re.compile(r"^>>> (Fetching|Emerging|Installing|Completed)(?: binary)? \((\d+) of (\d+)\) (\S+)")


def parse_progress(line: str) -> tuple[str, int, int, str] | None:
    """(step, current, total, package) from one line of emerge's output."""
    match = _PROGRESS.match(line)
    if not match:
        return None
    step, current, total, atom = match.groups()
    name, version = _split(atom)
    return step.lower(), int(current), int(total), f"{name} {version}".strip()


# Portage prints the --keep-going summary through eerror, so every line starts
# with " * ". The heading is "The following package has failed ..." for one
# package and "The following 2 packages have failed ..." (wrapped at 72
# columns, so "postinst:" lands on a line of its own) for more.
_STAR = re.compile(r"^\s*\*\s?")
_FAILED_HEADING = re.compile(r"\b(?:packages have|package has) failed to build")
_FAILED = re.compile(r"^\s*\(([^,\s]+)[,\s].*scheduled for merge\)")
_COMPLETED = re.compile(r"^>>> Completed \(\d+ of \d+\) ")


def parse_failed(output: str) -> list[str]:
    """Packages emerge gave up on, from the summary --keep-going prints: the
    heading, an empty line, one entry per package, an empty line."""
    failed, collecting, found = [], False, 0
    for raw in output.splitlines():
        line = _STAR.sub("", raw, count=1)
        if _FAILED_HEADING.search(line):
            collecting, found = True, 0
            continue
        if not collecting:
            continue
        match = _FAILED.match(line)
        text = line.strip()
        if match:
            failed.append(_split(match.group(1))[0])
            found += 1
        elif not text:
            collecting = found == 0     # the empty line after the entries ends it
        elif not text.startswith("'") and text != "postinst:":
            collecting = False          # something else
    return failed


def merged_count(output: str) -> int:
    """How many packages emerge reports as installed."""
    return sum(1 for line in output.splitlines() if _COMPLETED.match(line))
