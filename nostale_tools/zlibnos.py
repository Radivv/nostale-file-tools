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
    1 byte    1 when the ids are simply 0, 1, 2 … (so in every archive of the game), otherwise 0
    per file: int32 id, int32 offset
    at offset: int32 date, int32 size, int32 packed size, 1 byte compressed, then the data
    (zlib when compressed)
"""
from __future__ import annotations

import os
import struct
import zlib
from dataclasses import dataclass


from .nos import Damaged

HEADER_SIZE = 0x10

# archive kinds by the number in "NT Data NN" (from OnexExplorer's NosEnumTypes.h)
KINDS = {2: "NStuData", 3: "NStkData", 5: "NStcData", 6: "NStgData", 7: "NStpData", 9: "NStsData",
         10: "NStgeData", 11: "NStpeData", 12: "NStpuData", 13: "NSpcData", 14: "NSppData",
         15: "NSpmData", 16: "NSmcData", 17: "NSmpData", 20: "NSedData", 21: "NSemData",
         22: "NSesData", 23: "NSeffData", 24: "NSipData", 26: "NSgrdData", 101: "NS4BbData"}
IMAGE_KINDS = {5, 7, 11, 12, 24, 101}
SPRITE_KINDS = {14, 17}         # NSppData (players), NSmpData (monsters, NPCs): many frames per entry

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
    if kind == 102:
        raise ValueError("this file is a list of positions for the pictures, there is nothing to open in it")
    try:
        return kind, _entries(buf)
    except struct.error as e:
        raise Damaged(path) from e


def _entries(buf: bytes) -> list[ZEntry]:
    count = struct.unpack_from("<i", buf, HEADER_SIZE)[0]
    pos = HEADER_SIZE + 4 + 1
    out = []
    for _ in range(count):
        fid, off = struct.unpack_from("<ii", buf, pos)
        pos += 8
        date, size, packed = struct.unpack_from("<iii", buf, off)
        if off < 0 or packed < 0 or off + 13 + packed > len(buf):
            raise struct.error("cut off")
        compressed = buf[off + 12] != 0
        out.append(ZEntry(fid, date, size, packed, compressed, buf[off + 13:off + 13 + packed]))
    return out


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


_GRAY = [bytes((v, v, v, 255)) for v in range(256)]
_NSTC = [bytes(NSTC_COLORS.get(i, NSTC_OTHER)) + b"\xff" for i in range(256)]


def _rgba_nstc(data: bytes, w: int, h: int, start: int) -> bytes:
    return b"".join(_NSTC[v] for v in data[start:start + w * h]).ljust(w * h * 4, b"\0")


def frames(data: bytes) -> list[tuple[int, int, int, int, bytes]]:
    """Frames of a sprite entry (NSmpData, NSppData, NSipData): (width, height, x, y, RGBA) each.

    Layout: one byte with the number of frames, then 12 bytes per frame (u16 width, u16 height, i16 x, i16 y,
    u32 offset of the pixels), pixels are 16-bit A4R4G4B4. x, y place the frame against the sprite origin.
    Empty frames (width or height 0) are kept with no pixels so the frame numbers stay the same.
    """
    out = []
    if not data:
        return out
    for i in range(data[0]):
        at = 1 + i * 12
        if at + 12 > len(data):
            break
        w, h, x, y, off = struct.unpack_from("<HHhhI", data, at)
        if not w or not h or off + w * h * 2 > len(data):
            out.append((0, 0, x, y, b""))
        else:
            out.append((w, h, x, y, _rgba_4444(data, w, h, off, "GBAR")))
    return out


def encode_frames(fr: list[tuple[int, int, int, int, bytes]]) -> bytes:
    """Entry data of a sprite from its frames (width, height, x, y, RGBA): the opposite of frames()."""
    if len(fr) > 255:
        raise ValueError("a sprite can hold at most 255 frames")
    table, body = bytearray(), bytearray()
    start = 1 + 12 * len(fr)
    for w, h, x, y, px in fr:
        if not w or not h:
            table += struct.pack("<HHhhI", 0, 0, x, y, start + len(body))
            continue
        if len(px) != w * h * 4:
            raise ValueError("pixel data does not match the size")
        table += struct.pack("<HHhhI", w, h, x, y, start + len(body))
        out = bytearray(w * h * 2)
        for i in range(w * h):
            r, g, b, a = px[i * 4:i * 4 + 4]
            out[i * 2] = _q4(g) << 4 | _q4(b)
            out[i * 2 + 1] = _q4(a) << 4 | _q4(r)
        body += out
    return bytes([len(fr)]) + bytes(table) + bytes(body)


def compose(fr: list[tuple[int, int, int, int, bytes]]) -> tuple[int, int, list[bytes]]:
    """All frames drawn into one common box (so an animation does not jump): (width, height, [RGBA per frame]).

    x, y of a frame are its hot spot (the point of the picture that sits on the sprite origin), so a frame is
    drawn at (-x, -y).  Checked on real monster sprites: with this the feet stay on the ground."""
    real = [f for f in fr if f[0] and f[1]]
    if not real:
        return 0, 0, []
    x0, y0 = min(-f[2] for f in real), min(-f[3] for f in real)
    x1, y1 = max(-f[2] + f[0] for f in real), max(-f[3] + f[1] for f in real)
    bw, bh = x1 - x0, y1 - y0
    blank = bytes(bw * 4)
    out = []
    for w, h, x, y, px in fr:
        if not w or not h:
            out.append(blank * bh)
            continue
        x, y = -x, -y
        left, right = bytes((x - x0) * 4), bytes((x1 - x - w) * 4)
        rows = [blank] * (y - y0)
        rows += [left + px[r * w * 4:(r + 1) * w * 4] + right for r in range(h)]
        rows += [blank] * (y1 - y - h)
        out.append(b"".join(rows))
    return bw, bh, out


def layer(frames_list: list[tuple[int, int, int, int, bytes]]) -> tuple[int, int, int, int, bytes] | None:
    """Several frames (one per layer, bottom first) drawn over each other: one frame (w, h, x, y, RGBA)."""
    real = [f for f in frames_list if f[0] and f[1]]
    if not real:
        return None
    x0, y0 = min(-f[2] for f in real), min(-f[3] for f in real)
    x1, y1 = max(-f[2] + f[0] for f in real), max(-f[3] + f[1] for f in real)
    bw, bh = x1 - x0, y1 - y0
    canvas = bytearray(bw * bh * 4)
    for w, h, x, y, px in real:
        left, top = -x - x0, -y - y0
        for r in range(h):
            row = px[r * w * 4:(r + 1) * w * 4]
            at = ((top + r) * bw + left) * 4
            if 0 not in row[3::4]:                        # no holes: copy the row in one go
                canvas[at:at + w * 4] = row
                continue
            for c in range(w):
                if row[c * 4 + 3]:
                    canvas[at + c * 4:at + c * 4 + 4] = row[c * 4:c * 4 + 4]
    return bw, bh, -x0, -y0, bytes(canvas)


class Lookup:
    """Reads single entries of big compressed archives without loading the whole file."""

    def __init__(self) -> None:
        self.tables: dict[str, dict[int, int]] = {}
        self.sigs: dict[str, tuple] = {}

    def table(self, path: str) -> dict[int, int]:
        st = os.stat(path)
        sig = (st.st_mtime_ns, st.st_size)
        if self.sigs.get(path) != sig:                   # first time, or the file was saved since
            self.sigs[path] = sig
            self.tables.pop(path, None)
        if path not in self.tables:
            with open(path, "rb") as f:
                head = f.read(HEADER_SIZE + 5)
                if not kind_of(head[:HEADER_SIZE]):
                    raise ValueError("not a compressed NosTale archive")
                count = struct.unpack_from("<i", head, HEADER_SIZE)[0]
                raw = f.read(8 * count)
            self.tables[path] = dict(struct.iter_unpack("<ii", raw))
        return self.tables[path]

    def data(self, path: str, entry_id: int) -> bytes | None:
        off = self.table(path).get(entry_id)
        if off is None:
            return None
        with open(path, "rb") as f:
            f.seek(off)
            _, _, packed = struct.unpack("<iii", f.read(12))
            compressed = f.read(1) != b"\0"
            raw = f.read(packed)
        return zlib.decompress(raw) if compressed else raw


def image(kind: int, data: bytes) -> tuple[int, int, bytes] | None:
    """(width, height, RGBA bytes) of an image entry, or None if this kind has no image."""
    if kind in SPRITE_KINDS:                         # first frame that has pixels
        for w, h, _, _, px in frames(data):
            if w and h:
                return w, h, px
        return None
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
        if fmt in (3, 4):                            # one byte per pixel: light maps of the ground, soft shadows
            return w, h, b"".join(_GRAY[v] for v in data[8:8 + w * h]).ljust(w * h * 4, b"\0")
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
        img = image(kind, data) if images_as_png and kind in IMAGE_KINDS | SPRITE_KINDS | {103} else None
        name = f"{e.id}.png" if img else f"{e.id}.bin"
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(png(*img) if img else data)
        names.append(name)
    return names


# ---------- writing (for editing) ----------
def by_number(entries: list[ZEntry]) -> dict[int, ZEntry]:
    """{number: entry}. Empty leftovers that share the number 0 in some official archives are left out: nothing can tell
    them apart and the game cannot find them either."""
    out: dict[int, ZEntry] = {}
    twice = set()
    for e in entries:
        if e.id in out:
            twice.add(e.id)
        out[e.id] = e
    for i in twice:
        del out[i]
    return out


def header_of(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read(HEADER_SIZE)


def set_data(e: ZEntry, data: bytes) -> None:
    """Put new (unpacked) data into an entry, compressing it if the entry was compressed."""
    e.raw = zlib.compress(data, 6) if e.compressed else data
    e.size, e.packed = len(data), len(e.raw)


def place(entries: list[ZEntry], e: ZEntry) -> None:
    """Put a new entry where its number belongs: the game looks numbers up in a sorted list, one at the end would not be
    found. (Some official archives have empty entries with the number 0 in the middle; those stay where they are.)"""
    at = len(entries)
    while at and entries[at - 1].id > e.id:
        at -= 1
    while at and entries[at - 1].id == 0 < e.id and any(x.id > e.id for x in entries[:at]):
        at = next(i for i, x in enumerate(entries) if x.id > e.id)
    entries.insert(at, e)


def write_archive(path: str, header: bytes, entries: list[ZEntry]) -> None:
    """Write a compressed archive (layout as in OnexExplorer's NosZlibOpener::encrypt)."""
    first = HEADER_SIZE + 4 + 1 + 8 * len(entries)
    real = [e.id for e in entries if e.id]
    if real != sorted(real):                         # put in at the end by a mod pack of an older version: repair it
        entries[:] = [e for e in entries if e.id == 0] + sorted(
            (e for e in entries if e.id), key=lambda e: e.id)
    plain = all(e.id == i for i, e in enumerate(entries)) and len(entries) > 0
    table, body = bytearray(), bytearray()
    for e in entries:
        table += struct.pack("<ii", e.id, first + len(body))
        body += struct.pack("<iii", e.date, e.size, len(e.raw)) + bytes([int(e.compressed)]) + e.raw
    with open(path, "wb") as f:
        f.write(header[:HEADER_SIZE].ljust(HEADER_SIZE, b"\0") + struct.pack("<i", len(entries)) + bytes([plain])
                + bytes(table) + bytes(body))


def _q4(v: int) -> int:
    return (v * 15 + 127) // 255


def half(w: int, h: int, rgba: bytes) -> tuple[int, int, bytes]:
    """The picture at half the size, four pixels averaged into one (colours weighted by how solid they are; where all
    four are fully see-through the plain colour is kept)."""
    nw, nh = max(1, w // 2), max(1, h // 2)
    out = bytearray(nw * nh * 4)
    for y in range(nh):
        y0, y1 = min(y * 2, h - 1) * w * 4, min(y * 2 + 1, h - 1) * w * 4
        for x in range(nw):
            x0, x1 = min(x * 2, w - 1) * 4, min(x * 2 + 1, w - 1) * 4
            quad = (y0 + x0, y0 + x1, y1 + x0, y1 + x1)
            a = sum(rgba[p + 3] for p in quad)
            at = (y * nw + x) * 4
            if a:
                for c in range(3):
                    out[at + c] = sum(rgba[p + c] * rgba[p + 3] for p in quad) // a
            else:                                    # fully see-through: the colour stays, as in the game's own smaller
                for c in range(3):                   # copies (the layers of its ground have grass there, not black)
                    out[at + c] = sum(rgba[p + c] for p in quad) // 4
            out[at + 3] = a // 4
    return nw, nh, bytes(out)


def texture(w: int, h: int, rgba: bytes, fmt: int = 1, levels: int = 0) -> bytes:
    """Data of a new texture entry. fmt: 0 = 16 bit with soft edges, 1 = 16 bit, 2 = 32 bit, 3 = shades of grey."""
    return encode_image(7, struct.pack("<HHBBBB", w, h, fmt, 1, 0, levels), w, h, rgba)


def encode_image(kind: int, old: bytes, w: int, h: int, rgba: bytes) -> bytes:
    """New entry data for a picture of the same size: keeps the old header, re-encodes the pixels.

    Byte 7 of a texture header is its number of smaller copies (each half the size of the one before); they follow
    the picture and are made again here, otherwise the game would read past the end of the data."""
    n = w * h
    if len(rgba) != n * 4:
        raise ValueError("pixel data does not match the size")
    if kind in (7, 11, 12) and old[7] > 1:
        one = old[:7] + b"\0" + old[8:]
        out, levels = old[:8], old[7]
        for _ in range(levels):
            out += encode_image(kind, one, w, h, rgba)[8:]
            w, h, rgba = half(w, h, rgba)
        return out
    px = [rgba[i * 4:i * 4 + 4] for i in range(n)]
    if kind in (24, 103) or (kind in (7, 11, 12) and old[4] == 0):
        order = "BARG" if kind == 103 else "GBAR"
        out = bytearray()
        for r, g, b, a in px:
            r, g, b, a = _q4(r), _q4(g), _q4(b), _q4(a)
            if order == "GBAR":
                out += bytes((g << 4 | b, a << 4 | r))
            else:
                out += bytes((b << 4 | a, r << 4 | g))
        start = 13 if kind in (24, 103) else 8
        return old[:start] + bytes(out)
    if kind in (7, 11, 12) and old[4] == 1:
        out = bytearray()
        for r, g, b, a in px:
            out += struct.pack("<H", (0x8000 if a >= 128 else 0) | (r >> 3) << 10 | (g >> 3) << 5 | b >> 3)
        return old[:8] + bytes(out)
    if kind in (7, 11, 12) and old[4] == 2:
        out = bytearray(len(rgba))
        out[0::4], out[1::4], out[2::4], out[3::4] = rgba[2::4], rgba[1::4], rgba[0::4], rgba[3::4]
        return old[:8] + bytes(out)
    if kind in (7, 11, 12) and old[4] in (3, 4):
        return old[:8] + bytes((r * 77 + g * 151 + b * 28) >> 8 for r, g, b, _ in px)
    if kind == 101:                                  # NS4BbData, 256 px wide strips
        out = bytearray()
        for col in range(0, w, 256):
            cw = min(256, w - col)
            for y in range(h):
                row = rgba[(y * w + col) * 4:(y * w + col + cw) * 4]
                seg = bytearray(len(row))
                seg[0::4], seg[1::4], seg[2::4], seg[3::4] = row[2::4], row[1::4], row[0::4], row[3::4]
                out += seg
        return old[:4] + bytes(out)
    if kind == 5:                                    # map cells: nearest known colour
        pal = list(NSTC_COLORS.items())
        out = bytearray()
        for r, g, b, a in px:
            code = min(pal, key=lambda kv: (kv[1][0] - r) ** 2 + (kv[1][1] - g) ** 2 + (kv[1][2] - b) ** 2)[0]
            out.append(code)
        return old[:4] + bytes(out)
    raise ValueError("this picture format cannot be written")


def read_png(data: bytes) -> tuple[int, int, bytes]:
    """Minimal PNG reader: 8 bit grey / RGB / palette / grey+alpha / RGBA, not interlaced."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos, idat, pal, trns = 8, bytearray(), b"", b""
    w = h = depth = ctype = inter = 0
    while pos < len(data):
        ln, typ = struct.unpack_from(">I4s", data, pos)
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"PLTE":
            pal = chunk
        elif typ == b"tRNS":
            trns = chunk
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
    if depth != 8 or inter:
        raise ValueError("only 8-bit, non-interlaced PNG files are supported - re-save it as a normal PNG")
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    prev = bytearray(stride)
    rows = []
    p = 0
    for _ in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if f == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            line = bytearray((a + b) & 255 for a, b in zip(line, prev))
        elif f == 3:
            for i in range(stride):
                left = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    px = b"".join(rows)
    if ctype == 6:
        return w, h, px
    out = bytearray(w * h * 4)
    if ctype == 2:
        out[0::4], out[1::4], out[2::4] = px[0::3], px[1::3], px[2::3]
        out[3::4] = b"\xff" * (w * h)
    elif ctype == 0:
        out[0::4] = out[1::4] = out[2::4] = px
        out[3::4] = b"\xff" * (w * h)
    elif ctype == 4:
        out[0::4] = out[1::4] = out[2::4] = px[0::2]
        out[3::4] = px[1::2]
    else:
        table = [pal[i * 3:i * 3 + 3] + bytes([trns[i] if i < len(trns) else 255]) for i in range(len(pal) // 3)]
        return w, h, b"".join(table[v] for v in px)
    return w, h, bytes(out)


def resize(w: int, h: int, rgba: bytes, nw: int, nh: int) -> bytes:
    """Resize an RGBA picture: averages blocks when shrinking, repeats pixels when growing."""
    xs = [(x * w // nw, max(x * w // nw + 1, (x + 1) * w // nw)) for x in range(nw)]
    out = bytearray(nw * nh * 4)
    o = 0
    for y in range(nh):
        y0, y1 = y * h // nh, max(y * h // nh + 1, (y + 1) * h // nh)
        rows = [rgba[r * w * 4:(r + 1) * w * 4] for r in range(y0, min(y1, h))]
        for x0, x1 in xs:
            r = g = b = a = n = 0
            for row in rows:
                for i in range(x0 * 4, min(x1, w) * 4, 4):
                    al = row[i + 3]
                    r += row[i] * al
                    g += row[i + 1] * al
                    b += row[i + 2] * al
                    a += al
                    n += 1
            if a:
                out[o:o + 4] = bytes((r // a, g // a, b // a, a // n))
            o += 4
    return bytes(out)


def like_before(old: bytes, new: bytes) -> bytes:
    """A picture that takes the place of a picture of the game keeps that picture's header (kind of colours, smaller
    copies, flag), when both have the same size and kind of colours and the new one is a plain one without smaller copies: with another header the game drew the ground black (seen in the game)."""
    try:
        if len(old) > 8 and len(new) > 8 and old[:5] == new[:5] and old[5:8] != new[5:8] and new[7] == 0 and old[4] <= 2:
            img = image(7, new)
            if img and img[0]:
                return encode_image(7, old, img[0], img[1], img[2])
    except (ValueError, IndexError, struct.error):
        pass
    return new

