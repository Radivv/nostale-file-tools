"""Work on RGBA pictures without outside libraries: mirror, turn, cut, put one on another, smooth resizing, outline and
shadow for icons, finding pictures that look alike, and packs of icons (a zip of PNG files with a list).
Written from scratch for this project."""
from __future__ import annotations

import io
import json
import re
import zipfile

from . import zlibnos

Pic = "tuple[int, int, bytes]"


def mirror(w: int, h: int, px: bytes, up: bool = False) -> tuple[int, int, bytes]:
    """Left and right change places; with up, top and bottom."""
    rows = [px[y * w * 4:(y + 1) * w * 4] for y in range(h)]
    if up:
        return w, h, b"".join(reversed(rows))
    return w, h, b"".join(b"".join(r[x:x + 4] for x in range((w - 1) * 4, -1, -4)) for r in rows)


def turn(w: int, h: int, px: bytes) -> tuple[int, int, bytes]:
    """A quarter turn to the right."""
    return h, w, b"".join(px[(y * w + x) * 4:(y * w + x) * 4 + 4] for x in range(w) for y in range(h - 1, -1, -1))


def cut(w: int, h: int, px: bytes, x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, bytes]:
    """The part from x0, y0 up to (not with) x1, y1."""
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    if x1 <= x0 or y1 <= y0:
        return 0, 0, b""
    return x1 - x0, y1 - y0, b"".join(px[(y * w + x0) * 4:(y * w + x1) * 4] for y in range(y0, y1))


def trim(w: int, h: int, px: bytes) -> tuple[int, int, bytes]:
    """Without the empty edges."""
    alpha = px[3::4]
    ys = [y for y in range(h) if any(alpha[y * w:(y + 1) * w])]
    if not ys:
        return 0, 0, b""
    xs = [x for x in range(w) if any(alpha[x::w])]
    return cut(w, h, px, xs[0], ys[0], xs[-1] + 1, ys[-1] + 1)


