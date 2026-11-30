"""One installation from start to end: the order of its steps, its progress,
and what happens when a step fails."""
import json
from pathlib import Path

import pytest

from oboro_installer import engine, install, system, unpack

SETTINGS = system.Settings(locale="de_DE.UTF-8", layout="de", variant="", timezone="Europe/Berlin",
                           hostname="oboro", fullname="", username="jana")
REQUEST = {"scenario": "isolated", "target_disk": "/dev/sdb", "confirmed_erase_of": None}


@pytest.fixture
def steps(tmp_path, monkeypatch):
    """Every step replaced by one that notes its name."""
    monkeypatch.setattr(engine, "STATE_DIR", tmp_path)
    monkeypatch.setattr(engine, "REQUEST_FILE", tmp_path / "request.json")
    monkeypatch.setattr(engine, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr(engine, "LOG_FILE", tmp_path / "install.log")
    done: list[str] = []
    monkeypatch.setattr(install, "check", lambda *a, **k: [])
    monkeypatch.setattr(engine, "prepare", lambda passphrase=None: done.append("prepare") or {})

    def fake_unpack(target, progress, log, source=None):
        done.append("copy")
        for f in (0.0, 0.5, 1.0):
            progress(f)

    monkeypatch.setattr(unpack, "unpack", fake_unpack)
    monkeypatch.setattr(engine, "mount_api", lambda: done.append("mount"))

    def fake_configure(root, settings, password, run, progress):
        done.append("configure")
        for name in ("machine-id", "language", "keyboard", "timezone", "hostname", "user", "network"):
            progress(name)
        return {"console_keymap": "de", "networks": []}

    monkeypatch.setattr(system, "configure", fake_configure)
    monkeypatch.setattr(engine, "install_extras", lambda: done.append("extras") or [])
    monkeypatch.setattr(engine, "bootloader",
                        lambda distributor="", console_keymap="": done.append("bootloader") or {})
    monkeypatch.setattr(system, "verify", lambda *a: done.append("verify") or [])
    monkeypatch.setattr(engine, "verify_boot_chain", lambda: [])
    monkeypatch.setattr(engine, "verify_encryption", lambda: [])
    monkeypatch.setattr(engine, "finish", lambda: done.append("finish") or {"verified": True})
    monkeypatch.setattr(engine, "abort", lambda: done.append("abort") or [])
    return done


def test_the_steps_run_in_their_order(steps):
    install.run(REQUEST, SETTINGS, "pw", lambda e: None)
    assert steps == ["prepare", "copy", "mount", "configure", "bootloader", "verify", "finish"]


def test_extras_run_only_when_some_were_picked(steps):
    install.run(dict(REQUEST, extras=["multimedia"]), SETTINGS, "pw", lambda e: None)
    assert steps == ["prepare", "copy", "mount", "configure", "extras", "bootloader", "verify",
                     "finish"]


def test_the_request_file_holds_the_disk_side_only(steps, tmp_path):
    install.run(REQUEST, SETTINGS, "Geheim-123", lambda e: None)
    written = (tmp_path / "request.json").read_text()
    assert json.loads(written) == REQUEST
    assert "Geheim-123" not in written and "jana" not in written


def test_progress_only_grows_and_ends_at_one(steps):
    events = []
    install.run(dict(REQUEST, extras=["multimedia"]), SETTINGS, "pw", events.append)
    fractions = [e["fraction"] for e in events]
    assert fractions == sorted(fractions)
    assert fractions[-1] == 1.0 and fractions[0] == 0.0
    assert {e["step"] for e in events} == set(install.STEPS)
    assert all(e["steps"] == list(install.STEPS) for e in events)


def test_without_extras_the_bar_still_ends_at_one(steps):
    events = []
    install.run(REQUEST, SETTINGS, "pw", events.append)
    assert events[-1]["fraction"] == 1.0
    assert "extras" not in events[-1]["steps"]


@pytest.mark.parametrize("failing", ["prepare", "copy", "mount", "configure", "extras",
                                     "bootloader", "verify", "finish"])
def test_a_failure_in_any_step_unlocks_and_names_the_step(steps, monkeypatch, failing):
    def boom(*args, **kwargs):
        raise engine.InstallError(f"{failing} broke")

    targets = {"prepare": (engine, "prepare"), "copy": (unpack, "unpack"),
               "mount": (engine, "mount_api"), "configure": (system, "configure"),
               "extras": (engine, "install_extras"), "bootloader": (engine, "bootloader"),
               "finish": (engine, "finish")}
    if failing == "verify":
        monkeypatch.setattr(system, "verify", lambda *a: ["the locale was not generated"])
    else:
        monkeypatch.setattr(*targets[failing], boom)
    with pytest.raises(install.StepFailed) as error:
        install.run(dict(REQUEST, extras=["multimedia"]), SETTINGS, "pw", lambda e: None)
    assert error.value.step == failing
    assert steps[-1] == "abort"
    if failing == "verify":
        assert "not set up as chosen" in error.value.message


def test_settings_that_cannot_be_installed_stop_before_the_disk_is_touched(steps, monkeypatch):
    monkeypatch.setattr(install, "check", lambda *a, **k: ["username-taken"])
    with pytest.raises(install.StepFailed, match="username-taken"):
        install.run(REQUEST, SETTINGS, "pw", lambda e: None)
    assert steps == []
