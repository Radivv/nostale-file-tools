import datetime as dt

from nostale_tools import events, maps, servertools


def test_times_and_calendar():
    e = {"name": "Boss; one", "kind": "boss", "start": "2026-12-05 20:00", "repeat": "weekly", "days": [5], "minutes": 90}
    got = events.times(e, dt.datetime(2026, 12, 1), dt.datetime(2027, 1, 1))
    assert [t.day for t in got] == [5, 12, 19, 26] and events.times(dict(e, until="2026-12-13"), dt.datetime(2026, 12, 1), dt.datetime(2027, 1, 1))[-1].day == 12
    d = dict(e, repeat="daily", start="24.12.2026 21:00")
    assert len(events.times(d, dt.datetime(2026, 12, 1), dt.datetime(2027, 1, 1))) == 8
    assert events.clashes([dict(e, map=1), dict(d, map=1)], dt.datetime(2026, 12, 1), dt.datetime(2027, 1, 1))[0][0] == dt.datetime(2026, 12, 26, 21)
    text = events.ics([e, dict(e, start="2026-12-01 20:00")])
    assert "RRULE:FREQ=WEEKLY;BYDAY=SA" in text and "SUMMARY:Boss\\; one" in text and text.count("DTSTART:20261205T200000") == 2
    assert all(len(x.encode()) <= 75 for x in text.split("\r\n"))
    assert "</script><" not in events.page([dict(e, name="</script><b>")], "T", "h", {}).split("const E=")[1].split(";")[0]


def test_long_way():
    c = maps.empty_cells(30, 10)
    for y in range(9):
        c.cells[y * 30 + 15] |= maps.BLOCKED
    a, b, at = servertools.long_way(c, 3)
    assert len(at) == 3 and (a[0] < 15) != (b[0] < 15) and all(not c.cells[y * 30 + x] & maps.BLOCKED for x, y in at)