def put(base: bytearray, w: int, h: int, pic, x: int, y: int) -> None:
    """Lay a picture on base at x, y (its transparency counts)."""
    pw, ph, p = pic
    for j in range(max(0, -y), min(ph, h - y)):
        for i in range(max(0, -x), min(pw, w - x)):
            s = (j * pw + i) * 4
            a = p[s + 3]
            if not a:
                continue
            d = ((y + j) * w + x + i) * 4
            if a == 255 or not base[d + 3]:
                base[d:d + 4] = p[s:s + 4]
                continue
            b = base[d + 3]
            na = a + b * (255 - a) // 255
            for c in range(3):
                base[d + c] = min(255, (p[s + c] * a + base[d + c] * b * (255 - a) // 255) // na)
            base[d + 3] = na


def smooth(w: int, h: int, px: bytes, nw: int, nh: int) -> tuple[int, int, bytes]:
    """Any size in good quality: Catmull-Rom when it grows, the average of the covered area when it shrinks.
    Colours are weighted with their transparency, so no dark or white fringe appears."""
    if (w, h) == (nw, nh) or not w or not h:
        return w, h, bytes(px)

    def weights(n: int, m: int) -> list[list[tuple[int, float]]]:
        scale = n / m
        out = []
        for i in range(m):
            row: dict[int, float] = {}
            if scale > 1:
                a, b = i * scale, (i + 1) * scale
                for k in range(int(a), min(n, int(b) + 1)):
                    part = min(b, k + 1) - max(a, k)
                    if part > 1e-9:
                        row[k] = part
            else:
                c = (i + 0.5) * scale - 0.5
                f = int(c // 1)
                for k in range(f - 1, f + 3):
                    t = abs(c - k)
                    v = 1.5 * t ** 3 - 2.5 * t ** 2 + 1 if t < 1 else (-.5 * t ** 3 + 2.5 * t ** 2 - 4 * t + 2 if t < 2 else 0)
                    if v:
                        kk = min(n - 1, max(0, k))
                        row[kk] = row.get(kk, 0) + v
            s = sum(row.values())
            out.append([(k, v / s) for k, v in row.items()])
        return out
    wx, wy = weights(w, nw), weights(h, nh)
    tmp = []
    for y in range(h):
        row = [(px[i] * px[i + 3], px[i + 1] * px[i + 3], px[i + 2] * px[i + 3], px[i + 3])
               for i in range(y * w * 4, (y + 1) * w * 4, 4)]
        tmp.append([tuple(sum(row[k][c] * v for k, v in ws) for c in range(4)) for ws in wx])
    out = bytearray(nw * nh * 4)
    o = 0
    for ws in wy:
        for x in range(nw):
            r = g = b = a = 0.0
            for k, v in ws:
                p = tmp[k][x]
                r, g, b, a = r + p[0] * v, g + p[1] * v, b + p[2] * v, a + p[3] * v
            if a > 0.5:
                out[o] = min(255, max(0, int(r / a + .5)))
                out[o + 1] = min(255, max(0, int(g / a + .5)))
                out[o + 2] = min(255, max(0, int(b / a + .5)))
                out[o + 3] = min(255, int(a + .5))
            o += 4
    return nw, nh, bytes(out)


_SHARE = [(bytes(v * f // 32 for v in range(256)), bytes(-(-v * (32 - f) // 32) for v in range(256))) for f in range(33)]


def _rows(w: int, h: int, px: bytes, nh: int) -> bytes:
    """Another height: every new row is a mix of the two old ones around it."""
    n = w * 4
    rows, out = [px[y * n:(y + 1) * n] for y in range(h)], []
    for y in range(nh):
        c = max(0.0, min(h - 1.0, (y + .5) * h / nh - .5))
        a = int(c)
        f = round((1 - (c - a)) * 32)
        if f == 32 or a + 1 >= h:
            out.append(rows[a])
            continue
        ta, tb = _SHARE[f]
        out.append((int.from_bytes(rows[a].translate(ta), "little") + int.from_bytes(rows[a + 1].translate(tb), "little")).to_bytes(n, "little"))
    return b"".join(out)


def _flip(w: int, h: int, px: bytes) -> bytes:
    import array
    a = array.array("I", px)
    out = array.array("I")
    for x in range(w):
        out.extend(a[x::w])
    return out.tobytes()


def quick(w: int, h: int, px: bytes, nw: int, nh: int) -> tuple[int, int, bytes]:
    """Any size for big pictures without transparency, much faster than smooth()."""
    while h >= 2 * nh:                                       # halves first, or lines between the picked rows would be lost
        px, h = _rows(w, h - h % 2, px[:w * (h - h % 2) * 4], h // 2), h // 2
    px = _rows(w, h, px, nh)
    px, w, h = _flip(w, nh, px), nh, w                       # now the columns are rows
    while h >= 2 * nw:
        px, h = _rows(w, h - h % 2, px[:w * (h - h % 2) * 4], h // 2), h // 2
    px = _rows(w, h, px, nw)
    return nw, nh, _flip(w, nw, px)


_CLEAR = bytes(max(0, min(255, (v - 255) // 2)) for v in range(255 * 5))


def finer(w: int, h: int, px: bytes) -> tuple[int, int, bytes]:
    """Twice as large in both directions, with clear edges: for pictures that look blurred when seen from near."""
    see = px[3::4]
    solid = bytearray(px)
    solid[3::4] = b"\xff" * (w * h)                          # the colour under see-through places counts too: the game mixes it into the edges
    nw, nh, big = smooth(w, h, bytes(solid), w * 2, h * 2)
    if see.count(255) != w * h:
        cover = bytearray(b"\xff" * (w * h * 4))
        for i in range(3):
            cover[i::4] = see
        big = bytearray(big)
        big[3::4] = smooth(w, h, bytes(cover), nw, nh)[2][::4]
        big = bytes(big)
    _, _, soft = quick(*quick(nw, nh, big, w, h), nw, nh)
    out = bytearray(_CLEAR[3 * a - b + 255] for a, b in zip(big, soft))         # what differs from its surroundings, half as much again
    out[3::4] = big[3::4]
    return nw, nh, bytes(out)


def outline(w: int, h: int, px: bytes, color=(20, 14, 10)) -> tuple[int, int, bytes]:
    """A thin line around what is drawn, as most icons of the game have it (the picture grows by one pixel each side)."""
    W, H = w + 2, h + 2
    out = bytearray(W * H * 4)
    solid = {(x, y) for y in range(h) for x in range(w) if px[(y * w + x) * 4 + 3] > 96}
    for x, y in solid:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in solid:
                d = ((y + 1 + dy) * W + x + 1 + dx) * 4
                out[d:d + 4] = bytes((*color, 255))
    put(out, W, H, (w, h, px), 1, 1)
    return W, H, bytes(out)


def shadow(w: int, h: int, px: bytes, strength: int = 110) -> tuple[int, int, bytes]:
    """The same picture as a dark half transparent spot."""
    return w, h, b"".join(b"\0\0\0" + bytes([px[i + 3] * strength // 255]) for i in range(0, w * h * 4, 4))


def make_icon(pic, size: int = 36, percent: float = 88, back=None, color=None, border: int = 0, line: bool = True,
              dark: bool = True) -> tuple[int, int, bytes]:
    """An icon out of any picture: back = a picture laid under it (stretched), color = one colour under it, border = how many
    pixels of the edge of `back` stay on top as a frame, line = thin outline, dark = shadow."""
    base = bytearray(size * size * 4)
    if color:
        base[:] = bytes((*color, 255)) * (size * size)
    under = smooth(*back, size, size) if back else None
    if under:
        put(base, size, size, under, 0, 0)
    w, h, px = trim(*pic)
    if w:
        room = max(1, size * percent / 100 - (2 if line else 0))
        k = room / max(w, h)
        w, h, px = smooth(w, h, px, max(1, round(w * k)), max(1, round(h * k)))
        if line:
            w, h, px = outline(w, h, px)
        x, y = (size - w) // 2, (size - h) // 2
        if dark:
            put(base, size, size, shadow(w, h, px), x + 2, y + 2)
        put(base, size, size, (w, h, px), x, y)
    if under and border > 0:
        for y in range(size):
            for x in range(size):
                if min(x, y, size - 1 - x, size - 1 - y) < border:
                    i = (y * size + x) * 4
                    if under[2][i + 3]:
                        base[i:i + 4] = under[2][i:i + 4]
    return size, size, bytes(base)


# ---------------------------------------------------------------- pictures that look alike
def look_of(w: int, h: int, px: bytes, n: int = 6) -> tuple | None:
    """A short description of a picture: colours and transparency on an n x n grid, without the empty edges."""
    w, h, px = trim(w, h, px)
    if not w:
        return None
    small = zlibnos.resize(w, h, px, n, n) if w >= n and h >= n else smooth(w, h, px, n, n)[2]
    return tuple(small[i + c] * small[i + 3] // 255 if c < 3 else small[i + 3] for i in range(0, n * n * 4, 4) for c in range(4))


def distance(a: tuple, b: tuple) -> float:
    """0 = the same, about 100 = nothing in common."""
    return (sum((x - y) ** 2 for x, y in zip(a, b)) / len(a)) ** .5 / 2.55


# ---------------------------------------------------------------- packs of icons
def write_pack(path: str, pictures, info: dict) -> int:
    """pictures: [(number, name, (w, h, rgba))]. A zip with <number>.png files and icons.json."""
    rows = []
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for num, name, pic in pictures:
            z.writestr(f"{num}.png", zlibnos.png(*pic))
            rows.append({"number": num, "name": name, "size": [pic[0], pic[1]]})
        z.writestr("icons.json", json.dumps({"kind": "nostale-icons", "version": 1, **info, "icons": rows},
                                            ensure_ascii=False, indent=1))
    return len(rows)


def read_pack(path: str) -> tuple[dict, dict[int, tuple[int, int, bytes]]]:
    """(info with its icons list, {number: picture}).  Also takes any zip with PNG files named by number."""
    out, total = {}, 0
    with zipfile.ZipFile(path) as z:
        info = {}
        for i in z.infolist():
            base = i.filename.rsplit("/", 1)[-1]
            total += i.file_size
            if total > 200 << 20 or i.file_size > 20 << 20:
                raise ValueError("this file is too big for a pack of icons")
            if base == "icons.json":
                info = json.loads(z.read(i).decode("utf-8-sig"))
            m = re.match(r"(\d+)(?:\D.*)?\.png$", base, re.I)
            if m:
                out[int(m[1])] = zlibnos.read_png(io.BytesIO(z.read(i)).getvalue())
    if not isinstance(info, dict):
        info = {}
    info.setdefault("icons", [{"number": n, "name": ""} for n in sorted(out)])
    return info, out


def safe_name(text: str, limit: int = 60) -> str:
    """A name of an item as a file name that every system takes."""
    return re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\x00-\x1f^]', " ", text)).strip(" .")[:limit].strip(" .")
