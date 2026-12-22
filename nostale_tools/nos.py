"""Reading NosTale .NOS archives (e.g. NSgtdData.NOS, NSlangData_UK.NOS).

Archive layout (little endian):
    int32  file count
    per file:
        int32  file number
        int32  name length, then the name (latin-1)
        int32  1 = .dat (packed text), 0 = .lst / other
        int32  data size, then the data

.dat text is packed in chunks. A chunk header byte with the top bit clear holds
the number of following bytes, each XOR 0x33. With the top bit set, the low 7
bits count characters packed two per byte as 4-bit codes from a small table
(digits, space, minus, dot, newline). 0xFF stands for a line break.
.lst files hold an int32 line count, then per line an int32 length and the
line bytes XOR 0x01.

Independent Python implementation of the publicly documented format; no code
from other projects is included.
"""
from __future__ import annotations

import os
import struct
from dataclasses import dataclass
from typing import Iterator

NIBBLE_TABLE = [0x00, 0x20, 0x2D, 0x2E, 0x30, 0x31, 0x32, 0x33,
                0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x0A, 0x00]


@dataclass
class Entry:
    number: int
    name: str
    is_dat: bool
    data: bytes          # raw (still encoded) bytes


_XOR33 = bytes(b ^ 0x33 for b in range(256))
_XOR01 = bytes(b ^ 0x01 for b in range(256))
_HI = bytes(NIBBLE_TABLE[b >> 4] for b in range(256))
_LO = bytes(NIBBLE_TABLE[b & 0x0F] for b in range(256))


