from oboro_installer.keymap import console_keymap, fix_console_keymap, x11_keyboard

# The rows as Gentoo's systemd ships them (order matters for ties).
TABLE = """# Generated from system-config-keyboard's model list
uk			gb	pc105		-		terminate:ctrl_alt_bksp				en-GB
de			de	pc105		-		terminate:ctrl_alt_bksp				de-DE,de-AT,de
us			us	pc105+inet	-		terminate:ctrl_alt_bksp				en-US,en
de-latin1		de	pc105		-		terminate:ctrl_alt_bksp				-
fr			fr	pc105		-		terminate:ctrl_alt_bksp				fr-FR,fr
us-acentos		us	pc105		intl		terminate:ctrl_alt_bksp				-
de-latin1-nodeadkeys	de	pc105		nodeadkeys	terminate:ctrl_alt_bksp				-
"""


def test_plain_us_layout_is_not_given_dead_keys():
    assert console_keymap(TABLE, "us", "", "pc105") == "us"


def test_us_international_still_gets_its_own_keymap():
    assert console_keymap(TABLE, "us", "intl", "pc105") == "us-acentos"


def test_german_layouts():
    assert console_keymap(TABLE, "de", "", "pc105") == "de"
    assert console_keymap(TABLE, "de", "nodeadkeys", "pc105") == "de-latin1-nodeadkeys"


def test_first_layout_of_a_list_decides_and_unknown_layouts_give_nothing():
    assert console_keymap(TABLE, "gb,us", "", "pc105") == "uk"
    assert console_keymap(TABLE, "xx", "", "pc105") is None


def test_xorg_keyboard_file_is_read():
    conf = '''Section "InputClass"
        Identifier "system-keyboard"
        Option "XkbLayout" "de"
        Option "XkbModel" "pc105"
        Option "XkbVariant" "nodeadkeys"
EndSection'''
    assert x11_keyboard(conf) == {"XkbLayout": "de", "XkbModel": "pc105", "XkbVariant": "nodeadkeys"}


def test_vconsole_keymap_is_replaced_and_other_lines_kept(tmp_path, monkeypatch):
    table = tmp_path / "kbd-model-map"
    table.write_text(TABLE)
    monkeypatch.setattr("oboro_installer.keymap.KBD_MODEL_MAP", table)
    (tmp_path / "etc/X11/xorg.conf.d").mkdir(parents=True)
    (tmp_path / "etc/X11/xorg.conf.d/00-keyboard.conf").write_text(
        'Option "XkbLayout" "us"\nOption "XkbModel" "pc105"\n')
    (tmp_path / "etc/vconsole.conf").write_text("KEYMAP=us-acentos\nFONT=lat9w-16\n")
    assert fix_console_keymap(tmp_path) == "us"
    assert (tmp_path / "etc/vconsole.conf").read_text() == "FONT=lat9w-16\nKEYMAP=us\n"


def test_nothing_is_written_without_a_keyboard_file(tmp_path):
    assert fix_console_keymap(tmp_path) is None
    assert not (tmp_path / "etc/vconsole.conf").exists()
