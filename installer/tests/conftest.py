import sys
from pathlib import Path

import pytest

# The packages under test, and this directory for the helpers in disks.py.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from disks import inventory, live_usb_stick, usb_ssd, windows_bitlocker_disk  # noqa: E402


@pytest.fixture
def laptop():
    """Windows with BitLocker on the internal NVMe, an empty USB SSD, and the
    live USB stick we booted from."""
    return inventory(windows_bitlocker_disk(), usb_ssd(), live_usb_stick())
