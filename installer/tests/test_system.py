"""Setting up the copied system: language, keyboard, time zone, name, user.

The commands that would run inside the installed system (locale-gen,
useradd, chpasswd, ...) are played by a stand-in that changes the files the
way the real ones do, so that ``verify`` can be shown to catch every way a
setting can go wrong. The real commands run in the VM tests.
"""
import os
import re
import secrets
import stat
from pathlib import Path

import pytest

from oboro_installer import catalog, keymap, system

# Columns as in systemd's file: console keymap, X11 layout, model, variant.
KBD_MODEL_MAP = """\
# Generated
us                      us              pc105           -               terminate:ctrl_alt_bksp
us-acentos              us              pc105           intl            terminate:ctrl_alt_bksp
de                      de              pc105           -               terminate:ctrl_alt_bksp
de-latin1-nodeadkeys    de              pc105           nodeadkeys      terminate:ctrl_alt_bksp
fr                      fr              pc105           -               terminate:ctrl_alt_bksp
ru                      ru              pc105           -               terminate:ctrl_alt_bksp
"""


def settings(**changes):
    values = dict(locale="de_DE.UTF-8", layout="de", variant="nodeadkeys",
                  timezone="Europe/Berlin", hostname="oboro", fullname="Jana Müller",
                  username="jana", autologin=False)
    values.update(changes)
    return system.Settings(**values)


# --- the settings themselves ----------------------------------------------------

def test_a_latin_layout_is_installed_alone():
    s = settings()
    assert s.layouts == [("de", "nodeadkeys")]
    assert (s.xkb_layout, s.xkb_variant) == ("de", "nodeadkeys")
    assert s.gnome_sources == [("xkb", "de+nodeadkeys")]


def test_a_non_latin_layout_gets_us_english_beside_it():
    s = settings(layout="ru", variant="")
    assert s.layouts == [("ru", ""), ("us", "")]
    assert (s.xkb_layout, s.xkb_variant) == ("ru,us", "")
    assert s.gnome_sources == [("xkb", "ru"), ("xkb", "us")]


def test_variants_of_two_layouts_are_listed_in_their_order():
    s = settings(layout="ru", variant="phonetic")
    assert (s.xkb_layout, s.xkb_variant) == ("ru,us", "phonetic,")
    assert s.gnome_sources == [("xkb", "ru+phonetic"), ("xkb", "us")]


def test_a_latin_variant_of_a_cyrillic_layout_stays_alone():
    assert settings(layout="rs", variant="latin").layouts == [("rs", "latin")]


def test_settings_from_the_window():
    raw = {"locale": "fr_FR.UTF-8", "layout": "fr", "variant": None, "timezone": "Europe/Paris",
           "hostname": "pc", "fullname": None, "username": "anne", "autologin": 1}
    s = system.settings_from_raw(raw)
    assert (s.variant, s.fullname, s.autologin) == ("", "", True)
    with pytest.raises(system.SettingsError) as error:
        system.settings_from_raw({"locale": "x"})
    assert error.value.codes[0].startswith("settings-incomplete")


@pytest.mark.parametrize("name, ok", [
    ("jana", True), ("j", True), ("_svc", True), ("anna-lena", True), ("a1_2-3", True),
    ("a" * 32, True), ("a" * 33, False), ("Jana", False), ("1jana", False), ("-jana", False),
    ("jana müller", False), ("jana.m", False), ("", False), ("jana\n", False), ("jänä", False),
])
def test_user_names(name, ok):
    assert (system.check_username(name, set()) == []) is ok


def test_a_user_name_that_exists_as_a_user_or_group_is_taken():
    assert system.check_username("wheel", {"wheel"}) == ["username-taken"]
    assert system.check_username("root", system.names_in_use(Path("/nonexistent"))) == ["username-taken"]
    assert system.check_username("live", system.names_in_use(Path("/nonexistent"))) == ["username-taken"]


def test_names_in_use_are_read_from_passwd_and_group(tmp_path):
    (tmp_path / "etc").mkdir()
    (tmp_path / "etc/passwd").write_text("root:x:0:0::/root:/bin/bash\ngdm:x:32:32::/:/sbin/nologin\n")
    (tmp_path / "etc/group").write_text("wheel:x:10:root\n# comment\naudio:x:18:\n")
    assert {"root", "gdm", "wheel", "audio", "live"} <= system.names_in_use(tmp_path)


