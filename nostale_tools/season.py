"""Another season for the pictures on a map: grass and leaves get the colours of winter, autumn or spring, walls and people stay.
Written from scratch for this project."""
from __future__ import annotations

import colorsys

SEASONS = {"winter": "Winter", "autumn": "Autumn", "spring": "Spring"}


def _green(r: int, g: int, b: int) -> bool:
    """Grass, moss or leaves (from yellow-green to blue-green, not grey)."""
    top, low = max(r, g, b), min(r, g, b)
    if top - low < .13 * top or top < 18 or low == b == top:
        return False
    if g == top:
        return (b - r) < .62 * (top - low)                   # hue below ~157
    return r == top and (g - b) > .86 * (top - low)          # hue above ~52: yellow with a green touch


def green_share(px: bytes) -> tuple[float, float]:
    """(part of the visible picture that is green, part that is see-through) - on a sample of the pixels."""
    n = len(px) // 4
    step = max(1, n // 3000)
    seen = green = 0
    count = 0
    for i in range(0, n, step):
        count += 1
        r, g, b, a = px[i * 4:i * 4 + 4]
        if a > 90:
            seen += 1
            green += _green(r, g, b)
    return green / seen if seen else 0.0, 1 - seen / count if count else 0.0


def _winter(r, g, b, ground, green):
    lum = (.3 * r + .59 * g + .11 * b) / 255
    if ground:
        k = min(1.0, .60 + .62 * lum)
        t = 1.0 if green else .74
    else:                                                    # a tree: snow lies where the light falls, the rest is a cold dark green
        k = min(1.0, .74 + .5 * lum)
        t = max(0.0, min(1.0, (lum - .10) / .22))
        t = t * t * (3 - 2 * t)
        grey = 255 * lum
        r, g, b = r * .45 + grey * .4, g * .5 + grey * .4, b * .6 + grey * .5
    snow = (238 * k, 244 * k, 255 * k)
    return tuple(c + (s - c) * t for c, s in zip((r, g, b), snow))


def _turned(r, g, b, hue, sat, light, keep=.25):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h = (hue + (h * 360 - 95) * keep) % 360 / 360
    return tuple(255 * c for c in colorsys.hsv_to_rgb(h, min(1.0, s * sat), min(1.0, v * light)))


def change(px: bytes, season: str, ground: bool, variety: int = 0, leaves: bool = False) -> bytes:
    """The picture in another season. variety: a number of the picture, so that not every tree gets the same colour.
    leaves: nothing but leaves is on it, so grey and brown spots are leaves in the shade."""
    memo: dict[int, int] = {}
    v = variety % 5

    def one(c: int) -> int:
        r, g, b, a = c & 255, c >> 8 & 255, c >> 16 & 255, c >> 24
        green = leaves or _green(r, g, b)
        if season == "winter":
            new = _winter(r, g, b, ground, green) if green or ground else (r, g, b)
        elif not green:
            new = (r, g, b)
        elif season == "autumn":
            new = _turned(r, g, b, 50, .72, 1.02) if ground else _turned(r, g, b, (44, 22, 34, 12, 28)[v], 1.2, 1.18)
        else:
            new = _turned(r, g, b, 96, 1.08, 1.1, .6) if ground or v not in (1, 3) else _turned(r, g, b, 338, .55, 1.5)
        r, g, b = (max(0, min(255, round(x))) for x in new)
        return r | g << 8 | b << 16 | a << 24
    import array
    src = array.array("I", px)
    for c in set(src):
        memo[c] = one(c)
    return array.array("I", [memo[c] for c in src]).tobytes()


def light(px: bytes, season: str) -> bytes:
    """The light picture of the ground (it is multiplied with the ground, so its grass and sand colours show through snow)."""
    memo: dict[int, int] = {}
    import array
    src = array.array("I", px)
    for c in set(src):
        r, g, b = c & 255, c >> 8 & 255, c >> 16 & 255
        if season == "winter":
            lum = (.3 * r + .59 * g + .11 * b) / 255
            k = min(1.0, .34 + .95 * lum)                    # shadows stay, colours go; sand keeps a hint of warmth
            warm = max(0.0, min(1.0, (r - g) / 70))
            new = (250 * k, (250 - 6 * warm) * k, (255 - 26 * warm) * k)
        elif _green(r, g, b):
            new = _turned(r, g, b, 50, .8, 1.05) if season == "autumn" else _turned(r, g, b, 96, 1.05, 1.06, .7)
        else:
            new = (r, g, b)
        r, g, b = (max(0, min(255, round(x))) for x in new)
        memo[c] = r | g << 8 | b << 16 | c & 0xFF000000
    return array.array("I", [memo[c] for c in src]).tobytes()
