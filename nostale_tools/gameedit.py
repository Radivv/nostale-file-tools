"""Form-style editing of items and monsters on top of datedit + gamedata.

A field is (id, label, kind, line key, column, extra):
  int      number stored as is
  flag     yes/no; extra True = stored inverted (1 means "no")
  scaled   shown in seconds, stored in tenths
  choice   extra = {stored number: label}
  derived  the value the game shows is "formula + stored bonus" (monster HP, XP, damage ...);
           you type the final value and the bonus is moved by the difference
Written from scratch for this project; the column numbers come from gamedata.py (NosCore).
"""
from __future__ import annotations

from . import gamedata
from .datedit import DatFile

LABELS = {"level": "Level", "damage_min": "Damage min", "damage_max": "Damage max", "hit_rate": "Hit rate",
          "critical_luck": "Critical chance %", "critical_rate": "Critical damage %", "basic_upgrade": "Upgrade +",
          "close_defence": "Melee defence", "distance_defence": "Ranged defence", "magic_defence": "Magic defence",
          "dodge": "Dodge", "element": "Element (0-4)", "element_rate": "Element rate", "speed": "Speed",
          "sp_type": "SP type", "job_level": "Job level", "reputation": "Reputation", "effect": "Effect id",
          "effect_value": "Effect value", "hp": "HP", "mp": "MP", "miniland_points": "Miniland points",
          "width": "Width", "height": "Height", "max_cellon_level": "Max cellon level",
          "max_cellons": "Max cellons"}
ELEMENT_CHOICE = {0: "Neutral", 1: "Fire", 2: "Water", 3: "Light", 4: "Dark"}


def item_fields(dat: DatFile, vnum) -> list[tuple]:
    rec = dat.record(vnum)
    info = gamedata.item(rec)
    itype, slot = info["type_id"], gamedata.num(rec, "INDEX", 5)
    layout = dict(gamedata.LAYOUT.get(itype, {}))
    if itype == 3 and slot == 10:
        layout = {"element": 2, "element_rate": 3}
    elif itype == 3 and slot in (6, 7, 8):
        layout = {"level": 2, "max_cellon_level": 3, "max_cellons": 4}
    elif itype == 3 and slot == 11:
        layout = {"level": 2, "effect_value": 3}
    out = [("price", "Price (gold)", "int", "VNUM", 3, None), ("icon", "Icon number", "int", "INDEX", 6, None)]
    for name, c in layout.items():
        out.append((name, LABELS.get(name, name), "int", "DATA", c, None))
    if itype == 2 and slot in (13, 14, 15, 16):
        out.append(("valid_hours", "Works for (hours, 0 = for ever)", "int", "DATA", 13, None))
    if itype == 21 and not any(gamedata.num(rec, "DATA", c) for c in (2, 3, 4, 5)):
        out.append(("sp_points", "Gives back SP points", "int", "DATA", 6, None))
    if itype in (1, 2, 3, 4):
        sp = slot == 12
        for el, (a, b) in (("Fire", (7, 15)), ("Water", (8, 16)), ("Light", (9, 17)), ("Dark", (11, 18))):
            out.append((f"{el.lower()}_resistance", f"{el} resistance", "int", "DATA", b if sp else a, None))
    if itype in (0, 1, 2) and slot in (0, 1, 2, 5, 9, 13, 14):
        out.append(("look", "Look on the character (number)", "int", "INDEX", 7, None))
    out += [("class_mask", "Class mask", "int", "TYPE", 3, None),
            ("tradable", "Can be traded", "flag", "FLAG", 7, True),
            ("droppable", "Can be dropped", "flag", "FLAG", 6, True),
            ("soldable", "Can be sold", "flag", "FLAG", 5, True),
            ("heroic", "Heroic", "flag", "FLAG", 22, False)]
    return out


