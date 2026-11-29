import os

import pytest

from oboro_scroll.settings import (KEYS, Document, Settings, Store, default_path, format_scale,
                                   parse_scale, parse_switch)

OBORO = Settings.from_environment({"SCROLL_SCALE_Y": "0.4"})

# A file as someone would keep it by hand.
BY_HAND = """\
# Scrolling on the laptop

SCROLL_SCALE_Y = 0.6
  SCROLL_SCALE_FINGER=0.8
# SCROLL_DISABLE=1
FUTURE_SETTING=whatever it takes
SCROLL_DEBUG=TRUE
"""


# --- reading values the way the shim does --------------------------------------

@pytest.mark.parametrize("text, value", [
    ("0.4", 0.4), ("1", 1.0), ("-0.5", -0.5), ("+2", 2.0), (".5", 0.5), ("5.", 5.0),
    ("1e-1", 0.1), ("2E0", 2.0), ("0", 0.0),
])
def test_a_finite_number_is_a_scale(text, value):
    assert parse_scale(text) == value


@pytest.mark.parametrize("text", [
    "", "fast", "inf", "-inf", "nan", "infinity", "1e999", "0,4", "1_0", " 0.4", "0.4 ", "0x10",
    ".", "e3", "1e", "0.4 # slower", "٣",
])
def test_anything_else_is_not_a_scale(text):
    assert parse_scale(text) is None


def test_a_switch_is_zero_one_true_or_false():
    assert [parse_switch(t) for t in ("1", "true", "TRUE", "True")] == [True] * 4
    assert [parse_switch(t) for t in ("0", "false", "False")] == [False] * 3
    assert [parse_switch(t) for t in ("", "yes", "on", "2", "no")] == [None] * 5


def test_the_environment_gives_the_fallback_values():
    assert OBORO == Settings(scale_y=0.4)
    assert (OBORO.vertical, OBORO.horizontal) == (0.4, 1.0)
    assert (OBORO.wheel, OBORO.finger, OBORO.continuous) == (1.0, 1.0, 1.0)
    assert not OBORO.disable and not OBORO.debug


def test_an_empty_environment_gives_the_shims_own_defaults():
    assert Settings.from_environment({}) == Settings()
    assert Settings().vertical == Settings().horizontal == 1.0


def test_what_the_environment_cannot_say_counts_as_not_set():
    settings = Settings.from_environment({
        "SCROLL_SCALE": "0.5", "SCROLL_SCALE_X": "wide", "SCROLL_SCALE_WHEEL": "nan",
        "SCROLL_DISABLE": "True", "SCROLL_DEBUG": "yes"})
    assert settings == Settings(scale=0.5, disable=True)
    assert settings.horizontal == 0.5


# --- what a file means ---------------------------------------------------------

def test_a_file_overrides_the_environment_setting_by_setting():
    settings = Document("SCROLL_SCALE_Y=0.6\nSCROLL_SCALE_WHEEL=2\n").apply(OBORO)
    assert (settings.vertical, settings.horizontal, settings.wheel) == (0.6, 1.0, 2.0)


def test_the_base_scale_does_not_reach_an_axis_the_environment_has_set():
    # Why the window has no slider for SCROLL_SCALE: on Oboro OS it could
    # never change vertical scrolling.
    settings = Document("SCROLL_SCALE=0.7\n").apply(OBORO)
    assert (settings.vertical, settings.horizontal) == (0.4, 0.7)


def test_the_last_line_for_a_setting_decides():
    assert Document("SCROLL_SCALE_Y=0.2\nSCROLL_SCALE_Y=0.9\n").apply(OBORO).vertical == 0.9


def test_spaces_comments_and_unknown_settings_are_read_past():
    settings = Document(BY_HAND).apply(OBORO)
    assert (settings.vertical, settings.finger) == (0.6, 0.8)
    assert settings.debug and not settings.disable
    assert Document(BY_HAND).problems() == []


def test_an_empty_file_changes_nothing():
    assert Document("").apply(OBORO) == OBORO
    assert Document("\n\n# nothing\n").apply(OBORO) == OBORO


def test_a_value_is_multiplied_by_axis_and_device():
    settings = Settings(scale_y=0.5, scale_wheel=0.5, scale_finger=2.0, scale_continuous=3.0)
    assert settings.multiplier("vertical", "wheel") == 0.25      # the example in the shim's README
    assert settings.multiplier("vertical", "finger") == 1.0
    assert settings.multiplier("horizontal", "continuous") == 3.0
    assert settings.multiplier("vertical", None) == 0.5          # a device it cannot tell apart
    assert Settings(scale_y=0.5, disable=True).multiplier("vertical", "wheel") == 1.0


# --- lines the shim cannot read ------------------------------------------------

@pytest.mark.parametrize("line", [
    "SCROLL_SCALE_Y", "just some words", "SCROLL_SCALE_Y=fast", "SCROLL_SCALE_Y=",
    "SCROLL_SCALE_Y=0.4 # slower", "SCROLL_SCALE=inf", "SCROLL_DISABLE=yes", "SCROLL_DEBUG=on",
])
def test_one_unreadable_line_is_a_problem(line):
    document = Document(f"SCROLL_SCALE_X=2\n{line}\n")
    assert document.problems() == [1]
    # The window shows what the file says once that line is out of the way.
    assert document.apply(OBORO) == Settings(scale_x=2.0, scale_y=0.4)


