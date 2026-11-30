"""Languages, keyboard layouts and time zones the installer offers, as data.

Everything is read from what the live system itself carries, so the installer
can only offer what the installed system can do:

* languages from glibc's list of supported locales (/usr/share/i18n/SUPPORTED,
  the same list /etc/locale.gen is made from), named with iso-codes
* keyboard layouts from xkeyboard-config's evdev.xml, the list GNOME uses
* time zones from tzdata's zone.tab

Names are translated into the language the installer is shown in through the
gettext catalogs of iso-codes, xkeyboard-config and GNOME Settings. A language
is also named in itself ("Deutsch", "日本語"), so that someone who cannot read
the current language still finds theirs.

Pure functions over file contents, with thin readers on top; nothing here
needs root or writes anything.
"""
from __future__ import annotations

import datetime
import gettext
import json
import re
import unicodedata
import xml.etree.ElementTree as ElementTree
import zoneinfo
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

SUPPORTED = Path("/usr/share/i18n/SUPPORTED")
LOCALE_SOURCES = Path("/usr/share/i18n/locales")
LOCALE_DIR = Path("/usr/share/locale")
ISO_CODES = Path("/usr/share/iso-codes/json")
EVDEV_XML = Path("/usr/share/X11/xkb/rules/evdev.xml")
ZONE_TAB = Path("/usr/share/zoneinfo/zone.tab")
ZONEINFO = Path("/usr/share/zoneinfo")
COLLATION_TABLE = Path("/usr/lib/oboro-installer/collation.json")

DEFAULT_LOCALE = "en_US.UTF-8"
DEFAULT_LAYOUT = "us"
DEFAULT_TIMEZONE = "UTC"


def set_root(root: Path) -> None:
    """Read every file below ``root`` instead of /, for the tests, which run
    against a copy of the live system's data (scripts/image-data.sh)."""
    global SUPPORTED, LOCALE_SOURCES, LOCALE_DIR, ISO_CODES, EVDEV_XML, ZONE_TAB, ZONEINFO, COLLATION_TABLE
    root = Path(root)
    SUPPORTED = root / "usr/share/i18n/SUPPORTED"
    LOCALE_SOURCES = root / "usr/share/i18n/locales"
    LOCALE_DIR = root / "usr/share/locale"
    ISO_CODES = root / "usr/share/iso-codes/json"
    EVDEV_XML = root / "usr/share/X11/xkb/rules/evdev.xml"
    ZONE_TAB = root / "usr/share/zoneinfo/zone.tab"
    ZONEINFO = root / "usr/share/zoneinfo"
    COLLATION_TABLE = root / "usr/lib/oboro-installer/collation.json"
    _iso_json.cache_clear()
    _address_names.cache_clear()
    _collation_table.cache_clear()


# --- sorting -------------------------------------------------------------------
# The lists sort the way the window's language does: "Dänemark" before
# "Deutschland" in German, "Łotwa" after "Luksemburg" in Polish, "Çin" after
# "Cezayir" in Turkish, "Ґана" after "Гана" in Ukrainian. That is glibc's
# collation for the language, but the live system has only en_US compiled, and
# compiling the others would put 2.5 MB per language into every installed
# system. So the ISO build sorts every name the lists can show, once for every
# language of the window, and keeps only the order (write_collation_table).
# Without it (the tests, the demo) names compare without their accents first,
# which is right for most languages.

# The window's languages as it names them when it asks for a catalog
# (catalogLocaleFor in installer/app/lib/state/installer_state.dart), each with
# the glibc locale whose collation sorts its lists.
COLLATIONS = {
    "en": "en_US.UTF-8", "de": "de_DE.UTF-8", "fr": "fr_FR.UTF-8", "es": "es_ES.UTF-8",
    "it": "it_IT.UTF-8", "pt": "pt_PT.UTF-8", "pt_BR": "pt_BR.UTF-8", "nl": "nl_NL.UTF-8",
    "pl": "pl_PL.UTF-8", "tr": "tr_TR.UTF-8", "ru": "ru_RU.UTF-8", "uk": "uk_UA.UTF-8",
    "ja": "ja_JP.UTF-8", "zh_CN": "zh_CN.UTF-8", "zh_TW": "zh_TW.UTF-8", "ko": "ko_KR.UTF-8",
    "ar": "ar_EG.UTF-8",
}


