"""The second way to install a .deb or .rpm: in a compatibility environment.

Some packages cannot be put on Oboro OS directly: they need libraries this
system does not have, or they only work after their setup scripts have run.
Such a package is installed where it was made for instead: a small Ubuntu
(for .deb) or Fedora (for .rpm) system that lives in the user's home folder
as a rootless container, made with Distrobox. apt or dnf install the package
there together with everything it needs, and its setup scripts run.

The programs still show up like any other. Menu entries are written to
~/.local/share/applications and commands to ~/.local/bin; each starts its
program inside the environment. The home folder is shared, so files and
settings are where one expects them.

None of this needs an administrator and nothing outside the home folder is
changed. It is not a sandbox either: a program in an environment can read and
change the user's files like any other program the user starts.

An environment is disposable. Every package file is kept, so when Oboro OS
names a newer Ubuntu or Fedora, the packages are installed into a fresh
environment and the old one is removed.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import pwd
import re
import shlex
import shutil
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from . import analyze as analysis
from . import archive, provenance

# What a new environment is made from. A release of Oboro OS changes these
# when a newer Ubuntu or Fedora is the better base; existing installations
# then move over by themselves (see upgrade()).
DEFAULTS = {
    "deb": {"image": "docker.io/library/ubuntu:26.04", "label": "Ubuntu 26.04"},
    "rpm": {"image": "registry.fedoraproject.org/fedora:45", "label": "Fedora 45"},
}
# An administrator can name other images: {"deb": {"image": "...", "label": "..."}}
OVERRIDE = Path("/etc/oboro-pkg/environments.json")
LABEL = "oboro-pkg=1"                       # marks the containers made here
RUN_IN = "/usr/libexec/oboro-pkg/run-in"    # starts a program in an environment
MARKER = "oboro-pkg launcher"
NEEDED_SPACE = 3 * 1024 ** 3
# A package that a newer environment refused is offered to it again after
# this long, not every day: each attempt downloads the environment anew.
RETRY_MOVE_AFTER = 7 * 24 * 3600
PROGRAM_DIRECTORIES = ("/usr/bin", "/bin", "/usr/games", "/usr/local/bin")
PROC = Path("/proc")
# Names the environments that could not be removed because a program was
# still running in them. While it exists the daily update runs even if no
# package is installed any more (oboro-pkg-update.service), to remove them.
LEFTOVER = "leftover"

# --- what runs inside an environment ------------------------------------------
# Each is a shell script for `sh -c`; arguments arrive as $1, $2, ...

# dpkg asks what to do with a configuration file that was changed here and
# in the new package. DEBIAN_FRONTEND does not cover that question and stdin
# is /dev/null, so dpkg would stop with "end of file on stdin" and apt would
# fail. The answer is always: keep the version that is there.
DPKG_OPTIONS = "-o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold"
# A killed apt, or a setup script that failed, leaves dpkg half-way through a
# package, and apt then refuses everything else ("dpkg was interrupted"). So
# each script for .deb files finishes what it can before it starts. rpm and
# dnf have no such command.
DPKG_FINISH = "sudo env DEBIAN_FRONTEND=noninteractive dpkg --force-confdef --force-confold --configure -a\n"

INSTALL = {
    "deb": f"""{DPKG_FINISH}sudo apt-get update
exec sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y --allow-downgrades {DPKG_OPTIONS} "$1"
""",
    "rpm": """exec sudo dnf install -y "$1"
""",
}
REMOVE = {
    "deb": f"""dpkg-query -W "$1" >/dev/null 2>&1 || exit 0
{DPKG_FINISH}sudo env DEBIAN_FRONTEND=noninteractive apt-get purge -y -o Dpkg::Options::=--force-remove-reinstreq "$1" || exit 1
exec sudo env DEBIAN_FRONTEND=noninteractive apt-get autoremove -y --purge
""",
    "rpm": """rpm -q "$1" >/dev/null 2>&1 || exit 0
exec sudo dnf remove -y "$1"
""",
}
UPGRADE = {
    "deb": f"""{DPKG_FINISH}sudo apt-get update
exec sudo env DEBIAN_FRONTEND=noninteractive apt-get -y {DPKG_OPTIONS} dist-upgrade
""",
    "rpm": """exec sudo dnf upgrade -y --refresh
""",
}
# Says "present" if the package is completely installed, else "absent".
PRESENT = {
    "deb": r"""state=$(dpkg-query -W -f '${db:Status-Abbrev}' "$1" 2>/dev/null)
