"""Languages, keyboard layouts and time zones the installer offers.

The tests marked ``image`` read the live system's own data files, copied out
of the rootfs image by scripts/image-data.sh; set OBORO_TEST_ROOT to that copy
(out/image-data). Without it they are skipped, the others still run.
"""
import os
from pathlib import Path

import pytest

from oboro_installer import catalog

ROOT = Path(os.environ.get("OBORO_TEST_ROOT", "/nonexistent")).resolve()
HAVE_IMAGE = (ROOT / "usr/share/i18n/SUPPORTED").is_file()
image = pytest.mark.skipif(not HAVE_IMAGE, reason="OBORO_TEST_ROOT does not hold the image data")

# The installer's own window is translated into these; each must be offered
# with the layout and zone its speakers expect.
UI_LOCALES = {
    "en_US.UTF-8": ("us", "", "America/New_York"),
    "de_DE.UTF-8": ("de", "", "Europe/Berlin"),
    "fr_FR.UTF-8": ("fr", "", "Europe/Paris"),
    "es_ES.UTF-8": ("es", "", "Europe/Madrid"),
    "it_IT.UTF-8": ("it", "", "Europe/Rome"),
    "pt_BR.UTF-8": ("br", "", "America/Sao_Paulo"),
    "pt_PT.UTF-8": ("pt", "", "Europe/Lisbon"),
    "nl_NL.UTF-8": ("us", "", "Europe/Amsterdam"),
    "pl_PL.UTF-8": ("pl", "", "Europe/Warsaw"),
    "tr_TR.UTF-8": ("tr", "", "Europe/Istanbul"),
    "ru_RU.UTF-8": ("ru", "", "Europe/Moscow"),
    "uk_UA.UTF-8": ("ua", "", "Europe/Kyiv"),
    "ja_JP.UTF-8": ("jp", "", "Asia/Tokyo"),
    "zh_CN.UTF-8": ("cn", "", "Asia/Shanghai"),
    "zh_TW.UTF-8": ("tw", "", "Asia/Taipei"),
    "ko_KR.UTF-8": ("kr", "", "Asia/Seoul"),
    "ar_EG.UTF-8": ("ara", "", "Africa/Cairo"),
}


@pytest.fixture
def real(monkeypatch):
    if not HAVE_IMAGE:
        pytest.skip("OBORO_TEST_ROOT does not hold the image data")
    catalog.set_root(ROOT)
    yield
    catalog.set_root(Path("/"))


SUPPORTED_EXCERPT = """\
# comment
aa_ER UTF-8
de_DE.UTF-8 UTF-8
de_DE ISO-8859-1
de_DE@euro ISO-8859-15
sr_RS@latin UTF-8
eo UTF-8
de_DE.UTF-8 UTF-8
"""

EVDEV_EXCERPT = """<?xml version="1.0"?>
<xkbConfigRegistry version="1.1">
  <layoutList>
    <layout>
      <configItem><name>de</name><shortDescription>de</shortDescription>
        <description>German</description>
        <languageList><iso639Id>ger</iso639Id></languageList></configItem>
      <variantList>
        <variant><configItem><name>nodeadkeys</name>
          <description>German (no dead keys)</description></configItem></variant>
      </variantList>
    </layout>
    <layout>
      <configItem><name>ru</name><description>Russian</description></configItem>
      <variantList>
        <variant><configItem><name>phonetic</name>
          <description>Russian (phonetic)</description></configItem></variant>
      </variantList>
    </layout>
    <layout>
      <configItem><name>rs</name><description>Serbian</description></configItem>
      <variantList>
        <variant><configItem><name>latin</name>
          <description>Serbian (Latin)</description></configItem></variant>
      </variantList>
    </layout>
    <layout><configItem><name>us</name><description>English (US)</description></configItem></layout>
    <layout><configItem><name>custom</name><description>A user-defined custom Layout</description></configItem></layout>
  </layoutList>
</xkbConfigRegistry>
"""

