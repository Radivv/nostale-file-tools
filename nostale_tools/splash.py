"""Splash pictures (the start-up image) inside the NosTale client file EWSF.EWS.

Based on NosSplash by Michael (morsisko), https://github.com/morsisko/NosSplash,
MIT licence - see LICENSES/MIT-NosSplash.txt. Changes: read-only, no extra
packages (the original uses lief and Pillow); searches the whole file instead of
parsing the PE resources.
"""
from __future__ import annotations

import struct

MARK = b"Picture.Data"


def find(data: bytes) -> list[tuple[int, str, bytes]]:
    """All pictures: (offset, extension, bytes)."""
    out, i = [], 0
    while True:
        i = data.find(MARK, i)
        if i < 0:
            return out
        p = i + len(MARK) + 1 + 4              # skip a type byte and the total length
        name_len = data[p]
        cls = data[p + 1:p + 1 + name_len]
        p += 1 + name_len
        if p + 4 > len(data):
            return out
        size = struct.unpack_from("<I", data, p)[0]
        pic = data[p + 4:p + 4 + size]
        ext = ".bmp" if b"Bitmap" in cls else ".jpg"
        if size and len(pic) == size:
            out.append((i, ext, pic))
        i += len(MARK)


def extract(path: str, out_dir: str) -> list[str]:
    import os
    os.makedirs(out_dir, exist_ok=True)
    names = []
    with open(path, "rb") as f:
        data = f.read()
    for n, (_, ext, pic) in enumerate(find(data), 1):
        name = f"splash_{n}{ext}"
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(pic)
        names.append(name)
    return names


def bmp_rgba(data: bytes) -> tuple[int, int, bytes] | None:
    """Decode an uncompressed BMP (8, 24 or 32 bit) to (width, height, RGBA). None if unsupported."""
    if data[:2] != b"BM":
        return None
    off = struct.unpack_from("<I", data, 10)[0]
    w, h, _, bpp, comp = struct.unpack_from("<iiHHI", data, 18)
    if comp not in (0, 3) or bpp not in (8, 24, 32):
        return None
    flip, h = h > 0, abs(h)
    stride = (w * bpp // 8 + 3) & ~3
    pal = []
    if bpp == 8:
        hsize = struct.unpack_from("<I", data, 14)[0]
        p = 14 + hsize
        pal = [bytes((data[p + i * 4 + 2], data[p + i * 4 + 1], data[p + i * 4], 255)) for i in range(256)]
    rows = []
    for y in range(h):
        row = data[off + y * stride: off + y * stride + w * bpp // 8]
        if bpp == 8:
            rows.append(b"".join(pal[v] for v in row))
        else:
            n = bpp // 8
            out = bytearray(w * 4)
            out[0::4], out[1::4], out[2::4] = row[2::n], row[1::n], row[0::n]
            out[3::4] = b"\xff" * w
            rows.append(bytes(out))
    if flip:
        rows.reverse()
    return w, h, b"".join(rows)
