"""Installing and removing foreign packages. This part needs root.

A package becomes an ebuild in a small Portage repository of its own
(``oboro-foreign``). Portage then installs it like any other package: it
records every file, refuses to overwrite a file that is already there, and
can remove the package completely.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import pwd
import re
import shutil
import stat
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import analyze as analysis_module
from . import ebuild, provenance

REPO = Path("/var/db/repos/oboro-foreign")
REPO_CONF = Path("/etc/portage/repos.conf/oboro-foreign.conf")
LICENSE_CONF = Path("/etc/portage/package.license/oboro-foreign")
DISTDIR = Path("/var/cache/distfiles")
INSTALLED = Path("/var/db/pkg") / ebuild.CATEGORY


class InstallError(Exception):
    pass


def ensure_repository() -> None:
    (REPO / "profiles").mkdir(parents=True, exist_ok=True)
    (REPO / "metadata").mkdir(exist_ok=True)
    (REPO / "licenses").mkdir(exist_ok=True)
    (REPO / "profiles/repo_name").write_text("oboro-foreign\n")
    (REPO / "profiles/categories").write_text(ebuild.CATEGORY + "\n")
    (REPO / "metadata/layout.conf").write_text(
        "masters = gentoo\nthin-manifests = true\nsign-manifests = false\n")
    (REPO / "licenses" / ebuild.LICENSE).write_text(
        "Software installed from a .deb or .rpm file by the user of this computer.\n"
        "Its licence is whatever the package says; it was accepted by installing it.\n")
    REPO_CONF.parent.mkdir(parents=True, exist_ok=True)
    REPO_CONF.write_text(f"[oboro-foreign]\nlocation = {REPO}\nmasters = gentoo\nauto-sync = no\n")
    LICENSE_CONF.parent.mkdir(parents=True, exist_ok=True)
    LICENSE_CONF.write_text(f"{ebuild.CATEGORY}/* {ebuild.LICENSE}\n")


def installed() -> list[dict]:
    """Foreign packages that are installed, from Portage's own records."""
    found = []
    if not INSTALLED.is_dir():
        return found
    for entry in sorted(INSTALLED.iterdir()):
        match = re.match(r"^(?P<name>.+?)-(?P<version>\d[^-]*(-r\d+)?)$", entry.name)
        if not match:
            continue
        try:
            description = (entry / "DESCRIPTION").read_text().strip()
            size = int((entry / "SIZE").read_text().strip() or 0)
        except (OSError, ValueError):
            description, size = "", 0
        found.append({"name": match["name"], "version": match["version"],
                      "description": description, "size": size})
    return found


def owned_paths(name: str) -> set[str]:
    """Files an installed version of this package owns."""
    paths: set[str] = set()
    if not INSTALLED.is_dir():
        return paths
    for entry in INSTALLED.glob(f"{name}-[0-9]*"):
        try:
            for line in (entry / "CONTENTS").read_text().splitlines():
                parts = line.split(" ")
                if parts[0] == "obj":
                    paths.add(" ".join(parts[1:-2]))
                elif parts[0] == "sym":
                    paths.add(line.split(" ", 1)[1].split(" -> ")[0])
        except OSError:
            continue
    return paths


def parse_owners(qfile_output: str) -> list[str]:
    """Package names from ``qfile``: 'cat/pkg: /path' or 'cat/pkg'."""
    owners = []
    for line in qfile_output.splitlines():
        name = line.split(":", 1)[0].split()[0] if line.strip() else ""
        if "/" in name and name not in owners:
            owners.append(name)
    return owners