@pytest.mark.parametrize("name, ok", [
    ("oboro", True), ("janas-laptop", True), ("pc1", True), ("a", True), ("a" * 63, True),
    ("a" * 64, False), ("-pc", False), ("pc-", False), ("PC", False), ("my pc", False),
    ("pc.local", False), ("localhost", False), ("", False), ("ümlaut", False),
])
def test_computer_names(name, ok):
    assert (system.check_hostname(name) == []) is ok


@pytest.mark.parametrize("name, ok", [
    ("Jana Müller", True), ("", True), ("李小龍", True), ("محمد", True), ("O'Brien", True),
    ("Müller, Jana", False), ("a:b", False), ("line\nbreak", False), ("x" * 129, False),
])
def test_full_names(name, ok):
    assert (system.check_fullname(name) == []) is ok


def test_passwords():
    assert system.check_password("") == ["password-empty"]
    assert system.check_password("a\0b") == ["password-invalid"]
    assert system.check_password("1") == []
    assert system.check_password("ein langer Satz mit Ümläuten ✓") == []


def test_check_settings_names_every_problem(tmp_path):
    (tmp_path / "Europe").mkdir()
    (tmp_path / "Europe/Berlin").write_text("TZif")
    locales = catalog.utf8_locales("de_DE.UTF-8 UTF-8\n")
    layouts = [catalog.Layout("de", "German", (catalog.Variant("nodeadkeys", "x"),))]
    ok = system.check_settings(settings(), "pw", locales=locales, layouts=layouts, taken=set(),
                               zoneinfo=tmp_path)
    assert ok == []
    bad = system.check_settings(
        settings(locale="xx_XX.UTF-8", layout="zz", timezone="Mars/Olympus", hostname="-",
                 fullname="a:b", username="Root"),
        "", locales=locales, layouts=layouts, taken=set(), zoneinfo=tmp_path)
    assert bad == ["locale-unknown", "layout-unknown", "timezone-unknown", "hostname-invalid",
                   "fullname-invalid", "username-invalid", "password-empty"]


# --- password -------------------------------------------------------------------

@pytest.mark.parametrize("password", ["geheim", "ein Satz mit Leerzeichen", "Ünïcödé ✓ 日本語",
                                      "x" * 500, "with:colon", "$y$looks-like-a-hash"])
def test_the_password_is_hashed_with_yescrypt_and_only_the_same_password_matches(password):
    hashed = system.hash_password(password)
    assert hashed.startswith("$y$")
    assert password not in hashed
    assert system.password_matches(password, hashed)
    assert not system.password_matches(password + "x", hashed)
    assert not system.password_matches(password[:-1], hashed)


def test_two_hashes_of_one_password_differ():
    assert system.hash_password("same") != system.hash_password("same")


def test_a_locked_or_empty_hash_matches_nothing():
    for hashed in ("", "!", "*", "!$y$abc"):
        assert not system.password_matches("x", hashed)


# --- file contents --------------------------------------------------------------

LOCALE_GEN = """\
# Locales this system can generate.
en_US.UTF-8 UTF-8
# de_DE.UTF-8 UTF-8
# de_AT.UTF-8 UTF-8
# sr_RS@latin UTF-8
"""


def test_the_chosen_locale_is_switched_on_and_nothing_else_changes():
    out = system.enable_locale(LOCALE_GEN, "de_DE.UTF-8 UTF-8")
    lines = out.splitlines()
    assert "de_DE.UTF-8 UTF-8" in lines
    assert "# de_AT.UTF-8 UTF-8" in lines
    assert "en_US.UTF-8 UTF-8" in lines
    assert len(lines) == len(LOCALE_GEN.splitlines())


def test_switching_on_a_locale_twice_changes_nothing():
    once = system.enable_locale(LOCALE_GEN, "de_DE.UTF-8 UTF-8")
    assert system.enable_locale(once, "de_DE.UTF-8 UTF-8") == once


