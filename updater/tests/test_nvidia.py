"""Keeping the NVIDIA driver on a series that supports the card."""
import bz2
import io
import json
import tarfile

import pytest

from oboro_updater import nvidia, service, state
from test_service import NOTHING, Machine

PACKAGE = "x11-drivers/nvidia-drivers"
RTX_2060 = 0x1F08       # Turing: in this test's future, dropped by the 620 series
RTX_3060 = 0x2504
GTX_1060 = 0x1C03       # Pascal: dropped by 590, the installer gives it 580
GTX_650 = 0x0FC6        # Kepler: on the open-source driver


def chip(devid, name, branch=None, **extra):
    entry = {"devid": f"0x{devid:04X}", "name": name, "features": [], **extra}
    if branch:
        entry["legacybranch"] = branch
    return entry


# Shaped like NVIDIA's supported-gpus.json.
LIST_595 = {"chips": [
    chip(RTX_3060, "NVIDIA GeForce RTX 3060"),
    chip(RTX_2060, "NVIDIA GeForce RTX 2060"),
    chip(GTX_1060, "NVIDIA GeForce GTX 1060 6GB", "580.xx"),
    chip(GTX_650, "GeForce GTX 650", "470.xx"),
]}
LIST_620 = {"chips": [
    chip(RTX_3060, "NVIDIA GeForce RTX 3060"),
    chip(RTX_2060, "NVIDIA GeForce RTX 2060", "595.xx"),
    chip(GTX_1060, "NVIDIA GeForce GTX 1060 6GB", "580.xx"),
    chip(GTX_650, "GeForce GTX 650", "470.xx"),
]}


def chips(data):
    return nvidia.parse_list(json.dumps(data).encode())


# --- NVIDIA's .run file --------------------------------------------------------

def makeself(path, files: dict, style="2.1.5", compression="xz"):
    """A file laid out like NVIDIA's .run: a shell script, then a compressed
    tar archive that starts after a number of lines the script names."""
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode=f"w:{compression}" if compression else "w") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    script = [
        "#!/bin/sh",
        f"# This script was generated using Makeself {style}",
        'CRCsum="1234567890"',
        'label="NVIDIA Accelerated Graphics Driver for Linux-x86_64"',
        'script="./nvidia-installer"',
        "MS_Check()",
        "{",
        '    offset=`head -n @ "$1" | wc -c | tr -d " "`' if style == "2.1.5" else 'skip="@"',
        "}",
        "# Not the payload: head -n 2 of this line is text.",
        "exit 0",
    ]
    text = "\n".join(script).replace("@", str(len(script))) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode() + archive.getvalue())
    return path


def run_with(path, data, **kwargs):
    folder = "NVIDIA-Linux-x86_64-620.73.04"
    return makeself(path, {f"{folder}/README.txt": b"x" * 5000,
                           f"{folder}/supported-gpus/supported-gpus.json": json.dumps(data).encode(),
                           f"{folder}/nvidia-installer": b"\x7fELF"}, **kwargs)


@pytest.mark.parametrize("style, compression", [
    ("2.1.5", "xz"), ("2.1.5", "gz"), ("2.4.5", "xz"), ("2.1.5", ""),
])
def test_the_list_is_read_from_nvidias_run_file(tmp_path, style, compression):
    path = run_with(tmp_path / "NVIDIA-Linux-x86_64-620.73.04.run", LIST_620,
                    style=style, compression=compression)
    assert json.loads(nvidia.list_from_run(path)) == LIST_620


def test_a_zstd_packed_run_file_is_read_where_python_can(tmp_path):
    pytest.importorskip("compression.zstd")
    path = run_with(tmp_path / "x.run", LIST_620, compression="zst")
    assert json.loads(nvidia.list_from_run(path)) == LIST_620


def test_a_run_file_that_cannot_be_read_gives_no_list(tmp_path):
    assert nvidia.list_from_run(tmp_path / "missing.run") is None
    (tmp_path / "text.run").write_text("#!/bin/sh\necho hello\n")
    assert nvidia.list_from_run(tmp_path / "text.run") is None
    without = makeself(tmp_path / "without.run", {"a/README.txt": b"no list here"})
    assert nvidia.list_from_run(without) is None
    cut = run_with(tmp_path / "cut.run", LIST_620)
    cut.write_bytes(cut.read_bytes()[:400])             # a download cut off
    assert nvidia.list_from_run(cut) is None


