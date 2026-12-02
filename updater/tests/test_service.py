"""The updater's phases against a pretend Portage."""
import json
import time

import pytest

from oboro_updater import service, snapshots, state
from portage_output import BLOCKED_PRETEND, ONE_FAILED, TWO_FAILED

PENDING = "[binary     U  ] dev-libs/glib-2.86.3-1:2::gentoo [2.86.2:2::gentoo] 5,112 KiB\n"
NOTHING = "Total: 0 packages, Size of downloads: 0 KiB\n"


class Machine:
    """Stands in for the commands the updater runs and records them."""

    def __init__(self):
        self.calls = []
        self.pretend = PENDING
        self.pretend_code = 0
        self.results = {}          # first word(s) of a command -> (code, output)
        self.power_cut_at = None   # substring of a command: stop there, like a power cut
        self.fs = None             # a FakeBtrfs: then the root is on btrfs

    def __call__(self, argv, on_line=None):
        line = " ".join(argv)
        self.calls.append(line)
        if self.power_cut_at and self.power_cut_at in line:
            raise KeyboardInterrupt("power cut")
        if self.fs and argv[0] in ("findmnt", "mount", "umount", "sync", "btrfs", "grub-editenv"):
            return self.fs(argv)
        if argv[0] == "findmnt":
            return 0, "/dev/sda2 ext4 0000\n"      # no btrfs: restore points are skipped
        if "--pretend" in argv:
            return self.pretend_code, self.pretend
        for key, result in self.results.items():
            if key in line:
                code, output = result
                for text in output.splitlines():
                    if on_line:
                        on_line(text)
                return code, output
        return 0, ""

    def ran(self, text):
        return [c for c in self.calls if text in c]


@pytest.fixture
def machine(paths):
    # What a check before the click has found: the update the tests install.
    state.write_json(state.STATUS_FILE, {"updates": {"system": [{"name": "dev-libs/glib"}],
                                                     "flatpak": [], "firmware": []}})
    return Machine()


def updater(machine):
    return service.Updater(run=machine, sleep=lambda seconds: None)


def test_check_lists_what_is_pending(machine):
    machine.results["flatpak remote-ls"] = (0, "org.chromium.Chromium\t131\tstable\t100 MB\n")
    status = updater(machine).check()
    assert status["phase"] == "ready"
    assert [u["name"] for u in status["updates"]["system"]] == ["dev-libs/glib"]
    assert [u["name"] for u in status["updates"]["flatpak"]] == ["org.chromium.Chromium"]
    assert machine.ran("emerge --sync") and status["checked_at"]
    assert state.read_json(state.LAST_CHECK_FILE)["phase"] == "ready"


def test_check_without_updates_and_without_sync(machine):
    machine.pretend = NOTHING
    status = updater(machine).check(sync=False)
    assert status["phase"] == "idle" and not machine.ran("--sync")


def test_check_says_so_when_the_machine_is_offline(machine):
    machine.results["emerge --sync"] = (1, "!!! could not resolve host\n")
    status = updater(machine).check()
    assert status["phase"] == "failed" and "online" in status["error"]


def test_offline_is_not_reported_as_up_to_date(machine):
    """emerge-webrsync and emerge both exit 0 without a network; the only
    trace is one line about the package server."""
    machine.pretend = ("!!! [gentoo] Error fetching binhost package info from 'https://example'\n"
                       "!!! [gentoo] <urlopen error [Errno -3] Temporary failure in name resolution>\n"
                       + NOTHING)
    up = updater(machine)
    up.publish(updates={"system": [{"name": "old/result"}], "flatpak": [], "firmware": []},
               checked_at="2026-11-27T10:00:00+0000")
    status = up.check()
    assert status["phase"] == "failed" and "could not be reached" in status["error"]
    # The earlier result is still there, with its date.
    assert status["updates"]["system"] == [{"name": "old/result"}]
    assert status["checked_at"] == "2026-11-27T10:00:00+0000"