def test_a_locale_with_a_modifier_is_switched_on():
    assert "sr_RS@latin UTF-8" in system.enable_locale(LOCALE_GEN, "sr_RS@latin UTF-8").splitlines()


def test_a_locale_missing_from_the_list_is_added():
    out = system.enable_locale(LOCALE_GEN, "fr_FR.UTF-8 UTF-8")
    assert out.splitlines()[-1] == "fr_FR.UTF-8 UTF-8"


def test_a_prefix_of_another_locale_is_not_mistaken_for_it():
    text = "# de_DE.UTF-8 UTF-8\n# de_DE.UTF-8@euro UTF-8\n"
    out = system.enable_locale(text, "de_DE.UTF-8 UTF-8")
    assert out.splitlines() == ["de_DE.UTF-8 UTF-8", "# de_DE.UTF-8@euro UTF-8"]


@pytest.mark.parametrize("name, listed", [
    ("de_DE.UTF-8", "de_DE.utf8"), ("aa_ER", "aa_ER"), ("sr_RS@latin", "sr_RS@latin"),
    ("ca_ES.UTF-8@valencia", "ca_ES.utf8@valencia"), ("eo", "eo"),
])
def test_locale_names_as_locale_a_lists_them(name, listed):
    assert system.normalised_locale(name) == listed


def test_the_keyboard_file_is_one_localed_and_our_own_reader_accept():
    text = system.xorg_keyboard_conf(settings())
    assert keymap.x11_keyboard(text) == {"XkbLayout": "de", "XkbVariant": "nodeadkeys",
                                         "XkbModel": "pc105"}
    assert '""' not in text
    assert 'Identifier "system-keyboard"' in text and 'MatchIsKeyboard "on"' in text
    assert text.count("Section") == 2  # Section ... EndSection


def test_a_layout_without_a_variant_writes_no_variant_option():
    text = system.xorg_keyboard_conf(settings(layout="fr", variant=""))
    assert "XkbVariant" not in text
    assert keymap.x11_keyboard(text)["XkbLayout"] == "fr"


def test_a_non_latin_layout_is_written_with_us_beside_it():
    text = system.xorg_keyboard_conf(settings(layout="ru", variant=""))
    assert keymap.x11_keyboard(text)["XkbLayout"] == "ru,us"
    assert "XkbVariant" not in text


def test_vconsole_keeps_other_lines_and_has_one_keymap():
    out = system.vconsole_conf("FONT=eurlatgr\nKEYMAP=us\n", "de-latin1-nodeadkeys")
    assert out.splitlines() == ["FONT=eurlatgr", "KEYMAP=de-latin1-nodeadkeys"]
    assert system.vconsole_conf("", "us") == "KEYMAP=us\n"


def test_the_hosts_file_gets_the_name_once_however_often_it_is_written():
    base = "127.0.0.1\tlocalhost\n::1\tlocalhost\n"
    once = system.hosts_file(base, "oboro")
    assert once.splitlines()[:2] == base.splitlines()
    assert "127.0.1.1\toboro" in once.splitlines()
    twice = system.hosts_file(once, "janas-pc")
    assert "127.0.1.1\toboro" not in twice.splitlines()
    assert twice.count("127.0.1.1") == 1 and "127.0.1.1\tjanas-pc" in twice.splitlines()


GDM = """# GDM configuration storage

[daemon]
# Uncomment the line below to force the login screen to use Xorg
#WaylandEnable=false

[security]

[debug]
#Enable=true
"""


def test_gdm_autologin_is_set_in_the_daemon_section_and_comments_stay():
    out = system.set_ini_value(GDM, "daemon", "AutomaticLoginEnable", "True")
    out = system.set_ini_value(out, "daemon", "AutomaticLogin", "jana")
    lines = out.splitlines()
    daemon = lines.index("[daemon]")
    security = lines.index("[security]")
    assert "AutomaticLoginEnable=True" in lines[daemon:security]
    assert "AutomaticLogin=jana" in lines[daemon:security]
    assert "#WaylandEnable=false" in lines and "#Enable=true" in lines


def test_an_ini_value_is_replaced_not_added_twice():
    out = system.set_ini_value("[daemon]\nAutomaticLogin=live\n", "daemon", "AutomaticLogin", "jana")
    assert out == "[daemon]\nAutomaticLogin=jana\n"


