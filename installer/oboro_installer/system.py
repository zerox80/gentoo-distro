"""Sets up the copied system: language, keyboard, time zone, computer name and
the first user, and proves afterwards that each of them is what was asked for.

The installed system reads these settings at its first boot from plain files,
and each of them has a reader that rejects what it does not understand:
systemd-localed drops a keyboard file with an option it does not like,
systemd-vconsole-setup fails on a console keymap that does not exist, a login
shell only takes the language that env-update put into /etc/profile.env. So
every file is written in exactly the form its reader expects, and ``verify``
reads all of them back the way the installed system will before the
installation is reported as done.

The password never reaches a file, a log or a command line: it is hashed here
with the system's own libcrypt (yescrypt, as PAM does it on Oboro OS) and
handed to chpasswd on its standard input.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import catalog, keymap

# Groups the first user joins. "users" and "wheel" must exist; wheel makes the
# user an administrator (sudo and polkit, see 40-oboro-admin.rules).
REQUIRED_GROUPS = ("users", "wheel")
OPTIONAL_GROUPS = ("audio", "video", "lp")
SUDOERS_FILE = "etc/sudoers.d/10-installer"
SUDOERS_LINE = "%wheel ALL=(ALL:ALL) ALL\n"
XORG_KEYBOARD = keymap.XORG_KEYBOARD
XKB_MODEL = "pc105"
HOSTS_MARKER = "# The computer's own name, written by the installer."
MAX_FULLNAME = 128

_USERNAME = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
_HOSTNAME = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")


class SettingsError(Exception):
    """The settings cannot be used. ``codes`` say why, for the window to
    explain in the user's language."""

    def __init__(self, codes: list[str]):
        super().__init__(", ".join(codes))
        self.codes = codes


@dataclass(frozen=True)
class Settings:
    locale: str
    layout: str
    variant: str
    timezone: str
    hostname: str
    fullname: str
    username: str
    autologin: bool = False

    @property
    def layouts(self) -> list[tuple[str, str]]:
        """The layouts of the installed system, the chosen one first. A
        non-Latin one gets US English beside it, for user names and commands."""
        chosen = [(self.layout, self.variant)]
        if catalog.needs_latin_companion(self.layout, self.variant) and self.layout != "us":
            chosen.append(("us", ""))
        return chosen

    @property
    def xkb_layout(self) -> str:
        return ",".join(layout for layout, _ in self.layouts)

    @property
    def xkb_variant(self) -> str:
        """Empty when no layout has a variant: systemd-localed rejects a file
        with an option that has no value, and then reports no layout at all."""
        variants = [variant for _, variant in self.layouts]
        return ",".join(variants) if any(variants) else ""

    @property
    def input_method(self) -> str | None:
        """The IBus engine of the language, decided here from the locale and
        never taken from the window."""
        return catalog.input_method(self.locale)

    @property
    def gnome_sources(self) -> list[tuple[str, str]]:
        """The user's input sources: the layouts, then the input method."""
        sources = [("xkb", f"{layout}+{variant}" if variant else layout)
                   for layout, variant in self.layouts]
        if self.input_method:
            sources.append(("ibus", self.input_method))
        return sources

    @property
    def gnome_sources_text(self) -> str:
        """The sources as GSettings prints and reads them."""
        return "[" + ", ".join(f"('{kind}', '{name}')" for kind, name in self.gnome_sources) + "]"


def settings_from_raw(raw: dict) -> Settings:
    try:
        return Settings(
            locale=str(raw["locale"]),
            layout=str(raw["layout"]),
            variant=str(raw.get("variant") or ""),
            timezone=str(raw["timezone"]),
            hostname=str(raw["hostname"]),
            fullname=str(raw.get("fullname") or ""),
            username=str(raw["username"]),
            autologin=bool(raw.get("autologin", False)),
        )
    except (KeyError, TypeError) as exc:
        raise SettingsError([f"settings-incomplete: {exc}"]) from exc


def names_in_use(root: Path) -> set[str]:
    """User and group names that exist on a system: a new user may take none
    of them, since useradd also makes a group of the user's name."""
    taken = {"root", "live"}
    for name in ("etc/passwd", "etc/group"):
        try:
            for line in (root / name).read_text().splitlines():
                if line and not line.startswith("#"):
                    taken.add(line.split(":", 1)[0])
        except OSError:
            continue
    return taken


