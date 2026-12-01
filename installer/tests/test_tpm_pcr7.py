"""tpm-pcr7: what PCR 7 may be bound to (build/rootfs-overlay/usr/libexec/distro/tpm-pcr7).

One real start (fixtures/tpm, see its README) and logs made from it with
one thing changed each, the way someone with the switched-off computer would
change the state the owner then types the password in."""
import hashlib
import importlib.machinery
import importlib.util
import json
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "build/rootfs-overlay/usr/libexec/distro/tpm-pcr7"
FIXTURES = Path(__file__).resolve().parent / "fixtures/tpm"
REAL_PCR7 = "11c246b8bbb2ce33bf412c339da8b9ba1051289a89220087cef95fddd1019d0f"

_loader = importlib.machinery.SourceFileLoader("tpm_pcr7", str(TOOL))
_spec = importlib.util.spec_from_loader("tpm_pcr7", _loader)
pcr7 = importlib.util.module_from_spec(_spec)
_loader.exec_module(pcr7)

SHIM_GUID = bytes.fromhex("50ab5d6046e00043abb63dd810dd8b23")
GLOBAL_GUID = bytes.fromhex("61dfe48bca93d211aa0d00e098032b8c")
DB_GUID = bytes.fromhex("cbb219d73a3d9645a3bcdad00e67656f")
CERT_X509 = bytes.fromhex("a159c0a5e494a74a87b5ab155c2bf072")
MICROSOFT = bytes.fromhex("bd9afa775903324dbd6028f4e78f784b")


def real():
    return (pcr7.firmware_events((FIXTURES / "binary_bios_measurements").read_bytes()),
            pcr7.systemd_events((FIXTURES / "tpm2-measure.log").read_text()),
            (FIXTURES / "MOK.cer").read_bytes())


def var_event(kind: int, guid: bytes, name: str, value: bytes) -> dict:
    data = guid + struct.pack("<QQ", len(name), len(value)) + name.encode("utf-16-le") + value
    return {"pcr": 7, "type": kind, "digest": hashlib.sha256(data).digest(), "data": data}


def pcr7_of(firmware, userspace) -> bytes:
    value = b"\0" * 32
    for event in firmware:
        if event["pcr"] == 7 and event["type"] != pcr7.EV_NO_ACTION:
            value = hashlib.sha256(value + event["digest"]).digest()
    for event in userspace:
        if event["pcr"] == 7:
            value = hashlib.sha256(value + event["digest"]).digest()
    return value


def name_of(event) -> str:
    return pcr7.variable(event["data"])[0]


def a_cert(subject: bytes = b"someone else") -> bytes:
    """Not a real certificate: DER framing around bytes, which is all the
    tool looks at."""
    body = subject.ljust(300, b"\0")
    return b"\x30\x82" + struct.pack(">H", len(body)) + body


def judged(firmware, userspace, mok, record=None):
    """examine() as tpm-seal sees it, with PCR 7 as the changed state makes it."""
    now, never = pcr7.examine(firmware, userspace, pcr7_of(firmware, userspace), mok)
    return now, never, (pcr7.changes(record, now) if record is not None and not never else [])


# --- the real start ----------------------------------------------------------------

def test_the_logs_of_a_real_start_add_up_to_its_pcr7_and_pass():
    firmware, userspace, mok = real()
    record, never = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    assert never == []
    assert record["pk"] and record["kek"] and record["db"] and len(record["dbx"]) > 100
    assert record["sbat"]["shim"] >= 4 and record["sbat"]["grub"] >= 4
    # shim itself was started by Microsoft's third-party CA (2011) from db.
    assert record["authorities"] == ["48e99b991f57fc52f76149599bff0a58c47154229b9f8d603ac40d3500248507"]
    assert pcr7.changes(record, record) == []


def test_systemds_own_separator_is_part_of_pcr7():
    firmware, userspace, mok = real()
    assert [e["what"] for e in userspace if e["pcr"] == 7] == ["os-separator"]
    _, never = pcr7.examine(firmware, [], bytes.fromhex(REAL_PCR7), mok)
    assert never and "do not add up" in never[0]


