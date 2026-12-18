"""Compressed NosTale archives ("NT Data" / "32GBS V1.0" header) and the images inside them.

Covers NSipData (item icons), NStpData / NStpeData / NStpuData (textures), NS4BbData (large
sprites), NStcData (map cell flags) and lists / extracts any other archive of this kind
(NSmcData, NSmpData, NSppData, NStgData, NSeffData, ...).

Ported to Python from OnexExplorer by Pumba98 and the OnexTale contributors
(https://github.com/OnexTale/OnexExplorer), Boost Software License 1.0 -
see LICENSES/BSL-1.0-OnexExplorer.txt. Changes: Python rewrite, row stride uses the
image width (the original used the height, which only works for square images),
own PNG writer.

Container layout (little endian):
    16 bytes  header text, e.g. "NT Data 24"
    int32     file count
    1 byte    separator
    per file: int32 id, int32 offset
    at offset: int32 date, int32 size, int32 packed size, 1 byte compressed, then the data
    (zlib when compressed)
"""
from __future__ import annotations

import os
import struct
import zlib
from dataclasses import dataclass
from typing import Iterator

HEADER_SIZE = 0x10

# archive kinds by the number in "NT Data NN" (from OnexExplorer's NosEnumTypes.h)
KINDS = {2: "NStuData", 3: "NStkData", 5: "NStcData", 6: "NStgData", 7: "NStpData", 9: "NStsData",
         10: "NStgeData", 11: "NStpeData", 12: "NStpuData", 13: "NSpcData", 14: "NSppData",
         15: "NSpmData", 16: "NSmcData", 17: "NSmpData", 20: "NSedData", 21: "NSemData",
         22: "NSesData", 23: "NSeffData", 24: "NSipData", 26: "NSgrdData", 101: "NS4BbData"}
IMAGE_KINDS = {5, 7, 11, 12, 24, 101}

# NStcData cell colours (map cell flags)
NSTC_COLORS = {0x00: (255, 255, 255), 0x01: (100, 100, 100), 0x02: (100, 150, 100), 0x03: (0, 0, 0),
               0x09: (100, 100, 150), 0x0A: (0, 50, 200), 0x0B: (150, 100, 100), 0x0D: (150, 150, 100),
               0x10: (150, 100, 150), 0x11: (0, 200, 50), 0x12: (200, 50, 0), 0x13: (250, 230, 10)}
NSTC_OTHER = (150, 0, 255)


@dataclass
class ZEntry:
    id: int
    date: int
    size: int
    packed: int
    compressed: bool
    raw: bytes            # data as stored (still compressed)

    def data(self) -> bytes:
        return zlib.decompress(self.raw) if self.compressed else self.raw


def kind_of(header: bytes) -> int:
    """Archive kind number, 0 if this is not a compressed archive."""
    if header[:7] == b"NT Data":
        try:
            return int(header[8:10])
        except ValueError:
            return 199
    if header[:10] == b"32GBS V1.0":
        return 101
    if header[:11] == b"CCINF V1.20":
        return 102
    if header[:10] == b"ITEMS V1.0":
        return 103
    return 0


def is_zlib_archive(path: str) -> bool:
    with open(path, "rb") as f:
        return kind_of(f.read(HEADER_SIZE)) != 0


def read_archive(path: str) -> tuple[int, list[ZEntry]]:
    """Returns (kind, entries)."""
    with open(path, "rb") as f:
        buf = f.read()
    kind = kind_of(buf[:HEADER_SIZE])
    if not kind:
        raise ValueError("not a compressed NosTale archive")
    count = struct.unpack_from("<i", buf, HEADER_SIZE)[0]
    pos = HEADER_SIZE + 4 + 1
    out = []
    for _ in range(count):
        fid, off = struct.unpack_from("<ii", buf, pos)
        pos += 8
        date, size, packed = struct.unpack_from("<iii", buf, off)
        compressed = buf[off + 12] != 0
        out.append(ZEntry(fid, date, size, packed, compressed, buf[off + 13:off + 13 + packed]))
    return kind, out


# ---------- images ----------
_LUT: dict[str, list[bytes]] = {}