def check_username(username: str, taken: set[str]) -> list[str]:
    if not _USERNAME.fullmatch(username):
        return ["username-invalid"]
    if username in taken:
        return ["username-taken"]
    return []


def check_hostname(hostname: str) -> list[str]:
    if not _HOSTNAME.fullmatch(hostname) or hostname == "localhost":
        return ["hostname-invalid"]
    return []


def check_fullname(fullname: str) -> list[str]:
    """The full name lives in /etc/passwd, whose fields are separated by colons
    and whose comment field by commas; a line break would end the entry."""
    if len(fullname) > MAX_FULLNAME or any(c in fullname for c in ":,\n\r\0"):
        return ["fullname-invalid"]
    return []


def check_password(password: str) -> list[str]:
    if not password:
        return ["password-empty"]
    if "\0" in password:
        return ["password-invalid"]
    return []


# The disk's password is asked for at every start, before anything else: by
# the initramfs, with the console keymap of the installed system.
MIN_PASSPHRASE = 8


def check_passphrase(passphrase: str, settings: Settings) -> list[str]:
    """The password of an encrypted disk. A layout that does not type Latin
    letters starts the console in its Latin half, where the other letters are
    not one keystroke away: there the password is plain ASCII."""
    if not passphrase:
        return ["passphrase-empty"]
    if "\0" in passphrase or any(ord(c) < 32 or ord(c) == 127 for c in passphrase):
        return ["passphrase-invalid"]
    if len(passphrase) < MIN_PASSPHRASE:
        return ["passphrase-short"]
    if catalog.needs_latin_companion(settings.layout, settings.variant) and not passphrase.isascii():
        return ["passphrase-not-latin"]
    return []


def check_password_for_tpm(password: str) -> list[str]:
    """With the TPM, whoever has the computer gets as far as the login screen:
    the account's password is what stands between them and the files. So it
    is held to the disk password's length."""
    if password and len(password) < MIN_PASSPHRASE:
        return ["password-short"]
    return []


def check_settings(settings: Settings, password: str, *, locales: list[catalog.Locale],
                   layouts: list[catalog.Layout], taken: set[str],
                   zoneinfo: Path | None = None) -> list[str]:
    """Every reason these settings cannot be installed, as codes; empty if
    they can."""
    problems: list[str] = []
    if settings.locale not in {locale.name for locale in locales}:
        problems.append("locale-unknown")
    if not catalog.layout_exists(layouts, settings.layout, settings.variant):
        problems.append("layout-unknown")
    if not catalog.zone_exists(settings.timezone, zoneinfo):
        problems.append("timezone-unknown")
    problems += check_hostname(settings.hostname)
    problems += check_fullname(settings.fullname)
    problems += check_username(settings.username, taken)
    problems += check_password(password)
    return problems


# --- password ----------------------------------------------------------------

def _libcrypt():
    for name in ("libcrypt.so.2", ctypes.util.find_library("crypt"), "libcrypt.so.1"):
        if not name:
            continue
        try:
            lib = ctypes.CDLL(name)
            lib.crypt_gensalt_rn
            lib.crypt_rn
        except (OSError, AttributeError):
            continue
        lib.crypt_gensalt_rn.restype = ctypes.c_char_p
        lib.crypt_gensalt_rn.argtypes = [ctypes.c_char_p, ctypes.c_ulong, ctypes.c_char_p,
                                         ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        lib.crypt_rn.restype = ctypes.c_void_p
        lib.crypt_rn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int]
        return lib
    raise RuntimeError("libxcrypt is not available")


# struct crypt_data of libxcrypt; its first member holds the result.
_CRYPT_DATA_SIZE = 32768


def _crypt(lib, password: str, setting: bytes) -> str | None:
    data = ctypes.create_string_buffer(_CRYPT_DATA_SIZE)
    result = lib.crypt_rn(password.encode(), setting, data, _CRYPT_DATA_SIZE)
    if not result:
        return None
    hashed = ctypes.string_at(result).decode()
    # libxcrypt returns a string starting with "*" on failure.
    return None if hashed.startswith("*") else hashed


def hash_password(password: str, prefix: bytes = b"$y$") -> str:
    """The password as /etc/shadow stores it, yescrypt by default."""
    lib = _libcrypt()
    setting = ctypes.create_string_buffer(256)
    if not lib.crypt_gensalt_rn(prefix, 0, None, 0, setting, len(setting)):
        raise RuntimeError("could not make a salt for the password")
    hashed = _crypt(lib, password, setting.value)
    if not hashed or not hashed.startswith(prefix.decode()):
        raise RuntimeError("could not hash the password")
    return hashed


