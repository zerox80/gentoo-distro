import fcntl
import gzip
import lzma
import os
import pwd
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from oboro_pkg import analyze as analysis, archive, ebuild, elf, manage
from packages import _tar, ar_member, make_deb, make_elf, make_rpm_header_only, write_ar

needs_bsdtar = pytest.mark.usefixtures("bsdtar")
needs_bash = pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
LS = Path("/bin/ls")
LDCONFIG = """\tlibc.so.6 (libc6,x86-64) => /usr/lib64/libc.so.6
\tlibc.so.6 (libc6) => /usr/lib/libc.so.6
\tlibselinux.so.1 (libc6,x86-64) => /usr/lib64/libselinux.so.1
\tlibcap.so.2 (libc6,x86-64) => /usr/lib64/libcap.so.2
"""


# --- reading programs ---------------------------------------------------------

def test_a_program_names_the_libraries_it_needs():
    info = elf.read(LS)
    assert info.bits == 64 and info.machine == "x86-64"
    assert "libc.so.6" in info.needed and "ld-linux" in info.interpreter


def test_files_that_are_not_programs_are_not_elf(tmp_path):
    script = tmp_path / "s"
    script.write_text("#!/bin/sh\n")
    assert elf.read(script) is None
    (tmp_path / "short").write_bytes(b"\x7fELF")
    assert elf.read(tmp_path / "short") is None
    assert elf.read(tmp_path / "missing") is None


# --- reading packages ---------------------------------------------------------

def test_deb_metadata(tmp_path):
    deb = make_deb(tmp_path / "x.deb", name="Demo.App", version="1:2.10-3+b1",
                   depends="libc6 (>= 2.34), libgtk-3-0", scripts=("postinst",))
    meta = archive.metadata(deb)
    assert (meta.kind, meta.name, meta.version, meta.arch) == ("deb", "Demo.App", "1:2.10-3+b1", "amd64")
    assert meta.summary == "A demo package" and "Longer text." in meta.description
    assert meta.depends == ("libc6 (>= 2.34)", "libgtk-3-0") and meta.has_scripts
    assert meta.homepage == "https://example.org/demo"


def test_rpm_metadata(tmp_path):
    rpm = make_rpm_header_only(tmp_path / "x.rpm", scripts=True)
    meta = archive.metadata(rpm)
    assert (meta.kind, meta.name, meta.version, meta.arch) == ("rpm", "demo", "2.0-1.fc39", "x86_64")
    assert meta.summary == "A demo" and meta.homepage == "https://example.org/rpm"
    assert meta.depends == ("libc.so.6()(64bit)",)        # rpm's own features are left out
    assert meta.has_scripts
    assert not archive.metadata(make_rpm_header_only(tmp_path / "y.rpm")).has_scripts


def test_other_files_are_rejected(tmp_path):
    other = tmp_path / "x.deb"
    other.write_bytes(b"PK\x03\x04 this is a zip")
    with pytest.raises(archive.PackageError, match="neither"):
        archive.metadata(other)
    broken = tmp_path / "y.deb"
    broken.write_bytes(b"!<arch>\n" + b"garbage" * 20)
    with pytest.raises(archive.PackageError):
        archive.metadata(broken)


# --- files that are made to cause harm ---------------------------------------

@contextmanager
def within(seconds):
    """Fail instead of hanging when the code under test never returns."""
    def too_slow(*_):
        raise TimeoutError(f"still running after {seconds} s")
    before = signal.signal(signal.SIGALRM, too_slow)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)


@pytest.mark.parametrize("size_field", ["-60", "+5", "1_0", "0x10", "", "        ", "99999999", "12ab"])
def test_an_ar_member_with_a_wrong_size_is_refused(tmp_path, size_field):
    # "-60" moved the next read back to this same header: an endless loop that
    # collected members until memory ran out. The file is 68 bytes.
    deb = tmp_path / "x.deb"
    deb.write_bytes(b"!<arch>\n" + ar_member("debian-binary", b"", size_field))
    with within(5), pytest.raises(archive.PackageError):
        archive.metadata(deb)
    if size_field == "-60":
        assert deb.stat().st_size == 68


def test_an_ar_header_must_end_as_one_does(tmp_path):
    member = ar_member("debian-binary", b"2.0\n")
    deb = tmp_path / "x.deb"
    deb.write_bytes(b"!<arch>\n" + member[:58] + b"XX" + member[60:])
    with pytest.raises(archive.PackageError, match="damaged"):
        archive.ar_index(deb)


def test_an_ar_archive_has_only_a_few_members(tmp_path):
    deb = tmp_path / "x.deb"
    write_ar(deb, [(f"m{n}", b"") for n in range(archive.AR_MEMBERS_MAX + 1)])
    with pytest.raises(archive.PackageError, match="too many"):
        archive.ar_index(deb)
    write_ar(deb, [(f"m{n}", b"") for n in range(archive.AR_MEMBERS_MAX)])
    assert len(archive.ar_index(deb)) == archive.AR_MEMBERS_MAX


def test_an_odd_sized_member_at_the_end_needs_no_padding_byte(tmp_path):
    deb = tmp_path / "x.deb"
    write_ar(deb, [("a", b"123")])
    deb.write_bytes(deb.read_bytes()[:-1])                     # some writers leave the "\n" out
    assert archive.ar_index(deb) == [("a", 68, 3)]


def test_control_data_is_not_read_beyond_a_limit(tmp_path):
    deb = tmp_path / "x.deb"
    write_ar(deb, [("control.tar.gz", b"x")])
    with pytest.raises(archive.PackageError, match="too big"):
        archive.ar_read(deb, 68, archive.CONTROL_MAX + 1)


@pytest.mark.parametrize("name, compress", [
    ("control.tar.gz", lambda data: gzip.compress(data, 1)),
    ("control.tar.xz", lambda data: lzma.compress(data, preset=0)),
])
def test_compressed_control_data_cannot_be_blown_up(tmp_path, name, compress):
    # A few kilobytes that unpack to more than the limit.
    bomb = compress(b"\0" * (archive.CONTROL_MAX + 1024 * 1024))
    assert len(bomb) < 1024 * 1024
    deb = tmp_path / "x.deb"
    write_ar(deb, [("debian-binary", b"2.0\n"), (name, bomb)])
    with within(20), pytest.raises(archive.PackageError, match="too big"):
        archive.metadata(deb)


def test_control_data_that_is_not_compressed_data_is_refused(tmp_path):
    deb = tmp_path / "x.deb"
    write_ar(deb, [("debian-binary", b"2.0\n"), ("control.tar.xz", b"\xfd7zXZ\x00 this is not xz")])
    with pytest.raises(archive.PackageError, match="control data"):
        archive.metadata(deb)


def test_a_control_file_that_is_a_link_is_not_read(tmp_path):
    deb = tmp_path / "x.deb"
    write_ar(deb, [("debian-binary", b"2.0\n"), ("control.tar.gz", _tar({"control": ("link", "/etc/passwd")}))])
    with pytest.raises(archive.PackageError, match="no control file"):
        archive.metadata(deb)


def test_a_package_file_that_is_a_pipe_is_not_opened(tmp_path):
    fifo = tmp_path / "x.deb"
    try:
        os.mkfifo(fifo)
    except (AttributeError, OSError):
        pytest.skip("named pipes are not available here")
    with within(5), pytest.raises(archive.PackageError, match="not a regular file"):
        archive.metadata(fifo)


def _rpm_claiming(path, kind, claim):
    """An rpm whose signature header or main header claims this many (entries,
    bytes of data), whatever the file holds."""
    def header(count, size):
        return b"\x8e\xad\xe8\x01" + b"\0" * 4 + struct.pack(">II", count, size)
    empty = header(0, 0)
    lead = b"\xed\xab\xee\xdb" + b"\0" * 92
    path.write_bytes(lead + (header(*claim) if kind == "signature" else empty + header(*claim)))
    return path


@pytest.mark.parametrize("claim", [(0xFFFFFFFF, 0xFFFFFFFF), (0xFFFFFFFF, 0), (3, 0xFFFFFFFF),
                                   (archive.RPM_ENTRIES_MAX + 1, 0), (1, archive.RPM_STORE_MAX + 1), (50, 1000)])
def test_an_rpm_header_cannot_ask_for_more_than_the_file_holds(tmp_path, claim):
    for kind in ("signature", "header"):
        rpm = _rpm_claiming(tmp_path / f"{kind}.rpm", kind, claim)
        with within(5), pytest.raises(archive.PackageError, match="damaged rpm header|cannot read the rpm"):
            archive.metadata(rpm)


@needs_bsdtar
def test_a_named_pipe_in_a_package_is_not_opened(tmp_path):
    deb = make_deb(tmp_path / "x.deb", files={"opt/demo/run": "#!/bin/sh\n", "opt/demo/events": ("fifo",)})
    with within(10):
        found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output=LDCONFIG)
    assert found.installable and found.files == 2


@needs_bsdtar
def test_a_folder_nobody_can_enter_is_looked_into_all_the_same(tmp_path):
    # Left alone, the walk skips it without a word and the program inside is never checked.
    deb = make_deb(tmp_path / "x.deb", files={
        "opt/demo/hidden/prog": make_elf(needed=["libnot-here.so.9"]), "opt/demo/run": "#!/bin/sh\n"},
        directories=[("opt/demo/hidden", 0o000)])
    found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output=LDCONFIG)
    assert not found.installable and found.missing == ["libnot-here.so.9"]


