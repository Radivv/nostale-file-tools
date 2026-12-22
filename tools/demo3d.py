"""Builds docs/demo/map3d.html: the 3D map page of the program with a small world made only for the demo.
Every model, picture and creature here is drawn by this script; nothing comes from the game.

    python tools/demo3d.py            (needs numpy and Pillow)
"""
from __future__ import annotations

import base64
import io
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from nostale_tools import gif, i18n, i18n_de, i18n_fr, map3d, maps, modelmake, models, sprites  # noqa: E402
from nostale_tools.map3d_page import PAGE, WORDS  # noqa: E402

RND = random.Random(7)
NP = np.random.default_rng(7)
TEX: dict[int, bytes] = {}
MODEL: dict[int, tuple[bytes, str]] = {}


# ---------------------------------------------------------------- pictures
def noise(n: int, cell: int) -> np.ndarray:
    """Soft noise that repeats at its edges, 0 to 1."""
    k = n // cell
    g = NP.random((k, k))
    g = np.pad(g, ((0, 1), (0, 1)), mode="wrap")
    t = np.arange(n) / cell
    i, f = t.astype(int), t % 1
    f = f * f * (3 - 2 * f)
    a = g[np.ix_(i, i)] * (1 - f) + g[np.ix_(i, i + 1)] * f
    b = g[np.ix_(i + 1, i)] * (1 - f) + g[np.ix_(i + 1, i + 1)] * f
    return a * (1 - f[:, None]) + b * f[:, None]


def cloth(base, spread: float, cells=(32, 16, 4), n: int = 128) -> np.ndarray:
    v = sum(noise(n, c) / (i + 1) for i, c in enumerate(cells))
    v = (v - v.min()) / (v.max() - v.min()) - .5
    return np.clip(np.array(base)[None, None, :] * (1 + v[:, :, None] * spread), 0, 255)


def keep(num: int, img, colors: int = 48) -> int:
    im = img if isinstance(img, Image.Image) else Image.fromarray(img.astype("uint8"))
    out = io.BytesIO()
    if im.mode == "RGBA":
        im.save(out, "PNG", optimize=True)
    else:
        im.quantize(colors, dither=Image.Dither.NONE).save(out, "PNG", optimize=True)
    TEX[num] = out.getvalue()
    return num


def pictures() -> None:
    grass = Image.fromarray(cloth((116, 158, 74), .34).astype("uint8"))
    d = ImageDraw.Draw(grass)
    for _ in range(260):
        x, y = RND.randrange(128), RND.randrange(124)
        d.line((x, y + 3, x + RND.randint(-1, 1), y), fill=RND.choice([(138, 182, 88), (92, 134, 60), (152, 192, 98)]))
    keep(1, grass)
    path = Image.fromarray(cloth((196, 166, 116), .22).astype("uint8"))
    d = ImageDraw.Draw(path)
    for _ in range(60):
        x, y, r = RND.randrange(126), RND.randrange(126), RND.choice((1, 1, 2))
        d.ellipse((x, y, x + r, y + r), fill=RND.choice([(170, 140, 98), (214, 188, 142), (156, 134, 104)]))
    keep(2, path)
    w = cloth((78, 150, 178), .22, (32, 16))
    w += (np.abs(noise(128, 16) - .5) < .035)[:, :, None] * 46
    keep(3, np.clip(w, 0, 255))
    wood = np.zeros((128, 128, 3))
    for i in range(8):
        wood[:, i * 16:i * 16 + 16] = np.array((150, 104, 64)) * RND.uniform(.86, 1.12)
    wood *= .9 + .22 * np.repeat(noise(128, 8)[:, :1], 128, 1)[..., None] + .1 * noise(128, 4)[..., None]
    wood[:, ::16] *= .55
    keep(4, np.clip(wood, 0, 255))
    keep(5, cloth((112, 80, 54), .5, (16, 8, 4), 64))
    for num, col in ((6, (84, 140, 66)), (7, (232, 146, 170)), (8, (214, 142, 58))):
        leaf = Image.fromarray(cloth(col, .45, (16, 8)).astype("uint8"))
        d = ImageDraw.Draw(leaf)
        for _ in range(420):
            x, y, r = RND.randrange(128), RND.randrange(128), RND.randint(2, 5)
            f = RND.uniform(.74, 1.25)
            d.ellipse((x, y, x + r, y + r), fill=tuple(min(255, int(c * f)) for c in col))
        keep(num, leaf)
    stone = Image.fromarray(cloth((142, 144, 150), .35).astype("uint8"))
    keep(9, stone)
    brick = Image.fromarray(cloth((158, 152, 144), .2).astype("uint8"))
    d = ImageDraw.Draw(brick)
    for r in range(8):
        d.line((0, r * 16, 128, r * 16), fill=(104, 98, 94), width=2)
        for c in range(4):
            x = c * 32 + (r % 2) * 16
            d.line((x, r * 16, x, r * 16 + 16), fill=(104, 98, 94), width=2)
    keep(10, brick)
    for num, col in ((11, (186, 82, 62)), (12, (74, 112, 150))):
        roof = Image.new("RGB", (128, 128), tuple(int(c * .55) for c in col))
        d = ImageDraw.Draw(roof)
        for r in range(9):
            for c in range(-1, 9):
                x, f = c * 16 + (r % 2) * 8, RND.uniform(.86, 1.14)
                d.rounded_rectangle((x + 1, r * 16 - 8, x + 14, r * 16 + 13), 5, fill=tuple(min(255, int(v * f)) for v in col))
        keep(num, roof)
    wall = Image.fromarray(cloth((232, 218, 186), .1, (32, 8)).astype("uint8"))
    d = ImageDraw.Draw(wall)
    for box in ((0, 0, 128, 8), (0, 120, 128, 128), (0, 0, 8, 128), (120, 0, 128, 128)):
        d.rectangle(box, fill=(122, 82, 52))
    d.rectangle((40, 34, 88, 82), fill=(104, 70, 46))
    d.rectangle((45, 39, 83, 77), fill=(142, 196, 214))
    d.polygon([(45, 77), (45, 62), (68, 39), (80, 39)], fill=(176, 220, 232))
    d.line((64, 39, 64, 77), fill=(104, 70, 46), width=4)
    d.line((45, 58, 83, 58), fill=(104, 70, 46), width=4)
    keep(13, wall)
    door = wall.copy()
    d = ImageDraw.Draw(door)
    d.rectangle((9, 9, 119, 119), fill=(232, 218, 186))
    d.rounded_rectangle((38, 36, 90, 134), 22, fill=(92, 60, 40))
    d.rounded_rectangle((43, 41, 85, 134), 18, fill=(150, 98, 60))
    for x in (57, 71):
        d.line((x, 44, x, 128), fill=(112, 72, 44), width=2)
    d.ellipse((75, 84, 81, 90), fill=(232, 196, 96))
    keep(14, door)
    glow = Image.new("RGBA", (64, 64))
    y, x = np.mgrid[0:64, 0:64]
    r = np.hypot(x - 31.5, y - 31.5) / 31.5
    a = np.clip(1 - r, 0, 1) ** 1.6
    keep(15, Image.fromarray(np.dstack([np.full((64, 64), 255), 200 + 40 * a, 110 + 80 * a, a * 255]).astype("uint8"), "RGBA"))
    glow.close()
    flower = Image.new("RGBA", (64, 64), (88, 136, 60, 0))
    d = ImageDraw.Draw(flower)
    for cx, col in ((14, (236, 92, 104)), (33, (250, 208, 82)), (51, (166, 122, 224))):
        cy = 16 + (cx % 5) * 3
        d.line((cx, cy, 32 + (cx - 32) // 3, 63), fill=(74, 124, 56), width=3)
        for k in range(5):
            px, py = cx + 7 * math.cos(k * 1.2566), cy + 7 * math.sin(k * 1.2566)
            d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=col)
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 238, 170))
    for k in range(9):
        d.line((32, 63, 8 + k * 6, 38 + (k % 3) * 5), fill=(96, 150, 66), width=3)
    keep(16, flower)


