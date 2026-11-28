import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oboro_updater import service, state  # noqa: E402


@pytest.fixture
def paths(tmp_path, monkeypatch):
    """Point every file the updater writes at a temporary directory."""
    monkeypatch.setattr(state, "STATUS_FILE", tmp_path / "run/status.json")
    monkeypatch.setattr(state, "STATE_FILE", tmp_path / "var/state.json")
    monkeypatch.setattr(state, "LAST_CHECK_FILE", tmp_path / "var/last-check.json")
    monkeypatch.setattr(state, "LOG_FILE", tmp_path / "log/updater.log")
    monkeypatch.setattr(service, "LOCK_FILE", tmp_path / "run/lock")
    return tmp_path
