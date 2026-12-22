"""Full game data from the client: item stats, monster stats, skills and buffs.

Ported to Python from NosCore (https://github.com/NosCoreIO/NosCore, NosCore.Parser) and
NosCore.Algorithm (https://github.com/NosCoreIO/NosCore.Algorithm, MonsterStatService,
MateHpService, MateMpService), MIT licence, Copyright (c) NosCoreIO - see
LICENSES/MIT-NosCore.txt. Changes: Python rewrite of the field mapping and the monster
stat curves only (no database, no server logic); missing columns of older clients read as 0.

Column numbers below are the ones NosCore uses: the line split on tabs, where [1] is the key,
so `col(rec, "DATA", 3)` is the 2nd value after DATA.
"""
from __future__ import annotations

import json
import math
import os

from . import names

# ---------------------------------------------------------------- enums (NosCore.Data / Packets)
ITEM_TYPES = {0: "Weapon", 1: "Armor", 2: "Fashion", 3: "Jewellery", 4: "Specialist", 5: "Box", 6: "Shell",
              10: "Main", 11: "Upgrade", 12: "Production", 13: "Map", 14: "Special", 15: "Potion", 16: "Event",
              17: "Title", 18: "Quest", 20: "Sell", 21: "Food", 22: "Snack", 24: "Magical", 25: "Part",
              26: "Teacher", 27: "Ammo", 28: "Quest", 30: "House", 31: "Garden", 32: "Minigame",
              33: "Terrace", 34: "Miniland theme"}
SLOTS = {0: "Main weapon", 1: "Armor", 2: "Hat", 3: "Gloves", 4: "Boots", 5: "Secondary weapon", 6: "Necklace",
         7: "Ring", 8: "Bracelet", 9: "Mask", 10: "Fairy", 11: "Amulet", 12: "Specialist card",
         13: "Costume suit", 14: "Costume hat", 15: "Weapon skin", 16: "Wings"}
ELEMENTS = {0: "Neutral", 1: "Fire", 2: "Water", 3: "Light", 4: "Dark"}
ATTACK_TYPES = {0: "Melee", 1: "Ranged", 2: "Magic"}
RACES = {0: "Low level (plant, animal…)", 1: "High level", 2: "Furry", 3: "People", 4: "Celestial",
         5: "Undead", 6: "Spirit", 7: "Other", 8: "Object"}
BUFF_TYPES = {0: "Good", 1: "Neutral", 2: "Bad"}
CLASSES = [(1, "Adventurer"), (2, "Swordsman"), (4, "Archer"), (8, "Mage"), (16, "Martial artist")]

# where each item type keeps its values on the DATA line (NosCore ItemParser.DataLayout;
# the critical damage is on weapons - 7 is 0 on every armour of the game, and fire resistance there)
_USABLE = {"effect": 2, "effect_value": 4}
_CONSUMABLE = {"hp": 2, "mp": 4}
_MINILAND = {"miniland_points": 2, "effect_value": 8, "width": 9, "height": 10}
_JEWEL = {"level": 2}
LAYOUT = {
    0: {"level": 2, "damage_min": 3, "damage_max": 4, "hit_rate": 5, "critical_luck": 6,
        "critical_rate": 7, "basic_upgrade": 10},
    1: {"level": 2, "close_defence": 3, "distance_defence": 4, "magic_defence": 5, "dodge": 6,
        "basic_upgrade": 10},
    2: {"level": 2, "close_defence": 3, "distance_defence": 4, "magic_defence": 5, "dodge": 6},
    3: _JEWEL,
    4: {"element": 3, "element_rate": 4, "speed": 5, "sp_type": 13, "job_level": 20, "reputation": 21},
    5: {"level": 4, "effect": 2, "effect_value": 3},
    16: {"effect_value": 7},
    21: _CONSUMABLE, 15: _CONSUMABLE, 22: _CONSUMABLE,
    14: _USABLE, 24: _USABLE, 12: _USABLE, 11: _USABLE, 13: _USABLE, 10: _USABLE, 26: _USABLE,
    30: _MINILAND, 31: _MINILAND, 32: _MINILAND, 33: _MINILAND, 34: _MINILAND,
}


def col(rec: dict, key: str, n: int, default: str = "0") -> str:
    vals = rec.get(key)
    if not vals or n - 2 >= len(vals) or n < 2:
        return default
    return vals[n - 2]


