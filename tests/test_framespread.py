"""A change of one frame on the others: a small figure that walks."""
from nostale_tools import framespread as fs

RED, DARK, SKIN, HAT = b"\xc8\x20\x20", b"\x80\x10\x10", b"\xf0\xc0\x90", b"\xff\xff\x00\xff"


def figure(dx, dy, w=40, h=40, red=RED):
    """Head at (14 + dx, 8 + dy), coat below, legs."""
    px = bytearray(w * h * 4)
    for y in range(8, 30):
        for x in range(14, 24):
            c = SKIN if y < 15 else (DARK if x == 14 or y == 29 else red)
            if y < 15 and (x + y) % 5 == 0:
                c = bytes((c[0] - x, c[1] - y, c[2]))
            k = ((y + dy) * w + x + dx) * 4
            px[k:k + 4] = c + b"\xff"
    return w, h, 20, 36, bytes(px)


def test_colours_and_a_hat():
    frames = [figure(0, 0), figure(3, -2), figure(-4, 1), figure(5, 3)]
    old = frames[0]
    px = bytearray(old[4].replace(RED + b"\xff", b"\x20\x40\xd0\xff"))
    for x in range(15, 23):                                                 # a hat on the head
        for y in (5, 6, 7, 8):
            k = (y * 40 + x) * 4
            px[k:k + 4] = HAT
    frames[0] = (*old[:4], bytes(px))
    colors, drawn = fs.learn(old, frames[0])
    assert colors == {RED: b"\x20\x40\xd0"} and len(drawn) == 32
    out = fs.spread(old, frames, 0)
    for (new, sure), (dx, dy) in zip(out[1:], ((3, -2), (-4, 1), (5, 3))):
        want = {((y + dy) * 40 + x + dx) * 4 for x in range(15, 23) for y in (5, 6, 7, 8)}
        assert {i for i in range(0, len(new[4]), 4) if new[4][i:i + 4] == HAT} == want and sure > .6
        assert RED + b"\xff" not in new[4] and new[4].count(b"\x20\x40\xd0\xff") > 80


def test_near_colours_follow():
    px = bytes((0xc4, 0x22, 0x20, 255)) + SKIN + b"\xff" + bytes(4)
    new = fs.recolor(px, {RED: b"\x20\x40\xd0"}, {SKIN})
    assert new[:3] == bytes((0x1c, 0x42, 0xd0)) and new[4:] == px[4:]


def test_the_picture_grows():
    w, h, x, y, px = fs.put((4, 4, 2, 3, bytes(64)), {(0, 0): HAT}, -2, -1)
    assert (w, h, x, y) == (6, 5, 4, 4) and px[:4] == HAT
