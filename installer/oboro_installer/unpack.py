"""Copies the live system's image onto the target, with real progress.

The source is the squashfs on the installation medium, not the running live
system: the live session's own changes (its user, its passwordless sudo, the
automatic login) live in a RAM overlay and are never copied.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable

SQUASHFS = Path("/run/initramfs/live/LiveOS/squashfs.img")

# The EFI system partition is mounted there already; a FAT file system takes
# neither owners nor permissions, and the boot loader step fills it.
EXCLUDE = ("boot/efi",)


class UnpackError(Exception):
    pass


def unsquashfs_argv(source: Path, target: Path) -> list[str]:
    return [
        "unsquashfs", "-force", "-dest", str(target), "-percentage",
        # Labels from the build host's SELinux mean nothing on Oboro OS.
        "-xattrs-exclude", r"^security\.selinux$",
        "-excludes", str(source), *EXCLUDE,
    ]


def parse_percentages(line: str) -> int | None:
    """unsquashfs -percentage prints bare numbers between its other lines."""
    text = line.strip()
    if text.isdigit():
        value = int(text)
        if 0 <= value <= 100:
            return value
    return None


def unpack(target: Path, progress: Callable[[float], None], log: Callable[[str], None],
           source: Path = SQUASHFS, argv: list[str] | None = None) -> None:
    """Extract ``source`` into ``target``. ``progress`` gets 0.0 to 1.0."""
    if not source.is_file():
        raise UnpackError(f"the system image {source} is not there")
    argv = argv or unsquashfs_argv(source, target)
    log("$ " + " ".join(argv))
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, bufsize=1)
    last = -1
    tail: list[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        value = parse_percentages(line)
        if value is not None:
            if value != last:
                last = value
                progress(value / 100)
            continue
        if line.strip():
            log(line.rstrip())
            tail = (tail + [line.strip()])[-5:]
    code = process.wait()
    if code != 0:
        raise UnpackError(f"unsquashfs failed ({code}): {tail[-1] if tail else 'no output'}")
    progress(1.0)
