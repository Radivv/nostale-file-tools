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


# ---------------------------------------------------------------- reading
def _unlzw(data: bytes, min_bits: int, pixels: int) -> bytearray:
    clear, end = 1 << min_bits, (1 << min_bits) + 1
    size = min_bits + 1
    table = [bytes([i]) for i in range(clear)] + [b"", b""]
    out = bytearray()
    prev = None
    bitbuf = nbits = pos = 0
    n = len(data)
    while len(out) < pixels:
        while nbits < size and pos < n:
            bitbuf |= data[pos] << nbits
            pos += 1
            nbits += 8
        if nbits < size:
            break
        code = bitbuf & ((1 << size) - 1)
        bitbuf >>= size
        nbits -= size
        if code == clear:
            table = table[:end + 1]
            size, prev = min_bits + 1, None
            continue
        if code == end:
            break
        if code < len(table):
            entry = table[code]
            if prev is not None:
                table.append(prev + entry[:1])
        elif prev is not None:
            entry = prev + prev[:1]
            table.append(entry)
        else:
            break
        out += entry
        prev = entry
        if len(table) == (1 << size) and size < 12:
            size += 1
    return out


def decode(data: bytes) -> tuple[int, int, list[bytes]]:
    """(width, height, [RGBA of every full frame]) of a GIF; frames are drawn over each other like a viewer
    does (disposal "restore to background" is honoured)."""
    if data[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("not a GIF picture")
    W, H, flags = struct.unpack_from("<HHB", data, 6)
    pos = 13
    gct = None
    if flags & 0x80:
        n = 2 << (flags & 7)
        gct = [tuple(data[pos + 3 * i:pos + 3 * i + 3]) for i in range(n)]
        pos += 3 * n
    canvas = bytearray(W * H * 4)
    frames = []
    trans, dispose = None, 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        if b == 0x3B:
            break
        if b == 0x21:                                      # extension
            label = data[pos]
            pos += 1
            if label == 0xF9 and data[pos] >= 4:
                fl = data[pos + 1]
                dispose = (fl >> 2) & 7
                trans = data[pos + 4] if fl & 1 else None
            while data[pos]:
                pos += data[pos] + 1
            pos += 1
            continue
        if b != 0x2C:
            raise ValueError("broken GIF")
        x, y, w, h, fl = struct.unpack_from("<HHHHB", data, pos)
        pos += 9
        ct = gct
        if fl & 0x80:
            n = 2 << (fl & 7)
            ct = [tuple(data[pos + 3 * i:pos + 3 * i + 3]) for i in range(n)]
            pos += 3 * n
        min_bits = data[pos]
        pos += 1
        chunks = bytearray()
        while data[pos]:
            chunks += data[pos + 1:pos + 1 + data[pos]]
            pos += data[pos] + 1
        pos += 1
        idx = _unlzw(bytes(chunks), min_bits, w * h)
        rows = list(range(h))
        if fl & 0x40:                                       # interlaced
            rows = list(range(0, h, 8)) + list(range(4, h, 8)) + list(range(2, h, 4)) + list(range(1, h, 2))
        before = bytes(canvas)
        for r, ry in enumerate(rows):
            for c in range(w):
                k = r * w + c
                if k >= len(idx):
                    break
                ci = idx[k]
                if ci == trans or ct is None or ci >= len(ct):
                    continue
                px, py = x + c, y + ry
                if 0 <= px < W and 0 <= py < H:
                    o = (py * W + px) * 4
                    canvas[o:o + 4] = bytes((*ct[ci], 255))
        frames.append(bytes(canvas))
        if dispose == 2:
            for ry in range(h):
                for c in range(w):
                    px, py = x + c, y + ry
                    if 0 <= px < W and 0 <= py < H:
                        o = (py * W + px) * 4
                        canvas[o:o + 4] = b"\0\0\0\0"
        elif dispose == 3:
            canvas = bytearray(before)
        trans, dispose = None, 0
    return W, H, frames
