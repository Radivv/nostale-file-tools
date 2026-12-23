"""New pictures get the headers the game's own pictures have (a wrong one showed black ground in the game)."""
from nostale_tools import modelmake, zlibnos


def test_object_picture():
    for alpha in (255, 0):
        d = modelmake.texture_data(8, 8, bytes((9, 9, 9, alpha)) * 64)
        assert d[:8] == bytes((8, 0, 8, 0, 2, 1, 0, 0))          # 32 bit, flag byte 0, no smaller copies
        assert zlibnos.image(7, d)[:2] == (8, 8)


def test_ground_picture():
    d = modelmake.ground_texture_data(256, 256, bytes((10, 200, 30, 255)) * 65536)
    assert d[:8].hex() == "0001000102010008" and len(d) == 349528  # as the ground of Nosville Meadows has it
    assert zlibnos.image(7, d)[2][:4] == bytes((10, 200, 30, 255))


def test_changed_picture_keeps_header():
    old = modelmake.ground_texture_data(64, 64, bytes((1, 2, 3, 255)) * 4096)
    new = zlibnos.encode_image(7, old, 64, 64, bytes((200, 200, 200, 128)) * 4096)
    assert new[:8] == old[:8] and len(new) == len(old)


def test_see_through_mark():
    from nostale_tools import models
    mesh = modelmake.Mesh()
    c = lambda x, z: ((x, 0.0, z), (x, z), (0.0, 1.0, 0.0))  # noqa: E731
    mesh.tris.append(("water", (c(0, 0), c(1, 0), c(0, 1))))
    for soft in (False, True):
        m = models.Model(modelmake.build(mesh, {"water": 5}, soft))
        assert m.objects[0]["parts"] == [(5, 1 if soft else 0, 0)]


def test_replaced_picture_keeps_header():
    old = modelmake.ground_texture_data(64, 64, bytes((1, 2, 3, 255)) * 4096)
    new = modelmake.texture_data(64, 64, bytes((200, 100, 50, 255)) * 4096)
    out = zlibnos.like_before(old, new)
    assert out[:8] == old[:8] and len(out) == len(old) and zlibnos.image(7, out)[2][:4] == bytes((200, 100, 50, 255))
    other = modelmake.texture_data(32, 32, bytes(4096))
    assert zlibnos.like_before(old, other) == other           # another size: nothing to keep


def test_smaller_copies_keep_colour_under_see_through():
    px = bytes((90, 180, 40, 0)) * 16                    # grass colour, fully see-through - as the game's ground layers have it
    assert zlibnos.half(4, 4, px)[2] == bytes((90, 180, 40, 0)) * 4
    mixed = bytes((200, 0, 0, 255)) + bytes((0, 0, 0, 0)) * 3
    assert zlibnos.half(2, 2, mixed)[2] == bytes((200, 0, 0, 63))   # a solid pixel still decides the colour
