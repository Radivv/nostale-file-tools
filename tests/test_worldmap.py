"""All maps of a server world on one sheet."""
from nostale_tools import world, worldmap

SIZE = {1: (100, 100), 2: (100, 100), 3: (80, 40), 4: (50, 50), 5: (10, 10), 6: (10, 10)}


def both(a, xa, ya, b, xb, yb):
    return [world.portal(a, xa, ya, b, xb, yb), world.portal(b, xb, yb, a, xa, ya)]


def test_neighbours_stand_where_the_portal_is():
    w = {"portals": both(1, 98, 50, 2, 2, 50) + both(1, 50, 1, 3, 40, 38) + [world.portal(1, 99, 60, 4, 1, 1)] + both(5, 9, 5, 6, 1, 5),
         "monsters": [world.monster(9, 1, 1, 24)], "npcs": []}
    at = worldmap.layout(w, SIZE.get)
    rel = {m: (at[m][0] - at[1][0], at[m][1] - at[1][1]) for m in at}
    assert rel[3] == (0, -1) and rel[2] == (1, 0) and rel[4][0] >= 1 and rel[4] != rel[2]
    assert len(set(at.values())) == len(at) == 7 and at[5][0] > at[2][0]          # another part of the world beside it
    text = worldmap.svg(w, SIZE.get, lambda m: f"<{m}>", lambda m: None, "World")
    assert text.count("<line") == 4 and text.count("stroke-dasharray") == 1 and "&lt;1&gt;" in text
