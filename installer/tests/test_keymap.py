from oboro_installer.keymap import console_keymap, fix_console_keymap, fix_x11_keyboard, x11_keyboard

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


def test_a_us_variant_without_a_row_gets_the_plain_layout_and_not_the_one_with_dead_keys():
    # "us-acentos" has the model "pc105" the keyboard states, "us" only "pc105+inet":
    # going by the model alone made every unlisted variant a layout with dead keys.
    for variant in ("colemak", "altgr-intl", "euro", "workman", "mac"):
        assert console_keymap(TABLE, "us", variant, "pc105") == "us"


def test_a_variant_that_has_a_row_still_gets_it():
    table = TABLE + "dvorak\t\t\tus\tpc105\t\tdvorak\t\tterminate:ctrl_alt_bksp\t\t\t\t-\n"
    assert console_keymap(table, "us", "dvorak", "pc105") == "dvorak"
    assert console_keymap(table, "us", "intl", "pc105") == "us-acentos"
    assert console_keymap(table, "us", "", "pc105") == "us"


def test_a_layout_without_a_plain_row_and_an_unknown_variant_gives_nothing():
    only_variants = "de-latin1-nodeadkeys\tde\tpc105\t\tnodeadkeys\tterminate:ctrl_alt_bksp\t\t\t\t-\n"
    assert console_keymap(only_variants, "de", "unlisted", "pc105") is None


# What Calamares 3.4.2 writes for German without a variant, to the letter.
CALAMARES_GERMAN = """# Read and parsed by systemd-localed. It's probably wise not to edit this file
# manually too freely.
Section "InputClass"
        Identifier "system-keyboard"
        MatchIsKeyboard "on"
        Option "XkbLayout" "de"
        Option "XkbVariant" ""
EndSection
"""


def _keyboard_file(root, text):
    path = root / "etc/X11/xorg.conf.d/00-keyboard.conf"
    path.parent.mkdir(parents=True)
    path.write_text(text)
    return path


def test_the_empty_variant_that_makes_localed_drop_the_layout_is_removed(tmp_path):
    path = _keyboard_file(tmp_path, CALAMARES_GERMAN)
    assert fix_x11_keyboard(tmp_path) is True
    assert path.read_text() == CALAMARES_GERMAN.replace('        Option "XkbVariant" ""\n', "")
    assert x11_keyboard(path.read_text()) == {"XkbLayout": "de"}
    # Nothing is left to do the second time.
    assert fix_x11_keyboard(tmp_path) is False


def test_a_variant_that_was_picked_is_kept(tmp_path):
    text = CALAMARES_GERMAN.replace('"XkbVariant" ""', '"XkbVariant" "nodeadkeys"')
    path = _keyboard_file(tmp_path, text)
    assert fix_x11_keyboard(tmp_path) is False
    assert path.read_text() == text


def test_every_option_without_a_value_goes_and_the_others_stay(tmp_path):
    text = ('Section "InputClass"\n'
            '        Option "XkbLayout" "us,ru"\n'
            '        Option "XkbModel" ""\n'
            '        Option "XkbVariant" ",phonetic"\n'
            '        Option "XkbOptions" ""\n'
            'EndSection\n')
    path = _keyboard_file(tmp_path, text)
    assert fix_x11_keyboard(tmp_path) is True
    assert path.read_text() == ('Section "InputClass"\n'
                                '        Option "XkbLayout" "us,ru"\n'
                                '        Option "XkbVariant" ",phonetic"\n'
                                'EndSection\n')


def test_no_keyboard_file_is_made_up(tmp_path):
    assert fix_x11_keyboard(tmp_path) is False
    assert not (tmp_path / "etc").exists()


def test_the_console_keymap_is_found_in_the_file_as_calamares_writes_it(tmp_path, monkeypatch):
    table = tmp_path / "kbd-model-map"
    table.write_text(TABLE)
    monkeypatch.setattr("oboro_installer.keymap.KBD_MODEL_MAP", table)
    _keyboard_file(tmp_path, CALAMARES_GERMAN)
    fix_x11_keyboard(tmp_path)
    assert fix_console_keymap(tmp_path) == "de"
