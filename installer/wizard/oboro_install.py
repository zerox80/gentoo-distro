#!/usr/bin/env python3
"""Disk wizard of the Oboro OS installer.

Its pages: which disk, how to use it, optional software, and the
confirmations the choices need. It writes nothing to any disk. Its only output is the request file that
the installer's disk job later reads, checks again and carries out.

Runs as root (it has to read partition tables), started by
/usr/libexec/oboro-installer/session. Exit status 0 means a request was
written; anything else means the user closed the window. With
--already-running it only tells the user that an installation is under way.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time
from dataclasses import dataclass, replace
from types import SimpleNamespace

sys.path.insert(0, "/usr/lib/oboro-installer")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from pathlib import Path  # noqa: E402

from diskguard import evaluate, scan  # noqa: E402
from oboro_installer import choices, engine, hardware  # noqa: E402

# Short, friendly versions of diskguard's blockers and warnings.
EXPLANATIONS = {
    "bitlocker-present": "Keep your BitLocker recovery key within reach. Windows asks for it "
                         "when firmware settings such as Secure Boot are changed.",
    "bitlocker-no-chainload": "Windows will not appear in the Oboro OS boot menu, because "
                              "BitLocker only unlocks when the firmware starts Windows directly. "
                              "Start Windows from your computer's boot menu.",
    "bitlocker-key-unconfirmed": "Confirm that you have the BitLocker recovery key.",
    "erase-not-confirmed": "Confirm that this disk may be erased.",
    "windows-would-be-destroyed": "Confirm that Windows on this disk may be deleted.",
    "windows-boot-at-risk": "A Windows on another disk may start from the EFI system partition of "
                            "this disk. Erasing this disk can stop that Windows from starting; "
                            "confirm that this is all right.",
    "target-mounted": "The desktop has mounted this disk. It is unmounted before anything is written.",
    "bios-dualboot-unsupported": "Installing next to Windows is not possible on this "
                                 "computer's legacy BIOS.",
}

# A click this soon after a page was shown is the second half of a double click
# on the button of the page before, not a decision of the user.
SETTLE_SECONDS = 0.4


def log(message: str) -> None:
    """To stderr, which the session script keeps in /run/oboro-installer/wizard.log."""
    print(f"wizard: {message}", file=sys.stderr, flush=True)


def tag_of(page) -> str | None:
    return page.get_tag() if page is not None else None


def explain(message: str) -> str:
    code = message.split(":", 1)[0]
    text = message.split(":", 1)[-1].strip()
    # Only the first letter: str.capitalize() would lower-case device paths.
    return EXPLANATIONS.get(code, text[:1].upper() + text[1:])


def escape(text: str) -> str:
    return GLib.markup_escape_text(text)


@dataclass(frozen=True)
class Picks:
    """What has been chosen so far. Each page passes its own copy on to the
    next, so a page that is left again takes its choices with it."""
    disk_path: str | None = None
    choice: choices.Choice | None = None
    extras: frozenset[str] = frozenset()


def request_for(picks: Picks, ticked: set[str], offered: list) -> dict:
    extras = [extra.key for extra in offered if extra.key in picks.extras]
    return choices.build_request(picks.disk_path, picks.choice, ticked, extras)


class Wizard:
    """Pages are never shared. Every visit to a page builds a new one that
    keeps its own widgets and its own state, and what was chosen travels
    forward in a Picks. Going back returns to a page exactly as it was left;
    the pages after it are gone and are built again, unticked, when the user
    goes forward once more."""

    def __init__(self, loop: GLib.MainLoop):
        self.loop = loop
        self.status = 1
        self.inventory = scan()
        self.firmware = engine.detect_firmware()
        self.offered = self.detect_extras()
        self.page_numbers = itertools.count(1)
        self.shown_at = time.monotonic()

        self.window = Adw.Window(title="Install Oboro OS", default_width=780, default_height=660)
        self.window.connect("close-request", self.on_close)
        # No sliding: a page is on screen or gone, never half way, so that what
        # the user sees and what the code believes cannot drift apart on a
        # slow machine.
        self.navigation = Adw.NavigationView(animate_transitions=False)
        self.navigation.connect("pushed", lambda view: log(f"on {tag_of(view.get_visible_page())}"))
        self.navigation.connect("popped", lambda view, page: log(
            f"left {tag_of(page)}, back on {tag_of(view.get_visible_page())}"))
        self.window.set_content(self.navigation)
        self.navigation.add(self.disk_page())
        self.window.present()

    @staticmethod
    def detect_extras() -> list:
        """Optional software on this medium, and the driver this machine's
        graphics card can use. OBORO_FAKE_SYSFS points the detection at a
        made-up /sys, for showing this page on a machine without the hardware."""
        manifest = engine.load_extras_manifest()
        if not manifest:
            return []
        sysfs = Path(os.environ.get("OBORO_FAKE_SYSFS", "/sys"))
        supported = hardware.load_supported(engine.EXTRAS_SOURCE / "nvidia-supported-gpus.json")
        driver = hardware.nvidia_offer(hardware.pci_devices(sysfs), supported, set(manifest))
        return choices.extras_for(manifest, driver)

    # --- scaffolding ---------------------------------------------------------

    def on_close(self, *_args) -> bool:
        self.loop.quit()
        return False

    def make_page(self, title: str, tag: str, groups: list, button: str, on_next):
        """``on_next`` returns the page to go to, or None when the button does
        something else than going to another page."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24,
                      margin_top=24, margin_bottom=24, margin_start=12, margin_end=12)
        for group in groups:
            box.append(group)
        clamp = Adw.Clamp(maximum_size=680, child=box)
        scrolled = Gtk.ScrolledWindow(vexpand=True, child=clamp)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        view = Adw.ToolbarView(content=scrolled)
        view.add_top_bar(Adw.HeaderBar())
        # The view refuses a page whose tag is still in use, and a page that
        # was just popped can still hold its tag. Every page gets its own.
        page = Adw.NavigationPage(title=title, tag=f"{tag}-{next(self.page_numbers)}", child=view)

        next_button = Gtk.Button(label=button)
        next_button.add_css_class("suggested-action")
        next_button.connect("clicked", lambda _b: self.advance(page, on_next))
        bar = Gtk.ActionBar()
        bar.pack_end(next_button)
        view.add_bottom_bar(bar)
        return page, next_button

    def advance(self, page, on_next) -> None:
        """The button of ``page`` was pressed. Only the page on screen may go
        on, and not right after another page appeared: a double click would
        otherwise push the next page twice, or press the new page's button
        (it sits in the same place) before anybody has seen that page."""
        if self.navigation.get_visible_page() is not page:
            log(f"ignored a click on {tag_of(page)}, which is not on screen")
            return
        if time.monotonic() - self.shown_at < SETTLE_SECONDS:
            log(f"ignored a click on {tag_of(page)} right after it appeared")
            return
        target = on_next()
        if target is not None:
            self.navigation.push(target)
            self.shown_at = time.monotonic()

    @staticmethod
    def radio_row(title: str, subtitle: str, group: Gtk.CheckButton | None):
        radio = Gtk.CheckButton(valign=Gtk.Align.CENTER)
        if group is not None:
            radio.set_group(group)
        row = Adw.ActionRow(title=escape(title), subtitle=escape(subtitle))
        row.add_prefix(radio)
        row.set_activatable_widget(radio)
        return row, radio

    # --- page 1: which disk --------------------------------------------------

    def disk_page(self):
        group = Adw.PreferencesGroup(
            title="Where should Oboro OS be installed?",
            description="Nothing is changed until you have confirmed everything on the last page.",
        )
        step = SimpleNamespace(disk_path=None, button=None)
        first = None
        any_selectable = False
        for disk in self.inventory.disks:
            row, radio = self.radio_row(choices.disk_name(disk), choices.disk_summary(disk), first)
            first = first or radio
            if choices.selectable(disk):
                any_selectable = True
                radio.connect("toggled", self.on_disk_toggled, step, disk.path)
            else:
                row.set_sensitive(False)
            group.add(row)
        if not any_selectable:
            group.set_description("No disk was found that Oboro OS can be installed to.")
        page, step.button = self.make_page("Disk", "disk", [group], "Next",
                                           lambda: self.choice_page(Picks(disk_path=step.disk_path)))
        step.button.set_sensitive(False)
        return page

    @staticmethod
    def on_disk_toggled(radio: Gtk.CheckButton, step, path: str) -> None:
        if radio.get_active():
            step.disk_path = path
            step.button.set_sensitive(True)

    # --- page 2: how to use it -----------------------------------------------

    def choice_page(self, picks: Picks):
        free = 0
        if os.geteuid() == 0:
            free = engine.largest_free_bytes(picks.disk_path)
        options = choices.choices_for(self.inventory, picks.disk_path, self.firmware, free)

        disk = self.inventory.disk(picks.disk_path)
        # The description is markup; a disk model may contain & or <.
        group = Adw.PreferencesGroup(title="How should this disk be used?",
                                     description=escape(choices.disk_name(disk)))
        step = SimpleNamespace(choice=None, button=None)
        first = None
        for option in options:
            row, radio = self.radio_row(option.title, option.detail, first)
            first = first or radio
            radio.connect("toggled", self.on_choice_toggled, step, option)
            group.add(row)
        page, step.button = self.make_page(
            "Method", "method", [group], "Next",
            lambda: self.page_after_choice(replace(picks, choice=step.choice)))
        step.button.set_sensitive(False)
        if len(options) == 1:
            first.set_active(True)
        return page

    @staticmethod
    def on_choice_toggled(radio: Gtk.CheckButton, step, option: choices.Choice) -> None:
        if radio.get_active():
            step.choice = option
            step.button.set_sensitive(True)

    def page_after_choice(self, picks: Picks):
        return self.extras_page(picks) if self.offered else self.confirm_page(picks)

    # --- page 3: optional software -------------------------------------------

    def extras_page(self, picks: Picks):
        group = Adw.PreferencesGroup(
            title="Additional software",
            description="Installed from this medium, without an internet connection. "
                        "These components are not open source or are covered by patents.",
        )
        step = SimpleNamespace(extras=set())
        for extra in self.offered:
            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            check.connect("toggled", self.on_extra_toggled, step, extra.key)
            row = Adw.ActionRow(title=escape(extra.title), subtitle=escape(extra.detail))
            row.set_subtitle_lines(0)
            row.add_prefix(check)
            row.set_activatable_widget(check)
            group.add(row)
            check.set_active(extra.preselected)
        page, _button = self.make_page(
            "Software", "software", [group], "Next",
            lambda: self.confirm_page(replace(picks, extras=frozenset(step.extras))))
        return page

    @staticmethod
    def on_extra_toggled(check: Gtk.CheckButton, step, key: str) -> None:
        (step.extras.add if check.get_active() else step.extras.discard)(key)

    # --- last page: confirmations ----------------------------------------------

    def confirm_page(self, picks: Picks):
        # Nothing is ticked on a new page, however often the user came here.
        step = SimpleNamespace(picks=picks, ticked=set(), notes=None, note_rows=[], button=None)
        groups = []

        kept = Adw.PreferencesGroup(title="What stays untouched")
        lines = choices.untouched(self.inventory, picks.disk_path, picks.choice)
        for line in lines or ["There is no other disk in this computer."]:
            kept.add(Adw.ActionRow(title=escape(line)))
        groups.append(kept)

        picked = [extra for extra in self.offered if extra.key in picks.extras]
        if picked:
            software = Adw.PreferencesGroup(title="Additional software")
            for extra in picked:
                software.add(Adw.ActionRow(title=escape(extra.title)))
            groups.append(software)

        needed = choices.confirmations_for(self.inventory, picks.disk_path, picks.choice)
        if needed:
            confirm = Adw.PreferencesGroup(title="Please confirm")
            for item in needed:
                check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
                check.connect("toggled", self.on_confirm_toggled, step, item.key)
                row = Adw.ActionRow(title=escape(item.text))
                row.add_prefix(check)
                row.set_activatable_widget(check)
                confirm.add(row)
            groups.append(confirm)

        step.notes = Adw.PreferencesGroup(title="Good to know")
        groups.append(step.notes)

        page, step.button = self.make_page("Confirm", "confirm", groups, "Continue",
                                           lambda: self.on_confirm_next(step))
        self.refresh_verdict(step)
        return page

    def on_confirm_toggled(self, check: Gtk.CheckButton, step, key: str) -> None:
        (step.ticked.add if check.get_active() else step.ticked.discard)(key)
        self.refresh_verdict(step)

    def refresh_verdict(self, step) -> None:
        raw = request_for(step.picks, step.ticked, self.offered)
        verdict = evaluate(self.inventory, engine.request_from_raw(raw, self.firmware))
        needed = {c.key for c in choices.confirmations_for(self.inventory, step.picks.disk_path,
                                                           step.picks.choice)}
        for row in step.note_rows:
            step.notes.remove(row)
        step.note_rows = []
        for message in list(verdict.blockers) + list(verdict.warnings):
            row = Adw.ActionRow(title=escape(explain(message)))
            row.set_title_lines(0)
            if message in verdict.blockers:
                row.add_css_class("error")
            step.notes.add(row)
            step.note_rows.append(row)
        step.notes.set_visible(bool(step.note_rows))
        step.button.set_sensitive(verdict.allowed and needed <= step.ticked)

    def on_confirm_next(self, step) -> None:
        raw = request_for(step.picks, step.ticked, self.offered)
        if not evaluate(self.inventory, engine.request_from_raw(raw, self.firmware)).allowed:
            return
        # The drive that was confirmed, not only its name: see InstallRequest.
        chosen = self.inventory.disk(step.picks.disk_path)
        if chosen is not None:
            raw["target_identity"] = chosen.identity
        engine.STATE_DIR.mkdir(parents=True, exist_ok=True)
        engine.REQUEST_FILE.write_text(json.dumps(raw, indent=2) + "\n")
        self.status = 0
        self.window.close()


