import re

import pytest

from conftest import REPO
from oboro_publish import page
from oboro_publish.page import PageError
from oboro_publish.release import Image

SUM = "9f" * 32
CURRENT = Image("oboro-0.5-amd64.iso", "0.5", 5_297_541_120, "2026-11-29")
OLD = Image("oboro-0.4-amd64.iso", "0.4", 5_297_426_432, "2026-11-20")
TEMPLATE = (REPO / "website" / "index.html").read_text()


def test_the_page_of_the_repository_is_filled_in_completely():
    text = page.render(TEMPLATE, CURRENT, SUM, [], "https://dl.example.org/files/")
    assert not re.search(r"@[A-Z_0-9]+@", text)
    assert "Version 0.5" in text
    assert "5.3 GB · built 2026-11-29" in text
    assert 'href="https://dl.example.org/files/oboro-0.5-amd64.iso"' in text
    assert 'href="https://dl.example.org/files/oboro-0.5-amd64.iso.sha256"' in text
    assert SUM in text
    assert "Older versions" not in text


def test_older_versions_get_links_of_their_own():
    text = page.render(TEMPLATE, CURRENT, SUM, [OLD], "https://dl.example.org/files")
    assert "Older versions" in text
    assert '<a href="https://dl.example.org/files/oboro-0.4-amd64.iso">oboro-0.4-amd64.iso</a>' in text
    assert '<a href="https://dl.example.org/files/oboro-0.4-amd64.iso.sha256">checksum</a>' in text
    assert "built 2026-11-20" in text


def test_what_goes_into_the_page_cannot_break_out_of_it():
    odd = Image('a"><script>.iso', "<b>", 1, "<i>")
    text = page.render("@VERSION@ @ISO@ @ISO_URL@ @DATE@", odd, SUM, [], 'https://x/"y')
    assert "<script>" not in text and "<b>" not in text and "<i>" not in text
    assert '"y' not in text


def test_a_checksum_that_is_none_is_refused():
    with pytest.raises(PageError, match="checksum"):
        page.render(TEMPLATE, CURRENT, "oboro-0.5-amd64.iso", [], "https://x")


def test_a_field_nothing_fills_in_is_an_error():
    with pytest.raises(PageError, match="@MIRRORS@"):
        page.render("@VERSION@ @MIRRORS@", CURRENT, SUM, [], "https://x")


def test_the_page_of_a_server_without_an_image():
    text = page.nothing("Test <OS>")
    assert "Nothing has been published yet." in text
    assert "Test &lt;OS&gt;" in text
