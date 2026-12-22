from nostale_tools import maps, mappics


def test_wipe_and_dark():
    w = h = 64
    px = bytearray(bytes((200, 210, 220, 255)) * (w * h))
    for y in range(10, 20):                                   # the shadow of a house; the picture is upside down
        for x in range(30, 40):
            px[(y * w + x) * 4:(y * w + x) * 4 + 3] = bytes((60, 20, 10))
    size = (0, 0, 64, 64)
    new = mappics.brush_light(w, h, bytes(px), size, [(35, 64 - 15)], 11)
    assert all(abs(new[(15 * w + 35) * 4 + c] - v) <= 2 for c, v in enumerate((200, 210, 220))) and new[3::4] == bytes(px[3::4])
    assert new[:9 * w * 0 + 4] == bytes(px[:4]) and new[(50 * w + 35) * 4:(50 * w + 36) * 4] == bytes(px[(50 * w + 35) * 4:(50 * w + 36) * 4])
    dark = mappics.brush_light(w, h, bytes(px), size, [(5, 5)], 4, True)
    assert dark[((64 - 5) * w + 5) * 4] < 160 and dark[:4] == bytes(px[:4])
    assert mappics.brush_light(w, h, bytes(px), size, [(-50, -50)], 4) == bytes(px)


class N:
    kind = 2

    def __init__(self, *b):
        self.bounds = b


def test_house_with_what_belongs_to_it():
    house, step, far, ground = N(0, 0, 0, 8, 6, 8), N(3, 0, 8, 5, .3, 9), N(30, 0, 30, 31, 1, 31), N(-40, 0, -40, 48, 0, 48)
    got = maps.with_around([(1, house), (2, step), (3, far), (4, ground)], {1: "large", 2: "flat", 3: "small", 4: "flat"}, [house])
    assert got == [house, step] and maps.with_around([], {}, []) == []
