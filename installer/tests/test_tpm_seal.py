"""tpm-seal, run for real in a sandbox: the script with its paths moved under a
temporary directory, the tools that touch the disk and the TPM replaced by
stand-ins, and tpm-pcr7 as it is, reading the logs of a real start.

What is tested is what tpm-seal decides: when it binds, when it refuses, and
which computer it takes a start to be on. A "computer" here is what the script
sees of one: its TPM's storage key, its mainboard's number, the firmware's
list of revoked boot loaders, and PCR 7."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DISTRO = ROOT / "build/rootfs-overlay/usr/libexec/distro"
FIXTURES = Path(__file__).resolve().parent / "fixtures/tpm"
REAL_PCR7 = "11c246b8bbb2ce33bf412c339da8b9ba1051289a89220087cef95fddd1019d0f"
SHA256_LIST = bytes.fromhex("2616c4c14c509240aca941f936934328")
OWNER = bytes.fromhex("bd9afa775903324dbd6028f4e78f784b")
DBX = "dbx-d719b2cb-3d3a-4596-a3bc-dad00e67656f"
STUB = "StubPcrKernelImage-4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def dbx_variable(count: int) -> bytes:
    """The firmware's dbx with its first <count> revocations."""
    entries = b"".join(OWNER + hashlib.sha256(b"revoked %d" % n).digest() for n in range(count))
    return b"\x27\0\0\0" + SHA256_LIST + (28 + len(entries)).to_bytes(4, "little") + bytes(4) + (48).to_bytes(4, "little") + entries


@dataclass
class Computer:
    tpm: str                      # its TPM's storage key
    board: str                    # the mainboard's number in DMI
    revoked: int = 400            # entries in its dbx
    extra: str = ""               # one more measurement into PCR 7, so that its PCR 7 is its own


THINKPAD = Computer("thinkpad's tpm", "11111111-2222-3333-4444-555555555555")
ACER = Computer("acer's tpm", "99999999-8888-7777-6666-555555555555", revoked=40, extra="acer")

TOOLS = {
    "mokutil": '#!/bin/sh\necho "SecureBoot enabled"\n',
    "findmnt": '#!/bin/sh\necho "/@"\n',
    "journalctl": "#!/bin/sh\nexit 0\n",
    "cryptsetup": '#!/bin/sh\ncat "$SANDBOX/header.json"\n',
    # What systemd-cryptenroll leaves in the header: no TPM token after a wipe
    # alone, one of the kind tpm-seal asks for after an enrolment.
    "systemd-cryptenroll": '''#!/usr/bin/python3 -I
import base64, json, os, sys
sandbox = os.environ["SANDBOX"]
tokens = {}
key = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--tpm2-public-key=")]
if "--tpm2-device=auto" in sys.argv:
    pcrs = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--tpm2-pcrs=")][0]
    tokens["0"] = {"type": "systemd-tpm2", "tpm2-pcrs": sorted(int(p.split(":")[0]) for p in pcrs.split("+")),
                   "tpm2_pubkey_pcrs": [11], "tpm2-pcr-bank": "sha256",
                   "tpm2_pubkey": base64.b64encode(open(key[0], "rb").read()).decode()}
    open(sandbox + "/enrolled", "a").write(pcrs + "\\n")
json.dump({"tokens": tokens}, open(sandbox + "/header.json", "w"))
print("New TPM2 token enrolled.")
''',
    # tpm-pcr7 itself, with the logs of this sandbox's computer.
    "tpm-pcr7": f'''#!/bin/sh
exec "{DISTRO}/tpm-pcr7" "$@" --log "{FIXTURES}/binary_bios_measurements" --systemd-log "$SANDBOX/tpm2-measure.log"
''',
}


