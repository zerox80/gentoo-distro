"""Installing and removing foreign packages. This part needs root.

A package becomes an ebuild in a small Portage repository of its own
(``oboro-foreign``). Portage then installs it like any other package: it
records every file, refuses to overwrite a file that is already there, and
can remove the package completely.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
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


def install(path: Path, report=lambda message: None, *, expected_sha256: str | None = None) -> dict:
    """``expected_sha256`` is the checksum of the file the user was shown; a
    file that has changed since is not installed."""
    report("Looking at the package")
    # Work on a copy only root can change, so that what is checked is what
    # gets installed.
    DISTDIR.mkdir(parents=True, exist_ok=True)
    staged = DISTDIR / f".oboro-foreign-incoming-{os.getpid()}"
    shutil.copyfile(path, staged)
    distfile = None
    directory = None
    try:
        if expected_sha256 and provenance.digest(staged) != expected_sha256.lower():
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

        distfile = DISTDIR / ebuild.distfile(found.name, found.version, found.kind)
        staged.replace(distfile)

        directory = REPO / ebuild.CATEGORY / name
        shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True)
        recipe = directory / f"{name}-{version}.ebuild"
        try:
            text = ebuild.render(
                name=found.name, version=found.version, kind=found.kind, summary=found.summary,
                homepage=found.homepage, source_name=Path(path).name, depends=depends)
        except ValueError as exc:
            raise InstallError(f"The package cannot be installed: {exc}") from exc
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
        return {"name": name, "version": version, "files": found.files,
                "desktop_files": found.desktop_files}
    except Exception:
        # Leave nothing behind from an installation that did not happen,
        # unless an earlier version of the package is still installed.
        if directory is not None and not any(p["name"] == directory.name for p in installed()):
            shutil.rmtree(directory, ignore_errors=True)
            if distfile is not None:
                distfile.unlink(missing_ok=True)
        raise
    finally:
        staged.unlink(missing_ok=True)


def remove(name: str, report=lambda message: None) -> None:
    name = ebuild.portage_name(name)
    if not any(p["name"] == name for p in installed()):
        raise InstallError(f"{name} is not installed")
    report("Removing")
    code, output = _run(["emerge", "--ask=n", "--color=n", "--unmerge", f"{ebuild.CATEGORY}/{name}"])
    if code != 0:
        raise InstallError("The package could not be removed: " + output.strip()[-400:])
    shutil.rmtree(REPO / ebuild.CATEGORY / name, ignore_errors=True)
    for leftover in DISTDIR.glob(f"oboro-foreign-{name}-*"):
        leftover.unlink(missing_ok=True)