def test_repair_comments_the_line_out_and_loses_nothing():
    document = Document("SCROLL_SCALE_Y=fast\nSCROLL_SCALE_X=2\nhello\n")
    assert document.repair() == 2
    assert document.text() == "# SCROLL_SCALE_Y=fast\nSCROLL_SCALE_X=2\n# hello\n"
    assert document.problems() == []
    assert document.repair() == 0


# --- changing a file -----------------------------------------------------------

def test_a_file_that_is_not_changed_comes_back_as_it_was():
    assert Document(BY_HAND).text() == BY_HAND
    assert Document("").text() == ""
    assert Document("a=1\n\n\n").text() == "a=1\n\n\n"


def test_setting_rewrites_the_line_of_that_setting_only():
    document = Document(BY_HAND)
    document.set("SCROLL_SCALE_Y", 0.45)
    document.set("SCROLL_DEBUG", False)
    assert document.text() == BY_HAND.replace("SCROLL_SCALE_Y = 0.6", "SCROLL_SCALE_Y=0.45") \
                                     .replace("SCROLL_DEBUG=TRUE", "SCROLL_DEBUG=0")


def test_a_setting_the_file_does_not_have_is_added_at_the_end():
    document = Document(BY_HAND)
    document.set("SCROLL_SCALE_X", 1.5)
    document.set("SCROLL_DISABLE", True)     # the commented-out line is a comment, not the setting
    assert document.text() == BY_HAND + "SCROLL_SCALE_X=1.5\nSCROLL_DISABLE=1\n"


def test_setting_rewrites_the_line_that_decides():
    document = Document("SCROLL_SCALE_Y=0.2\n# then\nSCROLL_SCALE_Y=0.9\n")
    document.set("SCROLL_SCALE_Y", 0.5)
    assert document.text() == "SCROLL_SCALE_Y=0.2\n# then\nSCROLL_SCALE_Y=0.5\n"
    assert document.apply(OBORO).vertical == 0.5


def test_setting_a_value_mends_the_line_that_held_a_bad_one():
    document = Document("SCROLL_SCALE_Y=fast\n")
    document.set("SCROLL_SCALE_Y", 0.3)
    assert document.text() == "SCROLL_SCALE_Y=0.3\n"
    assert document.problems() == []


def test_what_is_written_is_read_back_as_the_same_number():
    for value in (0.4, 0.05, 1, 3.0, -0.75, 1e-7, 0.1 + 0.2, 12345.678):
        document = Document()
        document.set("SCROLL_SCALE_Y", value)
        assert document.problems() == []
        assert document.apply().vertical == float(value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), "0.4", "fast", None, True])
def test_a_scale_that_is_not_a_finite_number_is_refused(value):
    document = Document(BY_HAND)
    with pytest.raises(ValueError):
        document.set("SCROLL_SCALE_Y", value)
    with pytest.raises(ValueError):
        format_scale(value)
    assert document.text() == BY_HAND


@pytest.mark.parametrize("value", [1, 0, "1", "true", None, 0.0])
def test_a_switch_is_set_to_true_or_false_and_nothing_else(value):
    document = Document(BY_HAND)
    with pytest.raises(ValueError):
        document.set("SCROLL_DISABLE", value)
    assert document.text() == BY_HAND


def test_a_setting_the_shim_does_not_have_is_refused():
    with pytest.raises(ValueError):
        Document().set("SCROLL_SCALE_Z", 1.0)
    with pytest.raises(ValueError):
        Document().set("FUTURE_SETTING", 1.0)


def test_unset_removes_every_line_of_the_setting():
    document = Document("SCROLL_SCALE_Y=0.2\n# keep\nSCROLL_SCALE_Y=0.9\nSCROLL_SCALE_X=2\n")
    document.unset("SCROLL_SCALE_Y")
    assert document.text() == "# keep\nSCROLL_SCALE_X=2\n"


def test_the_settings_a_file_has_a_line_for():
    # What "Reset to Defaults" would take out is whatever of these the shim knows.
    assert Document(BY_HAND).names() == {
        "SCROLL_SCALE_Y", "SCROLL_SCALE_FINGER", "FUTURE_SETTING", "SCROLL_DEBUG"}
    assert Document("# SCROLL_SCALE_Y=1\n\nwords\n").names() == set()
    assert not Document("FUTURE_SETTING=1\n").names() & set(KEYS)


# --- the file of a user --------------------------------------------------------

def test_no_file_means_the_defaults(store):
    assert store.read_text() is None
    assert store.load().text() == ""
    assert store.settings() == OBORO
    assert Store(store.path).settings() == Settings()


