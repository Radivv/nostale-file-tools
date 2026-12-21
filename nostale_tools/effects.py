"""Effects ("BCards") of items, monsters, skills and buffs: +damage, resistances, chances to give a buff ...

Each effect is a small group of numbers inside the record. BCard.dat and its language file say how the game
names the effect types and their variants. The group layouts follow the parsers of NosCore (MIT).
Written for this project.
"""
from __future__ import annotations

import re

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

    # ---------------------------------------------------------------- effects as sentences
    def template(self, etype: int, variant: int, minus: bool = False) -> str:
        """The sentence the game shows for this effect, with %s where the numbers go."""
        if not self.bcard or not self.lang or str(etype) not in self.bcard.index or not 0 <= variant < 5:
            return ""
        rec = self._rec(etype)
        for sign in (("2", "1") if minus else ("1", "2")):
            text = self.lang.get((rec.get(f"LIST{variant + 1}-{sign}") or [""])[0]).strip()
            if text and not text.startswith("zts"):
                return text
        return ""

    def _rec(self, etype) -> dict:
        store = self.__dict__.setdefault("_recs", {})
        if etype not in store:
            store[etype] = self.bcard.record(etype)
        return store[etype]

    def meaning(self, etype: int, variant: int) -> str:
        """What the numbers of an effect are: "number", "numbers", "monster", "buff", "race", "skill", "buffs", "raid", ""."""
        if not self.bcard or str(etype) not in self.bcard.index:
            return ""
        codes = " ".join(self._rec(etype).get("DESC") or []).split()
        if 0 <= variant < len(codes):
            return MEANING.get(codes[variant], "")
        text = self.template(etype, variant)
        return {0: "", 1: "number"}.get(text.count("%s"), "numbers")

    def say(self, names, values, name_of=None) -> str:
        """One effect as the sentence of the game with its numbers and names in it. name_of(kind, number) -> name."""
        x = dict(zip(names, values))
        if is_empty(values, names):
            return ""
        t, v, a, b = x["type"], x["variant"], x["first value"], x["second value"]
        text = self.template(t, v, a < 0)
        if not text:
            return ""
        what, holes = self.meaning(t, v), text.count("%s")
        name = (lambda kind, n: (f"{name_of(kind, n)} (#{n})" if name_of and name_of(kind, n) else f"#{n}"))
        first, second = value_text(a), value_text(b)
        ids = [abs(a) >> 2, abs(b) >> 2]
        if what in ("monster", "buff", "skill"):
            who = name(what, ids[1])
            if (t, v) == (46, 3):                               # one monster turns into another
                put = [name(what, ids[0]), who]
            elif (t, v) in NAME_FIRST and holes > 1 and _NUMBER_LAST.match(text.split("%s", 2)[2]):
                put = [who, first]
            else:
                put = [first, who]
            if holes == 1 and "%s%%" not in text:
                put = [who]
        elif what == "buffs":
            put = [name("buff", ids[0]), name("buff", ids[1])] if holes > 1 else [name("buff", ids[1] or ids[0])]
        elif what in ("race", "raid"):
            put = [f"#{ids[0]}", second]
        else:
            put = [first, second]
        put += [value_text(x.get("third value", 0)), ""]
        out, k = "", 0
        parts = text.split("%s")
        for i, part in enumerate(parts):
            out += part
            if i < len(parts) - 1:
                out += put[k] if k < len(put) else "?"
                k += 1
        out = out.replace("%%", "%")
        chance = x.get("chance", 0)
        return f"{chance} %: {out}" if chance and chance > 0 else out

    def templates(self) -> list[tuple[int, int, bool, str]]:
        """Every effect the game has a sentence for: [(type, variant, minus, sentence)]."""
        out = []
        if not self.bcard:
            return out
        for t in sorted(self.bcard.vnums()):
            for v in range(5):
                plus, minus = self.template(t, v), self.template(t, v, True)
                if plus:
                    out.append((t, v, False, plus))
                if minus and minus != plus:
                    out.append((t, v, True, minus))
        return out


# DESC of BCard.dat: what the two numbers of an effect are (as documented by NosCore, MIT)
MEANING = {"1": "number", "2": "numbers", "3": "monster", "4": "buff", "5": "race", "6": "skill", "7": "buffs", "8": "raid"}
NAME_FIRST = {(46, 2), (59, 2)}                  # in some languages the name stands before the number
_NUMBER_LAST = re.compile(r"\s?(%%|field|Feld|case|pol|pól)", re.I)


def value_text(raw: int) -> str:
    """The files keep four times the number; the two spare bits say that it grows with the level."""
    n = abs(raw >> 2)
    return {0: f"{n}", 1: f"{n} × lv", 3: f"{n} × lv", 2: f"lv / {n}"}[raw & 3]


def raw_value(n: float, minus: bool = False, per_level: bool = False) -> int:
    return (-1 if minus else 1) * int(round(n * 4)) + (1 if per_level else 0)


def sentences(dat: DatFile, kind: str, vnum, names: Names, name_of=None) -> list[str]:
    """What a record does, one sentence for each effect."""
    out = []
    for r in read(dat, kind, vnum):
        if not is_empty(r["values"], r["names"]):
            x = dict(zip(r["names"], r["values"]))
            out.append(names.say(r["names"], r["values"], name_of) or f"{x['type']}.{x['variant']}: {x['first value']}, "
                       f"{x['second value']}")
    return out


def given_buffs(dats: dict[str, DatFile], names: Names) -> dict[int, list[tuple[str, int]]]:
    """{buff: [(kind, number of the record that gives, needs or removes it)]}; dats = {"skill": DatFile, ...}."""
    out: dict[int, list] = {}
    for kind, dat in dats.items():
        for v in dat.vnums():
            hit = set()
            for r in read(dat, kind, v):
                if is_empty(r["values"], r["names"]):
                    continue
                x = dict(zip(r["names"], r["values"]))
                what = names.meaning(x["type"], x["variant"])
                if what in ("buff", "buffs"):
                    hit.add(abs(x["second value"]) >> 2)
                if what == "buffs":
                    hit.add(abs(x["first value"]) >> 2)
            if kind == "buff":
                hit.add(_int(dat.get(v, "LAST", 2)))
            if kind == "skill" and dat.get(v, "TYPE", 2) == "5":      # partner skills: ranks F to S are six cards in a row
                hit |= {c + n for c in hit if 2000 <= c < 4000 for n in range(1, 6)}
            for c in hit - {0, v if kind == "buff" else 0}:
                if c > 0:
                    out.setdefault(c, []).append((kind, v))
    return out
