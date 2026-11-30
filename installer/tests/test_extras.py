import json

import pytest

from oboro_installer import engine


def test_manifest_of_a_medium_without_extras_is_empty(tmp_path):
    assert engine.load_extras_manifest(tmp_path) == {}
    (tmp_path / "extras.json").write_text("{broken")
    assert engine.load_extras_manifest(tmp_path) == {}


def test_asking_for_software_the_medium_lacks_is_refused(tmp_path):
    (tmp_path / "extras.json").write_text(json.dumps({"multimedia": {"packages": ["a/b"]}}))
    manifest = engine.load_extras_manifest(tmp_path)
    engine.check_extras([], manifest)
    engine.check_extras(["multimedia"], manifest)
    with pytest.raises(engine.InstallError, match="nvidia-current"):
        engine.check_extras(["multimedia", "nvidia-current"], manifest)


def test_shipped_manifest_is_well_formed():
    from pathlib import Path
    manifest = json.loads((Path(__file__).resolve().parents[1] / "extras.json").read_text())
    assert {"multimedia", "nvidia-current", "nvidia-580"} <= set(manifest)
    for name, entry in manifest.items():
        assert entry["title"] and entry["description"] and entry["packages"], name
    # A legacy driver must be pinned, or the next update replaces it.
    assert manifest["nvidia-580"]["mask"].startswith(">=x11-drivers/nvidia-drivers-")
    assert "mask" not in manifest["nvidia-current"]
    # The current driver follows Gentoo's newest series, so that a new build
    # carries the driver for new cards without a change here.
    assert all(":" not in atom for atom in manifest["nvidia-current"]["packages"])
