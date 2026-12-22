"""The small line files: only the touched line changes."""
import pytest

from nostale_tools.linetable import LineTable

SHOPS = b"# a remark \xb5\xa5\r\r#one\r1 14\r\r#two\r2 15 16\r~\r"
MAPS = b"#x\r\r1 1 1 4 zts1e\rDATA 0\r\r2 2 1 6 zts2e\rDATA 3\r\r~"


def test_shops():
    t = LineTable(SHOPS, "tabs")
    assert t.rows() == [(3, ["1", "14"]), (6, ["2", "15", "16"])] and t.to_bytes() == SHOPS and not t.changed
    assert not t.set_cell(3, 1, "14") and not t.changed
    assert t.set_cell(3, 2, "20") and t.lines[3] == "1 14 20"
    assert t.set_cell(6, 2, "") and t.lines[6] == "2 15"
    for col, value in ((5, "3"), (1, "x"), (1, ""), (9, "1")):
        with pytest.raises(ValueError):
            t.set_cell(3, col, value)
    at = t.copy(6, [str(t.next_free())])
    assert t.lines[at] == "3 15" and t.to_bytes() == b"# a remark \xb5\xa5\r\r#one\r1 14 20\r\r#two\r2 15\r3 15\r~\r"


def test_maps():
    t = LineTable(MAPS, "places")
    assert t.rows()[1] == (5, ["2", "2", "1", "6", "zts2e", "3"])
    t.set_cell(5, 5, "1")
    assert t.lines[6] == "DATA 1"
    at = t.copy(2, ["7", "7"])
    assert t.lines[at:at + 3] == ["7 7 1 4 zts1e", "DATA 0", ""] and len(t.rows()) == 3
    t.delete(at)
    t.set_cell(5, 5, "3")
    assert t.to_bytes() == MAPS
    before = t.to_bytes()
    with pytest.raises(ValueError):
        t.copy(2, ["7", "no"])
    assert t.to_bytes() == before


def test_words_and_givers():
    t = LineTable(b"wolly\rtwo words\r", "words")
    t.set_cell(0, 0, "fox")
    t.copy(1, ["new"])
    assert t.to_bytes() == b"fox\rtwo words\rnew\r"
    t.delete(1), t.delete(0)
    with pytest.raises(ValueError):
        t.delete(0)
    t = LineTable(b"3078\t1 7604 0 80 \r", "givers")
    t.set_cell(0, 4, "81")
    assert t.to_bytes() == b"3078\t1 7604 0 81 \r"
    assert LineTable(b"a.com\nb.com", "taboo").rows() == [(0, ["a.com"]), (1, ["b.com"])]
