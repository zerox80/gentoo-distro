#!/usr/bin/env python3
"""Type into a test VM through QMP, as if on its keyboard (US layout).

    scripts/vm-type.py <qmp socket> --chord ctrl-alt-f3
    scripts/vm-type.py <qmp socket> 'echo hello > /dev/ttyS0' --enter

For looking into a VM whose test got stuck: switch to a text console, log in,
and send what you want to see to the serial port.
"""
import json
import socket
import sys
import time

SHIFTED = {
    "_": "minus", "+": "equal", ">": "dot", "<": "comma", "|": "backslash", '"': "apostrophe",
    ":": "semicolon", "?": "slash", "~": "grave_accent", "{": "bracket_left", "}": "bracket_right",
    "!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8", "(": "9", ")": "0",
}
PLAIN = {
    " ": "spc", "-": "minus", "=": "equal", ".": "dot", ",": "comma", "/": "slash", "\\": "backslash",
    "'": "apostrophe", ";": "semicolon", "`": "grave_accent", "[": "bracket_left", "]": "bracket_right",
    "\n": "ret", "\t": "tab",
}


def keys_for(char: str) -> list[str]:
    if char in PLAIN:
        return [PLAIN[char]]
    if char in SHIFTED:
        return ["shift", SHIFTED[char]]
    if char.isalpha() and char.isascii():
        return ["shift", char.lower()] if char.isupper() else [char]
    if char.isdigit():
        return [char]
    raise SystemExit(f"cannot type {char!r}")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    sock = socket.socket(socket.AF_UNIX)
    sock.settimeout(30)
    sock.connect(sys.argv[1])
    stream = sock.makefile("rw")
    json.loads(stream.readline())

    def call(name, arguments=None):
        message = {"execute": name}
        if arguments:
            message["arguments"] = arguments
        stream.write(json.dumps(message) + "\n")
        stream.flush()
        while True:
            reply = json.loads(stream.readline())
            if "return" in reply or "error" in reply:
                return reply

    def press(names):
        # QEMU queues the key and returns at once; wait until it has been
        # pressed and released before sending the next one.
        call("send-key", {"keys": [{"type": "qcode", "data": n} for n in names], "hold-time": 30})
        # Key combinations need longer, or the modifier of one runs into the next.
        time.sleep(0.11 if len(names) == 1 else 0.2)

    call("qmp_capabilities")
    args = sys.argv[2:]
    while args:
        arg = args.pop(0)
        if arg == "--chord":
            press(args.pop(0).split("-"))
        elif arg == "--enter":
            press(["ret"])
        else:
            for char in arg:
                press(keys_for(char))
    return 0


if __name__ == "__main__":
    sys.exit(main())
