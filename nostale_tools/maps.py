"""NosTale map scenes (entries of NStuData*.NOS) and map cell grids (entries of NStcData.NOS).

Written from scratch for this project. The layout follows the public format notes of the
NosTale research community; no code was copied.

A scene payload (after zlib) is:
    133 byte header        light colours, fog, camera limits, bounds
    u16 + i32[n]           geometry keys (resource ids in NStgData)
    node list              u16 count, then nodes; every node ends with its own child list

Node kinds: 0 group (bounding sphere only), 1 static geometry, 2 geometry with scale and
animation frame, 3 effect geometry (2 + animation ids, blending, billboard flag).

Everything is little endian. Unchanged parts are written back byte for byte, so saving a
scene you did not touch gives an identical payload.
"""
from __future__ import annotations

import copy
import math
import struct
from dataclasses import dataclass, field

HEADER = 133
GEOM = struct.Struct("<H4s6f4f3f4h")          # 66 bytes shared by kinds 1, 2, 3
EXTRA2 = struct.Struct("<fH")                  # scale, frame offset
EXTRA3 = struct.Struct("<hhhHHHB")             # colour/transform/texture anim, unknown, src, dst, billboard
GROUP = struct.Struct("<4f")

KIND_NAMES = {0: "group", 1: "static", 2: "animated", 3: "effect"}

# cell flag bits (NStcData)
BLOCKED = 0x01
NO_AGGRO = 0x08


@dataclass
class Node:
    kind: int
    geom: list | None = None        # GEOM fields for kinds 1-3
    extra2: list | None = None      # scale, frame
    extra3: list | None = None
    sphere: list | None = None      # group sphere: x, y, z, r
    children: list["Node"] = field(default_factory=list)

    # --- convenient views on geom ---
    @property
    def key_index(self) -> int:
        return self.geom[0]

    @property
    def color(self) -> bytes:        # B, G, R, A
        return self.geom[1]

    @color.setter
    def color(self, bgra: bytes) -> None:
        self.geom[1] = bytes(bgra)

    @property
    def bounds(self) -> list[float]:  # min x, y, z, max x, y, z
        return self.geom[2:8]

    @property
    def pos(self) -> list[float]:
        return self.geom[12:15]

    @property
    def quat(self) -> list[int]:
        return self.geom[15:19]

    @property
    def scale(self) -> float:
        return self.extra2[0] if self.extra2 else 1.0


def _read_nodes(d: bytes, p: int, out: list) -> int:
    count = struct.unpack_from("<H", d, p)[0]
    p += 2
    for _ in range(count):
        kind = d[p]
        p += 1
        n = Node(kind)
        if kind == 0:
            n.sphere = list(GROUP.unpack_from(d, p))
            p += GROUP.size
        elif kind in (1, 2, 3):
            n.geom = list(GEOM.unpack_from(d, p))
            p += GEOM.size
            if kind >= 2:
                n.extra2 = list(EXTRA2.unpack_from(d, p))
                p += EXTRA2.size
            if kind == 3:
                n.extra3 = list(EXTRA3.unpack_from(d, p))
                p += EXTRA3.size
        else:
            raise ValueError(f"unknown node kind {kind} at {p - 1}")
        p = _read_nodes(d, p, n.children)
        out.append(n)
    return p


def _write_nodes(nodes: list, out: bytearray) -> None:
    out += struct.pack("<H", len(nodes))
    for n in nodes:
        out.append(n.kind)
        if n.kind == 0:
            out += GROUP.pack(*n.sphere)
        else:
            out += GEOM.pack(*n.geom)
            if n.kind >= 2:
                out += EXTRA2.pack(*n.extra2)
            if n.kind == 3:
                out += EXTRA3.pack(*n.extra3)
        _write_nodes(n.children, out)