def password_matches(password: str, hashed: str) -> bool:
    if not hashed or hashed[0] in "!*":
        return False
    return _crypt(_libcrypt(), password, hashed.encode()) == hashed


# --- file contents -------------------------------------------------------------

def enable_locale(locale_gen: str, gen_line: str) -> str:
    """/etc/locale.gen with ``gen_line`` switched on and everything else as it
    was. The line is taken from the commented list the image carries; a locale
    the list does not have is added at the end."""
    lines = locale_gen.splitlines()
    wanted = gen_line.split()
    for i, line in enumerate(lines):
        if line.split() == wanted:
            return locale_gen if locale_gen.endswith("\n") else locale_gen + "\n"
        uncommented = line.lstrip()
        if uncommented.startswith("#") and uncommented.lstrip("#").split() == wanted:
            lines[i] = gen_line
            return "\n".join(lines) + "\n"
    return "\n".join(lines + [gen_line]) + "\n"


def normalised_locale(name: str) -> str:
    """A locale name the way ``locale -a`` prints it: "de_DE.UTF-8" becomes
    "de_DE.utf8"."""
    match = re.match(r"^([^.@]+)(?:\.([^@]+))?(@.+)?$", name)
    if not match:
        return name
    base, codeset, modifier = match.groups()
    if codeset:
        codeset = re.sub(r"[^a-z0-9]", "", codeset.lower())
        return f"{base}.{codeset}{modifier or ''}"
    return f"{base}{modifier or ''}"


def xorg_keyboard_conf(settings: Settings) -> str:
    """The keyboard file as systemd-localed writes it itself, and nothing more:
    an option without a value makes localed throw the whole file away."""
    lines = [
        "# Written by the Oboro OS installer. Read by systemd-localed, which the",
        "# login screen and every new user's desktop take the keyboard layout from.",
        "# Change it with \"localectl set-x11-keymap\" rather than by hand.",
        'Section "InputClass"',
        '        Identifier "system-keyboard"',
        '        MatchIsKeyboard "on"',
        f'        Option "XkbLayout" "{settings.xkb_layout}"',
        f'        Option "XkbModel" "{XKB_MODEL}"',
    ]
    if settings.xkb_variant:
        lines.append(f'        Option "XkbVariant" "{settings.xkb_variant}"')
    lines.append("EndSection")
    return "\n".join(lines) + "\n"


def keymap_file_exists(root: Path, name: str) -> bool:
    keymaps = root / "usr/share/keymaps"
    if not name or "/" in name or not keymaps.is_dir():
        return False
    for suffix in (".map.gz", ".map", ".map.bz2", ".map.xz", ".map.zst"):
        if any(keymaps.rglob(f"{name}{suffix}")):
            return True
    return False


def console_keymap_for(root: Path, settings: Settings, table: str) -> str:
    """The text console's keymap: systemd's own conversion of the first X11
    layout (keymap.console_keymap), else a keymap of the layout's name, else
    US. Only a keymap that exists in the installed system is ever chosen:
    systemd-vconsole-setup fails on one that does not."""
    candidates = [keymap.console_keymap(table, settings.layout, settings.variant, XKB_MODEL),
                  settings.layout, "us"]
    for candidate in candidates:
        if candidate and keymap_file_exists(root, candidate):
            return candidate
    return "us"


def vconsole_conf(existing: str, keymap_name: str) -> str:
    lines = [l for l in existing.splitlines() if not l.startswith("KEYMAP=")]
    return "\n".join(lines + [f"KEYMAP={keymap_name}"]) + "\n"


def hosts_file(existing: str, hostname: str) -> str:
    """/etc/hosts with the computer's own name on 127.0.1.1, written once:
    a second installation over the same file replaces the line."""
    lines = existing.splitlines()
    kept = []
    skip_next = False
    for line in lines:
        if line == HOSTS_MARKER:
            skip_next = True
            continue
        if skip_next:
            skip_next = False
            continue
        kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    return "\n".join(kept + ["", HOSTS_MARKER, f"127.0.1.1\t{hostname}"]) + "\n"