def _lut(name: str) -> list[bytes]:
    """65536 entry tables: 16-bit pixel -> RGBA bytes (built once, then decoding is fast)."""
    if name not in _LUT:
        t = []
        for v in range(65536):
            lo, hi = v & 0xFF, v >> 8
            if name == "GBAR":       # lo = G|B, hi = A|R
                t.append(bytes(((hi & 15) * 17, (lo >> 4) * 17, (lo & 15) * 17, (hi >> 4) * 17)))
            elif name == "BARG":     # lo = B|A, hi = R|G
                t.append(bytes(((hi >> 4) * 17, (hi & 15) * 17, (lo >> 4) * 17, (lo & 15) * 17)))
            else:                    # 555 with 1 bit alpha
                t.append(bytes((((v >> 10) & 31) * 8, ((v >> 5) & 31) * 8, (v & 31) * 8, 255 if v & 0x8000 else 0)))
        _LUT[name] = t
    return _LUT[name]


def _rgba_16(data: bytes, w: int, h: int, start: int, name: str) -> bytes:
    px = data[start:start + w * h * 2]
    vals = struct.unpack(f"<{len(px) // 2}H", px)
    t = _lut(name)
    return b"".join(t[v] for v in vals).ljust(w * h * 4, b"\0")


def _rgba_4444(data: bytes, w: int, h: int, start: int, order: str) -> bytes:
    return _rgba_16(data, w, h, start, order)


def _rgba_555(data: bytes, w: int, h: int, start: int) -> bytes:
    return _rgba_16(data, w, h, start, "555")


def _rgba_8888(data: bytes, w: int, h: int, start: int) -> bytes:
    px = data[start:start + w * h * 4]
    out = bytearray(len(px))
    out[0::4], out[1::4], out[2::4], out[3::4] = px[2::4], px[1::4], px[0::4], px[3::4]
    return bytes(out).ljust(w * h * 4, b"\0")


def _rgba_8888_tiled(data: bytes, w: int, h: int, start: int) -> bytes:
    """NS4BbData: stored in 256 pixel wide vertical strips."""
    out = bytearray(w * h * 4)
    i = start
    for col in range(0, w, 256):
        cw = min(256, w - col)
        for y in range(h):
            row = data[i:i + cw * 4]
            i += cw * 4
            if len(row) < cw * 4:
                return bytes(out)
            seg = bytearray(len(row))
            seg[0::4], seg[1::4], seg[2::4], seg[3::4] = row[2::4], row[1::4], row[0::4], row[3::4]
            o = (y * w + col) * 4
            out[o:o + len(seg)] = seg
    return bytes(out)


_NSTC = [bytes(NSTC_COLORS.get(i, NSTC_OTHER)) + b"\xff" for i in range(256)]


def _rgba_nstc(data: bytes, w: int, h: int, start: int) -> bytes:
    return b"".join(_NSTC[v] for v in data[start:start + w * h]).ljust(w * h * 4, b"\0")


def image(kind: int, data: bytes) -> tuple[int, int, bytes] | None:
    """(width, height, RGBA bytes) of an image entry, or None if this kind has no image."""
    if kind == 24:                                   # NSipData
        w, h = struct.unpack_from("<HH", data, 1)
        return w, h, _rgba_4444(data, w, h, 13, "GBAR")
    if kind == 103:                                  # old 2006 NSipData
        w, h = struct.unpack_from("<HH", data, 1)
        return w, h, _rgba_4444(data, w, h, 13, "BARG")
    if kind in (7, 11, 12):                          # NStpData, NStpeData, NStpuData
        w, h = struct.unpack_from("<HH", data, 0)
        fmt = data[4]
        if fmt == 0:
            return w, h, _rgba_4444(data, w, h, 8, "GBAR")
        if fmt == 1:
            return w, h, _rgba_555(data, w, h, 8)
        if fmt == 2:
            return w, h, _rgba_8888(data, w, h, 8)
        return None
    if kind == 101:                                  # NS4BbData
        w, h = struct.unpack_from("<HH", data, 0)
        return w, h, _rgba_8888_tiled(data, w, h, 4)
    if kind == 5:                                    # NStcData (map cells)
        w, h = struct.unpack_from("<HH", data, 0)
        return w, h, _rgba_nstc(data, w, h, 4)
    return None


def png(w: int, h: int, rgba: bytes) -> bytes:
    """Minimal PNG encoder (RGBA, 8 bit)."""
    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    rows = b"".join(b"\0" + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def unpack(path: str, out_dir: str, images_as_png: bool = True) -> list[str]:
    """Extract every entry: images as PNG when possible, everything else as .bin."""
    kind, entries = read_archive(path)
    os.makedirs(out_dir, exist_ok=True)
    names = []
    for e in entries:
        data = e.data()
        img = image(kind, data) if images_as_png and kind in IMAGE_KINDS | {103} else None
        name = f"{e.id}.png" if img else f"{e.id}.bin"
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(png(*img) if img else data)
        names.append(name)
    return names
