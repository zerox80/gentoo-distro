"""Reading .deb and .rpm files: what they say about themselves, and unpacking."""
from __future__ import annotations

import io
import shutil
import struct
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

DEB_MAGIC = b"!<arch>\n"
RPM_MAGIC = b"\xed\xab\xee\xdb"
RPM_HEADER_MAGIC = b"\x8e\xad\xe8\x01"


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
    members = []
    with open(path, "rb") as handle:
        if handle.read(8) != DEB_MAGIC:
            raise PackageError("not an ar archive")
        while True:
            header = handle.read(60)
            if len(header) < 60:
                return members
            name = header[:16].decode("ascii", "replace").strip().rstrip("/")
            try:
                size = int(header[48:58].decode("ascii").strip())
            except ValueError as exc:
                raise PackageError("damaged ar archive") from exc
            members.append((name, handle.tell(), size))
            handle.seek(size + size % 2, 1)


def ar_read(path: Path, offset: int, size: int) -> bytes:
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


def _deb_metadata(path: Path) -> Metadata:
    control, scripts = None, False
    for name, offset, size in ar_index(path):
        if name.startswith("control.tar"):
            try:
                with tarfile.open(fileobj=io.BytesIO(ar_read(path, offset, size)), mode="r:*") as tar:
                    for member in tar:
                        base = member.name.lstrip("./")
                        if base == "control":
                            control = tar.extractfile(member).read().decode("utf-8", "replace")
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


def _rpm_header(handle) -> dict[int, object]:
    intro = handle.read(16)
    if len(intro) < 16 or intro[:4] != RPM_HEADER_MAGIC:
        raise PackageError("damaged rpm header")
    count, size = struct.unpack(">II", intro[8:16])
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
            handle.seek(96)                              # the lead
            intro = handle.read(16)
            count, size = struct.unpack(">II", intro[8:16])
            handle.seek(16 * count + size, 1)            # skip the signature header
            handle.seek((8 - handle.tell() % 8) % 8, 1)  # it is padded to 8 bytes
            tags = _rpm_header(handle)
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

def unpack(path: Path, destination: Path, keep_owner: bool = False) -> None:
    """Unpack a package's files (not its control data) into ``destination``.
    With ``keep_owner`` owners and special permissions are restored, which
    only root can do; without it the files belong to the caller."""
    destination.mkdir(parents=True, exist_ok=True)
    options = ["-p"] if keep_owner else ["--no-same-owner"]

    def extract(archive: Path) -> None:
        result = subprocess.run(["bsdtar", "-x", *options, "-f", str(archive), "-C", str(destination)],
                                capture_output=True, text=True)
        if result.returncode != 0:
            raise PackageError("the package could not be unpacked: "
                               + (result.stderr.strip().splitlines() or ["unknown error"])[-1])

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
