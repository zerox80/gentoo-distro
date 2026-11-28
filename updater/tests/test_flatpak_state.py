from oboro_updater import flatpak, state


def test_flatpak_updates_are_read_from_tab_separated_rows():
    output = ("org.chromium.Chromium\t131.0.6778.85\tstable\t123.4\xa0MB\n"
              "org.freedesktop.Platform\t\t25.08\t310.2\xa0MB\n"
              "Looking for updates…\n")
    updates = flatpak.parse_updates(output)
    assert [u["name"] for u in updates] == ["org.chromium.Chromium", "org.freedesktop.Platform"]
    assert updates[0] == {"name": "org.chromium.Chromium", "new": "131.0.6778.85",
                          "branch": "stable", "size": "123.4 MB"}
    assert flatpak.parse_updates("") == []


def test_an_interrupted_installation_resumes_at_the_recorded_phase():
    assert state.next_phase("installing") == "installing"
    assert state.next_phase("finishing") == "finishing"
    assert state.next_phase(None) == "snapshot"
    assert state.next_phase("nonsense") == "snapshot"


def test_status_files_are_replaced_whole(paths):
    state.write_json(state.STATUS_FILE, {"phase": "ready"})
    state.write_json(state.STATUS_FILE, {"phase": "done"})
    assert state.read_json(state.STATUS_FILE) == {"phase": "done"}
    assert [p.name for p in state.STATUS_FILE.parent.iterdir()] == ["status.json"]
    assert state.read_json(paths / "missing.json") == {}


def test_after_a_restart_the_last_check_is_shown(paths):
    assert state.load_status()["phase"] == "idle"
    state.write_json(state.LAST_CHECK_FILE, {"phase": "ready", "updates": {"system": [{"name": "a/b"}], "flatpak": [], "firmware": []}})
    status = state.load_status()
    assert status["phase"] == "ready" and state.pending_count(status) == 1
    assert status["log"].endswith("updater.log")