def test_the_run_file_is_found_by_the_version_without_gentoos_revision(tmp_path):
    (tmp_path / "NVIDIA-Linux-x86_64-620.73.04.run").write_text("")
    (tmp_path / "NVIDIA-Linux-x86_64-595.112.07.run").write_text("")
    assert nvidia.run_file(tmp_path, "620.73.04-r2").name == "NVIDIA-Linux-x86_64-620.73.04.run"
    assert nvidia.run_file(tmp_path, "630.10") is None


def test_a_list_that_is_no_list_is_not_taken_for_one():
    assert nvidia.parse_list(b"{not json") is None
    assert nvidia.parse_list(b'{"chips": []}') is None          # would make every card look dropped
    assert nvidia.parse_list(b'["x"]') is None
    assert nvidia.parse_list(None) is None
    broken = [{"devid": "bad"}, {"devid": 7944}, {}, "x"]       # "bad" would read as 0xbad
    found = nvidia.parse_list(json.dumps({"chips": [*LIST_620["chips"], *broken]}).encode())
    assert set(found) == {RTX_3060, RTX_2060, GTX_1060, GTX_650}


def test_the_installed_drivers_list_is_read_from_its_documentation(tmp_path):
    doc = tmp_path / "nvidia-drivers-595.112.07-r2"
    doc.mkdir()
    (doc / "supported-gpus.json.bz2").write_bytes(bz2.compress(json.dumps(LIST_595).encode()))
    assert nvidia.installed_list("595.112.07-r2", tmp_path)[RTX_2060][0]["name"] == "NVIDIA GeForce RTX 2060"
    assert nvidia.installed_list("580.1", tmp_path) is None


# --- the cards and the decision ------------------------------------------------

def card(sysfs, slot, device, vendor=0x10DE, device_class=0x030000):
    d = sysfs / "bus/pci/devices" / slot
    d.mkdir(parents=True)
    (d / "vendor").write_text(f"0x{vendor:04x}\n")
    (d / "device").write_text(f"0x{device:04x}\n")
    (d / "class").write_text(f"0x{device_class:06x}\n")


def test_only_nvidia_graphics_cards_count(tmp_path):
    card(tmp_path, "0000:00:02.0", 0x9A49, vendor=0x8086)               # Intel graphics
    card(tmp_path, "0000:01:00.0", RTX_2060)
    card(tmp_path, "0000:01:00.1", 0x10F9, device_class=0x040300)       # the card's HDMI audio
    card(tmp_path, "0000:02:00.0", 0x20B0, device_class=0x030200)       # 3D controller
    assert nvidia.display_cards(tmp_path) == [RTX_2060, 0x20B0]
    assert nvidia.display_cards(tmp_path / "nothing") == []


def test_a_card_the_new_series_supports_lets_it_come():
    assert nvidia.decide(chips(LIST_620), chips(LIST_595), [RTX_3060], 595, 620) is None


def test_a_card_the_new_series_drops_keeps_the_installed_one():
    hold = nvidia.decide(chips(LIST_620), chips(LIST_595), [RTX_2060], 595, 620)
    assert hold == nvidia.Hold(596, "NVIDIA GeForce RTX 2060", "10de:1f08", 595)
    assert hold.atom == ">=x11-drivers/nvidia-drivers-596"


