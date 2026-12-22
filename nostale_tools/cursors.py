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
