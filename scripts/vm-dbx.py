#!/usr/bin/env python3
"""vm-dbx.py <variable store> <output> <raw|qcow2> <keep>

A copy of a VM's firmware variables (OVMF_VARS) whose list of revoked boot
loaders (dbx) has only its first <keep> entries left: what the firmware of
another computer has that never got the newer revocations, or of this one
after someone put an old list back.

The other entries are not cut out but overwritten with the first one, which
the list then names many times over: the variable keeps its size and nothing
else in the store moves. Everything else (the keys, shim's list, the boot
entries) stays as it was. Prints how many entries there were.
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

# EFI_IMAGE_SECURITY_DATABASE_GUID, as it lies in the store.
SECURITY_DATABASE = bytes.fromhex("cbb219d73a3d9645a3bcdad00e67656f")
VARIABLE_START = 0x55AA
VARIABLE_ADDED = 0x3F
# AUTHENTICATED_VARIABLE_HEADER: StartId, State, Reserved, Attributes,
# MonotonicCount, TimeStamp, PubKeyIndex, NameSize, DataSize, VendorGuid.
HEADER = struct.Struct("<HBBIQ16sIII16s")


def dbx_data(store: bytes) -> tuple[int, int]:
    """Where the value of dbx lies in the store: (offset, size)."""
    if store[40:44] != b"_FVH":
        sys.exit("not a firmware volume: no _FVH signature")
    (volume_header,) = struct.unpack_from("<H", store, 48)
    (store_size,) = struct.unpack_from("<I", store, volume_header + 16)
    pos, end = volume_header + 28, volume_header + store_size
    while pos + HEADER.size <= end:
        start, state, _, _, _, _, _, name_size, data_size, guid = HEADER.unpack_from(store, pos)
        if start != VARIABLE_START:
            break
        name = store[pos + HEADER.size:pos + HEADER.size + name_size].decode("utf-16-le").rstrip("\0")
        data = pos + HEADER.size + name_size
        if state == VARIABLE_ADDED and name == "dbx" and guid == SECURITY_DATABASE:
            return data, data_size
        pos = (data + data_size + 3) & ~3
    sys.exit("the variable store has no dbx")


def shorten(store: bytearray, keep: int) -> int:
    """Overwrites all but the first <keep> entries of dbx; returns how many
    there were."""
    start, size = dbx_data(store)
    pos, count = start, 0
    while pos < start + size:
        list_size, header, entry = struct.unpack_from("<III", store, pos + 16)
        if list_size < 28 + header or entry <= 16 or pos + list_size > start + size:
            sys.exit("dbx does not add up")
        first = pos + 28 + header
        for at in range(first, pos + list_size, entry):
            if count >= keep:
                # Without the owner's GUID: the same revocation once more.
                store[at + 16:at + entry] = store[first + 16:first + entry]
            count += 1
        pos += list_size
    return count


def main() -> None:
    if len(sys.argv) != 5 or sys.argv[3] not in ("raw", "qcow2"):
        sys.exit(__doc__)
    source, output, fmt, keep = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "vars.raw"
        subprocess.run(["qemu-img", "convert", "-f", fmt, "-O", "raw", source, raw], check=True)
        store = bytearray(raw.read_bytes())
        count = shorten(store, keep)
        if count <= keep:
            sys.exit(f"dbx has only {count} entries: nothing to lose")
        raw.write_bytes(store)
        subprocess.run(["qemu-img", "convert", "-f", "raw", "-O", fmt, raw, output], check=True)
    print(f"dbx: {keep} of {count} entries left")


if __name__ == "__main__":
    main()
