"""Reading .deb and .rpm files: what they say about themselves, and unpacking."""
from __future__ import annotations

import bz2
import io
import lzma
import os
import re
import shutil
import stat
import struct
import subprocess
import tarfile
import tempfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path

try:
    from compression import zstd            # Python 3.14 and later
except ImportError:                         # pragma: no cover
    zstd = None

DEB_MAGIC = b"!<arch>\n"
RPM_MAGIC = b"\xed\xab\xee\xdb"
RPM_HEADER_MAGIC = b"\x8e\xad\xe8\x01"

# A package file is not trusted: every size it states is checked against
# these and against the length of the file before anything is read or kept.
AR_MEMBERS_MAX = 100                 # a .deb has three, plus maybe a signature
CONTROL_MAX = 32 * 1024 * 1024       # control data of the biggest packages is a few MiB
CONTROL_FILE_MAX = 1024 * 1024       # the "control" file itself
RPM_ENTRIES_MAX = 0xFFFF             # rpm's own limits are higher; no real header comes near these
RPM_STORE_MAX = 64 * 1024 * 1024
UNPACK_MAX = 32 * 1024**3            # nothing a person installs unpacks to more than this
UNPACK_RESERVE = 1024**3             # and this much of the disk always stays free
UNPACK_POLL = 0.25                   # seconds between looks at the disk while unpacking
_DECODE_ERRORS = (zlib.error, lzma.LZMAError, OSError, EOFError, ValueError) + \
    ((zstd.ZstdError,) if zstd else ())


class PackageError(Exception):
    """The file is not a package we can read."""


@dataclass(frozen=True)
class Metadata:
    kind: str                       # "deb" or "rpm"
    name: str
    version: str
    arch: str
    summary: str = ""
    description: str = ""
    homepage: str = ""
    maintainer: str = ""
    depends: tuple[str, ...] = field(default=())
    has_scripts: bool = False      # carries install scripts, which are not run


def kind_of(path: Path) -> str:
    if not stat.S_ISREG(os.stat(path).st_mode):         # opening a pipe would wait for ever
        raise PackageError("this is not a regular file")
    with open(path, "rb") as handle:
        magic = handle.read(8)
    if magic == DEB_MAGIC:
        return "deb"
    if magic[:4] == RPM_MAGIC:
        return "rpm"
    raise PackageError("this is neither a .deb nor an .rpm file")


# --- .deb ---------------------------------------------------------------------

def ar_index(path: Path) -> list[tuple[str, int, int]]:
    """(name, offset, size) of the members of an ar archive, as .deb files are."""
    members: list[tuple[str, int, int]] = []
    with open(path, "rb") as handle:
        length = os.fstat(handle.fileno()).st_size
        if handle.read(8) != DEB_MAGIC:
            raise PackageError("not an ar archive")
        while True:
            header = handle.read(60)
            if len(header) < 60:
                return members
            field = header[48:58]
            # int() would take "-60", which moves the next read back to this
            # very header, and "1_0" or non-ASCII digits.
            if header[58:60] != b"`\n" or not re.fullmatch(rb" *[0-9]+ *", field):
                raise PackageError("damaged ar archive")
            size = int(field)
            offset = handle.tell()
            if offset + size > length:
                raise PackageError("the archive ends early")
            if len(members) >= AR_MEMBERS_MAX:
                raise PackageError("damaged ar archive: too many members")
            name = header[:16].decode("ascii", "replace").strip().rstrip("/")
            members.append((name, offset, size))
            handle.seek(size + size % 2, 1)


def ar_read(path: Path, offset: int, size: int, limit: int = CONTROL_MAX) -> bytes:
    """One member, if it is not bigger than ``limit``."""
    if size > limit:
        raise PackageError("the package's control data is too big")
    with open(path, "rb") as handle:
        handle.seek(offset)
        return handle.read(size)


def ar_copy(path: Path, offset: int, size: int, target: Path) -> None:
    """Copy one member to a file without holding it in memory."""
    with open(path, "rb") as source, open(target, "wb") as out:
        source.seek(offset)
        while size > 0:
            chunk = source.read(min(size, 4 * 1024 * 1024))
            if not chunk:
                raise PackageError("the archive ends early")
            out.write(chunk)
            size -= len(chunk)


def parse_control(text: str) -> dict[str, str]:
    """Fields of a Debian control file. Continuation lines start with a space."""
    fields: dict[str, str] = {}
    key = None
    for line in text.splitlines():
        if line[:1] in (" ", "\t") and key:
            fields[key] += "\n" + line.strip()
        elif ":" in line:
            key, value = line.split(":", 1)
            key = key.strip()
            fields[key] = value.strip()
    return fields


