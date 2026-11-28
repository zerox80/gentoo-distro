#!/usr/bin/env python3
"""Create a disk image that looks like a Windows 11 installation with BitLocker.

    make-windows-disk.py <image> [size in GiB, default 32]

Used by the installer tests as the disk that must survive. It contains no
Windows, only what an installer can see of one:

    1  EFI system partition (FAT32) with EFI/Microsoft/Boot/bootmgfw.efi,
       its BCD and the fallback loader EFI/Boot/bootx64.efi
    2  Microsoft reserved partition
    3  basic data partition carrying a BitLocker volume header
       -- unallocated space, as left by shrinking C: from inside Windows --
    4  Windows recovery environment partition, at the end of the disk

The contents are pseudo-random but reproducible, so any stray write shows up
as a changed checksum. Needs sfdisk, mkfs.vfat and mtools.
"""
import random
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

MIB = 1024 * 1024
SECTOR = 512
ESP_MIB, MSR_MIB, DATA_MIB, RECOVERY_MIB = 260, 16, 12 * 1024, 1024

TYPE_ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
TYPE_MSR = "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"
TYPE_DATA = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
TYPE_RECOVERY = "DE94BBA4-06D1-4D40-A16A-BFD50179D6AC"

# What libblkid looks for to report TYPE="BitLocker" (Windows 7 and later).
BITLOCKER_MAGIC = b"\xeb\x58\x90-FVE-FS-"
BITLOCKER_GUID = bytes.fromhex("3bd66749292ed84a8399f6a339e3d001")
FVE_METADATA_OFFSET = 32 * MIB


def noise(seed: str, length: int) -> bytes:
    return random.Random(seed).randbytes(length)


def write_at(image: Path, offset: int, data: bytes) -> None:
    with image.open("r+b") as handle:
        handle.seek(offset)
        handle.write(data)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    image = Path(sys.argv[1])
    size_mib = int(sys.argv[2]) * 1024 if len(sys.argv) > 2 else 32 * 1024

    with image.open("wb") as handle:
        handle.truncate(size_mib * MIB)

    esp_start, msr_start = 1, 1 + ESP_MIB
    data_start = msr_start + MSR_MIB
    recovery_start = size_mib - RECOVERY_MIB - 1
    script = "\n".join([
        "label: gpt",
        f'start={esp_start}MiB, size={ESP_MIB}MiB, type={TYPE_ESP}, name="EFI system partition"',
        f'start={msr_start}MiB, size={MSR_MIB}MiB, type={TYPE_MSR}, name="Microsoft reserved partition"',
        f'start={data_start}MiB, size={DATA_MIB}MiB, type={TYPE_DATA}, name="Basic data partition"',
        f"start={recovery_start}MiB, size={RECOVERY_MIB}MiB, type={TYPE_RECOVERY}",
    ]) + "\n"
    subprocess.run(["sfdisk", "--quiet", str(image)], input=script, text=True, check=True)

    # --- EFI system partition ----------------------------------------------
    subprocess.run(
        # One sector per cluster, as Windows formats it: with larger clusters a
        # partition this small has too few of them to be valid FAT32, and UEFI
        # firmware then cannot read it.
        ["mkfs.vfat", "-F", "32", "-s", "1", "-n", "SYSTEM", "--offset", str(esp_start * MIB // SECTOR),
         str(image), str(ESP_MIB * 1024)],
        check=True, stdout=subprocess.DEVNULL,
    )
    fat = f"{image}@@{esp_start * MIB}"
    subprocess.run(["mmd", "-i", fat, "::/EFI", "::/EFI/Microsoft", "::/EFI/Microsoft/Boot",
                    "::/EFI/Microsoft/Recovery", "::/EFI/Boot"], check=True)
    files = {
        "EFI/Microsoft/Boot/bootmgfw.efi": noise("bootmgfw", 1_600_000),
        "EFI/Microsoft/Boot/bootmgr.efi": noise("bootmgr", 1_500_000),
        "EFI/Microsoft/Boot/BCD": noise("bcd", 32_768),
        "EFI/Microsoft/Recovery/BCD": noise("recovery-bcd", 16_384),
        "EFI/Boot/bootx64.efi": noise("bootmgfw", 1_600_000),
    }
    with tempfile.TemporaryDirectory() as tmp:
        for name, content in files.items():
            local = Path(tmp) / "payload"
            local.write_bytes(content)
            subprocess.run(["mcopy", "-i", fat, str(local), f"::/{name}"], check=True)

    # --- Microsoft reserved partition --------------------------------------
    write_at(image, msr_start * MIB, noise("msr", MIB))

    # --- BitLocker volume ---------------------------------------------------
    boot = bytearray(noise("bitlocker-boot", SECTOR))
    boot[0:11] = BITLOCKER_MAGIC
    boot[160:176] = BITLOCKER_GUID
    boot[176:184] = struct.pack("<Q", FVE_METADATA_OFFSET)
    boot[510:512] = b"\x55\xaa"
    base = data_start * MIB
    write_at(image, base, bytes(boot))
    # FVE metadata: a 64-byte block header, then a 48-byte header that declares
    # no entries. libblkid follows the boot sector to this block and checks it.
    block_header = (b"-FVE-FS-" + struct.pack("<HH", 0, 2)).ljust(64, b"\0")
    metadata_header = (struct.pack("<IIII", 48, 1, 48, 48) + noise("volume-id", 16)).ljust(48, b"\0")
    write_at(image, base + FVE_METADATA_OFFSET, block_header + metadata_header + noise("fve", 4096))
    # "Encrypted data" spread over the volume, including its very last block.
    for index in range(16):
        offset = (index * (DATA_MIB * MIB - MIB) // 15) // 4096 * 4096
        if offset in (0, FVE_METADATA_OFFSET):
            offset += 8192
        write_at(image, base + offset, noise(f"data-{index}", 65536))

    # --- recovery partition -------------------------------------------------
    write_at(image, recovery_start * MIB, noise("winre", 4 * MIB))
    return 0


if __name__ == "__main__":
    sys.exit(main())