class Scene:
    def __init__(self, data: bytes) -> None:
        if len(data) < HEADER + 4:
            raise ValueError("not a map scene")
        self.header = bytearray(data[:HEADER])
        n = struct.unpack_from("<H", data, HEADER)[0]
        self.keys = list(struct.unpack_from(f"<{n}i", data, HEADER + 2))
        self.roots: list[Node] = []
        end = _read_nodes(data, HEADER + 2 + 4 * n, self.roots)
        self.tail = data[end:]
        self._original = bytes(data)
        self.changed = False

    # ---------- writing ----------
    def to_bytes(self) -> bytes:
        if not self.changed:
            return self._original
        out = bytearray(self.header)
        out += struct.pack("<H", len(self.keys)) + struct.pack(f"<{len(self.keys)}i", *self.keys)
        _write_nodes(self.roots, out)
        return bytes(out) + self.tail

    # ---------- header ----------
    def _get(self, fmt: str, off: int):
        return struct.unpack_from(fmt, self.header, off)

    def _set(self, fmt: str, off: int, *vals) -> None:
        struct.pack_into(fmt, self.header, off, *vals)
        self.changed = True

    @property
    def scene_bounds(self) -> tuple:
        """Box of the built ground (objects of kind 1) - so on all 779 maps of the game. The light picture of the map is laid
        over exactly this box, so editing must not change it, or all shadows of the map would shift."""
        return self._get("<6f", 0x1F)

    @property
    def whole_bounds(self) -> tuple:
        """Box of everything on the map; its middle is the middle of the sphere at 0x4F."""
        return self._get("<6f", 0x37)

    def _grow(self, box, sphere) -> None:
        """Make the box and the sphere of the whole map large enough for one more thing."""
        if any(v != v for v in (*box, *sphere)):          # an object of map 43 has no numbers here
            return
        b = self.whole_bounds
        nb = [min(b[i], box[i]) for i in range(3)] + [max(b[i], box[i]) for i in range(3, 6)]
        *mid, r = self._get("<4f", 0x4F)
        new = [(nb[i] + nb[i + 3]) / 2 for i in range(3)]
        r = max(math.dist(new, mid) + r, math.dist(new, sphere[:3]) + sphere[3])
        self._set("<6f", 0x37, *nb)
        self._set("<4f", 0x4F, *new, r)

    def ground_box(self) -> list[float] | None:
        """What scene_bounds should be: the box around all objects of kind 1."""
        boxes = [n.bounds for n, _, _ in self.objects() if n.kind == 1]
        return [min(b[i] for b in boxes) for i in range(3)] + [max(b[i] for b in boxes) for i in range(3, 6)] if boxes else None

    def light_fits(self) -> bool:
        g = self.ground_box()
        return g is None or all(abs(a - b) < 0.05 for a, b in zip(g, self.scene_bounds))

    def fit_light(self) -> bool:
        """Lay the light picture over the ground again (maps edited with versions up to 3.34 may need it)."""
        g = self.ground_box()
        if g is None:
            return False
        self._set("<6f", 0x1F, *g)
        return True

    @property
    def ambient(self) -> tuple[int, int, int]:          # RGB
        b, g, r, _ = self.header[0x5F:0x63]
        return r, g, b

    @ambient.setter
    def ambient(self, rgb) -> None:
        self.header[0x5F:0x62] = bytes((rgb[2], rgb[1], rgb[0]))
        self.changed = True

    @property
    def diffuse(self) -> tuple[int, int, int]:
        b, g, r, _ = self.header[0x63:0x67]
        return r, g, b

    @diffuse.setter
    def diffuse(self, rgb) -> None:
        self.header[0x63:0x66] = bytes((rgb[2], rgb[1], rgb[0]))
        self.changed = True

    @property
    def fog_color(self) -> tuple[int, int, int]:
        v = self._get("<I", 0x67)[0]
        return (v >> 16) & 255, (v >> 8) & 255, v & 255

    @fog_color.setter
    def fog_color(self, rgb) -> None:
        v = self._get("<I", 0x67)[0] & 0xFF000000
        self._set("<I", 0x67, v | rgb[0] << 16 | rgb[1] << 8 | rgb[2])

    @property
    def fog(self) -> tuple[int, int]:                  # start, end (0-255 -> 0-150 world units)
        return self.header[0x77], self.header[0x78]

    @fog.setter
    def fog(self, se) -> None:
        self.header[0x77], self.header[0x78] = max(0, min(255, int(se[0]))), max(0, min(255, int(se[1])))
        self.changed = True

    @property
    def yaw(self) -> tuple[int, int, int]:             # angle, min, max (32767 = 180 degrees)
        return self._get("<3h", 0x6B)

    @yaw.setter
    def yaw(self, v) -> None:
        self._set("<3h", 0x6B, *[max(-32768, min(32767, int(x))) for x in v])

    @property
    def pitch(self) -> tuple[int, int, int]:
        return self._get("<3h", 0x71)

    @pitch.setter
    def pitch(self, v) -> None:
        self._set("<3h", 0x71, *[max(-32768, min(32767, int(x))) for x in v])

    # ---------- objects ----------
    def walk(self):
        """(node, parent list, chain of ancestor groups) for every node."""
        def rec(nodes, chain):
            for n in nodes:
                yield n, nodes, chain
                yield from rec(n.children, chain + [n])
        yield from rec(self.roots, [])

    def objects(self) -> list[tuple[Node, list, list]]:
        return [t for t in self.walk() if t[0].kind != 0]

    def model_key(self, n: Node) -> int:
        return self.keys[n.key_index] if 0 <= n.key_index < len(self.keys) else -1

    def _refit(self, n: Node, chain: list) -> None:
        """Grow the enclosing group spheres and the box of the whole map so the object stays visible."""
        cx, cy, cz, r = n.geom[8:12]
        for g in reversed(chain):
            if g.kind != 0:
                continue
            gx, gy, gz, gr = g.sphere
            need = math.dist((gx, gy, gz), (cx, cy, cz)) + r
            if need > gr:
                g.sphere[3] = need
        self._grow(n.geom[2:8], (cx, cy, cz, r))
        self.changed = True

    def move(self, n: Node, chain: list, dx: float, dy: float, dz: float) -> None:
        g = n.geom
        for i, d in ((2, dx), (3, dy), (4, dz), (5, dx), (6, dy), (7, dz), (8, dx), (9, dy), (10, dz),
                     (12, dx), (13, dy), (14, dz)):
            g[i] += d
        self._refit(n, chain)

    def set_pos(self, n: Node, chain: list, x: float, y: float, z: float) -> None:
        px, py, pz = n.pos
        self.move(n, chain, x - px, y - py, z - pz)

    def rotate_y(self, n: Node, chain: list, degrees: float) -> None:
        """Turn the object around the vertical axis (keeps its own tilt)."""
        a = -math.radians(degrees) / 2
        qw2, qy2 = math.cos(a), math.sin(a)
        x, y, z, w = (v / 32768 for v in n.quat)
        # the file keeps the opposite turn, so the new one goes behind the old: q' = q * qy(-degrees)
        nx = qw2 * x - qy2 * z
        ny = qw2 * y + qy2 * w
        nz = qw2 * z + qy2 * x
        nw = qw2 * w - qy2 * y
        n.geom[15:19] = [max(-32768, min(32767, round(v * 32768))) for v in (nx, ny, nz, nw)]
        # footprint: rotate the box corners around the position and take the new box
        px, py, pz = n.pos
        mn, mx = n.geom[2:5], n.geom[5:8]
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        xs, zs = [], []
        for cx in (mn[0], mx[0]):
            for cz in (mn[2], mx[2]):
                rx, rz = cx - px, cz - pz
                xs.append(px + rx * c + rz * s)
                zs.append(pz - rx * s + rz * c)
        n.geom[2], n.geom[4], n.geom[5], n.geom[7] = min(xs), min(zs), max(xs), max(zs)
        sx, sz = n.geom[8] - px, n.geom[10] - pz
        n.geom[8], n.geom[10] = px + sx * c + sz * s, pz - sx * s + sz * c
        self._refit(n, chain)

    def set_scale(self, n: Node, chain: list, scale: float) -> None:
        if n.kind < 2 or scale <= 0:
            return
        k = scale / (n.extra2[0] or 1.0)
        n.extra2[0] = scale
        px, py, pz = n.pos
        g = n.geom
        for i, p in ((2, px), (3, py), (4, pz), (5, px), (6, py), (7, pz), (8, px), (9, py), (10, pz)):
            g[i] = p + (g[i] - p) * k
        g[11] *= k
        self._refit(n, chain)

    def set_color(self, n: Node, rgba) -> None:
        r, g, b, a = rgba
        n.color = bytes((b, g, r, a))
        self.changed = True

    def duplicate(self, n: Node, siblings: list, chain: list, dx: float = 1.0, dz: float = 1.0) -> Node:
        m = copy.deepcopy(n)
        siblings.insert(siblings.index(n) + 1, m)
        self.move(m, chain, dx, 0, dz)
        return m

    def paste(self, node: Node, key: int, x: float, z: float):
        """Put a copy of an object (maybe from another map) at x, z. Returns (node, siblings, chain)."""
        m = copy.deepcopy(node)
        m.children = []
        if key not in self.keys:
            self.keys.append(key)
        m.geom[0] = self.keys.index(key)
        groups = [g for g in self.roots if g.kind == 0]
        if groups:
            g = min(groups, key=lambda g: (g.sphere[0] - x) ** 2 + (g.sphere[2] - z) ** 2)
            siblings, chain = g.children, [g]
        else:
            siblings, chain = self.roots, []
        siblings.append(m)
        self.set_pos(m, chain, x, m.pos[1], z)
        return m, siblings, chain

    def delete(self, n: Node, siblings: list) -> None:
        siblings.remove(n)
        self.changed = True