class Sandbox:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        script = (DISTRO / "tpm-seal").read_text()
        for path in ("/etc/oboro/", "/etc/crypttab", "/sys/", "/run/systemd/", "/dev/tpmrm0", "/dev/disk/"):
            script = script.replace(path, f"{tmp}{path}")
        script = script.replace("checker=/usr/libexec/distro/tpm-pcr7", f"checker={tmp}/bin/tpm-pcr7")
        assert "/usr/libexec/distro/tpm-pcr7" not in script.replace("# ", "")
        (tmp / "tpm-seal").write_text(script)
        for name, text in TOOLS.items():
            tool = tmp / "bin" / name
            tool.parent.mkdir(exist_ok=True)
            tool.write_text(text)
            tool.chmod(0o755)
        for directory in ("etc/oboro/luks", "etc/oboro/secureboot", "sys/class/tpm/tpm0/pcr-sha256",
                          "sys/firmware/efi/efivars", "sys/class/dmi/id", "run/systemd", "dev"):
            (tmp / directory).mkdir(parents=True)
        # The disk: installed to be opened with the TPM, not bound yet.
        (tmp / "etc/crypttab").write_text("oboro-root UUID=1234-abcd none luks\n")
        (tmp / "etc/oboro/luks/tpm-enrol.key").write_text("key")
        (tmp / "etc/oboro/secureboot/tpm2-pcr-public.pem").write_text("the PCR key")
        shutil.copy(FIXTURES / "MOK.cer", tmp / "etc/oboro/secureboot/MOK.cer")
        (tmp / "header.json").write_text('{"tokens": {}}')
        # Any computer: a TPM 2.0, started from a signed kernel image.
        (tmp / "dev/tpmrm0").write_text("")
        (tmp / "sys/firmware/efi/efivars" / STUB).write_text("")
        for pcr in ("12", "13"):
            (tmp / "sys/class/tpm/tpm0/pcr-sha256" / pcr).write_text("AB" * 32 + "\n")

    @property
    def luks(self) -> Path:
        return self.tmp / "etc/oboro/luks"

    def start_on(self, computer: Computer) -> None:
        """What the script sees of the computer the disk is started on."""
        measured = (FIXTURES / "tpm2-measure.log").read_text()
        pcr7 = bytes.fromhex(REAL_PCR7)
        if computer.extra:
            digest = hashlib.sha256(computer.extra.encode()).digest()
            measured += "\x1e" + json.dumps({"pcr": 7, "digests": [{"hashAlg": "sha256", "digest": digest.hex()}],
                                             "content_type": "systemd", "content": {"string": computer.extra}}) + "\n"
            pcr7 = hashlib.sha256(pcr7 + digest).digest()
        (self.tmp / "tpm2-measure.log").write_text(measured)
        (self.tmp / "sys/class/tpm/tpm0/pcr-sha256/7").write_text(pcr7.hex().upper() + "\n")
        (self.tmp / "sys/firmware/efi/efivars" / DBX).write_bytes(dbx_variable(computer.revoked))
        (self.tmp / "run/systemd/tpm2-srk-public-key.pem").write_text(computer.tpm)
        dmi = self.tmp / "sys/class/dmi/id"
        (dmi / "product_uuid").write_text(computer.board + "\n")
        (dmi / "sys_vendor").write_text("A maker\n")
        (dmi / "product_name").write_text("A laptop\n")

    def seal(self, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "SANDBOX": str(self.tmp), "PATH": f"{self.tmp}/bin:{os.environ['PATH']}"}
        return subprocess.run(["bash", str(self.tmp / "tpm-seal"), *args], env=env, capture_output=True, text=True)

    def enrolments(self) -> int:
        enrolled = self.tmp / "enrolled"
        return len(enrolled.read_text().splitlines()) if enrolled.exists() else 0


@pytest.fixture
def disk(tmp_path):
    return Sandbox(tmp_path)


def bound(result: subprocess.CompletedProcess) -> bool:
    return result.returncode == 0 and "bound " in result.stdout


def test_the_logs_of_the_sandbox_add_up(disk):
    """The stand-in for another computer is one tpm-pcr7 accepts: the tests
    below fail for what tpm-seal decides, not for a log that does not fit."""
    for computer in (THINKPAD, ACER):
        disk.start_on(computer)
        pcr7 = (disk.tmp / "sys/class/tpm/tpm0/pcr-sha256/7").read_text().strip().lower()
        env = {**os.environ, "SANDBOX": str(disk.tmp)}
        check = subprocess.run([disk.tmp / "bin/tpm-pcr7", "--mok", disk.tmp / "etc/oboro/secureboot/MOK.cer",
                                "--pcr7", pcr7], env=env, capture_output=True, text=True)
        assert check.returncode == 0, check.stderr


