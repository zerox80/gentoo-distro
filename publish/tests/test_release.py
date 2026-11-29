import pytest

from oboro_publish import release
from oboro_publish.release import Image

# "rsync --list-only --no-human-readable" with LC_ALL=C and TZ=UTC.
LISTING = """\
drwxr-xr-x        4096 2026/11/29 16:21:48 .
-rw-r--r--  5297541120 2026/11/29 15:25:48 oboro-0.5-amd64.iso
-rw-r--r--          86 2026/11/29 15:25:54 oboro-0.5-amd64.iso.sha256
-rw-r--r--  5297426432 2026/11/20 09:00:00 oboro-0.4-amd64.iso
-rw-r--r--  5100000000 2026/12/24 09:00:00 oboro-0.10-amd64.iso
-rw-r--r--          87 2026/12/24 09:00:01 oboro-0.10-amd64.iso.sha256
-rw-r--r--        1234 2026/11/01 00:00:00 notes.txt
-rw-r--r--        1234 2026/11/01 00:00:00 other-1.0-amd64.iso
-rw-------   900000000 2026/11/29 15:00:00 .oboro-0.6-amd64.iso.Ab12Cd
drwxr-xr-x        4096 2026/11/01 00:00:00 oboro-0.3-amd64.iso
"""


def test_the_images_of_a_listing_newest_version_first():
    images = release.parse_listing(LISTING, "oboro")
    assert [image.version for image in images] == ["0.10", "0.5", "0.4"]
    assert images[1] == Image("oboro-0.5-amd64.iso", "0.5", 5297541120, "2026-11-29", True)
    assert images[2].has_checksum is False


def test_sizes_with_separators_are_read_too():
    german = "-rw-r--r--  5.297.541.120 2026/11/29 16:25:48 oboro-0.5-amd64.iso\n"
    english = "-rw-r--r--  5,297,541,120 2026/11/29 16:25:48 oboro-0.5-amd64.iso\n"
    assert release.parse_listing(german, "oboro")[0].size == 5297541120
    assert release.parse_listing(english, "oboro")[0].size == 5297541120


def test_an_empty_listing_has_no_images():
    assert release.parse_listing("", "oboro") == []


@pytest.mark.parametrize("name, version", [
    ("oboro-0.5-amd64.iso", "0.5"),
    ("oboro-1.0rc1-amd64.iso", "1.0rc1"),
    ("oboro-0.5-amd64.iso.sha256", None),
    ("other-0.5-amd64.iso", None),
    ("oboro-new-amd64.iso", None),
    ("oboro-0.5-arm64.iso", None),
    (".oboro-0.5-amd64.iso.Ab12Cd", None),
])
def test_the_version_in_a_file_name(name, version):
    assert release.version_of(name, "oboro") == version


def test_versions_sort_as_numbers():
    versions = ["0.9", "0.10", "1.0", "0.5.1", "0.5"]
    assert sorted(versions, key=release.version_key) == ["0.5", "0.5.1", "0.9", "0.10", "1.0"]


def images(*versions):
    return [Image(f"oboro-{version}-amd64.iso", version, 1, "2026-01-01") for version in versions]


def test_only_the_newest_versions_stay():
    held = images("0.3", "0.5", "0.4")
    assert [image.version for image in release.to_remove(held, 1)] == ["0.4", "0.3"]
    assert [image.version for image in release.to_remove(held, 2)] == ["0.3"]
    assert release.to_remove(held, 3) == []
    assert release.to_remove(held, 9) == []


def test_the_version_just_published_stays_whatever_its_number():
    held = images("0.3", "0.5", "0.4")
    assert [image.version for image in release.to_remove(held, 1, current="0.3")] == ["0.5", "0.4"]
    assert [image.version for image in release.to_remove(held, 2, current="0.3")] == ["0.4"]


def test_nothing_may_be_kept_is_refused():
    with pytest.raises(ValueError):
        release.to_remove(images("0.5"), 0)


@pytest.mark.parametrize("size, text", [
    (0, "0 B"), (999, "999 B"), (1000, "1.0 kB"), (3_000_000, "3.0 MB"),
    (5_297_541_120, "5.3 GB"), (2_500_000_000_000, "2.5 TB"), (9_000_000_000_000_000, "9000.0 TB"),
])
def test_sizes_as_people_say_them(size, text):
    assert release.human_size(size) == text