# ---------------------------------------------------------------- shapes
class Shape:
    def __init__(self):
        self.mesh = modelmake.Mesh()

    def tri(self, tex, *corners):
        self.mesh.tris.append((str(tex), tuple((tuple(map(float, p)), (float(u), float(v)), None) for p, (u, v) in corners)))

    def quad(self, tex, a, b, c, d, u=1.0, v=1.0):
        """a, b along the bottom, c, d along the top (c above b)."""
        self.tri(tex, (a, (0, v)), (b, (u, v)), (c, (u, 0)))
        self.tri(tex, (a, (0, v)), (c, (u, 0)), (d, (0, 0)))

    def box(self, tex, x0, y0, z0, x1, y1, z1, k=1.0, top=None):
        w, h, d = x1 - x0, y1 - y0, z1 - z0
        self.quad(tex, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), w * k, h * k)
        self.quad(tex, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), w * k, h * k)
        self.quad(tex, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), d * k, h * k)
        self.quad(tex, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), d * k, h * k)
        self.quad(top or tex, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), w * k, d * k)

    def tube(self, tex, y0, r0, y1, r1, n=8, cx=0.0, cz=0.0, k=1.0, cap=False):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = [(cx + r * math.cos(t), y, cz + r * math.sin(t)) for y, r, t in ((y0, r0, b), (y0, r0, a), (y1, r1, a), (y1, r1, b))]
            self.quad(tex, *p, k, (y1 - y0) * k)
            if cap:
                self.tri(tex, (p[3], (.5 + .5 * math.cos(b), .5 + .5 * math.sin(b))),
                         (p[2], (.5 + .5 * math.cos(a), .5 + .5 * math.sin(a))), ((cx, y1, cz), (.5, .5)))

    def ball(self, tex, cx, cy, cz, r, squash=.86, rough=.14, n=9, m=6, k=2.0):
        """A lumpy ball: tree tops and rocks."""
        pts = {}
        for j in range(m + 1):
            for i in range(n):
                q = 1 + RND.uniform(-rough, rough) if 0 < j < m else 1
                t, f = math.pi * j / m, 2 * math.pi * i / n
                pts[i, j] = (cx + r * q * math.sin(t) * math.cos(f), cy + r * q * squash * math.cos(t),
                             cz + r * q * math.sin(t) * math.sin(f))
        for j in range(m):
            for i in range(n):
                a, b, c, d = pts[(i + 1) % n, j + 1], pts[i, j + 1], pts[i, j], pts[(i + 1) % n, j]
                uv = [(k * (i + 1) / n, k * (j + 1) / m), (k * i / n, k * (j + 1) / m), (k * i / n, k * j / m), (k * (i + 1) / n, k * j / m)]
                if j < m - 1:
                    self.tri(tex, (a, uv[0]), (b, uv[1]), (c, uv[2]))
                if j:
                    self.tri(tex, (a, uv[0]), (c, uv[2]), (d, uv[3]))

    def save(self, num: int, shape: str | None = None) -> int:
        data = modelmake.build(self.mesh, {str(t): t for t in TEX})
        MODEL[num] = (data, shape or models.shape_of(models.Model(data)))
        return num


GRASS, WATER, PATH, HOUSE, HOUSE2, TREE, PINK, FIR, ROCK, ROCK2, FENCE, WELL, LAMP, GLOW, FLOWER, BRIDGE, CRATE, SIGN, GRASS2, PATH2 = range(101, 121)


