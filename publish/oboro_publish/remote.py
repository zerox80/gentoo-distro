"""Everything that touches a server: rsync and ssh for its files, HTTP for
what it shows the world. With `dry_run` nothing on a server is changed; what
would have been run is said instead."""

import hashlib
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from .config import Server

_AGENT = {"User-Agent": "oboro-publish"}
# rsync's name patterns: these characters would make a name match other files.
_PATTERN = re.compile(r"[*?\[\]\\/]")


class Failed(Exception):
    """Something on or about a server did not work."""


def _last_line(text: str) -> str:
    lines = [line for line in text.strip().splitlines() if line.strip()]
    return lines[-1].strip() if lines else "no message"


class Remote:
    def __init__(self, server: Server, dry_run: bool = False, say=print):
        self.server = server
        self.dry_run = dry_run
        self.say = say

    def _rsync(self, *arguments: str) -> list[str]:
        command = ["rsync"]
        if self.server.ssh:
            command += ["-e", self.server.ssh]
        return [*command, *arguments]

    def _ssh(self, *arguments: str) -> list[str]:
        return [*shlex.split(self.server.ssh or "ssh"), *arguments]

    def _change(self, command: list[str], what: str, show_progress: bool = False) -> None:
        """Runs a command that changes the server, or says it in a dry run."""
        if self.dry_run:
            self.say("    would run: " + shlex.join(command))
            return
        if show_progress:
            result = subprocess.run(command)
            message = f"rsync ended with code {result.returncode}"
        else:
            result = subprocess.run(command, capture_output=True, text=True)
            message = _last_line(result.stderr)
        if result.returncode != 0:
            raise Failed(f"{what}: {message}")

    def listing(self) -> str:
        """What "rsync --list-only" says about the directory of the images.
        Empty when that directory does not exist yet."""
        result = subprocess.run(
            self._rsync("--list-only", "--no-human-readable", self.server.files_target),
            capture_output=True, text=True, env={**os.environ, "LC_ALL": "C", "TZ": "UTC"})
        if result.returncode == 0:
            return result.stdout
        # Error 2 is "no such file or directory", in whatever language.
        if result.returncode == 23 and re.search(r"change_dir .* failed: .*\(2\)", result.stderr):
            return ""
        raise Failed(f"cannot list {self.server.files_target}: {_last_line(result.stderr)}")

    def free(self) -> int | None:
        """The bytes that are free where the site is, None if that cannot be told."""
        if not self.server.host:
            path = Path(self.server.directory)
            while not path.exists() and path != path.parent:
                path = path.parent
            return shutil.disk_usage(path).free
        command = self._ssh(self.server.host, "df -P -B1 " + shlex.quote(self.server.directory))
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            return None
        fields = result.stdout.strip().splitlines()[-1].split() if result.stdout.strip() else []
        if result.returncode != 0 or len(fields) < 4 or not fields[3].isdigit():
            return None
        return int(fields[3])

    def upload(self, paths: list[Path]) -> None:
        """Sends files into the directory of the images. An upload that was
        interrupted goes on where it stopped."""
        limit = [f"--bwlimit={self.server.limit}"] if self.server.limit else []
        self._change(self._rsync("--archive", "--partial", "--progress", "--chmod=D755,F644", *limit,
                                 *map(str, paths), self.server.files_target),
                     f"upload to {self.server.files_target}", show_progress=True)

    def send_page(self, text: str) -> None:
        with tempfile.TemporaryDirectory() as directory:
            page = Path(directory, "index.html")
            page.write_text(text)
            self._change(self._rsync("--chmod=F644", str(page), self.server.site_target),
                         f"sending the page to {self.server.site_target}")

    def delete(self, names: list[str]) -> None:
        """Removes exactly these files from the directory of the images. rsync
        removes what the target has and the source has not: the source is an
        empty directory, and only the given names are looked at."""
        for name in names:
            if not name or _PATTERN.search(name) or name.startswith("."):
                raise Failed(f"not a file name to remove: {name!r}")
        if not names:
            return
        with tempfile.TemporaryDirectory() as empty:
            self._change(self._rsync("--recursive", "--delete", *(f"--include=/{name}" for name in names),
                                     "--exclude=*", empty + "/", self.server.files_target),
                         f"removing files from {self.server.files_target}")

    def fetch_text(self, name: str) -> str:
        """A small file from the directory of the images."""
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(self._rsync(self.server.files_target + name, directory + "/"),
                                    capture_output=True, text=True)
            if result.returncode != 0:
                raise Failed(f"cannot fetch {name} from {self.server.files_target}: {_last_line(result.stderr)}")
            return Path(directory, name).read_text()

    def setup_arguments(self, rate: str | None, rename: bool) -> list[str]:
        """What website/setup-server.sh is told about this server."""
        if rate is not None and not re.fullmatch(r"[0-9]+[km]?", rate):
            raise Failed(f"not a speed nginx understands (for example 8m, 500k, 0 for no limit): {rate!r}")
        arguments = ["--host", self.server.web_host, "--dir", self.server.directory]
        if rate is not None:
            arguments += ["--rate", rate]
        if self.server.url.startswith("http://"):
            arguments.append("--no-tls")
        if rename:
            arguments.append("--rename")
        return arguments

    def setup_command(self, rate: str | None = None, rename: bool = False) -> str:
        """What has to run as root on the server to set it up. Whoever logs
        in is the one who publishes there; root needs no sudo."""
        script = "sh oboro-download-setup/setup-server.sh "
        arguments = self.setup_arguments(rate, rename)
        if self.server.host.startswith("root@"):
            return script + shlex.join([*arguments, "--owner", "root"])
        return "sudo " + script + shlex.join(arguments)

    def setup(self, website: Path, rate: str | None, terminal: bool, rename: bool = False) -> None:
        """Copies the setup files to the server and runs them there as root.
        sudo asks for its password in the terminal this runs in. With
        `rename` a site that is there under another name gets this one."""
        arguments = self.setup_arguments(rate, rename)
        if not self.server.host:
            raise Failed("the target is a directory on this machine; run website/setup-server.sh here yourself:\n"
                         "    sudo sh website/setup-server.sh " + shlex.join(arguments))
        self._change(self._rsync("--chmod=F644", str(website / "setup-server.sh"),
                                 str(website / "nginx-site.conf"), f"{self.server.host}:oboro-download-setup/"),
                     f"copying the setup files to {self.server.host}")
        command = self._ssh(*(["-t"] if terminal else []), self.server.host, self.setup_command(rate, rename))
        if self.dry_run:
            self.say("    would run: " + shlex.join(command))
            return
        result = subprocess.run(command)
        if result.returncode != 0:
            raise Failed(f"the setup on {self.server.host} ended with code {result.returncode}")