def test_a_program_cannot_make_the_reader_allocate_what_it_claims(tmp_path):
    header = bytearray(make_elf())
    # The dynamic section claims to be 2**62 bytes, the program header table 65535 entries of 65535 bytes.
    struct.pack_into("<Q", header, 64 + 56 + 32, 2 ** 62)
    huge = tmp_path / "dynamic"
    huge.write_bytes(bytes(header))
    with within(5):
        assert elf.read(huge).needed == ()
    table = bytearray(make_elf())
    struct.pack_into("<HH", table, 54, 65535, 65535)
    big = tmp_path / "table"
    big.write_bytes(bytes(table))
    with within(5):
        assert elf.read(big) is None
    offset = bytearray(make_elf())
    struct.pack_into("<Q", offset, 32, 2 ** 64 - 1)           # program headers "at the end of the world"
    far = tmp_path / "far"
    far.write_bytes(bytes(offset))
    assert elf.read(far) is None


def test_a_named_pipe_is_not_an_elf_file(tmp_path):
    fifo = tmp_path / "pipe"
    try:
        os.mkfifo(fifo)
    except (AttributeError, OSError):
        pytest.skip("named pipes are not available here")
    with within(5):
        assert elf.read(fifo) is None


# --- where files end up -------------------------------------------------------

def test_paths_follow_the_merged_usr_layout():
    assert analysis.installed_path("./bin/tool") == "/usr/bin/tool"
    assert analysis.installed_path("sbin/tool") == "/usr/bin/tool"
    assert analysis.installed_path("usr/sbin/tool") == "/usr/bin/tool"
    assert analysis.installed_path("lib/x86_64-linux-gnu/libz.so") == "/usr/lib/x86_64-linux-gnu/libz.so"
    assert analysis.installed_path("lib64/libz.so") == "/usr/lib64/libz.so"
    assert analysis.installed_path("opt/app/bin/app") == "/opt/app/bin/app"
    assert analysis.installed_path("usr/libexec/x") == "/usr/libexec/x"     # not "lib"


def test_host_libraries_are_read_per_machine_type():
    libs = analysis.host_libraries("2 libs found in cache\n" + LDCONFIG)
    assert libs["libc.so.6"] == {"x86-64": "/usr/lib64/libc.so.6", "i386": "/usr/lib/libc.so.6"}
    assert "i386" not in libs["libcap.so.2"]


# --- deciding -----------------------------------------------------------------

@needs_bsdtar
def test_a_self_contained_package_can_be_installed(tmp_path):
    deb = make_deb(tmp_path / "x.deb", files={
        "opt/demo/run": "#!/bin/sh\necho demo\n",
        "usr/share/applications/demo.desktop": "[Desktop Entry]\nName=Demo\nExec=/opt/demo/run\n",
    })
    found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output=LDCONFIG)
    assert found.installable and found.files == 2
    assert found.desktop_files == ["/usr/share/applications/demo.desktop"]
    assert found.missing == [] and found.conflicts == []


@needs_bsdtar
def test_a_program_is_checked_against_the_libraries_of_this_system(tmp_path):
    deb = make_deb(tmp_path / "x.deb", files={"usr/bin/demo-ls": LS.read_bytes()})
    real = analysis.analyze(deb, root=tmp_path / "empty-system")
    assert real.installable and real.libraries_needed >= 1 and real.uses

    bare = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output="")
    assert not bare.installable
    assert any("libc.so.6" in m for m in bare.missing)
    assert "libraries that are not available" in bare.problems[0]


# --- where a package keeps its libraries ------------------------------------

def _write_tree(destination, files):
    """What unpacking a package would leave: {path: bytes | str | ("link", target)}."""
    for name, content in files.items():
        target = Path(destination) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, tuple):
            target.symlink_to(content[1])
        else:
            target.write_bytes(content if isinstance(content, bytes) else content.encode())


def _rpm(tmp_path, monkeypatch, files):
    """An .rpm (its header only) whose payload is ``files``: unpacking is
    replaced, so bsdtar is not needed."""
    monkeypatch.setattr(analysis.archive, "unpack", lambda path, destination, keep_owner=False:
                        _write_tree(destination, files))
    return make_rpm_header_only(tmp_path / "x.rpm")


def _look(package, tmp_path, ldconfig=LDCONFIG, **options):
    return analysis.analyze(package, root=tmp_path / "empty-system", ldconfig_output=ldconfig, **options)


def library(**options):
    return make_elf(kind="library", needed=options.pop("needed", ["libc.so.6"]), **options)


def test_elf_files_say_where_they_look_for_libraries(tmp_path):
    program = tmp_path / "program"
    program.write_bytes(make_elf(needed=["liba.so.1", "libc.so.6"], runpath="$ORIGIN/../lib:/opt/x/lib"))
    info = elf.read(program)
    assert info.needed == ("liba.so.1", "libc.so.6") and info.runpath == ("$ORIGIN/../lib", "/opt/x/lib")
    assert info.rpath == () and info.interpreter and not info.shared_object and info.machine == "x86-64"
    old = tmp_path / "old"
    old.write_bytes(make_elf(rpath="/opt/x/lib", bits=32, machine=3))
    info = elf.read(old)
    assert (info.bits, info.machine, info.rpath, info.runpath) == (32, "i386", ("/opt/x/lib",), ())
    shared = tmp_path / "libx.so.1"
    shared.write_bytes(library(soname="libx.so.1"))
    assert elf.read(shared).shared_object and elf.read(shared).interpreter == ""


@pytest.mark.parametrize("entry, expected", [
    ("$ORIGIN/../lib", "/opt/x/lib"),
    ("${ORIGIN}/../lib", "/opt/x/lib"),
    ("$ORIGIN", "/opt/x/bin"),
    ("/opt/x/lib/", "/opt/x/lib"),
    ("/lib64", "/usr/lib64"),                      # a link on this system
    ("/usr/lib/../lib64/x", "/usr/lib64/x"),
    ("/opt/$LIB", "/opt/lib64"),
    ("$PLATFORM", None), ("/opt/$PLATFORM/lib", None), ("lib", None), ("$ORIGINAL/lib", None),
])
def test_rpath_entries_are_read_as_the_loader_reads_them(entry, expected):
    assert analysis.expand(entry, "/opt/x/bin", "x86-64") == expected


@needs_bsdtar
def test_debian_multiarch_libraries_are_not_found_by_this_system(tmp_path):
    # The usual Debian layout (ntfs-3g is an example): the loader here searches
    # /usr/lib64, and the program has no RUNPATH to say otherwise.
    deb = make_deb(tmp_path / "x.deb", files={
        "usr/bin/tool": make_elf(needed=["libtool-core.so.2", "libc.so.6"]),
        "usr/lib/x86_64-linux-gnu/libtool-core.so.2.0.1": library(soname="libtool-core.so.2"),
        "usr/lib/x86_64-linux-gnu/libtool-core.so.2": ("link", "libtool-core.so.2.0.1"),
    })
    found = _look(deb, tmp_path)
    assert not found.installable and found.missing == []
    assert found.misplaced == {"libtool-core.so.2": ["/usr/lib/x86_64-linux-gnu"]}
    assert len(found.problems) == 1
    assert "libtool-core.so.2 in /usr/lib/x86_64-linux-gnu" in found.problems[0]
    assert "compatibility environment" in found.problems[0]


@needs_bsdtar
def test_a_library_next_to_a_program_that_names_its_folder_is_found(tmp_path):
    files = {"opt/x/bin/x": make_elf(needed=["libx-core.so.1", "libc.so.6"], runpath="$ORIGIN/../lib"),
             "opt/x/lib/libx-core.so.1": library(soname="libx-core.so.1")}
    found = _look(make_deb(tmp_path / "x.deb", files=files), tmp_path)
    assert found.installable and found.missing == [] and found.misplaced == {}
    # The same files, but the program says nothing about its libraries.
    files["opt/x/bin/x"] = make_elf(needed=["libx-core.so.1", "libc.so.6"])
    found = _look(make_deb(tmp_path / "y.deb", files=files), tmp_path)
    assert not found.installable and found.misplaced == {"libx-core.so.1": ["/opt/x/lib"]}


@pytest.mark.parametrize("program, found_it", [
    (dict(runpath="$ORIGIN/../lib"), True),
    (dict(rpath="$ORIGIN/../lib"), True),
    (dict(runpath="/opt/x/lib"), True),
    (dict(runpath="/opt/y/lib:$ORIGIN/../lib"), True),
    (dict(runpath="$ORIGIN/lib"), False),               # that is /opt/x/bin/lib
    (dict(runpath="$ORIGIN/../lib64"), False),
    (dict(runpath="/opt/$PLATFORM/lib"), False),        # not knowable: refused rather than guessed
    (dict(runpath="../lib"), False),                    # relative to wherever it is started
    (dict(), False),
])
def test_runpath_and_rpath_decide_what_is_found(tmp_path, monkeypatch, program, found_it):
    rpm = _rpm(tmp_path, monkeypatch, {
        "opt/x/bin/x": make_elf(needed=["libx-core.so.1", "libc.so.6"], **program),
        "opt/x/lib/libx-core.so.1": library()})
    assert _look(rpm, tmp_path).installable is found_it


def test_an_rpm_with_its_libraries_in_usr_lib64_is_fine(tmp_path, monkeypatch):
    rpm = _rpm(tmp_path, monkeypatch, {
        "usr/bin/tool": make_elf(needed=["libtool-core.so.2", "libc.so.6"]),
        "usr/lib64/libtool-core.so.2.0.1": library(),
        "usr/lib64/libtool-core.so.2": ("link", "libtool-core.so.2.0.1")})
    found = _look(rpm, tmp_path)
    assert found.installable and found.missing == [] and found.misplaced == {}
    # /lib64 is a link to it on this system.
    rpm = _rpm(tmp_path, monkeypatch, {"bin/tool": make_elf(needed=["libtool-core.so.2"]),
                                       "lib64/libtool-core.so.2": library()})
    assert _look(rpm, tmp_path).installable


