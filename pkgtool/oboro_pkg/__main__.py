"""Command line of the package installer. The window uses it too.

    python -m oboro_pkg analyze FILE     look at a package; prints JSON (no root)
    python -m oboro_pkg list             installed foreign packages as JSON (no root)
    python -m oboro_pkg install FILE     install it (root)
    python -m oboro_pkg remove NAME      remove it again (root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import archive, manage


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    command, options = argv[1], argv[2:]

    def report(message: str) -> None:
        print(json.dumps({"progress": message}), flush=True)

    try:
        # Every answer is one line of JSON, so a reader can take the last line.
        if command == "list":
            print(json.dumps(manage.installed()))
            return 0
        if command == "analyze" and options:
            found = manage.analyze(Path(options[0]))
            data = found.as_dict()
            data["installed_version"] = next(
                (p["version"] for p in manage.installed()
                 if p["name"] == manage.ebuild.portage_name(found.name)), None)
            print(json.dumps(data))
            return 0
        if command == "install" and options:
            print(json.dumps({"installed": manage.install(Path(options[0]), report)}), flush=True)
            return 0
        if command == "remove" and options:
            manage.remove(options[0], report)
            print(json.dumps({"removed": options[0]}), flush=True)
            return 0
    except (manage.InstallError, archive.PackageError) as exc:
        print(json.dumps({"error": str(exc)}), flush=True)
        return 1
    except OSError as exc:
        print(json.dumps({"error": f"{exc.strerror or exc}: {exc.filename or ''}".strip(": ")}), flush=True)
        return 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
