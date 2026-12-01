#!/usr/bin/env python3
"""Prove that an installation next to what is on an external disk kept it.

    verify-external-disk.py <before.json> <after.json> <free bytes>

The snapshots are those of verify-windows-disk.py. Every partition the disk
had before, except the one named "Blank" (which the installer was allowed to
replace), must be where it was, with the same identifier and every byte the
same. Every new partition must be one of the installer's (GPT name
oboro-...), none may overlap a kept one, and the largest unallocated region
left must hold at least <free bytes>: what the user chose to leave free.

Exit status 0 means the disk passed.
"""
import json
import sys
from pathlib import Path

SECTOR = 512
FIRST_USABLE = 2048          # sectors: what sfdisk leaves in front of the first partition
BACKUP_GPT = 33              # sectors at the end: the backup header and its entries
REPLACEABLE = "Blank"


def key(entry: dict) -> tuple:
    return (entry["start"], entry["size"], entry["type"], entry["uuid"])


def largest_gap(snapshot: dict) -> int:
    last = snapshot["size"] // SECTOR - BACKUP_GPT - 1
    cursor, largest = FIRST_USABLE, 0
    for part in sorted(snapshot["partitions"], key=lambda p: p["start"]):
        largest = max(largest, part["start"] - cursor)
        cursor = max(cursor, part["start"] + part["size"])
    return max(largest, last + 1 - cursor) * SECTOR


def check(before: dict, after: dict, free: int) -> list[str]:
    problems: list[str] = []
    new_by_key = {key(p): p for p in after["partitions"]}
    # An empty disk before (a disk that was erased) has nothing to keep; only
    # what was left free is checked then.
    kept = [p for p in before["partitions"] if p["name"] != REPLACEABLE]
    for old in kept:
        new = new_by_key.get(key(old))
        if new is None:
            problems.append(f"partition {old['index']} ({old['name']}) is gone or was moved")
        elif new["sha256"] != old["sha256"]:
            problems.append(f"partition {old['index']} ({old['name']}) has different contents")
    kept_keys = {key(p) for p in kept}
    added = [p for p in after["partitions"] if key(p) not in kept_keys]
    if not added:
        problems.append("the installer made no partition")
    for new in added:
        if not (new.get("name") or "").startswith("oboro-"):
            problems.append(f"partition {new['index']} ({new.get('name')}) is not one of the installer's")
        for old in kept:
            if new["start"] < old["start"] + old["size"] and old["start"] < new["start"] + new["size"]:
                problems.append(f"the new partition {new['index']} overlaps {old['name']}")
    gap = largest_gap(after)
    if gap < free:
        problems.append(f"{gap} bytes are left unallocated, {free} were to stay free")
    return problems


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    before = json.loads(Path(sys.argv[1]).read_text())
    after = json.loads(Path(sys.argv[2]).read_text())
    problems = check(before, after, int(sys.argv[3]))
    for line in problems:
        print(f"CHANGED: {line}")
    if not problems:
        names = ", ".join(p["name"] for p in before["partitions"] if p["name"] != REPLACEABLE)
        added = [p["name"] for p in after["partitions"] if p["name"].startswith("oboro-")]
        print(f"kept unchanged: {names}; made: {', '.join(added)}; "
              f"largest free region left: {largest_gap(after) / 1024**3:.1f} GiB")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
