"""Tool windows of the GUI: problem check, bulk change, CSV, history, new map, server world.

Kept apart from gui.py only to keep that file readable; App inherits ToolsMixin.
"""
from __future__ import annotations

import base64
import os
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import (backup, bulk, checks, datedit, effects, gameedit, history, mappoints, maps, names, nos, npctalk, patchguard, refs,
               transfer, world, zlibnos)
from . import i18n
from .i18n import M, T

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
        win.geometry(self.z_size(size))
        self.window_place(win, title, self.z_size(size))
        self._tool_win = win
        return win

    def name_fn(self, kind: str):
        """vnum -> name in the database language."""
        info = gameedit.KINDS[kind]
        _, dat = self.dat_file(self.kind_file(kind))
        _, lf = self.lang_file(self.db_lang or "uk", info["table"]) if info["table"] else (None, None)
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
        def fill(menu, entries):
            for it in entries:
                if it is None:
                    menu.add_separator()
                elif isinstance(it[1], list):                   # a group opens to the side
                    sub = tk.Menu(menu, tearoff=0, bg=G.FIELD, fg=G.TEXT, activebackground=G.ACCENT,
                                  activeforeground="#1a1406", bd=0, font=(G.UI, 10))
                    fill(sub, it[1])
                    menu.add_cascade(label="  " + T(it[0]) + "  ", menu=sub)
                else:
                    menu.add_command(label="  " + T(it[0]) + "  ", command=it[1])
        fill(m, items)
        self._last_menu = m
        try:
            m.tk_popup(widget.winfo_rootx(), widget.winfo_rooty() + widget.winfo_height())
        finally:
            m.grab_release()

    TOOLS = [("Check for problems…", "check_problems"), ("Change many at once…", "bulk_change"), None,
             ("Export a table for Excel (CSV)…", "csv_export"), ("Import a table (CSV)…", "csv_import"), None,
             ("Quest prizes…", "open_prizes"), ("NPC dialogs…", "open_dialogs"),
             ("Teams, fishing, NosMall…", "open_more_lists"), ("World map places…", "open_map_points"), None,
             ("Take records from another client…", "take_records"), ("Backups of the client…", "open_backups"),
             ("History of changes…", "open_history"), ("After a game update…", "open_after_update"),
             ("Monsters per map (server)…", "open_respawn_plan"), ("Shop preview (server)…", "open_shop_preview")]

    def maps_menu(self, widget) -> None:
        self._menu(widget, [("3D map…", self.open_map3d), ("Selected objects", [("Turn together…", self.map_turn_group),
                                                  ("Line up…", self.map_line_up),
                                                  ("Scatter copies of the object…", self.map_scatter)]),
                            ("Favourite objects…", self.open_palette), ("Show only a part…", self.map_show_layer),
                            ("Light and fog…", self.map_light), ("Numbers of the map…", self.open_map_stats), None,
                            ("Picture of the map from above…", self.map_picture),
                            ("Pictures of all maps (atlas)…", self.map_atlas),
                            ("Export the map as 3D file (OBJ)…", self.map_export_obj),
                            ("3D models…", self.open_model_catalogue),
                            ("Own 3D model from a file (OBJ, STL)…", self.open_own_model),
                            ("Objects of the map…", self.open_map_objects),
                            ("Compare with another version…", self.map_compare),
                            ("Block the cells under objects…", self.map_block_under),
                            ("Monster heat map…", self.map_heat), ("Big picture with grid and labels…", self.map_print),
                            ("Where players cannot get…", self.map_reach),
                            ("Turn the whole map…", self.map_turn), ("New empty map…", self.map_new_empty), (self.HOUSE_TOOLS[0][0], self.open_house_maker), (self.SKY_TOOLS[0][0], self.open_sky), (self.SKY_TOOLS[1][0], self.open_sign), (self.LIVING_TOOLS[0][0], self.open_living), (self.WATER_TOOLS[0][0], self.open_water), (self.PLANT_TOOLS[0][0], self.open_plant), (self.AIDRAW_TOOLS[1][0], self.open_ai_map), (self.FINER_TOOLS[0][0], self.open_finer), (self.WORKSHOP_TOOLS[0][0], self.open_model_workshop),
                            ("Own ground for this map…", self.open_own_ground),
                            ("Decorate like another map…", self.open_decorate),
                            ("Copy the walk grid of a box…", self.map_cells_copy),
                            ("Mirror the copied walk grid…", self.map_cells_mirror),
                            ("Paste the walk grid…", self.map_cells_paste),
                            ("Models no map uses…", self.open_unused_models),
                            ("Two models side by side…", self.open_models_side), None,
                            ("Pictures of the map (minimap, light)…", self.open_map_pictures),
                            ("New map from this one…", self.map_new_from_copy),
                            ("Save the whole map to a file…", self.map_box_save),
                            ("Put in a map from a file…", self.map_box_load),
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
            _, dat = self.dat_file(self.kind_file(kind))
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
            path, dat = self.dat_file(self.kind_file(kind))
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
        _, dat = self.dat_file(self.kind_file(kind))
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

    def csv_import(self, path: str | None = None, confirm: bool = True, kind: str | None = None) -> dict | None:
        if not self._need_db():
            return None
        kind = kind or self._ask_kind()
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
        dpath, dat = self.dat_file(self.kind_file(kind))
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
    def open_history(self, key: str | None = None, file: str | None = None):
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
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, before=box)
        tk.Label(top, text=T("Search"), bg=G.BG, fg=G.DIM).pack(side="left")
        v_q = tk.StringVar()
        ttk.Entry(top, textvariable=v_q, width=30).pack(side="left", padx=6)
        if key is not None:
            tk.Label(top, text=M(f"only record {key} of {file}"), bg=G.BG, fg=G.ACCENT,
                     font=(G.UI, 9, "bold")).pack(side="left", padx=10)
        tree = self.tree(box, ("when", "file", "change", "state"), (160, 170, 480, 120), icon_col=False)
        rows = []
        arc_dir = self.game_dir.get()

        def obj_of(batch, ch):
            return self.text_obj(os.path.join(arc_dir, batch["archive"]), ch["file"], ch["type"])

        def fill():
            tree.delete(*tree.get_children())
            rows.clear()
            q = v_q.get().strip().lower()
            for batch in reversed(data):
                for ch in batch["changes"]:
                    if key is not None and (str(ch["key"]) != key or (file and ch["file"].lower() != file.lower())):
                        continue
                    if q and q not in history.describe(ch).lower() and q not in ch["file"].lower() \
                            and q not in batch["time"]:
                        continue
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
        def again():
            sel = [rows[int(i)] for i in tree.selection()]
            if not sel:
                messagebox.showinfo("History", "Pick one or more rows first.", parent=win)
                return 0
            n = 0
            for b, ch in sel:
                path, obj = obj_of(b, ch)
                if history.state(ch, obj) == "same":
                    continue
                patchguard.reapply(ch, obj)
                self.mark_dirty(path, f"put in again: {history.describe(ch)[:60]}")
                n += 1
            fill()
            self.status.set(f"Put {n} changes in again - press Save to write the file"
                            if n else "These changes are in the file already.")
            return n

        def whole_save(on: bool):
            """Switch a whole save (all its changes) off or on again."""
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("History", "Pick one or more rows first.", parent=win)
                return 0
            batch = rows[int(sel[0])][0]
            ids = [str(i) for i, (b, _) in enumerate(rows) if b is batch]
            tree.selection_set(ids)
            return again() if on else back()
        self.button(bar, "Take the picked changes back", back, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Put them in again", again, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Whole save: off", lambda: whole_save(False), None, "Small.TButton").pack(side="right")
        self.button(bar, "Whole save: on", lambda: whole_save(True), None, "Small.TButton").pack(side="right", padx=8)
        win.again, win.whole_save = again, whole_save
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        if not data:
            tk.Label(bar, text=T("Nothing saved yet - the list fills as you save changes."), bg=G.BG, fg=G.DIM,
                     font=(G.UI, 10)).pack(side="left", padx=12)
        v_q.trace_add("write", lambda *_: fill())
        fill()
        win.tree, win.back, win.rows, win.v_q = tree, back, rows, v_q
        return win

    # ------------------------------------------------------------------ the map drawn from above, with textures
    def map_top_view(self, scene, ppu: float = 5.0, bounds=None):
        """(w, h, RGBA, origin) of a scene drawn from its 3D models and textures; files that are missing
        leave flat colours.  Slow (pure Python): run it in the background."""
        from . import models
        folder = self.game_path
        look = getattr(self, "_model_lookup", None) or zlibnos.Lookup()
        self._model_lookup = look
        geo = sorted(f for f in os.listdir(folder) if re.match(r"NStgData[0-9A-F]+\.NOS$", f, re.I))
        tex = sorted(f for f in os.listdir(folder) if re.match(r"NStpData[0-9A-F]+\.NOS$", f, re.I))

        def pick(files, key):
            want = files[key % len(files)] if len(files) in (4, 32) else None
            return ([want] if want else []) + [f for f in files if f != want]

        def model_of(key):
            for name in pick(geo, key):
                data = look.data(os.path.join(folder, name), key)
                if data:
                    return models.Model(data)
            return None

        def texture_of(key):
            for k in (key, key & 0xFFFFFF) if key > 0xFFFFFF else (key,):
                for name in pick(tex, k)[:1]:
                    data = look.data(os.path.join(folder, name), k)
                    if data:
                        return zlibnos.image(7, data)
            return None
        if not geo:
            raise FileNotFoundError("the model archives (NStgData) are not in the game folder")
        return models.top_view(scene, model_of, texture_of if tex else None, ppu, bounds)

    def map_picture(self):
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Map picture", "Load the maps and open a map first.")
            return None
        mid = self.mp_id
        self.busy(True, f"Drawing map {mid} from above - this takes a while…")
        self.run_bg("map_picture", lambda: (mid, self.map_top_view(self.mp_scene)))
        return mid

    def _done_map_picture(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Map picture", str(err))
            return
        mid, (w, h, rgba, _origin) = result
        win = self.tool_window("Picture of the map from above", "900x760")
        win.picture = (w, h, rgba)
        tk.Label(win, text=T("Picture of the map from above") + f"  ·  {mid}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Drawn from the 3D models and textures of the map, seen straight from above. "
                             "Parts whose texture file is missing are shown in a flat colour."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=860, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        win.photo = self.photo(w, h, rgba, 640)
        tk.Label(win, image=win.photo, bg=G.FIELD).pack(fill="both", expand=True, padx=16, pady=8)

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"map_{mid}.png",
                                                        filetypes=[("PNG", "*.png")])
            if path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(w, h, rgba))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path
        self.button(bar, "Save PNG…", save, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.save = save
        self.map_picture_win = win
        self.status.set(f"Map {mid}: {w} × {h} px")

    # ------------------------------------------------------------------ after a game update
    def update_notice(self) -> None:
        """At start: say so when an update or the launcher replaced files this tool had saved."""
        try:
            names_ = patchguard.replaced(G.CACHE, self.game_dir.get())
        except Exception:  # noqa: BLE001
            return
        if names_:
            self.status.set(f"{len(names_)} files you changed were replaced by a game update or the launcher - "
                            "see Tools, After a game update.")
            self.after(400, self.update_offer)

    def update_offer(self, ask=None) -> int:
        """44: right at the start, offer to put the lost changes in again when that is safe for all of them."""
        data_dir = self.game_dir.get()
        clean = []
        for arc in patchguard.replaced(G.CACHE, data_dir):
            if not re.match(r"NS(gtd|lang|cli|etc)Data", arc, re.I):
                continue
            try:
                mine = patchguard.lost(self.history_path(), arc,
                                       lambda ch, a=arc: self.text_obj(os.path.join(data_dir, a), ch["file"],
                                                                       ch["type"])[1])
            except Exception:  # noqa: BLE001
                continue
            clean += [(arc, ch) for ch, st in mine if st == "clean"]
        if not clean:
            return 0
        ask = ask or messagebox.askyesno
        if not ask("After a game update", f"A game update or the launcher replaced files you had changed.\n\n"
                   f"{len(clean)} of your changes can be put in again safely. Do that now?\n\n"
                   "(You still have to press Save; Tools - After a game update shows the details.)"):
            return 0
        for arc, ch in clean:
            path, obj = self.text_obj(os.path.join(data_dir, arc), ch["file"], ch["type"])
            patchguard.reapply(ch, obj)
            self.mark_dirty(path, f"again after update: {history.describe(ch)[:60]}")
        self.status.set(f"Put {len(clean)} of your changes in again (0 left out: the update changed them too) - "
                        "press Save to write the files")
        return len(clean)

    def open_after_update(self):
        data_dir = self.game_dir.get()
        win = self.tool_window("After a game update", "1000x620")
        tk.Label(win, text=T("After a game update"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("A game update or the launcher's file check writes fresh files over the ones you "
                             "changed. Here you see which files that happened to, what the update changed in them, "
                             "and you can put your own changes in again."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=940, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        head = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w")
        head.pack(fill="x", padx=16, pady=(8, 0))
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=8)
        tree = self.tree(box, ("file", "what", "change"), (190, 170, 560), icon_col=False)
        win.mine, win.files = [], []

        def obj_of(arc):
            return lambda ch: self.text_obj(os.path.join(data_dir, arc), ch["file"], ch["type"])[1]

        def fill():
            tree.delete(*tree.get_children())
            win.mine.clear()
            win.files = patchguard.replaced(G.CACHE, data_dir)
            n_new = n_changed = 0
            for arc in win.files:
                if not re.match(r"NS(gtd|lang|cli|etc)Data", arc, re.I):
                    tree.insert("", "end", values=(arc, T("replaced"), T("pictures or maps: look at them in the "
                                                                       "Gallery or the map editor")))
                    continue
                try:
                    changes = patchguard.update_changes(data_dir, arc)
                except Exception:  # noqa: BLE001
                    changes = []
                mine = patchguard.lost(self.history_path(), arc, obj_of(arc))
                own = {(c["file"], c["type"], str(c["key"])) for c, _ in mine}
                for ch, st in mine:
                    win.mine.append((arc, ch, st))
                    label = "your change - can go back in" if st == "clean" else "your change - the update changed this too"
                    tree.insert("", "end", iid=f"m{len(win.mine) - 1}", tags=("ok" if st == "clean" else "warn",),
                                values=(ch["file"], T(label), history.describe(
                                    {**ch, "old": ch["old"], "new": ch["new"]})))
                shown = 0
                for ch in changes:
                    if (ch["file"], ch["type"], str(ch["key"])) in own:
                        continue
                    n_new += ch["old"] is None
                    n_changed += ch["old"] is not None
                    if shown < 1500:
                        tree.insert("", "end", values=(ch["file"], T("game update"), history.describe(ch)))
                        shown += 1
            clean = sum(1 for m in win.mine if m[2] == "clean")
            if not win.files:
                head.configure(text=T("Nothing was replaced: the files you saved are still the way you saved them."))
            else:
                head.configure(text=M(f"Replaced files: {len(win.files)}") + "   ·   " +
                               M(f"the update added {n_new} and changed {n_changed} records or texts") + "   ·   " +
                               M(f"your changes missing now: {len(win.mine)} ({clean} can go back in)"))

        def put_back():
            n = skipped = 0
            for arc, ch, st in win.mine:
                if st != "clean":
                    skipped += 1
                    continue
                path, obj = self.text_obj(os.path.join(data_dir, arc), ch["file"], ch["type"])
                patchguard.reapply(ch, obj)
                self.mark_dirty(path, f"again after update: {history.describe(ch)[:60]}")
                n += 1
            self.status.set(f"Put {n} of your changes in again ({skipped} left out: the update changed them too) - "
                            "press Save to write the files" if n else "There is nothing to put in again.")
            fill()
            return n

        def accept():
            if not win.files:
                return []
            if not messagebox.askyesno("After a game update", "Take the files as they are now as the new starting "
                                       "point?\n\nThe old .bak files of the replaced files are deleted (they are from "
                                       "the previous game version) and the list is emptied. Your changes that are "
                                       "not put in again stay in the History.", parent=win):
                return []
            gone = patchguard.accept(G.CACHE, data_dir)
            self.status.set(f"Removed {len(gone)} old backup files; the current files are the starting point now.")
            fill()
            return gone

        tree.tag_configure("ok", foreground=G.GREEN)
        tree.tag_configure("warn", foreground=G.ACCENT)
        self.button(bar, "Put my changes in again", put_back, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Remove old backups, start from the new files", accept, None, "Small.TButton").pack(
            side="right", padx=8)
        self.button(bar, "Report of the update…", lambda: self.update_report(), None, "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.fill, win.put_back, win.accept, win.tree, win.head = fill, put_back, accept, tree, head
        return win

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
            zlibnos.place(entries, copy)
            table[new] = copy
            self.mark_dirty(path, f"new map {new}")
        # two small lists the game keeps per map (NStkData: 409 of its 779 maps, NStsData: 687; every entry the same few
        # bytes, what they switch on is not known): the new map is on them when the map it is made from is
        for small in ("NStkData.NOS", "NStsData.NOS"):
            path = os.path.join(self.game_path, small)
            if not os.path.isfile(path):
                continue
            try:
                entries = self._read_any(path)[2]
            except (OSError, ValueError):
                continue
            e = next((x for x in entries if x.id == src), None)
            if e is not None and not any(x.id == new for x in entries):
                zlibnos.place(entries, zlibnos.ZEntry(id=new, date=e.date, size=e.size, packed=e.packed,
                                                      compressed=e.compressed, raw=e.raw))
                self.mark_dirty(path, f"new map {new}")
        if not getattr(self, "_map_pictures_off", False):
            self.map_pictures_copy(src, new)
        # name: one text key for all languages, and a line in MapIDData.dat
        lfs = [(lc, *self.lang_file(lc, "MapIDData")) for lc, _ in G.LANGS]
        lfs = [x for x in lfs if x[2] is not None]
        key = f"zts{max((x[2].next_key() for x in lfs), default=1)}e"
        for lc, lp, lf in lfs:
            try:
                lf.set(key, name)
            except UnicodeEncodeError:
                lf.set(key, datedit.plain(name, lf.encoding))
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
                           ("npc", "+ NPC"), ("zone", "+ Zone of monsters")):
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
            if kind == "portals":
                self.button(b, "Make the way back", way_back, None, "Small.TButton").pack(side="left")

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

        def way_back():
            from . import servertools
            p = servertools.way_back(W, st["sel"][1], self.world_cells)
            if p:
                touched()
                redraw()
                self.status.set(M(f"The way back stands on map {p['map']} at {p['x']}, {p['y']}"))
            else:
                messagebox.showinfo("Server world", "There is no walkable cell near that place.", parent=win)
            return p
        win.way_back, win.world, win.st = way_back, W, st

        def delete_sel():
            if not st["sel"]:
                return
            kind, i = st["sel"]
            world.take_out(W, kind, i)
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
            if tool == "zone":                         # drag a box, the monsters come when the mouse is let go
                st["zone"] = (x, y)
                return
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
            if v_tool.get() == "zone" and st.get("zone"):
                x, y = cell_at(e)
                ox, oy = st["off"]
                z = st["zoom"]
                cv.delete("zonebox")
                a, b = st["zone"]
                cv.create_rectangle(ox + min(a, x) * z, oy + min(b, y) * z, ox + (max(a, x) + 1) * z,
                                    oy + (max(b, y) + 1) * z, outline=G.RED, dash=(4, 3), width=2, tags="zonebox")
                return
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
            if v_tool.get() == "zone" and st.get("zone"):
                cv.delete("zonebox")
                a, b = st.pop("zone")
                x, y = cell_at(e)
                fill_zone((a, b, x, y))
                return
            if st["drag"]:
                st["drag"] = False
                show_form()

        def fill_zone(box, count=None):
            if st["cells"] is None:
                return []
            try:
                num = int(v_new.get())
            except ValueError:
                num = 1
            if count is None:
                count = simpledialog.askinteger(T("Zone of monsters"), M(f"How many monsters {num} in this box?"),
                                                initialvalue=8, minvalue=1, maxvalue=500, parent=win)
            if not count:
                return []
            from . import servertools
            z = servertools.zone_make(W, st["cells"], st["map"], box, num, count, seed=len(W["monsters"]))
            new = [m for m in W["monsters"] if m.get("zone") == z["id"]]
            if new:
                st["sel"] = ("monsters", len(W["monsters"]) - 1)
                touched()
            redraw()
            show_form()
            self.status.set(M(f"{len(new)} monsters placed on walkable cells of the box"))
            return new
        win.fill_zone = fill_zone

        def pick_row(e=None):
            sel = tree.selection()
            if sel:
                kind, i = sel[0].split(":")
                if st["sel"] != (kind, int(i)):
                    st["sel"] = (kind, int(i))
                    redraw()
                    show_form()

        def save():
            now = world.load(self.world_path())            # other windows may have changed what this one does not show
            for k in ("music", "boxes"):
                if k in now:
                    W[k] = now[k]
            world.save(self.world_path(), W)
            st["dirty"] = False
            self.m3_touch()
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

        def pick(kind, i):
            st["sel"] = (kind, i)
            redraw()
            show_form()
        win.pick = pick
        win.save, win.check, win.recipes, win.delete_sel, win.export = save, check, recipes, delete_sel, export
        self.world_win = win

    # ------------------------------------------------------------------ lists of things without a database page
    LISTS = {"prize": ("Quest prizes", "A quest names up to four of these by number. Double-click one to change it."),
             "team": ("Teams", "Sets of four pets or partners that give a buff when they are all owned."),
             "fish": ("Fishing spots", "Where fish can be caught, from which level, and what comes out."),
             "mall": ("NosMall offers", "The offers of the item shop, for the language of the database.")}

    def open_prizes(self) -> None:
        self.open_record_list("prize")

    def open_more_lists(self) -> None:
        win = tk.Toplevel(self, bg=G.BG)
        win.title(T("More lists"))
        win.transient(self)
        for kind in ("team", "fish", "mall"):
            self.button(win, self.LISTS[kind][0], lambda k=kind: (win.destroy(), self.open_record_list(k)), None,
                        "TButton").pack(fill="x", padx=18, pady=6, ipadx=30)
        self._more_win = win

    def _describe(self, kind: str, dat, v, item_name, mon_name) -> str:
        rec = dat.record(v)
        if kind == "prize":
            return gameedit.prize_text(gameedit.prize(rec), item_name)
        if kind == "team":
            t = gameedit.team(rec)
            return f"{self.name_fn('team')(v)}:  " + ", ".join(mon_name(m) or str(m) for m in t["members"] if m > 0)
        if kind == "fish":
            f = gameedit.fish(rec)
            maps_ = [dat.get_at(i, 3) for i in dat.lines_of(v, "MAP")]
            return (f"level {f['level_min']}-{f['level_max']} · maps {', '.join(maps_)} · "
                    f"{len(dat.lines_of(v, 'ITEM'))} fish, {len(dat.lines_of(v, 'BASIC'))} other")
        m = gameedit.mall(rec)
        return f"{self.name_fn('mall')(v)}  ·  item {m['item']} {item_name(m['item'])}"

    def open_record_list(self, kind: str) -> None:
        if not self._need_db():
            return
        title, sub = self.LISTS[kind]
        try:
            path, dat = self.dat_file(self.kind_file(kind))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(title, str(e))
            return
        win = self.tool_window(title, "820x560")
        tk.Label(win, text=T(title), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                      pady=(12, 0))
        tk.Label(win, text=T(sub), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        flt = tk.StringVar()
        tk.Label(top, text=T("Filter"), bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Entry(top, textvariable=flt, width=26).pack(side="left", padx=6)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("number", "what"), (90, 660), icon_col=False)
        item_name, mon_name = self.name_fn("item"), self.name_fn("monster")
        texts: dict = {}

        def fill(keep=None, redo=None):
            if redo is not None:
                texts.pop(int(redo), None)
            tree.delete(*tree.get_children())
            q = flt.get().strip().lower()
            for n, v in enumerate(sorted(dat.vnums())):
                if v not in texts:
                    try:
                        texts[v] = self._describe(kind, dat, v, item_name, mon_name)
                    except Exception:  # noqa: BLE001
                        texts[v] = "?"
                if q and q not in texts[v].lower() and q != str(v):
                    continue
                tree.insert("", "end", iid=str(v), values=(v, texts[v]), tags=("odd",) if n % 2 else ())
            if keep is not None and tree.exists(str(keep)):
                tree.selection_set(str(keep))
                tree.see(str(keep))

        def edit(e=None):
            sel = tree.selection()
            if sel:
                self.open_editor(kind, sel[0])

        def new():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo(title, "Pick a row to copy first.", parent=win)
                return None
            num = max(dat.vnums()) + 1
            dat.duplicate(sel[0], num)
            self.mark_dirty(path, f"new {kind} {num}")
            fill(num)
            self.open_editor(kind, str(num))
            return num

        def used():
            sel = tree.selection()
            if sel:
                self.where_used(kind, sel[0])
        if not hasattr(self, "_list_refresh"):
            self._list_refresh = {}
        self._list_refresh[kind] = lambda v: win.winfo_exists() and fill(v, v)
        self.button(bar, "Edit…", edit, None, "Accent.TButton").pack(side="right")
        if kind != "mall":
            self.button(bar, "New from this…", new, None, "Small.TButton").pack(side="right", padx=8)
        if kind == "prize":
            self.button(bar, "Where used…", used, None, "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        tree.bind("<Double-1>", edit)
        flt.trace_add("write", lambda *a: fill())
        fill()
        win.tree, win.new, win.edit = tree, new, edit

    def mall_copy_numbers(self, vnum, fields, new: dict, changed: list) -> None:
        """The NosMall has one file per language: write the same numbers into the others."""
        lc = self.db_lang or "uk"
        for code, _ in G.LANGS:
            if code == lc:
                continue
            try:
                path, other = self.dat_file(f"{code}_nosmall.dat")
            except FileNotFoundError:
                continue
            if str(vnum) not in other.index:
                continue
            old = gameedit.read(other, vnum, fields)
            if gameedit.apply(other, vnum, fields, old, {k: new[k] for k in changed if k in new}):
                self.mark_dirty(path, f"mall {vnum} ({code})")

    # ------------------------------------------------------------------ 1: effects (BCards)
    def effect_names(self) -> effects.Names:
        try:
            return effects.Names(self.dat_file("BCard.dat")[1], self.lang_file(self.db_lang or "uk", "BCard")[1])
        except Exception:  # noqa: BLE001
            return effects.Names(None, None)

    def open_effects(self, kind: str, vnum) -> None:
        path, dat = self.dat_file(self.kind_file(kind))
        rows = effects.read(dat, kind, vnum)
        nm = self.effect_names()
        win = tk.Toplevel(self, bg=G.BG)
        win.title(T("Effects"))
        self._effects_win = win
        tk.Label(win, text=T("Effects") + f" - {T(gameedit.KINDS[kind]['title'])} #{vnum} {self.name_fn(kind)(int(vnum))}",
                 bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=880,
                 text=T("Each row is one effect: its type, a variant (0-4) and up to three numbers. Type 0 = empty. "
                        "The sentence on the right is what the game says about it. The files keep four times the number: 40 means 10.")).pack(anchor="w", padx=16)
        grid = self.card(win)
        grid.pack(fill="both", expand=True, padx=16, pady=10)
        if not rows:
            tk.Label(grid, text=T("This record has no effect slots."), bg=G.PANEL, fg=G.DIM).grid(padx=12, pady=12)
        names = rows[0]["names"] if rows else ()
        tk.Label(grid, text="", bg=G.PANEL).grid(row=0, column=0)
        for c, n in enumerate(names):
            tk.Label(grid, text=T(n), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=0, column=c + 1, padx=4, pady=(8, 2))
        cells, labels = [], []

        def label_of(vals, row):
            t = vals[row["names"].index("type")]
            v = vals[row["names"].index("variant")]
            return "" if effects.is_empty(vals, row["names"]) else (nm.say(row["names"], vals, self._any_name) or nm.of(t, v)
                                                                     or f"{T('type')} {t}")
        for r, row in enumerate(rows):
            if row["names"] != names:
                names = row["names"]
            tk.Label(grid, text=T(row["slot"].rsplit(" ", 1)[0]) + " " + row["slot"].rsplit(" ", 1)[1], bg=G.PANEL,
                     fg=G.TEXT, font=(G.UI, 9)).grid(row=r + 1, column=0, sticky="w", padx=(12, 8), pady=2)
            vs = []
            for c, v in enumerate(row["values"]):
                var = tk.StringVar(value=str(v))
                ttk.Entry(grid, textvariable=var, width=8).grid(row=r + 1, column=c + 1, padx=3)
                vs.append(var)
            lab = tk.Label(grid, text=label_of(row["values"], row), bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 9), anchor="w",
                           width=62, wraplength=440, justify="left")
            lab.grid(row=r + 1, column=len(row["values"]) + 1, sticky="w", padx=(10, 12))
            cells.append(vs)
            labels.append(lab)

        def types():
            tw = tk.Toplevel(win, bg=G.BG)
            tw.title(T("Effect types"))
            tw.geometry("520x520")
            box = tk.Frame(tw, bg=G.BG)
            box.pack(fill="both", expand=True, padx=12, pady=12)
            t = self.tree(box, ("number", "name"), (70, 400), icon_col=False)
            for n, (num, name) in enumerate(nm.all_types()):
                t.insert("", "end", values=(num, name), tags=("odd",) if n % 2 else ())

        def apply(close=True):
            try:
                new = [[int(v.get()) for v in vs] for vs in cells]
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return 0
            n = 0
            snap = self.snap_record(kind, vnum)
            for row, vals, lab in zip(rows, new, labels):
                if effects.write(dat, row, vals):
                    row["values"] = vals
                    n += 1
                lab.configure(text=label_of(vals, row))
            if n:
                self.push_undo(snap)
                self.mark_dirty(path, f"effects of {kind} {vnum}")
                if gameedit.KINDS[kind]["cat"]:
                    self._after_game_edit(kind, str(vnum))
            if close:
                win.destroy()
            return n

        def put(etype, variant, first, second):
            for row, vs in zip(rows, cells):
                if effects.is_empty([int(v.get() or 0) if v.get().lstrip("-").isdigit() else 0 for v in vs], row["names"]):
                    new = dict(zip(row["names"], [0] * len(vs)))
                    new.update({"type": etype, "variant": variant, "first value": first, "second value": second})
                    for v, n in zip(vs, row["names"]):
                        v.set(str(new[n]))
                    labels[rows.index(row)].configure(text=label_of([int(v.get()) for v in vs], row))
                    return True
            messagebox.showinfo("Effects", "All slots of this record are used. Set the type of one to 0 first.", parent=win)
            return False
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=(0, 14))
        self.button(bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Cancel", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Add an effect in words…", lambda: self.effect_picker(win, put), None, "Small.TButton").pack(side="left")
        self.button(bar, "List of effect types…", types, None, "Small.TButton").pack(side="left", padx=8)
        win.put = put
        win.cells, win.apply, win.labels = cells, apply, labels

    # ------------------------------------------------------------------ 7 + 6: where used, delete
    def _all_dats(self) -> dict:
        out = {}
        for f in ("Item.dat", "monster.dat", "quest.dat", "qstprize.dat", "Skill.dat", "Card.dat", "team.dat"):
            try:
                out[f] = self.dat_file(f)[1]
            except Exception:  # noqa: BLE001
                pass
        return out

    def usage_of(self, kind: str, vnum) -> list[str]:
        fns = {k: self.name_fn(k) for k in ("item", "monster", "skill", "buff", "quest")}
        w = world.load(self.world_path()) if os.path.isfile(self.world_path()) else None
        rows = refs.usage(kind, int(vnum), self._all_dats(), w, lambda k, v: fns[k](int(v)) if k in fns else "")
        if kind == "buff":
            for k, v in effects.given_buffs(self._dats4(), self.effect_names()).get(int(vnum), []):
                rows.append(f"given, needed or removed by {k} {v} {fns[k](int(v))}")
        return rows

    def where_used_selected(self) -> None:
        got = self._selected_game_object()
        if got:
            self.where_used(*got)

    def where_used(self, kind: str, vnum) -> list[str]:
        rows = self.usage_of(kind, vnum)
        win = self.tool_window("Where used", "640x460")
        name = self.name_fn(kind)(int(vnum)) if gameedit.KINDS[kind]["table"] or kind == "prize" else ""
        tk.Label(win, text=f"{T(gameedit.KINDS[kind]['title'])} #{vnum} {name}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=(f"{len(rows)} " + T("places use it")) if rows else T("Nothing else in the game data uses it."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        t = self.tree(box, ("where",), (580,), icon_col=False)
        for n, r in enumerate(rows):
            t.insert("", "end", values=(r,), tags=("odd",) if n % 2 else ())
        win.rows = rows
        return rows

    def delete_selected(self) -> bool:
        got = self._selected_game_object()
        return bool(got) and self.delete_record(*got)

    def delete_record(self, kind: str, vnum) -> bool:
        vnum = str(vnum)
        path, dat = self.dat_file(self.kind_file(kind))
        if vnum not in dat.index:
            return False
        rows = self.usage_of(kind, vnum)
        name = self.name_fn(kind)(int(vnum))
        msg = f"Delete {kind} {vnum} {name}?"
        if rows:
            msg += (f"\n\nIt is still used in {len(rows)} places:\n" + "\n".join("• " + r for r in rows[:8])
                    + ("\n…" if len(rows) > 8 else "") + "\n\nThose places will point at nothing.")
        if not messagebox.askyesno("Delete", msg):
            return False
        snap = self.snap_record(kind, vnum)
        dat.remove(vnum)
        self.push_undo(snap)
        self.mark_dirty(path, f"deleted {kind} {vnum}")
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
        for key, (_, _, cnt) in self.cat_rows.items():
            cnt.configure(text=f"{len(self.db.get(key, ([], []))[1]):,}")
        self.db_fill()
        return True

    # ------------------------------------------------------------------ 8: take records from another client
    def take_records(self, other: str | None = None) -> None:
        if not self._need_db():
            return
        other = other or filedialog.askdirectory(title="NostaleData folder of the client to take records from")
        if not other:
            return
        if os.path.isdir(os.path.join(other, "NostaleData")):
            other = os.path.join(other, "NostaleData")
        gtd = os.path.join(other, "NSgtdData.NOS")
        if not os.path.isfile(gtd):
            messagebox.showerror("Not found", f"{gtd} not found.\n\nChoose the NostaleData folder on the Home page.")
            return
        win = self.tool_window("Take records from another client", "900x600")
        tk.Label(win, text=T("Take records from another client"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=other, bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        labels = [T(lbl) for _, lbl in KIND_LABELS]
        v_kind = tk.StringVar(value=labels[0])
        kb = ttk.Combobox(top, textvariable=v_kind, values=labels, state="readonly", width=16)
        kb.pack(side="left")
        info = tk.Label(top, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10, "bold"))
        info.pack(side="left", padx=12)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("number", "name", "state"), (90, 520, 120), icon_col=False)
        src_entries = {e.name: e for e in nos.read_archive(gtd)}
        st = {"src": None, "langs": {}, "kind": None}

        def src_lang(code, table):
            key = (code, table)
            if key not in st["langs"]:
                arc = os.path.join(other, f"NSlangData_{code.upper()}.NOS")
                lf = None
                if os.path.isfile(arc):
                    e = next((x for x in nos.read_archive(arc) if x.name.lower() == f"_code_{code}_{table}.txt".lower()),
                             None)
                    if e is not None:
                        lf = datedit.LangFile(nos.decode(e), names.ENCODINGS.get(code, "cp1252"))
                st["langs"][key] = lf
            return st["langs"][key]

        def load(*_):
            kind = KIND_LABELS[labels.index(v_kind.get())][0]
            st["kind"] = kind
            file = self.kind_file(kind)
            tree.delete(*tree.get_children())
            if file not in src_entries:
                info.configure(text=T("not in the other client"))
                return
            st["src"] = datedit.DatFile(nos.decode(src_entries[file]))
            _, dst = self.dat_file(file)
            table = gameedit.KINDS[kind]["table"]
            lf = src_lang(self.db_lang or "uk", table)
            cands = transfer.candidates(kind, st["src"], dst)
            for n, (v, state) in enumerate(cands[:5000]):
                nk, dk = gameedit.text_keys(kind, st["src"].record(v))
                nm = (lf.get(dk if kind == "quest" and dk else nk) if lf else "").replace("[n]", " ")
                tree.insert("", "end", iid=str(v), values=(v, nm, T(state)), tags=("odd",) if n % 2 else ())
            info.configure(text=f"{len(cands)} " + T("records the other client has new or different"))

        def take():
            sel = tree.selection()
            if not sel or st["src"] is None:
                messagebox.showinfo("Take records", "Pick one or more rows first.", parent=win)
                return 0
            kind = st["kind"]
            table = gameedit.KINDS[kind]["table"]
            path, dst = self.dat_file(self.kind_file(kind))
            dls, sls, paths = {}, {}, {}
            for code, _ in G.LANGS:
                lp, lf = self.lang_file(code, table)
                s_lf = src_lang(code, table)
                if lf is not None and s_lf is not None:
                    dls[code], sls[code], paths[code] = lf, s_lf, lp
            for v in sel:
                transfer.copy_record(kind, v, st["src"], dst, sls, dls)
            self.mark_dirty(path, f"{len(sel)} × {kind} taken from another client")
            for code, lf in dls.items():
                if lf.changed:
                    self.mark_dirty(paths[code], f"texts of {len(sel)} × {kind}")
            self.refresh_records(kind, sel)
            load()
            return len(sel)
        self.button(bar, "Take the picked records", take, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        kb.bind("<<ComboboxSelected>>", load)
        load()
        win.tree, win.take, win.v_kind, win.load = tree, take, v_kind, load

    # ------------------------------------------------------------------ 4: places on the world map
    def point_file(self):
        path, e = self._entry(self.gpath("NSgtdData.NOS"), "MapPointData.dat")
        if e is None:
            raise FileNotFoundError("MapPointData.dat not found in NSgtdData.NOS")
        key = (path, e.name)
        cur = self.pending.get(key)
        if cur is None or not isinstance(cur[1], mappoints.PointFile):
            if cur is not None:
                self.flush_pending(path)
            self.pending[key] = (e, mappoints.PointFile(nos.decode(e)))
        return path, self.pending[key][1]

    def open_map_points(self) -> None:
        if not self._need_db():
            return
        lc = self.db_lang or "uk"
        try:
            path, pf = self.point_file()
            lpath, lf = self.lang_file(lc, "MapPointData")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("World map", str(e))
            return
        win = self.tool_window("World map places", "880x600")
        tk.Label(win, text=T("World map places"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=840,
                 text=T("The dots of the big world map. A map points at one of them (world map number and place "
                        "number). Click on the picture to move the picked place, or add a new one.")).pack(anchor="w",
                                                                                                        padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)
        side = tk.Frame(body, bg=G.BG, width=self.z(330))
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        cv = tk.Canvas(body, bg="#14161b", highlightthickness=1, highlightbackground=G.LINE)
        cv.pack(side="left", fill="both", expand=True, padx=(0, 10))
        v_world = tk.StringVar(value=str(pf.worlds()[0] if pf.worlds() else 1))
        wr = tk.Frame(side, bg=G.BG)
        wr.pack(fill="x")
        tk.Label(wr, text=T("World map"), bg=G.BG, fg=G.DIM).pack(side="left")
        wb = ttk.Combobox(wr, textvariable=v_world, values=[str(w) for w in pf.worlds()], state="readonly", width=5)
        wb.pack(side="left", padx=6)
        lbox = tk.Frame(side, bg=G.BG, height=300)
        lbox.pack(fill="x", pady=6)
        lbox.pack_propagate(False)
        tree = self.tree(lbox, ("number", "name", "where"), (60, 170, 80), icon_col=False)
        form = self.card(side)
        form.pack(fill="x")
        v = {k: tk.StringVar() for k in ("x", "y", "name", "map")}
        for r, (key, label, w) in enumerate((("name", "Name", 26), ("x", "x", 8), ("y", "y", 8))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                  padx=10, pady=3)
            ttk.Entry(form, textvariable=v[key], width=w).grid(row=r, column=1, sticky="w", padx=(0, 10))
        st = {"sel": None, "scale": 1.0}

        def pts():
            return [p for p in pf.points() if str(p["world"]) == v_world.get()]

        def redraw(keep=None):
            cv.delete("all")
            tree.delete(*tree.get_children())
            ps = pts()
            cw, ch = max(cv.winfo_width(), 300), max(cv.winfo_height(), 300)
            mx = max([p["x"] for p in ps] + [800]) + 40
            my = max([p["y"] for p in ps] + [600]) + 40
            st["scale"] = min(cw / mx, ch / my)
            k = st["scale"]
            for n, p in enumerate(ps):
                name = lf.get(p["key"]) if lf else p["key"]
                tree.insert("", "end", iid=str(p["line"]), values=(p["number"], name, f"{p['x']}, {p['y']}"),
                            tags=("odd",) if n % 2 else ())
                sel = st["sel"] == p["line"]
                x, y = p["x"] * k, p["y"] * k
                cv.create_oval(x - 5, y - 5, x + 5, y + 5, fill=G.ACCENT if sel else G.BLUE,
                               outline="#ffffff" if sel else "#101216", width=2)
                cv.create_text(x + 8, y, text=f"{p['number']} {name}"[:26], anchor="w", fill=G.TEXT if sel else G.DIM,
                               font=(G.UI, 8))
            if st["sel"] is not None and tree.exists(str(st["sel"])):
                tree.selection_set(str(st["sel"]))
                tree.see(str(st["sel"]))

        def pick(e=None):
            sel = tree.selection()
            if sel and st["sel"] != int(sel[0]):
                st["sel"] = int(sel[0])
                p = next(x for x in pf.points() if x["line"] == st["sel"])
                v["x"].set(str(p["x"]))
                v["y"].set(str(p["y"]))
                v["name"].set(lf.get(p["key"]) if lf else "")
                redraw()

        def apply():
            if st["sel"] is None:
                return
            p = next(x for x in pf.points() if x["line"] == st["sel"])
            try:
                pf.set_point(p["line"], int(v["x"].get()), int(v["y"].get()))
                if lf and v["name"].get() != lf.get(p["key"]):
                    lf.set(p["key"], v["name"].get())
                    self.mark_dirty(lpath, f"name of world map place {p['number']}")
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return
            except UnicodeEncodeError:
                messagebox.showerror("Character not allowed", f"The {lc} game files cannot store “{v['name'].get()}”.",
                                     parent=win)
                return
            if pf.changed:
                self.mark_dirty(path, f"world map place {p['number']}")
            redraw()

        def click(e):
            if st["sel"] is None:
                return
            v["x"].set(str(round(e.x / st["scale"])))
            v["y"].set(str(round(e.y / st["scale"])))
            apply()

        def add():
            lfs = [(c, *self.lang_file(c, "MapPointData")) for c, _ in G.LANGS]
            lfs = [x for x in lfs if x[2] is not None]
            key = f"zts{max((x[2].next_key() for x in lfs), default=1)}e"
            for c, lp, f in lfs:
                f.set(key, "New place")
                self.mark_dirty(lp, "new world map place")
            num = pf.add_point(int(v_world.get()), 400, 300, key)
            self.mark_dirty(path, f"new world map place {num}")
            st["sel"] = next(p["line"] for p in pts() if p["number"] == num)
            p = next(x for x in pts() if x["number"] == num)
            v["x"].set("400")
            v["y"].set("300")
            v["name"].set("New place")
            redraw()
            return num

        def to_map():
            if st["sel"] is None:
                return False
            try:
                mid = int(v["map"].get())
            except ValueError:
                messagebox.showerror("Check the numbers", "Use whole numbers.", parent=win)
                return False
            p = next(x for x in pf.points() if x["line"] == st["sel"])
            gpath, e = self._entry(self.gpath("NSgtdData.NOS"), "MapIDData.dat")
            self.flush_pending(gpath)
            self.pending.pop((gpath, e.name), None)
            try:
                text = mappoints.set_map_point(nos.decode(e).decode("latin-1"), mid, p["world"], p["number"])
            except KeyError as ex:
                messagebox.showerror("Map", str(ex).strip("'\""), parent=win)
                return False
            e.data = nos.encode(e.is_dat, text.encode("latin-1"))
            self.mark_dirty(gpath, f"map {mid} → world map place {p['number']}")
            return True
        b = tk.Frame(form, bg=G.PANEL)
        b.grid(row=3, column=0, columnspan=2, sticky="w", padx=10, pady=8)
        self.button(b, "Apply", apply, "ok", "Accent.TButton").pack(side="left")
        self.button(b, "New place", add, None, "Small.TButton").pack(side="left", padx=8)
        mrow = tk.Frame(form, bg=G.PANEL)
        mrow.grid(row=4, column=0, columnspan=2, sticky="w", padx=10, pady=(0, 10))
        tk.Label(mrow, text=T("Map number"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        ttk.Entry(mrow, textvariable=v["map"], width=7).pack(side="left", padx=6)
        self.button(mrow, "Put this map here", to_map, None, "Small.TButton").pack(side="left")
        tree.bind("<<TreeviewSelect>>", pick)
        cv.bind("<Button-1>", click)
        wb.bind("<<ComboboxSelected>>", lambda e: (st.update(sel=None), redraw()))
        win.after(150, redraw)
        win.tree, win.v, win.apply, win.add, win.to_map, win.pf, win.st, win.redraw = tree, v, apply, add, to_map, pf, st, redraw

    # ------------------------------------------------------------------ 10: backups of the whole client
    def open_backups(self) -> None:
        data_dir = self.game_dir.get()
        if not os.path.isdir(data_dir):
            messagebox.showerror("Not found", f"{data_dir} not found.\n\nChoose the NostaleData folder on the Home page.")
            return
        win = self.tool_window("Backups of the client", "760x460")
        tk.Label(win, text=T("Backups of the client"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", wraplength=720,
                 text=T("A backup is a copy of every file this tool can change (game data, languages, icons, maps, "
                        "start-up pictures), kept in the RGBackup folder next to the game. Restore puts all of them "
                        "back at once. Close the game first.")).pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=10)
        tree = self.tree(box, ("when", "files", "size", "note"), (170, 70, 100, 330), icon_col=False)

        def fill():
            tree.delete(*tree.get_children())
            for n, b in enumerate(backup.list_all(data_dir)):
                tree.insert("", "end", iid=b["folder"], values=(b["time"], len(b["files"]), G.human(b["bytes"]),
                                                                b.get("note", "")), tags=("odd",) if n % 2 else ())

        def make(note="made by hand"):
            if self.dirty:
                messagebox.showinfo("Save first", "You have unsaved changes - press Save (or Discard) first.",
                                    parent=win)
                return None
            self.busy(True, "Copying the client files…")
            win.update()
            try:
                dest = backup.make(data_dir, note)
            except OSError as e:
                self.busy(False)
                messagebox.showerror("Backup failed", str(e), parent=win)
                return None
            self.busy(False)
            self.status.set(f"Backup made in {dest}")
            fill()
            return dest

        def restore():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Backup", "Pick a backup first.", parent=win)
                return None
            old = backup.outdated(sel[0], data_dir)
            if old and not messagebox.askyesno(
                    "Restore", f"The game was updated after this backup ({len(old)} game files are different "
                    "now).\n\nPutting it back would mix two game versions and the game may not start. "
                    "Use Tools - After a game update instead.\n\nPut it back anyway?", parent=win, icon="warning"):
                return None
            if not messagebox.askyesno("Restore", "Put every file of this backup back?\n\nWhat you changed after it "
                                       "is lost. Close the game first.", parent=win):
                return None
            try:
                done = backup.restore(sel[0], data_dir)
            except PermissionError:
                messagebox.showerror("Cannot save", "A file is in use or read-only.\n\nClose the game (and the "
                                     "launcher) and try again.", parent=win)
                return None
            self.cache.clear()
            self.steps_forget()
            self.pending.clear()
            self.dirty.clear()
            self.raw_files.clear()
            self.files_changed(keep=win)
            self.update_dirty_bar()
            self.status.set(f"Restored {len(done)} files from the backup. Build the database again.")
            return done

        def delete():
            sel = tree.selection()
            if sel and messagebox.askyesno("Delete", "Delete this backup?", parent=win):
                backup.remove(sel[0])
                fill()
        self.button(bar, "Make a backup now", make, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Restore…", restore, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Delete", delete, "warn", "Ghost.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.tree, win.make, win.restore, win.fill = tree, make, restore, fill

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
        left = tk.Frame(body, bg=G.BG, width=self.z(330))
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
                st["dialog"] = self._last_dialog = int(sel[0])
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
                    f.set(key, datedit.plain(text, f.encoding))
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
        def preview(page=None):
            """The dialog roughly as the game shows it: text of one page and its buttons; buttons that open
            another page work."""
            if st["dialog"] is None:
                return None
            pw = getattr(win, "preview_win", None)
            if pw is None or not pw.winfo_exists():
                pw = tk.Toplevel(win, bg="#0b0c10")
                pw.geometry("560x420")
                win.preview_win = pw
            for w in pw.winfo_children():
                w.destroy()
            a, b = talk.span(st["dialog"])
            pages, cur = {}, None
            for i in range(a + 1, b):
                p = npctalk.parse(talk.lines[i])
                if p["kind"] == "page":
                    cur = p["rest"].split()[0] if p["rest"] else "0"
                    pages[cur] = {"text": [], "buttons": []}
                elif cur is not None and p["kind"] == "text":
                    pages[cur]["text"].append(lf.get(p["key"]).replace("[n]", "\n"))
                elif cur is not None and p["kind"] == "button":
                    pages[cur]["buttons"].append((lf.get(p["key"]), p["rest"]))
            if not pages:
                return None
            page = str(page) if page is not None and str(page) in pages else next(iter(pages))
            pw.title(f"{lf.get(talk.title_key(st['dialog']))} - {T('page')} {page}")
            frame = tk.Frame(pw, bg="#1d1a14", highlightthickness=2, highlightbackground="#8a6d2f")
            frame.pack(fill="both", expand=True, padx=14, pady=14)
            tk.Label(frame, text=lf.get(talk.title_key(st["dialog"])), bg="#1d1a14", fg=G.ACCENT,
                     font=(G.UI, 12, "bold")).pack(anchor="w", padx=14, pady=(10, 4))
            tk.Label(frame, text="\n".join(pages[page]["text"]) or " ", bg="#1d1a14", fg="#efe6cf", font=(G.UI, 10),
                     justify="left", wraplength=480, anchor="nw").pack(fill="both", expand=True, padx=14)
            for text, action in pages[page]["buttons"]:
                q = action.split()
                target = q[2] if len(q) > 2 and q[1] == "n_talk" and q[2] in pages else None
                tk.Button(frame, text=text or "…", bg="#3a321f", fg="#f3e6b8", activebackground="#55492b",
                          activeforeground="#ffffff", relief="flat", font=(G.UI, 10), anchor="w", padx=10,
                          command=(lambda t=target: preview(t)) if target else (lambda: None)).pack(fill="x", padx=14,
                                                                                                     pady=2)
            tk.Label(frame, text=T("Buttons that open another page of this dialog work here."), bg="#1d1a14",
                     fg="#7d735c", font=(G.UI, 8)).pack(anchor="w", padx=14, pady=(6, 8))
            pw.pages, pw.page = pages, page
            return page
        win.preview = preview
        self.button(btns, "Apply", apply, "ok", "Accent.TButton").pack(side="left")
        self.button(btns, "+ Text line", lambda: add("text"), None, "Small.TButton").pack(side="left", padx=(10, 2))
        self.button(btns, "+ Button", lambda: add("button"), None, "Small.TButton").pack(side="left", padx=2)
        self.button(btns, "Delete line", delete, "warn", "Ghost.TButton").pack(side="left", padx=8)
        self.button(btns, "Copy dialog", copy_dialog, None, "Small.TButton").pack(side="left", padx=8)
        self.button(btns, "Preview", lambda: preview(), None, "Small.TButton").pack(side="left")
        edit.columnconfigure(1, weight=1)
        dlist.bind("<<TreeviewSelect>>", pick_dialog)
        lines.bind("<<TreeviewSelect>>", pick_line)
        e_text.bind("<Return>", lambda e: apply())
        flt.trace_add("write", lambda *a: fill_dialogs())
        fill_dialogs()
        win.dlist, win.lines, win.v_text, win.v_action, win.st = dlist, lines, v_text, v_action, st
        win.apply, win.add, win.delete, win.copy_dialog, win.talk = apply, add, delete, copy_dialog, talk
