"""The compatibility environments, with podman and Distrobox replaced by a
stand-in: what is asked of them, and what ends up in the home folder."""
import hashlib
import json
import os
import shutil
import subprocess
from collections import namedtuple
from contextlib import contextmanager
from pathlib import Path

import pytest

from oboro_pkg import __main__ as cli
from oboro_pkg import archive, container, provenance
from packages import make_deb, make_rpm_header_only

UBUNTU = "oboro-ubuntu-26.04"
FEDORA = "oboro-fedora-45"
ENTRY = """[Desktop Entry]
Type=Application
Name=Demo
TryExec=/usr/bin/demo-app
Exec=/usr/bin/demo-app --open %U
Icon=demo-app
DBusActivatable=true
Actions=new;

[Desktop Action new]
Name=New window
Exec=/usr/bin/demo-app --new
"""
PNG = b"\x89PNG not really"
Usage = namedtuple("Usage", "free")


class FakeHost:
    """Containers are dictionaries; a package offers what ``contents`` says."""

    def __init__(self, contents=None):
        self.contents = contents or {}
        self.containers: dict[str, dict] = {}
        self.created: list[list[str]] = []
        self.images_removed: list[str] = []
        self.scoped: list[str] = []            # environments started in a scope of their own
        self.refuses: set[str] = set()         # packages whose installation fails
        self.breaks: set[str] = set()          # packages whose setup script fails after unpacking
        self.unreachable: set[str] = set()     # images that cannot be pulled
        self.newer: dict[str, str] = {}        # what an update brings

    def capture(self, argv):
        if argv[:3] == ["podman", "container", "exists"]:
            return (0 if argv[3] in self.containers else 1), "", ""
        if argv[:2] == ["podman", "ps"]:
            assert f"label={container.LABEL}" in argv
            return 0, "".join(name + "\n" for name in self.containers), ""
        if argv[:2] == ["podman", "inspect"]:
            box = self.containers.get(argv[-1])
            if box is None:
                return 125, "", "Error: no such container"
            if "{{.State.Status}}" in argv:
                return 0, ("running" if box["running"] else "exited") + "\n", ""
            return 0, box["image"] + "\n", ""
        if argv[0] == "systemd-run":
            return 0, "", ""                   # the session can make scopes
        if argv[:2] == ["podman", "rm"]:
            self.containers.pop(argv[-1], None)
            return 0, "", ""
        if argv[:2] == ["podman", "rmi"]:
            self.images_removed.append(argv[-1])
            return 0, "", ""
        if argv[0] == "update-desktop-database":
            return 0, "", ""
        if argv[:2] == ["distrobox", "enter"]:
            return self.entered(argv)
        raise AssertionError(f"unexpected command: {argv}")

    def stream(self, argv, on_line=None):
        if argv[:2] == ["distrobox", "create"]:
            self.created.append(argv)
            name, image = argv[argv.index("--name") + 1], argv[argv.index("--image") + 1]
            if image in self.unreachable:
                return 125, "Error: unable to pull the image"
            self.containers[name] = {"image": image, "packages": {}, "running": False,
                                     "broken": set(),      # half-configured: the setup script failed
                                     "interrupted": False}  # dpkg's journal says it was killed half-way
            if on_line:
                on_line(f"Trying to pull {image}")
            return 0, "done"
        if argv[0] == "systemd-run":
            assert argv[1:5] == ["--user", "--scope", "--quiet", "--collect"]
            argv = argv[argv.index("--") + 1:]
            self.scoped.append(argv[argv.index("--name") + 1])
        if argv[:2] == ["distrobox", "enter"]:
            code, output, errors = self.entered(argv)
            return code, output + errors
        raise AssertionError(f"unexpected command: {argv}")

    def entered(self, argv):
        box = self.containers[argv[argv.index("--name") + 1]]
        box["running"] = True                  # distrobox-enter starts what is not running
        script, args = argv[argv.index("-c") + 1], argv[argv.index("-c") + 3:]
        if script == "true":
            return 0, "", ""
        for kind in ("deb", "rpm"):
            if script == container.PRESENT[kind]:
                whole = args[0] in box["packages"] and args[0] not in box["broken"]
                return 0, ("present" if whole else "absent") + "\n", ""
            if script in (container.INSTALL[kind], container.REMOVE[kind], container.UPGRADE[kind]):
                if box["interrupted"]:
                    # apt refuses everything until dpkg has finished what it began.
                    if "--configure -a" not in script:
                        return 100, "", "E: dpkg was interrupted, you must manually run 'dpkg --configure -a'"
                    box["interrupted"] = False
            if script == container.INSTALL[kind]:
                meta = archive.metadata(Path(args[0]))
                if meta.name in self.refuses:
                    return 100, "", "E: Unable to correct problems, you have held broken packages."
                box["packages"][meta.name] = meta.version
                if meta.name in self.breaks:
                    box["broken"].add(meta.name)
                if box["broken"]:
                    # While a package is half-configured, apt retries it and fails for everything.
                    return 100, "", "E: Sub-process /usr/bin/dpkg returned an error code (1)"
                return 0, "Setting up\n", ""
            if script == container.REMOVE[kind]:
                box["packages"].pop(args[0], None)
                box["broken"].discard(args[0])
                return 0, "", ""
            if script == container.UPGRADE[kind]:
                if box["broken"]:
                    return 100, "", "E: Sub-process /usr/bin/dpkg returned an error code (1)"
                for name, version in self.newer.items():
                    if name in box["packages"]:
                        box["packages"][name] = version
                return 0, "", ""
        if script == container.INSPECT:
            _kind, name, stage = args
            if name not in box["packages"]:
                return 3, "", ""
            lines = [f"version {box['packages'][name]}"]
            offer = self.contents.get(name, {})
            for group, key in (("desktop", "desktop"), ("icons", "icon")):
                for path, data in offer.get(group, {}).items():
                    staged = Path(stage) / path.lstrip("/")
                    staged.parent.mkdir(parents=True, exist_ok=True)
                    staged.write_bytes(data if isinstance(data, bytes) else data.encode())
                    lines.append(f"{key} {path}")
            lines += [f"program {path}" for path in offer.get("programs", [])]
            return 0, "\n".join(lines) + "\n", ""
        raise AssertionError(f"unexpected script: {script}")