def diff_scenes(old: "Scene", new: "Scene") -> dict:
    """Objects by model and place (to a tenth of a unit): {"added": [(model, x, z)], "removed": [...], "same": n}.

    added = only in new, removed = only in old. An object that was moved shows up once in each list."""
    def bag(sc):
        out: dict = {}
        for n, _, _ in sc.objects():
            k = (sc.model_key(n), round(n.pos[0], 1), round(n.pos[2], 1))
            out[k] = out.get(k, 0) + 1
        return out
    a, b = bag(old), bag(new)
    added, removed, same = [], [], 0
    for k, n in b.items():
        same += min(n, a.get(k, 0))
        added += [k] * max(0, n - a.get(k, 0))
    for k, n in a.items():
        removed += [k] * max(0, n - b.get(k, 0))
    return {"added": added, "removed": removed, "same": same}


# ---------- cell grids ----------
class Cells:
    def __init__(self, data: bytes) -> None:
        self.w, self.h = struct.unpack_from("<hh", data, 0)
        self.cells = bytearray(data[4:4 + self.w * self.h])
        self.tail = data[4 + self.w * self.h:]
        self.changed = False

    def to_bytes(self) -> bytes:
        return struct.pack("<hh", self.w, self.h) + bytes(self.cells) + self.tail

    def paint(self, x: int, y: int, radius: int, mode: str) -> int:
        """mode: block, walk, safe, unsafe. Returns how many cells changed."""
        n = 0
        for yy in range(y - radius, y + radius + 1):
            for xx in range(x - radius, x + radius + 1):
                if 0 <= xx < self.w and 0 <= yy < self.h and (xx - x) ** 2 + (yy - y) ** 2 <= radius * radius + radius:
                    i = yy * self.w + xx
                    v = self.cells[i]
                    nv = {"block": v | BLOCKED, "walk": v & ~BLOCKED, "safe": v | NO_AGGRO,
                          "unsafe": v & ~NO_AGGRO}[mode] & 255
                    if nv != v:
                        self.cells[i] = nv
                        n += 1
        if n:
            self.changed = True
        return n

    def rgba(self) -> bytes:
        lut = []
        for v in range(256):
            if v & BLOCKED:
                c = (52, 56, 66)
            else:
                c = (150, 214, 160) if v & NO_AGGRO else (222, 214, 190)
            lut.append(bytes(c) + b"\xff")
        return b"".join(lut[v] for v in self.cells)


