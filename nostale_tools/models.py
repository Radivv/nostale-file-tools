"""3D models of the maps (entries of NStgData*.NOS) - enough of the format to draw a map from above.

Worked out for this project from the game files; checked on all 7,183 models of a 2026 client (the vertex and
index part reads to the byte on every one).  Layout after zlib, little endian:

    6 f32      bounding box (min x, y, z, max x, y, z)
    4 f32      bounding sphere (centre, radius)
    8 bytes    level-of-detail distances and flags (nearly always 0, 100, 30, 160 as u16)
    f32        what the texture coordinates are multiplied with (the largest one is stored as 32767)
    u16        vertex count n
    n * 3 f32  positions
    n * 2 i16  texture coordinates (times the number above; more than 1 = the texture repeats)
    n * 3 i8   normals
    u16        group count, then per group: u16 index count + u16 indices (triangle list)
    u16        object count, then per object:
                   3 f32 position, 4 i16 rotation (quaternion, 32767 = 1.0), 3 f32 scale,
                   u16 + that many moves   (u16 time, 3 f32 position),
                   u16 + that many turns   (u16 time, 4 i16 rotation),
                   u16 + that many sizes   (u16 time, 3 f32 scale),        time: 4800 = one second
                   u16 + that many parts   (i32 texture of NStpData, -1 = none; u8 flag; u16 group number),
                   u16 + that many objects of the same kind that hang on this one
               (read to the last byte on every model)

Archives are picked by the id: NStgData0<id % 4>, NStpData<id % 32 in hex>.
"""
from __future__ import annotations

import struct


TICKS = 4800                                               # of the times in moving models, per second


def read_objects(data: bytes, p: int, count: int, parent: int | None, out: list[dict], offsets: list | None = None) -> int:
    """Read `count` objects at p into out (children after their parent). offsets gets (place, texture) of every part."""
    for _ in range(count):
        o = {"pos": struct.unpack_from("<3f", data, p), "quat": struct.unpack_from("<4h", data, p + 12),
             "scale": struct.unpack_from("<3f", data, p + 20), "parts": [], "parent": parent}
        p += 32
        for name, fmt in (("pos", "<H3f"), ("quat", "<H4h"), ("scale", "<H3f")):
            n = struct.unpack_from("<H", data, p)[0]
            p += 2
            size = struct.calcsize(fmt)
            if n:
                keys = [struct.unpack_from(fmt, data, p + i * size) for i in range(n)]
                o.setdefault("moves", {})[name] = [(k[0], k[1:]) for k in keys]
            p += n * size
        n = struct.unpack_from("<H", data, p)[0]
        p += 2
        for i in range(n):
            tex, flag, group = struct.unpack_from("<iBH", data, p)
            o["parts"].append((tex, flag, group))
            if offsets is not None:
                offsets.append((p, tex))
            p += 7
        n = struct.unpack_from("<H", data, p)[0]
        p += 2
        o["own"] = (o["pos"], o["quat"], o["scale"])
        if parent is not None:
            o["pos"], o["quat"], o["scale"] = hang(out[parent], o["own"])
        out.append(o)
        p = read_objects(data, p, n, len(out) - 1, out, offsets)
    return p


