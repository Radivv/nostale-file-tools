"""Comparing the client with a server: which items, monsters, maps and skills one side has and the other not.

Reads the INSERT statements of a server database dump (NosCore and OpenNos style table names).  Only the
numbers are compared - written from scratch for this project.
"""
from __future__ import annotations

import re

from .world import _sql_values

TABLES = {"items": ("item", "itemtemplate", "itemdto"), "monsters": ("npcmonster", "npcmonsterdto", "monster"),
          "maps": ("map", "mapdto"), "skills": ("skill", "skilldto")}
KEYS = {"items": ("vnum", "itemvnum"), "monsters": ("npcmonstervnum", "vnum"), "maps": ("mapid", "id"),
        "skills": ("skillvnum", "vnum")}


def sql_numbers(text: str) -> dict[str, set[int]]:
    out: dict[str, set[int]] = {k: set() for k in TABLES}
    pat = re.compile(r"INSERT\s+INTO\s+([\w\.\"\[\]`]+)\s*\(([^)]*)\)\s*VALUES\s*(.*?);\s*(?=INSERT|COMMIT|$|--|\n\s*\n)",
                     re.I | re.S)
    clean = lambda s: s.strip().strip('"[]`').split(".")[-1].strip('"[]`').lower()
    for m in pat.finditer(text + "\n;"):
        table = clean(m.group(1))
        kind = next((k for k, names in TABLES.items() if table in names), None)
        if not kind:
            continue
        cols = [clean(c) for c in m.group(2).split(",")]
        at = next((cols.index(c) for c in KEYS[kind] if c in cols), None)
        if at is None:
            continue
        for row in _sql_values(m.group(3)):
            if at < len(row) and isinstance(row[at], int):
                out[kind].add(row[at])
    return out


def compare(client: dict[str, set[int]], server: dict[str, set[int]]) -> dict[str, dict[str, list[int]]]:
    """{kind: {"only_client": [...], "only_server": [...], "both": n}} for kinds the dump has at all."""
    res = {}
    for kind, have in server.items():
        if not have:
            continue
        c = client.get(kind, set())
        res[kind] = {"only_client": sorted(c - have), "only_server": sorted(have - c), "both": len(c & have)}
    return res
