"""Whole-game reports in the GUI: items nobody can get, monsters nobody meets, quest chains, the map network,
upgrade costs, texts next to each other, untranslated texts, glossary, Excel export and import.

Kept apart from gui.py only to keep that file readable; App inherits ReportMixin.
"""
from __future__ import annotations

import csv
import io
import os
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import analysis, bulk, dbtools, gameedit, i18n, world, xlsx, questtools
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
SHEET_KINDS = ("item", "monster", "skill", "buff", "quest")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ReportMixin:
    REPORT_TOOLS = [("Items nobody can get…", "open_unobtainable"), ("Monsters that stand nowhere…", "open_unplaced"),
                    ("Quest chains…", "open_quest_chains"), ("Map network (portals)…", "open_portal_graph"),
                    ("Upgrading: chances and costs…", "open_upgrade_table"), None,
                    ("Texts in two languages side by side…", "open_text_side"),
                    ("Glossary check of a translation…", "open_glossary"), None,
                    ("Whole database to Excel…", "export_xlsx"), ("Changes from Excel…", "import_xlsx")]

    # ------------------------------------------------------------------ shared list window
    def _list_window(self, title: str, intro: str, cols, widths, rows, jump_cat: str | None = None):
        win = self.tool_window(title, "820x620")
        tk.Label(win, text=T(title) + f"   ·   {len(rows):,}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T(intro), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=780, justify="left").pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        tree = self.tree(box, cols, widths, icon_col=False)
        for i, r in enumerate(rows[:20000]):
            tree.insert("", "end", iid=str(i), values=r, tags=("odd",) if i % 2 else ())

        def save(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                                        initialfile=title.lower().replace(" ", "_")[:40] + ".csv")
            if path:
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    w = csv.writer(f, delimiter=";")
                    w.writerow([T(c) for c in cols])
                    w.writerows(rows)
                self.status.set(f"Saved {os.path.basename(path)}")
            return path
        if jump_cat:
            tree.bind("<Double-1>", lambda e: tree.selection() and self.jump(
                jump_cat, str(rows[int(tree.selection()[0])][0])))
        self.button(bar, "Save as table…", save, None, "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.rows, win.tree, win.save, win.bar = rows, tree, save, bar
        return win

    def _world(self) -> dict | None:
        path = self.world_path()
        return world.load(path) if os.path.isfile(path) else None

    def _drops(self) -> dict[int, list[int]]:
        _, dat = self.dat_file(self.kind_file("monster"))
        return {int(v): [i for i, _, _ in dbtools.drops_of(dat, v)] for v in dat.index}

    def _iname(self, v) -> str:
        return getattr(self, "items_by", {}).get(str(v), [0, 0, f"#{v}"])[2]

    def _mname(self, v) -> str:
        return getattr(self, "mon_by", {}).get(str(v), [0, 0, f"#{v}"])[2]

    # ------------------------------------------------------------------ 34, 35
    def open_unobtainable(self):
        if not self._need_db():
            return None
        w = self._world()
        vn = analysis.unobtainable(self.gd.get("items", {}), self._drops(), w)
        rows = [(v, self._iname(v), T(self.gd["items"][str(v)].get("type", "")), self.gd["items"][str(v)].get("level", ""))
                for v in vn]
        tail = (" Quest prizes, boxes and the item mall come from the server and are not seen here - so this is "
                "a list to look through, not a list of mistakes.")
        intro = ("Weapons, armour, costumes, jewellery and specialist cards that no monster drops"
                 + (" and no shop or recipe of the server world gives." if w else ".") + tail)
        return self._list_window("Items nobody can get", intro, ("vnum", "name", "type", "level"), (80, 380, 140, 70),
                                 rows, "items")

    def open_unplaced(self):
        if not self._need_db():
            return None
        w = self._world()
        if not w or not w.get("monsters"):
            messagebox.showinfo("Server world", "The server world has no monsters yet (Tools - Server world).")
            return None
        vn = analysis.monsters_not_placed(self.gd.get("monsters", {}), w)
        rows = [(v, self._mname(v), self.gd["monsters"][str(v)].get("level", "")) for v in vn]
        return self._list_window("Monsters that stand nowhere", "Monsters and NPCs of the client that no map of the "
                                 "server world uses. Bosses that appear in events or raids are placed by the server.",
                                 ("vnum", "name", "level"), (80, 440, 80), rows, "monsters")

    # ------------------------------------------------------------------ 36, 37
    def quest_links(self) -> dict[int, int]:
        _, dat = self.dat_file(self.kind_file("quest"))
        out = {}
        for v in dat.index:
            try:
                follow = questtools.links(dat, v)            # 9999 there = one quest per class, not a number
                out[int(v)] = follow[0] if follow else -1
            except Exception:  # noqa: BLE001
                continue
        return out

    def open_quest_chains(self):
        if not self._need_db():
            return None
        chains, broken = analysis.quest_chains(self.quest_links())
        name = self.name_fn("quest")
        rows = [(c[0], len(c), " → ".join(str(q) for q in c[:14]) + (" …" if len(c) > 14 else ""),
                 name(str(c[0])) or "") for c in chains]
        rows += [(q, "!", M(f"points to quest {n}, which is not in the file"), name(str(q)) or "") for q, n in broken]
        return self._list_window("Quest chains", "Quests that lead into each other (the field “Next quest”), longest "
                                 "first. Rows with ! point to a quest that does not exist.",
                                 ("first quest", "steps", "chain", "name"), (90, 60, 420, 220), rows, "quests")

    # ------------------------------------------------------------------ 54, 14
    def open_portal_graph(self):
        w = self._world()
        if not w or not w.get("portals"):
            messagebox.showinfo("Server world", "The server world has no portals yet (Tools - Server world).")
            return None
        g = analysis.portal_graph(w)
        win = self.tool_window("Map network (portals)", "900x760")
        tk.Label(win, text=T("Map network (portals)"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        start = min(g)
        lost = analysis.unreachable(g, start)
        one = analysis.one_way(g)
        tk.Label(win, text=M(f"{len(g)} maps, {sum(len(v) for v in g.values())} portals. From map {start} you cannot "
                             f"reach {len(lost)} maps; {len(one)} portals have no way back.")
                 + ("  " + T("Red: cannot be reached. Dashed: one way.") if lost or one else ""),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=860, justify="left").pack(anchor="w", padx=16)
        cv = tk.Canvas(win, bg=G.PANEL, highlightthickness=0, width=860, height=660)
        cv.pack(padx=16, pady=10, fill="both", expand=True)
        pos = analysis.layout(list(g), 860, 660)
        name = lambda m: getattr(self, "map_names", {}).get(m, "")
        for a, nb in g.items():
            for b in nb:
                x0, y0 = pos[a]
                x1, y1 = pos[b]
                cv.create_line(x0, y0, x1, y1, fill=G.LINE if a in g.get(b, ()) else G.ACCENT,
                               dash=() if a in g.get(b, ()) else (4, 3), arrow="last" if a not in g.get(b, ()) else "")
        for m, (x, y) in pos.items():
            col = G.RED if m in lost else G.BLUE
            cv.create_oval(x - 7, y - 7, x + 7, y + 7, fill=col, outline="")
            cv.create_text(x, y - 13, text=str(m) + (f" {name(m)}" if name(m) else ""), fill=G.TEXT, font=(G.UI, 8))
        win.graph, win.lost, win.one_way = g, lost, one
        return win

    # ------------------------------------------------------------------ 38
    def open_upgrade_table(self):
        rows = []
        for r in analysis.upgrade_table():
            rows.append((f"+{r['from']} → +{r['to']}", f"{r['success']:g} %", f"{r['fixed']:g} %", f"{r['fail']:g} %",
                         f"{r['gold']:,}", r["cella"], f"{r['gems']} × {T(r['gem'])}" + (f", {r['shards']} ×"
                                                                                     f" {T('shard')}" if r["shards"] else ""),
                         f"{r['attempts']:.1f}", f"{r['gold_expected']:,.0f}", f"{r['reach'] * 100:.3g} %"))
        return self._list_window("Upgrading: chances and costs", "Values of the NosCore server (they can differ on your "
                                 "server). A failed try keeps the level, “fixed” ends upgrading. Tries = average tries "
                                 "for this step; Reach = chance to get there from +0 at all.",
                                 ("step", "success", "fixed", "fail", "gold", "cella", "gems", "tries",
                                  "gold on average", "reach"),
                                 (90, 70, 60, 60, 90, 60, 190, 50, 110, 70), rows)

    # ------------------------------------------------------------------ 45, 46, 47
    def lang_texts(self, lang: str) -> dict[str, str]:
        """key -> text of every text table of one language (the key is file kind + key, so tables stay apart)."""
        out = {}
        for lc, _p, name, obj in self._lang_objects():
            if lc != lang:
                continue
            kind = name.lower().split("_", 3)[-1]               # _code_uk_Item.txt -> item.txt
            for k in obj.index:
                out[f"{kind}/{k}"] = obj.get(k) or ""
        try:                                        # the texts of the game window too (NScliData)
            _, cs = self.client_strings(lang.upper())
            for k, t in cs.items():
                out[f"window/{k}"] = t
        except Exception:  # noqa: BLE001
            pass
        return out

    def open_text_side(self, a: str = "uk", b: str | None = None, only_same: bool = False):
        langs = sorted({lc for lc, *_ in self._lang_objects()})
        if len(langs) < 2:
            messagebox.showinfo("Texts", "The client has only one language.")
            return None
        b = b or next((x for x in langs if x != a), langs[0])
        win = self.tool_window("Texts in two languages side by side", "1100x680")
        tk.Label(win, text=T("Texts in two languages side by side"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        va, vb, vq, vsame = tk.StringVar(value=a), tk.StringVar(value=b), tk.StringVar(), tk.BooleanVar(value=only_same)
        for var in (va, vb):
            ttk.Combobox(top, textvariable=var, values=langs, state="readonly", width=5).pack(side="left", padx=(0, 6))
        ttk.Entry(top, textvariable=vq, width=28).pack(side="left", padx=8)
        tk.Checkbutton(top, text=T("Only texts left as in English"), variable=vsame, bg=G.BG, fg=G.TEXT,
                       selectcolor=G.FIELD, activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0, bd=0,
                       font=(G.UI, 9)).pack(side="left", padx=8)
        info = tk.Label(top, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        info.pack(side="right")
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        tree = self.tree(box, ("key", "first", "second"), (170, 430, 430), icon_col=False)
        cache: dict[str, dict] = {}

        def texts(lc):
            if lc not in cache:
                cache[lc] = self.lang_texts(lc)
            return cache[lc]

        def fill(*_):
            tree.delete(*tree.get_children())
            ta, tb = texts(va.get()), texts(vb.get())
            keys = analysis.same_as_english(texts("uk"), tb) if vsame.get() else sorted(set(ta) | set(tb))
            q = vq.get().strip().lower()
            n = 0
            for k in keys:
                x, y = ta.get(k, ""), tb.get(k, "")
                if q and q not in x.lower() and q not in y.lower() and q not in k.lower():
                    continue
                if n < 5000:
                    tree.insert("", "end", values=(k, x[:200], y[:200]), tags=("odd",) if n % 2 else ())
                n += 1
            info.configure(text=M(f"{n} texts"))
            win.count = n
            return n
        for var in (va, vb, vq):
            var.trace_add("write", fill)
        vsame.trace_add("write", fill)
        fill()
        win.fill, win.va, win.vb, win.vsame, win.vq = fill, va, vb, vsame, vq
        return win

    def open_glossary(self, lang: str | None = None, text: str | None = None):
        lang = lang or (self.db_lang if self.db_lang and self.db_lang != "uk" else None)
        if not lang:
            lang = simpledialog.askstring(T("Glossary"), T("Language to check (for example pl, de, fr):"), parent=self)
        if not lang:
            return None
        if text is None:
            path = filedialog.askopenfilename(title=T("Glossary: a text file with lines like  Act 4 = Akt 4"),
                                              filetypes=[("Text", "*.txt *.csv"), ("All files", "*.*")])
            if not path:
                return None
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                text = f.read()
        pairs = analysis.parse_glossary(text)
        misses = analysis.glossary_misses(pairs, self.lang_texts("uk"), self.lang_texts(lang.lower()))
        other = self.lang_texts(lang.lower())
        rows = [(k, en, want, other.get(k, "")[:160]) for k, en, want in misses]
        return self._list_window("Glossary check", "Texts whose English version has a term of your glossary, but the "
                                 "translation does not have the agreed word.", ("key", "term", "should be", "text"),
                                 (170, 140, 140, 360), rows)

    # ------------------------------------------------------------------ 41, 42
    def export_xlsx(self, path: str | None = None):
        if not self._need_db():
            return None
        path = path or filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="nostale_database.xlsx",
                                                    filetypes=[("Excel", "*.xlsx")])
        if not path:
            return None
        sheets = []
        for kind in SHEET_KINDS:
            try:
                _, dat = self.dat_file(self.kind_file(kind))
            except Exception:  # noqa: BLE001
                continue
            rows = list(csv.reader(io.StringIO(bulk.to_csv(kind, dat, sorted(dat.vnums()), self.name_fn(kind))),
                                   delimiter=";"))
            if rows:
                sheets.append((kind, rows[0], rows[1:]))
        xlsx.write(path, sheets)
        self.status.set(f"Saved {os.path.basename(path)}: {len(sheets)} sheets")
        return path

    def import_xlsx(self, path: str | None = None, confirm: bool = True):
        if not self._need_db():
            return None
        path = path or filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")])
        if not path:
            return None
        try:
            book = xlsx.read(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Excel", f"This file cannot be read.\n\n{e}")
            return None
        done = {}
        for sheet, rows in book.items():
            kind = sheet.lower().rstrip("s")
            if kind not in SHEET_KINDS or not rows:
                continue
            buf = io.StringIO()
            csv.writer(buf, delimiter=";", lineterminator="\r\n").writerows(rows)
            with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
                f.write(buf.getvalue())
                tmp = f.name
            try:
                done[kind] = self.csv_import(tmp, confirm=confirm, kind=kind)
            finally:
                os.remove(tmp)
        if not done:
            messagebox.showinfo("Excel", "No sheet named item, monster, skill, buff or quest was found.")
        return done
