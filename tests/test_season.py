"""Another season for the pictures of a map."""
from nostale_tools import season


def px(*colors):
    return b"".join(bytes(c) for c in colors)


GRASS, EARTH, WALL, CLEAR = (70, 140, 40, 255), (150, 110, 60, 255), (120, 120, 126, 255), (60, 120, 30, 0)


def test_what_is_green():
    share, clear = season.green_share(px(GRASS, EARTH, WALL, CLEAR))
    assert round(share, 2) == .33 and clear == .25


def test_seasons():
    for name in season.SEASONS:
        new = season.change(px(GRASS, WALL, CLEAR), name, False)
        assert new[:4] != px(GRASS) and new[4:8] == px(WALL) and new[11] == 0       # leaves change, walls and holes stay
    r, g, b, _ = season.change(px(GRASS), "winter", True)
    assert min(r, g, b) > 150
    r, g, b, _ = season.change(px(GRASS), "autumn", False)
    assert r > g > b
    assert season.change(px(GRASS), "autumn", False, 1) != season.change(px(GRASS), "autumn", False, 2)


def test_light_loses_its_colour_in_winter():
    r, g, b, a = season.light(px((90, 160, 70, 255)), "winter")
    assert max(r, g, b) - min(r, g, b) < 20 and a == 255
    assert season.light(px(WALL), "autumn") == px(WALL)
