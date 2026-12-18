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
EMPTY = {"version": 1, "portals": [], "monsters": [], "npcs": [], "recipes": []}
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
    for k in ("portals", "monsters", "npcs", "recipes"):
        if isinstance(data.get(k), list):
            out[k] = data[k]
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
    return out


def _b(v) -> str:
    return "TRUE" if v else "FALSE"


def to_sql(world: dict, first_id: int = 100000) -> str:
    """INSERT statements (PostgreSQL style, NosCore names). Ids start at first_id so they do not clash."""
    L = ["-- Made by NosTale File Tools. Table and column names follow NosCore;",
         "-- check them against your own server database before running this file.", "BEGIN;"]
    for i, p in enumerate(world["portals"]):
        L.append('INSERT INTO "Portal" ("PortalId","SourceMapId","SourceX","SourceY","DestinationMapId",'
                 '"DestinationX","DestinationY","Type","IsDisabled") VALUES '
                 f'({first_id + i},{p["map"]},{p["x"]},{p["y"]},{p["to_map"]},{p["to_x"]},{p["to_y"]},'
                 f'{p.get("type", -1)},FALSE);')
    for i, m in enumerate(world["monsters"]):
        L.append('INSERT INTO "MapMonster" ("MapMonsterId","MapId","MapX","MapY","VNum","Direction","IsMoving",'
                 f'"IsDisabled") VALUES ({first_id + i},{m["map"]},{m["x"]},{m["y"]},{m["vnum"]},{m.get("dir", 2)},'
                 f'{_b(m.get("moving", True))},FALSE);')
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
            for slot, v in enumerate(shop["items"]):
                L.append('INSERT INTO "ShopItem" ("ShopItemId","ShopId","Slot","ItemVNum","Type","Color","Rare",'
                         f'"Upgrade") VALUES ({item_id},{shop_id},{slot},{v},0,0,0,0);')
                item_id += 1
            shop_id += 1
    part_id = first_id
    for i, r in enumerate(world["recipes"]):
        who = "NULL" if r.get("npc") is None else first_id + int(r["npc"])
        L.append('INSERT INTO "Recipe" ("RecipeId","ItemVNum","Amount","MapNpcId","IsExchange") VALUES '
                 f'({first_id % 30000 + i},{r["item"]},{r["amount"]},{who},FALSE);')
        for g in r["ingredients"]:
            L.append('INSERT INTO "RecipeItem" ("RecipeItemId","RecipeId","ItemVNum","Amount") VALUES '
                     f'({part_id % 30000},{first_id % 30000 + i},{g["item"]},{g["amount"]});')
            part_id += 1
    L.append("COMMIT;")
    return "\n".join(L) + "\n"


def recipes_to_text(world: dict) -> str:
    """One recipe per line:  item amount : ingredient amount, ingredient amount  @ NPC number in the list"""
    out = []
    for r in world["recipes"]:
        line = f"{r['item']} {r['amount']} : " + ", ".join(f"{g['item']} {g['amount']}" for g in r["ingredients"])
        if r.get("npc") is not None:
            line += f" @ {r['npc'] + 1}"
        out.append(line)
    return "\n".join(out)


def recipes_from_text(text: str) -> list[dict]:
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        line = line.split("#")[0].strip()
        if not line:
            continue
        try:
            who = None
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
            out.append(recipe(int(lp[0]), int(lp[1]) if len(lp) > 1 else 1, parts, who))
        except (ValueError, IndexError):
            raise ValueError(f"line {n}: write it as  item amount : ingredient amount, ingredient amount") from None
    return out
