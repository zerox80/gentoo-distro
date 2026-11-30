#!/usr/bin/env python3
"""Sheets for native speakers to read the installer's translations.

    scripts/l10n-review.py [out directory, default out/l10n-review]

Writes one HTML page per language: every message of the window in English
beside its translation, with the description the English file gives for it
and its placeholders, and a column for the reviewer's remarks. The pages work
offline and can be printed. Messages that read exactly like the English one
are marked, since they are the likeliest to have been missed.

The translations other than English and German have not been read by native
speakers yet (README); this is what to hand them.
"""
import html
import json
import sys
from pathlib import Path

ARB = Path(__file__).resolve().parent.parent / "installer/app/lib/l10n"
NAMES = {
    "de": "Deutsch", "fr": "Français", "es": "Español", "it": "Italiano", "pt": "Português (Portugal)",
    "pt_BR": "Português (Brasil)", "nl": "Nederlands", "pl": "Polski", "tr": "Türkçe", "ru": "Русский",
    "uk": "Українська", "ja": "日本語", "zh": "简体中文", "zh_TW": "繁體中文", "ko": "한국어", "ar": "العربية",
}
RTL = {"ar"}

STYLE = """
body { font: 15px/1.45 system-ui, sans-serif; margin: 24px; color: #1d1b26; }
h1 { font-size: 22px; } p.note { color: #555; max-width: 70ch; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ccc; padding: 6px 8px; vertical-align: top; text-align: start; }
th { background: #eeecf6; position: sticky; top: 0; }
td.key { font: 12px monospace; color: #555; width: 14%; }
td.same { background: #fff4d6; }
td.remark { width: 18%; }
.ph { font: 12px monospace; color: #7a3e9d; }
@media print { th { position: static; } }
"""


def load(name: str) -> dict:
    return json.loads((ARB / f"app_{name}.arb").read_text())


def page(lang: str, english: dict, translated: dict) -> str:
    rows = []
    for key, source in english.items():
        if key.startswith("@"):
            continue
        meta = english.get(f"@{key}", {})
        placeholders = ", ".join("{" + p + "}" for p in meta.get("placeholders", {}))
        target = translated.get(key, "")
        same = target == source and any(c.isalpha() for c in source)
        rows.append(
            "<tr>"
            f"<td class=key>{html.escape(key)}"
            + (f"<br><span class=ph>{html.escape(placeholders)}</span>" if placeholders else "")
            + "</td>"
            f"<td dir=ltr>{html.escape(source)}</td>"
            f"<td{' class=same' if same else ''} dir={'rtl' if lang in RTL else 'ltr'} lang={lang.replace('_', '-')}>"
            f"{html.escape(target) if target else '<em>missing</em>'}</td>"
            "<td class=remark></td></tr>")
    return (
        f"<!doctype html><meta charset=utf-8><title>Oboro OS installer: {NAMES.get(lang, lang)}</title>"
        f"<style>{STYLE}</style>"
        f"<h1>Oboro OS installer: {html.escape(NAMES.get(lang, lang))}</h1>"
        "<p class=note>Every message of the installer's window, English beside the translation. "
        "Please read the translation as it would appear on the screen: is it correct, natural and "
        "consistent with the other messages? Write remarks in the last column. Words in {braces} "
        "are filled in by the installer (a disk's name, a size) and must stay as they are. "
        "Rows in yellow read exactly like the English message.</p>"
        "<table><tr><th>Message</th><th>English</th><th>Translation</th><th>Remarks</th></tr>"
        + "".join(rows) + "</table>")


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("out/l10n-review")
    out.mkdir(parents=True, exist_ok=True)
    english = load("en")
    for lang in NAMES:
        (out / f"{lang}.html").write_text(page(lang, english, load(lang)))
    print(f"{len(NAMES)} sheets in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