def test_the_first_start_binds_and_records_the_computer(disk):
    disk.start_on(THINKPAD)
    result = disk.seal()
    assert bound(result) and "(first binding)" in result.stdout, result.stderr
    assert disk.enrolments() == 1
    for name in ("tpm-binding", "tpm-dbx", "tpm-pcr7.json", "tpm-srk", "tpm-board"):
        record = disk.luks / name
        assert record.stat().st_size > 0, name
        assert stat.S_IMODE(record.stat().st_mode) == 0o600, name
    assert len((disk.luks / "tpm-dbx").read_text().split()) == THINKPAD.revoked
    # The next start there changes nothing.
    result = disk.seal()
    assert result.returncode == 0 and "is current" in result.stdout
    assert disk.enrolments() == 1


def test_another_computer_with_a_shorter_list_binds_the_disk_anew(disk):
    """An external disk carried from one laptop to another whose firmware
    never got the newer revocations (0.8 refused there: "dbx has lost")."""
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    disk.start_on(ACER)
    result = disk.seal()
    assert bound(result), result.stderr
    assert "another computer than the one it was bound to last" in result.stdout
    assert "WARNING" not in result.stderr
    assert disk.enrolments() == 2
    assert len((disk.luks / "tpm-dbx").read_text().split()) == ACER.revoked
    assert "is current" in disk.seal().stdout
    # And back, as often as the disk is carried.
    for computer in (THINKPAD, ACER, THINKPAD):
        disk.start_on(computer)
        result = disk.seal()
        assert bound(result) and "another computer" in result.stdout, result.stderr
    assert disk.enrolments() == 5


def test_a_list_that_lost_entries_on_the_same_computer_is_refused(disk):
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    rolled_back = Computer(THINKPAD.tpm, THINKPAD.board, revoked=40, extra="an older list")
    disk.start_on(rolled_back)
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost 360 entries" in result.stderr
    assert disk.enrolments() == 1
    assert len((disk.luks / "tpm-dbx").read_text().split()) == THINKPAD.revoked
    # The owner did it on purpose.
    result = disk.seal("--accept-firmware-change")
    assert bound(result), result.stderr
    assert disk.enrolments() == 2


def test_clearing_the_tpm_does_not_make_a_computer_another_one(disk):
    """Someone puts an old list back and clears the TPM: the mainboard is
    still the one of the last binding, and the list is compared."""
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    cleared = Computer("a cleared tpm", THINKPAD.board, revoked=40, extra="an older list")
    disk.start_on(cleared)
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost" in result.stderr
    assert disk.enrolments() == 1
    # Cleared and nothing else changed (a firmware update that grew the list): bound again.
    disk.start_on(Computer("a cleared tpm", THINKPAD.board, revoked=420, extra="a newer list"))
    result = disk.seal()
    assert bound(result) and "another computer" not in result.stdout, result.stderr


NO_NUMBER = ["00000000-0000-0000-0000-000000000000", "FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF",
             "03000200-0400-0500-0006-000700080009", ""]


@pytest.mark.parametrize("number", NO_NUMBER)
def test_a_mainboard_without_a_number_of_its_own_is_not_another_computer_by_its_tpm(disk, number):
    """Someone clears the TPM and puts an older list back, on a mainboard
    whose firmware gives it no number of its own. Up to 0.8.3 another TPM alone
    made that another computer, whose list was not compared: the disk was
    bound to the state with the older list, without a word."""
    disk.start_on(Computer("one tpm", number))
    assert bound(disk.seal())
    assert not (disk.luks / "tpm-board").exists()
    disk.start_on(Computer("the tpm, cleared", number, revoked=40, extra="an older list"))
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost 360 entries" in result.stderr
    assert "another computer" not in result.stdout
    assert disk.enrolments() == 1
    assert len((disk.luks / "tpm-dbx").read_text().split()) == 400
    assert (disk.luks / "tpm-srk").read_text().strip() == hashlib.sha256(b"one tpm").hexdigest()
    # A disk that really was carried to such a computer: the journal says how it is bound there.
    assert "carried here from another computer is bound with the same command" in result.stderr
    result = disk.seal("--accept-firmware-change")
    assert bound(result), result.stderr
    assert disk.enrolments() == 2 and len((disk.luks / "tpm-dbx").read_text().split()) == 40
    assert "is current" in disk.seal().stdout


