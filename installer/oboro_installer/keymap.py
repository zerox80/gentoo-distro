"""The keyboard layout picked in the installer, as the installed system reads it.

Two corrections to what Calamares' keyboard job leaves behind. Its X11
keyboard file carries an option that systemd-localed rejects, which loses the
layout for the login screen and the desktop. And it picks the text console's keymap from systemd's kbd-model-map by
layout and keyboard model alone, which turns a plain US layout into
"us-acentos", a keymap with dead keys. The row is chosen here by layout and
variant first, the way systemd does it.
"""
from __future__ import annotations

import re
from pathlib import Path

KBD_MODEL_MAP = Path("/usr/share/systemd/kbd-model-map")


def console_keymap(table: str, layout: str, variant: str = "", model: str = "") -> str | None:
    """Best row of kbd-model-map for an X11 layout, or None if none matches.

    Only a row for the variant asked for is taken. A variant that has no row
    of its own (Colemak, "alt. intl." on a US keyboard) gets the row of the
    plain layout, never that of some other variant: the model alone would
    pick "us-acentos" for it, whose quote and tilde keys are dead keys."""
    layout = layout.split(",")[0].strip()
    variant = variant.split(",")[0].strip()
    rows = []
    for line in table.splitlines():
        fields = line.split()
        if len(fields) < 4 or fields[0].startswith("#"):
            continue
        keymap, row_layout, row_model, row_variant = fields[:4]
        if row_layout.split(",")[0] != layout:
            continue
        rows.append((keymap, row_model, "" if row_variant == "-" else row_variant.split(",")[0]))

    def best(variant_wanted: str) -> str | None:
        found, found_score = None, -1
        for keymap, row_model, row_variant in rows:
            if row_variant != variant_wanted:
                continue
            score = 0
            if model and row_model == model:
                score = 2
            elif model and row_model.startswith(model):
                score = 1
            if score > found_score:
                found, found_score = keymap, score
        return found

    return best(variant) or best("")


def x11_keyboard(xorg_conf: str) -> dict[str, str]:
    """Layout, variant and model from an xorg.conf.d keyboard file."""
    found = {}
    for key in ("XkbLayout", "XkbVariant", "XkbModel"):
        match = re.search(rf'Option\s+"{key}"\s+"([^"]*)"', xorg_conf)
        if match:
            found[key] = match.group(1)
    return found


XORG_KEYBOARD = "etc/X11/xorg.conf.d/00-keyboard.conf"
_EMPTY_OPTION = re.compile(r'\s*Option\s+"Xkb\w+"\s+""\s*')


def fix_x11_keyboard(root: Path) -> bool:
    """Drop the options without a value from the installed system's
    xorg.conf.d keyboard file. Returns whether the file was changed.

    Calamares writes `Option "XkbVariant" ""` for a layout without a variant.
    systemd-localed discards the whole file over that line and reports no X11
    layout at all. GNOME takes the login screen's layout from localed and
    copies it into a user's settings at the first login, so both came up on a
    US layout whatever was picked in the installer."""
    xorg = root / XORG_KEYBOARD
    if not xorg.exists():
        return False
    text = xorg.read_text()
    fixed = "".join(line for line in text.splitlines(keepends=True)
                    if not _EMPTY_OPTION.fullmatch(line.rstrip("\n")))
    if fixed == text:
        return False
    xorg.write_text(fixed)
    return True


def fix_console_keymap(root: Path) -> str | None:
    """Rewrite KEYMAP in the installed system's vconsole.conf. Returns the
    keymap written, or None if there was nothing to decide."""
    xorg = root / XORG_KEYBOARD
    vconsole = root / "etc/vconsole.conf"
    if not xorg.exists() or not KBD_MODEL_MAP.exists():
        return None
    keyboard = x11_keyboard(xorg.read_text())
    if "XkbLayout" not in keyboard:
        return None
    keymap = console_keymap(KBD_MODEL_MAP.read_text(), keyboard["XkbLayout"],
                            keyboard.get("XkbVariant", ""), keyboard.get("XkbModel", ""))
    if keymap is None:
        return None
    lines = vconsole.read_text().splitlines() if vconsole.exists() else []
    lines = [l for l in lines if not l.startswith("KEYMAP=")] + [f"KEYMAP={keymap}"]
    vconsole.write_text("\n".join(lines) + "\n")
    return keymap