def test_a_library_for_the_other_machine_type_does_not_count(tmp_path, monkeypatch):
    # The loader skips a 32-bit file when a 64-bit program asks.
    rpm = _rpm(tmp_path, monkeypatch, {
        "usr/bin/tool": make_elf(needed=["libtool-core.so.2"]),
        "usr/lib64/libtool-core.so.2": library(bits=32, machine=3)})
    found = _look(rpm, tmp_path)
    assert not found.installable and found.missing == ["libtool-core.so.2"] and found.misplaced == {}
    # ... and for a 32-bit program, /usr/lib is the place.
    rpm = _rpm(tmp_path, monkeypatch, {
        "usr/bin/old": make_elf(bits=32, machine=3, needed=["libtool-core.so.2"]),
        "usr/lib/libtool-core.so.2": library(bits=32, machine=3)})
    assert _look(rpm, tmp_path).installable


def test_a_file_that_is_not_a_library_does_not_count(tmp_path, monkeypatch):
    rpm = _rpm(tmp_path, monkeypatch, {
        "usr/bin/tool": make_elf(needed=["libtool-core.so.2"]),
        "usr/lib64/libtool-core.so.2": "not really a library"})
    found = _look(rpm, tmp_path)
    assert not found.installable and found.missing == ["libtool-core.so.2"]


def test_a_package_can_name_its_library_folder_in_ld_so_conf_d(tmp_path, monkeypatch):
    files = {"usr/bin/tool": make_elf(needed=["libtool-core.so.2"]),
             "usr/lib/x86_64-linux-gnu/libtool-core.so.2": library()}
    assert not _look(_rpm(tmp_path, monkeypatch, files), tmp_path).installable
    files["etc/ld.so.conf.d/tool.conf"] = "# libraries of tool\n/usr/lib/x86_64-linux-gnu\n"
    assert _look(_rpm(tmp_path, monkeypatch, files), tmp_path).installable
    files["etc/ld.so.conf.d/tool.conf"] = "# nothing for us\n/usr/lib/elsewhere\ninclude other.d/*.conf\n"
    assert not _look(_rpm(tmp_path, monkeypatch, files), tmp_path).installable


def test_an_rpath_reaches_the_libraries_a_library_loads(tmp_path, monkeypatch):
    # liba needs libb, which lies next to it. liba says nothing about where to
    # look, so it depends on the RPATH of the program that loaded it (a RUNPATH
    # does not reach that far).
    files = {"opt/x/lib/liba.so.1": library(needed=["libb.so.1"]), "opt/x/lib/libb.so.1": library()}
    program = dict(needed=["liba.so.1"])
    rpath = _rpm(tmp_path, monkeypatch, {**files, "opt/x/bin/x": make_elf(rpath="$ORIGIN/../lib", **program)})
    assert _look(rpath, tmp_path).installable
    runpath = _rpm(tmp_path, monkeypatch, {**files, "opt/x/bin/x": make_elf(runpath="$ORIGIN/../lib", **program)})
    found = _look(runpath, tmp_path)
    assert not found.installable and found.misplaced == {"libb.so.1": ["/opt/x/lib"]}


def test_a_library_of_this_system_or_gentoo_beats_a_misplaced_one(tmp_path, monkeypatch):
    files = {"usr/bin/tool": make_elf(needed=["libc.so.6", "libnspr4.so"]),
             "usr/lib/x86_64-linux-gnu/libc.so.6": library(), "usr/lib/x86_64-linux-gnu/libnspr4.so": library()}
    found = _look(_rpm(tmp_path, monkeypatch, files), tmp_path)
    assert found.installable and found.misplaced == {}
    assert found.uses == ["/usr/lib64/libc.so.6"] and found.to_add == {"libnspr4.so": "dev-libs/nspr"}


def test_64_bit_libraries_directly_in_usr_lib_are_refused_before_portage_does(tmp_path, monkeypatch):
    # FEATURES=multilib-strict makes emerge die on these; say so beforehand.
    files = {"usr/bin/tool": make_elf(needed=["libtool-core.so.2"]),
             "usr/lib/libtool-core.so.2": library(), "lib/libother.so.1": library(),
             "usr/lib/libold.so.1": library(bits=32, machine=3),        # 32-bit: this is its folder
             "usr/lib/helper": make_elf(),                             # a program, not a library
             "usr/lib/libdata.so": "a linker script"}
    found = _look(_rpm(tmp_path, monkeypatch, files), tmp_path)
    assert not found.installable
    assert len([p for p in found.problems if "64-bit libraries directly in /usr/lib" in p]) == 1
    text = next(p for p in found.problems if "directly in" in p)
    assert "libother.so.1" in text and "libtool-core.so.2" in text and "libold" not in text and "helper" not in text
    assert "compatibility environment" in text
    # In a folder below /usr/lib Portage's check does not look: only the loader matters.
    below = _rpm(tmp_path, monkeypatch, {"usr/lib/tool/plugin.so": library(), "usr/bin/tool": make_elf()})
    assert _look(below, tmp_path).installable


def test_a_link_in_a_package_stays_inside_the_package(tmp_path):
    tree = tmp_path / "tree"
    _write_tree(tree, {
        "usr/lib64/libreal.so.1.2": library(), "usr/lib64/libreal.so.1": ("link", "libreal.so.1.2"),
        "usr/lib64/libabs.so.1": ("link", "/usr/lib64/libreal.so.1.2"),
        "usr/lib64/libup.so.1": ("link", "../lib64/./libreal.so.1.2"),
        "usr/lib64/libchain.so.1": ("link", "libabs.so.1"),
        "usr/lib64/libhost.so.1": ("link", "/etc/passwd"),
        "usr/lib64/libgone.so.1": ("link", "nothing"),
        "usr/lib64/libloop.so.1": ("link", "libloop2.so.1"), "usr/lib64/libloop2.so.1": ("link", "libloop.so.1"),
        "usr/lib64/libdir.so.1": ("link", "."),
        "lib": ("link", "/usr/lib64"), "usr/lib64/libvia.so.1": ("link", "../../lib/libreal.so.1.2"),
    })
    (tree / "etc").mkdir()
    (tree / "etc/passwd").write_text("a file of the package that is not a library")
    real = tree / "usr/lib64/libreal.so.1.2"
    for name in ("libreal.so.1", "libabs.so.1", "libup.so.1", "libchain.so.1", "libvia.so.1"):
        assert analysis._inside(tree, tree / "usr/lib64" / name) == real, name
    # An absolute target is the package's own /etc/passwd, never the machine's.
    assert analysis._inside(tree, tree / "usr/lib64/libhost.so.1") == tree / "etc/passwd"
    for name in ("libgone.so.1", "libloop.so.1", "libdir.so.1"):
        assert analysis._inside(tree, tree / "usr/lib64" / name) is None


@needs_bsdtar
def test_a_library_gentoo_can_add_is_not_a_reason_to_refuse(tmp_path, monkeypatch):
    needed = elf.read(LS).needed
    monkeypatch.setattr(analysis.sonames, "PACKAGES", {name: "sys-libs/provider" for name in needed})
    deb = make_deb(tmp_path / "x.deb", files={"usr/bin/demo-ls": LS.read_bytes()})
    found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output="")
    assert found.installable and set(found.to_add) == set(needed)
    assert any("added from Gentoo" in note for note in found.notes)


@needs_bsdtar
def test_a_package_never_replaces_a_file_that_is_already_there(tmp_path):
    system = tmp_path / "system"
    (system / "usr/bin").mkdir(parents=True)
    (system / "usr/bin/bash").write_text("the real one")
    deb = make_deb(tmp_path / "x.deb", files={"bin/bash": "#!/bin/sh\n", "opt/demo/run": "x"})
    found = analysis.analyze(deb, root=system, ldconfig_output=LDCONFIG)
    assert not found.installable and found.conflicts == ["/usr/bin/bash"]
    assert "would replace 1 file" in found.problems[0]
    # Unless the file belongs to the version of this package that is installed.
    again = analysis.analyze(deb, root=system, ldconfig_output=LDCONFIG, owned={"/usr/bin/bash"})
    assert again.installable


@needs_bsdtar
def test_packages_for_other_machines_are_refused_without_unpacking(tmp_path):
    deb = make_deb(tmp_path / "x.deb", arch="arm64")
    found = analysis.analyze(deb, root=tmp_path, ldconfig_output=LDCONFIG)
    assert not found.installable and "arm64" in found.problems[0] and found.files == 0


@needs_bsdtar
def test_setup_scripts_and_missing_menu_entry_are_mentioned(tmp_path):
    deb = make_deb(tmp_path / "x.deb", scripts=("postinst",))
    found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output=LDCONFIG)
    assert found.installable
    assert any("not run" in n for n in found.notes) and any("application menu" in n for n in found.notes)


# --- the Portage side ---------------------------------------------------------

@pytest.mark.parametrize("original, expected", [
    ("google-chrome-stable", "google-chrome-stable"),
    ("Demo.App", "demo-app"),
    ("lib_foo+bar", "lib_foo+bar"),
    ("tool-2", "tool-2-pkg"),           # must not end in something that reads as a version
    ("--weird--", "weird"),
    ("", "package"),
])
def test_package_names_become_valid_portage_names(original, expected):
    assert ebuild.portage_name(original) == expected


@pytest.mark.parametrize("original, expected", [
    ("1:2.10-3+b1", "2.10"),
    ("130.0.6723.58-1", "130.0.6723.58"),
    ("2.12.1-2.fc39", "2.12.1"),
    ("v1.0", "0"),
    ("", "0"),
])
def test_versions_become_valid_portage_versions(original, expected):
    assert ebuild.portage_version(original) == expected


