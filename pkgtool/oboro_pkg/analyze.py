"""Decide whether a .deb or .rpm can be installed on this system as it is.

Nothing here changes the system and none of it needs root. The package is
unpacked into a temporary directory and looked at:

* is it built for this kind of machine,
* would any of its files replace a file that is already there,
* does every program in it find the shared libraries it asks for: in the
  package, but only where the program's loader looks for them, on this
  system, or among the libraries Gentoo can add.

Only if all three hold is the package installed. A package that fails one of
them is refused with the reason, rather than installed and left broken.
"""
from __future__ import annotations

import fnmatch
import os
import posixpath
import re
import shutil
import stat
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from . import archive, elf, sonames

OUR_ARCHITECTURES = {"amd64", "x86_64", "all", "noarch", "any"}
# Top-level directories that are links on this system ("merged /usr"). A
# package's /bin/foo ends up as /usr/bin/foo.
MERGED = (("usr/sbin/", "usr/bin/"), ("sbin/", "usr/bin/"), ("bin/", "usr/bin/"),
          ("lib64/", "usr/lib64/"), ("lib/", "usr/lib/"))
# Where the loader looks without being told (Gentoo profile 23.0, multilib):
# 64-bit programs in /usr/lib64, 32-bit ones in /usr/lib. It is not told about
# /usr/lib/x86_64-linux-gnu, where Debian keeps its libraries.
LOADER_DIRS = {"x86-64": ("/usr/lib64",), "i386": ("/usr/lib",)}
LIB_TOKEN = {"x86-64": "lib64", "i386": "lib"}          # what $LIB stands for in an RPATH
# FEATURES=multilib-strict (on by default) refuses 64-bit shared objects that
# lie directly in one of these folders (portage's install-qa-check.d/80multilib-strict
# with MULTILIB_STRICT_DIRS of the multilib profile feature).
STRICT_DIRS = ("/lib32", "/usr/lib32", "/usr/lib", "/usr/kde/*/lib32", "/usr/kde/*/lib",
               "/usr/qt/*/lib32", "/usr/qt/*/lib", "/usr/X11R6/lib32", "/usr/X11R6/lib")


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
    # soname -> folders the package keeps it in, where the programs that need it do not look
    misplaced: dict[str, list[str]] = field(default_factory=dict)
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
    while relative.startswith("./"):
        relative = relative[2:]
    relative = relative.lstrip("/")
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


def _remove_tree(path: Path) -> None:
    """Remove an unpacked package, whatever modes it gave its folders. A folder
    nobody may enter cannot be emptied, so ``rmtree`` alone would leave the
    whole tree behind, and with it a hostile package's gigabytes."""
    stack = [str(path)]
    while stack:
        directory = stack.pop()
        _open_up(directory)
        try:
            with os.scandir(directory) as entries:
                stack += [entry.path for entry in entries if entry.is_dir(follow_symlinks=False)]
        except OSError:
            pass
    shutil.rmtree(path, ignore_errors=True)


def _sweep_leftovers(directory: str, older_than: int = 3600) -> None:
    """Remove what an analysis that was killed (a window closed, a power cut)
    left behind: its own earlier work folders, an hour old or more."""
    now = time.time()
    try:
        candidates = [Path(directory) / name for name in os.listdir(directory)
                      if name.startswith("oboro-pkg-")]
    except OSError:
        return
    for candidate in candidates:
        try:
            status = os.lstat(candidate)
            if (stat.S_ISDIR(status.st_mode) and status.st_uid == os.getuid()
                    and now - status.st_mtime > older_than):
                _remove_tree(candidate)
        except OSError:
            continue


def final_dir(directory: str) -> str:
    """A folder as it is on this system once the package is installed."""
    return installed_path(posixpath.normpath(directory) + "/").rstrip("/") or "/"


@dataclass(frozen=True)
class Loadable:
    """An ELF file of the package, or a link to one, as the loader finds it."""
    name: str                # the file name it is found under
    directory: str           # the folder it ends up in
    path: str                # the real file, relative to the unpacked package
    info: elf.Elf
    alias: bool = False      # a link to the file at ``path``


