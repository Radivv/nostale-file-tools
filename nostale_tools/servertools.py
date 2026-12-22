"""Work on the server world: ways back for portals, NPCs from templates, zones of monsters that can be changed later, a quest
given by an NPC, and how long players save for their equipment.  Written from scratch for this project; the number of the
"take a quest" action comes from NosCore (MIT) and the dialogs of the game."""
from __future__ import annotations

from . import world as W
from .maps import BLOCKED

TAKE_QUEST = 3006                     # n_run 3006 <quest>: the button hands out the quest


# ---------------------------------------------------------------- portals
def walkable_near(cells, x: int, y: int, least: int = 0, most: int = 12, taken=()) -> tuple[int, int] | None:
    """The nearest walkable cell to x, y that is at least `least` cells away."""
    best = None
    for yy in range(max(0, y - most), min(cells.h, y + most + 1)):
        for xx in range(max(0, x - most), min(cells.w, x + most + 1)):
            d = max(abs(xx - x), abs(yy - y))
            if d < least or cells.cells[yy * cells.w + xx] & BLOCKED or (xx, yy) in taken:
                continue
            k = (d, (xx - x) ** 2 + (yy - y) ** 2)
            if best is None or k < best[0]:
                best = (k, xx, yy)
    return best[1:] if best else None


def one_way(world: dict, reach: int = 15) -> list[int]:
    """Portals without a portal on the other map, near their exit, that leads back to this map."""
    out = []
    for i, p in enumerate(world["portals"]):
        if p["map"] == p["to_map"]:
            continue
        if not any(q["map"] == p["to_map"] and q["to_map"] == p["map"] and max(abs(q["x"] - p["to_x"]), abs(q["y"] - p["to_y"]))
                   <= reach for q in world["portals"]):
            out.append(i)
    return out


def way_back(world: dict, index: int, cells_of) -> dict | None:
    """Put the portal that leads back next to the exit of portal `index`.  Nobody lands on a portal: both exits are a few
    cells beside them.  cells_of(map) -> Cells or None."""
    p = world["portals"][index]
    here, there = cells_of(p["map"]), cells_of(p["to_map"])
    if here is None or there is None:
        return None
    spot = walkable_near(there, p["to_x"], p["to_y"], 3) or walkable_near(there, p["to_x"], p["to_y"], 1)
    land = walkable_near(here, p["x"], p["y"], 3) or walkable_near(here, p["x"], p["y"], 1)
    if spot is None or land is None:
        return None
    back = W.portal(p["to_map"], *spot, p["map"], *land, p.get("type", -1))
    world["portals"].append(back)
    return back


# ---------------------------------------------------------------- zones
def zone_make(world: dict, cells, map_id: int, box, vnum: int, count: int, seed: int = 0) -> dict:
    """A box with `count` monsters that is remembered: {"id", "map", "box", "vnum", "count"}."""
    zones = world.setdefault("zones", [])
    z = {"id": max((q["id"] for q in zones), default=0) + 1, "map": int(map_id), "box": [int(v) for v in box], "vnum": int(vnum),
         "count": int(count)}
    zones.append(z)
    zone_fill(world, z, cells, seed)
    return z


def zone_fill(world: dict, zone: dict, cells, seed: int = 0) -> int:
    """Place the monsters of a zone again (after a change of its box, monster or count). Returns how many fit in."""
    world["monsters"] = [m for m in world["monsters"] if m.get("zone") != zone["id"]]
    taken = {(o["x"], o["y"]) for _, _, o in W.on_map(world, zone["map"])}
    new = W.spawn_zone(cells, zone["map"], tuple(zone["box"]), zone["vnum"], zone["count"], seed, taken)
    for m in new:
        m["zone"] = zone["id"]
    world["monsters"] += new
    return len(new)


def zone_drop(world: dict, zone_id: int, monsters: bool = True) -> None:
    world["zones"] = [z for z in world.get("zones", []) if z["id"] != zone_id]
    if monsters:
        world["monsters"] = [m for m in world["monsters"] if m.get("zone") != zone_id]
    else:
        for m in world["monsters"]:
            if m.get("zone") == zone_id:
                del m["zone"]


# ---------------------------------------------------------------- NPC templates
# name: (item test as text, how the shop is sorted)
SHOPS = {"weapons": ("Weapon seller", "Weapon"), "armour": ("Armour seller", "Armor"), "potions": ("Potion seller", ""),
         "jewels": ("Jeweller", "Jewelry")}


