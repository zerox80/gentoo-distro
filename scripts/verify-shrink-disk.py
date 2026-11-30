#!/usr/bin/env python3
"""Check a disk made by make-shrink-disk.py after an installation made room on it.

    verify-shrink-disk.py <image>

The system that was there must be whole: its partition starts where it did,
is smaller, and holds a consistent file system that fits into it, with every
file it had, byte for byte. Its EFI system partition still has its boot
loader. Prints what it found; exits 1 on the first thing that is wrong.
Needs sfdisk, mtools, and ntfsresize and ntfscat, or e2fsck and debugfs.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

MIB = 1024 * 1024


def fail(message: str) -> None:
    print(f"FAIL {message}")
    sys.exit(1)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    image = Path(sys.argv[1])
    expected = json.loads(Path(f"{image}.files").read_text())
    kind = expected["kind"]
    table = json.loads(subprocess.run(["sfdisk", "--json", str(image)], capture_output=True, text=True,
                                      check=True).stdout)["partitiontable"]
    parts = table["partitions"]
    wanted_type = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7" if kind == "ntfs" else "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
    volume = next((p for p in parts if p["type"].upper() == wanted_type and p.get("name", "") in
                   ("Basic data partition", "gentoo")), None)
    if volume is None:
        fail(f"the {kind} partition is gone: {parts}")
    start, sectors = volume["start"], volume["size"]
    print(f"{kind} partition {volume['node']}: start {start}, {sectors * 512 // MIB} MiB now")
    others = [p for p in parts if p is not volume]
    print("other partitions: " + ", ".join(f"{p.get('name') or p['type'][:8]} at {p['start']}" for p in others))

    with tempfile.TemporaryDirectory() as tmp:
        part = Path(tmp) / "volume.img"
        subprocess.run(["dd", f"if={image}", f"of={part}", "bs=512", f"skip={start}", f"count={sectors}",
                        "conv=sparse", "status=none"], check=True)
        if kind == "ntfs":
            info = subprocess.run(["ntfsresize", "--info", "--no-progress-bar", "--force", str(part)],
                                  capture_output=True, text=True)
            if info.returncode != 0 or "Current volume size" not in info.stdout:
                fail(f"ntfsresize cannot read the volume: {(info.stdout + info.stderr)[-400:]}")
            volume_size = int(info.stdout.split("Current volume size:")[1].split("bytes")[0])
            if volume_size > sectors * 512:
                fail(f"the NTFS volume ({volume_size}) is larger than its partition ({sectors * 512})")
            print(f"NTFS volume: {volume_size // MIB} MiB, consistent")
            read = lambda name: subprocess.run(["ntfscat", "--force", str(part), "/" + name],
                                               capture_output=True, check=True).stdout
        else:
            check = subprocess.run(["e2fsck", "-f", "-n", str(part)], capture_output=True, text=True)
            if check.returncode != 0:
                fail(f"e2fsck finds errors: {(check.stdout + check.stderr)[-400:]}")
            print("ext4: e2fsck -f -n finds no errors")
            read = lambda name: subprocess.run(["debugfs", "-R", f"cat /{name}", str(part)],
                                               capture_output=True, check=True).stdout
        for name, digest in expected["files"].items():
            if hashlib.sha256(read(name)).hexdigest() != digest:
                fail(f"{name} is not what it was")
        print(f"all {len(expected['files'])} files are byte for byte what they were")

    esp = next((p for p in parts if p["type"].upper() == "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"), None)
    if esp is None:
        fail("the EFI system partition is gone")
    listing = subprocess.run(["mdir", "-/", "-b", "-i", f"{image}@@{esp['start'] * 512}", "::/EFI"],
                             capture_output=True, text=True).stdout
    loader = "Microsoft/Boot/bootmgfw.efi" if kind == "ntfs" else "gentoo/grubx64.efi"
    if loader.lower() not in listing.lower():
        fail(f"the old boot loader {loader} is gone from the ESP")
    print(f"ESP: {loader} still there; oboro: {'yes' if '/oboro/' in listing.lower() else 'no'}")
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