ZONE_EXCERPT = """# tzdb
RU\t+5443+02030\tEurope/Kaliningrad\tMSK-01 - Kaliningrad
RU\t+554521+0373704\tEurope/Moscow\tMSK+00 - Moscow area
DE\t+5230+01322\tEurope/Berlin\tmost of Germany
DE\t+4742+00841\tEurope/Busingen\tBusingen
FR\t+4852+00220\tEurope/Paris
"""


# --- parsing ------------------------------------------------------------------

def test_only_utf8_locales_once_each_in_their_order():
    names = [l.name for l in catalog.utf8_locales(SUPPORTED_EXCERPT)]
    assert names == ["aa_ER", "de_DE.UTF-8", "sr_RS@latin", "eo"]


def test_a_locale_name_is_split_into_its_parts():
    locale = catalog.parse_locale_name("sr_RS@latin")
    assert (locale.language, locale.territory, locale.modifier) == ("sr", "RS", "latin")
    assert catalog.parse_locale_name("eo").territory == ""
    assert catalog.parse_locale_name("de_DE.UTF-8").gen_line == "de_DE.UTF-8 UTF-8"
    assert catalog.parse_locale_name("not a locale") is None
    assert catalog.parse_locale_name("../etc") is None


def test_the_gettext_language_of_a_locale():
    assert catalog.ui_language("pt_BR.UTF-8") == "pt_BR"
    assert catalog.ui_language("eo") == "eo"
    assert catalog.ui_language("garbage!") == "en"


def test_layouts_and_variants_are_read_and_the_custom_layout_is_left_out():
    layouts = catalog.parse_evdev(EVDEV_EXCERPT)
    assert [l.name for l in layouts] == ["de", "ru", "rs", "us"]
    assert [v.name for v in layouts[0].variants] == ["nodeadkeys"]
    assert layouts[0].languages == ("ger",)


def test_a_layout_or_variant_that_does_not_exist_is_refused():
    layouts = catalog.parse_evdev(EVDEV_EXCERPT)
    assert catalog.layout_exists(layouts, "de")
    assert catalog.layout_exists(layouts, "de", "nodeadkeys")
    assert not catalog.layout_exists(layouts, "de", "neo")
    assert not catalog.layout_exists(layouts, "xx")
    assert not catalog.layout_exists(layouts, "custom")


def test_non_latin_layouts_get_a_latin_one_beside_them_but_latin_variants_do_not():
    assert catalog.needs_latin_companion("ru")
    assert catalog.needs_latin_companion("ru", "phonetic")
    assert catalog.needs_latin_companion("ara")
    assert not catalog.needs_latin_companion("rs", "latin")
    assert not catalog.needs_latin_companion("de")
    assert not catalog.needs_latin_companion("us")


def test_zone_tab_is_read():
    zones = catalog.parse_zone_tab(ZONE_EXCERPT)
    assert [z.zone for z in zones] == ["Europe/Kaliningrad", "Europe/Moscow", "Europe/Berlin",
                                       "Europe/Busingen", "Europe/Paris"]
    assert zones[2].comment == "most of Germany"
    assert zones[4].comment == ""


def test_the_main_zone_of_a_country_is_where_most_people_live_not_the_first_listed():
    zones = catalog.parse_zone_tab(ZONE_EXCERPT)
    assert catalog.default_timezone("ru_RU.UTF-8", zones) == "Europe/Moscow"
    assert catalog.default_timezone("de_DE.UTF-8", zones) == "Europe/Berlin"
    assert catalog.default_timezone("fr_FR.UTF-8", zones) == "Europe/Paris"
    assert catalog.default_timezone("eo", zones) == "UTC"
    assert catalog.default_timezone("xx_ZZ.UTF-8", zones) == "UTC"


def test_keyboard_defaults_fall_back_to_what_exists():
    layouts = catalog.parse_evdev(EVDEV_EXCERPT)
    assert catalog.default_keyboard("de_DE.UTF-8", layouts) == ("de", "")
    assert catalog.default_keyboard("sr_RS@latin", layouts) == ("rs", "latin")
    # A layout that this excerpt lacks is never offered.
    assert catalog.default_keyboard("fr_FR.UTF-8", layouts) == ("us", "")
    assert catalog.default_keyboard("en_AU.UTF-8", layouts) == ("us", "")
    assert catalog.default_keyboard("nonsense", layouts) == ("us", "")


