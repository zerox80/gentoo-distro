from oboro_updater import emerge
from portage_output import ONE_FAILED, TWO_FAILED

PRETEND = """
These are the packages that would be merged, in order:

Calculating dependencies ... done!
Dependency resolution took 3.19 s (backtrack: 0/20).

[binary     U  ] dev-libs/glib-2.86.3-1:2::gentoo [2.86.2:2::gentoo] USE="elf introspection mime xattr -dbus" ABI_X86="(64) -32" 5,112 KiB
[ebuild     U  ] sys-apps/flatpak-1.18.5::gentoo [1.18.4::gentoo] USE="X introspection policykit seccomp systemd -doc -test" 1332 KiB
[binary  N g   ] gui-libs/eglexternalplatform-1.2.1-1::gentoo  40 KiB
[binary   Rg   ] media-libs/libdvdcss-1.4.3-5:1.2::gentoo  USE="-doc" ABI_X86="(64) -32 (-x32)" 90 KiB
[ebuild     UD ] app-misc/demo-1.0-r2:0/1::oboro [1.1:0/1::oboro] 0 KiB
[ebuild  N     ] x11-drivers/nvidia-drivers-595.112.07-r2:0/595::gentoo  USE="X modules" ABI_X86="(64) -32" 438175 KiB

Total: 6 packages (2 upgrades, 1 downgrade, 2 new, 1 reinstall, 3 binaries), Size of downloads: 444,749 KiB

 * IMPORTANT: 17 news items need reading for repository 'gentoo'.
"""


def by_name(updates):
    return {u.name: u for u in updates}


def test_pending_updates_are_read_from_pretend_output():
    updates = by_name(emerge.parse_pretend(PRETEND))
    assert len(updates) == 6
    glib = updates["dev-libs/glib"]
    assert (glib.old, glib.new, glib.action, glib.binary, glib.size_kib) == ("2.86.2", "2.86.3-1", "update", True, 5112)
    flatpak = updates["sys-apps/flatpak"]
    assert (flatpak.old, flatpak.new, flatpak.binary) == ("1.18.4", "1.18.5", False)


def test_new_dependencies_reinstalls_and_downgrades_are_told_apart():
    updates = by_name(emerge.parse_pretend(PRETEND))
    assert updates["gui-libs/eglexternalplatform"].action == "new"
    assert updates["gui-libs/eglexternalplatform"].old == ""
    assert updates["media-libs/libdvdcss"].action == "reinstall"
    assert updates["app-misc/demo"].action == "downgrade"
    assert updates["app-misc/demo"].old == "1.1" and updates["app-misc/demo"].new == "1.0-r2"


def test_slots_and_repositories_are_not_part_of_the_version():
    nvidia = by_name(emerge.parse_pretend(PRETEND))["x11-drivers/nvidia-drivers"]
    assert nvidia.new == "595.112.07-r2" and nvidia.size_kib == 438175


def test_nothing_pending_gives_an_empty_list():
    assert emerge.parse_pretend("Calculating dependencies ... done!\n\nTotal: 0 packages, Size of downloads: 0 KiB\n") == []


def test_progress_lines():
    assert emerge.parse_progress(">>> Emerging binary (3 of 40) dev-libs/glib-2.86.3-1::gentoo") == \
        ("emerging", 3, 40, "dev-libs/glib 2.86.3-1")
    assert emerge.parse_progress(">>> Installing (12 of 40) sys-apps/flatpak-1.18.5::gentoo") == \
        ("installing", 12, 40, "sys-apps/flatpak 1.18.5")
    assert emerge.parse_progress(">>> Fetching (1 of 2) app-arch/unrar-7.3.1::gentoo")[0] == "fetching"
    assert emerge.parse_progress(">>> Jobs: 3 of 40 complete, 1 running") is None
    assert emerge.parse_progress("some compiler output") is None


def test_failed_packages_are_read_from_the_keep_going_summary():
    assert emerge.parse_failed(TWO_FAILED) == ["app-misc/bad", "dev-libs/worse"]
    assert emerge.parse_failed(">>> Completed (3 of 3) x/y-1::gentoo\n") == []


def test_a_single_failed_package_is_found_too():
    assert emerge.parse_failed(ONE_FAILED) == ["app-misc/bad"]


def test_dependency_listings_after_the_summary_are_not_failed_packages():
    """Portage prints "(cat/pkg, ebuild scheduled for merge) pulled in by"
    when it explains a conflict; that is not a failure."""
    output = ONE_FAILED + """
  (dev-libs/other-3:0/0::gentoo, ebuild scheduled for merge) pulled in by
    dev-libs/thing-1 requires >=dev-libs/other-3
"""
    assert emerge.parse_failed(output) == ["app-misc/bad"]


def test_installed_packages_are_counted_from_the_progress_lines():
    assert emerge.merged_count(TWO_FAILED) == 1
    assert emerge.merged_count(">>> Emerging (1 of 1) a/b-1::gentoo\n") == 0
    assert emerge.merged_count("") == 0


def test_looking_and_installing_use_the_same_package_selection():
    for argv in (emerge.pretend_argv(), emerge.fetch_argv(), emerge.install_argv()):
        assert argv[0] == "emerge" and argv[-len(emerge.WORLD):] == emerge.WORLD
    assert "--pretend" in emerge.pretend_argv() and "--pretend" not in emerge.install_argv()
    assert "--keep-going=y" in emerge.install_argv() and "--ask=n" in emerge.install_argv()