def test_recipe_installs_the_files_unchanged_and_names_what_it_uses():
    text = ebuild.render(name="Demo.App", version="1.2-3", kind="deb", summary='Say "hi" $HOME `x`',
                         homepage="javascript:alert(1)", source_name="demo_1.2-3_amd64.deb",
                         depends=["sys-libs/glibc", "x11-libs/gtk+:3", "sys-libs/glibc"])
    assert 'SRC_URI="oboro-foreign-demo-app-1.2.deb"' in text
    assert 'RESTRICT="fetch mirror strip bindist"' in text and 'LICENSE="foreign-package"' in text
    assert text.count("sys-libs/glibc") == 1 and "x11-libs/gtk+:3" in text
    assert 'DESCRIPTION="Say \\"hi\\" \\$HOME \\`x\\` (deb 1.2-3)"' in text      # nothing can break out
    assert 'HOMEPAGE="https://wiki.gentoo.org/"' in text                         # only real web addresses
    assert "data.tar*" in text and "bin:usr/bin" in text
    rpm = ebuild.render(name="demo", version="2.0-1", kind="rpm", summary="x", homepage="https://e.org/",
                        source_name="demo.rpm", depends=[])
    assert "data.tar" not in rpm and 'HOMEPAGE="https://e.org/"' in rpm


def _source(tmp_path, text):
    """Check that bash parses the ebuild, then source it the way Portage does
    (``inherit`` stubbed) in a throw-away directory. Returns what it sets, and
    fails if sourcing left anything behind: a command that ran would have."""
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    recipe = sandbox / "demo-1.0.ebuild"
    recipe.write_text(text, encoding="utf-8")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(sandbox), "LC_ALL": "C.UTF-8"}
    bash = ["bash", "--noprofile", "--norc"]
    parsed = subprocess.run([*bash, "-n", str(recipe)], cwd=sandbox, env=env, capture_output=True, text=True)
    assert parsed.returncode == 0, parsed.stderr
    script = ('inherit() { :; }\nsource "$1" || exit 9\n'
              'printf "%s\\0" "$DESCRIPTION" "$HOMEPAGE" "$SRC_URI" "$RDEPEND"\n')
    done = subprocess.run([*bash, "-c", script, "bash", str(recipe)], cwd=sandbox, env=env,
                          capture_output=True, text=True)
    assert done.returncode == 0 and done.stderr == "", done.stderr
    assert [p.name for p in sandbox.iterdir()] == [recipe.name], "sourcing the ebuild ran something"
    description, homepage, src_uri, rdepend, _end = done.stdout.split("\0")
    return {"DESCRIPTION": description, "HOMEPAGE": homepage, "SRC_URI": src_uri,
            "RDEPEND": " ".join(rdepend.split())}


def _recipe(**changes):
    fields = dict(name="demo", version="1.0-1", kind="deb", summary="A demo", homepage="https://e.org/demo",
                  source_name="demo_1.0-1_amd64.deb", depends=["sys-libs/glibc"])
    return ebuild.render(**{**fields, **changes})


@needs_bash
def test_recipe_is_read_back_by_bash_as_written(tmp_path):
    set_by_bash = _source(tmp_path, _recipe(summary='Say "hi" $HOME `x` \\', homepage="https://e.org/a?b=1&c=2;d"))
    assert set_by_bash == {"DESCRIPTION": 'Say "hi" $HOME `x` \\ (deb 1.0-1)',
                           "HOMEPAGE": "https://e.org/a?b=1&c=2;d",
                           "SRC_URI": "oboro-foreign-demo-1.0.deb", "RDEPEND": "sys-libs/glibc"}


@needs_bash
@pytest.mark.parametrize("homepage", [
    "http://x.org/$(touch${IFS}SENTINEL)",                  # runs when the ebuild is sourced
    'https://example.org/";touch${IFS}SENTINEL;:"',         # ends the string, then a command
    "https://example.org/`touch${IFS}SENTINEL`",
    "https://example.org/${IFS}$(touch${IFS}SENTINEL)",
    "https://example.org/\\",                               # a backslash would eat the closing quote
    "https://example.org/\ntouch SENTINEL\n",
    "https://example.org/a b",
    "https://example.org/ touch SENTINEL",
    "javascript:alert(1)",
])
def test_a_hostile_homepage_cannot_run_anything(tmp_path, homepage):
    sentinel = tmp_path / "sandbox" / "pwned"
    set_by_bash = _source(tmp_path, _recipe(homepage=homepage.replace("SENTINEL", str(sentinel))))
    assert set_by_bash["HOMEPAGE"] == ebuild.DEFAULT_HOMEPAGE


@needs_bash
@pytest.mark.parametrize("summary, expected", [
    ('Nice tool"\ntouch SENTINEL\n"', 'Nice tool" touch SENTINEL "'),
    ("Nice tool\x85here\rnow\x00!", "Nice tool here now !"),
    ("$(touch SENTINEL) `touch SENTINEL` ${IFS}", "$(touch SENTINEL) `touch SENTINEL` ${IFS}"),
    ("a" * 179 + "$", "a" * 179 + "$"),                     # cut right after an escaped character
    ("b" * 179 + "\\", "b" * 179 + "\\"),
    ("c" * 179 + '"', "c" * 179 + '"'),
])
def test_a_hostile_summary_stays_text(tmp_path, summary, expected):
    sentinel = str(tmp_path / "sandbox" / "pwned")
    set_by_bash = _source(tmp_path, _recipe(summary=summary.replace("SENTINEL", sentinel)))
    assert set_by_bash["DESCRIPTION"] == expected.replace("SENTINEL", sentinel) + " (deb 1.0-1)"


@needs_bash
def test_hostile_version_name_and_file_name_stay_text(tmp_path):
    touch = f"touch${{IFS}}{tmp_path / 'sandbox' / 'pwned'}"
    set_by_bash = _source(tmp_path, _recipe(
        name=f'x"; {touch}; #', version=f'1.0"; {touch}; " {touch}',
        source_name=f"a.deb\n{touch} {touch}\r{touch}"))
    assert re.fullmatch(r"oboro-foreign-x-[a-z0-9+_-]+-1\.0\.deb", set_by_bash["SRC_URI"])
    assert "\n" not in set_by_bash["DESCRIPTION"] and " " not in set_by_bash["DESCRIPTION"]


@pytest.mark.parametrize("depends", [
    ["sys-libs/glibc\ntouch x"], ["$(touch x)"], ["sys-libs/glibc touch"], ["`x`/y"], ['a/b"'], [""], ["glibc"],
])
def test_dependencies_must_look_like_portage_atoms(depends):
    with pytest.raises(ValueError, match="not a Portage dependency"):
        _recipe(depends=depends)
    assert ebuild.ATOM.fullmatch("x11-libs/gtk+:3") and ebuild.ATOM.fullmatch("virtual/libudev")


def test_a_final_newline_of_the_homepage_is_dropped_not_kept():
    # "$" in a regex matches before a final newline; fullmatch does not.
    assert ebuild.web_address("https://example.org/\n") == "https://example.org/"
    assert ebuild.web_address("https://example.org/\n\n") == "https://example.org/"
    assert ebuild.web_address("https://example.org/\nx") == ebuild.DEFAULT_HOMEPAGE


def test_only_the_two_kinds_of_package_are_written():
    with pytest.raises(ValueError, match="unknown kind"):
        _recipe(kind='deb"; touch x; "')


def test_digits_of_a_version_are_ascii():
    assert ebuild.portage_version("١٢.3") == "0"      # Arabic-Indic digits are not a version


def test_owners_of_libraries_are_read_from_qfile():
    assert manage.parse_owners("sys-libs/glibc: /usr/lib64/libc.so.6\nx11-libs/gtk+: /usr/lib64/libgtk-3.so.0\nsys-libs/glibc\n\n") == \
        ["sys-libs/glibc", "x11-libs/gtk+"]
    assert manage.parse_owners("") == []


# --- installing and removing: what is left in the repository ----------------

class FakePortage:
    """The folders Portage uses, in a temporary directory, with ebuild and
    emerge replaced by a stand-in that writes what they would write and can be
    made to fail."""

    def __init__(self, root: Path):
        self.root = root
        self.repo = root / "var/db/repos/oboro-foreign"
        self.distdir = root / "var/cache/distfiles"
        self.vdb = root / "var/db/pkg/foreign-pkg"
        self.fail: str | None = None            # "ebuild" or "emerge"
        self.calls: list[list[str]] = []

    def run(self, argv, env=None):
        self.calls.append(list(argv))
        if argv[0] == "qfile":
            return 1, ""
        if argv[0] == "ebuild":
            if self.fail == "ebuild":
                return 1, "!!! Digest verification failed: oboro-foreign-demo-2.0.deb"
            recipe = Path(argv[1])
            wanted = re.search(r'SRC_URI="([^"]+)"', recipe.read_text()).group(1)
            data = (self.distdir / wanted).read_bytes()
            (recipe.parent / "Manifest").write_text(
                f"DIST {wanted} {len(data)} BLAKE2B {'0' * 8}{len(data):x} SHA512 {'1' * 8}{len(data):x}\n")
            return 0, ""
        name_version = argv[-1].split("/")[1]
        if "--unmerge" in argv:
            for entry in self.vdb.glob(f"{name_version}-[0-9]*"):
                shutil.rmtree(entry)
            return 0, ">>> Unmerging...\n"
        name = re.sub(r"-[0-9][0-9.]*$", "", name_version)
        if self.fail == "emerge":
            return 1, (" * Package: foreign-pkg/" + name_version.lstrip("=") + "\n"
                       "!!! ERROR: foreign-pkg/" + name_version.lstrip("=") + "::oboro-foreign failed (install phase):\n"
                       "!!!   multilib-strict check failed!\n")
        for entry in self.vdb.glob(f"{name}-[0-9]*"):
            shutil.rmtree(entry)                                   # the same SLOT is replaced
        installed = self.vdb / name_version.lstrip("=")
        installed.mkdir(parents=True)
        (installed / "DESCRIPTION").write_text("A demo package\n")
        (installed / "SIZE").write_text("20\n")
        (installed / "CONTENTS").write_text("obj /opt/demo/run 0123456789abcdef0123456789abcdef 1700000000\n")
        return 0, ">>> Emerging (1 of 1) foreign-pkg/" + name_version.lstrip("=") + "\n"

    def state(self) -> dict[str, bytes]:
        """Every file of the repository's recipes, the kept package files and
        the installed packages, by path."""
        found = {}
        for base in (self.repo / "foreign-pkg", self.distdir, self.vdb):
            for path in sorted(base.rglob("*")) if base.is_dir() else []:
                if path.is_file():
                    found[str(path.relative_to(self.root))] = path.read_bytes()
        return found

    def recipes(self, name="demo") -> list[str]:
        return sorted(p.name for p in (self.repo / "foreign-pkg" / name).iterdir()) \
            if (self.repo / "foreign-pkg" / name).is_dir() else []


