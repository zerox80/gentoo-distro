#!/usr/bin/env python3
"""Minimal QMP client for driving the test VM.

    scripts/qmp.py <socket> <command> ['{"json": "arguments"}']

Prints the reply as JSON and exits non-zero if QEMU reports an error.
"""
import json
import socket
import sys


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    path, command = sys.argv[1], sys.argv[2]
    arguments = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None

    sock = socket.socket(socket.AF_UNIX)
    sock.settimeout(30)
    sock.connect(path)
    stream = sock.makefile("rw")
    json.loads(stream.readline())  # greeting

    def call(name, args=None):
        message = {"execute": name}
        if args:
            message["arguments"] = args
        stream.write(json.dumps(message) + "\n")
        stream.flush()
        while True:  # skip asynchronous events
            reply = json.loads(stream.readline())
            if "return" in reply or "error" in reply:
                return reply

    call("qmp_capabilities")
    reply = call(command, arguments)
    print(json.dumps(reply))
    return 1 if "error" in reply else 0


if __name__ == "__main__":
    sys.exit(main())
