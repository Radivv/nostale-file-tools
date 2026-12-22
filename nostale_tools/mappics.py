"""The three pictures every map of the game has among the textures (NStpData), found by comparing them with the maps:

    0x5551D000 + map number   the minimap: the whole walk grid seen from above, always stretched to a square
    0x7FD00000 + map number   light and shadows on the ground: the box of the scene, upside down
    0x7FD20000 + map number   light on players and monsters: the same light in the turned view of the camera

A map without them has no minimap and no shadows, so a new map gets copies and this module can draw new ones.
Written from scratch for this project.
"""
from __future__ import annotations

from . import maps, zlibnos

MINIMAP, GROUND, PEOPLE = 0x5551D000, 0x7FD00000, 0x7FD20000
ALL = (MINIMAP, GROUND, PEOPLE)
SIDE = 128
GROUND_COLOR, WALL_COLOR = (196, 178, 128), (22, 20, 26)


def file_of(files: list[str], key: int) -> str | None:
    """The texture archive a number belongs in: number modulo 32 is the number of the file."""
    files = sorted(files)
    return files[key % 32] if len(files) == 32 else next(
        (f for f in files if f.upper().endswith(f"DATA{key % 32:02X}.NOS")), None)


def square(w: int, h: int, rgba: bytes, side: int = SIDE) -> bytes:
    """Any picture stretched to a small square (averaged, so thin things stay visible)."""
    if min(w, h) >= side * 2:
        return zlibnos.resize(w, h, rgba, side, side)
    return zlibnos.half(side * 2, side * 2, zlibnos.resize(w, h, rgba, side * 2, side * 2))[2]


def from_cells(cells, ground=GROUND_COLOR, wall=WALL_COLOR, side: int = SIDE) -> bytes:
    """A minimap drawn from the walk grid: light ground, dark walls, a soft rim between them."""
    w, h = cells.w, cells.h
    free = bytes(0 if v & maps.BLOCKED else 1 for v in cells.cells)
    out = bytearray()
    for y in range(h):
        for x in range(w):
            i = y * w + x
            if free[i]:
                near = sum(free[(y + dy) * w + x + dx] if 0 <= x + dx < w and 0 <= y + dy < h else 0
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                k = 0.72 + 0.07 * near + ((x * 7 + y * 13) % 5 - 2) * 0.012
                out += bytes(min(255, int(c * k)) for c in ground) + b"\xff"
            else:
                out += bytes(wall) + b"\xff"
    return square(w, h, bytes(out), side)


def on_black(rgba: bytes, side: int = SIDE) -> bytes:
    """What is see-through becomes black, as on the minimaps of the game."""
    out = bytearray(rgba)
    for i in range(3, len(out), 4):
        if out[i] != 255:
            a = out[i]
            out[i - 3], out[i - 2], out[i - 1] = out[i - 3] * a // 255, out[i - 2] * a // 255, out[i - 1] * a // 255
            out[i] = 255
    return bytes(out)


def lit(rgba: bytes, side: int, size: tuple[float, float], light, box) -> bytes:
    """Put the light picture of the ground over a drawn minimap. size: the map in world units, box: x0, z0, x1, z1
    of the scene, light: (w, h, rgba)."""
    lw, lh, lp = light
    x0, z0, x1, z1 = box
    out = bytearray(rgba)
    for y in range(side):
        v = (z1 - (y + 0.5) / side * size[1]) / ((z1 - z0) or 1)          # the light picture is upside down
        row = min(lh - 1, max(0, int(v * lh)))
        for x in range(side):
            u = ((x + 0.5) / side * size[0] - x0) / ((x1 - x0) or 1)
            q = (row * lw + min(lw - 1, max(0, int(u * lw)))) * 4
            i = (y * side + x) * 4
            for c in range(3):
                out[i + c] = min(255, out[i + c] * (lp[q + c] * 6 // 5 + 60) // 255)
    return bytes(out)


def even(rgb: tuple[int, int, int], side: int = 16) -> bytes:
    return bytes((*rgb, 255)) * (side * side)


def blur(px: bytearray, side: int, r: int) -> bytearray:
    """Box blur of one byte per pixel, rows then columns."""
    for step, line in ((1, side), (side, 1)):
        out = bytearray(len(px))
        for a in range(side):
            at = a * line
            run = [px[at + i * step] for i in range(side)]
            total = run[0] * r + sum(run[:r + 1])
            for i in range(side):
                out[at + i * step] = total // (2 * r + 1)
                total += run[min(side - 1, i + r + 1)] - run[max(0, i - r)]
        px = out
    return px


def shadows(things: list[tuple[float, float, float, float]], box, side: int = 256, dark: int = 136, soft: int = 2) -> bytes:
    """White ground with a soft shadow under every thing. things: (x0, z0, x1, z1) on the ground, box: of the scene."""
    x0, z0, x1, z1 = box
    kx, kz = side / ((x1 - x0) or 1), side / ((z1 - z0) or 1)
    px = bytearray(b"\xff" * (side * side))
    for a0, b0, a1, b1 in things:
        cx, rx = ((a0 + a1) / 2 - x0) * kx, max(1.0, (a1 - a0) / 2 * kx)
        cy, ry = (z1 - (b0 + b1) / 2) * kz, max(1.0, (b1 - b0) / 2 * kz)
        for y in range(max(0, int(cy - ry)), min(side, int(cy + ry) + 1)):
            t = 1 - ((y + 0.5 - cy) / ry) ** 2
            if t <= 0:
                continue
            half = rx * t ** 0.5
            lo, hi = max(0, int(cx - half)), min(side, int(cx + half) + 1)
            if hi > lo:
                px[y * side + lo:y * side + hi] = bytes((dark,)) * (hi - lo)
    px = blur(blur(px, side, soft), side, soft)
    return b"".join(bytes((v, v, v, 255)) for v in px)


def turn(w: int, h: int, px: bytes, quarter_turns: int) -> tuple[int, int, bytes]:
    """A picture turned clockwise with its map."""
    for _ in range(quarter_turns % 4):
        out = bytearray(len(px))
        for y in range(w):                               # row y of the new picture is column y of the old, from below
            for x in range(h):
                q = ((h - 1 - x) * w + y) * 4
                out[(y * h + x) * 4:(y * h + x) * 4 + 4] = px[q:q + 4]
        w, h, px = h, w, bytes(out)
    return w, h, px


def upside_down(w: int, h: int, px: bytes) -> bytes:
    return b"".join(px[y * w * 4:(y + 1) * w * 4] for y in range(h - 1, -1, -1))


def average(px: bytes) -> tuple[int, int, int]:
    n = len(px) // 4 or 1
    return sum(px[0::4]) // n, sum(px[1::4]) // n, sum(px[2::4]) // n
