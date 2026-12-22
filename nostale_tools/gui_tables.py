"""A window for the small line files: who gives which quest, tabs of the shops, maps on the world map, words. App inherits TableMixin."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

from . import nos
from .i18n import M, T
from .linetable import TABLES, LineTable


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
TITLES = {"givers": "Who gives which quest", "tabs": "Tabs of the shops", "places": "Maps and their place on the world map", "words": "Words of the typing game", "taboo": "Words players cannot write"}
ABOUT = {
    "givers": "An NPC stands here with every side quest that starts with him (kind 1), or with the start of a part of the main story (kind 0: part, step, level, map). The client marks him from that level on. "
              "Whether he really hands the quest out is up to the server.",
    "tabs": "Every kind of shop shows up to six tabs. Your server says which kind of shop an NPC has (ShopType); the tabs come from here. Empty the last tab to take it away.",
    "places": "Maps with the numbers from - to belong to that place of the world map; -1 = nowhere. The name is a text key. What the mark (DATA) does is not known for sure.",
    "words": "The words players have to type in the mini game. Letters without accents.",
    "taboo": "The short list inside the client; the server has its own.",
}
# what the tabs hold, from the remarks in the file itself
TABS = {1: "Weapons", 2: "Armour", 3: "Gloves and shoes", 4: "Upgrade equipment", 5: "Partner equipment", 6: "Bet on rarity", 7: "Food", 8: "Cooking", 9: "Jewellery", 10: "Add an option to jewellery", 11: "Magic goods",
        12: "Combine resistance", 13: "Alchemy", 14: "Miniland", 15: "Education", 16: "Skills", 17: "Equipment", 18: "General goods", 19: "Pets and partners", 20: "Upgrade a card", 22: "Take items apart",
        25: "Protected bet on rarity", 24: "Protected upgrade", 26: "Card upgrade scroll", 27: "Card upgrade scroll", 32: "General goods", 33: "Take materials apart", 34: "Make buildings", 35: "Appraise relics",
        36: "Reward for crests", 37: "Cooking", 38: "Smith", 41: "Family warehouse", 45: "Perfect a card", 51: "Arena", 57: "Lilith", 66: "Reputation goods: weapons", 67: "Reputation goods: armour",
        68: "Reputation goods: gloves and shoes", 69: "Reputation goods: jewellery", 76: "Change the look of a costume", 78: "Bank", 79: "Rainbow shop", 80: "Tattoo patterns", 81: "Make minerals", 82: "Carve runes",
        83: "Tattoos", 84: "Upgrade tattoos", 89: "Fishing shop", 90: "Cooking", 91: "Card protection scroll", 93: "Fuse specialist wings", 94: "Fuse partner cards", 95: "Tamer's shop", 96: "Upgrade a fairy",
        98: "Hardcore raid tokens", 100: "Make shell powder", 105: "Upgrade shell effects", 108: "Combine resistance", 109: "NosDollar shop"}


class TableMixin:
    LINE_TOOLS = [("Small tables: quest givers, shop tabs, world map, words…", "open_line_tables")]

    def line_table(self, kind: str):
        """(path, LineTable) of the open game, unsaved changes included."""
        spec = TABLES[kind]
        path, e = self._entry(self.gpath(spec["archive"]), spec["file"])
        if e is None:
            raise FileNotFoundError(f"{spec['file']} not found in {spec['archive']}")
        cur = self.pending.get((path, e.name))
        if cur is None or not isinstance(cur[1], LineTable):
            if cur is not None:
                self.flush_pending(path)
            self.pending[path, e.name] = cur = (e, LineTable(nos.decode(e), kind))
        return path, cur[1]

    def line_words(self, kind: str, cells: list[str]) -> str:
        """A row in plain words."""
        if kind == "givers":
            who = self._mname(cells[0])
            if cells[1] == "1":
                name = self.name_fn("quest")
                return f"{who}  →  {name(int(cells[2])) or '#' + cells[2]}"
            return f"{who}  →  {T('main story, part')} {cells[2]}  ·  {self._map_name(int(cells[5])) if len(cells) > 5 else ''}"
        if kind == "tabs":
            return " · ".join(T(TABS[int(c)]) if int(c) in TABS else f"#{c}" for c in cells[1:])
        if kind == "places":
            _, lf = self.lang_file(self.db_lang or "uk", "MapIDData")
            return (lf.get(cells[4]) if lf else "") or ""
        return ""

    def open_line_tables(self, kind: str = "givers"):
        if not self._need_db():
            return None
        win = self.tool_window("Small tables of the game", "980x660")
        head = tk.Frame(win, bg=G.BG)
        head.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(head, text=T("Small tables of the game"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(side="left")
        have = [k for k in TITLES if self._line_there(k)]
        if not have:
            win.destroy()
            self.status.set(T("These tables are not in the game folder."))
            return None
        words = {T(TITLES[k]): k for k in have}
        v_kind, v_find = tk.StringVar(value=T(TITLES[kind if kind in have else have[0]])), tk.StringVar()
        ttk.Combobox(head, textvariable=v_kind, values=list(words), state="readonly", width=38).pack(side="left", padx=14)
        ttk.Entry(head, textvariable=v_find, width=22).pack(side="right")
        tk.Label(head, text=T("Search"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="right", padx=6)
        about = tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(940), justify="left", anchor="w")
        about.pack(fill="x", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        out = tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 10), anchor="w", justify="left", wraplength=self.z(940))
        out.pack(side="bottom", fill="x", padx=16)
        holder = tk.Frame(win, bg=G.BG)
        holder.pack(fill="both", expand=True, padx=16, pady=8)
        st: dict = {"kind": "", "undo": [], "tree": None}

        def table():
            return self.line_table(st["kind"])

        def fill(mark=None, look=False):
            old = st["tree"]
            top = old.yview()[0] if old is not None and old.winfo_exists() and look else 0
            for w in holder.winfo_children():
                w.destroy()
            cols = TABLES[st["kind"]]["cols"]
            tree = self.tree(holder, (*cols, "in words"), (*([70] * len(cols) if len(cols) > 1 else [420]), 440), icon_col=False)
            find, n = v_find.get().strip().lower(), 0
            for line, cells in table()[1].rows():
                say = self.line_words(st["kind"], cells)
                if find and find not in say.lower() and find not in cells:
                    if not any(find in c.lower() for c in cells if not c.lstrip("-").isdigit()):
                        continue
                tree.insert("", "end", iid=str(line), values=(*cells, *[""] * (len(cols) - len(cells)), say), tags=("odd",) if n % 2 else ())
                n += 1
            tree.bind("<Double-1>", cell)
            tree.bind("<Delete>", lambda _e: drop())
            st["tree"] = tree
            if mark is not None and tree.exists(str(mark)):
                tree.selection_set(str(mark))
                tree.see(str(mark))
            elif top:
                tree.yview_moveto(top)
            return n

        def change(fn, what: str, look=True):
            """Runs fn on the table; keeps the lines from before for Undo."""
            path, t = table()
            before = list(t.lines)
            try:
                got = fn(t)
            except (ValueError, UnicodeEncodeError) as e:
                out.configure(text=T("The value was not taken:") + " " + T(str(e)) if isinstance(e, ValueError) and not isinstance(e, UnicodeEncodeError) else T("Letters without accents, please."), fg=G.RED)
                return None
            if t.lines == before:
                return got
            st["undo"].append((st["kind"], before))
            self.mark_dirty(path, f"{TABLES[st['kind']]['file']}: {what}")
            out.configure(text=T("Changed. Press Save to write the files."), fg=G.GREEN)
            return got

        def put(line: int, col: int, value: str) -> bool:
            ok = change(lambda t: t.set_cell(line, col, value), T("one value"))
            if ok:
                fill(line, True)
            return bool(ok)

        def cell(e):
            tree = st["tree"]
            row, col = tree.identify_row(e.y), int(tree.identify_column(e.x)[1:] or 0) - 1
            if not row or not 0 <= col < len(TABLES[st["kind"]]["cols"]):
                return
            x, y, w, h = tree.bbox(row, f"#{col + 1}")
            var = tk.StringVar(value=tree.set(row, col))
            ed = ttk.Entry(tree, textvariable=var)
            ed.place(x=x, y=y, width=w, height=h)
            ed.focus_set()
            ed.select_range(0, "end")
            done = []

            def keep(_e=None):
                if not done:
                    done.append(1)
                    ed.destroy()
                    if var.get().strip() != str(tree.set(row, col)):
                        put(int(row), col, var.get())
            ed.bind("<Return>", keep)
            ed.bind("<FocusOut>", keep)
            ed.bind("<Escape>", lambda _e: (done.append(1), ed.destroy()))

        def marked() -> list[int]:
            return sorted(int(x) for x in st["tree"].selection())

        def copy():
            if not marked():
                out.configure(text=T("Pick a row first."), fg=G.RED)
                return None
            line = marked()[0]
            at = change(lambda t: t.copy(line, [str(t.next_free())] if st["kind"] == "tabs" else None), T("a new row"))
            if at is not None:
                v_find.set("")
                fill(at)
            return at

        def drop():
            lines = marked()
            if not lines:
                out.configure(text=T("Pick a row first."), fg=G.RED)
                return False

            def go(t):
                for x in reversed(lines):
                    t.delete(x)
                return True
            ok = change(go, M(f"{len(lines)} rows deleted"))
            fill(None, True)
            return bool(ok)

        def undo():
            if not st["undo"]:
                return False
            kind_, lines = st["undo"].pop()
            path, t = self.line_table(kind_)
            t.lines, t.changed = list(lines), True
            self.mark_dirty(path, f"{TABLES[kind_]['file']}: {T('Undo')}")
            out.configure(text=T("Taken back."), fg=G.DIM)
            fill(None, True)
            return True

        def switch(*_):
            st["kind"] = words[v_kind.get()]
            about.configure(text=T(ABOUT[st["kind"]]) + "  " + T("Double-click a value to change it."))
            out.configure(text="")
            fill()
        v_kind.trace_add("write", switch)
        v_find.trace_add("write", lambda *_: fill())
        self.button(bar, "New row like this one", copy, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Delete row", drop, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Undo", undo, None, "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        switch()
        win.st, win.v_kind, win.v_find, win.put, win.copy, win.drop, win.undo, win.words = st, v_kind, v_find, put, copy, drop, undo, words
        return win

    def _line_there(self, kind: str) -> bool:
        try:
            return bool(self.line_table(kind)[1].rows())
        except (OSError, ValueError):
            return False
