"""What can be said about where a package file came from.

A .deb or .rpm file carries no proof of who made it. What can be shown is the
address the file was downloaded from, if the browser recorded it, and the
file's checksum, which the user can compare with the one its publisher gives.

The file is where anyone may have put it: in a folder that belongs to another
user, or on a network share, where it can be another file at every reading.
So it is read once, into a copy of the user's own (``snapshot``), and what the
window shows, every checksum, and the comparison with the publisher's are all
of that one copy. A second reading for any of them would let someone show a
harmless file to the analysis, the publisher's file to the comparison, and a
third one to the installation.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .archive import PackageError

# Browsers and download tools note the address in an extended attribute.
ORIGIN_ATTRIBUTE = "user.xdg.origin.url"
# Length of a checksum in hexadecimal digits -> how it was computed.
ALGORITHMS = {32: "md5", 40: "sha1", 64: "sha256", 128: "sha512"}


def digest(path: Path, algorithm: str = "sha256") -> str:
    state = hashlib.new(algorithm)
    with open(path, "rb") as handle:
        while chunk := handle.read(4 * 1024 * 1024):
            state.update(chunk)
    return state.hexdigest()


def origin(path: Path) -> str:
    """The recorded download address, or "" if there is none. Whoever wrote
    the file can write this too, so it is information, not proof."""
    try:
        value = os.getxattr(path, ORIGIN_ATTRIBUTE).decode("utf-8", "replace")
    except (OSError, AttributeError):
        return ""
    value = "".join(c for c in value if c.isprintable()).strip()
    return value[:500]


def pasted_checksum(pasted: str) -> tuple[str, str] | None:
    """(algorithm, checksum in lower case) of the first checksum in a text
    copied from the publisher's site; None if it holds none."""
    for candidate in re.findall(r"[0-9a-fA-F]+", pasted):
        if len(candidate) in ALGORITHMS:
            return ALGORITHMS[len(candidate)], candidate.lower()
    return None


def compare(path: Path, pasted: str) -> dict:
    """Compare a file with a checksum copied from the publisher's site, for
    the command line. This reads the file as it is now; the window compares
    with the checksums of the copy that was looked at instead."""
    found = pasted_checksum(pasted)
    if found is None:
        return {"algorithm": None, "matches": None}
    algorithm, checksum = found
    return {"algorithm": algorithm, "matches": digest(path, algorithm) == checksum}


def _copy(path: Path, target: Path) -> dict:
    """Copy a regular file, read once from start to end, and return every
    checksum of what was copied."""
    states = {name: hashlib.new(name) for name in ALGORITHMS.values()}
    # Not blocking: opening a pipe would wait for ever.
    source = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(source).st_mode):
            raise PackageError("this is not a regular file")
        out = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(out, "wb") as copy:
            while chunk := os.read(source, 4 * 1024 * 1024):
                for state in states.values():
                    state.update(chunk)
                copy.write(chunk)
    finally:
        os.close(source)
    return {name: state.hexdigest() for name, state in states.items()}


@contextmanager
def snapshot(path: Path):
    """``(copy, checksums)``: the file as it was at one reading, in a folder
    only this user can open, and that copy's checksums by algorithm. The copy
    is gone when the block ends. Whoever can change the file at ``path`` can
    change nothing about what is looked at inside the block."""
    scratch = "/var/tmp" if os.access("/var/tmp", os.W_OK) else None
    # Named like the analysis's own work folders: one a killed run leaves is
    # removed with them at the next analysis.
    work = Path(tempfile.mkdtemp(prefix="oboro-pkg-", dir=scratch))
    try:
        copy = work / "package"
        yield copy, _copy(Path(path), copy)
    finally:
        shutil.rmtree(work, ignore_errors=True)
