#!/usr/bin/env python3
"""Works shim's MokManager in a test VM the way a person at the computer would.

    scripts/vm-mokmanager.py <workdir> enroll-from-disk <volume label> <file>
    scripts/vm-mokmanager.py <workdir> enroll-mok <code>
    scripts/vm-mokmanager.py <workdir> screen

MokManager is the blue screen that enrols a key in shim's list. It is drawn by
the firmware's console, which OVMF also sends to the first serial port; this
replays that output on a screen of its own, reads which line of a menu is
selected (it is the one drawn on black instead of blue) and presses keys
through QMP until the wanted line is. The screens it saw are written to
<workdir>/mokmanager.txt.

enroll-from-disk  after shim's "Verification failed": "Enroll key from disk",
                  the volume with that label (or the first one that shows the
                  file), the file, "Continue", "Yes", "Reboot". This is how a
                  computer meets the ISO, or an external disk, the first time.
enroll-mok        at the start after an installation that asked shim to enrol
                  the key: a key at "Press any key", "Enroll MOK", "Continue",
                  "Yes", the code, "Reboot".
screen            print the screen as it is now.

Exits 0 when the key was enrolled and MokManager asked for the restart.
"""
import json
import re
import socket
import sys
import time
from pathlib import Path

SGR = re.compile(r"\x1b\[([0-9;]*)m")
CUP = re.compile(r"\x1b\[(\d+);(\d+)H")


