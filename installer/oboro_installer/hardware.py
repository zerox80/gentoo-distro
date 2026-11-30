"""Which proprietary driver fits the hardware in this machine.

Read-only: PCI devices are read from sysfs and matched against the list of
supported cards that NVIDIA ships with its driver. That list names, for every
card the current driver has dropped, the legacy series that still supports it,
so the choice follows NVIDIA's own data instead of a table kept by hand.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

NVIDIA = 0x10DE
DISPLAY_CLASS = 0x03


@dataclass(frozen=True)
class PciDevice:
    slot: str
    vendor: int
    device: int
    device_class: int  # 24 bits: class, subclass, programming interface

    @property
    def is_display(self) -> bool:
        return self.device_class >> 16 == DISPLAY_CLASS


@dataclass(frozen=True)
class DriverOffer:
    # Key of the component in extras.json, or None when no driver we carry
    # supports the card and the open-source driver stays in use.
    component: str | None
    device_name: str
    reason: str
    # The reason as a code, for the window to word in the user's language:
    # "detected", "unsupported-card", "legacy-series" (see ``series``) or
    # "not-on-medium".
    code: str = ""
    series: str = ""


def _read_hex(path: Path) -> int | None:
    try:
        return int(path.read_text().strip(), 16)
    except (OSError, ValueError):
        return None


def pci_devices(sysfs: Path = Path("/sys")) -> list[PciDevice]:
    found = []
    for entry in sorted((sysfs / "bus/pci/devices").glob("*")):
        vendor = _read_hex(entry / "vendor")
        device = _read_hex(entry / "device")
        device_class = _read_hex(entry / "class")
        if None not in (vendor, device, device_class):
            found.append(PciDevice(entry.name, vendor, device, device_class))
    return found


def load_supported(path: Path) -> dict[int, list[dict]]:
    """NVIDIA's supported-gpus.json as {device id: [entries]}. A device id can
    have several entries, one per board variant."""
    chips: dict[int, list[dict]] = {}
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return chips
    for chip in data.get("chips", []):
        try:
            chips.setdefault(int(str(chip["devid"]), 16), []).append(chip)
        except (KeyError, ValueError):
            continue
    return chips


def nvidia_offer(
    devices: list[PciDevice], supported: dict[int, list[dict]], available: set[str]
) -> DriverOffer | None:
    """The NVIDIA driver to offer, or None if there is no NVIDIA graphics card.

    ``available`` holds the component keys present on the installation medium.
    """
    cards = [d for d in devices if d.vendor == NVIDIA and d.is_display]
    if not cards:
        return None

    fallback: DriverOffer | None = None
    for card in cards:
        entries = supported.get(card.device, [])
        name = entries[0].get("name", "NVIDIA graphics card") if entries else (
            f"NVIDIA graphics card {card.device:04x}")
        if not entries:
            fallback = fallback or DriverOffer(
                None, name, "this card is not in the driver's list of supported cards",
                code="unsupported-card")
            continue
        series = {entry.get("legacybranch") for entry in entries}
        if None in series:
            component = "nvidia-current"
        elif any(str(s).startswith("580") for s in series):
            component = "nvidia-580"
        else:
            oldest = sorted(str(s) for s in series)[0]
            fallback = fallback or DriverOffer(
                None, name, f"NVIDIA supports this card only in its {oldest} driver series, "
                            "which is not provided; the open-source driver is used",
                code="legacy-series", series=oldest)
            continue
        if component in available:
            return DriverOffer(component, name, "detected in this computer", code="detected")
        fallback = fallback or DriverOffer(
            None, name, "the matching driver is not on this installation medium",
            code="not-on-medium")
    return fallback
