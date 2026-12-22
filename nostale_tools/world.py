"""Things the client files do not hold but a server needs: portals, monsters and NPCs standing on the maps,
what the NPCs sell, and recipes. They are kept in one JSON file next to the game and can be written out as
SQL for a server database.

The table and column names of the SQL follow the open-source NosCore server (MIT); OpenNos-based servers use
nearly the same names - check them against your database before you run the file.
Written from scratch for this project.
"""
from __future__ import annotations

import json
import os

FILE = "world.json"
EMPTY = {"version": 1, "portals": [], "monsters": [], "npcs": [], "recipes": [], "boxes": []}
DIRS = {0: "up", 1: "right", 2: "down", 3: "left", 4: "up-left", 5: "up-right", 6: "down-right", 7: "down-left"}


def folder(game_dir: str) -> str:
    return os.path.join(os.path.dirname(os.path.abspath(game_dir).rstrip("/\\")), "RGWorld")


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    out = json.loads(json.dumps(EMPTY))
    for k in ("portals", "monsters", "npcs", "recipes", "boxes"):
        if isinstance(data.get(k), list):
            out[k] = data[k]
    if isinstance(data.get("zones"), list):                # boxes filled with one monster (servertools.py)
        out["zones"] = data["zones"]
    if isinstance(data.get("music"), dict):                 # {map number: music number the server sends}
        out["music"] = {str(k): int(v) for k, v in data["music"].items()}
    return out


