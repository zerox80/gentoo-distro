"""The helper the installer's window talks to: what it says about the disks,
and how it answers on the wire."""
import io
import json
from pathlib import Path

import pytest

from disks import ESP, MS_DATA, MSR, WIN_RE, disk, inventory, live_usb_stick, part, usb_ssd, \
    windows_bitlocker_disk
from diskguard import Firmware
from oboro_installer import engine, hardware, helper, install, system

GIB = 1024**3
NVME = "/dev/nvme0n1"
USB = "/dev/sdb"


def sfdisk_table(*parts, sector=512, first=2048, last=None, size_gib=953):
    """What ``sfdisk --json`` prints: (node, start MiB, size MiB) per partition."""
    last = last if last is not None else int(size_gib * GIB / sector) - 34
    return {"partitiontable": {
        "label": "gpt", "sectorsize": sector, "firstlba": first, "lastlba": last,
        "partitions": [{"node": node, "start": start * 2048, "size": size * 2048}
                       for node, start, size in parts],
    }}


# --- picture of a disk --------------------------------------------------------------

def test_partition_roles():
    inv = inventory(windows_bitlocker_disk(free_linux=True))
    roles = {p.path: helper.partition_role(p) for p in inv.disk(NVME).partitions}
    assert roles == {"/dev/nvme0n1p1": "esp", "/dev/nvme0n1p2": "msr",
                     "/dev/nvme0n1p3": "bitlocker", "/dev/nvme0n1p4": "recovery",
                     "/dev/nvme0n1p5": "linux"}


def test_the_disk_is_drawn_from_start_to_end_with_its_free_space():
    inv = inventory(windows_bitlocker_disk())
    table = sfdisk_table(("/dev/nvme0n1p1", 1, 256), ("/dev/nvme0n1p2", 257, 16),
                         ("/dev/nvme0n1p3", 273, 650 * 1024), ("/dev/nvme0n1p4", 273 + 650 * 1024 + 100 * 1024, 2048))
    segs = helper.segments(inv.disk(NVME), table)
    kinds = [(s["kind"], s.get("role")) for s in segs]
    assert kinds == [("partition", "esp"), ("partition", "msr"), ("partition", "bitlocker"),
                     ("free", None), ("partition", "recovery"), ("free", None)]
    free = segs[3]
    assert free["size"] == 100 * GIB
    starts = [s["start"] for s in segs]
    assert starts == sorted(starts)
    # Nothing overlaps and nothing runs past the end of the disk.
    for a, b in zip(segs, segs[1:]):
        assert a["start"] + a["size"] <= b["start"]
    assert segs[-1]["start"] + segs[-1]["size"] <= inv.disk(NVME).size


def test_gaps_below_a_mebibyte_are_not_drawn():
    inv = inventory(disk("sda", 10, "sata", [part("sda1", 1, "ext4"), part("sda2", 8, "ext4")]))
    table = sfdisk_table(("/dev/sda1", 1, 1024), ("/dev/sda2", 1025, 8 * 1024),
                         last=int(1 * 2048 + 9 * 1024 * 2048) + 1000, size_gib=10)
    segs = helper.segments(inv.disk("/dev/sda"), table)
    assert [s["kind"] for s in segs] == ["partition", "partition"]


def test_an_empty_disk_is_one_free_segment():
    inv = inventory(usb_ssd())
    segs = helper.segments(inv.disk(USB), None)
    assert segs == [{"kind": "free", "start": 0, "size": inv.disk(USB).size, "fstype": ""}]


def test_without_a_readable_table_the_partitions_are_still_shown():
    inv = inventory(windows_bitlocker_disk())
    segs = helper.segments(inv.disk(NVME), None)
    assert [s["path"] for s in segs] == [p.path for p in inv.disk(NVME).partitions]


# --- what the window is told ----------------------------------------------------------

def describe(inv, firmware=Firmware.UEFI, free=0, manifest=None, driver=None):
    return helper.describe(inv, firmware, lambda path: free, lambda path: None,
                           manifest or {}, driver)


def test_the_laptop_is_described_disk_by_disk(laptop):
    data = describe(laptop, free=0)
    by_path = {d["path"]: d for d in data["disks"]}
    assert set(by_path) == {NVME, USB, "/dev/sdc"}
    assert by_path["/dev/sdc"]["selectable"] is False and by_path["/dev/sdc"]["live_medium"]
    assert by_path[USB]["external"] and by_path[USB]["selectable"]
    assert [c["key"] for c in by_path[USB]["choices"]] == ["isolated"]
    assert by_path[NVME]["has_bitlocker"] and by_path[NVME]["has_windows"]
    assert data["has_bitlocker"] and data["firmware"] == "uefi"
    assert data["min_root_bytes"] == 16 * GIB and data["esp_bytes"] == 1024**3


