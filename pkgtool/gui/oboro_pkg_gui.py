#!/usr/bin/env python3
"""Package Installer: the window that opens for a .deb or .rpm file.

It shows what the package is and whether it can be installed here, and why
not if it cannot. Looking at a package needs no special rights and changes
nothing. Installing and removing go through a helper that pkexec starts after
asking for an administrator's password.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

HELPER = "/usr/libexec/oboro-pkg/helper"
KINDS = {"deb": "Debian package (.deb)", "rpm": "RPM package (.rpm)"}


def escape(text: str) -> str:
    return GLib.markup_escape_text(text or "")


def size_text(size: int) -> str:
    value = float(size)
    for unit in ("bytes", "kB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit in ("bytes", "kB") else f"{value:.1f} {unit}"
        value /= 1024
    return ""


def last_json(text: str) -> dict:
    """The tool prints one JSON object per line; the last one is the result.
    Anything else on a line (a warning, a quoted string) is not an answer."""
    for line in reversed(text.strip().splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return {}


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, path: str | None):
        super().__init__(application=app, title="Package Installer",
                         default_width=700, default_height=680)
        self.path = path
        self.analysis: dict = {}

        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24,
                            margin_top=24, margin_bottom=24, margin_start=12, margin_end=12)
        scrolled = Gtk.ScrolledWindow(vexpand=True, child=Adw.Clamp(maximum_size=620, child=self.body))
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.status = Gtk.Label(xalign=0, wrap=True, hexpand=True)
        self.spinner = Gtk.Spinner()
        self.remove_button = Gtk.Button(label="Remove", visible=False)
        self.remove_button.add_css_class("destructive-action")
        self.remove_button.connect("clicked", self.on_remove)
        self.install_button = Gtk.Button(label="Install", visible=False)
        self.install_button.add_css_class("suggested-action")
        self.install_button.connect("clicked", self.on_install)
        bar = Gtk.ActionBar()
        bar.pack_start(self.spinner)
        bar.pack_start(self.status)
        bar.pack_end(self.install_button)
        bar.pack_end(self.remove_button)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(scrolled)
        content.append(bar)
        view = Adw.ToolbarView(content=content)
        view.add_top_bar(Adw.HeaderBar())
        self.set_content(view)

        if path:
            self.message("Looking at the package…", busy=True)
            self.run([sys.executable, "-m", "oboro_pkg", "analyze", path], self.on_analyzed,
                     env={"PYTHONPATH": "/usr/lib/oboro-pkg"})
        else:
            self.show_installed()

    # --- running the tool ------------------------------------------------------

    def run(self, argv: list[str], done, env: dict | None = None) -> None:
        launcher = Gio.SubprocessLauncher.new(
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
        for key, value in (env or {}).items():
            launcher.setenv(key, value, True)
        try:
            process = launcher.spawnv(argv)
        except GLib.Error as exc:
            done({"error": exc.message})
            return
        process.communicate_utf8_async(None, None, lambda p, result: self._finished(p, result, done))

    def _finished(self, process, result, done) -> None:
        try:
            _ok, output, _ = process.communicate_utf8_finish(result)
        except GLib.Error as exc:
            done({"error": exc.message})
            return
        data = last_json(output or "")
        if not data and not process.get_successful():
            # pkexec says nothing when the password dialog is dismissed.
            data = {"error": "Not authorised." if process.get_exit_status() in (126, 127)
                    else (output or "").strip()[-300:] or "It did not work."}
        done(data)

    def message(self, text: str, busy: bool = False, error: bool = False) -> None:
        self.status.set_label(text)
        (self.status.add_css_class if error else self.status.remove_css_class)("error")
        self.spinner.set_visible(busy)
        self.spinner.set_spinning(busy)

    def clear(self) -> None:
        while (child := self.body.get_first_child()) is not None:
            self.body.remove(child)

    @staticmethod
    def row(title: str, subtitle: str = "", icon: str | None = None, css: str | None = None):
        row = Adw.ActionRow(title=escape(title), subtitle=escape(subtitle))
        row.set_subtitle_lines(0)
        row.set_title_lines(0)
        if icon:
            image = Gtk.Image.new_from_icon_name(icon)
            if css:
                image.add_css_class(css)
            row.add_prefix(image)
        return row

    # --- one package -----------------------------------------------------------

    def on_analyzed(self, data: dict) -> None:
        self.analysis = data
        self.clear()
        if "error" in data and "name" not in data:
            self.body.append(Adw.StatusPage(icon_name="dialog-warning-symbolic",
                                            title="This file cannot be read",
                                            description=escape(data["error"])))
            self.message("")
            return

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        icon = Gtk.Image.new_from_icon_name("package-x-generic")
        icon.set_pixel_size(64)
        title = Gtk.Label(label=f"{data['name']} {data['version']}", wrap=True,
                          justify=Gtk.Justification.CENTER)
        title.add_css_class("title-1")
        summary = Gtk.Label(label=data.get("summary", ""), wrap=True, justify=Gtk.Justification.CENTER)
        summary.add_css_class("dim-label")
        for widget in (icon, title, summary):
            header.append(widget)
        self.body.append(header)

        about = Adw.PreferencesGroup(title="This package")
        about.add(self.row("File", Path(data["path"]).name))
        about.add(self.row("Kind", KINDS.get(data["kind"], data["kind"])))
        if data.get("files"):
            about.add(self.row("Contents", f"{data['files']} files, {size_text(data['size'])}"))
        if data.get("homepage"):
            about.add(self.row("From", data["homepage"]))
        self.body.append(about)

        check = Adw.PreferencesGroup(title="Can it be installed here?")
        ok, bad = ("object-select-symbolic", "success"), ("dialog-warning-symbolic", "error")
        if data["installable"]:
            check.add(self.row("Yes", "It fits this system: it replaces no existing file and "
                                      "finds every library it needs.", *ok))
        for problem in data.get("problems", []):
            check.add(self.row("No", problem, *bad))
        for note in data.get("notes", []):
            check.add(self.row(note, "", "dialog-information-symbolic"))
        self.body.append(check)

        caution = Gtk.Label(wrap=True, xalign=0,
                            label="Oboro OS has not checked this software and cannot update it. "
                                  "Install it only if you trust where the file came from. "
                                  "It is installed as a normal package and can be removed here again.")
        caution.add_css_class("dim-label")
        self.body.append(caution)

        installed = data.get("installed_version")
        self.remove_button.set_visible(bool(installed))
        self.install_button.set_visible(True)
        self.install_button.set_sensitive(bool(data["installable"]))
        self.install_button.set_label("Install this version" if installed else "Install")
        self.message(f"Version {installed} is installed." if installed else "")

    def busy(self, text: str) -> None:
        self.install_button.set_sensitive(False)
        self.remove_button.set_sensitive(False)
        self.message(text, busy=True)

    def on_install(self, _button) -> None:
        self.busy("Installing…")
        self.run(["pkexec", HELPER, "install", self.path], self.on_installed)

    def on_installed(self, data: dict) -> None:
        self.remove_button.set_sensitive(True)
        if "installed" in data:
            menu = bool(data["installed"].get("desktop_files"))
            self.message("Installed. " + ("You find it in the application menu." if menu else
                                          "Start it from a terminal."))
            self.remove_button.set_visible(True)
            self.install_button.set_visible(False)
            self.analysis["installed_version"] = data["installed"]["version"]
        else:
            self.install_button.set_sensitive(bool(self.analysis.get("installable")))
            self.message(data.get("error", "The installation did not work."), error=True)

    def on_remove(self, _button, name: str | None = None) -> None:
        self.busy("Removing…")
        self.run(["pkexec", HELPER, "remove", name or self.analysis["name"]],
                 self.on_removed if name is None else lambda data: self.show_installed(data))

    def on_removed(self, data: dict) -> None:
        if "removed" in data:
            self.message("Removed.")
            self.remove_button.set_visible(False)
            self.install_button.set_visible(True)
            self.install_button.set_label("Install")
            self.install_button.set_sensitive(bool(self.analysis.get("installable")))
        else:
            self.remove_button.set_sensitive(True)
            self.message(data.get("error", "It could not be removed."), error=True)

    # --- without a file: what is installed -------------------------------------

    def show_installed(self, result: dict | None = None) -> None:
        self.clear()
        self.install_button.set_visible(False)
        self.remove_button.set_visible(False)
        error = (result or {}).get("error")
        self.message(error or "", error=bool(error))
        try:
            sys.path.insert(0, "/usr/lib/oboro-pkg")
            from oboro_pkg import manage
            packages = manage.installed()
        except Exception:  # noqa: BLE001 - an empty list is the right fallback
            packages = []
        if not packages:
            self.body.append(Adw.StatusPage(
                icon_name="package-x-generic", title="Nothing installed from files",
                description="Open a .deb or .rpm file to install it."))
            return
        group = Adw.PreferencesGroup(title="Installed from .deb and .rpm files")
        for package in packages:
            row = self.row(f"{package['name']} {package['version']}", package["description"])
            button = Gtk.Button(label="Remove", valign=Gtk.Align.CENTER)
            button.connect("clicked", self.on_remove, package["name"])
            row.add_suffix(button)
            group.add(row)
        self.body.append(group)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.oboro.PackageInstaller",
                         flags=Gio.ApplicationFlags.HANDLES_OPEN | Gio.ApplicationFlags.NON_UNIQUE)

    def do_activate(self):
        Window(self, None).present()

    def do_open(self, files, _count, _hint):
        for file in files:
            Window(self, file.get_path()).present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
