"""What an item is made from and what it is good for, as links that can be followed. Written from scratch for this project."""
from __future__ import annotations

from . import gameedit, questtools, world as worlds


class Graph:
    """from_what[item] and to_what[item]: [(how, kind, number, detail)]; how: drop, quest, shop, craft, box / skill, open."""

    def __init__(self, dats: dict, world: dict | None = None) -> None:
        self.from_what: dict[int, list[tuple[str, str, int, str]]] = {}
        self.to_what: dict[int, list[tuple[str, str, int, str]]] = {}
        mon, quest, prize, skill = (dats.get(f) for f in ("monster.dat", "quest.dat", "qstprize.dat", "Skill.dat"))
        if mon:
            for v in mon.index:
                try:
                    drops = gameedit.get_drops(mon, v)
                except (KeyError, ValueError):
                    continue
                for item, chance, amount in drops:
                    self._add(self.from_what, item, "drop", "monster", int(v), f"{chance:g}%" + (f" × {amount}" if amount > 1 else ""))
        given: dict[int, list[int]] = {}
        if prize:
            for v in prize.index:
                pz = gameedit.prize(prize.record(v))
                if pz["prize_type"] in (7, 8, 14):
                    given[int(v)] = [i for i in (pz["values"][:4] if pz["prize_type"] != 8 else pz["values"]) if i > 0]
        if quest:
            for v in quest.index:
                q = gameedit.quest(quest.record(v))
                for p in q["prizes"]:
                    for item in given.get(p, []):
                        self._add(self.from_what, item, "quest", "quest", int(v), "")
                for g in questtools.goals(quest, v):
                    parts = dict(questtools.goal_parts(q["quest_type"], g))
                    if parts.get("item", 0) > 0:
                        n = parts.get("amount", 0)
                        self._add(self.to_what, parts["item"], "quest", "quest", int(v), f"× {n}" if n > 1 else "")
        if skill:
            for v in skill.index:
                item = gameedit.gamedata.num(skill.record(v), "DATA", 12)
                if item > 0:
                    self._add(self.to_what, item, "skill", "skill", int(v), "")
        w = world or {}
        for n in w.get("npcs", []):
            for item in (n.get("shop") or {}).get("items", []):
                self._add(self.from_what, item, "shop", "monster", n["vnum"], str(n["map"]))
        for r in w.get("recipes", []):
            for g in r["ingredients"]:
                self._add(self.from_what, r["item"], "craft", "item", g["item"], f"× {g['amount']}")
                self._add(self.to_what, g["item"], "craft", "item", r["item"], f"× {g['amount']}")
        for b in w.get("boxes", []):
            for p, chance in zip(b["prizes"], worlds.box_chances(b["prizes"])):
                for i in p["items"]:
                    t = f"{chance:.3g}%" + (f" × {i['amount']}" if i["amount"] > 1 else "")
                    self._add(self.from_what, i["item"], "box", "item", int(b["box"]), t)
                    self._add(self.to_what, int(b["box"]), "open", "item", i["item"], t)

    @staticmethod
    def _add(where, item, how, kind, number, detail) -> None:
        row = (how, kind, int(number), detail)
        rows = where.setdefault(int(item), [])
        if row not in rows[-40:]:
            rows.append(row)

    def dead_ends(self) -> dict[str, set[int]]:
        """Items that something needs but nothing gives, and the other way round."""
        need = {i for i, rows in self.to_what.items() if any(r[0] in ("quest", "craft", "skill") for r in rows)}
        return {"no source": need - set(self.from_what), "no use": set(self.from_what) - set(self.to_what)}
