"""Own ground for a map: hills, ponds and roads made from a few numbers, cut into square models like the ground of the
game's own maps, with a walk grid and a light picture that fit.  Written from scratch for this project.
"""
from __future__ import annotations

import math
import random

from . import maps, modelmake

TILE, STEP, REPEAT = 24.0, 2.0, 6.0          # size of one model, of one square of it, of the picture on it (world units)
WATER, BED = -0.9, 2.3                       # height of the water, depth of a pond
SUN = (-0.35, 0.85, 0.45)
KINDS = {"Grass": (112, 152, 74), "Meadow": (136, 168, 82), "Sand": (218, 194, 140), "Snow": (228, 236, 244),
         "Stone": (140, 142, 148), "Earth": (142, 106, 74), "Leaves in autumn": (176, 122, 58)}
ROAD, POND = (196, 166, 116), (72, 146, 176)
ROADS = ("None", "Across", "Crossing")


def _noise(rnd: random.Random, n: int, cell: int) -> list[float]:
    """Soft noise n x n that repeats at its edges, 0 to 1."""
    k = n // cell
    g = [[rnd.random() for _ in range(k)] for _ in range(k)]
    out = []
    ease = [(i / cell) ** 2 * (3 - 2 * i / cell) for i in range(cell)]
    for y in range(n):
        a, b, fy = g[y // cell], g[(y // cell + 1) % k], ease[y % cell]
        for x in range(n):
            i, fx = x // cell, ease[x % cell]
            j = (i + 1) % k
            t, u = a[i] + (a[j] - a[i]) * fx, b[i] + (b[j] - b[i]) * fx
            out.append(t + (u - t) * fy)
    return out


def picture(color, seed: int = 1, blades: bool = False, ripples: bool = False, n: int = 128) -> tuple[int, int, bytes]:
    """A picture for the ground that repeats without a seam."""
    rnd = random.Random(seed)
    a, b, c = _noise(rnd, n, 32), _noise(rnd, n, 16), _noise(rnd, n, 4)
    px = bytearray()
    for i in range(n * n):
        k = 0.82 + 0.16 * a[i] + 0.12 * b[i] + 0.1 * c[i]
        add = 44 if ripples and abs(b[i] - 0.5) < 0.05 else 0
        px += bytes(min(255, int(v * k) + add) for v in color) + b"\xff"
    if blades:
        for _ in range(n * 3):
            x, y, f = rnd.randrange(n), rnd.randrange(n), rnd.choice((0.82, 1.16, 1.24))
            for d in range(rnd.randint(3, 5)):
                q = ((y + d) % n * n + x) * 4
                for s in range(3):
                    px[q + s] = min(255, int(color[s] * f))
    return n, n, bytes(px)


def falloff(x: float, z: float, px: float, pz: float, r: float) -> float:
    d = ((x - px) ** 2 + (z - pz) ** 2) / (r * r)
    return (1 - d) ** 2 if d < 1 else 0.0


def reshape(how: str, points, r: float, corners: list[tuple[float, float, float]], level: float, k: float = .35) -> list[float]:
    """New heights for corners (x, y, z) of any ground after a stroke with the brush."""
    out = [c[1] for c in corners]
    cells: dict[tuple[int, int], list[int]] = {}             # squares as large as the brush, to look only at what is near
    for i, (x, _y, z) in enumerate(corners):
        cells.setdefault((int(x // r), int(z // r)), []).append(i)
    for px, pz in points:
        a, b = int(px // r), int(pz // r)
        hit = [(i, f) for u in (a - 1, a, a + 1) for v in (b - 1, b, b + 1) for i in cells.get((u, v), ())
               if (f := falloff(corners[i][0], corners[i][2], px, pz, r))]
        if not hit:
            continue
        if how in ("up", "down"):
            for i, f in hit:
                out[i] += k * f * (1 if how == "up" else -1)
        else:
            to = level if how == "level" else sum(out[i] * f for i, f in hit) / sum(f for _, f in hit)
            for i, f in hit:
                out[i] += (to - out[i]) * min(1.0, f * (1.2 if how == "level" else .35))
    return out


class Surface:
    """Triangles of some ground, to ask how high it is at a place."""

    def __init__(self, corners, triangles, size: float = 3.0, most: float = 40):
        self.c, self.size, self.near = corners, size, {}
        for t in triangles:
            xs, zs = [corners[i][0] for i in t], [corners[i][2] for i in t]
            if max(xs) - min(xs) > most or max(zs) - min(zs) > most:
                continue
            for a in range(int(min(xs) // size), int(max(xs) // size) + 1):
                for b in range(int(min(zs) // size), int(max(zs) // size) + 1):
                    self.near.setdefault((a, b), []).append(t)

    def under(self, x: float, y: float, z: float, slack: float = .05, but: tuple[int, int] = (0, 0)) -> tuple | None:
        """(height, triangle, shares of its corners) of the highest surface that is not above y. but: corners from, to that
        do not count (the model that asks)."""
        best = None
        for t in self.near.get((int(x // self.size), int(z // self.size)), ()):
            if but[0] <= t[0] < but[1]:
                continue
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (self.c[i] for i in t)
            det = (bx - ax) * (cz - az) - (cx - ax) * (bz - az)
            if abs(det) < 1e-9:
                continue
            u = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / det
            v = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / det
            if u < -.01 or v < -.01 or u + v > 1.01:
                continue
            h = ay + u * (by - ay) + v * (cy - ay)
            if h <= y + slack and (best is None or h > best[0]):
                best = h, t, (1 - u - v, u, v)
        return best


class Ground:
    def __init__(self, width: float, depth: float, hills: float = 1.0, wide: float = 16.0, edge: float = 2.5, ponds: int = 1,
                 roads: str = "Across", seed: int = 1, relief: tuple | None = None):
        self.w, self.d = float(width), float(depth)
        self.step = STEP
        while self.w * self.d / self.step ** 2 > 40000:
            self.step *= 2
        self.tile = max(TILE, self.step * 8)
        rnd = random.Random(seed)
        self.seed, self.edge, self.hills, self.relief = seed, edge, hills, relief
        self.roads = self._roads(rnd, roads)
        self.ponds = self._ponds(rnd, ponds)
        self.nx, self.nz = math.ceil(self.w / self.step), math.ceil(self.d / self.step)
        waves = [(hills * a * rnd.uniform(.7, 1.2), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), 6.28 / (wide * k), rnd.uniform(0, 3.14))
                 for a, k in ((.55, 2.4), (.4, 1.5), (.25, 1.0), (.12, .55))]
        self.h = [[self._height(min(i * self.step, self.w), min(j * self.step, self.d), waves) for i in range(self.nx + 1)]
                  for j in range(self.nz + 1)]

    # ---------------------------------------------------------------- read again from the models, and shaped by hand
    def note(self, keys: list[int]) -> dict:
        """What cannot be read from the models: goes into a small file next to the settings."""
        return {"w": self.w, "d": self.d, "step": self.step, "tile": self.tile, "roads": self.roads, "ponds": self.ponds, "keys": keys}

    @classmethod
    def again(cls, note: dict, model_of) -> "Ground | None":
        """The ground of a map as its models are now; None when they are not the ones of the note any more."""
        g = cls.__new__(cls)
        g.w, g.d, g.step, g.tile = (float(note[k]) for k in ("w", "d", "step", "tile"))
        g.roads = [[tuple(p) for p in line] for line in note["roads"]]
        g.ponds = [tuple(p) for p in note["ponds"]]
        g.nx, g.nz = math.ceil(g.w / g.step), math.ceil(g.d / g.step)
        g.h = [[None] * (g.nx + 1) for _ in range(g.nz + 1)]
        per = round(g.tile / g.step)
        corners = [(ti, tj) for tj in range(0, g.nz, per) for ti in range(0, g.nx, per)]
        for (ti, tj), key in zip(corners, note["keys"]):
            m = model_of(key)
            if m is None:
                return None
            for x, y, z in m.pos:
                i, j = math.ceil((ti * g.step + x) / g.step - .01), math.ceil((tj * g.step + z) / g.step - .01)
                if not (0 <= i <= g.nx and 0 <= j <= g.nz):
                    return None
                g.h[j][i] = y
        return None if any(v is None for row in g.h for v in row) else g

    def shape(self, how: str, points: list[tuple[float, float]], r: float, k: float = .35) -> tuple | None:
        """Raise, lower, smooth or level the ground around points. Returns the box that changed: x0, z0, x1, z1."""
        if not points:
            return None
        level = self.at(*points[0])
        x0, z0, x1, z1 = self.w, self.d, 0.0, 0.0
        for px, pz in points:
            for j in range(max(0, math.ceil((pz - r) / self.step)), min(self.nz, int((pz + r) / self.step)) + 1):
                for i in range(max(0, math.ceil((px - r) / self.step)), min(self.nx, int((px + r) / self.step)) + 1):
                    x, z = min(i * self.step, self.w), min(j * self.step, self.d)
                    f = max(0.0, 1 - ((x - px) ** 2 + (z - pz) ** 2) / (r * r)) ** 2
                    if not f:
                        continue
                    v = self.h[j][i]
                    if how in ("up", "down"):
                        v += k * f * (1 if how == "up" else -1)
                    else:
                        near = [self.h[b][a] for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1))
                                if 0 <= a <= self.nx and 0 <= b <= self.nz]
                        v += ((level if how == "level" else sum(near) / len(near)) - v) * min(1.0, f * 1.2)
                    self.h[j][i] = max(-20.0, min(60.0, v))
                    x0, z0, x1, z1 = min(x0, x), min(z0, z), max(x1, x), max(z1, z)
        return (x0, z0, x1, z1) if x1 >= x0 else None

    # ---------------------------------------------------------------- where things are
    def _roads(self, rnd, how: str) -> list[list[tuple[float, float]]]:
        def line(a, b, side):
            n = max(3, int(math.dist(a, b) / 14))
            pts = [(a[0] + (b[0] - a[0]) * i / n + (rnd.uniform(-4, 4) if side and 0 < i < n else 0),
                    a[1] + (b[1] - a[1]) * i / n + (rnd.uniform(-4, 4) if not side and 0 < i < n else 0)) for i in range(n + 1)]
            smooth = []                                      # rounded corners
            for i in range(n):
                p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n, i + 2)]
                m = max(2, int(math.dist(p1, p2)))
                for k in range(m):
                    t = k / m
                    smooth.append(tuple(.5 * (2 * p1[c] + (p2[c] - p0[c]) * t + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t * t +
                                              (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * t ** 3) for c in (0, 1)))
            return smooth + [pts[-1]]
        out = []
        if how in ("Across", "Crossing"):
            out.append(line((0.0, self.d * rnd.uniform(.4, .6)), (self.w, self.d * rnd.uniform(.4, .6)), False))
        if how == "Crossing":
            out.append(line((self.w * rnd.uniform(.4, .6), 0.0), (self.w * rnd.uniform(.4, .6), self.d), True))
        return out

    def _ponds(self, rnd, count: int) -> list[tuple[float, float, float, float]]:
        out = []
        small = min(self.w, self.d)
        for _ in range(count * 60):
            if len(out) >= count:
                break
            rx = rnd.uniform(.07, .13) * small + 2
            rz = rx * rnd.uniform(.65, 1)
            if self.w < rx * 2 + 14 or self.d < rz * 2 + 14:
                break
            x, z = rnd.uniform(rx + 6, self.w - rx - 6), rnd.uniform(rz + 6, self.d - rz - 6)
            if self.to_road(x, z) > rx + 4 and all(math.dist((x, z), (a, b)) > rx + r + 4 for a, b, r, _ in out):
                out.append((x, z, rx, rz))
        return out

    def to_road(self, x: float, z: float) -> float:
        return min((math.dist((x, z), p) for line in self.roads for p in line), default=99.0)

    def _gray(self, u: float, v: float) -> float:
        """Brightness of the height picture at a place, 0 to 1, smooth between its points."""
        w, h, px = self.relief
        a, b = min(max(u * w - .5, 0), w - 1), min(max(v * h - .5, 0), h - 1)
        i, j = int(a), int(b)
        i2, j2, fa, fb = min(i + 1, w - 1), min(j + 1, h - 1), a - i, b - j
        q = (lambda x, y: (px[(y * w + x) * 4] * 3 + px[(y * w + x) * 4 + 1] * 6 + px[(y * w + x) * 4 + 2]) / 2550)
        return (q(i, j) * (1 - fa) + q(i2, j) * fa) * (1 - fb) + (q(i, j2) * (1 - fa) + q(i2, j2) * fa) * fb

    def _height(self, x: float, z: float, waves) -> float:
        v = sum(a * math.sin(f * (x * math.cos(t) + z * math.sin(t)) + p) * math.cos(f * (z * math.cos(t) - x * math.sin(t)) + q)
                for a, p, q, f, t in waves)
        if self.relief:
            v = self.hills * self._gray(x / self.w, z / self.d)
        rim = min(x, z, self.w - x, self.d - z)
        near = min(1.0, .2 + self.to_road(x, z) / 8)
        v = v * near + max(0.0, 1 - rim / 6) ** 2 * self.edge * min(1.0, near * 1.2 - .1)
        for cx, cz, rx, rz in self.ponds:
            q = math.hypot((x - cx) / rx, (z - cz) / rz)
            if q < 1.7:                                      # the shore is level, the middle deep
                k = min(1.0, max(0.0, (1.7 - q) / .6))
                v = v * (1 - k) + k * (0.05 - BED * min(1.0, max(0.0, (1.12 - q) * 1.9)))
        return v

    def at(self, x: float, z: float) -> float:
        """Height of the triangles as they are drawn."""
        x, z = min(max(x, 0), self.w), min(max(z, 0), self.d)
        i, j = min(self.nx - 1, int(x / self.step)), min(self.nz - 1, int(z / self.step))
        x0, z0 = i * self.step, j * self.step
        fx, fz = (x - x0) / ((min(x0 + self.step, self.w) - x0) or 1), (z - z0) / ((min(z0 + self.step, self.d) - z0) or 1)
        a, b, c, d = self.h[j][i], self.h[j][i + 1], self.h[j + 1][i + 1], self.h[j + 1][i]
        return a + (b - a) * fx + (c - b) * fz if fx >= fz else a + (d - a) * fz + (c - d) * fx

    def normal(self, x: float, z: float) -> tuple[float, float, float]:
        e = self.step / 2
        dx = (self.at(x + e, z) - self.at(x - e, z)) / (min(x + e, self.w) - max(x - e, 0))
        dz = (self.at(x, z + e) - self.at(x, z - e)) / (min(z + e, self.d) - max(z - e, 0))
        n = math.sqrt(dx * dx + dz * dz + 1)
        return -dx / n, 1 / n, -dz / n

    def wet(self, x: float, z: float, deep: float = 0.0) -> bool:
        """Under the water of a pond? A hollow without a pond stays dry."""
        return self.at(x, z) < WATER + deep and any(math.hypot((x - a) / rx, (z - b) / rz) < 1.25 for a, b, rx, rz in self.ponds)

    # ---------------------------------------------------------------- models
    def pieces(self) -> list[tuple[str, modelmake.Mesh, float, float]]:
        """[(what, mesh around its own corner, x, z)] - the ground in squares, then the roads and the water."""
        out = []
        per = round(self.tile / self.step)
        for tj in range(0, self.nz, per):
            for ti in range(0, self.nx, per):
                ox, oz = ti * self.step, tj * self.step
                mesh = modelmake.Mesh()
                corner = {}
                for j in range(tj, min(tj + per, self.nz) + 1):
                    for i in range(ti, min(ti + per, self.nx) + 1):
                        x, z = min(i * self.step, self.w), min(j * self.step, self.d)
                        corner[i, j] = ((x - ox, self.h[j][i], z - oz), ((x - ox) / REPEAT, (z - oz) / REPEAT), self.normal(x, z))
                for j in range(tj, min(tj + per, self.nz)):
                    for i in range(ti, min(ti + per, self.nx)):
                        a, b, c, d = corner[i, j], corner[i + 1, j], corner[i + 1, j + 1], corner[i, j + 1]
                        mesh.tris += [("ground", (a, c, b)), ("ground", (a, d, c))]
                out.append(("ground", mesh, ox, oz))
        for line in self.roads:
            out += [("road", m, x, z) for m, x, z in self._road_pieces(line)]
        for cx, cz, rx, rz in self.ponds:
            mesh, r = modelmake.Mesh(), 1.25
            p = [((r * rx * (1 + a), WATER, r * rz * (1 + b)), (r * rx * (1 + a) / REPEAT, r * rz * (1 + b) / REPEAT), (0.0, 1.0, 0.0))
                 for a, b in [(0, 0)] + [(math.cos(k * math.pi / 12), math.sin(k * math.pi / 12)) for k in range(24)]]
            mesh.tris += [("water", (p[0], p[1 + (k + 1) % 24], p[1 + k])) for k in range(24)]
            out.append(("water", mesh, cx - r * rx, cz - r * rz))
        return out

    def over(self, x: float, z: float) -> float:
        """The highest point close by, so that a road is never cut by an edge of the ground."""
        return max(self.at(x + a, z + b) for a, b in ((0, 0), (.35, 0), (-.35, 0), (0, .35), (0, -.35)))

    def _road_pieces(self, line) -> list:
        rows, run = [], 0.0
        for k, (x, z) in enumerate(line):
            (px, pz), (qx, qz) = line[max(0, k - 1)], line[min(len(line) - 1, k + 1)]
            ln = math.hypot(qx - px, qz - pz) or 1
            ox, oz = -(qz - pz) / ln, (qx - px) / ln
            run += math.dist((x, z), (px, pz)) if k else 0
            r = 1.5 + .2 * math.sin(run * .8)
            row = []
            for f in (-1, -.5, 0, .5, 1):
                a, b = min(max(x + ox * r * f, 0), self.w), min(max(z + oz * r * f, 0), self.d)
                row.append(((a, self.over(a, b) + .06, b), (f * .5 + .5, run / 3), self.normal(a, b)))
            rows.append(row)
        out = []
        for s in range(0, len(rows) - 1, 24):                # about one square of the ground long
            part = rows[s:s + 25]
            ox, oz, ov = part[0][2][0][0], part[0][2][0][2], math.floor(part[0][0][1][1])
            mesh = modelmake.Mesh()
            part = [[((p[0] - ox, p[1], p[2] - oz), (u, v - ov), n) for p, (u, v), n in row] for row in part]
            for a, b in zip(part, part[1:]):
                for i in range(4):
                    mesh.tris += [("road", (a[i], a[i + 1], b[i + 1])), ("road", (a[i], b[i + 1], b[i]))]
            out.append((mesh, ox, oz))
        return out

    # ---------------------------------------------------------------- what belongs to it
    def stop(self, a: float, b: float) -> bool:
        return min(a, b, self.w - a, self.d - b) < 1 or self.wet(a, b, .25) or self.normal(a, b)[1] < .72

    def block(self, cells) -> int:
        """Nobody walks in deep water, up steep slopes or off the map. Everything else becomes walkable."""
        k, n = maps.CELLS_PER_UNIT, 0
        for y in range(cells.h):
            for x in range(cells.w):
                a, b = (x + .5) / k, (y + .5) / k
                stop = self.stop(a, b)
                i = y * cells.w + x
                cells.cells[i] = cells.cells[i] | maps.BLOCKED if stop else cells.cells[i] & ~maps.BLOCKED
                n += stop
        cells.changed = True
        return n

    def shade(self, x: float, z: float) -> float:
        a, b, c = self.normal(x, z)
        ln = math.sqrt(sum(v * v for v in SUN))
        return max(0.0, min(1.0, .4 + .62 * max(0.0, (a * SUN[0] + b * SUN[1] + c * SUN[2]) / ln)))

    def light(self, side: int = 128) -> bytes:
        """The light picture: like all of the game it is upside down."""
        out = bytearray()
        for y in range(side):
            for x in range(side):
                v = int(255 * self.shade((x + .5) / side * self.w, (1 - (y + .5) / side) * self.d))
                out += bytes((v, v, v, 255))
        return bytes(out)

    def view(self, side: int, ground, road=ROAD, water=POND) -> tuple[int, int, bytes]:
        """From above, for the window."""
        k = side / max(self.w, self.d)
        w, h = max(1, int(self.w * k)), max(1, int(self.d * k))
        out = bytearray()
        for y in range(h):
            for x in range(w):
                a, b = (x + .5) / k, (y + .5) / k
                v = self.at(a, b)
                pond = self.wet(a, b)
                c = water if pond else road if self.roads and self.to_road(a, b) < 1.7 else ground
                s = 1.0 if pond else self.shade(a, b) * (1.08 + max(-.2, min(.2, v * .05)))
                out += bytes(min(255, int(q * s)) for q in c) + b"\xff"
        return w, h, bytes(out)