def test_an_isolated_installation_needs_no_tick_and_keeps_the_firmware(laptop):
    usb = next(d for d in describe(laptop)["disks"] if d["path"] == USB)
    choice = usb["choices"][0]
    assert choice["confirmations"] == []
    assert {"kind": "firmware"} in choice["untouched"]
    assert {"kind": "disk", "disk": NVME} in choice["untouched"]
    assert choice["creates_esp"]


def test_erasing_the_windows_disk_asks_for_every_confirmation(laptop):
    nvme = next(d for d in describe(laptop, free=200 * GIB)["disks"] if d["path"] == NVME)
    whole = next(c for c in nvme["choices"] if c["key"] == "whole-disk")
    assert [(c["key"], c["reason"]) for c in whole["confirmations"]] == [
        ("erase", ""), ("windows", "this-disk"), ("recovery-key", "")]
    free = next(c for c in nvme["choices"] if c["key"] == "free-space")
    assert free["free_bytes"] == 200 * GIB and not free["creates_esp"]
    assert [c["key"] for c in free["confirmations"]] == ["recovery-key"]
    kept = next(u for u in free["untouched"] if u["kind"] == "partitions")
    assert kept["partitions"] == [p.path for p in laptop.disk(NVME).partitions]


def test_replacing_a_partition_names_it(laptop):
    inv = inventory(windows_bitlocker_disk(free_linux=True), usb_ssd(), live_usb_stick())
    nvme = next(d for d in describe(inv)["disks"] if d["path"] == NVME)
    replace = next(c for c in nvme["choices"] if c["key"] == "replace:/dev/nvme0n1p5")
    assert replace["root_partition"] == "/dev/nvme0n1p5"
    assert replace["partition_fstype"] == "ext4" and replace["partition_size"] == 200 * GIB
    assert "partition" in [c["key"] for c in replace["confirmations"]]


def test_extras_come_with_their_driver_offer():
    manifest = {"nvidia-current": {"title": "NVIDIA", "description": "Driver."},
                "multimedia": {"title": "Media", "description": "Codecs."}}
    driver = hardware.DriverOffer("nvidia-current", "GeForce RTX 3060", "detected in this computer",
                                  code="detected")
    data = describe(inventory(usb_ssd()), manifest=manifest, driver=driver)
    offered = data["extras"]["offered"]
    assert [(e["key"], e["preselected"]) for e in offered] == [("nvidia-current", True),
                                                              ("multimedia", False)]
    assert data["extras"]["driver"]["code"] == "detected"
    assert data["extras"]["driver"]["device_name"] == "GeForce RTX 3060"


def test_every_hardware_reason_has_a_code():
    supported = {0x2504: [{"name": "RTX 3060"}], 0x1180: [{"name": "GTX 680", "legacybranch": "470.xx"}]}
    card = lambda dev: [hardware.PciDevice("0000:01:00.0", hardware.NVIDIA, dev, 0x030000)]
    assert hardware.nvidia_offer(card(0x2504), supported, {"nvidia-current"}).code == "detected"
    assert hardware.nvidia_offer(card(0x2504), supported, set()).code == "not-on-medium"
    old = hardware.nvidia_offer(card(0x1180), supported, {"nvidia-current"})
    assert (old.code, old.series) == ("legacy-series", "470.xx")
    assert hardware.nvidia_offer(card(0x9999), supported, {"nvidia-current"}).code == "unsupported-card"


def test_verdicts_are_split_into_code_and_detail():
    out = helper.verdict_codes(["target-in-use: /dev/sda is the running system", "odd"])
    assert out == [{"code": "target-in-use", "detail": "/dev/sda is the running system"},
                   {"code": "odd", "detail": ""}]


# --- the wire ---------------------------------------------------------------------

