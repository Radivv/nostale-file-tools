"""The effects of skills, items and maps: NSeffData (what happens when), NStgeData (their shapes, same format as models.py)
and NStpeData00-07 (their pictures, number modulo 8 is the file).  Format found by comparing all 3,553 effects of the game;
written from scratch for this project.

    0x00 u32 number, 0x0C u16 how many layers, layers from 0x18, 192 bytes each, then the keys of all layers in order.

A layer: 0x08 / 0x0C how it is mixed with the picture behind it (OpenGL numbers: 0x302 = by alpha, 1 = adds light, 0x303),
0x05 how it stands (1 = turned to the viewer), 0x10 shape, 0x18 part of the effect (0 the start or the arrow, 1 the hit ...), 0x4A frames, 0x4C frames in a second, 0x4E steps in a frame (160),
0x50 start and 0x54 length in milliseconds (-1: for ever), from 0x60 eight tracks: u32 number of keys and two dead pointers.
The keys of a track are all times (u16, in steps) and then all values.
"""
from __future__ import annotations

import struct

HEAD, LAYER = 24, 192
TRACKS = ("turn", "size", "place", "color", "picture", "turn2", "size2", "place2")
VALUES = ("4f", "3f", "3f", "4B", "I", "4f", "3f", "3f")
NONE = 0xFFFFFFFF


class Layer:
    def __init__(self, raw: bytes) -> None:
        self.raw = bytearray(raw)
        self.tracks: list[list[tuple[int, tuple]]] = [[] for _ in TRACKS]

    def _get(self, fmt: str, at: int):
        return struct.unpack_from("<" + fmt, self.raw, at)[0]

    def _set(self, fmt: str, at: int, v) -> None:
        struct.pack_into("<" + fmt, self.raw, at, v)

    blend = property(lambda s: (s._get("I", 8), s._get("I", 12)),
                     lambda s, v: (s._set("I", 8, v[0]), s._set("I", 12, v[1])))
    shape = property(lambda s: s._get("I", 0x10), lambda s, v: s._set("I", 0x10, v))
    stands = property(lambda s: s.raw[5], lambda s, v: s._set("B", 5, v))
    part = property(lambda s: s.raw[0x18], lambda s, v: s._set("B", 0x18, v))
    frames = property(lambda s: s._get("H", 0x4A), lambda s, v: s._set("H", 0x4A, v))
    rate = property(lambda s: s._get("H", 0x4C), lambda s, v: s._set("H", 0x4C, v))
    steps = property(lambda s: s._get("H", 0x4E), lambda s, v: s._set("H", 0x4E, v))
    start = property(lambda s: s._get("i", 0x50), lambda s, v: s._set("i", 0x50, v))
    length = property(lambda s: s._get("i", 0x54), lambda s, v: s._set("i", 0x54, v))

    def pictures(self) -> list[int]:
        return sorted({v[0] for _, v in self.tracks[4]})


class Effect:
    def __init__(self, data: bytes) -> None:
        self.head = bytearray(data[:HEAD])
        n = struct.unpack_from("<H", data, 12)[0]
        p = HEAD + LAYER * n
        if p > len(data):
            raise ValueError("this is not an effect")
        self.layers = []
        for i in range(n):
            at = HEAD + LAYER * i
            layer = Layer(data[at:at + LAYER])
            for t, fmt in enumerate(VALUES):
                count = struct.unpack_from("<I", layer.raw, 0x60 + 12 * t)[0]
                times = struct.unpack_from(f"<{count}H", data, p)
                p += 2 * count
                size = struct.calcsize("<" + fmt)
                layer.tracks[t] = [(times[k], struct.unpack_from("<" + fmt, data, p + k * size)) for k in range(count)]
                p += count * size
            self.layers.append(layer)
        self.tail = data[p:]

    @property
    def number(self) -> int:
        return struct.unpack_from("<I", self.head, 0)[0]

    @number.setter
    def number(self, v: int) -> None:
        struct.pack_into("<I", self.head, 0, v)

    def to_bytes(self) -> bytes:
        struct.pack_into("<H", self.head, 12, len(self.layers))
        rows, keys = bytearray(self.head), bytearray()
        for layer in self.layers:
            for t, fmt in enumerate(VALUES):
                track = layer.tracks[t]
                struct.pack_into("<I", layer.raw, 0x60 + 12 * t, len(track))
                keys += struct.pack(f"<{len(track)}H", *(k for k, _ in track))
                for _, v in track:
                    keys += struct.pack("<" + fmt, *v)
            rows += layer.raw
        return bytes(rows + keys + self.tail)

    def length(self) -> int:
        """Milliseconds until the last layer that ends is over; what never ends counts with its own animation."""
        out = 0
        for x in self.layers:
            own = x.frames * 1000 // max(1, x.rate)
            out = max(out, max(0, x.start) + (x.length if x.length >= 0 else own))
        return max(200, min(20000, out))

    def pictures(self, shape_of=None) -> list[int]:
        """Pictures named by the layers; with shape_of also those of shapes whose layer names none."""
        out = {p for x in self.layers for p in x.pictures()}
        if shape_of:
            for x in self.layers:
                if not x.tracks[4] and x.shape != NONE and (m := shape_of(x.shape)) is not None:
                    out |= m.textures()
        return sorted(out)

    def shapes(self) -> list[int]:
        return sorted({x.shape for x in self.layers if x.shape != NONE})
