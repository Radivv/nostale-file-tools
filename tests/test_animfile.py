"""The animations of the maps: written and read again."""
import pytest

from nostale_tools import animfile as f


@pytest.mark.parametrize("a", [f.slide(0, 1, 5), f.slide(-1, .5, 2.5), f.breathe(1.25, 3), f.colors([(255, 0, 0, 255), (0, 0, 255, 90)], 1.5), f.colors([(1, 2, 3, 4)], 1), f.pictures([134, 0x01000019], .5), f.slide(1, 0, 600)])
def test_round(a):
    data = f.write(a)
    b = f.read(a.kind, data)
    assert f.write(b) == data and b.keys == a.keys and b.sizes == a.sizes and all(t < 65536 for t, _ in b.keys + b.sizes)


def test_like_the_game():
    # a lamp that glows, and water that falls, byte for byte as the game writes such things
    lamp = bytes.fromhex("00000f000a00640003000000" "2828eca4" "bc02" "78f1ee57" "dc05" "2828eca4")
    a = f.read("color", lamp)
    assert a.seconds == 1.6 and a.keys[0] == (0, (0xEC, 0x28, 0x28, 0xA4)) and f.write(a) == lamp and a.second(1500) == 1.5
    fall = bytes.fromhex("000031000a006400140000002a0000002c000000" "0200" "0000" "00000000" "0000803f" "8813" "0000000000000000" "0000" "0000")
    a = f.read("move", fall)
    assert a.keys == [(0, (0.0, 1.0)), (5000, (0.0, 0.0))] and a.seconds == 5 and f.write(a) == fall
    s = f.slide(0, -1, 5)
    assert s.seconds == pytest.approx(5) and s.keys[0][1] == (0.0, 1.0)


def test_mistakes():
    for fn in (lambda: f.slide(0, 1, 0), lambda: f.colors([], 1), lambda: f.pictures([], 1), lambda: f.read("color", b"\0" * 9 + b"\5"), lambda: f.read("move", b"\0" * 40)):
        with pytest.raises(ValueError):
            fn()


def test_way():
    """A wall whose picture stands upright: v grows downwards, so pushing v by -1 lets the picture sink."""
    from nostale_tools import modelmake, models
    mesh = modelmake.Mesh()
    mesh.materials["a"] = {"color": (9, 9, 9)}
    n = (0.0, 0.0, 1.0)
    a, b, c = ((0.0, 2.0, 0.0), (0.0, 0.0), n), ((2.0, 2.0, 0.0), (1.0, 0.0), n), ((0.0, 0.0, 0.0), (0.0, 1.0), n)
    mesh.tris.append(("a", (a, c, b)))
    m = models.Model(modelmake.build(mesh, {"a": 1}))
    u, v = models.picture_axes(m)
    one = lambda x: [round(i / max(map(abs, x)), 3) for i in x]  # noqa: E731
    assert (one(u), one(v)) == ([1, 0, 0], [0, -1, 0])
    assert f.way((one(u), one(v)), 0, -1)[0] == "down" and f.way((one(u), one(v)), -1, 0)[0] == "to the right"
