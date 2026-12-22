"""What moves on the maps: NSedData (colours), NSemData (sliding and growing), NSesData (pictures one after the other).

An object of the kind "effect" in NStuData names one of each, -1 = none (maps.EXTRA3).  Format found by comparing all 95
entries with the maps that use them; written from scratch for this project.

    head     u16 first frame (0), u16 last frame, u16 frames in a second, u16 steps in a frame
    colours  u16 number of keys, keys: u16 time in steps, u8 blue, green, red, alpha
    pictures u16 number of keys, keys: u16 time, u32 number of the texture
    sliding  u32 x 3: where three tracks begin; each u16 number of keys, then the keys
             1: u16 time, f32 x 2 how far the picture is pushed (1 = once around)   2: never used in the game   3: u16 time, f32 x 3 size
"""
from __future__ import annotations

import math
import struct

FILES = {"color": "NSedData.NOS", "move": "NSemData.NOS", "pictures": "NSesData.NOS"}
SLOT = {"color": 0, "move": 1, "pictures": 2}                # where maps.Node.extra3 has the number
# on the map: x to the right, y up, z to the front
WAYS = {"down": (0, -1, 0), "up": (0, 1, 0), "to the right": (1, 0, 0), "to the left": (-1, 0, 0), "to the front": (0, 0, 1), "to the back": (0, 0, -1)}
HEAD = struct.Struct("<4H")


class Anim:
    """keys: [(time in steps, values)]; colours as (red, green, blue, alpha)."""

    def __init__(self, kind: str, last: int = 49, rate: int = 10, steps: int = 100) -> None:
        self.kind, self.last, self.rate, self.steps = kind, last, rate, steps
        self.keys: list[tuple[int, tuple]] = []              # colours, or pictures, or how far it slides
        self.sizes: list[tuple[int, tuple]] = []

    @property
    def seconds(self) -> float:
        return (self.last + 1) / max(1, self.rate)

    def second(self, step: int) -> float:
        return step / max(1, self.steps * self.rate)


def read(kind: str, data: bytes) -> Anim:
    first, last, rate, steps = HEAD.unpack_from(data)
    a = Anim(kind, last, rate, steps)
    if first:
        raise ValueError("an animation that does not start at 0")
    if kind != "move":
        n = struct.unpack_from("<H", data, 8)[0]
        if len(data) != 10 + 6 * n:
            raise ValueError("this is not such an animation")
        for i in range(n):
            t, v = struct.unpack_from("<H4s", data, 10 + 6 * i)
            a.keys.append((t, (v[2], v[1], v[0], v[3]) if kind == "color" else struct.unpack("<I", v)))
        return a
    at = struct.unpack_from("<3I", data, 8)
    counts = [struct.unpack_from("<H", data, x)[0] for x in at]
    if at != (20, 22 + 10 * counts[0], 24 + 10 * counts[0]) or counts[1] or len(data) != at[2] + 2 + 14 * counts[2]:
        raise ValueError("this is not such an animation")
    a.keys = [(k[0], k[1:]) for i in range(counts[0]) for k in [struct.unpack_from("<H2f", data, 22 + 10 * i)]]
    a.sizes = [(k[0], k[1:]) for i in range(counts[2]) for k in [struct.unpack_from("<H3f", data, at[2] + 2 + 14 * i)]]
    return a


def write(a: Anim) -> bytes:
    out = HEAD.pack(0, a.last, a.rate, a.steps)
    if a.kind == "color":
        return out + struct.pack("<H", len(a.keys)) + b"".join(struct.pack("<H4B", t, b, g, r, al) for t, (r, g, b, al) in a.keys)
    if a.kind == "pictures":
        return out + struct.pack("<H", len(a.keys)) + b"".join(struct.pack("<HI", t, *v) for t, v in a.keys)
    n = len(a.keys)
    return (out + struct.pack("<3I", 20, 22 + 10 * n, 24 + 10 * n) + struct.pack("<H", n) + b"".join(struct.pack("<H2f", t, *v) for t, v in a.keys)
            + struct.pack("<HH", 0, len(a.sizes)) + b"".join(struct.pack("<H3f", t, *v) for t, v in a.sizes))


def _timed(kind: str, seconds: float) -> tuple[Anim, int]:
    """An empty animation of this length, 10 to 30 frames in a second as the game has it, and its last step."""
    if not .05 <= seconds <= 600:
        raise ValueError("a time from 0.05 to 600 seconds is needed")
    rate = 30 if seconds < 5 else 10
    frames = max(1, round(seconds * rate))
    steps = min(160, 60000 // frames)
    return Anim(kind, frames - 1, rate, max(1, steps)), frames * max(1, steps)


def slide(du: float, dv: float, seconds: float) -> Anim:
    """The picture runs du, dv times around in this time, again and again."""
    a, end = _timed("move", seconds)
    a.keys = [(0, (-du if du else 0.0, -dv if dv else 0.0)), (end, (0.0, 0.0))]
    return a


def way(axes, du: float, dv: float) -> tuple[str, float]:
    """Pushing a picture that lies along these axes (models.picture_axes) by du, dv lets it run which way? -> (word, how exactly 0-1)"""
    go = [-du * a - dv * b for a, b in zip(*axes)]
    n = math.hypot(*go) or 1.0
    return max(((w, sum(a * b for a, b in zip(go, d)) / n) for w, d in WAYS.items()), key=lambda x: x[1])


def breathe(size: float, seconds: float) -> Anim:
    a, end = _timed("move", seconds)
    a.sizes = [(0, (1.0, 1.0, 1.0)), (end // 2, (size,) * 3), (end, (1.0, 1.0, 1.0))]
    return a


def colors(values: list[tuple[int, int, int, int]], seconds: float) -> Anim:
    """From colour to colour and back to the first."""
    if not values:
        raise ValueError("colours are needed")
    a, end = _timed("color", seconds)
    row = [*values, values[0]] if len(values) > 1 else values
    a.keys = [(end * i // max(1, len(row) - 1), tuple(v)) for i, v in enumerate(row)]
    return a


def pictures(textures: list[int], seconds: float) -> Anim:
    if not textures:
        raise ValueError("pictures are needed")
    a, end = _timed("pictures", seconds)
    a.keys = [(end * i // len(textures), (t,)) for i, t in enumerate(textures)]
    return a


def page(a: Anim) -> dict:
    """For the 3D page, times in seconds: T one round, k keys, s sizes."""
    out = {"T": round(a.seconds, 4), "k": [[round(a.second(t), 4), *(round(x, 5) for x in v)] for t, v in a.keys]}
    if a.sizes:
        out["s"] = [[round(a.second(t), 4), *(round(x, 5) for x in v)] for t, v in a.sizes]
    return out