@lru_cache(maxsize=None)
def _collation_table() -> dict:
    try:
        return json.loads(COLLATION_TABLE.read_text())
    except (OSError, ValueError):
        return {}


def _plain_key(text: str) -> tuple:
    """Without accents first, then with them, so that "Dänemark" sorts as
    "Danemark" and right after it."""
    letters = unicodedata.normalize("NFKD", text)
    base = "".join(c for c in letters if not unicodedata.combining(c))
    return (base.casefold(), text.casefold(), text)


def sort_key(ui: str):
    """A key that sorts names the way ``ui``, the window's language, does."""
    table = _collation_table()
    ranks = table.get(ui) or table.get(ui.split("_")[0])
    if not ranks:
        return _plain_key
    # A name the build did not see (not expected) goes after the others.
    return lambda text: (0, ranks[text], ()) if text in ranks else (1, 0, _plain_key(text))


def sorted_names(ui: str) -> set[str]:
    """Every name the lists sort by, in ``ui``."""
    names: set[str] = set()
    for entry in languages(ui):
        names.update((entry["language_name"], entry["country_name"]))
    for layout in keyboards(ui):
        names.add(layout["name"])
        names.update(variant["name"] for variant in layout["variants"])
    for zone in timezones(ui):
        names.update((zone["country_name"], zone["city"]))
    return names


def write_collation_table(path: Path) -> None:
    """For the ISO build (build/configure-rootfs.sh): sorts the names of
    every language of the window by glibc's collation for it, which must be
    loadable (compiled, and found through LOCPATH), and writes the order."""
    import locale as libc_locale
    table = {}
    try:
        for ui, name in COLLATIONS.items():
            libc_locale.setlocale(libc_locale.LC_COLLATE, name)
            ordered = sorted(sorted_names(ui), key=lambda text: (libc_locale.strxfrm(text), text))
            table[ui] = {text: rank for rank, text in enumerate(ordered)}
    finally:
        libc_locale.setlocale(libc_locale.LC_COLLATE, "C")
    Path(path).write_text(json.dumps(table, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


# --- languages -------------------------------------------------------------

@dataclass(frozen=True)
class Locale:
    """One line of glibc's SUPPORTED list, e.g. ``de_DE.UTF-8 UTF-8``."""
    name: str        # what goes into LANG and /etc/locale.gen: "de_DE.UTF-8"
    language: str    # "de"
    territory: str   # "DE", or "" for a locale without one ("eo")
    modifier: str    # "latin" for "sr_RS@latin", else ""

    @property
    def gen_line(self) -> str:
        """The line in /etc/locale.gen that switches this locale on."""
        return f"{self.name} UTF-8"


_LOCALE_NAME = re.compile(
    r"^(?P<language>[a-z]{2,3})(?:_(?P<territory>[A-Z]{2}|[0-9]{3}))?"
    r"(?:\.(?P<codeset>[A-Za-z0-9-]+))?(?:@(?P<modifier>[A-Za-z0-9]+))?$")


def parse_locale_name(name: str) -> Locale | None:
    match = _LOCALE_NAME.match(name)
    if not match:
        return None
    return Locale(name, match["language"], match["territory"] or "", match["modifier"] or "")


def utf8_locales(supported: str) -> list[Locale]:
    """The UTF-8 locales of glibc's SUPPORTED file, in its order.

    Its lines read ``de_DE.UTF-8 UTF-8``, ``aa_ER UTF-8`` (a locale whose only
    character set is UTF-8 carries none in its name) or ``be_BY@latin UTF-8``.
    The first column is the locale's name as locale-gen makes it and as LANG
    names it."""
    found: list[Locale] = []
    seen: set[str] = set()
    for line in supported.splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[1] != "UTF-8" or line.startswith("#"):
            continue
        name = fields[0].rstrip("\\")
        locale = parse_locale_name(name)
        if locale and name not in seen:
            seen.add(name)
            found.append(locale)
    return found


def _translator(domain: str, language: str):
    """gettext for one domain and one UI language; English when there is no
    catalog for it."""
    languages = [language]
    if "_" in language:
        languages.append(language.split("_")[0])
    return gettext.translation(domain, str(LOCALE_DIR), languages=languages, fallback=True).gettext


def ui_language(locale_name: str) -> str:
    """The gettext language for a locale name: "pt_BR" for pt_BR.UTF-8,
    "de" for de_DE.UTF-8 (gettext tries de_DE first anyway)."""
    locale = parse_locale_name(locale_name)
    if locale is None:
        return "en"
    if locale.territory:
        return f"{locale.language}_{locale.territory}"
    return locale.language


@lru_cache(maxsize=None)
def _iso_json(name: str, key: str) -> dict:
    """iso-codes' JSON file as {code: entry}, empty if missing."""
    try:
        data = json.loads((ISO_CODES / f"{name}.json").read_text())
    except (OSError, ValueError):
        return {}
    entries = data.get(key, [])
    table: dict[str, dict] = {}
    for entry in entries:
        for code_key in ("alpha_2", "alpha_3"):
            code = entry.get(code_key)
            if code and code.lower() not in table:
                table[code.lower()] = entry
    return table


# iso-codes lists single languages in ISO 639-3, and groups that glibc also
# has locales for ("ber", the Berber languages) only in 639-2 and 639-5.
_LANGUAGE_TABLES = (("iso_639-3", "639-3"), ("iso_639-2", "639-2"), ("iso_639-5", "639-5"))


def _language_entry(code: str) -> tuple[str, str] | None:
    """(gettext domain, English name) of a language code."""
    for domain, key in _LANGUAGE_TABLES:
        entry = _iso_json(domain, key).get(code.lower())
        if entry and entry.get("name"):
            return domain, entry["name"]
    return None


def language_english_name(code: str) -> str:
    found = _language_entry(code)
    return _plain(found[1]) if found else code


def country_english_name(code: str) -> str:
    entry = _iso_json("iso_3166-1", "3166-1").get(code.lower())
    if not entry:
        return code
    # "common_name" is what people say ("Bolivia" rather than "Bolivia,
    # Plurinational State of").
    return entry.get("common_name") or entry.get("name", code)


def _plain(name: str) -> str:
    """The name people use from an iso-codes name: the first of a list
    ("Panjabi; Punjabi"), without a qualifier in brackets ("Modern Greek
    (1453-)", "Malay (macrolanguage)"); the territory is shown beside it."""
    name = name.split(";")[0].strip()
    plain = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip()
    return plain or name


def language_name(code: str, in_language: str) -> str:
    found = _language_entry(code)
    if not found:
        return code
    domain, english = found
    return _plain(_translator(domain, in_language)(english))


_UNICODE_ESCAPE = re.compile(r"<U([0-9A-Fa-f]{4,6})>")


def _decode_locale_string(text: str) -> str:
    return _UNICODE_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), text)


