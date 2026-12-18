"""Tool windows of the GUI: problem check, bulk change, CSV, history, new map, server world.

Kept apart from gui.py only to keep that file readable; App inherits ToolsMixin.
"""
from __future__ import annotations

import base64
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import bulk, checks, datedit, gameedit, history, maps, names, nos, npctalk, world, zlibnos
from . import i18n
from .i18n import T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    """Colours and fonts of gui.py, looked up late (gui imports this module)."""
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
KIND_LABELS = [("item", "Items"), ("monster", "Monsters"), ("skill", "Skills"), ("buff", "Buffs"),
               ("quest", "Quests")]


class ToolsMixin:
    # ------------------------------------------------------------------ helpers
    def _need_db(self) -> bool:
        if not self.db:
            messagebox.showinfo("Database", "Build the database first (Database → Build).")
            return False
        return True

    def tool_window(self, title: str, size: str) -> tk.Toplevel:
        win = tk.Toplevel(self, bg=G.BG)
        win.title(T(title))
        win.geometry(size)
        self._tool_win = win
        return win

    def name_fn(self, kind: str):
        """vnum -> name in the database language."""
        info = gameedit.KINDS[kind]
        _, dat = self.dat_file(info["file"])
        _, lf = self.lang_file(self.db_lang or "uk", info["table"])
        cache: dict = {}

        def name(v):
            if v not in cache:
                try:
                    nk, dk = gameedit.text_keys(kind, dat.record(v))
                    text = lf.get(nk) if lf else ""
                    if kind == "quest" and lf and dk:
                        text = (lf.get(dk) or text).replace("[n]", " ")
                    cache[v] = text
                except KeyError:
                    cache[v] = ""
            return cache[v]
        return name

    def text_obj(self, arc_path: str, name: str, kind: str):
        """Editable DatFile ("record") or LangFile ("line") of any file in a text archive."""
        path, e = self._entry(arc_path, name)
        if e is None:
            raise FileNotFoundError(f"{name} is not in {os.path.basename(arc_path)}")
        key = (path, e.name)
        if key not in self.pending:
            raw = nos.decode(e)
            if kind == "record":
                obj = datedit.DatFile(raw)
            else:
                parts = e.name.split("_")
                lc = parts[2] if len(parts) > 2 else "uk"
                obj = datedit.LangFile(raw, names.ENCODINGS.get(lc, "cp1252"))
            self.pending[key] = (e, obj)
        return path, self.pending[key][1]

    def refresh_records(self, kind: str, vnums) -> None:
        vnums = list(vnums)
        for v in vnums[:-1]:
            self._after_game_edit(kind, str(v), refresh=False)
        if vnums:
            self._after_game_edit(kind, str(vnums[-1]))

    def _menu(self, widget, items) -> None:
        m = tk.Menu(self, tearoff=0, bg=G.FIELD, fg=G.TEXT, activebackground=G.ACCENT, activeforeground="#1a1406",
                    bd=0, font=(G.UI, 10))
        for it in items:
            if it is None:
                m.add_separator()
            else:
                m.add_command(label="  " + T(it[0]) + "  ", command=it[1])
        self._last_menu = m
        try:
            m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())
        finally:
            m.grab_release()

    TOOLS = [("Check for problems…", "check_problems"), ("Change many at once…", "bulk_change"), None,
             ("Export a table for Excel (CSV)…", "csv_export"), ("Import a table (CSV)…", "csv_import"), None,
             ("Quest prizes…", "open_prizes"), ("NPC dialogs…", "open_dialogs"), None,
             ("History of changes…", "open_history"), ("Server world: portals, monsters, shops…", "open_world")]

    def tools_menu(self, widget) -> None:
        self._menu(widget, [None if t is None else (t[0], getattr(self, t[1])) for t in self.TOOLS])

    def maps_menu(self, widget) -> None:
        self._menu(widget, [("New map from this one…", self.map_new_from_copy),
                            ("Server world: portals, monsters, shops…", self.open_world)])

    # ------------------------------------------------------------------ 9: check for problems
    def check_problems(self) -> None:
        if not self._need_db():
            return
        lc = self.db_lang or "uk"
        try:
            dats = {}
            for info in gameedit.KINDS.values():
                try:
                    dats[info["file"]] = self.dat_file(info["file"])[1]
                except FileNotFoundError:
                    pass
            main = {}
            for info in gameedit.KINDS.values():
                lf = self.lang_file(lc, info["table"])[1]
                if lf is not None:
                    main[info["table"]] = lf
            try:
                prize_ids = set(datedit.DatFile(nos.decode(self._entry(self.gpath("NSgtdData.NOS"),
                                                                       "qstprize.dat")[1])).vnums())
            except Exception:  # noqa: BLE001
                prize_ids = None
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Check", str(e))
            return
        others = [(c, self.gpath(f"NSlangData_{c.upper()}.NOS")) for c, _ in G.LANGS if c != lc]
        icons_path = self.gpath("NSipData.NOS")
        tables = {info["table"] for info in gameedit.KINDS.values()}
        self.busy(True, "Checking the game data…")

        def work():
            langs = {lc: main}
            for c, path in others:
                if not os.path.isfile(path):
                    continue
                got = {}
                for e in nos.read_archive(path):
                    parts = e.name[:-4].split("_", 3)
                    if len(parts) == 4 and parts[3] in tables:
                        got[parts[3]] = datedit.LangFile(nos.decode(e), names.ENCODINGS.get(c, "cp1252"))
                langs[c] = got
            icon_ids = None
            if os.path.isfile(icons_path):
                icon_ids = {e.id for e in zlibnos.read_archive(icons_path)[1]}
            return checks.run(dats, langs, lc, icon_ids, prize_ids)
        self.run_bg("checks", work)

    def _done_checks(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Check failed", str(err))
            return
        n_err = sum(1 for r in result if r["level"] == checks.ERROR)
        self.status.set(f"Check done: {n_err} errors, {len(result) - n_err} warnings")
        win = self.tool_window("Check for problems", "980x600")
        tk.Label(win, text=T("Check for problems"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=f"{n_err} " + T("errors") + f"  ·  {len(result) - n_err} " + T("warnings") + "  ·  " +
                 T("double-click a row to open it"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        chips = tk.Frame(win, bg=G.BG)
        chips.pack(fill="x", padx=16, pady=8)
        flt = tk.StringVar(value="")
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        tree = self.tree(box, ("kind", "group", "problem"), (80, 170, 640), icon_col=False)
        tree.tag_configure("error", foreground=G.RED)

        def fill():
            tree.delete(*tree.get_children())
            for i, r in enumerate(result):
                if flt.get() and r["group"] != flt.get():
                    continue
                tags = ("error",) if r["level"] == checks.ERROR else (("odd",) if i % 2 else ())
                tree.insert("", "end", iid=str(i), values=(T(r["level"]), T(r["group"]), r["text"]), tags=tags)

        def pick(group):
            flt.set("" if flt.get() == group else group)
            fill()
        for group, n in sorted(checks.summary(result).items(), key=lambda kv: -kv[1]):
            lab = self.chip(chips, f"{T(group)}  {n}", G.TEXT)
            lab.configure(cursor="hand2")
            lab.bind("<Button-1>", lambda e, g=group: pick(g))
            lab.pack(side="left", padx=(0, 6))
        if not result:
            tk.Label(chips, text=T("Nothing wrong found."), bg=G.BG, fg=G.GREEN, font=(G.UI, 11, "bold")).pack(
                side="left")

        def open_row(e=None):
            sel = tree.selection()
            if sel:
                r = result[int(sel[0])]
                if r["kind"] in gameedit.KINDS and r["vnum"] not in ("", None):
                    self.open_editor(r["kind"], str(r["vnum"]))
        tree.bind("<Double-1>", open_row)
        fill()
        win.result, win.tree, win.open_row = result, tree, open_row

    # ------------------------------------------------------------------ 8: change many at once
    def bulk_change(self) -> None:
        if not self._need_db():
            return
        win = self.tool_window("Change many at once", "860x620")
        tk.Label(win, text=T("Change many at once"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pick which records, which number and what to do with it. Preview shows the result "
                             "before anything is changed."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w",
                                                                                                  padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        labels = [T(lbl) for _, lbl in KIND_LABELS]
        start = gameedit.CAT_KIND.get(self.db_cat, "monster")
        v = {k: tk.StringVar() for k in ("kind", "lv_a", "lv_b", "name", "vn_a", "vn_b", "field", "op", "amount")}
        v["kind"].set(T(dict(KIND_LABELS)[start]))
        v["op"].set(T(bulk.OPS["percent"]))
        v["amount"].set("20")

        def lab(text, r, c):
            tk.Label(form, text=T(text), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=c, sticky="w",
                                                                                 padx=(12, 6), pady=5)

        def ent(key, r, c, w=8):
            e = ttk.Entry(form, textvariable=v[key], width=w)
            e.grid(row=r, column=c, sticky="w", padx=(0, 10))
            return e
        lab("What", 0, 0)
        kind_box = ttk.Combobox(form, textvariable=v["kind"], values=labels, state="readonly", width=14)
        kind_box.grid(row=0, column=1, sticky="w", padx=(0, 10))
        lab("Level from", 0, 2)
        ent("lv_a", 0, 3)
        lab("to", 0, 4)
        ent("lv_b", 0, 5)
        lab("Name has", 1, 0)
        ent("name", 1, 1, 18)
        lab("Number from", 1, 2)
        ent("vn_a", 1, 3)
        lab("to", 1, 4)
        ent("vn_b", 1, 5)
        lab("Field", 2, 0)
        field_box = ttk.Combobox(form, textvariable=v["field"], state="readonly", width=24)
        field_box.grid(row=2, column=1, sticky="w", padx=(0, 10))
        lab("Do", 2, 2)
        ttk.Combobox(form, textvariable=v["op"], values=[T(x) for x in bulk.OPS.values()], state="readonly",
                     width=14).grid(row=2, column=3, columnspan=2, sticky="w")
        ent("amount", 2, 5)
        state = {"fields": [], "rows": []}

        def kind_now() -> str:
            return KIND_LABELS[labels.index(v["kind"].get())][0]

        def load_fields(*_):
            kind = kind_now()
            _, dat = self.dat_file(gameedit.KINDS[kind]["file"])
            state["fields"] = bulk.field_list(kind, dat)
            field_box.configure(values=[T(lbl) for _, lbl in state["fields"]])
            want = {"monster": "hp", "item": "price"}.get(kind)
            ids = [f for f, _ in state["fields"]]
            v["field"].set(T(state["fields"][ids.index(want) if want in ids else 0][1]))
        kind_box.bind("<<ComboboxSelected>>", load_fields)
        load_fields()
        info = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10, "bold"))
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        info.pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=6)
        tree = self.tree(box, ("number", "name", "now", "after"), (80, 380, 110, 110), icon_col=False)

        def num(key):
            t = v[key].get().strip()
            return int(t) if t else None

        def run(dry: bool):
            kind = kind_now()
            path, dat = self.dat_file(gameedit.KINDS[kind]["file"])
            try:
                labels_f = [T(lbl) for _, lbl in state["fields"]]
                field = state["fields"][labels_f.index(v["field"].get())][0]
                op = list(bulk.OPS)[[T(x) for x in bulk.OPS.values()].index(v["op"].get())]
                amount = float(v["amount"].get().replace(",", ".").replace("%", ""))
                sel = bulk.select(kind, dat, num("lv_a"), num("lv_b"), v["name"].get(), self.name_fn(kind),
                                  num("vn_a"), num("vn_b"))
            except ValueError:
                messagebox.showerror("Check the numbers", "Use numbers in the level, number and amount boxes.",
                                     parent=win)
                return None
            rows = bulk.change(kind, dat, sel, field, op, amount, dry=dry)
            state["rows"] = rows
            name = self.name_fn(kind)
            tree.delete(*tree.get_children())
            for i, (vn, old, new) in enumerate(rows[:1500]):
                tree.insert("", "end", values=(vn, name(vn), f"{old:g}", f"{new:g}"), tags=("odd",) if i % 2 else ())
            done = T("changed") if not dry else T("will change")
            info.configure(text=f"{len(sel)} " + T("records match") + f"  ·  {len(rows)} {done}")
            if not dry and rows:
                self.mark_dirty(path, f"{len(rows)} × {kind}: {v['field'].get()} {v['op'].get()} {amount:g}")
                self.refresh_records(kind, [r[0] for r in rows])
            return rows
        self.button(bar, "Apply", lambda: run(False), "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Preview", lambda: run(True), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.v, win.run, win.state, win.tree = v, run, state, tree

    # ------------------------------------------------------------------ 11: CSV
    def _ask_kind(self) -> str | None:
        kind = gameedit.CAT_KIND.get(self.db_cat)
        if kind:
            return kind
        messagebox.showinfo("Table", "Open Items, Monsters, Skills, Buffs or Quests in the Database first.")
        return None

    def csv_export(self, path: str | None = None) -> str | None:
        if not self._need_db():
            return None
        kind = self._ask_kind()
        if not kind:
            return None
        _, dat = self.dat_file(gameedit.KINDS[kind]["file"])
        shown = None
        if self.db_filter.get().strip() and self.db_cat in self.db:
            col = 1 if self.db_cat == "looks" else 0
            shown = sorted({int(self.db[self.db_cat][1][int(i)][col]) for i in self.db_tree.get_children()})
        vnums = shown if shown is not None else sorted(dat.vnums())
        vnums = [x for x in vnums if str(x) in dat.index]
        if not path:
            path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=f"{kind}s.csv",
                                                filetypes=[("Table for Excel", "*.csv")])
        if not path:
            return None
        text = bulk.to_csv(kind, dat, vnums, self.name_fn(kind))
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            f.write(text)
        self.status.set(f"Saved {len(vnums):,} {kind}s to {path}")
        return path

    def csv_import(self, path: str | None = None, confirm: bool = True) -> dict | None:
        if not self._need_db():
            return None
        kind = self._ask_kind()
        if not kind:
            return None
        if not path:
            path = filedialog.askopenfilename(filetypes=[("Table", "*.csv *.txt"), ("All files", "*.*")])
        if not path:
            return None
        raw = open(path, "rb").read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1250", "replace")
        info = gameedit.KINDS[kind]
        dpath, dat = self.dat_file(info["file"])
        res = bulk.from_csv(kind, dat, text, dry=True)
        lc = self.db_lang or "uk"
        lpath, lf = self.lang_file(lc, info["table"])
        name = self.name_fn(kind)
        new_names = {}
        if kind != "quest" and lf is not None:
            for vn, nm in res["names"].items():
                nm = nm.strip()
                if nm and nm != (name(vn) or "").strip():
                    new_names[vn] = nm
        if res["errors"] and not res["changed"] and not new_names:
            messagebox.showerror("Import", "\n".join(res["errors"][:12]))
            return res
        if not res["changed"] and not new_names:
            messagebox.showinfo("Import", "The table is the same as the game data - nothing to change.")
            return res
        recs = len({c[0] for c in res["changed"]})
        msg = i18n.M(f"{len(res['changed'])} numbers in {recs} {kind}s will change"
                     + (f", and {len(new_names)} names" if new_names else "") + ".")
        if res["unknown"]:
            msg += f"\n\n{len(res['unknown'])} rows have a number that is not in the game and are skipped."
        if res["errors"]:
            msg += "\n\nSkipped cells:\n" + "\n".join(res["errors"][:8])
        if confirm and not messagebox.askokcancel("Import", msg + "\n\nApply?"):
            return res
        bulk.from_csv(kind, dat, text)
        bad = 0
        for vn, nm in new_names.items():
            nk, _ = gameedit.text_keys(kind, dat.record(vn))
            if not nk:
                continue
            try:
                lf.set(nk, nm)
            except UnicodeEncodeError:
                bad += 1
        if res["changed"]:
            self.mark_dirty(dpath, f"table import: {len(res['changed'])} numbers in {recs} {kind}s")
        if new_names and lf.changed:
            self.mark_dirty(lpath, f"table import: {len(new_names) - bad} names")
        self.refresh_records(kind, sorted({c[0] for c in res["changed"]} | set(new_names)))
        res["new_names"] = new_names
        return res

    # ------------------------------------------------------------------ 10: history
    def open_history(self) -> None:
        data = history.load(self.history_path())
        win = self.tool_window("History of changes", "1000x600")
        tk.Label(win, text=T("History of changes"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every saved change to items, monsters, skills, quests and texts. Pick rows and take "
                             "them back - also long after saving. Pictures and maps are not listed (use the .bak "
                             "file)."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=940, justify="left").pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=10)
        tree = self.tree(box, ("when", "file", "change", "state"), (160, 170, 480, 120), icon_col=False)
        rows = []
        arc_dir = self.game_dir.get()

        def obj_of(batch, ch):
            return self.text_obj(os.path.join(arc_dir, batch["archive"]), ch["file"], ch["type"])

        def fill():
            tree.delete(*tree.get_children())
            rows.clear()
            for batch in reversed(data):
                for ch in batch["changes"]:
                    try:
                        st = history.state(ch, obj_of(batch, ch)[1])
                    except Exception:  # noqa: BLE001
                        st = "?"
                    label = {"same": "in the file", "undone": "taken back", "other": "changed again"}.get(st, st)
                    rows.append((batch, ch))
                    tree.insert("", "end", iid=str(len(rows) - 1), tags=("odd",) if len(rows) % 2 else (),
                                values=(batch["time"], ch["file"], history.describe(ch), T(label)))
                    if len(rows) >= 5000:
                        return

        def back():
            sel = [rows[int(i)] for i in tree.selection()]
            if not sel:
                messagebox.showinfo("History", "Pick one or more rows first.", parent=win)
                return 0
            pairs = [(b, ch, *obj_of(b, ch)) for b, ch in sel]
            again = [p for p in pairs if history.state(p[1], p[3]) == "other"]
            if again and not messagebox.askokcancel(
                    "History", f"{len(again)} of these were changed again later. Taking them back also removes "
                    "those later changes.\n\nGo on?", parent=win):
                return 0
            n = 0
            for b, ch, path, obj in pairs:
                if history.state(ch, obj) == "undone":
                    continue
                history.revert(ch, obj)
                self.mark_dirty(path, f"took back: {history.describe(ch)[:60]}")
                n += 1
            fill()
            self.status.set(f"Took back {n} change{'s' if n != 1 else ''} - press Save to write the file"
                            if n else "These changes are already taken back.")
            return n
        self.button(bar, "Take the picked changes back", back, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        if not data:
            tk.Label(bar, text=T("Nothing saved yet - the list fills as you save changes."), bg=G.BG, fg=G.DIM,
                     font=(G.UI, 10)).pack(side="left", padx=12)
        fill()
        win.tree, win.back, win.rows = tree, back, rows

    # ------------------------------------------------------------------ 12: new map from a copy
    def map_new_from_copy(self) -> None:
        if not getattr(self, "mp_entries_stu", None) or getattr(self, "mp_id", None) is None:
            messagebox.showinfo("New map", "Load the maps and open the map you want to copy first.")
            return
        src = self.mp_id
        win = tk.Toplevel(self, bg=G.BG)
        win.title(T("New map"))
        win.transient(self)
        self._editor = win
        tk.Label(win, text=T("New map - a copy of") + f" #{src} {self._map_name(src)}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 8))
        v_num = tk.StringVar(value=str(max(self.mp_entries_stu) + 1))
        v_name = tk.StringVar(value=(self._map_name(src) or "Map") + " 2")
        for r, (label, var, w) in enumerate((("Number", v_num, 10), ("Name", v_name, 36)), start=1):
            tk.Label(win, text=T(label), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                              padx=18, pady=4)
            ttk.Entry(win, textvariable=var, width=w).grid(row=r, column=1, sticky="w", padx=(0, 18))
        tk.Label(win, bg=G.BG, fg=G.FAINT, font=(G.UI, 8), justify="left", wraplength=420,
                 text=T("Objects, light and walk grid are copied; the new map gets its own name in every language. "
                        "Your server must know the new map too.")).grid(row=3, column=0, columnspan=2, sticky="w",
                                                                        padx=18, pady=4)

        def create():
            try:
                new = int(v_num.get())
                if new < 0 or new in self.mp_entries_stu or new in self.mp_entries_tc:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Number", "Use a whole number that is not taken yet.", parent=win)
                return
            name = v_name.get().strip() or f"Map {new}"
            self.new_map(src, new, name)
            win.destroy()
        bar = tk.Frame(win, bg=G.BG)
        bar.grid(row=4, column=0, columnspan=2, sticky="e", padx=18, pady=(8, 14))
        self.button(bar, "Create", create, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Cancel", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        win.v_num, win.v_name, win.do_create = v_num, v_name, create

    def new_map(self, src: int, new: int, name: str) -> None:
        for path, table in ((self.mp_stu_path, self.mp_entries_stu), (self.mp_tc_path, self.mp_entries_tc)):
            e = table.get(src)
            if e is None:
                continue
            copy = zlibnos.ZEntry(id=new, date=e.date, size=e.size, packed=e.packed, compressed=e.compressed,
                                  raw=e.raw)
            entries = self.cache[path][1]
            entries.append(copy)
            entries.sort(key=lambda x: x.id)
            table[new] = copy
            self.mark_dirty(path, f"new map {new}")
        # name: one text key for all languages, and a line in MapIDData.dat
        lfs = [(lc, *self.lang_file(lc, "MapIDData")) for lc, _ in G.LANGS]
        lfs = [x for x in lfs if x[2] is not None]
        key = f"zts{max((x[2].next_key() for x in lfs), default=1)}e"
        for lc, lp, lf in lfs:
            try:
                lf.set(key, name)
            except UnicodeEncodeError:
                lf.set(key, name.encode("ascii", "replace").decode())
            self.mark_dirty(lp, f"name of map {new}")
        gpath, e = self._entry(self.gpath("NSgtdData.NOS"), "MapIDData.dat")
        if e is not None:
            self.flush_pending(gpath)
            self.pending.pop((gpath, e.name), None)
            text = nos.decode(e).decode("latin-1")
            e.data = nos.encode(e.is_dat, maps.add_map_row(text, new, key, src).encode("latin-1"))
            self.mark_dirty(gpath, f"map {new} in MapIDData.dat")
        if self.db and "maps" in self.db:
            self.db["maps"][1].append([str(new), str(new), name])
        self.maps_fill()
        if self.mp_list.exists(str(new)):
            self.mp_list.selection_set(str(new))
            self.mp_list.see(str(new))
        self.map_open(new)
        self.status.set(f"Map {new} “{name}” made from map {src} - press Save to write it to the files.")

    # ------------------------------------------------------------------ 6 + 7: server world
    def world_path(self) -> str:
        return os.path.join(world.folder(self.game_dir.get()), world.FILE)

    def open_world(self) -> None:
        if not self._need_db():
            return
        if not getattr(self, "mp_entries_tc", None):
            self.show("maps")
            self.maps_load()
            self.status.set("Reading the maps… open the server world again in a moment.")
            self.after(2500, lambda: getattr(self, "mp_entries_tc", None) and self.open_world())
            return
        W = world.load(self.world_path())
        win = self.tool_window("Server world", "1180x720")
        st = {"map": getattr(self, "mp_id", None) if getattr(self, "mp_id", None) in self.mp_entries_tc
              else min(self.mp_entries_tc), "sel": None, "zoom": 3, "off": (0, 0), "cells": None, "dirty": False,
              "drag": False}
        head = tk.Frame(win, bg=G.BG)
        head.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(head, text=T("Server world"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(side="left")
        tk.Label(head, text=T("Portals, monsters, NPCs, shops and recipes are not in the game files - the server "
                              "keeps them. Set them up here and export them for your server."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=820, justify="left").pack(side="left", padx=14)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        tools = tk.Frame(win, bg=G.BG)
        tools.pack(fill="x", padx=14, pady=4)
        tk.Label(tools, text=T("Map"), bg=G.BG, fg=G.DIM).pack(side="left")
        v_map = tk.StringVar(value=str(st["map"]))
        e_map = ttk.Entry(tools, textvariable=v_map, width=7)
        e_map.pack(side="left", padx=6)
        map_name = tk.Label(tools, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10, "bold"))
        map_name.pack(side="left", padx=(0, 14))
        v_tool = tk.StringVar(value="select")
        for key, label in (("select", "Select / move"), ("portal", "+ Portal"), ("monster", "+ Monster"),
                           ("npc", "+ NPC")):
            tk.Radiobutton(tools, text=T(label), value=key, variable=v_tool, indicatoron=False, bg=G.FIELD,
                           fg=G.TEXT, selectcolor=G.ACCENT, activebackground=G.FIELD, activeforeground=G.TEXT,
                           bd=0, padx=10, pady=4, font=(G.UI, 9, "bold")).pack(side="left", padx=2)
        tk.Label(tools, text=T("number for new"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(12, 4))
        v_new = tk.StringVar(value="1")
        ttk.Entry(tools, textvariable=v_new, width=7).pack(side="left")
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=14, pady=6)
        side = self.card(body, width=380)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        cv = tk.Canvas(body, bg="#14161b", highlightthickness=1, highlightbackground=G.LINE)
        cv.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(side, text=T("On this map"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9, "bold")).pack(anchor="w",
                                                                                               padx=12, pady=(10, 2))
        lbox = tk.Frame(side, bg=G.PANEL, height=190)
        lbox.pack(fill="x", padx=10)
        lbox.pack_propagate(False)
        tree = self.tree(lbox, ("what", "where"), (220, 90), icon_col=False)
        form = tk.Frame(side, bg=G.PANEL)
        form.pack(fill="both", expand=True, padx=12, pady=8)
        info = tk.Label(bar, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 10))
        colors = {"portals": G.BLUE, "monsters": G.RED, "npcs": G.GREEN}
        mon_name = self.name_fn("monster")
        item_name = self.name_fn("item")
        fvars: dict = {}

        def describe(kind, o):
            if kind == "portals":
                return f"{T('Portal')} → {o['to_map']} ({o['to_x']},{o['to_y']})"
            nm = mon_name(o["vnum"]) or "?"
            extra = f"  · {T('shop')} {len(o['shop']['items'])}" if kind == "npcs" and o.get("shop") else ""
            return f"{T('NPC') if kind == 'npcs' else T('Monster')} {o['vnum']} {nm}{extra}"

        def load_map():
            try:
                m = int(v_map.get())
            except ValueError:
                m = st["map"]
            if m not in self.mp_entries_tc:
                messagebox.showinfo("Map", f"Map {m} has no walk grid.", parent=win)
                v_map.set(str(st["map"]))
                m = st["map"]
            st["map"], st["sel"] = m, None
            st["cells"] = maps.Cells(self.mp_entries_tc[m].data())
            c = st["cells"]
            cw, ch = max(cv.winfo_width(), 400), max(cv.winfo_height(), 400)
            z = max(1, min(10, min((cw - 16) // c.w, (ch - 16) // c.h)))
            st["zoom"] = z
            st["off"] = ((cw - c.w * z) // 2, (ch - c.h * z) // 2)
            p = tk.PhotoImage(data=base64.b64encode(zlibnos.png(c.w, c.h, c.rgba())).decode())
            st["img"] = p.zoom(z) if z > 1 else p
            map_name.configure(text=f"{self._map_name(m)}   {c.w} × {c.h}")
            redraw()
            show_form()

        def redraw():
            cv.delete("all")
            ox, oy = st["off"]
            z = st["zoom"]
            cv.create_image(ox, oy, anchor="nw", image=st["img"])
            tree.delete(*tree.get_children())
            for kind, i, o in world.on_map(W, st["map"]):
                x, y = ox + o["x"] * z + z / 2, oy + o["y"] * z + z / 2
                r = max(4, z * 1.2)
                sel = st["sel"] == (kind, i)
                line = "#ffffff" if sel else "#101216"
                if kind == "portals":
                    cv.create_rectangle(x - r, y - r, x + r, y + r, fill=colors[kind], outline=line, width=2)
                elif kind == "monsters":
                    cv.create_oval(x - r, y - r, x + r, y + r, fill=colors[kind], outline=line, width=2)
                else:
                    cv.create_polygon(x, y - r - 1, x + r + 1, y + r, x - r - 1, y + r, fill=colors[kind],
                                      outline=line, width=2)
                tree.insert("", "end", iid=f"{kind}:{i}", values=(describe(kind, o), f"{o['x']}, {o['y']}"))
            if st["sel"] and tree.exists("%s:%d" % st["sel"]):
                tree.selection_set("%s:%d" % st["sel"])
            n = {k: len(W[k]) for k in ("portals", "monsters", "npcs", "recipes")}
            info.configure(text=f"{n['portals']} {T('portals')} · {n['monsters']} {T('monsters')} · {n['npcs']} NPC"
                                f" · {n['recipes']} {T('recipes')}" + ("   •  " + T("not saved") if st["dirty"] else ""))

        def cell_at(e):
            ox, oy = st["off"]
            return int((e.x - ox) // st["zoom"]), int((e.y - oy) // st["zoom"])

        def touched():
            st["dirty"] = True

        def show_form():
            for w in form.winfo_children():
                w.destroy()
            fvars.clear()
            if not st["sel"]:
                tk.Label(form, text=T("Pick a tool above and click on the map to put something there.\n\n"
                                      "Select / move: click a marker, drag it to another cell."), bg=G.PANEL,
                         fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=340).pack(anchor="w")
                return
            kind, i = st["sel"]
            o = W[kind][i]
            spec = {"portals": [("x", "x"), ("y", "y"), ("to_map", "Goes to map"), ("to_x", "at x"), ("to_y", "at y"),
                                ("type", "Type (-1 normal)")],
                    "monsters": [("x", "x"), ("y", "y"), ("vnum", "Monster number"), ("dir", "Looks (0-7)")],
                    "npcs": [("x", "x"), ("y", "y"), ("vnum", "NPC number"), ("dir", "Looks (0-7)"),
                             ("dialog", "Dialog number")]}[kind]
            tk.Label(form, text=describe(kind, o), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10, "bold"), anchor="w",
                     wraplength=340, justify="left").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))
            for n, (key, label) in enumerate(spec):
                r, c = 1 + n // 2, (n % 2) * 2
                tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=c, sticky="w",
                                                                                      pady=3)
                var = tk.StringVar(value="" if o.get(key) is None else str(o.get(key)))
                ttk.Entry(form, textvariable=var, width=8).grid(row=r, column=c + 1, sticky="w", padx=(6, 12))
                fvars[key] = var
            row = 5
            if kind == "monsters":
                var = tk.BooleanVar(value=o.get("moving", True))
                tk.Checkbutton(form, text=T("Walks around"), variable=var, bg=G.PANEL, fg=G.TEXT,
                               selectcolor=G.FIELD, activebackground=G.PANEL, activeforeground=G.TEXT,
                               highlightthickness=0).grid(row=row, column=0, columnspan=4, sticky="w")
                fvars["moving"] = var
                row += 1
            if kind == "npcs":
                tk.Label(form, text=T("Shop: item numbers, in the order of the shop slots"), bg=G.PANEL, fg=G.DIM,
                         font=(G.UI, 9)).grid(row=row, column=0, columnspan=4, sticky="w", pady=(6, 0))
                t = tk.Text(form, width=40, height=7, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                            font=(G.MONO, 9), highlightthickness=0)
                for vn in (o.get("shop") or {}).get("items", []):
                    t.insert("end", f"{vn}    # {item_name(vn)}\n")
                t.grid(row=row + 1, column=0, columnspan=4, sticky="we")
                fvars["_shop"] = t
                row += 2
            b = tk.Frame(form, bg=G.PANEL)
            b.grid(row=row, column=0, columnspan=4, sticky="w", pady=10)
            self.button(b, "Apply", apply_form, "ok", "Accent.TButton").pack(side="left")
            self.button(b, "Delete", delete_sel, "warn", "Ghost.TButton").pack(side="left", padx=8)

        def apply_form():
            if not st["sel"]:
                return
            kind, i = st["sel"]
            o = W[kind][i]
            try:
                for key, var in fvars.items():
                    if key == "_shop":
                        items = []
                        for line in var.get("1.0", "end").splitlines():
                            line = line.split("#")[0].replace(",", " ").split()
                            items += [int(x) for x in line]
                        world.set_shop(o, items, (o.get("shop") or {}).get("menu_type", 0),
                                       (o.get("shop") or {}).get("shop_type", 0))
                    elif key == "moving":
                        o[key] = bool(var.get())
                    elif key == "dialog":
                        o[key] = int(var.get()) if var.get().strip() else None
                    else:
                        o[key] = int(var.get())
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return
            touched()
            redraw()
            show_form()

        def delete_sel():
            if not st["sel"]:
                return
            kind, i = st["sel"]
            del W[kind][i]
            if kind == "npcs":
                for r in W["recipes"]:
                    if r.get("npc") == i:
                        r["npc"] = None
                    elif r.get("npc") is not None and r["npc"] > i:
                        r["npc"] -= 1
            st["sel"] = None
            touched()
            redraw()
            show_form()

        def down(e):
            x, y = cell_at(e)
            c = st["cells"]
            tool = v_tool.get()
            if tool == "select":
                best, bd = None, 9
                for kind, i, o in world.on_map(W, st["map"]):
                    d = (o["x"] - x) ** 2 + (o["y"] - y) ** 2
                    if d < bd:
                        best, bd = (kind, i), d
                st["sel"], st["drag"] = best, best is not None
                redraw()
                show_form()
                return
            if not (0 <= x < c.w and 0 <= y < c.h):
                return
            try:
                num = int(v_new.get())
            except ValueError:
                num = 1
            m = st["map"]
            if tool == "portal":
                W["portals"].append(world.portal(m, x, y, num if num in self.mp_entries_tc else m, x, y))
                st["sel"] = ("portals", len(W["portals"]) - 1)
            elif tool == "monster":
                W["monsters"].append(world.monster(m, x, y, num))
                st["sel"] = ("monsters", len(W["monsters"]) - 1)
            else:
                W["npcs"].append(world.npc(m, x, y, num))
                st["sel"] = ("npcs", len(W["npcs"]) - 1)
            touched()
            redraw()
            show_form()

        def drag(e):
            if v_tool.get() != "select" or not st["sel"] or not st["drag"]:
                return
            x, y = cell_at(e)
            c = st["cells"]
            if 0 <= x < c.w and 0 <= y < c.h:
                o = W[st["sel"][0]][st["sel"][1]]
                if (o["x"], o["y"]) != (x, y):
                    o["x"], o["y"] = x, y
                    touched()
                    redraw()

        def up(e):
            if st["drag"]:
                st["drag"] = False
                show_form()

        def pick_row(e=None):
            sel = tree.selection()
            if sel:
                kind, i = sel[0].split(":")
                if st["sel"] != (kind, int(i)):
                    st["sel"] = (kind, int(i))
                    redraw()
                    show_form()

        def save():
            world.save(self.world_path(), W)
            st["dirty"] = False
            redraw()
            self.status.set(f"Server world saved to {self.world_path()}")

        def check():
            item_ids = {int(v) for v in self.items_by if v.lstrip("-").isdigit()}
            mon_ids = set(self.dat_file("monster.dat")[1].vnums())
            cache: dict = {}

            def cells_of(m):
                if m not in cache:
                    e = self.mp_entries_tc.get(m)
                    cache[m] = maps.Cells(e.data()) if e else None
                return cache[m]
            pr = world.problems(W, cells_of, item_ids, mon_ids, set(self.mp_entries_tc))
            messagebox.showinfo("Check", "\n".join(pr[:25]) + (f"\n… +{len(pr) - 25}" if len(pr) > 25 else "")
                                if pr else "Nothing wrong found.", parent=win)
            return pr

        def export():
            out = filedialog.asksaveasfilename(defaultextension=".sql", initialfile="world.sql", parent=win,
                                               filetypes=[("SQL", "*.sql")])
            if out:
                with open(out, "w", encoding="utf-8") as f:
                    f.write(world.to_sql(W))
                world.save(os.path.splitext(out)[0] + ".json", W)
                self.status.set(f"Exported the server world to {out} (and .json next to it)")

        def import_sql(path=None):
            path = path or filedialog.askopenfilename(parent=win, filetypes=[("SQL", "*.sql *.txt"),
                                                                             ("All files", "*.*")])
            if not path:
                return None
            raw = open(path, "rb").read()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("latin-1")
            got, notes = world.from_sql(text)
            n = world.merge(W, got)
            if n:
                touched()
            redraw()
            messagebox.showinfo("Import", f"Added {n} things from the file." + ("\n\n" + "\n".join(notes[:10])
                                                                               if notes else ""), parent=win)
            return n
        win.import_sql = import_sql

        def recipes():
            rw = tk.Toplevel(win, bg=G.BG)
            rw.title(T("Recipes"))
            rw.geometry("640x460")
            tk.Label(rw, text=T("Recipes"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=14,
                                                                                               pady=(12, 0))
            tk.Label(rw, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=600,
                     text=T("One recipe per line:   made item, amount  :  ingredient amount, ingredient amount   "
                            "@ NPC number from the list (optional).   Example:  1012 1 : 2038 5, 2042 3 @ 1")).pack(
                anchor="w", padx=14)
            t = tk.Text(rw, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 10),
                        highlightthickness=0)
            t.insert("1.0", world.recipes_to_text(W))
            b = tk.Frame(rw, bg=G.BG)
            b.pack(side="bottom", fill="x", padx=14, pady=10)
            t.pack(fill="both", expand=True, padx=14, pady=8)

            def ok():
                try:
                    W["recipes"] = world.recipes_from_text(t.get("1.0", "end"))
                except ValueError as ex:
                    messagebox.showerror("Recipes", str(ex), parent=rw)
                    return
                touched()
                rw.destroy()
                redraw()
            self.button(b, "Apply", ok, "ok", "Accent.TButton").pack(side="right")
            self.button(b, "Cancel", rw.destroy, None, "Small.TButton").pack(side="right", padx=8)
            win.recipes_win, rw.text, rw.ok = rw, t, ok

        def close():
            if st["dirty"] and messagebox.askyesno("Server world", "Save the changes?", parent=win):
                save()
            win.destroy()
        self.button(bar, "Save", save, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Export SQL…", export, "export").pack(side="right", padx=8)
        self.button(bar, "Import SQL…", lambda: import_sql(), "open").pack(side="right")
        self.button(bar, "Check", check, None, "Small.TButton").pack(side="right")
        self.button(bar, "Recipes…", recipes, None, "Small.TButton").pack(side="right", padx=8)
        info.pack(side="left")
        cv.bind("<Button-1>", down)
        cv.bind("<B1-Motion>", drag)
        cv.bind("<ButtonRelease-1>", up)
        tree.bind("<<TreeviewSelect>>", pick_row)
        e_map.bind("<Return>", lambda e: load_map())
        win.protocol("WM_DELETE_WINDOW", close)
        win.after(150, load_map)
        win.W, win.st, win.cv, win.v_tool, win.v_new, win.v_map = W, st, cv, v_tool, v_new, v_map
        win.load_map, win.down, win.drag, win.up, win.apply_form, win.fvars = load_map, down, drag, up, apply_form, fvars
        win.save, win.check, win.recipes, win.delete_sel, win.export = save, check, recipes, delete_sel, export
        self.world_win = win

    # ------------------------------------------------------------------ quest prizes
    def open_prizes(self) -> None:
        if not self._need_db():
            return
        try:
            path, dat = self.dat_file("qstprize.dat")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Quest prizes", str(e))
            return
        win = self.tool_window("Quest prizes", "760x560")
        tk.Label(win, text=T("Quest prizes"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                                pady=(12, 0))
        tk.Label(win, text=T("A quest names up to four of these by number. Double-click one to change it."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        flt = tk.StringVar()
        tk.Label(top, text=T("Filter"), bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Entry(top, textvariable=flt, width=26).pack(side="left", padx=6)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("number", "what"), (90, 600), icon_col=False)
        item_name = self.name_fn("item")

        def fill(keep=None):
            tree.delete(*tree.get_children())
            q = flt.get().strip().lower()
            for n, v in enumerate(sorted(dat.vnums())):
                text = gameedit.prize_text(gameedit.prize(dat.record(v)), item_name)
                if q and q not in text.lower() and q != str(v):
                    continue
                tree.insert("", "end", iid=str(v), values=(v, text), tags=("odd",) if n % 2 else ())
            if keep and tree.exists(str(keep)):
                tree.selection_set(str(keep))
                tree.see(str(keep))

        def edit(e=None):
            sel = tree.selection()
            if sel:
                self.open_editor("prize", sel[0])

        def new():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Quest prizes", "Pick a prize to copy first.", parent=win)
                return None
            num = max(dat.vnums()) + 1
            dat.duplicate(sel[0], num)
            self.mark_dirty(path, f"new prize {num}")
            fill(num)
            self.open_editor("prize", str(num))
            return num
        self._prize_refresh = lambda v: win.winfo_exists() and fill(v)
        self.button(bar, "Edit…", edit, None, "Accent.TButton").pack(side="right")
        self.button(bar, "New from this…", new, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        tree.bind("<Double-1>", edit)
        flt.trace_add("write", lambda *a: fill())
        fill()
        win.tree, win.new, win.edit = tree, new, edit

    # ------------------------------------------------------------------ NPC dialogs
    def talk_file(self):
        path, e = self._entry(self.gpath("NSgtdData.NOS"), "npctalk.dat")
        if e is None:
            raise FileNotFoundError("npctalk.dat not found in NSgtdData.NOS")
        key = (path, e.name)
        cur = self.pending.get(key)
        if cur is None or not isinstance(cur[1], npctalk.TalkFile):
            if cur is not None:
                self.flush_pending(path)
            self.pending[key] = (e, npctalk.TalkFile(nos.decode(e)))
        return path, self.pending[key][1]

    def open_dialogs(self) -> None:
        if not self._need_db():
            return
        lc = self.db_lang or "uk"
        try:
            path, talk = self.talk_file()
            lpath, lf = self.lang_file(lc, "npctalk")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("NPC dialogs", str(e))
            return
        if lf is None:
            messagebox.showerror("NPC dialogs", f"The {lc.upper()} language file has no NPC texts.")
            return
        win = self.tool_window("NPC dialogs", "1080x660")
        tk.Label(win, text=T("NPC dialogs"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                               pady=(12, 0))
        tk.Label(win, text=T("What an NPC says and which buttons it shows. The dialog number is the one you give an "
                             "NPC in the server world."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)
        left = tk.Frame(body, bg=G.BG, width=330)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        flt = tk.StringVar()
        ttk.Entry(left, textvariable=flt).pack(fill="x", pady=(0, 6))
        dlist = self.tree(left, ("number", "title"), (70, 230), icon_col=False)
        right = tk.Frame(body, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        edit = self.card(right)
        edit.pack(side="bottom", fill="x", pady=(8, 0))
        lines = self.tree(right, ("kind", "text", "does"), (80, 420, 190), icon_col=False)
        st = {"dialog": None, "rows": []}
        v_text, v_action = tk.StringVar(), tk.StringVar()
        tk.Label(edit, text=T("Text") + f" ({lc})", bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=0, column=0,
                                                                                            sticky="w", padx=12, pady=6)
        e_text = ttk.Entry(edit, textvariable=v_text, width=70)
        e_text.grid(row=0, column=1, sticky="we", padx=(0, 12))
        tk.Label(edit, text=T("Button does"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=1, column=0, sticky="w",
                                                                                      padx=12)
        ttk.Entry(edit, textvariable=v_action, width=40).grid(row=1, column=1, sticky="w", padx=(0, 12))
        tk.Label(edit, bg=G.PANEL, fg=G.FAINT, font=(G.UI, 8), justify="left",
                 text=T(". n_talk N 0 = open page N of this dialog  ·  . n_run N 0 = run server action N  ·  "
                        ". shopping N 0 = open the shop")).grid(row=2, column=0, columnspan=2, sticky="w", padx=12,
                                                                 pady=(2, 0))
        btns = tk.Frame(edit, bg=G.PANEL)
        btns.grid(row=3, column=0, columnspan=2, sticky="w", padx=12, pady=8)
        label = {"title": "title", "page": "page", "text": "text", "tag": "tag", "button": "button", "dialog": "",
                 "other": ""}

        def fill_dialogs(keep=None):
            dlist.delete(*dlist.get_children())
            q = flt.get().strip().lower()
            for n, (num, a, b) in enumerate(talk.dialogs()):
                title = lf.get(talk.title_key(num))
                if q and q not in title.lower() and q != str(num):
                    continue
                if dlist.exists(str(num)):
                    continue
                dlist.insert("", "end", iid=str(num), values=(num, title), tags=("odd",) if n % 2 else ())
            if keep is not None and dlist.exists(str(keep)):
                dlist.selection_set(str(keep))
                dlist.see(str(keep))

        def show(keep_row=None):
            lines.delete(*lines.get_children())
            st["rows"] = []
            if st["dialog"] is None:
                return
            a, b = talk.span(st["dialog"])
            for i in range(a + 1, b):
                p = npctalk.parse(talk.lines[i])
                if p["kind"] == "other" and not talk.lines[i].strip():
                    continue
                text = lf.get(p["key"]).replace("[n]", " ") if p["key"] else p["rest"]
                if p["kind"] == "page":
                    text = f"— {T('page')} {p['rest']} —"
                does = p["rest"] if p["kind"] == "button" else (p["rest"] if p["key"] and p["rest"] else "")
                st["rows"].append(i)
                lines.insert("", "end", iid=str(i), values=(T(label.get(p["kind"], "")), text, does))
            if keep_row is not None and lines.exists(str(keep_row)):
                lines.selection_set(str(keep_row))
                lines.see(str(keep_row))

        def pick_dialog(e=None):
            sel = dlist.selection()
            if sel:
                st["dialog"] = int(sel[0])
                show()

        def pick_line(e=None):
            sel = lines.selection()
            v_text.set("")
            v_action.set("")
            if sel:
                p = npctalk.parse(talk.lines[int(sel[0])])
                v_text.set(lf.get(p["key"]).replace("[n]", "\\n") if p["key"] else "")
                v_action.set(p["rest"] if p["kind"] == "button" else "")

        def apply():
            sel = lines.selection()
            if not sel:
                return
            i = int(sel[0])
            p = npctalk.parse(talk.lines[i])
            try:
                if p["key"]:
                    new = v_text.get().replace("\\n", "\n")
                    if new != lf.get(p["key"]).replace("[n]", "\n"):
                        lf.set(p["key"], new)
                        self.mark_dirty(lpath, f"NPC text {p['key']}")
                if p["kind"] == "button" and v_action.get().strip() != p["rest"]:
                    talk.set_action(i, v_action.get())
                    self.mark_dirty(path, f"button of dialog {st['dialog']}")
            except UnicodeEncodeError as ex:
                messagebox.showerror("Character not allowed", f"The {lc} game files cannot store "
                                     f"“{v_text.get()[ex.start:ex.end]}”.", parent=win)
                return
            show(i)
            fill_dialogs(st["dialog"])

        def new_key(text: str) -> str:
            lfs = [(c, *self.lang_file(c, "npctalk")) for c, _ in G.LANGS]
            lfs = [x for x in lfs if x[2] is not None]
            key = f"zts{max(x[2].next_key() for x in lfs)}e"
            for c, lp, f in lfs:
                try:
                    f.set(key, text)
                except UnicodeEncodeError:
                    f.set(key, text.encode("ascii", "replace").decode())
                self.mark_dirty(lp, f"new NPC text {key}")
            return key

        def add(kind: str):
            if st["dialog"] is None:
                return
            sel = lines.selection()
            a, b = talk.span(st["dialog"])
            at = int(sel[0]) + 1 if sel else b
            if kind == "text":
                talk.insert(at, f"c {new_key('New text')}")
            else:
                at = b if not sel or npctalk.parse(talk.lines[int(sel[0])])["kind"] != "button" else at
                talk.insert(at, f"b {new_key('New button')}  . n_talk 100 0")
            self.mark_dirty(path, f"new {kind} in dialog {st['dialog']}")
            show(at)
            pick_line()

        def delete():
            sel = lines.selection()
            if not sel:
                return
            try:
                talk.delete(int(sel[0]))
            except ValueError:
                return
            self.mark_dirty(path, f"line removed from dialog {st['dialog']}")
            show()

        def copy_dialog():
            if st["dialog"] is None:
                return None
            num = max(n for n, _, _ in talk.dialogs()) + 1
            lfs = [(c, *self.lang_file(c, "npctalk")) for c, _ in G.LANGS]
            lfs = [x for x in lfs if x[2] is not None]
            k = max(x[2].next_key() for x in lfs)
            key_map = {}
            for old in talk.keys_of(st["dialog"]):
                key_map[old] = f"zts{k}e"
                for c, lp, f in lfs:
                    f.copy(old, key_map[old])
                k += 1
            for c, lp, f in lfs:
                self.mark_dirty(lp, f"texts of new dialog {num}")
            talk.duplicate(st["dialog"], num, key_map)
            self.mark_dirty(path, f"new dialog {num}")
            st["dialog"] = num
            fill_dialogs(num)
            show()
            return num
        self.button(btns, "Apply", apply, "ok", "Accent.TButton").pack(side="left")
        self.button(btns, "+ Text line", lambda: add("text"), None, "Small.TButton").pack(side="left", padx=(10, 2))
        self.button(btns, "+ Button", lambda: add("button"), None, "Small.TButton").pack(side="left", padx=2)
        self.button(btns, "Delete line", delete, "warn", "Ghost.TButton").pack(side="left", padx=8)
        self.button(btns, "Copy dialog", copy_dialog, None, "Small.TButton").pack(side="left", padx=8)
        edit.columnconfigure(1, weight=1)
        dlist.bind("<<TreeviewSelect>>", pick_dialog)
        lines.bind("<<TreeviewSelect>>", pick_line)
        e_text.bind("<Return>", lambda e: apply())
        flt.trace_add("write", lambda *a: fill_dialogs())
        fill_dialogs()
        win.dlist, win.lines, win.v_text, win.v_action, win.st = dlist, lines, v_text, v_action, st
        win.apply, win.add, win.delete, win.copy_dialog, win.talk = apply, add, delete, copy_dialog, talk
