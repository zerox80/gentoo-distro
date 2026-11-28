"""Calamares job: write fstab and install GRUB under the diskguard rules."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

import libcalamares  # noqa: E402
from oboro_installer import engine, keymap  # noqa: E402


def pretty_name():
    return "Installing the boot loader"


def run():
    name = libcalamares.job.configuration.get("distributor", "Oboro OS")
    try:
        # Calamares' keyboard job has run by now; correct its console keymap.
        keymap.fix_console_keymap(engine.TARGET)
        engine.bootloader(distributor=name)
    except Exception as exc:  # noqa: BLE001
        engine.abort()
        return ("The boot loader could not be installed", str(exc))
    return None
