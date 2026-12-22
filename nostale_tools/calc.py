"""Rough damage estimate: how many hits a character needs for a monster.

The base attack of each class per level is ported from NosCore.Algorithm (MIT, DamageService). The rest is a
deliberately simple model - weapon damage plus base attack, minus the monster's defence for that kind of
attack - without upgrades, skills, buffs, elements or critical hits. Real servers differ; use it to compare
monsters with each other, not as an exact number.
"""
from __future__ import annotations

CLASSES = {0: "Adventurer", 1: "Swordsman", 2: "Archer", 3: "Mage", 4: "Martial artist"}
ATTACK = {0: "melee", 1: "melee", 2: "ranged", 3: "magic", 4: "melee"}
MAX_LEVEL = 99


def _table() -> dict[int, list[int]]:
    t = {0: [10], 1: [10], 2: [60], 3: [10], 4: [10]}
    sword = mage = fighter = 2
    for i in range(1, MAX_LEVEL):
        t[0].append(i + 10)
        if (i - 2) % 10 == 0 or (i - 7) % 10 == 0:
            sword += 1
        elif (i - 1) % 10 == 0 or (i - 6) % 10 == 0:
            sword -= 1
        t[1].append(t[1][-1] + sword)
        t[2].append(t[2][-1] + (1 if (i - 1) % 10 == 0 or (i - 3) % 10 == 0 or (i - 6) % 10 == 0
                                or (i - 8) % 10 == 0 else 2))
        if (i - 2) % 10 == 0 or (i - 7) % 10 == 0:
            mage += 1
        elif (i - 1) % 10 == 0 or (i - 6) % 10 == 0:
            mage -= 1
        t[3].append(t[3][-1] + mage)
        if i % 2 == 0:
            fighter += 1
        else:
            fighter -= 1
        t[4].append(t[4][-1] + fighter)
    return t


BASE = _table()


def base_attack(cls: int, level: int) -> int:
    return BASE[cls][max(1, min(MAX_LEVEL, level)) - 1]


