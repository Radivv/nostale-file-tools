"""The tree of an item (from what, to what) and the colour of the game's interface. App inherits ItemTreeMixin."""
from __future__ import annotations

import glob
import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from . import i18n, itemgraph, uitheme, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
CAT = {"item": "items", "monster": "monsters", "quest": "quests", "skill": "skills"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ItemTreeMixin:
    TREE_TOOLS = [("From what and to what (tree of an item)…", "open_item_tree"), ("Colour of the game's interface…", "open_ui_theme")]

    # ------------------------------------------------------------------ 214
    def item_graph(self) -> itemgraph.Graph:
        return itemgraph.Graph(self._all_dats(), self._world())

    def open_item_tree(self, item: int | None = None):
        if not self._need_db():
            return None
        win = self._form("From what and to what (tree of an item)",
                         "Left: every way to get the item. Right: everything it is needed for. Open a line to go on from there; double-click = show it in "
                         "the database. Shops, recipes and boxes come from your server world.",
                         (("item", "Item number", item or self._picked("item"), None),), "1040x680")
        gr = self.item_graph()
        names = {"item": self._iname, "monster": self._mname, "quest": self.name_fn("quest"), "skill": self.name_fn("skill")}
        items = getattr(self, "items_by", {})
        words = {"drop": "dropped by", "quest": "quest", "shop": "sold by", "craft": "made from", "box": "in the box", "skill": "skill", "open": "gives"}
        words_to = {"craft": "makes", "quest": "quest", "skill": "skill", "open": "gives"}
        body = tk.Frame(win.box, bg=G.BG)
        body.pack(fill="both", expand=True)
        trees, pics = [], {}

        def pic(v):
            if v not in pics:
                shown = self._shown("item", v) if str(v) in items else None
                p = self.icon_picture(shown.get("icon", -1)) if shown else None
                pics[v] = self.photo(*p, 24) if p else ""
            return pics[v]

        for side, title in ((0, "From what"), (1, "To what")):
            f = tk.Frame(body, bg=G.PANEL)
            f.place(relx=.5 * side, rely=0, relwidth=.495, relheight=1)
            tk.Label(f, text=T(title), bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 11, "bold")).pack(anchor="w", padx=10, pady=6)
            t = ttk.Treeview(f, columns=("how", "detail"), show="tree headings", selectmode="browse")
            t.heading("#0", text=T("name"))
            t.heading("how", text=T("how"))
            t.heading("detail", text=T("detail"))
            t.column("#0", width=self.z(270))
            t.column("how", width=self.z(90), stretch=False)
            t.column("detail", width=self.z(110), stretch=False)
            sb = ttk.Scrollbar(f, orient="vertical", command=t.yview)
            t.configure(yscrollcommand=sb.set)
            sb.pack(side="right", fill="y")
            t.pack(fill="both", expand=True)
            t.at = {}
            trees.append(t)

        def rows_of(side, v):
            rows = (gr.from_what if side == 0 else gr.to_what).get(v, [])
            order = ("craft", "shop", "box", "open", "quest", "skill", "drop")
            return sorted(rows, key=lambda r: (order.index(r[0]), -float(r[3].split("%")[0]) if r[0] in ("drop", "box", "open") else 0))

        def put(side, parent, v, above):
            t = trees[side]
            for how, kind, n, detail in rows_of(side, v)[:400]:
                if how == "shop":
                    detail = self._map_name(int(detail)) or detail
                iid = t.insert(parent, "end", text=f" {names[kind](n) or '?'}  #{n}", image=pic(n) if kind == "item" else "",
                               values=(T((words if side == 0 else words_to).get(how, how)), detail))
                t.at[iid] = (kind, n, above | {v})
                if kind == "item" and n not in above | {v} and rows_of(side, n):
                    t.insert(iid, "end", text="…")            # filled when it is opened

        def opened(side):
            t = trees[side]
            iid = t.focus()
            kids = t.get_children(iid)
            if iid in t.at and len(kids) == 1 and kids[0] not in t.at:
                t.delete(kids[0])
                kind, n, above = t.at[iid]
                put(side, iid, n, above)

        def fill(*_):
            v = win.v["item"].get().strip()
            for t in trees:
                t.delete(*t.get_children())
                t.at.clear()
            if not v.isdigit():
                return
            for side in (0, 1):
                put(side, "", int(v), frozenset())
            a, b = len(rows_of(0, int(v))), len(rows_of(1, int(v)))
            win.out.configure(text=M(f"{a} ways to get it, {b} uses"), fg=G.TEXT if a else G.RED)

        def go(side):
            t = trees[side]
            if t.focus() in t.at:
                kind, n, _ = t.at[t.focus()]
                self.jump(CAT[kind], str(n))

        def lonely():
            """Items a quest, a recipe or a skill needs, but nothing gives."""
            rows = [(i, self._iname(i), ", ".join(f"{T(words_to.get(h, h))} {names[k](n) or n}" for h, k, n, _ in gr.to_what[i][:4]))
                    for i in sorted(gr.dead_ends()["no source"])]
            return self._list_window("Needed, but nobody gives it", "Items a quest, a recipe or a skill asks for, while no monster, quest, shop or box gives "
                                     "them. Many are given by the server in the real game, so look before you change something.",
                                     ("number", "name", "needed for"), (80, 240, 460), rows, "items")
        for side in (0, 1):
            trees[side].bind("<<TreeviewOpen>>", lambda _e, s=side: opened(s))
            trees[side].bind("<Double-1>", lambda _e, s=side: go(s))
        self._name_hint(win, "item", self._iname)
        win.v["item"].trace_add("write", fill)
        self.button(win.bar, "Needed, but nobody gives it…", lonely, None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.trees, win.fill, win.opened, win.lonely, win.graph = trees, fill, opened, lonely, gr
        return win

    # ------------------------------------------------------------------ 233
    def ui_pictures(self) -> list[tuple[str, int]]:
        """[(archive path, number)] of the pictures the windows and buttons of the game are cut from."""
        out = []
        for p in sorted(glob.glob(os.path.join(self.game_path, "NStpuData*.NOS"))):
            path, _, es = self._read_any(p)
            out += [(path, e.id) for e in es]
        return out

    def open_ui_theme(self):
        pics = self.ui_pictures()
        if not pics:
            messagebox.showinfo("Colour of the game's interface", "The files NStpuData… with the pictures of the interface are not in the game folder.")
            return None
        win = self.tool_window("Colour of the game's interface", "980x720")
        tk.Label(win, text=T("Colour of the game's interface"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Buttons, bars and windows of the game get another colour; drawings and letters stay. Left as it is now, right the new one. "
                             "Pictures you had changed yourself are changed too."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(940),
                 justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        row = tk.Frame(win, bg=G.BG)
        row.pack(fill="x", padx=16, pady=8)
        view = tk.Frame(win, bg=G.BG)
        view.pack(fill="both", expand=True, padx=16)
        left, right = tk.Label(view, bg=G._c("#3a3d46")), tk.Label(view, bg=G._c("#3a3d46"))
        left.pack(side="left", expand=True)
        right.pack(side="left", expand=True)
        st = {"at": 0, "hue": 42.0, "power": 1.0, "name": "gold"}
        v_panel = tk.BooleanVar(value=True)
        v_hue = tk.DoubleVar(value=42)

        def image_of(i):
            path, n = pics[i]
            _, kind, es = self._read_any(path)
            e = next(e for e in es if e.id == n)
            return kind, e, zlibnos.image(kind, e.data())

        def draw():
            _, _, img = image_of(st["at"])
            if not img or not img[0]:
                return
            w, h, px = img
            for lab, p in ((left, px), (right, uitheme.recolor(px, st["hue"], st["power"], v_panel.get()))):
                lab.pic = self.photo(*((w, h, p) if w <= 460 else (460, h * 460 // w, zlibnos.resize(w, h, p, 460, h * 460 // w))), 470)
                lab.configure(image=lab.pic)

        def pick(name):
            _, st["hue"], st["power"] = uitheme.THEMES[name]
            st["name"] = name
            v_hue.set(st["hue"])
            draw()

        def turn(_v=None):
            st["hue"] = float(v_hue.get())
            if getattr(win, "_soon", None):
                win.after_cancel(win._soon)
            win._soon = win.after(150, draw)

        def step(d):
            st["at"] = (st["at"] + d) % len(pics)
            draw()

        def apply():
            win.configure(cursor="watch")
            win.update_idletasks()
            touched: dict[str, int] = {}
            for i, (path, _) in enumerate(pics):
                kind, e, img = image_of(i)
                if not img or not img[0]:
                    continue
                w, h, px = img
                new = uitheme.recolor(px, st["hue"], st["power"], v_panel.get())
                if new != px:
                    zlibnos.set_data(e, zlibnos.encode_image(kind, e.data(), w, h, new))
                    touched[path] = touched.get(path, 0) + 1
            for path, n in touched.items():
                self.mark_dirty(path, f"interface colour on {n} pictures")
            self.status.set(M(f"{sum(touched.values())} interface pictures have the new colour. Press Save to write the files."))
            win.destroy()
            return sum(touched.values())
        for name, (word, hue, power) in uitheme.THEMES.items():
            import colorsys
            c = "#%02x%02x%02x" % tuple(round(255 * x) for x in colorsys.hsv_to_rgb(hue / 360, .75 * power, .85))
            tk.Button(row, text=T(word), bg=c, fg="#111111", activebackground=c, relief="flat", bd=0, padx=12, pady=6, font=(G.UI, 9, "bold"),
                      command=lambda n=name: pick(n), highlightthickness=0, cursor="hand2").pack(side="left", padx=(0, 6))
        tk.Scale(row, from_=0, to=359, orient="horizontal", variable=v_hue, command=turn, bg=G.BG, fg=G.DIM, troughcolor=G.FIELD, highlightthickness=0,
                 bd=0, length=self.z(180), showvalue=False, activebackground=G.ACCENT).pack(side="left", padx=8)
        ttk.Checkbutton(row, text=T("Dark windows too"), variable=v_panel, command=draw).pack(side="left", padx=8)
        self.button(bar, "◀", lambda: step(-1), None, "Small.TButton").pack(side="left")
        self.button(bar, "▶", lambda: step(1), None, "Small.TButton").pack(side="left", padx=4)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left", padx=8)
        self.button(bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        draw()
        win.pick, win.apply, win.step, win.st = pick, apply, step, st
        return win
