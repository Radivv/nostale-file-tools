"""All maps of a server world on one sheet: a map is put on the side of its neighbour where the portal is, so the sheet
looks like the world the player walks through.  Written from scratch for this project.
"""
from __future__ import annotations

import base64
from html import escape

DIRS = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}


def links(world: dict) -> dict[tuple[int, int], dict]:
    """{(smaller map, larger map): {"ways": {(from, to)}, "at": {map: (x, y)}}}"""
    out: dict[tuple[int, int], dict] = {}
    for p in world.get("portals", []):
        a, b = int(p["map"]), int(p["to_map"])
        if a == b:
            continue
        e = out.setdefault((min(a, b), max(a, b)), {"ways": set(), "at": {}})
        e["ways"].add((a, b))
        e["at"].setdefault(a, (int(p["x"]), int(p["y"])))
        if p.get("to_x") is not None:
            e["at"].setdefault(b, (int(p["to_x"]), int(p["to_y"])))
    return out


def side(at: tuple[int, int] | None, size: tuple[int, int] | None) -> tuple[int, int]:
    """On which side of a map a point lies."""
    if not at or not size:
        return 1, 0
    x, y = at[0] / max(size[0], 1) - 0.5, at[1] / max(size[1], 1) - 0.5
    return ((1 if x > 0 else -1), 0) if abs(x) >= abs(y) else (0, (1 if y > 0 else -1))


def layout(world: dict, size_of) -> dict[int, tuple[int, int]]:
    """{map: (column, row)}. size_of(map) -> (width, height) in cells or None."""
    ln = links(world)
    near: dict[int, list[int]] = {}
    for a, b in ln:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    for m in {int(o["map"]) for k in ("monsters", "npcs") for o in world.get(k, [])}:
        near.setdefault(m, [])
    out: dict[int, tuple[int, int]] = {}
    left = 0
    todo = sorted(near, key=lambda m: (-len(near[m]), m))
    lonely = [m for m in todo if not near[m]]
    for first in [m for m in todo if near[m]]:
        if first in out:
            continue
        got = {first: (0, 0)}
        used, queue = {(0, 0)}, [first]
        while queue:
            m = queue.pop(0)
            cx, cy = got[m]
            for n in sorted(near[m], key=lambda n: (-len(near[n]), n)):
                if n in got:
                    continue
                dx, dy = side(ln[(min(m, n), max(m, n))]["at"].get(m), size_of(m))
                # the first free place in that direction, looking a little to the sides as well
                spot = next((c for far in range(1, 60) for off in range(far) for s in (1, -1)
                             if (c := (cx + dx * far + dy * off * s, cy + dy * far + dx * off * s)) not in used))
                got[n] = spot
                used.add(spot)
                queue.append(n)
        x0, y0 = min(x for x, _ in used), min(y for _, y in used)
        for m, (x, y) in got.items():
            out[m] = (x - x0 + left, y - y0)
        left += max(x for x, _ in used) - x0 + 2
    down = max((y for _, y in out.values()), default=-1) + 2 if out else 0
    wide = max(6, left - 1)
    for i, m in enumerate(sorted(lonely)):
        out[m] = (i % wide, down + i // wide)
    return out


def point(cell: tuple[int, int], at, size, box: float, gap: float) -> tuple[float, float]:
    """Where a spot of a map is on the sheet."""
    x, y = cell[0] * (box + gap) + gap, cell[1] * (box + gap) + gap
    fx, fy = (at[0] / max(size[0], 1), at[1] / max(size[1], 1)) if at and size else (0.5, 0.5)
    return x + min(1, max(0, fx)) * box, y + min(1, max(0, fy)) * box


def svg(world: dict, size_of, name_of, picture_of, title: str = "", box: int = 128, gap: int = 44) -> str:
    """The sheet as one .svg file for a browser: pictures inside, names under them. picture_of(map) -> PNG bytes or None."""
    cells = layout(world, size_of)
    w = (max((c[0] for c in cells.values()), default=0) + 1) * (box + gap) + gap
    h = (max((c[1] for c in cells.values()), default=0) + 1) * (box + gap) + gap + 30
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -30 {w} {h}" width="{w}" height="{h}" '
           f'font-family="Segoe UI,Arial,sans-serif"><rect y="-30" width="{w}" height="{h}" fill="#121419"/>'
           f'<text x="{gap}" y="0" fill="#d6aa4c" font-size="20">{escape(title)}</text>']
    for m, c in cells.items():
        x, y = c[0] * (box + gap) + gap, c[1] * (box + gap) + gap
        out.append(f'<rect x="{x - 2}" y="{y - 2}" width="{box + 4}" height="{box + 4}" fill="#1b1e25" stroke="#2f3440"/>')
        png = picture_of(m)
        if png:
            out.append(f'<image x="{x}" y="{y}" width="{box}" height="{box}" href="data:image/png;base64,'
                       f'{base64.b64encode(png).decode()}"/>')
        out.append(f'<text x="{x + box / 2}" y="{y + box + 16}" fill="#e8eaee" font-size="12" text-anchor="middle">'
                   f'{escape((name_of(m) or "")[:24])}  #{m}</text>')
    for (a, b), e in links(world).items():
        x0, y0 = point(cells[a], e["at"].get(a), size_of(a), box, gap)
        x1, y1 = point(cells[b], e["at"].get(b), size_of(b), box, gap)
        both = len(e["ways"]) > 1
        look = 'stroke="#7cc4ff"' if both else 'stroke="#ff8f7a" stroke-dasharray="6 4"'
        out.append(f'<line x1="{x0:.0f}" y1="{y0:.0f}" x2="{x1:.0f}" y2="{y1:.0f}" {look} stroke-width="2" opacity=".85"/>')
        out += [f'<circle cx="{x:.0f}" cy="{y:.0f}" r="4" fill="#7cc4ff"/>' for x, y in ((x0, y0), (x1, y1))]
    return "".join(out) + "</svg>"