def estimate(cls: int, level: int, weapon_min: int, weapon_max: int, monster: dict) -> dict:
    """monster: a dict from gamedata.monster(). Returns {attack_min, attack_max, defence, hit_min, hit_max, hits}."""
    kind = ATTACK[cls]
    defence = int(monster.get({"melee": "close_defence", "ranged": "distance_defence", "magic": "magic_defence"}[kind], 0)
                  or 0)
    base = base_attack(cls, level)
    a, b = base + int(weapon_min), base + int(max(weapon_min, weapon_max))
    lo, hi = max(1, a - defence), max(1, b - defence)
    hp = int(monster.get("hp", 0) or 0)
    avg = (lo + hi) / 2
    return {"attack_min": a, "attack_max": b, "defence": defence, "hit_min": lo, "hit_max": hi, "kind": kind,
            "hits": max(1, -(-hp // max(1, round(avg)))) if hp else 0, "hp": hp}


# ---------------------------------------------------------------- experience (NosCore.Algorithm, MIT)
def _xp_table() -> list[int]:
    """XP a character needs on each level to reach the next one (index 0 = level 1).
    Ported from NosCore.Algorithm ExperienceService (MIT, Copyright (c) NosCoreIO)."""
    out = [0] * MAX_LEVEL
    v = [0] * MAX_LEVEL
    v[0], v[1], out[0], var = 540, 960, 300, 1.0
    steps = {14: 6 / 3, 39: 19 / 3, 59: 70 / 3, 79: 5000, 82: 9000, 84: 13000, 96: 15000}
    for i in range(1, MAX_LEVEL):
        v[i] = v[i] if i == 1 else v[i - 1] + 420 + 120 * (i - 1)
        var = steps.get(i, var)
        out[i] = int(round(out[i - 1] + var * v[i - 1])) if i < 79 else int(round(out[i - 1] + var * (i + 2) * (i + 2)))
    return out


XP = _xp_table()


def xp_penalty(player_level: int, monster_level: int) -> float:
    """Share of a monster's XP you get when it is below your level (NosCore.Algorithm LevelPenaltyService)."""
    d = player_level - monster_level
    return 1.0 if d <= 5 else {6: 0.9, 7: 0.7, 8: 0.5, 9: 0.3}.get(d, 0.1)


def kills_per_level(monster_xp: int, monster_level: int, levels=range(1, MAX_LEVEL)) -> list[tuple[int, int, int]]:
    """(level, XP needed for the next level, kills of this monster) - server rates and bonuses not counted."""
    out = []
    for lv in levels:
        gain = monster_xp * xp_penalty(lv, monster_level)
        need = XP[lv - 1]
        out.append((lv, need, -(-need // int(gain)) if gain >= 1 else 0))
    return out


# ---------------------------------------------------------------- skills (effect type 3 = attack power)
ATTACK_VARIANT = {"melee": 1, "ranged": 2, "magic": 3}


def skill_bonus(effects: list[list[int]], kind: str) -> int:
    """Extra attack of a skill: effect type 3, variant 0 (all attacks) or the variant of the attack kind;
    effects: [type, variant, first value, ...] of every effect slot."""
    want = ATTACK_VARIANT.get(kind, 1)
    return sum(int(e[2]) for e in effects if len(e) > 2 and e[0] == 3 and e[1] in (0, want))


def skill_table(cls: int, level: int, weapon_min: int, weapon_max: int, bonus: int, monsters: list[dict]) -> list:
    """(monster, hits with a normal attack, hits with the skill) - a rough comparison, like estimate()."""
    out = []
    for m in monsters:
        a = estimate(cls, level, weapon_min, weapon_max, m)
        b = estimate(cls, level, weapon_min + bonus, weapon_max + bonus, m)
        out.append((m, a["hits"], b["hits"], b["hit_min"], b["hit_max"]))
    return out


# XP and HP per level, ported from NosCore.Algorithm (MIT, ExperienceService and HpService).
def level_xp() -> list[int]:
    """XP needed from level 1 to 2, 2 to 3 ... 99."""
    v, x, k = [540, 960], [300], 1.0
    for i in range(1, MAX_LEVEL):
        if i > 1:
            v.append(v[-1] + 420 + 120 * (i - 1))
        k = {14: 2.0, 39: 19 / 3, 59: 70 / 3, 79: 5000.0, 82: 9000.0, 84: 13000.0, 96: 15000.0}.get(i, k)
        x.append(round(x[-1] + (k * v[i - 1] if i < 79 else k * (i + 2) ** 2)))
    return x


def hp(cls: int, level: int) -> int:
    n = level + int((level - 1) * {1: 8, 2: 3, 4: 5}.get(cls, 0) / 10)
    return int(.5 * n * n + 15.5 * n + 205)


def growth(cls: int, monsters: list[dict], gear, rate: float = 1.0, pause: float = 4.0, hits: float = 1.0) -> list[dict]:
    """How long every level takes when a player fights the usual monsters that pay best for him.
    monsters: shown values; gear(level) -> (damage min, damage max). [{level, need, from, xp_hour, hours}]"""
    by: dict[int, list] = {}
    for m in monsters:
        if m.get("xp", 0) > 0 and m.get("hp", 0) > 0 and not m.get("boss") and m.get("race_type") != 8:
            by.setdefault(int(m["level"]), []).append(m)
    usual = {}
    for lv, ms in by.items():
        if len(ms) >= 2:
            usual[lv] = {k: sorted(x.get(k, 0) for x in ms)[len(ms) // 2] for k in ("xp", "hp", "close_defence", "distance_defence", "magic_defence")}
    out = []
    for lv, need in enumerate(level_xp(), 1):
        lo, hi = gear(lv)
        best = None
        for ml in range(max(1, lv - 8), lv + 6):
            m = usual.get(ml)
            if not m:
                continue
            e = estimate(cls, lv, lo, hi, m)
            got = m["xp"] * rate * 3600 / (e["hits"] / max(.05, hits) + pause)
            if best is None or got > best[0]:
                best = got, ml
        out.append({"level": lv, "need": need, "from": best[1] if best else 0, "xp_hour": round(best[0]) if best else 0,
                    "hours": need / best[0] if best else 0.0})
    return out
