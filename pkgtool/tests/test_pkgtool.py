import gzip
import lzma
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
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


@needs_bsdtar
def test_a_library_inside_the_package_counts(tmp_path):
    needed = elf.read(LS).needed
    files = {"opt/demo/ls": LS.read_bytes()}
    files.update({f"opt/demo/lib/{name}": b"not really a library" for name in needed})
    deb = make_deb(tmp_path / "x.deb", files=files)
    found = analysis.analyze(deb, root=tmp_path / "empty-system", ldconfig_output="")
    assert found.installable and found.missing == []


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