def test_an_ini_section_that_is_missing_is_added():
    out = system.set_ini_value("# nothing\n", "daemon", "AutomaticLoginEnable", "False")
    assert out == "# nothing\n\n[daemon]\nAutomaticLoginEnable=False\n"


def test_a_network_of_the_live_user_is_handed_to_the_new_user():
    text = "[connection]\nid=Home\npermissions=user:live:;\n[wifi]\nssid=Home\n"
    out = system.nm_connection_for_user(text, "live", "jana")
    assert "permissions=user:jana:;" in out and "live" not in out
    shared = "[connection]\nid=Office\npermissions=\n"
    assert system.nm_connection_for_user(shared, "live", "jana") == shared


# --- applying to a copied system ----------------------------------------------------

class FakeSystem:
    """Plays the commands that run inside the installed system."""

    def __init__(self, root: Path):
        self.root = root
        self.calls: list[list[str]] = []
        self.stdin: list[str] = []
        self.generated: set[str] = set()
        self.broken: set[str] = set()

    def __call__(self, argv, *, stdin=None, check=True):
        argv = [str(a) for a in argv]
        self.calls.append(argv)
        if stdin is not None:
            self.stdin.append(stdin)
        args = argv[2:] if argv[0] == "chroot" else argv
        name = args[0]
        if name in self.broken:
            return ""
        if name == "systemd-machine-id-setup":
            (self.root / "etc/machine-id").write_text(secrets.token_hex(16) + "\n")
        elif name == "locale-gen":
            for line in (self.root / "etc/locale.gen").read_text().splitlines():
                if line and not line.startswith("#"):
                    self.generated.add(system.normalised_locale(line.split()[0]))
        elif name == "env-update":
            lang = (self.root / "etc/locale.conf").read_text().strip().split("=", 1)[1]
            (self.root / "etc/profile.env").write_text(f"export LANG='{lang}'\n")
        elif name == "locale":
            return "\n".join(sorted(self.generated | {"C", "POSIX"})) + "\n"
        elif name == "useradd":
            user = args[-1]
            groups = args[args.index("--groups") + 1].split(",")
            comment = args[args.index("--comment") + 1] if "--comment" in args else ""
            with (self.root / "etc/passwd").open("a") as f:
                # The uid of whoever runs the tests: the home folder belongs to them.
                f.write(f"{user}:x:{max(os.getuid(), 1000)}:1000:{comment}:/home/{user}:/bin/bash\n")
            with (self.root / "etc/shadow").open("a") as f:
                f.write(f"{user}:!:20000:0:99999:7:::\n")
            lines = (self.root / "etc/group").read_text().splitlines()
            out = []
            for line in lines:
                fields = line.split(":")
                if fields[0] in groups:
                    members = [m for m in fields[3].split(",") if m] + [user]
                    fields[3] = ",".join(members)
                out.append(":".join(fields))
            out.append(f"{user}:x:1000:")
            (self.root / "etc/group").write_text("\n".join(out) + "\n")
            home = self.root / "home" / user
            home.mkdir(parents=True)
            os.chmod(home, 0o755)
        elif name == "/usr/libexec/ibus-engine-anthy" and args[1:] == ["--xml"]:
            return "<engines><engine>\n<name>anthy</name>\n</engine></engines>\n"
        elif name == "/usr/libexec/ibus-engine-libpinyin" and args[1:] == ["--xml"]:
            return ("<engines><engine><name>libpinyin</name></engine>"
                    "<engine><name>libbopomofo</name></engine></engines>\n")
        elif name == "dconf" and args[1] == "compile":
            # The keyfile's sources, kept where the real database would be.
            keyfiles = self.root / args[3].lstrip("/")
            text = "".join(f.read_text() for f in sorted(keyfiles.iterdir()))
            target = self.root / args[2].lstrip("/")
            target.write_text(text)
        elif name == "runuser" and "gsettings" in args:
            user = args[args.index("-u") + 1]
            database = self.root / "home" / user / ".config/dconf/user"
            if not database.exists():
                return ""
            for line in database.read_text().splitlines():
                if line.startswith("sources="):
                    return line.split("=", 1)[1] + "\n"
            return ""
        elif name == "chpasswd":
            user, hashed = stdin.strip().split(":", 1)
            lines = []
            for line in (self.root / "etc/shadow").read_text().splitlines():
                fields = line.split(":")
                if fields[0] == user:
                    fields[1] = hashed
                lines.append(":".join(fields))
            (self.root / "etc/shadow").write_text("\n".join(lines) + "\n")
        return ""


