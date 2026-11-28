#!/usr/bin/env python3
"""Disk wizard of the Oboro OS installer.

Its pages: which disk, how to use it, optional software, and the
confirmations the choices need. It writes nothing to any disk. Its only output is the request file that
the installer's disk job later reads, checks again and carries out.

Runs as root (it has to read partition tables), started by
/usr/libexec/oboro-installer/session. Exit status 0 means a request was
written; anything else means the user closed the window.
"""
from __future__ import annotations

import json
import os
import sys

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
    "bios-dualboot-unsupported": "Installing next to Windows is not possible on this "
                                 "computer's legacy BIOS.",
}


def explain(message: str) -> str:
    code = message.split(":", 1)[0]
    return EXPLANATIONS.get(code, message.split(":", 1)[-1].strip().capitalize())


def escape(text: str) -> str:
    return GLib.markup_escape_text(text)


class Wizard:
    def __init__(self, loop: GLib.MainLoop):
        self.loop = loop
        self.status = 1
        self.inventory = scan()
        self.firmware = engine.detect_firmware()
        self.disk_path: str | None = None
        self.choice: choices.Choice | None = None
        self.ticked: set[str] = set()
        self.extras: set[str] = set()
        self.offered = self.detect_extras()

        self.window = Adw.Window(title="Install Oboro OS", default_width=780, default_height=660)
        self.window.connect("close-request", self.on_close)
        self.navigation = Adw.NavigationView()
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
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24,
                      margin_top=24, margin_bottom=24, margin_start=12, margin_end=12)
        for group in groups:
            box.append(group)
        clamp = Adw.Clamp(maximum_size=680, child=box)
        scrolled = Gtk.ScrolledWindow(vexpand=True, child=clamp)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        next_button = Gtk.Button(label=button)
        next_button.add_css_class("suggested-action")
        next_button.connect("clicked", on_next)
        bar = Gtk.ActionBar()
        bar.pack_end(next_button)

        view = Adw.ToolbarView(content=scrolled)
        view.add_top_bar(Adw.HeaderBar())
        view.add_bottom_bar(bar)
        return Adw.NavigationPage(title=title, tag=tag, child=view), next_button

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
        first = None
        any_selectable = False
        self.disk_button = None
        for disk in self.inventory.disks:
            row, radio = self.radio_row(choices.disk_name(disk), choices.disk_summary(disk), first)
            first = first or radio
            if choices.selectable(disk):
                any_selectable = True
                radio.connect("toggled", self.on_disk_toggled, disk.path)
            else:
                row.set_sensitive(False)
            group.add(row)
        if not any_selectable:
            group.set_description("No disk was found that Oboro OS can be installed to.")
        page, self.disk_button = self.make_page("Disk", "disk", [group], "Next", self.on_disk_next)
        self.disk_button.set_sensitive(False)
        return page

    def on_disk_toggled(self, radio: Gtk.CheckButton, path: str) -> None:
        if radio.get_active():
            self.disk_path = path
            self.disk_button.set_sensitive(True)

    def on_disk_next(self, _button) -> None:
        free = 0
        if os.geteuid() == 0:
            free = engine.largest_free_bytes(self.disk_path)
        self.options = choices.choices_for(self.inventory, self.disk_path, self.firmware, free)
        self.navigation.push(self.choice_page())

    # --- page 2: how to use it -----------------------------------------------

    def choice_page(self):
        disk = self.inventory.disk(self.disk_path)
        group = Adw.PreferencesGroup(title="How should this disk be used?",
                                     description=choices.disk_name(disk))
        self.choice = None
        first = None
        for option in self.options:
            row, radio = self.radio_row(option.title, option.detail, first)
            first = first or radio
            radio.connect("toggled", self.on_choice_toggled, option)
            group.add(row)
        page, self.choice_button = self.make_page("Method", "method", [group], "Next",
                                                  self.on_choice_next)
        self.choice_button.set_sensitive(False)
        if len(self.options) == 1:
            first.set_active(True)
        return page

    def on_choice_toggled(self, radio: Gtk.CheckButton, option: choices.Choice) -> None:
        if radio.get_active():
            self.choice = option
            self.choice_button.set_sensitive(True)

    def on_choice_next(self, _button) -> None:
        self.navigation.push(self.extras_page() if self.offered else self.confirm_page())

    # --- page 3: optional software -------------------------------------------

    def extras_page(self):
        group = Adw.PreferencesGroup(
            title="Additional software",
            description="Installed from this medium, without an internet connection. "
                        "These components are not open source or are covered by patents.",
        )
        self.extras = set()
        for extra in self.offered:
            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            check.connect("toggled", self.on_extra_toggled, extra.key)
            row = Adw.ActionRow(title=escape(extra.title), subtitle=escape(extra.detail))
            row.set_subtitle_lines(0)
            row.add_prefix(check)
            row.set_activatable_widget(check)
            group.add(row)
            check.set_active(extra.preselected)
        page, _button = self.make_page("Software", "software", [group], "Next",
                                       lambda _b: self.navigation.push(self.confirm_page()))
        return page

    def on_extra_toggled(self, check: Gtk.CheckButton, key: str) -> None:
        (self.extras.add if check.get_active() else self.extras.discard)(key)

    # --- last page: confirmations ----------------------------------------------

    def confirm_page(self):
        self.ticked = set()
        groups = []

        kept = Adw.PreferencesGroup(title="What stays untouched")
        lines = choices.untouched(self.inventory, self.disk_path, self.choice)
        for line in lines or ["There is no other disk in this computer."]:
            kept.add(Adw.ActionRow(title=escape(line)))
        groups.append(kept)

        picked = [extra for extra in self.offered if extra.key in self.extras]
        if picked:
            software = Adw.PreferencesGroup(title="Additional software")
            for extra in picked:
                software.add(Adw.ActionRow(title=escape(extra.title)))
            groups.append(software)

        needed = choices.confirmations_for(self.inventory, self.disk_path, self.choice)
        if needed:
            confirm = Adw.PreferencesGroup(title="Please confirm")
            for item in needed:
                check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
                check.connect("toggled", self.on_confirm_toggled, item.key)
                row = Adw.ActionRow(title=escape(item.text))
                row.add_prefix(check)
                row.set_activatable_widget(check)
                confirm.add(row)
            groups.append(confirm)

        self.notes = Adw.PreferencesGroup(title="Good to know")
        self.note_rows: list = []
        groups.append(self.notes)

        page, self.confirm_button = self.make_page("Confirm", "confirm", groups, "Continue",
                                                   self.on_confirm_next)
        self.refresh_verdict()
        return page

    def on_confirm_toggled(self, check: Gtk.CheckButton, key: str) -> None:
        (self.ticked.add if check.get_active() else self.ticked.discard)(key)
        self.refresh_verdict()

    def current_request(self) -> dict:
        extras = [extra.key for extra in self.offered if extra.key in self.extras]
        return choices.build_request(self.disk_path, self.choice, self.ticked, extras)

    def refresh_verdict(self) -> None:
        raw = self.current_request()
        verdict = evaluate(self.inventory, engine.request_from_raw(raw, self.firmware))
        needed = {c.key for c in choices.confirmations_for(self.inventory, self.disk_path, self.choice)}
        for row in self.note_rows:
            self.notes.remove(row)
        self.note_rows = []
        for message in list(verdict.blockers) + list(verdict.warnings):
            row = Adw.ActionRow(title=escape(explain(message)))
            row.set_title_lines(0)
            if message in verdict.blockers:
                row.add_css_class("error")
            self.notes.add(row)
            self.note_rows.append(row)
        self.notes.set_visible(bool(self.note_rows))
        self.confirm_button.set_sensitive(verdict.allowed and needed <= self.ticked)

    def on_confirm_next(self, _button) -> None:
        raw = self.current_request()
        if not evaluate(self.inventory, engine.request_from_raw(raw, self.firmware)).allowed:
            return
        engine.STATE_DIR.mkdir(parents=True, exist_ok=True)
        engine.REQUEST_FILE.write_text(json.dumps(raw, indent=2) + "\n")
        self.status = 0
        self.window.close()


def main() -> int:
    # Lets the shell match this window to the installer's launcher and icon.
    GLib.set_prgname("org.oboro.Installer")
    GLib.set_application_name("Install Oboro OS")
    Adw.init()
    Gtk.Window.set_default_icon_name("system-software-install")
    loop = GLib.MainLoop()
    wizard = Wizard(loop)
    loop.run()
    return wizard.status


if __name__ == "__main__":
    sys.exit(main())