def things() -> None:
    for num, roof in ((HOUSE, 11), (HOUSE2, 12)):
        s = Shape()
        x, z, h, top = 3.2, 2.6, 3.4, 6.2
        s.box(10, -x - .15, -1.2, -z - .15, x + .15, .35, z + .15, .4)
        for a, b, t, u in (((-x, z), (x, z), 0, 2), ((x, -z), (-x, -z), 13, 2), ((x, z), (x, -z), 13, 1), ((-x, -z), (-x, z), 13, 1)):
            if t:
                s.quad(t, (a[0], .3, a[1]), (b[0], .3, b[1]), (b[0], h, b[1]), (a[0], h, a[1]), u, 1)
            else:
                s.quad(14, (-x, .3, z), (0, .3, z), (0, h, z), (-x, h, z))
                s.quad(13, (0, .3, z), (x, .3, z), (x, h, z), (0, h, z))
        for sx in (-x, x):
            s.tri(4, ((sx, h, -z), (0, 0)), ((sx, h, z), (2, 0)), ((sx, top - .25, 0), (1, 1)))
        for sz in (-1, 1):
            s.quad(roof, (-x - .6, h - .5, sz * (z + .7)), (x + .6, h - .5, sz * (z + .7)), (x + .6, top, 0), (-x - .6, top, 0), 3, 2)
        s.box(10, 1.4, 4.2, -1.5, 2.3, 7.1, -.6, .5)
        s.save(num, "large")
    for num, leaf in ((TREE, 6), (PINK, 7)):
        s = Shape()
        s.tube(5, -.6, .52, 2.6, .3, 7, k=1)
        s.ball(leaf, 0, 4.2, 0, 2.1)
        s.ball(leaf, 1.25, 3.4, .5, 1.25)
        s.ball(leaf, -1.1, 3.6, -.7, 1.35)
        s.save(num, "tall")
    s = Shape()
    s.tube(5, -.6, .4, 1.4, .3, 7)
    for y, r in ((1.1, 2.0), (2.5, 1.55), (3.8, 1.05)):
        s.tube(6, y, r, y + 2.0, .05, 9, k=1.5)
    s.save(FIR, "tall")
    for num, r in ((ROCK, 1.5), (ROCK2, .7)):
        s = Shape()
        s.ball(9, 0, r * .3, 0, r, .75, .28, 7, 5, 1)
        s.save(num, "large" if r > 1 else "small")
    s = Shape()
    for x in (-1.5, 0, 1.5):
        s.box(4, x - .11, -.5, -.11, x + .11, 1.15, .11, .5)
    for y in (.35, .8):
        s.box(4, -1.7, y, -.05, 1.7, y + .16, .05, .5)
    s.save(FENCE, "small")
    s = Shape()
    s.tube(10, -.5, 1.15, .95, 1.15, 12, k=.6)
    s.tube(10, -.5, .85, .95, .85, 12, k=.6)
    for i in range(12):
        a, b = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        s.quad(9, *[(r * math.cos(t), .95, r * math.sin(t)) for r, t in ((1.15, b), (1.15, a), (.85, a), (.85, b))], .4, .2)
    s.tube(3, .3, .85, .42, .02, 12)
    for x in (-1, 1):
        s.box(4, x - .1, .6, -.1, x + .1, 2.9, .1, .5)
    for sz in (-1, 1):
        s.quad(11, (-1.5, 2.55, sz * 1.1), (1.5, 2.55, sz * 1.1), (1.5, 3.5, 0), (-1.5, 3.5, 0), 1.5, .7)
    s.save(WELL, "large")
    s = Shape()
    s.box(9, -.3, -.4, -.3, .3, .25, .3)
    s.tube(4, .2, .09, 2.7, .07, 6)
    s.box(4, -.28, 2.65, -.28, .28, 2.73, .28)
    s.tube(15, 2.73, .2, 3.15, .24, 6, k=.3)
    s.tube(12, 3.15, .4, 3.5, .04, 6)
    s.save(LAMP, "tall")
    s = Shape()
    for a, b in (((-1, 0), (1, 0)), ((0, -1), (0, 1))):
        s.quad(15, (a[0], -1, a[1]), (b[0], -1, b[1]), (b[0], 1, b[1]), (a[0], 1, a[1]))
    s.save(GLOW, "small")
    s = Shape()
    for a in (.4, 1.45, 2.5):
        x, z = .55 * math.cos(a), .55 * math.sin(a)
        s.quad(16, (-x, 0, -z), (x, 0, z), (x, 1.05, z), (-x, 1.05, -z))
    s.save(FLOWER, "small")
    s = Shape()
    for i in range(10):
        a, b = -1 + i / 5, -1 + (i + 1) / 5
        ya, yb = (1 - a * a) * .9, (1 - b * b) * .9
        s.quad(4, (a * 4.2, ya, 1.5), (b * 4.2, yb, 1.5), (b * 4.2, yb, -1.5), (a * 4.2, ya, -1.5), .5, 1.5)
        for z in (-1.5, 1.5):
            s.quad(4, (a * 4.2, ya + .65, z), (b * 4.2, yb + .65, z), (b * 4.2, yb + .85, z), (a * 4.2, ya + .85, z), .5, .1)
            if i % 2 == 0:
                s.box(4, a * 4.2 - .09, ya - .2, z - .09, a * 4.2 + .09, ya + 1, z + .09, .5)
    s.save(BRIDGE, "large")
    s = Shape()
    s.box(4, -.55, 0, -.55, .55, 1.0, .55, .9)
    s.save(CRATE, "small")
    s = Shape()
    s.box(4, -.09, -.4, -.09, .09, 1.7, .09, .5)
    s.box(4, -.8, 1.0, .09, .8, 1.65, .17, .6)
    s.save(SIGN, "small")


# ---------------------------------------------------------------- the land
class Land:
    def __init__(self, w: float, h: float, ways, pond, seed: float):
        self.w, self.h, self.ways, self.pond, self.seed = w, h, ways, pond, seed

    def way(self, x, z) -> float:
        """How far a point is from the nearest path."""
        best = 99.0
        for line in self.ways:
            for (ax, az), (bx, bz) in zip(line, line[1:]):
                dx, dz = bx - ax, bz - az
                t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
                best = min(best, math.hypot(x - ax - dx * t, z - az - dz * t))
        return best

    def wet(self, x, z) -> float:
        cx, cz, rx, rz = self.pond
        return 1 - math.hypot((x - cx) / rx, (z - cz) / rz)

    def y(self, x, z) -> float:
        s = self.seed
        v = .55 * math.sin(x * .13 + s) * math.cos(z * .11 - s) + .28 * math.sin(x * .31 - z * .23 + s)
        edge = min(x, z, self.w - x, self.h - z)
        v += max(0, 5 - edge) ** 2 * .1
        v *= min(1, .25 + self.way(x, z) / 7)
        return v - max(0, min(1, self.wet(x, z) * 2.4 + .25)) * 2.2

    def ground(self, num: int) -> None:
        s, step = Shape(), 2.0
        nx, nz = int(self.w / step), int(self.h / step)
        p = [[(i * step, self.y(i * step, j * step), j * step) for i in range(nx + 1)] for j in range(nz + 1)]
        uv = (lambda q: (q[0] / 6, q[2] / 6))
        for j in range(nz):
            for i in range(nx):
                a, b, c, d = p[j + 1][i], p[j + 1][i + 1], p[j][i + 1], p[j][i]
                s.tri(1, (a, uv(a)), (b, uv(b)), (c, uv(c)))
                s.tri(1, (a, uv(a)), (c, uv(c)), (d, uv(d)))
        s.save(num, "flat")

    def path(self, num: int) -> None:
        s = Shape()
        for line in self.ways:
            pts = []
            for (ax, az), (bx, bz) in zip(line, line[1:]):
                n = max(1, round(math.hypot(bx - ax, bz - az) / 1.5))
                pts += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(n)]
            pts.append(line[-1])
            rows, run = [], 0.0
            for k, (x, z) in enumerate(pts):
                (px, pz), (qx, qz) = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
                ln = math.hypot(qx - px, qz - pz) or 1
                ox, oz = -(qz - pz) / ln, (qx - px) / ln
                r = 1.35 + .22 * math.sin(k * 1.7)
                run += math.hypot(x - px, z - pz)
                rows.append([((x + ox * r * f, self.top(x + ox * r * f, z + oz * r * f) + .05, z + oz * r * f), (f * .5, run / 3))
                             for f in (-1, -.5, 0, .5, 1)])
            for a, b in zip(rows, rows[1:]):
                for i in range(4):
                    s.tri(2, a[i], a[i + 1], b[i + 1])
                    s.tri(2, a[i], b[i + 1], b[i])
        s.save(num, "flat")

    def top(self, x, z) -> float:
        """Height of the triangles as they are drawn, so that a path lies on them."""
        st = 2.0
        x, z = min(max(x, 0), self.w - .01), min(max(z, 0), self.h - .01)
        i, j = int(x / st), int(z / st)
        fx, fz = x / st - i, z / st - j
        q = (lambda a, b: self.y((i + a) * st, (j + b) * st))
        if fx + (1 - fz) >= 1 and fx >= fz or fx >= fz:
            return q(0, 0) + (q(1, 0) - q(0, 0)) * fx + (q(1, 1) - q(1, 0)) * fz
        return q(0, 0) + (q(0, 1) - q(0, 0)) * fz + (q(1, 1) - q(0, 1)) * fx


