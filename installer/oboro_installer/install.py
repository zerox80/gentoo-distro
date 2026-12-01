"""One installation from start to end, in the order that keeps other systems
safe, reporting its progress as it goes.

    prepare     diskguard checks the request again, backs up, write-protects
                every other disk, partitions, formats and mounts (engine)
    copy        the system image onto the new root (unpack)
    mount       /dev, /proc, /sys and /run into it, for the steps that chroot
    configure   language, keyboard, time zone, computer name, user (system)
    extras      optional software from the medium (engine)
    bootloader  fstab, and the boot chain: on UEFI shim and a GRUB signed with
                this computer's key, its boot entry, and the request to
                enrol that key at the next start (engine)
    verify      every setting read back the way the installed system reads
                it, and the boot chain the way the firmware and shim see it
    finish      unmount, prove that nothing else changed, lift the write
                protection (engine)

A failure at any point unmounts and lifts the write protection again
(engine.abort) and is reported with the step it happened in.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import catalog, engine, system, unpack

# How much of the bar each step fills. The copy is most of the time; extras
# only count when software was picked.
WEIGHTS = {
    "prepare": 4,
    "copy": 66,
    "mount": 1,
    "configure": 9,
    "extras": 8,
    "bootloader": 6,
    "verify": 2,
    "finish": 4,
}
STEPS = tuple(WEIGHTS)


class StepFailed(Exception):
    def __init__(self, step: str, message: str):
        super().__init__(message)
        self.step = step
        self.message = message


@dataclass
class Progress:
    """Turns "step X is this far" into one fraction for the whole bar."""
    report: Callable[[dict], None]
    with_extras: bool

    def __post_init__(self):
        self.steps = [s for s in STEPS if s != "extras" or self.with_extras]
        self.total = sum(WEIGHTS[s] for s in self.steps)
        self.started = time.monotonic()

    def update(self, step: str, fraction: float = 0.0, detail: str = "") -> None:
        done = sum(WEIGHTS[s] for s in self.steps[:self.steps.index(step)])
        overall = (done + WEIGHTS[step] * max(0.0, min(1.0, fraction))) / self.total
        self.report({"event": "progress", "step": step, "detail": detail,
                     "step_fraction": round(fraction, 4), "fraction": round(overall, 4),
                     "steps": self.steps, "elapsed": round(time.monotonic() - self.started, 1)})


def tpm_problems(request_raw: dict, sb: bool | None = None, tpm: bool | None = None,
                 autologin: bool = False) -> list[str]:
    """Why the system cannot be opened with the TPM, as codes. Only with
    Secure Boot on: the key is bound to its state (PCR 7), and with it off
    any system started from a stick would get the same key. Not with
    automatic login: whoever switched the computer on would be in, files and
    all.

    An external disk may be opened by the TPM as well. The key stays in this
    computer's TPM, not on the disk: the disk alone, or in another computer,
    asks for the password. Where the password was typed with Secure Boot on,
    tpm-seal binds the disk to that computer's TPM instead."""
    if autologin:
        return ["tpm-autologin"]
    if not request_raw.get("encrypt"):
        return ["tpm-needs-encryption"]
    sb = engine.secure_boot_enabled() if sb is None else sb
    tpm = engine.has_tpm2() if tpm is None else tpm
    if not tpm:
        return ["tpm-missing"]
    if not sb:
        return ["tpm-needs-secure-boot"]
    return []


def check(request_raw: dict, settings: system.Settings, password: str,
          root: Path = Path("/"), passphrase: str | None = None) -> list[str]:
    """Everything about the settings that would stop the installation, as codes."""
    locales = catalog.utf8_locales(catalog.SUPPORTED.read_text())
    layouts = catalog.parse_evdev(catalog.EVDEV_XML.read_text())
    problems = system.check_settings(settings, password, locales=locales, layouts=layouts,
                                     taken=system.names_in_use(root))
    if request_raw.get("encrypt"):
        problems += system.check_passphrase(passphrase or "", settings)
    if request_raw.get("tpm_unlock"):
        problems += tpm_problems(request_raw, autologin=settings.autologin)
        problems += system.check_password_for_tpm(password)
    for name in request_raw.get("extras", []) or []:
        if not isinstance(name, str):
            problems.append("extras-invalid")
    return problems


def run(request_raw: dict, settings: system.Settings, password: str,
        report: Callable[[dict], None], distributor: str = "Oboro OS",
        squashfs: Path = unpack.SQUASHFS, passphrase: str | None = None) -> dict:
    """Install. Returns the engine's final state; raises StepFailed. The disk's
    password (``passphrase``), like the account's, is in no file and no log."""
    problems = check(request_raw, settings, password, passphrase=passphrase)
    if problems:
        raise StepFailed("prepare", "the settings cannot be installed: " + ", ".join(problems))

    progress = Progress(report, with_extras=bool(request_raw.get("extras")))
    step = "prepare"
    try:
        progress.update("prepare", 0.0)
        engine.STATE_DIR.mkdir(parents=True, exist_ok=True)
        # The request file holds the disk side only. The settings, and above
        # all the password, never go to a file.
        engine.REQUEST_FILE.write_text(json.dumps(request_raw, indent=2) + "\n")
        engine.log("installation started")
        state = engine.prepare(passphrase=passphrase)
        progress.update("prepare", 1.0)

        step = "copy"
        unpack.unpack(engine.TARGET, lambda f: progress.update("copy", f), engine.log,
                      source=squashfs)

        step = "mount"
        progress.update("mount", 0.0)
        engine.mount_api()
        progress.update("mount", 1.0)

        step = "configure"
        substeps = ["machine-id", "language", "keyboard", "timezone", "hostname", "user", "network"]

        def configured(name: str) -> None:
            progress.update("configure", substeps.index(name) / len(substeps), name)

        decided = system.configure(engine.TARGET, settings, password, engine.run, configured)
        engine.log(f"system configured: {decided}")

        if progress.with_extras:
            step = "extras"
            progress.update("extras", 0.0)
            engine.install_extras()
            progress.update("extras", 1.0)

        step = "bootloader"
        progress.update("bootloader", 0.0)
        booted = engine.bootloader(distributor=distributor,
                                   console_keymap=decided["console_keymap"])
        progress.update("bootloader", 1.0)

        step = "verify"
        progress.update("verify", 0.0)
        problems = system.verify(engine.TARGET, settings, password, engine.run,
                                 decided["console_keymap"])
        problems += engine.verify_boot_chain()
        problems += engine.verify_encryption()
        for problem in problems:
            engine.log(f"verify: {problem}")
        if problems:
            raise engine.InstallError("the installed system is not set up as chosen: "
                                      + "; ".join(problems))
        progress.update("verify", 1.0)

        step = "finish"
        progress.update("finish", 0.0)
        state = engine.finish()
        progress.update("finish", 1.0)
        engine.log("installation finished and verified")
        # Secure Boot's enrolment code is not in the state file; it comes
        # from the boot loader step, for the last page.
        state["secure_boot"] = booted.get("secure_boot")
        return state
    except Exception as exc:  # noqa: BLE001 - every failure must unmount and unlock
        engine.log(f"failed in {step}: {exc}")
        problems = engine.abort()
        message = str(exc)
        if problems:
            message += "\n\n" + "\n".join(problems)
        raise StepFailed(step, message) from exc