def test_an_old_snapshot_after_a_refresh_is_not_reported_as_up_to_date(machine, paths):
    """emerge-webrsync ends without an error when it finds nothing newer
    than what is here, so a network that keeps the newest snapshots away
    would freeze every update while the updater said "up to date"."""
    machine.pretend = NOTHING
    up = updater(machine)
    up.publish(updates={"system": [{"name": "old/result"}], "flatpak": [], "firmware": []},
               checked_at="2026-11-27T10:00:00+0000")
    service.REPO_TIMESTAMP.write_text("1795998900 Mon 30 Nov 2026 12:35:00 AM UTC\n")
    real_time = time.time
    try:
        time.time = lambda: 1795998900 + 5 * 24 * 3600
        status = up.check()
    finally:
        time.time = real_time
    assert status["phase"] == "failed" and "2026-11-30" in status["error"]
    assert status["updates"]["system"] == [{"name": "old/result"}]


def test_a_recent_snapshot_counts_and_one_without_a_date_does_not(machine, paths):
    machine.pretend = NOTHING
    assert updater(machine).check()["phase"] == "idle"
    service.REPO_TIMESTAMP.unlink()
    assert updater(machine).check()["phase"] == "failed"
    # Without refreshing, the age of what is here is no news.
    assert updater(machine).check(sync=False)["phase"] == "idle"


def test_a_check_without_refreshing_does_not_need_the_servers(machine):
    machine.pretend = "!!! [gentoo] Error fetching binhost package info from 'https://example'\n" + PENDING
    assert updater(machine).check(sync=False)["phase"] == "ready"


def test_check_reports_a_dependency_problem_instead_of_an_empty_list(machine):
    machine.pretend = ""
    machine.results["--pretend"] = (1, "")
    def broken(argv, on_line=None):
        if "--pretend" in argv:
            return 1, "emerge: there are no ebuilds to satisfy \"x/y\".\n"
        return Machine.__call__(machine, argv, on_line)
    status = service.Updater(run=broken, sleep=lambda s: None).check(sync=False)
    assert status["phase"] == "failed" and "no ebuilds" in status["error"]


def test_apply_runs_the_phases_in_order_and_cleans_up(machine):
    machine.results["emerge --keep-going"] = (0, ">>> Installing (1 of 1) dev-libs/glib-2.86.3-1::gentoo\n")
    up = updater(machine)
    machine.pretend = NOTHING
    status = up.apply()
    order = [i for i, c in enumerate(machine.calls)]
    fetch = machine.calls.index(machine.ran("--fetchonly")[0])
    install = machine.calls.index(machine.ran("--keep-going")[0])
    flatpak = machine.calls.index(machine.ran("flatpak update")[0])
    assert fetch < install < flatpak and order
    assert status["phase"] == "done" and status["finished_at"]
    assert not state.STATE_FILE.exists()
    assert status["updates"]["system"] == []


def test_progress_is_published_while_installing(machine, paths):
    seen = []
    def watching(argv, on_line=None):
        if "--keep-going=y" in argv:
            on_line(">>> Installing (2 of 5) dev-libs/glib-2.86.3-1::gentoo")
            seen.append(state.read_json(state.STATUS_FILE))
            return 0, ""
        return machine(argv, on_line)
    service.Updater(run=watching, sleep=lambda s: None).apply()
    assert seen[0]["phase"] == "installing"
    assert seen[0]["progress"] == {"current": 2, "total": 5, "item": "dev-libs/glib 2.86.3-1", "step": "installing"}


def test_the_phase_is_on_disk_before_it_starts(machine):
    """What a power cut during the installation leaves behind."""
    machine.power_cut_at = "--keep-going"
    with pytest.raises(KeyboardInterrupt):
        updater(machine).apply()
    saved = state.read_json(state.STATE_FILE)
    assert saved["phase"] == "installing" and saved["started_at"]


def test_resume_redoes_the_interrupted_phase_and_skips_the_finished_ones(machine):
    machine.power_cut_at = "--keep-going"
    with pytest.raises(KeyboardInterrupt):
        updater(machine).apply()

    after = Machine()                      # the machine after it was switched on again
    after.pretend = NOTHING
    status = updater(after).apply(resume=True)
    assert not after.ran("--fetchonly")            # downloading was finished before the cut
    assert after.ran("--keep-going") and after.ran("flatpak update")
    assert status["phase"] == "done" and not state.STATE_FILE.exists()