@pytest.fixture
def portage(tmp_path, monkeypatch):
    fake = FakePortage(tmp_path / "system")
    monkeypatch.setattr(manage, "REPO", fake.repo)
    monkeypatch.setattr(manage, "REPO_CONF", fake.root / "etc/portage/repos.conf/oboro-foreign.conf")
    monkeypatch.setattr(manage, "LICENSE_CONF", fake.root / "etc/portage/package.license/oboro-foreign")
    monkeypatch.setattr(manage, "DISTDIR", fake.distdir)
    monkeypatch.setattr(manage, "INSTALLED", fake.vdb)
    monkeypatch.setattr(manage, "_run", fake.run)
    monkeypatch.setattr(manage, "analyze", lambda path: analysis.analyze(
        path, root=fake.root / "no-files-here", ldconfig_output=LDCONFIG))
    return fake


def _demo(tmp_path, version, name="demo", **options):
    return make_deb(tmp_path / f"{name}_{version}_amd64.deb", name=name, version=f"{version}-1",
                    files={"opt/demo/run": f"#!/bin/sh\necho {version}\n", **options.pop("files", {})}, **options)


@needs_bsdtar
def test_a_package_is_installed_and_nothing_of_the_work_stays(portage, tmp_path):
    result = manage.install(_demo(tmp_path, "1.0"))
    assert (result["name"], result["version"]) == ("demo", "1.0")
    assert portage.recipes() == ["Manifest", "demo-1.0.ebuild"]
    assert (portage.distdir / "oboro-foreign-demo-1.0.deb").is_file() and (portage.vdb / "demo-1.0").is_dir()
    assert not (portage.repo / ".undo" / "demo").exists()
    assert [p.name for p in portage.distdir.iterdir()] == ["oboro-foreign-demo-1.0.deb"]


@needs_bsdtar
@pytest.mark.parametrize("failing", ["ebuild", "emerge"])
def test_a_first_installation_that_fails_leaves_nothing(portage, tmp_path, failing):
    portage.fail = failing
    with pytest.raises(manage.InstallError):
        manage.install(_demo(tmp_path, "1.0"))
    assert portage.state() == {} and not (portage.repo / "foreign-pkg" / "demo").exists()
    assert not (portage.repo / ".undo" / "demo").exists()


@needs_bsdtar
@pytest.mark.parametrize("failing", ["ebuild", "emerge"])
def test_a_failed_upgrade_puts_the_installed_version_back_exactly(portage, tmp_path, failing):
    # The updater runs "emerge --update --deep @world": a recipe for 2.0 left
    # in the repository would be installed by it later, or fail on every run.
    manage.install(_demo(tmp_path, "1.0"))
    before = portage.state()
    portage.fail = failing
    with pytest.raises(manage.InstallError, match="did not work|did not accept"):
        manage.install(_demo(tmp_path, "2.0"))
    assert portage.state() == before
    assert portage.recipes() == ["Manifest", "demo-1.0.ebuild"]
    assert not (portage.repo / ".undo" / "demo").exists()
    # The same again, and then a good upgrade, still work.
    portage.fail = None
    assert manage.install(_demo(tmp_path, "2.0"))["version"] == "2.0"


@needs_bsdtar
def test_an_upgrade_that_works_keeps_only_the_new_version(portage, tmp_path):
    manage.install(_demo(tmp_path, "1.0"))
    manage.install(_demo(tmp_path, "2.0"))
    assert portage.recipes() == ["Manifest", "demo-2.0.ebuild"]
    assert [p.name for p in portage.distdir.iterdir()] == ["oboro-foreign-demo-2.0.deb"]
    assert [p.name for p in portage.vdb.iterdir()] == ["demo-2.0"]


@needs_bsdtar
def test_installing_the_same_version_again_that_fails_keeps_the_package_file_that_was_installed(portage, tmp_path):
    first = _demo(tmp_path, "1.0")
    manage.install(first)
    before = portage.state()
    other = _demo(tmp_path, "1.0", files={"opt/demo/other": "a different build of the same version"})
    other.rename(tmp_path / "again.deb")
    portage.fail = "emerge"
    with pytest.raises(manage.InstallError):
        manage.install(tmp_path / "again.deb")
    assert portage.state() == before          # the old file under the same name, byte for byte


@needs_bsdtar
def test_a_stale_recipe_of_a_package_that_is_not_installed_is_dropped(portage, tmp_path):
    (portage.repo / "foreign-pkg" / "demo").mkdir(parents=True)
    (portage.repo / "foreign-pkg" / "demo" / "demo-0.9.ebuild").write_text("# left by an older version of the tool\n")
    portage.fail = "emerge"
    with pytest.raises(manage.InstallError):
        manage.install(_demo(tmp_path, "1.0"))
    assert portage.recipes() == []


@needs_bsdtar
def test_a_dependency_that_is_not_an_atom_stops_the_installation(portage, tmp_path, monkeypatch):
    monkeypatch.setattr(manage, "_run", lambda argv, env=None: (
        (0, "evil/pkg;touch${IFS}x: /usr/lib64/libc.so.6\n") if argv[0] == "qfile" else portage.run(argv, env)))
    program = _demo(tmp_path, "1.0", files={"opt/demo/prog": make_elf(needed=["libc.so.6"])})
    with pytest.raises(manage.InstallError, match="not a Portage dependency"):
        manage.install(program)
    assert portage.state() == {} and [c[0] for c in portage.calls] == []


@needs_bsdtar
def test_an_installation_cut_short_is_undone_by_the_next_run(portage, tmp_path, monkeypatch):
    manage.install(_demo(tmp_path, "1.0"))
    before = portage.state()
    portage.fail = "emerge"
    with monkeypatch.context() as power_cut:
        power_cut.setattr(manage, "_rollback", lambda undo: None)       # nothing runs after the cut
        with pytest.raises(manage.InstallError):
            manage.install(_demo(tmp_path, "2.0"))
    assert portage.state() != before and (portage.repo / ".undo" / "demo").is_dir()
    assert "demo-2.0.ebuild" in portage.recipes()                      # what the updater must not see
    # Any later run of the tool puts it right before it does anything else.
    with pytest.raises(manage.InstallError, match="not installed"):
        manage.remove("nothing")
    assert portage.state() == before and not (portage.repo / ".undo" / "demo").exists()


@needs_bsdtar
def test_the_undoing_can_itself_be_cut_short(portage, tmp_path, monkeypatch):
    manage.install(_demo(tmp_path, "1.0"))
    before = portage.state()
    portage.fail = "emerge"
    with monkeypatch.context() as power_cut:
        power_cut.setattr(manage, "_rollback", lambda undo: None)
        with pytest.raises(manage.InstallError):
            manage.install(_demo(tmp_path, "2.0"))
    # The first attempt to undo stops after the recipe is back, before the new package file is removed.
    real_unlink = Path.unlink

    def stops(self, *args, **options):
        if self.name == "oboro-foreign-demo-2.0.deb":
            raise OSError("power cut")
        return real_unlink(self, *args, **options)

    with monkeypatch.context() as cut_again:
        cut_again.setattr(Path, "unlink", stops)
        with pytest.raises(OSError, match="power cut"):
            manage._recover()
    assert portage.recipes() == ["Manifest", "demo-1.0.ebuild"]        # already the old ones
    manage._recover()                                                   # must not touch them again
    assert portage.state() == before and not (portage.repo / ".undo" / "demo").exists()


@needs_bsdtar
def test_the_undoing_of_a_reinstall_can_be_cut_short_too(portage, tmp_path, monkeypatch):
    manage.install(_demo(tmp_path, "1.0"))
    before = portage.state()
    again = _demo(tmp_path, "1.0", files={"opt/demo/other": "another build"})
    again.rename(tmp_path / "again.deb")
    portage.fail = "emerge"
    with monkeypatch.context() as power_cut:
        power_cut.setattr(manage, "_rollback", lambda undo: None)
        with pytest.raises(manage.InstallError):
            manage.install(tmp_path / "again.deb")
    assert portage.state() != before
    real_replace = os.replace

    def stops(source, target, *args, **options):
        if Path(target).name == "oboro-foreign-demo-1.0.deb":
            raise OSError("power cut")
        return real_replace(source, target, *args, **options)

    with monkeypatch.context() as cut_again:
        cut_again.setattr(os, "replace", stops)
        with pytest.raises(OSError, match="power cut"):
            manage._recover()
    manage._recover()
    assert portage.state() == before


