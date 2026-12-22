"""For an own server: a calendar of events and a raid made in one go. App inherits EventsMixin."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import events, gameedit, i18n, servertools, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
COLORS = {"boss": "#ff8f7a", "rates": "#d6aa4c", "monsters": "#7cc4ff", "other": "#5fd38a"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class EventsMixin:
    EVENT_TOOLS = [("Calendar of events…", "open_events"), ("A raid step by step…", "open_raid_maker"), ("How long from level 1 to 99…", "open_growth"),
                   ("Save and try it in the game", "play_test"), ("Try it in the game with another client…", "play_test_other")]

    # ------------------------------------------------------------------ 132: calendar
    def event_words(self, e: dict) -> str:
        out = [T(events.KINDS[e["kind"]])]
        if e["kind"] in ("boss", "monsters") and e.get("vnum"):
            out = [f"{self._mname(e['vnum'])}" + (f" × {e['count']}" if e["kind"] == "monsters" and e.get("count") else "")]
        if e.get("map"):
            out.append(str(self._map_name(e["map"]) or e["map"]))
        if e["kind"] == "rates":
            out = [", ".join(f"{T(n)} × {e[k]:g}" for k, n in (("xp", "XP"), ("gold", "Gold"), ("drop", "Drops")) if (e.get(k) or 1) != 1)] or out
        if e.get("text"):
            out.append(e["text"])
        return "  ·  ".join(x for x in out if x)

    def open_events(self):
        if not self._need_db():
            return None
        rows = self._json("events.json").setdefault("events", [])
        win = self.tool_window("Calendar of events", "1180x780")
        tk.Label(win, text=T("Calendar of events"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Plan bosses, double XP and other events of your own server. The calendar file opens on phones and in Google; the page shows "
                             "players a countdown; the list (JSON) is for your server program. The game itself does not know events - your server has to start them."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(1130), justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        side = self.card(body, width=350)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        left = tk.Frame(body, bg=G.BG)
        left.pack(side="left", fill="both", expand=True)
        head = tk.Frame(left, bg=G.BG)
        head.pack(fill="x")
        cv = tk.Canvas(left, bg=G.PANEL, highlightthickness=0)
        cv.pack(fill="both", expand=True, pady=(6, 0))
        now = dt.datetime.now()
        st = {"y": now.year, "m": now.month, "i": None}
        title = tk.Label(head, bg=G.BG, fg=G.TEXT, font=(G.UI, 12, "bold"), width=22)
        self.button(head, "◀", lambda: step(-1), None, "Small.TButton").pack(side="left")
        title.pack(side="left")
        self.button(head, "▶", lambda: step(1), None, "Small.TButton").pack(side="left")
        note = tk.Label(head, bg=G.BG, fg=G.RED, font=(G.UI, 9), text="")
        note.pack(side="left", padx=12)
        kinds, reps = {T(v): k for k, v in events.KINDS.items()}, {T(v): k for k, v in events.REPEAT.items()}
        v = {k: tk.StringVar() for k in ("name", "kind", "start", "minutes", "repeat", "until", "vnum", "count", "map", "xp", "gold", "drop", "text")}
        v["days"] = [tk.BooleanVar() for _ in range(7)]
        hint = {}
        for r, (k, label, how) in enumerate((("name", "Name", None), ("kind", "What happens", list(kinds)), ("start", "Starts (2026-12-24 18:30)", None),
                                             ("minutes", "Minutes", None), ("repeat", "Repeats", list(reps)), ("days", "Days", None), ("until", "Until (may stay empty)", None),
                                             ("vnum", "Monster number", None), ("count", "How many", None), ("map", "Map number", None), ("xp", "XP ×", None),
                                             ("gold", "Gold ×", None), ("drop", "Drops ×", None), ("text", "A line for the players", None))):
            tk.Label(side, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), anchor="w").grid(row=r, column=0, sticky="w", padx=(12, 6), pady=3)
            if k == "days":
                f = tk.Frame(side, bg=G.PANEL)
                f.grid(row=r, column=1, sticky="w")
                for d in range(7):
                    tk.Checkbutton(f, text=T(events.DAYS[d]), variable=v["days"][d], bg=G.PANEL, fg=G.TEXT, selectcolor=G.FIELD, activebackground=G.PANEL,
                                   activeforeground=G.TEXT, highlightthickness=0, bd=0, font=(G.UI, 8), indicatoron=False, width=3).pack(side="left", padx=1)
            elif how:
                ttk.Combobox(side, textvariable=v[k], values=how, state="readonly", width=22).grid(row=r, column=1, sticky="w")
            else:
                ttk.Entry(side, textvariable=v[k], width=24).grid(row=r, column=1, sticky="w")
        words = tk.Label(side, bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 9), wraplength=self.z(320), justify="left", anchor="w")
        words.grid(row=20, column=0, columnspan=2, sticky="w", padx=12, pady=8)
        acts = tk.Frame(side, bg=G.PANEL)
        acts.grid(row=21, column=0, columnspan=2, sticky="w", padx=12, pady=4)

        def month():
            a = dt.datetime(st["y"], st["m"], 1)
            return a, (a + dt.timedelta(days=32)).replace(day=1)

        def step(n):
            m = st["y"] * 12 + st["m"] - 1 + n
            st["y"], st["m"] = m // 12, m % 12 + 1
            draw()

        def draw(*_):
            cv.delete("all")
            a, b = month()
            title.configure(text=T(MONTHS[st["m"] - 1]) + f" {st['y']}")
            w, h = max(cv.winfo_width(), 640), max(cv.winfo_height(), 440)
            cw, off = w / 7, a.weekday()
            n = (b - a).days
            weeks = -(-(off + n) // 7)
            ch = (h - 24) / weeks
            for d in range(7):
                cv.create_text(cw * d + 8, 12, anchor="w", text=T(events.DAYS[d]), fill=G.DIM, font=(G.UI, 9, "bold"))
            on: dict[int, list] = {}
            for i, e in enumerate(rows):
                for t in events.times(e, a, b):
                    on.setdefault(t.day, []).append((t, i, e))
            for day in range(1, n + 1):
                k = off + day - 1
                x, y = k % 7 * cw, 24 + k // 7 * ch
                today = (st["y"], st["m"], day) == (now.year, now.month, now.day)
                tag = f"d{day}"
                cv.create_rectangle(x + 1, y + 1, x + cw - 2, y + ch - 2, fill=G.FIELD if today else G.BG, outline=G.ACCENT if today else G.LINE, tags=(tag,))
                cv.create_text(x + 8, y + 12, anchor="w", text=str(day), fill=G.TEXT, font=(G.UI, 9, "bold"), tags=(tag,))
                cv.tag_bind(tag, "<Button-1>", lambda _e, day=day: new(dt.datetime(st["y"], st["m"], day, 18, 0)))
                room = max(1, int((ch - 26) // 17))
                for j, (t, i, e) in enumerate(sorted(on.get(day, []), key=lambda q: (q[0], q[1]))[:room]):
                    yy, et = y + 24 + j * 17, f"e{day}_{j}"
                    cv.create_rectangle(x + 5, yy, x + cw - 6, yy + 15, fill=COLORS[e["kind"]], outline=G.TEXT if st["i"] == i else "", width=2, tags=(et,))
                    cv.create_text(x + 9, yy + 7, anchor="w", text=f"{t:%H:%M} {e['name']}"[:max(6, int(cw // 7))], fill="#14161b", font=(G.UI, 8), tags=(et,))
                    cv.tag_bind(et, "<Button-1>", lambda _e, i=i: (pick(i), "break")[1])
                if len(on.get(day, [])) > room:
                    cv.create_text(x + cw - 8, y + 12, anchor="e", text=f"+{len(on[day]) - room}", fill=G.ACCENT, font=(G.UI, 8))
            bad = events.clashes(rows, a, b)
            note.configure(text=M(f"At the same time: {bad[0][1]['name']} and {bad[0][2]['name']} ({bad[0][0]:%d.%m. %H:%M})") if bad else "")

        def put(e):
            for k in v:
                if k == "days":
                    for d in range(7):
                        v["days"][d].set(d in (e.get("days") or []))
                elif k == "kind":
                    v[k].set(T(events.KINDS[e.get("kind", "boss")]))
                elif k == "repeat":
                    v[k].set(T(events.REPEAT[e.get("repeat", "once")]))
                else:
                    x = e.get(k, "")
                    v[k].set(f"{x:g}" if isinstance(x, float) else str(x if x is not None else ""))
            words.configure(text=self.event_words(e) if e.get("name") else "", fg=G.ACCENT)

        def new(when):
            st["i"] = None
            put({"name": "", "kind": "boss", "start": f"{when:%Y-%m-%d %H:%M}", "minutes": 60, "repeat": "once", "xp": 1, "gold": 1, "drop": 1, "count": 1})
            draw()

        def pick(i):
            st["i"] = i
            put(rows[i])
            draw()

        def read() -> dict:
            e = {"name": v["name"].get().strip(), "kind": kinds[v["kind"].get()], "repeat": reps[v["repeat"].get()], "text": v["text"].get().strip(),
                 "start": f"{events.parse(v['start'].get()):%Y-%m-%d %H:%M}", "days": [d for d in range(7) if v["days"][d].get()]}
            if not e["name"]:
                raise ValueError("Give the event a name.")
            if v["until"].get().strip():
                e["until"] = f"{events.parse(v['until'].get()):%Y-%m-%d}"
            for k, fn, least in (("minutes", int, 1), ("vnum", int, 1), ("count", int, 1), ("map", int, 0), ("xp", float, 0), ("gold", float, 0), ("drop", float, 0)):
                t = v[k].get().strip().replace(",", ".")
                if t:
                    try:
                        e[k] = max(least, fn(float(t)))
                    except ValueError:
                        raise ValueError("Check the numbers in the form.") from None
            if e.get("vnum") and str(e["vnum"]) not in self.dat_file(self.kind_file("monster"))[1].index:
                raise ValueError("There is no monster with that number.")
            return e

        def save(copy=False):
            try:
                e = read()
            except ValueError as ex:
                words.configure(text=T(str(ex)), fg=G.RED)
                return None
            if st["i"] is None or copy:
                rows.append(e)
                st["i"] = len(rows) - 1
            else:
                rows[st["i"]] = e
            self._json_save("events.json")
            put(e)
            draw()
            return e

        def drop():
            if st["i"] is not None:
                rows.pop(st["i"])
                self._json_save("events.json")
                new(dt.datetime(st["y"], st["m"], 1, 18, 0))

        def out(kind, path=None):
            ext = {"ics": ".ics", "html": ".html", "json": ".json"}[kind]
            path = path or filedialog.asksaveasfilename(defaultextension=ext, initialfile="events" + ext, filetypes=[(ext[1:].upper(), "*" + ext)], parent=win)
            if not path:
                return None
            if kind == "ics":
                text = events.ics(rows, self.event_words)
            elif kind == "html":
                text = events.page(rows, T("Events"), T("What comes next on our server"), {k: T(x) for k, x in (("none", "No events are planned."), ("ends", "ends in"),
                                   ("starts", "in"), ("days", "days"))}, self.event_words)
            else:
                text = json.dumps({"events": rows}, ensure_ascii=False, indent=1)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            self.status.set(M(f"Saved {os.path.basename(path)}"))
            return path
        self.button(acts, "Save the event", save, "ok", "Accent.TButton").pack(side="left")
        self.button(acts, "As a copy", lambda: save(True), None, "Small.TButton").pack(side="left", padx=6)
        self.button(acts, "Delete", drop, None, "Small.TButton").pack(side="left")
        for text, k in (("Calendar file (.ics)…", "ics"), ("Page for players…", "html"), ("List for the server (JSON)…", "json")):
            self.button(bar, text, lambda k=k: out(k), None, "Small.TButton").pack(side="left", padx=(0, 8))
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="right")
        cv.bind("<Configure>", draw)
        new(now.replace(hour=18, minute=0))
        win.v, win.rows, win.save, win.new, win.pick, win.drop, win.out, win.draw, win.st = v, rows, save, new, pick, drop, out, draw, st
        return win

    # ------------------------------------------------------------------ a raid
    def raid_make(self, d: dict) -> dict:
        """A raid in one go. d: src (map to copy), name, waves [(monster, count)], boss {like, name, hp, damage}, box (item number or 0),
        prizes [(chance, item, amount)], entry (map, x, y) or None. Returns {map, boss, monsters, portals}."""
        if d.get("entry"):
            ec = self.world_cells(d["entry"][0])
            if not ec or not servertools.walkable_near(ec, *d["entry"][1:]):
                raise ValueError(T("There is no free walkable cell here."))
        if self.world_cells(d["src"]) is None:
            raise ValueError(T("This map has no walk grid."))
        mid = max(self.mp_entries_stu) + 1
        self.map_open(d["src"])
        self.new_map(d["src"], mid, d["name"])
        cells = self.mp_cells
        start, goal, spots = servertools.long_way(cells, len(d["waves"]))
        w = self._world() or json.loads(json.dumps(world.EMPTY))
        taken: set = set()
        for (vnum, count), (x, y) in zip(d["waves"], spots):
            r = 3 + int(count ** .5 * 1.6)
            new = world.spawn_zone(cells, mid, (x - r, y - r, x + r, y + r), vnum, count, len(w["monsters"]), taken)
            taken |= {(m["x"], m["y"]) for m in new}
            w["monsters"] += new
        boss = None
        if d.get("boss"):
            b = d["boss"]
            drops = gameedit.get_drops(self.dat_file(self.kind_file("monster"))[1], b["like"])
            if d.get("box"):
                drops = [(d["box"], 100.0, 1)] + [x for x in drops if x[0] != d["box"]][:19]
            boss = self.make_boss(b["like"], b["name"], {"hp": b["hp"], "damage": b["damage"]}, drops)
            w["monsters"].append(world.monster(mid, *goal, boss))
        if d.get("box") and d.get("prizes"):
            world.set_box(w, d["box"], [{"chance": c, "items": [{"item": i, "amount": a}]} for c, i, a in d["prizes"]])
        n = 0
        if d.get("entry"):
            em, ex, ey = d["entry"]
            ec = self.world_cells(em)
            at = servertools.walkable_near(ec, ex, ey)
            back = servertools.walkable_near(ec, *at, 4) or at
            inn = servertools.walkable_near(cells, *start, 4) or start
            w["portals"] += [world.portal(em, *at, mid, *inn), world.portal(mid, *start, em, *back)]
            n = 2
        self._m3_world_put(w)
        return {"map": mid, "boss": boss, "monsters": sum(c for _, c in d["waves"]), "portals": n, "start": start, "goal": goal}

    def open_raid_maker(self):
        if not self._need_db() or not self._need_map():
            return None
        win = self._form("A raid step by step", "Makes everything a raid needs in one go: a copy of a map, waves of monsters along the way from the entrance to the end, "
                         "a strong boss at the end, a box with prizes that he drops, and portals. All of it can be changed afterwards in the 3D map. "
                         "The rules (time, lives, group) belong to your server.",
                         (("src", "Copy which map", self.mp_id, None), ("name", "Name of the raid map", T("My raid"), None), ("like", "Boss is made from monster", self._picked("monster") or 24, None),
                          ("boss", "Name of the boss", T("The great one"), None), ("hp", "HP ×", 20, None), ("damage", "Damage ×", 2, None),
                          ("box", "Box he drops (item number, may stay empty)", "", None), ("entry", "Entrance: map, x, y (may stay empty)", "", None)), "820x780")
        for k, fn in (("src", lambda t: str(self._map_name(int(t)) or "")), ("like", self._mname), ("box", self._iname)):
            self._name_hint(win, k, fn)
        fields = {}
        for key, label, start in (("waves", "Waves in order - one per line: monster number, how many", "24 8\n29 6"),
                                  ("prizes", "Prizes in the box - one per line: weight, item number, amount", "")):
            tk.Label(win.box, text=T(label), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w")
            t = tk.Text(win.box, height=5, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 10), highlightthickness=0)
            t.insert("1.0", start)
            t.pack(fill="x", pady=(2, 8))
            fields[key] = t

        def lines(key, n):
            out = []
            for line in fields[key].get("1.0", "end").splitlines():
                p = line.split("#")[0].replace(",", " ").split()
                if p:
                    if len(p) < n:
                        raise ValueError(M(f"This line is not complete: {line}"))
                    out.append(tuple(int(float(x)) for x in p[:n]))
            return out

        def go():
            nums = {k: self._num(win, k, 0 if k == "box" else None, whole=k not in ("hp", "damage")) for k in ("src", "like", "hp", "damage", "box")}
            if None in nums.values():
                return None
            try:
                waves, prizes = lines("waves", 2), lines("prizes", 3)
                entry = [int(x) for x in win.v["entry"].get().replace(",", " ").split()]
                _, mon = self.dat_file(self.kind_file("monster"))
                for v in [w[0] for w in waves] + [nums["like"]]:
                    if str(v) not in mon.index:
                        raise ValueError(M(f"monster {v} does not exist"))
                for v in [p[1] for p in prizes] + ([nums["box"]] if nums["box"] else []):
                    if str(v) not in self.dat_file("Item.dat")[1].index:
                        raise ValueError(M(f"item {v} does not exist"))
                if nums["src"] not in self.mp_entries_stu:
                    raise ValueError(T("This map is not in the game files."))
                if entry and len(entry) != 3:
                    raise ValueError(T("Write the entrance as three numbers: map, x, y"))
                res = self.raid_make({"src": nums["src"], "name": win.v["name"].get().strip() or T("My raid"), "waves": [(v, max(1, min(200, n))) for v, n in waves],
                                      "boss": {"like": nums["like"], "name": win.v["boss"].get().strip(), "hp": nums["hp"], "damage": nums["damage"]},
                                      "box": nums["box"], "prizes": prizes, "entry": entry or None})
            except (ValueError, UnicodeEncodeError) as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            win.out.configure(text=M(f"Raid map {res['map']} is ready: {res['monsters']} monsters, boss {res['boss']}, {res['portals']} portals. Press Save to write "
                                     f"the map and the boss; look at it in the 3D map."), fg=G.GREEN)
            return res
        self.button(win.bar, "Make the raid", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "3D map", self.open_map3d, "items", "Small.TButton").pack(side="right", padx=8)
        win.go, win.fields = go, fields
        return win

    # ------------------------------------------------------------------ how fast players grow
    def open_growth(self):
        if not self._need_db():
            return None
        from . import calc
        classes = [T(x) for x in calc.CLASSES.values()]
        win = self._form("How long from level 1 to 99", "Hours of plain hunting for every level: a player with the best plain weapon of his level fights the usual "
                         "monsters that pay best. Quests, groups, skills and upgrades are left out, so real players are faster; use it to compare rates and to "
                         "find levels where they get stuck.",
                         (("cls", "Class", classes[1], classes), ("rate", "XP rate of the server ×", 1, None), ("pause", "Seconds between two monsters", 4, None)), "980x720")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0, height=300)
        cv.pack(fill="both", expand=True)
        say = tk.Label(win.box, bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", text="")
        say.pack(fill="x", pady=6)
        st = {"rows": [], "job": None, "all": list(self._all_shown("monster").values())}

        def draw(*_):
            cv.delete("all")
            rows, w, h = st["rows"], max(cv.winfo_width(), 600), max(cv.winfo_height(), 240)
            top = max((r["hours"] for r in rows), default=0)
            if not top:
                return
            import math
            f = lambda x: math.log1p(x * 60) / math.log1p(top * 60)  # noqa: E731  minutes, because the last levels take a thousand times longer
            bw = (w - 60) / len(rows)
            for t in (1 / 60, 1, 10, 100, 1000, 10000):
                if t <= top:
                    y = h - 26 - f(t) * (h - 50)
                    cv.create_line(48, y, w - 8, y, fill=G.LINE)
                    cv.create_text(44, y, anchor="e", text="1 min" if t < 1 else f"{t:g} h", fill=G.DIM, font=(G.UI, 8))
            for i, r in enumerate(rows):
                x, y = 52 + i * bw, h - 26 - f(r["hours"]) * (h - 50)
                b = cv.create_rectangle(x, y, x + max(1, bw - 1), h - 26, fill=G.ACCENT, outline="")
                cv.tag_bind(b, "<Enter>", lambda _e, r=r: say.configure(fg=G.TEXT, text=M(
                    f"Level {r['level']}: {r['need']:,} XP, best from monsters of level {r['from']} ({r['xp_hour']:,} XP per hour), {r['hours']:.1f} hours")))
                if r["level"] % 10 == 0 or r["level"] == 1:
                    cv.create_text(x + bw / 2, h - 14, text=str(r["level"]), fill=G.DIM, font=(G.UI, 8))

        def run(*_):
            st["job"] = None
            rate, pause = self._num(win, "rate", 1, whole=False), self._num(win, "pause", 4, whole=False)
            if None in (rate, pause) or rate <= 0:
                return None
            cls = classes.index(win.v["cls"].get())
            base = lambda lv: calc.base_attack(cls, lv)  # noqa: E731

            def gear(lv):
                h = self.m3_hero(cls, lv)
                return h["min"] - base(lv), h["max"] - base(lv)
            st["rows"] = calc.growth(cls, st["all"], gear, rate, max(0, pause))
            total = [sum(r["hours"] for r in st["rows"][:n]) for n in (30, 60, 80, 98)]
            slow = max(range(10, 79), key=lambda i: st["rows"][i]["hours"] / max(1e-6, st["rows"][i - 1]["hours"]))
            win.out.configure(fg=G.TEXT, text=M(f"To level 30: {total[0]:,.0f} h  ·  to 60: {total[1]:,.0f} h  ·  to 80: {total[2]:,.0f} h  ·  to 99: {total[3]:,.0f} h")
                              + "\n" + M(f"The largest jump before level 80: level {slow + 1}."))
            draw()
            return st["rows"]

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(300, run)
        for x in win.v.values():
            x.trace_add("write", later)
        cv.bind("<Configure>", draw)
        win.after(50, run)
        win.run, win.st = run, st
        return win

    # ------------------------------------------------------------------ trying it in the game
    def play_test(self, exe: str | None = None) -> bool:
        """Save everything and start the client the user chose once. The program does not touch the running game."""
        s = self.settings()
        exe = exe or s.get("game_exe")
        if not exe or not os.path.isfile(exe):
            messagebox.showinfo("Try it in the game", "Choose the program that starts the client of your own server (usually an .exe beside the folder NostaleData). "
                                "It is asked only once.\n\nThe official game is started by its own launcher, which puts its own files back - so this is for private servers.")
            exe = filedialog.askopenfilename(title=T("The program that starts the game"), initialdir=os.path.dirname(self.game_dir.get().rstrip("/\\")),
                                             filetypes=[("EXE", "*.exe"), ("*", "*")])
            if not exe:
                return False
        s["game_exe"] = exe
        self.settings_save()
        if self.dirty:
            if not messagebox.askyesno("Try it in the game", f"Save {len(self.dirty)} changed files and start the game?"):
                return False
            self.save_all()
            if self.dirty:                                   # something could not be written, for example because the game is open
                return False
        import subprocess
        if getattr(self, "_testing", False):
            return True
        try:
            subprocess.Popen([exe], cwd=os.path.dirname(exe), close_fds=True)
        except OSError as e:
            messagebox.showerror("Try it in the game", f"{e}")
            return False
        self.status.set(M(f"{os.path.basename(exe)} is starting"))
        return True

    def play_test_other(self) -> bool:
        self.settings().pop("game_exe", None)
        return self.play_test()