def test_resume_does_nothing_when_nothing_was_interrupted(machine):
    status = updater(machine).apply(resume=True)
    assert machine.calls == [] and status["phase"] == "idle"


def test_resume_waits_for_the_network(machine):
    machine.power_cut_at = "--fetchonly"
    with pytest.raises(KeyboardInterrupt):
        updater(machine).apply()

    attempts = []
    after = Machine()
    after.pretend = NOTHING
    def flaky(argv, on_line=None):
        if "--fetchonly" in argv:
            attempts.append(1)
            return (1, "network unreachable\n") if len(attempts) < 3 else (0, "")
        return after(argv, on_line)
    status = service.Updater(run=flaky, sleep=lambda s: None).apply(resume=True)
    assert len(attempts) == 3 and status["phase"] == "done"


def test_a_failed_download_is_reported_and_not_retried_at_every_boot(machine):
    machine.results["--fetchonly"] = (1, "network unreachable\n")
    status = updater(machine).apply()
    assert status["phase"] == "failed" and "online" in status["error"]
    assert not machine.ran("--keep-going")
    assert not state.STATE_FILE.exists()


@pytest.mark.parametrize("output, names", [
    (TWO_FAILED, ["app-misc/bad", "dev-libs/worse"]),
    (ONE_FAILED, ["app-misc/bad"]),
], ids=["two failed", "one failed"])
def test_packages_that_fail_do_not_stop_the_others(machine, output, names):
    machine.results["emerge --keep-going"] = (1, output)
    machine.pretend = NOTHING
    status = updater(machine).apply()
    assert status["phase"] == "done" and status["failed_packages"] == names
    # The finishing steps still ran for what was installed.
    assert machine.ran("@preserved-rebuild") and machine.ran("flatpak update")
    assert not state.STATE_FILE.exists()


def test_a_failure_that_cannot_be_read_does_not_hide_what_was_installed(machine):
    """If Portage's summary is not recognised, one package that merged is
    reason enough to go on to the finishing steps."""
    machine.results["emerge --keep-going"] = (
        1, ">>> Completed (1 of 2) sys-apps/ok-1::gentoo\n>>> Emerging (2 of 2) app-misc/bad-2::oboro\n"
           " * something Portage has not said before\n")
    machine.pretend = NOTHING
    status = updater(machine).apply()
    assert status["phase"] == "done" and status["failed_packages"] == ["Some packages"]
    assert machine.ran("@preserved-rebuild")


def test_an_installation_that_cannot_start_is_a_failure(machine):
    machine.results["emerge --keep-going"] = (1, "!!! Multiple package instances within a single package slot\n")
    status = updater(machine).apply()
    assert status["phase"] == "failed" and "Multiple package instances" in status["error"]


def test_two_updaters_do_not_run_at_once(machine):
    first = updater(machine)
    held = first._lock()
    try:
        with pytest.raises(service.UpdateError, match="already running"):
            updater(machine).check()
    finally:
        held.close()


def test_status_is_valid_json_for_the_app(machine):
    updater(machine).check(sync=False)
    status = json.loads(state.STATUS_FILE.read_text())
    assert set(state.empty_status()) <= set(status)


def test_a_restore_point_never_carries_on_with_the_update_it_undoes(machine):
    machine.power_cut_at = "--keep-going"
    with pytest.raises(KeyboardInterrupt):
        updater(machine).apply()
    assert state.STATE_FILE.exists()

    calls = []
    def in_restore_point(argv, on_line=None):
        calls.append(" ".join(argv))
        if argv[0] == "findmnt":
            return 0, "/dev/sda2[/@snapshots/update-20261128-114431] btrfs 1234\n"
        return 0, ""
    status = service.Updater(run=in_restore_point, sleep=lambda s: None).apply(resume=True)
    assert not any("emerge" in c for c in calls)
    assert not state.STATE_FILE.exists() and status["phase"] != "done"


# --- restore points: keeping, and not losing the system ---------------------

POST_UPDATE = "after"
RESTORE = "update-20261128-114431"


