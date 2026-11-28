"""Small .deb and .rpm files made for the tests."""
import io
import struct
import tarfile
import time


def _tar(files: dict, directories=()) -> bytes:
    """A gzip tar from {path: content | ("link", target)}."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for path in directories:
            info = tarfile.TarInfo("./" + path)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, 0o755, int(time.time())
            tar.addfile(info)
        for path, content in files.items():
            info = tarfile.TarInfo("./" + path)
            info.mtime = int(time.time())
            if isinstance(content, tuple):
                info.type, info.linkname = tarfile.SYMTYPE, content[1]
                tar.addfile(info)
            else:
                data = content if isinstance(content, bytes) else content.encode()
                info.size, info.mode = len(data), 0o755
                tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def make_deb(path, *, name="demo", version="1.2-3", arch="amd64", files=None, scripts=(),
             depends="", description="A demo package\n Longer text."):
    control = (f"Package: {name}\nVersion: {version}\nArchitecture: {arch}\n"
               f"Maintainer: Nobody <nobody@example.org>\nHomepage: https://example.org/demo\n"
               + (f"Depends: {depends}\n" if depends else "")
               + f"Description: {description}\n")
    members = {"control": control, **{s: "#!/bin/sh\nexit 0\n" for s in scripts}}
    parts = [("debian-binary", b"2.0\n"), ("control.tar.gz", _tar(members)),
             ("data.tar.gz", _tar(files or {"opt/demo/run": "#!/bin/sh\necho demo\n"}))]
    with open(path, "wb") as out:
        out.write(b"!<arch>\n")
        for member, data in parts:
            out.write(f"{member:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode())
            out.write(data + (b"\n" if len(data) % 2 else b""))
    return path


def _rpm_header(entries: dict) -> bytes:
    """An rpm header section from {tag: str | [str]}."""
    index, store = b"", b""
    for tag, value in entries.items():
        if isinstance(value, list):
            index += struct.pack(">IIII", tag, 8, len(store), len(value))
            store += b"".join(v.encode() + b"\0" for v in value)
        else:
            index += struct.pack(">IIII", tag, 6, len(store), 1)
            store += value.encode() + b"\0"
    return b"\x8e\xad\xe8\x01" + b"\0" * 4 + struct.pack(">II", len(entries), len(store)) + index + store


def make_rpm_header_only(path, *, name="demo", version="2.0", release="1.fc39", arch="x86_64",
                         summary="A demo", scripts=False):
    """Enough of an rpm for its metadata to be read: lead, signature, header."""
    lead = b"\xed\xab\xee\xdb" + b"\0" * 92
    signature = _rpm_header({})
    signature += b"\0" * ((8 - len(signature) % 8) % 8)
    entries = {1000: name, 1001: version, 1002: release, 1004: [summary], 1005: ["Longer text."],
               1020: "https://example.org/rpm", 1022: arch,
               1049: ["libc.so.6()(64bit)", "rpmlib(CompressedFileNames)"]}
    if scripts:
        entries[1024] = "ldconfig"
    with open(path, "wb") as out:
        out.write(lead + signature + _rpm_header(entries))
    return path