DEMO = {"demo": {
    "desktop": {"/usr/share/applications/demo-app.desktop": ENTRY},
    "icons": {"/usr/share/icons/hicolor/48x48/apps/demo-app.png": PNG,
              "/usr/share/icons/hicolor/48x48/apps/unrelated.png": PNG},
    "programs": ["/usr/bin/oboro-demo-tool"],
}}


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setenv("XDG_DATA_DIRS", str(tmp_path / "system/share"))
    monkeypatch.setattr(container, "unavailable_reason", lambda: "")
    monkeypatch.setattr(container, "OVERRIDE", tmp_path / "environments.json")
    monkeypatch.setattr(container, "PROC", tmp_path / "proc")          # no program is running
    (tmp_path / "proc").mkdir()
    monkeypatch.setattr(container.shutil, "disk_usage", lambda _path: Usage(free=50 * 1024 ** 3))
    return home


def start_program(tmp_path, name, pid=4242, program="/usr/bin/demo-app"):
    """What the host sees while a program runs in an environment: distrobox-enter
    has become `podman exec`, which stays until the program ends."""
    argv = ["podman", "exec", "--interactive", "--detach-keys=", "--user=user", "--tty",
            "--workdir=/home/user", "--env=PWD=/home/user", f"--env=CONTAINER_ID={name}",
            "--env=DISTROBOX_ENTER_PATH=/usr/bin/distrobox-enter", "--env=LANG=de_DE.UTF-8",
            name, program, "--open"]
    process = tmp_path / "proc" / str(pid)
    process.mkdir(parents=True)
    (process / "cmdline").write_bytes(b"".join(a.encode() + b"\0" for a in argv))
    return process


@pytest.fixture
def host(home, monkeypatch):
    fake = FakeHost(DEMO)
    monkeypatch.setattr(container, "capture", fake.capture)
    monkeypatch.setattr(container, "stream", fake.stream)
    return fake


def demo_deb(tmp_path, version="1.0", name="demo"):
    return make_deb(tmp_path / f"{name}_{version}.deb", name=name, version=version)


# --- which environment ---------------------------------------------------------

def test_an_environment_is_named_after_what_it_is_made_from(home, tmp_path):
    assert container.environment("deb").container == UBUNTU
    assert container.environment("rpm").container == FEDORA
    assert container.environment("deb").label == "Ubuntu 26.04"
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    older = container.environment("deb")
    assert (older.container, older.label) == ("oboro-ubuntu-24.04", "Ubuntu 24.04")
    assert container.environment("rpm").container == FEDORA       # untouched
    container.OVERRIDE.write_text("not json")
    assert container.environment("deb").container == UBUNTU


