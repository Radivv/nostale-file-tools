"""New looks of monsters (a recoloured copy under a new number), sheets of frames, the point frames stand on, and which
monsters are pets or partners.  Written from scratch for this project."""
from __future__ import annotations

import struct

from . import gamedata, gif, pixels, sprites, zlibnos
from .datedit import DatFile


def write_index(old: bytes, entries: list[dict]) -> bytes:
    """The bytes of NSmnData / NSpnData for a list of entries (see sprites.read_index); the game keeps them sorted."""
    out = bytearray(old[:0x1D])
    struct.pack_into("<i", out, 0x19, len(entries))
    for e in sorted(entries, key=lambda e: e["id"]):
        out += struct.pack("<4i", e["id"], e["base"], e["remap"], e["anim"])
        for cells in e["layers"]:
            out.append(len(cells))
            for sel, key in cells:
                out += struct.pack("<Hi", sel, key)
    return bytes(out)


def looks_of_skin(entries: list[dict], skin: int) -> list[dict]:
    return [e for e in entries if e["id"] >> 16 == skin]


def sprite_numbers(entries: list[dict]) -> list[int]:
    """Every sprite these looks use, once."""
    return sorted({k for e in entries for k in [e["base"]] + e["keys"] if k >= 0})


def free_sprites(entries: list[dict], held: set[int], files: set[int], n: int) -> list[int]:
    """n unused sprite numbers that belong into archives which exist. files = numbers of the archives (0x0B ...);
    a sprite lives in archive (number // 2048) % 32."""
    used = set(sprite_numbers(entries)) | held
    top = max(used, default=0)
    out = []
    for i in list(range(top + 1, (top // sprites.PER_FILE + 2) * sprites.PER_FILE)) + list(range(top, 0, -1)):
        if len(out) >= n:
            break
        if i not in used and (i // sprites.PER_FILE) % 32 in files:
            out.append(i)
    if len(out) < n:
        raise ValueError("there are not enough free sprite numbers in the game files")
    return sorted(out)


def copy_skin(entries: list[dict], skin: int, new_skin: int, numbers: dict[int, int]) -> list[dict]:
    """The looks of a skin again under another skin number; numbers = {old sprite: new sprite} (others stay shared)."""
    swap = (lambda k: numbers.get(k, k))
    out = []
    for e in looks_of_skin(entries, skin):
        layers = [[(sel, swap(k)) for sel, k in cells] for cells in e["layers"]]
        out.append({"id": new_skin << 16 | e["id"] & 0xFFFF, "base": swap(e["base"]), "remap": e["remap"], "anim": e["anim"],
                    "layers": layers, "keys": [k for cells in layers for _, k in cells]})
    return out


def recolor_frames(data: bytes, hue: float, saturation: float, brightness: float) -> bytes:
    return zlibnos.encode_frames([(w, h, x, y, pixels.recolor(px, hue, saturation, brightness) if w and h else px)
                                  for w, h, x, y, px in zlibnos.frames(data)])


# ---------------------------------------------------------------- sheets of frames
def split_sheet(w: int, h: int, px: bytes, cols: int, rows: int) -> list[tuple[int, int, bytes]]:
    """The cells of a picture with cols x rows frames, row by row; empty cells at the end are left out."""
    cw, ch = w // cols, h // rows
    if not cw or not ch:
        raise ValueError("the picture is too small for that many frames")
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append((cw, ch, b"".join(px[((r * ch + y) * w + c * cw) * 4:((r * ch + y) * w + (c + 1) * cw) * 4]
                                         for y in range(ch))))
    while len(out) > 1 and not any(out[-1][2][3::4]):
        out.pop()
    return out


def frames_from_cells(cells, foot_x: int, foot_y: int, origin: tuple[int, int] | None = None) -> list[tuple[int, int, int, int, bytes]]:
    """Cells of one size -> frames without their empty edges, all standing on the same point of the cell
    (its middle at the bottom of the lowest drawn pixel, or `origin` when that is known)."""
    from . import pictools
    boxes = []
    low = 0
    for w, h, px in cells:
        a = px[3::4]
        ys = [y for y in range(h) if any(a[y * w:(y + 1) * w])]
        xs = [x for x in range(w) if any(a[x::w])]
        boxes.append((xs[0], ys[0], xs[-1] + 1, ys[-1] + 1) if ys else None)
        if ys:
            low = max(low, ys[-1] + 1)
    out = []
    for (w, h, px), b in zip(cells, boxes):
        if not b:
            out.append((0, 0, 0, 0, b""))
            continue
        cw, ch, p = pictools.cut(w, h, px, *b)
        if origin:
            out.append((cw, ch, origin[0] - b[0], origin[1] - b[1], p))
        else:
            out.append((cw, ch, w // 2 - b[0] - foot_x, low - b[1] - foot_y, p))
    return out


def shift_frames(data: bytes, moves: dict[int, tuple[int, int]]) -> bytes:
    """Move frames on the screen: {frame number: (right, down)}; -1 = every frame."""
    out = []
    for i, (w, h, x, y, px) in enumerate(zlibnos.frames(data)):
        dx, dy = moves.get(-1, (0, 0))
        ax, ay = moves.get(i, (0, 0))
        out.append((w, h, x - dx - ax, y - dy - ay, px))       # x, y = where the standing point is inside the frame
    return zlibnos.encode_frames(out)


def look_gif(looks, look: int, scale: int = 2, delay: int = 140) -> bytes | None:
    w, h, pics = zlibnos.compose(looks.frames(look))
    if not pics:
        return None
    order = [i for i in looks.order(look)[0] if i < len(pics)] or list(range(len(pics)))
    return gif.encode(w, h, [pics[i] for i in order], delay, scale)


# ---------------------------------------------------------------- pets and partners
def companions(dat: DatFile) -> list[tuple[int, str, int]]:
    """[(monster number, "pet" | "partner", stars)] - pets carry a star rating; partners are people with growth numbers."""
    out = []
    for v in dat.vnums():
        rec = dat.record(v)
        grow = [gamedata.num(rec, "PETINFO", c) for c in range(2, 7)]
        if 1 <= grow[4] <= 5:
            out.append((v, "pet", grow[4]))
        elif gamedata.num(rec, "RACE", 3) == 0 and gamedata.num(rec, "RACE", 2) in (2, 3) \
                and gamedata.num(rec, "SETTING", 4) == -1 and all(1 <= g <= 20 for g in grow[:3]):
            out.append((v, "partner", 0))
    return out
