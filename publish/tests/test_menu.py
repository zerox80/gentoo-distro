"""The menu, driven by answers as a person would type them."""

import pytest

from conftest import make_image, needs_rsync
from oboro_publish import config
from oboro_publish.__main__ import Tool, run
from oboro_publish.config import Server

pytestmark = needs_rsync


@pytest.fixture
def menu(tool):
    """Starts the menu with the given answers and returns what was said."""
    def start(*answers):
        waiting = iter(answers)

        def ask(prompt):
            tool.lines.append(prompt)
            try:
                return next(waiting)
            except StopIteration:
                raise EOFError from None

        tool.ask = ask
        tool.terminal = True
        assert run([], tool) == 0
        return "\n".join(tool.lines)

    start.tool = tool
    return start


def held(tool):
    files = tool.site / "files"
    return sorted(path.name for path in files.iterdir()) if files.is_dir() else []


def test_the_menu_says_what_there_is_and_what_can_be_done(menu):
    make_image(menu.tool.root / "out", "1.2")
    text = menu("q")
    assert "Test OS 1.2: publishing" in text
    assert "Image    test-1.2-amd64.iso, " in text
    assert f"Servers  local        {menu.tool.url}" in text
    assert "1  Publish the image" in text and "q  Quit" in text


def test_an_image_that_is_not_built_is_said_and_cannot_be_published(menu):
    text = menu("1", "q")
    assert "test-1.2-amd64.iso is not built yet" in text
    assert "run build/build.sh first" in text
    assert held(menu.tool) == []


def test_publishing_from_the_menu(menu):
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "", "q")
    assert "Publish test-1.2-amd64.iso" in text and "on every server? [Y/n]" in text
    assert held(menu.tool) == ["test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]
    assert "Version 1.2" in (menu.tool.site / "index.html").read_text()


def test_publishing_can_be_called_off(menu):
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "n", "q")
    assert "nothing was done" in text
    assert held(menu.tool) == []


def test_removing_older_versions_has_to_be_agreed_to(menu):
    make_image(menu.tool.site / "files", "1.0")
    make_image(menu.tool.root / "out", "1.2")
    text = menu("2", "", "", "q")
    assert "cannot be brought back" in text and "nothing was done" in text
    assert held(menu.tool) == ["test-1.0-amd64.iso", "test-1.0-amd64.iso.sha256"]


def test_publishing_and_removing_older_versions(menu):
    make_image(menu.tool.site / "files", "1.0")
    make_image(menu.tool.site / "files", "1.1")
    make_image(menu.tool.root / "out", "1.2")
    menu("2", "2", "y", "q")
    assert held(menu.tool) == ["test-1.1-amd64.iso", "test-1.1-amd64.iso.sha256",
                               "test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]


def test_a_version_is_picked_from_what_the_server_holds_and_removed(menu):
    make_image(menu.tool.site / "files", "1.0")
    make_image(menu.tool.site / "files", "1.1")
    text = menu("5", "2", "j", "q")
    assert "  1  1.1" in text and "  2  1.0" in text
    assert held(menu.tool) == ["test-1.1-amd64.iso", "test-1.1-amd64.iso.sha256"]
    assert "Version 1.1" in (menu.tool.site / "index.html").read_text()


def test_removing_is_not_done_without_a_yes(menu):
    make_image(menu.tool.site / "files", "1.0")
    menu("5", "1", "", "q")
    assert held(menu.tool) == ["test-1.0-amd64.iso", "test-1.0-amd64.iso.sha256"]


def test_listing_and_checking_from_the_menu(menu):
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "", "3", "4", "y", "q")
    assert "(on the page)" in text
    assert "ok  the download has the checksum the server gives" in text


def test_with_several_servers_the_menu_asks_which(menu, tmp_path):
    config.add(menu.tool.conf, Server("broken", str(tmp_path / "no" / "such" / "place"), menu.tool.url))
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "1", "", "q")
    assert "Publish on which server?" in text and "  2  broken" in text
    assert "on local? [Y/n]" in text
    assert "FAILED" not in text
    assert "test-1.2-amd64.iso" in held(menu.tool)


def test_a_server_is_added_and_forgotten_from_the_menu(menu):
    text = menu("7", "second", "host.example:/srv/site/", "https://dl.example.org", "n",
                "9", "2", "y", "q")
    assert "second is in" in text
    assert "second is no longer in" in text
    assert list(config.load(menu.tool.conf)) == ["local"]


def test_setting_a_server_up_from_the_menu_runs_the_setup(menu, monkeypatch):
    calls = []
    monkeypatch.setattr(Tool, "setup", lambda self, names, rate, dry_run: calls.append((names, rate, dry_run)) or 0)
    menu("8", "20m", "8", "", "q")
    assert calls == [(["local"], "20m", False), (["local"], None, False)]


def test_the_domain_of_a_server_is_changed_from_the_menu(menu, monkeypatch):
    calls = []
    monkeypatch.setattr(Tool, "change_domain", lambda self, name, url, dry_run: calls.append((name, url, dry_run)) or 0)
    text = menu("d", "https://new.example.org", "y", "d", "https://other.example.org", "", "d", "", "q")
    assert calls == [("local", "https://new.example.org", False)]
    assert "The new name has to point at the server already." in text
    assert text.count("nothing was done") == 2


def test_the_first_start_leads_to_adding_a_server(repo, web, tmp_path):
    site, url = web
    lines = []
    answers = iter(["", str(site), url, "n", "q"])

    def ask(prompt):
        lines.append(prompt)
        return next(answers)

    first = Tool(root=repo, conf=tmp_path / "fresh.conf", say=lines.append, ask=ask, terminal=True)
    assert run([], first) == 0
    assert "No server is set up yet." in "\n".join(lines)
    assert config.load(tmp_path / "fresh.conf") == {"main": Server("main", str(site), url)}


def test_a_wrong_answer_and_the_end_of_input_do_no_harm(menu):
    text = menu("x", "5", "7")
    assert "there is no entry 'x'" in text
    assert "there is no image on every server" in text


def test_without_a_terminal_there_is_no_menu(tool):
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert "Quit" not in "\n".join(tool.lines)
    assert held(tool) == ["test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]


def test_the_legal_notice_is_typed_in_and_put_on_the_page(menu):
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "", "i", "Who runs this site", "How to reach them", "", "", "q")
    assert "The pages carry no legal notice yet." in text
    assert menu.tool.notice_file().read_text() == "Who runs this site\nHow to reach them\n"
    assert menu.tool.notice_file().stat().st_mode & 0o777 == 0o600
    assert '<p class="notice">Who runs this site\nHow to reach them</p>' in (menu.tool.site / "index.html").read_text()


def test_the_legal_notice_is_shown_and_can_be_taken_off(menu):
    menu.tool.notice_file().write_text("Who runs this site\n")
    make_image(menu.tool.root / "out", "1.2")
    text = menu("1", "", "i", "-", "y", "", "q")
    assert "    Who runs this site" in text
    assert not menu.tool.notice_file().exists()
    assert "Legal notice" not in (menu.tool.site / "index.html").read_text()


def test_an_empty_answer_leaves_the_legal_notice_as_it_is(menu):
    menu.tool.notice_file().write_text("Who runs this site\n")
    text = menu("i", "", "i", "-", "", "q")
    assert text.count("nothing was done") == 2
    assert menu.tool.notice_file().read_text() == "Who runs this site\n"