class World:
    def __init__(self, num: int, name: str, land: Land):
        self.num, self.name, self.land = num, name, land
        self.rows, self.marks = [], []
        self.w, self.h = int(land.w * 2), int(land.h * 2)
        self.cells = bytearray(self.w * self.h)

    def put(self, model, x, z, deg=0.0, scale=1.0, y=None, kind=2, light=0, color=(255, 255, 255, 255)):
        a = math.radians(deg) / 2
        y = self.land.top(x, z) if y is None else y
        self.rows.append([len(self.rows) + 1, model, kind, round(x, 3), round(y, 3), round(z, 3), 0, round(math.sin(a), 5), 0,
                          round(math.cos(a), 5), round(scale, 3), *color, light])

    def block(self, x, z, r, rz=None, v=1):
        rz = rz or r
        for j in range(max(0, int((z - rz) * 2)), min(self.h, int((z + rz) * 2) + 1)):
            for i in range(max(0, int((x - r) * 2)), min(self.w, int((x + r) * 2) + 1)):
                if rz != r or math.hypot(i / 2 + .25 - x, j / 2 + .25 - z) <= r:
                    self.cells[j * self.w + i] = v

    def solid(self, model, x, z, r, **kw):
        self.put(model, x, z, **kw)
        self.block(x, z, r)

    def being(self, kind, vnum, name, x, z):
        self.marks.append([kind, x, z, name, None, "", vnum, None])

    def portal(self, x, z, to, tx, tz, name):
        self.marks.append(["portals", x, z, "→ " + name, None, "", 0, [to, int(tx * 2), int(tz * 2)]])

    def free(self, x, z, r) -> bool:
        return self.land.way(x, z) > r + 1.6 and self.land.wet(x, z) < -.25 and not any(
            math.hypot(x - q[3], z - q[5]) < r + 1.5 for q in self.rows if q[1] not in (GRASS, GRASS2, WATER, PATH, PATH2, FLOWER))

    def scatter(self, count, models_, r, block, lo, hi, edge=0.0):
        n = 0
        for _ in range(count * 40):
            x, z = RND.uniform(1.5, self.land.w - 1.5), RND.uniform(1.5, self.land.h - 1.5)
            if edge and min(x, z, self.land.w - x, self.land.h - z) > edge or not self.free(x, z, r):
                continue
            self.put(RND.choice(models_), x, z, RND.uniform(0, 360), RND.uniform(lo, hi))
            if block:
                self.block(x, z, block)
            n += 1
            if n >= count:
                break

    def finish(self):
        for j in range(self.h):
            for i in range(self.w):
                x, z = i / 2 + .25, j / 2 + .25
                if min(x, z, self.land.w - x, self.land.h - z) < 1.6 or self.land.wet(x, z) > -.06:
                    self.cells[j * self.w + i] = 1

    def lamp(self, x, z):
        self.solid(LAMP, x, z, .5)
        self.put(GLOW, x, z, 0, 1.1, self.land.top(x, z) + 2.95, 3, 1)

    def scene(self) -> dict:
        m = [[*q[:5], f"{q[0]}:{i}", *q[6:]] for i, q in enumerate(self.marks)]
        ys = [r[4] for r in self.rows]
        return {"map": self.num, "name": f"{self.name}  #{self.num}", "objects": self.rows, "marks": m, "cells": [self.w, self.h],
                "bounds": [0, min(ys) - 3, 0, self.land.w, max(ys) + 8, self.land.h], "ambient": [102] * 3, "sun": [255] * 3,
                "fogColor": [150, 178, 190], "fog": [60, 130], "shade": 0,
                "palette": [], "selected": [], "shapes": {k: v[1] for k, v in MODEL.items()}}


def village() -> World:
    land = Land(80, 60, [[(2, 31), (16, 30), (30, 33), (41, 30), (52, 30), (78, 27)], [(41, 30), (39, 18), (44, 8)],
                         [(30, 33), (26, 45), (32, 55)], [(41, 30), (47, 41), (60, 47)]], (62, 40.5, 8.5, 6.2), .4)
    land.ground(GRASS)
    land.path(PATH)
    w = World(1, "Mapletown", land)
    w.rows += [[1, GRASS, 1, 0, 0, 0, 0, 0, 0, 1, 1, 255, 255, 255, 255, 0], [2, PATH, 1, 0, 0, 0, 0, 0, 0, 1, 1, 255, 255, 255, 255, 0]]
    s = Shape()
    s.quad(3, (51, -.95, 49), (73, -.95, 49), (73, -.95, 32), (51, -.95, 32), 4, 3)
    s.save(WATER, "flat")
    w.rows.append([3, WATER, 1, 0, 0, 0, 0, 0, 0, 1, 1, 255, 255, 255, 255, 0])
    for x, z, deg, m in ((33, 23, 25, HOUSE), (49, 20.5, -28, HOUSE2), (21, 22.5, 14, HOUSE2), (19, 38.5, 160, HOUSE),
                         (37, 42, 200, HOUSE2), (62, 19, -14, HOUSE)):
        w.put(m, x, z, deg, 1.0)
        w.block(x, z, 3.7)
    w.solid(WELL, 41.6, 35.2, 1.5, deg=30)
    for x, z in ((36, 28.4), (46.5, 33), (28, 36.5), (55, 26.4), (17, 33), (41.5, 13)):
        w.lamp(x, z)
    for k in range(5):
        w.solid(FENCE, 11 + k * 3.3, 26 - k * .15, 1.2, deg=2)
        w.solid(FENCE, 57 + k * 3.3, 31.2 - k * .1, 1.2, deg=2) if k < 4 else None
    for x, z in ((36.7, 25.6), (37.7, 25.1), (45.4, 24.2), (23.3, 26.6)):
        w.solid(CRATE, x, z, .7, deg=RND.uniform(0, 90))
    w.put(SIGN, 13.5, 32.6, 20)
    w.scatter(16, [PINK, TREE], 2.4, 1.0, .9, 1.3)
    w.scatter(34, [FIR, TREE], 1.6, 1.0, .9, 1.45, 7)
    w.scatter(9, [ROCK], 1.6, 1.3, .7, 1.2, 12)
    w.scatter(16, [ROCK2], .6, .6, .6, 1.2)
    w.scatter(130, [FLOWER], -.4, 0, .7, 1.15)
    w.finish()
    w.portal(4, 30.7, 2, 52, 21, "Fir Wood")
    w.being("npcs", 901, "Mira, the merchant", 38, 27.2)
    w.being("npcs", 902, "Old Tom", 44.2, 36.4)
    for x, z in ((50, 48), (53.5, 51), (47, 52), (43, 49.5)):
        w.being("monsters", 11, "Blue Jelly", x, z)
    for x, z in ((68, 11), (71.5, 14), (73.5, 9.5)):
        w.being("monsters", 12, "Hopping Cap", x, z)
    for x, z in ((12, 12), (15.5, 9.5), (9, 16)):
        w.being("monsters", 13, "Fluffling", x, z)
    return w