def set_ini_value(text: str, section: str, key: str, value: str) -> str:
    """Set ``key=value`` in ``[section]`` of an ini-style file, keeping every
    comment and every other line as it was."""
    lines = text.splitlines()
    header = f"[{section}]"
    start = next((i for i, l in enumerate(lines) if l.strip() == header), None)
    if start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines += [header, f"{key}={value}"]
        return "\n".join(lines) + "\n"
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith("[")),
               len(lines))
    for i in range(start + 1, end):
        stripped = lines[i].strip()
        if not stripped.startswith("#") and stripped.split("=", 1)[0].strip() == key:
            lines[i] = f"{key}={value}"
            return "\n".join(lines) + "\n"
    insert = start + 1
    while insert < end and lines[insert].strip() and not lines[insert].lstrip().startswith("#"):
        insert += 1
    lines.insert(insert, f"{key}={value}")
    return "\n".join(lines) + "\n"


def nm_connection_for_user(text: str, live_user: str, user: str) -> str:
    """A network the live session saved, handed to the installed system's user:
    a connection restricted to the live user would be useless there."""
    out = []
    for line in text.splitlines():
        if line.strip().startswith("permissions="):
            value = line.split("=", 1)[1]
            value = value.replace(f"user:{live_user}:", f"user:{user}:")
            line = f"permissions={value}"
        out.append(line)
    return "\n".join(out) + "\n"


# --- applying the settings to the copied system --------------------------------

Runner = Callable[..., str]
Progress = Callable[[str], None]


def _write(path: Path, text: str, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".oboro-new")
    tmp.write_text(text)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def apply_machine_id(root: Path, run: Runner) -> None:
    """A machine ID of its own. The image carries an empty one, which would
    make every boot a first boot."""
    run(["systemd-machine-id-setup", "--root", root])


def apply_locale(root: Path, settings: Settings, run: Runner) -> None:
    locale = catalog.parse_locale_name(settings.locale)
    gen = root / "etc/locale.gen"
    text = gen.read_text() if gen.exists() else ""
    text = enable_locale(text, locale.gen_line)
    # English stays available: it is the fallback of every program.
    text = enable_locale(text, f"{catalog.DEFAULT_LOCALE} UTF-8")
    _write(gen, text)
    run(["chroot", root, "locale-gen"])
    conf = root / "etc/locale.conf"
    # /etc/env.d/02locale is a link to locale.conf; writing through it keeps it.
    _write(conf, f"LANG={settings.locale}\n")
    # Login shells, and with them the desktop session, read LANG from
    # /etc/profile.env, which only env-update writes.
    run(["chroot", root, "env-update"])


def apply_keyboard(root: Path, settings: Settings, kbd_model_map: str) -> str:
    _write(root / XORG_KEYBOARD, xorg_keyboard_conf(settings))
    name = console_keymap_for(root, settings, kbd_model_map)
    vconsole = root / "etc/vconsole.conf"
    existing = vconsole.read_text() if vconsole.exists() else ""
    _write(vconsole, vconsole_conf(existing, name))
    return name


def apply_timezone(root: Path, settings: Settings) -> None:
    if not catalog.zone_exists(settings.timezone, root / "usr/share/zoneinfo"):
        raise RuntimeError(f"the installed system has no time zone {settings.timezone}")
    link = root / "etc/localtime"
    tmp = link.with_name("localtime.oboro-new")
    if tmp.is_symlink() or tmp.exists():
        tmp.unlink()
    tmp.symlink_to(f"../usr/share/zoneinfo/{settings.timezone}")
    os.replace(tmp, link)


def apply_hostname(root: Path, settings: Settings) -> None:
    _write(root / "etc/hostname", settings.hostname + "\n")
    hosts = root / "etc/hosts"
    existing = hosts.read_text() if hosts.exists() else (
        "127.0.0.1\tlocalhost\n::1\tlocalhost\n")
    _write(hosts, hosts_file(existing, settings.hostname))


def _groups_present(root: Path) -> set[str]:
    present = set()
    for line in (root / "etc/group").read_text().splitlines():
        if line and not line.startswith("#"):
            present.add(line.split(":", 1)[0])
    return present