@pytest.mark.parametrize("zone", ["", "/etc/passwd", "../../etc/passwd", "Europe/../../x",
                                  "Europe/Berlin\n", "Europe//Berlin", "Europe/Ber lin"])
def test_a_zone_that_is_not_a_plain_name_is_refused(zone, tmp_path):
    (tmp_path / "Europe").mkdir()
    (tmp_path / "Europe/Berlin").write_text("TZif")
    assert not catalog.zone_exists(zone, tmp_path)


def test_a_zone_file_that_exists_is_accepted(tmp_path):
    (tmp_path / "Europe").mkdir()
    (tmp_path / "Europe/Berlin").write_text("TZif")
    assert catalog.zone_exists("Europe/Berlin", tmp_path)
    assert not catalog.zone_exists("Europe", tmp_path)
    assert not catalog.zone_exists("Europe/Paris", tmp_path)


def test_names_from_iso_codes_lose_their_qualifiers():
    assert catalog._plain("Modern Greek (1453-)") == "Modern Greek"
    assert catalog._plain("Panjabi; Punjabi") == "Panjabi"
    assert catalog._plain("Malay (macrolanguage)") == "Malay"
    assert catalog._plain("(odd)") == "(odd)"


@pytest.mark.parametrize("given, shown", [
    ("français", "Français"), ("русский", "Русский"), ("ελληνικά", "Ελληνικά"),
    ("ქართული", "ქართული"), ("isiZulu", "isiZulu"), ("siSwati", "siSwati"),
    ("日本語", "日本語"), ("العربية", "العربية"), ("", ""), ("Deutsch", "Deutsch"),
])
def test_capitals_only_where_the_script_has_them_and_the_name_wants_one(given, shown):
    assert catalog._capitalised(given) == shown


def test_locale_source_strings_are_decoded():
    assert catalog._decode_locale_string("<U0044><U0065>utsch") == "Deutsch"
    assert catalog._decode_locale_string("<U65E5><U672C>") == "日本"


def test_the_names_of_a_locale_source_and_of_one_it_copies(tmp_path, monkeypatch):
    (tmp_path / "de_DE").write_text(
        'LC_ADDRESS\ncountry_name "Deutschland"\nlang_name "Deutsch"\nEND LC_ADDRESS\n')
    (tmp_path / "de_LU").write_text('LC_ADDRESS\ncopy "de_DE"\nEND LC_ADDRESS\n')
    monkeypatch.setattr(catalog, "LOCALE_SOURCES", tmp_path)
    catalog._address_names.cache_clear()
    try:
        assert catalog._address_names("de_DE") == ("Deutsch", "Deutschland")
        assert catalog._address_names("de_LU") == ("Deutsch", "Deutschland")
        assert catalog._address_names("missing") == ("", "")
    finally:
        catalog._address_names.cache_clear()


# --- against the live system's data --------------------------------------------

@image
def test_every_ui_language_is_offered_with_its_keyboard_and_zone(real):
    data = catalog.catalog("en_US.UTF-8")
    offered = {entry["locale"] for entry in data["languages"]}
    for locale, (layout, variant, zone) in UI_LOCALES.items():
        assert locale in offered, locale
        assert data["defaults"][locale] == {"layout": layout, "variant": variant, "timezone": zone,
                                            "input_method": catalog.input_method(locale)}, locale


@image
def test_every_locale_gets_a_keyboard_and_a_zone_that_exist(real):
    data = catalog.catalog("en_US.UTF-8")
    layouts = catalog.parse_evdev(catalog.EVDEV_XML.read_text())
    for locale, default in data["defaults"].items():
        assert catalog.layout_exists(layouts, default["layout"], default["variant"]), locale
        assert catalog.zone_exists(default["timezone"]), (locale, default["timezone"])


@image
def test_every_curated_keyboard_exists():
    catalog.set_root(ROOT)
    try:
        layouts = catalog.parse_evdev(catalog.EVDEV_XML.read_text())
        for locale, (layout, variant) in catalog._KEYBOARD_BY_LOCALE.items():
            assert catalog.layout_exists(layouts, layout, variant), (locale, layout, variant)
        names = {l.name for l in layouts}
        assert catalog.NON_LATIN_LAYOUTS <= names, catalog.NON_LATIN_LAYOUTS - names
    finally:
        catalog.set_root(Path("/"))