MONSTER_FIELDS = [
    ("level", "Level", "int", "LEVEL", 2, None),
    ("skin", "Look (skin number)", "int", "SETTING", 2, None),
    ("hp", "HP", "derived", "HP/MP", 2, None), ("mp", "MP", "derived", "HP/MP", 3, None),
    ("xp", "XP", "derived", "EXP", 2, None), ("job_xp", "Job XP", "derived", "EXP", 3, None),
    ("damage_min", "Damage min", "derived", "WEAPON", 4, None),
    ("damage_max", "Damage max", "derived", "WEAPON", 5, None),
    ("hit_rate", "Hit rate", "derived", "WEAPON", 6, None),
    ("close_defence", "Melee defence", "derived", "ARMOR", 3, None),
    ("distance_defence", "Ranged defence", "derived", "ARMOR", 4, None),
    ("magic_defence", "Magic defence", "derived", "ARMOR", 5, None),
    ("dodge", "Dodge", "derived", "ARMOR", 6, None),
    ("element", "Element", "choice", "ATTRIB", 2, ELEMENT_CHOICE),
    ("element_rate", "Element rate", "int", "ATTRIB", 3, None),
    ("fire_resistance", "Fire resistance", "int", "ATTRIB", 4, None),
    ("water_resistance", "Water resistance", "int", "ATTRIB", 5, None),
    ("light_resistance", "Light resistance", "int", "ATTRIB", 6, None),
    ("dark_resistance", "Dark resistance", "int", "ATTRIB", 7, None),
    ("aggressive", "Attacks first", "flag", "PREATT", 2, False),
    ("notice_range", "Notices you at (cells)", "int", "PREATT", 4, None),
    ("speed", "Speed", "int", "PREATT", 5, None),
    ("respawn_seconds", "Respawn (seconds)", "scaled", "PREATT", 6, None),
]


def _int(s) -> int:
    try:
        return int(str(s).strip())
    except ValueError:
        return 0


def read(dat: DatFile, vnum, fields: list, shown=None) -> dict:
    """Current values; `shown` = gamedata dict of the record for derived fields."""
    out = {}
    for fid, _, kind, key, c, extra in fields:
        try:
            raw = _int(dat.get(vnum, key, c))
        except KeyError:
            continue
        if kind == "flag":
            out[fid] = (raw == 0) if extra else (raw != 0)
        elif kind == "scaled":
            out[fid] = raw / 10
        elif kind == "derived":
            out[fid] = (shown or {}).get(fid, raw)
        else:
            out[fid] = raw
    return out


def apply(dat: DatFile, vnum, fields: list, old: dict, new: dict, shown_fn=None) -> list[str]:
    """Write the values that differ from `old`. Returns the ids that changed."""
    changed = []
    todo_derived = []
    for fid, _, kind, key, c, extra in fields:
        if fid not in new or fid not in old:
            continue
        v = new[fid]
        if kind == "derived":
            todo_derived.append((fid, key, c, v))
            continue
        if v == old[fid]:
            continue
        if kind == "flag":
            raw = (0 if v else 1) if extra else (1 if v else 0)
        elif kind == "scaled":
            raw = round(float(v) * 10)
        else:
            raw = int(v)
        dat.set(vnum, key, c, raw)
        changed.append(fid)
    shown = shown_fn(dat.record(vnum)) if shown_fn and todo_derived else {}
    for fid, key, c, v in todo_derived:          # the numbers of the form are final: a new level must not move them
        raw = _int(dat.get(vnum, key, c))
        if int(v) == int(shown.get(fid, raw)):
            continue
        dat.set(vnum, key, c, raw + int(v) - int(shown.get(fid, raw)))
        if shown_fn and int(shown_fn(dat.record(vnum)).get(fid, v)) != int(v):
            dat.set(vnum, key, c, 0)             # the old value was cut off at 0: count from the plain formula
            dat.set(vnum, key, c, int(v) - int(shown_fn(dat.record(vnum)).get(fid, 0)))
        if v != old[fid]:
            changed.append(fid)
    return changed


def get_drops(dat: DatFile, vnum) -> list[tuple[int, float, int]]:
    out = []
    for g in range(20):
        v = _int(dat.get(vnum, "ITEM", 2 + g * 3))
        if v > 0:
            out.append((v, _int(dat.get(vnum, "ITEM", 3 + g * 3)) / 1000, _int(dat.get(vnum, "ITEM", 4 + g * 3))))
    return out


def set_drops(dat: DatFile, vnum, drops: list[tuple[int, float, int]]) -> None:
    drops = [d for d in drops if d[0] > 0][:20]
    for g in range(20):
        item, chance, amount = drops[g] if g < len(drops) else (-1, 0, 0)
        dat.set(vnum, "ITEM", 2 + g * 3, int(item))
        dat.set(vnum, "ITEM", 3 + g * 3, round(float(chance) * 1000))
        dat.set(vnum, "ITEM", 4 + g * 3, int(amount))


