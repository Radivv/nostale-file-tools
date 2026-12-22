"""Icons drawn and maps furnished from a description: what the AI is told, what it may answer with, and the drawing of its shapes.
Nothing here talks to a service; assistant.Talk does, with the user's own key. Written from scratch for this project."""
from __future__ import annotations

import math
import re

SIDE = 64

ICON_SYSTEM = f"""You draw icons for the items and skills of a colourful fantasy role-playing game (soft light from the upper left, clear silhouette, rich colours, \
painted look). You draw with the tool `draw` on a square of {SIDE} x {SIDE} points, 0, 0 is the upper left corner, transparent where nothing is drawn. \
Shapes are drawn in the order you give them, later ones on top.

- Fill nearly the whole square with one single thing; at 32 pixels it still has to be recognised.
- Build it from 12 to 60 shapes: a dark outline shape underneath, the body, lighter and darker parts for the form, one small bright highlight.
- Use `to` for a second colour, so surfaces are not flat.
- No letters, no frame, no background. No characters, logos or designs of existing brands, games or films; draw your own version of the kind of thing.
- Call `draw` once with the whole picture, then say in one short sentence what you drew. Asked for a change, call `draw` again with the whole new picture.
- Answer in the language of the user."""

ICON_TOOLS = [{"name": "draw", "description": "Draw the whole icon.", "input_schema": {"type": "object", "properties": {"shapes": {"type": "array", "items": {"type": "object", "properties": {
    "kind": {"type": "string", "enum": ["polygon", "ellipse", "line"]},
    "points": {"type": "array", "items": {"type": "number"}, "description": "polygon and line: x1, y1, x2, y2, ...; ellipse: middle x, middle y, radius x, radius y"},
    "turn": {"type": "number", "description": "ellipse: degrees"},
    "width": {"type": "number", "description": "line: how thick"},
    "color": {"type": "string", "description": "#rrggbb"},
    "to": {"type": "string", "description": "#rrggbb at the other end of the shape"},
    "angle": {"type": "number", "description": "direction from color to `to`: 0 = left to right, 90 = top to bottom"},
    "opacity": {"type": "number", "description": "0 to 1"}}, "required": ["kind", "points", "color"]}}}, "required": ["shapes"]}}]

MAP_SYSTEM = """You furnish a map of a colourful fantasy role-playing game from the wish of its owner. You see the map as a small plan and propose steps with the tool `steps`; \
the owner looks at the list and applies it. Nothing changes before that.

- Coordinates are cells of the walk grid, 0, 0 is the upper left corner. Plant and dig only where the plan shows free ground.
- Keep ways between the portals free, and leave open places where players can fight and talk.
- `plant` takes trees or small things (flowers, stones, bushes) from another map of the game: choose maps from the list whose names fit the wish.
- Fewer, well placed groups look better than an even carpet. Up to 20 steps.
- Call `steps` once, then say in two or three short sentences what the place will look like. Asked for a change, call it again with the whole new list.
- Answer in the language of the user, in plain words."""


def map_tools(moods, looks, seasons) -> list[dict]:
    return [{"name": "steps", "description": "The whole list of steps.", "input_schema": {"type": "object", "properties": {"steps": {"type": "array", "items": {"type": "object", "properties": {
        "do": {"type": "string", "enum": ["season", "light", "pond", "waterfall", "plant"]},
        "season": {"type": "string", "enum": list(seasons)}, "light": {"type": "string", "enum": list(moods)},
        "x": {"type": "integer"}, "y": {"type": "integer"},
        "width": {"type": "integer", "description": "pond, waterfall: cells"}, "depth": {"type": "integer", "description": "pond: cells"},
        "look": {"type": "string", "enum": list(looks), "description": "pond"}, "height": {"type": "number", "description": "waterfall: 3 to 20"},
        "what": {"type": "string", "enum": ["tall", "small"], "description": "plant: trees or small things"},
        "from_map": {"type": "integer", "description": "plant: the map they are taken from"},
        "count": {"type": "integer"}, "radius": {"type": "integer", "description": "plant: cells around x, y"}}, "required": ["do"]}}}, "required": ["steps"]}}]


