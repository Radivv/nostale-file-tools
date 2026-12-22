"""The interface of the game in another colour: blue buttons and dark panels get the new colour, pictures and letters stay readable.
Written from scratch for this project."""
from __future__ import annotations

import array
import colorsys

THEMES = {"gold": ("Gold", 42, 1.0), "green": ("Green", 140, .9), "red": ("Red", 356, .95), "violet": ("Violet", 276, .85), "rose": ("Rose", 330, .75),
          "silver": ("Silver", 215, .12), "ocean": ("Deep sea", 188, .95)}


def recolor(px: bytes, hue: float, strength: float = 1.0, panels: bool = True) -> bytes:
    """hue 0..360; strength: how colourful. panels: the dark grey windows get a touch of the colour too."""
    memo: dict[int, int] = {}
    src = array.array("I", px)
    for c in set(src):
        r, g, b, a = c & 255, c >> 8 & 255, c >> 16 & 255, c >> 24
        if not a:
            memo[c] = c
            continue
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        d = h * 360
        if s > .16 and 186 <= d <= 262:                      # the blue of buttons, bars and frames
            edge = min(1.0, (d - 186) / 8, (262 - d) / 8)    # no hard line between what turns and what stays
            n = colorsys.hsv_to_rgb((hue + (d - 214) * .25) % 360 / 360, min(1.0, s * strength), v if strength > .3 else min(1.0, v * .96))
        elif panels and s <= .3 and v < .36:
            edge = 1.0
            n = colorsys.hsv_to_rgb(hue / 360, .34 * strength, v * 1.06)
        else:
            memo[c] = c
            continue
        new = [round(255 * (o + (x - o) * edge)) for o, x in zip((r / 255, g / 255, b / 255), n)]
        memo[c] = max(0, min(255, new[0])) | max(0, min(255, new[1])) << 8 | max(0, min(255, new[2])) << 16 | a << 24
    return array.array("I", [memo[c] for c in src]).tobytes()
