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
          "critical_luck": "Critical chance %", "critical_rate": "Critical %", "basic_upgrade": "Upgrade +",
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
    if itype in (1, 2, 3, 4):
        sp = slot == 12
        for el, (a, b) in (("Fire", (7, 15)), ("Water", (8, 16)), ("Light", (9, 17)), ("Dark", (11, 18))):
            out.append((f"{el.lower()}_resistance", f"{el} resistance", "int", "DATA", b if sp else a, None))
    out += [("class_mask", "Class mask", "int", "TYPE", 3, None),
            ("tradable", "Can be traded", "flag", "FLAG", 7, True),
            ("droppable", "Can be dropped", "flag", "FLAG", 6, True),
            ("soldable", "Can be sold", "flag", "FLAG", 5, True),
            ("heroic", "Heroic", "flag", "FLAG", 22, False)]
    return out


MONSTER_FIELDS = [
    ("level", "Level", "int", "LEVEL", 2, None),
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
        if fid not in new or fid not in old or new[fid] == old[fid]:
            continue
        v = new[fid]
        if kind == "derived":
            todo_derived.append((fid, key, c, v))
            continue
        if kind == "flag":
            raw = (0 if v else 1) if extra else (1 if v else 0)
        elif kind == "scaled":
            raw = round(float(v) * 10)
        else:
            raw = int(v)
        dat.set(vnum, key, c, raw)
        changed.append(fid)
    if todo_derived:
        shown = shown_fn(dat.record(vnum)) if shown_fn else {}
        for fid, key, c, v in todo_derived:
            raw = _int(dat.get(vnum, key, c))
            dat.set(vnum, key, c, raw + int(v) - int(shown.get(fid, raw)))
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
