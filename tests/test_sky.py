"""Signs and things that look at the camera."""
from nostale_tools import modelmake, models
from nostale_tools.sky import fits, sign_mesh


def turn(q, v):
    x, y, z, w = q
    tx, ty, tz = 2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])
    return [round(v[0] + w * tx + y * tz - z * ty, 3), round(v[1] + w * ty + z * tx - x * tz, 3), round(v[2] + w * tz + x * ty - y * tx, 3)]


def test_sign():
    m = models.Model(modelmake.build(sign_mesh(4, 2, 1.5), {"water": 7}))
    assert [round(v, 1) for v in m.box] == [-2, 1.5, 0, 2, 3.5, 0]          # the two sides lie a hair apart
    assert len(list(models.triangles(m))) == 4
    mesh = sign_mesh(4, 2, 1.5)
    mesh.tris = mesh.tris[:2]                                # the front alone: read from +z, its picture runs towards -x
    q = models.face_quat(models.Model(modelmake.build(mesh, {"water": 7})))
    assert turn(q, (-1, 0, 0)) == [1, 0, 0] and turn(q, (0, 1, 0)) == [0, 1, 0]


def test_lying_picture_stands_up():
    """A picture that lies on the ground with its top to -z (as the fire of the game) is laid upright."""
    mesh = modelmake.Mesh()
    mesh.materials["a"] = {"color": (1, 1, 1)}
    n = (0.0, 1.0, 0.0)
    a, b, c = ((-1.0, 0.0, -1.0), (0.0, 0.0), n), ((1.0, 0.0, -1.0), (1.0, 0.0), n), ((-1.0, 0.0, 1.0), (0.0, 1.0), n)
    mesh.tris.append(("a", (a, c, b)))
    q = models.face_quat(models.Model(modelmake.build(mesh, {"a": 1})))
    assert turn(q, (1, 0, 0)) == [1, 0, 0] and turn(q, (0, 0, -1)) == [0, 1, 0]


def test_fits():
    class Node:
        kind, extra3 = 3, [-1, 4, -1, 65535, 770, 771, 0]

    class Scene:
        @staticmethod
        def model_key(_n):
            return 3746
    assert fits(Scene, Node, ((3746,), {1: (4, 2)}, 1)) and not fits(Scene, Node, ((3746,), {1: (19,)}, 1)) and not fits(Scene, Node, ((5,), {}, 1))
