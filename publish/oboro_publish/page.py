"""The download page: website/index.html with its fields filled in."""

import re
from html import escape

from .release import Image, human_size

_FIELD = re.compile(r"@[A-Z_0-9]+@")

_OLDER = """    <section class="card" aria-label="Older versions">
        <h2>Older versions</h2>
        <ul>
{items}
        </ul>
    </section>
"""

_ITEM = ('            <li><a href="{url}">{name}</a> · {size} · built {date}'
         ' · <a href="{url}.sha256">checksum</a></li>')

# In the footer, closed: the page shows a small link, and the text opens under
# it when the link is used. It works without scripts and without the style sheet.
_NOTICE = """        <details>
            <summary>Legal notice (Impressum)</summary>
            <p class="notice">{text}</p>
        </details>"""

_NOTHING = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} – Download</title>
</head>
<body>
<p>Nothing has been published yet.</p>
{notice}</body>
</html>
"""


class PageError(Exception):
    """The template cannot be filled in."""


def render(template: str, current: Image, checksum: str, older: list[Image], files_url: str,
           notice: str = "") -> str:
    """The page for `current`, with links to the older versions the server
    keeps and, if there is one, the legal notice of whoever runs the site as a
    link in the footer."""
    base = files_url.rstrip("/")
    if not re.fullmatch(r"[0-9a-f]{64}", checksum):
        raise PageError(f"not a SHA-256 checksum: {checksum!r}")
    items = "\n".join(
        _ITEM.format(url=escape(f"{base}/{image.name}", quote=True), name=escape(image.name),
                     size=escape(human_size(image.size)), date=escape(image.date))
        for image in older)
    fields = {
        "@VERSION@": escape(current.version),
        "@DATE@": escape(current.date),
        "@SIZE@": escape(human_size(current.size)),
        "@ISO_URL@": escape(f"{base}/{current.name}", quote=True),
        "@SHA_URL@": escape(f"{base}/{current.checksum_name}", quote=True),
        "@ISO@": escape(current.name),
        "@SHA256@": checksum,
        "@OLDER@": _OLDER.format(items=items) if older else "",
        "@NOTICE@": _NOTICE.format(text=escape(notice.strip())) if notice.strip() else "",
    }
    unknown = sorted(set(_FIELD.findall(template)) - set(fields))
    if unknown:
        raise PageError(f"the page has a field nothing fills in: {unknown[0]}")
    return _FIELD.sub(lambda match: fields[match.group(0)], template)


def nothing(name: str, notice: str = "") -> str:
    """The page of a server that holds no image."""
    shown = ""
    if notice.strip():
        shown = ('<details>\n<summary>Legal notice (Impressum)</summary>\n'
                 f'<p style="white-space: pre-line">{escape(notice.strip())}</p>\n</details>\n')
    return _NOTHING.format(name=escape(name), notice=shown)
