"""What is new in the game after an update, pictures, maps and models included: for every compressed archive the
numbers inside and how large each one is are kept (a small text file, no game data), and two such lists are compared.
Written from scratch for this project.
"""
from __future__ import annotations

import json
import os
import re

from . import zlibnos

FILE = "contents.json"
KINDS = (("NSip", "item icon"), ("NStc", "map"), ("NStu", "map"), ("NSmp", "monster picture"),
         ("NSpp", "character picture"), ("NStge", "effect model"), ("NStg", "3D model"), ("NStpe", "effect picture"),
         ("NStpu", "interface picture"), ("NStp", "texture"), ("NS4Bb", "large picture"))


def kind_of(name: str) -> str | None:
    return next((label for start, label in KINDS if name.lower().startswith(start.lower())), None)


def contents(data_dir: str, fresh: set[str] = frozenset()) -> dict[str, dict[str, int]]:
    """fresh: archives an update wrote over yours (the .bak next to them is old).
    {archive: {number: size}} - read from the lists at the start of the archives, so it takes a moment only."""
    look, out = zlibnos.Lookup(), {}
    for name in sorted(os.listdir(data_dir)):
        if not re.match(r"^NS\w+\.NOS$", name, re.I) or not kind_of(name):
            continue
        path = os.path.join(data_dir, name)
        src = path + ".bak" if name not in fresh and os.path.isfile(path + ".bak") else path
        try:
            table = look.table(src)
        except (OSError, ValueError):
            continue
        ends = sorted(set(table.values()) | {os.path.getsize(src)})
        after = dict(zip(ends, ends[1:]))
        out[name] = {str(k): after.get(off, off) - off for k, off in table.items()}
    return out


def keep(folder: str, data: dict) -> None:
    with open(os.path.join(folder, FILE), "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))


def kept(folder: str) -> dict | None:
    try:
        with open(os.path.join(folder, FILE), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def diff(old: dict, new: dict) -> list[tuple[str, str, int, str]]:
    """(what, "new" | "changed" | "gone", number, archive); a map is named once, not once per archive."""
    out, seen = [], set()
    for name in sorted(set(old) & set(new)) + sorted(set(new) - set(old)):
        a, b = old.get(name, {}), new[name]
        label = kind_of(name) or name
        for state, ids in (("new", b.keys() - a.keys()), ("changed", {k for k in b.keys() & a.keys() if a[k] != b[k]}),
                           ("gone", a.keys() - b.keys())):
            for k in sorted(ids, key=int):
                if (label, k) in seen and label == "map":
                    continue
                seen.add((label, k))
                out.append((label, state, int(k), name))
    order = [label for _, label in KINDS]
    return sorted(out, key=lambda r: (("new", "changed", "gone").index(r[1]), order.index(r[0]) if r[0] in order else 99,
                                      r[2]))
