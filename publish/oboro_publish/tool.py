"""What scripts/publish-iso.sh can do, one method for each command."""

import hashlib
import shlex
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from . import config, page, release
from .config import Server
from .page import PageError
from .release import Image, human_size
from .remote import Failed, Remote, web_length, web_sha256, web_text

ROOT = Path(__file__).resolve().parents[2]
# Room that has to stay free on a server next to a new image.
MARGIN = 200 * 1000 * 1000
# A legal notice is a few lines. More than this is some other file.
NOTICE_MOST = 4000


class Problem(Exception):
    """Something the person at the keyboard has to put right."""


def read_distro(root: Path) -> dict[str, str]:
    """distro.conf is shell syntax: NAME="value" lines."""
    values = {}
    for line in (root / "distro.conf").read_text().splitlines():
        name, equals, value = line.partition("=")
        if equals and name.isidentifier():
            parts = shlex.split(value, comments=True)
            values[name] = parts[0] if parts else ""
    return values


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def first_word(text: str, what: str) -> str:
    words = text.split()
    if not words:
        raise Failed(f"{what} is empty")
    return words[0].lower()


class Tool:
    def __init__(self, root: Path = ROOT, conf: Path | None = None, say=None, ask=input, terminal=None):
        self.root = root
        self.conf = conf or config.default_path()
        # Flushed line by line, so that it stays in order with what rsync prints.
        self.say = say or (lambda line: print(line, flush=True))
        self.ask = ask
        self.terminal = sys.stdin.isatty() if terminal is None else terminal
        distro = read_distro(root)
        self.distro = distro["DISTRO_ID"]
        self.name = distro.get("DISTRO_NAME", self.distro)
        self.version = distro["DISTRO_VERSION"]

    # --- the configuration

    def servers(self, names: list[str] | None) -> list[Server]:
        known = config.load(self.conf)
        if not known and self.terminal:
            self.say(f"No server is set up yet ({self.conf} has none).")
            self.add("main", None, None, "", 0)
            known = config.load(self.conf)
        if not known:
            raise Problem(f"no server in {self.conf}; add one with: scripts/publish-iso.sh add NAME")
        unknown = [name for name in names or [] if name not in known]
        if unknown:
            raise Problem(f"there is no server {unknown[0]!r}; there are: {', '.join(known)}")
        return [known[name] for name in names] if names else list(known.values())

    def add(self, name: str, target: str | None, url: str | None, ssh: str, limit: int) -> None:
        if target is None or url is None:
            if not self.terminal:
                raise Problem("give --target and --url")
            self.say(f"Server {name!r}:")
            if target is None:
                self.say("  The server as you reach it with ssh, a colon, and the directory on it that")
                self.say("  is to hold the site. For example: myserver:/srv/oboro-download/")
                self.say("  or: user@203.0.113.5:/srv/oboro-download/")
                target = self.ask("  Server and directory: ").strip()
            if url is None:
                self.say("  The address people open in the browser to get to that directory.")
                self.say("  For example: https://dl.example.org")
                url = self.ask("  Web address: ").strip()
        server = Server(name, target, url, ssh, limit)
        config.add(self.conf, server)
        self.say(f"    {name} is in {self.conf}")
        self.say(f"    a server that has no web server for it yet: scripts/publish-iso.sh setup {name}")

    def local_image(self) -> Path:
        """Where the build leaves the image of the version in distro.conf."""
        return self.root / "out" / release.image_name(self.distro, self.version)

    def notice_file(self, server: str | None = None) -> Path:
        """Where the legal notice for the pages is kept: next to the servers
        file, not in the repository. A server can have one of its own."""
        return self.conf.parent / (f"notice-{server}.txt" if server else "notice.txt")

    def notice(self, server: str) -> str:
        """The legal notice for a server's page, "" if there is none. A file
        for that server alone goes first, even an empty one."""
        for path in (self.notice_file(server), self.notice_file()):
            if path.is_file():
                text = path.read_text().strip()
                if len(text) > NOTICE_MOST:
                    raise Problem(f"{path} is too long for a legal notice ({len(text)} characters)")
                return text
        return ""

    def template(self) -> str:
        return (self.root / "website" / "index.html").read_text()

    # --- one server

    def images(self, remote: Remote) -> list[Image]:
        return release.parse_listing(remote.listing(), self.distro)

    def write_page(self, remote: Remote, images: list[Image]) -> None:
        """The page for what the server holds: the newest version on top."""
        notice = self.notice(remote.server.name)
        if not images:
            remote.send_page(page.nothing(self.name, notice))
            self.say("    the server holds no image: the page says so")
            return
        current = images[0]
        if not current.has_checksum:
            raise Failed(f"{current.name} has no {current.checksum_name} next to it on the server")
        checksum = first_word(remote.fetch_text(current.checksum_name), current.checksum_name)
        remote.send_page(page.render(self.template(), current, checksum, images[1:], remote.server.files_url,
                                     notice))
        self.say(f"    the page offers {current.version}" +
                 (f" and links to {len(images) - 1} older" if len(images) > 1 else ""))

    def publish_on(self, remote: Remote, iso: Path, local: Image, checksum: str, keep: int | None) -> None:
        server = remote.server
        before = self.images(remote)
        if not any(image.name == local.name and image.size == local.size for image in before):
            free = remote.free()
            if free is not None and free < local.size + MARGIN:
                raise Failed(f"not enough room: {human_size(free)} free, the image has {human_size(local.size)}")
        remote.upload([iso, iso.with_name(local.checksum_name)])
        if remote.dry_run:
            after = [image for image in before if image.name != local.name] + [local]
        else:
            # The link the page is going to give has to answer with the image's length.
            address = f"{server.files_url}/{local.name}"
            length = web_length(address)
            if length != local.size:
                raise Failed(f"{address} announces {length} bytes, the image has {local.size}")
            after = self.images(remote)
        going = release.to_remove(after, keep, local.version) if keep else []
        older = [image for image in after if image.name != local.name and image not in going]
        older.sort(key=lambda image: release.version_key(image.version), reverse=True)
        remote.send_page(page.render(self.template(), local, checksum, older, server.files_url,
                                     self.notice(server.name)))
        # The page links to the new version before the old ones go.
        done = "would have " if remote.dry_run else ""
        if going:
            remote.delete([name for image in going for name in
                           ((image.name, image.checksum_name) if image.has_checksum else (image.name,))])
            for image in going:
                self.say(f"    {done}removed {image.version}")
        self.say(f"    {done}published: {server.files_url}/{local.name}")

    def progress(self, total: int):
        """Says how far a long download is, every tenth of the way."""
        said = [0]

        def report(done: int) -> None:
            tenth = done * 10 // max(total, 1)
            if said[0] < tenth < 10:
                said[0] = tenth
                self.say(f"    {tenth * 10} %")

        return report

    # --- the commands

    def each(self, names, dry_run, action) -> int:
        """Runs the action on every chosen server; one that fails does not
        keep the others from being served."""
        failed = []
        for server in self.servers(names):
            self.say(f">>> {server.name} ({server.site_target})")
            try:
                action(Remote(server, dry_run, self.say))
            except (Failed, PageError) as error:
                self.say(f"    FAILED: {error}")
                failed.append(server.name)
        if failed:
            self.say(f">>> failed on: {', '.join(failed)}")
        return 1 if failed else 0

    def publish(self, iso: Path | None, names, keep: int | None, limit: int | None, dry_run: bool) -> int:
        iso = iso or self.local_image()
        version = release.version_of(iso.name, self.distro)
        if version is None:
            raise Problem(f"cannot tell the version from the file name: {iso.name}")
        sums = iso.with_name(iso.name + ".sha256")
        if not iso.is_file() or not sums.is_file():
            raise Problem(f"ISO or its .sha256 not found: {iso}")
        if keep is not None and keep < 1:
            raise Problem("--keep needs a number of at least 1")
        servers = self.servers(names)  # before the long checksum, so a mistake shows at once
        self.say(f">>> checking {iso.name} against its checksum")
        checksum = first_word(sums.read_text(), sums.name)
        if file_sha256(iso) != checksum:
            raise Problem(f"{iso.name} does not have the checksum in {sums.name}")
        stat = iso.stat()
        built = datetime.fromtimestamp(stat.st_mtime, timezone.utc).strftime("%Y-%m-%d")
        local = Image(iso.name, version, stat.st_size, built)

        def action(remote: Remote) -> None:
            if limit is not None:
                remote.server = replace(remote.server, limit=limit)
            self.publish_on(remote, iso, local, checksum, keep)

        return self.each([server.name for server in servers], dry_run, action)

    def page(self, names, dry_run: bool) -> int:
        return self.each(names, dry_run, lambda remote: self.write_page(remote, self.images(remote)))

    def list_images(self, names) -> int:
        def action(remote: Remote) -> None:
            images = self.images(remote)
            self.say(f"    {remote.server.site_url}")
            for index, image in enumerate(images):
                notes = ["on the page"] if index == 0 else []
                if not image.has_checksum:
                    notes.append("no checksum file")
                self.say(f"    {image.version:<8} {human_size(image.size):>9}  built {image.date}  {image.name}" +
                         (f"  ({', '.join(notes)})" if notes else ""))
            if not images:
                self.say("    no image")
            free = remote.free()
            self.say("    room: " + (f"{human_size(free)} free" if free is not None else "cannot be told"))

        return self.each(names, False, action)

    def check(self, names, full: bool) -> int:
        def action(remote: Remote) -> None:
            server = remote.server
            images = self.images(remote)
            if not images:
                raise Failed("the server holds no image")
            problems = []
            newest = images[0]
            if newest.name not in web_text(server.site_url):
                problems.append(f"{server.site_url} does not offer {newest.name}")
            for image in images:
                address = f"{server.files_url}/{image.name}"
                try:
                    length = web_length(address)
                    if length != image.size:
                        problems.append(f"{address} announces {length} bytes, the server has {image.size}")
                    else:
                        self.say(f"    ok  {address}")
                except Failed as error:
                    problems.append(str(error))
            if newest.has_checksum:
                held = first_word(remote.fetch_text(newest.checksum_name), newest.checksum_name)
                shown = first_word(web_text(f"{server.files_url}/{newest.checksum_name}"), "the checksum on the web")
                if held != shown:
                    problems.append(f"{server.files_url}/{newest.checksum_name} is not the file on the server")
                elif full:
                    self.say(f"    downloading {newest.name} ({human_size(newest.size)})")
                    got = web_sha256(f"{server.files_url}/{newest.name}", self.progress(newest.size))
                    if got != held:
                        problems.append(f"the download of {newest.name} has the checksum {got}, not {held}")
                    else:
                        self.say("    ok  the download has the checksum the server gives")
            else:
                problems.append(f"{newest.name} has no checksum file")
            if problems:
                raise Failed("; ".join(problems))

        return self.each(names, False, action)

    def remove(self, versions: list[str], names, dry_run: bool) -> int:
        def action(remote: Remote) -> None:
            images = self.images(remote)
            going = [image for image in images if image.version in versions]
            for version in versions:
                if version not in {image.version for image in images}:
                    self.say(f"    has no version {version}")
            if not going:
                return
            remote.delete([name for image in going for name in
                           ((image.name, image.checksum_name) if image.has_checksum else (image.name,))])
            for image in going:
                self.say(f"    {'would have ' if remote.dry_run else ''}removed {image.version}")
            if remote.dry_run:
                self.say("    would have written the page again")
            else:
                self.write_page(remote, [image for image in images if image not in going])

        return self.each(names, dry_run, action)

    def show_servers(self) -> int:
        known = config.load(self.conf)
        if not known:
            self.say(f"no server in {self.conf}")
        for server in known.values():
            self.say(f"{server.name}")
            self.say(f"    target  {server.target}")
            self.say(f"    url     {server.url}")
            if server.ssh:
                self.say(f"    ssh     {server.ssh}")
            if server.limit:
                self.say(f"    limit   {server.limit} KiB/s")
        return 0

    def show_notice(self) -> int:
        path = self.notice_file()
        if path.is_file() and path.read_text().strip():
            self.say(f"The pages carry this legal notice ({path}):")
            for line in path.read_text().strip().splitlines():
                self.say(f"    {line}")
        else:
            self.say(f"The pages carry no legal notice. Write one into {path}")
        self.say("A file notice-NAME.txt next to it is for the server NAME alone. "
                 "\"scripts/publish-iso.sh page\" puts a change on the pages.")
        return 0

    def setup(self, names, rate: str | None, dry_run: bool) -> int:
        website = self.root / "website"
        return self.each(names, dry_run, lambda remote: remote.setup(website, rate, self.terminal))

    def change_domain(self, name: str, url: str, dry_run: bool) -> int:
        """Gives a server another address on the web and nothing else: the web
        server answers under the new name with a certificate for it, the page
        links there, the images stay where they are. The address in the
        configuration changes only once the server has."""
        known = config.load(self.conf)
        if name not in known:
            raise Problem(f"there is no server {name!r}" + (f"; there are: {', '.join(known)}" if known else ""))
        old = known[name]
        new = config.check(replace(old, url=url.strip()))
        if new.url == old.url:
            raise Problem(f"{name} has that address already")
        self.say(f">>> {name}: {old.site_url} becomes {new.site_url}")
        remote = Remote(new, dry_run, self.say)
        try:
            if new.web_host != old.web_host or new.url.split(":")[0] != old.url.split(":")[0]:
                remote.setup(self.root / "website", None, self.terminal, rename=True)
            if dry_run:
                self.say(f"    would have changed the address of {name} in {self.conf}")
                self.say("    would have written the page again")
                return 0
            config.set_url(self.conf, name, new.url)
            self.say(f"    {name} is {new.url} in {self.conf}")
            self.write_page(remote, self.images(remote))
        except (Failed, PageError) as error:
            self.say(f"    FAILED: {error}")
            return 1
        return 0
