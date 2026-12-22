"""For the owner of a server: portals both ways, NPCs from templates, zones of monsters, a quest from an NPC, how long
players save, and everything for the server in one folder.  App inherits ServerMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, itemtools, mappics, maps, modpack, servertools, world, worldmap, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ServerMixin:
    SERVER_TOOLS = [("Server world: portals, monsters, shops…", "open_world"), ("Two portals that lead to each other…", "open_two_way"),
                    ("Portals without a way back…", "open_one_way"), ("All maps on one sheet…", "open_world_sheet"), ("NPC from a template…", "open_npc_template"),
                    ("Zones of monsters…", "open_zones"), ("Quest from an NPC…", "open_quest_giver"), None,
                    ("How long players save for equipment…", "open_saving"),
                    ("Everything for the server in one folder…", "export_server_all")]

    # ------------------------------------------------------------------ 137: all maps of the world on one sheet
    def map_small_png(self, mid: int, side: int = 128) -> bytes | None:
        """The minimap of the game for a map, or its walk grid when there is none."""
        pic = self.map_pic_get(mappics.MINIMAP, mid)
        if not pic or not pic[0]:
            cells = self.world_cells(mid)
            if not cells:
                return None
            pic = side, side, mappics.from_cells(cells, side=side)
        w, h, px = pic
        return zlibnos.png(side, side, px if (w, h) == (side, side) else mappics.square(w, h, px, side))

    def open_world_sheet(self):
        world_ = self._world()
        if not world_ or not world_["portals"]:
            messagebox.showinfo("Server world", "The server world has no portals yet (Tools - Server world, or import the SQL of "
                                "your server there).")
            return None
        win = self.tool_window("All maps on one sheet", "1100x740")
        tk.Label(win, text=T("All maps on one sheet"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every map stands on the side of its neighbour where the portal is. Blue: there and back. Red: one way "
                             "only. Double-click opens the map, drag to move around, wheel to zoom."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=1050, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        cv = tk.Canvas(win, bg=G.FIELD, highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=16, pady=8)
        sizes: dict[int, tuple | None] = {}

        def size_of(m):
            if m not in sizes:
                c = self.world_cells(m)
                sizes[m] = (c.w, c.h) if c else None
            return sizes[m]
        win.cells = worldmap.layout(world_, size_of)
        win.box, win.pics, win.photos, win.canvas = 96, {}, {}, cv
        gap = 40

        def draw():
            cv.delete("all")
            box = win.box
            for m, (cx, cy) in win.cells.items():
                x, y = cx * (box + gap) + gap, cy * (box + gap) + gap
                tag = f"m{m}"
                cv.create_rectangle(x - 1, y - 1, x + box + 1, y + box + 1, fill=G.PANEL, outline=G.DIM, tags=(tag,))
                if (m, box) not in win.photos:
                    if m not in win.pics:
                        png = self.map_small_png(m)
                        win.pics[m] = zlibnos.read_png(png) if png else None
                    p = win.pics[m]
                    win.photos[(m, box)] = self.photo(*(p if box == p[0] else (box, box, zlibnos.resize(*p, box, box))), box) \
                        if p else None
                if win.photos[(m, box)]:
                    cv.create_image(x, y, image=win.photos[(m, box)], anchor="nw", tags=(tag,))
                if box >= 48:
                    cv.create_text(x + box / 2, y + box + 5, text=f"{(self._map_name(m) or '')[:18]}  #{m}", fill=G.TEXT,
                                   font=(G.UI, 8), anchor="n", width=box + gap - 4, tags=(tag,))
                cv.tag_bind(tag, "<Double-Button-1>", lambda _e, m=m: self.news_show((T("map"), "", m, "", "")))
            for (a, b), e in worldmap.links(world_).items():
                p0 = worldmap.point(win.cells[a], e["at"].get(a), size_of(a), box, gap)
                p1 = worldmap.point(win.cells[b], e["at"].get(b), size_of(b), box, gap)
                both = len(e["ways"]) > 1
                first, last = (p0, p1) if (a, b) in e["ways"] else (p1, p0)
                cv.create_line(*first, *last, fill="#7cc4ff" if both else "#ff8f7a", width=2, dash=() if both else (6, 4),
                               arrow="both" if both else "last")
            cv.configure(scrollregion=cv.bbox("all"))

        def zoom(e):
            step = 1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else -1
            order = [24, 48, 72, 96, 128, 192]
            at = max(0, min(len(order) - 1, order.index(win.box) + step))
            if order[at] != win.box:
                win.box = order[at]
                draw()

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".svg", initialfile="world.svg",
                                                        filetypes=[("SVG", "*.svg")], parent=win)
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(worldmap.svg(world_, size_of, self._map_name, self.map_small_png, T("All maps on one sheet")))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path
        cv.bind("<ButtonPress-1>", lambda e: cv.scan_mark(e.x, e.y))
        cv.bind("<B1-Motion>", lambda e: cv.scan_dragto(e.x, e.y, gain=1))
        for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            cv.bind(ev, zoom)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(bar, "Save as a picture (SVG)…", save, "export", "Accent.TButton").pack(side="right")
        win.save, win.zoom, win.draw = save, zoom, draw
        draw()
        return win

    # ------------------------------------------------------------------ shared
    def world_cells(self, map_id: int):
        """Walk grid of a map: the one being edited, or the one of the files."""
        if getattr(self, "mp_id", None) == map_id and getattr(self, "mp_cells", None):
            return self.mp_cells
        try:
            _, _, entries = self._read_any(self.gpath("NStcData.NOS"))
        except OSError:
            return None
        e = next((e for e in entries if e.id == map_id), None)
        return maps.Cells(e.data()) if e else None

    def _map_hint(self, win, key: str) -> None:
        self._name_hint(win, key, lambda v: str(self._map_name(int(v)) or ""))

    def _world_saved(self, w: dict, text: str, win=None) -> None:
        world.save(self.world_path(), w)
        self.m3_touch()
        self.status.set(text)
        if win is not None:
            win.out.configure(text=text, fg=G.GREEN)
        if getattr(self, "mp_scene", None) and hasattr(self, "map_draw"):
            self.map_draw()

    # ------------------------------------------------------------------ 135
    def open_two_way(self):
        if not self._need_db():
            return None
        win = self._form("Two portals that lead to each other", "Type where the two portals stand. The program puts one on each "
                         "map; players come out a few cells beside the other portal, always on a walkable cell.",
                         (("m1", "First map", getattr(self, "mp_id", None) or 1, None), ("x1", "x", "", None), ("y1", "y", "", None),
                          ("m2", "Second map", 2, None), ("x2", "x", "", None), ("y2", "y", "", None)), "640x480")
        self._map_hint(win, "m1")
        self._map_hint(win, "m2")

        def go():
            nums = [self._num(win, k) for k in ("m1", "x1", "y1", "m2", "x2", "y2")]
            if None in nums:
                return None
            m1, x1, y1, m2, x2, y2 = nums
            c1, c2 = self.world_cells(m1), self.world_cells(m2)
            for m, c, x, y in ((m1, c1, x1, y1), (m2, c2, x2, y2)):
                if c is None or not (0 <= x < c.w and 0 <= y < c.h):
                    win.out.configure(text=M(f"Map {m} has no cell {x}, {y}."), fg=G.RED)
                    return None
            a, b = servertools.walkable_near(c1, x1, y1), servertools.walkable_near(c2, x2, y2)
            la = servertools.walkable_near(c1, *a, 3) if a else None
            lb = servertools.walkable_near(c2, *b, 3) if b else None
            if None in (a, b, la, lb):
                win.out.configure(text=T("There is no walkable cell near that place."), fg=G.RED)
                return None
            w = world.load(self.world_path())
            w["portals"] += [world.portal(m1, *a, m2, *lb), world.portal(m2, *b, m1, *la)]
            self._world_saved(w, M(f"Portals made: map {m1} ({a[0]}, {a[1]}) and map {m2} ({b[0]}, {b[1]})"), win)
            return a, b
        self.button(win.bar, "Make both portals", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win

    def open_one_way(self):
        w = self._world()
        if not w or not w["portals"]:
            messagebox.showinfo("Server world", "The server world has no portals yet (Tools - Server world).")
            return None
        st = {"rows": []}

        def rows():
            st["rows"] = servertools.one_way(w)
            return [(p["map"], self._map_name(p["map"]), f"{p['x']}, {p['y']}", p["to_map"], self._map_name(p["to_map"]),
                     f"{p['to_x']}, {p['to_y']}") for p in (w["portals"][i] for i in st["rows"])]
        win = self._list_window("Portals without a way back", "These portals lead to a map from which no portal near the exit leads "
                                "back. Pick some and let the program make the way back (that may be wrong for time-spaces and "
                                "one-way trips - so you choose).", ("map", "name", "place", "to map", "to", "exit"),
                                (60, 200, 80, 60, 200, 80), rows())

        def go(which=None):
            picked = which if which is not None else [int(i) for i in win.tree.selection()]
            n = 0
            for i in picked:
                if servertools.way_back(w, st["rows"][i], self.world_cells):
                    n += 1
            if n:
                self._world_saved(w, M(f"{n} ways back made"))
                win.tree.delete(*win.tree.get_children())
                for i, r in enumerate(rows()):
                    win.tree.insert("", "end", iid=str(i), values=r, tags=("odd",) if i % 2 else ())
            return n
        self.button(win.bar, "Make the way back", go, "ok", "Accent.TButton").pack(side="right", padx=8)
        win.go = go
        return win

    # ------------------------------------------------------------------ 136
    def open_npc_template(self):
        if not self._need_db():
            return None
        own = self._json("npc_templates.json")
        kinds = {"weapons": "Weapon seller", "armour": "Armour seller", "potions": "Potion seller", "jewels": "Jeweller",
                 "plain": "Only talks (guard, traveller)"}
        labels = [T(v) for v in kinds.values()] + [f"★ {n}" for n in sorted(own)]
        classes = [T("all"), "Swordsman", "Archer", "Mage", "Martial artist"]
        win = self._form("NPC from a template", "A seller gets goods of the levels you choose from your item list; you can change "
                         "them later in the server world. Any NPC of your world can be kept as a template of your own (★).",
                         (("kind", "Template", labels[0], labels), ("map", "Map", getattr(self, "mp_id", None) or 1, None),
                          ("x", "x", "", None), ("y", "y", "", None), ("vnum", "Looks like NPC number", 300, None),
                          ("dialog", "Dialog number (may stay empty)", "", None), ("low", "Goods from level", 1, None),
                          ("high", "Goods to level", 30, None), ("cls", "For class", classes[0], classes)), "860x720")
        self._map_hint(win, "map")
        self._name_hint(win, "vnum", self._mname)
        tree = self.tree(win.box, ("item", "name", "level", "price"), (70, 340, 70, 110), icon_col=False)
        items = self._all_shown("item")
        st = {"goods": []}

        def fill(*_):
            k = labels.index(win.v["kind"].get())
            tree.delete(*tree.get_children())
            if k >= len(kinds):
                t = own[labels[k][2:]]
                goods = (t.get("shop") or {}).get("items", [])
            elif list(kinds)[k] == "plain":
                goods = []
            else:
                try:
                    low, high = int(win.v["low"].get()), int(win.v["high"].get())
                except ValueError:
                    return
                c = win.v["cls"].get()
                goods = servertools.shop_items(items, list(kinds)[k], low, high, "" if c == T("all") else c)
            st["goods"] = goods
            for i, v in enumerate(goods):
                it = items.get(str(v), {})
                tree.insert("", "end", iid=str(i), values=(v, self._iname(v), it.get("level", ""), f"{it.get('price', 0):,}"),
                            tags=("odd",) if i % 2 else ())
            win.out.configure(text=M(f"{len(goods)} goods"), fg=G.DIM)

        def take_kind(*_):
            k = labels.index(win.v["kind"].get())
            if k >= len(kinds):
                t = own[labels[k][2:]]
                win.v["vnum"].set(str(t["vnum"]))
                win.v["dialog"].set("" if t.get("dialog") is None else str(t["dialog"]))
            fill()

        def go():
            nums = [self._num(win, k) for k in ("map", "x", "y", "vnum")]
            if None in nums:
                return None
            m, x, y, vnum = nums
            c = self.world_cells(m)
            spot = servertools.walkable_near(c, x, y) if c and 0 <= x < c.w and 0 <= y < c.h else None
            if spot is None:
                win.out.configure(text=T("There is no walkable cell near that place."), fg=G.RED)
                return None
            if str(vnum) not in self.dat_file(self.kind_file("monster"))[1].index:
                return self._missing("monster", vnum, win)
            t = win.v["dialog"].get().strip()
            w = world.load(self.world_path())
            n = world.npc(m, *spot, vnum, dialog=int(t) if t.isdigit() else None)
            world.set_shop(n, st["goods"])
            w["npcs"].append(n)
            self._world_saved(w, M(f"{self._mname(vnum)} stands on map {m} at {spot[0]}, {spot[1]} with {len(st['goods'])} goods"), win)
            return n

        def keep():
            w = world.load(self.world_path())
            if not w["npcs"]:
                win.out.configure(text=T("The server world has no NPCs yet."), fg=G.RED)
                return None
            from tkinter import simpledialog
            no = simpledialog.askinteger(T("Own template"), M(f"Which NPC of your world (1 to {len(w['npcs'])})?"),
                                         initialvalue=len(w["npcs"]), minvalue=1, maxvalue=len(w["npcs"]), parent=win)
            name = simpledialog.askstring(T("Own template"), T("Name of the template:"), initialvalue=self._mname(
                w["npcs"][no - 1]["vnum"]), parent=win) if no else None
            if not name:
                return None
            n = w["npcs"][no - 1]
            own[name] = {"vnum": n["vnum"], "dialog": n.get("dialog"), "shop": n.get("shop")}
            self._json_save("npc_templates.json")
            win.out.configure(text=M(f"Template “{name}” kept - open this window again to use it."), fg=G.GREEN)
            return name
        for k in ("low", "high", "cls"):
            win.v[k].trace_add("write", fill)
        win.v["kind"].trace_add("write", take_kind)
        self.button(win.bar, "Put the NPC on the map", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Take the picked goods out", lambda: (
            [st["goods"].pop(i) for i in sorted((int(s) for s in tree.selection()), reverse=True)],
            tree.delete(*tree.selection())), None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Keep an NPC as a template…", keep, None, "Small.TButton").pack(side="left", padx=8)
        fill()
        win.go, win.keep, win.goods = go, keep, st
        return win

    # ------------------------------------------------------------------ 133
    def open_zones(self):
        if not self._need_db():
            return None
        w = world.load(self.world_path())
        win = self._form("Zones of monsters", "A zone is a box on a map with a number of one monster. Change it and the monsters are "
                         "placed again; nothing else on the map moves. Zones drawn in the server world are here too.",
                         (("map", "Map", getattr(self, "mp_id", None) or 1, None), ("vnum", "Monster number", 1, None),
                          ("count", "How many", 8, None), ("box", "Box: x, y, x, y (empty = whole map)", "", None)), "860x680")
        self._map_hint(win, "map")
        self._name_hint(win, "vnum", self._mname)
        tree = self.tree(win.box, ("zone", "map", "name", "monster", "count", "box"), (50, 50, 200, 220, 60, 150), icon_col=False)
        st = {"at": None}

        def fill():
            tree.delete(*tree.get_children())
            for i, z in enumerate(w.get("zones", [])):
                have = sum(1 for m in w["monsters"] if m.get("zone") == z["id"])
                tree.insert("", "end", iid=str(z["id"]), values=(z["id"], z["map"], self._map_name(z["map"]),
                            f"{z['vnum']} {self._mname(z['vnum'])}", f"{have} / {z['count']}", ", ".join(map(str, z["box"]))),
                            tags=("odd",) if i % 2 else ())

        def read():
            nums = [self._num(win, k) for k in ("map", "vnum", "count")]
            if None in nums:
                return None
            c = self.world_cells(nums[0])
            if c is None:
                win.out.configure(text=M(f"Map {nums[0]} has no walk grid."), fg=G.RED)
                return None
            t = win.v["box"].get().replace(",", " ").split()
            try:
                box = [int(v) for v in t] if t else [0, 0, c.w - 1, c.h - 1]
                if len(box) != 4:
                    raise ValueError
            except ValueError:
                win.out.configure(text=T("Write the box as four numbers: x, y, x, y"), fg=G.RED)
                return None
            if str(nums[1]) not in self.dat_file(self.kind_file("monster"))[1].index:
                self._missing("monster", nums[1], win)
                return None
            return nums, box, c

        def zone():
            return next((z for z in w.get("zones", []) if str(z["id"]) in tree.selection()), None)

        def new():
            got = read()
            if not got:
                return None
            (m, v, n), box, c = got
            z = servertools.zone_make(w, c, m, box, v, max(1, min(500, n)), seed=len(w["monsters"]))
            have = sum(1 for x in w["monsters"] if x.get("zone") == z["id"])
            self._world_saved(w, M(f"Zone {z['id']}: {have} monsters placed"), win)
            fill()
            tree.selection_set(str(z["id"]))
            return z

        def change():
            z, got = zone(), read()
            if not z or not got:
                if not z:
                    win.out.configure(text=T("Pick a zone in the list first."), fg=G.RED)
                return None
            (m, v, n), box, c = got
            z.update(map=m, vnum=v, count=max(1, min(500, n)), box=box)
            have = servertools.zone_fill(w, z, c, seed=z["id"])
            self._world_saved(w, M(f"Zone {z['id']}: {have} monsters placed"), win)
            fill()
            tree.selection_set(str(z["id"]))
            return have

        def drop():
            z = zone()
            if not z:
                return False
            servertools.zone_drop(w, z["id"])
            self._world_saved(w, M(f"Zone {z['id']} and its monsters are gone"), win)
            fill()
            return True

        def show(*_):
            z = zone()
            if z and st["at"] != z["id"]:
                st["at"] = z["id"]
                for k in ("map", "vnum", "count"):
                    win.v[k].set(str(z[k]))
                win.v["box"].set(", ".join(map(str, z["box"])))
        tree.bind("<<TreeviewSelect>>", show)
        self.button(win.bar, "New zone", new, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Change the picked zone", change, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Delete with its monsters", drop, None, "Small.TButton").pack(side="left")
        fill()
        win.new, win.change, win.drop, win.tree = new, change, drop, tree
        return win

    # ------------------------------------------------------------------ 86
    def open_quest_giver(self):
        if not self._need_db():
            return None
        w = world.load(self.world_path())
        npcs = [f"{i + 1}  {self._mname(n['vnum'])}  ({T('map')} {n['map']})" for i, n in enumerate(w["npcs"])]
        if not npcs:
            messagebox.showinfo("Server world", "The server world has no NPCs yet. Put one there first: Tools → Server → NPC from a "
                                "template.")
            return None
        win = self._form("Quest from an NPC", "The NPC gets a button in its dialog that hands out the quest. An NPC without a dialog "
                         "gets a new one with your words; all languages get this text, translate it on the NPC dialogs page.",
                         (("quest", "Quest number", self._picked("quest"), None), ("npc", "NPC", npcs[0], npcs),
                          ("button", "Text of the button", T("I will help you."), None),
                          ("hello", "What the NPC says (only for a new dialog)", T("I need your help!"), None)), "820x460")

        def title(v):
            try:
                return self._quest_words(v)["title"]
            except KeyError:
                return ""
        self._name_hint(win, "quest", title)

        def go():
            q = self._num(win, "quest")
            if q is None:
                return None
            if str(q) not in self.dat_file(self.kind_file("quest"))[1].index:
                return self._missing("quest", q, win)
            n = w["npcs"][npcs.index(win.v["npc"].get())]
            _, talk = self.talk_file()
            label, hello = win.v["button"].get().strip() or "OK", win.v["hello"].get().strip() or "..."
            path, talk = self.talk_file()
            has = n.get("dialog") is not None and any(d[0] == n["dialog"] for d in talk.dialogs())
            if has:
                key = self._talk_text(label)
                try:
                    if not servertools.add_quest_button(talk, n["dialog"], q, key):
                        win.out.configure(text=T("This dialog hands out that quest already."), fg=G.DIM)
                        return n["dialog"]
                except ValueError as ex:
                    messagebox.showerror("NPC dialogs", str(ex), parent=win)
                    return None
                self.mark_dirty(path, f"dialog {n['dialog']}")
            else:
                from . import questtools
                name = self._mname(n["vnum"]) or "NPC"
                n["dialog"] = self.make_dialog(questtools.parse_dialog(
                    f"{name}\n[0]\n{hello}\n> {label} = run {servertools.TAKE_QUEST} {q}\n> {T('Goodbye')} = end\n"))
                self._world_saved(w, "")
            win.out.configure(text=M(f"Quest {q} is given by {self._mname(n['vnum'])}, dialog {n['dialog']}. Press Save to write the "
                                     f"files."), fg=G.GREEN)
            return n["dialog"]
        self.button(win.bar, "Give the quest to this NPC", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win

    def _talk_text(self, text: str) -> str:
        """A new text of the NPC dialogs in every language. Returns its key."""
        from . import datedit
        lfs = [x for x in ((lc, *self.lang_file(lc, "npctalk")) for lc, _ in G.LANGS) if x[2] is not None]
        key = f"zts{max((x[2].next_key() for x in lfs), default=1)}e"
        for _lc, lp, lf in lfs:
            try:
                lf.set(key, text)
            except UnicodeEncodeError:
                lf.set(key, datedit.plain(text, lf.encoding))
            self.mark_dirty(lp, "text of a dialog")
        return key

    # ------------------------------------------------------------------ 139
    def open_saving(self):
        if not self._need_db():
            return None
        w = self._need_world()
        if not w:
            return None
        items = self._all_shown("item")
        y = itemtools.map_yield(self._all_shown("monster"), w, lambda i: items.get(str(i), {}).get("price", 0))
        rows = [(r["level"], self._map_name(r["map"]) if r["map"] is not None else "-", f"{r['gold']:,.0f}", f"{r['cost']:,}",
                 f"{r['hours']:.1f}" if r["hours"] is not None else "-") for r in servertools.saving(items, y)]
        return self._list_window("How long players save for equipment", "For every ten levels: what a good player earns in an hour on "
                                 "the best map (15 % of the most possible, drops at their shop price) and the usual price of a "
                                 "weapon, armour, hat, gloves and boots of that level. Big jumps in the last column are places "
                                 "where the economy of the server needs a look. Rates of the server are not counted.",
                                 ("level", "best map", "gold per hour", "price of a set", "hours"), (60, 260, 130, 130, 80), rows)

    # ------------------------------------------------------------------ 129
    def export_server_all(self, out: str | None = None):
        if not self._need_saved():
            return None
        out = out or filedialog.askdirectory(title=T("Empty folder for the server files"))
        if not out:
            return None
        lang, data, wpath = self.db_lang or "uk", self.game_dir.get(), self.world_path()

        def work():
            res = modpack.server_export(data, os.path.join(out, "parser"), lang)
            w = world.load(wpath) if os.path.isfile(wpath) else None
            if w:
                with open(os.path.join(out, "world.sql"), "w", encoding="utf-8") as f:
                    f.write(world.to_sql(w))
                world.save(os.path.join(out, "world.json"), w)
                res.update({k: len(w[k]) for k in ("portals", "monsters", "npcs", "recipes")})
            with open(os.path.join(out, "README.txt"), "w", encoding="utf-8") as f:
                f.write(SERVER_README)
            return res, out
        self.busy(True, "Writing everything for the server…")
        self.run_bg("server_all", work)
        return out

    def _done_server_all(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Export", str(err))
            return
        self.server_all_result = result
        res, out = result
        self.status.set(M(f"Everything for the server is in {out}") + ":  " + ", ".join(f"{T(k)} {v}" for k, v in res.items()))


SERVER_README = """Everything your server needs from the client, made by NosTale File Tools
(https://github.com/Radivv/nostale-file-tools).

parser/      the decoded data files, texts and map grids, laid out the way the parser of NosCore reads them:
             start its parser and give it this folder. gamedata.json holds the same numbers for your own scripts.
world.sql    your server world: portals, monsters, NPCs, shops, recipes, boxes and map music. Run it AFTER the parser,
             on a copy of the database first. Table and column names follow NosCore.
world.json   the same world for NosTale File Tools.

The files in parser/ come from the game client. Keep them for your own server and do not publish them.
"""