def num(rec: dict, key: str, n: int) -> int:
    try:
        return int(col(rec, key, n))
    except ValueError:
        return 0


def records(path: str):
    """Records of a .dat file (like names.records) plus the description key after LINEDESC / DESC."""
    text = open(path, "rb").read().decode("cp1250", "replace")
    cur = None
    for line in text.replace("\r", "\n").split("\n"):
        f = line.strip().split("\t")
        if f[0] == "VNUM":
            if cur:
                yield cur
            cur = {"VNUM": f[1:]}
        elif cur is not None and f[0]:
            if f[0].startswith("zts") and len(f) == 1:
                cur.setdefault("_desc", f[0])
            else:
                cur.setdefault(f[0], f[1:])
    if cur:
        yield cur


def _bcards(rec: dict, key: str, groups: int, size: int = 5) -> list[list[int]]:
    vals = rec.get(key) or []
    out = []
    for g in range(groups):
        chunk = vals[g * size:(g + 1) * size]
        if len(chunk) < size:
            break
        try:
            nums = [int(v) for v in chunk]
        except ValueError:
            continue
        if nums[0] > 0 or (nums[0] == 0 and any(nums[1:])):
            out.append(nums)
    return out


# ---------------------------------------------------------------- items
def item(rec: dict) -> dict:
    pocket = num(rec, "INDEX", 2)
    pocket_norm = {4: 0, 8: 0, 9: 1, 10: 2}.get(pocket, pocket)
    cat = col(rec, "INDEX", 3)
    try:
        itype = int(f"{pocket_norm}{cat}") if cat != "-1" else 0
    except ValueError:
        itype = 0
    slot = num(rec, "INDEX", 5)
    out = {
        "vnum": num(rec, "VNUM", 2), "price": num(rec, "VNUM", 3), "name_key": col(rec, "NAME", 2, ""),
        "desc_key": rec.get("_desc", ""), "type": ITEM_TYPES.get(itype, str(itype)), "type_id": itype,
        "subtype": num(rec, "INDEX", 4), "slot": SLOTS.get(slot, "") if pocket in (0, 4, 8) else "",
        "icon": num(rec, "INDEX", 6), "morph": num(rec, "INDEX", 7),
        "attack_type": ATTACK_TYPES.get(num(rec, "TYPE", 2), ""),
        "classes": [n for bit, n in CLASSES if num(rec, "TYPE", 3) & bit] if num(rec, "TYPE", 3) else ["all"],
        "tradable": col(rec, "FLAG", 7) == "0", "droppable": col(rec, "FLAG", 6) == "0",
        "soldable": col(rec, "FLAG", 5) == "0", "heroic": col(rec, "FLAG", 22) == "1",
        "binds": col(rec, "FLAG", 15) == "1",
        "sex": "male" if col(rec, "FLAG", 18) == "1" else "female" if col(rec, "FLAG", 17) == "1" else "any",
    }
    layout = LAYOUT.get(itype, {})
    if itype == 3 and slot == 10:
        layout = {"element": 2, "element_rate": 3}
    elif itype == 3 and slot in (6, 7, 8):
        layout = {"level": 2, "max_cellon_level": 3, "max_cellons": 4}
    elif itype == 3 and slot == 11:
        layout = {"level": 2, "effect_value": 3}
    for field, c in layout.items():
        v = num(rec, "DATA", c)
        if v:
            out[field] = ELEMENTS.get(v, v) if field == "element" else v
    if itype in (0, 1, 2, 3, 4):
        sp = slot == 12
        for el, (a, b) in (("fire", (7, 15)), ("water", (8, 16)), ("light", (9, 17)), ("dark", (11, 18))):
            v = num(rec, "DATA", b if sp else a)
            if v and itype != 0:
                out[f"{el}_resistance"] = v
    if itype == 2 and slot in (13, 14, 15, 16):
        out["valid_hours"] = num(rec, "DATA", 13)                # 0 = for ever
    if itype == 21 and num(rec, "DATA", 6) and not any(num(rec, "DATA", c) for c in (2, 3, 4, 5)):
        out["sp_points"] = num(rec, "DATA", 6)
    cards = _bcards(rec, "BUFF", 5)
    if cards:
        out["bcards"] = cards
    return out