def apply_user(root: Path, settings: Settings, password: str, run: Runner) -> None:
    present = _groups_present(root)
    missing = [g for g in REQUIRED_GROUPS if g not in present]
    if missing:
        raise RuntimeError("the installed system lacks the groups " + ", ".join(missing))
    groups = [g for g in REQUIRED_GROUPS + OPTIONAL_GROUPS if g in present]
    argv = ["chroot", root, "useradd", "--create-home", "--user-group",
            "--shell", "/bin/bash", "--groups", ",".join(groups)]
    if settings.fullname:
        argv += ["--comment", settings.fullname]
    run(argv + [settings.username])
    # Hashed here, so that the password is in no file, log or argument list;
    # chpasswd -e takes the hash as it is, from standard input.
    hashed = hash_password(password)
    run(["chroot", root, "chpasswd", "--encrypted"], stdin=f"{settings.username}:{hashed}\n")
    home = root / "home" / settings.username
    os.chmod(home, 0o700)
    _write(root / SUDOERS_FILE, "# Written by the installer: administrators are the members\n"
                                "# of wheel, and confirm with their own password.\n"
                                + SUDOERS_LINE, mode=0o440)
    run(["chroot", root, "visudo", "--check", "--quiet", "--file", "/" + SUDOERS_FILE])


IBUS_COMPONENTS = "usr/share/ibus/component"
USER_DCONF = ".config/dconf/user"


_ENGINE_NAME = re.compile(r"<engine>\s*<name>([^<]+)</name>")
_ENGINES_EXEC = re.compile(r"""<engines[^>]*\bexec=["']([^"']+)["']""")


def ibus_engines(root: Path, run: Runner | None = None) -> set[str]:
    """The IBus engines of the installed system. A component names its engines
    in its XML file, or, like Anthy and libpinyin, has a program print them
    (``<engines exec="/usr/libexec/ibus-engine-anthy --xml"/>``), which is run
    inside the installed system when ``run`` is given."""
    directory = root / IBUS_COMPONENTS
    found: set[str] = set()
    if not directory.is_dir():
        return found
    for component in sorted(directory.glob("*.xml")):
        try:
            text = component.read_text(errors="replace")
        except OSError:
            continue
        found.update(name.strip() for name in _ENGINE_NAME.findall(text))
        command = _ENGINES_EXEC.search(text)
        if command and run is not None:
            output = run(["chroot", root, *command.group(1).split()], check=False)
            found.update(name.strip() for name in _ENGINE_NAME.findall(output or ""))
    return found


def ibus_engine_exists(root: Path, engine: str, run: Runner | None = None) -> bool:
    return engine in ibus_engines(root, run)


def apply_input_method(root: Path, settings: Settings, run: Runner) -> bool:
    """Give the user the input method of their language beside the layouts.

    GNOME fills a new user's input sources from systemd-localed at the first
    login, and localed only knows keyboard layouts. So the sources, layouts
    and engine, are written into the user's own settings database beforehand,
    compiled offline with dconf: no session, no D-Bus. GNOME then keeps them,
    and GNOME Shell starts IBus with them. Returns whether there was one."""
    engine = settings.input_method
    if not engine:
        return False
    if not ibus_engine_exists(root, engine, run):
        raise RuntimeError(f"the installed system has no input method {engine}")
    entry = _passwd_entry(root, settings.username)
    if entry is None:
        raise RuntimeError(f"there is no user {settings.username}")
    uid, gid = int(entry[2]), int(entry[3])
    home = root / "home" / settings.username
    keyfiles = root / "var/tmp/oboro-input-sources"
    keyfiles.mkdir(parents=True, exist_ok=True)
    (keyfiles / "input-sources").write_text(
        "[org/gnome/desktop/input-sources]\n"
        f"sources={settings.gnome_sources_text}\n")
    for directory in (home / ".config", home / ".config/dconf"):
        directory.mkdir(exist_ok=True)
        if os.geteuid() == 0:
            os.chown(directory, uid, gid)
    database = f"/home/{settings.username}/{USER_DCONF}"
    try:
        run(["chroot", root, "dconf", "compile", database, "/var/tmp/oboro-input-sources"])
    finally:
        for leftover in keyfiles.iterdir():
            leftover.unlink()
        keyfiles.rmdir()
    if os.geteuid() == 0:
        os.chown(home / USER_DCONF, uid, gid)
    os.chmod(home / USER_DCONF, 0o600)
    return True