def test_there_is_no_environment_for_root_or_without_the_tools(monkeypatch, tmp_path):
    monkeypatch.setattr(container.os, "geteuid", lambda: 0)
    assert "administrator" in container.unavailable_reason()
    monkeypatch.setattr(container.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(container.shutil, "which", lambda _name: None)
    if "rd.live.image" not in Path("/proc/cmdline").read_text():
        assert "not installed" in container.unavailable_reason()
    table = tmp_path / "subuid"
    table.write_text("someone-else:100000:65536\n")
    assert not container._has_subordinate_ids(table)
    table.write_text(f"someone-else:100000:65536\n{container._user()}:165536:65536\n")
    assert container._has_subordinate_ids(table)
    assert not container._has_subordinate_ids(tmp_path / "missing")


# --- menu entries and commands --------------------------------------------------

def test_a_menu_entry_starts_its_program_in_the_environment():
    text = container.rewrite_desktop(ENTRY, UBUNTU)
    assert f"Exec={container.RUN_IN} {UBUNTU} /usr/bin/demo-app --open %U" in text
    assert f"Exec={container.RUN_IN} {UBUNTU} /usr/bin/demo-app --new" in text      # actions too
    assert "TryExec" not in text and "DBusActivatable" not in text
    assert "Icon=demo-app\n" in text and "StartupWMClass" not in text
    assert text.splitlines()[:2] == ["[Desktop Entry]", f"X-Oboro-Environment={UBUNTU}"]

    renamed = container.rewrite_desktop(ENTRY, UBUNTU, icon="/home/u/icon.png", window_class="demo-app")
    assert "Icon=/home/u/icon.png\n" in renamed and renamed.count("StartupWMClass=demo-app\n") == 1
    kept = container.rewrite_desktop(ENTRY + "StartupWMClass=Demo\n", UBUNTU, window_class="demo-app")
    assert "StartupWMClass=demo-app" not in kept and "StartupWMClass=Demo" in kept


def test_a_command_is_a_small_script_that_enters_the_environment(tmp_path):
    script = tmp_path / "tool"
    script.write_text(container.launcher(UBUNTU, "/usr/bin/odd name"))
    assert subprocess.run(["sh", "-n", str(script)]).returncode == 0
    text = script.read_text()
    assert f"exec {container.RUN_IN} {UBUNTU} '/usr/bin/odd name' \"$@\"" in text
    assert container._is_launcher(script) and not container._is_launcher(tmp_path / "missing")


# --- installing -----------------------------------------------------------------

def test_installing_makes_the_environment_and_puts_the_program_in_the_menu(home, host, tmp_path):
    seen = []
    record = container.install(demo_deb(tmp_path), lambda message, detail="": seen.append((message, detail)))

    create = host.created[0]
    assert create[create.index("--image") + 1] == "docker.io/library/ubuntu:26.04"
    assert "--yes" in create and "--no-entry" in create
    assert create[create.index("--additional-flags") + 1] == f"--label {container.LABEL}"
    assert host.containers[UBUNTU]["packages"] == {"demo": "1.0"}

    entry = home / ".local/share/applications/demo-app.desktop"
    assert f"Exec={container.RUN_IN} {UBUNTU} /usr/bin/demo-app --open %U" in entry.read_text()
    assert (home / ".local/share/icons/hicolor/48x48/apps/demo-app.png").read_bytes() == PNG
    assert not (home / ".local/share/icons/hicolor/48x48/apps/unrelated.png").exists()
    tool = home / ".local/bin/oboro-demo-tool"
    assert os.access(tool, os.X_OK) and "/usr/bin/oboro-demo-tool" in tool.read_text()

    assert record["version"] == "1.0" and record["container"] == UBUNTU
    assert record["environment"] == "Ubuntu 26.04" and record["programs"] == ["oboro-demo-tool"]
    assert record["desktop_files"] == [str(entry)]
    kept = Path(record["package_file"])
    assert kept.is_file() and record["sha256"] == provenance.digest(kept)
    assert container.installed() == [{"name": "demo", "version": "1.0", "kind": "deb",
                                      "description": "A demo package", "environment": "Ubuntu 26.04",
                                      "problem": ""}]
    assert container.status("deb", "demo")["installed_version"] == "1.0"
    assert container.status("deb", "other")["installed_version"] is None
    phases = [message for message, _detail in seen]
    assert any("Getting Ubuntu 26.04 ready" in p for p in phases)
    assert ("Getting Ubuntu 26.04 ready. This happens once and downloads a few hundred MB.",
            "Trying to pull docker.io/library/ubuntu:26.04") in seen
    assert not list((home / ".cache/oboro-pkg").glob("stage-*"))       # nothing left lying around


def test_an_icon_outside_the_usual_places_is_kept_with_the_package(home, host, tmp_path):
    host.contents = {"demo": {
        "desktop": {"/usr/share/applications/demo-app.desktop": ENTRY.replace("Icon=demo-app", "Icon=/opt/demo/logo.png")},
        "icons": {"/opt/demo/logo.png": PNG}}}
    record = container.install(demo_deb(tmp_path))
    copy = home / ".local/share/oboro-pkg/icons/deb-demo/logo.png"
    assert copy.read_bytes() == PNG and str(copy) in record["created"]
    assert f"Icon={copy}\n" in (home / ".local/share/applications/demo-app.desktop").read_text()


def test_nothing_of_the_system_or_of_the_user_is_replaced(home, host, tmp_path):
    system = tmp_path / "system/share/applications"
    system.mkdir(parents=True)
    (system / "demo-app.desktop").write_text("[Desktop Entry]\nName=The system's own\n")
    host.contents = {"demo": dict(DEMO["demo"], programs=["/usr/bin/ls", "/usr/bin/oboro-demo-tool"])}
    mine = home / ".local/bin/oboro-demo-tool"
    mine.parent.mkdir(parents=True)
    mine.write_text("#!/bin/sh\necho my own script\n")

    record = container.install(demo_deb(tmp_path))
    # The menu entry gets another name and says which windows are its own.
    assert not (home / ".local/share/applications/demo-app.desktop").exists()
    entry = home / ".local/share/applications/oboro-deb-demo-app.desktop"
    assert "StartupWMClass=demo-app\n" in entry.read_text()
    # Neither a system command nor the user's own script is shadowed or replaced.
    assert not (home / ".local/bin/ls").exists()
    assert mine.read_text() == "#!/bin/sh\necho my own script\n"
    assert record["programs"] == [] and len(record["notes"]) == 2
    assert "already a command on this system" in record["notes"][0]

    container.remove("demo")
    assert mine.exists() and not entry.exists()


def test_a_menu_entry_the_user_edited_is_not_overwritten(home, host, tmp_path):
    record = container.install(demo_deb(tmp_path))
    entry = home / ".local/share/applications/demo-app.desktop"
    assert record["checksums"][str(entry)] == hashlib.sha256(entry.read_bytes()).hexdigest()
    assert set(record["checksums"]) == set(record["created"])
    edited = entry.read_text().replace("--open %U", "--open --my-flag %U")
    entry.write_text(edited)

    host.newer = {"demo": "1.1"}
    container.upgrade()                          # the daily update rewrites every entry
    assert entry.read_text() == edited
    assert [p.name for p in entry.parent.glob("*.desktop")] == ["demo-app.desktop"]   # no second one beside it
    record = container.records()[0]
    assert record["version"] == "1.1" and str(entry) in record["created"]
    assert "demo-app.desktop was changed by you" in " ".join(record["notes"])

    record = container.install(demo_deb(tmp_path, "1.1"))                      # the same package again
    assert entry.read_text() == edited and "was changed by you" in " ".join(record["notes"])
    assert record["desktop_files"] == [str(entry)] and (home / ".local/bin/oboro-demo-tool").exists()

    result = container.remove("demo")
    assert entry.read_text() == edited and result["left_in_place"] == [str(entry)]
    assert not (home / ".local/bin/oboro-demo-tool").exists()                  # what is ours goes


def test_a_command_the_user_replaced_or_edited_is_not_overwritten(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    tool = home / ".local/bin/oboro-demo-tool"
    wrapper = "#!/bin/sh\nexport MY_FLAG=1\nexec /opt/demo/tool \"$@\"\n"
    tool.write_text(wrapper)                                   # their own wrapper instead

    host.newer = {"demo": "1.1"}
    container.upgrade()
    assert tool.read_text() == wrapper
    assert "oboro-demo-tool in " in " ".join(container.records()[0]["notes"])     # the window can say so
    assert "was changed by you" in " ".join(container.records()[0]["notes"])
    record = container.install(demo_deb(tmp_path, "1.1"))
    assert tool.read_text() == wrapper and record["programs"] == [] and str(tool) not in record["created"]
    assert "oboro-demo-tool is already the name of another program" in " ".join(record["notes"])
    container.remove("demo")
    assert tool.read_text() == wrapper

    # Edited, with the marker line still in it: still theirs.
    tool.unlink()
    container.install(demo_deb(tmp_path, "1.2"))
    tool.write_text(tool.read_text() + "export MY_FLAG=1\n")
    edited = tool.read_text()
    assert container._is_launcher(tool)
    container.upgrade()
    assert tool.read_text() == edited
    container.remove("demo")
    assert tool.read_text() == edited


def test_a_command_that_became_a_link_is_left_alone(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    tool = home / ".local/bin/oboro-demo-tool"
    mine = home / "my-tool"
    mine.write_text("#!/bin/sh\necho mine\n")
    tool.unlink()
    tool.symlink_to(mine)
    container.upgrade()
    container.remove("demo")
    assert tool.is_symlink() and mine.read_text() == "#!/bin/sh\necho mine\n"


def test_records_without_fingerprints_trust_only_what_looks_like_ours(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    entry = home / ".local/share/applications/demo-app.desktop"
    tool = home / ".local/bin/oboro-demo-tool"
    record = container.records()[0]
    del record["checksums"]                                    # as an earlier version wrote it
    container._save(record)

    host.newer = {"demo": "1.1"}
    container.upgrade()                                        # theirs are ours: rewritten as before
    assert f"Exec={container.RUN_IN} {UBUNTU}" in entry.read_text() and container.MARKER in tool.read_text()
    assert len(container.records()[0]["checksums"]) == len(container.records()[0]["created"])

    record = container.records()[0]
    del record["checksums"]
    container._save(record)
    entry.write_text("[Desktop Entry]\nName=Mine\nExec=/opt/demo/run\n")
    tool.write_text("#!/bin/sh\necho mine\n")
    container.upgrade()
    assert entry.read_text().startswith("[Desktop Entry]\nName=Mine") and tool.read_text() == "#!/bin/sh\necho mine\n"
    container.remove("demo")
    assert entry.exists() and tool.exists()


def test_a_newer_file_replaces_the_installed_version(home, host, tmp_path):
    container.install(demo_deb(tmp_path, "1.0"))
    host.contents = {"demo": {"programs": ["/usr/bin/oboro-demo-renamed"]}}     # 2.0 ships other things
    record = container.install(demo_deb(tmp_path, "2.0"))
    assert record["version"] == "2.0" and len(container.records()) == 1
    assert not (home / ".local/share/applications/demo-app.desktop").exists()
    assert not (home / ".local/bin/oboro-demo-tool").exists()
    assert not (home / ".local/share/icons/hicolor").exists()                   # emptied folders go too
    assert (home / ".local/bin/oboro-demo-renamed").exists()
    assert len(host.created) == 1                                               # same environment


def test_a_changed_configuration_file_does_not_stop_an_installation():
    # dpkg asks about a configuration file that is changed here and in the new
    # package, and stdin is /dev/null: apt has to be told the answer, on every
    # line that unpacks packages, installing or updating alike.
    assert "--force-confold" in container.DPKG_OPTIONS and "--force-confdef" in container.DPKG_OPTIONS
    for scripts in (container.INSTALL, container.UPGRADE):
        lines = [l for l in scripts["deb"].splitlines() if "apt-get" in l and "update" not in l]
        assert lines and all(container.DPKG_OPTIONS in l for l in lines), scripts["deb"]
    assert "DEBIAN_FRONTEND=noninteractive" in container.INSTALL["deb"]


def test_every_script_for_an_environment_is_valid_shell():
    scripts = [container.INSPECT]
    for table in (container.INSTALL, container.REMOVE, container.UPGRADE):
        scripts += table.values()
    for script in scripts:
        assert subprocess.run(["sh", "-n", "-c", script]).returncode == 0, script


def test_a_file_that_changed_after_it_was_shown_is_not_installed(home, host, tmp_path):
    deb = demo_deb(tmp_path)
    with pytest.raises(container.ContainerError, match="changed after it was checked"):
        container.install(deb, expected_sha256="0" * 64)
    assert host.created == [] and container.records() == []
    assert not list((home / ".local/share/oboro-pkg/packages").iterdir())
    container.install(deb, expected_sha256=provenance.digest(deb).upper())
    assert len(container.records()) == 1


def test_a_failed_installation_leaves_nothing_behind(home, host, tmp_path):
    host.refuses = {"demo"}
    with pytest.raises(container.ContainerError, match="could not install the package.*held broken"):
        container.install(demo_deb(tmp_path))
    assert container.records() == [] and host.containers == {}
    assert not (home / ".local/share/applications").exists()
    assert not list((home / ".local/share/oboro-pkg/packages").iterdir())

    host.refuses, host.unreachable = set(), {"docker.io/library/ubuntu:26.04"}
    with pytest.raises(container.ContainerError, match="could not be downloaded or created"):
        container.install(demo_deb(tmp_path))


def test_a_package_whose_setup_fails_does_not_break_the_next_installations(home, host, tmp_path):
    host.contents["bar"] = {"programs": ["/usr/bin/oboro-bar-tool"]}
    host.contents["baz"] = {"programs": ["/usr/bin/oboro-baz-tool"]}
    container.install(demo_deb(tmp_path))
    # dpkg leaves bar unpacked but half-configured, and no record knows it.
    host.breaks = {"bar"}
    with pytest.raises(container.ContainerError, match="could not install the package"):
        container.install(demo_deb(tmp_path, name="bar"))
    box = host.containers[UBUNTU]
    assert box["packages"] == {"demo": "1.0"} and not box["broken"]
    assert [r["name"] for r in container.records()] == ["demo"]
    assert not (home / ".local/bin/oboro-bar-tool").exists()

    host.breaks = set()
    container.install(demo_deb(tmp_path, name="baz"))
    assert box["packages"] == {"demo": "1.0", "baz": "1.0"}
    assert container.upgrade()["problems"] == []


def test_a_failed_new_version_does_not_remove_the_installed_one(home, host, tmp_path):
    container.install(demo_deb(tmp_path, "1.0"))
    host.breaks = {"demo"}
    with pytest.raises(container.ContainerError, match="could not install the package"):
        container.install(demo_deb(tmp_path, "2.0"))
    # It was installed before, so it is the user's to remove; nothing is undone behind their back.
    assert "demo" in host.containers[UBUNTU]["packages"] and container.records()[0]["version"] == "1.0"
    assert (home / ".local/bin/oboro-demo-tool").exists()
    host.breaks = set()
    container.remove("demo")
    assert container.records() == [] and host.containers == {}


def test_what_a_killed_installation_left_is_finished_first(home, host, tmp_path):
    host.contents["other"] = {"programs": ["/usr/bin/oboro-other-tool"]}
    container.install(demo_deb(tmp_path))
    for what in (lambda: container.install(demo_deb(tmp_path, name="other")),
                 container.upgrade,
                 lambda: container.remove("other")):
        host.containers[UBUNTU]["interrupted"] = True       # a power cut, or a closed window
        what()
        assert not host.containers[UBUNTU]["interrupted"]
    assert host.containers[UBUNTU]["packages"] == {"demo": "1.0"}


def test_the_scripts_for_debs_finish_dpkg_before_they_change_anything():
    for table in (container.INSTALL, container.REMOVE, container.UPGRADE):
        lines = table["deb"].splitlines()
        finish = next(i for i, l in enumerate(lines) if "dpkg" in l and "--configure -a" in l)
        changes = [i for i, l in enumerate(lines) if "apt-get" in l and "update" not in l]
        assert changes and finish < min(changes), table["deb"]
        assert "--force-confold" in lines[finish]            # nor may it stop at a question


def test_a_newer_base_that_refuses_a_package_is_left_clean(home, host, tmp_path):
    host.contents["other"] = {"programs": ["/usr/bin/oboro-other-tool"]}
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path))
    container.install(demo_deb(tmp_path, name="other"))
    container.OVERRIDE.unlink()
    host.breaks = {"other"}                                 # the records are moved in name order

    result = container.upgrade()
    assert result["moved"] == ["demo to Ubuntu 26.04"] and "other" in result["problems"][0]
    assert host.containers[UBUNTU]["packages"] == {"demo": "1.0"} and not host.containers[UBUNTU]["broken"]
    assert {r["name"]: r["container"] for r in container.records()} == {
        "demo": UBUNTU, "other": "oboro-ubuntu-24.04"}


def test_a_package_for_another_machine_or_too_little_space_is_refused(home, host, tmp_path, monkeypatch):
    arm = make_deb(tmp_path / "arm.deb", arch="arm64")
    with pytest.raises(container.ContainerError, match="arm64"):
        container.install(arm)
    monkeypatch.setattr(container.shutil, "disk_usage", lambda _path: Usage(free=10 ** 9))
    with pytest.raises(container.ContainerError, match="3 GB of free space"):
        container.install(demo_deb(tmp_path))
    assert host.created == []


def test_each_kind_of_package_has_its_environment(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    record = container.install(make_rpm_header_only(tmp_path / "tool.rpm", name="tool"))
    assert record["container"] == FEDORA and record["version"] == "2.0-1.fc39"
    assert host.created[1][host.created[1].index("--image") + 1] == "registry.fedoraproject.org/fedora:45"
    assert set(host.containers) == {UBUNTU, FEDORA}


# --- removing -------------------------------------------------------------------

def test_removing_the_last_package_removes_the_environment(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    host.contents["other"] = {"programs": ["/usr/bin/oboro-other-tool"]}
    container.install(demo_deb(tmp_path, name="other"))

    result = container.remove("demo")
    assert result["environments_removed"] == [] and UBUNTU in host.containers
    assert host.containers[UBUNTU]["packages"] == {"other": "1.0"}
    assert not (home / ".local/share/applications/demo-app.desktop").exists()
    assert not (home / ".local/bin/oboro-demo-tool").exists()
    assert (home / ".local/bin/oboro-other-tool").exists()

    result = container.remove("other")
    assert result["environments_removed"] == [UBUNTU] and host.containers == {}
    assert host.images_removed == ["docker.io/library/ubuntu:26.04"]
    assert container.records() == [] and not (home / ".local/share/oboro-pkg/packages").exists()
    with pytest.raises(container.ContainerError, match="not installed"):
        container.remove("other")


def test_a_removal_that_waited_for_the_lock_acts_on_what_the_lock_holder_left(home, host, tmp_path, monkeypatch):
    host.contents["other"] = {"programs": ["/usr/bin/oboro-other-tool"]}
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path))
    container.install(demo_deb(tmp_path, name="other"))
    container.OVERRIDE.unlink()                          # Oboro OS now names 26.04

    # The daily update holds the lock, and moves both packages, while the user's
    # click on Remove waits for it.
    real, state = container.locked, {"update_ran": False}

    @contextmanager
    def after_the_update(progress):
        if not state["update_ran"]:
            state["update_ran"] = True
            assert container.upgrade()["moved"] == ["demo to Ubuntu 26.04", "other to Ubuntu 26.04"]
        with real(progress):
            yield

    monkeypatch.setattr(container, "locked", after_the_update)
    container.remove("demo")
    assert host.containers[UBUNTU]["packages"] == {"other": "1.0"}      # purged where it lives now
    assert [r["name"] for r in container.records()] == ["other"]
    assert not (home / ".local/bin/oboro-demo-tool").exists()
    assert (home / ".local/bin/oboro-other-tool").exists()


def test_a_package_is_forgotten_even_if_its_environment_is_gone(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    host.containers.clear()
    container.remove("demo")
    assert container.records() == [] and not (home / ".local/bin/oboro-demo-tool").exists()


# --- updating -------------------------------------------------------------------

def test_an_update_brings_new_versions_into_the_records(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    host.newer = {"demo": "1.1"}
    result = container.upgrade()
    assert result["updated"] == ["demo 1.1"] and result["problems"] == [] and result["moved"] == []
    assert container.records()[0]["version"] == "1.1"
    assert (home / ".local/bin/oboro-demo-tool").exists()
    assert json.loads((home / ".local/share/oboro-pkg/last-update.json").read_text())["updated"] == ["demo 1.1"]
    assert container.upgrade()["updated"] == []


def test_packages_move_to_a_newer_environment(home, host, tmp_path):
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path))
    assert set(host.containers) == {"oboro-ubuntu-24.04"}
    container.OVERRIDE.unlink()                       # Oboro OS now names 26.04

    result = container.upgrade()
    assert result["moved"] == ["demo to Ubuntu 26.04"] and result["problems"] == []
    assert set(host.containers) == {UBUNTU} and result["environments_removed"] == ["oboro-ubuntu-24.04"]
    record = container.records()[0]
    assert (record["container"], record["environment"]) == (UBUNTU, "Ubuntu 26.04")
    assert Path(record["package_file"]).is_file() and record["sha256"]
    assert f" {UBUNTU} " in (home / ".local/bin/oboro-demo-tool").read_text()
    assert f" {UBUNTU} " in (home / ".local/share/applications/demo-app.desktop").read_text()


def test_an_old_environment_with_a_running_program_is_kept_until_it_ends(home, host, tmp_path):
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path))
    old = "oboro-ubuntu-24.04"
    program = start_program(tmp_path, old)            # opened from the menu, with unsaved work
    container.OVERRIDE.unlink()                       # Oboro OS now names 26.04

    result = container.upgrade()
    assert result["moved"] == ["demo to Ubuntu 26.04"] and result["problems"] == []
    assert result["environments_removed"] == [] and set(host.containers) == {old, UBUNTU}
    # The leftover is nobody's installation: not in the list, not upgraded, not offered.
    assert [(p["name"], p["environment"]) for p in container.installed()] == [("demo", "Ubuntu 26.04")]
    assert (home / ".local/share/oboro-pkg/leftover").read_text() == old + "\n"
    assert f" {UBUNTU} " in (home / ".local/bin/oboro-demo-tool").read_text()

    container.upgrade()
    assert old in host.containers                     # still running: still there

    shutil.rmtree(program)                            # the program is closed
    result = container.upgrade()
    assert result["environments_removed"] == [old] and set(host.containers) == {UBUNTU}
    assert not (home / ".local/share/oboro-pkg/leftover").exists()
    assert host.images_removed == ["docker.io/library/ubuntu:24.04"]


