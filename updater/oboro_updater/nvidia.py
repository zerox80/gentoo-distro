"""Keeping the NVIDIA driver on a series that still supports the card.

Every few years NVIDIA drops older cards from its driver: a new series no
longer supports them, and the last series that does becomes a legacy branch
(595 dropped the GeForce GTX 700 to 1000, which stay with 580). Gentoo moves
x11-drivers/nvidia-drivers to each new series, and so does an update of
@world: the installer pins only the legacy series it chose itself.

So before the driver moves to a newer series, the list of supported cards
that NVIDIA ships with that series is read (supported-gpus.json, in NVIDIA's
.run file). It is the list the installer chooses the series from
(installer/oboro_installer/hardware.py), read the same way: a card is
supported if one of its entries names no legacy branch. If the new series
has moved a card of this computer to a legacy branch, a package.mask keeps
the driver at that branch and the working driver stays.
"""
from __future__ import annotations

import bz2
import gzip
import json
import lzma
import os
import re
import tarfile
from dataclasses import dataclass
from pathlib import Path

PACKAGE = "x11-drivers/nvidia-drivers"
NVIDIA = 0x10DE
DISPLAY_CLASS = 0x03

SYSFS = Path("/sys")
DOC_DIR = Path("/usr/share/doc")
# Written by this module only, and rewritten whole. The installer's mask for
# the 580 series is a file of its own (oboro-nvidia-580).
MASK_FILE = Path("/etc/portage/package.mask/oboro-nvidia-series")
# Marks a hold that was made because the new series could not be checked. It
# is lifted the next time the updater looks, so the check is tried again.
PROVISIONAL = "# provisional"

# supported-gpus.json is about 400 KiB; anything far bigger is not it.
_LIST_LIMIT = 32 * 1024 * 1024
_HEADER_LIMIT = 256 * 1024


def series(version: str) -> int:
    """'595.112.07-r2' -> 595."""
    return int(re.match(r"\d+", version).group(0))


def source_version(version: str) -> str:
    """The version NVIDIA's file is named after: '595.112.07-r2' -> '595.112.07'."""
    return re.sub(r"-r\d+$", "", version)


# --- the cards in this computer ----------------------------------------------

def _read_hex(path: Path) -> int | None:
    try:
        return int(path.read_text().strip(), 16)
    except (OSError, ValueError):
        return None


def display_cards(sysfs: Path | None = None) -> list[int]:
    """Device ids of the NVIDIA graphics cards in this computer."""
    sysfs = sysfs or SYSFS
    found = set()
    for entry in sorted((sysfs / "bus/pci/devices").glob("*")):
        vendor = _read_hex(entry / "vendor")
        device = _read_hex(entry / "device")
        device_class = _read_hex(entry / "class")
        if vendor == NVIDIA and device is not None and device_class is not None \
                and device_class >> 16 == DISPLAY_CLASS:
            found.add(device)
    return sorted(found)


# --- NVIDIA's list ------------------------------------------------------------

def parse_list(data: bytes | None) -> dict[int, list[dict]] | None:
    """supported-gpus.json as {device id: [entries]}, one entry per board
    variant. None if it is not such a list: an empty one would make every
    card look dropped."""
    if not data:
        return None
    try:
        chips = json.loads(data).get("chips", [])
    except (ValueError, AttributeError):
        return None
    found: dict[int, list[dict]] = {}
    for chip in chips if isinstance(chips, list) else []:
        devid = str(chip.get("devid", "")) if isinstance(chip, dict) else ""
        if re.fullmatch(r"0[xX][0-9a-fA-F]{1,4}", devid):
            found.setdefault(int(devid, 16), []).append(chip)
    return found or None


def _decompress(name: str, data: bytes) -> bytes:
    if name.endswith(".bz2"):
        return bz2.decompress(data)
    if name.endswith(".xz"):
        return lzma.decompress(data)
    if name.endswith(".gz"):
        return gzip.decompress(data)
    if name.endswith(".zst"):
        from compression import zstd       # Python 3.14
        return zstd.decompress(data)
    return data


def installed_list(version: str, doc_dir: Path | None = None) -> dict[int, list[dict]] | None:
    """The list of the installed driver, from its documentation. None if it
    is not there."""
    directory = (doc_dir or DOC_DIR) / f"nvidia-drivers-{version}"
    for path in sorted(directory.glob("supported-gpus.json*")):
        try:
            return parse_list(_decompress(path.name, path.read_bytes()))
        except Exception:       # damaged or in a format this Python cannot read
            continue
    return None


# Where the archive starts in a Makeself file, as Gentoo's unpacker.eclass
# finds it. Makeself 2.1.4 to 2.4.0 (NVIDIA's): the archive follows the line
# count in `offset=\`head -n 717 "$0" | wc -c\``. 2.4.5 and later: skip="717".
_HEAD_LINES = re.compile(rb'head -n (\d+) "?\$[0-9]"? \| wc -c')
_SKIP_LINES = re.compile(rb'^skip="(\d+)"', re.MULTILINE)