def hang(parent: dict, own) -> tuple:
    """(position, rotation, scale) of something that hangs on a parent, in the space of the model."""
    (px, py, pz), pq, (sx, sy, sz) = parent["pos"], parent["quat"], parent["scale"]
    (x, y, z), q, (a, b, c) = own
    dx, dy, dz = rotate(pq, (x * sx, y * sy, z * sz))
    ax, ay, az, aw = (v / 32767.0 for v in pq)
    bx, by, bz, bw = (v / 32767.0 for v in q)
    ax, ay, az, bx, by, bz = -ax, -ay, -az, -bx, -by, -bz          # rotate() uses the opposite turn
    r = (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
         aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
    quat = tuple(max(-32767, min(32767, round(v * 32767))) for v in (-r[0], -r[1], -r[2], r[3]))
    return (px + dx, py + dy, pz + dz), quat, (a * sx, b * sy, c * sz)


class Model:
    def __init__(self, data: bytes) -> None:
        self.box = struct.unpack_from("<6f", data, 0)
        n = struct.unpack_from("<H", data, 0x34)[0]
        p = 0x36
        self.pos = [struct.unpack_from("<3f", data, p + i * 12) for i in range(n)]
        p += n * 12
        k = struct.unpack_from("<f", data, 0x30)[0]
        self.uv = [(u * k, v * k) for u, v in struct.iter_unpack("<hh", data[p:p + n * 4])]
        p += n * 7
        groups = struct.unpack_from("<H", data, p)[0]
        p += 2
        self.groups: list[tuple[int, ...]] = []
        for _ in range(groups):
            ni = struct.unpack_from("<H", data, p)[0]
            self.groups.append(struct.unpack_from(f"<{ni}H", data, p + 2))
            p += 2 + ni * 2
        self.objects: list[dict] = []                      # children too, already moved along with their parent
        try:
            count = struct.unpack_from("<H", data, p)[0]
            read_objects(data, p + 2, count, None, self.objects)
        except struct.error:                              # cut off: keep what was read
            pass

    def textures(self) -> set[int]:
        return {t for o in self.objects for t, _, _ in o["parts"] if t >= 0}


def rotate(quat, v):
    """v turned the way the game does it: the file keeps x, y, z, w (32767 = 1.0) of the opposite turn.
    Checked against the boxes the files hold themselves: 382 of 382 models, 35,776 of 35,905 map objects."""
    x, y, z, w = (q / 32767.0 for q in quat)
    x, y, z = -x, -y, -z
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)


def quat_matrix(quat) -> tuple:
    """3 x 3 rotation of a quaternion given as 4 i16 (same turn as rotate())."""
    x, y, z, w = (q / 32767.0 for q in quat)
    x, y, z = -x, -y, -z
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


