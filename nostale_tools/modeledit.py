"""Changing a 3D model of the game without losing its movements: every number of the file is kept and written back.
See models.py for the layout. Written from scratch for this project."""
from __future__ import annotations

import copy
import math
import struct

from . import models

_KEYS = (("pos", "<H3f"), ("quat", "<H4h"), ("scale", "<H3f"))


def _read(d: bytes, p: int, count: int) -> tuple[list[dict], int]:
    out = []
    for _ in range(count):
        o = {"pos": list(struct.unpack_from("<3f", d, p)), "quat": list(struct.unpack_from("<4h", d, p + 12)), "scale": list(struct.unpack_from("<3f", d, p + 20)), "keys": {}}
        p += 32
        for name, fmt in _KEYS:
            n = struct.unpack_from("<H", d, p)[0]
            p += 2
            o["keys"][name] = [list(struct.unpack_from(fmt, d, p + i * struct.calcsize(fmt))) for i in range(n)]
            p += n * struct.calcsize(fmt)
        n = struct.unpack_from("<H", d, p)[0]
        o["parts"] = [list(struct.unpack_from("<iBH", d, p + 2 + i * 7)) for i in range(n)]
        p += 2 + n * 7
        n = struct.unpack_from("<H", d, p)[0]
        o["children"], p = _read(d, p + 2, n)
        out.append(o)
    return out, p


def _write(objects: list[dict]) -> bytes:
    out = bytearray(struct.pack("<H", len(objects)))
    for o in objects:
        out += struct.pack("<3f4h3f", *o["pos"], *o["quat"], *o["scale"])
        for name, fmt in _KEYS:
            out += struct.pack("<H", len(o["keys"][name]))
            for k in o["keys"][name]:
                out += struct.pack(fmt, *k)
        out += struct.pack("<H", len(o["parts"]))
        for part in o["parts"]:
            out += struct.pack("<iBH", *part)
        out += _write(o["children"])
    return bytes(out)