def test_a_newer_file_does_not_end_a_program_of_the_older_environment(home, host, tmp_path):
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path, "1.0"))
    program = start_program(tmp_path, "oboro-ubuntu-24.04")
    container.OVERRIDE.unlink()

    record = container.install(demo_deb(tmp_path, "2.0"))
    assert record["container"] == UBUNTU and "oboro-ubuntu-24.04" in host.containers
    shutil.rmtree(program)
    container.upgrade()
    assert set(host.containers) == {UBUNTU}


def test_the_last_package_goes_but_not_the_program_running_from_it(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    program = start_program(tmp_path, UBUNTU)
    result = container.remove("demo")
    assert result["environments_removed"] == [] and UBUNTU in host.containers
    assert container.records() == [] and not (home / ".local/bin/oboro-demo-tool").exists()
    assert (home / ".local/share/oboro-pkg/leftover").exists()

    # Nothing is installed any more, so only the leftover can bring the daily update.
    shutil.rmtree(program)
    assert container.upgrade()["environments_removed"] == [UBUNTU] and host.containers == {}
    assert not (home / ".local/share/oboro-pkg/leftover").exists()


def test_the_daily_update_also_runs_for_a_leftover_environment():
    unit = (Path(__file__).parents[2] / "build/rootfs-overlay/usr/lib/systemd/user/oboro-pkg-update.service").read_text()
    conditions = [l for l in unit.splitlines() if l.startswith("Condition")]
    # Alternatives ("|"): the update runs if packages are installed or a leftover waits.
    assert conditions == ["ConditionDirectoryNotEmpty=|%h/.local/share/oboro-pkg/installed",
                          f"ConditionPathExists=|%h/.local/share/oboro-pkg/{container.LEFTOVER}"]


def test_only_a_program_of_this_user_in_this_environment_counts(home, host, tmp_path, monkeypatch):
    def running(*argv, pid=1):
        process = tmp_path / "proc" / str(pid)
        process.mkdir(exist_ok=True)
        (process / "cmdline").write_bytes(b"".join(a.encode() + b"\0" for a in argv))

    running("vim", UBUNTU, pid=11)                                       # a file of that name
    running("podman", "inspect", "--type", "container", UBUNTU, pid=12)
    running("podman", "exec", "--interactive", "oboro-ubuntu-24.04", "hello", pid=13)   # another one
    (tmp_path / "proc" / "self").mkdir()
    (tmp_path / "proc" / "self" / "cmdline").write_bytes(b"podman\0exec\0" + UBUNTU.encode() + b"\0")
    assert not container._in_use(UBUNTU)

    running("/bin/sh", "/usr/bin/distrobox-enter", "--name", UBUNTU, "--", "demo-app", pid=14)
    assert container._in_use(UBUNTU) and not container._in_use(FEDORA)
    mine = os.getuid()
    with monkeypatch.context() as other:
        other.setattr(container.os, "getuid", lambda: mine + 1)
        assert not container._in_use(UBUNTU)                             # somebody else's
    shutil.rmtree(tmp_path / "proc" / "14")
    running("/bin/sh", "/usr/bin/distrobox", "enter", UBUNTU, pid=15)
    assert container._in_use(UBUNTU)


def test_a_package_that_cannot_move_stays_where_it_works(home, host, tmp_path):
    container.OVERRIDE.write_text(json.dumps({"deb": {"image": "docker.io/library/ubuntu:24.04"}}))
    container.install(demo_deb(tmp_path))
    container.OVERRIDE.unlink()
    host.refuses = {"demo"}
    host.newer = {"demo": "1.0+security1"}

    result = container.upgrade()
    record = container.records()[0]
    assert record["container"] == "oboro-ubuntu-24.04" and "could not be moved to Ubuntu 26.04" in result["problems"][0]
    # It is still updated where it is, and still starts from there.
    assert record["version"] == "1.0+security1" and result["updated"] == ["demo 1.0+security1"]
    assert " oboro-ubuntu-24.04 " in (home / ".local/bin/oboro-demo-tool").read_text()
    assert set(host.containers) == {"oboro-ubuntu-24.04"}        # the empty new one was removed again

    # The next day it is not tried again: every attempt downloads an environment.
    host.refuses = set()
    assert container.upgrade()["moved"] == [] and len(host.created) == 2
    record = container.records()[0]
    record["move_failed"]["time"] -= container.RETRY_MOVE_AFTER + 1
    container._save(record)
    assert container.upgrade()["moved"] == ["demo to Ubuntu 26.04"]
    assert set(host.containers) == {UBUNTU} and "move_failed" not in container.records()[0]
    assert "problem" not in container.records()[0]


def test_a_lost_environment_is_made_again_from_the_kept_files(home, host, tmp_path):
    container.install(demo_deb(tmp_path))
    host.containers.clear()
    result = container.upgrade()
    assert result["moved"] == ["demo to Ubuntu 26.04"] and host.containers[UBUNTU]["packages"] == {"demo": "1.0"}

    host.containers.clear()
    host.unreachable = {"docker.io/library/ubuntu:26.04"}
    result = container.upgrade()
    assert "could not be downloaded" in result["problems"][0] and len(container.records()) == 1


def test_entering_never_makes_a_container(home, host):
    assert container.enter("oboro-missing", "true")[0] == 125
    assert container.enter_capture("oboro-missing", "true")[0] == 125
    assert host.containers == {}


def test_an_environment_is_started_in_a_scope_of_its_own(home, host, tmp_path, monkeypatch):
    container.install(demo_deb(tmp_path))
    assert host.scoped == [UBUNTU]                     # the first start, and only that one
    host.containers[UBUNTU]["running"] = False         # the computer was switched off
    container.upgrade()                                # the daily update is a service
    assert host.scoped == [UBUNTU, UBUNTU] and host.containers[UBUNTU]["running"]
    container.upgrade()
    assert len(host.scoped) == 2                       # it was running; nothing to start

    # Without a session that can make scopes it is started all the same.
    fake_capture = host.capture
    monkeypatch.setattr(container, "capture", lambda argv: (1, "", "Failed to connect to bus")
                        if argv[0] == "systemd-run" else fake_capture(argv))
    host.containers[UBUNTU]["running"] = False
    assert container.enter(UBUNTU, "true")[0] == 0
    assert len(host.scoped) == 2 and host.containers[UBUNTU]["running"]


# --- where a file came from -----------------------------------------------------

def test_a_checksum_from_the_publisher_can_be_compared(tmp_path):
    file = tmp_path / "x.deb"
    file.write_bytes(b"package")
    sha256 = provenance.digest(file)
    assert len(sha256) == 64
    assert provenance.compare(file, f"SHA256 (x.deb) = {sha256.upper()}") == {"algorithm": "sha256", "matches": True}
    assert provenance.compare(file, "0" * 64) == {"algorithm": "sha256", "matches": False}
    assert provenance.compare(file, provenance.digest(file, "md5"))["algorithm"] == "md5"
    assert provenance.compare(file, "sha512:" + provenance.digest(file, "sha512"))["matches"] is True
    assert provenance.compare(file, "see the website") == {"algorithm": None, "matches": None}


def test_the_download_address_is_read_if_it_was_recorded(tmp_path):
    file = tmp_path / "x.deb"
    file.write_bytes(b"package")
    assert provenance.origin(file) == "" and provenance.origin(tmp_path / "missing") == ""
    try:
        os.setxattr(file, provenance.ORIGIN_ATTRIBUTE, b"https://example.org/demo.deb\x07\n")
    except OSError:
        pytest.skip("this file system keeps no extended attributes")
    assert provenance.origin(file) == "https://example.org/demo.deb"


# --- small things ---------------------------------------------------------------

def test_program_output_becomes_readable_lines():
    assert container.clean("\x1b[32m [ OK ]\x1b[0m\n") == "[ OK ]"
    assert container.clean("10%\r 50%\r100% done\r\n") == "100% done"
    assert container.clean(" \t\n") == ""
    assert container.tail("a\n\nb\nc\nd\ne\n") == "b c d e"


def test_the_command_line_answers_in_one_line_of_json(home, host, tmp_path, capsys):
    deb = demo_deb(tmp_path)
    assert cli.main(["oboro_pkg", "checksum", str(deb), provenance.digest(deb)]) == 0
    assert json.loads(capsys.readouterr().out) == {"algorithm": "sha256", "matches": True}

    assert cli.main(["oboro_pkg", "env-install", str(deb), "--sha256", provenance.digest(deb)]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert lines[-1]["installed"]["name"] == "demo" and all("progress" in line for line in lines[:-1])
    assert cli.main(["oboro_pkg", "env-list"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["name"] == "demo"
    assert cli.main(["oboro_pkg", "env-upgrade"]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["upgraded"]["problems"] == []
    assert cli.main(["oboro_pkg", "env-remove", "demo", "--kind", "rpm"]) == 1      # it is a .deb
    assert "not installed" in json.loads(capsys.readouterr().out.splitlines()[-1])["error"]
    assert cli.main(["oboro_pkg", "env-remove", "demo", "--kind", "deb"]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[-1])["environments_removed"] == [UBUNTU]

    options = ["a", "--sha256", "abc", "b"]
    assert cli.take(options, "--sha256") == "abc" and options == ["a", "b"]
    assert cli.take(options, "--kind") is None