@lru_cache(maxsize=None)
def _address_names(source: str, depth: int = 0) -> tuple[str, str]:
    """``lang_name`` and ``country_name`` from the LC_ADDRESS section of a
    glibc locale source: the language and the country named in that very
    language ("Deutsch", "Deutschland"; "日本語", "日本"). A section that only
    copies another locale's is followed."""
    try:
        text = (LOCALE_SOURCES / source).read_text(errors="replace")
    except OSError:
        return "", ""
    section = re.search(r"^LC_ADDRESS\s*$(.*?)^END LC_ADDRESS", text, re.MULTILINE | re.DOTALL)
    if not section:
        return "", ""
    body = section.group(1)
    copied = re.search(r'^\s*copy\s+"([^"]+)"', body, re.MULTILINE)
    if copied and depth < 5:
        return _address_names(copied.group(1), depth + 1)

    def field(name: str) -> str:
        match = re.search(rf'^\s*{name}\s+"([^"]*)"', body, re.MULTILINE)
        return _decode_locale_string(match.group(1)).strip() if match else ""

    return field("lang_name"), field("country_name")


def locale_source_name(locale: Locale) -> str:
    """The file in /usr/share/i18n/locales a locale is built from: de_DE for
    de_DE.UTF-8, sr_RS@latin for sr_RS@latin."""
    base = f"{locale.language}_{locale.territory}" if locale.territory else locale.language
    return f"{base}@{locale.modifier}" if locale.modifier else base


def country_name(code: str, in_language: str) -> str:
    return _translator("iso_3166-1", in_language)(country_english_name(code))


