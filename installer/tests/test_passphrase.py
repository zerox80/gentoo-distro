"""A password made for the disk: five words of a list, written with capitals,
hyphens and a digit, and their QR code."""
import io
import json
import math
import re
import sys
import types

import pytest

from oboro_installer import engine, helper, passphrase


def list_file(tmp_path, count=7776, numbered=False, extra=()):
    """A word list as the EFF's is laid out: ``count`` different words."""
    letters = "abcdefghijklmnopqrstuvwxyz"
    words = [letters[n // 676 % 26] + letters[n // 26 % 26] + letters[n % 26] + "word" for n in range(count)]
    lines = [f"{11111 + n}\t{word}" if numbered else word for n, word in enumerate(words)]
    path = tmp_path / "eff-long"
    path.write_text("\n".join([*lines, *extra]) + "\n")
    return path


@pytest.fixture
def words(tmp_path):
    return passphrase.read_list(list_file(tmp_path))


SHAPE = re.compile(r"[A-Z][a-z]+[0-9]?(-[A-Z][a-z]+[0-9]?){4}")


def parts(made):
    """The words of a password that was made, as the list has them, and the
    digit with the place of the word it follows."""
    pieces = made.split("-")
    marked = [n for n, piece in enumerate(pieces) if piece[-1].isdigit()]
    assert len(marked) == 1, made
    digit = pieces[marked[0]][-1]
    return [piece.rstrip("0123456789").lower() for piece in pieces], digit, marked[0]


def test_five_words_with_capitals_hyphens_and_one_digit(words):
    made = passphrase.generate(words)
    assert SHAPE.fullmatch(made), made
    found, digit, place = parts(made)
    assert len(found) == passphrase.WORDS == 5 and all(word in words for word in found)
    assert sum(c.isdigit() for c in made) == 1 and made.count("-") == 4
    assert sum(c.isupper() for c in made) == 5 and made.isascii() and " " not in made
    assert digit in "0123456789" and 0 <= place < 5
    # 7776 words, five of them: the 64 bits that are in the words. The digit
    # and the word it follows add five.
    assert math.isclose(passphrase.bits(words), 5 * math.log2(7776) + math.log2(10) + math.log2(5))
    assert 69 < passphrase.bits(words) < 71


def test_every_one_is_another(words):
    made = {passphrase.generate(words) for _ in range(400)}
    assert len(made) == 400
    taken = [parts(m) for m in made]
    # Each word is picked on its own: over many, every place sees many words.
    for place in range(passphrase.WORDS):
        assert len({found[place] for found, _, _ in taken}) > 300
    # Every digit comes up, and after every one of the five words.
    assert {digit for _, digit, _ in taken} == set("0123456789")
    assert {place for _, _, place in taken} == set(range(5))


def test_everything_is_picked_with_the_systems_random_numbers(words, monkeypatch):
    picked, below = [], []

    def choice(sequence):
        picked.append(len(sequence))
        return sequence[len(picked)]

    def randbelow(limit):
        below.append(limit)
        return limit - 2
    monkeypatch.setattr(passphrase.secrets, "choice", choice)
    monkeypatch.setattr(passphrase.secrets, "randbelow", randbelow)
    first = [word.capitalize() for word in words[1:6]]
    # The fourth word (5 - 2) is followed by the digit 8 (10 - 2).
    first[3] += "8"
    assert passphrase.generate(words) == "-".join(first)
    assert picked == [len(words)] * 5 and below == [5, 10]


def test_the_list_is_read_with_or_without_dice_numbers(tmp_path):
    plain = passphrase.read_list(list_file(tmp_path))
    numbered = passphrase.read_list(list_file(tmp_path, numbered=True))
    assert plain == numbered and len(plain) == 7776 and list(plain) == sorted(set(plain))


def test_only_plain_words_are_taken_and_each_once(tmp_path):
    path = list_file(tmp_path, extra=["drop-down", "t-shirt", "Capital", "naïve", "two words", "ab",
                                      "aaaword", "x" * 30, "", "66666\tzzzzlast"])
    words = passphrase.read_list(path)
    assert len(words) == 7777 and "zzzzlast" in words and words.count("aaaword") == 1
    for refused in ("drop-down", "t-shirt", "Capital", "naïve", "words", "ab", "x" * 30):
        assert refused not in words


def test_a_list_that_is_too_short_or_missing_is_no_list(tmp_path):
    with pytest.raises(passphrase.Unavailable, match="too few"):
        passphrase.read_list(list_file(tmp_path, count=2048))
    with pytest.raises(passphrase.Unavailable, match="cannot be read"):
        passphrase.read_list(tmp_path / "nothing-here")


@pytest.fixture
def no_packages(monkeypatch):
    """A system without the word list and without the QR code's package."""
    passphrase.word_list.cache_clear()
    monkeypatch.setitem(sys.modules, "xkcdpass", None)
    monkeypatch.setitem(sys.modules, "segno", None)
    yield
    passphrase.word_list.cache_clear()


def test_without_the_packages_nothing_is_offered_and_nothing_made(no_packages, tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "LOG_FILE", tmp_path / "install.log")
    monkeypatch.setattr(engine, "STATE_DIR", tmp_path)
    assert passphrase.available() is False
    with pytest.raises(passphrase.Unavailable):
        passphrase.generate()
    with pytest.raises(passphrase.Unavailable, match="segno"):
        passphrase.qr("Some-Words0")
    h = helper.Helper(io.StringIO())
    h.handle_line(json.dumps({"id": 1, "method": "hello"}))
    h.handle_line(json.dumps({"id": 2, "method": "generate-passphrase"}))
    hello, answer = [json.loads(line) for line in h.out.getvalue().splitlines()]
    assert hello["result"]["passphrase_generator"] is False
    assert answer["error"]["code"] == "no-passphrase-generator"


@pytest.fixture
def packages(tmp_path, monkeypatch):
    """Stand-ins for the two packages of the live system: xkcdpass with its
    list, and a segno that makes a square of the right kind."""
    passphrase.word_list.cache_clear()
    path = list_file(tmp_path)
    xkcd_password = types.SimpleNamespace(locate_wordfile=lambda name: {"eff-long": str(path)}[name])
    monkeypatch.setitem(sys.modules, "xkcdpass", types.SimpleNamespace(xkcd_password=xkcd_password))
    monkeypatch.setitem(sys.modules, "xkcdpass.xkcd_password", xkcd_password)
    asked = []

    def make(text, **options):
        asked.append((text, options))
        side = 29
        return types.SimpleNamespace(matrix=tuple(bytearray((x + y) % 2 for x in range(side)) for y in range(side)))
    monkeypatch.setitem(sys.modules, "segno", types.SimpleNamespace(make=make))
    yield asked
    passphrase.word_list.cache_clear()


def test_the_helper_answers_with_the_words_and_their_code(packages, tmp_path, monkeypatch):
    log = tmp_path / "install.log"
    monkeypatch.setattr(engine, "LOG_FILE", log)
    monkeypatch.setattr(engine, "STATE_DIR", tmp_path)
    h = helper.Helper(io.StringIO())
    h.handle_line(json.dumps({"id": 1, "method": "hello"}))
    h.handle_line(json.dumps({"id": 7, "method": "generate-passphrase"}))
    hello, answer = [json.loads(line) for line in h.out.getvalue().splitlines()]
    assert hello["result"]["passphrase_generator"] is True
    result = answer["result"]
    assert answer["id"] == 7 and result["words"] == 5 and SHAPE.fullmatch(result["passphrase"])
    # The code is of exactly these words, with room to mend a damaged one, and square.
    assert packages[-1] == (result["passphrase"], {"error": "m", "micro": False, "boost_error": False})
    assert len(result["qr"]) == 29 and all(len(row) == 29 and set(row) <= {"0", "1"} for row in result["qr"])
    # The log names the method and never what it answered.
    logged = log.read_text()
    assert "generate-passphrase" in logged
    assert result["passphrase"] not in logged
    assert not any(word in logged.lower() for word in parts(result["passphrase"])[0])


def test_the_words_pass_the_check_of_the_disks_password(words):
    from oboro_installer import system
    settings = types.SimpleNamespace(layout="ru", variant="")       # a layout that types no Latin letters
    for _ in range(20):
        assert system.check_passphrase(passphrase.generate(words), settings) == []


def test_with_the_real_packages_the_code_can_be_read_back():
    """Where segno and xkcdpass are installed (the live system; a developer's
    machine may have neither): the real list, and a code of the right size."""
    pytest.importorskip("segno")
    pytest.importorskip("xkcdpass")
    passphrase.word_list.cache_clear()
    words = passphrase.word_list()
    assert 7700 < len(words) <= 7776
    made = passphrase.generate()
    assert SHAPE.fullmatch(made)
    rows = passphrase.qr(made)
    assert len(rows) in (29, 33, 37) and all(len(row) == len(rows) for row in rows)
    # The three corner squares every reader looks for.
    assert rows[0][:7] == "1111111" and rows[0][-7:] == "1111111" and rows[-1][:7] == "1111111"
