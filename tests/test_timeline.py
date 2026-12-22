from nostale_tools.gui_timeline import blocks_of, order_of


def test_blocks():
    order = [0, 0, 1, 2, 2, 2, 0]
    assert blocks_of(order) == [[0, 2], [1, 1], [2, 3], [0, 1]] and order_of(blocks_of(order)) == order and blocks_of([]) == []
