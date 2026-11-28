"""Calamares job: unmount, verify nothing else changed, remove write blocks."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

from oboro_installer import engine  # noqa: E402


def pretty_name():
    return "Checking that other systems are untouched"


def run():
    try:
        engine.finish()
    except Exception as exc:  # noqa: BLE001
        engine.abort()
        return ("A safety check failed", str(exc))
    return None