def _run(argv: list[str], env: dict | None = None) -> tuple[int, str]:
    result = subprocess.run(argv, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
    return result.returncode, result.stdout + result.stderr


def analyze(path: Path) -> analysis_module.Analysis:
    name = ebuild.portage_name(analysis_module.archive.metadata(path).name)
    return analysis_module.analyze(path, owned=owned_paths(name))


def _undo_dir(name: str) -> Path:
    return REPO / ".undo" / name


@contextmanager
def _locked():
    """One installation or removal at a time. A second one would otherwise
    take the first one's half-made files for the leftovers of a crash."""
    (REPO / ".undo").mkdir(parents=True, exist_ok=True)
    with open(REPO / ".undo" / "lock", "w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise InstallError("Another installation or removal is running. Wait for it to finish.") from None
        yield


def _distfiles_of(name: str) -> list[Path]:
    """The package files kept for this package, whatever their version. (Not
    those of "demo-tools" when the package is "demo".)"""
    ours = re.compile(rf"oboro-foreign-{re.escape(name)}-[0-9]+(\.[0-9]+)*\.(deb|rpm)")
    return [p for p in DISTDIR.iterdir() if ours.fullmatch(p.name)] if DISTDIR.is_dir() else []


def _write_durably(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".new")
    with open(temporary, "w") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)
    folder = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(folder)
    finally:
        os.close(folder)


def _begin(name: str, version: str, distfile: Path, was_installed: bool) -> dict:
    """Put the files of the version that is installed (if any) aside, so that
    a failed installation can put them back. Portage needs the new recipe in
    the repository to install it, and the updater reads that repository: a
    recipe for a version that never got installed would be taken for an
    update. What is done is written down first, so that an interrupted run
    can be undone by the next one."""
    undo = _undo_dir(name)
    shutil.rmtree(undo, ignore_errors=True)
    undo.mkdir(parents=True)
    directory = REPO / ebuild.CATEGORY / name
    backup = DISTDIR / f".oboro-foreign-old-{distfile.name}"
    record = {"name": name, "version": version, "distfile": distfile.name, "backup": backup.name,
              "had_recipe": was_installed and directory.is_dir(),
              "had_distfile": was_installed and distfile.is_file(),
              "same_version": (INSTALLED / f"{name}-{version}").is_dir()}
    _write_durably(undo / "intent.json", json.dumps(record))
    if record["had_recipe"]:
        os.rename(directory, undo / "old-recipe")
    else:
        shutil.rmtree(directory, ignore_errors=True)        # leftovers of a package that is not installed
    if record["had_distfile"]:
        os.replace(distfile, backup)
    return record


def _finish(undo: Path, record: dict) -> None:
    """The new version is installed: the old version's backup and package
    files are not needed any more."""
    (undo / "committed").touch()
    DISTDIR.joinpath(record["backup"]).unlink(missing_ok=True)
    for other in _distfiles_of(record["name"]):
        if other.name != record["distfile"]:
            other.unlink(missing_ok=True)
    shutil.rmtree(undo, ignore_errors=True)


def _rollback(undo: Path) -> None:
    """Leave the package's files as they were before ``_begin``: the old
    recipe, Manifest and package file back, or nothing at all if no version
    was installed. Every step can be repeated, so a run that is interrupted
    in here is finished by the next one."""
    try:
        record = json.loads((undo / "intent.json").read_text())
        name, version = record["name"], record["version"]
    except (OSError, ValueError, KeyError):
        shutil.rmtree(undo, ignore_errors=True)             # nothing had been changed yet
        return
    installed_now = (INSTALLED / f"{name}-{version}").is_dir()
    if (undo / "committed").exists() or (installed_now and not record["same_version"]):
        _finish(undo, record)
        return
    directory = REPO / ebuild.CATEGORY / name
    old_recipe = undo / "old-recipe"
    if old_recipe.exists() or not record["had_recipe"]:
        shutil.rmtree(directory, ignore_errors=True)        # what the installation made
        if old_recipe.exists():
            os.rename(old_recipe, directory)
    distfile, backup = DISTDIR / record["distfile"], DISTDIR / record["backup"]
    if not record["had_distfile"]:
        distfile.unlink(missing_ok=True)
    elif backup.exists():
        os.replace(backup, distfile)                        # over the new one, in one step
    shutil.rmtree(undo, ignore_errors=True)


def _recover() -> None:
    """Undo what an installation that was cut short (power, kill) left behind."""
    # Only one installation runs at a time (the caller holds the lock), so a
    # staged copy that is still here belongs to one that is not running.
    for stale in DISTDIR.glob(".oboro-foreign-incoming-*"):
        if stale.is_dir() and not stale.is_symlink():
            shutil.rmtree(stale, ignore_errors=True)
        else:
            stale.unlink(missing_ok=True)
    root = REPO / ".undo"
    if root.is_dir():
        for undo in sorted(root.iterdir()):
            if undo.is_dir():
                _rollback(undo)


def install(path: Path, report=lambda message: None, *, expected_sha256: str | None = None) -> dict:
    """``expected_sha256`` is the checksum of the file the user was shown; a
    file that has changed since is not installed."""
    report("Looking at the package")
    with _locked():
        _recover()
        return _install(path, report, expected_sha256)


def _source(path: Path):
    """The file the user picked, as a stream. Started through pkexec, it is
    read with the rights of the user who asked: the path is in a directory
    that user (or another one) can change, and whatever it has become since
    the window looked at it (a link to a file only root may read, say), root's
    rights must not be what reads it. Run as root directly (the VM tests), a
    link at its end is not followed."""
    uid = os.environ.get("PKEXEC_UID", "")
    if os.geteuid() == 0 and uid.isdigit():
        user = pwd.getpwuid(int(uid))
        process = subprocess.Popen(
            ["cat", "--", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
            user=user.pw_uid, group=user.pw_gid, extra_groups=os.getgrouplist(user.pw_name, user.pw_gid),
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, cwd="/")
        return process.stdout, process
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise InstallError(f"{path} is not a file.")
    return os.fdopen(fd, "rb"), None


def _stage(path: Path, directory: Path) -> tuple[Path, str]:
    """A copy of the package in a directory only root can open, and its
    SHA-256, taken as it is copied."""
    staged = directory / "package"
    digest = hashlib.sha256()
    try:
        source, process = _source(path)
    except OSError as exc:
        raise InstallError(f"The file cannot be read: {exc.strerror or exc}") from exc
    with source:
        fd = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as out:
            while chunk := source.read(4 * 1024 * 1024):
                digest.update(chunk)
                out.write(chunk)
    if process is not None and process.wait() != 0:
        raise InstallError("The file cannot be read.")
    return staged, digest.hexdigest()


def _install(path: Path, report, expected_sha256: str | None) -> dict:
    # Work on a copy only root can change, so that what is checked is what
    # gets installed: in a directory of its own with a name nobody knows
    # before, readable by root alone until it has passed every check.
    DISTDIR.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".oboro-foreign-incoming-", dir=DISTDIR))
    undo = None
    try:
        # Inside the try: a copy that runs out of space leaves half a file, and
        # it must not stay on a disk that is already full.
        staged, digest = _stage(Path(path), stage)
        if expected_sha256 and digest != expected_sha256.lower():
            raise InstallError("The file changed after it was checked. Open it again.")
        found = analyze(staged)
        if not found.installable:
            raise InstallError(" ".join(found.problems))

        name = ebuild.portage_name(found.name)
        version = ebuild.portage_version(found.version)
        ensure_repository()

        # The libraries it uses belong to packages; naming those keeps Portage
        # from removing them while this package is installed.
        depends = sorted(set(found.to_add.values()))
        if found.uses:
            code, output = _run(["qfile", "-q", *found.uses])
            if code == 0:
                depends += parse_owners(output)
        try:
            text = ebuild.render(
                name=found.name, version=found.version, kind=found.kind, summary=found.summary,
                homepage=found.homepage, source_name=Path(path).name, depends=depends)
        except ValueError as exc:
            raise InstallError(f"The package cannot be installed: {exc}") from exc

        distfile = DISTDIR / ebuild.distfile(found.name, found.version, found.kind)
        directory = REPO / ebuild.CATEGORY / name
        undo = _undo_dir(name)
        record = _begin(name, version, distfile, any(p["name"] == name for p in installed()))
        # Portage unpacks it as its own user.
        os.chmod(staged, 0o644)
        staged.replace(distfile)
        directory.mkdir(parents=True)
        recipe = directory / f"{name}-{version}.ebuild"
        recipe.write_text(text, encoding="utf-8")
        code, output = _run(["ebuild", str(recipe), "manifest"])
        if code != 0:
            raise InstallError("Portage did not accept the package: " + output.strip()[-400:])

        report("Installing")
        env = dict(os.environ)
        # Never overwrite a file that is already there, whoever it belongs to.
        # Libraries from Gentoo are fetched as signed binaries; without any to
        # fetch, the network is not used at all.
        env["FEATURES"] = "collision-protect" if found.to_add else "collision-protect -getbinpkg"
        code, output = _run(["emerge", "--ask=n", "--color=n", "--quiet-build=y",
                             f"={ebuild.CATEGORY}/{name}-{version}"], env=env)
        if code != 0:
            lines = [l for l in output.splitlines() if l.strip()]
            raise InstallError("The installation did not work: " + " ".join(lines[-4:])[-500:])
        _finish(undo, record)
        return {"name": name, "version": version, "files": found.files,
                "desktop_files": found.desktop_files}
    except BaseException:
        # Whatever was there before comes back; nothing of a version that was
        # not installed stays in the repository.
        if undo is not None:
            _rollback(undo)
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def remove(name: str, report=lambda message: None) -> None:
    name = ebuild.portage_name(name)
    with _locked():
        _recover()
        if not any(p["name"] == name for p in installed()):
            raise InstallError(f"{name} is not installed")
        report("Removing")
        code, output = _run(["emerge", "--ask=n", "--color=n", "--unmerge", f"{ebuild.CATEGORY}/{name}"])
        if code != 0:
            raise InstallError("The package could not be removed: " + output.strip()[-400:])
        shutil.rmtree(REPO / ebuild.CATEGORY / name, ignore_errors=True)
        for leftover in _distfiles_of(name):
            leftover.unlink(missing_ok=True)
