"""More windows of the GUI: favourites, undo of record edits, templates, calculator, charts, drop table,
website export, patch notes, player kit, tutorial and acts, missing translations, plugins.

Kept apart from gui.py only to keep that file readable; App inherits MoreMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import (calc, datedit, extras, gameedit, gif, pixels, history, i18n, modpack, names, nos, plugins, scripts, site, sprites, worldmap,
               translate, zlibnos)
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class MoreMixin:
    MORE_TOOLS = [("Favourites and recent…", "open_marks"), ("Drop table of the whole game…", "open_drop_table"),
                  ("Charts…", "open_charts"), ("Damage calculator…", "open_calc"), None,
                  ("Website with your database…", "export_site"), ("Patch notes from the history…", "open_patch_notes"),
                  ("Missing translations…", "open_missing"), ("Tutorial script and acts…", "open_scripts"), None,
                  ("Whole character from layers…", "open_character"), ("3D models…", "open_model_catalogue")]

    # ------------------------------------------------------------------ menu, plugins
    def tools_menu(self, widget) -> None:
        if getattr(self, "simple", None) and self.simple():
            from .gui_program import SIMPLE_TOOLS
            tools = dict(self.tool_items())
            self._menu(widget, [(label, tools[label]) for label in SIMPLE_TOOLS if label in tools]
                       + [None, ("Simple mode on / off…", self.simple_toggle)])
            return
        def group(*lists):
            out: list = []
            for ls in lists:
                out += ([None] if out else []) + [None if t is None else (t[0], getattr(self, t[1])) for t in ls]
            return out
        cut = self.STAGE4_TOOLS.index(None)
        items = [("Find a tool…", self.open_tool_search), (self.AI_TOOLS[0][0], self.open_assistant), (self.STEP_TOOLS[0][0], self.open_steps)] + group(self.HELP_TOOLS + self.EXAMPLE_TOOLS) + [None,
                 ("Check my mod and the game", group(self.STAGE2_TOOLS + self.LIKEGAME_TOOLS, self.REPORT_TOOLS, self.REPORT2_TOOLS)),
                 ("Items", group(self.TREE_TOOLS[:1] + self.BALANCE_TOOLS[2:3] + self.BALANCE_TOOLS[4:] + self.TITLE_TOOLS, self.STAGE4_TOOLS[:cut])), ("Monsters and maps", group(self.PET_TOOLS[:1] + self.HOUSE_TOOLS + self.SKY_TOOLS + self.LIVING_TOOLS + self.WATER_TOOLS + self.PLANT_TOOLS + self.AIDRAW_TOOLS[1:] + self.FINER_TOOLS + self.WORKSHOP_TOOLS + self.BALANCE_TOOLS[:2], self.STAGE4_TOOLS[cut + 1:])),
                 ("Skills and buffs", group(self.SP_TOOLS + self.PET_TOOLS[1:], self.EFFECT_TOOLS, self.SKILL_TOOLS)), ("Pictures and icons", group(self.AIDRAW_TOOLS[:1] + self.BIG_TOOLS + self.CURSOR_TOOLS + self.TREE_TOOLS[1:], self.PICTURE_TOOLS)),
                 ("Characters and animations", group(self.WEAR_TOOLS + self.LOOK_TOOLS, self.FITTING_TOOLS)), ("Sounds", group(self.SOUND_TOOLS)), ("Server", group(self.KIT_TOOLS + self.TS_TOOLS + self.COIN_TOOLS + self.PARTY_TOOLS + self.RANK_TOOLS, self.SERVER_TOOLS, self.EVENT_TOOLS)), ("Mod packs", group(self.TEAM_TOOLS + self.MOD_TOOLS, self.PACK_TOOLS)), ("Quests and dialogs", group(self.STORY_TOOLS + self.BALANCE_TOOLS[3:4] + self.STAGE7_TOOLS)),
                 ("Make and change", group(self.LINE_TOOLS + self.AGAIN_TOOLS + self.EDIT2_TOOLS)), ("Database", group(self.DB_TOOLS, self.EXTRA_TOOLS)),
                 ("Texts and fonts of the game window", group(self.CLIENT_TOOLS, self.FONT_TOOLS)),
                 ("Overviews and pages", group(self.PHONE_TOOLS + self.MORE_TOOLS)), None] + group(self.TOOLS)
        items += [None] + group(self.UPDATE_TOOLS[:2]) + group(self.COMFORT_TOOLS + self.PLACE_TOOLS) + [None] + [(t[0], getattr(self, t[1])) for t in self.PROGRAM_TOOLS + self.PROBLEM_TOOLS]
        extra = getattr(self, "plugin_tools", [])
        if extra:
            items += [None] + list(extra)
        self._menu(widget, items)

    def add_tool(self, label: str, command) -> None:
        """For plugins: put an entry into the Tools menu."""
        if not hasattr(self, "plugin_tools"):
            self.plugin_tools = []
        self.plugin_tools.append((label, command))

    def load_plugins(self) -> list:
        self.plugin_result = plugins.load_all(self, G.CACHE)
        bad = [f"{n}: {r}" for n, r in self.plugin_result if r != "ok"]
        if bad:
            self.status.set("Plugin problem - " + "; ".join(bad)[:200])
        return self.plugin_result

    def plugin_folder(self) -> str:
        return plugins.folders(G.CACHE)[0]

    # ------------------------------------------------------------------ 3: several forms next to each other
    def place_editor(self, win) -> None:
        self._editors = [w for w in getattr(self, "_editors", []) if w.winfo_exists()]
        n = len(self._editors)
        self._editors.append(win)
        win.geometry(f"+{self.winfo_rootx() + 60 + (n % 6) * 46}+{self.winfo_rooty() + 40 + (n % 6) * 34}")

    # ------------------------------------------------------------------ 1: favourites and recent
    def marks(self) -> extras.Marks:
        key = self.game_dir.get()
        if getattr(self, "_marks_key", None) != key:
            self._marks_key = key
            self._marks = extras.Marks(history.path_for(G.CACHE, key).replace("history_", "marks_"))
        return self._marks

    def touch_record(self, kind: str, vnum) -> None:
        if gameedit.KINDS[kind]["cat"]:
            self.marks().touch(kind, vnum)
            self.last_edited_draw()

    def fav_toggle_selected(self) -> None:
        got = self._selected_game_object()
        if got:
            on = self.marks().toggle(*got)
            self.fav_btn.configure(text="★" if on else "☆")
            self.status.set(f"{got[0]} {got[1]} " + ("added to the favourites." if on else "taken off the favourites."))

    def fav_refresh(self) -> None:
        """Called when another row is picked in the database."""
        if not hasattr(self, "fav_btn"):
            return
        sel = self.db_tree.selection()
        on = False
        if sel and self.db_cat in gameedit.CAT_KIND:
            r = self.db[self.db_cat][1][int(sel[0])]
            on = (gameedit.CAT_KIND[self.db_cat], str(r[1] if self.db_cat == "looks" else r[0])) in self.marks().fav
        self.fav_btn.configure(text="★" if on else "☆")

    def open_marks(self) -> None:
        if not self._need_db():
            return
        win = self.tool_window("Favourites and recent", "640x520")
        tk.Label(win, text=T("Favourites and recent"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("★ in the database adds a record here. Double-click a row to open it."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        tree = self.tree(box, ("list", "kind", "number", "name"), (90, 90, 80, 320), icon_col=False)
        fns: dict = {}
        m = self.marks()
        rows = [("★", k, v) for k, v in m.fav] + [(T("recent"), k, v) for k, v in m.recent if (k, v) not in m.fav]
        for n, (where, kind, vnum) in enumerate(rows):
            if kind not in fns:
                fns[kind] = self.name_fn(kind)
            tree.insert("", "end", iid=f"{kind}:{vnum}:{n}", values=(where, T(gameedit.KINDS[kind]["title"]), vnum,
                                                                     fns[kind](int(vnum))),
                        tags=("odd",) if n % 2 else ())

        def go(e=None):
            sel = tree.selection()
            if sel:
                kind, vnum, _ = sel[0].split(":")
                self.open_editor(kind, vnum)
        tree.bind("<Double-1>", go)
        win.tree, win.go = tree, go

    # ------------------------------------------------------------------ 2: undo / redo of record edits
    def snap_record(self, kind: str, vnum) -> dict:
        """What a record and its texts look like now (taken before a change)."""
        path, dat = self.dat_file(self.kind_file(kind))
        vnum = str(vnum)
        block = dat.block(vnum) if vnum in dat.index else None
        texts = []
        table = gameedit.KINDS[kind]["table"]
        if block is not None and table:
            lpath, lf = self.lang_file(self.db_lang or "uk", table)
            if lf is not None:
                for key in gameedit.text_keys(kind, dat.record(vnum)):
                    if key and key.startswith("zts"):
                        texts.append((key, lf.raw(key)))
        return {"kind": kind, "vnum": vnum, "block": block, "texts": texts, "lang": self.db_lang or "uk"}

    def push_undo(self, before: dict) -> None:
        after = self.snap_record(before["kind"], before["vnum"])
        # texts: compare the same keys as before (plus any new ones)
        keys = {k for k, _ in before["texts"]} | {k for k, _ in after["texts"]}
        table = gameedit.KINDS[before["kind"]]["table"]
        lf = self.lang_file(before["lang"], table)[1] if table else None
        b = dict(before["texts"])
        pairs = [(k, b.get(k), lf.raw(k) if lf else None) for k in sorted(keys)]
        if before["block"] == after["block"] and all(x == y for _, x, y in pairs):
            return
        if not hasattr(self, "undo_stack"):
            self.undo_stack, self.redo_stack = [], []
        self.undo_stack.append({"kind": before["kind"], "vnum": before["vnum"], "lang": before["lang"],
                                "before": before["block"], "after": after["block"], "texts": pairs})
        del self.undo_stack[:-100]
        self.redo_stack.clear()

    def _put_state(self, entry: dict, which: str) -> None:
        kind, vnum = entry["kind"], entry["vnum"]
        path, dat = self.dat_file(self.kind_file(kind))
        block = entry[which]
        if block is None:
            if vnum in dat.index:
                dat.remove(vnum)
        else:
            dat.put_block(vnum, block)
        self.mark_dirty(path, f"{'undo' if which == 'before' else 'redo'}: {kind} {vnum}")
        table = gameedit.KINDS[kind]["table"]
        if table and entry["texts"]:
            lpath, lf = self.lang_file(entry["lang"], table)
            for key, old, new in entry["texts"]:
                want = old if which == "before" else new
                if lf is None or lf.raw(key) == want:
                    continue
                if want is None:
                    lf.remove(key)
                else:
                    lf._put(key, want)
                self.mark_dirty(lpath, f"text {key}")
        if block is None:
            self._forget_record(kind, vnum)
        elif gameedit.KINDS[kind]["cat"]:
            self._after_game_edit(kind, vnum)
        else:
            hook = getattr(self, "_list_refresh", {}).get(kind)
            if hook:
                hook(vnum)

    def undo_record(self) -> bool:
        st = getattr(self, "undo_stack", [])
        if not st:
            self.status.set("Nothing to undo.")
            return False
        e = st.pop()
        self._put_state(e, "before")
        self.redo_stack.append(e)
        self.status.set(f"Undone: {e['kind']} {e['vnum']}  (Ctrl+Y puts it back)")
        return True

    def redo_record(self) -> bool:
        st = getattr(self, "redo_stack", [])
        if not st:
            return False
        e = st.pop()
        self._put_state(e, "after")
        self.undo_stack.append(e)
        self.status.set(f"Redone: {e['kind']} {e['vnum']}")
        return True

    def _forget_record(self, kind: str, vnum: str) -> None:
        info = gameedit.KINDS[kind]
        if info["gd"]:
            self.gd.get(info["gd"], {}).pop(vnum, None)
        cats = {"item": ("items", "item_icons", "looks"), "monster": ("monsters", "drops")}.get(kind, (info["cat"],))
        for cat in cats:
            if cat and cat in self.db:
                col = 1 if cat == "looks" else 0
                self.db[cat][1][:] = [r for r in self.db[cat][1] if r[col] != vnum]
        if kind == "item":
            self.items_by.pop(vnum, None)
        elif kind == "monster":
            self.mon_by.pop(vnum, None)
        if info["cat"]:
            self.db_fill()

    # ------------------------------------------------------------------ 4: templates
    def templates(self) -> extras.Templates:
        if not hasattr(self, "_templates"):
            self._templates = extras.Templates(os.path.join(G.CACHE, "templates.json"))
        return self._templates

    def template_menu(self, widget, kind: str, fields, widgets: dict) -> None:
        tp = self.templates()

        def save():
            name = simpledialog.askstring(T("Template"), T("Name of the template"), parent=widget.winfo_toplevel())
            if name:
                self.template_save(kind, name.strip(), widgets)

        items = [("Save these values as a template…", save)]
        if tp.names(kind):
            items.append(None)
        for name in tp.names(kind):
            items.append((f"{T('Use')}: {name}", lambda n=name: self.template_apply(kind, n, widgets)))
        if tp.names(kind):
            items.append(None)
            for name in tp.names(kind):
                items.append((f"{T('Delete')}: {name}", lambda n=name: tp.remove(kind, n)))
        self._menu(widget, items)

    def template_save(self, kind: str, name: str, widgets: dict) -> dict:
        vals = {}
        for fid, w in widgets.items():
            v = w.get()
            vals[fid] = bool(v) if isinstance(w, tk.BooleanVar) else str(v)
        self.templates().put(kind, name, vals)
        self.status.set(f"Template “{name}” saved.")
        return vals

    def template_apply(self, kind: str, name: str, widgets: dict) -> int:
        """Fill the open form with the values of a template (nothing is written until Apply)."""
        n = 0
        for fid, v in self.templates().get(kind, name).items():
            if fid in widgets:
                widgets[fid].set(v)
                n += 1
        self.status.set(f"Template “{name}” put into the form - press Apply to keep it.")
        return n

    # ------------------------------------------------------------------ 5: damage calculator
    def open_calc(self) -> None:
        if not self._need_db():
            return
        win = self.tool_window("Damage calculator", "660x470")
        tk.Label(win, text=T("Damage calculator"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=620,
                 text=T("A rough estimate: base attack of the class at that level plus the weapon, minus the "
                        "monster's defence. No upgrades, skills, buffs, elements or critical hits - use it to compare "
                        "monsters, not as an exact number.")).pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        classes = [T(x) for x in calc.CLASSES.values()]
        v = {k: tk.StringVar() for k in ("cls", "level", "weapon", "monster")}
        v["cls"].set(classes[1])
        v["level"].set("30")
        got = self._selected_game_object() if self.db_cat in gameedit.CAT_KIND and self.db_tree.selection() else None
        v["monster"].set(got[1] if got and got[0] == "monster" else "1")
        v["weapon"].set(got[1] if got and got[0] == "item" else "1")
        for r, (key, label) in enumerate((("cls", "Class"), ("level", "Level"), ("weapon", "Weapon (item number)"),
                                          ("monster", "Monster number"))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                  padx=12, pady=5)
            if key == "cls":
                ttk.Combobox(form, textvariable=v[key], values=classes, state="readonly", width=18).grid(
                    row=r, column=1, sticky="w")
            else:
                ttk.Entry(form, textvariable=v[key], width=10).grid(row=r, column=1, sticky="w")
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 11), justify="left", anchor="w")
        out.pack(fill="x", padx=18, pady=6)
        item_name, mon_name = self.name_fn("item"), self.name_fn("monster")

        def run(*_):
            try:
                cls = classes.index(v["cls"].get())
                level, wv, mv = int(v["level"].get()), v["weapon"].get().strip(), v["monster"].get().strip()
            except ValueError:
                out.configure(text=T("Use whole numbers."))
                return None
            item = self.gd.get("items", {}).get(wv, {})
            mon = self.gd.get("monsters", {}).get(mv)
            if not mon:
                out.configure(text=T("There is no monster with that number."))
                return None
            res = calc.estimate(cls, level, item.get("damage_min", 0) or 0, item.get("damage_max", 0) or 0, mon)
            kind = T({"melee": "Melee", "ranged": "Ranged", "magic": "Magic"}[res["kind"]])
            out.configure(text=(
                f"{item_name(int(wv)) if wv.isdigit() else ''}  →  {mon_name(int(mv))} (lv {mon.get('level', '?')})\n\n"
                f"{T('Attack')}: {res['attack_min']:,} - {res['attack_max']:,}   ({kind})\n"
                f"{T('Defence')}: {res['defence']:,}\n"
                f"{T('One hit')}: {res['hit_min']:,} - {res['hit_max']:,}\n"
                f"HP: {res['hp']:,}   →   {T('about')} {res['hits']:,} {T('hits')}"))
            return res
        self.button(form, "Calculate", run, "ok", "Accent.TButton").grid(row=4, column=1, sticky="w", pady=8)
        for var in v.values():
            var.trace_add("write", run)
        run()
        win.v, win.run, win.out = v, run, out

    # ------------------------------------------------------------------ 6: charts
    def open_charts(self) -> None:
        if not self._need_db():
            return
        win = self.tool_window("Charts", "980x640")
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(top, text=T("Charts"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(side="left")
        labels = [T(c[1]) for c in extras.CHARTS.values()]
        v_what = tk.StringVar(value=labels[0])
        cb = ttk.Combobox(top, textvariable=v_what, values=labels, state="readonly", width=26)
        cb.pack(side="left", padx=14)
        v_log = tk.BooleanVar(value=True)
        tk.Checkbutton(top, text=T("Logarithmic scale"), variable=v_log, bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD,
                       activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0,
                       command=lambda: draw()).pack(side="left")
        info = tk.Label(win, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w")
        info.pack(fill="x", padx=16)
        cv = tk.Canvas(win, bg="#14161b", highlightthickness=1, highlightbackground=G.LINE)
        cv.pack(fill="both", expand=True, padx=16, pady=10)
        st = {"pts": [], "odd": set(), "kind": "monster", "name": None, "screen": []}

        def load(*_):
            kind, _, field = list(extras.CHARTS.values())[labels.index(v_what.get())]
            dat = self.dat_file(self.kind_file(kind))[1]
            st["kind"], st["name"] = kind, self.name_fn(kind)
            st["pts"] = extras.chart_points(kind, dat, field)
            st["odd"] = extras.outliers(st["pts"])
            draw()

        def draw(*_):
            import math
            cv.delete("all")
            pts = st["pts"]
            w, h = max(cv.winfo_width(), 400), max(cv.winfo_height(), 300)
            L, R, Tp, B = 70, 20, 16, 34
            if not pts:
                return
            xs = [p[1] for p in pts]
            ys = [p[2] for p in pts]
            x0, x1 = min(xs), max(xs) or 1
            f = (lambda y: math.log10(max(y, 1))) if v_log.get() else (lambda y: y)
            y0, y1 = (f(min(ys)) if v_log.get() else 0), f(max(ys)) or 1
            sx = lambda x: L + (x - x0) / max(1, x1 - x0) * (w - L - R)
            sy = lambda y: h - B - (f(y) - y0) / max(1e-9, y1 - y0) * (h - Tp - B)
            for k in range(6):
                yy = Tp + k * (h - Tp - B) / 5
                val = y1 - k * (y1 - y0) / 5
                val = 10 ** val if v_log.get() else val
                cv.create_line(L, yy, w - R, yy, fill="#242833")
                cv.create_text(L - 8, yy, text=f"{val:,.0f}", anchor="e", fill=G.DIM, font=(G.UI, 8))
            for lv in range(x0 - x0 % 10, x1 + 1, 10):
                if lv >= x0:
                    cv.create_text(sx(lv), h - B + 12, text=str(lv), fill=G.DIM, font=(G.UI, 8))
            cv.create_text((L + w - R) / 2, h - 8, text=T("level"), fill=G.DIM, font=(G.UI, 8))
            st["screen"] = []
            for vnum, lv, val in sorted(pts, key=lambda p: p[0] in st["odd"]):
                x, y = sx(lv), sy(val)
                odd = vnum in st["odd"]
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill=G.RED if odd else G.BLUE, outline="")
                st["screen"].append((x, y, vnum, lv, val))
            info.configure(text=f"{len(pts):,} " + T("records") + f"  ·  {len(st['odd'])} " +
                           T("far from the others of their level (red)") + "  ·  " +
                           T("move the mouse over a dot, click to open it"))

        def near(e):
            best, bd = None, 64
            for x, y, vnum, lv, val in st["screen"]:
                d = (x - e.x) ** 2 + (y - e.y) ** 2
                if d < bd:
                    best, bd = (vnum, lv, val), d
            return best

        def move(e):
            cv.delete("tip")
            p = near(e)
            if p:
                text = f"#{p[0]} {st['name'](p[0])}  ·  lv {p[1]}  ·  {p[2]:,.0f}"
                cv.create_text(min(e.x + 12, cv.winfo_width() - 240), max(e.y - 12, 12), text=text, anchor="w",
                               fill=G.TEXT, font=(G.UI, 9, "bold"), tags="tip")

        def click(e):
            p = near(e)
            if p:
                self.open_editor(st["kind"], str(p[0]))
        cb.bind("<<ComboboxSelected>>", load)
        cv.bind("<Motion>", move)
        cv.bind("<Button-1>", click)
        cv.bind("<Configure>", draw)
        win.after(150, load)
        win.st, win.load, win.v_what, win.cv = st, load, v_what, cv

    # ------------------------------------------------------------------ 7: drop table of the whole game
    def open_drop_table(self) -> None:
        if not self._need_db():
            return
        rows = extras.drop_table(self.dat_file("monster.dat")[1], self.name_fn("item"), self.name_fn("monster"))
        win = self.tool_window("Drop table", "960x620")
        tk.Label(win, text=T("Drop table of the whole game"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        flt = tk.StringVar()
        tk.Label(top, text=T("Filter"), bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Entry(top, textvariable=flt, width=28).pack(side="left", padx=6)
        info = tk.Label(top, text="", bg=G.BG, fg=G.DIM)
        info.pack(side="left", padx=10)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("item", "name", "monster", "level", "chance", "amount"), (70, 300, 280, 60, 80, 70),
                         icon_col=False)
        shown: list = []

        def fill(*_):
            tree.delete(*tree.get_children())
            q = flt.get().strip().lower()
            shown[:] = [r for r in rows if not q or q in r["item_name"].lower() or q in r["monster_name"].lower()
                        or q in (str(r["item"]), str(r["monster"]))]
            for n, r in enumerate(shown[:3000]):
                tree.insert("", "end", iid=str(n), tags=("odd",) if n % 2 else (),
                            values=(r["item"], r["item_name"], f"{r['monster']} {r['monster_name']}", r["level"],
                                    f"{r['chance']:g}%", r["amount"]))
            info.configure(text=f"{len(shown):,} " + T("drops") + (f"  ({T('first')} 3,000)" if len(shown) > 3000 else ""))

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".csv", initialfile="drops.csv", parent=win,
                                                        filetypes=[("Table for Excel", "*.csv")])
            if path:
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    f.write(extras.drops_csv(shown))
                self.status.set(f"Saved {len(shown):,} drops to {path}")
            return path

        def open_mon(e=None):
            sel = tree.selection()
            if sel:
                self.open_editor("monster", str(shown[int(sel[0])]["monster"]))
        self.button(bar, "Export a table for Excel (CSV)…", save, "export").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        tree.bind("<Double-1>", open_mon)
        flt.trace_add("write", fill)
        fill()
        win.rows, win.shown, win.save, win.flt = rows, shown, save, flt

    # ------------------------------------------------------------------ 8: website
    def export_site(self, out: str | None = None, title: str | None = None, icons: bool = True) -> dict | None:
        if not self._need_db():
            return None
        if out is None:
            title = simpledialog.askstring(T("Website"), T("Name of your server (shown at the top of the page)"),
                                           initialvalue="My server", parent=self)
            if not title:
                return None
            out = filedialog.askdirectory(title=T("Empty folder for the website"))
            if not out:
                return None
        data = site.collect(self.gd)
        w = self._world()
        if w:                                                 # the server world adds maps, shops and where monsters live
            data["maps"] = site.places(w, self._map_name, self._mname)
        icon_png = None
        if icons:
            try:
                kind, entries = zlibnos.read_archive(self.gpath("NSipData.NOS"))
                by = {e.id: e for e in entries}

                def icon_png(ident):
                    e = by.get(ident)
                    img = zlibnos.image(kind, e.data()) if e else None
                    return zlibnos.png(*img) if img and img[0] else None
            except Exception:  # noqa: BLE001
                icon_png = None
        self.busy(True, "Writing the website…")
        self.update()
        try:
            size_of = lambda m: (lambda c: (c.w, c.h) if c else None)(self.world_cells(m))  # noqa: E731
            for m in data.get("maps", []):
                m["size"] = size_of(m["id"])
            sheet = worldmap.svg(w, size_of, self._map_name, self.map_small_png, title or "My server") \
                if w and w["portals"] else ""
            res = site.build(out, title or "My server", data, icon_png, map_png=self.map_small_png, world_svg=sheet)
        finally:
            self.busy(False)
        self.status.set(f"Website written to {out}: {res['items']:,} items, {res['monsters']:,} monsters, "
                        f"{res['icons']:,} icons. Open index.html to see it.")
        return res

    # ------------------------------------------------------------------ 9: patch notes
    def open_patch_notes(self) -> None:
        data = history.load(self.history_path())
        win = self.tool_window("Patch notes", "820x620")
        tk.Label(win, text=T("Patch notes"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                               pady=(12, 0))
        tk.Label(win, text=T("What changed since the day you pick, written out for your players. Made from the "
                             "history of saved changes."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        days = sorted({b["time"][:10] for b in data})
        v_from = tk.StringVar(value=days[-1] if days else "")
        tk.Label(top, text=T("Since"), bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Combobox(top, textvariable=v_from, values=days, state="readonly", width=14).pack(side="left", padx=6)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        text = tk.Text(win, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 10),
                       highlightthickness=0, wrap="word")
        text.pack(fill="both", expand=True, padx=16)
        fns: dict = {}

        def name_of(kind, vnum):
            try:
                if kind not in fns:
                    fns[kind] = self.name_fn(kind)
                return fns[kind](int(vnum))
            except Exception:  # noqa: BLE001
                return ""

        def make(*_):
            picked = [b for b in data if b["time"][:10] >= v_from.get()]
            notes = extras.patch_notes(picked, name_of, T("Patch notes"))
            text.delete("1.0", "end")
            text.insert("1.0", notes)
            return notes

        def copy():
            self.clipboard_clear()
            self.clipboard_append(text.get("1.0", "end").strip())
            self.status.set("Copied.")

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".md", initialfile="patch-notes.md",
                                                        parent=win, filetypes=[("Text", "*.md *.txt")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text.get("1.0", "end").strip() + "\n")
            return path
        self.button(bar, "Copy", copy, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Save…", save, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        v_from.trace_add("write", make)
        make()
        win.text, win.make, win.v_from, win.save = text, make, v_from, save

    # ------------------------------------------------------------------ 10: mod pack with a description, player kit
    # ------------------------------------------------------------------ 11: tutorial script and acts
    def _special(self, name: str, cls):
        path, e = self._entry(self.gpath("NSgtdData.NOS"), name)
        if e is None:
            raise FileNotFoundError(f"{name} not found in NSgtdData.NOS")
        key = (path, e.name)
        cur = self.pending.get(key)
        if cur is None or not isinstance(cur[1], cls):
            if cur is not None:
                self.flush_pending(path)
            self.pending[key] = (e, cls(nos.decode(e)))
        return path, self.pending[key][1]

    def open_scripts(self) -> None:
        if not self._need_db():
            return
        try:
            path, tut = self._special("tutorial.dat", scripts.Tutorial)
            _, acts = self._special("act_desc.dat", scripts.Acts)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Tutorial", str(e))
            return
        lc = self.db_lang or "uk"
        win = self.tool_window("Tutorial script and acts", "960x640")
        tk.Label(win, text=T("Tutorial script and acts"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=920,
                 text=T("The beginner's tutorial is a list of steps: talk to an NPC, give a quest, wait until it is "
                        "done, pay the prize. On the right: the acts and how many parts each one has.")).pack(
            anchor="w", padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)
        right = tk.Frame(body, bg=G.BG, width=self.z(330))
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        left = tk.Frame(body, bg=G.BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        form = self.card(left)
        form.pack(side="bottom", fill="x", pady=(8, 0))
        steps = self.tree(left, ("script", "step", "does", "with", "meaning"), (60, 60, 110, 110, 280), icon_col=False)
        quest_name = self.name_fn("quest")
        _, talk_lf = self.lang_file(lc, "npctalk")
        try:
            talk = self.talk_file()[1]
        except Exception:  # noqa: BLE001
            talk = None
        v = {k: tk.StringVar() for k in ("number", "command", "args")}
        for c, (key, label, w) in enumerate((("number", "Step", 6), ("command", "Does", 14), ("args", "With", 16))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=0, column=c * 2, padx=(12, 4),
                                                                                  pady=8)
            if key == "command":
                ttk.Combobox(form, textvariable=v[key], values=list(scripts.COMMANDS), width=w).grid(row=0,
                                                                                                    column=c * 2 + 1)
            else:
                ttk.Entry(form, textvariable=v[key], width=w).grid(row=0, column=c * 2 + 1)
        st = {"rows": {}}

        def meaning(s):
            first = s["args"].split()[0] if s["args"].split() else ""
            base = T(scripts.COMMANDS.get(s["command"], ""))
            try:
                if s["command"] in ("quest", "q_complete", "q_pay") and first.isdigit():
                    return f"{base}: {quest_name(int(first))}"
                if s["command"] == "talk" and first.isdigit() and talk is not None and talk_lf is not None:
                    return f"{base}: {talk_lf.get(talk.title_key(int(first)))}"
            except Exception:  # noqa: BLE001
                pass
            return base

        def fill(keep=None):
            steps.delete(*steps.get_children())
            st["rows"] = {}
            for n, s in enumerate(tut.steps()):
                st["rows"][s["line"]] = s
                steps.insert("", "end", iid=str(s["line"]), tags=("odd",) if n % 2 else (),
                             values=(s["script"], s["number"], s["command"], s["args"], meaning(s)))
            if keep is not None and steps.exists(str(keep)):
                steps.selection_set(str(keep))
                steps.see(str(keep))

        def pick(e=None):
            sel = steps.selection()
            if sel:
                s = st["rows"][int(sel[0])]
                v["number"].set(str(s["number"]))
                v["command"].set(s["command"])
                v["args"].set(s["args"])

        def apply():
            sel = steps.selection()
            if not sel:
                return
            try:
                tut.set_step(int(sel[0]), int(v["number"].get()), v["command"].get(), v["args"].get())
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return
            if tut.changed:
                self.mark_dirty(path, "tutorial step")
            fill(int(sel[0]))

        def add():
            sel = steps.selection()
            if not sel:
                return
            s = st["rows"][int(sel[0])]
            line = tut.insert_after(int(sel[0]), s["number"] + 1, "time", "1")
            self.mark_dirty(path, "new tutorial step")
            fill(line)
            pick()

        def delete():
            sel = steps.selection()
            if sel:
                tut.delete(int(sel[0]))
                self.mark_dirty(path, "tutorial step removed")
                fill()
        b = tk.Frame(form, bg=G.PANEL)
        b.grid(row=1, column=0, columnspan=6, sticky="w", padx=12, pady=(0, 8))
        self.button(b, "Apply", apply, "ok", "Accent.TButton").pack(side="left")
        self.button(b, "+ Step after this", add, None, "Small.TButton").pack(side="left", padx=8)
        self.button(b, "Delete line", delete, "warn", "Ghost.TButton").pack(side="left")
        # acts
        apath, alf = self.lang_file(lc, "act_desc")
        tk.Label(right, text=T("Acts"), bg=G.BG, fg=G.DIM, font=(G.UI, 9, "bold")).pack(anchor="w")
        abox = tk.Frame(right, bg=G.BG, height=330)
        abox.pack(fill="x")
        abox.pack_propagate(False)
        atree = self.tree(abox, ("act", "part", "amount"), (150, 60, 70), icon_col=False)
        aform = self.card(right)
        aform.pack(fill="x", pady=8)
        av = {k: tk.StringVar() for k in ("title", "amount")}
        tk.Label(aform, text=T("Title") + f" ({lc})", bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=0, column=0,
                                                                                              padx=10, pady=4, sticky="w")
        ttk.Entry(aform, textvariable=av["title"], width=26).grid(row=0, column=1, padx=(0, 10))
        tk.Label(aform, text=T("Amount"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=1, column=0, padx=10, pady=4,
                                                                                  sticky="w")
        ttk.Entry(aform, textvariable=av["amount"], width=8).grid(row=1, column=1, sticky="w")
        ast = {"parts": {}}
        gpath = path

        def afill(keep=None):
            atree.delete(*atree.get_children())
            titles = acts.titles()
            ast["parts"] = {}
            for n, p in enumerate(acts.parts()):
                ast["parts"][p["line"]] = p
                name = alf.get(titles.get(p["act"], "")) if alf else ""
                atree.insert("", "end", iid=str(p["line"]), tags=("odd",) if n % 2 else (),
                             values=(f"{p['act']} {name}", p["part"], p["amount"]))
            if keep is not None and atree.exists(str(keep)):
                atree.selection_set(str(keep))

        def apick(e=None):
            sel = atree.selection()
            if sel:
                p = ast["parts"][int(sel[0])]
                av["amount"].set(str(p["amount"]))
                av["title"].set(alf.get(acts.titles().get(p["act"], "")) if alf else "")

        def aapply():
            sel = atree.selection()
            if not sel:
                return
            p = ast["parts"][int(sel[0])]
            try:
                acts.set_part(p["line"], p["act"], p["part"], int(av["amount"].get()))
                key = acts.titles().get(p["act"])
                if alf and key and av["title"].get() != alf.get(key):
                    alf.set(key, av["title"].get())
                    self.mark_dirty(apath, f"title of act {p['act']}")
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return
            except UnicodeEncodeError:
                messagebox.showerror("Character not allowed", f"The {lc} game files cannot store “{av['title'].get()}”.",
                                     parent=win)
                return
            if acts.changed:
                self.mark_dirty(gpath, f"act {p['act']} part {p['part']}")
            afill(p["line"])
        self.button(aform, "Apply", aapply, "ok", "Accent.TButton").grid(row=2, column=1, sticky="w", pady=8)
        steps.bind("<<TreeviewSelect>>", pick)
        atree.bind("<<TreeviewSelect>>", apick)
        fill()
        afill()
        win.steps, win.v, win.apply, win.add, win.delete, win.tut = steps, v, apply, add, delete, tut
        win.atree, win.av, win.aapply, win.acts = atree, av, aapply, acts

    # ------------------------------------------------------------------ 12: missing translations
    def _lang_tables(self, code: str) -> dict:
        """Every text table of one language as editable LangFile objects: {table: LangFile}."""
        arc = self.gpath(f"NSlangData_{code.upper()}.NOS")
        if not os.path.isfile(arc):
            return {}
        out = {}
        kind, entries = self._read_any(arc)[1:]
        for e in entries:
            parts = e.name[:-4].split("_", 3)
            if len(parts) == 4 and parts[0] == "" and parts[1] == "code":
                lf = self.lang_file(code, parts[3])[1]
                if lf is not None:
                    out[parts[3]] = lf
        return out

    def open_missing(self) -> None:
        if not self._need_db():
            return
        main_code = self.db_lang or "uk"
        others = [(c, n) for c, n in G.LANGS if c != main_code and os.path.isfile(self.gpath(f"NSlangData_{c.upper()}.NOS"))]
        if not others:
            messagebox.showinfo("Translations", "No NSlangData_*.NOS files in the game folder.")
            return
        win = self.tool_window("Missing translations", "900x600")
        tk.Label(win, text=T("Missing translations"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=860,
                 text=T("Texts the database language has and another language lacks. Fill them with the original "
                        "text so nothing shows up empty, or save them as a table, have it translated, and read it "
                        "back. Nothing is sent anywhere by this program.")).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        labels = [f"{n} ({c})" for c, n in others]
        v_lang = tk.StringVar(value=labels[0])
        cb = ttk.Combobox(top, textvariable=v_lang, values=labels, state="readonly", width=20)
        cb.pack(side="left")
        info = tk.Label(top, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10, "bold"))
        info.pack(side="left", padx=12)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("table", "key", "text"), (130, 110, 580), icon_col=False)
        st = {"rows": [], "code": None, "other": {}}
        main = self._lang_tables(main_code)

        def load(*_):
            code = others[labels.index(v_lang.get())][0]
            st["code"], st["other"] = code, self._lang_tables(code)
            st["rows"] = translate.missing(main, st["other"])
            tree.delete(*tree.get_children())
            for n, (table, key, text) in enumerate(st["rows"][:3000]):
                tree.insert("", "end", values=(table, key, text.replace("[n]", " ")), tags=("odd",) if n % 2 else ())
            info.configure(text=f"{len(st['rows']):,} " + T("texts are missing"))
            return st["rows"]

        def mark():
            for table, lf in st["other"].items():
                if lf.changed:
                    self.mark_dirty(self.gpath(f"NSlangData_{st['code'].upper()}.NOS"), f"translations ({table})")

        def fill():
            done, bad = translate.fill_from_main(st["rows"], st["other"])
            mark()
            self.status.set(f"Filled {done:,} texts with the original" + (f"; {bad} could not be stored" if bad else ""))
            load()
            return done

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".csv", parent=win,
                                                        initialfile=f"missing_{st['code']}.csv",
                                                        filetypes=[("Table for Excel", "*.csv")])
            if path:
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    f.write(translate.to_csv(st["rows"]))
                self.status.set(f"Saved {len(st['rows']):,} texts to {path}")
            return path

        def read(path=None):
            path = path or filedialog.askopenfilename(parent=win, filetypes=[("Table", "*.csv *.txt"),
                                                                             ("All files", "*.*")])
            if not path:
                return None
            raw = open(path, "rb").read()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1250", "replace")
            res = translate.from_csv(text, st["other"])
            mark()
            messagebox.showinfo("Import", f"{res['done']} texts written, {res['empty']} rows had no translation." +
                                ("\n\n" + "\n".join(f"{k}: {why}" for k, why in res["bad"][:10]) if res["bad"] else ""),
                                parent=win)
            load()
            return res
        self.button(bar, "Fill with the original text", fill, None, "Small.TButton").pack(side="right")
        self.button(bar, "Import a table (CSV)…", read, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Export a table for Excel (CSV)…", save, "export").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        cb.bind("<<ComboboxSelected>>", load)
        load()
        win.st, win.load, win.fill, win.save, win.read, win.v_lang = st, load, fill, save, read, v_lang

    # ------------------------------------------------------------------ whole character (base + layers)
    LAYER_NAMES = ("Clothes", "Hair", "Hat", "Mask, glasses", "Second weapon", "Weapon", "Extra layer")

    def open_character(self, player: bool = True):
        """A look of a player (or monster) put together from its base sprite and the layers drawn over it."""
        folder = self.game_dir.get()
        looks = self.looks_get(player)
        if not looks or not looks.index or not looks.files:
            self.status.set("The sprite index (NSpnData.NOS) and the NSppData files are needed for this." if player
                            else "The sprite index (NSmnData.NOS) and the NSmpData files are needed for this.")
            return None
        old = getattr(self, "character_win", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        win = self.tool_window("Whole character from layers", "900x720")
        win.player = player
        win.looks, win.at, win.playing, win.step = looks, 0, False, 0
        ids = [e["id"] for e in looks.index]
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(top, text=T("Whole character from layers"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            side="left")
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=720,
                 text=T("The game draws a character from a base sprite and up to 7 layers (clothes, hair, hat, "
                        "mask, weapon ...). Pick a look and the variant of every layer; Play runs the animation "
                        "of that look.")).pack(anchor="w", padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        side = self.card(body)
        side.pack(side="left", fill="y")
        view = tk.Label(body, bg=G.FIELD, bd=0)
        view.pack(side="left", fill="both", expand=True, padx=(10, 0))
        v_look = tk.StringVar(value=str(ids[0]))
        row = tk.Frame(side, bg=G.PANEL)
        row.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(row, text=T("Look"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        ent = ttk.Entry(row, textvariable=v_look, width=11)
        ent.pack(side="left", padx=6)
        # a look number is made of three parts: model (class, gender, costume ...), pose and direction
        models = sorted({i >> 16 for i in ids})
        parts_v = {k: tk.StringVar() for k in ("model", "pose", "dir")}
        part_cb = {}
        for key, label in (("model", "Model"), ("pose", "Pose"), ("dir", "Direction")):
            r = tk.Frame(side, bg=G.PANEL)
            r.pack(fill="x", padx=12, pady=2)
            tk.Label(r, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), width=13, anchor="w").pack(side="left")
            part_cb[key] = ttk.Combobox(r, textvariable=parts_v[key], state="readonly", width=24)
            part_cb[key].pack(side="left")

        def shown(kind: str, number: int) -> str:
            name = self.look_label(kind, player, number) if kind in ("m", "p") else ""
            return f"{number}  ·  {name}" if name else str(number)

        def number_of(key: str) -> int:
            return int(parts_v[key].get().split()[0])
        part_cb["model"].configure(values=[shown("m", m) for m in models])
        tk.Frame(side, bg=G.PANEL, height=8).pack()
        picks = [tk.StringVar() for _ in range(7)]
        boxes = []
        for n in range(7):
            r = tk.Frame(side, bg=G.PANEL)
            r.pack(fill="x", padx=12, pady=2)
            tk.Label(r, text=T(self.LAYER_NAMES[n]), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), width=13, anchor="w").pack(
                side="left")
            cb = ttk.Combobox(r, textvariable=picks[n], state="readonly", width=24)
            cb.pack(side="left")
            boxes.append(cb)
        info = tk.Label(side, text="", bg=G.PANEL, fg=G.FAINT, font=(G.UI, 9), justify="left", anchor="w",
                        wraplength=300)
        info.pack(fill="x", padx=12, pady=8)
        v_order, v_loop, v_smooth = tk.StringVar(), tk.BooleanVar(), tk.BooleanVar(value=False)
        orow = tk.Frame(side, bg=G.PANEL)
        orow.pack(fill="x", padx=12, pady=(0, 2))
        tk.Label(orow, text=T("Frame order"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), width=13, anchor="w").pack(side="left")
        ttk.Entry(orow, textvariable=v_order, width=26).pack(side="left")
        orow2 = tk.Frame(side, bg=G.PANEL)
        orow2.pack(fill="x", padx=12, pady=(0, 6))
        tk.Checkbutton(orow2, text=T("Loops"), variable=v_loop, bg=G.PANEL, fg=G.TEXT, selectcolor=G.FIELD,
                       activebackground=G.PANEL, activeforeground=G.TEXT, highlightthickness=0, bd=0,
                       font=(G.UI, 9)).pack(side="left")
        self.button(orow2, "Apply the order", lambda: apply_order(), None, "Small.TButton").pack(side="left", padx=8)
        self.button(orow2, "Timeline…", lambda: timeline(), None, "Small.TButton").pack(side="left")
        v_over = tk.StringVar()
        prow = tk.Frame(side, bg=G.PANEL)
        if player:
            prow.pack(fill="x", padx=12, pady=(0, 6))
        tk.Label(prow, text=T("What lies over what"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), width=17, anchor="w").pack(side="left")
        ttk.Entry(prow, textvariable=v_over, width=15).pack(side="left")
        self.button(prow, "This frame", lambda: apply_over(False), None, "Small.TButton").pack(side="left", padx=4)
        self.button(prow, "All frames", lambda: apply_over(True), None, "Small.TButton").pack(side="left")
        if player:
            tk.Label(side, text=T("The 8 parts, the lowest first: 0 head, 1 body with clothes, 2 hair, 3 hat, 4 mask, 5 second weapon, 6 weapon, 7 extra. Put 6 first and the weapon is behind the body."), bg=G.PANEL, fg=G.FAINT,
                     font=(G.UI, 8), wraplength=300, justify="left", anchor="w").pack(fill="x", padx=12, pady=(0, 6))
        nrow = tk.Frame(side, bg=G.PANEL)
        nrow.pack(fill="x", padx=12, pady=(0, 6))
        self.button(nrow, "Name the model…", lambda: name_part("model"), None, "Small.TButton").pack(side="left")
        self.button(nrow, "Name the pose…", lambda: name_part("pose"), None, "Small.TButton").pack(side="left", padx=6)
        tk.Checkbutton(side, text=T("Save twice as large, smoothed"), variable=v_smooth, bg=G.PANEL, fg=G.TEXT,
                       selectcolor=G.FIELD, activebackground=G.PANEL, activeforeground=G.TEXT, highlightthickness=0,
                       bd=0, font=(G.UI, 9)).pack(anchor="w", padx=12, pady=(0, 8))

        def chosen() -> dict:
            out = {}
            for n, cb in enumerate(boxes):
                i = cb.current()
                if cb.cget("values"):
                    out[n] = i - 1                         # first line = "none"
            return out

        def load(*_):
            try:
                look = int(v_look.get())
            except ValueError:
                return
            if look not in looks.by_id:
                info.configure(text=T("No look with this number."))
                return
            win.at = ids.index(look)
            e = looks.by_id[look]
            model = look >> 16
            poses = sorted({(i >> 8) & 255 for i in ids if i >> 16 == model})
            dirs = sorted({i & 255 for i in ids if i >> 8 == look >> 8})
            part_cb["model"].configure(values=[shown("m", m) for m in models])
            part_cb["pose"].configure(values=[shown("p", x) for x in poses])
            part_cb["dir"].configure(values=[str(x) for x in dirs])
            parts_v["model"].set(shown("m", model))
            parts_v["pose"].set(shown("p", (look >> 8) & 255))
            parts_v["dir"].set(str(look & 255))
            order, loops = looks.order(look)
            v_order.set(" ".join(str(i) for i in order))
            v_loop.set(loops)
            for n, cb in enumerate(boxes):
                cells = e["layers"][n]
                worn = self.look_item_names() if (player and self.db) else {}
                cb.configure(values=[T("none")] + [
                    f"{sel}  ·  #{key}" + (f"  ·  {worn[(n, sel)][0]}" if (n, sel) in worn else "")
                    for sel, key in cells] if cells else [])
                picks[n].set(cb.cget("values")[1] if cells else "")
            draw()

        def draw(*_):
            look = ids[win.at]
            fr = looks.frames(look, chosen())
            w, h, pics = zlibnos.compose(fr)
            win.frames, win.box = pics, (w, h)
            win.order = [i for i in looks.order(look)[0] if i < len(pics)] or list(range(len(pics)))
            win.step = 0
            parts = looks.parts(look, chosen())
            missing = [k for k in parts if looks.entry(k) is None]
            info.configure(text=f"#{look}   ·   {len(pics)} " + T("frames") + f"   ·   {w} × {h} px\n"
                           + T("sprites") + ": " + ", ".join(str(k) for k in parts)
                           + (("\n" + T("not found") + ": " + ", ".join(map(str, missing))) if missing else ""))
            show()

        def show():
            if not getattr(win, "frames", None):
                view.configure(image="")
                return
            rows = looks.draw_orders(ids[win.at]) if player else []
            at = win.order[win.step % len(win.order)]
            v_over.set(" ".join(map(str, rows[at])) if at < len(rows) else "")
            w, h = win.box
            win.photo = self.photo(w, h, win.frames[win.order[win.step % len(win.order)]], 420)
            view.configure(image=win.photo)

        def pick_part(key):
            try:
                model, pose, d = (number_of(k) for k in ("model", "pose", "dir"))
            except (ValueError, IndexError):
                return
            want = model << 16 | pose << 8 | d
            if want not in looks.by_id:                    # nearest look of that model / pose that exists
                same = [i for i in ids if i >> 16 == model and (key == "model" or (i >> 8) & 255 == pose)]
                if not same:
                    return
                want = same[0]
            v_look.set(str(want))
            load()

        def sequence() -> list[bytes]:
            return [win.frames[i] for i in win.order]

        def big(w, h, px):
            """Twice the size with smoothed edges when the box is ticked."""
            return pixels.scale2x(w, h, px) if v_smooth.get() else (w, h, px)

        def wear(layer: int, variant: int) -> bool:
            """Show a given variant (the look number of an item) in a layer. False when this look has none."""
            cells = looks.by_id[ids[win.at]]["layers"][layer]
            for i, (sel, _) in enumerate(cells):
                if sel == variant:
                    boxes[layer].current(i + 1)
                    draw()
                    return True
            return False

        def name_part(key: str, text=None):
            kind = "m" if key == "model" else "p"
            if self.look_name_dialog(kind, player, number_of(key), text):
                load()

        def sheet(path=None):
            got = self.look_sheet(looks, ids[win.at] >> 16, chosen())
            if not got:
                return None
            path = path or filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")],
                                                        initialfile=f"model_{ids[win.at] >> 16}_all.png")
            if path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*big(*got)))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path

        def apply_over(everywhere: bool):
            step = win.step
            try:
                n = self.layer_order_set(ids[win.at], [int(x) for x in v_over.get().replace(",", " ").split()],
                                         None if everywhere else win.order[win.step % len(win.order)])
            except (ValueError, IndexError) as ex:
                self.status.set(str(ex) if isinstance(ex, ValueError) and "invalid" not in str(ex) else T("Type each of the numbers 0 to 7 once, bottom first."))
                return 0
            draw()
            win.step = step
            show()
            self.status.set(M(f"Changed for {n} looks that share this list. Press Save to write the file."))
            return n
        win.apply_over, win.v_over = apply_over, v_over

        def apply_order():
            try:
                order = [int(x) for x in v_order.get().replace(",", " ").split()]
            except ValueError:
                order = []
            if not order or max(order) >= len(getattr(win, "frames", [])):
                messagebox.showerror("Animation", "Type frame numbers that exist, separated by spaces - "
                                     f"this look has frames 0 to {len(getattr(win, 'frames', [])) - 1}.", parent=win)
                return False
            done = self.animation_set(player, ids[win.at], order, v_loop.get())
            if done:
                draw()
            return done

        def timeline():
            if not getattr(win, "frames", None):
                return None

            def write(order, loop):
                v_loop.set(loop)
                v_order.set(" ".join(map(str, order)))
                return apply_order()
            return self.open_timeline(win.frames, win.box, list(win.order), v_loop.get(), write)
        win.timeline = timeline

        def save_gif():
            if not getattr(win, "frames", None):
                return None
            path = filedialog.asksaveasfilename(defaultextension=".gif", initialfile=f"look_{ids[win.at]}.gif",
                                                filetypes=[("GIF", "*.gif")])
            if path:
                w, h = win.box
                seq = sequence()
                if v_smooth.get():
                    seq = [pixels.scale2x(w, h, f)[2] for f in seq]
                    w, h = w * 2, h * 2
                with open(path, "wb") as f:
                    f.write(gif.encode(w, h, seq, 140, 1 if v_smooth.get() else 3))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path

        def save_sheet():
            if not getattr(win, "frames", None):
                return None
            path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"look_{ids[win.at]}_frames.png",
                                                filetypes=[("PNG", "*.png")])
            if path:
                w, h = win.box
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*big(*gif.sheet(w, h, win.frames))))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path

        def to_gallery():
            """Open the sprite of the first layer that is switched on (or the base) in the Gallery to replace it."""
            keys = looks.parts(ids[win.at], chosen())
            focus = win.focus_get()
            n = next((i for i, cb in enumerate(boxes) if cb is focus), None)
            key = None
            if n is not None and boxes[n].current() > 0:
                key = looks.by_id[ids[win.at]]["layers"][n][boxes[n].current() - 1][1]
            key = key if key is not None else (keys[-1] if keys else None)
            name = looks.file_of(key) if key is not None else None
            if not name:
                self.status.set("This sprite is not in the game files.")
                return None
            self._ga_want = str(key)
            self.show("gallery")
            self.gallery_open(os.path.join(folder, name))
            self.lift()
            return key

        def tick():
            if win.playing and win.winfo_exists():
                win.step += 1
                show()
                win.after(140, tick)

        def play():
            win.playing = not win.playing
            b_play.configure(text=T("Stop") if win.playing else T("Play"))
            if win.playing:
                tick()

        def move(d):
            win.at = (win.at + d) % len(ids)
            v_look.set(str(ids[win.at]))
            load()

        def save():
            if not getattr(win, "frames", None):
                return
            path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"look_{ids[win.at]}.png",
                                                filetypes=[("PNG", "*.png")])
            if path:
                w, h = win.box
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*big(w, h, win.frames[win.order[win.step % len(win.order)]])))
                self.status.set(f"Saved {os.path.basename(path)}")

        self.button(row, "◀", lambda: move(-1), None, "Small.TButton").pack(side="left")
        self.button(row, "▶", lambda: move(1), None, "Small.TButton").pack(side="left", padx=2)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=(0, 12))
        b_play = self.button(bar, "Play", play, None, "Accent.TButton")
        b_play.pack(side="left")
        self.button(bar, "Save PNG…", save, None, "Small.TButton").pack(side="left", padx=(8, 0))
        self.button(bar, "Save GIF…", save_gif, None, "Small.TButton").pack(side="left", padx=(6, 0))
        self.button(bar, "Save all frames…", save_sheet, None, "Small.TButton").pack(side="left", padx=(6, 0))
        self.button(bar, "Replace in the Gallery…", to_gallery, None, "Small.TButton").pack(side="left", padx=(6, 0))
        self.button(bar, "Monsters and NPCs" if player else "Players",
                    lambda: self.open_character(not player), None, "Small.TButton").pack(side="right")
        bar2 = tk.Frame(win, bg=G.BG)
        bar2.pack(fill="x", padx=16, pady=(0, 12))
        self.button(bar2, "All poses and directions in one picture…", sheet, None, "Small.TButton").pack(side="left")
        self.button(bar2, "Export every look as GIF…", lambda: self.export_all_looks(player), None,
                    "Small.TButton").pack(side="left", padx=6)
        ent.bind("<Return>", load)
        for cb in boxes:
            cb.bind("<<ComboboxSelected>>", draw)
        for key, cb in part_cb.items():
            cb.bind("<<ComboboxSelected>>", lambda _e, k=key: pick_part(k))
        win.load, win.draw, win.move, win.play, win.boxes, win.v_look = load, draw, move, play, boxes, v_look
        win.parts_v, win.pick_part, win.save_gif, win.save_sheet, win.to_gallery = (
            parts_v, pick_part, save_gif, save_sheet, to_gallery)
        win.wear, win.name_part, win.sheet, win.apply_order, win.v_order, win.v_loop, win.v_smooth, win.shown = (
            wear, name_part, sheet, apply_order, v_order, v_loop, v_smooth, shown)
        load()
        self.character_win = win
        return win
