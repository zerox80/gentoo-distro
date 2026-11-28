"""Calamares job: add the optional software picked in the disk wizard."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

from oboro_installer import engine  # noqa: E402


def pretty_name():
    return "Installing additional software"


def run():
    try:
        engine.install_extras()
    except Exception as exc:  # noqa: BLE001
        engine.abort()
        return ("The additional software could not be installed", str(exc))
    return None
