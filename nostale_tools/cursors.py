"""The mouse cursors inside NostaleClientX.exe: named resources, 32 x 32 pictures of 24 bits with a mask; four of them move.

Everything is changed in place, the file keeps its size.  Windows resources, cursors (CUR) and moving cursors (ANI) are
documented by Microsoft; written from scratch for this project."""
from __future__ import annotations

import struct

SIDE = 32
WORDS = {"DEFAULTCURSOR": "Normal", "ATTACKCURSOR": "Attack", "HANDCURSOR": "Hand", "HAND1CURSOR": "Hand, second", "HAND2CURSOR": "Hand, third", "STOPCURSOR": "Not possible",
         "PETATTACKCURSOR": "Pet attacks", "PETMOVECURSOR": "Pet walks", "TALKANICURSOR": "Talk", "VERSIZEANICURSOR": "Change the size"}


def resources(data: bytes) -> list[tuple[list, int, int]]:
    """[([type, name, language], position in the file, size)]"""
    if data[:2] != b"MZ":
        raise ValueError("this is not a program")
    pe = struct.unpack_from("<I", data, 60)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("this is not a program")
    count, opt = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    wide = struct.unpack_from("<H", data, pe + 24)[0] == 0x20B
    rva = struct.unpack_from("<I", data, pe + 24 + (112 if wide else 96) + 16)[0]
    parts = [struct.unpack_from("<4I", data, pe + 24 + opt + 40 * i + 8) for i in range(count)]

    def at(v: int) -> int:
        for size, start, raw, pos in parts:
            if start <= v < start + max(size, raw):
                return v - start + pos
        raise ValueError("this program has no resources")
    base, out = at(rva), []

    def walk(pos: int, path: list) -> None:
        named, numbered = struct.unpack_from("<2H", data, base + pos + 12)
        for i in range(named + numbered):
            name, to = struct.unpack_from("<2I", data, base + pos + 16 + 8 * i)
            if name >> 31:
                s = base + (name & 0x7FFFFFFF)
                name = data[s + 2:s + 2 + 2 * struct.unpack_from("<H", data, s)[0]].decode("utf-16le")
            if to >> 31 and len(path) < 4:
                walk(to & 0x7FFFFFFF, path + [name])
            elif not to >> 31:
                r, n = struct.unpack_from("<2I", data, base + to)
                out.append((path + [name], at(r), n))
    walk(0, [])
    return out


def _fits(data: bytes, dib: int) -> bool:
    return struct.unpack_from("<IiiHHI", data, dib) == (40, SIDE, SIDE * 2, 1, 24, 0)


def find(data: bytes) -> list[dict]:
    """[{name, frames: [(position of the picture, position of its hot spot)]}]"""
    out, res = [], resources(data)
    single = {p[1]: (pos, n) for p, pos, n in res if p[0] == 1}
    for p, pos, n in res:
        frames = []
        if p[0] == 12 and isinstance(p[1], str):
            number = struct.unpack_from("<H", data, pos + 6 + 12)[0]
            if number in single:
                frames = [(single[number][0] + 4, single[number][0])]
        elif p[0] == "ANICURSOR" and data[pos:pos + 4] == b"RIFF":
            q, end = pos + 12, pos + n
            while q + 8 <= end:
                kind, size = struct.unpack_from("<4sI", data, q)
                if kind == b"LIST" and data[q + 8:q + 12] == b"fram":
                    q += 12
                    continue
                if kind == b"icon":
                    frames.append((q + 8 + struct.unpack_from("<I", data, q + 8 + 18)[0], q + 8 + 10))
                q += 8 + size + (size & 1)
        frames = [f for f in frames if _fits(data, f[0])]
        if frames:
            out.append({"name": p[1], "frames": frames})
    return sorted(out, key=lambda c: list(WORDS).index(c["name"]) if c["name"] in WORDS else 99)


