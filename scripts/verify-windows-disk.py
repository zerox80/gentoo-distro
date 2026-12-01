#!/usr/bin/env python3
"""Prove that an installation left the simulated Windows disk alone.

    verify-windows-disk.py snapshot <image> <snapshot.json>
    verify-windows-disk.py compare <before.json> <after.json> identical|alongside|alongside-encrypted

"identical"  every byte of the disk is what it was (isolated installation,
             or installation to a different disk).
"alongside"  the installer was allowed to add one partition in free space and
             its own directory on the EFI system partition, and nothing else:
             every existing partition table entry, every byte of the other
             partitions, and every existing file on the ESP is unchanged.
"alongside-encrypted"  the same with two new partitions: /boot and the
             encrypted system.

Needs sfdisk and mtools. Exit status 0 means the disk passed.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SECTOR = 512
ESP_TYPE = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
OUR_ESP_DIRECTORY = "/efi/oboro/"
# systemd-stub, which starts an encrypted system's signed kernel images, keeps
# a 32-byte random seed in \loader on the ESP of the disk it starts from, at
# every start; there is no switch for it. Windows does not read it.
STUB_RANDOM_SEED = "/loader/random-seed"


BLOCK = 1024 * 1024


def sha256_range(image: Path, offset: int, length: int) -> str:
    """Checksum of a byte range, fast on sparse images.

    The range is read in fixed blocks. A block of zeros adds nothing to the
    checksum, every other block adds its position and its bytes. The result
    therefore depends only on the contents, not on how the host file system
    happens to store the image, and holes are skipped without being read.
    """
    digest = hashlib.sha256()
    end = offset + length
    zeros = bytes(BLOCK)
    with image.open("rb") as handle:
        fd = handle.fileno()
        position = offset
        while position < end:
            try:
                data_at = os.lseek(fd, position, os.SEEK_DATA)
            except OSError:  # nothing but a hole up to the end of the file
                break
            if data_at >= end:
                break
            position = max(position, offset + (data_at - offset) // BLOCK * BLOCK)
            block = os.pread(fd, min(BLOCK, end - position), position)
            if not block:
                break
            if block != zeros[: len(block)]:
                digest.update(position.to_bytes(8, "little"))
                digest.update(block)
            position += len(block)
    return digest.hexdigest()


def esp_files(image: Path, offset: int) -> dict[str, str]:
    fat = f"{image}@@{offset}"
    listing = subprocess.run(["mdir", "-i", fat, "-/", "-b", "::"], check=True,
                             capture_output=True, text=True).stdout
    files: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for line in listing.splitlines():
            path = line.strip()
            if not path.startswith("::") or path.endswith("/"):
                continue
            local = Path(tmp) / "f"
            local.unlink(missing_ok=True)
            subprocess.run(["mcopy", "-i", fat, path, str(local)], check=True)
            files[path[2:]] = hashlib.sha256(local.read_bytes()).hexdigest()
    return files


def snapshot(image: Path) -> dict:
    table = json.loads(subprocess.run(["sfdisk", "--json", str(image)], check=True,
                                      capture_output=True, text=True).stdout)["partitiontable"]
    partitions = []
    for index, part in enumerate(table.get("partitions", []), start=1):
        entry = {k: part.get(k) for k in ("start", "size", "type", "uuid", "name")}
        entry["index"] = index
        entry["sha256"] = sha256_range(image, part["start"] * SECTOR, part["size"] * SECTOR)
        if part["type"].upper() == ESP_TYPE:
            entry["files"] = esp_files(image, part["start"] * SECTOR)
        partitions.append(entry)
    return {
        "size": image.stat().st_size,
        "sha256": sha256_range(image, 0, image.stat().st_size),
        "partitions": partitions,
    }


def key(entry: dict) -> tuple:
    return (entry["start"], entry["size"], entry["type"], entry["uuid"])


def compare(before: dict, after: dict, mode: str) -> list[str]:
    problems: list[str] = []
    if mode == "identical":
        if before["sha256"] != after["sha256"]:
            problems.append("the disk image changed")
            for old, new in zip(before["partitions"], after["partitions"]):
                if old["sha256"] != new["sha256"]:
                    problems.append(f"  partition {old['index']} ({old['name']}) differs")
        return problems

    old_by_key = {key(p): p for p in before["partitions"]}
    new_by_key = {key(p): p for p in after["partitions"]}
    for k, old in old_by_key.items():
        new = new_by_key.get(k)
        if new is None:
            problems.append(f"partition {old['index']} ({old['name']}) is gone or was moved")
            continue
        if "files" in old:
            for path, digest in old["files"].items():
                if new["files"].get(path) != digest:
                    problems.append(f"ESP file {path} was changed or removed")
            for path in sorted(set(new["files"]) - set(old["files"])):
                if not path.lower().startswith(OUR_ESP_DIRECTORY) and path.lower() != STUB_RANDOM_SEED:
                    problems.append(f"ESP file {path} was added outside {OUR_ESP_DIRECTORY}")
        elif old["sha256"] != new["sha256"]:
            problems.append(f"partition {old['index']} ({old['name']}) has different contents")
    added = [p for k, p in new_by_key.items() if k not in old_by_key]
    expected = 2 if mode == "alongside-encrypted" else 1
    if len(added) != expected:
        problems.append(f"expected exactly {expected} new partition(s), found {len(added)}")
    for i, new in enumerate(added):
        for old in before["partitions"] + added[:i]:
            if new["start"] < old["start"] + old["size"] and old["start"] < new["start"] + new["size"]:
                problems.append(f"the new partition {new['index']} overlaps partition {old['index']}")
    return problems


def main() -> int:
    if len(sys.argv) == 4 and sys.argv[1] == "snapshot":
        Path(sys.argv[3]).write_text(json.dumps(snapshot(Path(sys.argv[2])), indent=1))
        return 0
    if len(sys.argv) == 5 and sys.argv[1] == "compare":
        before = json.loads(Path(sys.argv[2]).read_text())
        after = json.loads(Path(sys.argv[3]).read_text())
        problems = compare(before, after, sys.argv[4])
        for line in problems:
            print(f"CHANGED: {line}")
        if not problems:
            checked = len(before["partitions"])
            files = sum(len(p.get("files", {})) for p in before["partitions"])
            print(f"unchanged: {checked} partitions, {files} ESP files, mode {sys.argv[4]}")
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