def decode_dat(raw: bytes) -> bytes:
    """Decode packed .dat text."""
    hi_t, lo_t = _HI, _LO
    out = bytearray()
    i, n = 0, len(raw)
    while i < n:
        c = raw[i]
        i += 1
        if c == 0xFF:
            out.append(0x0D)
            continue
        count = c & 0x7F
        if c & 0x80:                       # packed 4-bit characters, two per byte
            if count <= 0:
                continue
            k = min((count + 1) // 2, n - i)
            chunk = raw[i:i + k]
            hi, lo = chunk.translate(hi_t), chunk.translate(lo_t)
            # a zero low nibble ends the run early (that byte is still used up)
            stop = lo.find(0)
            pairs = bytearray(2 * k)
            pairs[0::2] = hi
            pairs[1::2] = lo
            if stop != -1 and 2 * stop + 1 < count:
                out += pairs[:2 * stop + 1]
                i += stop + 1
            else:
                out += pairs[:min(count, 2 * k)]
                i += k
        else:                              # plain bytes XOR 0x33
            end = min(i + count, n)
            out += raw[i:end].translate(_XOR33)
            i = end
    return bytes(out)


def decode_lst(raw: bytes) -> bytes:
    """Decode a .lst file into newline separated lines."""
    if len(raw) < 4:
        return b""
    count = struct.unpack_from("<i", raw, 0)[0]
    pos, lines = 4, []
    for _ in range(count):
        length = struct.unpack_from("<i", raw, pos)[0]; pos += 4
        lines.append(raw[pos:pos + length].translate(_XOR01)); pos += length
    return b"\n".join(lines)


def decode(entry: Entry) -> bytes:
    if entry.is_dat:
        return decode_dat(entry.data)
    return decode_lst(entry.data) if entry.data else b""


class Damaged(ValueError):
    """A game file that is empty, cut off or not what its name says."""

    def __init__(self, path: str) -> None:
        super().__init__(f"{os.path.basename(path)} is damaged or was not copied completely.")
        self.path = path


def read_archive(path: str) -> Iterator[Entry]:
    """Yield every file of a .NOS archive (still encoded)."""
    with open(path, "rb") as f:
        data = f.read()
    try:
        yield from _entries(data)
    except (struct.error, UnicodeDecodeError) as e:
        raise Damaged(path) from e


def _entries(data: bytes) -> Iterator[Entry]:
    count = struct.unpack_from("<i", data, 0)[0]
    pos = 4
    for _ in range(count):
        number, name_len = struct.unpack_from("<ii", data, pos); pos += 8
        name = data[pos:pos + name_len].decode("latin-1"); pos += name_len
        is_dat, size = struct.unpack_from("<ii", data, pos); pos += 8
        if name_len < 0 or size < 0 or pos + size > len(data):
            raise struct.error("cut off")
        yield Entry(number, name, bool(is_dat), data[pos:pos + size])
        pos += size


def unpack(path: str, out_dir: str) -> list[str]:
    """Decode every file of the archive into out_dir. Returns the file names."""
    os.makedirs(out_dir, exist_ok=True)
    names = []
    for entry in read_archive(path):
        safe = os.path.basename(entry.name)          # never write outside out_dir
        with open(os.path.join(out_dir, safe), "wb") as f:
            f.write(decode(entry))
        names.append(safe)
    return names


# ---------- writing (for editing) ----------
_CODES = {ch: i for i, ch in enumerate(NIBBLE_TABLE) if i not in (0, 15)}


def encode_dat(text: bytes) -> bytes:
    """Pack text the way the client stores .dat files (reverse of decode_dat).

    Runs of digits / space / - / . / newline are packed two per byte, anything else is
    stored XOR 0x33, CR (0x0D) becomes the single byte 0xFF."""
    out, i, n = bytearray(), 0, len(text)
    while i < n:
        if text[i] == 0x0D:
            out.append(0xFF)
            i += 1
            continue
        j = i
        while j < n and text[j] in _CODES and j - i < 0x7E:
            j += 1
        if j - i >= 4:                                   # worth packing
            chunk = text[i:j]
            out.append(0x80 | len(chunk))
            for k in range(0, len(chunk), 2):
                hi = _CODES[chunk[k]] << 4
                lo = _CODES[chunk[k + 1]] if k + 1 < len(chunk) else 0
                out.append(hi | lo)
            i = j
            continue
        j = i
        while j < n and j - i < 0x7F and text[j] != 0x0D:
            if text[j] in _CODES:                         # stop before a long packable run
                k = j
                while k < n and text[k] in _CODES and k - j < 4:
                    k += 1
                if k - j >= 4:
                    break
            j += 1
        j = max(j, i + 1)
        out.append(j - i)
        out.extend(b ^ 0x33 for b in text[i:j])
        i = j
    return bytes(out)


def encode_lst(text: bytes) -> bytes:
    """Reverse of decode_lst: newline separated lines -> count + length-prefixed lines XOR 0x01."""
    lines = text.split(b"\n") if text else []
    out = bytearray(struct.pack("<i", len(lines)))
    for line in lines:
        out += struct.pack("<i", len(line)) + bytes(b ^ 0x01 for b in line)
    return bytes(out)


def encode(is_dat: bool, plain: bytes) -> bytes:
    return encode_dat(plain) if is_dat else encode_lst(plain)


def trailer(path: str) -> bytes:
    """Bytes after the last file of a text archive (the client keeps a small footer there)."""
    with open(path, "rb") as f:
        data = f.read()
    count = struct.unpack_from("<i", data, 0)[0]
    pos = 4
    for _ in range(count):
        name_len = struct.unpack_from("<i", data, pos + 4)[0]
        pos += 8 + name_len
        size = struct.unpack_from("<i", data, pos + 4)[0]
        pos += 8 + size
    return data[pos:]


def write_archive(path: str, entries: list[Entry], tail: bytes = b"") -> None:
    """Write a text archive (entries keep their encoded .data); tail = footer from trailer()."""
    out = bytearray(struct.pack("<i", len(entries)))
    for e in entries:
        name = e.name.encode("latin-1")
        out += struct.pack("<ii", e.number, len(name)) + name
        out += struct.pack("<ii", int(e.is_dat), len(e.data)) + e.data
    with open(path, "wb") as f:
        f.write(bytes(out) + tail)