def test_a_log_that_does_not_add_up_to_pcr7_is_never_bound():
    firmware, userspace, mok = real()
    # The log hides an event that PCR 7 does have (the vendor key's, say).
    hidden = [e for e in firmware if not (e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_AUTHORITY
                                           and name_of(e) == "SbatLevel")]
    _, never = pcr7.examine(hidden, userspace, bytes.fromhex(REAL_PCR7), mok)
    assert never and "do not add up" in never[0]


def test_the_command_line_tool_prints_the_record(tmp_path, capsys):
    code = pcr7.main(["--mok", str(FIXTURES / "MOK.cer"), "--log", str(FIXTURES / "binary_bios_measurements"),
                      "--systemd-log", str(FIXTURES / "tpm2-measure.log"), "--pcr7", REAL_PCR7])
    assert code == 0
    record = json.loads(capsys.readouterr().out)
    (tmp_path / "record.json").write_text(json.dumps(record))
    # The same start again, compared with its own record.
    assert pcr7.main(["--mok", str(FIXTURES / "MOK.cer"), "--log", str(FIXTURES / "binary_bios_measurements"),
                      "--systemd-log", str(FIXTURES / "tpm2-measure.log"), "--pcr7", REAL_PCR7,
                      "--record", str(tmp_path / "record.json")]) == 0
    assert pcr7.main(["--mok", str(FIXTURES / "MOK.cer"), "--log", str(tmp_path / "missing"),
                      "--pcr7", REAL_PCR7]) == 2


# --- states that are never bound -------------------------------------------------------

def insert_after_last_authority(firmware, event):
    at = max(i for i, e in enumerate(firmware) if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_AUTHORITY)
    return firmware[:at + 1] + [event] + firmware[at + 1:]


def test_shim_told_to_check_nothing_is_never_bound():
    firmware, userspace, mok = real()
    # Variant A of the audit: mokutil --disable-validation. shim measures
    # MokSBState, and checks GRUB with no key at all.
    changed = [e for e in firmware if not (e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_AUTHORITY
                                            and name_of(e) == "MokListRT")]
    changed = insert_after_last_authority(changed, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, SHIM_GUID,
                                                             "MokSBState", b"\x01"))
    _, never, _ = judged(changed, userspace, mok)
    assert any("MokSBState" in n for n in never)
    assert any("did not check GRUB with this computer's key" in n for n in never)


def test_a_boot_loader_of_the_distribution_whose_shim_we_use_is_never_bound():
    firmware, userspace, mok = real()
    # Variant B: Fedora's GRUB, signed by Red Hat, which shim's built-in key trusts.
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, SHIM_GUID,
                                                              "Shim", a_cert(b"Red Hat fedoraca")))
    _, never, _ = judged(changed, userspace, mok)
    assert any("built into shim" in n for n in never)


def test_a_key_someone_enrolled_in_shims_list_is_never_bound():
    firmware, userspace, mok = real()
    # MokManager "Enroll key from disk", then a boot loader signed with it.
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, SHIM_GUID,
                                                              "MokListRT", SHIM_GUID + a_cert(b"attacker")))
    _, never, _ = judged(changed, userspace, mok)
    assert any("not this computer's" in n for n in never)


def test_the_other_key_in_shims_list_is_named_as_mokutil_names_it():
    firmware, userspace, mok = real()
    # The real key, as another computer's shim would see it: not its own.
    another = a_cert(b"not the key in the log")
    _, never = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), another)
    said = next(n for n in never if "not this computer's" in n)
    fingerprint = hashlib.sha1(mok).hexdigest()
    assert ":".join(fingerprint[i:i + 2] for i in range(0, 40, 2)) in said
    # Its subject's name, read out of the certificate.
    name = mok[mok.index(b"\x06\x03\x55\x04\x03") + 5:]
    assert f'"{name[2:2 + name[1]].decode()}"' in said
    # One file's hash enrolled in MokManager ("Enroll hash from disk") is no certificate.
    digest = hashlib.sha256(b"a boot loader").digest()
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, SHIM_GUID,
                                                              "MokListRT", SHIM_GUID + digest))
    _, never, _ = judged(changed, userspace, mok)
    assert any("not this computer's" in n and digest.hex() in n for n in never)


