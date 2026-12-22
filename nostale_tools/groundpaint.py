"""Painting another ground onto a map: a thin sheet that follows the ground below a stroke, with an uneven edge like the paths of
the game. Written from scratch for this project."""
from __future__ import annotations

import math

from . import modelmake


def _wave(x: float, z: float) -> float:
    """Between -1 and 1, the same for the same place, so that two strokes side by side fit."""
    return (math.sin(x * 1.31 + math.sin(z * .83) * 1.7) + math.sin(z * 1.73 + math.sin(x * .61) * 2.1) + math.sin((x + z) * .47)) / 3


def field(points: list[tuple[float, float]], r: float, uneven: float = .22):
    """A function that is above 0 inside the stroke."""
    seg = [(points[i], points[min(i + 1, len(points) - 1)]) for i in range(max(1, len(points) - 1))]

    def f(x: float, z: float) -> float:
        d = 1e9
        for (ax, az), (bx, bz) in seg:
            vx, vz = bx - ax, bz - az
            n = vx * vx + vz * vz
            t = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / n)) if n else 0.0
            d = min(d, math.hypot(x - ax - vx * t, z - az - vz * t))
        return r * (1 - uneven / 2 + uneven / 2 * _wave(x, z)) - d
    return f


def sheet(points: list[tuple[float, float]], r: float, height, scale: float, lift: float = .05, step: float | None = None) -> modelmake.Mesh:
    """height(x, z) -> y or None where there is no ground. scale: how often the picture repeats in one unit."""
    step = step or max(.3, min(.5, r / 8))
    x0, x1 = min(p[0] for p in points) - r, max(p[0] for p in points) + r
    z0, z1 = min(p[1] for p in points) - r, max(p[1] for p in points) + r
    while (x1 - x0) * (z1 - z0) / step ** 2 > 24000:
        step *= 1.3
    f, i0, j0 = field(points, r), math.floor(x0 / step), math.floor(z0 / step)
    nx, nz = math.ceil(x1 / step) - i0 + 1, math.ceil(z1 / step) - j0 + 1
    val = [[f((i0 + i) * step, (j0 + j) * step) for i in range(nx)] for j in range(nz)]
    seen: dict[tuple, tuple | None] = {}
    mesh = modelmake.Mesh()

    def corner(x, z):
        k = (round(x, 3), round(z, 3))
        if k not in seen:
            y = height(*k)
            seen[k] = None if y is None else ((k[0], round(y + lift, 4), k[1]), (round(k[0] * scale, 4), round(-k[1] * scale, 4)), None)
        return seen[k]
    for j in range(nz - 1):
        for i in range(nx - 1):
            c = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]             # this way round the sheet looks up
            v = [val[b][a] for a, b in c]
            if max(v) <= 0:
                continue
            poly = []
            for n in range(4):
                (a, b), (p, q), va, vb = c[n], c[(n + 1) % 4], v[n], v[(n + 1) % 4]
                if va > 0:
                    poly.append(((i0 + a) * step, (j0 + b) * step))
                if (va > 0) != (vb > 0):
                    t = va / (va - vb)
                    poly.append(((i0 + a + (p - a) * t) * step, (j0 + b + (q - b) * t) * step))
            pts = [corner(*p) for p in poly]
            if None in pts:
                continue
            for n in range(1, len(pts) - 1):
                if len({pts[0][0], pts[n][0], pts[n + 1][0]}) == 3:
                    mesh.tris.append(("ground", (pts[0], pts[n], pts[n + 1])))
    return mesh
