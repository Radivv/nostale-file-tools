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
