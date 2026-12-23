"""Which part of a player lies over which: read from NSpmData, frame by frame."""
import os

import pytest

from nostale_tools import sprites
from tests import fakegame


def test_orders_text():
    rows = [list(range(8)), [6, 4, 0, 1, 2, 3, 5, 7]]
    data = sprites.write_orders(rows)
    assert data[0] == 2 and len(data) == 17 and sprites.read_orders(data) == rows
    assert sprites.read_orders(b"") == [] and sprites.read_orders(b"\x01" + bytes(7)) == [] and sprites.read_orders(b"\x01" + bytes(8)) == []
    with pytest.raises(ValueError):
        sprites.write_orders([[0, 0, 1, 2, 3, 4, 5, 6]])


def test_hat_below_the_body(tmp_path):
    game = fakegame.make(str(tmp_path))
    looks = sprites.Looks(os.path.join(game, "NostaleData") if os.path.isdir(os.path.join(game, "NostaleData")) else game, True)
    first, plain = 1 << 8, 1 << 8 | 1
    assert looks.slots(first) == [(0, 20), (3, 21)] and looks.parts(first) == [20, 21]
    assert looks.draw_orders(first)[1][:2] == [3, 0] and looks.draw_orders(plain) == []
    a, b = looks.frames(first), looks.frames(plain)
    assert a[0] == b[0] and a[2] == b[2] and a[1] != b[1]    # only the second frame has the hat under the body