class Screen:
    """Just enough of a VT100 for what OVMF prints: cursor positioning,
    clearing, colours, text."""

    def __init__(self, rows=80, cols=300):
        self.rows, self.cols = rows, cols
        self.clear()
        self.row = self.col = 0
        self.bg = 40

    def clear(self):
        self.text = [[" "] * self.cols for _ in range(self.rows)]
        self.back = [[40] * self.cols for _ in range(self.rows)]

    def feed(self, data: str):
        i = 0
        while i < len(data):
            ch = data[i]
            if ch == "\x1b":
                rest = data[i:i + 32]
                m = CUP.match(rest)
                if m:
                    self.row, self.col = int(m.group(1)) - 1, int(m.group(2)) - 1
                    i += m.end()
                    continue
                m = SGR.match(rest)
                if m:
                    for code in (m.group(1) or "0").split(";"):
                        if code.isdigit() and 40 <= int(code) <= 47:
                            self.bg = int(code)
                    i += m.end()
                    continue
                m = re.match(r"\x1b\[([0-9;=?]*)([A-Za-z])", rest)
                if m:
                    if m.group(2) == "J":
                        self.clear()
                    i += m.end()
                    continue
                i += 1
                continue
            if ch == "\r":
                self.col = 0
            elif ch == "\n":
                self.row += 1
            elif ch >= " ":
                if 0 <= self.row < self.rows and 0 <= self.col < self.cols:
                    self.text[self.row][self.col] = ch
                    self.back[self.row][self.col] = self.bg
                self.col += 1
            i += 1

    def lines(self) -> list[str]:
        return ["".join(r).rstrip() for r in self.text]

    def dump(self) -> str:
        return "\n".join(l for l in self.lines() if l.strip())

    def selected(self) -> str:
        """The menu line drawn on black among lines drawn on blue."""
        best = ""
        for r in range(self.rows):
            letters = [c for c in range(self.cols) if self.text[r][c].strip()]
            if not letters:
                continue
            blue_around = any(b == 44 for b in self.back[r])
            on_black = sum(1 for c in letters if self.back[r][c] == 40)
            if blue_around and on_black >= max(3, len(letters) // 2):
                best = "".join(self.text[r]).strip()
        return best


class Vm:
    def __init__(self, work: Path):
        self.work = work
        self.serial = work / "serial.log"
        self.offset = 0                 # the log starts with the VM
        self.screen = Screen()
        self.seen = (work / "mokmanager.txt").open("a")
        sock = socket.socket(socket.AF_UNIX)
        sock.settimeout(30)
        sock.connect(str(work / "qmp.sock"))
        self.qmp = sock.makefile("rw")
        json.loads(self.qmp.readline())
        self.call("qmp_capabilities")

    def call(self, name, arguments=None):
        message = {"execute": name}
        if arguments:
            message["arguments"] = arguments
        self.qmp.write(json.dumps(message) + "\n")
        self.qmp.flush()
        while True:
            reply = json.loads(self.qmp.readline())
            if "return" in reply or "error" in reply:
                return reply

    def key(self, *names):
        self.call("send-key", {"keys": [{"type": "qcode", "data": n} for n in names], "hold-time": 60})
        time.sleep(0.4)

    def update(self) -> str:
        if self.serial.exists():
            with self.serial.open("rb") as f:
                f.seek(self.offset)
                data = f.read()
            self.offset += len(data)
            self.screen.feed(data.decode("utf-8", "replace"))
        return self.screen.dump()

    def settle(self, quiet=1.5, limit=6):
        """Wait until the screen has been still for ``quiet`` seconds: a key
        pressed while a screen is still being drawn is lost."""
        end = time.monotonic() + limit
        last, still = -1, time.monotonic()
        while time.monotonic() < end:
            size = self.serial.stat().st_size if self.serial.exists() else 0
            if size != last:
                last, still = size, time.monotonic()
            elif time.monotonic() - still >= quiet:
                break
            time.sleep(0.2)
        self.update()

    def wait_for(self, *texts, timeout=180, settle=True) -> str:
        """Wait until one of the texts is on the screen and the screen is
        still; returns the text found. A screen that counts down is never
        still: ``settle=False`` for that one."""
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            shown = self.update()
            for text in texts:
                if text.lower() in shown.lower():
                    if settle:
                        self.settle()
                    self.note(f"found {text!r}")
                    return text
            time.sleep(0.5)
        self.note("timeout waiting for " + " | ".join(texts))
        raise SystemExit(f"MokManager: none of {texts} appeared within {timeout}s")

    def press_until(self, key: str, *texts, tries=5, each=15, settle=True) -> str:
        """Press a key, and again if none of the texts follows."""
        for _ in range(tries):
            self.key(key)
            try:
                return self.wait_for(*texts, timeout=each, settle=settle)
            except SystemExit:
                continue
        raise SystemExit(f"MokManager: {key} did not lead to any of {texts}")

    def choose(self, wanted: str, attempts=40):
        """Move the selection down until it is on the line with ``wanted``."""
        for _ in range(attempts):
            time.sleep(0.6)
            self.update()
            if wanted.lower() in self.screen.selected().lower():
                self.note(f"choose {wanted!r}")
                self.key("ret")
                return
            self.key("down")
        self.note(f"could not select {wanted!r}")
        raise SystemExit(f"MokManager: {wanted!r} could not be selected")

    def type(self, digits: str):
        for d in digits:
            self.key(d)
        self.key("ret")

    def note(self, what: str):
        self.seen.write(f"--- {time.strftime('%H:%M:%S')} {what}\n{self.screen.dump()}\n")
        self.seen.flush()


def enroll_from_disk(vm: Vm, label: str, name: str):
    vm.wait_for("Verification failed")
    vm.wait_for("OK")
    # MokManager counts ten seconds down before it gives up: no waiting for a
    # still screen there.
    found = vm.press_until("ret", "Enroll key from disk", "Press any key", settle=False)
    if found == "Press any key":
        vm.press_until("ret", "Enroll key from disk")
    vm.choose("Enroll key from disk")
    vm.wait_for("Select Key", "PciRoot", label)
    vm.choose(label)
    vm.wait_for(name)
    vm.choose(name)
    vm.wait_for("View key")
    vm.choose("Continue")
    vm.wait_for("Enroll the key")
    vm.choose("Yes")
    vm.wait_for("Reboot")
    vm.choose("Reboot")


def enroll_mok(vm: Vm, code: str):
    vm.wait_for("Press any key to perform MOK management", "Perform MOK management", timeout=300,
                settle=False)
    vm.press_until("ret", "Enroll MOK")
    vm.choose("Enroll MOK")
    vm.wait_for("View key")
    vm.choose("Continue")
    vm.wait_for("Enroll the key")
    vm.choose("Yes")
    vm.wait_for("Password")
    vm.type(code)
    vm.wait_for("Reboot")
    vm.choose("Reboot")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    work, action = Path(sys.argv[1]), sys.argv[2]
    if action == "screen":
        vm = Vm(work)
        vm.offset = 0
        print(vm.update())
        return 0
    vm = Vm(work)
    if action == "enroll-from-disk" and len(sys.argv) == 5:
        enroll_from_disk(vm, sys.argv[3], sys.argv[4])
    elif action == "enroll-mok" and len(sys.argv) == 4:
        enroll_mok(vm, sys.argv[3])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