case "$state" in "ii "*) echo present ;; *) echo absent ;; esac
""",
    "rpm": """if rpm -q "$1" >/dev/null 2>&1; then echo present; else echo absent; fi
""",
}
# Prints what an installed package offers and copies its menu entries and
# icons to a folder in the shared home: $1 kind, $2 package, $3 folder.
# Exit status 3: the package is not installed.
INSPECT = r"""kind=$1; name=$2; stage=$3
rm -rf "$stage"; mkdir -p "$stage" || exit 1
if [ "$kind" = deb ]; then
    state=$(dpkg-query -W -f '${db:Status-Abbrev}|${Version}' "$name" 2>/dev/null)
    case "$state" in "ii "*) version=${state#*|} ;; *) version= ;; esac
    files() { dpkg -L "$name"; }
else
    if rpm -q "$name" >/dev/null 2>&1; then
        version=$(rpm -q --qf '%{VERSION}-%{RELEASE}\n' "$name" | head -n 1)
    else
        version=
    fi
    files() { rpm -ql "$name"; }
fi
[ -n "$version" ] || exit 3
printf 'version %s\n' "$version"
entries=$(files | grep -c -E '^/usr(/local)?/share/applications/.*\.desktop$')
files | while IFS= read -r f; do
    case "$f" in
        /usr/share/applications/*.desktop | /usr/local/share/applications/*.desktop)
            [ -f "$f" ] || continue
            cp -L --parents "$f" "$stage/" || continue
            printf 'desktop %s\n' "$f"
            icon=$(sed -n 's/^Icon=//p' "$f" | head -n 1)
            case "$icon" in
                /*) if [ -f "$icon" ] && cp -L --parents "$icon" "$stage/"; then printf 'icon %s\n' "$icon"; fi ;;
            esac ;;
        /usr/share/icons/* | /usr/share/pixmaps/*)
            if [ "$entries" != 0 ] && [ -f "$f" ] && cp -L --parents "$f" "$stage/"; then printf 'icon %s\n' "$f"; fi ;;
        /usr/bin/* | /bin/* | /usr/games/* | /usr/local/bin/*)
            if [ -f "$f" ] && [ -x "$f" ]; then printf 'program %s\n' "$f"; fi ;;
    esac
done
exit 0
"""


class ContainerError(Exception):
    pass


# --- which environment ---------------------------------------------------------

@dataclass(frozen=True)
class Environment:
    kind: str
    image: str
    label: str

    @property
    def container(self) -> str:
        """The container's name says what it is made from, so a newer base
        becomes a new container beside the old one."""
        tail = self.image.rsplit("/", 1)[-1].lower()
        return "oboro-" + re.sub(r"[^a-z0-9.]+", "-", tail).strip("-.")


def environment(kind: str) -> Environment:
    entry = dict(DEFAULTS[kind])
    try:
        chosen = json.loads(OVERRIDE.read_text()).get(kind) or {}
    except (OSError, ValueError, AttributeError):
        chosen = {}
    if isinstance(chosen, dict) and isinstance(chosen.get("image"), str) and chosen["image"].strip():
        entry["image"] = chosen["image"].strip()
        tail = entry["image"].rsplit("/", 1)[-1]
        entry["label"] = str(chosen.get("label") or tail.replace(":", " ").replace("-", " ").title())
    return Environment(kind=kind, image=entry["image"], label=entry["label"])


def unavailable_reason() -> str:
    """Why no environment can be used here, or "" if one can."""
    if os.geteuid() == 0:
        return "An environment belongs to a user account, not to the administrator."
    try:
        live = "rd.live.image" in Path("/proc/cmdline").read_text()
    except OSError:
        live = False
    if live:
        return "Not on the live medium. Install Oboro OS first."
    if not shutil.which("podman") or not shutil.which("distrobox"):
        return "podman and Distrobox are not installed."
    if not _has_subordinate_ids():
        return ("This account has no subordinate user IDs, which containers need. An administrator "
                "can add them with: usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "
                + _user())
    return ""


def _user() -> str:
    return pwd.getpwuid(os.getuid()).pw_name


def _has_subordinate_ids(table: Path = Path("/etc/subuid")) -> bool:
    try:
        owners = {line.split(":", 1)[0] for line in table.read_text().splitlines() if ":" in line}
    except OSError:
        return False
    return bool(owners & {_user(), str(os.getuid())})


def status(kind: str, name: str | None = None) -> dict:
    """For the window: can a package of this kind go into an environment,
    and is this one in there already."""
    env = environment(kind)
    reason = unavailable_reason()
    record = next((r for r in records(kind) if r["name"] == name), None)
    return {"available": not reason, "reason": reason, "label": env.label,
            "installed_version": record.get("version") if record else None}


# --- places in the home folder --------------------------------------------------
# What the environment has to read lies at fixed places below the home folder,
# because that is the part both sides see under the same name.

def state_dir() -> Path:
    return Path.home() / ".local/share/oboro-pkg"


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")


def bin_dir() -> Path:
    return Path.home() / ".local/bin"


def system_application_dirs() -> list[Path]:
    shared = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    places = [Path(d) / "applications" for d in shared if d]
    places += [Path("/usr/share/applications"), Path("/var/lib/flatpak/exports/share/applications"),
               Path.home() / ".local/share/flatpak/exports/share/applications"]
    return [p for p in places if p != data_home() / "applications"]


# --- records --------------------------------------------------------------------

def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._+-]", "_", name)


def _record_file(kind: str, name: str) -> Path:
    return state_dir() / "installed" / f"{kind}-{_safe(name)}.json"


def records(kind: str | None = None) -> list[dict]:
    found = []
    directory = state_dir() / "installed"
    if not directory.is_dir():
        return found
    for file in sorted(directory.glob("*.json")):
        try:
            record = json.loads(file.read_text())
        except (OSError, ValueError):
            continue
        if (isinstance(record, dict) and record.get("name") and record.get("kind") in DEFAULTS
                and (kind is None or record["kind"] == kind)):
            found.append(record)
    return found


def _save(record: dict) -> None:
    file = _record_file(record["kind"], record["name"])
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent=1) + "\n")
    temporary.replace(file)


def installed() -> list[dict]:
    """Packages installed in environments, for a list."""
    return [{"name": r["name"], "version": r.get("version", ""), "kind": r["kind"],
             "description": r.get("summary", ""), "environment": r.get("environment", ""),
             "problem": r.get("problem", "")} for r in records()]


# --- running commands -----------------------------------------------------------

ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def clean(line: str) -> str:
    """One readable line from what a program printed."""
    pieces = [p.strip() for p in ANSI.sub("", line).replace("\t", " ").split("\r") if p.strip()]
    return pieces[-1] if pieces else ""


def tail(output: str, lines: int = 4) -> str:
    kept = [l for l in output.splitlines() if l.strip()]
    return " ".join(kept[-lines:])[-500:]


def _environ() -> dict:
    env = dict(os.environ)
    env.setdefault("USER", _user())       # distrobox enters as $USER
    env["DBX_NON_INTERACTIVE"] = "1"
    # distrobox passes the environment on. Libraries this system preloads are
    # not in the environment, and every program there would complain.
    env.pop("LD_PRELOAD", None)
    return env


def stream(argv: list[str], on_line=None) -> tuple[int, str]:
    """Run a command; its output arrives line by line and is returned."""
    try:
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, text=True, errors="replace", env=_environ())
    except OSError as exc:
        return 127, str(exc)
    kept: list[str] = []
    for raw in process.stdout:
        line = clean(raw)
        if not line:
            continue
        kept.append(line)
        del kept[:-200]
        if on_line:
            on_line(line)
    return process.wait(), "\n".join(kept)


def capture(argv: list[str]) -> tuple[int, str, str]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, errors="replace",
                              stdin=subprocess.DEVNULL, env=_environ())
    except OSError as exc:
        return 127, "", str(exc)
    return done.returncode, done.stdout, done.stderr


def container_exists(name: str) -> bool:
    return capture(["podman", "container", "exists", name])[0] == 0


def container_state(name: str) -> str:
    """"running", "exited", ... or "" if there is no such container."""
    code, output, _ = capture(["podman", "inspect", "--type", "container",
                               "--format", "{{.State.Status}}", name])
    return output.strip() if code == 0 else ""


def _enter_argv(name: str, script: str, args: tuple[str, ...]) -> list[str]:
    return ["distrobox", "enter", "--name", name, "--no-workdir", "--", "sh", "-c", script, "sh", *args]


def start(name: str, on_line=None) -> tuple[int, str]:
    """Start an environment and wait until it is ready. It gets a scope of its
    own in the user's session: podman leaves a container's supervisor with
    whatever started the container, so one started by a service would be
    stopped when that service ends, together with every program running in
    it. The daily update is such a service."""
    argv = _enter_argv(name, "true", ())
    scope = ["systemd-run", "--user", "--scope", "--quiet", "--collect"]
    if capture([*scope, "true"])[0] == 0:
        argv = [*scope, f"--description=Compatibility environment {name}", "--", *argv]
    return stream(argv, on_line)


# distrobox-enter creates a container from its own default image when the one
# it is asked for does not exist. That must never happen under our names.

def _ready(name: str, on_line=None) -> tuple[int, str]:
    state = container_state(name)
    if not state:
        return 125, f"the environment {name} does not exist"
    return (0, "") if state == "running" else start(name, on_line)


def enter(name: str, script: str, *args: str, on_line=None) -> tuple[int, str]:
    code, output = _ready(name, on_line)
    if code != 0:
        return code, output
    return stream(_enter_argv(name, script, args), on_line)


def enter_capture(name: str, script: str, *args: str) -> tuple[int, str, str]:
    code, output = _ready(name)
    if code != 0:
        return code, "", output
    return capture(_enter_argv(name, script, args))


class Progress:
    """Turns phases and the lines programs print into reports."""

    def __init__(self, report):
        self._report = report
        self._phase = ""

    def phase(self, text: str) -> None:
        self._phase = text
        self._report(text, "")

    def line(self, text: str) -> None:
        if text:
            self._report(self._phase, text[:200])


@contextmanager
def locked(progress: Progress):
    """One installation, removal or update at a time per user."""
    state_dir().mkdir(parents=True, exist_ok=True)
    with open(state_dir() / "lock", "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            progress.phase("Waiting for another installation or update to finish")
            fcntl.flock(handle, fcntl.LOCK_EX)
        yield


# --- the environment itself -----------------------------------------------------

def ensure(env: Environment, progress: Progress) -> None:
    """Make the environment if it is not there, and start it."""
    if container_exists(env.container):
        code, output = enter(env.container, "true", on_line=progress.line)
        if code == 0:
            return
        if any(r.get("container") == env.container for r in records()):
            raise ContainerError(f"{env.label} does not start: {tail(output)}")
        # Nothing is installed in it, so a broken one is simply made again.
        capture(["podman", "rm", "--force", "--volumes", env.container])

    if shutil.disk_usage(Path.home()).free < NEEDED_SPACE:
        raise ContainerError(f"{env.label} needs about 3 GB of free space in your home folder.")
    progress.phase(f"Getting {env.label} ready. This happens once and downloads a few hundred MB.")
    argv = ["distrobox", "create", "--yes", "--no-entry", "--name", env.container,
            "--image", env.image, "--additional-flags", f"--label {LABEL}"]
    if Path("/proc/driver/nvidia/version").exists():
        argv.append("--nvidia")       # the host's NVIDIA driver, for 3D in the environment
    code, output = stream(argv, progress.line)
    if code != 0 or not container_exists(env.container):
        raise ContainerError(f"{env.label} could not be downloaded or created: {tail(output)}")
    # The first start installs the basics inside; that takes a few minutes.
    code, output = enter(env.container, "true", on_line=progress.line)
    if code != 0:
        capture(["podman", "rm", "--force", "--volumes", env.container])
        raise ContainerError(f"{env.label} could not be set up: {tail(output)}")


def _ours() -> list[str] | None:
    """The environments made here, or None if podman did not say."""
    code, output, _ = capture(["podman", "ps", "--all", "--filter", f"label={LABEL}",
                               "--format", "{{.Names}}"])
    return output.split() if code == 0 else None


def _in_use(name: str) -> bool:
    """Is a program of this user running in the environment? Starting one
    (distrobox-enter) is a `podman exec` that stays until the program ends,
    so the processes of the host show it; the container's own processes do
    not tell a program from the keep-alive loop."""
    me = os.getuid()
    try:
        entries = list(PROC.iterdir())
    except OSError:
        return True                       # no way to tell: keep it
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != me:
                continue
            argv = [a.decode(errors="replace") for a in (entry / "cmdline").read_bytes().split(b"\0") if a]
        except OSError:
            continue                      # it ended meanwhile, or is not ours to look at
        head = [os.path.basename(a) for a in argv[:3]]
        if name in argv and (
                (head[0] == "podman" and "exec" in argv) or "distrobox-enter" in head
                or ("distrobox" in head and "enter" in argv)):
            return True
    return False


def _drop_unused() -> list[str]:
    """Remove the environments made here that hold no package any more. One
    that a program is still running in stays: removing it would end the
    program, with whatever the user has not saved. It is looked at again by
    the next installation, removal or update, and the daily update is
    started for it (see LEFTOVER)."""
    used = {r.get("container") for r in records()}
    dropped, kept = [], []
    listed = _ours()
    for name in listed or []:
        if name in used:
            continue
        if _in_use(name):
            kept.append(name)
            continue
        code, image, _ = capture(["podman", "inspect", "--type", "container",
                                  "--format", "{{.ImageName}}", name])
        capture(["podman", "rm", "--force", "--volumes", name])
        if code == 0 and image.strip():
            capture(["podman", "rmi", image.strip()])     # refused if something else uses it
        dropped.append(name)
    if listed is not None:
        marker = state_dir() / LEFTOVER
        if kept:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text("".join(f"{name}\n" for name in kept))
        else:
            marker.unlink(missing_ok=True)
    return dropped


# --- menu entries and commands --------------------------------------------------

def rewrite_desktop(text: str, container: str, *, icon: str | None = None,
                    window_class: str | None = None) -> str:
    """A menu entry from the environment, changed to start its program there."""
    lines, has_class = [], re.search(r"^StartupWMClass=", text, re.MULTILINE) is not None
    for line in text.splitlines():
        if line.startswith("Exec="):
            line = f"Exec={RUN_IN} {container} {line[5:].strip()}"
        elif line.startswith(("TryExec=", "DBusActivatable=")):
            continue                  # neither the program nor its D-Bus service is on this side
        elif line.startswith("Icon=") and icon:
            line = f"Icon={icon}"
        lines.append(line)
        if line.strip() == "[Desktop Entry]":
            lines.append(f"X-Oboro-Environment={container}")
            if window_class and not has_class:
                lines.append(f"StartupWMClass={window_class}")
    return "\n".join(lines) + "\n"


def launcher(container: str, program: str) -> str:
    """A command in ~/.local/bin that runs a program in its environment."""
    quoted = shlex.quote
    return (f"#!/bin/sh\n# {MARKER}: {program} in {container}\n"
            f'[ "${{CONTAINER_ID:-}}" = {quoted(container)} ] && exec {quoted(program)} "$@"\n'
            f'exec {RUN_IN} {quoted(container)} {quoted(program)} "$@"\n')


def _is_launcher(path: Path) -> bool:
    try:
        with open(path, errors="replace") as handle:
            return MARKER in handle.read(200)
    except OSError:
        return False


def _host_command(name: str) -> str | None:
    """A command of this name that is not one of the launchers written here."""
    places = [p for p in (os.environ.get("PATH") or os.defpath).split(":")
              if p and Path(p) != bin_dir()]
    return shutil.which(name, path=":".join(places))


def _icon_target(path: str) -> Path | None:
    if path.startswith("/usr/share/icons/"):
        return data_home() / "icons" / path[len("/usr/share/icons/"):]
    if path.startswith("/usr/share/pixmaps/"):
        return data_home() / "icons" / os.path.basename(path)
    return None


def _digest(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def _written(record: dict | None) -> dict[str, str]:
    """The files an installation wrote, each with the fingerprint of what it
    held then. An older record has none: the fingerprint is empty."""
    sums = (record or {}).get("checksums") or {}
    return {path: sums.get(path, "") for path in (record or {}).get("created", [])}


def _untouched(path: str, fingerprint: str) -> bool:
    """Is this still what was written here, and not something the user changed
    or put in its place? A file that is not there counts as untouched."""
    file = Path(path)
    if not os.path.lexists(file):
        return True
    if file.is_symlink():
        return False
    if fingerprint:
        return _digest(file) == fingerprint
    # Without a fingerprint it has to look like what was written.
    if file.suffix == ".desktop":
        try:
            return "\nX-Oboro-Environment=" in file.read_text(errors="replace")
        except OSError:
            return False
    return _is_launcher(file) if file.parent == bin_dir() else True


def _delete(paths, written: dict[str, str] | None = None) -> list[str]:
    """Remove files written here, and the folders that became empty. With
    ``written`` (path: fingerprint), a file someone changed is left alone.
    Returns the files that were left."""
    limits = {data_home() / "icons", state_dir()}
    left = []
    for text in paths:
        if written is not None and not _untouched(text, written.get(text, "")):
            left.append(text)
            continue
        path = Path(text)
        try:
            path.unlink()
        except OSError:
            continue
        parent = path.parent
        while any(limit in parent.parents for limit in limits):
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return left


def _refresh_menu() -> None:
    applications = data_home() / "applications"
    if shutil.which("update-desktop-database") and applications.is_dir():
        capture(["update-desktop-database", str(applications)])
    theme = data_home() / "icons/hicolor"
    if theme.is_dir():
        os.utime(theme)               # makes the desktop look at the icons again


def export(env: Environment, kind: str, name: str, stage: Path, found: dict,
           previous: dict[str, str]) -> dict:
    """Write menu entries, icons and commands for an installed package.
    ``found`` is what INSPECT printed; ``previous`` holds the files an earlier
    installation of this package wrote (see _written), which may be replaced
    as long as nobody has changed them since."""
    created: list[str] = []
    entries: list[str] = []
    programs: list[str] = []
    notes: list[str] = []
    changed: dict[str, str] = {}       # menu entries the user changed, kept as they are
    system = system_application_dirs()
    applications = data_home() / "applications"

    def edited(path: Path) -> bool:
        """A file this package wrote before, which has been changed since."""
        return str(path) in previous and not _untouched(str(path), previous[str(path)])

    def free(path: Path) -> bool:
        return not os.path.lexists(path) or (str(path) in previous and not edited(path))

    for entry in found["desktop"]:
        source = stage / entry.lstrip("/")
        try:
            text = source.read_text(errors="replace")
        except OSError:
            continue
        base = os.path.basename(entry)
        target, window_class = applications / base, None
        # Under its own name the desktop connects the program's windows to the
        # entry. If the name is taken, it gets another and says whose windows
        # it means. An entry of this package that the user has edited is not
        # "taken": it stays as it is, and no second one is made beside it.
        if not edited(target) and (not free(target) or any((d / base).exists() for d in system)):
            target, window_class = applications / f"oboro-{kind}-{base}", base[:-len(".desktop")]
        if edited(target):
            changed[str(target)] = previous[str(target)]
            notes.append(f"The menu entry {target.name} was changed by you, so it was left as it is.")
        elif not free(target):
            notes.append(f"{target.name} is already the name of another menu entry in "
                         f"{applications}, so the one from this package is not added.")
            continue
        icon_name = next((l[5:].strip() for l in text.splitlines() if l.startswith("Icon=")), "")
        icon_path = None
        if icon_name.startswith("/"):
            staged = stage / icon_name.lstrip("/")
            if staged.is_file():
                copy = state_dir() / "icons" / f"{kind}-{_safe(name)}" / staged.name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(staged, copy)
                created.append(str(copy))
                icon_path = str(copy)
        elif icon_name:
            for icon in found["icon"]:
                file = Path(icon)
                copy = _icon_target(icon)
                if copy is None or icon_name not in (file.stem, file.name) or not free(copy):
                    continue
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(stage / icon.lstrip("/"), copy)
                created.append(str(copy))
        if str(target) not in changed:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(rewrite_desktop(text, env.container, icon=icon_path, window_class=window_class))
        created.append(str(target))
        entries.append(str(target))

    for program in found["program"]:
        base = os.path.basename(program)
        target = bin_dir() / base
        existing = _host_command(base)
        if existing:
            notes.append(f"{base} is already a command on this system ({existing}), so the one "
                         f"from this package is not put beside it.")
            continue
        if edited(target):
            notes.append(f"The command {base} in {bin_dir()} was changed by you, so it was left as it is.")
            continue
        if not free(target):
            notes.append(f"{base} is already the name of another program in {bin_dir()}.")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(launcher(env.container, program))
        target.chmod(0o755)
        created.append(str(target))
        programs.append(base)

    _delete(set(previous) - set(created), previous)
    _refresh_menu()
    # What was written now is fingerprinted, so that a later change is noticed.
    checksums = {path: changed[path] if path in changed else _digest(Path(path)) for path in created}
    return {"created": created, "checksums": checksums, "desktop_files": entries,
            "programs": programs, "notes": notes}


def _forget_exports(record: dict) -> list[str]:
    """Remove what was written for a package. A file the user has changed
    since is left, and returned."""
    left = _delete(record.get("created", []), _written(record))
    record["created"], record["checksums"] = [], {}
    _refresh_menu()
    return left


# --- installing, removing, updating ---------------------------------------------

def _stage() -> Path:
    return Path.home() / ".cache/oboro-pkg" / f"stage-{os.getpid()}"


def sync(env: Environment, kind: str, name: str, previous: dict[str, str]) -> dict:
    """Read what the installed package offers and (re)write its launchers."""
    stage = _stage()
    stage.parent.mkdir(parents=True, exist_ok=True)
    try:
        code, output, errors = enter_capture(env.container, INSPECT, kind, name, str(stage))
        if code == 3:
            raise ContainerError(f"{name} is not installed in {env.label}.")
        if code != 0:
            raise ContainerError(f"{env.label} did not answer: {tail(errors or output)}")
        found: dict = {"version": "", "desktop": [], "icon": [], "program": []}
        for line in output.splitlines():
            key, _, value = line.partition(" ")
            if key == "version":
                found["version"] = value.strip()
            elif key in found and value:
                found[key].append(value)
        result = export(env, kind, name, stage, found, previous)
        result["version"] = found["version"]
        return result
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _install_into(env: Environment, file: Path, meta: archive.Metadata, progress: Progress,
                  previous: dict | None) -> dict:
    """Install a package file into an environment that is running. Returns
    the record of the installation; saving it is the caller's part."""
    progress.phase(f"Installing {meta.name} and what it needs in {env.label}")
    # Whether this package was there before decides what a failure may undo.
    # If that cannot be told, nothing is undone.
    code, answer, _ = enter_capture(env.container, PRESENT[meta.kind], meta.name)
    new_here = code == 0 and answer.split()[-1:] == ["absent"]
    code, output = enter(env.container, INSTALL[meta.kind], str(file), on_line=progress.line)
    if code != 0:
        message = f"{env.label} could not install the package: {tail(output)}"
        if new_here:
            # What a failed installation leaves (a package whose setup script
            # failed, what it pulled in) is in no record, and would make every
            # later installation in this environment fail as well.
            progress.phase(f"Cleaning up after {meta.name}")
            enter(env.container, REMOVE[meta.kind], meta.name, on_line=progress.line)
        raise ContainerError(message)
    progress.phase("Adding it to the applications")
    synced = sync(env, meta.kind, meta.name, _written(previous))
    return {
        "name": meta.name, "kind": meta.kind, "version": synced["version"], "summary": meta.summary,
        "environment": env.label, "container": env.container, "image": env.image,
        "created": synced["created"], "checksums": synced["checksums"],
        "desktop_files": synced["desktop_files"],
        "programs": synced["programs"], "notes": synced["notes"],
        "installed": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def install(path: Path, report=lambda message, detail="": None, *, expected_sha256: str | None = None) -> dict:
    reason = unavailable_reason()
    if reason:
        raise ContainerError(reason)
    progress = Progress(report)
    progress.phase("Looking at the package")
    meta = archive.metadata(path)
    if meta.arch and meta.arch.lower() not in analysis.OUR_ARCHITECTURES:
        raise ContainerError(f"It is built for {meta.arch} machines; this one is x86-64.")
    env = environment(meta.kind)
    with locked(progress):
        # A copy in the home folder: the environment can read it there, and it
        # is kept so the package can be installed again into a newer one.
        packages = state_dir() / "packages"
        packages.mkdir(parents=True, exist_ok=True)
        kept = packages / f"{meta.kind}-{_safe(meta.name)}.{meta.kind}"
        incoming = packages / f".incoming-{os.getpid()}.{meta.kind}"
        try:
            shutil.copyfile(path, incoming)
            checksum = provenance.digest(incoming)
            if expected_sha256 and checksum != expected_sha256.lower():
                raise ContainerError("The file changed after it was checked. Open it again.")
            # What the copy says it is, not what the file said a moment
            # before it was copied: that may have been another file.
            copied = archive.metadata(incoming)
            if (copied.kind, copied.name, copied.arch) != (meta.kind, meta.name, meta.arch):
                raise ContainerError("The file changed after it was checked. Open it again.")
            meta = copied
            previous = next((r for r in records(meta.kind) if r["name"] == meta.name), None)
            ensure(env, progress)
            record = _install_into(env, incoming, meta, progress, previous)
            incoming.replace(kept)
        except Exception:
            # An environment that was made for this package alone goes again.
            _drop_unused()
            raise
        finally:
            incoming.unlink(missing_ok=True)
        record.update(package_file=str(kept), sha256=checksum, origin=provenance.origin(path))
        _save(record)
        if previous and previous.get("container") != env.container:
            _remove_from(previous)        # it used to live in an older environment
        _drop_unused()
        return record


def _remove_from(record: dict, on_line=None) -> tuple[int, str]:
    if not container_exists(record.get("container", "")):
        return 0, ""
    return enter(record["container"], REMOVE[record["kind"]], record["name"], on_line=on_line)


def remove(name: str, report=lambda message, detail="": None, *, kind: str | None = None) -> dict:
    progress = Progress(report)
    with locked(progress):
        # Read the record only now: whoever held the lock may have moved the
        # package to another environment or changed what it exported.
        matches = [r for r in records(kind) if r["name"] == name]
        if not matches:
            raise ContainerError(f"{name} is not installed in an environment.")
        if len(matches) > 1:
            raise ContainerError(f"{name} is installed both from a .deb and from an .rpm file; say which.")
        record = matches[0]
        progress.phase(f"Removing {name}")
        code, output = _remove_from(record, progress.line)
        if code != 0:
            raise ContainerError(f"{name} could not be removed: {tail(output)}")
        left = _forget_exports(record)
        if record.get("package_file"):
            _delete([record["package_file"]])
        _record_file(record["kind"], record["name"]).unlink(missing_ok=True)
        dropped = _drop_unused()
        return {"name": name, "kind": record["kind"], "environments_removed": dropped,
                "left_in_place": left}       # files the user had changed


def upgrade(report=lambda message, detail="": None) -> dict:
    """Bring every environment up to date. Packages in an environment that is
    gone, or older than the one Oboro OS names now, are installed into the
    current one from their kept files."""
    reason = unavailable_reason()
    if reason:
        raise ContainerError(reason)
    progress = Progress(report)
    result: dict = {"updated": [], "moved": [], "problems": []}
    with locked(progress):
        for kind in DEFAULTS:
            mine = records(kind)
            if not mine:
                continue
            env = environment(kind)
            stale = [r for r in mine if _may_move(r, env)
                     and (r.get("container") != env.container or not container_exists(env.container))]
            if stale:
                try:
                    ensure(env, progress)
                except ContainerError as exc:
                    # The packages stay where they are and are tried again next time.
                    result["problems"].append(str(exc))
                else:
                    for record in stale:
                        _move(record, env, progress, result)

            homes: dict[str, Environment] = {}
            for record in records(kind):
                homes.setdefault(record.get("container", ""), Environment(
                    kind, record.get("image", env.image), record.get("environment", env.label)))
            for name, home in homes.items():
                if not container_exists(name):
                    continue
                progress.phase(f"Updating {home.label}")
                code, output = enter(name, UPGRADE[kind], on_line=progress.line)
                if code != 0:
                    result["problems"].append(f"{home.label} could not be updated: {tail(output)}")
                for record in records(kind):
                    if record.get("container") != name:
                        continue
                    try:
                        synced = sync(home, kind, record["name"], _written(record))
                    except ContainerError as exc:
                        record["problem"] = str(exc)
                        _save(record)
                        result["problems"].append(str(exc))
                        continue
                    if synced["version"] != record.get("version"):
                        result["updated"].append(f"{record['name']} {synced['version']}")
                    record.update(synced)
                    record.pop("problem", None)
                    _save(record)
        result["environments_removed"] = _drop_unused()
        result["when"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (state_dir() / "last-update.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def _may_move(record: dict, env: Environment) -> bool:
    failed = record.get("move_failed") or {}
    return failed.get("image") != env.image or time.time() - failed.get("time", 0) > RETRY_MOVE_AFTER


def _move(record: dict, env: Environment, progress: Progress, result: dict) -> None:
    """Install a recorded package into the current environment."""
    name, old = record["name"], dict(record)
    try:
        file = Path(record.get("package_file") or "")
        meta = archive.metadata(file)
        new = _install_into(env, file, meta, progress, record)
    except (ContainerError, archive.PackageError, OSError) as exc:
        record["problem"] = f"It could not be moved to {env.label}: {exc}"
        record["move_failed"] = {"image": env.image, "time": int(time.time())}
        if record.get("container") == env.container or not container_exists(record.get("container", "")):
            _forget_exports(record)       # its launchers would lead nowhere
        _save(record)
        result["problems"].append(f"{name}: {record['problem']}")
        return
    new.update(package_file=record.get("package_file"), sha256=record.get("sha256", ""),
               origin=record.get("origin", ""))
    _save(new)
    if old.get("container") != env.container:
        _remove_from(old)
    result["moved"].append(f"{name} to {env.label}")
