"""Balance: all monsters over the levels, a group against a boss, a set for a level, can the story be finished. App inherits BalanceMixin."""
from __future__ import annotations

import math
import sys
import tkinter as tk
from tkinter import ttk

from . import balance, calc, gameedit, itemtools
from .i18n import M, T

SLOTS = ("Main weapon", "Secondary weapon", "Armor", "Hat", "Gloves", "Boots", "Necklace", "Ring", "Bracelet")
PROBLEMS = {"monster gone": "asks for a monster or NPC that is not in the game", "item gone": "asks for an item that is not in the game",
            "map gone": "leads to a map that is not in the game", "next gone": "the next quest does not exist", "loop": "goes round in a circle",
            "levels": "the next quest is already closed for a player of this level", "nowhere": "nobody of this kind stands on a map of your server world",
            "no source": "no monster, quest, shop or box gives this item"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class BalanceMixin:
    BALANCE_TOOLS = [("Strength of all monsters on one chart…", "open_all_balance"), ("A group against a boss…", "open_group_fight"),
                     ("Whole set of equipment for a level…", "open_level_set"), ("Can the story be finished?…", "open_story_check"),
                     ("How strong is this item among the others…", "open_item_chart")]

    # ------------------------------------------------------------------ 217
    def open_all_balance(self):
        if not self._need_db():
            return None
        win = self._form("Strength of all monsters on one chart", "Every dot is a kind of monster, the line is the usual monster of each level. Red dots are far too "
                         "strong or too weak for their level. Grey dots have so much or so little health that they must be raid bosses or traps: they are left alone.",
                         (("what", "Show", T("Health"), [T("Health"), T("Damage"), T("Experience")]), ("factor", "Allowed: up to this many times off the line", 3, None),
                          ("low", "From level", 1, None), ("high", "To level", 99, None), ("line", "Put them on the line, not only into the band", False, bool)), "1040x800")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0, height=320)
        cv.pack(fill="both", expand=True)
        say = tk.Label(win.box, bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", text=T("Point at a dot to see which monster it is; click it to edit it."))
        say.pack(fill="x", pady=4)
        st = {"all": self._all_shown("monster"), "steps": [], "plan": [], "job": None, "line": {}}
        kinds = {T("Health"): "hp", T("Damage"): "damage_max", T("Experience"): "xp"}

        def draw(*_):
            st["job"] = None
            cv.delete("all")
            f = kinds.get(win.v["what"].get(), "hp")
            factor, low, high = self._num(win, "factor", 3, whole=False), self._num(win, "low", 1), self._num(win, "high", 99)
            if None in (factor, low, high) or factor < 1.05 or low > high:
                return
            st["line"] = balance.lines(st["all"])
            line = st["line"][f]
            dots = [(v, int(m["level"]), float(m.get(f) or 0)) for v, m in st["all"].items() if balance.usable(m) and low <= int(m["level"]) <= high and m.get(f)]
            if not dots or not line:
                return
            w, h = max(cv.winfo_width(), 700), max(cv.winfo_height(), 260)
            a, b = math.log10(max(1, min(d[2] for d in dots))), math.log10(max(d[2] for d in dots)) + .1
            px = lambda lv: 60 + (lv - low + .5) / (high - low + 1) * (w - 76)  # noqa: E731
            py = lambda x: h - 26 - (math.log10(max(1, x)) - a) / max(.1, b - a) * (h - 44)  # noqa: E731
            for p in range(math.ceil(a), math.floor(b) + 1):
                cv.create_line(56, py(10 ** p), w - 10, py(10 ** p), fill=G.LINE)
                cv.create_text(52, py(10 ** p), text=f"{10 ** p:,}" if p < 4 else f"{10 ** (p - 3):,}k" if p < 6 else f"{10 ** (p - 6):,}M", anchor="e", fill=G.DIM, font=(G.UI, 8))
            for lv in range(low, high + 1):
                if lv % 10 == 0 or lv == low:
                    cv.create_text(px(lv), h - 12, text=str(lv), fill=G.DIM, font=(G.UI, 8))
            pts = [(px(lv), x) for lv, x in line.items() if low <= lv <= high]
            if len(pts) > 1:
                cv.create_polygon(*[c for x, y in pts for c in (x, py(y * factor))], *[c for x, y in reversed(pts) for c in (x, py(y / factor))], fill=G.FIELD, outline="")
                cv.create_line(*[c for x, y in pts for c in (x, py(y))], fill=G.ACCENT, width=2)
            for v, lv, x in dots:
                mid = line.get(lv)
                big = balance.bossy(st["all"][v], st["line"])
                bad = not big and bool(mid) and not 1 / factor <= x / mid <= factor
                cx, cy = px(lv) + (int(v) * 37 % 11 - 5) * .06 * (w / (high - low + 1)) / 1.2, py(x)
                i = cv.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=G.DIM if big else G.RED if bad else "#7cc4ff", outline="")
                cv.tag_bind(i, "<Enter>", lambda _e, v=v, lv=lv, x=x, mid=mid: say.configure(
                    fg=G.TEXT, text=f"{self._mname(v)} #{v}  ·  {T('level')} {lv}  ·  {x:,.0f}" + (f"  ·  {x / mid:.2g}×" if mid else "")))
                cv.tag_bind(i, "<Button-1>", lambda _e, v=v: self.open_editor("monster", v))
            rows = balance.smooth(st["all"], st["line"], factor, 2 if win.v["line"].get() else 1, low, high)
            names = {x[0]: x[1] for x in gameedit.fields_for("monster", self.dat_file("monster.dat")[1], next(iter(st["all"])))}
            st["plan"] = [{"t": "value", "kind": "monster", "number": str(v), "field": k, "word": names.get(k, k), "old": o, "new": n, "on": True} for v, k, o, n in rows]
            win.out.configure(fg=G.TEXT, text=M(f"{len({r[0] for r in rows})} monsters are outside the band, {len(rows)} values would change"))

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(300, draw)

        def go():
            draw()
            if not st["plan"]:
                return 0
            st["steps"], _ = self.ai_apply(st["plan"])
            n = len(st["plan"])
            st["all"] = self._all_shown("monster")
            draw()
            win.out.configure(fg=G.GREEN, text=M(f"{n} values changed. Look at the chart, then press Save in the main window."))
            back.configure(state="normal")
            return n

        def undo():
            self.ai_back(st["steps"])
            st["steps"], st["all"] = [], self._all_shown("monster")
            back.configure(state="disabled")
            draw()
        for x in win.v.values():
            x.trace_add("write", later)
        cv.bind("<Configure>", later)
        self.button(win.bar, "Bring them into the band", go, "ok", "Accent.TButton").pack(side="right")
        back = self.button(win.bar, "Take back", undo, None, "Small.TButton")
        back.pack(side="right", padx=8)
        back.configure(state="disabled")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.draw, win.go, win.undo, win.st = draw, go, undo, st
        return win

    # ------------------------------------------------------------------ 218
    def best_gear(self, cls: int, level: int, items: dict | None = None) -> dict[str, tuple[str, dict]]:
        """{slot: (item number, values)}: the best plain equipment a class can wear at a level."""
        name = {0: "Adventurer", 1: "Swordsman", 2: "Archer", 3: "Mage", 4: "Martial Artist"}[cls]
        out: dict[str, tuple[str, dict]] = {}
        for v, it in (items or self._all_shown("item")).items():
            slot = it.get("slot")
            if slot not in SLOTS or it.get("heroic") or it.get("type_id") not in (0, 1, 2, 3) or it.get("valid_hours") or int(it.get("level") or 1) > level:
                continue
            who = [c.lower() for c in it.get("classes", ["all"])]
            if name.lower() not in who and "all" not in who:
                continue
            worth = sum(float(it.get(k) or 0) for k in ("damage_min", "damage_max", "close_defence", "distance_defence", "magic_defence")) + .01 * int(it.get("level") or 0)
            if slot not in out or worth > out[slot][2]:
                out[slot] = (v, it, worth)
        return {k: (a, b) for k, (a, b, _) in out.items()}

    def open_group_fight(self):
        if not self._need_db():
            return None
        names = [T(x) for x in calc.CLASSES.values()]
        win = self._form("A group against a boss", "How long a group needs and how long the one in front stands it, with the best plain equipment of their level. Skills, "
                         "upgrades, buffs and specialist cards make real players several times stronger - set the last field to how many times.",
                         (("boss", "Boss (monster number)", self._picked("monster", "24"), None), ("level", "Level of the players", 50, None),
                          *((f"n{c}", names[c], n, None) for c, n in ((1, 1), (2, 1), (3, 1))), ("more", "Real players are stronger ×", 3, None),
                          ("minutes", "The fight should take (minutes)", 10, None)), "820x640")
        items = self._all_shown("item")
        st = {"res": None, "job": None}

        def run(*_):
            st["job"] = None
            v = {k: self._num(win, k, None, whole=k not in ("more", "minutes")) for k in win.v}
            boss = self._shown("monster", v["boss"]) if v["boss"] is not None else None
            if None in v.values() or not boss or not 1 <= v["level"] <= 99 or v["more"] <= 0 or v["minutes"] <= 0:
                win.out.configure(text="")
                return None
            team = []
            for c in (1, 2, 3):
                if v[f"n{c}"] > 0:
                    g = self.best_gear(c, v["level"], items)
                    wp = g.get("Main weapon", ("", {}))[1]
                    guard = {k: sum(int(x[1].get(k) or 0) for x in g.values()) for k in ("close_defence", "distance_defence", "magic_defence")}
                    team.append({"cls": c, "level": v["level"], "weapon": (wp.get("damage_min", 0) or 0, wp.get("damage_max", 0) or 0), "guard": guard, "count": min(200, v[f"n{c}"])})
            if not team:
                win.out.configure(text=T("Nobody is in the group."), fg=G.RED)
                return None
            r = balance.group(team, boss, v["more"])
            st["res"], st["want"], st["boss"] = r, balance.hp_for(r, v["minutes"]), v["boss"]
            m, s = divmod(round(r["seconds"]), 60)
            text = [M(f"{self._mname(v['boss'])}: {int(boss['hp']):,} health, {int(boss['damage_min']):,}-{int(boss['damage_max']):,} damage"),
                    M(f"The group does {r['per_second']:,.0f} damage per second: the boss falls after {m} min {s} s."),
                    M(f"The one in front stands it for {r['holds']:.0f} seconds without healing.")]
            if r["heal"] > 0:
                text.append(M(f"To last the whole fight he needs {r['heal']:,.0f} health per second from healers and potions."))
            text.append(M(f"For a fight of {v['minutes']:g} minutes the boss needs {st['want']:,} health."))
            win.out.configure(text="\n".join(text), fg=G.TEXT)
            return r

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(200, run)

        def go():
            if run() is None:
                return None
            snap = self.snap_record("monster", st["boss"])
            self._set_values("monster", st["boss"], {"hp": st["want"]})
            self.push_undo(snap)
            self._after_game_edit("monster", str(st["boss"]))
            run()
            return st["want"]
        self._name_hint(win, "boss", self._mname)
        for x in win.v.values():
            x.trace_add("write", later)
        self.button(win.bar, "Give the boss that health", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        run()
        win.run, win.go, win.st = run, go, st
        return win

    # ------------------------------------------------------------------ 209
    def open_level_set(self):
        if not self._need_db():
            return None
        names = [T(calc.CLASSES[c]) for c in (1, 2, 3)]
        win = self._form("Whole set of equipment for a level", "Copies the best equipment of that level for a class, gives it your level, your name and as much more strength as "
                         "you want. The icons and looks stay those of the originals; change them in the editor.",
                         (("cls", "Class", names[0], names), ("level", "Level", 60, None), ("name", "Name in front of every piece", "", None),
                          ("more", "Stronger than usual by %", 10, None)), "900x660")
        tree = self.tree(win.box, ("piece", "copied from", "level", "new values"), (150, 280, 70, 330), icon_col=False)
        items = self._all_shown("item")
        st = {"rows": [], "off": set(), "job": None}
        words = {x[0]: x[1] for v in ("1", *list(items)[:400]) if v in items for x in gameedit.fields_for("item", self.dat_file("Item.dat")[1], v)}
        grow = ("damage_min", "damage_max", "close_defence", "distance_defence", "magic_defence", "hit_rate", "dodge")

        def fill(*_):
            st["job"] = None
            tree.delete(*tree.get_children())
            level, more = self._num(win, "level"), self._num(win, "more", 0, whole=False)
            if level is None or more is None or not 1 <= level <= 99 or not -90 <= more <= 1000:
                return []
            st["rows"] = []
            gear = self.best_gear(names.index(win.v["cls"].get()) + 1, level, items)
            for slot in SLOTS:
                if slot in gear:
                    v, it = gear[slot]
                    new = itemtools.for_level(items, it, level)
                    for k in grow:
                        if new.get(k):
                            new[k] = max(1, round(new[k] * (1 + more / 100)))
                    st["rows"].append((slot, v, new))
                    tree.insert("", "end", iid=slot, tags=("odd",) if slot in st["off"] else (),
                                values=(("✗ " if slot in st["off"] else "✓ ") + T(slot), f"{self._iname(v)}  #{v}", it.get("level", ""),
                                        ", ".join(f"{T(words.get(k, k))} {it.get(k)}→{x}" for k, x in new.items() if k in grow and x != it.get(k)) or T("only the name")))
            win.out.configure(text=T("Double-click a piece to leave it out."), fg=G.DIM)
            return st["rows"]

        def flip(_e=None):
            st["off"] ^= set(tree.selection())
            fill()

        def go():
            name, made = win.v["name"].get().strip(), []
            if not name:
                win.out.configure(text=T("Give the set a name."), fg=G.RED)
                return []
            fill()
            for slot, v, new in st["rows"]:
                if slot in st["off"]:
                    continue
                n = self._next_free("item")
                snap = self.snap_record("item", n)
                if self.copy_record("item", int(v), n, rename=lambda _lc, old: f"{name} {old}"):
                    self._set_values("item", n, new)
                    self.push_undo(snap)
                    made.append(n)
            self.refresh_records("item", made)
            win.out.configure(text=M(f"{len(made)} new items: numbers {made[0]} to {made[-1]}. Press Save to write the files.") if made else "", fg=G.GREEN)
            return made

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(300, fill)
        for k in ("cls", "level", "more"):
            win.v[k].trace_add("write", later)
        tree.bind("<Double-1>", flip)
        self.button(win.bar, "Make the set", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.fill, win.go, win.tree, win.st = fill, go, tree, st
        return win

    # ------------------------------------------------------------------ 210
    def item_peers(self, item: int) -> tuple[str, list[tuple[int, int, float]]]:
        """(what is compared, [(item, level, strength)]) for everything worn in the same place by the same class."""
        everything, me = self._all_shown("item"), self._shown("item", item)
        if not me or not me.get("slot") or me.get("type_id") not in (0, 1, 2, 3):
            return "", []
        power = (("damage_min", "damage_max") if me.get("damage_max") else ("close_defence", "distance_defence", "magic_defence"))
        mine = set(me.get("classes", ["all"]))
        out = []
        for v, it in everything.items():
            if it.get("slot") == me["slot"] and it.get("heroic") == me.get("heroic") and (mine & set(it.get("classes", ["all"])) or "all" in mine):
                p = sum(float(it.get(k) or 0) for k in power) / len(power)
                if p > 0:
                    out.append((int(v), int(it.get("level") or 0), p))
        return ("average damage" if me.get("damage_max") else "average defence"), out

    def open_item_chart(self, item: int | None = None):
        if not self._need_db():
            return None
        win = self._form("How strong is this item among the others", "Every dot is an item for the same place and class. Yours is the large one. Upgrades, rarity and effects are not counted.",
                         (("item", "Item number", item or self._picked("item", "20"), None),), "980x700")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0, height=300)
        cv.pack(fill="both", expand=True)
        say = tk.Label(win.box, bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", text=T("Point at a dot to see which item it is; click it to compare that one."))
        say.pack(fill="x", pady=4)
        st = {"rows": [], "place": None}

        def draw(*_):
            cv.delete("all")
            t = win.v["item"].get().strip()
            what, rows = self.item_peers(int(t)) if t.isdigit() else ("", [])
            st["rows"], me = rows, next((r for r in rows if str(r[0]) == t), None)
            if not me:
                win.out.configure(text=T("Pick a weapon, armour or piece of clothing with values.") if t else "", fg=G.DIM)
                return
            w, h = max(cv.winfo_width(), 700), max(cv.winfo_height(), 260)
            top, high = max(r[2] for r in rows) * 1.06, max(max(r[1] for r in rows), 1)
            px, py = lambda lv: 56 + lv / high * (w - 76), lambda p: h - 26 - p / top * (h - 44)  # noqa: E731
            for i in range(5):
                y = py(top * i / 4)
                cv.create_line(52, y, w - 10, y, fill=G.LINE)
                cv.create_text(48, y, text=f"{top * i / 4:,.0f}", anchor="e", fill=G.DIM, font=(G.UI, 8))
            for lv in range(0, high + 1, 10):
                cv.create_text(px(lv), h - 12, text=str(lv), fill=G.DIM, font=(G.UI, 8))
            for v, lv, p in sorted(rows, key=lambda r: r is me):
                r = 7 if v == me[0] else 3
                i = cv.create_oval(px(lv) - r, py(p) - r, px(lv) + r, py(p) + r, fill=G.ACCENT if r == 7 else "#7cc4ff", outline=G.TEXT if r == 7 else "")
                cv.tag_bind(i, "<Enter>", lambda _e, v=v, lv=lv, p=p: say.configure(fg=G.TEXT, text=f"{self._iname(v)} #{v}  ·  {T('level')} {lv}  ·  {p:,.0f}"))
                cv.tag_bind(i, "<Button-1>", lambda _e, v=v: win.v["item"].set(str(v)))
            near = sorted(r[2] for r in rows if abs(r[1] - me[1]) <= 5)
            place = sum(1 for p in near if p > me[2]) + 1
            st["place"] = (place, len(near))
            win.out.configure(fg=G.TEXT, text=f"{T(what)}: {me[2]:,.0f}   ·   " + M(f"place {place} of {len(near)} items within 5 levels") + "   ·   " +
                              M(f"{me[2] / near[len(near) // 2]:.2f} times the usual one"))
        self._name_hint(win, "item", self._iname)
        win.v["item"].trace_add("write", draw)
        cv.bind("<Configure>", draw)
        self.button(win.bar, "Edit…", lambda: win.v["item"].get().strip().isdigit() and self.open_editor("item", win.v["item"].get().strip()), None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        draw()
        win.draw, win.st = draw, st
        return win

    # ------------------------------------------------------------------ 226
    def open_story_check(self):
        if not self._need_db():
            return None
        quest = self.dat_file("quest.dat")[1]
        w = self._world()
        gr = self.item_graph()
        found = balance.story_problems(quest, self.dat_file("monster.dat")[1].index, {int(v) for v in self.dat_file("Item.dat")[1].index if v.lstrip("-").isdigit()},
                                       set(getattr(self, "mp_entries_stu", {}) or ()) or {int(r[0]) for r in self.db.get("maps", ([], []))[1] if str(r[0]).isdigit()},
                                       gr.from_what, w if w and w.get("monsters") else None)
        name = self.name_fn("quest")
        rows = []
        for q, kind, x in found:
            what = {"monster gone": lambda: f"#{x[0]}", "nowhere": lambda: f"{self._mname(x[0])} #{x[0]}", "item gone": lambda: f"#{x[0]}",
                    "no source": lambda: f"{self._iname(x[0])} #{x[0]}", "map gone": lambda: f"#{x[0]}", "next gone": lambda: f"#{x[0]}",
                    "levels": lambda: f"{name(x[0])} #{x[0]}: {x[1]} > {x[2]}", "loop": lambda: ""}[kind]()
            rows.append((q, T(PROBLEMS[kind]), what, name(q)))
        win = self._list_window("Can the story be finished?", "Places where a player gets stuck. The official server gives some items and quests by itself, so in an unchanged game "
                                "this list is not empty: look at the quests you changed or made.", ("quest", "problem", "what", "name"), (70, 330, 230, 330), rows, "quests")
        kinds = [T("everything")] + sorted({r[1] for r in rows})
        pick = ttk.Combobox(win.bar, values=kinds, state="readonly", width=44)
        pick.set(kinds[0])

        def show(_e=None):
            win.tree.delete(*win.tree.get_children())
            for i, r in enumerate(rows[:20000]):
                if pick.get() in (kinds[0], r[1]):
                    win.tree.insert("", "end", iid=str(i), values=r)
        pick.bind("<<ComboboxSelected>>", show)
        pick.pack(side="left", padx=8)
        win.found = found
        return win