def _mul(a, b) -> tuple:
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def top_view(scene, model_of, texture_of=None, ppu: float = 4.0, bounds=None, progress=None):
    """A map scene drawn straight from above: (width, height, RGBA, (x0, z0)).

    model_of(key) -> Model or None; texture_of(id) -> (w, h, RGBA) or None (then a flat colour per texture).
    ppu = pixels per world unit (one unit = 2 map cells).  x grows to the right, z downwards, the highest
    surface wins - the same orientation as the walk grid of the map editor."""
    x0, _, z0, x1, _, z1 = bounds or scene.scene_bounds
    W, H = max(1, int((x1 - x0) * ppu) + 1), max(1, int((z1 - z0) * ppu) + 1)
    if W * H > 16_000_000:
        raise ValueError("picture too large - use fewer pixels per unit")
    color = bytearray(W * H * 4)
    depth = [-1e30] * (W * H)
    tex_cache: dict[int, object] = {}
    model_cache: dict[int, object] = {}

    def flat(tex: int) -> tuple[int, int, int]:
        h = (tex * 2654435761) & 0xFFFFFF
        return 90 + (h & 63), 100 + ((h >> 8) & 63), 80 + ((h >> 16) & 63)

    objs = scene.objects()
    for done, (node, _, _) in enumerate(objs):
        if progress and done % 200 == 0:
            progress(done, len(objs))
        key = scene.model_key(node)
        if key not in model_cache:
            try:
                model_cache[key] = model_of(key)
            except Exception:  # noqa: BLE001
                model_cache[key] = None
        m = model_cache[key]
        if m is None or not m.objects:
            continue
        npos, nquat, ns = node.pos, node.quat, node.scale
        rn = quat_matrix(nquat)
        for obj in m.objects:
            sx, sy, sz = obj["scale"]
            ox, oy, oz = obj["pos"]
            # one matrix for both turns: world = ns * Rn * (Ro * S * v + o) + npos, then into pixels
            ro = quat_matrix(obj["quat"])
            a_ = _mul(rn, ro)
            (m00, m01, m02), (m10, m11, m12), (m20, m21, m22) = (
                tuple(a_[i][j] * ns * (sx, sy, sz)[j] for j in range(3)) for i in range(3))
            tx = ns * (rn[0][0] * ox + rn[0][1] * oy + rn[0][2] * oz) + npos[0] - x0
            ty = ns * (rn[1][0] * ox + rn[1][1] * oy + rn[1][2] * oz) + npos[1]
            tz = ns * (rn[2][0] * ox + rn[2][1] * oy + rn[2][2] * oz) + npos[2] - z0
            m00, m01, m02, m20, m21, m22, tx, tz = (m00 * ppu, m01 * ppu, m02 * ppu, m20 * ppu, m21 * ppu,
                                                    m22 * ppu, tx * ppu, tz * ppu)
            world = [(m00 * vx + m01 * vy + m02 * vz + tx, m10 * vx + m11 * vy + m12 * vz + ty,
                      m20 * vx + m21 * vy + m22 * vz + tz) for vx, vy, vz in m.pos]
            for tex, _flag, group in obj["parts"]:
                if group >= len(m.groups):
                    continue
                if tex not in tex_cache:
                    tex_cache[tex] = texture_of(tex) if (texture_of and tex >= 0) else None
                img = tex_cache[tex]
                fr, fg, fb = flat(tex)
                idx = m.groups[group]
                for t in range(0, len(idx) - 2, 3):
                    i0, i1, i2 = idx[t], idx[t + 1], idx[t + 2]
                    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = world[i0], world[i1], world[i2]
                    minx, maxx = int(min(ax, bx, cx)), int(max(ax, bx, cx))
                    minz, maxz = int(min(az, bz, cz)), int(max(az, bz, cz))
                    if maxx < 0 or maxz < 0 or minx >= W or minz >= H:
                        continue
                    area = (bx - ax) * (cz - az) - (cx - ax) * (bz - az)
                    if abs(area) < 1e-9:
                        continue
                    uv0, uv1, uv2 = m.uv[i0], m.uv[i1], m.uv[i2]
                    for pz in range(max(minz, 0), min(maxz, H - 1) + 1):
                        fz = pz + 0.5
                        row = pz * W
                        for px in range(max(minx, 0), min(maxx, W - 1) + 1):
                            fx = px + 0.5
                            w0 = ((bx - fx) * (cz - fz) - (cx - fx) * (bz - fz)) / area
                            w1 = ((cx - fx) * (az - fz) - (ax - fx) * (cz - fz)) / area
                            w2 = 1.0 - w0 - w1
                            if w0 < -0.001 or w1 < -0.001 or w2 < -0.001:
                                if maxx - minx > 0 or maxz - minz > 0:
                                    continue
                            y = w0 * ay + w1 * by + w2 * cy
                            at = row + px
                            if y <= depth[at]:
                                continue
                            if img:
                                tw, th, tp = img
                                u = (w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]) % 1.0
                                v = (w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]) % 1.0
                                o = (int(v * th) % th * tw + int(u * tw) % tw) * 4
                                if tp[o + 3] < 96:
                                    continue
                                r, g, b = tp[o], tp[o + 1], tp[o + 2]
                            else:
                                r, g, b = fr, fg, fb
                            depth[at] = y
                            color[at * 4:at * 4 + 4] = bytes((r, g, b, 255))
    return W, H, bytes(color), (x0, z0)


# ---------------------------------------------------------------- single models: views and export
def world_vertices(m: Model, obj: dict) -> list[tuple[float, float, float]]:
    sx, sy, sz = obj["scale"]
    ox, oy, oz = obj["pos"]
    out = []
    for vx, vy, vz in m.pos:
        a, b, c = rotate(obj["quat"], (vx * sx, vy * sy, vz * sz))
        out.append((a + ox, b + oy, c + oz))
    return out


