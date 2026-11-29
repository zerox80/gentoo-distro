"""The disk wizard's pages, driven through the widgets a user would press.

Needs GTK 4 and libadwaita, and for the page tests a display: the windows are
never shown, but widgets cannot be made without one. Everything is skipped
where that is missing.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

gi = pytest.importorskip("gi")
try:
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib, Gtk, Pango
except (ValueError, ImportError):
    pytest.skip("GTK 4 and libadwaita are not available", allow_module_level=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wizard"))

import oboro_install  # noqa: E402
from diskguard import Firmware, Scenario  # noqa: E402
from disks import ESP, disk, inventory, live_usb_stick, part, usb_ssd  # noqa: E402
from oboro_installer import choices  # noqa: E402

needs_display = pytest.mark.skipif(not Gtk.init_check(), reason="no display for GTK")

EXTRAS = [
    choices.Extra("nvidia-current", "NVIDIA graphics driver", "For this card.", True),
    choices.Extra("multimedia", "Additional media formats", "Plays more.", False),
]


def internal_ssd(model="Samsung SSD 970"):
    """An internal NVMe disk with an EFI partition and a Linux root: it holds
    data, so erasing it needs a tick."""
    node = disk("nvme0n1", 477, "nvme", [
        part("nvme0n1p1", 0.5, "vfat", ESP),
        part("nvme0n1p2", 400, "ext4"),
    ])
    node["model"] = model
    return node


@pytest.fixture
def make_wizard(monkeypatch, tmp_path):
    """Builds a wizard on a made-up machine. Nothing is shown and nothing is
    written outside tmp_path. The wizard's clock stands still until a test
    moves it, so that "right after" and "a moment later" are exact."""
    def build(machine, offered=()):
        Adw.init()
        clock = SimpleNamespace(now=100.0)
        monkeypatch.setattr(oboro_install, "time", SimpleNamespace(monotonic=lambda: clock.now),
                            raising=False)
        monkeypatch.setattr(oboro_install, "scan", lambda: machine)
        monkeypatch.setattr(oboro_install.engine, "detect_firmware", lambda: Firmware.UEFI)
        monkeypatch.setattr(oboro_install.engine, "largest_free_bytes", lambda _disk: 0)
        monkeypatch.setattr(oboro_install.Wizard, "detect_extras", staticmethod(lambda: list(offered)))
        monkeypatch.setattr(oboro_install.engine, "STATE_DIR", tmp_path)
        monkeypatch.setattr(oboro_install.engine, "REQUEST_FILE", tmp_path / "request.json")
        monkeypatch.setattr(Gtk.Window, "present", lambda self: None)
        wizard = oboro_install.Wizard(GLib.MainLoop())
        wizard.test_clock = clock
        return wizard
    return build


# --- driving the pages ---------------------------------------------------------

def below(widget):
    child = widget.get_first_child()
    while child is not None:
        yield child
        yield from below(child)
        child = child.get_next_sibling()


def on_screen(wizard):
    return wizard.navigation.get_visible_page()


def checks(wizard):
    return [w for w in below(on_screen(wizard)) if isinstance(w, Gtk.CheckButton)]


def button(wizard, label):
    found = [w for w in below(on_screen(wizard)) if isinstance(w, Gtk.Button) and w.get_label() == label]
    assert len(found) == 1, f"{len(found)} buttons labelled {label!r} on {on_screen(wizard).get_title()}"
    return found[0]


def press(wizard, label, after_a_moment=True):
    """A click on a button of the page on screen: nothing happens unless the
    button can be pressed. By default the user has had a moment to look first."""
    if after_a_moment:
        wizard.test_clock.now += 1
    target = button(wizard, label)
    if target.get_sensitive():
        target.emit("clicked")


def go_back(wizard):
    """The arrow in the header bar of the page on screen."""
    arrows = [w for w in below(on_screen(wizard))
              if isinstance(w, Gtk.Button) and w.get_action_name() == "navigation.pop"]
    assert len(arrows) == 1
    arrows[0].emit("clicked")


def stack_titles(wizard):
    stack = wizard.navigation.get_navigation_stack()
    return [stack.get_item(i).get_title() for i in range(stack.get_n_items())]


def pick_disk_and_method(wizard):
    """Page 1: the first disk. Page 2: the last way offered, which on an
    internal disk is erasing all of it."""
    checks(wizard)[0].set_active(True)
    press(wizard, "Next")
    assert on_screen(wizard).get_title() == "Method"
    checks(wizard)[-1].set_active(True)


# --- a second Next must not disconnect the confirm page -------------------------

@needs_display
def test_a_double_click_on_next_leaves_one_working_confirm_page(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    wizard.test_clock.now += 1
    next_button = button(wizard, "Next")
    next_button.emit("clicked")
    next_button.emit("clicked")      # the second half of a double click

    assert stack_titles(wizard) == ["Disk", "Method", "Confirm"]
    assert not button(wizard, "Continue").get_sensitive()
    checks(wizard)[0].set_active(True)    # "Erase everything on ..."
    assert button(wizard, "Continue").get_sensitive()


@needs_display
def test_a_late_click_on_the_button_of_a_page_that_is_gone_does_nothing(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    old_next = button(wizard, "Next")
    press(wizard, "Next")
    assert on_screen(wizard).get_title() == "Confirm"

    wizard.test_clock.now += 5
    old_next.emit("clicked")
    assert stack_titles(wizard) == ["Disk", "Method", "Confirm"]


@needs_display
def test_the_next_page_does_not_take_the_second_click_of_a_double_click(make_wizard, tmp_path):
    # An empty external disk needs no confirmation, so the Continue button of
    # the last page is live at once, right where Next was a moment ago.
    wizard = make_wizard(inventory(usb_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    press(wizard, "Next")
    assert on_screen(wizard).get_title() == "Confirm"
    assert button(wizard, "Continue").get_sensitive()

    press(wizard, "Continue", after_a_moment=False)
    assert wizard.status == 1 and not (tmp_path / "request.json").exists()

    press(wizard, "Continue")    # the user has looked at the page
    assert wizard.status == 0
    assert json.loads((tmp_path / "request.json").read_text())["scenario"] == "isolated"


# --- Back ------------------------------------------------------------------------

@needs_display
def test_back_from_the_last_page_returns_to_the_page_as_it_was_left(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    chosen = [c.get_active() for c in checks(wizard)]
    press(wizard, "Next")
    checks(wizard)[0].set_active(True)
    assert button(wizard, "Continue").get_sensitive()

    go_back(wizard)
    assert stack_titles(wizard) == ["Disk", "Method"]
    assert [c.get_active() for c in checks(wizard)] == chosen
    assert button(wizard, "Next").get_sensitive()


@needs_display
def test_the_confirmation_is_asked_again_after_going_back(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    press(wizard, "Next")
    checks(wizard)[0].set_active(True)
    go_back(wizard)

    press(wizard, "Next")
    assert stack_titles(wizard) == ["Disk", "Method", "Confirm"]
    assert not checks(wizard)[0].get_active()
    assert not button(wizard, "Continue").get_sensitive()
    checks(wizard)[0].set_active(True)
    assert button(wizard, "Continue").get_sensitive()


@needs_display
def test_going_back_to_the_disk_and_choosing_another_starts_the_method_page_afresh(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), usb_ssd(), live_usb_stick()))
    pick_disk_and_method(wizard)
    go_back(wizard)
    checks(wizard)[1].set_active(True)    # the external disk
    press(wizard, "Next")

    assert stack_titles(wizard) == ["Disk", "Method"]
    group = [w for w in below(on_screen(wizard)) if isinstance(w, Adw.PreferencesGroup)][0]
    assert "/dev/sdb" in group.get_description()
    # One way only on an external disk, and it is already selected.
    assert [c.get_active() for c in checks(wizard)] == [True]
    assert button(wizard, "Next").get_sensitive()


@needs_display
def test_every_page_has_a_tag_of_its_own(make_wizard):
    wizard = make_wizard(inventory(internal_ssd(), live_usb_stick()))
    tags = [on_screen(wizard).get_tag()]
    pick_disk_and_method(wizard)
    tags.append(on_screen(wizard).get_tag())
    press(wizard, "Next")
    tags.append(on_screen(wizard).get_tag())
    go_back(wizard)
    press(wizard, "Next")
    tags.append(on_screen(wizard).get_tag())
    assert len(set(tags)) == len(tags)


# --- optional software -----------------------------------------------------------

@needs_display
def test_the_software_picked_travels_to_the_request(make_wizard, tmp_path):
    wizard = make_wizard(inventory(usb_ssd(), live_usb_stick()), offered=EXTRAS)
    pick_disk_and_method(wizard)
    press(wizard, "Next")
    assert on_screen(wizard).get_title() == "Software"
    assert [c.get_active() for c in checks(wizard)] == [True, False]
    checks(wizard)[1].set_active(True)
    press(wizard, "Next")
    press(wizard, "Continue")

    assert json.loads((tmp_path / "request.json").read_text())["extras"] == ["nvidia-current", "multimedia"]


@needs_display
def test_software_unticked_before_going_back_is_not_installed(make_wizard, tmp_path):
    wizard = make_wizard(inventory(usb_ssd(), live_usb_stick()), offered=EXTRAS)
    pick_disk_and_method(wizard)
    press(wizard, "Next")
    checks(wizard)[0].set_active(False)
    press(wizard, "Next")
    go_back(wizard)
    assert on_screen(wizard).get_title() == "Software"
    assert [c.get_active() for c in checks(wizard)] == [False, False]    # as it was left
    press(wizard, "Next")
    press(wizard, "Continue")

    assert "extras" not in json.loads((tmp_path / "request.json").read_text())


# --- markup ----------------------------------------------------------------------

@needs_display
def test_a_disk_model_with_markup_characters_is_shown_as_it_is(make_wizard):
    model = "Fast & <Cheap> SSD"
    wizard = make_wizard(inventory(internal_ssd(model), live_usb_stick()))
    pick_disk_and_method(wizard)
    group = [w for w in below(on_screen(wizard)) if isinstance(w, Adw.PreferencesGroup)][0]

    # The description is markup, so this raises if what was set is not valid.
    _ok, _attrs, text, _accel = Pango.parse_markup(group.get_description(), -1, "\0")
    assert text == choices.disk_name(wizard.inventory.disk("/dev/nvme0n1"))
    assert model in text


# --- a second launch ---------------------------------------------------------------

@needs_display
def test_a_second_launch_says_that_the_installer_is_running(monkeypatch):
    Adw.init()
    monkeypatch.setattr(Gtk.Window, "present", lambda self: None)
    window = oboro_install.show_already_running(GLib.MainLoop())

    page, = [w for w in below(window) if isinstance(w, Adw.StatusPage)]
    assert "already running" in page.get_title()
    assert [w.get_label() for w in below(page) if isinstance(w, Gtk.Button)] == ["Close"]


# --- logic that needs no display ---------------------------------------------------

def test_the_request_holds_only_what_was_picked_and_ticked():
    erase = choices.Choice("whole-disk", Scenario.WHOLE_DISK, "Erase the whole disk", "", erases_disk=True)
    picks = oboro_install.Picks("/dev/nvme0n1", erase, frozenset({"multimedia"}))
    assert oboro_install.request_for(picks, {"erase"}, EXTRAS) == {
        "scenario": "whole-disk", "target_disk": "/dev/nvme0n1",
        "confirmed_erase_of": "/dev/nvme0n1", "confirmed_destroy_windows": False,
        "recovery_key_confirmed": False, "extras": ["multimedia"],
    }
    nothing = oboro_install.Picks("/dev/nvme0n1", erase)
    assert "extras" not in oboro_install.request_for(nothing, set(), EXTRAS)
    assert oboro_install.request_for(nothing, set(), EXTRAS)["confirmed_erase_of"] is None


def test_every_blocker_and_warning_diskguard_can_raise_reads_as_a_sentence():
    # The codes the policy raises that the user is meant to act on have a text
    # of their own; the rest keep the capitals of device paths and of "EFI".
    assert "EFI system partition" in oboro_install.explain("windows-boot-at-risk: /dev/sda holds an ESP")
    assert "unmounted" in oboro_install.explain("target-mounted: /dev/sdb is mounted at /run/media/x")
    assert oboro_install.explain("target-in-use: /dev/sdA is the live medium") == "/dev/sdA is the live medium"
    assert oboro_install.explain("table-not-gpt: /dev/NVMe0n1 uses a dos table") == "/dev/NVMe0n1 uses a dos table"
    assert oboro_install.explain("something-new: it did not work") == "It did not work"