def apply_autologin(root: Path, settings: Settings) -> None:
    conf = root / "etc/gdm/custom.conf"
    text = conf.read_text() if conf.exists() else "# GDM configuration storage\n\n[daemon]\n"
    text = set_ini_value(text, "daemon", "AutomaticLoginEnable", "True" if settings.autologin else "False")
    if settings.autologin:
        text = set_ini_value(text, "daemon", "AutomaticLogin", settings.username)
    _write(conf, text)


def apply_networks(root: Path, settings: Settings, live_root: Path = Path("/"),
                   live_user: str = "live") -> list[str]:
    """Hand the networks the live session saved (Wi-Fi passwords) to the
    installed system, so that it is online at its first start."""
    source = live_root / "etc/NetworkManager/system-connections"
    target = root / "etc/NetworkManager/system-connections"
    copied = []
    if not source.is_dir():
        return copied
    target.mkdir(parents=True, exist_ok=True)
    for entry in sorted(source.iterdir()):
        if entry.name.startswith(".") or not entry.is_file() or entry.is_symlink():
            continue
        destination = target / entry.name
        if destination.exists():
            continue
        text = nm_connection_for_user(entry.read_text(), live_user, settings.username)
        # NetworkManager ignores a connection file anyone but root can read.
        _write(destination, text, mode=0o600)
        if os.geteuid() == 0:
            os.chown(destination, 0, 0)
        copied.append(entry.name)
    return copied


def configure(root: Path, settings: Settings, password: str, run: Runner,
              progress: Progress = lambda step: None, kbd_model_map: str | None = None,
              live_root: Path = Path("/")) -> dict:
    """Apply every setting to the system copied to ``root``. Returns what was
    decided on the way (the console keymap)."""
    if kbd_model_map is None:
        try:
            kbd_model_map = (root / "usr/share/systemd/kbd-model-map").read_text()
        except OSError:
            kbd_model_map = ""
    progress("machine-id")
    apply_machine_id(root, run)
    progress("language")
    apply_locale(root, settings, run)
    progress("keyboard")
    console = apply_keyboard(root, settings, kbd_model_map)
    progress("timezone")
    apply_timezone(root, settings)
    progress("hostname")
    apply_hostname(root, settings)
    progress("user")
    apply_user(root, settings, password, run)
    apply_input_method(root, settings, run)
    apply_autologin(root, settings)
    progress("network")
    networks = apply_networks(root, settings, live_root=live_root)
    return {"console_keymap": console, "networks": networks}


# --- proving it ------------------------------------------------------------------

def _passwd_entry(root: Path, username: str) -> list[str] | None:
    for line in (root / "etc/passwd").read_text().splitlines():
        fields = line.split(":")
        if fields and fields[0] == username:
            return fields
    return None


def _shadow_hash(root: Path, username: str) -> str:
    for line in (root / "etc/shadow").read_text().splitlines():
        fields = line.split(":")
        if fields and fields[0] == username:
            return fields[1] if len(fields) > 1 else ""
    return ""


def _members(root: Path, group: str) -> set[str]:
    for line in (root / "etc/group").read_text().splitlines():
        fields = line.split(":")
        if fields and fields[0] == group:
            return {m for m in (fields[3].split(",") if len(fields) > 3 else []) if m}
    return set()