def show_already_running(loop: GLib.MainLoop) -> Adw.Window:
    """Shown instead of the wizard when the session script finds another
    installer session running."""
    window = Adw.Window(title="Install Oboro OS", default_width=480, default_height=360)
    window.connect("close-request", lambda *_args: loop.quit() or False)
    close = Gtk.Button(label="Close", halign=Gtk.Align.CENTER)
    close.add_css_class("pill")
    close.connect("clicked", lambda _b: window.close())
    status = Adw.StatusPage(
        icon_name="system-software-install",
        title="The installer is already running",
        description="An installation is under way in another window. A second installer "
                    "would interfere with it, so none was started. If you cannot find that "
                    "window, give it a few minutes; if nothing changes, restart the computer.",
        child=close,
    )
    view = Adw.ToolbarView(content=status)
    view.add_top_bar(Adw.HeaderBar())
    window.set_content(view)
    window.present()
    return window


def main(argv: list[str]) -> int:
    # Lets the shell match this window to the installer's launcher and icon.
    GLib.set_prgname("org.oboro.Installer")
    GLib.set_application_name("Install Oboro OS")
    Adw.init()
    Gtk.Window.set_default_icon_name("system-software-install")
    loop = GLib.MainLoop()
    if "--already-running" in argv[1:]:
        show_already_running(loop)
        loop.run()
        return 0
    wizard = Wizard(loop)
    loop.run()
    return wizard.status


if __name__ == "__main__":
    sys.exit(main(sys.argv))
