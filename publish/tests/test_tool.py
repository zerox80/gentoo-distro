"""The command as a whole, with the real rsync: the "server" is a directory on
this machine that a web server in the test shows."""

import re
from pathlib import Path

import pytest

from conftest import make_image, needs_rsync
from oboro_publish import config
from oboro_publish.__main__ import Problem, Tool, run
from oboro_publish.config import Server
from oboro_publish.remote import Failed, Remote

pytestmark = needs_rsync


def held(tool):
    """The names in the server's directory of images."""
    files = tool.site / "files"
    return sorted(path.name for path in files.iterdir()) if files.is_dir() else []


def page(tool):
    return (tool.site / "index.html").read_text()


def said(tool):
    return "\n".join(tool.lines)


def test_publishing_puts_the_image_its_checksum_and_the_page_on_the_server(tool):
    image = make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert held(tool) == ["test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]
    assert (tool.site / "files" / image.name).read_bytes() == image.read_bytes()
    text = page(tool)
    assert "Version 1.2" in text
    assert f'href="{tool.url}/files/test-1.2-amd64.iso"' in text
    assert (tool.root / "out" / "test-1.2-amd64.iso.sha256").read_text().split()[0] in text
    assert not re.search(r"@[A-Z_0-9]+@", text)
    assert f"published: {tool.url}/files/test-1.2-amd64.iso" in said(tool)


def test_an_image_that_does_not_have_its_checksum_is_not_published(tool):
    image = make_image(tool.root / "out", "1.2")
    image.write_bytes(b"something else")
    with pytest.raises(Problem, match="does not have the checksum"):
        run([], tool)
    assert held(tool) == []


def test_a_missing_image_is_said_plainly(tool):
    with pytest.raises(Problem, match="not found"):
        run([], tool)


def test_another_image_can_be_named(tool, tmp_path):
    image = make_image(tmp_path / "elsewhere", "3.0")
    assert run(["publish", "--iso", str(image)], tool) == 0
    assert held(tool) == ["test-3.0-amd64.iso", "test-3.0-amd64.iso.sha256"]
    assert "Version 3.0" in page(tool)


def test_replace_takes_the_other_versions_away_and_nothing_else(tool):
    files = tool.site / "files"
    make_image(files, "1.0")
    make_image(files, "1.1")
    (files / "notes.txt").write_text("keep me")
    (files / "other-9.0-amd64.iso").write_text("not ours")
    (files / ".test-1.3-amd64.iso.Ab12Cd").write_text("an upload in progress")
    (files / "archive").mkdir()
    (files / "archive" / "test-0.1-amd64.iso").write_text("out of the way")
    make_image(tool.root / "out", "1.2")
    assert run(["--replace"], tool) == 0
    assert held(tool) == [".test-1.3-amd64.iso.Ab12Cd", "archive", "notes.txt", "other-9.0-amd64.iso",
                          "test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]
    assert (files / "archive" / "test-0.1-amd64.iso").exists()
    assert "Older versions" not in page(tool)
    assert "removed 1.1" in said(tool) and "removed 1.0" in said(tool)


def test_keep_leaves_the_newest_versions_and_the_page_links_to_them(tool):
    files = tool.site / "files"
    make_image(files, "1.0")
    make_image(files, "1.1")
    make_image(tool.root / "out", "1.2")
    assert run(["publish", "--keep", "2"], tool) == 0
    assert held(tool) == ["test-1.1-amd64.iso", "test-1.1-amd64.iso.sha256",
                          "test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]
    text = page(tool)
    assert "Version 1.2" in text and "Older versions" in text
    assert f'href="{tool.url}/files/test-1.1-amd64.iso"' in text
    assert "test-1.0" not in text


def test_without_keep_every_version_stays(tool):
    make_image(tool.site / "files", "1.0")
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert "test-1.0-amd64.iso" in held(tool)
    assert "test-1.0-amd64.iso" in page(tool)


def test_a_dry_run_changes_nothing_on_the_server(tool):
    make_image(tool.site / "files", "1.0")
    make_image(tool.root / "out", "1.2")
    before = held(tool)
    assert run(["--replace", "--dry-run"], tool) == 0
    assert held(tool) == before
    assert not (tool.site / "index.html").exists()
    assert "would run: rsync" in said(tool)
    assert "would have removed 1.0" in said(tool)
    assert "would have published" in said(tool)


def test_a_dry_run_of_remove_changes_nothing(tool):
    make_image(tool.site / "files", "1.1")
    before = held(tool)
    assert run(["remove", "1.1", "--dry-run"], tool) == 0
    assert held(tool) == before
    assert "would have removed 1.1" in said(tool)


def test_an_old_image_without_a_checksum_file_can_still_go(tool):
    make_image(tool.site / "files", "1.0")
    (tool.site / "files" / "test-1.0-amd64.iso.sha256").unlink()
    make_image(tool.root / "out", "1.2")
    assert run(["--replace"], tool) == 0
    assert held(tool) == ["test-1.2-amd64.iso", "test-1.2-amd64.iso.sha256"]


def test_keep_and_replace_contradict_each_other(tool):
    make_image(tool.root / "out", "1.2")
    with pytest.raises(Problem):
        run(["publish", "--replace", "--keep", "3"], tool)
    with pytest.raises(Problem, match="at least 1"):
        run(["publish", "--keep", "0"], tool)


def test_the_page_can_be_written_again_from_what_the_server_holds(tool):
    make_image(tool.site / "files", "1.1")
    make_image(tool.site / "files", "1.2")
    assert run(["page"], tool) == 0
    text = page(tool)
    assert "Version 1.2" in text
    assert (tool.site / "files" / "test-1.2-amd64.iso.sha256").read_text().split()[0] in text
    assert f'href="{tool.url}/files/test-1.1-amd64.iso"' in text


def test_the_page_of_an_empty_server_says_so(tool):
    assert run(["page"], tool) == 0
    assert "Nothing has been published yet." in page(tool)


def test_removing_a_version_writes_the_page_for_what_is_left(tool):
    make_image(tool.site / "files", "1.1")
    make_image(tool.site / "files", "1.2")
    assert run(["remove", "1.2", "7.7"], tool) == 0
    assert held(tool) == ["test-1.1-amd64.iso", "test-1.1-amd64.iso.sha256"]
    assert "Version 1.1" in page(tool)
    assert "has no version 7.7" in said(tool)
    assert run(["remove", "1.1"], tool) == 0
    assert held(tool) == []
    assert "Nothing has been published yet." in page(tool)


def test_the_list_says_what_a_server_holds(tool):
    make_image(tool.site / "files", "1.1")
    make_image(tool.site / "files", "1.2")
    (tool.site / "files" / "test-1.1-amd64.iso.sha256").unlink()
    assert run(["list"], tool) == 0
    text = said(tool)
    assert "1.2" in text and "(on the page)" in text
    assert "(no checksum file)" in text
    assert "room: " in text and "free" in text


def test_check_agrees_with_a_server_that_was_published_on(tool):
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert run(["check", "--full"], tool) == 0
    assert "ok  the download has the checksum the server gives" in said(tool)


def test_a_long_download_says_how_far_it_is(tool):
    report = tool.progress(1000)
    for done in (50, 100, 150, 420, 999, 1000):
        report(done)
    assert tool.lines == ["    10 %", "    40 %", "    90 %"]


def test_check_notices_a_page_that_offers_something_else(tool):
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    make_image(tool.site / "files", "1.3")
    assert run(["check"], tool) == 1
    assert "does not offer test-1.3-amd64.iso" in said(tool)


def test_check_notices_a_download_that_is_not_the_image(tool, monkeypatch):
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    monkeypatch.setattr("oboro_publish.tool.web_sha256", lambda url, progress: "0" * 64)
    assert run(["check", "--full"], tool) == 1
    assert "has the checksum " + "0" * 64 in said(tool)


def test_a_web_address_that_does_not_show_the_directory_is_noticed(tool, tmp_path):
    conf = tmp_path / "other.conf"
    config.add(conf, Server("local", str(tool.site), tool.url + "/somewhere-else"))
    wrong = Tool(root=tool.root, conf=conf, say=tool.lines.append, terminal=False)
    make_image(tool.root / "out", "1.2")
    assert run([], wrong) == 1
    assert "answers with 404" in said(tool)
    # The page was not written: it would have given a link that does not work.
    assert not (tool.site / "index.html").exists()


def test_a_server_that_fails_does_not_keep_the_others_from_being_served(tool, tmp_path):
    config.add(tool.conf, Server("broken", str(tmp_path / "no" / "such" / "place"), tool.url))
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 1
    assert "test-1.2-amd64.iso" in held(tool)
    assert "failed on: broken" in said(tool)


def test_only_the_named_server_is_served(tool, tmp_path):
    config.add(tool.conf, Server("broken", str(tmp_path / "no" / "such" / "place"), tool.url))
    make_image(tool.root / "out", "1.2")
    assert run(["publish", "--server", "local"], tool) == 0
    with pytest.raises(Problem, match="no server 'nowhere'"):
        run(["publish", "--server", "nowhere"], tool)


def test_an_image_the_server_has_no_room_for_is_not_sent(tool, monkeypatch):
    monkeypatch.setattr(Remote, "free", lambda self: 1000)
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 1
    assert "not enough room" in said(tool)
    assert held(tool) == []


def test_the_first_run_asks_for_a_server(repo, web, tmp_path):
    site, url = web
    answers = iter([str(site), url])
    lines = []
    first = Tool(root=repo, conf=tmp_path / "fresh.conf", say=lines.append,
                 ask=lambda prompt: next(answers), terminal=True)
    make_image(repo / "out", "1.2")
    assert run(["publish"], first) == 0
    assert config.load(tmp_path / "fresh.conf") == {"main": Server("main", str(site), url)}
    assert (site / "files" / "test-1.2-amd64.iso").exists()


def test_without_a_terminal_a_missing_server_is_an_error(repo, tmp_path):
    lonely = Tool(root=repo, conf=tmp_path / "fresh.conf", say=lambda line: None, terminal=False)
    make_image(repo / "out", "1.2")
    with pytest.raises(Problem, match="add one with"):
        run([], lonely)


def test_servers_are_added_shown_and_forgotten(tool):
    assert run(["add", "second", "--target", "user@host.example:/srv/site/", "--url", "https://dl.example.org",
                "--limit", "4000"], tool) == 0
    assert run(["servers"], tool) == 0
    assert "user@host.example:/srv/site/" in said(tool) and "4000 KiB/s" in said(tool)
    assert run(["forget", "second"], tool) == 0
    assert list(config.load(tool.conf)) == ["local"]


def test_setup_says_what_it_would_run_on_the_server():
    lines = []
    remote = Remote(Server("main", "user@host.example:/srv/my-site", "https://dl.example.org"),
                    dry_run=True, say=lines.append)
    remote.setup(Path("website"), "20m", terminal=True)
    text = "\n".join(lines)
    assert "user@host.example:oboro-download-setup/" in text
    assert "ssh -t user@host.example" in text
    assert "sudo sh oboro-download-setup/setup-server.sh --host dl.example.org --dir /srv/my-site --rate 20m" in text
    assert "--no-tls" not in text and "--rename" not in text


def test_setup_leaves_the_speed_alone_unless_one_is_given():
    remote = Remote(Server("main", "host.example:/srv/site", "https://dl.example.org"), dry_run=True)
    assert remote.setup_command() == "sudo sh oboro-download-setup/setup-server.sh --host dl.example.org --dir /srv/site"
    assert remote.setup_command(rename=True).endswith("--dir /srv/site --rename")


def test_root_sets_a_server_up_without_sudo():
    remote = Remote(Server("main", "root@host.example:/srv/site", "https://dl.example.org"), dry_run=True)
    assert remote.setup_command("8m") == ("sh oboro-download-setup/setup-server.sh --host dl.example.org "
                                          "--dir /srv/site --rate 8m --owner root")


def test_setup_of_a_site_without_https_asks_for_no_certificate():
    lines = []
    remote = Remote(Server("lan", "host:/srv/site", "http://files.lan", "ssh -p 2222"), dry_run=True, say=lines.append)
    remote.setup(Path("website"), "0", terminal=False)
    text = "\n".join(lines)
    assert "--no-tls" in text
    assert "ssh -p 2222 host" in text and "-e 'ssh -p 2222'" in text


def test_setup_refuses_a_speed_nginx_would_not_understand():
    remote = Remote(Server("main", "host:/srv/site", "https://dl.example.org"), dry_run=True, say=lambda line: None)
    with pytest.raises(Failed, match="not a speed"):
        remote.setup(Path("website"), "fast; rm -rf /", terminal=False)


def test_only_plain_file_names_are_removed():
    remote = Remote(Server("main", "/srv/site", "https://dl.example.org"), dry_run=True, say=lambda line: None)
    for name in ("*", "a/b", "../x", "[ab]", ".hidden", ""):
        with pytest.raises(Failed, match="not a file name"):
            remote.delete([name])


def test_the_legal_notice_next_to_the_servers_file_goes_on_the_page(tool):
    tool.notice_file().write_text("Who runs this site\nHow to reach them\n")
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert '<p class="notice">Who runs this site\nHow to reach them</p>' in page(tool)


def test_writing_the_page_again_takes_a_changed_notice_up(tool):
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert "Legal notice" not in page(tool)
    tool.notice_file().write_text("Now there is one\n")
    assert run(["page"], tool) == 0
    assert "Now there is one" in page(tool)
    tool.notice_file().unlink()
    assert run(["page"], tool) == 0
    assert "Legal notice" not in page(tool)


def test_a_server_can_have_a_notice_of_its_own_or_none(tool):
    tool.notice_file().write_text("For every server\n")
    tool.notice_file("local").write_text("For this server alone\n")
    make_image(tool.root / "out", "1.2")
    assert run([], tool) == 0
    assert "For this server alone" in page(tool) and "For every server" not in page(tool)
    tool.notice_file("local").write_text("")
    assert run(["page"], tool) == 0
    assert "Legal notice" not in page(tool)


def test_the_page_of_an_empty_server_carries_the_notice(tool):
    tool.notice_file().write_text("Who runs this site\n")
    assert run(["page"], tool) == 0
    assert "Nothing has been published yet." in page(tool) and "Who runs this site" in page(tool)


def test_a_file_that_is_no_notice_is_refused(tool):
    tool.notice_file().write_text("x" * 5000)
    make_image(tool.root / "out", "1.2")
    with pytest.raises(Problem, match="too long"):
        tool.notice("local")


def test_the_notice_command_says_what_the_pages_carry(tool):
    assert run(["notice"], tool) == 0
    assert "carry no legal notice" in said(tool) and str(tool.notice_file()) in said(tool)
    tool.notice_file().write_text("Who runs this site\n")
    assert run(["notice"], tool) == 0
    assert "    Who runs this site" in said(tool)


@pytest.fixture
def away(tool, monkeypatch):
    """The tool with a server on another machine, and a record of what the
    setup there was asked to do instead of the setup itself."""
    config.add(tool.conf, Server("far", "host.example:/srv/site/", "https://old.example.org"))
    asked = []

    def setup(self, website, rate, terminal, rename=False):
        asked.append((self.server.url, rate, rename))

    monkeypatch.setattr(Remote, "setup", setup)
    monkeypatch.setattr(Tool, "images", lambda self, remote: [])
    monkeypatch.setattr(Remote, "send_page", lambda self, text: asked.append(("page", self.server.url)))
    tool.asked = asked
    return tool


def test_a_new_domain_changes_the_server_then_the_configuration_then_the_page(away):
    assert run(["domain", "far", "https://new.example.org"], away) == 0
    assert away.asked == [("https://new.example.org", None, True), ("page", "https://new.example.org")]
    assert config.load(away.conf)["far"].url == "https://new.example.org"
    assert config.load(away.conf)["far"].target == "host.example:/srv/site/"
    assert "https://old.example.org/ becomes https://new.example.org/" in said(away)


def test_a_domain_that_cannot_be_set_up_leaves_the_configuration_alone(away, monkeypatch):
    def refuse(self, website, rate, terminal, rename=False):
        raise Failed("the setup on host.example ended with code 1")

    monkeypatch.setattr(Remote, "setup", refuse)
    assert run(["domain", "far", "https://new.example.org"], away) == 1
    assert config.load(away.conf)["far"].url == "https://old.example.org"
    assert "FAILED: the setup on host.example ended with code 1" in said(away)


def test_a_dry_run_of_a_new_domain_changes_nothing(away):
    assert run(["domain", "far", "https://new.example.org", "--dry-run"], away) == 0
    assert config.load(away.conf)["far"].url == "https://old.example.org"
    assert "would have changed the address" in said(away)
    assert ("page", "https://new.example.org") not in away.asked


def test_a_path_under_the_same_name_needs_nothing_from_the_web_server(away):
    assert run(["domain", "far", "https://old.example.org/iso"], away) == 0
    assert away.asked == [("page", "https://old.example.org/iso")]
    assert config.load(away.conf)["far"].url == "https://old.example.org/iso"


def test_what_is_no_new_domain_is_refused(away):
    with pytest.raises(Problem, match="that address already"):
        run(["domain", "far", "https://old.example.org"], away)
    with pytest.raises(Problem, match="no server 'nowhere'"):
        run(["domain", "nowhere", "https://new.example.org"], away)
    with pytest.raises(config.ConfigError, match="not a web address"):
        run(["domain", "far", "new.example.org"], away)
    assert config.load(away.conf)["far"].url == "https://old.example.org"