def parse_drops(text: str) -> list[tuple[int, float, int]]:
    """One drop per line: item number, chance in percent, amount (spaces or ; between)."""
    out = []
    for line in text.replace(";", " ").replace(",", ".").splitlines():
        p = line.split("#")[0].split()
        if not p:
            continue
        if len(p) < 2:
            raise ValueError(f"'{line.strip()}': write the item number, the chance in % and the amount")
        out.append((int(p[0]), float(p[1].rstrip("%")), int(p[2]) if len(p) > 2 else 1))
    if len(out) > 20:
        raise ValueError("a monster can have at most 20 drops")
    return out


# ---------------------------------------------------------------- skills, buffs, quests
SKILL_FIELDS = [
    ("level", "Level needed", "int", "LEVEL", 2, None),
    ("cp_cost", "CP cost", "int", "COST", 2, None),
    ("price", "Price (gold)", "int", "COST", 3, None),
    ("class", "Class number", "int", "TYPE", 4, None),
    ("element", "Element", "choice", "TYPE", 7, ELEMENT_CHOICE),
    ("mp_cost", "MP cost", "int", "DATA", 10, None),
    ("cast_time_seconds", "Cast time (seconds)", "scaled", "DATA", 6, None),
    ("cooldown_seconds", "Cooldown (seconds)", "scaled", "DATA", 7, None),
    ("range", "Range (cells)", "int", "TARGET", 4, None),
    ("area", "Area (cells)", "int", "TARGET", 5, None),
    ("target_type", "Target type", "int", "TARGET", 2, None),
    ("hit_type", "Hit type", "int", "TARGET", 3, None),
    ("item_needed", "Item needed (number)", "int", "DATA", 12, None),
    ("upgrade_of", "Upgrade of skill", "int", "DATA", 2, None),
]
BUFF_CHOICE = {0: "Good", 1: "Neutral", 2: "Bad"}
CARD_FIELDS = [
    ("level", "Level", "int", "GROUP", 3, None),
    ("group", "Group", "int", "GROUP", 2, None),
    ("buff_type", "Kind", "choice", "STYLE", 3, BUFF_CHOICE),
    ("duration_seconds", "Lasts (seconds)", "scaled", "TIME", 2, None),
    ("delay_seconds", "Starts after (seconds)", "scaled", "TIME", 3, None),
    ("effect", "Effect id", "int", "EFFECT", 2, None),
    ("then_buff", "Then gives buff", "int", "LAST", 2, None),
    ("then_buff_chance", "Chance of that %", "int", "LAST", 3, None),
]
QUEST_FIELDS = [
    ("quest_type", "Quest type", "int", "VNUM", 3, None),
    ("level_min", "Level from", "int", "LEVEL", 2, None),
    ("level_max", "Level to", "int", "LEVEL", 3, None),
    ("next_quest", "Next quest (-1 = none)", "int", "LINK", 2, None),
    ("goal_1", "Goal: first number", "int", "DATA", 2, None),
    ("goal_2", "Goal: second number", "int", "DATA", 3, None),
    ("goal_3", "Goal: third number", "int", "DATA", 4, None),
    ("goal_4", "Goal: amount", "int", "DATA", 5, None),
    ("target_map", "Target map", "int", "TARGET", 4, None),                  # the file keeps x, y, map
    ("target_x", "Target x", "int", "TARGET", 2, None),
    ("target_y", "Target y", "int", "TARGET", 3, None),
    ("start_dialog", "Dialog at the start (-1 = none)", "int", "TALK", 2, None),
    ("end_dialog", "Dialog at the end (-1 = none)", "int", "TALK", 3, None),
    ("needs_quest", "Needs this quest first (-1 = none)", "int", "VNUM", 6, None),
    ("prize_1", "Prize 1 (-1 = none)", "int", "PRIZE", 2, None),
    ("prize_2", "Prize 2", "int", "PRIZE", 3, None),
    ("prize_3", "Prize 3", "int", "PRIZE", 4, None),
    ("prize_4", "Prize 4", "int", "PRIZE", 5, None),
]