def _inflate(data: bytes, limit: int = CONTROL_MAX) -> bytes:
    """The tar inside a control.tar.* member, at most ``limit`` bytes of it:
    a few kilobytes of compressed zeros must not become gigabytes."""
    if data[:2] == b"\x1f\x8b":
        unpacker = zlib.decompressobj(wbits=31)
    elif data[:6] == b"\xfd7zXZ\x00":
        unpacker = lzma.LZMADecompressor()
    elif data[:3] == b"BZh":
        unpacker = bz2.BZ2Decompressor()
    elif data[:4] == b"\x28\xb5\x2f\xfd":
        if zstd is None:
            raise PackageError("this package's control data is compressed with zstd, which is not supported here")
        unpacker = zstd.ZstdDecompressor()
    else:
        unpacker = None                                 # a plain tar
    try:
        raw = data if unpacker is None else unpacker.decompress(data, limit + 1)
    except _DECODE_ERRORS as exc:
        raise PackageError(f"cannot read the package's control data: {exc}") from exc
    if len(raw) > limit:
        raise PackageError("the package's control data is too big")
    return raw


def _deb_metadata(path: Path) -> Metadata:
    control, scripts = None, False
    for name, offset, size in ar_index(path):
        if name.startswith("control.tar"):
            raw = _inflate(ar_read(path, offset, size))
            try:
                with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
                    for member in tar:
                        base = member.name.lstrip("./")
                        if base == "control" and member.isreg():
                            control = tar.extractfile(member).read(CONTROL_FILE_MAX).decode("utf-8", "replace")
                        elif base in ("preinst", "postinst", "prerm", "postrm"):
                            scripts = True
            except tarfile.TarError as exc:
                raise PackageError(f"cannot read the package's control data: {exc}") from exc
    if control is None:
        raise PackageError("the package has no control file")
    fields = parse_control(control)
    if "Package" not in fields:
        raise PackageError("the package does not state its name")
    description = fields.get("Description", "")
    depends = tuple(d.strip() for d in fields.get("Depends", "").split(",") if d.strip())
    return Metadata(
        kind="deb", name=fields["Package"], version=fields.get("Version", "0"),
        arch=fields.get("Architecture", ""), summary=description.split("\n", 1)[0],
        description=description, homepage=fields.get("Homepage", ""),
        maintainer=fields.get("Maintainer", ""), depends=depends, has_scripts=scripts,
    )


# --- .rpm ---------------------------------------------------------------------

RPMTAG = {"name": 1000, "version": 1001, "release": 1002, "summary": 1004, "description": 1005,
          "url": 1020, "arch": 1022, "prein": 1023, "postin": 1024, "preun": 1025, "postun": 1026,
          "requires": 1049, "packager": 1015}


def _rpm_header(handle, length: int) -> dict[int, object]:
    intro = handle.read(16)
    if len(intro) < 16 or intro[:4] != RPM_HEADER_MAGIC:
        raise PackageError("damaged rpm header")
    count, size = struct.unpack(">II", intro[8:16])
    # The counts are the file's own claim; read() would allocate what it is told.
    if count > RPM_ENTRIES_MAX or size > RPM_STORE_MAX or handle.tell() + 16 * count + size > length:
        raise PackageError("damaged rpm header")
    index = handle.read(16 * count)
    store = handle.read(size)
    tags: dict[int, object] = {}
    for position in range(count):
        tag, kind, offset, number = struct.unpack_from(">IIII", index, position * 16)
        if kind == 6:                                   # one string
            tags[tag] = store[offset:store.index(b"\0", offset)].decode("utf-8", "replace")
        elif kind in (8, 9):                            # string array
            values, at = [], offset
            for _ in range(number):
                end = store.index(b"\0", at)
                values.append(store[at:end].decode("utf-8", "replace"))
                at = end + 1
            tags[tag] = values
        elif kind == 4:                                 # 32-bit integers
            tags[tag] = list(struct.unpack_from(f">{number}I", store, offset))
    return tags


