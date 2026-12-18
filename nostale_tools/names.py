"""Name tables (items, item icons, monsters, quests, skills, cards, costumes, maps) from
unpacked NSgtdData (*.dat) and NSlangData_<LANG> (_code_<lang>_*.txt) files.

Every table is a UTF-8, tab separated text file with a '#' header line.
"""
from __future__ import annotations

import os
from typing import Iterator

# code page of the language files
ENCODINGS = {"pl": "cp1250", "cz": "cp1250", "tr": "cp1254"}   # everything else: cp1252

# inventory bags that hold wearable gear (INDEX, 1st field; same rule as NosSmooth's ItemParser)
EQUIP_BAGS = {"0", "4", "8"}

# EquipmentSlot values (Item.dat INDEX, 4th field) used by look items
LOOK_SLOTS = {"0": "weapon", "1": "armor", "2": "hat", "5": "secondary weapon", "9": "mask",
              "10": "fairy", "13": "suit", "14": "costume hat", "15": "weapon skin", "16": "wings"}


def read_lang(lang_dir: str, lang: str, table: str) -> dict[str, str]:
    """_code_<lang>_<table>.txt -> {key: text}"""
    path = os.path.join(lang_dir, f"_code_{lang}_{table}.txt")
    text = open(path, "rb").read().decode(ENCODINGS.get(lang, "cp1252"), "replace")
    out = {}
    for line in text.replace("\r", "\n").split("\n"):
        if "\t" in line:
            key, value = line.split("\t", 1)
            out[key.strip()] = value.strip()
    return out


def records(gtd_dir: str, name: str) -> Iterator[dict[str, list[str]]]:
    """Records of a .dat file: each starts with a VNUM line; field name -> values."""
    text = open(os.path.join(gtd_dir, name), "rb").read().decode("cp1250", "replace")
    current = None
    for line in text.replace("\r", "\n").split("\n"):
        fields = line.strip().split("\t")
        if fields[0] == "VNUM":
            if current:
                yield current
            current = {"VNUM": fields[1:]}
        elif current is not None and fields[0]:
            current.setdefault(fields[0], fields[1:])
    if current:
        yield current


def _first(rec: dict, key: str, default: str = "") -> str:
    values = rec.get(key) or [default]
    return values[0] if values else default


def _clean(s: str) -> str:
    return s.replace("\t", " ").strip()


def _write(path: str, header: str, rows: list[tuple]) -> int:
    with open(path, "w", encoding="utf-8") as f:
        f.write("# " + header + "\n")
        for row in rows:
            f.write("\t".join(str(x) for x in row) + "\n")
    return len(rows)


def build(gtd_dir: str, lang_dir: str, out_dir: str, lang: str = "uk") -> dict[str, int]:
    """Write all tables into out_dir. Returns {file name: rows}."""
    os.makedirs(out_dir, exist_ok=True)
    out = lambda name: os.path.join(out_dir, name)
    result = {}

    items = read_lang(lang_dir, lang, "Item")
    rows = []
    for r in records(gtd_dir, "Item.dat"):
        name = items.get(_first(r, "NAME"))
        if name:
            vnum = r["VNUM"]
            rows.append((vnum[0], vnum[1] if len(vnum) > 1 else 0, _clean(name)))
    result["items.txt"] = _write(out("items.txt"), "vnum\tprice\tname", rows)

    looks = []
    for r in records(gtd_dir, "Item.dat"):
        idx = r.get("INDEX") or []
        name = items.get(_first(r, "NAME"))
        if len(idx) >= 4 and idx[0] in EQUIP_BAGS and idx[3] in LOOK_SLOTS and name:
            looks.append((idx[3], r["VNUM"][0], _clean(name)))
    icons = []
    for r in records(gtd_dir, "Item.dat"):
        idx = r.get("INDEX") or []
        if len(idx) >= 5 and idx[4].lstrip("-").isdigit() and idx[4] != "-1":
            icons.append((r["VNUM"][0], idx[4]))
    result["item_icons.txt"] = _write(out("item_icons.txt"), "vnum\ticon (file id in NSipData)", icons)

    result["looks.txt"] = _write(out("looks.txt"), "slot\tvnum\tname  (" +
                                 ", ".join(f"{k} {v}" for k, v in LOOK_SLOTS.items()) + ")", looks)

    monsters = read_lang(lang_dir, lang, "monster")
    rows, info = [], []
    for r in records(gtd_dir, "monster.dat"):
        level = _first(r, "LEVEL", "0")
        name = monsters.get(_first(r, "NAME"))
        if name:
            rows.append((r["VNUM"][0], level, _clean(name)))
        drops, it = [], r.get("ITEM") or []
        for i in range(0, len(it) - 2, 3):
            if it[i] in ("-1", ""):
                break
            drops.append(f"{it[i]}:{it[i + 1]}:{it[i + 2]}")
        info.append((r["VNUM"][0], level, ";".join(drops)))
    result["monsters.txt"] = _write(out("monsters.txt"), "vnum\tlevel\tname", rows)
    result["monster_info.txt"] = _write(out("monster_info.txt"),
                                        "vnum\tlevel\tdrop (vnum:chance:amount;...), chance in 1/1000 %", info)

    quests = read_lang(lang_dir, lang, "quest")
    rows = []
    for r in records(gtd_dir, "quest.dat"):
        name = quests.get(_first(r, "DESC")) or quests.get(_first(r, "TITLE"))
        if name:
            rows.append((r["VNUM"][0], _clean(name)))
    result["quests.txt"] = _write(out("quests.txt"), "vnum\tname", rows)

    skills = read_lang(lang_dir, lang, "Skill")
    rows = []
    for r in records(gtd_dir, "Skill.dat"):
        name = skills.get(_first(r, "NAME"))
        kind = r.get("TYPE") or ["0", "0"]
        if name:
            rows.append((r["VNUM"][0], kind[1] if len(kind) > 1 else 0, _clean(name)))
    result["skills.txt"] = _write(out("skills.txt"), "vnum\tcastId\tname", rows)

    cards = read_lang(lang_dir, lang, "Card")
    rows = [(r["VNUM"][0], 0, _clean(cards[_first(r, "NAME")]))
            for r in records(gtd_dir, "Card.dat") if cards.get(_first(r, "NAME"))]
    result["cards.txt"] = _write(out("cards.txt"), "id\t0\teffect name", rows)

    maps = read_lang(lang_dir, lang, "MapIDData")
    text = open(os.path.join(gtd_dir, "MapIDData.dat"), "rb").read().decode("cp1250", "replace")
    rows = []
    for line in text.replace("\r", "\n").split("\n"):
        f = line.strip().split()
        if len(f) >= 5 and f[0].isdigit() and f[1].isdigit() and f[4] in maps:
            rows.append((f[0], f[1], _clean(maps[f[4]])))
    result["maps.txt"] = _write(out("maps.txt"), "from\tto\tname", rows)
    return result
