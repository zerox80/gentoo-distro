import stat

import pytest

from oboro_publish import config
from oboro_publish.config import ConfigError, Server


def test_a_missing_file_has_no_servers(tmp_path):
    assert config.load(tmp_path / "nothing.conf") == {}


def test_a_server_that_was_added_is_read_back(tmp_path):
    path = tmp_path / "deep" / "publish.conf"
    server = Server("main", "user@host.example:/srv/site/", "https://dl.example.org", "ssh -p 2222", 4000)
    config.add(path, server)
    assert config.load(path) == {"main": server}
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_servers_keep_the_order_of_the_file(tmp_path):
    path = tmp_path / "publish.conf"
    for name in ("b", "a", "c"):
        config.add(path, Server(name, f"/srv/{name}", "https://example.org"))
    assert list(config.load(path)) == ["b", "a", "c"]


def test_adding_and_forgetting_leave_the_rest_of_the_file_alone(tmp_path):
    path = tmp_path / "publish.conf"
    path.write_text("# mine\n[first]\n# the big one\ntarget = /srv/first\nurl = https://one.example\n")
    config.add(path, Server("second", "/srv/second", "https://two.example"))
    assert path.read_text().startswith("# mine\n[first]\n# the big one\ntarget = /srv/first\n")
    config.forget(path, "second")
    assert path.read_text().rstrip("\n") == "# mine\n[first]\n# the big one\ntarget = /srv/first\nurl = https://one.example"
    config.forget(path, "first")
    assert config.load(path) == {}
    assert path.read_text().startswith("# mine\n")


def test_the_same_name_cannot_be_added_twice(tmp_path):
    path = tmp_path / "publish.conf"
    config.add(path, Server("main", "/srv/a", "https://example.org"))
    with pytest.raises(ConfigError, match="already"):
        config.add(path, Server("main", "/srv/b", "https://example.org"))


def test_forgetting_a_server_that_is_not_there_is_an_error(tmp_path):
    with pytest.raises(ConfigError, match="no server"):
        config.forget(tmp_path / "publish.conf", "main")


@pytest.mark.parametrize("text, message", [
    ("[main]\nurl = https://example.org\n", "target is missing"),
    ("[main]\ntarget = /srv/a\n", "url is missing"),
    ("[main]\ntarget = /srv/a\nurl = https://example.org\ncolour = blue\n", "unknown setting 'colour'"),
    ("[main]\ntarget = /srv/a\nurl = https://example.org\nlimit = fast\n", "limit is not a number"),
    ("[main]\ntarget = /srv/a\nurl = ftp://example.org\n", "not a web address"),
    ("[main]\ntarget = /srv/a\nurl = https://example.org/?x=1\n", "plain address"),
    ("[main]\ntarget = rsync://host/module\nurl = https://example.org\n", "daemon"),
    ("[main]\ntarget = host::module\nurl = https://example.org\n", "daemon"),
    ("[main]\ntarget = host:\nurl = https://example.org\n", "no directory"),
    ("[main]\ntarget = /srv/with space\nurl = https://example.org\n", "not a place"),
    ("[main]\ntarget = -e sh\nurl = https://example.org\n", "not a place"),
    ("SITE_TARGET=host:/srv/a\n", "cannot be read"),
])
def test_what_cannot_be_used_is_refused_with_a_reason(tmp_path, text, message):
    path = tmp_path / "publish.conf"
    path.write_text(text)
    with pytest.raises(ConfigError, match=message):
        config.load(path)


@pytest.mark.parametrize("name", ["", "has space", "-dash", "a/b", "[x]"])
def test_names_that_would_break_the_file_are_refused(tmp_path, name):
    with pytest.raises(ConfigError):
        config.add(tmp_path / "publish.conf", Server(name, "/srv/a", "https://example.org"))


def test_where_a_server_keeps_its_files():
    server = Server("main", "user@host.example:/srv/site", "https://dl.example.org/oboro/")
    assert server.site_target == "user@host.example:/srv/site/"
    assert server.files_target == "user@host.example:/srv/site/files/"
    assert server.site_url == "https://dl.example.org/oboro/"
    assert server.files_url == "https://dl.example.org/oboro/files"
    assert server.host == "user@host.example"
    assert server.directory == "/srv/site"
    assert server.web_host == "dl.example.org"


def test_a_directory_on_this_machine_has_no_host():
    server = Server("here", "/srv/site/", "http://localhost:8080")
    assert server.host == ""
    assert server.directory == "/srv/site"
    # A colon after a slash belongs to the path, as rsync reads it.
    assert Server("odd", "/srv/a:b", "http://localhost").host == ""


def test_the_file_is_found_through_the_environment():
    assert config.default_path({"OBORO_PUBLISH_CONF": "/x/y.conf"}).as_posix() == "/x/y.conf"
    assert config.default_path({"XDG_CONFIG_HOME": "/cfg", "HOME": "/home/u"}).as_posix() == "/cfg/oboro/publish.conf"
    assert config.default_path({"HOME": "/home/u"}).as_posix() == "/home/u/.config/oboro/publish.conf"


def test_a_new_address_changes_only_that_line(tmp_path):
    path = tmp_path / "publish.conf"
    path.write_text("# mine\n[first]\ntarget = /srv/first\nurl = https://one.example\n\n"
                    "[second]\n# stays\nurl = https://two.example\ntarget = /srv/second\nlimit = 5\n")
    changed = config.set_url(path, "second", " https://new.example ")
    assert changed == Server("second", "/srv/second", "https://new.example", "", 5)
    assert path.read_text() == ("# mine\n[first]\ntarget = /srv/first\nurl = https://one.example\n\n"
                                "[second]\n# stays\nurl = https://new.example\ntarget = /srv/second\nlimit = 5\n")


def test_a_new_address_has_to_be_one(tmp_path):
    path = tmp_path / "publish.conf"
    config.add(path, Server("main", "/srv/a", "https://example.org"))
    with pytest.raises(ConfigError, match="not a web address"):
        config.set_url(path, "main", "example.org")
    with pytest.raises(ConfigError, match="no server"):
        config.set_url(path, "other", "https://example.org")
    assert config.load(path)["main"].url == "https://example.org"
