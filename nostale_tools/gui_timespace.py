"""Own time-spaces, own titles, things for coins and where fish bite. App inherits TimeSpaceMixin."""
from __future__ import annotations

import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import datedit, effects, gameedit, gamedata, i18n, timespace, world, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
TITLE = 7                                                    # the kind of item (second number of INDEX) a title is
PRODUCTION = 14                                              # what a dialog runs to open the crafting or exchange window
OPENS = (("free", "always open"), ("kill", "when its monsters are dead"), ("lever", "when the lever is pulled"))
CELL = 36


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class TimeSpaceMixin:
    TS_TOOLS = [("Own time-space, room by room (server)…", "open_time_space")]
    TITLE_TOOLS = [("Own title for players…", "open_title_maker"), ("Where every fish bites…", "open_fish_list")]
    COIN_TOOLS = [("Things for coins (exchange at an NPC, server)…", "open_coin_shop")]

    # ------------------------------------------------------------------ 216: time-spaces
    def open_time_space(self):
        if not self._need_db():
            return None
        store = self._json("timespaces.json")
        mine = store.setdefault("list", [])
        if not mine:
            mine.append(timespace.new())
        win = self.tool_window("Own time-space", "1180x780")
        tk.Label(win, text=T("Own time-space"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Click an empty square to put a room there and a room to change it. Click the line between two rooms to open or close the way. "
                             "The result is a script for the folder “instances” of a NosCore server and the stone that leads in."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=self.z(1140), justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=10)
        out = tk.Label(win, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left", wraplength=self.z(1140))
        out.pack(side="bottom", fill="x", padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        size = self.z(CELL)
        left = tk.Frame(body, bg=G.BG)
        left.pack(side="left", fill="y")
        cv = tk.Canvas(left, bg=G.PANEL, highlightthickness=0, width=size * timespace.SIZE + 2, height=size * timespace.SIZE + 2)
        cv.pack(anchor="n")
        prize = self.card(left)
        prize.pack(fill="both", expand=True, pady=(8, 0))
        side = tk.Frame(body, bg=G.BG)
        side.pack(side="left", fill="both", expand=True, padx=(12, 0))
        st = {"ts": mine[0], "room": None, "job": None, "pics": {}, "cells": {}, "load": False}
        v, rv = {}, {}

        def cells_of(m):
            if m not in st["cells"]:
                st["cells"][m] = self.world_cells(m)
            return st["cells"][m]

        def entry(box, words, key, vs, row, col, width=8, choices=None):
            tk.Label(box, text=T(words), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=row, column=col, sticky="w", padx=(10, 4), pady=3)
            vs[key] = tk.StringVar()
            w = ttk.Combobox(box, textvariable=vs[key], values=choices, state="readonly", width=width) if choices else ttk.Entry(box, textvariable=vs[key], width=width)
            w.grid(row=row, column=col + 1, sticky="w", pady=3)
            return w
        top = self.card(side)
        top.pack(fill="x")
        entry(top, "Name", "title", v, 0, 0, 24)
        entry(top, "Number", "id", v, 0, 2)
        entry(top, "From level", "level_min", v, 1, 0)
        entry(top, "To level", "level_max", v, 1, 2)
        entry(top, "Lives", "lives", v, 2, 0)
        entry(top, "Minutes", "minutes", v, 2, 2)
        entry(top, "The stone stands on map", "map", v, 3, 0)
        entry(top, "at x, y", "xy", v, 3, 2)
        entry(top, "Gold for each kill", "gold", v, 4, 0)
        entry(top, "Reputation", "reputation", v, 4, 2)
        for k, (key, words) in enumerate((("needs", "Needed to enter (item amount, …)"), ("rewards", "Everybody gets"), ("draws", "One of these is drawn"), ("specials", "Special prize"))):
            entry(prize, words, key, v, k * 2, 0, 20)
            tk.Label(prize, text="", bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 8), wraplength=self.z(420), justify="left").grid(row=k * 2 + 1, column=0, columnspan=2, sticky="w", padx=10)
        names = {k: prize.grid_slaves(row=i * 2 + 1, column=0)[0] for i, k in enumerate(("needs", "rewards", "draws", "specials"))}
        low = self.card(side)
        low.pack(fill="both", expand=True, pady=(8, 0))
        head = tk.Label(low, text="", bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 10, "bold"))
        head.grid(row=0, column=0, columnspan=4, sticky="w", padx=10, pady=(6, 2))
        entry(low, "Map of the room", "map", rv, 1, 0)
        entry(low, "Its doors are", "opens", rv, 3, 0, 30, [T(w) for _, w in OPENS]).grid(columnspan=3)
        entry(low, "Seconds added when done", "time", rv, 1, 2)
        entry(low, "Dialog on entering (number)", "dialog", rv, 2, 0)
        entry(low, "Lever at x, y (empty = middle)", "lever", rv, 2, 2)
        texts = {}
        for c, (key, words) in enumerate((("monsters", "Monsters: number amount, or number amount x y"), ("more", "Second group, when the first is almost dead"))):
            tk.Label(low, text=T(words), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(270), justify="left").grid(row=4, column=c * 2, columnspan=2, sticky="w", padx=10)
            t = texts[key] = tk.Text(low, width=30, height=8, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 9), undo=True)
            t.grid(row=5, column=c * 2, columnspan=2, sticky="we", padx=10, pady=(2, 4))
        who = tk.Label(low, text="", bg=G.PANEL, fg=G.DIM, font=(G.UI, 8), wraplength=self.z(560), justify="left")
        who.grid(row=6, column=0, columnspan=4, sticky="w", padx=10)
        rowb = tk.Frame(low, bg=G.PANEL)
        rowb.grid(row=7, column=0, columnspan=4, sticky="w", padx=10, pady=6)

        def picture(m):
            if m not in st["pics"]:
                c = cells_of(m)
                st["pics"][m] = None
                if c:
                    px = b"".join(b"\x3a\x40\x4c\xff" if b & 1 else b"\x8f\xb5\x74\xff" for b in c.cells[:c.w * c.h])
                    st["pics"][m] = self.photo(size - 12, size - 12, zlibnos.resize(c.w, c.h, px, size - 12, size - 12), size)
            return st["pics"][m]

        def draw():
            ts = st["ts"]
            cv.delete("all")
            for y in range(timespace.SIZE):
                for x in range(timespace.SIZE):
                    cv.create_rectangle(x * size + 1, y * size + 1, (x + 1) * size, (y + 1) * size, outline=G.LINE, fill=G.PANEL)
            ok = timespace.reach(ts)
            for i, r in enumerate(ts["rooms"]):
                x, y = r["x"] * size, r["y"] * size
                p = picture(r["map"])
                color = G.ACCENT if i == st["room"] else G.TEXT if i in ok else G.RED
                cv.create_rectangle(x + 5, y + 5, x + size - 4, y + size - 4, outline=color, width=2, fill=G.FIELD)
                if p:
                    cv.create_image(x + size // 2 + 1, y + size // 2 + 1, image=p)
                tag = f"{i + 1}" + (" ▶" if i == ts["start"] else "") + (" ⚑" if i == ts["exit"] else "")
                cv.create_text(x + 9, y + 8, text=tag, anchor="nw", fill=G.BG if p else G.TEXT, font=(G.UI, 8, "bold"))
                n = sum(max(1, m["count"]) for m in r["monsters"] + r["more"])
                if n or r["opens"] == "lever":
                    cv.create_text(x + size - 8, y + size - 7, text=(f"{n}" if n else "") + ("⎇" if r["opens"] == "lever" else ""), anchor="se", fill=G.RED, font=(G.UI, 8, "bold"))
            for i, a in enumerate(ts["rooms"]):
                for j in range(i + 1, len(ts["rooms"])):
                    s = timespace.side(a, ts["rooms"][j])
                    if s:
                        dx, dy = timespace.SIDES[s]
                        x, y = a["x"] * size + size / 2 + dx * size / 2, a["y"] * size + size / 2 + dy * size / 2
                        on = [i, j] in ts["doors"]
                        cv.create_rectangle(x - (6 if dx else 10), y - (6 if dy else 10), x + (6 if dx else 10), y + (6 if dy else 10), outline=G.LINE, fill=G.GREEN if on else G.PANEL)
            check()

        def check():
            ts = st["ts"]
            bad = timespace.problems(ts, cells_of, self.dat_file(self.kind_file("monster"))[1].index, self.dat_file(self.kind_file("item"))[1].index)
            win.bad = bad
            out.configure(text="   ·   ".join(T(w).format(*a) for w, a in bad[:6]) if bad else T("Everything fits. Save the script for the server."), fg=G.DIM if bad else G.GREEN)

        def pairs(text, name=None):
            rows = []
            for part in re.split(r"[,;\n]", text):
                q = part.split()
                if q and q[0].isdigit():
                    rows.append((int(q[0]), int(q[1]) if len(q) > 1 and q[1].isdigit() else 1))
            return rows

        def group(text):
            rows = []
            for line in text.splitlines():
                q = [int(w) for w in re.findall(r"\d+", line)]
                if q:
                    rows.append({"vnum": q[0], "count": max(1, q[1] if len(q) > 1 else 1), "x": q[2] if len(q) > 3 else None, "y": q[3] if len(q) > 3 else None})
            return rows

        def number(var, default=0, real=False):
            t = var.get().strip().replace(",", ".")
            try:
                return float(t) if real else int(float(t))
            except ValueError:
                return default

        def two(var):
            q = re.findall(r"\d+", var.get())
            return [int(q[0]), int(q[1])] if len(q) > 1 else None

        def take(*_):
            """Everything typed into the fields."""
            if st["load"]:
                return
            ts = st["ts"]
            ts["title"] = v["title"].get()
            for k in ("id", "level_min", "level_max", "lives", "map", "reputation"):
                ts[k] = number(v[k], ts[k])
            ts["minutes"], ts["gold"] = number(v["minutes"], 0, True), number(v["gold"], 0, True)
            ts["x"], ts["y"] = two(v["xy"]) or (0, 0)
            for k in ("needs", "rewards", "draws", "specials"):
                ts[k] = pairs(v[k].get())
                names[k].configure(text=", ".join(self._iname(n) for n, _ in ts[k][:5]))
            if st["room"] is not None:
                r = ts["rooms"][st["room"]]
                r["map"], r["time"], r["dialog"], r["lever"] = number(rv["map"], r["map"]), number(rv["time"]), number(rv["dialog"]), two(rv["lever"])
                r["opens"] = next((k for k, w in OPENS if T(w) == rv["opens"].get()), "free")
                for k in texts:
                    r[k] = group(texts[k].get("1.0", "end"))
                who.configure(text=", ".join(f"{m['count']} × {self._mname(m['vnum'])}" for m in r["monsters"] + r["more"]))
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(200, draw)
            self._json_save("timespaces.json")

        def show():
            st["load"] = True
            ts = st["ts"]
            for k in v:
                v[k].set(f"{ts['x']}, {ts['y']}" if k == "xy" else ", ".join(f"{a} {b}" for a, b in ts[k]) if isinstance(ts[k], list) else f"{ts[k]:g}" if isinstance(ts[k], float) else str(ts[k]))
            for k in names:
                names[k].configure(text=", ".join(self._iname(n) for n, _ in ts[k][:5]))
            i = st["room"]
            r = ts["rooms"][i] if i is not None else None
            head.configure(text=M(f"Room {i + 1}") + f"  ·  {self._map_name(r['map']) or ''}" if r else T("Click a room or an empty square."))
            for k in ("map", "time", "dialog"):
                rv[k].set(str(r[k]) if r else "")
            rv["lever"].set(", ".join(map(str, r["lever"])) if r and r["lever"] else "")
            rv["opens"].set(T(dict(OPENS)[r["opens"]]) if r else "")
            for k, t in texts.items():
                t.delete("1.0", "end")
                if r:
                    t.insert("1.0", "\n".join(f"{m['vnum']} {m['count']}" + ("" if m["x"] is None else f" {m['x']} {m['y']}") for m in r[k]))
            who.configure(text=", ".join(f"{m['count']} × {self._mname(m['vnum'])}" for m in r["monsters"] + r["more"]) if r else "")
            st["load"] = False
            draw()

        def click(x, y):
            """A click on the grid, in squares with fractions."""
            ts, rooms = st["ts"], st["ts"]["rooms"]
            i, fx, fy = timespace.room_at(ts, int(x), int(y)), x % 1, y % 1
            for (dx, dy), near in (((1, 0), fx > .78), ((-1, 0), fx < .22), ((0, 1), fy > .78), ((0, -1), fy < .22)):
                j = timespace.room_at(ts, int(x) + dx, int(y) + dy)
                if near and i is not None and j is not None and .2 < (fy if dx else fx) < .8:
                    timespace.door(ts, i, j)
                    self._json_save("timespaces.json")
                    draw()
                    return
            if i is None and 0 <= x < timespace.SIZE and 0 <= y < timespace.SIZE:
                last = st["room"] if st["room"] is not None else len(rooms) - 1 if rooms else None
                rooms.append(timespace.room(rooms[last]["map"] if last is not None else 4100, int(x), int(y)))
                i = len(rooms) - 1
                if last is not None and not timespace.door(ts, last, i):
                    near = next((k for k, r in enumerate(rooms) if timespace.side(r, rooms[i])), None)
                    if near is not None:
                        timespace.door(ts, near, i)
                self._json_save("timespaces.json")
            st["room"] = i
            show()

        def first():
            if st["room"] is not None:
                st["ts"]["start"] = st["room"]
                take()

        def last():
            if st["room"] is not None:
                st["ts"]["exit"] = None if st["ts"]["exit"] == st["room"] else st["room"]
                take()

        def drop():
            if st["room"] is not None:
                timespace.remove(st["ts"], st["room"])
                st["room"] = None
                self._json_save("timespaces.json")
                show()

        def another():
            mine.append(timespace.new(max(t["id"] for t in mine) + 1))
            st["ts"], st["room"] = mine[-1], None
            listed()
            show()

        def away():
            if len(mine) > 1 or mine[0]["rooms"]:
                if messagebox.askyesno("Own time-space", "Delete this time-space?", parent=win):
                    mine.remove(st["ts"])
                    if not mine:
                        mine.append(timespace.new())
                    st["ts"], st["room"] = mine[0], None
                    self._json_save("timespaces.json")
                    listed()
                    show()

        def listed():
            pick["values"] = [f"{t['id']}  {t['title']}" for t in mine]
            pick.current(mine.index(st["ts"]))

        def chosen(_e=None):
            st["ts"], st["room"] = mine[pick.current()], None
            listed()
            show()

        def save(folder=None):
            """The script and the stone into a folder. -> their paths"""
            check()
            if win.bad:
                messagebox.showinfo("Own time-space", T("First put this right:") + "\n\n" + "\n".join(T(w).format(*a) for w, a in win.bad), parent=win)
                return None
            folder = folder or filedialog.askdirectory(title=T("Folder “instances” of the server"), parent=win)
            if not folder:
                return None
            ts, made = st["ts"], []
            for name, text in ((timespace.script_name(ts) + ".csx", timespace.to_csx(ts, cells_of)), (timespace.script_name(ts) + ".sql", timespace.to_sql(ts))):
                made.append(os.path.join(folder, name))
                with open(made[-1], "w", encoding="utf-8", newline="\n") as f:
                    f.write(text)
            out.configure(text=M(f"Saved {os.path.basename(made[0])} and {os.path.basename(made[1])}. Run the second one on the database, then restart the server."), fg=G.GREEN)
            return made
        cv.bind("<Button-1>", lambda e: click(max(0, e.x) / size, max(0, e.y) / size))
        for x in list(v.values()) + list(rv.values()):
            x.trace_add("write", take)
        for t in texts.values():
            t.bind("<KeyRelease>", take)
        self.button(rowb, "Players start here", first, None, "Small.TButton").pack(side="left")
        self.button(rowb, "The way out is here", last, None, "Small.TButton").pack(side="left", padx=6)
        self.button(rowb, "Remove the room", drop, None, "Small.TButton").pack(side="left")
        pick = ttk.Combobox(bar, state="readonly", width=30)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        pick.pack(side="left", padx=8)
        pick.bind("<<ComboboxSelected>>", chosen)
        self.button(bar, "New time-space", another, None, "Small.TButton").pack(side="left")
        self.button(bar, "Delete", away, None, "Small.TButton").pack(side="left", padx=6)
        self.button(bar, "Save the script for the server…", save, "export", "Accent.TButton").pack(side="right")
        listed()
        show()
        win.st, win.v, win.rv, win.texts, win.click, win.save, win.first, win.last, win.drop, win.take, win.another = st, v, rv, texts, click, save, first, last, drop, take, another
        return win

    # ------------------------------------------------------------------ 225: titles
    def titles(self) -> list[int]:
        _, dat = self.dat_file(self.kind_file("item"))
        return [int(v) for v in dat.vnums() if gamedata.num(dat.record(v), "INDEX", 3) == TITLE and int(v) > 9000]

    def title_color(self, v: int) -> tuple[int, int, int]:
        rec = self.dat_file(self.kind_file("item"))[1].record(v)
        return tuple(max(0, min(255, gamedata.num(rec, "DATA", c))) for c in (2, 4, 5))

    def title_make(self, like: int, name: str, about: str, color: tuple, bonuses: list[tuple[int, int, int]]) -> int:
        """A new title. bonuses: (type, variant, number as the file keeps it), three at most."""
        path, dat = self.dat_file(self.kind_file("item"))
        used = set(map(int, dat.vnums()))
        new = self.team_ranges() and self._next_free("item") or next((n for n in range(max(t for t in self.titles() if t < 32000) + 1, 32000) if n not in used), None) or self._next_free("item")
        snap = self.snap_record("item", new)
        self.copy_record("item", like, new, rename=lambda _lc, _old: name)
        for c, x in zip((2, 4, 5), color):
            dat.set(new, "DATA", c, int(x))
        rows = effects.read(dat, "item", new)
        for i, row in enumerate(rows):
            t, var, a = bonuses[i] if i < len(bonuses) else (0, 0, 0)
            effects.write(dat, row, [t, a, 0, var, 0])
        self.item_about(new, about)
        self.mark_dirty(path, f"new title {new}")
        self.push_undo(snap)
        self.refresh_records("item", [new])
        return new

    def item_about(self, item: int, about: str) -> None:
        """The description of an item, the same in every language of the client."""
        _, key = gameedit.text_keys("item", self.dat_file(self.kind_file("item"))[1].record(item))
        for lc, _ in G.LANGS if key.startswith("zts") else ():
            lp, lf = self.lang_file(lc, "Item")
            if lf is not None:
                try:
                    lf.set(key, about)
                except UnicodeEncodeError:
                    lf.set(key, datedit.plain(about, lf.encoding))
                self.mark_dirty(lp, f"description of {item}")

    def open_title_maker(self):
        if not self._need_db():
            return None
        have = self.titles()
        if not have:
            messagebox.showinfo("Own title for players", "This game has no titles to start from.")
            return None
        _, dat = self.dat_file(self.kind_file("item"))
        nm = self.effect_names()
        labels = [f"{self._iname(t)}  #{t}" for t in have]
        choice = {}
        for t in have:                                       # bonuses that titles of the game really have
            for r in effects.read(dat, "item", t):
                x = dict(zip(r["names"], r["values"]))
                if not effects.is_empty(r["values"], r["names"]) and nm.meaning(x["type"], x["variant"]) in ("number", "") and x["first value"] & 3 == 0:
                    sentence = nm.template(x["type"], x["variant"], x["first value"] < 0).replace("%s", "…").replace("%%", "%")
                    if sentence:
                        choice.setdefault(sentence, (x["type"], x["variant"], -1 if x["first value"] < 0 else 1))
        words = [T("nothing")] + sorted(choice)
        win = self._form("Own title for players", "A title is an item: the player uses it once and can then show it above the name. Pick one of the game to start from, give it your own name, "
                         "colour and up to three bonuses. The colour is taken from the numbers titles of the game have; look at it in the game before you hand it out.",
                         (("like", "Made from", labels[0], labels), ("name", "Name of the title", "", None), ("about", "Description", "", None),
                          ("b1", "Bonus 1", words[0], words), ("n1", "how much", "", None), ("b2", "Bonus 2", words[0], words), ("n2", "how much", "", None),
                          ("b3", "Bonus 3", words[0], words), ("n3", "how much", "", None)), "900x720")
        for r in (3, 5, 7):                                  # sentences need room
            wide = win.hint[f"b{r // 2}"].master.grid_slaves(row=r, column=1)[0]
            wide.configure(width=60)
            wide.grid(columnspan=2)
        cv = tk.Canvas(win.box, bg="#2b3a2e", highlightthickness=0, height=self.z(120))
        cv.pack(fill="x", pady=8)
        st = {"color": self.title_color(have[0])}

        def draw(*_):
            cv.delete("all")
            w = max(cv.winfo_width(), 600)
            name = win.v["name"].get().strip() or self._iname(have[labels.index(win.v["like"].get())])
            for dx, dy, c in ((-1, 0, "#000"), (1, 0, "#000"), (0, -1, "#000"), (0, 1, "#000"), (0, 0, "#%02x%02x%02x" % st["color"])):
                cv.create_text(w / 2 + dx, self.z(42) + dy, text=f"<{name}>", fill=c, font=(G.UI, 13, "bold"))
                cv.create_text(w / 2 + dx, self.z(72) + dy, text=T("Player"), fill="#000" if c == "#000" else "#ffffff", font=(G.UI, 11, "bold"))
            cv.create_text(w / 2, self.z(104), text="  ".join(map(str, st["color"])), fill="#9fb0a2", font=(G.UI, 8))

        def start(*_):
            like = have[labels.index(win.v["like"].get())]
            st["color"] = self.title_color(like)
            for i, r in enumerate(effects.read(dat, "item", like)[:3], 1):
                x = dict(zip(r["names"], r["values"]))
                word = next((w for w, (t, va, s) in choice.items() if (t, va) == (x["type"], x["variant"]) and (x["first value"] < 0) == (s < 0)), None) if not effects.is_empty(r["values"], r["names"]) else None
                win.v[f"b{i}"].set(word or words[0])
                win.v[f"n{i}"].set(str(abs(x["first value"]) >> 2) if word else "")
            draw()

        def color(rgb=None):
            if rgb is None:
                from tkinter import colorchooser
                rgb, _ = colorchooser.askcolor(color="#%02x%02x%02x" % st["color"], title=T("Colour of the title"), parent=win)
            if rgb:
                st["color"] = tuple(int(c) for c in rgb)
                draw()

        def go():
            name = win.v["name"].get().strip()
            if not name:
                win.out.configure(text=T("Give the title a name."), fg=G.RED)
                return None
            bonuses = []
            for i in (1, 2, 3):
                w = win.v[f"b{i}"].get()
                if w in choice:
                    n = win.v[f"n{i}"].get().strip()
                    if not n.isdigit() or not 0 < int(n) < 8000:
                        win.out.configure(text=M(f"Bonus {i} needs a whole number."), fg=G.RED)
                        return None
                    t, va, s = choice[w]
                    bonuses.append((t, va, effects.raw_value(int(n), s < 0)))
            win.made = new = self.title_make(have[labels.index(win.v["like"].get())], name, win.v["about"].get().strip() or name, st["color"], bonuses)
            win.out.configure(text=M(f"The title {name} is item {new} now. Press Save to write the files."), fg=G.GREEN)
            return new
        win.v["like"].trace_add("write", start)
        win.v["name"].trace_add("write", draw)
        cv.bind("<Configure>", draw)
        self.button(win.bar, "Make the title", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Colour…", color, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        start()
        win.go, win.color, win.st, win.choice, win.made = go, color, st, choice, None
        return win

    # ------------------------------------------------------------------ 211: fishing
    def open_fish_list(self):
        if not self._need_db():
            return None
        _, dat = self.dat_file("fish.dat")
        items, rows = self._all_shown("item"), []
        for v in dat.vnums():
            rec = dat.record(v)
            low, high = gamedata.num(rec, "LEVEL", 2), gamedata.num(rec, "LEVEL", 3)
            places = []
            for i in dat.lines_of(v, "MAP"):
                m = dat.get_at(i, 3)
                if str(m).isdigit() and int(m):
                    places.append(self._map_name(int(m)) or f"#{m}")
            for key in ("ITEM", "BASIC"):
                for item, chance in gameedit.get_catch(dat, v, key):
                    if item > 0 and chance > 0:
                        rows.append((item, self._iname(item), f"{low}-{high}", ", ".join(dict.fromkeys(places)), f"{chance:g} %", items.get(str(item), {}).get("price", 0)))
        rows.sort(key=lambda r: (int(r[2].split("-")[0]), -float(r[4][:-2])))
        return self._list_window("Where every fish bites", "Everything the fishing spots of the game give: fish and other finds, with the fishing level, the maps and the chance.", ("item", "name", "level", "maps", "chance", "price"), (60, 230, 70, 300, 80, 80), rows, "items")

    # ------------------------------------------------------------------ 212: things for coins
    def open_coin_shop(self):
        if not self._need_db():
            return None
        w = world.load(self.world_path())
        if not w["npcs"]:
            messagebox.showinfo("Things for coins", "The server world has no NPCs yet. Put one on a map first (“NPC from a template”).")
            return None
        npcs = [f"{i + 1}.  {self._mname(n['vnum'])}  ({self._map_name(n['map']) or n['map']}  {n['x']}, {n['y']})" for i, n in enumerate(w["npcs"])]
        win = self._form("Things for coins", "The player opens a window at the NPC and pays with things instead of gold: coins of an event, tokens of a raid, anything you can carry. "
                         "Write one thing per line:  item  amount = price.  A line may ask for more than one kind:  1012 5 = 2481 20 + 1013 1.  NosCore calls this an exchange.",
                         (("npc", "At this NPC", npcs[0], npcs), ("coin", "Paid with (item number)", self._picked("item", ""), None)), "900x660")
        wide = win.hint["npc"].master.grid_slaves(row=0, column=1)[0]
        wide.configure(width=60)
        wide.grid(columnspan=2)
        self._name_hint(win, "coin", self._iname)
        box = tk.Text(win.box, width=40, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 10), undo=True)
        box.pack(side="left", fill="both", expand=True)
        say = tk.Label(win.box, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", anchor="nw", width=56, wraplength=self.z(420))
        say.pack(side="left", fill="both", padx=(12, 0))

        def rows():
            out, bad = [], []
            coin = win.v["coin"].get().strip()
            for no, line in enumerate(box.get("1.0", "end").splitlines(), 1):
                if not line.strip():
                    continue
                left, _, right = line.partition("=")
                a = left.split()
                parts = [p.split() for p in right.split("+")]
                if not a or len(a) > 2 or not all(x.isdigit() for x in a) or not right.strip() or not all(p and len(p) < 3 and all(x.isdigit() for x in p) for p in parts):
                    bad.append(no)
                    continue
                cost = [(int(p[0]), int(p[1])) if len(p) == 2 else (int(coin), int(p[0])) if coin.isdigit() else None for p in parts]
                if None in cost or any(n < 1 for _, n in cost):
                    bad.append(no)
                    continue
                out.append((int(a[0]), int(a[1]) if len(a) > 1 else 1, cost))
            return out, bad

        def look(*_):
            good, bad = rows()
            say.configure(text="\n".join([f"{n} × {self._iname(i)}   =   " + " + ".join(f"{c} × {self._iname(k)}" for k, c in cost) for i, n, cost in good[:24]]
                                         + [M(f"line {no}: write it as  item amount = price") for no in bad]), fg=G.RED if bad else G.TEXT)

        def at():
            return npcs.index(win.v["npc"].get())

        def load(*_):
            box.delete("1.0", "end")
            box.insert("1.0", "\n".join(f"{r['item']} {r['amount']} = " + " + ".join(f"{g['item']} {g['amount']}" for g in r["ingredients"])
                                        for r in w["recipes"] if r.get("npc") == at() and r.get("exchange")))
            crafts = sum(1 for r in w["recipes"] if r.get("npc") == at() and not r.get("exchange"))
            win.out.configure(text=T("This NPC also crafts things. NosCore shows either crafting or an exchange - use another NPC.") if crafts else self.coin_dialog_hint(w["npcs"][at()]), fg=G.RED if crafts else G.DIM)
            look()

        def go():
            good, bad = rows()
            look()
            if bad:
                win.out.configure(text=T("Some lines cannot be read. They are named on the right."), fg=G.RED)
                return None
            _, dat = self.dat_file(self.kind_file("item"))
            for v in [i for i, _, _ in good] + [k for _, _, c in good for k, _ in c]:
                if str(v) not in dat.index:
                    return self._missing("item", v, win)
            i = at()
            w["recipes"] = [r for r in w["recipes"] if not (r.get("npc") == i and r.get("exchange"))]
            for item, n, cost in good:
                w["recipes"].append({**world.recipe(item, n, cost, i), "exchange": True})
            self._world_saved(w, M(f"{len(good)} things to exchange at {self._mname(w['npcs'][i]['vnum'])}"), win)
            return len(good)
        win.v["npc"].trace_add("write", load)
        win.v["coin"].trace_add("write", look)
        box.bind("<KeyRelease>", look)
        self.button(win.bar, "Keep in the server world", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        load()
        win.go, win.text, win.look, win.load, win.world = go, box, look, load, w
        return win

    def exchange_dialogs(self) -> list[int]:
        """Dialogs with an answer that opens the crafting or exchange window."""
        try:
            talk = self.talk_file()[1]
        except Exception:  # noqa: BLE001 - no dialogs here
            return []
        return [n for n, a, b in talk.dialogs() if any(re.search(rf"n_run\s+{PRODUCTION}\b", line) for line in talk.lines[a:b])]

    def coin_dialog_hint(self, npc: dict) -> str:
        """Does the dialog of this NPC open the window?"""
        found = self.exchange_dialogs()
        if not found:
            return ""
        if npc.get("dialog") in found:
            return T("The dialog of this NPC opens the window.")
        return M(f"The dialog of this NPC does not open the window. Dialogs that do: {', '.join(map(str, found[:12]))}")
