"""Own 3D models for the maps: reads .obj (with its .mtl and PNG pictures) and .stl files and writes them in the format of
NStgData (see models.py). Written from scratch for this project.

Limits of the game's format: 65,535 corners per model; pictures with sides that are powers of two.
"""
from __future__ import annotations

import os
import re
import struct

from . import zlibnos
from .splash import bmp_rgba

MAX_CORNERS = 65535
GOOD_CORNERS = 20000                    # larger files are made simpler down to about this
LOD = bytes.fromhex("000064001e00a000")      # what 6,297 of the 7,183 models of the game have here


class Mesh:
    """tris: [(material, ((position, uv, normal | None), x3))]; materials: {name: {"color": (r, g, b), "picture": path}}"""

    def __init__(self) -> None:
        self.tris: list[tuple] = []
        self.materials: dict[str, dict] = {}

    def box(self) -> tuple[list[float], list[float]]:
        pts = [c[0] for _, t in self.tris for c in t]
        return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


def read(path: str) -> Mesh:
    ext = os.path.splitext(path)[1].lower()
    mesh = read_stl(path) if ext == ".stl" else read_obj(path) if ext == ".obj" else None
    if mesh is None:
        raise ValueError("use an .obj or .stl file")
    if not mesh.tris:
        raise ValueError("there is no surface in this file")
    return mesh


