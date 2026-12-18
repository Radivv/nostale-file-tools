"""Effects ("BCards") of items, monsters, skills and buffs: +damage, resistances, chances to give a buff ...

Each effect is a small group of numbers inside the record. BCard.dat and its language file say how the game
names the effect types and their variants. The group layouts follow the parsers of NosCore (MIT).
Written for this project.
"""
from __future__ import annotations

from .datedit import DatFile, LangFile

FIVE = ("type", "first value", "second value", "variant", "third value")
SIX = ("type", "variant", "chance", "third value", "first value", "second value")
SKILL = ("type", "variant", "first value", "second value", "third value")
# kind: [(line key, how many groups in the line, numbers per group, column names, name of the slot)]
LAYOUT = {
    "item": [("BUFF", 5, 5, FIVE, "effect")],
    "monster": [("BASIC", 10, 5, FIVE, "always"), ("CARD", 4, 5, FIVE, "triggered"), ("MODE", 4, 5, FIVE, "in mode")],
    "buff": [("1ST", 3, 6, SIX, "main"), ("2ST", 2, 6, SIX, "extra")],
    "skill": [("BASIC", 0, 5, SKILL, "effect")],          # 0 = one group per line, several BASIC lines
}


def read(dat: DatFile, kind: str, vnum) -> list[dict]:
    """Every effect slot of a record: {slot, names, values, line, col}. Empty slots are included."""
    out = []
    for key, groups, size, names, slot in LAYOUT.get(kind, []):
        lines = dat.lines_of(vnum, key)
        if groups == 0:
            for n, line in enumerate(lines):
                vals = [_int(dat.get_at(line, 3 + c)) for c in range(size)]
                out.append({"slot": f"{slot} {n + 1}", "names": names, "values": vals, "line": line, "col": 3})
        elif lines:
            for g in range(groups):
                col = 2 + g * size
                vals = [_int(dat.get_at(lines[0], col + c)) for c in range(size)]
                out.append({"slot": f"{slot} {g + 1}", "names": names, "values": vals, "line": lines[0], "col": col})
    return out


def write(dat: DatFile, row: dict, values: list[int]) -> bool:
    """Put new numbers into one slot. True if something changed."""
    before = dat.changed
    dat.changed = False
    for c, v in enumerate(values):
        dat.set_at(row["line"], row["col"] + c, int(v))
    changed = dat.changed
    dat.changed = before or changed
    return changed


def _int(s) -> int:
    try:
        return int(str(s).strip())
    except ValueError:
        return 0


def is_empty(values: list[int], names=FIVE) -> bool:
    t = values[names.index("type")]
    return t <= 0 or t == 255


class Names:
    """How the game calls effect types: Names(BCard.dat DatFile, its LangFile).of(type, variant)."""
    def __init__(self, bcard: DatFile | None, lang: LangFile | None) -> None:
        self.bcard, self.lang = bcard, lang

    def of(self, etype: int, variant: int | None = None) -> str:
        if not self.bcard or not self.lang or str(etype) not in self.bcard.index:
            return ""
        rec = self.bcard.record(etype)
        name = self.lang.get((rec.get("NAME") or [""])[0]).strip()
        if variant is not None and 0 <= variant < 5:
            sub = self.lang.get((rec.get(f"SUBJ{variant + 1}") or [""])[0]).strip()
            if sub and sub != name:
                return f"{name}: {sub}" if name else sub
        return name

    def all_types(self) -> list[tuple[int, str]]:
        if not self.bcard:
            return []
        return [(v, self.of(v)) for v in sorted(self.bcard.vnums())]