@image
def test_every_curated_main_zone_is_one_of_its_countrys_zones():
    zones = catalog.parse_zone_tab((ROOT / "usr/share/zoneinfo/zone.tab").read_text())
    by_zone = {z.zone: z.country for z in zones}
    for country, zone in catalog._MAIN_ZONE.items():
        assert by_zone.get(zone) == country, (country, zone)


@image
@pytest.mark.parametrize("locale, language, country", [
    ("de_DE.UTF-8", "Deutsch", "Deutschland"),
    ("fr_FR.UTF-8", "Français", "France"),
    ("es_ES.UTF-8", "Español", "España"),
    ("ru_RU.UTF-8", "Русский", None),
    ("el_GR.UTF-8", "Ελληνικά", "Ελλάδα"),
    ("ja_JP.UTF-8", "日本語", "日本"),
    ("zh_CN.UTF-8", "中文", "中国"),
    ("ko_KR.UTF-8", "한국어", "대한민국"),
    ("ar_EG.UTF-8", "العربية", "مصر"),
    ("uk_UA.UTF-8", "Українська", "Україна"),
    ("tr_TR.UTF-8", "Türkçe", "Türkiye"),
])
def test_each_language_is_named_in_itself(real, locale, language, country):
    entry = next(e for e in catalog.languages("en") if e["locale"] == locale)
    assert entry["native_language"] == language
    if country:
        assert entry["native_country"] == country


@image
def test_no_language_or_country_is_left_without_a_name(real):
    for ui in ("en", "de", "ja", "ar"):
        for entry in catalog.languages(ui):
            assert entry["native_language"] and entry["language_name"], entry
            assert entry["native_language"] != entry["language"], entry
            if entry["territory"]:
                assert entry["country_name"] != entry["territory"], entry


@image
def test_names_are_shown_in_the_language_of_the_installer(real):
    german = {e["locale"]: e for e in catalog.languages("de_DE")}
    assert german["fr_FR.UTF-8"]["language_name"] == "Französisch"
    assert german["fr_FR.UTF-8"]["country_name"] == "Frankreich"
    japanese = {e["locale"]: e for e in catalog.languages("ja_JP")}
    assert japanese["de_DE.UTF-8"]["language_name"] == "ドイツ語"
    keyboards = {k["layout"]: k for k in catalog.keyboards("de_DE")}
    assert keyboards["de"]["name"] == "Deutsch"
    assert any(v["name"] == "Deutsch (ohne Akzenttasten)" for v in keyboards["de"]["variants"])
    zones = {z["zone"]: z for z in catalog.timezones("de_DE")}
    assert zones["Europe/Berlin"]["country_name"] == "Deutschland"
    assert zones["Asia/Tokyo"]["city"] == "Tokio"


@image
def test_the_whole_catalog_is_small_enough_to_send_and_complete(real):
    import json
    data = catalog.catalog("de_DE.UTF-8")
    assert len(data["languages"]) > 300
    assert len(data["keyboards"]) > 90
    assert len(data["timezones"]) > 400
    assert data["timezones"][-1]["zone"] == "UTC"
    assert len(json.dumps(data, ensure_ascii=False)) < 1_000_000


@image
def test_zones_carry_their_offset_from_utc(real):
    import datetime
    winter = datetime.datetime(2026, 1, 15, 12, tzinfo=datetime.timezone.utc)
    summer = datetime.datetime(2026, 7, 15, 12, tzinfo=datetime.timezone.utc)
    assert catalog.utc_offset_minutes("Europe/Berlin", winter) == 60
    assert catalog.utc_offset_minutes("Europe/Berlin", summer) == 120
    assert catalog.utc_offset_minutes("Asia/Kolkata", winter) == 330
    assert catalog.utc_offset_minutes("America/New_York", winter) == -300
    assert catalog.utc_offset_minutes("UTC") == 0
    assert catalog.utc_offset_minutes("Nowhere/Land") is None
    zones = catalog.timezones("en")
    assert all(isinstance(z["offset_minutes"], int) for z in zones)


