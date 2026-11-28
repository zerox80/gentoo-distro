"""Command line access to the installer stages, mainly for testing.

    python -m oboro_installer check      judge the request, change nothing
    python -m oboro_installer prepare    partition, format and mount the target
    python -m oboro_installer mount-api  make the target usable as a chroot
    python -m oboro_installer extras     add the optional software that was picked
    python -m oboro_installer bootloader write fstab and install GRUB
    python -m oboro_installer finish     unmount, verify, unlock
    python -m oboro_installer abort      unmount and unlock after a failure
"""
from __future__ import annotations

import json
import sys

from diskguard import evaluate, scan

from . import engine


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__, file=sys.stderr)
        return 2
    command = argv[1]
    try:
        if command == "check":
            request, _ = engine.load_request()
            verdict = evaluate(scan(), request)
            print(json.dumps({"allowed": verdict.allowed, "blockers": verdict.blockers,
                              "warnings": verdict.warnings}, indent=2))
            return 0 if verdict.allowed else 1
        if command == "prepare":
            try:
                engine.prepare()
            except Exception:
                engine.abort()
                raise
        elif command == "mount-api":
            engine.mount_api()
        elif command == "extras":
            engine.install_extras()
        elif command == "bootloader":
            engine.bootloader()
        elif command == "finish":
            engine.finish()
        elif command == "abort":
            for problem in engine.abort():
                print(problem, file=sys.stderr)
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except engine.InstallError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
