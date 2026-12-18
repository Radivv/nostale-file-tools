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