def triangles(m: Model):
    """(texture, (p0, p1, p2), (uv0, uv1, uv2)) of every triangle, in model space."""
    for obj in m.objects:
        pts = world_vertices(m, obj)
        for tex, _flag, group in obj["parts"]:
            if group >= len(m.groups):
                continue
            idx = m.groups[group]
            for t in range(0, len(idx) - 2, 3):
                i0, i1, i2 = idx[t], idx[t + 1], idx[t + 2]
                yield tex, (pts[i0], pts[i1], pts[i2]), (m.uv[i0], m.uv[i1], m.uv[i2])


def loose_triangles(m: Model):
    """Like triangles(), but with corners as the file has them, before their object is placed, and (texture, object)."""
    for i, obj in enumerate(m.objects):
        for tex, _flag, group in obj["parts"]:
            idx = m.groups[group] if group < len(m.groups) else ()
            for t in range(0, len(idx) - 2, 3):
                three = idx[t:t + 3]
                yield (tex, i), tuple(m.pos[k] for k in three), tuple(m.uv[k] for k in three)


def _view(yaw: float, pitch: float):
    import math
    cy, sy_, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

    def f(p):
        x, y, z = p
        x, z = x * cy - z * sy_, x * sy_ + z * cy            # turn around the vertical axis
        return x, y * cp - z * sp, y * sp + z * cp            # tilt: screen x, screen up, depth (towards viewer)
    return f


def flat_color(tex: int) -> tuple[int, int, int]:
    h = (tex * 2654435761) & 0xFFFFFF
    return 110 + (h & 63), 120 + ((h >> 8) & 63), 100 + ((h >> 16) & 63)


