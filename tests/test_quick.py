"""Resizing big pictures quickly."""
from nostale_tools import pictools


def flat(w, h, c=(10, 200, 90, 255)):
    return bytes(c) * (w * h)


def test_a_plain_picture_stays_plain():
    for size in ((7, 5), (40, 3), (3, 40), (13, 90)):
        assert pictools.quick(20, 16, flat(20, 16), *size) == (*size, flat(*size))


def test_like_the_slow_one():
    w, h = 40, 32
    px = b"".join(bytes((x * 6, y * 7, (x + y) * 3, 255)) for y in range(h) for x in range(w))
    for nw, nh in ((60, 50), (17, 13), (90, 20)):
        a, b = pictools.quick(w, h, px, nw, nh)[2], pictools.smooth(w, h, px, nw, nh)[2]
        assert len(a) == len(b) and max(abs(x - y) for x, y in zip(a, b)) < 12


def test_finer_keeps_colours_under_holes():
    px = b"".join(bytes((200, 100, 50, 255 if x < 8 else 0)) for _ in range(16) for x in range(16))
    w, h, out = pictools.finer(16, 16, px)
    assert (w, h) == (32, 32) and all(out[i:i + 3] == bytes((200, 100, 50)) for i in range(0, len(out), 4))
    assert out[3] == 255 and out[31 * 4 + 3] == 0