def _capitalised(text: str) -> str:
    """Some languages write their own name in lower case ("français", "русский");
    a list entry starts with a capital letter, as in GNOME's own settings.

    Only in Latin, Greek and Cyrillic script: Georgian has capitals in Unicode
    that are not used for this ("ქართული" must stay as it is). And not where
    the name is written with a lower-case prefix on purpose ("isiZulu",
    "siSwati")."""
    if not text:
        return text
    first = text[0]
    if not first.islower():
        return text
    try:
        script = unicodedata.name(first).split()[0]
    except ValueError:
        return text
    if script not in ("LATIN", "GREEK", "CYRILLIC"):
        return text
    word = text.split()[0]
    if any(c.isupper() for c in word[1:]):
        return text
    return first.upper() + text[1:]


def describe_locale(locale: Locale, ui: str) -> dict:
    """A locale as the language list shows it: named in itself and in the
    language the installer is shown in."""
    own = ui_language(locale.name)
    glibc_language, glibc_country = _address_names(locale_source_name(locale))
    native_language = _capitalised(glibc_language or language_name(locale.language, own))
    # The country as GNOME's own region settings name it (iso-codes in the
    # locale's language), and glibc's name where iso-codes has no translation.
    native_country = ""
    if locale.territory:
        native_country = country_name(locale.territory, own)
        if native_country == country_english_name(locale.territory) and glibc_country:
            native_country = glibc_country
    shown_language = _capitalised(language_name(locale.language, ui))
    shown_country = country_name(locale.territory, ui) if locale.territory else ""
    return {
        "locale": locale.name,
        "language": locale.language,
        "territory": locale.territory,
        "modifier": locale.modifier,
        "native_language": native_language,
        "native_country": native_country,
        "language_name": shown_language,
        "country_name": shown_country,
    }


def languages(ui: str, supported: str | None = None) -> list[dict]:
    """Every UTF-8 locale, sorted by its name in the installer's language."""
    if supported is None:
        supported = SUPPORTED.read_text()
    entries = [describe_locale(locale, ui) for locale in utf8_locales(supported)]
    key = sort_key(ui)
    entries.sort(key=lambda e: (key(e["language_name"]), key(e["country_name"]), e["modifier"]))
    return entries


# --- keyboard layouts ------------------------------------------------------

@dataclass(frozen=True)
class Variant:
    name: str          # "nodeadkeys", "" for the layout itself
    description: str   # English, as evdev.xml has it


@dataclass(frozen=True)
class Layout:
    name: str          # "de"
    description: str   # "German"
    variants: tuple[Variant, ...] = ()
    languages: tuple[str, ...] = ()  # ISO 639-2/3 codes evdev.xml lists


def parse_evdev(xml_text: str) -> list[Layout]:
    """The layouts and variants of an xkeyboard-config rules file."""
    root = ElementTree.fromstring(xml_text)
    layouts: list[Layout] = []
    for layout in root.iter("layout"):
        info = layout.find("configItem")
        if info is None:
            continue
        name = (info.findtext("name") or "").strip()
        description = (info.findtext("description") or "").strip()
        if not name or not description or name == "custom":
            continue
        langs = tuple((code.text or "").strip() for code in info.iter("iso639Id"))
        variants = []
        for variant in layout.iter("variant"):
            vinfo = variant.find("configItem")
            if vinfo is None:
                continue
            vname = (vinfo.findtext("name") or "").strip()
            vdesc = (vinfo.findtext("description") or "").strip()
            if vname and vdesc:
                variants.append(Variant(vname, vdesc))
        layouts.append(Layout(name, description, tuple(variants), langs))
    return layouts


# Layouts whose letters are not Latin. Someone who picks one still needs a
# Latin layout for the user name and for most commands, so the installed
# system gets "us" as a second layout (Super+Space switches), the way GNOME's
# own first-run setup does it.
NON_LATIN_LAYOUTS = frozenset({
    "af", "am", "ara", "bd", "bg", "bt", "by", "eg", "et", "ge", "gr", "il", "in", "iq",
    "ir", "kg", "kh", "kz", "la", "lk", "ma", "mk", "mm", "mn", "mv", "my", "np", "pk",
    "rs", "ru", "sy", "th", "tj", "ua", "uz",
})


