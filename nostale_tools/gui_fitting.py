"""The fitting room: an item or a monster is seen while it is edited, and all specialist looks and mounts stand side by side.
App inherits FittingMixin."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

from . import sprites
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class FittingMixin:
    FITTING_TOOLS = [("Specialist looks, mounts and other transformations…", "open_morphs")]

    # ------------------------------------------------------------------ pictures
    def dressed(self, cls: int, second: bool, worn: dict[int, int], way: int = 2):
        """(w, h, RGBA) of a character with chosen variants {layer: look number of the item}; None when a file is missing.
        The second value says whether every variant was there."""
        looks = self.looks_get(True)
        if looks is None:
            return None, False
        look = (cls | (128 if second else 0)) << 16 | way
        look = next((i for i in (look, look & ~255 | 2, look & ~255) if i in looks.by_id), None) or next(
            (i for i in looks.by_id if i >> 16 == look >> 16), None) if look not in looks.by_id else look
        if look is None:
            return None, False
        pick, all_there = {}, True
        for layer, want in worn.items():
            cells = looks.by_id[look]["layers"][layer]
            i = next((i for i, (sel, _) in enumerate(cells) if sel == want), None)
            if i is None:
                all_there = False
            else:
                pick[layer] = i
        try:
            fr = [f for f in looks.frames(look, pick) if f[0] and f[1]] if looks.entry(looks.parts(look)[0]) else []
        except Exception:  # noqa: BLE001  - the sprite file is not there
            fr = []
        return ((fr[0][0], fr[0][1], fr[0][4]) if fr else None), all_there

    def editor_picture(self, win, top, kind: str, vnum: str, widgets: dict) -> tk.Label | None:
        """The picture beside the name in the editor. It follows the fields icon, look and skin while you type."""
        if kind not in ("item", "monster", "skill"):
            return None
        box = tk.Frame(top, bg=G.PANEL, highlightthickness=1, highlightbackground=G.LINE)
        box.grid(row=0, column=2, rowspan=3, sticky="ne", padx=(8, 0))
        lab = tk.Label(box, bg=G.PANEL)
        lab.pack(padx=8, pady=(8, 2))
        note = tk.Label(box, bg=G.PANEL, fg=G.DIM, font=(G.UI, 8), text="", wraplength=self.z(130))
        note.pack(padx=6, pady=(0, 6))
        st = {"job": None, "way": 2, "second": False}
        got = self.item_look(vnum) if kind == "item" else None

        def number(key):
            v = widgets.get(key)
            try:
                return int(str(v.get()).strip()) if v is not None else None
            except (ValueError, tk.TclError):
                return None

        def draw():
            st["job"] = None
            if not lab.winfo_exists():
                return
            pic, text = None, ""
            if kind == "monster":
                skin, looks = number("skin"), self.looks_get(False)
                if skin is not None and looks is not None:
                    mine = [i for i in looks.by_id if i >> 16 == skin]
                    look = min(mine, key=lambda i: (i & 255 != st["way"], (i >> 8) & 255, i & 255), default=None)
                    try:
                        fr = [f for f in looks.frames(look) if f[0] and f[1]] if look is not None else []
                    except Exception:  # noqa: BLE001
                        fr = []
                    pic = (fr[0][0], fr[0][1], fr[0][4]) if fr else None
                    text = "" if pic else T("no picture") if mine else T("no such look")
            elif got:
                want = number("look")
                want = got[1] if want is None else want
                mask = number("class_mask")
                mask = got[2] if mask is None else mask
                cls = next((c for c in (1, 2, 3, 4) if mask & (1 << c)), 0) if mask not in (0, 1) else 0
                worn = {sprites.SLOT_LAYER[got[0]]: want}
                pic, there = self.dressed(cls, st["second"], worn, st["way"])
                if pic and not there:
                    other, ok = self.dressed(cls, not st["second"], worn, st["way"])
                    if ok:
                        pic, there = other, True
                text = T(sprites.CLASSES[cls]) if pic and there else T("no such look") if pic else ""
            if pic is None:
                i = number("icon")
                pic = self.icon_picture(i) if i is not None and i >= 0 else None
            img = self.photo(*pic[:3], self.z(120)) if pic else None
            lab.configure(image=img or "", text="" if img else "—", fg=G.DIM)
            lab.image = img
            note.configure(text=text)

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(120, draw)

        def turn(_e=None):
            ways = [2, 1, 0, 6, 5]
            st["way"] = ways[(ways.index(st["way"]) + 1) % len(ways)]
            draw()
        for k in ("icon", "look", "skin", "class_mask"):
            if k in widgets:
                widgets[k].trace_add("write", later)
        lab.configure(cursor="hand2")
        lab.bind("<Button-1>", turn)
        win.after(30, draw)
        win.picture, win.picture_draw, win.picture_note = lab, draw, note
        return lab

    # ------------------------------------------------------------------ 118: transformations
    def open_morphs(self):
        looks = self._need_looks(True)
        if looks is None:
            return None
        models: dict[int, int] = {}
        for i in looks.by_id:
            if i >> 24 and (i >> 16) not in models:
                models[i >> 16] = i
        for i in looks.by_id:                                # a look that stands and faces the viewer is the best one
            if i >> 24 and i & 255 == 2 and (models[i >> 16] & 255 != 2 or i >> 8 & 255 < models[i >> 16] >> 8 & 255):
                models[i >> 16] = i
        rows = sorted(models, key=lambda m: (m >> 8, m & 255))
        win = self._form("Specialist looks, mounts and other transformations", "Everything a player can turn into. Names come from the "
                         "specialist cards; mounts and event looks have none in the files, so give them your own with a right click. "
                         "A click opens the look with all its poses.",
                         (("find", "Name or number", "", None), ("second", "The second gender too", False, bool)), "1040x740")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(win.box, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(fill="both", expand=True)
        for ev, by in (("<Button-4>", -2), ("<Button-5>", 2)):
            cv.bind(ev, lambda _e, by=by: cv.yview_scroll(by, "units"))
        cv.bind("<MouseWheel>", lambda e: cv.yview_scroll(-e.delta // 120, "units"))
        st = {"run": 0, "shown": 0, "empty": 0}
        W, H = 148, 186

        def fill(*_):
            st["run"] += 1
            run = st["run"]
            cv.delete("all")
            cv._keep = []
            q = win.v["find"].get().strip().lower()
            cells = [m for m in rows if (win.v["second"].get() or not m & 128)]
            cells = [m for m in cells if not q or q == str(m >> 8) or q in self.look_label("m", True, m).lower()]
            st["shown"] = st["empty"] = 0
            win.out.configure(text=M(f"{len(cells)} looks"), fg=G.DIM)
            cols = max(1, (max(cv.winfo_width(), 960) - 10) // W)
            cv.configure(scrollregion=(0, 0, cols * W, 10 + (len(cells) // cols + 1) * H))
            cv.yview_moveto(0)

            def some(at: int = 0):
                if run != st["run"] or not cv.winfo_exists():
                    return
                for k in range(at, min(at + 5, len(cells))):
                    m = cells[k]
                    x, y, tag = 6 + (k % cols) * W, 6 + (k // cols) * H, f"c{k}"
                    cv.create_rectangle(x, y, x + W - 6, y + H - 6, fill=G._c("#20242c"), outline="", tags=(tag,))
                    try:
                        fr = [f for f in looks.frames(models[m]) if f[0] and f[1]] if looks.entry(looks.parts(models[m])[0]) else []
                    except Exception:  # noqa: BLE001
                        fr = []
                    if fr:
                        p = self.photo(fr[0][0], fr[0][1], fr[0][4], 132)
                        cv._keep.append(p)
                        cv.create_image(x + W // 2 - 3, y + 70, image=p, tags=(tag,))
                    else:
                        st["empty"] += 1
                        cv.create_text(x + W // 2 - 3, y + 70, text=T("no picture"), fill=G.FAINT, font=(G.UI, 9), tags=(tag,))
                    cv.create_text(x + W // 2 - 3, y + H - 38, text=f"{m >> 8}" + (f" · {T(sprites.CLASSES[m & 127])}" if m & 127 in sprites.CLASSES and m & 127 else ""),
                                   fill=G.ACCENT, font=(G.UI, 8), tags=(tag,))
                    name = self.look_labels().get(f"p:m:{m}") or self.morph_names().get(m >> 8, "")
                    for t in ("Karta Specjalisty ", "Specialist Card"):
                        name = name.replace(t, "").strip()
                    cv.create_text(x + W // 2 - 3, y + H - 22, text=name[:22], fill=G.TEXT, font=(G.UI, 8), tags=(tag,))
                    cv.tag_bind(tag, "<Button-1>", lambda _e, m=m: show(m))
                    cv.tag_bind(tag, "<Button-3>", lambda _e, m=m: self.look_name_dialog("m", True, m) and fill())
                    st["shown"] += 1
                if at + 5 < len(cells):
                    win.after(1, lambda: some(at + 5))
            some()

        def show(m):
            w2 = self.open_character(True)
            if w2:
                w2.v_look.set(str(models[m]))
                w2.load()
            return w2
        for v in win.v.values():
            v.trace_add("write", fill)
        win.after(60, fill)
        win.st, win.fill, win.rows, win.show = st, fill, rows, show
        return win