def save(path: str, world: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(world, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def portal(map_id, x, y, to_map, to_x, to_y, kind=-1) -> dict:
    return {"map": int(map_id), "x": int(x), "y": int(y), "to_map": int(to_map), "to_x": int(to_x),
            "to_y": int(to_y), "type": int(kind)}


def monster(map_id, x, y, vnum, direction=2, moving=True) -> dict:
    return {"map": int(map_id), "x": int(x), "y": int(y), "vnum": int(vnum), "dir": int(direction),
            "moving": bool(moving)}


def npc(map_id, x, y, vnum, direction=2, dialog=None) -> dict:
    return {"map": int(map_id), "x": int(x), "y": int(y), "vnum": int(vnum), "dir": int(direction),
            "dialog": dialog, "shop": None}


def set_shop(n: dict, items: list[int], menu_type: int = 0, shop_type: int = 0) -> None:
    """items: item numbers in the order of the shop slots. Empty list = no shop."""
    n["shop"] = {"menu_type": int(menu_type), "shop_type": int(shop_type),
                 "items": [int(v) for v in items]} if items else None


def take_out(world: dict, kind: str, i: int) -> tuple[dict, list[int]]:
    """Remove a portal, monster or NPC. Recipes name their NPC by its place in the list, so they are kept right.
    Returns (the object, places of the recipes that lost their NPC) for put_in."""
    o, lost = world[kind].pop(i), []
    if kind == "npcs":
        for at, r in enumerate(world.get("recipes", [])):
            if r.get("npc") == i:
                r["npc"] = None
                lost.append(at)
            elif r.get("npc") is not None and r["npc"] > i:
                r["npc"] -= 1
    return o, lost


def put_in(world: dict, kind: str, i: int, o: dict, lost=()) -> None:
    """The opposite of take_out."""
    i = min(i, len(world[kind]))
    world[kind].insert(i, o)
    if kind == "npcs":
        for at, r in enumerate(world.get("recipes", [])):
            if r.get("npc") is not None and r["npc"] >= i:
                r["npc"] += 1
            elif at in lost and r.get("npc") is None:
                r["npc"] = i


def recipe(item, amount, ingredients: list[tuple[int, int]], npc_index=None) -> dict:
    """ingredients: (item number, amount). npc_index: position of the NPC in world["npcs"] that crafts it."""
    return {"item": int(item), "amount": int(amount), "npc": npc_index,
            "ingredients": [{"item": int(a), "amount": int(b)} for a, b in ingredients]}


def on_map(world: dict, map_id: int) -> list[tuple[str, int, dict]]:
    """(kind, index, object) of everything that stands on one map."""
    out = []
    for kind in ("portals", "monsters", "npcs"):
        for i, o in enumerate(world[kind]):
            if o.get("map") == map_id:
                out.append((kind, i, o))
    return out


def problems(world: dict, cells_of=None, item_ids=None, monster_ids=None, map_ids=None) -> list[str]:
    """Mistakes a server would choke on. cells_of(map) -> Cells or None."""
    out = []

    def spot(what, o, m, x, y):
        if map_ids is not None and m not in map_ids:
            out.append(f"{what}: map {m} does not exist")
            return
        c = cells_of(m) if cells_of else None
        if c is not None:
            if not (0 <= x < c.w and 0 <= y < c.h):
                out.append(f"{what}: {x},{y} is outside map {m} ({c.w} x {c.h})")
            elif c.cells[y * c.w + x] & 1:
                out.append(f"{what}: {x},{y} on map {m} is a blocked cell")
    for i, p in enumerate(world["portals"]):
        spot(f"portal {i + 1}", p, p["map"], p["x"], p["y"])
        spot(f"portal {i + 1} (exit)", p, p["to_map"], p["to_x"], p["to_y"])
    for i, m in enumerate(world["monsters"]):
        spot(f"monster {i + 1}", m, m["map"], m["x"], m["y"])
        if monster_ids is not None and m["vnum"] not in monster_ids:
            out.append(f"monster {i + 1}: number {m['vnum']} is not in monster.dat")
    for i, n in enumerate(world["npcs"]):
        spot(f"NPC {i + 1}", n, n["map"], n["x"], n["y"])
        if monster_ids is not None and n["vnum"] not in monster_ids:
            out.append(f"NPC {i + 1}: number {n['vnum']} is not in monster.dat")
        for v in (n.get("shop") or {}).get("items", []):
            if item_ids is not None and v not in item_ids:
                out.append(f"NPC {i + 1}: sells item {v}, which does not exist")
    for i, r in enumerate(world["recipes"]):
        for v in [r["item"]] + [g["item"] for g in r["ingredients"]]:
            if item_ids is not None and v not in item_ids:
                out.append(f"recipe {i + 1}: item {v} does not exist")
        if r.get("npc") is not None and not (0 <= r["npc"] < len(world["npcs"])):
            out.append(f"recipe {i + 1}: its NPC is gone")
    for b in world.get("boxes", []):
        for v in [b["box"]] + [r["item"] for p in b["prizes"] for r in p["items"]]:
            if item_ids is not None and v not in item_ids:
                out.append(f"box {b['box']}: item {v} does not exist")
    return out


def to_sql(world: dict, first_id: int = 100000) -> str:
    """INSERT statements (PostgreSQL style, NosCore names). Ids start at first_id (recipes and boxes: at 20000, their ids are
    small numbers) so they do not clash with what the parser of the server made; what an earlier run put there goes first."""
    small = 20000
    L = ["-- Made by NosTale File Tools. Table and column names follow NosCore;",
         "-- check them against your own server database before running this file.", "BEGIN;"]
    for table, key, first in (("ShopItem", "ShopItemId", first_id), ("Shop", "ShopId", first_id), ("RecipeItem", "RecipeItemId", small),
                              ("Recipe", "RecipeId", small), ("MapNpc", "MapNpcId", first_id), ("MapMonster", "MapMonsterId", first_id),
                              ("Portal", "PortalId", first_id), ("RollGeneratedItem", "RollGeneratedItemId", small)):
        L.append(f'DELETE FROM "{table}" WHERE "{key}" >= {first};')
    for i, p in enumerate(world["portals"]):
        L.append('INSERT INTO "Portal" ("PortalId","SourceMapId","SourceX","SourceY","DestinationMapId",'
                 '"DestinationX","DestinationY","Type","IsDisabled") VALUES '
                 f'({first_id + i},{p["map"]},{p["x"]},{p["y"]},{p["to_map"]},{p["to_x"]},{p["to_y"]},'
                 f'{p.get("type", -1)},FALSE);')
    for i, m in enumerate(world["monsters"]):
        L.append('INSERT INTO "MapMonster" ("MapMonsterId","MapId","MapX","MapY","VNum","Direction",'
                 f'"IsDisabled") VALUES ({first_id + i},{m["map"]},{m["x"]},{m["y"]},{m["vnum"]},{m.get("dir", 2)},'
                 'FALSE);')
    shop_id = item_id = first_id
    for i, n in enumerate(world["npcs"]):
        dialog = "NULL" if n.get("dialog") in (None, "") else int(n["dialog"])
        L.append('INSERT INTO "MapNpc" ("MapNpcId","MapId","MapX","MapY","VNum","Direction","Dialog","Effect",'
                 '"EffectDelay","IsMoving","IsSitting","IsDisabled") VALUES '
                 f'({first_id + i},{n["map"]},{n["x"]},{n["y"]},{n["vnum"]},{n.get("dir", 2)},{dialog},0,0,'
                 'FALSE,FALSE,FALSE);')
        shop = n.get("shop")
        if shop and shop.get("items"):
            L.append(f'INSERT INTO "Shop" ("ShopId","MapNpcId","MenuType","ShopType") VALUES '
                     f'({shop_id},{first_id + i},{shop.get("menu_type", 0)},{shop.get("shop_type", 0)});')
            for slot, v in enumerate(shop["items"][:255]):
                L.append('INSERT INTO "ShopItem" ("ShopItemId","ShopId","Slot","ItemVNum","Type","Color","Rare",'
                         f'"Upgrade") VALUES ({item_id},{shop_id},{slot},{v},0,0,0,0);')
                item_id += 1
            shop_id += 1
    part_id = small
    for i, r in enumerate(world["recipes"]):
        who = "NULL" if r.get("npc") is None else first_id + int(r["npc"])
        L.append('INSERT INTO "Recipe" ("RecipeId","ItemVNum","Amount","MapNpcId","IsExchange") VALUES '
                 f'({small + i},{r["item"]},{r["amount"]},{who},{"TRUE" if r.get("exchange") else "FALSE"});')
        for g in r["ingredients"]:
            L.append('INSERT INTO "RecipeItem" ("RecipeItemId","RecipeId","ItemVNum","Amount") VALUES '
                     f'({part_id},{small + i},{g["item"]},{g["amount"]});')
            part_id += 1
    rolls = [(b["box"], w, g, r) for b in world.get("boxes", []) for w, g, r in box_rows(b)]
    if rolls:
        L.append("-- What boxes give. Prizes of one box with the same RollGroup are given together; an older server")
        L.append("-- without RollGroup, ItemGeneratedRare or IsSuperReward needs those columns taken out.")
    for i, (box, weight, group, r) in enumerate(rolls):
        L.append('INSERT INTO "RollGeneratedItem" ("RollGeneratedItemId","OriginalItemDesign","OriginalItemVNum",'
                 '"Probability","ItemGeneratedAmount","ItemGeneratedVNum","ItemGeneratedUpgrade","IsRareRandom",'
                 '"ItemGeneratedRare","MinimumOriginalItemRare","MaximumOriginalItemRare","IsSuperReward",'
                 f'"RollGroup") VALUES ({small + i},0,{box},{weight},{r["amount"]},{r["item"]},0,FALSE,'
                 f'NULL,-2,8,FALSE,{group});')
    for k, v in sorted(world.get("music", {}).items(), key=lambda x: int(x[0])):
        L.append(f'UPDATE "Map" SET "Music" = {int(v)} WHERE "MapId" = {int(k)};')
    L.append("COMMIT;")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- what is inside a box
# {"box": item number, "prizes": [{"chance": weight, "items": [{"item", "amount"}, ...]}, ...]}
# Opening the box gives exactly one of the prizes; the chances are weights, so they need not add up to 100.
def box_of(world: dict, item: int) -> dict | None:
    return next((b for b in world.get("boxes", []) if int(b["box"]) == int(item)), None)


def set_box(world: dict, item: int, prizes: list[dict]) -> None:
    """Empty prizes = the box is taken out."""
    world["boxes"] = [b for b in world.get("boxes", []) if int(b["box"]) != int(item)]
    if prizes:
        world["boxes"].append({"box": int(item), "prizes": prizes})
        world["boxes"].sort(key=lambda b: b["box"])


def box_chances(prizes: list[dict]) -> list[float]:
    """The real chance of every prize in percent."""
    total = sum(p["chance"] for p in prizes)
    return [100 * p["chance"] / total if total else 0.0 for p in prizes]


def box_rows(b: dict) -> list[tuple[int, int, dict]]:
    """(weight as a whole number, group, {"item", "amount"}) - the way server tables keep it (small integers)."""
    ps = b["prizes"]
    mul = 1
    while mul < 1000 and any(abs(p["chance"] * mul - round(p["chance"] * mul)) > 1e-9 for p in ps):
        mul *= 10
    top = max((p["chance"] for p in ps), default=1) * mul
    scale = mul * min(1.0, 32000 / top) if top else mul
    return [(max(1, round(p["chance"] * scale)), g, r) for g, p in enumerate(ps) for r in p["items"]]


def box_to_text(prizes: list[dict]) -> str:
    return "\n".join(f"{p['chance']:g} : " + " + ".join(f"{i['item']} {i['amount']}" for i in p["items"])
                     for p in prizes)


def box_from_text(text: str) -> list[dict]:
    """One prize per line:  chance : item amount + item amount"""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#")[0].strip()
        if not line:
            continue
        try:
            left, right = line.split(":", 1)
            chance = float(left.replace("%", "").replace(",", ".").strip())
            items = []
            for part in right.split("+"):
                p = part.split()
                items.append({"item": int(p[0]), "amount": int(p[1]) if len(p) > 1 else 1})
        except (ValueError, IndexError):
            raise ValueError(f"line {n}: write  chance : item number amount") from None
        if chance <= 0 or any(i["amount"] <= 0 or i["item"] <= 0 for i in items):
            raise ValueError(f"line {n}: write numbers above 0")
        out.append({"chance": chance, "items": items})
    return out


def open_boxes(prizes: list[dict], times: int, seed: int | None = None) -> list[int]:
    """Open the box `times` times: how often every prize came out."""
    import random
    got = [0] * len(prizes)
    if prizes:
        for i in random.Random(seed).choices(range(len(prizes)), [p["chance"] for p in prizes], k=times):
            got[i] += 1
    return got


def recipes_to_text(world: dict) -> str:
    """One recipe per line:  item amount : ingredient amount, ingredient amount  @ NPC number in the list"""
    out = []
    for r in world["recipes"]:
        line = f"{r['item']} {r['amount']} : " + ", ".join(f"{g['item']} {g['amount']}" for g in r["ingredients"])
        if r.get("npc") is not None:
            line += f" @ {r['npc'] + 1}"
        if r.get("exchange"):
            line += " exchange"
        out.append(line)
    return "\n".join(out)


def recipes_from_text(text: str) -> list[dict]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#")[0].strip()
        if not line:
            continue
        try:
            who, swap = None, line.endswith("exchange")
            line = line.removesuffix("exchange")
            if "@" in line:
                line, at = line.rsplit("@", 1)
                who = int(at.strip()) - 1
            left, right = line.split(":", 1)
            lp = left.split()
            parts = []
            for chunk in right.split(","):
                c = chunk.split()
                if c:
                    parts.append((int(c[0]), int(c[1]) if len(c) > 1 else 1))
            if not parts:
                raise ValueError
            out.append(recipe(int(lp[0]), int(lp[1]) if len(lp) > 1 else 1, parts, who) | ({"exchange": True} if swap else {}))
        except (ValueError, IndexError):
            raise ValueError(f"line {n}: write it as  item amount : ingredient amount, ingredient amount") from None
    return out


# ---------------------------------------------------------------- reading SQL back
_COLS = {  # our name: the column names servers use (NosCore, OpenNos)
    "Portal": {"id": ("PortalId",), "map": ("SourceMapId",), "x": ("SourceX",), "y": ("SourceY",),
               "to_map": ("DestinationMapId",), "to_x": ("DestinationX",), "to_y": ("DestinationY",),
               "type": ("Type",)},
    "MapMonster": {"id": ("MapMonsterId",), "map": ("MapId",), "x": ("MapX",), "y": ("MapY",),
                   "vnum": ("VNum", "MonsterVNum"), "dir": ("Direction", "Position"), "moving": ("IsMoving",)},
    "MapNpc": {"id": ("MapNpcId",), "map": ("MapId",), "x": ("MapX",), "y": ("MapY",), "vnum": ("VNum", "NpcVNum"),
               "dir": ("Direction", "Position"), "dialog": ("Dialog",)},
    "Shop": {"id": ("ShopId",), "npc": ("MapNpcId",), "menu_type": ("MenuType",), "shop_type": ("ShopType",)},
    "ShopItem": {"shop": ("ShopId",), "slot": ("Slot",), "item": ("ItemVNum",)},
    "Recipe": {"id": ("RecipeId",), "item": ("ItemVNum",), "amount": ("Amount",), "npc": ("MapNpcId",),
               "exchange": ("IsExchange",)},
    "RecipeItem": {"recipe": ("RecipeId",), "item": ("ItemVNum",), "amount": ("Amount",)},
    "RollGeneratedItem": {"box": ("OriginalItemVNum",), "weight": ("Probability",), "group": ("RollGroup",),
                          "item": ("ItemGeneratedVNum",), "amount": ("ItemGeneratedAmount",)},
}


def _sql_values(text: str) -> list[list]:
    """The (...) groups after VALUES, each as a list of Python values."""
    rows, i, n = [], 0, len(text)
    while i < n:
        if text[i] != "(":
            i += 1
            continue
        i += 1
        row, cur, in_str = [], "", False
        while i < n:
            ch = text[i]
            if in_str:
                if ch == "'" and text[i + 1:i + 2] == "'":
                    cur += "'"
                    i += 1
                elif ch == "'":
                    in_str = False
                else:
                    cur += ch
            elif ch == "'":
                in_str = True
                cur = "\0" + cur.rstrip("Nn")
            elif ch == ",":
                row.append(cur)
                cur = ""
            elif ch == ")":
                row.append(cur)
                break
            else:
                cur += ch
            i += 1
        out = []
        for v in row:
            if v.startswith("\0"):
                out.append(v[1:])
                continue
            v = v.strip()
            low = v.lower()
            if low in ("null", ""):
                out.append(None)
            elif low in ("true", "false"):
                out.append(low == "true")
            else:
                try:
                    out.append(int(float(v)))
                except ValueError:
                    out.append(v)
        rows.append(out)
        i += 1
    return rows


def from_sql(text: str) -> tuple[dict, list[str]]:
    """Read INSERT statements of a server database dump into a world. Returns (world, notes).

    Understands INSERT INTO Portal / MapMonster / MapNpc / Shop / ShopItem / Recipe / RecipeItem with a
    column list (quotes "x", [x] or `x` are fine, several value groups per statement too).
    """
    import re
    w = json.loads(json.dumps(EMPTY))
    notes, raw = [], {k: [] for k in _COLS}
    pattern = re.compile(r"INSERT\s+INTO\s+([\w\.\"\[\]`]+)\s*(\(([^)]*)\))?\s*VALUES\s*(.*?);\s*(?=INSERT|COMMIT|$|--|\n\s*\n)",
                         re.I | re.S)
    clean = lambda s: s.strip().strip('"[]`').split(".")[-1].strip('"[]`')
    for m in pattern.finditer(text + "\n;"):
        table = clean(m.group(1))
        table = next((t for t in _COLS if t.lower() == table.lower()), None)
        if not table:
            continue
        if not m.group(3):
            notes.append(f"{table}: an INSERT without a column list was skipped")
            continue
        cols = [clean(c).lower() for c in m.group(3).split(",")]
        want = {ours: next((cols.index(c.lower()) for c in names if c.lower() in cols), None)
                for ours, names in _COLS[table].items()}
        for row in _sql_values(m.group(4)):
            raw[table].append({ours: (row[i] if i is not None and i < len(row) else None) for ours, i in want.items()})

    def n(v, default=0):
        return default if v is None or isinstance(v, str) else int(v)
    for r in raw["Portal"]:
        w["portals"].append(portal(n(r["map"]), n(r["x"]), n(r["y"]), n(r["to_map"]), n(r["to_x"]), n(r["to_y"]),
                                   n(r["type"], -1)))
    for r in raw["MapMonster"]:
        w["monsters"].append(monster(n(r["map"]), n(r["x"]), n(r["y"]), n(r["vnum"]), n(r["dir"], 2),
                                     True if r["moving"] is None else bool(r["moving"])))
    npc_at = {}
    for r in raw["MapNpc"]:
        npc_at[r["id"]] = len(w["npcs"])
        w["npcs"].append(npc(n(r["map"]), n(r["x"]), n(r["y"]), n(r["vnum"]), n(r["dir"], 2),
                             None if r["dialog"] is None else n(r["dialog"])))
    shops = {}
    for r in raw["Shop"]:
        if r["npc"] in npc_at:
            shops[r["id"]] = (npc_at[r["npc"]], n(r["menu_type"]), n(r["shop_type"]))
        else:
            notes.append(f"shop {r['id']}: its NPC {r['npc']} is not in the file")
    stock: dict = {}
    for r in raw["ShopItem"]:
        stock.setdefault(r["shop"], []).append((n(r["slot"]), n(r["item"])))
    for sid, (idx, menu, kind) in shops.items():
        set_shop(w["npcs"][idx], [v for _, v in sorted(stock.get(sid, []))], menu, kind)
    parts: dict = {}
    for r in raw["RecipeItem"]:
        parts.setdefault(r["recipe"], []).append((n(r["item"]), n(r["amount"], 1)))
    for r in raw["Recipe"]:
        if parts.get(r["id"]):
            w["recipes"].append(recipe(n(r["item"]), n(r["amount"], 1), parts[r["id"]], npc_at.get(r["npc"])))
            if r["exchange"] is True:
                w["recipes"][-1]["exchange"] = True
    boxes: dict = {}
    for i, r in enumerate(raw["RollGeneratedItem"]):
        group = ("one", i) if r["group"] is None else n(r["group"])        # older servers have no groups
        boxes.setdefault(n(r["box"]), {}).setdefault(group, []).append(r)
    for box, groups in sorted(boxes.items()):
        set_box(w, box, [{"chance": max(1, n(rs[0]["weight"], 1)), "items": [
            {"item": n(r["item"]), "amount": max(1, n(r["amount"], 1))} for r in rs]} for rs in groups.values()])
    if not any(raw.values()):
        notes.append("no INSERT statements for Portal, MapMonster, MapNpc, Shop, ShopItem, Recipe, RecipeItem or RollGeneratedItem found")
    return w, notes


def merge(base: dict, extra: dict) -> int:
    """Add everything of `extra` that `base` does not have yet. Returns how many things were added."""
    added = 0
    shift = len(base["npcs"])
    for kind in ("portals", "monsters"):
        for o in extra[kind]:
            if o not in base[kind]:
                base[kind].append(o)
                added += 1
    index = {}
    for i, o in enumerate(extra["npcs"]):
        if o in base["npcs"]:
            index[i] = base["npcs"].index(o)
        else:
            index[i] = len(base["npcs"])
            base["npcs"].append(o)
            added += 1
    for r in extra["recipes"]:
        r = dict(r, npc=index.get(r.get("npc")) if r.get("npc") is not None else None)
        if r not in base["recipes"]:
            base["recipes"].append(r)
            added += 1
    for b in extra.get("boxes", []):
        if box_of(base, b["box"]) is None:
            set_box(base, b["box"], b["prizes"])
            added += 1
    return added


def spawn_zone(cells, map_id: int, box: tuple[int, int, int, int], vnum: int, count: int, seed: int = 0,
               taken: set | None = None) -> list[dict]:
    """count monsters on random walkable cells inside box (x0, y0, x1, y1), never two on one cell."""
    import random
    from .maps import BLOCKED
    x0, y0, x1, y1 = box
    x0, x1 = sorted((max(0, x0), min(cells.w - 1, x1)))
    y0, y1 = sorted((max(0, y0), min(cells.h - 1, y1)))
    taken = set(taken or ())
    free = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
            if not cells.cells[y * cells.w + x] & BLOCKED and (x, y) not in taken]
    rnd = random.Random(seed)
    rnd.shuffle(free)
    return [monster(map_id, x, y, vnum, rnd.randrange(8)) for x, y in free[:count]]


def bosses(monsters: dict, world: dict | None) -> list[tuple]:
    """(vnum, level, hp, maps where the server world places it) of every boss of monster data."""
    where: dict[int, set] = {}
    for m in (world or {}).get("monsters", []):
        where.setdefault(int(m["vnum"]), set()).add(m["map"])
    out = [(int(v), int(m.get("level") or 0), int(m.get("hp") or 0), sorted(where.get(int(v), ())))
           for v, m in monsters.items() if m.get("boss")]
    out.sort(key=lambda t: (t[1], t[0]))
    return out
