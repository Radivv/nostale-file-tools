"""More editing tools: a table to edit many records in place, copying a whole set of records at once,
a monster moved to another level, pictures from a folder, copies of the game files, finding and pinning
tools.  App inherits Edit2Mixin.
"""
from __future__ import annotations

import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import datedit, analysis, bulk, gameedit, i18n, pictools, pixels, snapshot, splash, typos, zlibnos
from .extras import parse_numbers, picture_number
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

KIND_NAMES = {"item": "Items", "monster": "Monsters", "skill": "Skills", "buff": "Buffs", "quest": "Quests"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Edit2Mixin:
    EDIT2_TOOLS = [("New quest step by step…", "open_quest_wizard"), ("New monster step by step…",
                   "open_monster_wizard"), ("Edit many records in a table…", "open_table_editor"), ("Copy a whole set of records…",
                   "open_set_copy"), ("Move a monster to another level…", "open_monster_level"),
                   ("A skill against monsters…", "open_skill_preview"),
                   ("Prices that stand out (with suggestions)…", "open_price_check"),
                   ("NPC dialog as a tree…", "open_dialog_tree"),
                   ("History of the picked record…", "open_record_history"),
                   ("Save the picked records to a file (to give away)…", "export_records"),
                   ("Take records in from a file…", "import_records"), ("Possible typos in the texts…",
                   "open_typos"), ("Translate automatically (DeepL / LibreTranslate)…", "open_auto_translate"), None,
                   ("Copies of the game files (before big changes)…", "open_snapshots"),
                   ("Find a tool…", "open_tool_search")]

    # ------------------------------------------------------------------ 21: find a tool, 20: pin it
    def tool_items(self) -> list[tuple[str, object]]:
        out = []
        for group in (self.TOOLS, self.MORE_TOOLS, self.DB_TOOLS, self.EXTRA_TOOLS, self.REPORT_TOOLS,
                      self.REPORT2_TOOLS, self.CLIENT_TOOLS, self.FONT_TOOLS, self.EDIT2_TOOLS, self.PROGRAM_TOOLS, self.PROBLEM_TOOLS, self.STORY_TOOLS, self.EVENT_TOOLS, self.FITTING_TOOLS,
                      self.STAGE2_TOOLS, self.LIKEGAME_TOOLS, self.STAGE4_TOOLS, self.STAGE7_TOOLS, self.SKILL_TOOLS, self.PICTURE_TOOLS, self.LOOK_TOOLS, self.SOUND_TOOLS, self.SERVER_TOOLS, self.PACK_TOOLS, self.MOD_TOOLS, self.TREE_TOOLS, self.AI_TOOLS, self.KIT_TOOLS, self.STEP_TOOLS, self.PET_TOOLS, self.SP_TOOLS, self.WEAR_TOOLS, self.HOUSE_TOOLS, self.WATER_TOOLS, self.LINE_TOOLS, self.SKY_TOOLS, self.CURSOR_TOOLS, self.LIVING_TOOLS, self.PLANT_TOOLS, self.AIDRAW_TOOLS, self.FINER_TOOLS, self.WORKSHOP_TOOLS, self.BIG_TOOLS, self.TS_TOOLS, self.TITLE_TOOLS, self.COIN_TOOLS, self.PARTY_TOOLS, self.AGAIN_TOOLS, self.RANK_TOOLS, self.TEAM_TOOLS, self.PHONE_TOOLS, self.PLACE_TOOLS, self.BALANCE_TOOLS, self.COMFORT_TOOLS, self.UPDATE_TOOLS, self.HELP_TOOLS, self.EXAMPLE_TOOLS, self.EFFECT_TOOLS, self.MODEL_TOOLS):
            for t in group:
                if t is not None and hasattr(self, t[1]):
                    out.append((t[0], getattr(self, t[1])))
        for label, fn in getattr(self, "plugin_tools", []):
            out.append((label, fn))
        return out

    def pins(self) -> list[str]:
        return list(self.settings().get("pins", []))

    def pin_toggle(self, label: str) -> bool:
        s = self.settings()
        pins = s.setdefault("pins", [])
        if label in pins:
            pins.remove(label)
        else:
            pins.append(label)
        self.settings_save()
        self.pins_refresh()
        return label in pins

    def pins_refresh(self) -> None:
        box = getattr(self, "pin_box", None)
        if box is None:
            return
        for w in box.winfo_children():
            w.destroy()
        tools = dict(self.tool_items())
        pinned = [p for p in self.pins() if p in tools]
        if not pinned:
            return
        tk.Label(box, text=T("My tools"), bg=G.BG, fg=G.DIM, font=(G.UI, 9, "bold")).pack(side="left", padx=(0, 8))
        for label in pinned:
            self.button(box, "★ " + T(label).rstrip("…"), tools[label], None, "Small.TButton").pack(side="left", padx=3)

    def open_tool_search(self, query: str = ""):
        win = self.tool_window("Find a tool", "620x520")
        tk.Label(win, text=T("Find a tool"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Type a word (icon, map, text, monster…). Enter or a double click opens the tool; "
                             "★ pins it to the Start page."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w",
                                                                                                    padx=16)
        v = tk.StringVar(value=query)
        ent = ttk.Entry(win, textvariable=v)
        ent.pack(fill="x", padx=16, pady=8)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=10)
        lb = tk.Listbox(win, bg=G.FIELD, fg=G.TEXT, selectbackground=G.ACCENT, selectforeground="#111", bd=0,
                        highlightthickness=0, font=(G.UI, 11), activestyle="none")
        lb.pack(fill="both", expand=True, padx=16)
        items = self.tool_items()
        shown: list[tuple[str, object]] = []

        def fill(*_):
            q = v.get().strip().lower()
            lb.delete(0, "end")
            shown.clear()
            pins = self.pins()
            for label, fn in items:
                text = T(label)
                if q and q not in text.lower() and q not in label.lower():
                    continue
                shown.append((label, fn))
                lb.insert("end", ("★ " if label in pins else "    ") + text)
            if shown:
                lb.selection_set(0)

        def run(_e=None):
            sel = lb.curselection()
            if sel:
                fn = shown[sel[0]][1]
                win.destroy()
                fn()

        def pin():
            sel = lb.curselection()
            if sel:
                self.pin_toggle(shown[sel[0]][0])
                fill()
        v.trace_add("write", fill)
        ent.bind("<Return>", run)
        lb.bind("<Double-1>", run)
        self.button(bar, "Open", run, None, "Accent.TButton").pack(side="right")
        self.button(bar, "★ Pin to Start / unpin", pin, None, "Small.TButton").pack(side="left")
        fill()
        ent.focus_set()
        win.shown, win.run, win.pin, win.v = shown, run, pin, v
        return win

    # ------------------------------------------------------------------ 1: many records in a table
    def open_table_editor(self, kind: str = "item"):
        if not self._need_db():
            return None
        win = self.tool_window("Edit many records in a table", "1180x720")
        tk.Label(win, text=T("Edit many records in a table"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pick what to show, then double-click a number in the table and type the new value "
                             "(Enter keeps it, Esc cancels). Nothing is written until you press Save."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        v_kind = tk.StringVar(value=T(KIND_NAMES[kind]))
        kinds = {T(v): k for k, v in KIND_NAMES.items()}
        ttk.Combobox(top, textvariable=v_kind, values=list(kinds), state="readonly", width=12).pack(side="left")
        tk.Label(top, text=T("Name has"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(12, 4))
        v_name = tk.StringVar()
        ttk.Entry(top, textvariable=v_name, width=18).pack(side="left")
        tk.Label(top, text=T("level"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(12, 4))
        v_lo, v_hi = tk.StringVar(), tk.StringVar()
        ttk.Entry(top, textvariable=v_lo, width=5).pack(side="left")
        tk.Label(top, text="-", bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Entry(top, textvariable=v_hi, width=5).pack(side="left")
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        side = self.card(body, width=250)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text=T("Columns"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9, "bold")).pack(anchor="w", padx=10,
                                                                                           pady=(8, 2))
        cols_lb = tk.Listbox(side, selectmode="multiple", exportselection=False, bg=G.FIELD, fg=G.TEXT,
                             selectbackground=G.ACCENT, selectforeground="#111", bd=0, highlightthickness=0)
        cols_lb.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        right = tk.Frame(body, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        st: dict = {"kind": kind, "fields": [], "vnums": [], "tree": None, "edit": None}
        holder = tk.Frame(right, bg=G.BG)
        holder.pack(fill="both", expand=True)
        info = tk.Label(right, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w")
        info.pack(fill="x", pady=(6, 0))

        def data():
            return self.dat_file(self.kind_file(st["kind"]))

        def load_fields(*_):
            st["kind"] = kinds.get(v_kind.get(), "item")
            _, dat = data()
            st["fields"] = bulk.field_list(st["kind"], dat)
            cols_lb.delete(0, "end")
            for _, label in st["fields"]:
                cols_lb.insert("end", T(label))
            for i in range(min(6, len(st["fields"]))):
                cols_lb.selection_set(i)
            fill()

        def picked():
            return [st["fields"][i] for i in cols_lb.curselection()]

        def num(s):
            try:
                return int(s)
            except ValueError:
                return None

        def fill(*_):
            for w in holder.winfo_children():
                w.destroy()
            path, dat = data()
            name = self.name_fn(st["kind"])
            vn = bulk.select(st["kind"], dat, num(v_lo.get()), num(v_hi.get()), v_name.get(), name)
            fields = picked()
            cols = ["vnum", "name"] + [f[0] for f in fields]
            tree = self.tree(holder, cols, [70, 200] + [110] * len(fields), icon_col=False)
            for c, (_, label) in zip(cols[2:], fields):
                tree.heading(c, text=T(label))
            tree.heading("name", text=T("name"))
            fn = gameedit.KINDS[st["kind"]]["fn"]
            shown = 0
            for v in vn[:3000]:
                fl, vals = gameedit.values(st["kind"], dat, v)
                row = [v, name(v) or ""] + [vals.get(f[0], "") for f in fields]
                tree.insert("", "end", iid=str(v), values=row, tags=("odd",) if shown % 2 else ())
                shown += 1
            st["tree"], st["vnums"], st["cols"] = tree, vn, cols
            tree.bind("<Double-1>", start_edit)
            info.configure(text=M(f"{shown} of {len(vn)} records shown") + ("  ·  " + T("only the first 3000")
                                                                          if len(vn) > 3000 else ""))

        def start_edit(e):
            tree = st["tree"]
            row, col = tree.identify_row(e.y), tree.identify_column(e.x)
            if not row or not col:
                return
            ci = int(col[1:]) - 1
            if ci < 2:
                return
            x, y, w, h = tree.bbox(row, col)
            var = tk.StringVar(value=tree.set(row, st["cols"][ci]))
            ed = ttk.Entry(tree, textvariable=var)
            ed.place(x=x, y=y, width=w, height=h)
            ed.focus_set()
            ed.select_range(0, "end")

            def done(_e=None):
                ed.destroy()
                set_value(int(row), st["cols"][ci], var.get())
            ed.bind("<Return>", done)
            ed.bind("<FocusOut>", done)
            ed.bind("<Escape>", lambda _e: ed.destroy())

        def set_value(vnum: int, field: str, text: str) -> bool:
            try:
                value = float(str(text).replace(",", "."))
            except ValueError:
                self.status.set("Type a number.")
                return False
            path, dat = data()
            res = bulk.change(st["kind"], dat, [vnum], field, "set", value)
            if res:
                dat.changed = True
                self.mark_dirty(path, f"{st['kind']} {vnum}: {field} {res[0][1]} → {res[0][2]}")
                tree = st["tree"]
                if tree and tree.exists(str(vnum)):
                    _, vals = gameedit.values(st["kind"], dat, vnum)
                    tree.set(str(vnum), field, vals.get(field, ""))
            return bool(res)
        v_kind.trace_add("write", load_fields)
        for v in (v_name, v_lo, v_hi):
            v.trace_add("write", fill)
        cols_lb.bind("<<ListboxSelect>>", fill)
        load_fields()
        win.set_value, win.fill, win.st, win.cols_lb, win.v_name = set_value, fill, st, cols_lb, v_name
        return win

    # ------------------------------------------------------------------ 2: a whole set at once
    def copy_record(self, kind: str, vnum: int, new: int, names_by_lang=None, rename=None) -> bool:
        """New record `new` from `vnum` with its own name / description keys in every language of the client.
        rename(lang, old name) -> new name."""
        file, table = self.kind_file(kind), gameedit.KINDS[kind]["table"]
        path, dat = self.dat_file(file)
        if str(new) in dat.index or str(vnum) not in dat.index:
            return False
        rec = dat.record(vnum)
        name_key, desc_key = gameedit.text_keys(kind, rec)
        if not desc_key.startswith("zts"):
            desc_key = ""
        lfs = [(lc, *self.lang_file(lc, table)) for lc, _ in G.LANGS]
        lfs = [x for x in lfs if x[2] is not None]
        k = max((x[2].next_key() for x in lfs), default=1)
        replace = {}
        if name_key:
            replace[name_key] = f"zts{k}e"
        if desc_key:
            replace[desc_key] = f"zts{k + 1}e"
        for lc, lp, lf in lfs:
            if name_key:
                old = lf.get(name_key)
                text = (names_by_lang or {}).get(lc) or (rename(lc, old) if rename else old)
                try:
                    lf.set(f"zts{k}e", text)
                except UnicodeEncodeError:
                    lf.set(f"zts{k}e", datedit.plain(text, lf.encoding))
            if desc_key:
                lf.copy(desc_key, f"zts{k + 1}e")
            self.mark_dirty(lp, f"name of new {kind} {new}")
        dat.duplicate(vnum, new, replace)
        self.mark_dirty(path, f"new {kind} {new} (copy of {vnum})")
        if kind in ("monster", "skill"):
            self.copy_sounds(kind, int(vnum), int(new))
        return True

    def copy_set(self, kind: str, vnums: list[int], first_new: int, find: str = "", repl: str = "",
                 suffix: str = "") -> list[tuple[int, int]]:
        _, dat = self.dat_file(self.kind_file(kind))
        taken = {int(v) for v in dat.index if str(v).lstrip("-").isdigit()}
        nxt, done = first_new, []

        def rename(_lc, old):
            t = old.replace(find, repl) if find else old
            return (t + suffix) if suffix else t
        for v in vnums:
            while nxt in taken:
                nxt += 1
            if self.copy_record(kind, v, nxt, rename=rename):
                done.append((v, nxt))
                taken.add(nxt)
        return done

    def open_set_copy(self):
        if not self._need_db():
            return None
        win = self.tool_window("Copy a whole set of records", "620x440")
        tk.Label(win, text=T("Copy a whole set of records"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("For example a new armour set: copy helmet, armour, gloves and boots at once. Every "
                             "copy gets its own number and its own name in every language (the old name with a "
                             "word swapped or something added). Your server must know the new numbers too."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=580, justify="left").pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        v = {k: tk.StringVar() for k in ("kind", "nums", "first", "find", "repl", "suffix")}
        v["kind"].set(T("Items"))
        kinds = {T(x): k for k, x in KIND_NAMES.items()}
        rows = (("kind", "What"), ("nums", "Numbers to copy (4, 5, 10-12)"), ("first", "First new number"),
                ("find", "In the names, swap the word"), ("repl", "for"), ("suffix", "and add at the end"))
        for r, (key, label) in enumerate(rows):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=4)
            if key == "kind":
                ttk.Combobox(form, textvariable=v[key], values=list(kinds), state="readonly", width=14).grid(
                    row=r, column=1, sticky="w")
            else:
                ttk.Entry(form, textvariable=v[key], width=34).grid(row=r, column=1, sticky="w")
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w")
        out.pack(fill="x", padx=16)

        def go():
            kind = kinds.get(v["kind"].get(), "item")
            nums = parse_numbers(v["nums"].get())
            if not nums:
                messagebox.showinfo("Copy", "Type the numbers to copy, for example 4, 5, 10-12.", parent=win)
                return None
            _, dat = self.dat_file(self.kind_file(kind))
            missing = [n for n in nums if str(n) not in dat.index]
            if missing:
                messagebox.showerror("Copy", M(f"These numbers do not exist: {', '.join(map(str, missing[:20]))}"),
                                     parent=win)
                return None
            try:
                first = int(v["first"].get())
            except ValueError:
                first = max(int(x) for x in dat.index if str(x).lstrip("-").isdigit()) + 1
            done = self.copy_set(kind, nums, first, v["find"].get(), v["repl"].get(), v["suffix"].get())
            out.configure(text=M(f"{len(done)} copies made: ") + ", ".join(f"{a} → {b}" for a, b in done[:12])
                          + (" …" if len(done) > 12 else ""))
            return done
        self.button(win, "Make the copies", go, "ok", "Accent.TButton").pack(anchor="e", padx=16, pady=10)
        win.go, win.v = go, v
        return win

    # ------------------------------------------------------------------ 3: a monster for another level
    def monster_relevel(self, vnum: int, level: int, dry: bool = False) -> dict:
        path, dat = self.dat_file(self.kind_file("monster"))
        fields, shown = gameedit.values("monster", dat, vnum)
        med = analysis.level_medians(self.gd.get("monsters", {}))
        new = analysis.relevel(shown, int(shown.get("level") or 1), level, med)
        if not dry:
            fn = gameedit.KINDS["monster"]["fn"]
            gameedit.apply(dat, vnum, fields, shown, new, fn)
            dat.changed = True
            self.mark_dirty(path, f"monster {vnum} moved to level {level}")
        return {"old": shown, "new": new}

    def open_monster_level(self, vnum=None, level=None):
        if not self._need_db():
            return None
        if not self.gd.get("monsters"):
            messagebox.showinfo("Database", "These numbers come from gamedata.json - build the database again "
                                "(Database → Build) to make it.")
            return None
        if vnum is None:
            got = self._selected_game_object()
            pre = got[1] if got and got[0] == "monster" else ""
            vnum = simpledialog.askinteger(T("Move a monster to another level"), T("Monster number:"),
                                           initialvalue=pre or None, parent=self)
            if vnum is None:
                return None
        if level is None:
            level = simpledialog.askinteger(T("Move a monster to another level"), T("New level:"), minvalue=1,
                                            maxvalue=255, parent=self)
            if level is None:
                return None
        try:
            res = self.monster_relevel(vnum, level, dry=True)
        except Exception:  # noqa: BLE001
            messagebox.showerror("Monster", "This monster number does not exist.")
            return None
        win = self.tool_window("Move a monster to another level", "620x520")
        tk.Label(win, text=T("Move a monster to another level") + f"  ·  {vnum} {self._mname(vnum)}", bg=G.BG,
                 fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every value keeps its distance from the usual monster of its level - a monster twice "
                             "as tough as usual stays twice as tough at the new level."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=580, justify="left").pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=10)
        tree = self.tree(box, ("value", "now", "after"), (220, 150, 150), icon_col=False)
        labels = {f[0]: f[1] for f in gameedit.MONSTER_FIELDS}
        for k, nv in res["new"].items():
            tree.insert("", "end", values=(T(labels.get(k, k)), res["old"].get(k, ""), nv))

        def apply():
            self.monster_relevel(vnum, level)
            win.destroy()
        self.button(win, "Apply", apply, "ok", "Accent.TButton").pack(anchor="e", padx=16, pady=(0, 12))
        win.res, win.apply = res, apply
        return win

    # ------------------------------------------------------------------ 5: history of one record
    def open_record_history(self):
        got = self._selected_game_object()
        if not got:
            return None
        kind, vnum = got
        return self.open_history(key=str(vnum), file=self.kind_file(kind))

    # ------------------------------------------------------------------ 10: many pictures from a folder
    def gallery_replace_folder(self, folder: str | None = None, by_item: bool | None = None) -> dict:
        path, kind = getattr(self, "ga_path", None), getattr(self, "ga_kind", 0)
        if not path or kind not in zlibnos.IMAGE_KINDS:
            messagebox.showinfo("Pictures", "Open an archive with pictures in the Gallery first (not sprites).")
            return {}
        folder = folder or filedialog.askdirectory(title=T("Folder with your pictures (named by number)"))
        if not folder:
            return {}
        if by_item is None:
            by_item = kind == 24 and messagebox.askyesno(
                "Pictures", "Are the files named by ITEM number (1234.png = the icon of item 1234)?\n\n"
                "No = they are named by picture number, as in the Gallery.")
        entries = {e.id: e for e in self.ga_all}
        res = {"done": [], "skipped": []}
        icon_of = {}
        if by_item:
            for v, it in self.gd.get("items", {}).items():
                if str(v).isdigit() and it.get("icon") is not None:
                    icon_of[int(v)] = int(it["icon"])
        for name in sorted(os.listdir(folder)):
            if not name.lower().endswith((".png", ".bmp")):
                continue
            n = picture_number(name)
            target = icon_of.get(n) if by_item else n
            e = entries.get(target) if target is not None else None
            if e is None:
                res["skipped"].append(name)
                continue
            data = open(os.path.join(folder, name), "rb").read()
            try:
                dec = splash.bmp_rgba(data) if data[:2] == b"BM" else zlibnos.read_png(data)
                old = e.data()
                cur = zlibnos.image(kind, old)
                w, h, rgba = dec
                if (w, h) != (cur[0], cur[1]):
                    w, h, rgba = pictools.smooth(w, h, rgba, cur[0], cur[1])
                zlibnos.set_data(e, zlibnos.encode_image(kind, old, w, h, rgba))
                res["done"].append((name, e.id))
            except Exception:  # noqa: BLE001
                res["skipped"].append(name)
        if res["done"]:
            self.mark_dirty(path, f"{len(res['done'])} pictures from {os.path.basename(folder)}")
            if hasattr(self, "gallery_layout"):
                self.gallery_layout()
        self.status.set(M(f"{len(res['done'])} pictures replaced, {len(res['skipped'])} files skipped"))
        return res

    # ------------------------------------------------------------------ 16: copies of the game files
    def snap_store(self) -> str:
        return os.path.join(G.CACHE, "snapshots")

    def open_snapshots(self):
        data_dir = self.game_dir.get()
        if not os.path.isdir(data_dir):
            messagebox.showinfo("Copies", "Pick the game folder first.")
            return None
        win = self.tool_window("Copies of the game files", "820x520")
        tk.Label(win, text=T("Copies of the game files"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Take a copy before a big change; put it back with one click if something goes "
                             "wrong. Copied are the data and text files and every file you changed (the big "
                             "picture and sprite files only when you changed them)."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=780, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=10)
        tree = self.tree(box, ("when", "note", "files", "size"), (170, 340, 70, 100), icon_col=False)
        st = {"list": []}

        def fill():
            tree.delete(*tree.get_children())
            st["list"] = snapshot.listing(self.snap_store())
            for i, s in enumerate(st["list"]):
                tree.insert("", "end", iid=str(i), values=(s["time"].replace("_", "  "), s.get("note", ""),
                                                           len(s["files"]), G.human(snapshot.size(s))))

        def take(note=None):
            if note is None:
                note = simpledialog.askstring(T("Copies of the game files"), T("A short note (what you are about "
                                              "to change):"), parent=win)
                if note is None:
                    return None
            self.flush_pending()
            info = snapshot.take(data_dir, self.snap_store(), note)
            fill()
            self.status.set(M(f"Copy taken: {len(info['files'])} files"))
            return info

        def chosen():
            sel = tree.selection()
            return st["list"][int(sel[0])] if sel else None

        def back(confirm=True):
            s = chosen()
            if not s:
                return []
            if self.dirty and not messagebox.askyesno("Copies", "You have unsaved changes - they are lost when "
                                                      "the copy is put back. Go on?", parent=win):
                return []
            if confirm and not messagebox.askyesno("Copies", M(f"Put back {len(s['files'])} files from "
                                                   f"{s['time']}? Close the game first."), parent=win):
                return []
            done = snapshot.restore(s, data_dir)
            self.dirty.clear()
            self.pending.clear()
            self.cache.clear()
            self.steps_forget()
            self.raw_files.clear()
            self.files_changed(keep=win)
            self.update_dirty_bar()
            self.status.set(M(f"Put back {len(done)} files - build the database again if you use it"))
            return done

        def delete():
            s = chosen()
            if s and messagebox.askyesno("Copies", "Delete this copy?", parent=win):
                snapshot.remove(s)
                fill()
        self.button(bar, "Take a copy now…", take, "ok", "Accent.TButton").pack(side="left")
        self.button(bar, "Put the picked copy back", back, None, "Small.TButton").pack(side="right")
        self.button(bar, "Delete the copy", delete, None, "Small.TButton").pack(side="right", padx=8)
        fill()
        win.take, win.back, win.tree, win.fill = take, back, tree, fill
        return win

    # ------------------------------------------------------------------ 6: typos
    def open_typos(self, lang: str | None = None):
        langs = sorted({lc for lc, *_ in self._lang_objects()})
        if not langs:
            messagebox.showinfo("Texts", "No language file was found in the game folder.")
            return None
        lang = (lang or (self.db_lang if self.db_lang in langs else langs[0])).lower()
        texts = self.lang_texts(lang)
        ok = set(self.settings().get("typo_ok", []))
        found = [r for r in typos.find(texts) if r[0] not in ok]
        rows = [(w, maybe, n, key, texts.get(key, "")[:140]) for w, maybe, key, n in found]
        win = self._list_window("Possible typos in the texts", M(f"Language {lang}: words that appear only once "
                                f"while a word one letter away appears many times. Many are real words "
                                f"(look through the list); “Not a mistake” hides a word for good."),
                                ("word", "maybe meant", "how often that one is", "where", "text"),
                                (120, 120, 80, 200, 380), rows)

        def not_mistake():
            sel = win.tree.selection()
            words = [rows[int(i)][0] for i in sel]
            if not words:
                return 0
            s = self.settings()
            s["typo_ok"] = sorted(set(s.get("typo_ok", [])) | set(words))
            self.settings_save()
            for i in sel:
                win.tree.delete(i)
            return len(words)
        self.button(win.bar, "Not a mistake", not_mistake, None, "Small.TButton").pack(side="right", padx=8)
        win.not_mistake = not_mistake
        return win

    # ------------------------------------------------------------------ 12: colour of many pictures at once
    def gallery_recolor_all(self, hue: float | None = None, saturation: float = 1.0, brightness: float = 1.0) -> int:
        """Turn the colours of every picture now listed in the Gallery (use the filter to pick a set)."""
        entries = list(getattr(self, "ga_list", []) or [])
        if not entries:
            messagebox.showinfo("Colour", "Open an archive in the Gallery and filter the pictures you want first.")
            return 0
        if hue is None:
            if not messagebox.askyesno("Colour", f"Change the colour of all {len(entries)} pictures now in the list? "
                                       "(Narrow the list with the filter box first.)"):
                return 0
            hue = simpledialog.askfloat(T("Colour"), T("Turn the colours by how many degrees? (0-360; 120 turns red "
                                                       "into green, 240 into blue)"), initialvalue=120, minvalue=0,
                                        maxvalue=360, parent=self)
            if hue is None:
                return 0
        n = 0
        for e in entries:
            try:
                if self.ga_kind in zlibnos.SPRITE_KINDS:
                    fr = [(w, h, x, y, pixels.recolor(px, hue, saturation, brightness) if w and h else px)
                          for w, h, x, y, px in zlibnos.frames(e.data())]
                    zlibnos.set_data(e, zlibnos.encode_frames(fr))
                else:
                    old = e.data()
                    w, h, px = zlibnos.image(self.ga_kind, old)[:3]
                    zlibnos.set_data(e, zlibnos.encode_image(self.ga_kind, old, w, h,
                                                             pixels.recolor(px, hue, saturation, brightness)))
                n += 1
            except Exception:  # noqa: BLE001
                continue
        if n:
            self.mark_dirty(self.ga_path, f"colour of {n} pictures")
            self.gallery_layout()
        self.status.set(M(f"Colour of {n} pictures changed - press Save to write the file."))
        return n

    # ------------------------------------------------------------------ 11: draw on a picture
    def open_paint(self):
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or getattr(self, "ga_kind", 0) not in zlibnos.IMAGE_KINDS:
            messagebox.showinfo("Draw", "Click a picture in the Gallery first (icons, textures - not sprites).")
            return None
        e, _k = sel
        old = e.data()
        w, h, px = zlibnos.image(self.ga_kind, old)[:3]
        rgba = bytearray(px)
        win = self.tool_window("Draw on the picture", "900x700")
        tk.Label(win, text=T("Draw on the picture") + f"  ·  #{e.id}  ·  {w} × {h}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Left button draws, right button takes the colour under the mouse. Select marks a part to copy, "
                             "mirror or turn. Apply puts the picture back; Save writes the file."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=860, justify="left").pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=8)
        st = {"tool": tk.StringVar(value="pen"), "color": (214, 170, 76, 255), "undo": [], "size": tk.IntVar(value=1),
              "sel": None, "from": None, "paste": False}
        for key, label in (("pen", "Pencil"), ("erase", "Eraser"), ("fill", "Fill"), ("select", "Select")):
            tk.Radiobutton(bar, text=T(label), value=key, variable=st["tool"], indicatoron=False, bg=G.FIELD,
                           fg=G.TEXT, selectcolor=G.ACCENT, bd=0, padx=10, pady=4).pack(side="left", padx=2)
        tk.Label(bar, text=T("size"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(12, 4))
        ttk.Spinbox(bar, from_=1, to=16, textvariable=st["size"], width=4).pack(side="left")
        swatch = tk.Label(bar, text="      ", bg="#%02x%02x%02x" % st["color"][:3], relief="solid", bd=1)
        swatch.pack(side="left", padx=12)
        cv = tk.Canvas(win, bg="#2a2d35", highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        view = {"scale": 1, "ox": 0, "oy": 0}

        def draw():
            cw, ch = max(cv.winfo_width(), 400), max(cv.winfo_height(), 400)
            s = max(1, min(cw // w, ch // h))
            view.update(scale=s, ox=(cw - w * s) // 2, oy=(ch - h * s) // 2)
            img = tk.PhotoImage(width=w, height=h)
            rows = []
            for y in range(h):
                row = []
                for x in range(w):
                    i = (y * w + x) * 4
                    if rgba[i + 3] < 8:
                        row.append("#3a3d45" if (x + y) % 2 else "#30333b")
                    else:
                        row.append("#%02x%02x%02x" % (rgba[i], rgba[i + 1], rgba[i + 2]))
                rows.append("{" + " ".join(row) + "}")
            img.put(" ".join(rows))
            img = img.zoom(s, s)
            cv.delete("all")
            cv.create_image(view["ox"], view["oy"], image=img, anchor="nw")
            cv._img = img
            if st["sel"]:
                x0, y0, x1, y1 = st["sel"]
                cv.create_rectangle(view["ox"] + x0 * s, view["oy"] + y0 * s, view["ox"] + x1 * s, view["oy"] + y1 * s,
                                    outline="#ffffff", dash=(4, 3), width=2)

        def cell(ev):
            x, y = (ev.x - view["ox"]) // view["scale"], (ev.y - view["oy"]) // view["scale"]
            return (x, y) if 0 <= x < w and 0 <= y < h else None

        def paint_at(x, y):
            tool = st["tool"].get()
            if tool == "fill":
                pixels.flood(rgba, w, h, x, y, st["color"])
                return
            col = bytes((0, 0, 0, 0)) if tool == "erase" else bytes(st["color"])
            r = max(1, int(st["size"].get() or 1))
            for yy in range(y - (r - 1) // 2, y + r // 2 + 1):
                for xx in range(x - (r - 1) // 2, x + r // 2 + 1):
                    if 0 <= xx < w and 0 <= yy < h:
                        rgba[(yy * w + xx) * 4:(yy * w + xx) * 4 + 4] = col

        def area():
            return st["sel"] or (0, 0, w, h)

        def change(fn):
            """fn(picture of the selection) -> picture of the same size, or a turned one."""
            x0, y0, x1, y1 = area()
            part = pictools.cut(w, h, bytes(rgba), x0, y0, x1, y1)
            new = fn(*part)
            st["undo"].append(bytes(rgba))
            clear(x0, y0, x1, y1)
            pictools.put(rgba, w, h, new, x0 + (part[0] - new[0]) // 2, y0 + (part[1] - new[1]) // 2)
            draw()

        def clear(x0, y0, x1, y1):
            for y in range(y0, y1):
                rgba[(y * w + x0) * 4:(y * w + x1) * 4] = bytes((x1 - x0) * 4)

        def copy(cut=False):
            self._pic_clip = pictools.cut(w, h, bytes(rgba), *area())
            if cut:
                st["undo"].append(bytes(rgba))
                clear(*area())
                draw()

        def paste(at=None):
            clip = getattr(self, "_pic_clip", None)
            if not clip or not clip[0]:
                return
            if at is None:                                    # the next click says where
                st["paste"] = True
                note.configure(text=T("Click where the middle of the pasted part should be."))
                return
            st["paste"] = False
            note.configure(text="")
            st["undo"].append(bytes(rgba))
            x, y = at[0] - clip[0] // 2, at[1] - clip[1] // 2
            pictools.put(rgba, w, h, clip, x, y)
            st["sel"] = (max(0, x), max(0, y), min(w, x + clip[0]), min(h, y + clip[1]))
            draw()

        def down(ev):
            c = cell(ev)
            if st["paste"]:
                if c:
                    paste(c)
                return
            if st["tool"].get() == "select":
                st["from"], st["sel"] = c, None
                draw()
                return
            if c:
                st["undo"].append(bytes(rgba))
                del st["undo"][:-30]
                paint_at(*c)
                draw()

        def move(ev):
            c = cell(ev)
            if st["tool"].get() == "select":
                if st["from"]:
                    s = view["scale"]
                    x = max(0, min(w - 1, (ev.x - view["ox"]) // s))
                    y = max(0, min(h - 1, (ev.y - view["oy"]) // s))
                    (a, b) = st["from"]
                    st["sel"] = (min(a, x), min(b, y), max(a, x) + 1, max(b, y) + 1)
                    draw()
                return
            if c and st["tool"].get() != "fill":
                paint_at(*c)
                draw()

        def pick(ev):
            c = cell(ev)
            if c:
                i = (c[1] * w + c[0]) * 4
                set_color(tuple(rgba[i:i + 4]) if rgba[i + 3] else st["color"])

        def set_color(col):
            st["color"] = (int(col[0]), int(col[1]), int(col[2]), 255)
            swatch.configure(bg="#%02x%02x%02x" % st["color"][:3])

        def choose():
            from tkinter import colorchooser
            got = colorchooser.askcolor(color="#%02x%02x%02x" % st["color"][:3], parent=win)
            if got and got[0]:
                set_color(got[0])

        def undo():
            if st["undo"]:
                rgba[:] = st["undo"].pop()
                draw()

        def apply():
            try:
                zlibnos.set_data(e, zlibnos.encode_image(self.ga_kind, old, w, h, bytes(rgba)))
            except ValueError as ex:
                messagebox.showerror("Cannot replace", str(ex))
                return False
            self.mark_dirty(self.ga_path, f"drawn on picture #{e.id}")
            if hasattr(self, "gallery_layout"):
                self.gallery_layout()
            win.destroy()
            return True
        self.button(bar, "Colour…", choose, None, "Small.TButton").pack(side="left")
        self.button(bar, "Undo", undo, None, "Small.TButton").pack(side="left", padx=6)
        bar2 = tk.Frame(win, bg=G.BG)
        bar2.pack(fill="x", padx=16, pady=(0, 8), before=cv)
        tk.Label(bar2, text=T("Selected part (or all of it)") + ":", bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        for label, fn in (("Copy", copy), ("Cut out", lambda: copy(True)), ("Paste", paste),
                          ("Mirror ↔", lambda: change(lambda a, b, p: pictools.mirror(a, b, p))),
                          ("Mirror ↕", lambda: change(lambda a, b, p: pictools.mirror(a, b, p, True))),
                          ("Turn ⟳", lambda: change(pictools.turn))):
            self.button(bar2, label, fn, None, "Small.TButton").pack(side="left", padx=(6, 0))
        note = tk.Label(bar2, text="", bg=G.BG, fg=G.ACCENT, font=(G.UI, 9))
        note.pack(side="left", padx=10)
        win.bind("<Control-c>", lambda _e: copy())
        win.bind("<Control-x>", lambda _e: copy(True))
        win.bind("<Control-v>", lambda _e: paste())
        win.bind("<Control-z>", lambda _e: undo())
        win.copy, win.paste, win.change, win.undo = copy, paste, change, undo
        self.button(bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        cv.bind("<Button-1>", down)
        cv.bind("<B1-Motion>", move)
        cv.bind("<Button-3>", pick)
        cv.bind("<Configure>", lambda _e: draw())
        win.rgba, win.paint_at, win.apply, win.set_color, win.st, win.draw = rgba, paint_at, apply, set_color, st, draw
        return win

    # ------------------------------------------------------------------ 9: machine translation
    def auto_translate(self, lang: str, service: str, key: str = "", url: str = "", limit: int = 500,
                       translate=None) -> int:
        """Texts still the same as in English get a machine translation (at most `limit` per run)."""
        from . import mt
        translate = translate or mt.translate
        en = {}
        objs = [o for o in self._lang_objects()]
        for lc, _p, name, obj in objs:
            if lc == "uk":
                kind = name.lower().split("_", 3)[-1]
                for k in obj.index:
                    en[(kind, k)] = obj.get(k) or ""
        todo = []
        for lc, path, name, obj in objs:
            if lc != lang:
                continue
            kind = name.lower().split("_", 3)[-1]
            for k in obj.index:
                t = obj.get(k) or ""
                if t and en.get((kind, k)) == t and re.search(r"[A-Za-z]{3}", t):
                    todo.append((path, obj, k, t))
        todo = todo[:limit]
        if not todo:
            return 0
        got = translate([t for *_, t in todo], "uk", lang, service, key, url)
        n = 0
        touched = set()
        for (path, obj, k, _t), new in zip(todo, got):
            if new and new != _t:
                try:
                    obj.set(k, new)
                except UnicodeEncodeError:
                    continue
                touched.add(path)
                n += 1
        for path in touched:
            self.mark_dirty(path, f"{n} texts translated automatically")
        return n

    def open_auto_translate(self):
        langs = sorted({lc for lc, *_ in self._lang_objects()} - {"uk"})
        if not langs:
            messagebox.showinfo("Texts", "The client has only one language.")
            return None
        s = self.settings()
        win = self.tool_window("Translate automatically", "600x420")
        tk.Label(win, text=T("Translate automatically"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Texts that are still in English in another language get a machine translation. You "
                             "need your own DeepL key (free plan: deepl.com/pro-api) or the address of a "
                             "LibreTranslate server. The texts are sent to that service - nothing else. Marks like "
                             "[n], %s and <pname> are kept. Check the result before you publish it."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=560, justify="left").pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        v = {"lang": tk.StringVar(value=self.db_lang if self.db_lang in langs else langs[0]),
             "service": tk.StringVar(value=s.get("mt_service", "deepl")),
             "key": tk.StringVar(value=s.get("mt_key", "")), "url": tk.StringVar(value=s.get("mt_url", "")),
             "limit": tk.StringVar(value="200")}
        rows = (("lang", "Language"), ("service", "Service (deepl or libre)"), ("key", "Key"),
                ("url", "LibreTranslate address"), ("limit", "At most how many texts now"))
        for r, (k, label) in enumerate(rows):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=4)
            if k in ("lang", "service"):
                ttk.Combobox(form, textvariable=v[k], values=langs if k == "lang" else ["deepl", "libre"],
                             state="readonly", width=10).grid(row=r, column=1, sticky="w")
            else:
                ttk.Entry(form, textvariable=v[k], width=40, show="•" if k == "key" else "").grid(
                    row=r, column=1, sticky="w")
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w")
        out.pack(fill="x", padx=16)

        def go():
            s.update(mt_service=v["service"].get(), mt_key=v["key"].get().strip(), mt_url=v["url"].get().strip())
            self.settings_save()
            try:
                limit = max(1, int(v["limit"].get()))
            except ValueError:
                limit = 200
            self.busy(True, "Translating…")
            self.run_bg("autotr", lambda: self.auto_translate(v["lang"].get(), s["mt_service"], s["mt_key"],
                                                              s["mt_url"], limit))
        win.go, win.v, win.out = go, v, out
        self._autotr_out = out
        self.button(win, "Translate", go, "ok", "Accent.TButton").pack(anchor="e", padx=16, pady=10)
        return win

    def _done_autotr(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Translate", f"The service answered with an error.\n\n{err}")
            return
        out = getattr(self, "_autotr_out", None)
        text = M(f"{result} texts translated - check them, then Save")
        if out is not None and out.winfo_exists():
            out.configure(text=text)
        self.status.set(text)

    # ------------------------------------------------------------------ 8: one record as a file
    def _picked_records(self):
        if not self.db or self.db_cat not in gameedit.CAT_KIND:
            return None, []
        kind = gameedit.CAT_KIND[self.db_cat]
        rows = self.db[self.db_cat][1]
        out = []
        for iid in self.db_tree.selection():
            r = rows[int(iid)]
            out.append(int(r[1] if self.db_cat == "looks" else r[0]))
        return kind, out

    def export_records(self, kind: str | None = None, vnums: list[int] | None = None, out: str | None = None):
        from . import __version__, recordfile
        if kind is None:
            kind, vnums = self._picked_records()
        if not kind or not vnums:
            messagebox.showinfo("Record file", "Pick one or more items, monsters, skills, buffs or quests in the "
                                "Database list first.")
            return None
        file, table = self.kind_file(kind), gameedit.KINDS[kind]["table"]
        _, dat = self.dat_file(file)
        lfs = [(lc, *self.lang_file(lc, table)) for lc, _ in G.LANGS] if table else []
        recs = []
        for v in vnums:
            block = dat.block(v)
            texts = {lc: {k: lf.get(k) for k in recordfile.text_keys(block) if k in lf.index}
                     for lc, _lp, lf in lfs if lf is not None}
            recs.append({"kind": kind, "file": gameedit.KINDS[kind]["file"], "vnum": v, "block": block,
                         "name": self.name_fn(kind)(str(v)) or "", "texts": texts})
        out = out or filedialog.asksaveasfilename(defaultextension=recordfile.EXT,
                                                  initialfile=f"{kind}_{vnums[0]}{recordfile.EXT}",
                                                  filetypes=[("NosTale record", "*" + recordfile.EXT)])
        if not out:
            return None
        with open(out, "w", encoding="utf-8") as f:
            f.write(recordfile.make(recs, f"nostale-file-tools {__version__}"))
        self.status.set(M(f"Saved {os.path.basename(out)}: {len(recs)} records with their texts"))
        return out

    def import_records(self, path: str | None = None, on_taken=None) -> list[tuple[int, int]]:
        """Put records from a file into this client. on_taken(kind, vnum, free) -> new number, None = replace."""
        from . import recordfile
        path = path or filedialog.askopenfilename(filetypes=[("NosTale record", "*" + recordfile.EXT),
                                                            ("All files", "*.*")])
        if not path:
            return []
        try:
            with open(path, encoding="utf-8") as f:
                recs = recordfile.read(f.read())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Record file", f"This file cannot be read.\n\n{e}")
            return []
        done = []
        for rec in recs:
            kind = rec["kind"]
            info = gameedit.KINDS[kind]
            path_d, dat = self.dat_file(self.kind_file(kind))
            vnum = int(rec["vnum"])
            new_vnum = vnum
            if str(vnum) in dat.index:
                free = max(int(x) for x in dat.index if str(x).lstrip("-").isdigit()) + 1
                if on_taken is not None:
                    new_vnum = on_taken(kind, vnum, free)
                else:
                    new_vnum = free if messagebox.askyesno(
                        "Record file", M(f"{rec.get('name') or kind} has number {vnum}, which is taken in this "
                                         f"client. Give it the free number {free}? (No = replace yours)")) else None
                new_vnum = vnum if new_vnum is None else new_vnum
            lfs = [(lc, *self.lang_file(lc, info["table"])) for lc, _ in G.LANGS] if info["table"] else []
            lfs = [x for x in lfs if x[2] is not None]
            keys = recordfile.text_keys(rec["block"])
            k0 = max((x[2].next_key() for x in lfs), default=1)
            keymap = {k: f"zts{k0 + i}e" for i, k in enumerate(k for k in keys if any(k in t for t in
                                                                                     rec["texts"].values()))}
            for lc, lp, lf in lfs:
                texts = rec["texts"].get(lc) or rec["texts"].get("uk") or next(iter(rec["texts"].values()), {})
                for old, new in keymap.items():
                    try:
                        lf.set(new, texts.get(old, ""))
                    except UnicodeEncodeError:
                        lf.set(new, datedit.plain(texts.get(old, ""), lf.encoding))
                if keymap:
                    self.mark_dirty(lp, f"texts of {kind} {new_vnum}")
            dat.put_block(new_vnum, recordfile.remap(rec["block"], keymap, new_vnum if new_vnum != vnum else None))
            self.mark_dirty(path_d, f"{kind} {new_vnum} from {os.path.basename(path)}")
            done.append((vnum, new_vnum))
        self.status.set(M(f"{len(done)} records taken in - press Save to write the files"))
        return done

    # ------------------------------------------------------------------ 3: quest wizard
    QUEST_KINDS = {"hunt": 1, "bring": 4, "collect": 17, "talk": 12, "goto": 19}

    def make_quest(self, kind: str, target: int, amount: int, level_from: int, level_to: int, name: str,
                   description: str, second: int = -1, next_quest: int = -1, prizes: list[int] | None = None,
                   number: int | None = None, place: tuple[int, int, int] | None = None) -> int:
        """A new quest from an existing one of the same type; returns its number.
        target / second: hunt = monster; bring = item, NPC who wants it; collect = item, monster that has it;
        talk = NPC; goto = nothing. place = (map, x, y) the quest arrow points at (goto: where to go)."""
        qtype = self.QUEST_KINDS[kind]
        path, dat = self.dat_file(self.kind_file("quest"))
        template = None
        for v in dat.vnums():
            rec = dat.record(v)
            if (rec.get("VNUM") or [0, 0])[1:2] == [str(qtype)] and len(dat.lines_of(v, "DATA")) == 1 \
                    and all(rec.get(k) for k in ("TALK", "TARGET", "PRIZE", "LINK")):
                template = v
                break
        if template is None:
            raise ValueError("no quest of this type to start from")
        if kind == "goto" and not place:
            raise ValueError("a quest to go somewhere needs a map and a cell")
        taken = {int(x) for x in dat.index if str(x).lstrip("-").isdigit()}
        # numbers from 9000 are family missions and achievements - a new quest goes below them
        free = max((x for x in taken if x < 9000), default=0) + 1
        new = number if number is not None and number not in taken else free if free < 9000 else max(taken) + 1
        self.copy_record("quest", template, new, rename=lambda _lc, _old: name)
        rec = dat.record(new)
        _, desc_key = gameedit.text_keys("quest", rec)
        if desc_key:
            for lc, _ in G.LANGS:
                lp, lf = self.lang_file(lc, gameedit.KINDS["quest"]["table"])
                if lf is not None:
                    try:
                        lf.set(desc_key, description)
                    except UnicodeEncodeError:
                        lf.set(desc_key, datedit.plain(description, lf.encoding))
        # what belongs to the quest it was copied from: its dialogs, its line, the quest it needs, its arrow
        for key, cols in (("TALK", range(2, 6)), ("VNUM", range(5, 8)), ("TARGET", range(2, 5))):
            for c in cols:
                if c - 2 < len(rec.get(key) or []):
                    dat.set(new, key, c, -1)
        fields, old = gameedit.values("quest", dat, new)
        want = {"level_min": level_from, "level_max": level_to, "next_quest": next_quest}
        data = {"hunt": (target, amount, amount, -1), "bring": (target, second, amount, amount),
                "collect": (second, target, amount, 1000), "talk": (target, -1, -1, -1),
                "goto": (*(place or (0, 0, 0)), -1)}[kind]
        want.update({f"goal_{i + 1}": x for i, x in enumerate(data)})
        if place:
            want.update(target_map=place[0], target_x=place[1], target_y=place[2])
        if prizes is not None:
            for i in range(4):
                want[f"prize_{i + 1}"] = prizes[i] if i < len(prizes) else -1
        gameedit.apply(dat, new, fields, old, want, gameedit.KINDS["quest"]["fn"])
        dat.changed = True
        self.mark_dirty(path, f"new quest {new}")
        return new

    def open_quest_wizard(self):
        if not self._need_db():
            return None
        win = self.tool_window("New quest step by step", "700x640")
        tk.Label(win, text=T("New quest step by step"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Choose what the player has to do and fill in the rest. The quest is copied from one of "
                             "the same kind in the game, so the client shows it right. Your server must know the new "
                             "quest too."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=660, justify="left").pack(
            anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        kinds = {T("Hunting"): "hunt", T("Bringing"): "bring", T("Collecting from a monster"): "collect",
                 T("Talking to an NPC"): "talk", T("Going to a place"): "goto"}
        v = {k: tk.StringVar() for k in ("kind", "target", "second", "amount", "place", "lo", "hi", "name", "desc",
                                          "next", "prizes", "number")}
        v["kind"].set(T("Hunting"))
        v["amount"].set("10")
        v["lo"].set("1")
        v["hi"].set("99")
        v["next"].set("-1")
        rows = (("kind", "What to do"), ("target", ""), ("second", ""), ("amount", "How many"), ("place", ""),
                ("lo", "Level from"), ("hi", "Level to"), ("name", "Title (the quest line, above the task)"),
                ("desc", "Task (what the player reads, e.g. Hunt 12 foxes!)"),
                ("next", "Next quest (-1 = none)"), ("prizes", "Prize numbers (empty = as the model quest)"),
                ("number", "Quest number (empty = next free)"))
        labels, boxes = {}, {}
        for r, (key, label) in enumerate(rows):
            labels[key] = tk.Label(form, text=T(label) if label else "", bg=G.PANEL, fg=G.DIM, font=(G.UI, 9))
            labels[key].grid(row=r, column=0, sticky="w", padx=12, pady=3)
            if key == "kind":
                boxes[key] = ttk.Combobox(form, textvariable=v[key], values=list(kinds), state="readonly", width=26)
            else:
                boxes[key] = ttk.Entry(form, textvariable=v[key], width=36)
            boxes[key].grid(row=r, column=1, sticky="w")
        hint = tk.Label(win, text="", bg=G.BG, fg=G.ACCENT, font=(G.UI, 9), anchor="w")
        hint.pack(fill="x", padx=16)
        words = {"hunt": ("Monster number", "", "Where (map x y, may stay empty)"),
                 "bring": ("Item number", "NPC who wants it (number)", "Where (map x y, may stay empty)"),
                 "collect": ("Item number", "Monster that has it (number)", "Where (map x y, may stay empty)"),
                 "talk": ("NPC to talk to (number)", "", "Where (map x y, may stay empty)"),
                 "goto": ("", "", "Where to go (map x y)")}

        def change_kind(*_):
            kind = kinds.get(v["kind"].get(), "hunt")
            for key, label in zip(("target", "second", "place"), words[kind]):
                for w in (labels[key], boxes[key]):
                    w.grid() if label else w.grid_remove()
                labels[key].configure(text=T(label) if label else "")
            for w in (labels["amount"], boxes["amount"]):
                w.grid_remove() if kind in ("talk", "goto") else w.grid()
            show_target()

        def show_target(*_):
            kind = kinds.get(v["kind"].get(), "hunt")
            out = []
            for key, item in (("target", kind in ("bring", "collect")), ("second", False)):
                t = v[key].get().strip()
                if t.isdigit() and words[kind][0 if key == "target" else 1]:
                    out.append(self._iname(t) if item else self._mname(t))
            hint.configure(text="→ " + "  ·  ".join(out) if out else "")

        def go():
            try:
                num = lambda k, d=None: int(v[k].get()) if v[k].get().strip() else d  # noqa: E731
                kind = kinds.get(v["kind"].get(), "hunt")
                prizes = parse_numbers(v["prizes"].get()) if v["prizes"].get().strip() else None
                spot = [int(x) for x in re.findall(r"\d+", v["place"].get())]
                if len(spot) not in (0, 3):
                    raise ValueError("write the place as three numbers: map x y")
                known = {"monster": set(self.dat_file(self.kind_file("monster"))[1].index),
                         "item": set(self.dat_file(self.kind_file("item"))[1].index)}
                for key, what in (("target", "item" if kind in ("bring", "collect") else "monster"),
                                  ("second", "monster")):
                    if words[kind][0 if key == "target" else 1] and str(num(key)) not in known[what]:
                        raise ValueError(f"{what} {v[key].get() or '-'} does not exist")
                new = self.make_quest(kind, num("target", -1), num("amount", 1), num("lo", 1), num("hi", 99),
                                      v["name"].get().strip() or T("New quest"), v["desc"].get().strip(),
                                      num("second", -1), num("next", -1), prizes, num("number"),
                                      tuple(spot) if spot else None)
            except (ValueError, TypeError) as e:
                messagebox.showerror("Quest", M(f"Check the numbers.\n\n{e}"), parent=win)
                return None
            win.destroy()
            self.refresh_records("quest", [new])
            self.jump("quests", str(new))
            return new
        v["target"].trace_add("write", show_target)
        v["second"].trace_add("write", show_target)
        v["kind"].trace_add("write", change_kind)
        change_kind()
        self.button(win, "Make the quest", go, "ok", "Accent.TButton").pack(anchor="e", padx=16, pady=10)
        win.go, win.v = go, v
        return win

    # ------------------------------------------------------------------ 4: monster wizard
    def make_monster(self, like: int, level: int, name: str, drops: list[tuple[int, float, int]] | None = None,
                     aggressive: bool | None = None, number: int | None = None) -> int:
        path, dat = self.dat_file(self.kind_file("monster"))
        taken = {int(x) for x in dat.index if str(x).lstrip("-").isdigit()}
        new = number if number is not None and number not in taken else max(taken) + 1
        if not self.copy_record("monster", like, new, rename=lambda _lc, _old: name):
            raise ValueError(f"monster {like} does not exist")
        if self.gd.get("monsters"):
            self.monster_relevel(new, level)
        else:
            fields, old = gameedit.values("monster", dat, new)
            gameedit.apply(dat, new, fields, old, {"level": level}, gameedit.KINDS["monster"]["fn"])
        if drops is not None:
            gameedit.set_drops(dat, new, drops)
        if aggressive is not None:
            fields, old = gameedit.values("monster", dat, new)
            gameedit.apply(dat, new, fields, old, {"aggressive": aggressive}, gameedit.KINDS["monster"]["fn"])
        dat.changed = True
        self.mark_dirty(path, f"new monster {new}")
        return new

    def open_monster_wizard(self):
        if not self._need_db():
            return None
        win = self.tool_window("New monster step by step", "620x560")
        tk.Label(win, text=T("New monster step by step"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The new monster looks and moves like the one you pick, gets its strength for the "
                             "level you give (like the usual monster of that level) and its own name in every "
                             "language. Drops: one per line - item number, chance in %, amount."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=580, justify="left").pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        v = {k: tk.StringVar() for k in ("like", "level", "name", "number")}
        v["level"].set("10")
        v_aggr = tk.BooleanVar(value=False)
        for r, (key, label) in enumerate((("like", "Looks like monster number"), ("level", "Level"),
                                          ("name", "Name"), ("number", "Monster number (empty = next free)"))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=3)
            ttk.Entry(form, textvariable=v[key], width=30).grid(row=r, column=1, sticky="w")
        ttk.Checkbutton(form, text=T("Attacks first"), variable=v_aggr).grid(row=4, column=1, sticky="w", pady=3)
        hint = tk.Label(form, text="", bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 9))
        hint.grid(row=0, column=2, sticky="w", padx=8)
        tk.Label(win, text=T("Drops"), bg=G.BG, fg=G.DIM, font=(G.UI, 9, "bold")).pack(anchor="w", padx=16)
        drops = tk.Text(win, height=7, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                        font=(G.MONO, 10))
        drops.pack(fill="x", padx=16)

        def like_changed(*_):
            try:
                n = int(v["like"].get())
            except ValueError:
                hint.configure(text="")
                return
            hint.configure(text=f"→ {self._mname(n)}")
            try:
                _, dat = self.dat_file(self.kind_file("monster"))
                if not drops.get("1.0", "end").strip() and str(n) in dat.index:
                    drops.insert("1.0", "\n".join(f"{i} {c:g} {a}" for i, c, a in gameedit.get_drops(dat, n)))
            except Exception:  # noqa: BLE001
                pass

        def go():
            try:
                text = drops.get("1.0", "end").strip()
                new = self.make_monster(int(v["like"].get()), int(v["level"].get()),
                                        v["name"].get().strip() or T("New monster"),
                                        gameedit.parse_drops(text) if text else [], v_aggr.get(),
                                        int(v["number"].get()) if v["number"].get().strip() else None)
            except (ValueError, TypeError) as e:
                messagebox.showerror("Monster", M(f"Check the numbers.\n\n{e}"), parent=win)
                return None
            win.destroy()
            self.jump("monsters", str(new))
            return new
        v["like"].trace_add("write", like_changed)
        self.button(win, "Make the monster", go, "ok", "Accent.TButton").pack(anchor="e", padx=16, pady=10)
        win.go, win.v, win.drops, win.v_aggr = go, v, drops, v_aggr
        return win

    # ------------------------------------------------------------------ 6: a skill against monsters
    def open_skill_preview(self, skill: int | None = None):
        from . import calc, effects
        if not self._need_db():
            return None
        if not self.gd.get("monsters"):
            messagebox.showinfo("Database", "These numbers come from gamedata.json - build the database again "
                                "(Database → Build) to make it.")
            return None
        if skill is None:
            got = self._selected_game_object()
            skill = int(got[1]) if got and got[0] == "skill" else None
        win = self.tool_window("A skill against monsters", "900x640")
        tk.Label(win, text=T("A skill against monsters"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("How many hits a character needs with a normal attack and with the skill, for the "
                             "monsters around its level. The skill counts with its extra attack (effect "
                             "“Changes attack power”); upgrades, buffs, elements and critical hits are left out - "
                             "a rough comparison, not the exact number of your server."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=860, justify="left").pack(anchor="w", padx=16)
        form = tk.Frame(win, bg=G.BG)
        form.pack(fill="x", padx=16, pady=8)
        classes = [T(x) for x in calc.CLASSES.values()]
        v = {"skill": tk.StringVar(value=str(skill or "")), "cls": tk.StringVar(value=classes[1]),
             "level": tk.StringVar(value="30"), "weapon": tk.StringVar(value="")}
        for key, label, w in (("skill", "Skill number", 8), ("cls", "Class", 14), ("level", "Level", 5),
                              ("weapon", "Weapon (item number)", 8)):
            tk.Label(form, text=T(label), bg=G.BG, fg=G.DIM).pack(side="left", padx=(8, 4))
            if key == "cls":
                ttk.Combobox(form, textvariable=v[key], values=classes, state="readonly", width=w).pack(side="left")
            else:
                ttk.Entry(form, textvariable=v[key], width=w).pack(side="left")
        info = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w", justify="left")
        info.pack(fill="x", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=8)
        tree = self.tree(box, ("monster", "name", "level", "HP", "normal hits", "hits with the skill", "damage"),
                         (70, 230, 60, 90, 100, 130, 120), icon_col=False)

        def num(k, d=0):
            try:
                return int(v[k].get())
            except ValueError:
                return d

        def fill(*_):
            tree.delete(*tree.get_children())
            cls = classes.index(v["cls"].get()) if v["cls"].get() in classes else 1
            lv = max(1, min(99, num("level", 30)))
            wmin = wmax = 0
            it = self.gd["items"].get(str(num("weapon", -1)))
            if it:
                wmin, wmax = int(it.get("damage_min") or 0), int(it.get("damage_max") or 0)
            bonus, text = 0, ""
            try:
                _, sk = self.dat_file(self.kind_file("skill"))
                if str(num("skill", -1)) in sk.index:
                    eff = [r["values"] for r in effects.read(sk, "skill", num("skill")) if
                           not effects.is_empty(r["values"])]
                    bonus = calc.skill_bonus(eff, calc.ATTACK[cls])
                    s = self.gd.get("skills", {}).get(str(num("skill")), {})
                    text = M(f"{self.name_fn('skill')(str(num('skill')))}: extra attack {bonus}, MP {s.get('mp_cost', '?')}, "
                             f"cooldown {s.get('cooldown_seconds', '?')} s")
            except Exception:  # noqa: BLE001
                pass
            info.configure(text=text or T("Type a skill number (or pick a skill in the Database first)."))
            mons = [m for m in self.gd["monsters"].values() if abs(int(m.get("level") or 0) - lv) <= 5
                    and int(m.get("hp") or 0) > 0 and not m.get("boss")]
            mons.sort(key=lambda m: (int(m.get("level") or 0), int(m["vnum"])))
            for i, (m, a, b, lo, hi) in enumerate(calc.skill_table(cls, lv, wmin, wmax, bonus, mons[:400])):
                tree.insert("", "end", values=(m["vnum"], self._mname(m["vnum"]), m.get("level"), m.get("hp"), a, b,
                                               f"{lo}-{hi}"), tags=("odd",) if i % 2 else ())
            win.rows = tree.get_children()
        for x in v.values():
            x.trace_add("write", fill)
        fill()
        win.v, win.tree, win.info = v, tree, info
        return win

    # ------------------------------------------------------------------ 7: prices that stand out
    def open_price_check(self):
        if not self._need_db():
            return None
        if not self.gd.get("items"):
            messagebox.showinfo("Database", "These numbers come from gamedata.json - build the database again "
                                "(Database → Build) to make it.")
            return None
        found = analysis.price_outliers(self.gd["items"])
        rows = [(v, self._iname(v), T(t), lv, p, s) for v, t, lv, p, s in found]
        win = self._list_window("Prices that stand out", "Items whose shop price is more than 5 times above or "
                                "below the usual price of the same kind and level. Pick the rows you agree with "
                                "and press “Use the suggested price”.",
                                ("vnum", "name", "type", "level", "price", "suggested"), (70, 260, 100, 60, 100, 100),
                                rows, "items")

        def use():
            sel = [rows[int(i)] for i in win.tree.selection()]
            if not sel:
                messagebox.showinfo("Prices", "Pick one or more rows first.")
                return 0
            path, dat = self.dat_file(self.kind_file("item"))
            n = 0
            for v, _nm, _t, _lv, _p, s in sel:
                n += len(bulk.change("item", dat, [v], "price", "set", s))
            if n:
                dat.changed = True
                self.mark_dirty(path, f"{n} prices")
            for i in win.tree.selection():
                win.tree.delete(i)
            self.status.set(M(f"{n} prices changed - press Save to write the file"))
            return n
        self.button(win.bar, "Use the suggested price", use, "ok", "Accent.TButton").pack(side="right", padx=8)
        win.use = use
        return win

    # ------------------------------------------------------------------ 5: a dialog as a tree
    def open_dialog_tree(self, number: int | None = None):
        from . import npctalk
        if not self._need_db():
            return None
        try:
            _p, talk = self.talk_file()
            _lp, lf = self.lang_file(self.db_lang or "uk", "npctalk")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("NPC dialogs", str(e))
            return None
        if number is None:
            number = simpledialog.askinteger(T("NPC dialog as a tree"), T("Dialog number:"),
                                             initialvalue=getattr(self, "_last_dialog", None) or 1, parent=self)
            if number is None:
                return None
        try:
            a, b = talk.span(number)
        except KeyError:
            messagebox.showerror("NPC dialogs", M(f"Dialog {number} does not exist."))
            return None
        pages, edges = npctalk.graph(talk.lines[a:b])
        cols = npctalk.layers(pages, edges)
        text = (lambda k: (lf.get(k) if lf and k else "").replace("[n]", " ").strip())
        win = self.tool_window("NPC dialog as a tree", "1100x700")
        title = text(talk.title_key(number))
        tk.Label(win, text=T("NPC dialog as a tree") + f"  ·  {number}  {title}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every box is a page of the dialog; arrows are buttons that open another page. "
                             "Other buttons (shop, server action) are listed in the box. Scroll with the wheel, "
                             "drag with the right button."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        cv = tk.Canvas(win, bg=G.FIELD, highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=16, pady=10)
        BW, BH, GX, GY = 250, 120, 70, 24
        where = {}
        for ci, col in enumerate(cols):
            for ri, pg in enumerate(col):
                where[pg] = (20 + ci * (BW + GX), 20 + ri * (BH + GY))
        acts = {"shopping": "shop", "n_run": "server action", "n_talk": "page"}
        for pg, (x, y) in where.items():
            words = " ".join(text(k) for k in pages[pg]["texts"])[:150]
            cv.create_rectangle(x, y, x + BW, y + BH, fill=G.PANEL, outline=G.LINE, width=1)
            cv.create_text(x + 8, y + 6, anchor="nw", text=M(f"page {pg}"), fill=G.ACCENT, font=(G.UI, 9, "bold"))
            cv.create_text(x + 8, y + 24, anchor="nw", text=words or "-", fill=G.TEXT, font=(G.UI, 8),
                           width=BW - 16)
            other = [(k, act, t) for a0, k, act, t in edges if a0 == pg and (t is None or t not in pages)]
            line = "  ·  ".join(f"{text(k)[:18]} → {T(acts.get(act, act))}" for k, act, _t in other[:3])
            if line:
                cv.create_text(x + 8, y + BH - 8, anchor="sw", text=line, fill=G.DIM, font=(G.UI, 7), width=BW - 16)
        for a0, k, act, t in edges:
            if t in where and a0 in where:
                x0, y0 = where[a0]
                x1, y1 = where[t]
                sx, sy = x0 + BW, y0 + BH / 2
                ex, ey = (x1, y1 + BH / 2) if x1 > x0 else (x1 + BW / 2, y1 + (BH if y1 < y0 else 0))
                cv.create_line(sx, sy, ex, ey, fill=G.BLUE, arrow="last", width=1.5, smooth=True)
                cv.create_text((sx + ex) / 2, (sy + ey) / 2 - 7, text=text(k)[:22], fill=G.BLUE, font=(G.UI, 7))
        cv.configure(scrollregion=cv.bbox("all") or (0, 0, 10, 10))
        cv.bind("<ButtonPress-3>", lambda e: cv.scan_mark(e.x, e.y))
        cv.bind("<B3-Motion>", lambda e: cv.scan_dragto(e.x, e.y, gain=1))
        cv.bind("<MouseWheel>", lambda e: cv.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        cv.bind("<Button-4>", lambda e: cv.yview_scroll(-1, "units"))
        cv.bind("<Button-5>", lambda e: cv.yview_scroll(1, "units"))
        win.pages, win.edges, win.cols = pages, edges, cols
        return win