def needs_latin_companion(layout: str, variant: str = "") -> bool:
    """Whether this layout types non-Latin letters, so that a Latin one has
    to be added beside it. Variants called Latin ("rs(latin)") type Latin."""
    if layout not in NON_LATIN_LAYOUTS:
        return False
    return "latin" not in variant.lower()


def keyboards(ui: str, xml_text: str | None = None) -> list[dict]:
    """Every layout with its variants, translated, sorted by translated name."""
    if xml_text is None:
        xml_text = EVDEV_XML.read_text()
    tr = _translator("xkeyboard-config", ui)
    key = sort_key(ui)
    out = []
    for layout in parse_evdev(xml_text):
        variants = [{"variant": v.name, "name": tr(v.description), "english": v.description,
                     "latin_companion": needs_latin_companion(layout.name, v.name)}
                    for v in layout.variants]
        variants.sort(key=lambda v: key(v["name"]))
        out.append({
            "layout": layout.name,
            "name": tr(layout.description),
            "english": layout.description,
            "latin_companion": needs_latin_companion(layout.name),
            "variants": variants,
        })
    out.sort(key=lambda entry: key(entry["name"]))
    return out


def layout_exists(layouts: list[Layout], layout: str, variant: str = "") -> bool:
    for entry in layouts:
        if entry.name == layout:
            return not variant or any(v.name == variant for v in entry.variants)
    return False


# The layout most people with this locale type on, where it is not simply the
# territory's own layout. Checked against evdev.xml by the tests.
_KEYBOARD_BY_LOCALE = {
    "en_GB": ("gb", ""), "en_IE": ("ie", ""), "cy_GB": ("gb", ""), "gd_GB": ("gb", ""),
    "de_AT": ("at", ""), "de_CH": ("ch", ""), "de_LI": ("ch", ""), "de_BE": ("be", ""),
    "de_LU": ("ch", ""), "de_IT": ("it", ""),
    "fr_CH": ("ch", "fr"), "fr_BE": ("be", ""), "fr_CA": ("ca", ""), "fr_LU": ("ch", "fr"),
    "it_CH": ("ch", "fr"),
    "nl_BE": ("be", ""), "nl_NL": ("us", ""),
    "pt_BR": ("br", ""), "pt_PT": ("pt", ""),
    "ca_ES": ("es", "cat"), "ca_AD": ("es", "cat"), "eu_ES": ("es", ""), "gl_ES": ("es", ""),
    "ast_ES": ("es", "ast"),
    "sv_FI": ("fi", ""), "se_NO": ("no", ""),
    "uk_UA": ("ua", ""), "ru_UA": ("ru", ""), "be_BY": ("by", ""),
    "zh_CN": ("cn", ""), "zh_SG": ("us", ""), "zh_TW": ("tw", ""), "zh_HK": ("us", ""),
    "ko_KR": ("kr", ""), "ja_JP": ("jp", ""),
    "he_IL": ("il", ""), "el_GR": ("gr", ""), "el_CY": ("gr", ""),
    "sr_RS": ("rs", ""), "sr_ME": ("rs", ""), "sr_RS@latin": ("rs", "latin"),
    "bs_BA": ("ba", ""), "hr_HR": ("hr", ""), "sl_SI": ("si", ""), "mk_MK": ("mk", ""),
    "sq_AL": ("al", ""), "sq_MK": ("mk", ""),
    "da_DK": ("dk", ""), "nb_NO": ("no", ""), "nn_NO": ("no", ""), "fo_FO": ("fo", ""),
    "is_IS": ("is", ""), "kl_GL": ("dk", ""),
    "et_EE": ("ee", ""), "lv_LV": ("lv", ""), "lt_LT": ("lt", ""),
    "cs_CZ": ("cz", ""), "sk_SK": ("sk", ""), "hu_HU": ("hu", ""), "pl_PL": ("pl", ""),
    "ro_RO": ("ro", ""), "bg_BG": ("bg", "phonetic"), "tr_TR": ("tr", ""),
    "ka_GE": ("ge", ""), "hy_AM": ("am", ""), "az_AZ": ("az", ""), "kk_KZ": ("kz", ""),
    "ky_KG": ("kg", ""), "tg_TJ": ("tj", ""), "mn_MN": ("mn", ""),
    "fa_IR": ("ir", ""), "th_TH": ("th", ""), "lo_LA": ("la", ""), "km_KH": ("kh", ""),
    "my_MM": ("mm", ""), "si_LK": ("lk", ""), "ne_NP": ("np", ""), "dv_MV": ("mv", ""),
    "mt_MT": ("mt", ""), "ga_IE": ("ie", ""), "lb_LU": ("ch", ""),
    "ur_PK": ("pk", ""), "ps_AF": ("af", "ps"), "ckb_IQ": ("iq", ""),
    "am_ET": ("et", ""),
}
# Languages written in Latin letters whose speakers mostly type on the US
# layout, whatever the territory.
_US_LANGUAGES = frozenset({
    "en", "id", "ms", "fil", "tl", "vi", "sw", "zu", "xh", "af", "haw", "mi", "sm", "to",
    "hi", "bn", "ta", "te", "kn", "ml", "mr", "gu", "pa", "or", "as", "ha", "ig", "yo",
    "so", "om", "ceb", "eo", "ia", "la",
})
_ARABIC_LANGUAGES = frozenset({"ar"})


