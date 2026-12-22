"""Time-spaces of your own: rooms on a grid, doors between them, monsters, levers and prizes, written out as a script for NosCore.

The script commands (Room, Connect, Spawn, OnCleared ...) are those of NosCore's instances/*.csx (MIT); no code was copied.
A room: {"map", "x", "y", "opens": "free" | "kill" | "lever", "lever": [x, y], "monsters": [{"vnum", "count", "x", "y"}], "more": [...],
"time": seconds, "dialog": number, "at": {"N": [x, y], ...}}; doors join rooms that lie next to each other on the grid.
"""
from __future__ import annotations

SIDES = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
BACK = {"N": "S", "S": "N", "E": "W", "W": "E"}
SIZE = 11


def new(number: int = 700) -> dict:
    return {"id": number, "title": "", "level_min": 1, "level_max": 99, "lives": 3, "minutes": 30, "solo": False, "map": 1, "x": 0, "y": 0, "rooms": [], "doors": [],
            "start": 0, "exit": None, "rewards": [], "draws": [], "specials": [], "needs": [], "gold": 0, "reputation": 0}


def room(map_id: int, x: int, y: int) -> dict:
    return {"map": int(map_id), "x": int(x), "y": int(y), "opens": "free", "lever": None, "monsters": [], "more": [], "time": 0, "dialog": 0}


def room_at(ts: dict, x: int, y: int) -> int | None:
    return next((i for i, r in enumerate(ts["rooms"]) if r["x"] == x and r["y"] == y), None)


def side(a: dict, b: dict) -> str | None:
    """On which side of room a room b lies."""
    return next((s for s, (dx, dy) in SIDES.items() if (a["x"] + dx, a["y"] + dy) == (b["x"], b["y"])), None)


def door(ts: dict, a: int, b: int) -> bool:
    """A door between two neighbours, or away with it when there is one. False when they do not touch."""
    if side(ts["rooms"][a], ts["rooms"][b]) is None:
        return False
    pair = sorted((a, b))
    if pair in ts["doors"]:
        ts["doors"].remove(pair)
    else:
        ts["doors"].append(pair)
    return True


def remove(ts: dict, i: int) -> None:
    ts["rooms"].pop(i)
    ts["doors"] = [[a - (a > i), b - (b > i)] for a, b in ts["doors"] if i not in (a, b)]
    ts["start"] = 0 if ts["start"] == i else ts["start"] - (ts["start"] > i)
    ts["exit"] = None if ts["exit"] in (i, None) else ts["exit"] - (ts["exit"] > i)


def reach(ts: dict) -> set[int]:
    seen, todo = set(), [ts["start"]] if ts["rooms"] else []
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        todo += [a if b == i else b for a, b in ts["doors"] if i in (a, b)]
    return seen


def edge(cells, way: str) -> tuple[int, int]:
    """A walkable cell near the middle of one side of a map, one step away from its border."""
    w, h = cells.w, cells.h
    free = [(x, y) for y in range(h) for x in range(w) if not cells.cells[y * w + x] & 1]
    if not free:
        return w // 2, h // 2
    dx, dy = SIDES[way]
    far = max(x * dx + y * dy for x, y in free)
    line = [p for p in free if p[0] * dx + p[1] * dy >= far - 1]
    mid = (w - 1) / 2 if dy else (h - 1) / 2
    return min(line, key=lambda p: (abs((p[0] if dy else p[1]) - mid), -(p[0] * dx + p[1] * dy)))


