"""The servers to publish on.

They are not in the repository. They are in ~/.config/oboro/publish.conf, one
section for each server:

    [main]
    target = user@server:/srv/oboro-download/
    url = https://dl.example.org
    # Optional: the remote shell for rsync, and an upload limit in KiB per second.
    ssh = ssh -p 2222
    limit = 4000

`target` is where rsync puts the site: the page goes there and the images into
its directory "files". It is a directory on this machine or, with a host name
and a colon in front, on another one. `url` is the address that directory has
on the web.
"""

import configparser
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
_KEYS = ("target", "url", "ssh", "limit")


class ConfigError(Exception):
    """The servers file, or one server in it, cannot be used."""


@dataclass(frozen=True)
class Server:
    name: str
    target: str
    url: str
    ssh: str = ""
    limit: int = 0

    @property
    def site_target(self) -> str:
        return self.target.rstrip("/") + "/"

    @property
    def files_target(self) -> str:
        return self.site_target + "files/"

    @property
    def site_url(self) -> str:
        return self.url.rstrip("/") + "/"

    @property
    def files_url(self) -> str:
        return self.site_url + "files"

    @property
    def host(self) -> str:
        """The machine the target is on, "" for this one. As rsync reads it:
        a colon before the first slash separates the host from the path."""
        head, colon, _ = self.target.partition(":")
        return head if colon and "/" not in head else ""

    @property
    def directory(self) -> str:
        """The directory of the site on its machine."""
        path = self.target.partition(":")[2] if self.host else self.target
        return path.rstrip("/") or "/"

    @property
    def web_host(self) -> str:
        return urlsplit(self.url).hostname or ""


def check(server: Server) -> Server:
    """The server if it can be used; ConfigError says what is wrong with it."""
    def wrong(what):
        return ConfigError(f"server {server.name!r}: {what}")

    if not _NAME.match(server.name):
        raise ConfigError(f"not a name for a server: {server.name!r}")
    target = server.target
    if not target or target != target.strip() or any(c.isspace() for c in target):
        raise wrong(f"target is not a place rsync can write to: {target!r}")
    if target.startswith("rsync://") or "::" in target.split("/")[0]:
        raise wrong("an rsync daemon as target is not supported, only a directory or host:directory")
    if server.host.startswith("-") or target.startswith("-"):
        raise wrong(f"target is not a place rsync can write to: {target!r}")
    if server.host and not target.partition(":")[2]:
        raise wrong("target names a host but no directory on it")
    parts = urlsplit(server.url)
    if parts.scheme not in ("http", "https") or not parts.hostname or any(c.isspace() for c in server.url):
        raise wrong(f"url is not a web address: {server.url!r}")
    if parts.query or parts.fragment:
        raise wrong(f"url has to be the plain address of the directory: {server.url!r}")
    if "\n" in server.ssh:
        raise wrong("ssh has to be one line")
    if server.limit < 0:
        raise wrong("limit cannot be negative")
    return server


def default_path(environment=os.environ) -> Path:
    given = environment.get("OBORO_PUBLISH_CONF")
    if given:
        return Path(given)
    base = environment.get("XDG_CONFIG_HOME") or os.path.join(environment.get("HOME", "/"), ".config")
    return Path(base) / "oboro" / "publish.conf"


def load(path: Path) -> dict[str, Server]:
    """The servers in the file, in its order. A missing file has none."""
    parser = configparser.ConfigParser(interpolation=None, default_section="\0none")
    try:
        text = path.read_text()
    except FileNotFoundError:
        return {}
    try:
        parser.read_string(text, source=str(path))
    except configparser.Error as error:
        raise ConfigError(f"{path} cannot be read: {str(error).splitlines()[0]}") from error
    servers = {}
    for name in parser.sections():
        section = parser[name]
        unknown = sorted(set(section) - set(_KEYS))
        if unknown:
            raise ConfigError(f"server {name!r}: unknown setting {unknown[0]!r}")
        for key in ("target", "url"):
            if not section.get(key, "").strip():
                raise ConfigError(f"server {name!r}: {key} is missing")
        try:
            limit = int(section.get("limit", "0").strip() or "0")
        except ValueError:
            raise ConfigError(f"server {name!r}: limit is not a number") from None
        servers[name] = check(Server(name, section["target"].strip(), section["url"].strip(),
                                     section.get("ssh", "").strip(), limit))
    return servers


def _section(server: Server) -> str:
    lines = [f"[{server.name}]", f"target = {server.target}", f"url = {server.url}"]
    if server.ssh:
        lines.append(f"ssh = {server.ssh}")
    if server.limit:
        lines.append(f"limit = {server.limit}")
    return "\n".join(lines) + "\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".new")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as file:
        file.write(text)
    os.replace(temporary, path)


def add(path: Path, server: Server) -> None:
    """Appends the server to the file. What is in the file stays as it is."""
    check(server)
    if server.name in load(path):
        raise ConfigError(f"there is a server {server.name!r} already")
    try:
        text = path.read_text()
    except FileNotFoundError:
        text = "# The servers scripts/publish-iso.sh publishes on.\n"
    if text and not text.endswith("\n"):
        text += "\n"
    _write(path, text + "\n" + _section(server))


def forget(path: Path, name: str) -> None:
    """Takes the server's section out of the file, and nothing else."""
    if name not in load(path):
        raise ConfigError(f"there is no server {name!r}")
    kept, inside = [], False
    for line in path.read_text().splitlines(keepends=True):
        header = re.match(r"\s*\[(.*)\]\s*$", line)
        if header:
            inside = header.group(1) == name
        if not inside:
            kept.append(line)
    _write(path, "".join(kept))


def set_url(path: Path, name: str, url: str) -> Server:
    """Gives a server another address on the web. Only that line of the file changes."""
    known = load(path)
    if name not in known:
        raise ConfigError(f"there is no server {name!r}")
    old = known[name]
    changed = check(Server(old.name, old.target, url.strip(), old.ssh, old.limit))
    lines, inside, done = [], False, False
    for line in path.read_text().splitlines(keepends=True):
        header = re.match(r"\s*\[(.*)\]\s*$", line)
        if header:
            inside = header.group(1) == name
        if inside and not done and re.match(r"\s*url\s*[=:]", line, re.IGNORECASE):
            line = f"url = {changed.url}\n"
            done = True
        lines.append(line)
    _write(path, "".join(lines))
    return changed
