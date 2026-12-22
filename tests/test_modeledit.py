"""Changing models: nothing is lost, and pieces go where they should."""
import math
import struct

import pytest

from nostale_tools import modeledit, modelmake, models


def box(x=0.0, tex=5):
    m = modelmake.Mesh()
    m.materials["a"] = {"color": (1, 2, 3)}
    c = [(x + i % 2, float(i // 2 % 2), float(i // 4)) for i in range(8)]
    for a, b, d in ((0, 1, 2), (1, 3, 2), (4, 6, 5), (5, 6, 7), (0, 4, 1), (1, 4, 5)):
        m.tris.append(("a", tuple((c[i], (c[i][0] / 3, c[i][2]), None) for i in (a, b, d))))
    return modelmake.build(m, {"a": tex})


def corners(data):
    m = models.Model(data)
    return sorted(tuple(round(c, 2) for c in p) for _, t, _ in models.triangles(m) for p in t)


def moving(data):
    """The same model with a key for the place and the turn, and a child."""
    e = modeledit.Edit(data)
    o = e.objects[0]
    o["keys"]["pos"] = [[4800, 1.0, 2.0, 3.0]]
    o["keys"]["quat"] = [[0, 0, 0, 0, 32767]]
    child = {"pos": [0.0, 5.0, 0.0], "quat": [0, 0, 0, 32767], "scale": [1.0, 1.0, 1.0], "keys": {"pos": [], "quat": [], "scale": []}, "parts": [[7, 1, 0]], "children": []}
    o["children"].append(child)
    return e.to_bytes()


def test_untouched_stays_the_same():
    for d in (box(), moving(box())):
        assert modeledit.Edit(d).to_bytes() == d


def test_turning_the_whole_thing():
    d = moving(box(3.0))
    e = modeledit.Edit(d)
    e.whole(2.0, 90)
    want = sorted((round(2 * z, 2) + 0.0, round(2 * y, 2), round(-2 * x, 2) + 0.0) for x, y, z in (p for _, t, _ in models.triangles(models.Model(d)) for p in t))
    got = corners(e.to_bytes())
    assert all(math.dist(a, b) < .03 for a, b in zip(want, got))
    assert e.objects[0]["keys"]["pos"][0][1:] == pytest.approx([6.0, 4.0, -2.0], abs=1e-3)


def test_pieces():
    e = modeledit.Edit(moving(box()))
    assert len(e.flat()) == 2
    i = e.double(0)
    e.move(i, 10, 0, 0)
    e.size(i, 2)
    m = models.Model(e.to_bytes())
    assert len(m.objects) == 4 and m.box[3] == pytest.approx(12)
    e.texture(i, 0, 99)
    assert e.replace(99, 98) == 1 and 98 in models.Model(e.to_bytes()).textures()
    e.remove(i)
    e.remove(1)
    assert len(e.flat()) == 1
    with pytest.raises(ValueError):
        e.remove(0)


def test_joining():
    a, b = modeledit.Edit(box()), modeledit.Edit(box(20.0, 8))
    n = a.join(b, 0, 4, 0, .5)
    m = models.Model(a.to_bytes())
    assert n == [1] and m.textures() == {5, 8} and m.box[3] == pytest.approx(10.5) and m.box[4] == pytest.approx(4.5)
    was = models.Model(box(20.0, 8))
    k = len(models.Model(box()).pos)
    assert all(abs(p - q) < .01 for u, w in zip(was.uv, m.uv[k:]) for p, q in zip(u, w))
    assert struct.unpack_from("<6f", a.to_bytes())[0] == 0
