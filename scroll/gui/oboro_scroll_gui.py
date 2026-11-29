#!/usr/bin/env python3
"""Scrolling: the window that sets how fast the touchpad and the mouse wheel scroll.

The scroll shim inside GNOME Shell multiplies every scroll movement by a
factor and re-reads its settings file while scrolling. This window edits that
file, ``~/.config/libinput-scroll-shim/settings.conf``: every change is
written at once and felt at once, in the area beside the settings or anywhere
else. What the file means and how it is changed is in ``oboro_scroll``; here
are only the widgets.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from oboro_scroll import session as shim_session  # noqa: E402
from oboro_scroll.settings import KEYS, Document, Settings, Store, default_path  # noqa: E402

# A slider covers what is useful. A value from outside, written by hand, is
# shown as it is and kept until the slider is moved.
SLOWEST, FASTEST, STEP = 0.1, 3.0, 0.05
# The shim looks at the file five times a second at most.
WRITE_EVERY_MS = 100
SLIDER_WIDTH = 220
SETTINGS_WIDTH = 520

# (setting, title, subtitle, the value of Settings the slider shows)
DIRECTIONS = (
    ("SCROLL_SCALE_Y", "Vertical", "", "vertical"),
    ("SCROLL_SCALE_X", "Horizontal", "", "horizontal"),
)
DEVICES = (
    ("SCROLL_SCALE_FINGER", "Touchpad", "", "finger"),
    ("SCROLL_SCALE_WHEEL", "Mouse Wheel", "", "wheel"),
    ("SCROLL_SCALE_CONTINUOUS", "Pointing Stick", "And scrolling with a held button", "continuous"),
)
DEVICE_NAMES = {"finger": "Touchpad", "wheel": "Mouse wheel", "continuous": "Pointing stick"}

CSS = """
.scroll-test { border-radius: 12px; background-color: var(--view-bg-color); }
.scroll-test .tile {
    min-width: 104px; min-height: 64px; border-radius: 10px;
    background-color: alpha(currentColor, 0.07); font-weight: bold;
}
.scroll-test .tile.landmark { background-color: color-mix(in srgb, var(--accent-bg-color) 30%, transparent); }
"""


def factor(value: float) -> str:
    return f"{value:.2f}×".replace("-", "−")


def describe_scroll(settings: Settings, axis: str, source: str | None, follows: bool) -> str:
    """One line about the scroll movement that was just made in the test area.
    ``follows``: the shim is running and works with these settings."""
    what = f"{DEVICE_NAMES.get(source, 'Scrolling')}, {axis}"
    if not follows:
        return what
    if settings.disable:
        return f"{what}: not adjusted"
    by_axis = getattr(settings, axis)
    total = settings.multiplier(axis, source)
    if total == by_axis:
        return f"{what}: {factor(total)}"
    return f"{what}: {by_axis:.2f} × {total / by_axis:.2f} = {factor(total)}".replace("-", "−")


class SpeedRow(Adw.ActionRow):
    """A row with a slider for one scale and its value in figures."""

    def __init__(self, key: str, title: str, subtitle: str, on_change):
        super().__init__(title=title, subtitle=subtitle)
        self.key = key
        self.on_change = on_change
        self.sign = 1.0             # a negative scale reverses the direction; the slider keeps that
        self.setting = False        # the slider is being moved by the program, not by the user

        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, SLOWEST, FASTEST, STEP)
        self.scale.set_draw_value(False)
        self.scale.set_size_request(SLIDER_WIDTH, -1)
        self.scale.set_valign(Gtk.Align.CENTER)
        self.scale.get_adjustment().set_page_increment(5 * STEP)
        # A slider follows the wheel and the touchpad when the pointer is on
        # it. Here that would change the speed of the very movement that is
        # being tried out, so scrolling is left to the page.
        controllers = self.scale.observe_controllers()
        for controller in [controllers.get_item(i) for i in range(controllers.get_n_items())]:
            if isinstance(controller, Gtk.EventControllerScroll):
                self.scale.remove_controller(controller)
        self.scale.update_property([Gtk.AccessibleProperty.LABEL], [f"{title} speed"])
        self.scale.connect("value-changed", self.on_moved)

        self.figure = Gtk.Label(width_chars=6, xalign=1)
        self.figure.add_css_class("numeric")
        self.figure.add_css_class("dim-label")

        # The same width in every row, so the sliders stand in a column.
        box = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        box.append(self.scale)
        box.append(self.figure)
        self.add_suffix(box)

    def show(self, value: float, default: float) -> None:
        self.sign = -1.0 if value < 0 else 1.0
        self.setting = True
        self.scale.clear_marks()
        if SLOWEST <= abs(default) <= FASTEST:
            self.scale.add_mark(abs(default), Gtk.PositionType.BOTTOM, None)
        self.scale.set_value(min(max(abs(value), SLOWEST), FASTEST))
        self.setting = False
        self.figure.set_label(factor(value))
        self.scale.update_property([Gtk.AccessibleProperty.VALUE_TEXT], [factor(value)])

    def on_moved(self, scale: Gtk.Scale) -> None:
        if self.setting:
            return
        value = round(round(scale.get_value() / STEP) * STEP, 2)
        self.setting = True
        scale.set_value(value)              # rest on a step, so slider and figure agree
        self.setting = False
        value *= self.sign
        self.figure.set_label(factor(value))
        self.scale.update_property([Gtk.AccessibleProperty.VALUE_TEXT], [factor(value)])
        self.on_change(self.key, value)


class TestArea(Gtk.Box):
    """Something to scroll in both directions, and a line saying which speed
    the last movement was given."""

    COLUMNS, ROWS = 8, 60

    def __init__(self, describe):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.describe = describe
        self.last: tuple[str, str | None] | None = None     # axis and device of the last movement

        heading = Gtk.Label(label="Try It", xalign=0)
        heading.add_css_class("heading")
        self.append(heading)

        grid = Gtk.Grid(row_spacing=8, column_spacing=8,
                        margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        for row in range(self.ROWS):
            for column in range(self.COLUMNS):
                tile = Gtk.Label(label=f"{chr(ord('A') + column)}{row + 1}")
                tile.add_css_class("tile")
                if (row + 1) % 5 == 0:
                    tile.add_css_class("landmark")      # every fifth row, to judge the distance by
                grid.attach(tile, column, row, 1, 1)
        self.scrolled = Gtk.ScrolledWindow(child=grid, vexpand=True, hexpand=True,
                                           overflow=Gtk.Overflow.HIDDEN)
        self.scrolled.set_size_request(280, 180)
        self.scrolled.add_css_class("scroll-test")
        self.scrolled.update_property([Gtk.AccessibleProperty.LABEL], ["Area for trying the scroll speed"])
        self.append(self.scrolled)

        # Watches what is scrolled here without taking it away from the area.
        watcher = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        watcher.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        watcher.connect("scroll", self.on_scroll)
        self.scrolled.add_controller(watcher)

        self.caption = Gtk.Label(xalign=0, wrap=True,
                                 label="Scroll here with the touchpad or the mouse wheel.")
        self.caption.add_css_class("dim-label")
        self.caption.add_css_class("numeric")
        self.append(self.caption)

    def on_scroll(self, watcher: Gtk.EventControllerScroll, dx: float, dy: float) -> bool:
        if dx == 0 and dy == 0:
            return False
        device = watcher.get_current_event_device()
        source = {
            Gdk.InputSource.MOUSE: "wheel",
            Gdk.InputSource.TOUCHPAD: "finger",
            Gdk.InputSource.TRACKPOINT: "continuous",
        }.get(device.get_source()) if device is not None else None
        self.last = ("horizontal" if abs(dx) > abs(dy) else "vertical", source)
        self.update()
        return False

    def update(self) -> None:
        """Say what a movement like the last one is given now."""
        if self.last is not None:
            self.caption.set_label(self.describe(*self.last))


class Window(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app, title="Scrolling", default_width=1000, default_height=760,
                         width_request=360, height_request=480)
        self.session = shim_session.probe()
        self.store = Store(self.session.config_file or default_path(),
                           Settings.from_environment(self.session.environment))
        self.settings = self.store.base
        self.seen: str | None = None        # the file as it was last shown; "" for no file
        self.pending: dict[str, object] = {}
        self.write_timer = 0
        self.written_at = 0.0
        self.showing = False                # widgets are being set from the file
        self.ignored = False                # the shim cannot read the file as it is
        self.banner_action = ""

        self.banner = Adw.Banner(revealed=False)
        self.banner.connect("button-clicked", self.on_banner)

        # --- the settings ---
        self.enabled = Adw.SwitchRow(
            title="Adjust Scroll Speed",
            subtitle="When off, scrolling is as fast as the devices report it")
        self.enabled.connect("notify::active", self.on_enabled)
        general = Adw.PreferencesGroup()
        general.add(self.enabled)

        self.rows: list[tuple[SpeedRow, str]] = []
        self.directions = Adw.PreferencesGroup(
            title="Speed",
            description="How far a movement scrolls. 1.00× is the device's own speed.")
        self.devices = Adw.PreferencesGroup(
            title="Devices",
            description="Multiplied with the speed above, for one kind of device.")
        for group, entries in ((self.directions, DIRECTIONS), (self.devices, DEVICES)):
            for key, title, subtitle, shows in entries:
                row = SpeedRow(key, title, subtitle, self.change)
                group.add(row)
                self.rows.append((row, shows))

        self.debug = Adw.SwitchRow(
            title="Log Scroll Movements",
            subtitle="Writes each one to the system journal, for finding a problem")
        self.debug.connect("notify::active", self.on_debug)
        self.reset_row = Adw.ButtonRow(title="Reset to Defaults")
        self.reset_row.connect("activated", self.on_reset)
        more = Adw.PreferencesGroup()
        more.add(self.debug)
        more.add(self.reset_row)

        # The settings keep their width; what a wider window adds goes to
        # the area for trying them.
        page = Adw.PreferencesPage(hexpand=False, width_request=SETTINGS_WIDTH)
        for group in (general, self.directions, self.devices, more):
            page.add(group)

        # --- the area to try it in ---
        self.test = TestArea(self.describe)
        for side in ("top", "bottom", "start", "end"):
            self.test.set_property(f"margin-{side}", 24)

        self.panes = Gtk.Box()
        self.panes.append(page)
        self.panes.append(self.test)

        self.toasts = Adw.ToastOverlay(child=self.panes)
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(Adw.HeaderBar())
        view.add_top_bar(self.banner)
        self.set_content(view)

        # A narrow window puts the area below the settings.
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 860sp"))
        narrow.add_setter(self.panes, "orientation", Gtk.Orientation.VERTICAL)
        narrow.add_setter(page, "width-request", -1)
        narrow.add_setter(self.test.scrolled, "vexpand", False)      # the height goes to the settings
        self.add_breakpoint(narrow)

        self.refresh()
        # Follow the file when it is edited by hand while the window is open.
        self.monitor = Gio.File.new_for_path(str(self.store.path)).monitor_file(
            Gio.FileMonitorFlags.NONE, None)
        self.monitor.connect("changed", self.on_file_changed)
        self.connect("close-request", self.on_close)

    # --- file -> window --------------------------------------------------------

    def refresh(self, failed: str = "") -> None:
        """Write what is waiting to be written, then show what the file says.
        ``failed`` is what to tell the user about something that went wrong
        just before."""
        failed = failed or self.write_pending()
        try:
            text = self.store.read_text() or ""
        except OSError as error:
            self.seen = None                # whatever is shown, it is not the file
            self.show_banner(f"The settings file cannot be read: {error.strerror or error}")
            return
        if text == self.seen and not failed:
            return
        self.seen = text
        document = Document(text)
        self.settings = document.apply(self.store.base)
        unreadable = len(document.problems())
        self.ignored = unreadable > 0

        self.showing = True
        self.enabled.set_active(not self.settings.disable)
        self.debug.set_active(self.settings.debug)
        for row, shows in self.rows:
            row.show(getattr(self.settings, shows), getattr(self.store.base, shows))
        self.showing = False
        self.directions.set_sensitive(not self.settings.disable)
        self.devices.set_sensitive(not self.settings.disable)
        self.test.update()
        self.reset_row.set_sensitive(bool(document.names() & set(KEYS)))

        if failed:
            self.show_banner(failed)
        elif unreadable:
            lines = "A line" if unreadable == 1 else f"{unreadable} lines"
            self.show_banner(f"{lines} in the settings file cannot be understood, so the whole "
                             "file is being ignored.", "Fix", "repair")
        elif self.session.live is False:
            self.show_banner("Scroll speed adjustment is not running in this session. "
                             "Changes are saved and apply once it is.")
        else:
            self.banner.set_revealed(False)

    def on_file_changed(self, *_arguments) -> None:
        # While a change of our own is waiting, writing it shows the file anyway.
        if not self.pending:
            self.refresh()

    def show_banner(self, text: str, button: str = "", action: str = "") -> None:
        self.banner.set_title(text)
        self.banner.set_button_label(button or None)
        self.banner_action = action
        self.banner.set_revealed(True)

    def describe(self, axis: str, source: str | None) -> str:
        # No figure while the shim does not follow the file: it would be the
        # file's, not the one the movement was given.
        follows = self.session.live is not False and not self.ignored
        return describe_scroll(self.settings, axis, source, follows)

    # --- window -> file --------------------------------------------------------

    def change(self, key: str, value) -> None:
        """Write a setting, now or a moment later while a slider is dragged."""
        self.pending[key] = value
        if not self.write_timer:
            waited = (time.monotonic() - self.written_at) * 1000
            self.write_timer = GLib.timeout_add(max(0, int(WRITE_EVERY_MS - waited)), self.on_write_timer)

    def on_write_timer(self) -> bool:
        self.write_timer = 0
        self.refresh()                      # writes what is pending, then shows the file
        return GLib.SOURCE_REMOVE

    def write_pending(self) -> str:
        """Returns what went wrong, or nothing."""
        if self.write_timer:
            GLib.source_remove(self.write_timer)
            self.write_timer = 0
        if not self.pending:
            return ""
        values, self.pending = self.pending, {}
        self.written_at = time.monotonic()
        try:
            self.store.change(values)
        except OSError as error:
            return f"The settings could not be saved: {error.strerror or error}"
        return ""

    def on_enabled(self, row: Adw.SwitchRow, _property) -> None:
        if not self.showing:
            self.change("SCROLL_DISABLE", not row.get_active())

    def on_debug(self, row: Adw.SwitchRow, _property) -> None:
        if not self.showing:
            self.change("SCROLL_DEBUG", row.get_active())

    def on_reset(self, _row) -> None:
        try:
            if failed := self.write_pending():
                raise OSError(failed)
            before = self.store.reset()
        except OSError as error:
            self.refresh(f"The settings could not be reset: {error.strerror or error}")
            return
        self.refresh()
        toast = Adw.Toast(title="Scrolling is back to the defaults", button_label="Undo")
        toast.connect("button-clicked", self.on_undo, before)
        self.toasts.add_toast(toast)

    def on_undo(self, _toast, before: str | None) -> None:
        failed = ""
        try:
            self.store.restore(before)
        except OSError as error:
            failed = f"The settings could not be put back: {error.strerror or error}"
        self.refresh(failed)

    def on_banner(self, _banner) -> None:
        if self.banner_action != "repair":
            return
        try:
            repaired = self.store.repair()
        except OSError as error:
            self.refresh(f"The settings could not be saved: {error.strerror or error}")
            return
        self.refresh()
        if repaired:
            lines = "that line" if repaired == 1 else f"those {repaired} lines"
            self.toasts.add_toast(Adw.Toast(title=f"Turned {lines} into a comment"))

    def on_close(self, _window) -> bool:
        self.write_pending()                # a slider let go a moment ago
        return False


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="org.oboro.ScrollSettings", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_startup(self):
        Adw.Application.do_startup(self)
        provider = Gtk.CssProvider()
        provider.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        window = self.props.active_window or Window(self)
        window.present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