def shop_items(items: dict, kind: str, low: int, high: int, cls: str = "", limit: int = 60) -> list[int]:
    """Goods for a seller, cheapest first: items = {number: shown item}."""
    want = {"weapons": ("Main weapon", "Second weapon", "Secondary weapon"), "armour": ("Armor", "Armour", "Hat", "Gloves", "Boots"),
            "jewels": ("Necklace", "Ring", "Bracelet")}.get(kind)
    out = []
    for v, it in items.items():
        price, lv = int(it.get("price") or 0), int(it.get("level") or 0)
        if price <= 0 or not str(v).lstrip("-").isdigit() or int(v) <= 0 or it.get("heroic"):
            continue
        if want:
            if it.get("type") not in ("Weapon", "Armor", "Jewellery") or it.get("slot") not in want or not low <= lv <= high or (cls and cls not in str(it.get("classes") or "")):
                continue
        else:
            if it.get("type") not in ("Potion", "Food", "Snack") or not low <= lv <= max(high, 1):
                continue
        out.append((lv, price, int(v)))
    return [v for *_, v in sorted(out)][:limit]


# ---------------------------------------------------------------- a quest from an NPC
def add_quest_button(talk, dialog: int, quest: int, text_key: str) -> bool:
    """A button on the first page of a dialog that hands out a quest. False when it is there already."""
    a, b = talk.span(dialog)
    action = f". n_run {TAKE_QUEST} {quest}"
    page, last = False, None
    for i in range(a, b):
        t = talk.lines[i].strip()
        if t.startswith("s "):
            if page:
                break
            page = t.split()[1:2] == ["0"]
        elif page and (t.startswith("b ") or t.startswith("c ")):
            if t.endswith(action):
                return False
            if last is None or t.startswith("c ") or not t.endswith("n_talk 100 0"):      # "goodbye" stays the last button
                last = i
    if last is None:
        raise ValueError(f"dialog {dialog} has no first page")
    talk.insert(last + 1, f"b {text_key}  {action}")
    return True


# ---------------------------------------------------------------- money
def saving(items: dict, yields: list[dict], levels=range(10, 100, 10), part: float = 0.15) -> list[dict]:
    """For every level: gold an hour on the best map of that level (`part` = how much of the most possible a real player
    gets) against the shop price of a set (weapon, armour, hat, gloves, boots) of that level."""
    slots = {}
    for v, it in items.items():
        if it.get("price") and it.get("level") and it.get("slot") in ("Main weapon", "Armor", "Armour", "Hat", "Gloves", "Boots"):
            slots.setdefault(it["slot"], []).append((int(it["level"]), int(it["price"])))
    out = []
    for lv in levels:
        cost = 0
        for rows in slots.values():
            near = [p for n, p in rows if lv - 9 <= n <= lv]
            if near:
                cost += sorted(near)[len(near) // 2]                    # the usual price, not the dearest
        best = max((y for y in yields if y["low"] <= lv + 5 and y["high"] >= lv - 5), key=lambda y: y["gold"], default=None)
        gold = best["gold"] * part if best else 0
        out.append({"level": lv, "map": best["map"] if best else None, "gold": gold, "cost": cost,
                    "hours": cost / gold if gold else None})
    return out


def long_way(cells, stops: int) -> tuple[tuple[int, int], tuple[int, int], list[tuple[int, int]]]:
    """The two ends of the longest way over a map and `stops` places along it, for a raid: (entrance, end, [places])."""
    w, h, g = cells.w, cells.h, cells.cells
    seen = bytearray(w * h)
    best: list[int] = []
    for s in range(w * h):                                   # the largest piece that hangs together
        if seen[s] or g[s] & BLOCKED:
            continue
        seen[s], part, i = 1, [s], 0
        while i < len(part):
            c = part[i]
            i += 1
            for n in ((c - 1) if c % w else -1, (c + 1) if c % w < w - 1 else -1, c - w, c + w if c + w < w * h else -1):
                if n >= 0 and not seen[n] and not g[n] & BLOCKED:
                    seen[n] = 1
                    part.append(n)
        if len(part) > len(best):
            best = part
    if not best:
        raise ValueError("this map has no walkable cell")

    def walk(a):
        come, order, i = {a: -1}, [a], 0
        while i < len(order):
            c = order[i]
            i += 1
            for n in ((c - 1) if c % w else -1, (c + 1) if c % w < w - 1 else -1, c - w, c + w if c + w < w * h else -1):
                if n >= 0 and n not in come and not g[n] & BLOCKED:
                    come[n] = c
                    order.append(n)
        return order[-1], come
    a, _ = walk(best[0])
    b, come = walk(a)
    way = [b]
    while come[way[-1]] >= 0:
        way.append(come[way[-1]])
    way.reverse()
    at = [way[int(len(way) * (i + 1) / (stops + 1.4))] for i in range(stops)]
    xy = lambda c: (c % w, c // w)  # noqa: E731
    return xy(a), xy(b), [xy(c) for c in at]
