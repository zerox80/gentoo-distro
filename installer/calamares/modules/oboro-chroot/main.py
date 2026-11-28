"""Calamares job: mount /dev, /proc, /sys and /run into the copied system."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

from oboro_installer import engine  # noqa: E402


def pretty_name():
    return "Preparing the installed system"


def run():
    try:
        engine.mount_api()
    except Exception as exc:  # noqa: BLE001
        engine.abort()
        return ("The installed system could not be prepared", str(exc))
    return None
