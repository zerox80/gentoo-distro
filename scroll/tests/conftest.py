import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oboro_scroll.settings import Settings, Store  # noqa: E402

# What Oboro OS gives GNOME Shell: the drop-in the shim's package installs.
OBORO = {"SCROLL_SCALE_Y": "0.4"}


@pytest.fixture
def store(tmp_path):
    """The settings file of a user who has none yet, on Oboro OS."""
    return Store(tmp_path / "config/libinput-scroll-shim/settings.conf",
                 Settings.from_environment(OBORO))
