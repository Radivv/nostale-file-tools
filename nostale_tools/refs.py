"""Where a thing is used: which monsters drop an item, which quests give it, who sells it ...

Used for the "Where used" list and to warn before a record is deleted. Written from scratch for this project.
"""
from __future__ import annotations

from . import gameedit
from .datedit import DatFile


def usage(kind: str, vnum: int, dats: dict[str, DatFile], world: dict | None = None, name_of=None) -> list[str]:
    """Plain sentences. dats: {"Item.dat": DatFile, ...}; name_of(kind, vnum) -> name (optional)."""
    vnum = int(vnum)
    out: list[str] = []
    nm = (lambda k, v: f"{v} {name_of(k, v)}".strip() if name_of else str(v))
    mon, quest, prize, skill, card, team = (dats.get(f) for f in ("monster.dat", "quest.dat", "qstprize.dat",
                                                                   "Skill.dat", "Card.dat", "team.dat"))
    if kind == "item":
        if mon:
            for v in mon.index:
                try:
                    for item, chance, amount in gameedit.get_drops(mon, v):
                        if item == vnum:
                            out.append(f"dropped by monster {nm('monster', v)} ({chance:g}%)")
                except KeyError:
                    pass
        prizes = set()
        if prize:
            for v in prize.index:
                pz = gameedit.prize(prize.record(v))
                if pz["prize_type"] in (7, 8, 14) and vnum in (pz["values"][:4] if pz["prize_type"] != 8
                                                               else pz["values"]):
                    prizes.add(int(v))
                    out.append(f"given by quest prize {v}")
        if quest and prizes:
            for v in quest.index:
                if prizes & set(gameedit.quest(quest.record(v))["prizes"]):
                    out.append(f"prize of quest {nm('quest', v)}")
        if skill:
            for v in skill.index:
                if gameedit.gamedata.num(skill.record(v), "DATA", 12) == vnum and vnum > 0:
                    out.append(f"needed by skill {nm('skill', v)}")
        if world:
            for i, n in enumerate(world.get("npcs", [])):
                if vnum in (n.get("shop") or {}).get("items", []):
                    out.append(f"sold by NPC {i + 1} ({nm('monster', n['vnum'])}) on map {n['map']}")
            for i, r in enumerate(world.get("recipes", [])):
                if r["item"] == vnum:
                    out.append(f"made by recipe {i + 1}")
                if any(g["item"] == vnum for g in r["ingredients"]):
                    out.append(f"ingredient of recipe {i + 1} (makes {nm('item', r['item'])})")
    elif kind == "monster":
        if team:
            for v in team.index:
                if str(vnum) in (team.record(v).get("TARGET") or [])[:4]:
                    out.append(f"member of team {v}")
        if world:
            n1 = sum(1 for m in world.get("monsters", []) if m["vnum"] == vnum)
            n2 = sum(1 for m in world.get("npcs", []) if m["vnum"] == vnum)
            if n1:
                out.append(f"stands on the maps {n1} times as a monster (server world)")
            if n2:
                out.append(f"stands on the maps {n2} times as an NPC (server world)")
    elif kind == "buff":
        if card:
            for v in card.index:
                if int(v) != vnum and gameedit.gamedata.num(card.record(v), "LAST", 2) == vnum and vnum > 0:
                    out.append(f"follows buff {nm('buff', v)}")
        if team:
            for v in team.index:
                if (team.record(v).get("BUFF") or ["", "", "", ""])[3:4] == [str(vnum)]:
                    out.append(f"given by team {v}")
    elif kind == "skill":
        if skill:
            for v in skill.index:
                if int(v) != vnum and gameedit.gamedata.num(skill.record(v), "DATA", 2) == vnum and vnum > 0:
                    out.append(f"upgraded by skill {nm('skill', v)}")
        if mon:
            for v in mon.index:
                if str(vnum) in (mon.record(v).get("SKILL") or [])[::3]:
                    out.append(f"used by monster {nm('monster', v)}")
    elif kind == "quest":
        if quest:
            for v in quest.index:
                if int(v) != vnum and gameedit.quest(quest.record(v))["next_quest"] == vnum:
                    out.append(f"comes after quest {nm('quest', v)}")
    elif kind == "prize":
        if quest:
            for v in quest.index:
                if vnum in gameedit.quest(quest.record(v))["prizes"]:
                    out.append(f"prize of quest {nm('quest', v)}")
    return out