# ---------------------------------------------------------------- monsters (NosCore.Algorithm)
_HP_TIERS = [(82, 35), (72, 25), (62, 18), (52, 15), (37, 12)]
_HP_RACE = [(0, 2, 138), (10, 10, 610), (5, 0, 105), (0, 0, 205), (2, 5, 695), (-2, -3, 263), (0, -7, 21)]
_MP_RACE = [(4.75, 0, 0, 0), (178.75, 10, 8, 0), (50.75, -2, 4, 0), (50.75, 0, 4, 0), (385.75, 10, 6, 1),
            (23.75, -2, 2, 1), (705.75, 5, 14, 0)]


def _eff_level(level: int, factor: int, bonus: int) -> int:
    if factor == 0:
        return level
    return level + math.floor(((level - 1) / (10.0 / factor)) + bonus)


def base_hp(race: int, level: int) -> int:
    if race == 8:
        return 7
    growth, linear, const = _HP_RACE[race] if race < len(_HP_RACE) else (0, 0, 0)
    x = _eff_level(level, growth, 0)
    hp = math.floor(0.5 * x * x + (15.5 + linear) * x + const)
    tenths = next((t for lv, t in _HP_TIERS if level >= lv), 10)
    return hp * tenths // 10


def base_mp(race: int, level: int) -> int:
    if race == 8:
        return 4
    const, growth, linear, bonus = _MP_RACE[race] if race < len(_MP_RACE) else (0, 0, 0, 0)
    x = _eff_level(level, growth, bonus)
    steps = math.floor((x - 6) / 4.0)
    mp = math.floor((5.25 + linear) * x + const) + (steps + 1) * 2 * (((x - 2) % 4) + 1 + steps * 2)
    return int(mp)


def _fdiv(v: int, d: int) -> int:
    return v // d if v >= 0 else -((-v + d - 1) // d)


class _Curve:
    def __init__(self, n, d, o, c):
        self.n, self.d, self.o, self.c = n, d, o, c

    def share(self, level, growth, gd):
        return _fdiv(((self.n * level) + self.o) * gd + self.d * growth * (level - 1), self.d * gd)

    def at(self, level, growth, gd):
        return self.share(level, growth, gd) + self.c


def _rc(*a):
    c = [_Curve(*x) if isinstance(x, tuple) else x for x in a]
    return dict(zip(("close", "distance", "magic", "dodge", "melee_min", "melee_max", "melee_hit",
                     "ranged_min", "ranged_max", "ranged_hit_const", "magic_min", "magic_max"), c))


_DEFAULT = _rc((1, 2, 1, 15), (1, 2, 0, 14), (1, 2, 1, 10), (1, 1, 0, 26), (1, 1, 0, 28), (1, 1, 0, 34),
               (1, 1, 0, 22), (1, 1, 0, 23), (1, 1, 0, 29), 28, (1, 1, 0, 18), (1, 1, 0, 24))
_RACES = [
    _DEFAULT,
    _rc((1, 1, 0, 19), (1, 1, 0, 17), (1, 1, 0, 18), (2, 1, 0, 33), (2, 1, 0, 35), (2, 1, 0, 41), (2, 1, 0, 29),
        (2, 1, 0, 30), (2, 1, 0, 36), 42, (2, 1, 0, 33), (2, 1, 0, 39)),
    _rc((3, 4, 1, 14), (1, 2, 1, 15), (2, 5, 3, 14), (1, 1, 0, 29), (3, 2, 1, 25), (3, 2, 1, 31), (1, 1, 0, 25),
        (1, 1, 0, 26), (1, 1, 0, 32), 34, (4, 5, 1, 26), (4, 5, 1, 32)),
    _rc((1, 2, 1, 14), (1, 2, 1, 15), (1, 2, 1, 14), (1, 1, 0, 29), (1, 1, 0, 26), (1, 1, 0, 32), (1, 1, 0, 25),
        (1, 1, 0, 26), (1, 1, 0, 32), 34, (1, 1, 0, 26), (1, 1, 0, 32)),
    _rc((3, 5, 4, 16), (3, 5, 4, 17), (1, 1, 0, 16), (6, 5, 4, 33), (6, 5, 4, 30), (6, 5, 4, 36), (6, 5, 4, 29),
        (6, 5, 4, 30), (6, 5, 4, 36), 42, (2, 1, 0, 30), (2, 1, 0, 36)),
    _rc((2, 5, 0, 13), (2, 5, 0, 14), (2, 5, 0, 13), (4, 5, 1, 26), (4, 5, 1, 23), (4, 5, 1, 29), (4, 5, 1, 22),
        (4, 5, 1, 23), (4, 5, 1, 29), 28, (4, 5, 1, 23), (4, 5, 1, 29)),
    _rc((1, 2, 0, 11), (1, 2, 1, 15), (3, 4, 1, 24), (1, 1, 0, 29), (1, 1, 0, 19), (1, 1, 0, 25), (1, 1, 0, 25),
        (1, 1, 0, 26), (1, 1, 0, 32), 34, (3, 2, 1, 45), (3, 2, 1, 51)),
    None,
    _rc((0, 1, 0, 10), (0, 1, 0, 11), (0, 1, 0, 10), (0, 1, 0, 20), (0, 1, 0, 17), (0, 1, 0, 23), (0, 1, 0, 16),
        (0, 1, 0, 17), (0, 1, 0, 23), 16, (0, 1, 0, 17), (0, 1, 0, 23)),
]