def in_restore_point(machine, btrfs, name=RESTORE):
    """The state after the update went wrong and the restore point was started
    from the boot menu: / is the restore point, @ holds the updated system."""
    btrfs.write("@/usr/share/system-version", POST_UPDATE)
    btrfs.restore_point(name, "before")
    btrfs.running = f"@snapshots/{name}"
    machine.fs = btrfs
    return updater(machine)


def replaced(btrfs):
    return [n for n in btrfs.names() if n.startswith("replaced-")]


def test_keeping_a_restore_point_makes_it_the_system_and_sets_the_old_one_aside(machine, btrfs):
    up = in_restore_point(machine, btrfs)
    assert up.keep_snapshot() == RESTORE
    assert btrfs.read("@/usr/share/system-version") == "before"
    assert "subvol=@," in btrfs.read("@/etc/fstab")           # not the restore point's own subvolume
    aside = replaced(btrfs)
    assert len(aside) == 1
    assert btrfs.read(f"@snapshots/{aside[0]}/usr/share/system-version") == POST_UPDATE
    assert btrfs.read(f"@snapshots/{RESTORE}/usr/share/system-version") == "before"
    assert "@.new" not in btrfs.top_level()
    assert up.status["kept_snapshot"] == RESTORE and up.status["restart_required"]


def test_a_keep_that_fails_part_way_leaves_the_system_where_it_was(machine, btrfs):
    """GRUB and the boot menu live in @. Without it the machine cannot start."""
    up = in_restore_point(machine, btrfs)
    btrfs.fail["btrfs subvolume snapshot"] = "ERROR: cannot create snapshot: No space left on device\n"
    with pytest.raises(snapshots.SnapshotError):
        up.keep_snapshot()
    assert btrfs.read("@/usr/share/system-version") == POST_UPDATE
    assert not replaced(btrfs)
    assert "@.new" not in btrfs.top_level()
    # Nothing changed, so the user may try again once there is room.
    btrfs.fail.clear()
    assert up.keep_snapshot() == RESTORE
    assert btrfs.read("@/usr/share/system-version") == "before"


def test_a_restore_point_without_an_fstab_is_not_swapped_in(machine, btrfs):
    up = in_restore_point(machine, btrfs)
    (btrfs.top / "@snapshots" / RESTORE / "etc/fstab").unlink()
    with pytest.raises(snapshots.SnapshotError):
        up.keep_snapshot()
    assert btrfs.read("@/usr/share/system-version") == POST_UPDATE
    assert "@.new" not in btrfs.top_level()


def test_the_system_is_put_back_if_the_last_step_of_a_keep_fails(machine, btrfs, monkeypatch):
    up = in_restore_point(machine, btrfs)
    path_class = type(btrfs.top)
    real_rename = path_class.rename

    def rename(self, target):
        if self.name == "@.new":
            raise OSError(5, "Input/output error")
        return real_rename(self, target)

    monkeypatch.setattr(path_class, "rename", rename)
    with pytest.raises(snapshots.SnapshotError):
        up.keep_snapshot()
    assert btrfs.read("@/usr/share/system-version") == POST_UPDATE
    assert not replaced(btrfs)
    assert "@.new" not in btrfs.top_level()


def test_a_cut_off_keep_can_be_finished(machine, btrfs):
    """Power went between setting @ aside and using @.new: a leftover @.new and
    no @ at all. Keeping again builds the system from the restore point."""
    up = in_restore_point(machine, btrfs)
    btrfs.write("@.new/usr/share/system-version", "half")
    (btrfs.top / "@").rename(btrfs.top / "@snapshots" / "replaced-20261128-120000")
    assert up.keep_snapshot() == RESTORE
    assert btrfs.read("@/usr/share/system-version") == "before"
    assert btrfs.read("@snapshots/replaced-20261128-120000/usr/share/system-version") == POST_UPDATE


def test_keeping_twice_in_one_start_does_not_destroy_the_system_set_aside(machine, btrfs):
    """The banner still offered "Keep this state" after the first keep."""
    up = in_restore_point(machine, btrfs)
    up.keep_snapshot()
    aside = replaced(btrfs)
    assert len(aside) == 1
    with pytest.raises(service.UpdateError, match="already kept"):
        updater(machine).keep_snapshot()
    assert replaced(btrfs) == aside
    assert btrfs.read(f"@snapshots/{aside[0]}/usr/share/system-version") == POST_UPDATE