class Edit:
    """A model as things that can be changed. to_bytes() of an untouched one gives the file back."""

    def __init__(self, data: bytes) -> None:
        self.head = data[:0x30]                              # box, sphere, distances
        self.k, n = struct.unpack_from("<fH", data, 0x30)
        p = 0x36
        self.pos, self.uv, self.normals = data[p:p + n * 12], data[p + n * 12:p + n * 16], data[p + n * 16:p + n * 19]
        p += n * 19
        count = struct.unpack_from("<H", data, p)[0]
        p += 2
        self.groups = []
        for _ in range(count):
            ni = struct.unpack_from("<H", data, p)[0]
            self.groups.append(data[p + 2:p + 2 + ni * 2])
            p += 2 + ni * 2
        count = struct.unpack_from("<H", data, p)[0]
        self.objects, p = _read(data, p + 2, count)
        self.tail = data[p:]
        self.touched = False

    def to_bytes(self) -> bytes:
        body = b"".join([struct.pack("<fH", self.k, len(self.pos) // 12), self.pos, self.uv, self.normals, struct.pack("<H", len(self.groups))]
                        + [struct.pack("<H", len(g) // 2) + g for g in self.groups] + [_write(self.objects), self.tail])
        head = self.head
        if self.touched:
            m = models.Model(head + body)
            pts = [q for o in m.objects if o["parts"] for idx in [{i for _, _, g in o["parts"] if g < len(m.groups) for i in m.groups[g]}] for j, q in enumerate(models.world_vertices(m, o)) if j in idx]
            if pts:
                lo, hi = [min(q[c] for q in pts) for c in range(3)], [max(q[c] for q in pts) for c in range(3)]
                mid = [(a + b) / 2 for a, b in zip(lo, hi)]
                head = struct.pack("<10f", *lo, *hi, *mid, max(math.dist(mid, q) for q in pts)) + head[0x28:]
        return head + body

    # ---- objects, numbered the way models.Model.objects is: a parent, then everything on it
    def flat(self) -> list[tuple[dict, list]]:
        """[(object, the list it is in)]"""
        out = []

        def walk(rows):
            for o in rows:
                out.append((o, rows))
                walk(o["children"])
        walk(self.objects)
        return out

    def move(self, i: int, dx: float, dy: float, dz: float) -> None:
        o = self.flat()[i][0]
        for v in [o["pos"]] + [k for k in o["keys"]["pos"]]:
            at = len(v) - 3
            v[at:] = [v[at] + dx, v[at + 1] + dy, v[at + 2] + dz]
        self.touched = True

    def size(self, i: int, x: float, y: float | None = None, z: float | None = None) -> None:
        """Times as large, around the point the object hangs on."""
        o, f = self.flat()[i][0], (x, x if y is None else y, x if z is None else z)
        for v in [o["scale"]] + o["keys"]["scale"]:
            at = len(v) - 3
            v[at:] = [a * b for a, b in zip(v[at:], f)]
        self.touched = True

    def turn(self, i: int, degrees: float, axis: str = "y") -> None:
        """Around an axis of the thing it hangs on (the model for most)."""
        o = self.flat()[i][0]
        a = math.radians(degrees) / 2
        q = [0.0, 0.0, 0.0, math.cos(a)]
        q["xyz".index(axis)] = math.sin(a)
        for v in [o["quat"]] + o["keys"]["quat"]:
            at = len(v) - 4
            bx, by, bz, bw = (c / 32767 for c in v[at:])
            bx, by, bz = -bx, -by, -bz                       # the file keeps the opposite turn
            ax, ay, az, aw = q
            r = (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
            v[at:] = [max(-32767, min(32767, round(c * 32767))) for c in (-r[0], -r[1], -r[2], r[3])]
        self.touched = True

    def remove(self, i: int) -> None:
        o, rows = self.flat()[i]
        if len(self.flat()) - self._count(o) < 1:
            raise ValueError("the last piece has to stay")
        rows[:] = [x for x in rows if x is not o]
        self.touched = True

    def _count(self, o: dict) -> int:
        return 1 + sum(self._count(c) for c in o["children"])

    def double(self, i: int) -> int:
        """The object once more, right after itself. -> its number"""
        o, rows = self.flat()[i]
        new = copy.deepcopy(o)
        rows.insert(next(k for k, x in enumerate(rows) if x is o) + 1, new)
        self.touched = True
        return next(k for k, (x, _) in enumerate(self.flat()) if x is new)

    def texture(self, i: int, part: int, tex: int) -> None:
        self.flat()[i][0]["parts"][part][0] = tex

    def whole(self, size: float = 1.0, degrees: float = 0.0) -> None:
        """Everything larger or turned around the upright axis through 0, 0."""
        a = math.radians(degrees)
        s, c = math.sin(a), math.cos(a)
        at = {id(o): k for k, (o, _) in enumerate(self.flat())}
        for o in self.objects:
            for v in [o["pos"]] + o["keys"]["pos"]:
                n = len(v) - 3
                x, y, z = (q * size for q in v[n:])
                v[n:] = [x * c + z * s, y, -x * s + z * c]
            if size != 1.0:
                self.size(at[id(o)], size)
            if degrees:
                self.turn(at[id(o)], degrees)
        self.touched = True

    def join(self, other: "Edit", x: float = 0.0, y: float = 0.0, z: float = 0.0, size: float = 1.0) -> list[int]:
        """All of another model in this one. -> the numbers of its outermost objects"""
        n, more = len(self.pos) // 12, len(other.pos) // 12
        if n + more > 65535 or len(self.groups) + len(other.groups) > 65535:
            raise ValueError("too many corners for one model")
        k = max(self.k, other.k) or 1.0
        fit = lambda uv, was: uv if was == k else b"".join(struct.pack("<h", max(-32767, min(32767, round(v * was / k)))) for v, in struct.iter_unpack("<h", uv))  # noqa: E731
        self.uv = fit(self.uv, self.k) + fit(other.uv, other.k)
        self.k = k
        self.pos += other.pos
        self.normals += other.normals
        at = len(self.groups)
        self.groups += [b"".join(struct.pack("<H", i + n) for i, in struct.iter_unpack("<H", g)) for g in other.groups]
        new = copy.deepcopy(other)
        if size != 1.0:
            new.whole(size)

        def shift(rows):
            for o in rows:
                for part in o["parts"]:
                    part[2] += at
                shift(o["children"])
        shift(new.objects)
        for o in new.objects:
            for v in [o["pos"]] + o["keys"]["pos"]:
                e = len(v) - 3
                v[e:] = [v[e] + x, v[e + 1] + y, v[e + 2] + z]
        self.objects += new.objects
        self.touched = True
        ids = {id(o) for o in new.objects}
        return [k for k, (o, _) in enumerate(self.flat()) if id(o) in ids]

    def replace(self, was: int, tex: int) -> int:
        """Another picture everywhere it is worn. -> how many places"""
        n = 0
        for o, _ in self.flat():
            for part in o["parts"]:
                if part[0] == was:
                    part[0], n = tex, n + 1
        return n