def test_the_cards_legacy_branch_may_be_newer_than_the_installed_series():
    new = chips({"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "600.xx")]})
    assert nvidia.decide(new, chips(LIST_595), [RTX_2060], 595, 620).ceiling == 601


def test_the_driver_is_never_held_below_the_series_that_works():
    new = chips({"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "580.xx")]})
    assert nvidia.decide(new, chips(LIST_595), [RTX_2060], 595, 620).ceiling == 596


def test_a_card_left_out_of_the_new_list_keeps_the_installed_driver():
    new = chips({"chips": [chip(RTX_3060, "NVIDIA GeForce RTX 3060")]})
    hold = nvidia.decide(new, chips(LIST_595), [RTX_2060], 595, 620)
    assert (hold.ceiling, hold.last_series, hold.card) == (596, None, "NVIDIA GeForce RTX 2060")


def test_cards_the_installed_driver_does_not_drive_lose_nothing():
    # The GTX 1060 has 580 and the GTX 650 nothing: a 595 driver does not drive them.
    assert nvidia.decide(chips(LIST_620), chips(LIST_595), [GTX_1060, GTX_650, RTX_3060], 595, 620) is None


def test_without_the_installed_list_every_card_is_protected():
    assert nvidia.decide(chips(LIST_620), None, [GTX_1060], 595, 620).ceiling == 596
    unknown = nvidia.decide(chips(LIST_620), None, [0x2F00], 595, 620)
    assert unknown.card == "NVIDIA graphics card 2f00" and unknown.last_series is None


def test_a_legacy_branch_naming_the_new_series_itself_is_support():
    new = chips({"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "620.xx")]})
    assert nvidia.decide(new, chips(LIST_595), [RTX_2060], 595, 620) is None


def test_with_two_cards_the_lower_hold_wins():
    new = chips({"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "600.xx"),
                           chip(RTX_3060, "NVIDIA GeForce RTX 3060", "595.xx")]})
    assert nvidia.decide(new, chips(LIST_595), [RTX_2060, RTX_3060], 595, 620).ceiling == 596


def test_a_board_variant_that_is_still_supported_is_enough():
    new = chips({"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "595.xx"),
                           chip(RTX_2060, "NVIDIA GeForce RTX 2060 Max-Q", subdevid="0x1234")]})
    assert nvidia.decide(new, chips(LIST_595), [RTX_2060], 595, 620) is None


def test_series_and_source_version():
    assert nvidia.series("595.112.07-r2") == 595 and nvidia.series("96.43.23") == 96
    assert nvidia.source_version("595.112.07-r2") == "595.112.07"
    assert nvidia.source_version("620.73.04") == "620.73.04"


def test_a_hold_says_why_and_a_provisional_one_can_be_lifted(tmp_path):
    mask = tmp_path / "package.mask/oboro-nvidia-series"
    nvidia.write_hold(">=x11-drivers/nvidia-drivers-596", ["first", "second"], mask_file=mask)
    lines = mask.read_text().splitlines()
    assert lines[0] == "# Written by the Oboro OS updater. first" and lines[1] == "# second"
    assert lines[-1] == ">=x11-drivers/nvidia-drivers-596"
    assert all(l.startswith("#") for l in lines[:-1])           # Portage reads one atom
    assert not nvidia.lift_provisional(mask) and mask.exists()

    nvidia.write_hold(">=x11-drivers/nvidia-drivers-596", ["unchecked"], provisional=True, mask_file=mask)
    assert nvidia.lift_provisional(mask) and not mask.exists()
    assert not nvidia.lift_provisional(mask)


# --- in the updater ----------------------------------------------------------------

class Gentoo(Machine):
    """A machine with an NVIDIA driver installed and a newer series in the
    package tree. Portage's answers follow the mask the updater writes."""

    def __init__(self, paths, installed="595.112.07-r2", tree=("595.112.07-r2", "620.73.04-r2"),
                 lists=None, ebuild=True):
        super().__init__()
        self.pretend = NOTHING
        self.installed = installed
        self.tree = list(tree)
        self.lists = lists or {}            # version -> NVIDIA's list in its .run file
        self.ebuild = ebuild                # False: an update would use a ready-made package
        self.distdir = paths / "distfiles"
        self.distdir.mkdir(exist_ok=True)
        self.masks_at_pretend = []

    def ceiling(self):
        for line in nvidia.read_hold().splitlines():
            if line.startswith(">="):
                return int(line.rsplit("-", 1)[1])
        return None

    def best_visible(self):
        ceiling = self.ceiling()
        allowed = [v for v in self.tree if ceiling is None or nvidia.series(v) < ceiling]
        return max(allowed, key=lambda v: [int(p) for p in nvidia.source_version(v).split(".")])

    def download(self, version):
        if version in self.lists:
            run_with(self.distdir / f"NVIDIA-Linux-x86_64-{nvidia.source_version(version)}.run",
                     self.lists[version])

    def __call__(self, argv, on_line=None):
        if argv[0] == "portageq":
            self.calls.append(" ".join(argv))
            if argv[1] == "best_version":
                return 0, f"{PACKAGE}-{self.installed}\n"
            if argv[1] == "best_visible":
                return 0, f"{PACKAGE}-{self.best_visible()}\n"
            if argv[1:] == ["envvar", "DISTDIR"]:
                return 0, f"{self.distdir}\n"
        if "--pretend" in argv:
            self.masks_at_pretend.append(self.ceiling())
        if "--fetchonly" in argv:
            wanted = [a[len(PACKAGE) + 2:] for a in argv if a.startswith(f"={PACKAGE}-")]
            if wanted:
                self.download(wanted[0])
            elif self.ebuild and self.best_visible() != self.installed:
                self.download(self.best_visible())      # part of the update's own download
        return super().__call__(argv, on_line)


@pytest.fixture
def gpu(paths):
    card(nvidia.SYSFS, "0000:01:00.0", RTX_2060)
    doc = nvidia.DOC_DIR / "nvidia-drivers-595.112.07-r2"
    doc.mkdir(parents=True)
    (doc / "supported-gpus.json.bz2").write_bytes(bz2.compress(json.dumps(LIST_595).encode()))
    state.write_json(state.STATUS_FILE, {"updates": {"system": [{"name": PACKAGE}],
                                                     "flatpak": [], "firmware": []}})
    return paths


def apply(machine, resume=False):
    return service.Updater(run=machine, sleep=lambda s: None).apply(resume=resume)


def check(machine):
    return service.Updater(run=machine, sleep=lambda s: None).check(sync=False)


def test_an_update_does_not_move_the_driver_to_a_series_that_dropped_the_card(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    status = apply(machine)
    assert nvidia.read_hold().splitlines()[-1] == ">=x11-drivers/nvidia-drivers-596"
    assert "NVIDIA GeForce RTX 2060 (PCI id 10de:1f08)" in nvidia.read_hold()
    assert status["phase"] == "done"
    assert status["notes"] == ["The NVIDIA driver stays on its 595 series: its 620 series no longer "
                               "supports the NVIDIA GeForce RTX 2060 in this computer."]
    # Downloaded again for what is installed now, then installed.
    assert len(machine.ran("--fetchonly --update")) == 2 and machine.ran("--keep-going")
    assert machine.best_visible() == "595.112.07-r2"


def test_a_new_series_that_supports_the_card_is_installed(gpu):
    supporting = {"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060")]}
    machine = Gentoo(gpu, lists={"620.73.04-r2": supporting})
    status = apply(machine)
    assert not nvidia.MASK_FILE.exists() and status["notes"] == []
    assert len(machine.ran("--fetchonly")) == 1            # nothing extra was downloaded


def test_nvidias_own_file_is_fetched_when_the_update_uses_a_ready_made_package(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620}, ebuild=False)
    apply(machine)
    fetched = machine.ran("--nodeps")
    assert fetched == ["emerge --fetchonly --oneshot --nodeps --usepkg=n --getbinpkg=n --color=n "
                       "=x11-drivers/nvidia-drivers-620.73.04-r2"]
    assert nvidia.read_hold().splitlines()[-1] == ">=x11-drivers/nvidia-drivers-596"


def test_a_legacy_branch_between_the_two_series_is_checked_in_turn(gpu):
    lists = {"620.73.04-r2": {"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060", "600.xx")]},
             "600.20.01": {"chips": [chip(RTX_2060, "NVIDIA GeForce RTX 2060")]}}
    machine = Gentoo(gpu, tree=("595.112.07-r2", "600.20.01", "620.73.04-r2"), lists=lists)
    status = apply(machine)
    assert nvidia.read_hold().splitlines()[-1] == ">=x11-drivers/nvidia-drivers-601"
    assert machine.best_visible() == "600.20.01"
    assert status["notes"] == ["The NVIDIA driver goes no further than its 600 series: its 620 series "
                               "no longer supports the NVIDIA GeForce RTX 2060 in this computer."]