def default_keyboard(locale_name: str, layouts: list[Layout]) -> tuple[str, str]:
    """(layout, variant) to preselect for a locale."""
    locale = parse_locale_name(locale_name)
    if locale is None:
        return DEFAULT_LAYOUT, ""
    candidates = []
    if locale.modifier:
        candidates.append(_KEYBOARD_BY_LOCALE.get(
            f"{locale.language}_{locale.territory}@{locale.modifier}"))
    candidates.append(_KEYBOARD_BY_LOCALE.get(f"{locale.language}_{locale.territory}"))
    if locale.language in _ARABIC_LANGUAGES:
        candidates.append(("ara", ""))
    if locale.language in _US_LANGUAGES:
        candidates.append(("us", ""))
    if locale.territory:
        candidates.append((locale.territory.lower(), ""))
    candidates.append((locale.language, ""))
    for candidate in candidates:
        if candidate and layout_exists(layouts, *candidate):
            return candidate
    return DEFAULT_LAYOUT, ""


# --- input methods -----------------------------------------------------------

# Languages whose characters no keyboard layout types: an IBus engine turns
# what is typed into them (romaji into kana and kanji, pinyin or zhuyin into
# hanzi, jamo into hangul syllables). Each is installed on the ISO
# (build/portage/sets/distro-input-methods).
def input_method(locale_name: str) -> str | None:
    """The IBus engine a locale's speakers type with, or None."""
    locale = parse_locale_name(locale_name)
    if locale is None:
        return None
    if locale.language == "ja":
        return "anthy"
    if locale.language == "ko":
        return "hangul"
    if locale.language == "zh":
        # Taiwan, Hong Kong and Macao write traditional characters and type
        # them with zhuyin (bopomofo).
        return "libbopomofo" if locale.territory in ("TW", "HK", "MO") else "libpinyin"
    return None


# --- time zones ------------------------------------------------------------

@dataclass(frozen=True)
class Zone:
    zone: str        # "Europe/Berlin"
    country: str     # "DE"
    comment: str = ""  # zone.tab's note for countries with several zones


def parse_zone_tab(text: str) -> list[Zone]:
    zones = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        zones.append(Zone(fields[2].strip(), fields[0].strip(),
                          fields[3].strip() if len(fields) > 3 else ""))
    return zones


# Where a country has several zones, the one most of its people live in, which
# is not always the first one zone.tab lists (it goes west to east, or by
# coordinate). Checked against zone.tab by the tests.
_MAIN_ZONE = {
    "AR": "America/Argentina/Buenos_Aires", "AU": "Australia/Sydney",
    "BR": "America/Sao_Paulo", "CA": "America/Toronto", "CD": "Africa/Kinshasa",
    "CL": "America/Santiago", "CN": "Asia/Shanghai", "DE": "Europe/Berlin",
    "EC": "America/Guayaquil", "ES": "Europe/Madrid", "FM": "Pacific/Pohnpei",
    "GL": "America/Nuuk", "ID": "Asia/Jakarta", "KI": "Pacific/Tarawa",
    "KZ": "Asia/Almaty", "MN": "Asia/Ulaanbaatar", "MX": "America/Mexico_City",
    "MY": "Asia/Kuala_Lumpur", "NZ": "Pacific/Auckland", "PF": "Pacific/Tahiti",
    "PG": "Pacific/Port_Moresby", "PT": "Europe/Lisbon", "RU": "Europe/Moscow",
    "UA": "Europe/Kyiv", "UM": "Pacific/Midway", "US": "America/New_York",
    "UZ": "Asia/Tashkent", "CY": "Asia/Nicosia",
}


