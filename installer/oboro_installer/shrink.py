"""Making room next to a system that fills its disk: how far a partition can
be shrunk, and how the space is best shared.

Pure functions: what the file system tools print goes in, sizes come out.
They only ever *read* (``ntfsresize --info``, ``resize2fs -P``, the usage of
a btrfs mounted read-only); the shrinking itself is the engine's, after
diskguard has allowed it.

The proposal follows what people expect from a computer they share between
two systems: half each, as long as the system that is there keeps what it
uses plus room to grow. On a 400 GB disk where Windows uses 120 GB that is
200 GB each; where Windows uses 300 GB of a 400 GB disk it is what is left
after Windows' room to grow. The window lets the user move the line between
the smallest and the largest share.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

GIB = 1024**3
MIB = 1024**2

# File systems the installer can shrink. XFS cannot be shrunk at all; a
# BitLocker volume only from inside Windows.
SHRINKABLE = frozenset({"ntfs", "ext2", "ext3", "ext4", "btrfs"})

# What the system that is there keeps beyond what it uses: updates, new files.
GROW_MIN = 10 * GIB
GROW_SHARE = 5          # and at least a fifth of what it uses


class ShrinkError(Exception):
    """The partition cannot be shrunk now. ``code`` says why, for the window."""

    def __init__(self, code: str, detail: str = ""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class Split:
    """How a partition's space can be shared, in bytes."""
    size: int          # the partition as it is
    keep_min: int      # the smallest it may become
    oboro_min: int     # the smallest share for the new system
    oboro_max: int     # the largest share for the new system
    recommended: int   # the proposal

    def keeps(self, oboro: int) -> int:
        """What the existing system keeps when the new one gets ``oboro``."""
        return self.size - oboro


def round_down(value: int, unit: int = MIB) -> int:
    return value // unit * unit


def round_up(value: int, unit: int = MIB) -> int:
    return -(-value // unit) * unit


def split_for(size: int, used_min: int, oboro_min: int) -> Split | None:
    """The proposal for a partition of ``size`` bytes whose file system needs
    at least ``used_min``. None when the new system would not fit."""
    keep_min = round_up(used_min + max(GROW_MIN, used_min // GROW_SHARE))
    if keep_min >= size:
        return None
    oboro_max = round_down(size - keep_min)
    if oboro_max < oboro_min:
        return None
    half = round_down(size // 2, GIB)
    recommended = min(max(half, oboro_min), oboro_max)
    return Split(size=size, keep_min=size - oboro_max, oboro_min=oboro_min,
                 oboro_max=oboro_max, recommended=recommended)


def checked_share(split: Split, oboro: int) -> int:
    """The share the user picked, on a MiB boundary and within the limits."""
    oboro = round_down(oboro)
    if not split.oboro_min <= oboro <= split.oboro_max:
        raise ShrinkError("share-out-of-range",
                          f"{oboro} is not between {split.oboro_min} and {split.oboro_max}")
    return oboro


# --- what the tools print ------------------------------------------------------

def ntfs_min_size(info: str) -> int:
    """``ntfsresize --info --force`` -> the smallest size the volume can have.
    Raises ShrinkError for a volume Windows did not shut down properly: one
    that is hibernated (also "Fast startup") must not be touched at all."""
    lowered = info.lower()
    if "hibernat" in lowered or "unsafe state" in lowered:
        raise ShrinkError("windows-hibernated")
    if "scheduled for check" in lowered or "chkdsk" in lowered:
        raise ShrinkError("ntfs-needs-check")
    match = re.search(r"You might resize at (\d+) bytes", info)
    if not match:
        if "bitlocker" in lowered:
            raise ShrinkError("bitlocker")
        raise ShrinkError("ntfs-unreadable", info.strip().splitlines()[-1] if info.strip() else "")
    return int(match.group(1))


def ext_min_size(estimate: str, header: str) -> int:
    """``resize2fs -P`` and ``dumpe2fs -h`` -> the smallest size in bytes."""
    blocks = re.search(r"Estimated minimum size of the filesystem:\s*(\d+)", estimate)
    block_size = re.search(r"^Block size:\s*(\d+)", header, re.MULTILINE)
    if not blocks or not block_size:
        raise ShrinkError("ext-unreadable")
    return int(blocks.group(1)) * int(block_size.group(1))


def btrfs_min_size(usage: str) -> int:
    """``btrfs filesystem usage -b`` -> a size the file system can be shrunk
    to: what it uses, with room for btrfs' own chunks."""
    used = re.search(r"^\s*Used:\s*(\d+)", usage, re.MULTILINE)
    if not used:
        raise ShrinkError("btrfs-unreadable")
    return int(used.group(1)) + int(used.group(1)) // 10 + 2 * GIB