def test_secure_boot_off_in_the_log_is_never_bound():
    firmware, userspace, mok = real()
    changed = [var_event(e["type"], GLOBAL_GUID, "SecureBoot", b"\x00")
               if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_DRIVER_CONFIG and name_of(e) == "SecureBoot"
               else e for e in firmware]
    _, never, _ = judged(changed, userspace, mok)
    assert any("Secure Boot is not on" in n for n in never)


def test_firmware_in_debug_mode_is_never_bound():
    firmware, userspace, mok = real()
    debug = b"UEFI Debug Mode"
    changed = [{"pcr": 7, "type": pcr7.EV_EFI_ACTION, "digest": hashlib.sha256(debug).digest(), "data": debug},
               *firmware]
    _, never, _ = judged(changed, userspace, mok)
    assert any("debug mode" in n for n in never)


def test_an_event_whose_data_is_not_what_was_measured_is_never_bound():
    firmware, userspace, mok = real()
    # The digest (what PCR 7 got) stays; the data shown for it is another.
    changed = []
    for e in firmware:
        if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_AUTHORITY and name_of(e) == "SbatLevel":
            forged = var_event(e["type"], SHIM_GUID, "SbatLevel", b"sbat,1,2099010100\nshim,9\ngrub,9\n")
            e = {**forged, "digest": e["digest"]}
        changed.append(e)
    _, never, _ = judged(changed, userspace, mok)
    assert any("does not hold what was measured" in n for n in never)


# --- changes compared with the last binding --------------------------------------------

def replace_variable(firmware, name, value, guid=GLOBAL_GUID):
    return [var_event(e["type"], guid, name, value)
            if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_DRIVER_CONFIG and name_of(e) == name
            else e for e in firmware]


def value_of(firmware, name):
    return next(pcr7.variable(e["data"])[1] for e in firmware
                if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_DRIVER_CONFIG and name_of(e) == name)


def signature_list(certs: list[bytes]) -> bytes:
    entries = b"".join(MICROSOFT + c for c in certs)
    size = 16 + len(certs[0])
    return CERT_X509 + struct.pack("<III", 28 + len(entries), 0, size) + entries


def test_a_new_platform_key_needs_the_owner_to_accept_it():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    # Variant C: the firmware set up anew with keys of someone else's.
    changed = replace_variable(firmware, "PK", signature_list([a_cert(b"attacker PK")]))
    _, never, found = judged(changed, userspace, mok, before)
    assert never == [] and any("platform key" in f for f in found)


def test_dbx_and_db_that_lost_entries_need_the_owner_to_accept_them():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    dbx = value_of(firmware, "dbx")
    first = struct.unpack_from("<I", dbx, 16)[0]
    changed = replace_variable(firmware, "dbx", dbx[first:], DB_GUID)       # the first list gone
    _, never, found = judged(changed, userspace, mok, before)
    assert never == [] and any("dbx" in f and "lost" in f for f in found)


def test_a_grown_db_and_dbx_are_a_normal_update():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    db = value_of(firmware, "db") + signature_list([a_cert(b"a new CA in db")])
    changed = replace_variable(firmware, "db", db, DB_GUID)
    now, never, found = judged(changed, userspace, mok, before)
    assert never == [] and found == [] and len(now["db"]) == len(before["db"]) + 1


def test_shims_revocation_levels_may_go_up_but_not_down():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)

    def with_sbat(text: bytes):
        return [var_event(e["type"], SHIM_GUID, "SbatLevel", text)
                if e["pcr"] == 7 and e["type"] == pcr7.EV_EFI_VARIABLE_AUTHORITY and name_of(e) == "SbatLevel"
                else e for e in firmware]
    _, never, found = judged(with_sbat(b"sbat,1,2026010100\nshim,5\ngrub,5\ngrub.peimage,2\n"), userspace, mok, before)
    assert never == [] and found == []
    _, never, found = judged(with_sbat(b"sbat,1,2021030218\nshim,1\ngrub,1\n"), userspace, mok, before)
    assert never == [] and any("revocation level" in f for f in found)