@needs_bsdtar
def test_an_installation_that_got_through_is_not_undone_by_a_crash_afterwards(portage, tmp_path, monkeypatch):
    manage.install(_demo(tmp_path, "1.0"))
    def cut(undo, record):
        raise KeyboardInterrupt

    with monkeypatch.context() as power_cut:           # cut after emerge, before the clean-up
        power_cut.setattr(manage, "_finish", cut)
        power_cut.setattr(manage, "_rollback", lambda undo: None)
        with pytest.raises(KeyboardInterrupt):
            manage.install(_demo(tmp_path, "2.0"))
    assert (portage.vdb / "demo-2.0").is_dir()
    manage._recover()
    assert portage.recipes() == ["Manifest", "demo-2.0.ebuild"]
    assert [p.name for p in portage.distdir.iterdir()] == ["oboro-foreign-demo-2.0.deb"]


@needs_bsdtar
def test_two_installations_do_not_run_at_once(portage, tmp_path):
    (portage.repo / ".undo").mkdir(parents=True)
    with open(portage.repo / ".undo" / "lock", "w") as other:
        fcntl.flock(other, fcntl.LOCK_EX)
        with pytest.raises(manage.InstallError, match="Another installation"):
            manage.install(_demo(tmp_path, "1.0"))
        with pytest.raises(manage.InstallError, match="Another installation"):
            manage.remove("demo")
    assert manage.install(_demo(tmp_path, "1.0"))["version"] == "1.0"


@needs_bsdtar
def test_removing_a_package_keeps_the_files_of_one_with_a_longer_name(portage, tmp_path):
    manage.install(_demo(tmp_path, "1.0"))
    manage.install(_demo(tmp_path, "1.0", name="demo-tools"))
    manage.remove("demo")
    assert sorted(p.name for p in portage.distdir.iterdir()) == ["oboro-foreign-demo-tools-1.0.deb"]
    assert portage.recipes("demo") == [] and portage.recipes("demo-tools") == ["Manifest", "demo-tools-1.0.ebuild"]
    assert [p.name for p in portage.vdb.iterdir()] == ["demo-tools-1.0"]


# --- what the window reads ----------------------------------------------------

def _gui_read_line():
    """The window's line reader, without importing GTK."""
    import ast
    source = (Path(__file__).parents[1] / "gui/oboro_pkg_gui.py").read_text()
    function = next(node for node in ast.parse(source).body
                    if isinstance(node, ast.FunctionDef) and node.name == "read_line")
    scope = {"json": __import__("json")}
    exec(compile(ast.Module([function], []), "gui", "exec"), scope)
    return scope["read_line"]


def test_window_takes_only_whole_answers_from_the_tool():
    read_line = _gui_read_line()
    assert read_line('{"progress": "Installing", "detail": "Unpacking"}\n') == {
        "progress": "Installing", "detail": "Unpacking"}
    assert read_line('{"installed": {"name": "x"}}') == {"installed": {"name": "x"}}
    # A line that is valid JSON but not an answer must not be taken for one.
    assert read_line('"It adds no entry to the application menu."') is None
    assert read_line("[]") is None and read_line("some warning from a library") is None
    assert read_line("") is None


def _follow(script: str) -> tuple[list, list]:
    """Run the window's tool runner on a small program, in a main loop of its
    own. Needs the GTK bindings, but no screen."""
    import importlib.util
    pytest.importorskip("gi")
    try:
        spec = importlib.util.spec_from_file_location(
            "oboro_pkg_gui", Path(__file__).parents[1] / "gui/oboro_pkg_gui.py")
        gui = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gui)
    except (ImportError, ValueError) as exc:
        pytest.skip(f"GTK 4 and libadwaita are not available: {exc}")
    from gi.repository import GLib
    loop, progress, answers = GLib.MainLoop(), [], []

    def done(data):
        answers.append(data)
        loop.quit()

    gui.run_tool([sys.executable, "-c", script], lambda text, detail: progress.append((text, detail)), done)
    GLib.timeout_add_seconds(20, loop.quit)
    loop.run()
    return progress, answers


def test_window_follows_the_tool_to_its_end():
    progress, answers = _follow(
        'import json, sys\n'
        'print(json.dumps({"progress": "Getting ready", "detail": "Copying blob"}), flush=True)\n'
        'print("a warning from some library", flush=True)\n'
        'print(json.dumps({"progress": "Installing"}), flush=True)\n'
        'print()\n'
        'print(json.dumps({"installed": {"name": "x"}}), flush=True)\n')
    assert progress == [("Getting ready", "Copying blob"), ("Installing", "")]
    assert answers == [{"installed": {"name": "x"}}]      # once, and only after the end


def test_window_reports_a_tool_that_fails_without_an_answer():
    _progress, answers = _follow('import sys\nprint("Traceback: it broke")\nsys.exit(1)\n')
    assert answers == [{"error": "Traceback: it broke"}]
    _progress, answers = _follow('import sys\nsys.exit(126)\n')           # pkexec: dialog dismissed
    assert answers == [{"error": "Not authorised."}]
    _progress, answers = _follow('print("{\\"error\\": \\"refused\\"}")\nraise SystemExit(1)\n')
    assert answers == [{"error": "refused"}]


def _gui_parts(*names):
    """Pieces of the window's module that need no GTK, taken from its source."""
    import __future__
    import ast
    tree = ast.parse((Path(__file__).parents[1] / "gui/oboro_pkg_gui.py").read_text())
    wanted = [node for node in tree.body
              if (isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names)
              or (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names
                                                       for t in node.targets))]
    import re
    scope: dict = {"re": re}
    code = compile(ast.Module(wanted, []), "gui", "exec", flags=__future__.annotations.compiler_flag)
    exec(code, scope)
    return {name: scope[name] for name in names}


def _checksum_gate():
    return _gui_parts("ChecksumGate")["ChecksumGate"]()


PUBLISHED = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
OTHER = "60303ae22b998861bce3b28f33eec1be758a213c86c93c076dbe9f558c11c752"


def test_a_pasted_checksum_keeps_install_off_until_the_file_is_compared_and_matches():
    gate = _checksum_gate()
    assert gate.state == "empty" and not gate.blocks_install        # nothing pasted: nothing to wait for
    # 1. Pasted, Apply not pressed: installing must not be possible.
    gate.edited(PUBLISHED)
    assert gate.state == "unchecked" and gate.blocks_install
    # 2. Apply pressed, the hashing of a big file still running.
    assert gate.apply() == PUBLISHED
    assert gate.state == "comparing" and gate.blocks_install
    # The answer comes: only now.
    assert gate.answered(PUBLISHED, {"algorithm": "sha256", "matches": True})
    assert gate.state == "matches" and not gate.blocks_install
    # 3. Edited to another checksum without Apply: the old "matches" is gone.
    gate.edited(OTHER)
    assert gate.state == "unchecked" and gate.blocks_install and gate.answer is None


def test_a_checksum_that_does_not_match_or_is_not_one_keeps_install_off():
    gate = _checksum_gate()
    gate.edited(PUBLISHED)
    gate.apply()
    gate.answered(PUBLISHED, {"algorithm": "sha256", "matches": False})
    assert gate.state == "differs" and gate.blocks_install
    gate.edited("not a checksum at all")
    gate.apply()
    gate.answered("not a checksum at all", {"algorithm": None, "matches": None})
    assert gate.state == "not-a-checksum" and gate.blocks_install
    gate.edited("   ")                                              # emptied: the user gave up comparing
    assert gate.state == "empty" and not gate.blocks_install


def test_a_comparison_that_fails_is_not_taken_for_a_match():
    gate = _checksum_gate()
    gate.edited(PUBLISHED)
    gate.apply()
    gate.answered(PUBLISHED, {"error": "No such file or directory"})
    assert gate.state == "failed" and gate.blocks_install


def test_a_late_answer_for_other_text_is_ignored():
    gate = _checksum_gate()
    gate.edited(PUBLISHED)
    first = gate.apply()
    gate.edited(OTHER)                                              # changed while the first is running
    assert gate.state == "unchecked" and gate.blocks_install
    assert gate.answered(first, {"algorithm": "sha256", "matches": True}) is False
    assert gate.state == "unchecked" and gate.blocks_install        # the old answer says nothing about OTHER
    second = gate.apply()
    assert gate.answered(second, {"algorithm": "sha256", "matches": False})
    assert gate.state == "differs"
    # The slow answer for the first text arrives last: it must not overwrite the second.
    assert gate.answered(first, {"algorithm": "sha256", "matches": True}) is False
    assert gate.state == "differs" and gate.blocks_install


def test_the_text_of_the_answer_is_the_text_that_was_compared():
    gate = _checksum_gate()
    gate.edited(PUBLISHED)
    sent = gate.apply()
    gate.edited(OTHER)
    gate.edited(PUBLISHED)                                          # back to the same text, still running
    assert gate.state == "comparing" and gate.blocks_install
    assert gate.answered(sent, {"algorithm": "sha256", "matches": True})
    assert gate.state == "matches" and not gate.blocks_install
    gate.edited(" " + PUBLISHED + "\n")                             # spaces around it are not other text
    assert gate.state == "matches" and not gate.blocks_install


def test_nothing_is_compared_when_the_field_is_empty():
    gate = _checksum_gate()
    assert gate.apply() is None and gate.state == "empty"