def thumb(cells: "Cells", box: int = 96) -> tuple[int, int, bytes]:
    """Small picture of the walk grid (every n-th cell), at most box x box pixels."""
    step = max(1, -(-max(cells.w, cells.h) // box))
    lut = {}
    for v in range(256):
        lut[v] = bytes((52, 56, 66, 255) if v & BLOCKED else
                       ((150, 214, 160, 255) if v & NO_AGGRO else (222, 214, 190, 255)))
    w, h = (cells.w + step - 1) // step, (cells.h + step - 1) // step
    out = bytearray()
    g = cells.cells
    for y in range(0, cells.h, step):
        row = g[y * cells.w:(y + 1) * cells.w:step]
        out += b"".join(lut[v] for v in row)
    return w, h, bytes(out)


CELLS_PER_UNIT = 2      # one unit of an object position = two cells of the walk grid (same origin, same axes)


def underlay_png(cells: "Cells", ppc: float, x0: int, y0: int, w: int, h: int) -> bytes:
    """Dim picture of the walk grid for drawing under the objects.

    Pixel (i, j) shows cell ((x0 + i) / ppc, (y0 + j) / ppc); ppc = pixels per cell. Paletted PNG.
    """
    import zlib
    table = bytes(0 if v & BLOCKED else (2 if v & NO_AGGRO else 1) for v in range(256))
    cols = [min(cells.w - 1, max(0, int((x0 + i) / ppc))) for i in range(w)]
    cache: dict[int, bytes] = {}
    rows = bytearray()
    for j in range(h):
        cy = min(cells.h - 1, max(0, int((y0 + j) / ppc)))
        row = cache.get(cy)
        if row is None:
            line = cells.cells[cy * cells.w:(cy + 1) * cells.w].translate(table)
            row = cache[cy] = b"\0" + bytes(line[c] for c in cols)
        rows += row

    def chunk(t: bytes, d: bytes) -> bytes:
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    palette = bytes((20, 22, 27, 84, 78, 62, 52, 92, 64))       # blocked, walkable, safe zone
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", palette) + chunk(b"IDAT", zlib.compress(bytes(rows), 1)) + chunk(b"IEND", b""))


def find_path(cells: Cells, start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    """Shortest walk between two cells (8 directions, no cutting corners), [] if there is none."""
    import heapq
    w, h, g = cells.w, cells.h, cells.cells

    def free(x, y):
        return 0 <= x < w and 0 <= y < h and not g[y * w + x] & BLOCKED
    if not free(*start) or not free(*end):
        return []
    todo = [(0.0, start)]
    cost = {start: 0.0}
    came = {}
    ex, ey = end
    while todo:
        _, cur = heapq.heappop(todo)
        if cur == end:
            path = [cur]
            while cur in came:
                cur = came[cur]
                path.append(cur)
            return path[::-1]
        x, y = cur
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nx, ny = x + dx, y + dy
            if not free(nx, ny) or (dx and dy and not (free(x + dx, y) and free(x, y + dy))):
                continue
            nc = cost[cur] + (1.4142 if dx and dy else 1.0)
            if nc < cost.get((nx, ny), 1e18):
                cost[(nx, ny)] = nc
                came[(nx, ny)] = cur
                hx, hy = abs(nx - ex), abs(ny - ey)
                heapq.heappush(todo, (nc + max(hx, hy) + 0.4142 * min(hx, hy), (nx, ny)))
    return []


def add_map_row(mapid_text: str, new_id: int, name_key: str, like_id: int | None = None) -> str:
    """MapIDData.dat (decoded, latin-1 text) with one more line for a new map; world-map point copied from
    the map it was made from when that one has a line of its own."""
    lines = mapid_text.split("\r")
    world, point = "1", "-1"
    if like_id is not None:
        for line in lines:
            f = line.split()
            if len(f) >= 5 and f[0].isdigit() and f[1].isdigit() and int(f[0]) <= like_id <= int(f[1]):
                world, point = f[2], f[3]
                break
    while lines and lines[-1].strip() == "":
        lines.pop()
    lines += ["", f"{new_id} {new_id} {world} {point} {name_key}", "DATA 0", ""]
    return "\r".join(lines)


def name_key(mapid_text: str, mid: int) -> str | None:
    """The text key with the name of a map."""
    for line in mapid_text.split("\r"):
        f = line.split()
        if len(f) >= 5 and f[0].isdigit() and f[1].isdigit() and int(f[0]) <= mid <= int(f[1]):
            return f[4]
    return None


def map_ids_in(mapid_text: str) -> set[int]:
    out = set()
    for line in mapid_text.split("\r"):
        f = line.split()
        if len(f) >= 5 and f[0].isdigit() and f[1].isdigit() and int(f[1]) - int(f[0]) < 5000:
            out.update(range(int(f[0]), int(f[1]) + 1))
    return out


# ---------- cells under objects ----------
KEEP = {"tall": 0.3, "large": 0.7, "small": 0.6}       # share of the box that really stands on the ground
MAX_BLOCK = 8.0                                          # world units; larger objects are ground, not obstacles


def cells_under(objects, shape_of, w: int, h: int) -> set[tuple[int, int]]:
    """Cells that objects stand on: [(bounds, shape)] -> {(x, y)}. Flat things (ground, water, paths) are skipped;
    trees only block their trunk, houses most of their box."""
    out = set()
    for b, shape in objects:
        keep = KEEP.get(shape)
        if keep is None:
            continue
        x0, z0, x1, z1 = b[0], b[2], b[3], b[5]
        if max(x1 - x0, z1 - z0) > MAX_BLOCK:             # hills, cliffs and big ground pieces: players walk on them
            continue
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        hw, hd = (x1 - x0) / 2 * keep, (z1 - z0) / 2 * keep
        a, c = int((cx - hw) * CELLS_PER_UNIT + 0.5), int((cx + hw) * CELLS_PER_UNIT - 0.5)
        bb, d = int((cz - hd) * CELLS_PER_UNIT + 0.5), int((cz + hd) * CELLS_PER_UNIT - 0.5)
        c, d = max(c, a), max(d, bb)                       # a thin trunk still blocks its own cell
        for yy in range(max(bb, 0), min(d, h - 1) + 1):
            for xx in range(max(a, 0), min(c, w - 1) + 1):
                out.add((xx, yy))
    return out


def crowns(objects: list[tuple[int, Node]], shape: dict[int, str]) -> dict[int, list[tuple[int, Node]]]:
    """Many trees of the game are a trunk and up to thirty leaf models that hang in the air around it.
    objects: [(model, node)], shape: {model: models.shape_of}. Returns {id(trunk node): [(model, node), ...]}."""
    near: dict[tuple[int, int], list] = {}                   # squares of 8 units, so that large maps stay quick
    for key, n in objects:
        b = n.bounds
        if shape.get(key) in ("tall", "large") and max(b[3] - b[0], b[5] - b[2]) < 14 and b[4] - b[1] > 1.5:
            for i in range(int(b[0] // 8), int(b[3] // 8) + 1):
                for j in range(int(b[2] // 8), int(b[5] // 8) + 1):
                    near.setdefault((i, j), []).append((key, n))
    out: dict[int, list] = {}
    for k2, o in objects:
        q = o.bounds
        if max(q[3] - q[0], q[5] - q[2]) >= 14:
            continue
        x, z = (q[0] + q[3]) / 2, (q[2] + q[5]) / 2
        best = None
        for key, n in near.get((int(x // 8), int(z // 8)), ()):
            b = n.bounds
            if key != k2 and b[0] - .5 <= x <= b[3] + .5 and b[2] - .5 <= z <= b[5] + .5 and \
                    b[1] + (b[4] - b[1]) * .25 < q[1] < b[4] + .5:
                d = math.dist((x, z), ((b[0] + b[3]) / 2, (b[2] + b[5]) / 2))
                if best is None or d < best[0]:
                    best = d, n
        if best:
            out.setdefault(id(best[1]), []).append((k2, o))
    return out


def family(objects: list[tuple[int, Node]], shape: dict[int, str], node: Node) -> list[Node]:
    """The whole tree an object belongs to: its trunk first. Only the object itself when it stands alone."""
    x, z = (node.bounds[0] + node.bounds[3]) / 2, (node.bounds[2] + node.bounds[5]) / 2
    around = [(k, n) for k, n in objects if n.kind == 2 and n.bounds[0] - 16 < x < n.bounds[3] + 16 and
              n.bounds[2] - 16 < z < n.bounds[5] + 16]
    found, by = crowns(around, shape), {id(n): n for _, n in around}
    trunk = node
    for _ in range(4):                                       # a leaf may hang on another leaf model that counts as tall
        up = next((by[t] for t, rows in found.items() if any(o is trunk for _, o in rows)), None)
        if up is None or up is node:
            break
        trunk = up
    out, todo = [], [trunk]
    while todo:
        n = todo.pop(0)
        if not any(n is m for m in out):
            out.append(n)
            todo += [o for _, o in found.get(id(n), [])]
    return out


def with_around(objects: list[tuple[int, Node]], shape: dict[int, str], picked: list[Node]) -> list[Node]:
    """A house together with what belongs to it: stairs, lamps, garlands, its shadow, the trees standing at its walls -
    everything whose middle lies on the ground the picked objects cover. Nothing larger than the picked objects."""
    if not picked:
        return []
    x0, z0 = min(n.bounds[0] for n in picked), min(n.bounds[2] for n in picked)
    x1, z1 = max(n.bounds[3] for n in picked), max(n.bounds[5] for n in picked)
    most, out, seen = max(x1 - x0, z1 - z0) * 1.3 + .5, list(picked), {id(n) for n in picked}
    near = [(k, n) for k, n in objects if n.kind == 2 and n.bounds[0] - 16 < x1 and n.bounds[3] + 16 > x0 and
            n.bounds[2] - 16 < z1 and n.bounds[5] + 16 > z0]
    for _k, n in near:
        b = n.bounds
        x, z = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
        if id(n) in seen or not (x0 - .8 <= x <= x1 + .8 and z0 - .8 <= z <= z1 + .8) or max(b[3] - b[0], b[5] - b[2]) > most:
            continue
        for m in family(near, shape, n):                     # a tree is taken with all its leaves
            if id(m) not in seen and max(m.bounds[3] - m.bounds[0], m.bounds[5] - m.bounds[2]) <= most:
                seen.add(id(m))
                out.append(m)
    return out


def block_cells(cells: "Cells", where: set[tuple[int, int]], dry: bool = False) -> int:
    n = 0
    for x, y in where:
        i = y * cells.w + x
        if not cells.cells[i] & BLOCKED:
            n += 1
            if not dry:
                cells.cells[i] |= BLOCKED
    if n and not dry:
        cells.changed = True
    return n


def heat(points: list[tuple[float, float]], w: int, h: int, cell: int = 8) -> list[list[int]]:
    """How many points fall into each square of cell x cell map cells."""
    gw, gh = -(-w // cell), -(-h // cell)
    grid = [[0] * gw for _ in range(gh)]
    for x, y in points:
        gx, gy = int(x) // cell, int(y) // cell
        if 0 <= gx < gw and 0 <= gy < gh:
            grid[gy][gx] += 1
    return grid


def reach(cells: "Cells", starts: list[tuple[int, int]]) -> bytearray:
    """1 for every cell a player can walk to from one of the starts (same moves as find_path)."""
    from collections import deque
    w, h, g = cells.w, cells.h, cells.cells
    seen = bytearray(w * h)

    def free(x, y):
        return 0 <= x < w and 0 <= y < h and not g[y * w + x] & BLOCKED
    todo = deque()
    for x, y in starts:
        if free(x, y) and not seen[y * w + x]:
            seen[y * w + x] = 1
            todo.append((x, y))
    while todo:
        x, y = todo.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nx, ny = x + dx, y + dy
            if not free(nx, ny) or seen[ny * w + nx] or (dx and dy and not (free(x + dx, y) and free(x, y + dy))):
                continue
            seen[ny * w + nx] = 1
            todo.append((nx, ny))
    return seen


def reach_report(cells: "Cells", portals: list[tuple[int, int]], things: list[tuple[str, int, int]]):
    """From the portals of a map: walkable cells no one can reach, and things (monsters, NPCs, portals) that stand on
    a blocked or a cut-off cell. Returns (mask, cut-off cell count, [(what, x, y, problem)])."""
    mask = reach(cells, portals)
    w, g = cells.w, cells.cells
    lost = sum(1 for i, v in enumerate(g) if not v & BLOCKED and not mask[i])
    bad = []
    for what, x, y in things:
        if not (0 <= x < cells.w and 0 <= y < cells.h) or g[y * w + x] & BLOCKED:
            bad.append((what, x, y, "blocked"))
        elif portals and not mask[y * w + x]:
            bad.append((what, x, y, "cut off"))
    return mask, lost, bad


# ---------- turning a whole map, an empty map ----------
def rotate_cells(cells: "Cells", quarter_turns: int) -> "Cells":
    """The walk grid turned clockwise (seen from above, y downwards) by 90 degrees per quarter turn."""
    q = quarter_turns % 4
    w, h, g = cells.w, cells.h, cells.cells
    if q == 0:
        nw, nh, out = w, h, bytearray(g)
    elif q == 2:
        nw, nh, out = w, h, bytearray(reversed(g))
    else:
        nw, nh = h, w
        out = bytearray(w * h)
        for y in range(h):
            row = g[y * w:(y + 1) * w]
            for x in range(w):
                if q == 1:
                    nx, ny = h - 1 - y, x
                else:
                    nx, ny = y, w - 1 - x
                out[ny * nw + nx] = row[x]
    c = Cells(struct.pack("<hh", nw, nh) + bytes(out) + cells.tail)
    c.changed = True
    return c


def turn_point(x: float, z: float, width: float, height: float, quarter_turns: int) -> tuple[float, float]:
    """A world point (x right, z down) of a width x height map after the same turn as rotate_cells."""
    q = quarter_turns % 4
    if q == 1:
        return height - z, x
    if q == 2:
        return width - x, height - z
    if q == 3:
        return z, width - x
    return x, z


def rotate_scene(scene: "Scene", width: float, height: float, quarter_turns: int, yaw_sign: int = -1) -> int:
    """Every object moved and turned with the map (width x height world units = the walk grid / 2)."""
    q = quarter_turns % 4
    if not q:
        return 0
    n = 0
    whole, sphere = scene.whole_bounds, scene._get("<4f", 0x4F)
    for node, _sib, chain in scene.objects():
        x, y, z = node.pos
        nx, nz = turn_point(x, z, width, height, q)
        scene.set_pos(node, chain, nx, y, nz)
        scene.rotate_y(node, chain, yaw_sign * 90 * q)
        n += 1
    for node, _sib, _chain in scene.walk():               # group spheres follow their middle point
        if node.kind == 0 and node.sphere:
            node.sphere[0], node.sphere[2] = turn_point(node.sphere[0], node.sphere[2], width, height, q)
    for at, b in ((0x1F, scene.scene_bounds), (0x37, whole)):
        corners = [turn_point(x, z, width, height, q) for x in (b[0], b[3]) for z in (b[2], b[5])]
        scene._set("<6f", at, min(c[0] for c in corners), b[1], min(c[1] for c in corners),
                   max(c[0] for c in corners), b[4], max(c[1] for c in corners))
    sx, sz = turn_point(sphere[0], sphere[2], width, height, q)
    scene._set("<4f", 0x4F, sx, sphere[1], sz, sphere[3])
    scene.changed = True
    return n


def empty_scene(scene: "Scene", width: float, height: float) -> None:
    """No objects at all (light, fog and camera of the scene stay); bounds = the walk grid."""
    scene.roots = []
    scene.keys = []
    for at in (0x1F, 0x37):
        scene._set("<6f", at, 0.0, -1.0, 0.0, float(width), 1.0, float(height))
    scene._set("<4f", 0x4F, width / 2, 0.0, height / 2, math.dist((0, 0), (width / 2, height / 2)) + 1)
    scene.changed = True


def empty_cells(w: int, h: int) -> "Cells":
    c = Cells(struct.pack("<hh", w, h) + bytes(w * h))
    c.changed = True
    return c


def cells_cut(cells: "Cells", x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, bytes]:
    x0, x1 = sorted((max(0, x0), min(cells.w - 1, x1)))
    y0, y1 = sorted((max(0, y0), min(cells.h - 1, y1)))
    w, h = x1 - x0 + 1, y1 - y0 + 1
    return w, h, b"".join(bytes(cells.cells[y * cells.w + x0:y * cells.w + x0 + w]) for y in range(y0, y1 + 1))


def cells_put(cells: "Cells", piece: tuple[int, int, bytes], x: int, y: int) -> int:
    """Lay a piece of walk grid onto a map at x, y (parts outside the map are dropped). Returns cells written."""
    w, h, data = piece
    n = 0
    for dy in range(h):
        ty = y + dy
        if not 0 <= ty < cells.h:
            continue
        for dx in range(w):
            tx = x + dx
            if 0 <= tx < cells.w:
                cells.cells[ty * cells.w + tx] = data[dy * w + dx]
                n += 1
    if n:
        cells.changed = True
    return n


def cells_mirror(piece: tuple[int, int, bytes], how: str) -> tuple[int, int, bytes]:
    """A cut piece of walk grid with left and right ("x") or top and bottom ("y") swapped."""
    w, h, data = piece
    rows = [data[y * w:(y + 1) * w] for y in range(h)]
    return w, h, b"".join([r[::-1] for r in rows] if how == "x" else rows[::-1])


# ---------------------------------------------------------------- groups of objects
def node_bytes(n: "Node") -> bytes:
    """One object without what hangs below it, as the file keeps it."""
    m = copy.deepcopy(n)
    m.children = []
    out = bytearray()
    _write_nodes([m], out)
    return bytes(out)


def node_from(data: bytes) -> "Node":
    out: list = []
    _read_nodes(data, 0, out)
    return out[0]


def turn_group(scene: "Scene", objs: list, degrees: float) -> None:
    """Turn objects [(node, chain)] together around their common middle."""
    cx = sum(n.pos[0] for n, _ in objs) / len(objs)
    cz = sum(n.pos[2] for n, _ in objs) / len(objs)
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    for n, chain in objs:
        x, y, z = n.pos
        dx, dz = x - cx, z - cz
        scene.rotate_y(n, chain, degrees)
        scene.set_pos(n, chain, cx + dx * c + dz * s, y, cz - dx * s + dz * c)


def heading(n: "Node") -> float:
    """Where an object faces, in degrees around the vertical axis."""
    x, y, z, w = (v / 32768 for v in n.quat)
    return math.degrees(math.atan2(2 * (x * z - w * y), 1 - 2 * (y * y + x * x)))


def line_up(scene: "Scene", objs: list, how: str) -> int:
    """Bring objects [(node, chain)] into order: "row" (same z), "column" (same x), "even" (equal gaps along the
    longer side), "grid" (onto the cells), "facing" and "size" (like the first)."""
    first = objs[0][0]
    if how in ("row", "column"):
        mid = sum(n.pos[2 if how == "row" else 0] for n, _ in objs) / len(objs)
        for n, ch in objs:
            x, y, z = n.pos
            scene.set_pos(n, ch, x if how == "row" else mid, y, mid if how == "row" else z)
    elif how == "even":
        xs, zs = [n.pos[0] for n, _ in objs], [n.pos[2] for n, _ in objs]
        k = 0 if max(xs) - min(xs) >= max(zs) - min(zs) else 2
        order = sorted(objs, key=lambda t: t[0].pos[k])
        a, b = order[0][0].pos, order[-1][0].pos
        for i, (n, ch) in enumerate(order):
            f = i / (len(order) - 1)
            scene.set_pos(n, ch, a[0] + (b[0] - a[0]) * f, n.pos[1], a[2] + (b[2] - a[2]) * f)
    elif how == "grid":
        for n, ch in objs:
            x, y, z = n.pos
            scene.set_pos(n, ch, round(x * CELLS_PER_UNIT) / CELLS_PER_UNIT, y,
                          round(z * CELLS_PER_UNIT) / CELLS_PER_UNIT)
    elif how == "facing":
        want = heading(first)
        for n, ch in objs[1:]:
            scene.rotate_y(n, ch, want - heading(n))
    elif how == "size":
        if first.kind < 2:
            return 0
        for n, ch in objs[1:]:
            scene.set_scale(n, ch, first.scale)
    scene.changed = True
    return len(objs)


# ---------------------------------------------------------------- light
# name: (label, shadow colour, sun colour, fog colour, how far one sees compared with now)
MOODS = {"day": ("Day (the usual light of the game)", (102, 102, 102), (255, 255, 255), (0, 0, 0), 1.0),
         "morning": ("Morning", (120, 105, 110), (255, 226, 190), (232, 200, 176), 1.1),
         "evening": ("Evening", (110, 72, 84), (255, 178, 120), (150, 84, 70), 1.0),
         "night": ("Night", (48, 56, 98), (96, 112, 168), (12, 16, 36), 0.9),
         "moonlight": ("Moonlit night (brighter, less blue)", (78, 84, 108), (150, 160, 196), (40, 46, 70), 0.95),
         "winter": ("Winter", (134, 146, 166), (236, 244, 255), (214, 226, 240), 0.9),
         "storm": ("Storm", (76, 82, 92), (146, 154, 168), (70, 76, 88), 0.75),
         "cave": ("Cave", (58, 48, 44), (150, 124, 98), (14, 10, 8), 0.7)}


def set_mood(scene: "Scene", mood: str) -> None:
    _, scene.ambient, scene.diffuse, scene.fog_color, k = MOODS[mood]
    a, b = scene.fog
    scene.fog = (round(a * k), round(b * k))


def copy_light(src: "Scene", dst: "Scene") -> None:
    dst.ambient, dst.diffuse, dst.fog_color, dst.fog = src.ambient, src.diffuse, src.fog_color, src.fog
    dst.changed = True


def is_safe(v: int) -> bool:
    return bool(v & NO_AGGRO)


def shape_cells(shape: str, x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    """Cells of a rectangle, filled circle (ellipse in the box) or line between two cells."""
    if shape == "line":
        out, dx, dy = [], abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err, x, y = dx + dy, x0, y0
        while True:
            out.append((x, y))
            if x == x1 and y == y1:
                return out
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy
    ax, bx = sorted((x0, x1))
    ay, by = sorted((y0, y1))
    if shape == "rect":
        return [(x, y) for y in range(ay, by + 1) for x in range(ax, bx + 1)]
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    rx, ry = max((bx - ax) / 2, 0.5), max((by - ay) / 2, 0.5)
    return [(x, y) for y in range(ay, by + 1) for x in range(ax, bx + 1)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0001]


def paint_shape(cells: "Cells", shape: str, x0: int, y0: int, x1: int, y1: int, mode: str, radius: int = 0) -> int:
    n = 0
    for x, y in shape_cells(shape, x0, y0, x1, y1):
        n += cells.paint(x, y, radius if shape == "line" else 0, mode)
    return n
