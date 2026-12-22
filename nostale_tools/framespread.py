"""One picture of an animation was changed: do the same to the other pictures.

New colours are learned from the changed picture (this red became that blue). Things that were drawn on it are put onto the
others where the same spot of the figure is found again. Written from scratch for this project."""
from __future__ import annotations

Frame = tuple[int, int, int, int, bytes]                     # width, height, hot spot x, y, RGBA


def learn(old: Frame, new: Frame) -> tuple[dict[bytes, bytes], dict[tuple[int, int], bytes]]:
    """(old colour -> new colour, {(x, y): pixel} drawn by hand). Both pictures must have the same size."""
    if old[:2] != new[:2]:
        raise ValueError("the changed picture has another size than before")
    w, a, b = old[0], old[4], new[4]
    seen: dict[bytes, dict[bytes, int]] = {}
    for i in range(0, len(a), 4):
        if a[i + 3]:
            n = seen.setdefault(a[i:i + 3], {})
            k = b[i:i + 4]
            n[k] = n.get(k, 0) + 1
    # colours that also went where nothing was, or over a colour that mostly stayed, were drawn by hand
    brush = {b[i:i + 3] for i in range(0, len(a), 4) if b[i + 3] and not a[i + 3]}
    for c, to in seen.items():
        if (stay := sum(n for k, n in to.items() if k[:3] == c)) > .3 * sum(to.values()):
            brush |= {k[:3] for k in to if k[:3] != c} if stay else set()
    # the same shift for a colour everywhere it is used: that is a recolouring, not something drawn over it
    colors, total, moved = {}, 0, 0
    for c, to in seen.items():
        best = max(to, key=to.get)
        n = sum(to.values())
        total += n
        if best[:3] != c and best[3] and to[best] >= .7 * n and (best[:3] not in brush or n >= 12 and to[best] >= .9 * n):
            colors[c] = best[:3]
            moved += n
    if moved and moved < 12 and total > 200:                 # a few dots of a colour of their own were painted over
        colors = {}
    drawn = {}
    for i in range(0, len(a), 4):
        p, q = a[i:i + 4], b[i:i + 4]
        if p != q and (p[3] or q[3]) and not (p[3] and colors.get(p[:3]) == q[:3] and p[3] == q[3]):
            drawn[(i // 4 % w, i // 4 // w)] = q
    return colors, drawn


def recolor(px: bytes, colors: dict[bytes, bytes], kept: set[bytes] = frozenset(), reach: int = 30) -> bytes:
    """Colours that were not on the learned picture take the change of the nearest one (unless an unchanged one is nearer)."""
    if not colors:
        return px
    memo: dict[bytes, bytes] = {}
    known = [(c, n) for c, n in colors.items()] + [(c, None) for c in kept]
    out = bytearray(px)
    for i in range(0, len(px), 4):
        if not px[i + 3]:
            continue
        c = px[i:i + 3]
        if c not in memo:
            n = colors.get(c)
            if n is None and c not in kept:
                near, n = min(known, key=lambda k: abs(k[0][0] - c[0]) + abs(k[0][1] - c[1]) + abs(k[0][2] - c[2]))
                d = [c[j] - near[j] for j in range(3)]
                n = bytes(max(0, min(255, n[j] + d[j])) for j in range(3)) if n is not None and sum(map(abs, d)) <= reach else None
            memo[c] = n if n is not None else c
        out[i:i + 3] = memo[c]
    return bytes(out)


def find(old: Frame, drawn, other: Frame, reach: int = 12) -> tuple[int, int, float]:
    """(dx, dy, how badly it fits 0..1): where the surroundings of what was drawn are on another picture."""
    w, h, ox, oy, px = old
    W, H, X, Y, q = other
    x0, x1 = min(x for x, _ in drawn) - 4, max(x for x, _ in drawn) + 4
    y0, y1 = min(y for _, y in drawn) - 3, max(y for _, y in drawn) + 7
    spots = [(x, y) for y in range(max(0, y0), min(h, y1 + 1)) for x in range(max(0, x0), min(w, x1 + 1))]
    spots = spots[::max(1, len(spots) // 260)]
    probe = [(x, y, px[(y * w + x) * 4:(y * w + x) * 4 + 4]) for x, y in spots]
    solid = sum(1 for p in probe if p[2][3])
    bx, by = X - ox, Y - oy                                  # both hot spots on one point
    if not solid:
        return bx, by, 1.0
    best = (1e18, 0, 0)
    for r in range(reach + 1):                               # nearest first: a tie goes to the smaller step
        for dy in range(-r, r + 1):
            for dx in (range(-r, r + 1) if abs(dy) == r else (-r, r)):
                cost, sx, sy = (abs(dx) + abs(dy)) * 8, bx + dx, by + dy
                for x, y, c in probe:
                    a, b = x + sx, y + sy
                    if 0 <= a < W and 0 <= b < H:
                        k = (b * W + a) * 4
                        if q[k + 3] and c[3]:
                            cost += abs(q[k] - c[0]) + abs(q[k + 1] - c[1]) + abs(q[k + 2] - c[2])
                        elif bool(q[k + 3]) != bool(c[3]):
                            cost += 300
                    elif c[3]:
                        cost += 300
                    if cost >= best[0]:
                        break
                else:
                    best = (cost, sx, sy)
    return best[1], best[2], min(1.0, best[0] / (len(probe) * 300))


def put(frame: Frame, drawn, dx: int, dy: int) -> Frame:
    """Draw it onto a picture; the picture grows when it is too small, the hot spot stays under the same point."""
    w, h, x, y, px = frame
    xs, ys = [a + dx for a, _ in drawn], [b + dy for _, b in drawn]
    left, top = max(0, -min(xs)), max(0, -min(ys))
    W, H = max(w, max(xs) + 1) + left, max(h, max(ys) + 1) + top
    out = bytearray(W * H * 4)
    for r in range(h):
        k = ((r + top) * W + left) * 4
        out[k:k + w * 4] = px[r * w * 4:(r + 1) * w * 4]
    for (a, b), c in drawn.items():
        k = ((b + dy + top) * W + a + dx + left) * 4
        out[k:k + 4] = c
    return W, H, x + left, y + top, bytes(out)


def spread(old: Frame, frames: list[Frame], index: int, colors_on: bool = True, drawn_on: bool = True) -> list[tuple[Frame, float]]:
    """frames[index] was changed from `old`. -> [(new frame, how sure 0..1)] for all of them."""
    colors, drawn = learn(old, frames[index])
    kept = {old[4][i:i + 3] for i in range(0, len(old[4]), 4) if old[4][i + 3]} - set(colors)
    out = []
    for i, f in enumerate(frames):
        if i == index or not f[0] or not f[1]:
            out.append((f, 1.0))
            continue
        new, sure = f, 1.0
        if drawn_on and drawn:
            dx, dy, bad = find(old, drawn, f)
        if colors_on and colors:
            new = (*f[:4], recolor(f[4], colors, kept))
        if drawn_on and drawn:
            new, sure = put(new, drawn, dx, dy), max(0.0, 1 - 2.2 * bad)
        out.append((new, sure))
    return out
