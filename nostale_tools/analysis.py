"""Checks across the whole game: items nobody can get, monsters nobody meets, quest chains, the map network,
texts left untranslated, upgrade costs.  Pure functions, no window.

The upgrade table is ported from NosCore.Algorithm EquipmentUpgradeService (MIT, Copyright (c) NosCoreIO,
see LICENSES/MIT-NosCore.txt); the rest is written for this project.
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------- upgrades (NosCore.Algorithm)
UP_SUCCESS = [100, 100, 90, 80, 60, 40, 20, 5, 1.5, 0.6, 0.5, 0.4, 0.2]
UP_FIXED = [0, 0, 10, 15, 20, 20, 20, 3, 2, 1, 0.5, 0.5, 0.5]
UP_GOLD = [500, 1500, 3000, 10000, 30000, 80000, 150000, 400000, 700000, 1000000, 1250000, 1600000, 2000000]
UP_CELLA = [20, 50, 80, 120, 160, 220, 280, 380, 480, 600, 1200, 1500, 2000]
UP_GEMS = [1, 1, 2, 2, 3, 1, 1, 2, 2, 3, 4, 6, 8]
UP_SHARDS = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3]


def gem_type(step: int) -> str:
    return "Dimensional force" if step >= 10 else "Complete soul gem" if step >= 5 else "Soul gem"


def upgrade_table() -> list[dict]:
    """One row per step +n -> +n+1, with what one try costs and what you can expect.

    The rules are NosCore's: a failed try keeps the level and you try again; "fixed" ends upgrading for good.
    attempts = average tries until success or fixed; reach = chance to get from +0 to the next level at all."""
    out, reach = [], 1.0
    for n, s in enumerate(UP_SUCCESS):
        f = UP_FIXED[n]
        stop = (s + f) / 100
        attempts = 1 / stop if stop else float("inf")
        reach *= s / (s + f) if s + f else 0
        out.append({"from": n, "to": n + 1, "success": s, "fixed": f, "fail": round(100 - s - f, 2),
                    "gold": UP_GOLD[n], "cella": UP_CELLA[n], "gems": UP_GEMS[n], "gem": gem_type(n),
                    "shards": UP_SHARDS[n], "attempts": attempts, "gold_expected": attempts * UP_GOLD[n],
                    "reach": reach})
    return out


# ---------------------------------------------------------------- items and monsters
def sources(drops: dict[int, list[int]], world: dict | None) -> dict[int, set[str]]:
    """item -> how it can be got: "drop", "shop", "recipe".  drops: monster -> items it drops."""
    out: dict[int, set[str]] = {}
    for items in drops.values():
        for i in items:
            out.setdefault(i, set()).add("drop")
    if world:
        for n in world.get("npcs", []):
            for i in (n.get("shop") or {}).get("items", []):
                out.setdefault(int(i), set()).add("shop")
        for r in world.get("recipes", []):
            out.setdefault(int(r["item"]), set()).add("recipe")
    return out


def unobtainable(items: dict, drops: dict[int, list[int]], world: dict | None,
                 kinds=("Weapon", "Armor", "Fashion", "Jewellery", "Specialist")) -> list[int]:
    """Items of the given types that no monster drops and (when there is a server world) no shop or recipe gives.
    Quest prizes, boxes and the item mall come from the server and are not seen here."""
    got = sources(drops, world)
    return sorted(int(v) for v, it in items.items()
                  if it.get("type") in kinds and int(v) not in got and str(v).isdigit())


def monsters_not_placed(monsters: dict, world: dict) -> list[int]:
    placed = {int(m["vnum"]) for m in world.get("monsters", [])} | {int(n["vnum"]) for n in world.get("npcs", [])}
    return sorted(int(v) for v in monsters if str(v).isdigit() and int(v) not in placed)


# ---------------------------------------------------------------- quests
def quest_chains(next_of: dict[int, int]) -> tuple[list[list[int]], list[tuple[int, int]]]:
    """Chains of quests that lead into each other (longest first) and links to quests that do not exist."""
    broken = sorted((q, n) for q, n in next_of.items() if n > 0 and n not in next_of)
    has_parent = {n for n in next_of.values() if n in next_of}
    chains = []
    for start in sorted(next_of):
        if start in has_parent:
            continue
        chain, seen, q = [], set(), start
        while q in next_of and q not in seen:
            chain.append(q)
            seen.add(q)
            q = next_of[q]
        if len(chain) > 1:
            chains.append(chain)
    chains.sort(key=lambda c: (-len(c), c[0]))
    return chains, broken


# ---------------------------------------------------------------- the map network
def portal_graph(world: dict) -> dict[int, set[int]]:
    g: dict[int, set[int]] = {}
    for p in world.get("portals", []):
        g.setdefault(int(p["map"]), set()).add(int(p["to_map"]))
        g.setdefault(int(p["to_map"]), set())
    return g


def unreachable(graph: dict[int, set[int]], start: int) -> list[int]:
    """Maps of the graph you cannot walk to from start through portals."""
    seen, todo = {start}, [start]
    while todo:
        for n in graph.get(todo.pop(), ()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return sorted(set(graph) - seen)


def one_way(graph: dict[int, set[int]]) -> list[tuple[int, int]]:
    return sorted((a, b) for a, nb in graph.items() for b in nb if a not in graph.get(b, ()))


def layout(nodes: list[int], width: float, height: float) -> dict[int, tuple[float, float]]:
    """Nodes on a few rings, sorted by number - simple and steady between runs."""
    import math
    out, n = {}, len(nodes)
    per_ring = max(8, int(math.sqrt(n) * 4))
    for i, node in enumerate(sorted(nodes)):
        ring, pos = divmod(i, per_ring)
        count = min(per_ring, n - ring * per_ring)
        r = 0.42 - ring * 0.12
        r = max(r, 0.08)
        a = 2 * math.pi * pos / max(count, 1) + ring * 0.3
        out[node] = (width * (0.5 + r * math.cos(a)), height * (0.5 + r * math.sin(a)))
    return out


# ---------------------------------------------------------------- texts
def same_as_english(main: dict[str, str], other: dict[str, str]) -> list[str]:
    """Keys whose text in another language is exactly the English one (and has letters)."""
    return sorted(k for k, v in other.items()
                  if v and main.get(k) == v and re.search(r"[A-Za-z]{3}", v) and not re.fullmatch(r"[\W\d_]*", v))


def glossary_misses(pairs: dict[str, str], main: dict[str, str], other: dict[str, str]) -> list[tuple[str, str, str]]:
    """(key, English term, expected translation) where the English text has the term but the translation lacks it."""
    out = []
    for key, text in main.items():
        tr = other.get(key)
        if not tr:
            continue
        for en, want in pairs.items():
            if re.search(r"(?<!\w)" + re.escape(en) + r"(?!\w)", text, re.I) and want.lower() not in tr.lower():
                out.append((key, en, want))
    return out


def parse_glossary(text: str) -> dict[str, str]:
    """Lines like "Fernon = Fernon" or "Act 4 ; Akt 4"."""
    out = {}
    for line in text.splitlines():
        parts = re.split(r"\s*[=;\t]\s*", line.strip(), maxsplit=1)
        if len(parts) == 2 and parts[0] and parts[1]:
            out[parts[0]] = parts[1]
    return out
