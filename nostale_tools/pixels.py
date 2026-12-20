"""Small picture helpers on RGBA bytes: change of colour and smooth 2x enlarging (no outside libraries).

Written from scratch for this project; Scale2x is the public EPX / AdvMAME2x rule.
"""
from __future__ import annotations

import colorsys


def recolor(rgba: bytes, hue_deg: float = 0.0, saturation: float = 1.0, brightness: float = 1.0) -> bytes:
    """Turn the hue by hue_deg degrees and scale saturation / brightness. Transparency is kept."""
    out = bytearray(rgba)
    cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    shift = (hue_deg % 360) / 360.0
    for i in range(0, len(out), 4):
        if not out[i + 3]:
            continue
        c = (out[i], out[i + 1], out[i + 2])
        n = cache.get(c)
        if n is None:
            h, s, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
            r, g, b = colorsys.hsv_to_rgb((h + shift) % 1.0, min(1.0, s * saturation), min(1.0, v * brightness))
            n = cache[c] = (int(r * 255 + 0.5), int(g * 255 + 0.5), int(b * 255 + 0.5))
        out[i], out[i + 1], out[i + 2] = n
    return bytes(out)


def scale2x(w: int, h: int, rgba: bytes) -> tuple[int, int, bytes]:
    """Twice the size with smoothed diagonals instead of blocky pixels: (2w, 2h, RGBA)."""
    px = [rgba[i:i + 4] for i in range(0, w * h * 4, 4)]
    out = [b""] * (4 * w * h)
    W = 2 * w
    for y in range(h):
        up, dn = max(y - 1, 0) * w, min(y + 1, h - 1) * w
        row = y * w
        for x in range(w):
            p = px[row + x]
            a, d = px[up + x], px[dn + x]
            c, b = px[row + max(x - 1, 0)], px[row + min(x + 1, w - 1)]
            e0 = e1 = e2 = e3 = p
            if c != b and a != d:
                if c == a:
                    e0 = a
                if a == b:
                    e1 = b
                if d == c:
                    e2 = c
                if b == d:
                    e3 = d
            o = 2 * y * W + 2 * x
            out[o], out[o + 1], out[o + W], out[o + W + 1] = e0, e1, e2, e3
    return W, 2 * h, b"".join(out)


def flood(rgba: bytearray, w: int, h: int, x: int, y: int, color: tuple[int, int, int, int]) -> int:
    """Fill the area of the same colour around x, y. Returns how many pixels changed."""
    i0 = (y * w + x) * 4
    old = bytes(rgba[i0:i0 + 4])
    new = bytes(color)
    if old == new:
        return 0
    todo, n = [(x, y)], 0
    while todo:
        cx, cy = todo.pop()
        if not (0 <= cx < w and 0 <= cy < h):
            continue
        i = (cy * w + cx) * 4
        if rgba[i:i + 4] != old:
            continue
        rgba[i:i + 4] = new
        n += 1
        todo += [(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)]
    return n
