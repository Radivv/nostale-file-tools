"""3D models of the maps (entries of NStgData*.NOS) - enough of the format to draw a map from above.

Worked out for this project from the game files; checked on all 7,183 models of a 2026 client (the vertex and
index part reads to the byte on every one).  Layout after zlib, little endian:

    6 f32      bounding box (min x, y, z, max x, y, z)
    4 f32      bounding sphere (centre, radius)
    12 bytes   level-of-detail distances and flags
    u16        vertex count n
    n * 3 f32  positions
    n * 2 i16  texture coordinates (32767 = 1.0)
    n * 3 i8   normals
    u16        group count, then per group: u16 index count + u16 indices (triangle list)
    u16        object count, then per object:
                   3 f32 position, 4 i16 rotation (quaternion, 32767 = 1.0), 3 f32 scale, 6 bytes,
                   u16 part count, per part: i32 texture (entry of NStpData, -1 = none; top byte = flags),
                   u8 flag, u16 group number
               (42 bytes + 7 per part; a few bytes after the last object are not understood and not needed)

Archives are picked by the id: NStgData0<id % 4>, NStpData<id % 32 in hex>.
"""
from __future__ import annotations

import struct


class Model:
    def __init__(self, data: bytes) -> None:
        self.box = struct.unpack_from("<6f", data, 0)
        n = struct.unpack_from("<H", data, 0x34)[0]
        p = 0x36
        self.pos = [struct.unpack_from("<3f", data, p + i * 12) for i in range(n)]
        p += n * 12
        self.uv = [(u / 32767.0, v / 32767.0) for u, v in struct.iter_unpack("<hh", data[p:p + n * 4])]
        p += n * 7
        groups = struct.unpack_from("<H", data, p)[0]
        p += 2
        self.groups: list[tuple[int, ...]] = []
        for _ in range(groups):
            ni = struct.unpack_from("<H", data, p)[0]
            self.groups.append(struct.unpack_from(f"<{ni}H", data, p + 2))
            p += 2 + ni * 2
        self.objects: list[dict] = []
        try:
            count = struct.unpack_from("<H", data, p)[0]
            p += 2
            for _ in range(count):
                x, y, z = struct.unpack_from("<3f", data, p)
                quat = struct.unpack_from("<4h", data, p + 12)
                scale = struct.unpack_from("<3f", data, p + 20)
                parts_n = struct.unpack_from("<H", data, p + 38)[0]
                p += 40
                parts = []
                for _ in range(parts_n):
                    tex, flag, group = struct.unpack_from("<iBH", data, p)
                    p += 7
                    parts.append((tex if tex < 0 else tex & 0xFFFFFF, flag, group))
                p += 2
                self.objects.append({"pos": (x, y, z), "quat": quat, "scale": scale, "parts": parts})
        except struct.error:                              # unknown tail: keep what was read
            pass

    def textures(self) -> set[int]:
        return {t for o in self.objects for t, _, _ in o["parts"] if t >= 0}


def rotate(quat, v):
    """v turned by a quaternion given as 4 i16 (x, y, z, w; 32767 = 1.0)."""
    x, y, z, w = (q / 32767.0 for q in quat)
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty, vy + w * ty + z * tx - x * tz, vz + w * tz + x * ty - y * tx)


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
        for obj in m.objects:
            sx, sy, sz = obj["scale"]
            ox, oy, oz = obj["pos"]
            world = []
            for vx, vy, vz in m.pos:
                a, b, c = rotate(obj["quat"], (vx * sx, vy * sy, vz * sz))
                a, b, c = rotate(nquat, ((a + ox) * ns, (b + oy) * ns, (c + oz) * ns))
                world.append(((a + npos[0] - x0) * ppu, b + npos[1], (c + npos[2] - z0) * ppu))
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