def test_a_series_that_cannot_be_checked_waits_and_is_checked_again(gpu):
    machine = Gentoo(gpu)                   # no list anywhere: the file cannot be had
    status = apply(machine)
    assert status["phase"] == "done"
    assert nvidia.read_hold().splitlines()[-2:] == ["# provisional", ">=x11-drivers/nvidia-drivers-596"]
    assert "stays on its 595 series for now" in status["notes"][0]

    # The next look lifts it and says the new series is checked before it is installed.
    status = check(machine)
    assert not nvidia.MASK_FILE.exists() and machine.masks_at_pretend[-1] is None
    assert status["notes"] == ["Before the NVIDIA driver moves to its 620 series, the update checks "
                               "that NVIDIA still supports the graphics card in this computer."]

    # Once the list can be read, the decision is made for good.
    machine.lists["620.73.04-r2"] = LIST_620
    state.write_json(state.STATUS_FILE, {"updates": {"system": [{"name": PACKAGE}],
                                                     "flatpak": [], "firmware": []}})
    apply(machine)
    assert "# provisional" not in nvidia.read_hold() and machine.ceiling() == 596


def test_a_check_holds_the_driver_before_listing_when_the_file_is_already_there(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    machine.download("620.73.04-r2")
    status = check(machine)
    assert machine.masks_at_pretend == [596]               # the list shown already keeps it
    assert "stays on its 595 series" in status["notes"][0]
    assert not machine.ran("--fetchonly")                  # a check downloads nothing


def test_a_check_downloads_nothing_to_decide(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    status = check(machine)
    assert not machine.ran("--fetchonly") and not nvidia.MASK_FILE.exists()
    assert "Before the NVIDIA driver moves to its 620 series" in status["notes"][0]


def test_a_hold_from_an_earlier_update_stays_and_costs_nothing(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    apply(machine)
    written = nvidia.read_hold()
    machine.calls.clear()
    state.write_json(state.STATUS_FILE, {"updates": {"system": [{"name": "dev-libs/glib"}],
                                                     "flatpak": [], "firmware": []}})
    status = apply(machine)
    assert nvidia.read_hold() == written and status["notes"] == []
    assert len(machine.ran("--fetchonly")) == 1


def test_the_note_survives_a_power_cut_after_the_download(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    machine.power_cut_at = "--keep-going"
    with pytest.raises(KeyboardInterrupt):
        apply(machine)
    machine.power_cut_at = None
    status = apply(machine, resume=True)
    assert status["phase"] == "done" and "stays on its 595 series" in status["notes"][0]


def test_without_an_nvidia_card_portage_is_not_asked(paths):
    machine = Gentoo(paths, lists={"620.73.04-r2": LIST_620})
    state.write_json(state.STATUS_FILE, {"updates": {"system": [{"name": PACKAGE}],
                                                     "flatpak": [], "firmware": []}})
    apply(machine)
    check(machine)
    assert not machine.ran("portageq") and not nvidia.MASK_FILE.exists()


def test_without_the_driver_installed_nothing_is_held(gpu):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    original = machine.__call__
    def no_driver(argv, on_line=None):
        if argv[:2] == ["portageq", "best_version"]:
            return 1, "\n"
        return original(argv, on_line)
    service.Updater(run=no_driver, sleep=lambda s: None).apply()
    assert not nvidia.MASK_FILE.exists()


def test_a_mask_that_cannot_be_written_stops_the_update_instead_of_dropping_the_card(gpu, monkeypatch):
    machine = Gentoo(gpu, lists={"620.73.04-r2": LIST_620})
    def read_only(*args, **kwargs):
        raise PermissionError(30, "Read-only file system")
    monkeypatch.setattr(nvidia, "write_hold", read_only)
    status = apply(machine)
    assert status["phase"] == "failed" and not machine.ran("--keep-going")
    status = check(machine)                 # a check carries on and says so
    assert status["phase"] == "idle" and "could not be checked" in status["notes"][0]