def plan_of(cells, marks=(), side: int = 40) -> str:
    """The walk grid as letters: . free, # blocked, P a portal, N somebody. Every letter stands for a square of cells."""
    step = max(1, math.ceil(max(cells.w, cells.h) / side))
    rows = []
    for y in range(0, cells.h, step):
        row = ""
        for x in range(0, cells.w, step):
            part = [cells.cells[yy * cells.w + xx] & 1 for yy in range(y, min(cells.h, y + step)) for xx in range(x, min(cells.w, x + step))]
            row += "#" if sum(part) * 2 > len(part) else "."
        rows.append(row)
    for kind, x, y in marks:
        if 0 <= x < cells.w and 0 <= y < cells.h:
            r = rows[y // step]
            rows[y // step] = r[:x // step] + kind + r[x // step + 1:]
    return f"The map has {cells.w} x {cells.h} cells; every sign stands for {step} x {step} cells (# blocked, . free, P portal, N somebody):\n" + "\n".join(rows)


def _color(text) -> tuple[int, int, int]:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(text).strip())
    if not m:
        raise ValueError(f"{text!r} is no colour like #ffaa00")
    return tuple(int(m[1][i:i + 2], 16) for i in (0, 2, 4))


def _outline(s: dict) -> list[tuple[float, float]]:
    p = [float(v) for v in s["points"]]
    kind = s["kind"]
    if any(not -200 <= v <= 300 for v in p):
        raise ValueError("points have to lie on the picture")
    if kind == "ellipse":
        if len(p) < 4 or p[2] <= 0 or p[3] <= 0:
            raise ValueError("an ellipse needs middle x, middle y, radius x, radius y")
        a = math.radians(float(s.get("turn") or 0))
        c, n = (math.cos(a), math.sin(a)), 40
        return [(p[0] + math.cos(t) * p[2] * c[0] - math.sin(t) * p[3] * c[1], p[1] + math.cos(t) * p[2] * c[1] + math.sin(t) * p[3] * c[0]) for t in (2 * math.pi * i / n for i in range(n))]
    pts = list(zip(p[::2], p[1::2]))
    if kind == "polygon":
        if len(pts) < 3:
            raise ValueError("a polygon needs three points or more")
        return pts
    raise ValueError(f"{kind!r} is no shape")


def _fill(polys: list[list[tuple[float, float]]], n: int) -> dict[int, list[tuple[int, int]]]:
    """{row: [(from, to)]} of polygons on a grid of n x n; all of them together are one shape."""
    out: dict[int, list] = {}
    for poly in polys:
        lo, hi = max(0, math.floor(min(y for _, y in poly))), min(n - 1, math.ceil(max(y for _, y in poly)))
        for y in range(lo, hi + 1):
            at, xs = y + .5, []
            for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
                if (y0 <= at) != (y1 <= at):
                    xs.append(x0 + (at - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                a, b = max(0, round(a)), min(n, round(b))
                if a < b:
                    out.setdefault(y, []).append((a, b))
    return out


def paint(shapes: list[dict], side: int = 128, fine: int = 3) -> tuple[int, int, bytes]:
    """The shapes as a picture of side x side, with soft edges."""
    if not isinstance(shapes, list) or not shapes:
        raise ValueError("there are no shapes")
    n, k = side * fine, side * fine / SIDE
    px = [[0.0] * (n * 4) for _ in range(n)]                 # colour already times cover
    for s in shapes[:200]:
        color, to = _color(s["color"]), _color(s["to"]) if s.get("to") else None
        see = max(0.0, min(1.0, float(1 if s.get("opacity") is None else s["opacity"])))
        if s.get("kind") == "line":
            p = [float(v) for v in s["points"]]
            pts, w = list(zip(p[::2], p[1::2])), max(.3, float(s.get("width") or 1)) / 2
            if len(pts) < 2:
                raise ValueError("a line needs two points or more")
            polys = [[(x + math.cos(t) * w, y + math.sin(t) * w) for t in (math.pi * i / 6 for i in range(12))] for x, y in pts]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                d = math.dist((x0, y0), (x1, y1)) or 1
                dx, dy = (y0 - y1) / d * w, (x1 - x0) / d * w
                polys.append([(x0 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1 - dx, y1 - dy), (x0 - dx, y0 - dy)])
        else:
            polys = [_outline(s)]
        polys = [[(x * k, y * k) for x, y in poly] for poly in polys]
        a = math.radians(float(s.get("angle") if s.get("angle") is not None else 90))
        ca, sa = math.cos(a), math.sin(a)
        on = [x * ca + y * sa for poly in polys for x, y in poly]
        lo, span = min(on), (max(on) - min(on)) or 1
        for y, runs in _fill(polys, n).items():
            line, done = px[y], bytearray(n)
            for x0, x1 in runs:
                for x in range(x0, x1):
                    if done[x]:                              # the pieces of a line lie on each other
                        continue
                    done[x] = 1
                    c = color
                    if to:
                        t = max(0.0, min(1.0, (x * ca + y * sa - lo) / span))
                        c = [u + (v - u) * t for u, v in zip(color, to)]
                    i, rest = x * 4, 1 - see
                    line[i] = line[i] * rest + c[0] * see
                    line[i + 1] = line[i + 1] * rest + c[1] * see
                    line[i + 2] = line[i + 2] * rest + c[2] * see
                    line[i + 3] = line[i + 3] * rest + 255 * see
    out = bytearray()
    for y in range(0, n, fine):
        rows = px[y:y + fine]
        for x in range(0, n * 4, fine * 4):
            r = g = b = al = 0.0
            for row in rows:
                for i in range(x, x + fine * 4, 4):
                    r += row[i]
                    g += row[i + 1]
                    b += row[i + 2]
                    al += row[i + 3]
            out += bytes((round(min(255, r * 255 / al)), round(min(255, g * 255 / al)), round(min(255, b * 255 / al)), round(al / (fine * fine)))) if al > .5 else b"\0\0\0\0"
    return side, side, bytes(out)
