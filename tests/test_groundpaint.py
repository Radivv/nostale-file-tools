from nostale_tools import groundpaint, modelmake, models


def test_sheet():
    m = groundpaint.sheet([(5, 5), (12, 6)], 2, lambda x, z: x * .1 if x < 13 else None, .25)
    ys = [(c[0][0], c[0][1]) for _, t in m.tris for c in t]
    assert len(m.tris) > 50 and all(abs(y - x * .1 - .05) < .01 and x < 13 for x, y in ys)
    for _, (a, b, c) in m.tris:                               # every piece looks up
        u, v = [b[0][k] - a[0][k] for k in range(3)], [c[0][k] - a[0][k] for k in range(3)]
        assert u[2] * v[0] - u[0] * v[2] > -1e-6
    box = models.Model(modelmake.build(m, {"ground": 7})).box
    assert box[0] >= 2.9 and box[3] <= 13.1
    f = groundpaint.field([(0, 0)], 3)
    assert f(0, 0) > 0 > f(4, 0)
