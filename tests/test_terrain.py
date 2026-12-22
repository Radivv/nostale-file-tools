"""Own ground: what is read back from the models is what was made, and shaping changes only what it should."""
import math

from nostale_tools import maps, modelmake, models, terrain


def written(g):
    out = {}
    for k, (kind, mesh, _x, _z) in enumerate(g.pieces()):
        out[k] = models.Model(modelmake.build(mesh, {kind: 5}))
    return out


def test_ground_comes_back_from_its_models():
    for w, d in ((80, 60), (50, 50), (37.5, 81), (12, 12), (200, 150)):
        g = terrain.Ground(w, d, 2, 14, 3, 2, "Crossing", 4)
        made = written(g)
        again = terrain.Ground.again(g.note(list(made)), made.get)
        assert again is not None and [round(v, 3) for r in again.h for v in r] == [round(v, 3) for r in g.h for v in r]
        assert again.ponds == g.ponds and len(again.pieces()) == len(made)


def test_shape_stays_in_its_box():
    g = terrain.Ground(80, 60, 1, 16, 0, 0, "None", 2)
    before = [list(r) for r in g.h]
    x0, z0, x1, z1 = g.shape("up", [(40, 30)], 6, 1.0)
    changed = [(i * g.step, j * g.step) for j in range(g.nz + 1) for i in range(g.nx + 1) if g.h[j][i] != before[j][i]]
    assert changed and all(math.dist(p, (40, 30)) < 6 and x0 <= p[0] <= x1 and z0 <= p[1] <= z1 for p in changed)
    assert g.at(40, 30) > before[15][20] + .9
    g.shape("level", [(40, 30)] * 40, 6)
    assert abs(g.at(40, 30) - g.at(42, 30)) < .3


def test_water_and_edges_are_blocked():
    g = terrain.Ground(80, 60, 1, 16, 2, 1, "Across", 3)
    cells = maps.empty_cells(160, 120)
    n = g.block(cells)
    x, z, _, _ = g.ponds[0]
    at = (lambda a, b: cells.cells[int(b * 2) * cells.w + int(a * 2)] & 1)
    assert at(x, z) and at(0, 30) and n < len(cells.cells) // 3
    assert not any(at(*p) for line in g.roads for p in line if 3 < p[0] < 77)


def test_pictures():
    for color in terrain.KINDS.values():
        w, h, px = terrain.picture(color, 1, True)
        assert (w, h, len(px)) == (128, 128, 128 * 128 * 4)


def box(kind, x0, y0, z0, x1, y1, z1):
    return maps.Node(kind, geom=[0, b"\xff" * 4, x0, y0, z0, x1, y1, z1, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, 1,
                                 (x0 + x1) / 2, y0, (z0 + z1) / 2, 0, 0, 0, 32767], extra2=[1.0, 0])


def test_a_tree_is_its_trunk_and_its_leaves():
    trunk, other = box(2, 0, 0, 0, 1, 5, 1), box(2, 6, 0, 0, 7, 5, 1)
    leaves = [box(2, -1 + i / 4, 3, -1, 1 + i / 4, 4, 1.5) for i in range(4)]
    stone, far = box(2, 0, 0, 0, 1, .4, 1), box(2, 5.5, 3, 0, 7.5, 4, 1)
    objects = [(1, trunk), (1, other), (3, stone), (2, far)] + [(2, n) for n in leaves]
    shape = {1: "tall", 2: "small", 3: "small"}
    for start in (trunk, leaves[2]):
        got = maps.family(objects, shape, start)
        assert got[0] is trunk and len(got) == 5 and not any(n is stone or n is far for n in got)
    assert maps.family(objects, shape, stone) == [stone]
    assert [n is far for n in maps.family(objects, shape, other)] == [False, True]


def test_the_brush_on_any_ground():
    pts = [(x, 0.0, z) for x in range(30) for z in range(30)]
    new = terrain.reshape("up", [(15, 15)], 6, pts, 0, 1.0)
    moved = [p for p, y in zip(pts, new) if y]
    assert max(new) == new[pts.index((15, 0.0, 15))] == 1.0 and all(math.dist((p[0], p[2]), (15, 15)) < 6 for p in moved)
    hill = [(x, y, z) for (x, _, z), y in zip(pts, new)]
    assert max(terrain.reshape("smooth", [(15, 15)] * 20, 6, hill, 0)) < .7
    level = terrain.reshape("level", [(15, 15)] * 20, 6, hill, 3)
    assert abs(level[pts.index((15, 0.0, 15))] - 3) < .01


def test_what_is_below():
    c = [(0, 0, 0), (10, 0, 0), (0, 0, 10), (10, 5, 10), (0, 2, 0), (10, 2, 0), (0, 2, 10)]
    s = terrain.Surface(c, [(0, 1, 2), (1, 3, 2), (4, 5, 6)])
    assert s.under(2, 9, 2)[0] == 2 and s.under(2, 1, 2)[0] == 0 and s.under(2, 9, 2, but=(4, 7))[0] == 0
    h, t, part = s.under(9, 9, 9)
    assert abs(h - 4) < 1e-6 and abs(sum(part) - 1) < 1e-9 and s.under(50, 9, 50) is None


def test_heights_from_a_picture():
    px = b"".join(bytes((v, v, v, 255)) for _ in range(20) for v in (0, 0, 0, 0, 0, 255, 255, 255, 255, 255))
    g = terrain.Ground(60, 60, 8, 16, 0, 0, "None", 1, (10, 20, px))
    assert abs(g.at(10, 30)) < .01 and abs(g.at(50, 30) - 8 ) < .01 and 0 < g.at(30, 30) < 8