def default_timezone(locale_name: str, zones: list[Zone]) -> str:
    locale = parse_locale_name(locale_name)
    if locale is None or not locale.territory:
        return DEFAULT_TIMEZONE
    known = {z.zone for z in zones}
    main = _MAIN_ZONE.get(locale.territory)
    if main in known:
        return main
    for zone in zones:
        if zone.country == locale.territory:
            return zone.zone
    return DEFAULT_TIMEZONE


def utc_offset_minutes(zone: str, now: datetime.datetime | None = None) -> int | None:
    """The zone's offset from UTC right now, from the zone file itself, so
    that the window can show the time there without a time zone database."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if zone == "UTC":
        return 0
    try:
        with (ZONEINFO / zone).open("rb") as handle:
            info = zoneinfo.ZoneInfo.from_file(handle, key=zone)
    except (OSError, ValueError):
        return None
    offset = now.astimezone(info).utcoffset()
    return None if offset is None else int(offset.total_seconds() // 60)


def city_of(zone: str) -> str:
    return zone.rsplit("/", 1)[-1].replace("_", " ")


def timezones(ui: str, text: str | None = None) -> list[dict]:
    """Every zone of zone.tab with its country and city in the installer's
    language, plus UTC, sorted by country and city."""
    if text is None:
        text = ZONE_TAB.read_text()
    tr_zone = _translator("gnome-control-center-2.0-timezones", ui)
    out = []
    for zone in parse_zone_tab(text):
        # GNOME's catalog translates the whole name ("Europe/Berlin" ->
        # "Europa/Berlin"); the city is its last part.
        translated = tr_zone(zone.zone)
        city = city_of(translated if translated != zone.zone else zone.zone)
        out.append({
            "zone": zone.zone,
            "country": zone.country,
            "country_name": country_name(zone.country, ui),
            "city": city,
            "comment": zone.comment,
            "offset_minutes": utc_offset_minutes(zone.zone),
        })
    key = sort_key(ui)
    out.sort(key=lambda e: (key(e["country_name"]), key(e["city"])))
    out.append({"zone": "UTC", "country": "", "country_name": "", "city": "UTC", "comment": "",
                "offset_minutes": 0})
    return out


def zone_exists(zone: str, zoneinfo: Path | None = None) -> bool:
    """A real zone file below zoneinfo, never a path that leads out of it."""
    zoneinfo = ZONEINFO if zoneinfo is None else zoneinfo
    if not zone or zone.startswith("/") or ".." in zone.split("/"):
        return False
    if not re.fullmatch(r"[A-Za-z0-9_+\-]+(/[A-Za-z0-9_+\-]+)*", zone):
        return False
    return (zoneinfo / zone).is_file()


# --- everything at once ------------------------------------------------------

def catalog(ui_locale: str) -> dict:
    """What the installer's pages for language, keyboard and time zone show,
    translated into ``ui_locale``, and what to preselect for each locale."""
    ui = ui_language(ui_locale)
    xml_text = EVDEV_XML.read_text()
    layouts = parse_evdev(xml_text)
    zone_text = ZONE_TAB.read_text()
    zones = parse_zone_tab(zone_text)
    langs = languages(ui)
    defaults = {}
    for entry in langs:
        layout, variant = default_keyboard(entry["locale"], layouts)
        defaults[entry["locale"]] = {
            "layout": layout, "variant": variant,
            "timezone": default_timezone(entry["locale"], zones),
            "input_method": input_method(entry["locale"]),
        }
    return {
        "languages": langs,
        "keyboards": keyboards(ui, xml_text),
        "timezones": timezones(ui, zone_text),
        "defaults": defaults,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3 or sys.argv[1] != "--write-collation":
        sys.exit("usage: python3 -m oboro_installer.catalog --write-collation <file>")
    write_collation_table(Path(sys.argv[2]))
