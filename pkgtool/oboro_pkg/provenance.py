"""What can be said about where a package file came from.

A .deb or .rpm file carries no proof of who made it. What can be shown is the
address the file was downloaded from, if the browser recorded it, and the
file's checksum, which the user can compare with the one its publisher gives.
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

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


def compare(path: Path, pasted: str) -> dict:
    """Compare the file with a checksum copied from the publisher's site.
    ``matches`` is None if the text holds no checksum."""
    for candidate in re.findall(r"[0-9a-fA-F]+", pasted):
        if len(candidate) in ALGORITHMS:
            algorithm = ALGORITHMS[len(candidate)]
            return {"algorithm": algorithm, "matches": digest(path, algorithm) == candidate.lower()}
    return {"algorithm": None, "matches": None}