def expand(entry: str, origin: str, machine: str) -> str | None:
    """An RPATH or RUNPATH entry as a folder on this system, or None if the
    loader's answer depends on something we cannot know: the current folder
    or a token like $PLATFORM. $ORIGIN is the folder of the file with the entry."""
    tokens = {"ORIGIN": origin, "LIB": LIB_TOKEN[machine]}
    unknown = False

    def value(match) -> str:
        nonlocal unknown
        found = tokens.get(match.group(1) or match.group(2))
        unknown = unknown or found is None
        return found or ""

    text = re.sub(r"\$(?:\{(\w+)\}|(\w+))", value, entry)
    if unknown or "$" in text or not text.startswith("/"):
        return None
    return final_dir(text)


def conf_dirs_of(text: str) -> list[str]:
    """The folders a file in /etc/ld.so.conf.d names (one per line)."""
    found = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line.startswith("/"):
            found.append(final_dir(line))
    return found


def _search_path(item: Loadable, conf_dirs: list[str], inherited: set[str]) -> set[str]:
    """Folders in which the loader looks for what ``item`` needs."""
    own = {d for entry in (item.info.runpath or item.info.rpath)
           if (d := expand(entry, item.directory, item.info.machine))}
    if item.info.runpath:
        inherited = set()               # with a RUNPATH no RPATH is used at all
    return own | inherited | set(LOADER_DIRS[item.info.machine]) | set(conf_dirs)


def unresolved(objects: list[Loadable], conf_dirs: list[str]) -> dict[tuple[str, str], list[str]]:
    """{(soname, machine): folders the package keeps it in} for every library
    that a program or library of the package asks for and the package does not
    provide where that file looks: not in a default folder of its machine
    type, not in a folder an ld.so.conf.d file of the package names, not in
    its RUNPATH (or RPATH, which also reaches the libraries it loads)."""
    users = [o for o in objects if not o.alias and o.info.machine in LOADER_DIRS]
    by_name: dict[str, list[Loadable]] = {}
    for item in objects:
        by_name.setdefault(item.name, []).append(item)
    inherited: dict[str, set[str]] = {user.path: set() for user in users}

    def providers(user: Loadable, soname: str, look: set[str]) -> list[Loadable]:
        return [p for p in by_name.get(soname, [])
                if p.info.machine == user.info.machine and p.directory in look]

    # An RPATH counts for the libraries a file loads, and for theirs in turn.
    changed = True
    while changed:
        changed = False
        for user in users:
            if user.info.runpath:
                continue
            look = _search_path(user, conf_dirs, inherited[user.path])
            passed = inherited[user.path] | {d for entry in user.info.rpath
                                             if (d := expand(entry, user.directory, user.info.machine))}
            for soname in user.info.needed:
                for provider in providers(user, soname, look):
                    if not passed <= inherited[provider.path]:
                        inherited[provider.path] |= passed
                        changed = True

    missing: dict[tuple[str, str], list[str]] = {}
    for user in users:
        look = _search_path(user, conf_dirs, inherited[user.path])
        for soname in user.info.needed:
            if not providers(user, soname, look):
                missing[(soname, user.info.machine)] = sorted({
                    p.directory for p in by_name.get(soname, []) if p.info.machine == user.info.machine})
    return missing


def _inside(tree: Path, link: Path) -> Path | None:
    """The file a symbolic link of the unpacked package leads to, read as the
    installed system will: an absolute target starts at the package's root,
    not at this machine's. None if it leads out of the package, nowhere, or
    in a circle, or not to a regular file."""
    target = os.readlink(link)
    path = [] if target.startswith("/") else list(link.relative_to(tree).parts[:-1])
    pending = target.split("/")[::-1]
    hops = 1
    while pending:
        part = pending.pop()
        if part in ("", "."):
            continue
        if part == "..":
            if path:
                path.pop()
            continue
        path.append(part)
        try:
            status = os.lstat(tree.joinpath(*path))     # every folder before it is a real one
        except OSError:
            return None
        if stat.S_ISLNK(status.st_mode):
            hops += 1
            if hops > 20:
                return None
            target = os.readlink(tree.joinpath(*path))
            path.pop()
            if target.startswith("/"):
                path = []
            pending.extend(target.split("/")[::-1])
    if not path:
        return None
    final = tree.joinpath(*path)
    return final if stat.S_ISREG(os.lstat(final).st_mode) else None


