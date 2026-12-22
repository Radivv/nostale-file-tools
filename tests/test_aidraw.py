"""Drawing what the AI sends, and the plan of a map it gets."""
import pytest

from nostale_tools import aidraw


def at(pic, x, y):
    w, _, px = pic
    return tuple(px[(y * w + x) * 4:(y * w + x) * 4 + 4])


def test_shapes():
    pic = aidraw.paint([{"kind": "polygon", "points": [0, 0, 64, 0, 64, 32, 0, 32], "color": "#ff0000"}, {"kind": "ellipse", "points": [32, 48, 10, 10], "color": "#0000ff", "opacity": .5},
                        {"kind": "line", "points": [4, 4, 60, 4], "width": 4, "color": "#00ff00"}], 64)
    assert pic[:2] == (64, 64) and at(pic, 30, 20) == (255, 0, 0, 255) and at(pic, 30, 4) == (0, 255, 0, 255)
    assert at(pic, 32, 48)[:3] == (0, 0, 255) and 125 < at(pic, 32, 48)[3] < 130 and at(pic, 2, 60) == (0, 0, 0, 0)


def test_two_colours():
    pic = aidraw.paint([{"kind": "polygon", "points": [0, 0, 64, 0, 64, 64, 0, 64], "color": "#000000", "to": "#ffffff", "angle": 0}], 32)
    assert at(pic, 1, 9)[0] < 20 and at(pic, 30, 9)[0] > 235 and at(pic, 16, 1) == at(pic, 16, 30)


@pytest.mark.parametrize("bad", [[], [{"kind": "polygon", "points": [1, 2, 3, 4], "color": "#fff000"}], [{"kind": "polygon", "points": [1, 2, 3, 4, 5, 6], "color": "red"}],
                                 [{"kind": "ellipse", "points": [1, 2, 0, 4], "color": "#fff000"}], [{"kind": "star", "points": [1, 2, 3, 4], "color": "#fff000"}]])
def test_mistakes(bad):
    with pytest.raises(ValueError):
        aidraw.paint(bad)


def test_plan():
    class C:
        w, h = 8, 4
        cells = bytes(1 if x < 4 else 0 for _ in range(4) for x in range(8))
    rows = aidraw.plan_of(C(), [("P", 7, 3)], 4).splitlines()
    assert rows[1:] == ["##..", "##.P"]