def test_every_state_of_the_comparison_is_explained():
    parts = _gui_parts("OK", "BAD", "INFO", "verdict_text")
    verdict_text = parts["verdict_text"]
    answer = {"algorithm": "sha256", "matches": True}
    for state in ("unchecked", "comparing", "failed", "not-a-checksum", "matches", "differs"):
        icon, title, text = verdict_text(state, answer if state != "failed" else {"error": "It broke."})
        assert icon in (parts["OK"], parts["BAD"], parts["INFO"]) and title and text
    assert "SHA-256" in verdict_text("matches", answer)[2]
    assert "Do not install it" in verdict_text("differs", {"algorithm": "sha256", "matches": False})[2]
    assert "It broke." in verdict_text("failed", {"error": "It broke."})[2]
    # Whatever keeps installing off says so.
    for state in ("unchecked", "comparing", "failed", "not-a-checksum"):
        assert "Installing stays off" in verdict_text(state, {})[2]


# --- closing the window -------------------------------------------------------

def _window_methods():
    """The window's methods that decide about closing and running, on a stand-in
    for the window, so that no screen is needed."""
    import importlib.util
    import types
    pytest.importorskip("gi")
    try:
        spec = importlib.util.spec_from_file_location(
            "oboro_pkg_gui", Path(__file__).parents[1] / "gui/oboro_pkg_gui.py")
        gui = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gui)
    except (ImportError, ValueError) as exc:
        pytest.skip(f"GTK 4 and libadwaita are not available: {exc}")

    class Process:
        killed = False

        def force_exit(self):
            self.killed = True

    class Dialog:
        shown = []

        def __init__(self, heading, body):
            self.heading, self.body, self.responses, self.default, self.on_close = heading, body, [], None, None
            self.answered = None

        def add_response(self, name, label):
            self.responses.append((name, label))

        def set_default_response(self, name):
            self.default = name

        def set_close_response(self, name):
            self.on_close = name

        def connect(self, signal, handler):
            assert signal == "response"
            self.answered = handler

        def present(self, parent):
            Dialog.shown.append(self)

    class Stub:
        run = gui.Window.run
        on_close_request = gui.Window.on_close_request
        on_close_answer = gui.Window.on_close_answer
        stop_readers = gui.Window.stop_readers

        def __init__(self):
            self.closed, self.changing, self.readers, self.closes = False, 0, set(), 0
            self.messages = []

        def message(self, *args, **options):
            self.messages.append(args)

        def close(self):
            self.closes += 1
            if self.on_close_request(self):                 # as GTK asks again when close() is called
                return

    gui.Adw = types.SimpleNamespace(AlertDialog=Dialog)
    Dialog.shown = []
    return gui, Stub, Process, Dialog


def test_closing_the_window_in_the_middle_of_an_installation_asks_first():
    gui, Stub, Process, Dialog = _window_methods()
    window, finishes = Stub(), []
    gui.run_tool = lambda argv, on_progress, done: (finishes.append(done), Process())[1]
    window.run(["pkexec", "helper", "install", "x.deb"], lambda data: None, changes=True)
    assert window.changing == 1
    assert window.on_close_request(window) is True              # the window stays open
    [dialog] = Dialog.shown
    assert [name for name, _label in dialog.responses] == ["wait", "close"]
    assert dialog.default == "wait" and dialog.on_close == "wait"
    assert "goes on in the background" in dialog.body and "not be told" in dialog.body
    dialog.answered(dialog, "wait")
    assert not window.closed and window.closes == 0
    # Close Anyway: the window goes, the installation is not touched.
    dialog.answered(dialog, "close")
    assert window.closed and window.closes == 1


def test_closing_the_window_when_the_install_is_over_just_closes():
    gui, Stub, Process, Dialog = _window_methods()
    window, finishes = Stub(), []
    gui.run_tool = lambda argv, on_progress, done: (finishes.append(done), Process())[1]
    answers = []
    window.run(["pkexec", "helper", "install", "x.deb"], answers.append, changes=True)
    finishes[0]({"installed": {"name": "x"}})
    assert window.changing == 0 and answers == [{"installed": {"name": "x"}}]
    assert window.on_close_request(window) is False and Dialog.shown == []


def test_closing_the_window_stops_the_runs_that_only_look():
    gui, Stub, Process, Dialog = _window_methods()
    window, finishes, processes = Stub(), [], []

    def start(argv, on_progress, done):
        processes.append(Process())
        finishes.append(done)
        return processes[-1]

    gui.run_tool = start
    window.run(["python", "-m", "oboro_pkg", "analyze", "x.deb"], lambda data: None)
    window.run(["python", "-m", "oboro_pkg", "env-install", "x.deb"], lambda data: None, changes=True)
    assert window.on_close_request(window) is True              # the second one changes things: ask
    window.on_close_answer(None, "close")
    looking, changing = processes
    assert looking.killed and not changing.killed               # the installation is left to finish
    # A run that ends afterwards does not leave anything behind in the window.
    finishes[0]({})
    assert window.readers == set()
    # And nothing new is started in a window that has been closed.
    started = len(processes)
    window.run(["python", "-m", "oboro_pkg", "analyze", "x.deb"], lambda data: None)
    assert len(processes) == started


def test_a_tool_that_cannot_be_started_is_not_counted_as_running():
    gui, Stub, Process, Dialog = _window_methods()
    window, answers = Stub(), []

    def fails(argv, on_progress, done):
        done({"error": "No such file"})
        return None

    gui.run_tool = fails
    window.run(["pkexec", "helper", "install", "x.deb"], answers.append, changes=True)
    assert answers == [{"error": "No such file"}] and window.changing == 0 and window.readers == set()


# --- the tool when the window is gone ----------------------------------------------