@pytest.fixture
def copied(tmp_path):
    """A copied system, as far as these steps look at it."""
    root = tmp_path / "target"
    (root / "etc/gdm").mkdir(parents=True)
    (root / "etc/locale.gen").write_text(LOCALE_GEN)
    (root / "etc/locale.conf").write_text("LANG=en_US.UTF-8\n")
    (root / "etc/machine-id").write_text("")
    (root / "etc/passwd").write_text("root:x:0:0:root:/root:/bin/bash\n")
    (root / "etc/shadow").write_text("root:*:20000:0:99999:7:::\n")
    (root / "etc/group").write_text("root:x:0:\nwheel:x:10:root\naudio:x:18:\nvideo:x:27:\n"
                                    "lp:x:7:lp\nusers:x:100:\n")
    (root / "etc/hosts").write_text("127.0.0.1\tlocalhost\n::1\tlocalhost\n")
    (root / "etc/gdm/custom.conf").write_text(GDM)
    for zone in ("Europe/Berlin", "Europe/Paris", "UTC"):
        path = root / "usr/share/zoneinfo" / zone
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("TZif")
    components = root / "usr/share/ibus/component"
    components.mkdir(parents=True)
    # As the packages install them: Anthy and libpinyin have a program print
    # their engines, others list them.
    (components / "anthy.xml").write_text(
        '<component><name>org.freedesktop.IBus.Anthy</name>'
        '<engines exec="/usr/libexec/ibus-engine-anthy --xml" /></component>')
    (components / "libpinyin.xml").write_text(
        "<component><name>org.freedesktop.IBus.Libpinyin</name>\n"
        "    <engines exec='/usr/libexec/ibus-engine-libpinyin --xml' /></component>")
    (components / "simple.xml").write_text(
        "<component><engines>\n<engine>\n  <name>xkb:us::eng</name></engine></engines></component>")
    for keymap_name in ("i386/qwertz/de-latin1-nodeadkeys", "i386/qwerty/us", "i386/azerty/fr",
                        "i386/qwerty/ru", "i386/qwerty/jp106"):
        path = root / "usr/share/keymaps" / f"{keymap_name}.map.gz"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
    (root / "home").mkdir()
    (root / "etc/sudoers.d").mkdir()
    return root


def configure(root, s=None, password="geheim", live_root=None):
    fake = FakeSystem(root)
    s = s or settings()
    decided = system.configure(root, s, password, fake, kbd_model_map=KBD_MODEL_MAP,
                               live_root=live_root or root.parent / "live")
    return fake, decided, s


def test_everything_is_set_up_and_verified(copied):
    fake, decided, s = configure(copied)
    assert decided["console_keymap"] == "de-latin1-nodeadkeys"
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_the_steps_report_progress_in_order(copied):
    seen = []
    system.configure(copied, settings(), "pw", FakeSystem(copied), seen.append,
                     kbd_model_map=KBD_MODEL_MAP, live_root=copied.parent / "live")
    assert seen == ["machine-id", "language", "keyboard", "timezone", "hostname", "user", "network"]


def test_the_password_is_in_no_argument_and_no_file_in_clear(copied):
    fake, _, _ = configure(copied, password="Sup3r-Geheim!")
    assert all("Sup3r-Geheim!" not in " ".join(call) for call in fake.calls)
    assert all("Sup3r-Geheim!" not in text for text in fake.stdin)
    for path in copied.rglob("*"):
        if path.is_file():
            assert b"Sup3r-Geheim!" not in path.read_bytes(), path