def wood() -> World:
    land = Land(60, 44, [[(58, 22), (45, 21), (33, 25), (20, 20), (10, 23)], [(33, 25), (34, 36)]], (20, 32, 7, 4.6), 2.1)
    land.ground(GRASS2)
    land.path(PATH2)
    w = World(2, "Fir Wood", land)
    w.rows += [[1, GRASS2, 1, 0, 0, 0, 0, 0, 0, 1, 1, 226, 236, 220, 255, 0], [2, PATH2, 1, 0, 0, 0, 0, 0, 0, 1, 1, 230, 230, 230, 255, 0]]
    w.put(WATER, 20 - 62 * .66, 32 - 40.5 * .66, 0, .66, -.42)
    w.solid(BRIDGE, 34, 36, .1, deg=80, y=land.top(34, 36) - .1) if False else None
    w.lamp(43, 23.6)
    w.lamp(23, 22.8)
    for x, z in ((9, 19.6), (7.2, 21), (8, 25.6)):
        w.solid(CRATE, x, z, .7, deg=RND.uniform(0, 90))
    w.put(HOUSE, 12, 14.5, 18)
    w.block(12, 14.5, 3.7)
    w.scatter(78, [FIR, FIR, FIR, TREE], 1.4, .9, .9, 1.6)
    w.scatter(12, [ROCK], 1.5, 1.3, .7, 1.2)
    w.scatter(50, [FLOWER], -.4, 0, .6, 1)
    w.finish()
    w.portal(56, 21.9, 1, 7, 30.6, "Mapletown")
    w.being("npcs", 902, "Forester", 13.5, 20)
    for x, z in ((36, 33), (30, 36), (38, 38), (27.5, 28)):
        w.being("monsters", 12, "Hopping Cap", x, z)
    for x, z in ((45, 11), (49, 13.5), (41, 9)):
        w.being("monsters", 13, "Fluffling", x, z)
    return w


# ---------------------------------------------------------------- creatures, drawn at three times the size
K = 3


def sheet(w, h, count, paint) -> bytes:
    out = []
    for i in range(count):
        im = Image.new("RGBA", (w * K, h * K))
        paint(ImageDraw.Draw(im), i / count)
        a = im.getchannel("A").filter(ImageFilter.MaxFilter(2 * K + 1))            # a dark line around the figure
        line = Image.new("RGBA", im.size, (48, 34, 40, 255))
        line.putalpha(a)
        line.alpha_composite(im)
        small = line.resize((w, h), Image.Resampling.LANCZOS)
        px = np.array(small)
        px[..., 3] = np.where(px[..., 3] > 120, 255, 0)
        px[..., :3] = px[..., :3] // 10 * 10                                       # few colours: small files
        out.append(px.tobytes())
    return gif.encode(w, h, out, 95 if count > 4 else 260)