def _open(url: str, method: str, timeout: float):
    request = urllib.request.Request(url, method=method, headers=_AGENT)
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        raise Failed(f"{url} answers with {error.code} {error.reason}") from error
    except (urllib.error.URLError, OSError) as error:
        raise Failed(f"{url} cannot be reached: {getattr(error, 'reason', error)}") from error


def web_length(url: str, timeout: float = 60) -> int:
    """The length the address announces for its file."""
    with _open(url, "HEAD", timeout) as response:
        length = response.headers.get("Content-Length", "")
    if not length.isdigit():
        raise Failed(f"{url} does not say how long its file is")
    return int(length)


def web_text(url: str, timeout: float = 60, most: int = 1 << 20) -> str:
    """A small text file from the web."""
    try:
        with _open(url, "GET", timeout) as response:
            return response.read(most).decode("utf-8", "replace")
    except OSError as error:
        raise Failed(f"{url} cannot be read: {error}") from error


def web_sha256(url: str, progress=None, timeout: float = 60) -> str:
    """Downloads the file and returns its SHA-256 checksum."""
    digest = hashlib.sha256()
    done = 0
    try:
        with _open(url, "GET", timeout) as response:
            while chunk := response.read(1 << 20):
                digest.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done)
    except OSError as error:
        raise Failed(f"{url} broke off after {done} bytes: {error}") from error
    return digest.hexdigest()
