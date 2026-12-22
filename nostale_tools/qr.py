"""QR codes for short texts (byte mode, error correction L, versions 1 to 6). Written from scratch after ISO/IEC 18004."""
from __future__ import annotations

SIZES = {1: (19, 7, 1), 2: (34, 10, 1), 3: (55, 15, 1), 4: (80, 20, 1), 5: (108, 26, 1), 6: (68, 18, 2)}    # data bytes a block, check bytes a block, blocks

_EXP, _LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i], _LOG[_x] = _x, _i
    _x = _x << 1 ^ (0x11D if _x & 128 else 0)
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _check(data: list[int], n: int) -> list[int]:
    """Reed-Solomon check bytes."""
    gen = [1]
    for i in range(n):
        gen = [(gen[j] if j < len(gen) else 0) ^ (_EXP[_LOG[gen[j - 1]] + i] if j else 0) for j in range(len(gen) + 1)]
    rest = list(data) + [0] * n
    for i in range(len(data)):
        f = rest[i]
        if f:
            for j, g in enumerate(gen):
                rest[i + j] ^= _EXP[_LOG[g] + _LOG[f]]
    return rest[-n:]


def matrix(text: str) -> list[list[int]]:
    """Rows of 0 (light) and 1 (dark), without the quiet border."""
    raw = text.encode("utf-8")
    version = next((v for v, (d, _, b) in SIZES.items() if len(raw) + 2 <= d * b), None)
    if version is None:
        raise ValueError("too long for this QR code")
    per, extra, blocks = SIZES[version]
    bits = f"0100{len(raw):08b}" + "".join(f"{c:08b}" for c in raw) + "0000"
    bits = bits[:per * blocks * 8]
    bits += "0" * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [(236, 17)[i % 2] for i in range(per * blocks - len(data))]
    parts = [data[i * per:(i + 1) * per] for i in range(blocks)]
    checks = [_check(p, extra) for p in parts]
    stream = [p[i] for i in range(per) for p in parts] + [c[i] for i in range(extra) for c in checks]
    n = 17 + 4 * version
    m = [[None] * n for _ in range(n)]

    def square(cx, cy, r, dark):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if 0 <= x < n and 0 <= y < n:
                    m[y][x] = int(dark(max(abs(x - cx), abs(y - cy))))
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        square(cx, cy, 4, lambda d: d in (0, 1, 3))
    if version > 1:
        square(n - 7, n - 7, 2, lambda d: d != 1)
    for i in range(8, n - 8):
        m[6][i] = m[i][6] = 1 - i % 2
    for i in range(9):                                       # room for the format, filled in below
        for y, x in ((8, i), (i, 8)):
            if m[y][x] is None:
                m[y][x] = 0
    for i in range(8):
        m[8][n - 1 - i] = m[n - 1 - i][8] = 0
    m[n - 8][8] = 1
    fixed = [[c is not None for c in row] for row in m]
    todo = iter("".join(f"{b:08b}" for b in stream))
    x, up = n - 1, True
    while x > 0:
        x -= x == 6
        for y in range(n - 1, -1, -1) if up else range(n):
            for c in (x, x - 1):
                if m[y][c] is None:
                    m[y][c] = int(next(todo, "0"))
        x, up = x - 2, not up
    masks = (lambda x, y: (x + y) % 2, lambda x, y: y % 2, lambda x, y: x % 3, lambda x, y: (x + y) % 3, lambda x, y: (y // 2 + x // 3) % 2, lambda x, y: x * y % 2 + x * y % 3,
             lambda x, y: (x * y % 2 + x * y % 3) % 2, lambda x, y: ((x + y) % 2 + x * y % 3) % 2)

    def with_mask(k):
        out = [[c ^ (not fixed[y][x] and masks[k](x, y) == 0) for x, c in enumerate(row)] for y, row in enumerate(m)]
        fmt = 8 | k                                          # 01 = level L
        rest = fmt << 10
        for i in range(4, -1, -1):
            if rest >> (i + 10) & 1:
                rest ^= 0x537 << i
        fmt = (fmt << 10 | rest) ^ 0x5412
        for i in range(15):
            b = fmt >> i & 1
            y, x = (i if i < 6 else i + 1, 8) if i < 8 else (8, 7 if i == 8 else 14 - i)
            out[y][x] = b
            y, x = (8, n - 1 - i) if i < 8 else (n - 15 + i, 8)
            out[y][x] = b
        out[n - 8][8] = 1
        return out

    def ugly(q):
        score = 0
        for rows in (q, list(zip(*q))):
            for r in rows:
                run = 1
                for a, b in zip(r, r[1:]):
                    run = run + 1 if a == b else 1
                    score += 3 if run == 5 else run > 5
                s = "".join(map(str, map(int, r)))
                score += 40 * (s.count("10111010000") + s.count("00001011101"))
        score += sum(3 for y in range(n - 1) for x in range(n - 1) if q[y][x] == q[y][x + 1] == q[y + 1][x] == q[y + 1][x + 1])
        return score + 10 * int(abs(sum(map(sum, q)) * 20 / (n * n) - 10))
    return [[int(c) for c in row] for row in min((with_mask(k) for k in range(8)), key=ugly)]


def rgba(text: str, scale: int = 6, border: int = 4) -> tuple[int, int, bytes]:
    m = matrix(text)
    n = len(m) + 2 * border
    light, dark = b"\xff\xff\xff\xff" * scale, b"\x14\x16\x1b\xff" * scale
    out = []
    for y in range(n):
        row = m[y - border] if 0 <= y - border < len(m) else [0] * len(m)
        line = light * border + b"".join(dark if c else light for c in row) + light * border
        out.append(line * scale)
    return n * scale, n * scale, b"".join(out)
