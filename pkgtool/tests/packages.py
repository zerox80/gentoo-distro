"""Small .deb and .rpm files, and ELF files, made for the tests."""
import io
import struct
import tarfile
import time

ET_DYN = 3
PT_LOAD, PT_DYNAMIC, PT_INTERP = 1, 2, 3
DT_NULL, DT_NEEDED, DT_STRSZ, DT_STRTAB, DT_SONAME, DT_RPATH, DT_RUNPATH = 0, 1, 10, 5, 14, 15, 29
DT_FLAGS_1, DF_1_PIE = 0x6ffffffb, 0x08000000
X86_64, I386 = 62, 3


def make_elf(*, kind="program", bits=64, machine=X86_64, needed=(), soname=None, rpath=None,
             runpath=None) -> bytes:
    """A little-endian ELF file with the dynamic section a linker writes:
    a program (a PIE with an interpreter) or a shared library. It has no code,
    but everything the loader reads to find libraries is there."""
    strings = b"\0"
    offsets = {}

    def string(text: str) -> int:
        nonlocal strings
        if text not in offsets:
            offsets[text] = len(strings)
            strings += text.encode() + b"\0"
        return offsets[text]

    entries = [(DT_NEEDED, string(name)) for name in needed]
    if soname:
        entries.append((DT_SONAME, string(soname)))
    if rpath:
        entries.append((DT_RPATH, string(rpath)))
    if runpath:
        entries.append((DT_RUNPATH, string(runpath)))
    if kind == "program":
        entries.append((DT_FLAGS_1, DF_1_PIE))
    interp = b"/lib64/ld-linux-x86-64.so.2\0" if kind == "program" else b""

    header_size, entry_size, dyn_size = (64, 56, 16) if bits == 64 else (52, 32, 8)
    phnum = 2 + bool(interp)
    interp_at = header_size + phnum * entry_size
    dynamic_at = interp_at + len(interp)
    dynamic_size = (len(entries) + 3) * dyn_size                  # + STRTAB, STRSZ, NULL
    strtab_at = dynamic_at + dynamic_size
    total = strtab_at + len(strings)
    entries += [(DT_STRTAB, strtab_at), (DT_STRSZ, len(strings)), (DT_NULL, 0)]

    ident = b"\x7fELF" + bytes([2 if bits == 64 else 1, 1, 1]) + b"\0" * 9
    if bits == 64:
        head = ident + struct.pack("<HHIQQQIHHHHHH", ET_DYN, machine, 1, 0, header_size, 0, 0,
                                   header_size, entry_size, phnum, 64, 0, 0)

        def program_header(kind_, offset, size):
            return struct.pack("<IIQQQQQQ", kind_, 5, offset, offset, offset, size, size, 0x1000)

        dyn = b"".join(struct.pack("<qQ", tag, value) for tag, value in entries)
    else:
        head = ident + struct.pack("<HHIIIIIHHHHHH", ET_DYN, machine, 1, 0, header_size, 0, 0,
                                   header_size, entry_size, phnum, 40, 0, 0)

        def program_header(kind_, offset, size):
            return struct.pack("<IIIIIIII", kind_, offset, offset, offset, size, size, 5, 0x1000)

        dyn = b"".join(struct.pack("<iI", tag, value) for tag, value in entries)
    headers = program_header(PT_LOAD, 0, total)
    if interp:
        headers += program_header(PT_INTERP, interp_at, len(interp))
    headers += program_header(PT_DYNAMIC, dynamic_at, dynamic_size)
    return head + headers + interp + dyn + strings


def _tar(files: dict, directories=()) -> bytes:
    """A gzip tar from {path: content | ("link", target) | ("fifo",)}.
    ``directories`` are paths, or (path, mode)."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for directory in directories:
            path, mode = directory if isinstance(directory, tuple) else (directory, 0o755)
            info = tarfile.TarInfo("./" + path)
            info.type, info.mode, info.mtime = tarfile.DIRTYPE, mode, int(time.time())
            tar.addfile(info)
        for path, content in files.items():
            info = tarfile.TarInfo("./" + path)
            info.mtime = int(time.time())
            if isinstance(content, tuple) and content[0] == "fifo":
                info.type, info.mode = tarfile.FIFOTYPE, 0o644
                tar.addfile(info)
            elif isinstance(content, tuple):
                info.type, info.linkname = tarfile.SYMTYPE, content[1]
                tar.addfile(info)
            else:
                data = content if isinstance(content, bytes) else content.encode()
                info.size, info.mode = len(data), 0o755
                tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def ar_member(name: str, data: bytes, size_field: str | None = None) -> bytes:
    """A member of an ar archive; ``size_field`` overrides the stated size."""
    size = size_field if size_field is not None else str(len(data))
    return (f"{name:<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{size:<10}`\n".encode()
            + data + (b"\n" if len(data) % 2 else b""))


def write_ar(path, members) -> None:
    with open(path, "wb") as out:
        out.write(b"!<arch>\n")
        for name, data in members:
            out.write(ar_member(name, data))


def make_deb(path, *, name="demo", version="1.2-3", arch="amd64", files=None, scripts=(),
             depends="", description="A demo package\n Longer text.", homepage="https://example.org/demo",
             directories=()):
    control = (f"Package: {name}\nVersion: {version}\nArchitecture: {arch}\n"
               f"Maintainer: Nobody <nobody@example.org>\nHomepage: {homepage}\n"
               + (f"Depends: {depends}\n" if depends else "")
               + f"Description: {description}\n")
    members = {"control": control, **{s: "#!/bin/sh\nexit 0\n" for s in scripts}}
    write_ar(path, [("debian-binary", b"2.0\n"), ("control.tar.gz", _tar(members)),
                    ("data.tar.gz", _tar(files or {"opt/demo/run": "#!/bin/sh\necho demo\n"}, directories))])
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
                         summary="A demo", scripts=False, url="https://example.org/rpm"):
    """Enough of an rpm for its metadata to be read: lead, signature, header."""
    lead = b"\xed\xab\xee\xdb" + b"\0" * 92
    signature = _rpm_header({})
    signature += b"\0" * ((8 - len(signature) % 8) % 8)
    entries = {1000: name, 1001: version, 1002: release, 1004: [summary], 1005: ["Longer text."],
               1020: url, 1022: arch,
               1049: ["libc.so.6()(64bit)", "rpmlib(CompressedFileNames)"]}
    if scripts:
        entries[1024] = "ldconfig"
    with open(path, "wb") as out:
        out.write(lead + signature + _rpm_header(entries))
    return path
