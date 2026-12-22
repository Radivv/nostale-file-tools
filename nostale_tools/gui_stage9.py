"""A whole event in one go, the last change again on other records, and the ranking page of a server. App inherits Stage9Mixin."""
from __future__ import annotations

import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import datedit, gameedit, gamedata, i18n, ranking, serverkit, servertools, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
# name: (coin, title, colour of the title, how far the coin's colours are turned)
EVENTS = {"Christmas": ("Christmas star", "Friend of Santa", (255, 80, 80), -35), "Halloween": ("Pumpkin coin", "Terror of the night", (255, 140, 0), -20),
          "Easter": ("Easter egg coin", "Egg hunter", (170, 230, 120), 60), "Summer": ("Summer shell", "Child of the sun", (255, 221, 80), 150),
          "Birthday of the server": ("Birthday token", "Veteran", (120, 200, 255), -90)}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Stage9Mixin:
    PARTY_TOOLS = [("A whole event in one go: coin, drops, exchange, title…", "open_event_pack")]
    AGAIN_TOOLS = [("My last change on other records too…", "open_repeat")]
    RANK_TOOLS = [("Ranking page of my server…", "open_ranking")]

    # ------------------------------------------------------------------ 249: a whole event
    def event_pack_make(self, d: dict) -> dict:
        """d: name, coin (name), like (item the coin is made from), hue, low, high (levels of monsters), chance (%), maps (set or None), npc (map, x, y, monster number) or None, goods [(item, amount, coins)],
        title (name) or "", title_price, color, start (datetime), days. Returns what was made, so that it can be taken out again."""
        made = {"name": d["name"], "coin": None, "title": None, "drops": [], "npc": None, "event": None}
        spot = None
        if d.get("npc"):
            m, x, y, look = d["npc"]
            c = self.world_cells(m)
            spot = servertools.walkable_near(c, x, y) if c and 0 <= x < c.w and 0 <= y < c.h else None
            if spot is None:
                raise ValueError(T("There is no walkable cell near that place."))
        path, items = self.dat_file(self.kind_file("item"))
        coin = self._next_free("item")
        snap = self.snap_record("item", coin)
        self.copy_record("item", d["like"], coin, rename=lambda _lc, _old: d["coin"])
        icon = self.sp_icon(gamedata.num(items.record(d["like"]), "INDEX", 6), (d.get("hue") or 0, 1.0, 1.0)) if d.get("hue") else None
        if icon:
            items.set(coin, "INDEX", 6, icon)
        self.item_about(coin, T("A coin of an event:") + f" {d['name']}")
        self.mark_dirty(path, f"coin of the event {d['name']}")
        self.push_undo(snap)
        made["coin"] = coin
        new = [coin]
        if d.get("title") and self.titles():
            made["title"] = self.title_make(self.titles()[0], d["title"], d["title"], d["color"], [])
        path, mons = self.dat_file(self.kind_file("monster"))
        shown = self._all_shown("monster")
        for v, mo in shown.items():
            if d["low"] <= int(mo.get("level") or 0) <= d["high"] and int(mo.get("hp") or 0) > 0 and (d.get("maps") is None or int(v) in d["maps"]):
                drops = gameedit.get_drops(mons, v)
                if drops and len(drops) < 20:                # what drops nothing at all is a chest, a tree or a figure of a story
                    gameedit.set_drops(mons, v, drops + [(coin, d["chance"], 1)])
                    made["drops"].append(int(v))
        if made["drops"]:
            self.mark_dirty(path, f"{len(made['drops'])} monsters drop {d['coin']}")
        if spot:
            w = self._world() or world.load(self.world_path())
            talk = self.exchange_dialogs()
            w["npcs"].append(world.npc(d["npc"][0], *spot, d["npc"][3], dialog=talk[0] if talk else None))
            i = made["npc"] = len(w["npcs"]) - 1
            goods = list(d["goods"]) + ([(made["title"], 1, d["title_price"])] if made["title"] else [])
            for item, n, price in goods:
                w["recipes"].append({**world.recipe(item, n, [(coin, price)], i), "exchange": True})
            made["spot"] = [d["npc"][0], *spot, d["npc"][3]]
            self._m3_world_put(w) if getattr(self, "mp_scene", None) else self._m3_world_save(w)
        if d.get("start"):
            book = self._json("events.json").setdefault("events", [])
            made["event"] = {"name": d["name"], "kind": "other", "start": f"{d['start']:%Y-%m-%d %H:%M}", "minutes": max(1, int(d["days"] * 1440)), "repeat": "once", "days": [],
                             "text": M(f"Collect: {d['coin']}")}
            book.append(made["event"])
            self._json_save("events.json")
        self.refresh_records("monster", made["drops"])
        self.refresh_records("item", new)
        self._json("eventpacks.json").setdefault("list", []).append(made)
        self._json_save("eventpacks.json")
        return made

    def event_pack_out(self, made: dict) -> int:
        """The event is over: monsters stop dropping the coin, the NPC goes, the calendar forgets it. Coin and title stay, players own them."""
        path, mons = self.dat_file(self.kind_file("monster"))
        n = 0
        for v in made["drops"]:
            if str(v) in mons.index:
                old = gameedit.get_drops(mons, v)
                new = [x for x in old if x[0] != made["coin"]]
                if new != old:
                    gameedit.set_drops(mons, v, new)
                    n += 1
        if n:
            self.mark_dirty(path, f"event {made['name']} is over")
            self.refresh_records("monster", made["drops"])
        w = self._world()
        if w and made.get("spot"):
            i = next((i for i, x in enumerate(w["npcs"]) if [x["map"], x["x"], x["y"], x["vnum"]] == made["spot"]), None)
            if i is not None:
                w["recipes"] = [r for r in w["recipes"] if r.get("npc") != i]
                world.take_out(w, "npcs", i)
                self._m3_world_save(w)
        book = self._json("events.json").setdefault("events", [])
        if made.get("event") in book:
            book.remove(made["event"])
            self._json_save("events.json")
        packs = self._json("eventpacks.json").get("list", [])
        if made in packs:
            packs.remove(made)
            self._json_save("eventpacks.json")
        return n

    def open_event_pack(self):
        if not self._need_db():
            return None
        kinds = {T(k): k for k in EVENTS}
        win = self._form("A whole event in one go", "Makes a coin of its own, lets monsters of the chosen levels drop it, puts an NPC on a map who swaps coins for things, adds a title in the colour of the "
                         "event and writes it into the calendar. When the event is over, one click takes it out again; coins and titles stay with the players.",
                         (("kind", "Event", list(kinds)[0], list(kinds)), ("coin", "Name of the coin", "", None), ("like", "The coin is made from item", self._picked("item", "2481"), None),
                          ("levels", "Monsters of the levels", "1-99", None), ("chance", "Chance of a coin in %", "5", None), ("npc", "NPC stands on: map, x, y", "1, 80, 110", None),
                          ("look", "The NPC looks like number", 300, None), ("title", "Title (empty = none)", "", None), ("price", "The title costs coins", 200, None),
                          ("start", "Starts (2026-12-24 18:30)", "", None), ("days", "Lasts days", 14, None)), "900x790")
        self._name_hint(win, "like", self._iname)
        self._name_hint(win, "look", self._mname)
        tk.Label(win.box, text=T("What else can be had for coins - one per line:  item  amount = coins"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w")
        goods = tk.Text(win.box, height=5, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 10), highlightthickness=0)
        goods.pack(fill="both", expand=True, pady=(2, 0))

        def kind(*_):
            coin, title, _c, _h = EVENTS[kinds[win.v["kind"].get()]]
            win.v["coin"].set(T(coin))
            win.v["title"].set(T(title) if self.titles() else "")

        def read() -> dict:
            k = kinds[win.v["kind"].get()]
            lv = [int(x) for x in re.findall(r"\d+", win.v["levels"].get())]
            at = [int(x) for x in re.findall(r"\d+", win.v["npc"].get())]
            rows = []
            for line in goods.get("1.0", "end").splitlines():
                if line.strip():
                    q = re.fullmatch(r"\s*(\d+)(?:\s+(\d+))?\s*=\s*(\d+)\s*", line)
                    if not q:
                        raise ValueError(M(f"This line cannot be read: {line.strip()}"))
                    rows.append((int(q[1]), int(q[2] or 1), int(q[3])))
            _, dat = self.dat_file(self.kind_file("item"))
            for v in [win.v["like"].get().strip()] + [str(r[0]) for r in rows]:
                if v not in dat.index:
                    raise ValueError(M(f"Item {v} does not exist."))
            try:
                from . import events
                chance = float(win.v["chance"].get().replace(",", "."))
                out = {"name": win.v["kind"].get(), "coin": win.v["coin"].get().strip(), "like": int(win.v["like"].get()), "hue": EVENTS[k][3], "low": lv[0], "high": lv[-1], "chance": min(100.0, max(.001, chance)),
                       "npc": (*at[:3], int(win.v["look"].get())) if len(at) > 2 else None, "goods": rows, "title": win.v["title"].get().strip(), "title_price": max(1, int(win.v["price"].get())),
                       "color": EVENTS[k][2], "start": events.parse(win.v["start"].get()) if win.v["start"].get().strip() else None, "days": float(win.v["days"].get() or 1)}
            except (IndexError, ValueError):
                raise ValueError(T("Check the numbers in the form.")) from None
            if not out["coin"]:
                raise ValueError(T("Give the coin a name."))
            if out["npc"] and str(out["npc"][3]) not in self.dat_file(self.kind_file("monster"))[1].index:
                raise ValueError(T("There is no monster with that number."))
            return out

        def go():
            try:
                win.made = m = self.event_pack_make(read())
            except ValueError as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            win.out.configure(fg=G.GREEN, text=M(f"{win.v['coin'].get()} is item {m['coin']}; {len(m['drops'])} monsters drop it. Press Save to write the files.")
                              + ("  " + self.coin_dialog_hint({"dialog": (self.exchange_dialogs() or [None])[0]}) if m["npc"] is not None else ""))
            listed()
            return m

        def listed():
            packs = self._json("eventpacks.json").get("list", [])
            over["values"] = [f"{p['name']}  ·  #{p['coin']}" for p in packs]
            over.set(over["values"][-1] if packs else "")

        def end():
            packs = self._json("eventpacks.json").get("list", [])
            if over.current() < 0 or not packs:
                win.out.configure(text=T("No event is running."), fg=G.DIM)
                return None
            p = packs[over.current()]
            n = self.event_pack_out(p)
            win.out.configure(text=M(f"{p['name']} is over: {n} monsters drop no coins any more. Press Save."), fg=G.GREEN)
            listed()
            return n
        self.button(win.bar, "Make the event", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        over = ttk.Combobox(win.bar, state="readonly", width=26)
        over.pack(side="left", padx=(16, 6))
        self.button(win.bar, "This event is over", end, None, "Small.TButton").pack(side="left")
        win.v["kind"].trace_add("write", kind)
        kind()
        listed()
        win.go, win.end, win.goods, win.made = go, end, goods, None
        return win

    # ------------------------------------------------------------------ 262: the last change again
    def recent_changes(self) -> list[dict]:
        """Newest first: {kind, vnum, fields: {field: (label, old, new)}} of changes that touched numbers of an existing record."""
        out = []
        for e in reversed(getattr(self, "undo_stack", None) or []):
            if not e["before"] or not e["after"] or e["before"] == e["after"]:
                continue
            try:
                (fields, a), (_, b) = (gameedit.values(e["kind"], datedit.DatFile(e[k].encode("latin-1", "replace")), e["vnum"]) for k in ("before", "after"))
            except (KeyError, ValueError):
                continue
            diff = {f[0]: (f[1], a[f[0]], b[f[0]]) for f in fields if f[0] in a and f[0] in b and a[f[0]] != b[f[0]]}
            if diff:
                out.append({"kind": e["kind"], "vnum": e["vnum"], "fields": diff})
        return out[:40]

    def repeat_change(self, change: dict, targets: list[int], fields: list[str], percent: bool) -> list[int]:
        """The same change on other records: the same new value, or as many percent more or less."""
        path, dat = self.dat_file(self.kind_file(change["kind"]))
        done = []
        for v in targets:
            if str(v) not in dat.index or str(v) == str(change["vnum"]):
                continue
            _, now = gameedit.values(change["kind"], dat, v)
            new = {}
            for f in fields:
                _, a, b = change["fields"][f]
                if f not in now:
                    continue
                number = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b, now[f]))
                new[f] = b if not (percent and number and a) else type(now[f])(round(now[f] * b / a, 0 if isinstance(now[f], int) else 3))
            snap = self.snap_record(change["kind"], v)
            if new and self._set_values(change["kind"], v, new):
                self.push_undo(snap)
                done.append(int(v))
        self.refresh_records(change["kind"], done)
        return done

    def open_repeat(self):
        if not self._need_db():
            return None
        rows = self.recent_changes()
        if not rows:
            messagebox.showinfo("My last change on other records too", "Change the numbers of an item, monster or skill first; then come back here.")
            return None
        from .gui_edit2 import parse_numbers
        names = [f"{T(gameedit.KINDS[r['kind']]['title'])} {r['vnum']}  {self._any_name(r['kind'], r['vnum'])}" for r in rows]
        how = [T("the same new values"), T("as many percent more or less")]
        kind, picked = self._picked_records()
        win = self._form("My last change on other records too", "Pick a change you made and the records that get it as well. Percent is good for whole groups: raise the attack of one sword by a fifth, "
                         "and the others grow by a fifth, too.",
                         (("what", "Change", names[0], names), ("to", "On the numbers (4, 5, 10-12)", ", ".join(map(str, picked)) if kind == rows[0]["kind"] and len(picked) > 1 else "", None),
                          ("how", "How", how[0], how)), "820x560")
        lb = tk.Listbox(win.box, bg=G.FIELD, fg=G.TEXT, selectbackground=G.ACCENT, selectforeground="#111", bd=0, highlightthickness=0, font=(G.UI, 10), selectmode="multiple", activestyle="none", exportselection=False)
        lb.pack(fill="both", expand=True)

        def change():
            return rows[names.index(win.v["what"].get())]

        def fill(*_):
            lb.delete(0, "end")
            for f, (label, a, b) in change()["fields"].items():
                lb.insert("end", f"{T(label)}:   {a}  →  {b}")
            lb.selection_set(0, "end")

        def go():
            c = change()
            fields = [f for i, f in enumerate(c["fields"]) if i in lb.curselection()]
            targets = parse_numbers(win.v["to"].get())
            done = self.repeat_change(c, targets, fields, win.v["how"].get() == how[1]) if fields and targets else []
            win.out.configure(text=M(f"{len(done)} records changed"), fg=G.GREEN if done else G.RED)
            return done
        win.v["what"].trace_add("write", fill)
        self.button(win.bar, "Do it", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.go, win.lb, win.rows, win.how = go, lb, rows, how
        return win

    # ------------------------------------------------------------------ 247, 248: ranking
    def open_ranking(self):
        s = self.settings()
        win = self._form("Ranking page of my server", "A page with the best players, the families, the arena and how many players are on which map. The database writes it itself every few minutes; "
                         "put ranking.html on your website or send it to your players. Accounts of game masters are left out. Made for a NosCore server on this computer.",
                         (("title", "Title of the page", s.get("rank_title") or T("Ranking"), None), ("top", "How many rows", 100, None), ("minutes", "Fresh every … minutes", 5, None),
                          ("places", "Show on which maps players are", True, bool)), "760x420")

        def go(folder=None):
            folder = folder or filedialog.askdirectory(title=T("Folder for the page"), initialdir=s.get("server_folder") or None, parent=win)
            if not folder:
                return None
            top, minutes = self._num(win, "top", 100), self._num(win, "minutes", 5)
            if top is None or minutes is None:
                return None
            s["rank_title"] = title = win.v["title"].get().strip() or T("Ranking")
            self.settings_save()
            maps = {}
            for r in self.db.get("maps", ([], []))[1] if self.db else ():
                if str(r[0]).isdigit() and str(r[1]).isdigit():
                    maps |= {m: r[2] for m in range(int(r[0]), min(int(r[1]), int(r[0]) + 300) + 1)}
            made = ranking.write(folder, ranking.to_sql(title, T, i18n.LANG, maps, win.v["places"].get(), top), ranking.command(serverkit.psql() or "psql", minutes))
            win.out.configure(text=T("Done. Start ranking.cmd in that folder and leave its window open; the page is ranking.html beside it."), fg=G.GREEN)
            return made
        self.button(win.bar, "Write the files…", go, "export", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.go = go
        return win