def _curves(race: int) -> dict:
    return (_RACES[race] if race < len(_RACES) else None) or _DEFAULT


def monster(rec: dict) -> dict:
    lv, race = max(0, num(rec, "LEVEL", 2)), num(rec, "RACE", 2)
    c = _curves(race)
    armor, weapon, cls = num(rec, "ARMOR", 2), num(rec, "WEAPON", 2), num(rec, "ZSKILL", 2)
    up = _fdiv(weapon - 1, 5)
    mins = {1: c["ranged_min"], 2: c["magic_min"]}.get(cls, c["melee_min"])
    maxs = {1: c["ranged_max"], 2: c["magic_max"]}.get(cls, c["melee_max"])
    if cls == 2:
        hit = 70
    elif cls == 1:
        hit = 2 * c["melee_hit"].share(lv, 0, 10) + 4 * weapon + c["ranged_hit_const"]
    else:
        hit = c["melee_hit"].at(lv, 0, 10) + 4 * weapon
    etc = num(rec, "ETC", 2)
    out = {
        "vnum": num(rec, "VNUM", 2), "name_key": col(rec, "NAME", 2, ""), "level": lv,
        "race": RACES.get(race, str(race)), "race_type": num(rec, "RACE", 3),
        "element": ELEMENTS.get(num(rec, "ATTRIB", 2), ""), "element_rate": num(rec, "ATTRIB", 3),
        "fire_resistance": num(rec, "ATTRIB", 4), "water_resistance": num(rec, "ATTRIB", 5),
        "light_resistance": num(rec, "ATTRIB", 6), "dark_resistance": num(rec, "ATTRIB", 7),
        "hp": num(rec, "HP/MP", 2) + base_hp(race, lv), "mp": num(rec, "HP/MP", 3) + base_mp(race, lv),
        "xp": max(0, lv * (70 if lv >= 19 else 60) + num(rec, "EXP", 2)),
        "job_xp": max(0, num(rec, "EXP", 3) + 105),
        "aggressive": col(rec, "PREATT", 2) != "0", "notice_range": num(rec, "PREATT", 4),
        "speed": num(rec, "PREATT", 5), "respawn_seconds": num(rec, "PREATT", 6) / 10,
        "attack_type": ATTACK_TYPES.get(cls, ""), "attack_range": num(rec, "ZSKILL", 3),
        "attack_cooldown_seconds": num(rec, "ZSKILL", 6) / 10,
        "damage_min": mins.at(lv, 0, 10) + 3 * weapon + up + num(rec, "WEAPON", 4),
        "damage_max": maxs.at(lv, 0, 10) + 5 * weapon - up + num(rec, "WEAPON", 5),
        "hit_rate": hit + num(rec, "WEAPON", 6),
        "critical_chance": max(0, 4 + num(rec, "WEAPON", 7)), "critical_rate": 70 + num(rec, "WEAPON", 8),
        "close_defence": c["close"].at(lv, 0, 20) + 2 * armor + _fdiv(2 * armor + 10, 25) + num(rec, "ARMOR", 3),
        "distance_defence": c["distance"].at(lv, 0, 20) + 2 * armor + _fdiv(9 * armor + 20, 25)
        + num(rec, "ARMOR", 4),
        "magic_defence": c["magic"].at(lv, 0, 20) + 2 * armor + _fdiv(armor + 5, 25) + num(rec, "ARMOR", 5),
        "dodge": c["dodge"].at(lv, 0, 10) + 4 * armor + num(rec, "ARMOR", 6),
        "boss": bool(etc & 0x40000000), "icon": num(rec, "SETTING", 2),
    }
    skills = []
    for g in range(5):
        v, ch = num(rec, "SKILL", 2 + g * 3), num(rec, "SKILL", 3 + g * 3)
        if v > 0:
            skills.append({"skill": v, "chance": ch, "basic_attack": col(rec, "SKILL", 4 + g * 3) == "2"})
    if skills:
        out["skills"] = skills
    drops = []
    for g in range(20):
        v = num(rec, "ITEM", 2 + g * 3)
        if v in (-1, 0) and g:
            continue
        if v > 0:
            drops.append({"item": v, "chance_percent": num(rec, "ITEM", 3 + g * 3) / 1000,
                          "amount": num(rec, "ITEM", 4 + g * 3)})
    if drops:
        out["drops"] = drops
    cards = _bcards(rec, "BASIC", 10) + _bcards(rec, "CARD", 4)
    if cards:
        out["bcards"] = cards
    return out


