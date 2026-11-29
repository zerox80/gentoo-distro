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


def test_a_legal_notice_stands_on_the_page_as_it_was_written():
    notice = "Who runs this site\nSecond line <b> & more\n"
    text = page.render(TEMPLATE, CURRENT, SUM, [], "https://dl.example.org/files", notice)
    assert "Legal notice (Impressum)" in text
    assert '<p class="notice">Who runs this site\nSecond line &lt;b&gt; &amp; more</p>' in text
    assert ".notice { white-space: pre-line;" in text
    assert not re.search(r"@[A-Z_0-9]+@", text)


def test_the_legal_notice_is_a_closed_link_in_the_footer_and_not_a_card_of_its_own():
    text = page.render(TEMPLATE, CURRENT, SUM, [OLD], "https://dl.example.org/files", "Who runs this site\n")
    footer = text[text.index("<footer>"):text.index("</footer>")]
    assert "<details>" in footer and "<details open" not in text
    assert "<summary>Legal notice (Impressum)</summary>" in footer
    assert '<p class="notice">Who runs this site</p>' in footer
    assert text.count("Who runs this site") == 1
    assert 'aria-label="Legal notice"' not in text
    # The older versions stay above the footer.
    assert text.index("Older versions") < text.index("<footer>")


def test_without_a_legal_notice_the_page_has_no_place_for_one():
    text = page.render(TEMPLATE, CURRENT, SUM, [], "https://dl.example.org/files", "  \n")
    assert "Legal notice" not in text


def test_an_empty_server_shows_the_legal_notice_too():
    text = page.nothing("Test OS", "Who runs this site\n<second>")
    assert "<summary>Legal notice (Impressum)</summary>" in text and "<details open" not in text
    assert "Who runs this site\n&lt;second&gt;" in text
    assert "Legal notice" not in page.nothing("Test OS")
