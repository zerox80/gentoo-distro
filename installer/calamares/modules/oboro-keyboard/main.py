"""Calamares job: make the chosen keyboard layout one the installed system accepts."""
import sys

sys.path.insert(0, "/usr/lib/oboro-installer")

from oboro_installer import engine, keymap  # noqa: E402


def pretty_name():
    return "Setting the keyboard layout"


def run():
    try:
        # Calamares' keyboard job has run by now. Its X11 keyboard file is
        # made readable for systemd-localed, which the login screen and the
        # desktop get their layout from, and its console keymap is corrected.
        keymap.fix_x11_keyboard(engine.TARGET)
        keymap.fix_console_keymap(engine.TARGET)
    except Exception as exc:  # noqa: BLE001
        engine.abort()
        return ("The keyboard layout could not be set", str(exc))
    return None