def test_the_kept_restore_point_is_known_until_the_restart(machine, btrfs, paths):
    up = in_restore_point(machine, btrfs)
    up.keep_snapshot()
    again = updater(machine)
    again.boot()                                          # e.g. the service restarted
    assert again.status["kept_snapshot"] == RESTORE and again.status["restart_required"]

    (paths / "boot_id").write_text("a1b2c3d4-0000-4000-8000-000000000002\n")
    btrfs.running = "@"                                   # the next start, on the kept system
    later = updater(machine)
    later.boot()
    assert later.status["kept_snapshot"] is None and not later.status["restart_required"]


def test_older_systems_set_aside_are_removed_only_after_a_keep_worked(machine, btrfs):
    up = in_restore_point(machine, btrfs)
    btrfs.write("@snapshots/replaced-20260101-000000/usr/share/system-version", "ancient")
    btrfs.fail["btrfs subvolume snapshot"] = "ERROR: No space left on device\n"
    with pytest.raises(snapshots.SnapshotError):
        up.keep_snapshot()
    assert "replaced-20260101-000000" in btrfs.names()
    btrfs.fail.clear()
    up.keep_snapshot()
    assert "replaced-20260101-000000" not in btrfs.names()
    assert len(replaced(btrfs)) == 1


# --- a restore point is not a place to update ---------------------------------

def restore_points(btrfs):
    return [n for n in btrfs.names() if n.startswith("update-")]


def test_updates_are_not_installed_from_a_restore_point(machine, btrfs):
    up = in_restore_point(machine, btrfs)
    with pytest.raises(service.UpdateError, match="restore point"):
        up.apply()
    assert not machine.ran("emerge") and not machine.ran("flatpak")
    assert restore_points(btrfs) == [RESTORE]


def test_a_check_in_a_restore_point_does_not_offer_updates(machine, btrfs):
    up = in_restore_point(machine, btrfs)
    status = up.check()
    assert status["phase"] == "idle" and "restore point" in status["message"]
    assert not machine.ran("emerge") and not state.LAST_CHECK_FILE.exists()


def test_the_restore_point_in_use_is_never_pruned():
    names = [f"update-2026110{i}-120000" for i in range(1, 6)]
    assert snapshots.to_prune(names, keep=3, running=names[0]) == [names[1]]
    assert snapshots.to_prune(names, keep=3) == names[:2]


def test_a_restore_point_cannot_be_snapshotted(machine, btrfs):
    in_restore_point(machine, btrfs)
    with pytest.raises(snapshots.SnapshotError):
        snapshots.Snapshots(btrfs).create("update-20261129-100000")


# --- restore points are made for updates that go ahead ---------------------------

def old_restore_points(btrfs):
    names = [f"update-2026110{i}-120000" for i in range(1, 4)]
    for name in names:
        btrfs.restore_point(name)
    return names


def test_a_download_that_fails_leaves_no_restore_point_and_costs_no_old_one(machine, btrfs):
    machine.fs = btrfs
    old = old_restore_points(btrfs)
    machine.results["--fetchonly"] = (1, "!!! Fetch failed for dev-libs/glib: network unreachable\n")
    for _ in range(3):
        status = updater(machine).apply()
        assert status["phase"] == "failed"
    assert restore_points(btrfs) == old
    assert status["snapshot"] is None


def test_a_conflict_is_not_reported_as_being_offline(machine, btrfs):
    machine.fs = btrfs
    machine.results["--fetchonly"] = (1, BLOCKED_PRETEND)
    status = updater(machine).apply()
    assert status["phase"] == "failed"
    assert "online" not in status["error"] and "installed at the same time" in status["error"]
    assert "wiki.gentoo.org" not in status["error"]


def test_a_network_failure_is_still_called_one(machine):
    machine.results["--fetchonly"] = (1, "!!! Fetch failed for dev-libs/glib: network unreachable\n")
    assert "online" in updater(machine).apply()["error"]