def test_the_files_have_exactly_the_expected_contents(copied):
    configure(copied)
    assert (copied / "etc/locale.conf").read_text() == "LANG=de_DE.UTF-8\n"
    assert "de_DE.UTF-8 UTF-8" in (copied / "etc/locale.gen").read_text().splitlines()
    assert "en_US.UTF-8 UTF-8" in (copied / "etc/locale.gen").read_text().splitlines()
    assert (copied / "etc/vconsole.conf").read_text() == "KEYMAP=de-latin1-nodeadkeys\n"
    assert os.readlink(copied / "etc/localtime") == "../usr/share/zoneinfo/Europe/Berlin"
    assert (copied / "etc/hostname").read_text() == "oboro\n"
    sudoers = copied / system.SUDOERS_FILE
    assert stat.S_IMODE(sudoers.stat().st_mode) == 0o440
    assert sudoers.read_text().endswith("%wheel ALL=(ALL:ALL) ALL\n")
    home = copied / "home/jana"
    assert stat.S_IMODE(home.stat().st_mode) == 0o700
    assert "AutomaticLoginEnable=False" in (copied / "etc/gdm/custom.conf").read_text()
    assert re.fullmatch(r"[0-9a-f]{32}", (copied / "etc/machine-id").read_text().strip())


def test_the_user_joins_the_administrator_and_device_groups(copied):
    fake, _, _ = configure(copied)
    useradd = next(c for c in fake.calls if "useradd" in c)
    assert useradd[useradd.index("--groups") + 1] == "users,wheel,audio,video,lp"
    assert useradd[useradd.index("--comment") + 1] == "Jana Müller"
    assert useradd[-1] == "jana"


def test_a_missing_optional_group_is_skipped_but_a_missing_wheel_stops(copied):
    (copied / "etc/group").write_text("users:x:100:\nwheel:x:10:\n")
    fake, _, _ = configure(copied)
    useradd = next(c for c in fake.calls if "useradd" in c)
    assert useradd[useradd.index("--groups") + 1] == "users,wheel"
    other = copied.parent / "other"
    other.mkdir()
    (other / "etc").mkdir()
    (other / "etc/group").write_text("users:x:100:\n")
    with pytest.raises(RuntimeError, match="wheel"):
        system.apply_user(other, settings(), "pw", FakeSystem(other))


def test_without_a_full_name_no_comment_is_given(copied):
    fake, decided, s = configure(copied, settings(fullname=""))
    useradd = next(c for c in fake.calls if "useradd" in c)
    assert "--comment" not in useradd
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_automatic_login_when_chosen(copied):
    fake, decided, s = configure(copied, settings(autologin=True))
    gdm = (copied / "etc/gdm/custom.conf").read_text()
    assert "AutomaticLoginEnable=True" in gdm and "AutomaticLogin=jana" in gdm
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_french_with_its_own_console_keymap(copied):
    fake, decided, s = configure(copied, settings(locale="fr_FR.UTF-8", layout="fr", variant="",
                                                  timezone="Europe/Paris"))
    assert decided["console_keymap"] == "fr"
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_russian_with_us_beside_it(copied):
    fake, decided, s = configure(copied, settings(locale="en_US.UTF-8", layout="ru", variant="",
                                                  timezone="UTC"))
    assert keymap.x11_keyboard((copied / system.XORG_KEYBOARD).read_text())["XkbLayout"] == "ru,us"
    assert decided["console_keymap"] == "ru"
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_a_console_keymap_that_does_not_exist_is_never_chosen(copied):
    s = settings(layout="ch", variant="")
    assert system.console_keymap_for(copied, s, KBD_MODEL_MAP) == "us"
    assert not system.keymap_file_exists(copied, "../../etc/passwd")


def test_networks_saved_in_the_live_session_come_along_for_root_only(copied, tmp_path):
    live = tmp_path / "live"
    nm = live / "etc/NetworkManager/system-connections"
    nm.mkdir(parents=True)
    (nm / "Home.nmconnection").write_text("[connection]\nid=Home\npermissions=user:live:;\n")
    (nm / ".keep_net-misc_networkmanager-0").write_text("")
    copied_list = system.apply_networks(copied, settings(), live_root=live)
    assert copied_list == ["Home.nmconnection"]
    target = copied / "etc/NetworkManager/system-connections/Home.nmconnection"
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert "user:jana:" in target.read_text()