def _rpm_metadata(path: Path) -> Metadata:
    try:
        with open(path, "rb") as handle:
            length = os.fstat(handle.fileno()).st_size
            handle.seek(96)                              # the lead
            intro = handle.read(16)
            if intro[:4] != RPM_HEADER_MAGIC:
                raise PackageError("damaged rpm header")
            count, size = struct.unpack(">II", intro[8:16])
            if count > RPM_ENTRIES_MAX or size > RPM_STORE_MAX:
                raise PackageError("damaged rpm header")
            handle.seek(16 * count + size, 1)            # skip the signature header
            handle.seek((8 - handle.tell() % 8) % 8, 1)  # it is padded to 8 bytes
            tags = _rpm_header(handle, length)
    except (OSError, struct.error, ValueError) as exc:
        raise PackageError(f"cannot read the rpm header: {exc}") from exc

    def text(key: str) -> str:
        value = tags.get(RPMTAG[key], "")
        return value[0] if isinstance(value, list) and value else (value if isinstance(value, str) else "")

    if not text("name"):
        raise PackageError("the package does not state its name")
    requires = tags.get(RPMTAG["requires"], [])
    return Metadata(
        kind="rpm", name=text("name"), version=f"{text('version')}-{text('release')}".strip("-"),
        arch=text("arch"), summary=text("summary"), description=text("description"),
        homepage=text("url"), maintainer=text("packager"),
        depends=tuple(r for r in requires if not r.startswith("rpmlib(")) if isinstance(requires, list) else (),
        has_scripts=any(RPMTAG[k] in tags for k in ("prein", "postin", "preun", "postun")),
    )


def metadata(path: Path) -> Metadata:
    return _deb_metadata(path) if kind_of(path) == "deb" else _rpm_metadata(path)


# --- unpacking ----------------------------------------------------------------

def _free(directory: Path) -> int:
    status = os.statvfs(directory)
    return status.f_bavail * status.f_frsize


def _die_with_parent() -> None:
    """Runs in the child before it starts: it ends when its parent does. A
    window that is closed in the middle of looking at a package kills the
    program that was unpacking it, and bsdtar must not carry on alone."""
    try:
        import ctypes
        import signal
        parent = os.getppid()
        ctypes.CDLL(None).prctl(1, signal.SIGKILL)          # PR_SET_PDEATHSIG
        if os.getppid() != parent:                          # it went before the call
            os._exit(1)
    except (OSError, AttributeError):                       # pragma: no cover
        pass


def _run_bsdtar(argv: list[str], destination: Path) -> tuple[int, str]:
    """Run bsdtar and stop it once it has used more disk than a package may.

    A package file is not trusted, and what it unpacks to is not in its size:
    a few MiB of compressed data can be tens of GiB of files. The disk's free
    space is watched while it runs; past the limit bsdtar is killed, which
    leaves the rest of the disk to the system."""
    free_before = _free(destination)
    budget = min(UNPACK_MAX, max(free_before - UNPACK_RESERVE, 0))
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=errors, preexec_fn=_die_with_parent)
        while True:
            try:
                code = process.wait(timeout=UNPACK_POLL)
                break
            except subprocess.TimeoutExpired:
                if free_before - _free(destination) > budget:
                    process.kill()
                    process.wait()
                    if budget >= UNPACK_MAX:
                        raise PackageError(
                            f"the package unpacks to more than {UNPACK_MAX // 1024**3} GiB; "
                            "it is not unpacked") from None
                    raise PackageError(
                        "the package would use up the free space of this computer's disk; "
                        "it is not unpacked") from None
        errors.seek(0)
        return code, errors.read(64 * 1024).decode("utf-8", "replace")


def unpack(path: Path, destination: Path, keep_owner: bool = False) -> None:
    """Unpack a package's files (not its control data) into ``destination``.
    With ``keep_owner`` owners and special permissions are restored, which
    only root can do; without it the files belong to the caller."""
    destination.mkdir(parents=True, exist_ok=True)
    options = ["-p"] if keep_owner else ["--no-same-owner"]

    def extract(archive: Path) -> None:
        code, errors = _run_bsdtar(
            ["bsdtar", "-x", *options, "-f", str(archive), "-C", str(destination)], destination)
        if code != 0:
            raise PackageError("the package could not be unpacked: "
                               + (errors.strip().splitlines() or ["unknown error"])[-1])

    if kind_of(path) == "rpm":
        extract(path)                       # libarchive reads the rpm payload directly
        return
    data = [m for m in ar_index(path) if m[0].startswith("data.tar")]
    if not data:
        raise PackageError("the package contains no files")
    name, offset, size = data[0]
    payload = Path(tempfile.mkdtemp(prefix="oboro-pkg-", dir=destination.parent)) / name
    try:
        ar_copy(path, offset, size, payload)
        extract(payload)
    finally:
        shutil.rmtree(payload.parent, ignore_errors=True)
