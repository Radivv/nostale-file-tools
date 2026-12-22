"""Cursors in a made-up program: found, painted, everything else untouched."""
import pytest

from nostale_tools import cursors
from tests.fakeexe import program


def test_cursors():
    exe = program()
    found = cursors.find(exe)
    assert [(c["name"], len(c["frames"])) for c in found] == [("HANDCURSOR", 1), ("TALKANICURSOR", 2)]
    at, spot = found[0]["frames"][0]
    w, h, px = cursors.picture(exe, at)
    assert (w, h) == (32, 32) and px[4 * 4:4 * 4 + 4] == bytes((30, 20, 10, 255)) and px[3] == 0 and cursors.hot(exe, spot) == (7, 9)
    assert [cursors.picture(exe, d)[2][16:19] for d, _ in found[1]["frames"]] == [bytes((3, 2, 1)), bytes((6, 5, 4))] and cursors.hot(exe, found[1]["frames"][1][1]) == (3, 4)
    pic = bytes(v for i in range(1024) for v in (i % 256, 5, 200, 255 if i % 3 else 0))
    new = cursors.with_picture(exe, at, pic)
    got = cursors.picture(new, at)[2]
    assert len(new) == len(exe) and new[:at] == exe[:at] and new[at + 3240:] == exe[at + 3240:]
    assert all(got[i:i + 4] == (pic[i:i + 4] if pic[i + 3] else b"\0\0\0\0") for i in range(0, 4096, 4))
    assert cursors.hot(cursors.with_hot(new, spot, 0, 31), spot) == (0, 31)
    for bad in (lambda: cursors.find(b"x" * 99), lambda: cursors.with_hot(exe, spot, 32, 0), lambda: cursors.with_picture(exe, at, b""), lambda: cursors.with_picture(exe, at + 4, pic)):
        with pytest.raises(ValueError):
            bad()
