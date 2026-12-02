"""Command line of the package installer. The window uses it too.

    python -m oboro_pkg analyze FILE            look at a package; prints JSON (no root)
    python -m oboro_pkg checksum FILE TEXT      compare the file with a checksum someone gives
    python -m oboro_pkg list                    packages installed directly, as JSON (no root)
    python -m oboro_pkg install FILE            install it directly (root)
    python -m oboro_pkg remove NAME             remove it again (root)

In a compatibility environment (as the user, never root):

    python -m oboro_pkg env-list                packages installed in environments, as JSON
    python -m oboro_pkg env-install FILE        install it into the environment for its kind
    python -m oboro_pkg env-remove NAME         remove it again (--kind deb|rpm if both exist)
    python -m oboro_pkg env-upgrade             update the environments and what is in them

install and env-install take --sha256 HEX: the checksum of the file that was
looked at. A file that has changed since is not installed.

analyze reads the file once, into a copy of its own, and looks at that copy:
what it reports and every checksum it prints ("checksums") are of the same
bytes. The window compares a checksum from the publisher with those, not with
the file read again.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from . import archive, container, manage, provenance


def take(options: list[str], flag: str) -> str | None:
    """Remove ``flag VALUE`` from the options and return the value."""
    if flag in options:
        at = options.index(flag)
        if at + 1 < len(options):
            value = options[at + 1]
            del options[at:at + 2]
            return value
    return None


reader_gone = False


def say(line: str) -> None:
    """One line for whoever reads our output: the window. If it has gone (the
    window was closed in the middle of an installation) the work goes on
    without it. A write that fails must not abort the installation halfway,
    and what is written from then on, and what is still buffered, goes
    nowhere."""
    global reader_gone
    if reader_gone:
        return
    try:
        print(line, flush=True)
    except BrokenPipeError:
        reader_gone = True
        nowhere = os.open(os.devnull, os.O_WRONLY)
        for descriptor in (1, 2):               # the window reads both
            try:
                os.dup2(nowhere, descriptor)
            except OSError:
                pass
        os.close(nowhere)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    command, options = argv[1], argv[2:]
    checksum = take(options, "--sha256")
    kind = take(options, "--kind")

    def report(message: str, detail: str = "") -> None:
        say(json.dumps({"progress": message, "detail": detail}))

    def answer(data) -> int:
        # Every answer is one line of JSON, so a reader can take the last line.
        say(json.dumps(data))
        return 0

    try:
        if command == "list":
            return answer(manage.installed())
        if command == "env-list":
            return answer(container.installed())
        if command == "analyze" and options:
            path = Path(options[0])
            # One reading of the file: looked at, and every checksum taken, in
            # a copy nobody else can change. The path may be in a folder of
            # another user's, or on a share, and be another file next time.
            with provenance.snapshot(path) as (copy, checksums):
                found = manage.analyze(copy)
            data = found.as_dict()
            data["path"] = str(path)
            data["installed_version"] = next(
                (p["version"] for p in manage.installed()
                 if p["name"] == manage.ebuild.portage_name(found.name)), None)
            data["sha256"] = checksums["sha256"]
            data["checksums"] = checksums
            data["origin"] = provenance.origin(path)
            data["environment"] = container.status(found.kind, found.name)
            if found.foreign_architecture:
                data["environment"].update(available=False, reason="It is built for another kind of machine.")
            return answer(data)
        if command == "checksum" and len(options) >= 2:
            return answer(provenance.compare(Path(options[0]), options[1]))
        if command == "install" and options:
            return answer({"installed": manage.install(Path(options[0]), report, expected_sha256=checksum)})
        if command == "remove" and options:
            manage.remove(options[0], report)
            return answer({"removed": options[0]})
        if command == "env-install" and options:
            return answer({"installed": container.install(Path(options[0]), report, expected_sha256=checksum)})
        if command == "env-remove" and options:
            return answer({"removed": options[0], **container.remove(options[0], report, kind=kind)})
        if command == "env-upgrade":
            return answer({"upgraded": container.upgrade(report)})
    except (manage.InstallError, archive.PackageError, container.ContainerError) as exc:
        say(json.dumps({"error": str(exc)}))
        return 1
    except OSError as exc:
        say(json.dumps({"error": f"{exc.strerror or exc}: {exc.filename or ''}".strip(": ")}))
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
