import hashlib
import shutil
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
REPO = Path(__file__).resolve().parents[2]

from oboro_publish import config  # noqa: E402
from oboro_publish.__main__ import Tool  # noqa: E402

needs_rsync = pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync is not installed")


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


@pytest.fixture
def web(tmp_path):
    """A directory, and the address a web server on this machine gives it."""
    site = tmp_path / "site"
    site.mkdir()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Quiet, directory=str(site)))
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
    yield site, f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture
def repo(tmp_path):
    """A checkout with what the tool reads: distro.conf, the page, out/."""
    root = tmp_path / "repo"
    (root / "website").mkdir(parents=True)
    (root / "out").mkdir()
    (root / "distro.conf").write_text(
        '# Central identity.\nDISTRO_NAME="Test OS"\nDISTRO_ID="test"\nDISTRO_VERSION="1.2"\n')
    shutil.copy(REPO / "website" / "index.html", root / "website" / "index.html")
    return root


def make_image(directory: Path, version: str, content: bytes | None = None) -> Path:
    """An image of the test distribution with its checksum file."""
    directory.mkdir(parents=True, exist_ok=True)
    image = directory / f"test-{version}-amd64.iso"
    image.write_bytes(content if content is not None else f"image {version}\n".encode() * 500)
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    (directory / (image.name + ".sha256")).write_text(f"{digest}  {image.name}\n")
    return image


@pytest.fixture
def tool(repo, web, tmp_path):
    """The command, set up with one server: the directory the test web server shows."""
    site, url = web
    conf = tmp_path / "config" / "publish.conf"
    config.add(conf, config.Server("local", str(site), url))
    lines = []
    made = Tool(root=repo, conf=conf, say=lines.append, terminal=False)
    made.lines = lines
    made.site = site
    made.url = url
    return made
