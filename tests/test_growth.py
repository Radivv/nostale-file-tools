from nostale_tools import calc


def test_growth():
    xp = calc.level_xp()
    assert len(xp) == 99 and xp[0] == 300 and xp[1] == 840 and all(b > a for a, b in zip(xp, xp[1:]))
    assert calc.hp(0, 1) == 221 and calc.hp(1, 50) > calc.hp(3, 50)
    ms = [{"level": lv, "xp": 60 * lv, "hp": 40 * lv, "close_defence": lv} for lv in range(1, 90) for _ in range(3)]
    a = calc.growth(1, ms, lambda lv: (lv, lv * 2))
    b = calc.growth(1, ms, lambda lv: (lv, lv * 2), rate=2)
    assert len(a) == 99 and a[20]["hours"] > 0 and abs(a[20]["hours"] / b[20]["hours"] - 2) < 1e-6
