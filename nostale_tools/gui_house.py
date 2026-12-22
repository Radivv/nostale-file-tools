"""The inside of a house: a small map of the game as a new one, with doors, furniture from other rooms and somebody who lives there. App inherits HouseMixin."""
from __future__ import annotations

import base64
import sys
import tkinter as tk

from . import maps, models, servertools, world, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
ROOM = 700                                                   # a map with fewer walkable cells counts as a room


class HouseMixin:
    HOUSE_TOOLS = [("Inside of a house (new room with doors)…", "open_house_maker")]

    def rooms(self) -> list[tuple[int, str, int]]:
        """[(map, name, walkable cells)] of the small maps, one of every name (the game has many copies)."""
        out, seen = [], set()
        for mid, e in sorted(self.mp_entries_tc.items()):
            if mid not in self.mp_entries_stu:
                continue
            c = maps.Cells(e.data())
            free = sum(1 for b in c.cells[:c.w * c.h] if not b & 1)
            name = str(self._map_name(mid) or "")
            if 40 <= free < ROOM and (name or f"#{mid}") not in seen:
                seen.add(name or f"#{mid}")
                out.append((mid, name, free))
        return out

    @staticmethod
    def _loose(sc) -> list:
        """The things of a scene that could be carried: no floor, no whole room, no light."""
        return [n for n, _, _ in sc.objects() if n.kind in (1, 2) and .15 < max(n.bounds[3] - n.bounds[0], n.bounds[5] - n.bounds[2]) < 6 and n.bounds[4] - n.bounds[1] > .15]

    def furniture(self, mid: int, most: int = 24) -> list[dict]:
        """What stands in a room and is no floor, wall or light, as favourites for the map editor."""
        sc, out, seen = maps.Scene(self.mp_entries_stu[mid].data()), [], set()
        for node in self._loose(sc):
            k = sc.model_key(node)
            m = self.model_get(k) if k not in seen else None
            seen.add(k)
            if m is not None and m.objects and models.shape_of(m) != "flat":
                out.append({"label": f"{self._map_name(mid) or mid} {len(out) + 1}"[:40], "model": k, "node": base64.b64encode(maps.node_bytes(node)).decode()})
        return out[:most]

    def house_make(self, src: int, name: str, door: tuple[int, int, int] | None, owner: int | None, talk: int | None = None) -> dict:
        """door: map, x, y of the entrance outside. -> {map, portals, npc}"""
        spot = back = None
        if door:
            c = self.world_cells(door[0])
            spot = servertools.walkable_near(c, *door[1:]) if c and 0 <= door[1] < c.w and 0 <= door[2] < c.h else None
            if spot is None:
                raise ValueError(T("There is no walkable cell near that place."))
            back = servertools.walkable_near(c, *spot, 2) or spot
        new = max(self.mp_entries_stu) + 1
        self.map_open(src)
        self.new_map(src, new, name)
        cells = self.mp_cells
        # the door of a room is where the camera looks in from: the walkable cell furthest down
        free = [(x, y) for y in range(cells.h) for x in range(cells.w) if not cells.cells[y * cells.w + x] & 1]
        low = max(y for _, y in free)
        row = [x for x, y in free if y == low]
        out = row[len(row) // 2], low
        w = self._world() or world.load(self.world_path())
        res = {"map": new, "portals": 0, "npc": None}
        if spot:
            inn = servertools.walkable_near(cells, *out, 2) or out
            w["portals"] += [world.portal(door[0], *spot, new, *inn), world.portal(new, *out, door[0], *back)]
            res["portals"] = 2
        if owner:
            mx, my = sum(x for x, _ in free) // len(free), sum(y for _, y in free) // len(free)
            at = servertools.walkable_near(cells, mx, max(0, my - (low - my) // 2)) or free[0]
            w["npcs"].append(world.npc(new, *at, owner, dialog=talk))
            res["npc"] = len(w["npcs"]) - 1
        self._m3_world_put(w)
        return res

    def open_house_maker(self):
        if not self._need_db() or not self._need_map():
            return None
        rooms = self.rooms()
        if not rooms:
            self.status.set(T("This game has no small maps."))
            return None
        labels = [f"{n or T('room')}  #{m}" for m, n, _ in rooms]
        start = next((i for i, r in enumerate(rooms) if r[0] == 105), 0)
        full = [x for x, r in zip(labels, rooms) if len(self._loose(maps.Scene(self.mp_entries_stu[r[0]].data()))) > 3]
        win = self._form("Inside of a house", "Takes a room of the game as a new map, joins it to a door outside with two portals and lets somebody live there. Then change it in the 3D map: "
                         "furniture of other rooms lies ready among your favourites.",
                         (("room", "Which room", labels[start], labels), ("name", "Name of the new map", T("My house"), None), ("door", "Door outside: map, x, y (may stay empty)", "", None),
                          ("owner", "Who lives there (monster or NPC number, may stay empty)", "", None), ("talk", "Dialog number (may stay empty)", "", None),
                          ("from", "Furniture from", T("nowhere"), [T("nowhere")] + full)), "820x660")
        self._name_hint(win, "owner", self._mname)
        lab = tk.Label(win.box, bg=G.PANEL)
        lab.pack(fill="both", expand=True)

        def show(*_):
            png = self.map_small_png(rooms[labels.index(win.v["room"].get())][0], 256)
            if png:
                w, h, px = zlibnos.read_png(png)[:3]
                lab.pic = self.photo(w, h, px, 256)
                lab.configure(image=lab.pic)

        def go():
            nums = [int(x) for x in win.v["door"].get().replace(",", " ").split() if x.isdigit()]
            owner, talk = win.v["owner"].get().strip(), win.v["talk"].get().strip()
            if win.v["door"].get().strip() and len(nums) != 3:
                win.out.configure(text=T("Write the door as three numbers: map, x, y."), fg=G.RED)
                return None
            if owner and owner not in self.dat_file(self.kind_file("monster"))[1].index:
                win.out.configure(text=T("There is no monster with that number."), fg=G.RED)
                return None
            src, name = rooms[labels.index(win.v["room"].get())][0], win.v["name"].get().strip() or T("My house")
            things = self.furniture(rooms[labels.index(win.v["from"].get())][0]) if win.v["from"].get() in labels else []
            try:
                win.made = m = self.house_make(src, name, tuple(nums) if nums else None, int(owner) if owner else None, int(talk) if talk.isdigit() else None)
            except ValueError as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            if things:
                have = {p["model"] for p in self.palette()}
                self.palette().extend(p for p in things if p["model"] not in have)
                self.settings_save()
            win.out.configure(fg=G.GREEN, text=M(f"Map {m['map']} is made: {m['portals']} portals, {len(things)} pieces of furniture among the favourites. Press Save to write the files."))
            return m
        win.v["room"].trace_add("write", show)
        self.button(win.bar, "Make the house", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        show()
        win.go, win.made, win.room_list, win.full = go, None, rooms, full
        return win
