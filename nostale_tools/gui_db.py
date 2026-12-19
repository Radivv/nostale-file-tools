"""Database extras in the GUI: filter by fields, compare two records, notes, own changes marked in the list,
drop values, game rates, search and replace in all languages, text check, guided "new record".

Kept apart from gui.py only to keep that file readable; App inherits DbMixin.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import bulk, dbtools, gameedit, history, i18n, patchguard, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
FILE_CAT = {"Item.dat": "items", "monster.dat": "monsters", "Skill.dat": "skills", "Card.dat": "cards",
            "quest.dat": "quests"}
MAIN_KINDS = ("item", "monster", "skill", "buff", "quest")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class DbMixin:
    DB_TOOLS = [("Filter by fields…", "open_field_filter"), ("Compare two records…", "open_compare_records"),
                ("New item, monster or quest (guided)…", "open_wizard"), None,
                ("Value of the drops…", "open_drop_values"), ("Rates of the whole game…", "open_rates"), None,
                ("Search and replace in all languages…", "open_replace_all"), ("Check the texts…", "open_text_check")]

    # ------------------------------------------------------------------ small stores
    def _json(self, name: str) -> dict:
        store = self.__dict__.setdefault("_json_store", {})
        if name not in store:
            try:
                with open(os.path.join(G.CACHE, name), encoding="utf-8") as f:
                    store[name] = json.load(f)
            except (OSError, ValueError):
                store[name] = {}
        return store[name]

    def _json_save(self, name: str) -> None:
        os.makedirs(G.CACHE, exist_ok=True)
        with open(os.path.join(G.CACHE, name), "w", encoding="utf-8") as f:
            json.dump(self._json(name), f, ensure_ascii=False)

    def _kind_data(self, kind: str):
        """(dat file, name function) of a kind."""
        _, dat = self.dat_file(self.kind_file(kind))
        return dat, self.name_fn(kind)

    # ------------------------------------------------------------------ 55: own changes in the list
    def my_changes(self) -> dict[str, set[str]]:
        """category -> numbers of the records this tool has changed (from the history)."""
        if getattr(self, "_my_changes", None) is None:
            out: dict[str, set[str]] = {}
            for batch in history.load(self.history_path()):
                for ch in batch["changes"]:
                    cat = FILE_CAT.get(ch["file"])
                    if cat and ch["type"] == "record":
                        out.setdefault(cat, set()).add(str(ch["key"]))
            self._my_changes = out
        return self._my_changes

    def db_mark_mine(self) -> int:
        """Colour the rows of records you changed. Called after the list is filled."""
        t = getattr(self, "db_tree", None)
        if t is None or self.db_cat not in self.db:
            return 0
        cat = "items" if self.db_cat == "looks" else "monsters" if self.db_cat == "drops" else self.db_cat
        mine = self.my_changes().get(cat, set())
        notes = self._json("record_notes.json")
        kind = gameedit.CAT_KIND.get(self.db_cat)
        rows = self.db[self.db_cat][1]
        t.tag_configure("mine", foreground=G.ACCENT)
        t.tag_configure("noted", foreground=G.BLUE)
        n = 0
        for iid in t.get_children():
            r = rows[int(iid)]
            vnum = str(r[1] if self.db_cat == "looks" else r[0])
            tag = "mine" if vnum in mine else "noted" if f"{kind}:{vnum}" in notes else None
            if tag:
                t.item(iid, tags=tuple(t.item(iid, "tags")) + (tag,))
                n += tag == "mine"
        return n

    # ------------------------------------------------------------------ 56: notes
    def record_note(self, kind: str, vnum) -> str:
        return self._json("record_notes.json").get(f"{kind}:{vnum}", "")

    def record_note_set(self, kind: str, vnum, text: str) -> None:
        d = self._json("record_notes.json")
        if text.strip():
            d[f"{kind}:{vnum}"] = text.strip()[:400]
        else:
            d.pop(f"{kind}:{vnum}", None)
        self._json_save("record_notes.json")

    def note_selected(self, text: str | None = None) -> bool:
        got = self._selected_game_object()
        if not got:
            return False
        kind, vnum = got
        if text is None:
            text = simpledialog.askstring(T("Note"), T("Your note for this record (only you see it; empty = none):"),
                                          initialvalue=self.record_note(kind, vnum), parent=self)
        if text is None:
            return False
        self.record_note_set(kind, vnum, text)
        self.db_details()
        self.db_mark_mine()
        return True

    # ------------------------------------------------------------------ 52, 53: filter by fields
    def field_filter(self, kind: str, text: str) -> list[tuple[str, str, dict]]:
        """(number, name, values) of the records that fit conditions like "level>=50, name~sword"."""
        conds = dbtools.parse_filter(text)
        dat, name = self._kind_data(kind)
        out = []
        for v in dat.index:
            try:
                _, shown = gameedit.values(kind, dat, v)
            except Exception:  # noqa: BLE001
                continue
            nm = name(v) or ""
            if dbtools.matches(shown, nm, conds):
                out.append((v, nm, shown))
        return out

    def open_field_filter(self):
        if not self._need_db():
            return None
        win = self.tool_window("Filter by fields", "860x620")
        tk.Label(win, text=T("Filter by fields"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Write conditions separated by commas, for example:  level>=50, damage_max>500, "
                             "name~sword   ( ~ means \"contains\" ). The field names are listed on the right."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=820, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        v_kind, v_text, v_saved = tk.StringVar(value=T("monster")), tk.StringVar(), tk.StringVar()
        kinds = {T(k): k for k in MAIN_KINDS}
        ttk.Combobox(top, textvariable=v_kind, values=list(kinds), state="readonly", width=12).pack(side="left")
        ent = ttk.Entry(top, textvariable=v_text, width=52)
        ent.pack(side="left", padx=8)
        saved = self._json("filters.json")
        cb = ttk.Combobox(top, textvariable=v_saved, values=sorted(saved), state="readonly", width=20)
        cb.pack(side="right")
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        info = tk.Label(bar, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16)
        fields = tk.Text(body, width=26, bg=G.PANEL, fg=G.DIM, relief="flat", font=(G.UI, 9), highlightthickness=0)
        fields.pack(side="right", fill="y", padx=(8, 0))
        box = tk.Frame(body, bg=G.BG)
        box.pack(side="left", fill="both", expand=True)
        tree = self.tree(box, ("vnum", "name", "values"), (70, 240, 300), icon_col=False)
        win.rows = []

        def show_fields(*_):
            kind = kinds[v_kind.get()]
            try:
                dat, _ = self._kind_data(kind)
                first = next(iter(dat.index))
                names_ = ["name"] + [f[0] for f in gameedit.fields_for(kind, dat, first)]
            except Exception:  # noqa: BLE001
                names_ = ["name"]
            fields.configure(state="normal")
            fields.delete("1.0", "end")
            fields.insert("end", "\n".join(names_))
            fields.configure(state="disabled")

        def run(*_):
            kind = kinds[v_kind.get()]
            try:
                conds = dbtools.parse_filter(v_text.get())
                win.rows = self.field_filter(kind, v_text.get())
            except ValueError as e:
                info.configure(text=M(str(e)))
                return None
            tree.delete(*tree.get_children())
            want = [c[0] for c in conds if c[0] != "name"]
            for i, (v, nm, shown) in enumerate(win.rows[:5000]):
                tree.insert("", "end", iid=str(v), tags=("odd",) if i % 2 else (),
                            values=(v, nm, "   ".join(f"{k}={shown.get(k)}" for k in want)))
            info.configure(text=M(f"{len(win.rows)} records fit"))
            return win.rows

        def save():
            if not v_text.get().strip():
                return False
            name = simpledialog.askstring(T("Filter"), T("Name for this filter:"), parent=win)
            if not name:
                return False
            saved[name.strip()[:40]] = {"kind": kinds[v_kind.get()], "text": v_text.get()}
            self._json_save("filters.json")
            cb.configure(values=sorted(saved))
            return True

        def load(*_):
            f = saved.get(v_saved.get())
            if f:
                v_kind.set(T(f["kind"]))
                v_text.set(f["text"])
                show_fields()
                run()

        def go(*_):
            sel = tree.selection()
            if sel:
                self.jump(gameedit.KINDS[kinds[v_kind.get()]]["cat"], sel[0])
        self.button(bar, "Find", run, None, "Accent.TButton").pack(side="left")
        self.button(bar, "Save this filter…", save, None, "Small.TButton").pack(side="left", padx=8)
        self.button(bar, "Show in the database", go, None, "Small.TButton").pack(side="right")
        info.pack(side="left", padx=8)
        ent.bind("<Return>", run)
        cb.bind("<<ComboboxSelected>>", load)
        tree.bind("<Double-1>", go)
        v_kind.trace_add("write", show_fields)
        show_fields()
        win.run, win.save, win.v_text, win.v_kind, win.tree, win.kinds, win.saved = (
            run, save, v_text, v_kind, tree, kinds, saved)
        return win

    # ------------------------------------------------------------------ 54: two records next to each other
    def compare_records(self, kind: str, a, b) -> list[tuple[str, str, str, bool]]:
        """(field label, value of a, value of b, differs?)"""
        dat, name = self._kind_data(kind)
        fa, sa = gameedit.values(kind, dat, a)
        fb, sb = gameedit.values(kind, dat, b)
        out = [("Name", name(str(a)) or "", name(str(b)) or "", (name(str(a)) or "") != (name(str(b)) or ""))]
        seen = set()
        for f in list(fa) + list(fb):
            if f[0] in seen:
                continue
            seen.add(f[0])
            va, vb = sa.get(f[0], ""), sb.get(f[0], "")
            out.append((f[1], str(va), str(vb), va != vb))
        return out

    def open_compare_records(self, kind: str | None = None, a=None, b=None):
        if not self._need_db():
            return None
        if kind is None:
            got = self._selected_game_object()
            if not got:
                return None
            kind, a = got
            b = simpledialog.askstring(T("Compare"), M(f"Number of the other {kind} to put next to #{a}:"), parent=self)
            if not b:
                return None
        try:
            rows = self.compare_records(kind, a, b)
        except Exception:  # noqa: BLE001
            messagebox.showerror("Compare", "One of the two numbers does not exist.")
            return None
        win = self.tool_window("Compare two records", "720x600")
        tk.Label(win, text=T("Compare two records") + f"  ·  #{a}  ↔  #{b}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        tree = self.tree(box, ("field", f"#{a}", f"#{b}"), (220, 220, 220), icon_col=False)
        tree.tag_configure("diff", foreground=G.ACCENT)
        for label, va, vb, diff in rows:
            tree.insert("", "end", values=(T(label), va, vb), tags=("diff",) if diff else ())
        win.rows = rows
        return win

    # ------------------------------------------------------------------ 45 - 47: guided new record
    def open_wizard(self):
        if not self._need_db():
            return None
        win = self.tool_window("New item, monster or quest", "640x560")
        tk.Label(win, text=T("New item, monster or quest"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("1. Choose what you want to make.   2. Find something similar that is already in the "
                             "game - the new one starts as its copy.   3. Press Next: give it a number and a name, "
                             "then change what should be different."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=600, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        kinds = {T(k): k for k in ("item", "monster", "quest", "skill", "buff")}
        v_kind, v_find = tk.StringVar(value=T("item")), tk.StringVar()
        ttk.Combobox(top, textvariable=v_kind, values=list(kinds), state="readonly", width=12).pack(side="left")
        ent = ttk.Entry(top, textvariable=v_find, width=40)
        ent.pack(side="left", padx=8)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("vnum", "name"), (80, 440), icon_col=False)

        def fill(*_):
            tree.delete(*tree.get_children())
            kind = kinds[v_kind.get()]
            q = v_find.get().strip().lower()
            try:
                dat, name = self._kind_data(kind)
            except Exception:  # noqa: BLE001
                return 0
            n = 0
            for v in dat.index:
                nm = name(v) or ""
                if q and q not in nm.lower() and q != str(v):
                    continue
                tree.insert("", "end", iid=str(v), values=(v, nm), tags=("odd",) if n % 2 else ())
                n += 1
                if n >= 400:
                    break
            return n

        def nxt():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("New", "Pick the record the new one should start from.", parent=win)
                return False
            self.jump(gameedit.KINDS[kinds[v_kind.get()]]["cat"], sel[0])
            win.destroy()
            self.duplicate_selected()
            return True
        self.button(bar, "Next", nxt, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        v_find.trace_add("write", fill)
        v_kind.trace_add("write", fill)
        fill()
        win.fill, win.next, win.tree, win.v_find, win.v_kind = fill, nxt, tree, v_find, v_kind
        return win

    # ------------------------------------------------------------------ 50: what the drops are worth
    def drop_values(self) -> list[tuple[str, str, int, float]]:
        """(monster, name, level, gold worth of one kill), best first."""
        dat, name = self._kind_data("monster")
        prices = {}
        for v, item in getattr(self, "items_by", {}).items():
            try:
                prices[int(v)] = int(item[1])
            except (ValueError, IndexError):
                pass
        out = []
        for v in dat.index:
            worth = dbtools.drop_value(dat, v, prices.get)
            if worth > 0:
                mon = getattr(self, "mon_by", {}).get(str(v))
                level = int(mon[1]) if mon and str(mon[1]).isdigit() else 0
                out.append((v, name(v) or "", level, worth))
        out.sort(key=lambda t: -t[3])
        return out

    def open_drop_values(self):
        if not self._need_db():
            return None
        rows = self.drop_values()
        win = self.tool_window("Value of the drops", "760x600")
        tk.Label(win, text=T("Value of the drops"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("What one kill is worth on average: chance × amount × shop price of every drop. "
                             "Gold that monsters drop directly comes from the server and is not counted."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=720, justify="left").pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        tree = self.tree(box, ("vnum", "monster", "level", "gold per kill"), (70, 320, 70, 140), icon_col=False)
        for i, (v, nm, lv, worth) in enumerate(rows[:5000]):
            tree.insert("", "end", iid=str(v), values=(v, nm, lv, f"{worth:,.0f}"), tags=("odd",) if i % 2 else ())
        tree.bind("<Double-1>", lambda e: tree.selection() and self.jump("monsters", tree.selection()[0]))
        win.rows = rows
        return win

    # ------------------------------------------------------------------ 51: rates
    def apply_rates(self, xp: float = 100, job_xp: float = 100, drop: float = 100, dry: bool = False) -> dict:
        """Scale XP, job XP and drop chances of every monster (in percent of what they are now)."""
        path, dat = self.dat_file(self.kind_file("monster"))
        vnums = list(dat.index)
        res = {"xp": 0, "job_xp": 0, "drops": 0}
        for field, pct in (("xp", xp), ("job_xp", job_xp)):
            if pct != 100:
                res[field] = len(bulk.change("monster", dat, vnums, field, "multiply", pct / 100, dry))
        if drop != 100:
            res["drops"] = dbtools.scale_drops(dat, vnums, drop / 100, dry)
        if not dry and any(res.values()):
            dat.changed = True
            self.mark_dirty(path, f"rates: XP {xp:g} %, job XP {job_xp:g} %, drops {drop:g} %")
        return res

    def open_rates(self):
        if not self._need_db():
            return None
        win = self.tool_window("Rates of the whole game", "520x360")
        tk.Label(win, text=T("Rates of the whole game"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Changes every monster at once. 100 leaves a value as it is, 200 doubles it, 50 halves "
                             "it. A drop chance never goes above 100 %. Private servers often multiply XP and drops "
                             "on the server instead - then leave this alone."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=480, justify="left").pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        v = {k: tk.StringVar(value="100") for k in ("xp", "job_xp", "drop")}
        for r, (key, label) in enumerate((("xp", "XP in %"), ("job_xp", "Job XP in %"), ("drop", "Drop chance in %"))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=5)
            ttk.Entry(form, textvariable=v[key], width=8).grid(row=r, column=1, sticky="w")
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w")
        out.pack(fill="x", padx=16)

        def run(dry):
            try:
                vals = {k: float(x.get().replace(",", ".")) for k, x in v.items()}
            except ValueError:
                out.configure(text=T("Type numbers, for example 150."))
                return None
            res = self.apply_rates(vals["xp"], vals["job_xp"], vals["drop"], dry)
            text = M(f"XP of {res['xp']} monsters, job XP of {res['job_xp']} monsters and {res['drops']} drop chances "
                     + ("would change." if dry else "changed - press Save to write the file."))
            out.configure(text=text)
            if not dry:
                self.status.set(text)
            return res
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        self.button(bar, "Apply", lambda: run(False), "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Count first", lambda: run(True), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.run, win.v = run, v
        return win

    # ------------------------------------------------------------------ 59: search and replace everywhere
    def _lang_objects(self):
        """(language, archive path, file name, LangFile) of every text table of every language in the client."""
        out = []
        for lc, _ in G.LANGS:
            arc = self.gpath(f"NSlangData_{lc.upper()}.NOS")
            if not os.path.isfile(arc):
                continue
            path, _, entries = self._read_any(arc)
            for e in entries:
                if e.name.lower().startswith("_code_"):
                    try:
                        out.append((lc, path, e.name, self.text_obj(arc, e.name, "line")[1]))
                    except Exception:  # noqa: BLE001
                        continue
        return out

    def replace_everywhere(self, find: str, repl: str, match_case: bool = False, dry: bool = True,
                           langs: list[str] | None = None) -> dict[str, int]:
        """language -> number of texts that change."""
        res: dict[str, int] = {}
        touched: dict[str, int] = {}
        for lc, path, _name, lang in self._lang_objects():
            if langs and lc not in langs:
                continue
            keys = dbtools.replace_text(lang, find, repl, match_case, dry)
            if keys:
                res[lc] = res.get(lc, 0) + len(keys)
                touched[path] = touched.get(path, 0) + len(keys)
        if not dry:
            for path, n in touched.items():
                self.mark_dirty(path, f"replaced “{find[:30]}” in {n} texts")
        return res

    def open_replace_all(self):
        win = self.tool_window("Search and replace in all languages", "620x380")
        tk.Label(win, text=T("Search and replace in all languages"), bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Replaces a word or phrase in every text of every language file of the client - "
                             "for example the name of your server. Count first shows how many texts it would touch."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=580, justify="left").pack(anchor="w", padx=16)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        v_find, v_repl, v_case = tk.StringVar(), tk.StringVar(), tk.BooleanVar(value=False)
        for r, (label, var) in enumerate((("Find", v_find), ("Replace with", v_repl))):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=5)
            ttk.Entry(form, textvariable=var, width=44).grid(row=r, column=1, sticky="w", padx=(0, 12))
        tk.Checkbutton(form, text=T("Match upper and lower case"), variable=v_case, bg=G.PANEL, fg=G.TEXT,
                       selectcolor=G.FIELD, activebackground=G.PANEL, activeforeground=G.TEXT, highlightthickness=0,
                       bd=0, font=(G.UI, 9)).grid(row=2, column=1, sticky="w", pady=(0, 8))
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w", wraplength=580)
        out.pack(fill="x", padx=16)

        def run(dry):
            if len(v_find.get()) < 2:
                out.configure(text=T("Type at least two letters to look for."))
                return None
            res = self.replace_everywhere(v_find.get(), v_repl.get(), v_case.get(), dry)
            total = sum(res.values())
            per = ", ".join(f"{k.upper()} {n}" for k, n in sorted(res.items()))
            text = (M(f"{total} texts would change") if dry else M(f"{total} texts changed - press Save to write "
                                                                   "the files")) + (f":  {per}" if per else ".")
            out.configure(text=text)
            if not dry:
                self.status.set(text)
            return res
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        self.button(bar, "Replace", lambda: run(False), "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Count first", lambda: run(True), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.run, win.v_find, win.v_repl = run, v_find, v_repl
        return win

    # ------------------------------------------------------------------ 58, 60: text check
    def text_check(self, lang: str, max_len: int = 0) -> list[tuple[str, str, str, str]]:
        """(file, key, problem, text) for one language."""
        out = []
        for lc, _path, name, obj in self._lang_objects():
            if lc == lang:
                out += [(name, k, p, t) for k, p, t in dbtools.text_issues(obj, max_len)]
        return out

    def open_text_check(self, max_len: int | None = None):
        lang = self.db_lang or "uk"
        if max_len is None:
            max_len = simpledialog.askinteger(T("Check the texts"), T("Also list names longer than how many letters? "
                                                                     "(0 = do not check the length)"),
                                              initialvalue=0, minvalue=0, maxvalue=500, parent=self)
            if max_len is None:
                return None
        rows = self.text_check(lang, max_len)
        win = self.tool_window("Check the texts", "980x600")
        tk.Label(win, text=T("Check the texts") + f"  ·  {lang.upper()}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Slips a player would see: double spaces, spaces at the ends, a missing space after a "
                             "comma, brackets that are not closed, texts that are too long. Spelling is not checked "
                             "- the tool has no dictionary.") + "   " + M(f"{len(rows)} found"),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=940, justify="left").pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        tree = self.tree(box, ("file", "key", "problem", "text"), (170, 90, 220, 440), icon_col=False)
        for i, (name, key, prob, text) in enumerate(rows[:5000]):
            tree.insert("", "end", values=(name, key, M(prob), text[:160]), tags=("odd",) if i % 2 else ())
        win.rows = rows
        return win

    # ------------------------------------------------------------------ 43: report after an update
    def update_report(self, path: str | None = None):
        """A page listing what a game update added and changed (uses the old .bak files)."""
        data_dir = self.game_dir.get()
        files = [n for n in patchguard.replaced(G.CACHE, data_dir) if os.path.isfile(os.path.join(data_dir, n + ".bak"))]
        if not files:
            messagebox.showinfo("After a game update", "There is no old copy to compare with - a report needs the "
                                ".bak file of a file the update replaced.")
            return None
        sections: dict[str, list] = {}
        for arc in files:
            try:
                changes = patchguard.update_changes(data_dir, arc)
            except Exception:  # noqa: BLE001
                continue
            for ch in changes:
                kind = "n" if ch["old"] is None else "r" if ch["new"] is None else "c"
                text = (ch["new"] or ch["old"] or "")
                text = text.split("\t", 1)[-1] if ch["type"] == "line" else history.describe(ch)
                icon = ""
                if ch["file"] == "Item.dat" and ch["new"]:
                    icon = self._icon_uri_of_block(ch["new"])
                head = {"n": "New", "c": "Changed", "r": "Removed"}[kind] + " · " + ch["file"]
                sections.setdefault(head, []).append((kind, ch["key"], text[:300], icon))
        page = dbtools.report_html("Game update report", ", ".join(files),
                                   sorted(sections.items(), key=lambda t: (t[0][0] != "N", t[0])))
        path = path or filedialog.asksaveasfilename(defaultextension=".html", initialfile="update_report.html",
                                                    filetypes=[("HTML", "*.html")])
        if not path:
            return None
        with open(path, "w", encoding="utf-8") as f:
            f.write(page)
        self.status.set(f"Saved {os.path.basename(path)}")
        return path

    def _icon_uri_of_block(self, block: str) -> str:
        try:
            for line in block.split("\r"):
                p = line.strip().split("\t")
                if p[0] == "INDEX" and len(p) > 5:
                    if self.icon_archive is None:
                        self._item_photo("1")
                    e = self.icon_archive[1].get(int(p[5])) if self.icon_archive else None
                    img = zlibnos.image(24, e.data()) if e else None
                    if img and img[0]:
                        return "data:image/png;base64," + base64.b64encode(zlibnos.png(*img)).decode()
        except Exception:  # noqa: BLE001
            pass
        return ""
