"""Decide whether a .deb or .rpm can be installed on this system as it is.

Nothing here changes the system and none of it needs root. The package is
unpacked into a temporary directory and looked at:

* is it built for this kind of machine,
* would any of its files replace a file that is already there,
* does every program in it find the shared libraries it asks for, either in
  the package itself, on this system, or among the libraries Gentoo can add.

Only if all three hold is the package installed. A package that fails one of
them is refused with the reason, rather than installed and left broken.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import archive, elf, sonames

OUR_ARCHITECTURES = {"amd64", "x86_64", "all", "noarch", "any"}
LIBRARY_NAME = re.compile(r"\.so(\.\d+)*$")
# Top-level directories that are links on this system ("merged /usr"). A
# package's /bin/foo ends up as /usr/bin/foo.
MERGED = (("usr/sbin/", "usr/bin/"), ("sbin/", "usr/bin/"), ("bin/", "usr/bin/"),
          ("lib64/", "usr/lib64/"), ("lib/", "usr/lib/"))


@dataclass
class Analysis:
    path: str
    kind: str
    name: str
    version: str
    arch: str
    summary: str
    description: str
    homepage: str
    files: int = 0
    size: int = 0
    desktop_files: list[str] = field(default_factory=list)
    has_scripts: bool = False
    foreign_architecture: bool = False       # built for another kind of machine
    libraries_needed: int = 0
    # soname -> Gentoo package that provides it and is not installed yet
    to_add: dict[str, str] = field(default_factory=dict)
    # paths of the libraries on this system that the package uses
    uses: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)      # libraries nobody can provide
    conflicts: list[str] = field(default_factory=list)    # files that already exist
    problems: list[str] = field(default_factory=list)     # why it cannot be installed
    notes: list[str] = field(default_factory=list)        # worth knowing, not blocking

    @property
    def installable(self) -> bool:
        return not self.problems

    def as_dict(self) -> dict:
        return {**asdict(self), "installable": self.installable}


def installed_path(relative: str) -> str:
    """Where a path from the package ends up on this system."""
    relative = relative.lstrip("./")
    for prefix, replacement in MERGED:
        if relative.startswith(prefix):
            return "/" + replacement + relative[len(prefix):]
    return "/" + relative


def _open_up(path: str) -> None:
    """Let the caller enter a folder of the unpacked package, whatever mode
    the package gave it: a folder nobody can read would hide what is in it."""
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISDIR(mode):
            os.chmod(path, mode | 0o700)
    except OSError:
        pass


def host_libraries(ldconfig_output: str) -> dict[str, dict[str, str]]:
    """``ldconfig -p`` as {soname: {"x86-64": path, "i386": path}}."""
    found: dict[str, dict[str, str]] = {}
    for line in ldconfig_output.splitlines():
        match = re.match(r"^\s+(\S+) \(([^)]*)\) => (\S+)", line)
        if not match:
            continue
        name, flags, path = match.groups()
        machine = "x86-64" if "x86-64" in flags else "i386"
        found.setdefault(name, {}).setdefault(machine, path)
    return found


def _ldconfig() -> str:
    try:
        return subprocess.run(["ldconfig", "-p"], capture_output=True, text=True).stdout
    except OSError:
        return ""


def analyze(path: Path, *, root: Path = Path("/"), ldconfig_output: str | None = None,
            owned: set[str] | None = None) -> Analysis:
    """Look at a package file. ``owned`` holds the paths an already installed
    version of the same package owns; those are not conflicts."""
    meta = archive.metadata(path)
    result = Analysis(path=str(path), kind=meta.kind, name=meta.name, version=meta.version,
                      arch=meta.arch, summary=meta.summary, description=meta.description,
                      homepage=meta.homepage, has_scripts=meta.has_scripts)
    if meta.arch and meta.arch.lower() not in OUR_ARCHITECTURES:
        result.foreign_architecture = True
        result.problems.append(f"It is built for {meta.arch} machines; this one is x86-64.")
        return result

    owned = owned or set()
    libraries = host_libraries(_ldconfig() if ldconfig_output is None else ldconfig_output)
    work = Path(tempfile.mkdtemp(prefix="oboro-pkg-", dir="/var/tmp" if os.access("/var/tmp", os.W_OK) else None))
    try:
        tree = work / "files"
        archive.unpack(path, tree)

        provided: set[str] = set()
        needed: dict[str, set[str]] = {}       # (soname) -> machines that ask for it
        _open_up(str(tree))
        for directory, _dirs, names in os.walk(tree):
            for name in _dirs:
                _open_up(os.path.join(directory, name))     # before os.walk goes in
            for name in names:
                full = Path(directory) / name
                relative = str(full.relative_to(tree))
                target = installed_path(relative)
                result.files += 1
                on_system = root / target.lstrip("/")
                if os.path.lexists(on_system) and not on_system.is_dir() and target not in owned:
                    result.conflicts.append(target)
                status = os.lstat(full)
                if stat.S_ISLNK(status.st_mode):
                    if LIBRARY_NAME.search(name):
                        provided.add(name)
                    continue
                if not stat.S_ISREG(status.st_mode):
                    continue            # a pipe or a device: nothing to read, and opening a pipe waits for ever
                result.size += status.st_size
                if target.startswith("/usr/share/applications/") and name.endswith(".desktop"):
                    result.desktop_files.append(target)
                if LIBRARY_NAME.search(name):
                    provided.add(name)
                info = elf.read(full)
                if info and info.machine in ("x86-64", "i386"):
                    for soname in info.needed:
                        needed.setdefault(soname, set()).add(info.machine)
            # A directory in the package where the system has a file.
            for name in _dirs:
                target = installed_path(str((Path(directory) / name).relative_to(tree)))
                on_system = root / target.lstrip("/")
                if os.path.lexists(on_system) and not on_system.is_dir():
                    result.conflicts.append(target)

        result.libraries_needed = len(needed)
        for soname in sorted(needed):
            if soname in provided:
                continue
            for machine in sorted(needed[soname]):
                here = libraries.get(soname, {}).get(machine)
                if here:
                    result.uses.append(here)
                elif machine == "x86-64" and soname in sonames.PACKAGES:
                    result.to_add[soname] = sonames.PACKAGES[soname]
                else:
                    label = soname if machine == "x86-64" else f"{soname} (32-bit)"
                    if label not in result.missing:
                        result.missing.append(label)
    finally:
        shutil.rmtree(work, ignore_errors=True)

    result.conflicts.sort()
    if result.files == 0:
        result.problems.append("The package contains no files.")
    if result.conflicts:
        shown = ", ".join(result.conflicts[:5]) + (" and more" if len(result.conflicts) > 5 else "")
        result.problems.append(
            f"It would replace {len(result.conflicts)} file(s) that are already on this system: {shown}.")
    if result.missing:
        result.problems.append(
            "It needs libraries that are not available here: " + ", ".join(result.missing) + ".")
    if result.to_add:
        result.notes.append("These are added from Gentoo first: "
                            + ", ".join(sorted(set(result.to_add.values()))) + ".")
    if result.has_scripts:
        result.notes.append("The package brings its own setup scripts. They are written for "
                            "another system, so they are not run when it is installed directly; "
                            "in a compatibility environment they are.")
    if not result.desktop_files:
        result.notes.append("It adds no entry to the application menu; start it from a terminal.")
    return result