def test_the_first_change_creates_the_file_and_its_directory(store):
    assert not store.path.parent.exists()
    store.change({"SCROLL_SCALE_Y": 0.6})
    assert store.path.read_text() == "SCROLL_SCALE_Y=0.6\n"
    assert store.settings().vertical == 0.6
    assert [p.name for p in store.path.parent.iterdir()] == ["settings.conf"]    # nothing left behind


def test_several_settings_in_one_change(store):
    store.change({"SCROLL_SCALE_X": 2.0, "SCROLL_DISABLE": True, "SCROLL_DEBUG": True})
    assert store.path.read_text() == "SCROLL_SCALE_X=2.0\nSCROLL_DISABLE=1\nSCROLL_DEBUG=1\n"
    settings = store.settings()
    assert (settings.horizontal, settings.disable, settings.debug) == (2.0, True, True)


def test_a_change_keeps_what_was_written_by_hand_in_the_meantime(store):
    store.change({"SCROLL_SCALE_Y": 0.6})
    store.path.write_text(BY_HAND)                       # edited while the window is open
    store.change({"SCROLL_SCALE_X": 1.5})
    assert store.path.read_text() == BY_HAND + "SCROLL_SCALE_X=1.5\n"


def test_a_change_makes_a_file_the_shim_ignored_readable_again(store):
    store.path.parent.mkdir(parents=True)
    store.path.write_text("SCROLL_SCALE_Y=0.6\nslower please\n")
    store.change({"SCROLL_SCALE_X": 1.5})
    assert store.path.read_text() == "SCROLL_SCALE_Y=0.6\n# slower please\nSCROLL_SCALE_X=1.5\n"
    assert store.load().problems() == []


def test_a_refused_value_leaves_the_file_alone(store):
    store.change({"SCROLL_SCALE_Y": 0.6})
    with pytest.raises(ValueError):
        store.change({"SCROLL_SCALE_X": 2.0, "SCROLL_SCALE_Y": float("nan")})
    assert store.path.read_text() == "SCROLL_SCALE_Y=0.6\n"


def test_repair_on_its_own(store):
    assert store.repair() == 0
    assert not store.path.exists()
    store.path.parent.mkdir(parents=True)
    store.path.write_text("SCROLL_SCALE_Y=fast\n")
    assert store.repair() == 1
    assert store.path.read_text() == "# SCROLL_SCALE_Y=fast\n"


def test_reset_removes_the_file_when_nothing_else_is_in_it(store):
    store.change(dict.fromkeys(("SCROLL_SCALE_Y", "SCROLL_SCALE_FINGER"), 0.5) | {"SCROLL_DISABLE": True})
    before = store.reset()
    assert before == "SCROLL_SCALE_Y=0.5\nSCROLL_SCALE_FINGER=0.5\nSCROLL_DISABLE=1\n"
    assert not store.path.exists()
    assert store.settings() == OBORO


def test_reset_keeps_comments_and_settings_it_does_not_know(store):
    store.path.parent.mkdir(parents=True)
    store.path.write_text(BY_HAND + "SCROLL_SCALE=fast\n")
    store.reset()
    assert store.path.read_text() == ("# Scrolling on the laptop\n\n# SCROLL_DISABLE=1\n"
                                      "FUTURE_SETTING=whatever it takes\n")
    assert store.settings() == OBORO
    assert not any(key in line for key in KEYS for line in store.path.read_text().splitlines()
                   if not line.startswith("#"))


def test_reset_can_be_undone(store):
    store.path.parent.mkdir(parents=True)
    store.path.write_text(BY_HAND)
    before = store.reset()
    store.restore(before)
    assert store.path.read_text() == BY_HAND


def test_reset_without_a_file_does_nothing_and_undoes_to_nothing(store):
    assert store.reset() is None
    assert not store.path.exists()
    store.change({"SCROLL_SCALE_Y": 0.6})                # changed after the reset
    store.restore(None)
    assert not store.path.exists()


def test_a_linked_settings_file_stays_a_link(store, tmp_path):
    real = tmp_path / "dotfiles/scroll.conf"
    real.parent.mkdir()
    real.write_text("# kept in dotfiles\n")
    store.path.parent.mkdir(parents=True)
    store.path.symlink_to(real)
    store.change({"SCROLL_SCALE_Y": 0.6})
    assert store.path.is_symlink()
    assert real.read_text() == "# kept in dotfiles\nSCROLL_SCALE_Y=0.6\n"


def test_a_file_that_cannot_be_read_is_an_error_not_an_empty_file(store):
    store.path.mkdir(parents=True)                       # a directory where the file should be
    with pytest.raises(OSError):
        store.load()
    with pytest.raises(OSError):
        store.change({"SCROLL_SCALE_Y": 0.6})
    assert store.path.is_dir()


def test_the_file_is_where_systemd_points_the_shim(tmp_path):
    assert default_path({"XDG_CONFIG_HOME": str(tmp_path)}) == \
        tmp_path / "libinput-scroll-shim/settings.conf"
    assert str(default_path({})) == os.path.expanduser("~/.config/libinput-scroll-shim/settings.conf")
    assert str(default_path({"XDG_CONFIG_HOME": ""})) == str(default_path({}))