# --- verify catches every way a setting can be wrong --------------------------------

def break_locale_conf(root, s):
    (root / "etc/locale.conf").write_text("LANG=en_US.UTF-8\n")


def break_profile(root, s):
    (root / "etc/profile.env").write_text("export LANG='C.UTF-8'\n")


def break_xorg_variant(root, s):
    path = root / system.XORG_KEYBOARD
    path.write_text(path.read_text().replace('"nodeadkeys"', '""'))


def break_xorg_layout(root, s):
    path = root / system.XORG_KEYBOARD
    path.write_text(path.read_text().replace('"XkbLayout" "de"', '"XkbLayout" "us"'))


def break_vconsole(root, s):
    (root / "etc/vconsole.conf").write_text("KEYMAP=us\n")


def break_timezone(root, s):
    (root / "etc/localtime").unlink()
    (root / "etc/localtime").symlink_to("../usr/share/zoneinfo/UTC")


def break_hostname(root, s):
    (root / "etc/hostname").write_text("gentoo\n")


def break_password(root, s):
    text = (root / "etc/shadow").read_text()
    (root / "etc/shadow").write_text(text.replace(f"{s.username}:$y$", f"{s.username}:!$y$"))


def break_wheel(root, s):
    text = (root / "etc/group").read_text()
    (root / "etc/group").write_text(text.replace("wheel:x:10:root,jana", "wheel:x:10:root"))


def break_home(root, s):
    os.chmod(root / "home/jana", 0o755)


def break_sudoers(root, s):
    (root / system.SUDOERS_FILE).unlink()


def break_machine_id(root, s):
    (root / "etc/machine-id").write_text("")


def break_autologin(root, s):
    path = root / "etc/gdm/custom.conf"
    path.write_text(path.read_text().replace("AutomaticLoginEnable=False", "AutomaticLoginEnable=True"))


def break_fullname(root, s):
    text = (root / "etc/passwd").read_text()
    (root / "etc/passwd").write_text(text.replace("Jana Müller", "Jana Muller"))


@pytest.mark.parametrize("breakage, words", [
    (break_locale_conf, "locale.conf"), (break_profile, "profile.env"),
    (break_xorg_variant, "variant"), (break_xorg_layout, "layout"),
    (break_vconsole, "vconsole"), (break_timezone, "localtime"), (break_hostname, "hostname"),
    (break_password, "password"), (break_wheel, "wheel"), (break_home, "home folder"),
    (break_sudoers, "sudo"), (break_machine_id, "machine ID"), (break_autologin, "automatic login"),
    (break_fullname, "full name"),
])
def test_verify_notices(copied, breakage, words):
    fake, decided, s = configure(copied)
    breakage(copied, s)
    problems = system.verify(copied, s, "geheim", fake, decided["console_keymap"])
    assert problems and any(words in p for p in problems), problems


def test_verify_notices_a_locale_that_was_not_generated(copied):
    fake, decided, s = configure(copied)
    fake.generated.discard("de_DE.utf8")
    problems = system.verify(copied, s, "geheim", fake, decided["console_keymap"])
    assert any("not generated" in p for p in problems)


def test_verify_notices_a_wrong_password(copied):
    fake, decided, s = configure(copied, password="right")
    problems = system.verify(copied, s, "wrong", fake, decided["console_keymap"])
    assert any("password" in p for p in problems)


def test_a_time_zone_the_installed_system_lacks_stops_the_installation(copied):
    with pytest.raises(RuntimeError, match="Asia/Tokyo"):
        system.apply_timezone(copied, settings(timezone="Asia/Tokyo"))


# --- input methods ------------------------------------------------------------------

def test_languages_that_need_an_input_method_get_one():
    assert settings(locale="ja_JP.UTF-8", layout="jp", variant="").input_method == "anthy"
    assert settings(locale="zh_CN.UTF-8").input_method == "libpinyin"
    assert settings(locale="zh_TW.UTF-8").input_method == "libbopomofo"
    assert settings(locale="zh_HK.UTF-8").input_method == "libbopomofo"
    assert settings(locale="ko_KR.UTF-8").input_method == "hangul"
    assert settings(locale="de_DE.UTF-8").input_method is None
    assert settings(locale="ru_RU.UTF-8").input_method is None


