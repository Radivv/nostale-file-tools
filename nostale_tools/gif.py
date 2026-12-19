"""Small GIF89a writer for sprite animations (RGBA frames, one transparent colour) - no outside libraries.

Sprites in the game use 4 bits per channel, so most animations have few colours; when there are more than
255 the rarest ones are mapped to the nearest kept colour.  Written from scratch for this project.
"""
from __future__ import annotations

import struct


def _palette(frames: list[bytes]) -> tuple[list[tuple[int, int, int]], dict]:
    count: dict[tuple[int, int, int], int] = {}
    for px in frames:
        for i in range(0, len(px), 4):
            if px[i + 3] >= 128:
                c = (px[i], px[i + 1], px[i + 2])
                count[c] = count.get(c, 0) + 1
    keep = sorted(count, key=count.get, reverse=True)[:255]
    index = {c: i + 1 for i, c in enumerate(keep)}            # 0 = transparent
    for c in count:
        if c not in index:
            index[c] = 1 + min(range(len(keep)), key=lambda k: (keep[k][0] - c[0]) ** 2 + (keep[k][1] - c[1]) ** 2
                               + (keep[k][2] - c[2]) ** 2)
    return keep, index


def _lzw(data: bytes, bits: int) -> bytes:
    clear, end = 1 << bits, (1 << bits) + 1
    table = {bytes([i]): i for i in range(clear)}
    nxt, size = end + 1, bits + 1
    out, acc, n = bytearray(), 0, 0

    def put(code: int) -> None:
        nonlocal acc, n
        acc |= code << n
        n += size
        while n >= 8:
            out.append(acc & 255)
            acc >>= 8
            n -= 8
    put(clear)
    cur = b""
    for b in data:
        w = cur + bytes([b])
        if w in table:
            cur = w
            continue
        put(table[cur])
        if nxt < 4096:
            table[w] = nxt
            nxt += 1
            if nxt > (1 << size) and size < 12:
                size += 1
        else:
            put(clear)
            table = {bytes([i]): i for i in range(clear)}
            nxt, size = end + 1, bits + 1
        cur = bytes([b])
    if cur:
        put(table[cur])
    put(end)
    if n:
        out.append(acc & 255)
    return bytes(out)


def encode(w: int, h: int, frames: list[bytes], delay_ms: int = 140, scale: int = 1, loop: bool = True) -> bytes:
    """Animated GIF from RGBA frames of the same size. scale = whole-number zoom (sharp pixels)."""
    keep, index = _palette(frames)
    bits = 8
    pal = bytearray(3 * 256)
    for i, (r, g, b) in enumerate(keep):
        pal[(i + 1) * 3:(i + 1) * 3 + 3] = bytes((r, g, b))
    W, H = w * scale, h * scale
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", W, H, 0xF0 | (bits - 1), 0, 0) + pal)
    if loop:
        out += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"
    for px in frames:
        rows = []
        for y in range(h):
            row = bytearray()
            for x in range(w):
                i = (y * w + x) * 4
                v = index[(px[i], px[i + 1], px[i + 2])] if px[i + 3] >= 128 else 0
                row += bytes([v]) * scale
            rows.append(bytes(row) * scale)
        data = _lzw(b"".join(rows), bits)
        out += b"\x21\xF9\x04" + bytes([0x09]) + struct.pack("<H", max(2, delay_ms // 10)) + b"\x00\x00"   # dispose 2, transparent 0
        out += b"\x2C" + struct.pack("<HHHHB", 0, 0, W, H, 0) + bytes([bits])
        for i in range(0, len(data), 255):
            chunk = data[i:i + 255]
            out += bytes([len(chunk)]) + chunk
        out += b"\x00"
    out += b"\x3B"
    return bytes(out)


def sheet(w: int, h: int, frames: list[bytes]) -> tuple[int, int, bytes]:
    """All frames next to each other in one picture: (width, height, RGBA)."""
    rows = []
    for y in range(h):
        rows.append(b"".join(px[y * w * 4:(y + 1) * w * 4] for px in frames))
    return w * len(frames), h, b"".join(rows)