def test_old_restore_points_go_once_the_download_worked(machine, btrfs):
    machine.fs = btrfs
    machine.pretend = NOTHING
    old = old_restore_points(btrfs)
    status = updater(machine).apply()
    assert status["phase"] == "done"
    kept = restore_points(btrfs)
    assert len(kept) == 3 and old[0] not in kept and status["snapshot"] in kept
    assert f"oboro-{status['snapshot']}" in btrfs.read("@/boot/grub/custom.cfg")
    assert f"oboro-{old[0]}" not in btrfs.read("@/boot/grub/custom.cfg")


def test_the_top_level_of_the_volume_is_never_mounted_where_programs_could_run_from_it(machine, btrfs):
    machine.fs = btrfs
    machine.pretend = NOTHING
    assert updater(machine).apply()["phase"] == "done"
    mounts = btrfs.ran("mount -o")
    assert mounts
    for line in mounts:
        assert "nosuid" in line and "nodev" in line and "noexec" in line


def full_disk(*_args, **_kwargs):
    raise OSError(28, "No space left on device")


def test_a_boot_menu_that_cannot_be_written_is_reported_and_leaves_nothing_half_done(machine, btrfs, monkeypatch):
    machine.fs = btrfs
    monkeypatch.setattr(snapshots, "custom_cfg", full_disk)
    status = updater(machine).apply()
    assert status["phase"] == "failed"
    assert "boot menu" in status["error"]
    assert not state.STATE_FILE.exists()            # no restart picks the update up again


def test_a_boot_menu_that_cannot_be_written_while_tidying_up_does_not_stop_the_update(machine, btrfs, monkeypatch):
    machine.fs = btrfs
    machine.pretend = NOTHING
    real = snapshots.custom_cfg
    calls = []

    def fails_the_second_time(*args, **kwargs):
        calls.append(1)
        if len(calls) > 1:                          # the one after the download: pruning
            raise OSError(28, "No space left on device")
        return real(*args, **kwargs)

    monkeypatch.setattr(snapshots, "custom_cfg", fails_the_second_time)
    status = updater(machine).apply()
    assert len(calls) > 1
    assert status["phase"] == "done"


def test_a_disk_error_in_a_phase_ends_in_a_message_and_not_in_a_hanging_status(machine, monkeypatch):
    def broken(self, work, resume):
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(service.Updater, "_phase_installing", broken)
    status = updater(machine).apply()
    assert status["phase"] == "failed"
    assert "Input/output error" in status["error"]
    assert not state.STATE_FILE.exists()


# --- looking: a conflict is an error ---------------------------------------------

def test_a_dependency_conflict_is_an_error_even_though_packages_are_listed(machine):
    """With blockers Portage prints the merge list and exits 1."""
    machine.pretend, machine.pretend_code = BLOCKED_PRETEND, 1
    status = updater(machine).check(sync=False)
    assert status["phase"] == "failed"
    assert "installed at the same time" in status["error"]
    assert status["updates"]["system"] == []
    assert "wiki.gentoo.org" not in status["error"]


# --- restart_required --------------------------------------------------------------

@pytest.fixture
def new_kernel(monkeypatch):
    monkeypatch.setattr(service, "newest_kernel", lambda: "6.18.65-gentoo-dist-bin")


def test_the_restart_note_goes_away_once_the_new_kernel_runs(machine):
    state.write_json(state.LAST_CHECK_FILE, {"phase": "done", "restart_required": True,
                                             "updates": {"system": [], "flatpak": [], "firmware": []}})
    state.STATUS_FILE.unlink(missing_ok=True)          # after the restart /run is empty
    up = updater(machine)
    assert up.status["restart_required"]               # restored from the disk
    up.boot()
    assert not up.status["restart_required"]
    assert not state.read_json(state.STATUS_FILE)["restart_required"]


def test_a_check_recomputes_the_restart_note(machine):
    up = updater(machine)
    up.publish(restart_required=True)
    assert not up.check(sync=False)["restart_required"]


def test_a_newer_kernel_than_the_running_one_needs_a_restart(machine, new_kernel):
    assert updater(machine).check(sync=False)["restart_required"]
    after = updater(machine)
    after.boot()
    assert after.status["restart_required"]


# --- Flatpak -------------------------------------------------------------------------