def verify(root: Path, settings: Settings, password: str, run: Runner,
           console_keymap: str) -> list[str]:
    """Read every setting back the way the installed system will read it.
    Returns what is wrong, as sentences for the log and the error page."""
    problems: list[str] = []

    def expect(ok: bool, message: str) -> None:
        if not ok:
            problems.append(message)

    # Language: the file, what login shells read, and the compiled locale.
    conf = (root / "etc/locale.conf").read_text() if (root / "etc/locale.conf").exists() else ""
    expect(conf.strip() == f"LANG={settings.locale}",
           f"/etc/locale.conf says {conf.strip()!r}, not LANG={settings.locale}")
    profile = (root / "etc/profile.env").read_text() if (root / "etc/profile.env").exists() else ""
    expect(f"export LANG='{settings.locale}'" in profile,
           f"/etc/profile.env does not carry LANG={settings.locale}")
    available = run(["chroot", root, "locale", "-a"], check=False).split()
    expect(normalised_locale(settings.locale) in available,
           f"the locale {settings.locale} was not generated")

    # Keyboard: what localed will parse, and a console keymap that exists.
    xorg = root / XORG_KEYBOARD
    found = keymap.x11_keyboard(xorg.read_text()) if xorg.exists() else {}
    expect(found.get("XkbLayout") == settings.xkb_layout,
           f"the keyboard file names layout {found.get('XkbLayout')!r}, not {settings.xkb_layout!r}")
    expect(found.get("XkbVariant", "") == settings.xkb_variant,
           f"the keyboard file names variant {found.get('XkbVariant', '')!r}, "
           f"not {settings.xkb_variant!r}")
    expect(xorg.exists() and '""' not in xorg.read_text(),
           "the keyboard file has an option without a value, which localed rejects")
    vconsole = (root / "etc/vconsole.conf").read_text() if (root / "etc/vconsole.conf").exists() else ""
    expect(f"KEYMAP={console_keymap}" in vconsole.splitlines(),
           f"/etc/vconsole.conf does not set KEYMAP={console_keymap}")
    expect(keymap_file_exists(root, console_keymap),
           f"the console keymap {console_keymap} does not exist in the installed system")

    # Time zone.
    link = root / "etc/localtime"
    expect(link.is_symlink() and os.readlink(link) == f"../usr/share/zoneinfo/{settings.timezone}"
           and link.resolve().is_file(),
           f"/etc/localtime does not lead to {settings.timezone}")

    # Computer name.
    name = (root / "etc/hostname").read_text().strip() if (root / "etc/hostname").exists() else ""
    expect(name == settings.hostname, f"/etc/hostname says {name!r}, not {settings.hostname!r}")

    # The user: account, password, groups, home, administration.
    entry = _passwd_entry(root, settings.username)
    expect(entry is not None, f"there is no user {settings.username}")
    if entry is not None:
        uid = int(entry[2])
        expect(uid >= 1000, f"the user got the system ID {uid}")
        expect(entry[4] == settings.fullname,
               f"the user's full name is {entry[4]!r}, not {settings.fullname!r}")
        expect(entry[6] == "/bin/bash", f"the user's shell is {entry[6]}")
        home = root / "home" / settings.username
        info = home.stat() if home.is_dir() else None
        expect(info is not None and info.st_uid == uid and stat.S_IMODE(info.st_mode) == 0o700,
               "the user's home folder is missing or not private")
    expect(password_matches(password, _shadow_hash(root, settings.username)),
           "the password stored for the user does not match the one that was entered")
    for group in REQUIRED_GROUPS:
        expect(settings.username in _members(root, group), f"the user is not in the group {group}")
    sudoers = root / SUDOERS_FILE
    expect(sudoers.exists() and sudoers.read_text().endswith(SUDOERS_LINE)
           and stat.S_IMODE(sudoers.stat().st_mode) == 0o440,
           "the administrator rule for sudo is missing")
    gdm = (root / "etc/gdm/custom.conf").read_text() if (root / "etc/gdm/custom.conf").exists() else ""
    if settings.autologin:
        expect("AutomaticLoginEnable=True" in gdm and f"AutomaticLogin={settings.username}" in gdm,
               "automatic login is not set up")
    else:
        expect("AutomaticLoginEnable=True" not in gdm, "automatic login is on although it was not chosen")

    # The input method: installed, and in the user's own input sources the way
    # GNOME will read them at the first login.
    if settings.input_method:
        expect(ibus_engine_exists(root, settings.input_method, run),
               f"the input method {settings.input_method} is not installed")
        database = root / "home" / settings.username / USER_DCONF
        expect(database.is_file(), "the user has no input sources")
        if database.is_file() and entry is not None:
            home = f"/home/{settings.username}"
            # Read without a session: dconf reads the database file itself.
            have = run(["chroot", root, "runuser", "-u", settings.username, "--",
                        "env", "-u", "XDG_RUNTIME_DIR", f"HOME={home}",
                        f"XDG_CONFIG_HOME={home}/.config", "GSETTINGS_BACKEND=dconf",
                        "gsettings", "get", "org.gnome.desktop.input-sources", "sources"],
                       check=False).strip()
            expect(have == settings.gnome_sources_text,
                   f"the user's input sources are {have!r}, not {settings.gnome_sources_text!r}")
            info = database.stat()
            expect(info.st_uid == int(entry[2]), "the user's settings database is not theirs")

    # The machine's identity.
    machine_id = (root / "etc/machine-id").read_text().strip() if (root / "etc/machine-id").exists() else ""
    expect(re.fullmatch(r"[0-9a-f]{32}", machine_id) is not None, "the machine ID is missing")
    return problems