@pytest.fixture
def state_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "STATE_DIR", tmp_path)
    monkeypatch.setattr(engine, "REQUEST_FILE", tmp_path / "request.json")
    monkeypatch.setattr(engine, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr(engine, "LOG_FILE", tmp_path / "install.log")
    monkeypatch.setattr(helper, "LOCK_FILE", tmp_path / "session.lock")
    return tmp_path


def talk(h, *messages):
    for message in messages:
        h.handle_line(message if isinstance(message, str) else json.dumps(message))
    return [json.loads(line) for line in h.out.getvalue().splitlines()]


def test_every_request_gets_an_answer_with_its_id(state_dir):
    h = helper.Helper(io.StringIO())
    answers = talk(h, {"id": 1, "method": "hello"}, {"id": 2, "method": "nonsense"}, "not json",
                   "[1, 2]", {"id": 3, "method": "quit"})
    assert answers[0]["id"] == 1 and answers[0]["result"]["protocol"] == 1
    assert answers[1] == {"id": 2, "error": {"code": "unknown-method", "message": "nonsense"}}
    assert answers[2]["error"]["code"] == "bad-message"
    assert answers[3]["error"]["code"] == "bad-message"
    assert answers[4] == {"id": 3, "result": {"ok": True}}


def test_a_second_helper_only_says_that_one_is_running(state_dir):
    first = helper.Helper(io.StringIO())
    assert first.take_lock()
    second = helper.Helper(io.StringIO())
    assert not second.take_lock()
    answers = talk(second, {"id": 1, "method": "hello"}, {"id": 2, "method": "scan"},
                   {"id": 3, "method": "install", "params": {}})
    assert answers[0]["result"]["already_running"] is True
    assert answers[1]["error"]["code"] == "already-running"
    assert answers[2]["error"]["code"] == "already-running"


def test_the_password_never_reaches_the_log(state_dir):
    h = helper.Helper(io.StringIO())
    talk(h, {"id": 1, "method": "install", "params": {
        "request": {"scenario": "isolated", "target_disk": "/dev/sdb"},
        "settings": {"locale": "de_DE.UTF-8", "layout": "de", "timezone": "Europe/Berlin",
                     "hostname": "Not Valid", "username": "jana"},
        "password": "Pa55-Wort-Geheim"}})
    log = (state_dir / "install.log").read_text()
    assert "install" in log and "Pa55-Wort-Geheim" not in log


def test_invalid_settings_are_refused_before_anything_starts(state_dir, monkeypatch):
    monkeypatch.setattr(install, "check",
                        lambda raw, s, pw, root=Path("/"), passphrase=None: ["hostname-invalid"])
    h = helper.Helper(io.StringIO())
    answers = talk(h, {"id": 1, "method": "install", "params": {
        "request": {"scenario": "isolated", "target_disk": "/dev/sdb"},
        "settings": {"locale": "de_DE.UTF-8", "layout": "de", "timezone": "Europe/Berlin",
                     "hostname": "x", "username": "jana"}, "password": "pw"}})
    assert answers[0]["error"]["code"] == "settings-invalid"
    assert "hostname-invalid" in answers[0]["error"]["message"]
    assert h.install_thread is None
    assert not (state_dir / "request.json").exists()


def test_a_request_without_the_disk_part_is_refused(state_dir):
    h = helper.Helper(io.StringIO())
    answers = talk(h, {"id": 1, "method": "check", "params": {}},
                   {"id": 2, "method": "install", "params": {"request": "x"}})
    assert answers[0]["error"]["code"] == "bad-request"
    assert answers[1]["error"]["code"] == "bad-request"


def test_incomplete_settings_are_reported_as_problems(state_dir):
    h = helper.Helper(io.StringIO())
    answers = talk(h, {"id": 1, "method": "check-settings", "params": {"settings": {}}})
    assert answers[0]["result"]["problems"][0].startswith("settings-incomplete")


def test_an_installation_reports_progress_and_its_end(state_dir, monkeypatch):
    def fake_run(raw, settings, password, report, distributor, passphrase=None):
        report({"event": "progress", "step": "copy", "fraction": 0.5})
        return {"backup_dir": "/run/oboro-installer/backup/x", "extras_installed": []}

    monkeypatch.setattr(install, "check", lambda *a, **k: [])
    monkeypatch.setattr(install, "run", fake_run)
    h = helper.Helper(io.StringIO())
    talk(h, {"id": 7, "method": "install", "params": {
        "request": {"scenario": "isolated", "target_disk": "/dev/sdb"},
        "settings": {"locale": "de_DE.UTF-8", "layout": "de", "timezone": "Europe/Berlin",
                     "hostname": "oboro", "username": "jana"}, "password": "pw"}})
    h.install_thread.join(5)
    lines = [json.loads(l) for l in h.out.getvalue().splitlines()]
    assert lines[0] == {"id": 7, "result": {"started": True}} or lines[1]["id"] == 7
    events = [l for l in lines if "event" in l]
    assert events[0]["event"] == "progress"
    assert events[-1]["event"] == "finished" and events[-1]["ok"] is True
    # A second installation in the same session is refused.
    again = talk(h, {"id": 8, "method": "install", "params": {}})[-1]
    assert again["error"]["code"] == "already-installing"


def test_a_failed_installation_names_its_step(state_dir, monkeypatch):
    def failing(*args, **kwargs):
        raise install.StepFailed("bootloader", "grub-install failed (1): no space")

    monkeypatch.setattr(install, "check", lambda *a, **k: [])
    monkeypatch.setattr(install, "run", failing)
    h = helper.Helper(io.StringIO())
    talk(h, {"id": 1, "method": "install", "params": {
        "request": {"scenario": "isolated", "target_disk": "/dev/sdb"},
        "settings": {"locale": "de_DE.UTF-8", "layout": "de", "timezone": "Europe/Berlin",
                     "hostname": "oboro", "username": "jana"}, "password": "pw"}})
    h.install_thread.join(5)
    end = [json.loads(l) for l in h.out.getvalue().splitlines()][-1]
    assert end["event"] == "finished" and end["ok"] is False
    assert end["step"] == "bootloader" and "grub-install" in end["message"]


def test_a_helper_whose_window_goes_away_cleans_up(state_dir, monkeypatch):
    aborted = []
    monkeypatch.setattr(engine, "abort", lambda: aborted.append(True) or [])
    (state_dir / "state.json").write_text('{"verified": false}')
    h = helper.Helper(io.StringIO())
    assert h.serve(io.StringIO("")) == 0
    assert aborted == [True]


def test_a_killed_session_is_cleaned_up_when_the_next_one_starts(state_dir, monkeypatch):
    aborted = []
    monkeypatch.setattr(engine, "abort", lambda: aborted.append(True) or [])
    (state_dir / "state.json").write_text('{"verified": false}')
    (state_dir / "request.json").write_text("{}")
    h = helper.Helper(io.StringIO())
    assert h.take_lock()
    h.clean_up_after_a_killed_session()
    assert aborted == [True]
    assert not (state_dir / "state.json").exists() and not (state_dir / "request.json").exists()


def test_a_finished_session_is_not_undone(state_dir, monkeypatch):
    aborted = []
    monkeypatch.setattr(engine, "abort", lambda: aborted.append(True) or [])
    (state_dir / "state.json").write_text('{"verified": true}')
    helper.Helper(io.StringIO()).clean_up_after_a_killed_session()
    assert aborted == []


def test_the_live_clock_only_takes_real_zones(state_dir):
    h = helper.Helper(io.StringIO())
    answer = talk(h, {"id": 1, "method": "set-live-timezone", "params": {"timezone": "../../etc/passwd"}})
    assert answer[0]["error"]["code"] == "timezone-unknown"


def test_the_disk_password_is_judged_only_for_an_encrypted_installation(state_dir, monkeypatch):
    seen = {}

    def check(raw, settings, password, root=None, passphrase=None):
        seen.update(raw=raw, passphrase=passphrase)
        return ["passphrase-short"] if raw.get("encrypt") and len(passphrase or "") < 8 else []

    monkeypatch.setattr(install, "check", check)
    settings = {"locale": "de_DE.UTF-8", "layout": "de", "timezone": "Europe/Berlin",
                "hostname": "x", "username": "jana"}
    h = helper.Helper(io.StringIO())
    plain = h.do_check_settings({"settings": settings, "password": "pw"})
    assert plain["problems"] == [] and seen["raw"] == {}
    short = h.do_check_settings({"settings": settings, "password": "pw", "encrypt": True,
                                 "passphrase": "kurz"})
    assert short["problems"] == ["passphrase-short"] and seen["passphrase"] == "kurz"


def test_the_end_switches_the_computer_off_never_while_installing(state_dir, monkeypatch):
    started = []
    monkeypatch.setattr(helper.subprocess, "Popen", lambda argv, **kw: started.append(argv))
    h = helper.Helper(io.StringIO())

    class Running:
        def is_alive(self):
            return True

    h.install_thread = Running()
    answers = talk(h, {"id": 1, "method": "poweroff"})
    assert answers[0]["error"]["code"] == "installing" and started == []
    h.install_thread = None
    # Off, not restarted: the installation medium comes out while it is off.
    answers = talk(h, {"id": 2, "method": "poweroff"})
    assert answers[-1] == {"id": 2, "result": {"ok": True}}
    assert started == [["systemctl", "poweroff"]]
    assert not hasattr(h, "do_reboot")