# ---------------------------------------------------------------- skills and buffs
def skill(rec: dict) -> dict:
    lv = [num(rec, "LEVEL", k) for k in range(2, 7)]
    out = {
        "vnum": num(rec, "VNUM", 2), "name_key": col(rec, "NAME", 2, ""),
        "skill_type": num(rec, "TYPE", 2), "cast_id": num(rec, "TYPE", 3),
        "class": num(rec, "TYPE", 4), "element": ELEMENTS.get(num(rec, "TYPE", 7), ""),
        "cp_cost": max(0, num(rec, "COST", 2)), "price": num(rec, "COST", 3),
        "target_type": num(rec, "TARGET", 2), "hit_type": num(rec, "TARGET", 3),
        "range": num(rec, "TARGET", 4), "area": num(rec, "TARGET", 5),
        "upgrade_of": num(rec, "DATA", 2), "cast_time_seconds": num(rec, "DATA", 6) / 10,
        "cooldown_seconds": num(rec, "DATA", 7) / 10, "mp_cost": num(rec, "DATA", 10),
        "item_needed": num(rec, "DATA", 12),
        "level": max(0, lv[0]),
    }
    return out


def card(rec: dict) -> dict:
    out = {
        "id": num(rec, "VNUM", 2), "name_key": col(rec, "NAME", 2, ""), "desc_key": col(rec, "DESC", 2, ""),
        "level": num(rec, "GROUP", 3), "group": num(rec, "GROUP", 2),
        "buff_type": BUFF_TYPES.get(num(rec, "STYLE", 3), ""), "kind": num(rec, "STYLE", 2),
        "effect": num(rec, "EFFECT", 2), "duration_seconds": num(rec, "TIME", 2) / 10,
        "delay_seconds": num(rec, "TIME", 3) / 10, "then_buff": num(rec, "LAST", 2),
        "then_buff_chance": num(rec, "LAST", 3),
    }
    cards = _bcards(rec, "1ST", 3, 6) + _bcards(rec, "2ST", 2, 6)
    if cards:
        out["bcards"] = cards
    return out


# ---------------------------------------------------------------- build
def build(gtd_dir: str, lang_dir: str, lang: str = "uk") -> dict:
    """All of it, with names and descriptions in the chosen language."""
    def texts(table):
        try:
            return names.read_lang(lang_dir, lang, table)
        except OSError:
            return {}
    out = {"language": lang, "source": "NosTale client files", "items": [], "monsters": [], "skills": [],
           "buffs": []}
    for key, file, table, fn in (("items", "Item.dat", "Item", item), ("monsters", "monster.dat", "monster", monster),
                                 ("skills", "Skill.dat", "Skill", skill), ("buffs", "Card.dat", "Card", card)):
        path = os.path.join(gtd_dir, file)
        if not os.path.isfile(path):
            continue
        tx = texts(table)
        for rec in records(path):
            try:
                d = fn(rec)
            except (ValueError, IndexError):
                continue
            d["name"] = tx.get(d.pop("name_key", ""), "")
            if "desc_key" in d:
                desc = tx.get(d.pop("desc_key"), "")
                if desc:
                    d["description"] = desc.replace("[n]", "\n").strip()
            out[key].append(d)
    return out


def save(data: dict, path: str, pretty: bool = True) -> None:
    """pretty: one value per line (for people); off = one long line, written several times faster."""
    with open(path, "w", encoding="utf-8") as f:
        if pretty:
            json.dump(data, f, ensure_ascii=False, indent=1)
        else:
            f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
