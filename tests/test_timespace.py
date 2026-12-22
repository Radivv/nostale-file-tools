"""Own time-spaces: the script and the stone."""
import re

from nostale_tools import timespace as t


class Cells:
    w = h = 30
    cells = bytes(1 if x in (0, 29) or y in (0, 29) else 0 for y in range(30) for x in range(30))


def example():
    ts = t.new(712)
    ts["title"] = 'Żółty "las"'
    ts["rooms"] = [t.room(4100, 0, 5), t.room(4106, 1, 5), t.room(4105, 1, 6), t.room(4107, 2, 5)]
    a, b, c, d = ts["rooms"]
    b.update(opens="kill", monsters=[{"vnum": 31, "count": 3, "x": None, "y": None}], more=[{"vnum": 54, "count": 1, "x": 9, "y": 9}], time=30)
    c.update(opens="lever", dialog=6005)
    d.update(opens="kill", monsters=[{"vnum": 9, "count": 1, "x": 12, "y": 12}], more=[{"vnum": 10, "count": 1, "x": None, "y": None}])
    for p in ((0, 1), (1, 2), (1, 3)):
        assert t.door(ts, *p)
    assert not t.door(ts, 0, 3)
    ts.update(exit=3, rewards=[(1035, 1)], gold=12.5)
    return ts


def test_script():
    ts = example()
    assert t.problems(ts, lambda m: Cells()) == []
    s = t.to_csx(ts, lambda m: Cells())
    assert s.count("{") == s.count("}") and s.count("(") == s.count(")")
    assert 'base(712, "\\u017B\\u00F3\\u0142ty \\"las\\"")' in s
    assert "var (_, door2To1) = room1.Connect(new(28, 14), room2, new(1, 14), locked: false, backLocked: true);" in s
    assert "room2.OnKills(2, r => r.Spawn(Monster(54).At(9, 9)));" in s
    assert "room2.OnCleared(r => r.OpenDoor(door2To1, door2To3, door2To4).AddTime(TimeSpan.FromSeconds(30)));" in s
    assert "room3.Lever(new(15, 15)).OnUse(r => r.OpenDoor(door3To2));" in s
    assert "Monster(9).At(12, 12).OnDeath(r => r.Spawn(Monster(10).Anywhere()))" in s and ".OpenDoor(wayOut)" in s and "GoldPerKill(12.5m)" in s
    used = set(re.findall(r"door\d+To\d+", s))
    assert used == set(re.findall(r"door\d+To\d+", " ".join(re.findall(r"var \(.*?\)", s))))
    assert "'Żółty \"las\"','timespace-712',712,0,1,99" in t.to_sql(ts)


def test_problems_and_taking_a_room_away():
    ts = example()
    ts["rooms"][0].update(opens="kill")
    ts["rooms"].append(t.room(1, 9, 9))
    words = [w for w, _ in t.problems(ts, lambda m: Cells() if m != 1 else None, {"31", "54", "9"}, {"1"})]
    assert len(words) == 5 and any("No way leads" in w for w in words) and any("has none" in w for w in words)
    t.remove(ts, 1)
    assert ts["doors"] == [] and ts["exit"] == 2 and len(ts["rooms"]) == 4


def test_an_exchange_survives_text_and_sql():
    from nostale_tools import world
    w = {**world.EMPTY, "npcs": [world.npc(1, 2, 3, 300)], "recipes": [{**world.recipe(5, 1, [(9, 20)], 0), "exchange": True}, world.recipe(6, 1, [(9, 2)], 0)]}
    assert world.recipes_from_text(world.recipes_to_text(w)) == w["recipes"]
    assert world.from_sql(world.to_sql(w))[0]["recipes"] == w["recipes"]
