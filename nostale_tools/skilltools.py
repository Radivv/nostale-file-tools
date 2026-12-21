"""Skills by owner (class, specialist card, monsters, partners), numbers of a set of skills, and building a new skill
from an existing one.  Column meanings follow the parsers of NosCore (MIT).  Written for this project."""
from __future__ import annotations

from . import gamedata
from .datedit import DatFile

CLASSES = {0: "Adventurer and general", 1: "Swordsman", 2: "Archer", 3: "Mage", 4: "Martial artist"}
OTHERS = {27: "Pets", 28: "Partners: close combat", 29: "Partners: magic", 30: "Partners: ranged", 31: "Monsters"}
KIND = {0: "passive", 1: "active", 2: "upgrade", 3: "action", 4: "monster skill", 5: "partner skill"}


def owner(dat: DatFile, vnum) -> int:
    return gamedata.num(dat.record(vnum), "TYPE", 4)


def owners(dat: DatFile) -> dict[int, list[int]]:
    """{class number: [skills in the order of the skill bar]}; 32 and up belong to specialist cards."""
    out: dict[int, list] = {}
    for v in dat.vnums():
        rec = dat.record(v)
        n = lambda k, c, rec=rec: gamedata.num(rec, k, c)
        out.setdefault(n("TYPE", 4), []).append((n("TYPE", 2) != 1, n("TYPE", 3), v))
    return {k: [v for *_, v in sorted(rows)] for k, rows in sorted(out.items())}


def card_items(items: DatFile) -> dict[int, int]:
    """{look of the card: its item number} of all specialist cards."""
    out: dict[int, int] = {}
    for v in items.vnums():
        rec = items.record(v)
        if gamedata.num(rec, "INDEX", 5) == 12 and gamedata.num(rec, "INDEX", 3) == 4:
            out.setdefault(gamedata.num(rec, "INDEX", 7), v)
    return out


def owner_names(skills: DatFile, items: DatFile, item_name) -> dict[int, tuple[str, int]]:
    """{class number: (name in English or of the card, item number of the card or 0)}"""
    cards = card_items(items)
    out = {}
    for c, vnums in owners(skills).items():
        if c in CLASSES or c in OTHERS:
            out[c] = (CLASSES.get(c) or OTHERS[c], 0)
            continue
        looks = [gamedata.num(skills.record(v), "DATA", 3) for v in vnums if gamedata.num(skills.record(v), "TYPE", 2) == 1]
        look = max(set(looks), key=looks.count) if looks else -1
        item = cards.get(look, 0)
        out[c] = ((item_name(item) if item else "") or f"#{c}", item)
    return out


def summary(shown: list[dict]) -> dict:
    """Averages of a set of active skills, to compare two classes."""
    act = [s for s in shown if s["skill_type"] == 1]
    n = len(act) or 1
    avg = lambda k: round(sum(s[k] for s in act) / n, 1)
    return {"skills": len(act), "cooldown": avg("cooldown_seconds"), "mp": avg("mp_cost"), "cast": avg("cast_time_seconds"),
            "range": avg("range"), "wide": sum(1 for s in act if s["area"] > 0),
            "supports": sum(1 for s in act if s["target_type"] in (1, 2))}


def free_slots(dat: DatFile, cls: int) -> list[int]:
    """Places on the skill bar this class does not use yet (the bar of a card has 0 to 10, a class more)."""
    used = {gamedata.num(dat.record(v), "TYPE", 3) for v in owners(dat).get(cls, []) if gamedata.num(dat.record(v), "TYPE", 2) == 1}
    return [n for n in range(0, 11 if cls >= 32 else 30) if n not in used]


def give_to(dat: DatFile, vnum, cls: int, slot: int) -> None:
    """Make a skill belong to a class or specialist card."""
    mates = [v for v in owners(dat).get(cls, []) if v != int(vnum) and gamedata.num(dat.record(v), "TYPE", 2) == 1]
    dat.set(vnum, "TYPE", 4, cls)
    dat.set(vnum, "TYPE", 3, slot)
    dat.set(vnum, "DATA", 3, gamedata.num(dat.record(mates[0]), "DATA", 3) if mates else 0)
