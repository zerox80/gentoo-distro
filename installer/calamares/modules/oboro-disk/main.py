"""Calamares job: check the request, write-protect, partition, format, mount."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

import libcalamares  # noqa: E402
from oboro_installer import engine  # noqa: E402


def pretty_name():
    return "Preparing the disk"


def run():
    try:
        state = engine.prepare()
    except Exception as exc:  # noqa: BLE001 - every failure must unlock again
        engine.abort()
        return ("The disk could not be prepared", str(exc))
    # The modules that follow install into this directory.
    libcalamares.globalstorage.insert("rootMountPoint", state["target_root"])
    return None
