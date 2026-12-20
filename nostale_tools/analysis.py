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


# ---------------------------------------------------------------- difficulty, quests, gold, shops
GOLD = 1046                                       # the item number of gold in drops


def difficulty(monsters: dict, max_level: int = 99) -> list[dict]:
    """Average HP, damage, defence and XP of normal (not boss) monsters per level, and kills to level up."""
    from .calc import XP
    by: dict[int, list[dict]] = {}
    for m in monsters.values():
        lv = int(m.get("level") or 0)
        if 1 <= lv <= max_level and not m.get("boss") and int(m.get("hp") or 0) > 0:
            by.setdefault(lv, []).append(m)
    out = []
    for lv in sorted(by):
        ms = by[lv]

        def avg(k):                                # the middle value: NPCs and odd monsters do not pull it away
            v = sorted(float(m.get(k) or 0) for m in ms)
            return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
        xp = avg("xp")
        need = XP[lv - 1] if lv - 1 < len(XP) else 0
        out.append({"level": lv, "monsters": len(ms), "hp": round(avg("hp")),
                    "damage": round((avg("damage_min") + avg("damage_max")) / 2),
                    "defence": round(avg("close_defence")), "xp": round(xp),
                    "kills": round(need / xp) if xp and need else 0})
    return out


HUNT, BRING = 1, 4                               # quest types whose first goal number is a monster / an item


def quest_goal_problems(goals: dict[int, tuple[int, int]], monsters: set[int], items: set[int]) -> list[tuple]:
    """goals: quest -> (type, first goal number). Hunting quests must name a monster, bringing quests an item."""
    out = []
    for q, (t, g) in sorted(goals.items()):
        if t == HUNT and g > 0 and g not in monsters:
            out.append((q, t, g, "monster"))
        elif t == BRING and g > 0 and g not in items:
            out.append((q, t, g, "item"))
    return out


def gold_per_kill(m: dict) -> float:
    return sum(d.get("chance_percent", 0) / 100 * d.get("amount", 0) for d in m.get("drops", [])
               if d.get("item") == GOLD)