def test_a_failed_flatpak_check_is_not_reported_as_nothing_to_update(machine):
    up = updater(machine)
    up.publish(updates={"system": [], "flatpak": [{"name": "org.chromium.Chromium"}], "firmware": []})
    machine.pretend = NOTHING
    machine.results["flatpak remote-ls"] = (1, "error: Unable to load summary from remote flathub\n")
    status = up.check(sync=False)
    assert [a["name"] for a in status["updates"]["flatpak"]] == ["org.chromium.Chromium"]
    assert status["notes"] == ["Flatpak applications could not be checked."]
    assert status["phase"] == "ready"


def test_nothing_found_and_a_failed_flatpak_check_is_not_up_to_date(machine):
    up = updater(machine)
    up.publish(updates={"system": [], "flatpak": [], "firmware": []})
    machine.pretend = NOTHING
    machine.results["flatpak remote-ls"] = (1, "error: Unable to load summary from remote flathub\n")
    status = up.check(sync=False)
    assert status["phase"] == "idle" and status["notes"]


def test_a_failed_flatpak_update_is_reported_and_the_list_kept(machine):
    machine.pretend = NOTHING
    up = updater(machine)
    up.publish(updates={"system": [{"name": "dev-libs/glib"}],
                        "flatpak": [{"name": "org.chromium.Chromium"}], "firmware": []})
    machine.results["flatpak update"] = (1, "error: Failed to install org.chromium.Chromium: Connection refused\n")
    status = up.apply()
    assert status["phase"] == "done"
    assert status["failed_packages"] == ["Flatpak applications"]
    assert [a["name"] for a in status["updates"]["flatpak"]] == ["org.chromium.Chromium"]
    assert status["updates"]["system"] == []


def test_a_flatpak_failure_is_added_to_the_packages_that_failed(machine):
    machine.pretend = NOTHING
    machine.results["emerge --keep-going"] = (1, ONE_FAILED)
    machine.results["flatpak update"] = (1, "error: no network\n")
    assert updater(machine).apply()["failed_packages"] == ["app-misc/bad", "Flatpak applications"]


def test_the_failed_packages_survive_a_power_cut_before_the_finishing_phase(machine):
    machine.results["emerge --keep-going"] = (1, ONE_FAILED)
    machine.power_cut_at = "flatpak update"
    with pytest.raises(KeyboardInterrupt):
        updater(machine).apply()
    after = Machine()
    after.pretend = NOTHING
    assert updater(after).apply(resume=True)["failed_packages"] == ["app-misc/bad"]


# --- firmware ------------------------------------------------------------------------

FIRMWARE = json.dumps({"Devices": [{"Name": "UEFI dbx", "DeviceId": "362301da643102b9f38477387e2193e57abaa590",
                                    "Releases": [{"Version": "371"}]}]})


def test_firmware_alone_is_nothing_to_install(machine):
    up = updater(machine)
    up.publish(updates={"system": [], "flatpak": [], "firmware": []})
    machine.pretend = NOTHING
    machine.results["fwupdmgr"] = (0, FIRMWARE)
    status = up.check(sync=False)
    assert status["phase"] == "idle"
    assert [f["name"] for f in status["updates"]["firmware"]] == ["UEFI dbx"]
    assert state.pending_count(status) == 0


def test_installing_with_only_firmware_pending_changes_nothing(machine, btrfs):
    machine.fs = btrfs
    for name in ("update-20261101-120000", "update-20261102-120000", "update-20261103-120000"):
        btrfs.restore_point(name)
    state.write_json(state.STATUS_FILE, {"updates": {"system": [], "flatpak": [],
                                                      "firmware": [{"name": "UEFI dbx", "new": "371"}]}})
    status = updater(machine).apply()
    assert status["phase"] == "idle" and "nothing to install" in status["message"].lower()
    assert len(restore_points(btrfs)) == 3
    assert not machine.ran("emerge") and not machine.ran("flatpak update")
    assert not state.STATE_FILE.exists()


def test_the_window_source_is_valid_python():
    """The window needs GTK and is not run here; at least it must parse."""
    from pathlib import Path
    source = Path(__file__).resolve().parent.parent / "gui" / "oboro_update.py"
    compile(source.read_text(), str(source), "exec")


