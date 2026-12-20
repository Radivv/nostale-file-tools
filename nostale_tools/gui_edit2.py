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

from . import analysis, bulk, gameedit, i18n, pixels, snapshot, splash, typos, zlibnos
from .extras import parse_numbers, picture_number
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

KIND_NAMES = {"item": "Items", "monster": "Monsters", "skill": "Skills", "buff": "Buffs", "quest": "Quests"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Edit2Mixin:
    EDIT2_TOOLS = [("Edit many records in a table…", "open_table_editor"), ("Copy a whole set of records…",
                   "open_set_copy"), ("Move a monster to another level…", "open_monster_level"),
                   ("History of the picked record…", "open_record_history"), ("Possible typos in the texts…",
                   "open_typos"), ("Translate automatically (DeepL / LibreTranslate)…", "open_auto_translate"), None,
                   ("Copies of the game files (before big changes)…", "open_snapshots"),
                   ("Find a tool…", "open_tool_search")]

    # ------------------------------------------------------------------ 21: find a tool, 20: pin it
    def tool_items(self) -> list[tuple[str, object]]:
        out = []
        for group in (self.TOOLS, self.MORE_TOOLS, self.DB_TOOLS, self.EXTRA_TOOLS, self.REPORT_TOOLS,
                      self.REPORT2_TOOLS, self.CLIENT_TOOLS, self.FONT_TOOLS, self.EDIT2_TOOLS, self.PROGRAM_TOOLS):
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
                    lf.set(f"zts{k}e", text.encode("ascii", "replace").decode())
            if desc_key:
                lf.copy(desc_key, f"zts{k + 1}e")
            self.mark_dirty(lp, f"name of new {kind} {new}")
        dat.duplicate(vnum, new, replace)
        self.mark_dirty(path, f"new {kind} {new} (copy of {vnum})")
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
                    rgba = zlibnos.resize(w, h, rgba, cur[0], cur[1])
                    w, h = cur[0], cur[1]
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
            self.raw_files.clear()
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
        tk.Label(win, text=T("Left button draws, right button takes the colour under the mouse. Apply puts the "
                             "picture back; Save writes the file."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=8)
        st = {"tool": tk.StringVar(value="pen"), "color": (214, 170, 76, 255), "undo": [], "size": tk.IntVar(value=1)}
        for key, label in (("pen", "Pencil"), ("erase", "Eraser"), ("fill", "Fill")):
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

        def down(ev):
            c = cell(ev)
            if c:
                st["undo"].append(bytes(rgba))
                del st["undo"][:-30]
                paint_at(*c)
                draw()

        def move(ev):
            c = cell(ev)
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