def economy(monsters: dict, items: dict, band: int = 10) -> list[dict]:
    """Per band of levels: what the dropped items of one kill are worth in shops (gold is mostly given by the server;
    "gold" counts only gold that monster.dat itself drops)."""
    rows: dict[int, list] = {}
    for m in monsters.values():
        lv = int(m.get("level") or 0)
        if lv < 1 or m.get("boss"):
            continue
        worth = sum(d.get("chance_percent", 0) / 100 * d.get("amount", 0)
                    * int((items.get(str(d.get("item"))) or {}).get("price") or 0)
                    for d in m.get("drops", []) if d.get("item") != GOLD)
        rows.setdefault((lv - 1) // band, []).append((gold_per_kill(m), worth))
    out = []
    for b in sorted(rows):
        g = rows[b]
        out.append({"levels": f"{b * band + 1}-{b * band + band}", "monsters": len(g),
                    "gold": round(sum(x for x, _ in g) / len(g), 1), "items_worth": round(sum(y for _, y in g) / len(g), 1)})
    return out


def shop_problems(world: dict, items: dict) -> list[tuple]:
    """(npc number, map, item, what is wrong) for the shops of the server world."""
    out = []
    for i, n in enumerate(world.get("npcs", [])):
        seen = set()
        for v in (n.get("shop") or {}).get("items", []):
            it = items.get(str(v))
            if it is None:
                out.append((i + 1, n["map"], v, "missing"))
            elif not int(it.get("price") or 0):
                out.append((i + 1, n["map"], v, "price 0"))
            if v in seen:
                out.append((i + 1, n["map"], v, "twice"))
            seen.add(v)
    return out


def bestiary_html(monsters: list[dict], name, item_name, places: dict[int, list[int]], title: str = "Bestiary") -> str:
    """A page with one card per monster: level, HP, XP, element, drops and the maps it stands on."""
    import html
    e = html.escape
    cards = []
    for m in monsters:
        v = int(m["vnum"])
        drops = "".join(f"<li>{e(item_name(d['item']))} <i>{d['chance_percent']:g} %</i>"
                        + (f" ×{d['amount']}" if d.get("amount", 1) > 1 else "") + "</li>"
                        for d in sorted(m.get("drops", []), key=lambda d: -d.get("chance_percent", 0)))
        maps = ", ".join(str(x) for x in sorted(places.get(v, [])))
        cards.append(
            f"<section id='m{v}'><h2>{e(name(v))} <small>#{v} · lv {m.get('level', '')}</small></h2>"
            f"<p><b>HP</b> {m.get('hp', '')} · <b>XP</b> {m.get('xp', '')} · <b>{e(str(m.get('element') or '-'))}</b>"
            + (" · boss" if m.get("boss") else "") + (" · aggressive" if m.get("aggressive") else "")
            + f" · damage {m.get('damage_min', '')}-{m.get('damage_max', '')}</p>"
            + (f"<p><b>Maps</b> {maps}</p>" if maps else "") + (f"<ul>{drops}</ul>" if drops else "") + "</section>")
    return ("<!DOCTYPE html><meta charset='utf-8'><title>" + e(title) + "</title><style>body{font:14px system-ui;"
            "background:#15171c;color:#e8e8e8;max-width:1100px;margin:auto;padding:20px}input{width:100%;padding:8px;"
            "font-size:15px;margin-bottom:14px}section{background:#1f232b;border-radius:8px;padding:10px 14px;"
            "margin:8px 0}h2{margin:0;font-size:16px;color:#e7b549}small{color:#888;font-weight:normal}"
            "ul{columns:2;margin:6px 0}i{color:#8ab4f8;font-style:normal}</style><h1>" + e(title) + "</h1>"
            "<input placeholder='Search…' oninput=\"for(const s of document.querySelectorAll('section'))"
            "s.style.display=s.textContent.toLowerCase().includes(this.value.toLowerCase())?'':'none'\">"
            + "".join(cards))


# ---------------------------------------------------------------- a monster for another level
RELEVEL_FIELDS = ("hp", "xp", "damage_min", "damage_max", "hit_rate", "close_defence", "distance_defence",
                  "magic_defence", "dodge")


def level_medians(monsters: dict, fields=RELEVEL_FIELDS) -> dict[int, dict[str, float]]:
    """{level: {field: middle value}} of the normal (not boss) monsters of every level."""
    by: dict[int, list[dict]] = {}
    for m in monsters.values():
        lv = int(m.get("level") or 0)
        if lv >= 1 and not m.get("boss") and int(m.get("hp") or 0) > 0:
            by.setdefault(lv, []).append(m)
    out = {}
    for lv, ms in by.items():
        row = {}
        for f in fields:
            v = sorted(float(m.get(f) or 0) for m in ms)
            row[f] = v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2
        out[lv] = row
    return out


def nearest_level(medians: dict, level: int) -> int:
    return min(medians, key=lambda lv: (abs(lv - level), lv)) if medians else level


def relevel(shown: dict, old_level: int, new_level: int, medians: dict) -> dict:
    """New values for a monster moved to another level: every stat keeps its distance from the middle monster
    of its level (a monster twice as tough as usual stays twice as tough)."""
    a, b = medians.get(nearest_level(medians, old_level), {}), medians.get(nearest_level(medians, new_level), {})
    out = {"level": int(new_level)}
    for f in RELEVEL_FIELDS:
        if f not in shown:
            continue
        old = float(shown[f])
        base_a, base_b = a.get(f), b.get(f)
        if base_a and base_b:
            out[f] = max(0, int(round(old * base_b / base_a)))
        else:
            out[f] = int(round(old))
    if out.get("damage_min", 0) > out.get("damage_max", 1 << 30):
        out["damage_min"] = out["damage_max"]
    return out


# ---------------------------------------------------------------- prices that stand out
def price_outliers(items: dict, factor: float = 5.0, band: int = 5, min_group: int = 5) -> list[tuple]:
    """(vnum, type, level, price, suggested) of items whose shop price is far (factor x) from the middle price
    of the same type and level band; suggested = that middle price, rounded."""
    groups: dict[tuple, list[int]] = {}
    for v, it in items.items():
        p = int(it.get("price") or 0)
        lv = int(it.get("level") or 0)
        if p > 0 and it.get("type") in ("Weapon", "Armor", "Jewellery", "Fashion", "Potion", "Food", "Snack"):
            groups.setdefault((it["type"], lv // band), []).append(p)
    mid = {}
    for k, ps in groups.items():
        if len(ps) >= min_group:
            s = sorted(ps)
            mid[k] = s[len(s) // 2]
    out = []
    for v, it in items.items():
        p = int(it.get("price") or 0)
        k = (it.get("type"), int(it.get("level") or 0) // band)
        if p > 0 and k in mid and (p > mid[k] * factor or p * factor < mid[k]):
            m = mid[k]
            r = 10 ** max(0, len(str(m)) - 2)
            out.append((int(v), it.get("type"), int(it.get("level") or 0), p, max(1, round(m / r) * r)))
    out.sort(key=lambda t: -max(t[3] / t[4], t[4] / t[3]))
    return out