def quest(rec: dict) -> dict:
    n = lambda k, c: gamedata.num(rec, k, c)
    return {"vnum": n("VNUM", 2), "quest_type": n("VNUM", 3), "level_min": n("LEVEL", 2), "level_max": n("LEVEL", 3),
            "name_key": gamedata.col(rec, "TITLE", 2, ""), "desc_key": gamedata.col(rec, "DESC", 2, ""),
            "next_quest": n("LINK", 2), "prizes": [n("PRIZE", c) for c in range(2, 6) if n("PRIZE", c) > 0]}


# What the numbers of a prize mean - taken from the notes the game's authors left in qstprize.dat itself.
PRIZE_TYPES = {1: "Gold: amount", 2: "Gold: per monster killed", 3: "XP: % of a level (%, level)",
               4: "XP: per monster killed", 5: "Job XP", 7: "Items (up to 4 numbers), 5th = amount",
               8: "One item out of these", 9: "Reputation", 14: "Item that fits the class, 5th = amount",
               15: "Hero XP: % of a level (%, level)", 17: "Raise level to", 18: "Raise level, job level to"}
PRIZE_FIELDS = [("prize_type", "Kind", "choice", "VNUM", 3, PRIZE_TYPES)] + [
    (f"value_{n}", f"Number {n}", "int", "DATA", n + 1, None) for n in range(1, 6)]


def prize(rec: dict) -> dict:
    n = lambda k, c: gamedata.num(rec, k, c)
    return {"vnum": n("VNUM", 2), "prize_type": n("VNUM", 3), "values": [n("DATA", c) for c in range(2, 7)]}


def prize_text(p: dict, item_name=None) -> str:
    """Short description of a prize for lists."""
    v, t = p["values"], p["prize_type"]
    nm = (lambda x: (item_name(x) if item_name else "") or f"item {x}")
    if t == 1:
        return f"{v[0]:,} gold"
    if t in (7, 14):
        items = [nm(x) for x in v[:4] if x > 0]
        return f"{max(v[4], 1)} × " + " / ".join(items)
    if t == 8:
        return "one of: " + ", ".join(nm(x) for x in v if x > 0)
    if t == 9:
        return f"{v[0]:,} reputation"
    if t in (3, 15):
        return f"{v[0]}% of the {'hero ' if t == 15 else ''}XP of level {abs(v[1])}"
    if t == 17:
        return f"level becomes {v[0]}"
    if t == 18:
        return f"level becomes {v[0]}, job level {v[1]}"
    return PRIZE_TYPES.get(t, f"type {t}") + " → " + " ".join(str(x) for x in v if x != -1)


TEAM_FIELDS = [(f"member_{n}", f"Member {n} (monster number)", "int", "TARGET", n + 1, None) for n in range(1, 5)] + [
    ("where", "Works", "choice", "BUFF", 3, {0: "Everywhere", 1: "Only in the Celestial Spire"}),
    ("who", "For", "choice", "BUFF", 4, {0: "Everyone", 1: "The character", 2: "The pet", 3: "The partner",
                                         4: "Pet and partner"}),
    ("buff", "Buff number", "int", "BUFF", 5, None)]
FISH_FIELDS = [("level_min", "Level from", "int", "LEVEL", 2, None), ("level_max", "Level to", "int", "LEVEL", 3, None)]
MALL_FIELDS = [("category", "Category", "int", "ITEM", 2, None), ("subcategory", "Sub-category", "int", "ITEM", 3, None),
               ("item", "Item number", "int", "ITEM", 4, None), ("item_2", "Second item number", "int", "ITEM", 5, None),
               ("cost", "Price (first COST number)", "int", "COST", 2, None)]


def team(rec: dict) -> dict:
    n = lambda k, c: gamedata.num(rec, k, c)
    return {"vnum": n("VNUM", 2), "members": [n("TARGET", c) for c in range(2, 6)], "buff": n("BUFF", 5)}


def fish(rec: dict) -> dict:
    return {"vnum": gamedata.num(rec, "VNUM", 2), "level_min": gamedata.num(rec, "LEVEL", 2),
            "level_max": gamedata.num(rec, "LEVEL", 3)}


def mall(rec: dict) -> dict:
    return {"vnum": gamedata.num(rec, "VNUM", 2), "item": gamedata.num(rec, "ITEM", 4),
            "cost": gamedata.num(rec, "COST", 2)}


