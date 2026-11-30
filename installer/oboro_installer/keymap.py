"""Reading keyboard layouts the way the installed system does.

The text console's keymap is picked from systemd's kbd-model-map by layout
and variant first, the way systemd does it: by layout and keyboard model
alone a plain US layout would become "us-acentos", a keymap with dead keys.
system.py writes the files; this module reads them.
"""
from __future__ import annotations

import re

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
