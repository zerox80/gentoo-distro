#!/usr/bin/env python3
"""Click in a test VM through QMP, at pixel coordinates of its screenshot.

    scripts/vm-click.py <qmp socket> <x> <y> [width height]

The VM has an absolute pointing device (usb-tablet), so the coordinates are
those of a screenshot taken with vm_screenshot. The screen size defaults to
1280x800.
"""
import json
import socket
import sys
import time


def main() -> int:
    if len(sys.argv) not in (4, 6):
        print(__doc__, file=sys.stderr)
        return 2
    x, y = int(sys.argv[2]), int(sys.argv[3])
    width, height = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) == 6 else (1280, 800)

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

    def send(events):
        call("input-send-event", {"events": events})
        time.sleep(0.15)

    call("qmp_capabilities")
    send([{"type": "abs", "data": {"axis": "x", "value": x * 32767 // (width - 1)}},
          {"type": "abs", "data": {"axis": "y", "value": y * 32767 // (height - 1)}}])
    send([{"type": "btn", "data": {"down": True, "button": "left"}}])
    send([{"type": "btn", "data": {"down": False, "button": "left"}}])
    return 0


if __name__ == "__main__":
    sys.exit(main())