def test_a_firmware_key_that_starts_something_new_needs_accepting_but_microsofts_2023_ca_does_not():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    # A db key of someone else's starts their loader, which then loads ours.
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, DB_GUID, "db",
                                                              MICROSOFT + a_cert(b"attacker db key")))
    _, never, found = judged(changed, userspace, mok, before)
    assert never == [] and any("let nothing start before" in f for f in found)
    # A shim signed by Microsoft's 2023 CA: the CA's certificate from the real db.
    db = value_of(firmware, "db")
    certs = []
    pos = 0
    while pos < len(db):
        size, header, entry = struct.unpack_from("<III", db, pos + 16)
        certs += [db[at + 16:at + entry] for at in range(pos + 28 + header, pos + size, entry)]
        pos += size
    ca2023 = next(c for c in certs if hashlib.sha256(c).hexdigest() ==
                  "f6124e34125bee3fe6d79a574eaa7b91c0e7bd9d929c1a321178efd611dad901")
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, DB_GUID, "db",
                                                              MICROSOFT + ca2023))
    _, never, found = judged(changed, userspace, mok, before)
    assert never == [] and found == []


def test_a_first_binding_takes_no_firmware_key_but_microsofts_unasked(tmp_path, capsys):
    firmware, userspace, mok = real()
    changed = insert_after_last_authority(firmware, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, DB_GUID, "db",
                                                              MICROSOFT + a_cert(b"a key of the maker's")))
    now, never = pcr7.examine(changed, userspace, pcr7_of(changed, userspace), mok)
    assert never == []
    # No record: a first binding, or one with the TPM cleared.
    assert any("other than Microsoft's" in f for f in pcr7.changes({}, now))
    real_now, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    assert pcr7.changes({}, real_now) == []


def test_another_computer_has_keys_lists_and_levels_of_its_own():
    firmware, userspace, mok = real()
    before, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    # An external disk opened with the password on another computer: another
    # maker's keys, and a firmware that never got the newer revocations.
    other = replace_variable(firmware, "PK", signature_list([a_cert(b"another maker's PK")]))
    other = replace_variable(other, "db", value_of(firmware, "db")[:0] + signature_list([a_cert(b"its db")]), DB_GUID)
    other = replace_variable(other, "dbx", signature_list([a_cert(b"the one thing it revokes")]), DB_GUID)
    now, never = pcr7.examine(other, userspace, pcr7_of(other, userspace), mok)
    assert never == []
    assert before["dbx"] and not set(before["dbx"]) & set(now["dbx"])
    lower = {**now, "sbat": {**now["sbat"], "shim": 1}}     # nor a newer shim's levels
    assert pcr7.changes(before, lower, same_computer=False) == []
    # On the computer of the last binding, each of these is a change.
    found = pcr7.changes(before, lower)
    for words in ("platform key", "db has lost", "(dbx) has lost", "revocation level for shim"):
        assert any(words in f for f in found), words
    # What may never be bound is refused there as anywhere.
    changed = insert_after_last_authority(other, var_event(pcr7.EV_EFI_VARIABLE_AUTHORITY, DB_GUID, "db",
                                                           MICROSOFT + a_cert(b"a key of the maker's")))
    now, never = pcr7.examine(changed, userspace, pcr7_of(changed, userspace), mok)
    assert never == [] and any("other than Microsoft's" in f for f in pcr7.changes(before, now, same_computer=False))


def test_the_command_line_tool_accepts_changes_only_when_told(tmp_path, capsys):
    firmware, userspace, mok = real()
    record, _ = pcr7.examine(firmware, userspace, bytes.fromhex(REAL_PCR7), mok)
    record["pk"] = "0" * 64                                  # the last binding saw another PK
    (tmp_path / "record.json").write_text(json.dumps(record))
    args = ["--mok", str(FIXTURES / "MOK.cer"), "--log", str(FIXTURES / "binary_bios_measurements"),
            "--systemd-log", str(FIXTURES / "tpm2-measure.log"), "--pcr7", REAL_PCR7,
            "--record", str(tmp_path / "record.json")]
    assert pcr7.main(args) == 3
    assert pcr7.main([*args, "--accept-changes"]) == 0
    assert pcr7.main([*args, "--other-computer"]) == 0
    capsys.readouterr()


@pytest.mark.parametrize("damage", [b"", b"\0" * 40, b"garbage" * 10])
def test_a_broken_log_is_unreadable_not_accepted(damage):
    with pytest.raises(pcr7.Unreadable):
        pcr7.firmware_events(damage) if damage else pcr7.firmware_events(b"\0" * 10)
