"""A password for the disk, made here for whoever has none in mind: five words
picked at random from a list of 7776, written the way password managers write
such a password, and a QR code of it for a phone to read.

    Fanning-Reassign-Singular-Handed0-Headphone

Each word begins with a capital letter, a hyphen stands between them, and one
of them is followed by a digit: a password of words that also has what a
password is expected to have, capitals, a digit and a sign. Its strength is in
the words. Five of them are one of 7776^5 choices, 64 bits; the digit and the
word it follows add five more. Nobody tries that through against LUKS2's
Argon2id. The capitals are no secret and add nothing.

The list is the EFF's long word list (made for exactly this, without words
that are hard to spell or easy to mix up), as the package xkcdpass carries it;
the QR code is made by segno. Both are in the live system. Where one is
missing (a checkout on a developer's machine), nothing is made, and the window
does not offer it.

It is all ASCII, so every keyboard layout the installer offers can type it: a
layout without Latin letters gets a Latin one beside it for the prompt before
the system starts (system.check_passphrase). Where the hyphen and the digits
are differs from layout to layout; the prompt asks with the layout chosen
here, as it does for a password someone typed.

The words are picked with the kernel's random numbers (``secrets``). They go
to the window over the helper's own output and nowhere else: not into a file,
a log or a command line.
"""
from __future__ import annotations

import math
import re
import secrets
from functools import lru_cache
from pathlib import Path

WORDS = 5
SEPARATOR = "-"
DIGITS = "0123456789"
# The EFF's long list has 7776 words (five dice); four of them have a hyphen
# and are left out. A list much shorter than that is not the list.
MIN_LIST = 7000
# A line of the list: a word, alone or after the dice that give it.
_LINE = re.compile(r"(?:[0-9]+\s+)?([a-z]{3,10})")


class Unavailable(Exception):
    """No passphrase or QR code can be made on this system."""


def _list_file() -> Path:
    try:
        from xkcdpass import xkcd_password
    except ImportError as exc:
        raise Unavailable("the word list is not installed (xkcdpass)") from exc
    try:
        return Path(xkcd_password.locate_wordfile("eff-long"))
    except Exception as exc:  # noqa: BLE001 - whatever the package raises for a list it lacks
        raise Unavailable(f"the word list was not found: {exc}") from exc


def read_list(path: Path) -> tuple[str, ...]:
    """The words of a list file: one per line, alone or after its dice
    numbers. Only plain lower-case words are taken, each once."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise Unavailable(f"the word list cannot be read: {exc}") from exc
    words = {found.group(1) for line in lines if (found := _LINE.fullmatch(line.strip()))}
    if len(words) < MIN_LIST:
        raise Unavailable(f"the word list has {len(words)} words, too few to pick a password from")
    return tuple(sorted(words))


@lru_cache(maxsize=1)
def word_list() -> tuple[str, ...]:
    return read_list(_list_file())


def bits(words: tuple[str, ...], count: int = WORDS) -> float:
    """How many bits of choice a password of ``count`` words from the list
    is: the words, the digit, and which word the digit follows."""
    return count * math.log2(len(words)) + math.log2(len(DIGITS)) + math.log2(count)


def generate(words: tuple[str, ...] | None = None, count: int = WORDS) -> str:
    """``count`` words of the list, each picked independently and written
    with a capital first letter, hyphens between them, and one digit after
    one of them: ``Fanning-Reassign-Singular-Handed0-Headphone``."""
    words = word_list() if words is None else words
    picked = [secrets.choice(words).capitalize() for _ in range(count)]
    picked[secrets.randbelow(count)] += DIGITS[secrets.randbelow(len(DIGITS))]
    return SEPARATOR.join(picked)


def qr(text: str) -> list[str]:
    """The QR code of a text: one string of "1" (dark) and "0" per row, without
    the white border around it. Error correction M, as most codes on paper."""
    try:
        import segno
    except ImportError as exc:
        raise Unavailable("QR codes cannot be made here (segno is not installed)") from exc
    try:
        code = segno.make(text, error="m", micro=False, boost_error=False)
    except Exception as exc:  # noqa: BLE001 - a text too long for a code, say
        raise Unavailable(f"no QR code could be made: {exc}") from exc
    rows = ["".join("1" if cell else "0" for cell in row) for row in code.matrix]
    if not rows or any(len(row) != len(rows) for row in rows):
        raise Unavailable("the QR code did not come out square")
    return rows


def available() -> bool:
    """Whether this system can make a passphrase and its QR code."""
    try:
        word_list()
        qr("Abc-Def-Ghi-Jkl0-Mno")
    except Unavailable:
        return False
    return True
