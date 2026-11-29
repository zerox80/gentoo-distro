"""Just enough ELF reading to learn which shared libraries a program needs and
where it looks for them."""
from __future__ import annotations

import os
import stat
import struct
from dataclasses import dataclass
from pathlib import Path

PT_LOAD, PT_DYNAMIC, PT_INTERP = 1, 2, 3
DT_NULL, DT_NEEDED, DT_STRTAB, DT_RPATH, DT_RUNPATH = 0, 1, 5, 15, 29
DT_FLAGS_1, DF_1_PIE = 0x6ffffffb, 0x08000000
ET_DYN = 3
MACHINES = {3: "i386", 62: "x86-64", 183: "aarch64", 40: "arm"}
# What the file says about its own tables is not trusted: nothing bigger than
# a real program has is read. (The program header table of a real one is a
# few hundred bytes, its dynamic section a few kilobytes.)
TABLE_MAX = 1024 * 1024
STRING_MAX = 4096


@dataclass(frozen=True)
class Elf:
    bits: int               # 32 or 64
    machine: str            # "x86-64", "i386", ... or "machine-<n>"
    needed: tuple[str, ...]  # sonames from DT_NEEDED
    interpreter: str        # dynamic loader, empty for a shared library
    rpath: tuple[str, ...] = ()     # DT_RPATH entries, as written ($ORIGIN is not expanded)
    runpath: tuple[str, ...] = ()   # DT_RUNPATH entries; if there are any, rpath is not used
    shared_object: bool = False     # what file(1) calls one: ET_DYN that is not a PIE program


def read(path: Path) -> Elf | None:
    """Parse a file as ELF. None if it is not one, or is damaged."""
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):     # opening a pipe would wait for ever
            return None
        with open(path, "rb") as handle:
            data = handle.read(64)
            if len(data) < 52 or data[:4] != b"\x7fELF" or data[5] != 1:   # little endian only
                return None
            bits = 64 if data[4] == 2 else 32
            file_type, = struct.unpack_from("<H", data, 16)
            if bits == 64:
                machine, = struct.unpack_from("<H", data, 18)
                phoff, = struct.unpack_from("<Q", data, 32)
                phentsize, phnum = struct.unpack_from("<HH", data, 54)
            else:
                machine, = struct.unpack_from("<H", data, 18)
                phoff, = struct.unpack_from("<I", data, 28)
                phentsize, phnum = struct.unpack_from("<HH", data, 42)

            if phentsize < (56 if bits == 64 else 32) or phentsize * phnum > TABLE_MAX:
                return None
            handle.seek(phoff)
            table = handle.read(phentsize * phnum)
            loads, dynamic, interp = [], None, None
            for index in range(phnum):
                entry = table[index * phentsize:(index + 1) * phentsize]
                if bits == 64:
                    kind, _flags, offset, vaddr, _paddr, filesz = struct.unpack_from("<IIQQQQ", entry)
                else:
                    kind, offset, vaddr, _paddr, filesz = struct.unpack_from("<IIIII", entry)
                if kind == PT_LOAD:
                    loads.append((vaddr, offset, filesz))
                elif kind == PT_DYNAMIC:
                    dynamic = (offset, filesz)
                elif kind == PT_INTERP:
                    interp = (offset, filesz)

            interpreter = ""
            if interp:
                handle.seek(interp[0])
                interpreter = handle.read(min(interp[1], STRING_MAX)).split(b"\0", 1)[0].decode("utf-8", "replace")

            needed: list[str] = []
            rpath: tuple[str, ...] = ()
            runpath: tuple[str, ...] = ()
            pie = False
            if dynamic:
                handle.seek(dynamic[0])
                section = handle.read(min(dynamic[1], TABLE_MAX))
                size = 16 if bits == 64 else 8
                fmt = "<qQ" if bits == 64 else "<iI"
                offsets, strtab = [], None
                paths: dict[int, int] = {}          # DT_RPATH / DT_RUNPATH -> offset in the string table
                for position in range(0, len(section) - size + 1, size):
                    tag, value = struct.unpack_from(fmt, section, position)
                    if tag == DT_NULL:
                        break
                    if tag == DT_NEEDED:
                        offsets.append(value)
                    elif tag == DT_STRTAB:
                        strtab = value
                    elif tag in (DT_RPATH, DT_RUNPATH):
                        paths[tag] = value
                    elif tag == DT_FLAGS_1 and value & DF_1_PIE:
                        pie = True
                if strtab is not None:
                    # The string table is given as an address in memory.
                    file_offset = next((offset + strtab - vaddr for vaddr, offset, filesz in loads
                                        if vaddr <= strtab < vaddr + filesz), None)
                    if file_offset is not None:
                        def string(name_offset: int) -> str:
                            handle.seek(file_offset + name_offset)
                            return handle.read(STRING_MAX).split(b"\0", 1)[0].decode("utf-8", "replace")

                        needed = [string(name_offset) for name_offset in offsets]
                        rpath = tuple(p for p in string(paths[DT_RPATH]).split(":") if p) if DT_RPATH in paths else ()
                        runpath = tuple(p for p in string(paths[DT_RUNPATH]).split(":") if p) if DT_RUNPATH in paths else ()
            return Elf(bits, MACHINES.get(machine, f"machine-{machine}"), tuple(needed), interpreter,
                       rpath, runpath, file_type == ET_DYN and not pie)
    except (OSError, struct.error, ValueError, OverflowError, MemoryError):
        return None