# --- Secure Boot ---------------------------------------------------------------

def test_with_secure_boot_set_up_the_signatures_are_renewed_after_installing(machine, paths):
    service.SECUREBOOT_CONFIG.parent.mkdir(parents=True)
    service.SECUREBOOT_CONFIG.write_text("ESP=/boot/efi\n")
    machine.pretend = NOTHING
    status = updater(machine).apply()
    assert status["phase"] == "done"
    refresh, = machine.ran("secureboot refresh")
    assert machine.calls.index(refresh) > machine.calls.index(machine.ran("emerge --keep-going")[0])


def test_without_secure_boot_nothing_is_signed(machine):
    machine.pretend = NOTHING
    updater(machine).apply()
    assert not machine.ran("secureboot")


def test_signatures_that_cannot_be_renewed_are_named(machine, paths):
    service.SECUREBOOT_CONFIG.parent.mkdir(parents=True)
    service.SECUREBOOT_CONFIG.write_text("ESP=/boot/efi\n")
    machine.results["secureboot refresh"] = (1, "secureboot: /boot/kernel-x could not be signed\n")
    machine.pretend = NOTHING
    status = updater(machine).apply()
    assert "Secure Boot signatures" in status["failed_packages"]


# --- the boot menu after an update -------------------------------------------

@pytest.fixture
def boot(paths, machine):
    """A /boot with GRUB's menu on it, on a machine with an update to install."""
    grub = paths / "boot/grub"
    grub.mkdir(parents=True)
    (grub / "grub.cfg").write_text("the menu before the update\n")
    return paths / "boot"


class MenuMachine(Machine):
    menu = "the menu after the update\n"

    def __call__(self, argv, on_line=None):
        code, output = super().__call__(argv, on_line)
        if argv[0] == "grub-mkconfig" and code == 0:
            open(argv[2], "w").write(self.menu)
        return code, output


def test_the_boot_menu_is_made_anew_after_installing(paths, boot):
    machine = MenuMachine()
    updater(machine).apply()
    assert (boot / "grub/grub.cfg").read_text() == MenuMachine.menu
    # Never told to write on /boot itself.
    (call,) = machine.ran("grub-mkconfig")
    assert str(boot) not in call


def test_a_link_left_as_the_boot_menu_is_not_written_through(paths, boot):
    target = paths / "etc/profile.d/planted.sh"
    target.parent.mkdir(parents=True)
    target.write_text("# a file of the system\n")
    (boot / "grub/grub.cfg").unlink()
    (boot / "grub/grub.cfg").symlink_to(target)
    updater(MenuMachine()).apply()
    assert target.read_text() == "# a file of the system\n"
    assert not (boot / "grub/grub.cfg").is_symlink()
    assert (boot / "grub/grub.cfg").read_text() == MenuMachine.menu


def test_a_boot_menu_that_could_not_be_made_is_named_and_the_old_one_stays(paths, boot):
    machine = MenuMachine()
    machine.results["grub-mkconfig"] = (1, "error: out of disk space\n")
    updater(machine).apply()
    status = state.load_status()
    assert status["phase"] == "done" and status["failed_packages"] == ["Boot menu"]
    assert (boot / "grub/grub.cfg").read_text() == "the menu before the update\n"
    assert "The boot menu was not made anew" in state.LOG_FILE.read_text()


def test_everything_that_failed_while_finishing_is_named_together(paths, boot):
    (paths / "etc/secureboot").mkdir(parents=True)
    service.SECUREBOOT_CONFIG.write_text("ESP=/boot/efi\n")
    machine = MenuMachine()
    machine.results["flatpak update"] = (1, "error: no network\n")
    machine.results[f"{service.SECUREBOOT_TOOL} refresh"] = (1, "secureboot: no key\n")
    machine.results["grub-mkconfig"] = (1, "error\n")
    updater(machine).apply()
    assert state.load_status()["failed_packages"] == ["Flatpak applications", "Secure Boot signatures", "Boot menu"]


def test_without_a_boot_menu_none_is_made(machine, paths):
    updater(machine).apply()
    assert not machine.ran("grub-mkconfig")