def get_catch(dat: DatFile, vnum, key: str) -> list[tuple[int, float]]:
    """Fishing spot lists. key "ITEM" = fish (stored: 10000 = 100%), "BASIC" = other items (1000 = 1%)."""
    div = 100 if key == "ITEM" else 1000
    return [(_int(dat.get_at(i, 3)), _int(dat.get_at(i, 4)) / div) for i in dat.lines_of(vnum, key)]


def set_catch(dat: DatFile, vnum, key: str, rows: list[tuple[int, float]]) -> None:
    mul = 100 if key == "ITEM" else 1000
    dat.set_lines(vnum, key, [[int(v), round(float(ch) * mul)] for v, ch in rows], key + "T")


def parse_catch(text: str) -> list[tuple[int, float]]:
    out = []
    for line in text.replace(";", " ").replace(",", ".").splitlines():
        q = line.split("#")[0].split()
        if not q:
            continue
        if len(q) < 2:
            raise ValueError(f"'{line.strip()}': write the item number and the chance in %")
        out.append((int(q[0]), float(q[1].rstrip("%"))))
    if len(out) > 30:
        raise ValueError("at most 30 lines")
    return out


def _skill_shown(rec: dict) -> dict:
    return gamedata.skill(rec)


KINDS = {
    "item": {"file": "Item.dat", "table": "Item", "fn": gamedata.item, "cat": "items", "title": "Item",
             "gd": "items"},
    "monster": {"file": "monster.dat", "table": "monster", "fn": gamedata.monster, "cat": "monsters",
                "title": "Monster", "gd": "monsters"},
    "skill": {"file": "Skill.dat", "table": "Skill", "fn": gamedata.skill, "cat": "skills", "title": "Skill",
              "gd": "skills"},
    "buff": {"file": "Card.dat", "table": "Card", "fn": gamedata.card, "cat": "cards", "title": "Buff",
             "gd": "buffs"},
    "quest": {"file": "quest.dat", "table": "quest", "fn": quest, "cat": "quests", "title": "Quest", "gd": None},
    "prize": {"file": "qstprize.dat", "table": "", "fn": prize, "cat": None, "title": "Quest prize", "gd": None},
    "team": {"file": "team.dat", "table": "team", "fn": team, "cat": None, "title": "Team", "gd": None},
    "fish": {"file": "fish.dat", "table": "", "fn": fish, "cat": None, "title": "Fishing spot", "gd": None},
    "mall": {"file": "{lang}_nosmall.dat", "table": "nosmall", "fn": mall, "cat": None, "title": "NosMall offer",
             "gd": None},
}
CAT_KIND = {"items": "item", "looks": "item", "monsters": "monster", "drops": "monster", "skills": "skill",
            "cards": "buff", "quests": "quest"}


def fields_for(kind: str, dat: DatFile, vnum) -> list[tuple]:
    if kind == "item":
        return item_fields(dat, vnum)
    return {"monster": MONSTER_FIELDS, "skill": SKILL_FIELDS, "buff": CARD_FIELDS, "quest": QUEST_FIELDS,
            "prize": PRIZE_FIELDS, "team": TEAM_FIELDS, "fish": FISH_FIELDS, "mall": MALL_FIELDS}[kind]


def text_keys(kind: str, rec: dict) -> tuple[str, str]:
    """(key of the name, key of the description) in the language file; "" when the record has none."""
    if kind == "quest":
        return (rec.get("TITLE") or [""])[0], (rec.get("DESC") or [""])[0]
    if kind in ("prize", "fish"):
        return "", ""
    if kind == "team":
        return (rec.get("TITLE") or [""])[0], (rec.get("DESC") or [""])[0]
    if kind == "mall":
        return (rec.get("TITLE1") or [""])[0], rec.get("_desc", "")
    name = (rec.get("NAME") or [""])[0]
    if kind == "buff":
        return name, (rec.get("DESC") or [""])[0].strip()
    return name, rec.get("_desc", "")


def level_of(kind: str, shown: dict):
    if kind == "quest":
        return shown.get("level_min")
    return shown.get("level")


def values(kind: str, dat: DatFile, vnum) -> tuple[list, dict]:
    """(fields, current values) of one record."""
    fields = fields_for(kind, dat, vnum)
    return fields, read(dat, vnum, fields, KINDS[kind]["fn"](dat.record(vnum)))
