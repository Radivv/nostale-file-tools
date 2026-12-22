"""Strength of monsters, a group against a boss."""
from nostale_tools import balance


def monster(level, hp, **k):
    return dict({"level": level, "hp": hp, "damage_min": level, "damage_max": level * 2, "xp": level * 10, "job_xp": level, "attack_type": "Melee",
                 "attack_cooldown_seconds": 2}, **k)


def test_only_the_odd_ones_change():
    ms = {str(i * 3 + j): monster(i, i * 100 + j) for i in range(1, 30) for j in range(3)}
    ms.update({"900": monster(10, 8000), "901": monster(10, 100), "902": monster(10, 90000), "903": monster(10, 8000, boss=True), "904": monster(10, 5)})
    line = balance.lines(ms)
    assert all(a <= b for a, b in zip(list(line["hp"].values()), list(line["hp"].values())[1:]))
    got = {(v, f): new for v, f, _, new in balance.smooth(ms, line)}
    assert set(got) == {(900, "hp"), (901, "hp")} and 2000 < got[900, "hp"] < 5000 and 200 < got[901, "hp"] < 700
    on = {v: new for v, f, _, new in balance.smooth(ms, line, pull=2)}
    assert on[900] == on[901] == round(line["hp"][10])


def test_more_players_are_faster():
    boss = monster(50, 500000, close_defence=0)
    one = {"cls": 1, "level": 50, "weapon": (100, 200), "guard": {"close_defence": 20}, "count": 1}
    a, b = balance.group([one], boss), balance.group([dict(one, count=5)], boss)
    assert abs(a["seconds"] / b["seconds"] - 5) < .01 and a["holds"] == b["holds"]
    assert abs(balance.hp_for(b, b["seconds"] / 60) - 500000) < 5000
