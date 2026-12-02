#!/usr/bin/env python3
"""Package Installer: the window that opens for a .deb or .rpm file.

It shows what the package is, where the file came from, and the two ways it
can be installed: directly on Oboro OS, or in a compatibility environment.
Looking at a package needs no special rights and changes nothing. Installing
directly goes through a helper that pkexec starts after asking for an
administrator's password; an environment belongs to the user and needs none.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

HELPER = "/usr/libexec/oboro-pkg/helper"
LIBRARY = "/usr/lib/oboro-pkg"
KINDS = {"deb": "Debian package (.deb)", "rpm": "RPM package (.rpm)"}
OK = ("object-select-symbolic", "success")
BAD = ("dialog-warning-symbolic", "error")
INFO = ("dialog-information-symbolic", None)


def escape(text: str) -> str:
    return GLib.markup_escape_text(text or "")


def size_text(size: int) -> str:
    value = float(size)
    for unit in ("bytes", "kB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit in ("bytes", "kB") else f"{value:.1f} {unit}"
        value /= 1024
    return ""


def read_line(line: str):
    """One line from the tool: a dictionary if it is one, else None."""
    try:
        value = json.loads(line)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def tool(*arguments: str) -> list[str]:
    return [sys.executable, "-m", "oboro_pkg", *arguments]


# Length of a checksum in hexadecimal digits -> how it was computed.
CHECKSUM_LENGTHS = {32: "md5", 40: "sha1", 64: "sha256", 128: "sha512"}


def compare_checksum(pasted: str, checksums: dict | None) -> dict:
    """A checksum copied from the publisher's site against the checksums of
    the file as it was looked at (``checksums`` of the analysis).

    Never against the file read again: it may lie in a folder of another
    user's, who could show the publisher's file to this comparison and
    another one to the analysis and to the installation. The installation is
    tied to the same reading by the analysis's SHA-256. Without that kind of
    checksum in the analysis there is no answer, and no installing."""
    for candidate in re.findall(r"[0-9a-fA-F]+", pasted):
        algorithm = CHECKSUM_LENGTHS.get(len(candidate))
        if algorithm:
            known = (checksums or {}).get(algorithm)
            if not isinstance(known, str) or len(known) != len(candidate):
                return {"error": "The file's checksum of that kind is not known."}
            return {"algorithm": algorithm, "matches": known.lower() == candidate.lower()}
    return {"algorithm": None, "matches": None}


class ChecksumGate:
    """Whether installing may go on, as far as a pasted checksum is concerned.

    Whoever pastes the publisher's checksum has said they want the file
    checked, so the install buttons stay off from the first character until
    the comparison of exactly that text has come back and says the file
    matches. An answer belongs to the text that was compared: after the field
    has changed, the old answer is gone, and a late one for other text is
    ignored. An empty field asks for nothing. No GTK in here."""

    def __init__(self) -> None:
        self.text = ""                         # what the field holds now, without outer spaces
        self.pending: set[str] = set()         # texts sent for comparison, no answer yet
        self.answer: dict | None = None        # the answer for ``text``, once it is here

    def edited(self, text: str) -> None:
        """The field changed, for whatever reason."""
        text = text.strip()
        if text != self.text:               # a space at the end is not another checksum
            self.answer = None
        self.text = text

    def apply(self) -> str | None:
        """The comparison was asked for. The text to compare, or None if the
        field is empty."""
        if not self.text:
            return None
        self.pending.add(self.text)
        self.answer = None
        return self.text

    def answered(self, text: str, answer: dict) -> bool:
        """The comparison of ``text`` came back. True if the field still holds
        that text, so the answer is to be shown."""
        self.pending.discard(text)
        if text != self.text:
            return False
        self.answer = answer
        return True

    @property
    def state(self) -> str:
        """empty, unchecked, comparing, matches, differs, not-a-checksum or failed."""
        if not self.text:
            return "empty"
        if self.answer is None:
            return "comparing" if self.text in self.pending else "unchecked"
        if "matches" not in self.answer:
            return "failed"                     # the tool gave an error, not an answer
        if self.answer["matches"] is None:
            return "not-a-checksum"
        return "matches" if self.answer["matches"] else "differs"

    @property
    def blocks_install(self) -> bool:
        return self.state not in ("empty", "matches")


def verdict_text(state: str, answer: dict | None) -> tuple[tuple[str, str | None], str, str]:
    """(icon, title, text) for the row that says what became of the comparison."""
    name = ((answer or {}).get("algorithm") or "").upper().replace("SHA", "SHA-")
    if state == "unchecked":
        return INFO, "Not compared yet", \
            "Press Enter or the tick to compare. Installing stays off until the file matches."
    if state == "comparing":
        return INFO, "Comparing…", "Installing stays off until the file matches."
    if state == "failed":
        return BAD, "The file could not be compared", \
            f"{(answer or {}).get('error') or 'It did not work.'} Installing stays off."
    if state == "not-a-checksum":
        return INFO, "This is not a checksum", \
            "A checksum is 32, 40, 64 or 128 digits and the letters a to f. Installing stays off " \
            "until the file matches, or the field is empty."
    if state == "matches":
        return OK, "The file matches", f"This is exactly the file this {name} checksum describes."
    return BAD, "The file does not match", \
        f"This is not the file this {name} checksum describes. Do not install it; " \
        "download it again from its publisher."


def run_tool(argv: list[str], on_progress, done):
    """Start the tool and follow it without blocking the window. It prints one
    JSON object per line: progress while it works, and its answer last.
    ``on_progress(message, detail)`` is called for the former, ``done`` once
    with the answer, or with {"error": ...}. Returns the process, or None if
    it could not be started."""
    launcher = Gio.SubprocessLauncher.new(
        Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
    launcher.setenv("PYTHONPATH", LIBRARY, True)
    try:
        process = launcher.spawnv(argv)
    except GLib.Error as exc:
        done({"error": exc.message})
        return None
    lines = Gio.DataInputStream.new(process.get_stdout_pipe())
    seen = {"answer": {}, "other": [], "unreadable": 0}

    def finished(_process, result) -> None:
        try:
            process.wait_finish(result)
        except GLib.Error as exc:
            done({"error": exc.message})
            return
        data = seen["answer"]
        if not data and not process.get_successful():
            # pkexec says nothing when the password dialog is dismissed.
            status = process.get_exit_status() if process.get_if_exited() else -1
            data = {"error": "Not authorised." if status in (126, 127)
                    else " ".join(seen["other"])[-300:] or "It did not work."}
        done(data)

    def on_line(stream, result) -> None:
        try:
            # The _utf8 variant is the one that reports the end as None.
            text, _length = stream.read_line_finish_utf8(result)
        except GLib.Error:
            seen["unreadable"] += 1
            text = "" if seen["unreadable"] < 100 else None
        if text is None:
            process.wait_async(None, finished)
            return
        value = read_line(text)
        if value is None:
            seen["other"] = (seen["other"] + [text.strip()])[-4:]
        elif "progress" in value:
            on_progress(str(value["progress"]), str(value.get("detail", "")))
        else:
            seen["answer"] = value
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, on_line)

    lines.read_line_async(GLib.PRIORITY_DEFAULT, None, on_line)
    return process


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, path: str | None):
        super().__init__(application=app, title="Package Installer",
                         default_width=740, default_height=690)
        self.path = path
        self.analysis: dict = {}
        self.after_reload: tuple[str, bool] | None = None
        self.gate = ChecksumGate()
        self.working = False           # an installation, removal or look at the file is running
        self.changing = 0              # runs that change the system: installing, removing
        self.readers: set = set()      # processes that only look; they are not needed once the window is gone
        self.closed = False
        self.connect("close-request", self.on_close_request)

        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24,
                            margin_top=24, margin_bottom=24, margin_start=12, margin_end=12)
        scrolled = Gtk.ScrolledWindow(vexpand=True, child=Adw.Clamp(maximum_size=660, child=self.body))
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self.status = Gtk.Label(xalign=0, wrap=True)
        self.detail = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, visible=False)
        self.detail.add_css_class("dim-label")
        self.detail.add_css_class("caption")
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True, valign=Gtk.Align.CENTER)
        texts.append(self.status)
        texts.append(self.detail)
        self.spinner = Gtk.Spinner()
        self.remove_button = Gtk.Button(label="Remove", visible=False)
        self.remove_button.add_css_class("destructive-action")
        self.remove_button.connect("clicked", self.on_remove)
        self.install_button = Gtk.Button(label="Install", visible=False)
        self.install_button.connect("clicked", self.on_install)
        self.environment_button = Gtk.Button(label="Install in an environment", visible=False)
        self.environment_button.connect("clicked", self.on_install_in_environment)
        bar = Gtk.ActionBar()
        bar.pack_start(self.spinner)
        bar.pack_start(texts)
        bar.pack_end(self.install_button)
        bar.pack_end(self.environment_button)
        bar.pack_end(self.remove_button)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.append(scrolled)
        content.append(bar)
        view = Adw.ToolbarView(content=content)
        view.add_top_bar(Adw.HeaderBar())
        self.set_content(view)

        if path:
            self.reload()
        else:
            self.show_installed()

    # --- running the tool ------------------------------------------------------

    def run(self, argv: list[str], done, changes: bool = False) -> None:
        """Run the tool. ``changes`` says it installs or removes something."""
        if self.closed:
            return
        process = None
        self.changing += changes

        def finished(data: dict) -> None:
            self.changing -= changes
            self.readers.discard(process)
            done(data)

        process = run_tool(argv, lambda text, detail: self.message(text, busy=True, detail=detail), finished)
        if process is not None and not changes:
            self.readers.add(process)

    def on_close_request(self, _window) -> bool:
        """Returning True keeps the window open. Closing it does not stop an
        installation that has begun (the tool goes on without anyone reading
        it), but the result would not be seen, so ask first."""
        if self.changing and not self.closed:
            dialog = Adw.AlertDialog(
                heading="Still working",
                body="The installation or removal is not finished. If you close this window it goes "
                     "on in the background, but you will not be told how it ended. Setting up a "
                     "compatibility environment for the first time takes some minutes.")
            dialog.add_response("wait", "Keep Waiting")
            dialog.add_response("close", "Close Anyway")
            dialog.set_default_response("wait")
            dialog.set_close_response("wait")
            dialog.connect("response", self.on_close_answer)
            dialog.present(self)
            return True
        self.stop_readers()
        return False

    def on_close_answer(self, _dialog, answer: str) -> None:
        if answer == "close":
            self.stop_readers()
            self.close()

    def stop_readers(self) -> None:
        """The window is going: what only looks is not needed any more, what
        changes the system is left to finish."""
        self.closed = True
        for process in list(self.readers):
            process.force_exit()

    def message(self, text: str, busy: bool = False, error: bool = False, detail: str = "") -> None:
        self.status.set_label(text)
        (self.status.add_css_class if error else self.status.remove_css_class)("error")
        self.detail.set_label(detail)
        self.detail.set_visible(bool(detail))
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

    def reload(self, message: str = "", error: bool = False) -> None:
        """Look at the file (again). What the window shows always comes from
        the system, never from what the window believes it did."""
        self.after_reload = (message, error) if message else None
        self.working = True
        self.set_buttons_sensitive(False)
        self.message(message or "Looking at the package…", busy=True, error=error)
        self.run(tool("analyze", self.path), self.on_analyzed)

    def on_analyzed(self, data: dict) -> None:
        self.analysis = data
        self.working = False
        self.gate = ChecksumGate()
        self.clear()
        if "name" not in data:
            self.body.append(Adw.StatusPage(icon_name="dialog-warning-symbolic",
                                            title="This file cannot be read",
                                            description=escape(data.get("error", ""))))
            for button in (self.install_button, self.environment_button, self.remove_button):
                button.set_visible(False)
            self.message("")
            return
        environment = data.get("environment") or {}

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
            about.add(self.row("Website named in the package", data["homepage"]))
        self.body.append(about)

        self.body.append(self.origin_group(data))

        ways = Adw.PreferencesGroup(title="How it can be installed")
        if data["installable"]:
            ways.add(self.row("Directly on Oboro OS", "It fits this system: it replaces no existing "
                              "file and finds every library it needs.", *OK))
        for problem in data.get("problems", []):
            ways.add(self.row("Not directly on Oboro OS", problem, *BAD))
        label = environment.get("label", "")
        if environment.get("available"):
            ways.add(self.row(
                f"In a compatibility environment ({label})",
                f"It is installed into a small {label} system in your home folder, together with "
                f"everything it needs from {label.split()[0]}, and its setup scripts run there. "
                "It still appears among your applications. Setting the environment up the first "
                "time downloads a few hundred MB and takes some minutes.", *OK))
        elif environment.get("reason"):
            ways.add(self.row("Not in a compatibility environment", environment["reason"], *INFO))
        for note in data.get("notes", []):
            ways.add(self.row(note, "", *INFO))
        self.body.append(ways)

        caution = Gtk.Label(
            wrap=True, xalign=0,
            label="Oboro OS has not checked this software. Install it only if you trust where the "
                  "file came from. Installed directly, it is a normal package that can be removed "
                  "here again, but Oboro OS cannot update it. In a compatibility environment it is "
                  "updated every day together with the libraries it uses, if its publisher provides "
                  "updates; it can read and change your personal files like any program you start, "
                  "but not the system.")
        caution.add_css_class("dim-label")
        self.body.append(caution)

        direct, inside = data.get("installed_version"), environment.get("installed_version")
        self.install_button.set_visible(bool(data["installable"]))
        self.install_button.set_label("Install this version" if direct else "Install")
        self.environment_button.set_visible(bool(environment.get("available")))
        self.environment_button.set_label(
            "Install this version in the environment" if inside else "Install in an environment")
        # One button is the suggested one: the direct way whenever it is
        # possible, and neither once the package is installed.
        new = not (direct or inside)
        (self.install_button.add_css_class if new and data["installable"] else
         self.install_button.remove_css_class)("suggested-action")
        (self.environment_button.add_css_class if new and not data["installable"] else
         self.environment_button.remove_css_class)("suggested-action")
        self.remove_button.set_visible(bool(direct or inside))
        self.set_buttons_sensitive(True)

        if self.after_reload:
            self.message(*self.after_reload)
        elif direct:
            self.message(f"Version {direct} is installed.")
        elif inside:
            self.message(f"Version {inside} is installed in {label}.")
        else:
            self.message("")
        self.after_reload = None

    def origin_group(self, data: dict) -> Adw.PreferencesGroup:
        """Where the file came from, as far as that can be known."""
        group = Adw.PreferencesGroup(
            title="Where the file comes from",
            description="A package file carries no proof of who made it. If its publisher gives a "
                        "checksum, comparing it shows that the file arrived unchanged.")
        if data.get("origin"):
            group.add(self.row("Downloaded from", data["origin"]))
        else:
            group.add(self.row("Downloaded from", "Not recorded with the file."))
        checksum = self.row("SHA-256 checksum of this file", data.get("sha256", ""))
        checksum.set_subtitle_selectable(True)
        copy = Gtk.Button(icon_name="edit-copy-symbolic", valign=Gtk.Align.CENTER,
                          tooltip_text="Copy the checksum")
        copy.add_css_class("flat")
        copy.connect("clicked", lambda _b: Gdk.Display.get_default().get_clipboard().set(data.get("sha256", "")))
        checksum.add_suffix(copy)
        group.add(checksum)

        entry = Adw.EntryRow(title="Paste the publisher's checksum to compare", show_apply_button=True)
        verdict = self.row("", "")
        verdict.set_visible(False)
        gate = self.gate = ChecksumGate()

        def render() -> None:
            """Show what became of the comparison; the install buttons follow it."""
            while (old := getattr(verdict, "mark", None)) is not None:
                verdict.remove(old)
                verdict.mark = None
            verdict.set_visible(gate.state != "empty")
            if gate.state != "empty":
                icon, title, text = verdict_text(gate.state, gate.answer)
                verdict.set_title(escape(title))
                verdict.set_subtitle(escape(text))
                verdict.mark = Gtk.Image.new_from_icon_name(icon[0])
                if icon[1]:
                    verdict.mark.add_css_class(icon[1])
                verdict.add_prefix(verdict.mark)
            self.set_buttons_sensitive(not self.working)

        def answered(text: str, answer: dict) -> None:
            if gate.answered(text, answer):     # not for text that has been changed since
                render()

        def compare(_row) -> None:
            text = gate.apply()
            render()
            if text is not None:
                # With the checksums of the file as it was looked at; the
                # file itself is not read again (see compare_checksum).
                answered(text, compare_checksum(text, self.analysis.get("checksums")))

        def edited(row) -> None:
            gate.edited(row.get_text())
            render()

        entry.connect("apply", compare)
        entry.connect("changed", edited)
        group.add(entry)
        group.add(verdict)
        return group

    def set_buttons_sensitive(self, sensitive: bool) -> None:
        """The install buttons stay off while a pasted checksum has not been
        compared, or is not the file's."""
        self.remove_button.set_sensitive(sensitive)
        for button in (self.install_button, self.environment_button):
            button.set_sensitive(sensitive and not self.gate.blocks_install)

    def busy(self, text: str) -> None:
        self.working = True
        self.set_buttons_sensitive(False)
        self.message(text, busy=True)

    def looked_at(self) -> str | None:
        """The SHA-256 of the file as it was looked at. What is installed is
        tied to it, and with it to what the window showed and to a checksum
        that was compared; without it nothing is installed."""
        checksum = self.analysis.get("sha256")
        if isinstance(checksum, str) and re.fullmatch(r"[0-9a-fA-F]{64}", checksum):
            return checksum
        self.message("The file's checksum is not known. Open it again.", error=True)
        return None

    def on_install(self, _button) -> None:
        checksum = self.looked_at()
        if checksum is None:
            return
        self.busy("Installing…")
        self.run(["pkexec", HELPER, "install", self.path, "--sha256", checksum],
                 self.on_installed, changes=True)

    def on_install_in_environment(self, _button) -> None:
        checksum = self.looked_at()
        if checksum is None:
            return
        self.busy("Installing…")
        self.run(tool("env-install", self.path, "--sha256", checksum),
                 self.on_installed, changes=True)

    def on_installed(self, data: dict) -> None:
        if "installed" not in data:
            self.reload(data.get("error", "The installation did not work."), error=True)
            return
        done = data["installed"]
        if done.get("desktop_files"):
            where = "You find it among your applications."
        elif done.get("programs"):
            where = "Start it from a terminal: " + ", ".join(done["programs"][:4]) + "."
        else:
            where = "Start it from a terminal."
        notes = " ".join(done.get("notes", []))
        self.reload(f"Installed. {where} {notes}".strip())

    def on_remove(self, _button) -> None:
        self.busy("Removing…")
        if self.analysis.get("installed_version"):
            self.run(["pkexec", HELPER, "remove", self.analysis["name"]], self.on_removed, changes=True)
        else:
            self.run(tool("env-remove", self.analysis["name"], "--kind", self.analysis["kind"]),
                     self.on_removed, changes=True)

    def on_removed(self, data: dict) -> None:
        if "removed" in data:
            self.reload("Removed.")
        else:
            self.reload(data.get("error", "It could not be removed."), error=True)

    # --- without a file: what is installed -------------------------------------

    def show_installed(self, result: dict | None = None) -> None:
        self.clear()
        for button in (self.install_button, self.environment_button, self.remove_button):
            button.set_visible(False)
        error = (result or {}).get("error")
        self.message(error or "", error=bool(error))
        direct, inside = [], []
        try:
            sys.path.insert(0, LIBRARY)
            from oboro_pkg import container, manage
            direct, inside = manage.installed(), container.installed()
        except Exception:  # noqa: BLE001 - an empty list is the right fallback
            pass
        if not direct and not inside:
            self.body.append(Adw.StatusPage(
                icon_name="package-x-generic", title="Nothing installed from files",
                description="Open a .deb or .rpm file to install it."))
            return

        def add(group, package: dict, text: str, argv: list[str], problem: str = "") -> None:
            row = self.row(f"{package['name']} {package['version']}", problem or text,
                           *(BAD if problem else (None, None)))
            button = Gtk.Button(label="Remove", valign=Gtk.Align.CENTER)

            def on_clicked(_button) -> None:
                self.message(f"Removing {package['name']}…", busy=True)
                self.run(argv, self.show_installed, changes=True)

            button.connect("clicked", on_clicked)
            row.add_suffix(button)
            group.add(row)

        if direct:
            group = Adw.PreferencesGroup(title="Installed directly on Oboro OS")
            for package in direct:
                add(group, package, package["description"], ["pkexec", HELPER, "remove", package["name"]])
            self.body.append(group)
        if inside:
            group = Adw.PreferencesGroup(
                title="Installed in a compatibility environment",
                description="These are updated automatically every day, together with the "
                            "libraries they use.")
            for package in inside:
                text = " · ".join(t for t in (package["description"], package["environment"]) if t)
                add(group, package, text,
                    tool("env-remove", package["name"], "--kind", package["kind"]), package["problem"])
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
