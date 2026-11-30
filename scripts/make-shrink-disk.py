#!/usr/bin/env python3
"""Create a disk image whose system fills it, for the tests that make room.

    make-shrink-disk.py <image> ntfs|ext4 [size in GiB, default 48]

    ntfs  a Windows without BitLocker: EFI system partition with Microsoft's
          boot files, Microsoft reserved partition, an NTFS volume over the
          rest of the disk but for the recovery partition at its end
    ext4  a Linux (Gentoo, say) on ext4 next to its EFI system partition

The volume carries files with known, reproducible contents; their checksums
are written to <image>.files, so that verify-shrink-disk.py can prove that
shrinking kept every one. Nothing is unallocated: the only way to install
next to it is to make room. Needs sfdisk, mkfs.vfat, mtools, and mkntfs and
ntfscp or mkfs.ext4.
"""
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

MIB = 1024 * 1024
ESP_MIB, MSR_MIB, RECOVERY_MIB = 260, 16, 1024
TYPE_ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
TYPE_MSR = "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"
TYPE_DATA = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
TYPE_LINUX = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
TYPE_RECOVERY = "DE94BBA4-06D1-4D40-A16A-BFD50179D6AC"
# Enough data to show up in the file system's minimum size, little enough
# to stay quick: 2 GiB in 64 files.
FILES = [(f"Users/tester/Documents/file-{i:02d}.bin", 32 * MIB) for i in range(64)]


def content(name: str, size: int) -> bytes:
    return random.Random(name).randbytes(size)


def sh(*argv, **kw):
    subprocess.run([str(a) for a in argv], check=True, **kw)


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[2] not in ("ntfs", "ext4"):
        print(__doc__, file=sys.stderr)
        return 2
    image, kind = Path(sys.argv[1]), sys.argv[2]
    size_mib = int(sys.argv[3]) * 1024 if len(sys.argv) > 3 else 48 * 1024
    with image.open("wb") as handle:
        handle.truncate(size_mib * MIB)

    esp_start = 1
    lines = ["label: gpt", f'start={esp_start}MiB, size={ESP_MIB}MiB, type={TYPE_ESP}, name="EFI system partition"']
    if kind == "ntfs":
        msr_start = esp_start + ESP_MIB
        data_start = msr_start + MSR_MIB
        recovery_start = size_mib - RECOVERY_MIB - 1
        data_mib = recovery_start - data_start
        lines += [f'start={msr_start}MiB, size={MSR_MIB}MiB, type={TYPE_MSR}, name="Microsoft reserved partition"',
                  f'start={data_start}MiB, size={data_mib}MiB, type={TYPE_DATA}, name="Basic data partition"',
                  f"start={recovery_start}MiB, size={RECOVERY_MIB}MiB, type={TYPE_RECOVERY}"]
    else:
        data_start = esp_start + ESP_MIB
        data_mib = size_mib - data_start - 1
        lines.append(f'start={data_start}MiB, size={data_mib}MiB, type={TYPE_LINUX}, name="gentoo"')
    sh("sfdisk", "--quiet", image, input="\n".join(lines) + "\n", text=True)

    sh("mkfs.vfat", "-F", "32", "-s", "1", "-n", "SYSTEM", "--offset", esp_start * MIB // 512,
       image, ESP_MIB * 1024, stdout=subprocess.DEVNULL)
    fat = f"{image}@@{esp_start * MIB}"
    loader = "EFI/Microsoft/Boot/bootmgfw.efi" if kind == "ntfs" else "EFI/gentoo/grubx64.efi"
    sh("mmd", "-i", fat, "::/EFI", "::/EFI/" + loader.split("/")[1])
    if kind == "ntfs":
        sh("mmd", "-i", fat, "::/EFI/Microsoft/Boot")

    sums: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / "payload"
        payload.write_bytes(content(loader, 1_500_000))
        sh("mcopy", "-i", fat, payload, "::/" + loader)
        volume = Path(tmp) / "volume.img"
        with volume.open("wb") as handle:
            handle.truncate(data_mib * MIB)
        if kind == "ntfs":
            sh("mkntfs", "--fast", "--force", "--quiet", "--label", "Windows",
               "--partition-start", data_start * MIB // 512, "--sectors-per-track", "63", "--heads", "255",
               volume)
            for name, size in FILES:
                local = Path(tmp) / "file"
                data = content(name, size)
                local.write_bytes(data)
                sums[name] = hashlib.sha256(data).hexdigest()
                # ntfscp creates no directories: the files go to the top.
                sh("ntfscp", "--force", "--quiet", volume, local, "/" + name.rsplit("/", 1)[-1])
        else:
            tree = Path(tmp) / "tree"
            for name, size in FILES:
                path = tree / name
                path.parent.mkdir(parents=True, exist_ok=True)
                data = content(name, size)
                path.write_bytes(data)
                sums[name] = hashlib.sha256(data).hexdigest()
            sh("mkfs.ext4", "-q", "-F", "-L", "gentoo", "-d", tree, volume)
        # Into the disk at the partition's place, holes left as holes.
        sh("dd", f"if={volume}", f"of={image}", "bs=1M", f"seek={data_start}", "conv=notrunc,sparse",
           "status=none")
    Path(f"{image}.files").write_text(json.dumps({"kind": kind, "files": {
        (name.rsplit("/", 1)[-1] if kind == "ntfs" else name): digest for name, digest in sums.items()}},
        indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