def _some(names: list[str]) -> str:
    return ", ".join(names[:3]) + (" and more" if len(names) > 3 else "")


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
    strict: dict[str, list[str]] = {}          # folder -> 64-bit libraries Portage would refuse in it
    libraries = host_libraries(_ldconfig() if ldconfig_output is None else ldconfig_output)
    scratch = "/var/tmp" if os.access("/var/tmp", os.W_OK) else None
    _sweep_leftovers(scratch or tempfile.gettempdir())
    work = Path(tempfile.mkdtemp(prefix="oboro-pkg-", dir=scratch))
    try:
        tree = work / "files"
        archive.unpack(path, tree)

        files: dict[str, Loadable] = {}                 # ELF files, by their path in the package
        links: list[tuple[str, str, str]] = []          # (name, folder, real path) of links to files
        conf_dirs: list[str] = []
        _open_up(str(tree))
        for directory, _dirs, names in os.walk(tree):
            for name in _dirs:
                _open_up(os.path.join(directory, name))     # before os.walk goes in
            for name in names:
                full = Path(directory) / name
                relative = str(full.relative_to(tree))
                target = installed_path(relative)
                folder = posixpath.dirname(target)
                result.files += 1
                on_system = root / target.lstrip("/")
                if os.path.lexists(on_system) and not on_system.is_dir() and target not in owned:
                    result.conflicts.append(target)
                status = os.lstat(full)
                if stat.S_ISLNK(status.st_mode):
                    real = _inside(tree, full)
                    if real is not None:
                        links.append((name, folder, str(real.relative_to(tree))))
                    continue
                if not stat.S_ISREG(status.st_mode):
                    continue            # a pipe or a device: nothing to read, and opening a pipe waits for ever
                result.size += status.st_size
                if target.startswith("/usr/share/applications/") and name.endswith(".desktop"):
                    result.desktop_files.append(target)
                if folder == "/etc/ld.so.conf.d" and name.endswith(".conf"):
                    # Read no more than is used: a package can state any size.
                    with open(full, "rb") as handle:
                        conf_dirs += conf_dirs_of(handle.read(64 * 1024).decode("utf-8", "replace"))
                info = elf.read(full)
                if info:
                    files[relative] = Loadable(name, folder, relative, info)
            # A directory in the package where the system has a file.
            for name in _dirs:
                target = installed_path(str((Path(directory) / name).relative_to(tree)))
                on_system = root / target.lstrip("/")
                if os.path.lexists(on_system) and not on_system.is_dir():
                    result.conflicts.append(target)

        objects = list(files.values())
        for name, folder, real in links:
            if real in files:
                objects.append(replace(files[real], name=name, directory=folder, alias=True))

        result.libraries_needed = len({soname for item in objects if not item.alias
                                       and item.info.machine in LOADER_DIRS for soname in item.info.needed})
        for item in objects:
            if (not item.alias and item.info.bits == 64 and item.info.shared_object
                    and any(fnmatch.fnmatchcase(item.directory, pattern) for pattern in STRICT_DIRS)):
                strict.setdefault(item.directory, []).append(item.name)
        for (soname, machine), where in sorted(unresolved(objects, conf_dirs).items()):
            here = libraries.get(soname, {}).get(machine)
            if here:
                result.uses.append(here)
            elif machine == "x86-64" and soname in sonames.PACKAGES:
                result.to_add[soname] = sonames.PACKAGES[soname]
            else:
                label = soname if machine == "x86-64" else f"{soname} (32-bit)"
                if where:
                    result.misplaced[label] = where
                elif label not in result.missing:
                    result.missing.append(label)
    finally:
        _remove_tree(work)

    result.conflicts.sort()
    if result.files == 0:
        result.problems.append("The package contains no files.")
    if result.conflicts:
        shown = ", ".join(result.conflicts[:5]) + (" and more" if len(result.conflicts) > 5 else "")
        result.problems.append(
            f"It would replace {len(result.conflicts)} file(s) that are already on this system: {shown}.")
    for folder, names in sorted(strict.items()):
        result.problems.append(
            f"It would put 64-bit libraries directly in {folder} ({_some(sorted(names))}). On this "
            "system that folder is for 32-bit ones and Portage refuses 64-bit ones there; the package "
            "was made for a system that lays out its libraries differently. A compatibility "
            "environment is such a system.")
    if result.misplaced:
        shown = ", ".join(f"{label} in {' and '.join(where)}" for label, where in sorted(result.misplaced.items()))
        result.problems.append(
            f"It carries libraries where the programs that need them do not look on this system: {shown}. "
            "A compatibility environment has the library layout the package was made for.")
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