def test_the_tool_finishes_an_installation_when_the_window_that_reads_it_is_closed(tmp_path):
    marker = tmp_path / "finished"
    code = """
import sys, time
from pathlib import Path
from oboro_pkg import __main__ as cli, container

def install(path, report, *, expected_sha256=None):
    for step in range(80):
        report(f"Getting ready {step}", "Copying blob")
        time.sleep(0.01)
    Path(sys.argv[1]).write_text("done")
    return {"name": "x"}

container.install = install
sys.exit(cli.main(["oboro_pkg", "env-install", "x.deb"]))
"""
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).parents[1])}
    process = subprocess.Popen([sys.executable, "-c", code, str(marker)], env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert b"Getting ready" in process.stdout.readline()
    process.stdout.close()                                  # the window is closed
    assert process.wait(timeout=30) == 0
    assert marker.read_text() == "done"
    assert process.stderr.read() == b""                     # no traceback of a broken pipe
    process.stderr.close()


@needs_bsdtar
def test_command_line_answers_in_one_line(tmp_path, monkeypatch, capsys):
    from oboro_pkg import __main__ as cli
    monkeypatch.setattr(manage, "INSTALLED", tmp_path / "none")
    deb = make_deb(tmp_path / "x.deb")
    assert cli.main(["oboro_pkg", "analyze", str(deb)]) == 0
    output = capsys.readouterr().out.strip()
    assert "\n" not in output
    assert _gui_read_line()(output)["name"] == "demo"
    assert cli.main(["oboro_pkg", "list"]) == 0
    assert capsys.readouterr().out.strip() == "[]"


# --- a package file is not trusted -----------------------------------------------

GIB = 1024**3


def _slow_bsdtar(tmp_path, monkeypatch):
    """A bsdtar that never finishes, and a disk that is looked at often."""
    folder = tmp_path / "slow-bin"
    folder.mkdir()
    shim = folder / "bsdtar"
    shim.write_text("#!/bin/sh\nexec sleep 30\n")
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setattr(archive, "UNPACK_POLL", 0.05)


def _disk(monkeypatch, before, after):
    """Free space: ``before`` at the start of the unpacking, ``after`` ever since."""
    calls = []
    monkeypatch.setattr(archive, "_free", lambda directory: (calls.append(1), before if len(calls) == 1 else after)[1])


def test_unpacking_is_stopped_before_a_package_fills_the_disk(tmp_path, monkeypatch):
    _slow_bsdtar(tmp_path, monkeypatch)
    _disk(monkeypatch, before=10 * GIB, after=GIB // 2)
    started = time.monotonic()
    with pytest.raises(archive.PackageError, match="free space"):
        archive._run_bsdtar(["bsdtar", "-x"], tmp_path)
    assert time.monotonic() - started < 10                  # killed, not waited for


def test_unpacking_is_stopped_at_a_size_no_package_needs(tmp_path, monkeypatch):
    _slow_bsdtar(tmp_path, monkeypatch)
    monkeypatch.setattr(archive, "UNPACK_MAX", GIB)
    _disk(monkeypatch, before=100 * GIB, after=97 * GIB)
    with pytest.raises(archive.PackageError, match="more than 1 GiB"):
        archive._run_bsdtar(["bsdtar", "-x"], tmp_path)


def test_a_package_that_fits_is_unpacked_and_what_bsdtar_says_is_kept(tmp_path, monkeypatch):
    folder = tmp_path / "bin"
    folder.mkdir()
    shim = folder / "bsdtar"
    shim.write_text("#!/bin/sh\necho 'bsdtar: damaged archive' >&2\nexit 1\n")
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")
    code, errors = archive._run_bsdtar(["bsdtar", "-x"], tmp_path)
    assert code == 1 and "damaged archive" in errors


def test_an_unpacked_tree_with_a_folder_nobody_may_enter_is_still_removed(tmp_path):
    tree = tmp_path / "work"
    (tree / "files/a/b").mkdir(parents=True)
    (tree / "files/a/b/big").write_bytes(b"x")
    os.chmod(tree / "files/a/b", 0)
    os.chmod(tree / "files/a", 0)
    analysis._remove_tree(tree)
    assert not tree.exists()


def test_the_work_folders_of_killed_analyses_go_once_they_are_old_enough(tmp_path):
    old, new, other = (tmp_path / name for name in ("oboro-pkg-old", "oboro-pkg-new", "keep-me"))
    for folder in (old, new, other):
        (folder / "files").mkdir(parents=True)
    os.chmod(old / "files", 0)
    long_ago = time.time() - 7200
    os.utime(old, (long_ago, long_ago))
    os.utime(other, (long_ago, long_ago))
    analysis._sweep_leftovers(str(tmp_path))
    assert not old.exists() and new.exists() and other.exists()


def test_a_copy_that_runs_out_of_space_leaves_no_part_of_the_file_behind(portage, tmp_path, monkeypatch):
    deb = _demo(tmp_path, "1.0")

    def half(source, target, **_options):
        Path(target).write_bytes(b"half")
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(manage.shutil, "copyfile", half)
    with pytest.raises(OSError):
        manage.install(deb)
    assert list(portage.distdir.iterdir()) == []


def test_a_staged_copy_left_by_a_killed_installation_goes_at_the_next_one(portage):
    portage.distdir.mkdir(parents=True, exist_ok=True)
    stale = portage.distdir / ".oboro-foreign-incoming-4242"
    stale.write_bytes(b"x" * 10)
    with pytest.raises(manage.InstallError):
        manage.remove("demo")                               # not installed; the start-up work runs first
    assert not stale.exists()


# --- the file the user picked is read with that user's rights --------------------

@needs_bsdtar
def test_a_link_in_place_of_the_package_is_not_followed(portage, tmp_path):
    # Swapped for a link to a file only root may read, after the window looked at it.
    secret = tmp_path / "root-only"
    secret.write_bytes(b"the disk's key")
    picked = tmp_path / "picked.deb"
    picked.symlink_to(secret)
    with pytest.raises(manage.InstallError):
        manage.install(picked)
    assert [p.name for p in portage.distdir.iterdir()] == []


@needs_bsdtar
def test_the_copy_is_staged_where_only_root_can_look_and_installed_readable(portage, tmp_path, monkeypatch):
    seen = {}
    real_stage = manage._stage

    def stage(path, directory):
        seen["mode"] = directory.stat().st_mode & 0o777
        seen["name"] = directory.name
        staged, digest = real_stage(path, directory)
        seen["file"] = staged.stat().st_mode & 0o777
        return staged, digest
    monkeypatch.setattr(manage, "_stage", stage)
    manage.install(_demo(tmp_path, "1.0"))
    assert seen["mode"] == 0o700 and seen["file"] == 0o600
    assert seen["name"].startswith(".oboro-foreign-incoming-") and seen["name"] != ".oboro-foreign-incoming-"
    assert (portage.distdir / "oboro-foreign-demo-1.0.deb").stat().st_mode & 0o777 == 0o644
    assert [p.name for p in portage.distdir.iterdir()] == ["oboro-foreign-demo-1.0.deb"]


@needs_bsdtar
def test_the_checksum_is_of_what_was_copied(portage, tmp_path):
    package = _demo(tmp_path, "1.0")
    with pytest.raises(manage.InstallError, match="changed after it was checked"):
        manage.install(package, expected_sha256="0" * 64)
    assert [p.name for p in portage.distdir.iterdir()] == []
    import hashlib
    good = hashlib.sha256(package.read_bytes()).hexdigest()
    assert manage.install(package, expected_sha256=good)["version"] == "1.0"


def test_through_pkexec_the_file_is_read_as_the_user_who_asked(tmp_path, monkeypatch):
    started = {}

    class Process:
        def __init__(self, argv, **options):
            started.update(options, argv=argv)
            self.stdout = open(tmp_path / "content", "rb")

        def wait(self):
            return 0
    (tmp_path / "content").write_bytes(b"package")
    monkeypatch.setattr(manage.os, "geteuid", lambda: 0)
    monkeypatch.setenv("PKEXEC_UID", str(os.getuid()))
    monkeypatch.setattr(manage.subprocess, "Popen", Process)
    staged, digest = manage._stage(tmp_path / "picked.deb", tmp_path)
    assert started["argv"] == ["cat", "--", str(tmp_path / "picked.deb")]
    assert started["user"] == os.getuid() and started["group"] == pwd.getpwuid(os.getuid()).pw_gid
    assert staged.read_bytes() == b"package"


@needs_bsdtar
def test_staged_copies_left_by_a_cut_are_cleared(portage, tmp_path):
    left = portage.distdir / ".oboro-foreign-incoming-abc123"
    left.mkdir(parents=True)
    (left / "package").write_bytes(b"half")
    manage.install(_demo(tmp_path, "1.0"))
    assert not left.exists()


# --- one reading of the file: what is shown, compared and installed is the same ----

def _all_checksums(data: bytes) -> dict:
    import hashlib
    return {name: hashlib.new(name, data).hexdigest() for name in ("md5", "sha1", "sha256", "sha512")}


def test_a_snapshot_is_a_copy_of_ones_own_with_every_checksum(tmp_path):
    from oboro_pkg import provenance
    file = tmp_path / "x.deb"
    file.write_bytes(b"what the publisher made" * 1000)
    with provenance.snapshot(file) as (copy, checksums):
        assert copy != file and copy.read_bytes() == file.read_bytes()
        assert checksums == _all_checksums(file.read_bytes())
        assert stat.S_IMODE(copy.stat().st_mode) == 0o600 and stat.S_IMODE(copy.parent.stat().st_mode) == 0o700
        # Whatever becomes of the file now, the copy is what was read.
        file.write_bytes(b"something else")
        assert copy.read_bytes() == b"what the publisher made" * 1000
        kept = copy.parent
    assert not kept.exists()


def test_a_snapshot_is_not_taken_of_a_pipe_or_a_folder(tmp_path):
    from oboro_pkg import provenance
    os.mkfifo(tmp_path / "pipe.deb")
    for name in ("pipe.deb", "."):
        with pytest.raises((archive.PackageError, OSError)):
            with provenance.snapshot(tmp_path / name):
                pass


@needs_bsdtar
def test_looking_at_a_package_reads_the_file_once(portage, tmp_path, monkeypatch, capsys):
    """The file may be in a folder of another user's, or on a share, and be
    another file at every reading: the genuine one for the comparison with the
    publisher's checksum, another one for the checksum the installation is
    tied to. Here it becomes another file as soon as it has been read once."""
    import builtins
    import json
    from oboro_pkg import __main__ as cli
    genuine = make_deb(tmp_path / "genuine.deb", name="demo", version="1.0-1")
    other = make_deb(tmp_path / "other.deb", name="planted", version="6.6.6-1",
                     files={"etc/sudoers.d/zz": "attacker ALL=(ALL) NOPASSWD: ALL\n"})
    path = tmp_path / "x.deb"
    path.write_bytes(genuine.read_bytes())
    readings = []
    real_os_open, real_open = os.open, builtins.open

    def swap_after(opened):
        if Path(os.fspath(opened)) == path:
            readings.append(opened)
            os.replace(shutil.copy(other, tmp_path / "swap"), path)      # for the next reading

    def os_open(file, *args, **kwargs):
        fd = real_os_open(file, *args, **kwargs)
        if isinstance(file, (str, os.PathLike)):
            swap_after(file)
        return fd

    def plain_open(file, *args, **kwargs):
        handle = real_open(file, *args, **kwargs)
        if isinstance(file, (str, os.PathLike)):
            swap_after(file)
        return handle
    with monkeypatch.context() as watched:
        watched.setattr(os, "open", os_open)
        watched.setattr(builtins, "open", plain_open)
        assert cli.main(["oboro_pkg", "analyze", str(path)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(readings) == 1
    # Everything said is said of the file of that one reading.
    assert data["name"] == "demo" and data["path"] == str(path)
    assert data["sha256"] == _all_checksums(genuine.read_bytes())["sha256"]
    assert data["checksums"] == _all_checksums(genuine.read_bytes())
    # The publisher's checksum is compared with those, not with the file as it is now ...
    compare = _gui_parts("compare_checksum", "CHECKSUM_LENGTHS")["compare_checksum"]
    assert compare(_all_checksums(genuine.read_bytes())["sha512"], data["checksums"])["matches"] is True
    assert compare(_all_checksums(other.read_bytes())["sha256"], data["checksums"])["matches"] is False
    # ... and the file that is there now is not the one that was looked at: not installed.
    with pytest.raises(manage.InstallError, match="changed after it was checked"):
        manage.install(path, expected_sha256=data["sha256"])


def test_the_publishers_checksum_is_compared_with_the_file_that_was_looked_at():
    compare = _gui_parts("compare_checksum", "CHECKSUM_LENGTHS")["compare_checksum"]
    checksums = _all_checksums(b"the file as it was looked at")
    for algorithm, value in checksums.items():
        assert compare(f"{algorithm.upper()} (x.deb) = {value.upper()}", checksums) == {"algorithm": algorithm,
                                                                                         "matches": True}
        assert compare(value[:-1] + ("0" if value[-1] != "0" else "1"), checksums)["matches"] is False
    assert compare("see the website", checksums) == {"algorithm": None, "matches": None}
    # An analysis without that checksum is no answer, and the gate stays shut.
    gate = _checksum_gate()
    for known in (None, {}, {"sha256": ""}, {"sha256": 7}):
        answer = compare(PUBLISHED, known)
        assert "matches" not in answer
        gate.edited(PUBLISHED)
        gate.apply()
        gate.answered(PUBLISHED, answer)
        assert gate.state == "failed" and gate.blocks_install


def test_the_window_never_reads_the_file_again_for_a_checksum():
    """The comparison was a command of its own once, which read the file a
    third time; only that reading decided whether installing was allowed."""
    source = (Path(__file__).parents[1] / "gui/oboro_pkg_gui.py").read_text()
    assert 'tool("checksum"' not in source
    assert 'compare_checksum(text, self.analysis.get("checksums"))' in source