@pytest.mark.parametrize("number", NO_NUMBER)
def test_a_cleared_tpm_on_such_a_mainboard_is_bound_again_when_nothing_was_lost(disk, number):
    disk.start_on(Computer("one tpm", number))
    assert bound(disk.seal())
    disk.start_on(Computer("the tpm, cleared", number, revoked=420, extra="a newer list"))
    result = disk.seal()
    assert bound(result) and "another computer" not in result.stdout, result.stderr
    # Said aloud: the owner may not be the one who cleared it.
    assert "WARNING: the disk was bound to another TPM than at the last binding" in result.stderr


@pytest.mark.parametrize("first, second", [
    (THINKPAD.board, NO_NUMBER[0]),      # the number is gone: not known to be another mainboard
    (NO_NUMBER[2], ACER.board),          # none was recorded: nothing to tell it from
])
def test_only_two_numbers_that_differ_make_another_computer(disk, first, second):
    disk.start_on(Computer("one tpm", first))
    assert bound(disk.seal())
    disk.start_on(Computer("another tpm", second, revoked=40, extra="elsewhere"))
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost" in result.stderr
    assert "another computer" not in result.stdout and disk.enrolments() == 1


def test_the_same_mainboard_with_its_tpm_cleared_gets_no_hint_about_a_carried_disk(disk):
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    disk.start_on(Computer("a cleared tpm", THINKPAD.board, revoked=40, extra="an older list"))
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost" in result.stderr
    assert "carried here" not in result.stderr


def test_a_binding_made_by_0_8_is_compared_when_its_tpm_is_another_one(disk):
    """0.8 recorded the TPM only. With another TPM and no mainboard on record
    there is nothing that says another computer."""
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    (disk.luks / "tpm-board").unlink()
    disk.start_on(Computer("a cleared tpm", THINKPAD.board, revoked=40, extra="an older list"))
    result = disk.seal()
    assert result.returncode == 1 and "(dbx) has lost" in result.stderr
    assert disk.enrolments() == 1


def test_a_binding_made_by_0_8_gets_its_mainboard_recorded(disk):
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    (disk.luks / "tpm-board").unlink()              # 0.8 recorded the TPM only
    assert "is current" in disk.seal().stdout
    assert (disk.luks / "tpm-board").stat().st_size > 0
    # Not on a computer the binding was not made on.
    (disk.luks / "tpm-board").unlink()
    (disk.luks / "tpm-srk").write_text("some other tpm\n")
    assert "is current" in disk.seal().stdout
    assert not (disk.luks / "tpm-board").exists()


def test_what_is_never_bound_is_not_bound_on_another_computer_either(disk):
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    disk.start_on(ACER)
    # Another key than this disk's own checked GRUB there.
    (disk.tmp / "etc/oboro/secureboot/MOK.cer").write_bytes(b"\x30\x82\x00\x04abcd")
    result = disk.seal()
    assert result.returncode == 1 and "not this computer's" in result.stderr
    assert disk.enrolments() == 1


def test_the_token_in_the_header_is_the_kind_the_script_looks_for(disk):
    disk.start_on(THINKPAD)
    assert bound(disk.seal())
    token = json.loads((disk.tmp / "header.json").read_text())["tokens"]["0"]
    assert token["tpm2-pcrs"] == [7, 12, 13, 15] and token["tpm2_pubkey_pcrs"] == [11]
    assert base64.b64decode(token["tpm2_pubkey"]) == b"the PCR key"