def list_from_run(path: Path) -> bytes | None:
    """supported-gpus.json from NVIDIA's .run file, without unpacking the rest
    or running anything from it. None if it cannot be found."""
    try:
        with open(path, "rb") as handle:
            header = handle.read(_HEADER_LIMIT)
            match = _HEAD_LINES.search(header) or _SKIP_LINES.search(header)
            if not match:
                return None
            handle.seek(0)
            for _ in range(int(match.group(1))):
                handle.readline()
            # Compressed with whatever NVIDIA chose; tarfile finds out which.
            with tarfile.open(fileobj=handle, mode="r|*") as archive:
                for member in archive:
                    if member.isfile() and member.name.rsplit("/", 1)[-1] == "supported-gpus.json":
                        if member.size > _LIST_LIMIT:
                            return None
                        return archive.extractfile(member).read()
    except Exception:           # damaged, or packed in a way this Python cannot read
        return None
    return None


def run_file(distdir: Path, version: str) -> Path | None:
    """NVIDIA's .run file of a version, once Portage has downloaded it."""
    found = sorted(distdir.glob(f"NVIDIA-Linux-*-{source_version(version)}.run"))
    machine = os.uname().machine
    for path in found:
        if f"-{machine}-" in path.name:
            return path
    return found[0] if found else None


# --- the decision -------------------------------------------------------------

@dataclass(frozen=True)
class Hold:
    ceiling: int            # the first series the driver must not move to
    card: str               # the card it is kept for, as NVIDIA names it
    pci_id: str             # "10de:1f08"
    last_series: int | None  # the legacy branch NVIDIA names for it; None if not listed

    @property
    def atom(self) -> str:
        return f">={PACKAGE}-{self.ceiling}"


def _branch(text) -> int | None:
    match = re.match(r"\d+", str(text or ""))
    return int(match.group(0)) if match else None


def _supports(entries: list[dict]) -> bool:
    return any(entry.get("legacybranch") is None for entry in entries)


def decide(new: dict[int, list[dict]], installed: dict[int, list[dict]] | None,
           cards: list[int], have: int, coming: int) -> Hold | None:
    """Whether the driver may move from series ``have`` to series ``coming``.

    ``new`` is the list of the coming series, ``installed`` that of the
    installed one (None if it is not on the disk). Only the cards the
    installed driver supports are protected: a card it does not drive loses
    nothing. Returns the hold to put in place, or None if the coming series
    supports every protected card.
    """
    hold: Hold | None = None
    for device in cards:
        if installed is not None and not _supports(installed.get(device, [])):
            continue
        entries = new.get(device, [])
        named = entries or (installed or {}).get(device, [])
        card = named[0].get("name") if named else f"NVIDIA graphics card {device:04x}"
        if not entries:
            # NVIDIA moves a dropped card to a legacy branch; it does not
            # leave it out. Unexpected, so the working driver stays.
            last, ceiling = None, have + 1
        elif _supports(entries):
            continue
        else:
            branches = [b for b in (_branch(e.get("legacybranch")) for e in entries) if b is not None]
            last = min(branches) if branches else None
            if last is not None and last >= coming:
                continue                    # its last series is this one or later
            # Never below the installed series, which works: the update is
            # not to replace it with an older one.
            ceiling = max(last if last is not None else have, have) + 1
        if hold is None or ceiling < hold.ceiling:
            hold = Hold(ceiling, card, f"{NVIDIA:04x}:{device:04x}", last)
    return hold


# --- the mask -----------------------------------------------------------------

def read_hold(mask_file: Path | None = None) -> str:
    try:
        return (mask_file or MASK_FILE).read_text()
    except OSError:
        return ""


def lift_provisional(mask_file: Path | None = None) -> bool:
    """Removes a hold that was made without being able to check. True if
    there was one."""
    mask_file = mask_file or MASK_FILE
    if PROVISIONAL not in read_hold(mask_file).splitlines():
        return False
    mask_file.unlink(missing_ok=True)
    return True


def write_hold(atom: str, reason: list[str], provisional: bool = False,
               mask_file: Path | None = None) -> None:
    """Replaces the mask in one step: Portage never reads half of it."""
    mask_file = mask_file or MASK_FILE
    lines = ["# Written by the Oboro OS updater. " + reason[0], *("# " + l for l in reason[1:])]
    if provisional:
        lines.append(PROVISIONAL)
    else:
        lines.append("# Delete this file to let the driver follow every new series again.")
    lines.append(atom)
    mask_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = mask_file.with_name(mask_file.name + ".new")
    with open(temporary, "w") as handle:
        handle.write("\n".join(lines) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, 0o644)
    os.replace(temporary, mask_file)