def middle(cells) -> tuple[int, int]:
    w, h = cells.w, cells.h
    free = [(x, y) for y in range(h) for x in range(w) if not cells.cells[y * w + x] & 1]
    return min(free, key=lambda p: (p[0] - w / 2) ** 2 + (p[1] - h / 2) ** 2) if free else (w // 2, h // 2)


def spots(ts: dict, i: int, cells_of) -> dict[str, tuple[int, int]]:
    """{side: cell} of every door of a room, "X" for the way out, "M" for the middle."""
    r, out = ts["rooms"][i], {}
    cells = cells_of(r["map"])
    if cells is None:
        return {}
    for a, b in ts["doors"]:
        if i in (a, b):
            s = side(r, ts["rooms"][b if a == i else a])
            if s:
                out[s] = edge(cells, s)
    if ts["exit"] == i:
        s = next((s for s in "ESNW" if s not in out), None)
        out["X"] = edge(cells, s) if s else middle(cells)
    out["M"] = middle(cells)
    return out


def problems(ts: dict, cells_of=None, monsters=None, items=None) -> list[tuple[str, tuple]]:
    """What would not work, as (sentence with {}, its values)."""
    out = []
    if not ts["title"].strip():
        out.append(("Give the time-space a name.", ()))
    if not ts["rooms"]:
        return out + [("There is no room yet. Click a square of the grid.", ())]
    if ts["exit"] is None:
        out.append(("No room has the way out.", ()))
    lost = set(range(len(ts["rooms"]))) - reach(ts)
    if lost:
        out.append(("No way leads to these rooms: {}", (", ".join(str(i + 1) for i in sorted(lost)),)))
    if not 1 <= ts["level_min"] <= ts["level_max"] <= 99:
        out.append(("The levels have to lie between 1 and 99.", ()))
    if not 0 <= ts["lives"] <= 255 or ts["minutes"] <= 0:
        out.append(("Lives go from 0 to 255 and the time has to be longer than nothing.", ()))
    for i, r in enumerate(ts["rooms"]):
        cells = cells_of(r["map"]) if cells_of else None
        if cells_of and cells is None:
            out.append(("Room {}: map {} does not exist.", (i + 1, r["map"])))
        if r["opens"] == "kill" and not r["monsters"]:
            out.append(("Room {} opens when its monsters are dead, but it has none.", (i + 1,)))
        if r["more"] and not r["monsters"]:
            out.append(("Room {} has a second group but no first one.", (i + 1,)))
        for m in r["monsters"] + r["more"]:
            if monsters is not None and str(m["vnum"]) not in monsters:
                out.append(("Room {}: monster {} does not exist.", (i + 1, m["vnum"])))
            if cells is not None and m.get("x") is not None and not (0 <= m["x"] < cells.w and 0 <= m["y"] < cells.h and not cells.cells[m["y"] * cells.w + m["x"]] & 1):
                out.append(("Room {}: {}, {} is a blocked cell.", (i + 1, m["x"], m["y"])))
    for k in ("rewards", "draws", "specials", "needs"):
        for v, _n in ts[k]:
            if items is not None and str(v) not in items:
                out.append(("Item {} does not exist.", (v,)))
    return out


def text(s: str) -> str:
    """A C# string."""
    out = ""
    for c in s:
        n = ord(c)
        out += "\\" + c if c in '"\\' else c if 32 <= n < 127 else f"\\u{n:04X}" if n < 65536 else f"\\U{n:08X}"
    return f'"{out}"'


def _monsters(rows: list[dict]) -> str:
    out = []
    for m in rows:
        n = max(1, int(m.get("count") or 1))
        where = ".Anywhere()" if m.get("x") is None else f".At({m['x']}, {m['y']})" if n == 1 else f".Around({m['x']}, {m['y']}, 3)"
        out.append(f"Monster({int(m['vnum'])}){where}" + (f".Count({n})" if n > 1 else ""))
    return ", ".join(out)


def to_csx(ts: dict, cells_of) -> str:
    """The script for the folder "instances" of a NosCore server."""
    n, rooms = int(ts["id"]), ts["rooms"]
    at = [spots(ts, i, cells_of) for i in range(len(rooms))]
    sx, sy = at[ts["start"]]["M"]
    L = ["// Made by NosTale File Tools.", f"public class TimeSpace{n} : TimeSpaceScript", "{", f"    public TimeSpace{n}() : base({n}, {text(ts['title'].strip())})", "    {",
         f"        Levels({ts['level_min']}, {ts['level_max']});", f"        Start({sx}, {sy});", f"        Lives({ts['lives']});",
         f"        Clock(TimeSpan.FromSeconds({round(ts['minutes'] * 60)}));"]
    if ts.get("solo"):
        L.append("        Solo();")
    for k, word in (("needs", "Requires"), ("draws", "Draw"), ("specials", "Special"), ("rewards", "Reward")):
        L += [f"        {word}({int(v)}, {int(a)});" for v, a in ts[k]]
    if ts["gold"]:
        L.append(f"        GoldPerKill({ts['gold']}m);")
    if ts["reputation"]:
        L.append(f"        Reputation({int(ts['reputation'])});")
    L.append("")
    L += [f"        var room{i + 1} = Room({r['map']}, {r['x']}, {r['y']});" for i, r in enumerate(rooms)]
    L.append("")
    doors: dict[int, list[str]] = {}
    shut = [r["opens"] == "lever" or r["opens"] == "kill" and bool(r["monsters"]) for r in rooms]
    for a, b in ts["doors"]:
        s = side(rooms[a], rooms[b])
        there, back = f"door{a + 1}To{b + 1}", f"door{b + 1}To{a + 1}"
        p, q = at[a][s], at[b][BACK[s]]
        names = f"var ({there if shut[a] else '_'}, {back if shut[b] else '_'}) = " if shut[a] or shut[b] else ""
        L.append(f"        {names}room{a + 1}.Connect(new({p[0]}, {p[1]}), room{b + 1}, new({q[0]}, {q[1]}), locked: {str(shut[a]).lower()}, backLocked: {str(shut[b]).lower()});")
        if shut[a]:
            doors.setdefault(a, []).append(there)
        if shut[b]:
            doors.setdefault(b, []).append(back)
    if ts["exit"] is not None:
        e, p = ts["exit"], at[ts["exit"]]["X"]
        L.append(f"        {'var wayOut = ' if shut[e] else ''}room{e + 1}.Exit(new({p[0]}, {p[1]}), locked: {str(shut[e]).lower()});")
    for i, r in enumerate(rooms):
        name, steps = f"room{i + 1}", []
        enter = []
        if i == ts["start"]:
            enter.append(".Say(Game18NConstString.MissionStartWhenEnterFirstRoom)")
        if r["opens"] == "kill" and r["monsters"]:
            enter.append(".Objective(LanguageKey.TIMESPACE_GOAL_MUST_KILL_ALL_IN_TIME)")
        if r["dialog"]:
            enter.append(f".Dialog({int(r['dialog'])})")
        if enter:
            steps.append(f"{name}.OnEnter(r => r{''.join(enter)});")
        if r["monsters"]:
            total = sum(max(1, int(m.get("count") or 1)) for m in r["monsters"])
            first = _monsters(r["monsters"])
            if r["more"] and total == 1:                     # the second group has to be there before the room counts as cleared
                first += f".OnDeath(r => r.Spawn({_monsters(r['more'])}))"
            steps.append(f"{name}.Spawn({first});")
            if r["more"] and total > 1:
                steps.append(f"{name}.OnKills({total - 1}, r => r.Spawn({_monsters(r['more'])}));")
        opened = "".join([f".OpenDoor({', '.join(doors[i])})" if doors.get(i) else "", ".OpenDoor(wayOut)" if ts["exit"] == i and shut[i] else ""])
        extra = f".AddTime(TimeSpan.FromSeconds({int(r['time'])}))" if r["time"] else ""
        if r["opens"] == "lever":
            x, y = r["lever"] or at[i]["M"]
            steps.append(f"{name}.Lever(new({x}, {y})).OnUse(r => r{opened + extra or '.Say(Game18NConstString.ADoorHasOpened)'});")
        elif r["monsters"] and (opened or extra):
            steps.append(f"{name}.OnCleared(r => r{opened}{extra});")
        if steps:
            L += [""] + ["        " + s for s in steps]
    L += ["    }", "}", "", f"return new TimeSpace{n}();", ""]
    return "\n".join(L)


def script_name(ts: dict) -> str:
    return f"timespace-{int(ts['id']):02d}"


def to_sql(ts: dict) -> str:
    """The stone on the map that leads into it (table names of NosCore)."""
    title = ts["title"].strip().replace("'", "''")
    n = int(ts["id"])
    return (f'BEGIN;\nDELETE FROM "ScriptedInstance" WHERE "TimeSpaceId" = {n} AND "Type" = 0;\n'
            'INSERT INTO "ScriptedInstance" ("ScriptedInstanceId","MapId","PositionX","PositionY","Label","Script","TimeSpaceId","Type","LevelMinimum","LevelMaximum","IsHeroic") '
            f"VALUES ({20000 + n},{ts['map']},{ts['x']},{ts['y']},'{title}','{script_name(ts)}',{n},0,{ts['level_min']},{ts['level_max']},FALSE);\nCOMMIT;\n")