def _mtl(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    cur = None
    folder = os.path.dirname(path)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                w = line.strip().split(None, 1)
                if len(w) < 2:
                    continue
                key, rest = w[0].lower(), w[1].strip()
                if key == "newmtl":
                    cur = out.setdefault(rest, {"color": (200, 200, 200), "picture": ""})
                elif cur is not None and key == "kd":
                    try:
                        cur["color"] = tuple(max(0, min(255, round(float(v) * 255))) for v in rest.split()[:3])
                    except ValueError:
                        pass
                elif cur is not None and key == "map_kd":
                    name = rest                                     # options like -s 1 1 1 may stand before the name
                    if name.startswith("-"):
                        name = re.sub(r"^(?:-\w+(?:\s+(?:on|off|[-\d.]+))*\s+)+", "", name)
                    for p in (os.path.join(folder, name), os.path.join(folder, re.split(r"[\\/]", name)[-1])):
                        if os.path.isfile(p):
                            cur["picture"] = p
                            break
    except OSError:
        pass
    return out


def read_obj(path: str) -> Mesh:
    mesh = Mesh()
    pos: list[tuple] = []
    uvs: list[tuple] = []
    nor: list[tuple] = []
    mat = ""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            w = line.split()
            if not w:
                continue
            if w[0] == "v":
                pos.append((float(w[1]), float(w[2]), float(w[3])))
            elif w[0] == "vt":
                uvs.append((float(w[1]), 1 - float(w[2]) if len(w) > 2 else 0.0))
            elif w[0] == "vn":
                nor.append((float(w[1]), float(w[2]), float(w[3])))
            elif w[0] == "usemtl":
                mat = line.split(None, 1)[1].strip()
            elif w[0] == "mtllib":
                mesh.materials.update(_mtl(os.path.join(os.path.dirname(path), line.split(None, 1)[1].strip())))
            elif w[0] == "f":
                corners = []
                for c in w[1:]:
                    ids = (c.split("/") + ["", ""])[:3]
                    at = [int(v) - 1 if v and int(v) > 0 else (len(lst) + int(v) if v else None)
                          for v, lst in zip(ids, (pos, uvs, nor))]
                    corners.append((pos[at[0]], uvs[at[1]] if at[1] is not None else (0.0, 0.0),
                                    nor[at[2]] if at[2] is not None else None))
                for i in range(1, len(corners) - 1):
                    mesh.tris.append((mat, (corners[0], corners[i], corners[i + 1])))
    for m, _ in mesh.tris:
        mesh.materials.setdefault(m, {"color": (200, 200, 200), "picture": ""})
    return mesh


def read_stl(path: str) -> Mesh:
    mesh = Mesh()
    mesh.materials[""] = {"color": (200, 200, 200), "picture": ""}
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else -1
    if len(data) == 84 + n * 50:
        for v in struct.iter_unpack("<12f2x", data[84:]):
            mesh.tris.append(("", tuple((v[i:i + 3], (0.0, 0.0), None) for i in (3, 6, 9))))
    else:
        pts = [tuple(map(float, m)) for m in re.findall(
            rb"vertex\s+([-+.\deE]+)\s+([-+.\deE]+)\s+([-+.\deE]+)", data)]
        for i in range(0, len(pts) - 2, 3):
            mesh.tris.append(("", tuple((p, (0.0, 0.0), None) for p in pts[i:i + 3])))
    return mesh


def place(mesh: Mesh, height: float | None = None, z_up: bool = False, stand: bool = True) -> None:
    """Turn, size and move a mesh so it stands on the ground around its middle (y is up in the game)."""
    def each(fn, turn=lambda n: n):
        mesh.tris = [(m, tuple((fn(p), uv, turn(n) if n else None) for p, uv, n in t)) for m, t in mesh.tris]
    if z_up:
        def up(p):
            return p[0], p[2], -p[1]
        each(up, up)
    lo, hi = mesh.box()
    k = height / (hi[1] - lo[1]) if height and hi[1] > lo[1] else 1.0
    dx, dy, dz = ((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2) if stand else (0.0, 0.0, 0.0)
    if k != 1 or stand:
        each(lambda p: ((p[0] - dx) * k, (p[1] - dy) * k, (p[2] - dz) * k))


def simpler(mesh: Mesh, corners: int = GOOD_CORNERS) -> int:
    """Bring a very detailed mesh down: points close together become one. Returns the points left."""
    lo, hi = mesh.box()
    size = max(h - l for h, l in zip(hi, lo)) or 1.0
    count = len({c[0] for _, t in mesh.tris for c in t})
    grid = 1024
    while count > corners and grid > 8:
        step = size / grid
        cell: dict[tuple, list] = {}
        for _, t in mesh.tris:
            for p, _uv, _n in t:
                c = cell.setdefault(tuple(int((p[k] - lo[k]) / step) for k in range(3)), [0.0, 0.0, 0.0, 0])
                for k in range(3):
                    c[k] += p[k]
                c[3] += 1
        count = len(cell)
        if count <= corners:
            mid = {k: (c[0] / c[3], c[1] / c[3], c[2] / c[3]) for k, c in cell.items()}
            out = []
            for m, t in mesh.tris:
                keys = [tuple(int((c[0][k] - lo[k]) / step) for k in range(3)) for c in t]
                if len(set(keys)) == 3:
                    out.append((m, tuple((mid[k], c[1], None) for k, c in zip(keys, t))))
            mesh.tris = out
        grid = int(grid / 1.35)
    return count


def _unit(v) -> tuple[float, float, float]:
    ln = (v[0] ** 2 + v[1] ** 2 + v[2] ** 2) ** 0.5 or 1.0
    return v[0] / ln, v[1] / ln, v[2] / ln


def build(mesh: Mesh, textures: dict[str, int], soft: bool = False) -> bytes:
    """The data of an NStgData entry. textures: {material: texture number, -1 = none}. soft: the parts carry the mark
    the game's own see-through things carry (waterfall, smoke, snow, leaves: 1; counted on its maps, 8 of 10 effects with a
    half see-through picture have it) - what it switches on is not known, new see-through things follow that majority."""
    flat: dict[tuple, list[float]] = {}            # corners without a normal: the average of the faces around them
    faces = []
    for m, t in mesh.tris:
        a, b, c = (x[0] for x in t)
        u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if n == (0, 0, 0):
            continue
        faces.append((m, t, _unit(n)))
        for p in (a, b, c):
            s = flat.setdefault(p, [0.0, 0.0, 0.0])
            for k in range(3):
                s[k] += n[k]
    index: dict[tuple, int] = {}
    pos, uv, nor = [], [], []
    groups: dict[str, list[int]] = {}
    for m, t, face in faces:
        for p, tuv, n in t:
            if n is None:
                soft = _unit(flat[p])
                # an edge stays sharp when the faces around it look in clearly different directions
                n = soft if sum(x * y for x, y in zip(soft, face)) > 0.8 else face
            n = tuple(max(-127, min(127, round(x * 127))) for x in _unit(n))
            key = (p, tuv, n)
            i = index.get(key)
            if i is None:
                i = index[key] = len(pos)
                pos.append(p)
                uv.append(tuv)
                nor.append(n)
            groups.setdefault(m, []).append(i)
    if len(pos) > MAX_CORNERS:
        raise ValueError(f"the model has {len(pos):,} corners, the game allows {MAX_CORNERS:,}")
    if not pos:
        raise ValueError("there is no surface in this file")
    lo, hi = [min(p[k] for p in pos) for k in range(3)], [max(p[k] for p in pos) for k in range(3)]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    radius = max(sum((p[k] - mid[k]) ** 2 for k in range(3)) for p in pos) ** 0.5
    k = max((abs(x) for t in uv for x in t), default=0) / 32767 or 1 / 32767
    out = bytearray(struct.pack("<10f", *lo, *hi, *mid, radius) + LOD + struct.pack("<fH", k, len(pos)))
    for p in pos:
        out += struct.pack("<3f", *p)
    for t in uv:
        out += struct.pack("<2h", *(max(-32767, min(32767, round(x / k))) for x in t))
    for n in nor:
        out += struct.pack("<3b", *n)
    pieces = [(m, ids[i:i + 65535]) for m, ids in groups.items() for i in range(0, len(ids), 65535)]
    out += struct.pack("<H", len(pieces))
    for _, ids in pieces:
        out += struct.pack(f"<H{len(ids)}H", len(ids), *ids)
    out += struct.pack("<H3f4h3f3H", 1, 0, 0, 0, 0, 0, 0, 32767, 1, 1, 1, 0, 0, 0) + struct.pack("<H", len(pieces))
    for g, (m, _) in enumerate(pieces):
        out += struct.pack("<iBH", textures.get(m, -1), 1 if soft else 0, g)
    return bytes(out + b"\0\0")


def unwrap(mesh: Mesh) -> Mesh:
    """Texture coordinates for a mesh that has none (every .stl): the picture is laid on from the six sides."""
    if any(c[1] != (0.0, 0.0) for _, t in mesh.tris for c in t):
        return mesh
    lo, hi = mesh.box()
    size = max(h - a for h, a in zip(hi, lo)) or 1.0
    out = []
    for m, t in mesh.tris:
        a, b, c = (x[0] for x in t)
        u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
        n = (abs(u[1] * v[2] - u[2] * v[1]), abs(u[2] * v[0] - u[0] * v[2]), abs(u[0] * v[1] - u[1] * v[0]))
        i, j = ((2, 1), (0, 2), (0, 1))[n.index(max(n))]
        out.append((m, tuple((p, ((p[i] - lo[i]) / size, (hi[j] - p[j]) / size), nn) for p, _uv, nn in t)))
    mesh.tris = out
    return mesh


def fitting(w: int, h: int, px: bytes) -> tuple[int, int, bytes]:
    """Sides brought to the nearest power of two, 4 to 512."""
    nw, nh = (next((s for s in (4, 8, 16, 32, 64, 128, 256, 512) if s * 1.34 >= v), 512) for v in (w, h))
    return (w, h, px) if (nw, nh) == (w, h) else (nw, nh, zlibnos.resize(w, h, px, nw, nh))


def picture(material: dict) -> tuple[int, int, bytes]:
    """The picture of a material as the game wants it: sides 4, 8, 16 … 512. A plain colour becomes a small square."""
    path = material.get("picture")
    if path:
        with open(path, "rb") as f:
            data = f.read()
        dec = bmp_rgba(data) if data[:2] == b"BM" else zlibnos.read_png(data)
        if dec:
            return fitting(*dec)
    return 4, 4, bytes((*material["color"], 255)) * 16


def texture_data(w: int, h: int, px: bytes) -> bytes:
    # byte 6 stays 0: counted on the game's own maps, most 32-bit pictures with see-through parts have it so (119 of the
    # pictures on moving objects, the sea too); what the byte means is not known, so new pictures follow the majority
    return zlibnos.texture(w, h, px, 2)


def ground_texture_data(w: int, h: int, px: bytes) -> bytes:
    """A picture for the ground, with the header the game's own ground pictures have: 32 bit, smaller copies down to 2 x 2,
    no see-through flag (with that flag the game draws the layers of the ground black)."""
    levels = max(1, min(8, min(w, h).bit_length() - 1))
    return zlibnos.texture(w, h, px, 2, levels)