def oval(d, x, y, rx, ry, col):
    d.ellipse(((x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K), fill=col)


def poly(d, pts, col):
    d.polygon([(x * K, y * K) for x, y in pts], fill=col)


def limb(d, a, b, r, col):
    d.line((a[0] * K, a[1] * K, b[0] * K, b[1] * K), fill=col, width=int(2 * r * K))
    for x, y in (a, b):
        oval(d, x, y, r, r, col)


SKIN, HAIR = (250, 214, 180), (232, 150, 62)


def person(facing: int, walks: bool, coat=(74, 122, 190), coat2=(52, 88, 150), hair=HAIR, hat=None):
    """A small hero with a big head. facing: 0 away, 1 right, 2 to us, 5 away and right, 6 to us and right."""
    side = {0: 0, 1: 1, 2: 0, 5: .55, 6: .55}[facing]
    back = facing in (0, 5)

    def paint(d, t):
        s = math.sin(2 * math.pi * t) if walks else 0
        c = math.cos(2 * math.pi * t) if walks else 0
        by = abs(c) * 2.4 if walks else math.sin(2 * math.pi * t) * .7
        cx, foot = 42, 124
        for k in ((-1, 1) if s >= 0 else (1, -1)):                                 # the leg behind comes first
            step = s * k
            hx = cx + k * 7 * (1 - side)
            fx, fy = hx + step * 15 * side, foot - max(0, c * k) * 9 * (1 if walks else 0) - (step * 3 * (1 - side) if walks else 0)
            limb(d, (hx, 97 - by), (fx, fy - 6), 5, (236, 226, 208))
            limb(d, (fx - 1, fy - 4), (fx + 5 * side + 1, fy - 3), 5.4, (122, 74, 44))
        for k in (-1, 1):
            if (k < 0) == (not back) and side:
                limb(d, (cx + k * 6, 74 - by), (cx + k * 5 - s * k * 12, 90 - by), 4.6, coat2)
        poly(d, [(cx - 11, 66 - by), (cx + 11, 66 - by), (cx + 17, 101 - by), (cx - 17, 101 - by)], coat)
        oval(d, cx, 68 - by, 11.5, 8, coat)
        poly(d, [(cx - 14, 88 - by), (cx + 14, 88 - by), (cx + 15, 93 - by), (cx - 15, 93 - by)], (236, 196, 92))
        for k in (-1, 1):
            if not side or (k < 0) == back:
                x = cx + k * 13 * (1 - side * .6)
                hand = (x + k * 5 * (1 - side) + (s * k * 12) * side, 91 - by - s * k * 3)
                limb(d, (x, 72 - by), hand, 4.6, coat2)
                oval(d, hand[0], hand[1] + 2, 4.6, 4.6, SKIN)
        hx, hy = cx + side * 2.5, 42 - by
        oval(d, hx, hy, 25, 23, hair if back else SKIN)
        if back:
            oval(d, hx, hy + 8, 24, 20, hair)
        else:
            poly(d, [(hx - 26, hy + 3), (hx - 25, hy - 14), (hx - 8, hy - 27), (hx + 12, hy - 26), (hx + 25, hy - 13), (hx + 25, hy - 2),
                     (hx + 13 + side * 6, hy - 9), (hx + 4, hy - 3), (hx - 5 + side * 6, hy - 10), (hx - 16 + side * 6, hy - 1),
                     (hx - 20 + side * 8, hy + 10), (hx - 24, hy + 13)], hair)
            for k in (-1, 1):
                ex = hx + k * 9.5 * (1 - side * .45) + side * 11
                if side == 1 and k < 0:
                    continue
                blink = not walks and t > .9
                oval(d, ex, hy + 5, 3.4 - side * .6, .8 if blink else 5, (58, 42, 54))
                oval(d, ex + 1, hy + 3, 1.2, 1.6, (255, 255, 255))
            oval(d, hx + side * 15, hy + 14, 2.6, 1.3, (214, 112, 104))
        oval(d, hx, hy - 12, 24, 13.5, hair)
        if hat:
            poly(d, [(hx - 30, hy - 9), (hx + 30, hy - 9), (hx + 17, hy - 17), (hx - 17, hy - 17)], hat)
            oval(d, hx, hy - 20, 17, 12, hat)
    return sheet(84, 130, 8 if walks else 4, paint)


def jelly(d, t):
    q = math.sin(2 * math.pi * t)
    ry, rx = 21 + q * 2.6, 27 - q * 2
    oval(d, 34, 56 - ry, rx, ry, (92, 164, 226))
    oval(d, 34, 56 - ry * .72, rx * .93, ry * .7, (116, 188, 240))
    oval(d, 24, 56 - ry * 1.55, 6, 4, (214, 240, 255))
    for x in (26, 43):
        oval(d, x, 56 - ry, 3.2, 4.6, (40, 48, 80))
        oval(d, x + 1, 54.5 - ry, 1.1, 1.5, (255, 255, 255))
    oval(d, 34.5, 64 - ry, 4, 2, (52, 84, 140))


def cap(d, t):
    j = abs(math.sin(math.pi * t)) * 12
    q = 1.5 if j < 2 else 0
    oval(d, 34, 78 - j, 13 + q, 15 - q, (246, 230, 204))
    for x in (25, 43):
        oval(d, x, 91 - j * .8, 6, 4, (206, 176, 140))
    poly(d, [(3, 64 - j), (9, 44 - j), (24, 32 - j), (44, 32 - j), (59, 44 - j), (65, 64 - j)], (206, 74, 66))
    oval(d, 34, 62 - j, 31, 8, (206, 74, 66))
    oval(d, 34, 65 - j, 25, 4, (238, 206, 172))
    for x, y, r in ((21, 47, 5), (40, 42, 6), (53, 54, 4), (33, 56, 3)):
        oval(d, x, y - j, r, r * .8, (252, 240, 228))
    for x in (28.5, 39.5):
        oval(d, x, 76 - j, 2.4, 3.8, (58, 42, 54))


def fluff(d, t):
    b = math.sin(2 * math.pi * t) * 1.2
    limb(d, (62, 50), (76, 36 + b * 2), 7, (238, 180, 110))
    oval(d, 77, 33 + b * 2, 8, 9, (255, 246, 232))
    for x in (28, 40, 52, 60):
        limb(d, (x, 60), (x, 70), 4, (196, 132, 76))
    oval(d, 46, 52, 23, 15, (238, 180, 110))
    oval(d, 26, 40 + b, 19, 17, (246, 192, 122))
    for x in (13, 36):
        poly(d, [(x - 6, 30 + b), (x + 7, 27 + b), (x + (1 if x > 20 else -3), 8 + b)], (238, 180, 110))
        poly(d, [(x - 3, 28 + b), (x + 4, 27 + b), (x + (1 if x > 20 else -2), 15 + b)], (250, 214, 180))
    oval(d, 21, 47 + b, 10, 7, (255, 246, 232))
    oval(d, 20, 43 + b, 2.6, 2, (70, 44, 44))
    for x in (13, 30):
        oval(d, x, 38 + b, 2.5, 3.8, (58, 42, 54))
        oval(d, x + .8, 36.8 + b, 1, 1.2, (255, 255, 255))


# ---------------------------------------------------------------- everything into one page
SHIM = r"""<script>
/* The demo answers the page itself; in the program these answers come from the files of the game. */
"use strict";(()=>{const D=/*DATA*/,L=(new URLSearchParams(location.search).get('lang')||navigator.language||'en').slice(0,2),lang=D.words[L]?L:'en',w=D.words[lang];
const url=(m,b)=>`data:${m};base64,${b}`,bin=b=>Uint8Array.from(atob(b),c=>c.charCodeAt(0));window.BOOT3D={words:w.page,moods:w.moods,who:[[0,w.page.hero]]};document.documentElement.lang=lang;
for(const k in D.maps){const m=D.maps[k];m.grid=bin(m.grid);m.next=m.objects.length+1}
let map=1,rev=1,dirty=false,undo=[];const M=()=>D.maps[map],copy=v=>JSON.parse(JSON.stringify(v)),st=o=>({rev,map,dirty,...o});
const push=()=>{undo.push([map,copy(M().objects),copy(M().marks),M().grid.slice(),copy([M().ambient,M().sun,M().fogColor,M().fog])]);if(undo.length>60)undo.shift();dirty=true;rev++};
const number=()=>{const m=M();m.marks.forEach((k,i)=>k[5]=k[0]+':'+i)};const top=(m,x,y)=>!(x<0||y<0||x>=m.cells[0]||y>=m.cells[1]||m.grid[y*m.cells[0]+x]&1);
function free(m,x,y,least=0){let b=null,bd=1e9;for(let j=y-14;j<=y+14;j++)for(let i=x-14;i<=x+14;i++){const d=Math.hypot(i-x,j-y);if(d>=least&&d<bd&&top(m,i,j)){bd=d;b=[i,j]}}return b}
const turn=(o,deg,cx,cz)=>{const r=deg*Math.PI/360,s=Math.sin(r),c=Math.cos(r),[x,y,z,q]=o.slice(6,10);o.splice(6,4,c*x+s*z,c*y+s*q,c*z-s*x,c*q-s*y);const C=Math.cos(2*r),Q=Math.sin(2*r),dx=o[3]-cx,dz=o[5]-cz;o[3]=cx+dx*C+dz*Q;o[5]=cz-dx*Q+dz*C};
const head=o=>Math.atan2(2*(o[6]*o[8]+o[9]*o[7]),1-2*(o[7]*o[7]+o[6]*o[6]))*180/Math.PI;
const err=k=>({err:w.page[k]||k});function op(d){const m=M(),sel=m.objects.filter(o=>d.ids.includes(o[0])),op=d.op;if(op==='select')return st();
if(op==='undo'){const u=undo.pop();if(u){map=u[0];const t=M();t.objects=u[1];t.marks=u[2];t.grid=u[3];[t.ambient,t.sun,t.fogColor,t.fog]=u[4];rev++}return st({reload:1})}
if(op==='save'){dirty=false;return st({saved:1})}if(op==='goto'){if(!D.maps[d.to])return err('nobeing');map=d.to;rev++;return st({reload:1})}
if(op==='light'){const k=D.moods[d.mood];if(!k)return st();push();[m.ambient,m.sun,m.fogColor]=k;return st({light:{ambient:k[0],sun:k[1],fogColor:k[2],fog:m.fog}})}
if(op==='mark'){const k=m.marks.find(k=>k[5]===d.mark);if(!k)return err('nobeing');push();k[1]=d.x/2+.25;k[2]=d.y/2+.25;k[4]=null;return st()}
if(op==='mark_gone'){push();m.marks=m.marks.filter(k=>k[5]!==d.mark);number();return st({reload:1})}
if(op==='mark_new'){const b=D.beings.find(b=>b[0]===d.vnum);push();let n=0,g=new Set();const r=2+Math.sqrt(d.count||1)*1.5;for(let t=0;t<900&&n<(d.count||1);t++){const x=d.count>1?Math.round(d.x+(Math.random()*2-1)*r):d.x,y=d.count>1?Math.round(d.y+(Math.random()*2-1)*r):d.y;if(!top(m,x,y)&&d.count>1||g.has(x+','+y))continue;g.add(x+','+y);m.marks.push([d.npc?'npcs':'monsters',x/2+.25,y/2+.25,b[1],null,'',b[0],null]);n++}number();return st({reload:1,placed:n})}
if(op==='portal_new'){const A=D.maps[d.map1],a=free(A,d.x1,d.y1),b=free(m,d.x,d.y);if(!a||!b)return err('nobeing');push();undo.pop();const la=free(A,...a,4)||a,lb=free(m,...b,4)||b,nm=t=>'→ '+t.name.split('  #')[0];
A.marks.push(['portals',a[0]/2+.25,a[1]/2+.25,nm(m),null,'',0,[map,...lb]]);if(d.both)m.marks.push(['portals',b[0]/2+.25,b[1]/2+.25,nm(A),null,'',0,[d.map1,...la]]);for(const t of[A,m])t.marks.forEach((k,i)=>k[5]=k[0]+':'+i);return st({reload:1,placed:2})}
if(op==='cells'){push();const[W,H]=m.cells,r=d.r;for(const[cx,cy]of d.pts)for(let y=cy-r;y<=cy+r;y++)for(let x=cx-r;x<=cx+r;x++)if(x>=0&&y>=0&&x<W&&y<H&&(x-cx)**2+(y-cy)**2<=r*r+r){const i=y*W+x,v=m.grid[i];m.grid[i]=d.mode==='block'?v|1:d.mode==='walk'?v&~1:d.mode==='safe'?v|8:v&~8}return st()}
if(op==='family'||op==='around')return st({family:d.ids});if(op==='plant'){push();const l=[],c=sel.reduce((a,o)=>o[4]<a[4]?o:a);for(const[x,y,z,g]of d.spots)for(const o of sel){const n=copy(o);n[0]=m.next++;n[3]+=x-c[3];n[4]+=y-c[4];n[5]+=z-c[5];turn(n,g,x,z);m.objects.push(n);l.push(n)}return st({changed:copy(l),gone:[],added:true})}
if(op==='edit'||op==='world')return err('demoedit');if(op==='scatter'){push();const l=d.items.map(([x,y,z,g,s])=>{const o=[m.next++,d.model,2,x,y,z,0,0,0,1,s,255,255,255,255,0];turn(o,g,x,z);m.objects.push(o);return o});return st({changed:copy(l),gone:[],added:true})}
if(op==='block_under'){push();let n=0;const[W,H]=m.cells;for(const o of sel){const b=D.models[o[1]].box,t=m.shapes[o[1]],r=Math.max(.4,(t==='tall'?.22:.42)*(b[3]-b[0])*o[10]);if(t==='flat')continue;for(let y=0;y<H;y++)for(let x=0;x<W;x++)if(Math.hypot(x/2+.25-o[3],y/2+.25-o[5])<=r&&!(m.grid[y*W+x]&1)){m.grid[y*W+x]|=1;n++}}return st({reload:1,blocked:n})}
if(op==='add'){push();const o=[m.next++,d.model,2,d.x,d.y,d.z,0,0,0,1,d.scale||1,255,255,255,255,0];m.objects.push(o);return st({changed:[copy(o)],gone:[],added:true})}
if(!sel.length)return st();push();if(op==='copy'){const l=sel.map(o=>{const c=copy(o);c[0]=m.next++;c[3]+=d.dx;c[5]+=d.dz;m.objects.push(c);return c});return st({changed:copy(l),gone:[],added:true})}
if(op==='delete'){m.objects=m.objects.filter(o=>!d.ids.includes(o[0]));return st({changed:[],gone:d.ids})}
const cx=sel.reduce((s,o)=>s+o[3],0)/sel.length,cz=sel.reduce((s,o)=>s+o[5],0)/sel.length;for(const o of sel){if(op==='move'){o[3]+=d.dx;o[4]+=d.dy;o[5]+=d.dz}if((op==='turn'||op==='adjust')&&d.deg)turn(o,d.deg,cx,cz);if(op==='adjust'){if(d.dy)o[4]+=d.dy;if(d.k&&o[2]>1)o[10]*=d.k}
if(op==='set'){if('scale'in d&&o[2]>1)o[10]=d.scale;if('deg'in d)turn(o,d.deg-head(o),o[3],o[5]);o[3]=d.x??o[3];o[4]=d.y??o[4];o[5]=d.z??o[5]}}return st({changed:copy(sel),gone:[],added:false})}
const J=v=>new Response(JSON.stringify(v));window.fetch=async(n,o)=>{n=decodeURIComponent(String(n));const q=n.split('/').slice(1).join('/').toLowerCase();if(n==='rev')return J(st());if(n==='scene'){const m={...M()};delete m.grid;delete m.next;return J({...copy(m),...st()})}if(n==='cells')return new Response(M().grid.slice());
if(n==='op'){const r=op(JSON.parse(o.body));return r.err?new Response(r.err,{status:400}):J(r)}if(n.startsWith('find/'))return J(D.beings.filter(b=>!q||q==b[0]||b[1].toLowerCase().includes(q)));if(n.startsWith('maps/'))return J(Object.values(D.maps).map(m=>[m.map,m.name.split('  #')[0]]).filter(m=>!q||q==m[0]||m[1].toLowerCase().includes(q)));
if(n.startsWith('models/')){const keys=n.slice(7).split(','),meta={},parts=[];let v=0;for(const k of keys){const e=D.models[k];if(!e)continue;const b=bin(e.data);meta[k]={box:e.box,parts:e.parts.map(p=>[p[0],p[1]+v,p[2]])};v+=b.length/32;parts.push(b)}
const h=new TextEncoder().encode(JSON.stringify(meta)),pad=(4-(h.length+4)%4)%4,out=new Uint8Array(4+h.length+pad+v*32).fill(32);new DataView(out.buffer).setUint32(0,h.length+pad,true);out.set(h,4);let a=4+h.length+pad;for(const b of parts){out.set(b,a);a+=b.length}return new Response(out)}return new Response('?',{status:404})};
const src=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');Object.defineProperty(HTMLImageElement.prototype,'src',{get(){return src.get.call(this)},set(v){const[k,n]=String(v).split('?')[0].split('/');let r=v;
if(k==='tex')r=D.tex[n]?url('image/png',D.tex[n]):'data:,';else if(k==='mon')r=D.mon[n]?url('image/gif',D.mon[n]):'data:,';else if(k==='me')r=D.me[n]?url('image/gif',D.me[n]):'data:,';else if(k==='mini'){const m=D.maps[n],c=document.createElement('canvas');[c.width,c.height]=m.cells;const g=c.getContext('2d'),p=g.createImageData(...m.cells);m.grid.forEach((v,i)=>p.data.set(v&1?[34,40,46,255]:[198,182,136,255],i*4));g.putImageData(p,0,0);r=c.toDataURL()}src.set.call(this,r)}});
addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='#demo{position:absolute;left:0;right:0;bottom:0;display:flex;gap:14px;align-items:center;justify-content:center;flex-wrap:wrap;padding:9px 14px;background:#121419e6;z-index:210000;font-size:14px}#demo a{color:#d6aa4c}#demo b{font-weight:600}#toast{bottom:64px!important}#pos{bottom:52px!important}@media(max-width:760px){#w{flex-direction:column}#v{flex:none!important;height:62%}#s{width:100%!important;flex:1;border-left:0!important}#mini{width:110px!important;height:110px!important}}';document.head.append(s);
const b=document.createElement('div');b.id='demo';const t=document.createElement('span');t.textContent=w.note;b.append(t);for(const[h,x]of[['https://github.com/Radivv/nostale-file-tools/releases/latest',w.get],['./?lang='+lang,w.back]]){const a=document.createElement('a');a.href=h;a.textContent=x;b.append(a)}document.getElementById('v').append(b);
const go=setInterval(()=>{if(window.T3&&T3.S&&!T3.busy&&document.getElementById('load').style.display==='none'){clearInterval(go);T3.setWalk(true,[72,62])}},200)})})();
</script>"""

NOTES = {
    "en": ("Demo with a small world made for it. In the program you see and change the maps of your own game.", "Download the program",
           "Back to the demo", "Hero", "In the program this opens the editor of the monster."),
    "pl": ("Demo z małym światem zrobionym specjalnie do niego. W programie widzisz i zmieniasz mapy swojej gry.", "Pobierz program",
           "Wróć do demo", "Bohater", "W programie otwiera się tu edytor potwora."),
    "de": ("Demo mit einer kleinen, eigens gemachten Welt. Im Programm siehst und änderst du die Karten deines Spiels.",
           "Programm herunterladen", "Zurück zur Demo", "Held", "Im Programm öffnet sich hier der Editor des Monsters."),
    "fr": ("Démo avec un petit monde fait pour elle. Dans le programme, vous voyez et modifiez les cartes de votre jeu.",
           "Télécharger le programme", "Retour à la démo", "Héros", "Dans le programme, l'éditeur du monstre s'ouvre ici.")}


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def main() -> None:
    pictures()
    things()
    worlds = [village(), wood()]
    data: dict = {"maps": {}, "models": {}, "tex": {k: b64(v) for k, v in TEX.items()}, "words": {},
                  "moods": {k: [list(v[1]), list(v[2]), list(v[3])] for k, v in maps.MOODS.items()},
                  "beings": [[11, "Blue Jelly", 3], [12, "Hopping Cap", 8], [13, "Fluffling", 12], [901, "Mira, the merchant", 1],
                             [902, "Old Tom", 1]]}
    for w in worlds:
        data["maps"][w.num] = {**w.scene(), "grid": b64(bytes(w.cells))}
    for k, (raw, _) in MODEL.items():
        meta, verts = map3d.build_models([k], lambda _k, r=raw: models.Model(r))
        data["models"][k] = {**meta[str(k)], "data": b64(verts)}
    data["mon"] = {11: b64(sheet(68, 60, 6, jelly)), 12: b64(sheet(68, 96, 8, cap)), 13: b64(sheet(88, 76, 6, fluff)),
                   901: b64(person(2, False, (190, 92, 120), (150, 66, 96), (120, 74, 52))),
                   902: b64(person(6, False, (112, 134, 84), (84, 104, 62), (214, 214, 214), (146, 108, 66)))}
    data["me"] = {p << 8 | f: b64(person(f, p == 8)) for p in (0, 8) for f in (0, 1, 2, 5, 6)}
    for lang, table in (("en", {}), ("pl", i18n.PL), ("de", i18n_de.UI), ("fr", i18n_fr.UI)):
        note = NOTES[lang]
        data["words"][lang] = {"page": {**{k: table.get(v, v) for k, v in WORDS.items()}, "hero": note[3], "demoedit": note[4]},
                               "moods": {k: table.get(v[0], v[0]) for k, v in maps.MOODS.items()},
                               "note": note[0], "get": note[1], "back": note[2]}
    body = SHIM.replace("/*DATA*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    page = PAGE.replace("<title>3D</title>", "<title>3D map - NosTale File Tools</title><meta name=\"viewport\" content=\"width=device-width,"
                        "initial-scale=1\">" + body.replace("\\", "\\\\").replace("\\\\", "\\")).replace("/*BOOT*/null", "window.BOOT3D")
    out = os.path.join(HERE, "docs", "demo", "map3d.html")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"{out}: {len(page.encode()) // 1024} kB, {sum(len(w.rows) for w in worlds)} objects, {len(sprites.CLASSES)} classes in the program")


if __name__ == "__main__":
    main()