def picture(data: bytes, dib: int) -> tuple[int, int, bytes]:
    out = bytearray(SIDE * SIDE * 4)
    colors, mask = dib + 40, dib + 40 + SIDE * SIDE * 3
    for y in range(SIDE):
        row = SIDE - 1 - y                                   # stored from the bottom up
        for x in range(SIDE):
            c, o = colors + (row * SIDE + x) * 3, (y * SIDE + x) * 4
            hidden = data[mask + row * 4 + x // 8] >> (7 - x % 8) & 1
            out[o:o + 4] = bytes((data[c + 2], data[c + 1], data[c], 0 if hidden else 255))
    return SIDE, SIDE, bytes(out)


def with_picture(data: bytes, dib: int, rgba: bytes) -> bytes:
    """The program with another picture there; half see-through points become full or empty."""
    if len(rgba) != SIDE * SIDE * 4:
        raise ValueError("a cursor is 32 x 32 points large")
    if not _fits(data, dib):
        raise ValueError("there is no cursor at that place")
    out, colors, mask = bytearray(data), dib + 40, dib + 40 + SIDE * SIDE * 3
    for y in range(SIDE):
        row = SIDE - 1 - y
        for x in range(SIDE):
            r, g, b, a = rgba[(y * SIDE + x) * 4:(y * SIDE + x) * 4 + 4]
            c, m, bit = colors + (row * SIDE + x) * 3, mask + row * 4 + x // 8, 1 << (7 - x % 8)
            show = a >= 128
            out[c:c + 3] = bytes((b, g, r)) if show else b"\0\0\0"      # a coloured point under the mask would turn the screen's colours
            out[m] = out[m] & ~bit if show else out[m] | bit
    return bytes(out)


def hot(data: bytes, at: int) -> tuple[int, int]:
    return struct.unpack_from("<2H", data, at)


def with_hot(data: bytes, at: int, x: int, y: int) -> bytes:
    if not (0 <= x < SIDE and 0 <= y < SIDE):
        raise ValueError("the point has to lie in the picture, 0 to 31")
    return data[:at] + struct.pack("<2H", x, y) + data[at + 4:]


# ------------------------------------------------------------------ the icon of the program
def icons(data: bytes) -> list[dict]:
    """Icons of the program, largest first: [{name, size, bits, at}] - `at` is where the picture (a DIB) begins."""
    res = resources(data)
    pics = {p[1]: pos for p, pos, _n in res if p[0] == 3}
    out = []
    for p, pos, _n in res:
        if p[0] != 14:
            continue
        for i in range(struct.unpack_from("<H", data, pos + 4)[0]):
            number = struct.unpack_from("<H", data, pos + 6 + 14 * i + 12)[0]
            at = pics.get(number)
            if at is None:
                continue
            head, w, h2, planes, bits, packed = struct.unpack_from("<IiiHHI", data, at)
            if head == 40 and h2 == w * 2 and planes == 1 and bits in (24, 32) and packed == 0 and 8 <= w <= 256:
                out.append({"name": str(p[1]), "size": w, "bits": bits, "at": at})
    return sorted(out, key=lambda c: (-c["size"], c["name"]))


def _rows(size: int, bits: int) -> tuple[int, int]:
    """Bytes of one row of colours and of one row of the mask."""
    return (size * bits // 8 + 3) // 4 * 4, (size + 31) // 32 * 4


def icon_picture(data: bytes, icon: dict) -> tuple[int, int, bytes]:
    size, bits, at = icon["size"], icon["bits"], icon["at"] + 40
    row, mrow = _rows(size, bits)
    mask, step, out = at + row * size, bits // 8, bytearray(size * size * 4)
    for y in range(size):
        line = size - 1 - y
        for x in range(size):
            c = at + line * row + x * step
            hidden = data[mask + line * mrow + x // 8] >> (7 - x % 8) & 1
            alpha = 0 if hidden else data[c + 3] if bits == 32 else 255
            out[(y * size + x) * 4:(y * size + x) * 4 + 4] = bytes((data[c + 2], data[c + 1], data[c], alpha))
    return size, size, bytes(out)


def with_icon(data: bytes, icon: dict, rgba: bytes) -> bytes:
    """The program with another picture for this icon; the picture has to have the size of the icon."""
    size, bits, at = icon["size"], icon["bits"], icon["at"] + 40
    if len(rgba) != size * size * 4:
        raise ValueError("the picture has to be as large as the icon")
    row, mrow = _rows(size, bits)
    mask, step, out = at + row * size, bits // 8, bytearray(data)
    for y in range(size):
        line = size - 1 - y
        for x in range(size):
            r, g, b, a = rgba[(y * size + x) * 4:(y * size + x) * 4 + 4]
            c, m, bit = at + line * row + x * step, mask + line * mrow + x // 8, 1 << (7 - x % 8)
            show = a >= 128 if bits == 24 else a > 0
            out[c:c + step] = (bytes((b, g, r, a)[:step]) if show else bytes(step))
            out[m] = out[m] & ~bit if show else out[m] | bit
    return bytes(out)


def make_ico(pictures: list[tuple[int, bytes]], png) -> bytes:
    """An .ico file from square pictures [(size, RGBA)]; 256 and larger go in as PNG (png = a function that writes one), the others as plain 32-bit pictures."""
    blobs = []
    for size, rgba in pictures:
        if len(rgba) != size * size * 4 or not 1 <= size <= 256:
            raise ValueError("the picture has to be as large as the icon")
        if size >= 256:
            blobs.append(png(size, size, rgba))
            continue
        row, mrow = _rows(size, 32)
        icon = {"size": size, "bits": 32, "at": 0}
        empty = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, row * size, 0, 0, 0, 0) + bytes(row * size + mrow * size)
        blobs.append(with_icon(empty, icon, rgba))
    out, at = struct.pack("<3H", 0, 1, len(blobs)), 6 + 16 * len(blobs)
    for (size, _), blob in zip(pictures, blobs):
        out += struct.pack("<4B2H2I", size % 256, size % 256, 0, 0, 1, 32, len(blob), at)
        at += len(blob)
    return out + b"".join(blobs)
