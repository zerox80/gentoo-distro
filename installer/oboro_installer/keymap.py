"""Console keymap for a desktop keyboard layout.

Calamares picks the text console's keymap from systemd's kbd-model-map by
layout and keyboard model alone, which turns a plain US layout into
"us-acentos", a keymap with dead keys. The row is chosen here by layout and
variant first, the way systemd does it.
"""
from __future__ import annotations

import re
from pathlib import Path

KBD_MODEL_MAP = Path("/usr/share/systemd/kbd-model-map")


def console_keymap(table: str, layout: str, variant: str = "", model: str = "") -> str | None:
    """Best row of kbd-model-map for an X11 layout, or None if none matches."""
    layout = layout.split(",")[0].strip()
    variant = variant.split(",")[0].strip()
    best, best_score = None, -1
    for line in table.splitlines():
        fields = line.split()
        if len(fields) < 4 or fields[0].startswith("#"):
            continue
        keymap, row_layout, row_model, row_variant = fields[:4]
        if row_layout.split(",")[0] != layout:
            continue
        row_variant = "" if row_variant == "-" else row_variant.split(",")[0]
        score = 4 if row_variant == variant else 0
        if model and row_model == model:
            score += 2
        elif model and row_model.startswith(model):
            score += 1
        if score > best_score:
            best, best_score = keymap, score
    return best


def x11_keyboard(xorg_conf: str) -> dict[str, str]:
    """Layout, variant and model from an xorg.conf.d keyboard file."""
    found = {}
    for key in ("XkbLayout", "XkbVariant", "XkbModel"):
        match = re.search(rf'Option\s+"{key}"\s+"([^"]*)"', xorg_conf)
        if match:
            found[key] = match.group(1)
    return found


def fix_console_keymap(root: Path) -> str | None:
    """Rewrite KEYMAP in the installed system's vconsole.conf. Returns the
    keymap written, or None if there was nothing to decide."""
    xorg = root / "etc/X11/xorg.conf.d/00-keyboard.conf"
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
