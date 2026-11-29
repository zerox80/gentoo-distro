import os
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def bsdtar(tmp_path_factory, monkeypatch):
    """Unpacking a .deb needs bsdtar. Where only GNU tar is installed, it
    stands in for it: the options the tool uses mean the same, and the test
    packages are plain gzip tars. An .rpm cannot be read by it."""
    if shutil.which("bsdtar"):
        return
    gnu = shutil.which("tar")
    if gnu is None:
        pytest.skip("neither bsdtar nor tar is installed")
    shim = tmp_path_factory.mktemp("bsdtar") / "bsdtar"
    shim.write_text(f'#!/bin/sh\nexec {gnu} "$@"\n')
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{shim.parent}{os.pathsep}{os.environ.get('PATH', '')}")