def test_the_input_method_comes_after_the_layouts():
    s = settings(locale="ja_JP.UTF-8", layout="jp", variant="")
    assert s.gnome_sources == [("xkb", "jp"), ("ibus", "anthy")]
    assert s.gnome_sources_text == "[('xkb', 'jp'), ('ibus', 'anthy')]"
    assert settings().gnome_sources_text == "[('xkb', 'de+nodeadkeys')]"


def test_japanese_gets_anthy_in_the_users_own_settings(copied):
    s = settings(locale="ja_JP.UTF-8", layout="jp", variant="", timezone="UTC")
    fake, decided, s = configure(copied, s)
    database = copied / "home/jana/.config/dconf/user"
    assert "sources=[('xkb', 'jp'), ('ibus', 'anthy')]" in database.read_text()
    assert stat.S_IMODE(database.stat().st_mode) == 0o600
    assert not (copied / "var/tmp/oboro-input-sources").exists()
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_traditional_chinese_gets_bopomofo(copied):
    s = settings(locale="zh_TW.UTF-8", layout="us", variant="", timezone="UTC")
    fake, decided, s = configure(copied, s)
    assert "('ibus', 'libbopomofo')" in (copied / "home/jana/.config/dconf/user").read_text()
    assert system.verify(copied, s, "geheim", fake, decided["console_keymap"]) == []


def test_a_language_without_an_input_method_gets_no_settings_database(copied):
    configure(copied)
    assert not (copied / "home/jana/.config/dconf/user").exists()


def test_an_input_method_the_system_lacks_stops_the_installation(copied):
    s = settings(locale="ko_KR.UTF-8", layout="kr", variant="", timezone="UTC")
    with pytest.raises(RuntimeError, match="hangul"):
        configure(copied, s)


def test_verify_notices_input_sources_that_are_not_the_expected_ones(copied):
    s = settings(locale="ja_JP.UTF-8", layout="jp", variant="", timezone="UTC")
    fake, decided, s = configure(copied, s)
    (copied / "home/jana/.config/dconf/user").write_text("sources=[('xkb', 'jp')]\n")
    problems = system.verify(copied, s, "geheim", fake, decided["console_keymap"])
    assert any("input sources" in p for p in problems)


def test_engines_are_found_in_their_components_and_in_what_their_programs_print(copied):
    fake = FakeSystem(copied)
    assert system.ibus_engines(copied, fake) == {"anthy", "libpinyin", "libbopomofo", "xkb:us::eng"}
    assert ["chroot", str(copied), "/usr/libexec/ibus-engine-anthy", "--xml"] in fake.calls
    assert system.ibus_engine_exists(copied, "libbopomofo", fake)
    assert not system.ibus_engine_exists(copied, "hangul", fake)
    assert not system.ibus_engine_exists(copied, "anth", fake)
    # Without running anything only the listed engines are known.
    assert system.ibus_engines(copied) == {"xkb:us::eng"}


# --- the password of an encrypted disk ---------------------------------------------

def _settings(layout="de", variant=""):
    return system.Settings(locale="de_DE.UTF-8", layout=layout, variant=variant,
                           timezone="Europe/Berlin", hostname="oboro", fullname="", username="jana")


@pytest.mark.parametrize("passphrase, codes", [
    ("", ["passphrase-empty"]),
    ("kurz", ["passphrase-short"]),
    ("1234567", ["passphrase-short"]),
    ("12345678", []),
    ("Grüße aus Köln", []),               # typed with the German console keymap
    ("tab\there!", ["passphrase-invalid"]),
    ("null\0byte!", ["passphrase-invalid"]),
])
def test_disk_passwords_on_a_latin_layout(passphrase, codes):
    assert system.check_passphrase(passphrase, _settings()) == codes


def test_a_non_latin_layout_needs_a_plain_ascii_disk_password():
    # The console starts in the layout's Latin half at the password prompt.
    assert system.check_passphrase("пароль-диска", _settings("ru")) == ["passphrase-not-latin"]
    assert system.check_passphrase("parol-diska-1", _settings("ru")) == []
