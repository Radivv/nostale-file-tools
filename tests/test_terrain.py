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
