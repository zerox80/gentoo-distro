"""``python -m diskguard`` prints what the installer sees. Read-only."""
from __future__ import annotations

import sys

from .inventory import scan


def _size(n: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def main() -> int:
    inv = scan()
    for disk in inv.disks:
        tags = ["external" if disk.is_external else "internal"]
        if disk.is_live_medium:
            tags.append("live medium")
        if disk.is_in_use:
            tags.append("in use")
        elif disk.user_mounts:
            tags.append("mounted by the desktop")
        if disk.has_windows:
            tags.append("Windows")
        if disk.has_bitlocker:
            tags.append("BitLocker")
        print(f"{disk.path}  {_size(disk.size)}  [{', '.join(tags)}]")
        for part in disk.partitions:
            kind = (
                "ESP" if part.is_esp
                else "Microsoft reserved" if part.is_msr
                else "Windows recovery" if part.is_windows_recovery
                else part.fstype or "unknown"
            )
            mark = "  protected" if part.is_protected else ""
            print(f"  {part.path}  {_size(part.size)}  {kind}{mark}")
    if inv.has_bitlocker:
        print("\nBitLocker found: Windows will not be chain-loaded, and the "
              "recovery key must be confirmed before installing.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