def average_color(img) -> tuple[int, int, int]:
    w, h, px = img
    step = max(1, (w * h) // 400)
    r = g = b = n = 0
    for i in range(0, w * h, step):
        if px[i * 4 + 3] >= 96:
            r += px[i * 4]
            g += px[i * 4 + 1]
            b += px[i * 4 + 2]
            n += 1
    return (r // n, g // n, b // n) if n else (128, 128, 128)


def outline(m: Model, yaw: float, pitch: float, size: int, color_of=None):
    """Quick view for turning a model with the mouse: [(depth, [x0, y0, x1, y1, x2, y2], "#rrggbb")], far first."""
    f = _view(yaw, pitch)
    tris = [(tex, [f(p) for p in pts]) for tex, pts, _ in triangles(m)]
    if not tris:
        return []
    xs = [p[0] for _, t in tris for p in t]
    ys = [p[1] for _, t in tris for p in t]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
    k = (size - 16) / span
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    out = []
    for tex, t in tris:
        (ax, ay, az), (bx, by, bz), (cx_, cy_, cz) = t
        # light from the upper left front: brighter when the triangle faces it
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx_ - ax, cy_ - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
        shade = 0.55 + 0.45 * abs((-0.3 * nx + 0.6 * ny + 0.74 * nz) / ln)
        r, g, b = (color_of(tex) if color_of else None) or flat_color(tex)
        col = "#%02x%02x%02x" % (int(r * shade), int(g * shade), int(b * shade))
        pts = []
        for x, y, _ in t:
            pts += [size / 2 + (x - cx) * k, size / 2 - (y - cy) * k]
        out.append(((az + bz + cz) / 3, pts, col))
    out.sort(key=lambda t: t[0])
    return out


def render(m: Model, yaw: float, pitch: float, size: int, texture_of=None) -> tuple[int, int, bytes]:
    """A model drawn with its textures from a chosen side: (size, size, RGBA). Slow - not for dragging."""
    f = _view(yaw, pitch)
    tris = [(tex, [f(p) for p in pts], uv) for tex, pts, uv in triangles(m)]
    color = bytearray(size * size * 4)
    if not tris:
        return size, size, bytes(color)
    xs = [p[0] for _, t, _ in tris for p in t]
    ys = [p[1] for _, t, _ in tris for p in t]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
    k = (size - 8) / span
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    depth = [-1e30] * (size * size)
    cache: dict[int, object] = {}
    for tex, t, uv in tris:
        if tex not in cache:
            try:
                cache[tex] = texture_of(tex) if (texture_of and tex >= 0) else None
            except Exception:  # noqa: BLE001
                cache[tex] = None
        img = cache[tex]
        fr, fg, fb = flat_color(tex)
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = t
        nx, ny, nz = ((y1 - y0) * (z2 - z0) - (z1 - z0) * (y2 - y0), (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0),
                      (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0))
        # light over the left shoulder, so the shape can be seen on plain surfaces too
        lit = 0.6 + 0.42 * abs(-0.35 * nx + 0.6 * ny + 0.72 * nz) / ((nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0)
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = [(size / 2 + (x - mx) * k, size / 2 - (y - my) * k, z)
                                                     for x, y, z in t]
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            continue
        uv0, uv1, uv2 = uv
        for py in range(max(int(min(ay, by, cy)), 0), min(int(max(ay, by, cy)), size - 1) + 1):
            fy = py + 0.5
            for px in range(max(int(min(ax, bx, cx)), 0), min(int(max(ax, bx, cx)), size - 1) + 1):
                fx = px + 0.5
                w0 = ((bx - fx) * (cy - fy) - (cx - fx) * (by - fy)) / area
                w1 = ((cx - fx) * (ay - fy) - (ax - fx) * (cy - fy)) / area
                w2 = 1.0 - w0 - w1
                if w0 < -0.001 or w1 < -0.001 or w2 < -0.001:
                    continue
                z = w0 * az + w1 * bz + w2 * cz
                at = py * size + px
                if z <= depth[at]:
                    continue
                if img:
                    tw, th, tp = img
                    u = (w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]) % 1.0
                    v = (w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]) % 1.0
                    o = (int(v * th) % th * tw + int(u * tw) % tw) * 4
                    if tp[o + 3] < 96:
                        continue
                    r, g, b = tp[o], tp[o + 1], tp[o + 2]
                else:
                    r, g, b = fr, fg, fb
                depth[at] = z
                color[at * 4:at * 4 + 4] = bytes((min(255, int(r * lit)), min(255, int(g * lit)), min(255, int(b * lit)), 255))
    return size, size, bytes(color)


def shape_of(m: Model) -> str:
    """Rough kind by the bounding box: "flat" (ground, water, paths), "tall" (trees, poles, walls),
    "small" (flowers, stones, props) or "large" (houses, rocks)."""
    x0, y0, z0, x1, y1, z1 = m.box
    w, h, d = x1 - x0, y1 - y0, z1 - z0
    side = max(w, d)
    if h < 0.15 * max(side, 0.01) or h < 0.05:
        return "flat"
    if side < 2.0 and h < 2.5:
        return "small"
    if h > 1.6 * side:
        return "tall"
    return "large"


def write_obj(path: str, items, texture_of=None, png=None) -> dict:
    """Wavefront OBJ (+ .mtl and the textures as PNG next to it) for Blender, Unity and the like.

    items: [(name, Model, transform or None)], transform(point) -> point puts a model into the map.
    png(w, h, rgba) -> bytes writes a texture.  x to the right, y up, z towards the viewer - the same as OBJ and
    as the minimaps of the game, so nothing is mirrored.  Returns counts: {vertices, triangles, textures}."""
    import os
    base = os.path.splitext(path)[0]
    mtl_name = os.path.basename(base) + ".mtl"
    used: dict[int, bool] = {}
    nv = nt = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# NosTale File Tools\nmtllib {mtl_name}\n")
        for name, m, tf in items:
            f.write(f"o {name}\n")
            current = None
            for tex, pts, uvs in triangles(m):
                if tf:
                    pts = [tf(p) for p in pts]
                if tex != current:
                    f.write(f"usemtl tex_{tex if tex >= 0 else 'none'}\n")
                    current = tex
                    used.setdefault(tex, False)
                for (x, y, z), (u, v) in zip(pts, uvs):
                    f.write(f"v {x:.4f} {y:.4f} {z:.4f}\nvt {u:.5f} {1 - v:.5f}\n")
                f.write(f"f {nv + 1}/{nv + 1} {nv + 2}/{nv + 2} {nv + 3}/{nv + 3}\n")
                nv += 3
                nt += 1
    textures = 0
    with open(base + ".mtl", "w", encoding="utf-8", newline="\n") as f:
        for tex in used:
            name = f"tex_{tex if tex >= 0 else 'none'}"
            f.write(f"newmtl {name}\nKd 0.8 0.8 0.8\nKa 1 1 1\nillum 1\n")
            img = None
            if tex >= 0 and texture_of and png:
                try:
                    img = texture_of(tex)
                except Exception:  # noqa: BLE001
                    img = None
            if img:
                file = f"{os.path.basename(base)}_{name}.png"
                with open(os.path.join(os.path.dirname(path), file), "wb") as t:
                    t.write(png(*img))
                f.write(f"map_Kd {file}\nmap_d {file}\n")
                textures += 1
            f.write("\n")
    return {"vertices": nv, "triangles": nt, "textures": textures}


def picture_axes(m) -> tuple[tuple, tuple] | None:
    """Where the picture lies on a model: the way its u and its v grow in model space (not one long), or None when there is no picture."""
    us, vs = [0.0] * 3, [0.0] * 3
    for _tex, (a, b, c), ((u0, v0), (u1, v1), (u2, v2)) in triangles(m):
        du1, dv1, du2, dv2 = u1 - u0, v1 - v0, u2 - u0, v2 - v0
        det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-9:
            continue
        s = 1 if det > 0 else -1
        for i in range(3):
            e1, e2 = b[i] - a[i], c[i] - a[i]
            us[i] += s * (e1 * dv2 - e2 * dv1)
            vs[i] += s * (e2 * du1 - e1 * du2)
    return (tuple(us), tuple(vs)) if any(us) or any(vs) else None


def face_quat(m) -> list[float] | None:
    """The turn (x, y, z, w) that lays the picture of a flat model upright into the x-y plane, looking to +z. For things that
    always look at the camera."""
    axes = picture_axes(m)
    if not axes:
        return None
    u, v = axes
    ln = lambda a: sum(c * c for c in a) ** .5  # noqa: E731
    if ln(u) < 1e-9 or ln(v) < 1e-9:
        return None
    u = [c / ln(u) for c in u]
    up = [-c for c in v]
    d = sum(a * b for a, b in zip(u, up))
    up = [a - d * b for a, b in zip(up, u)]
    if ln(up) < 1e-9:
        return None
    up = [c / ln(up) for c in up]
    n = [u[1] * up[2] - u[2] * up[1], u[2] * up[0] - u[0] * up[2], u[0] * up[1] - u[1] * up[0]]
    r = (u, up, n)                                           # rows: what goes to x, to y, to z
    t = r[0][0] + r[1][1] + r[2][2]
    if t > 0:
        s = (t + 1) ** .5 * 2
        q = [(r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s, s / 4]
    else:
        i = max(range(3), key=lambda k: r[k][k])
        j, k = (i + 1) % 3, (i + 2) % 3
        s = (1 + r[i][i] - r[j][j] - r[k][k]) ** .5 * 2
        q = [0.0] * 4
        q[i], q[j], q[k], q[3] = s / 4, (r[j][i] + r[i][j]) / s, (r[k][i] + r[i][k]) / s, (r[k][j] - r[j][k]) / s
    return [round(c, 5) for c in q]


def node_transform(node):
    """transform(point) for a map object (Node of maps.Scene): model space -> map space."""
    npos, nquat, ns = node.pos, node.quat, node.scale

    def tf(p):
        a, b, c = rotate(nquat, (p[0] * ns, p[1] * ns, p[2] * ns))
        return a + npos[0], b + npos[1], c + npos[2]
    return tf