def test_input_methods_by_locale():
    assert catalog.input_method("ja_JP.UTF-8") == "anthy"
    assert catalog.input_method("ko_KR.UTF-8") == "hangul"
    assert catalog.input_method("zh_CN.UTF-8") == "libpinyin"
    assert catalog.input_method("zh_SG.UTF-8") == "libpinyin"
    assert catalog.input_method("zh_TW.UTF-8") == "libbopomofo"
    assert catalog.input_method("zh_HK.UTF-8") == "libbopomofo"
    assert catalog.input_method("de_DE.UTF-8") is None
    assert catalog.input_method("garbage") is None


@image
def test_the_catalog_names_the_input_method_of_each_locale(real):
    defaults = catalog.catalog("en_US.UTF-8")["defaults"]
    assert defaults["ja_JP.UTF-8"]["input_method"] == "anthy"
    assert defaults["zh_TW.UTF-8"]["input_method"] == "libbopomofo"
    assert defaults["de_DE.UTF-8"]["input_method"] is None


# --- sorting -------------------------------------------------------------------

def test_without_the_build_s_table_accents_do_not_push_names_to_the_end():
    names = ["Dzongkha", "Dänisch", "Dari-Persisch", "Deutsch (Schweiz)", "Deutsch (Österreich)", "Deutsch"]
    assert sorted(names, key=catalog._plain_key) == [
        "Dänisch", "Dari-Persisch", "Deutsch", "Deutsch (Österreich)", "Deutsch (Schweiz)", "Dzongkha"]


def test_the_build_s_order_decides_and_names_it_did_not_see_come_last(tmp_path, monkeypatch):
    table = tmp_path / "collation.json"
    # Polish: Ł is a letter of its own, after L.
    table.write_text('{"pl": {"Litwa": 0, "Luksemburg": 1, "Łotwa": 2, "Madagaskar": 3}}')
    monkeypatch.setattr(catalog, "COLLATION_TABLE", table)
    catalog._collation_table.cache_clear()
    try:
        key = catalog.sort_key("pl")
        assert sorted(["Madagaskar", "Zair", "Łotwa", "Litwa", "Luksemburg"], key=key) == [
            "Litwa", "Luksemburg", "Łotwa", "Madagaskar", "Zair"]
        # pl_PL asks for the same order; a language without a table falls back.
        assert catalog.sort_key("pl_PL")("Łotwa") == key("Łotwa")
        assert catalog.sort_key("de") is catalog._plain_key
    finally:
        catalog._collation_table.cache_clear()


def test_every_language_of_the_window_has_a_collation():
    """The window asks for catalogs by the names catalogLocaleFor gives its
    languages (installer/app/lib/state/installer_state.dart)."""
    import re
    dart = (Path(__file__).parents[1] / "app/lib/state/installer_state.dart").read_text()
    block = re.search(r"const uiLocales = <Locale>\[(.*?)\];", dart, re.S).group(1)
    asked = set()
    for language, country in re.findall(r"Locale\('(\w+)'(?:, '(\w+)')?\)", block):
        # catalogLocaleFor: with a country "pt_BR", Chinese "zh_CN", else the language.
        asked.add(f"{language}_{country}" if country else ("zh_CN" if language == "zh" else language))
    assert len(asked) == 17
    assert asked == set(catalog.COLLATIONS)


def test_the_build_writes_an_order_for_every_language(real, tmp_path, monkeypatch):
    # The real collations are compiled by the ISO build; C.UTF-8 stands in.
    monkeypatch.setattr(catalog, "COLLATIONS", {"de": "C.UTF-8", "uk": "C.UTF-8"})
    out = tmp_path / "collation.json"
    catalog.write_collation_table(out)
    import json
    table = json.loads(out.read_text())
    assert set(table) == {"de", "uk"}
    assert "Deutschland" in table["de"] and "Німеччина" in table["uk"]
    assert sorted(table["de"].values()) == list(range(len(table["de"])))
    # Every name the lists sort by has its place.
    assert catalog.sorted_names("de") == set(table["de"])
