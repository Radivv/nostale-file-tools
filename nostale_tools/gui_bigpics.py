"""The big pictures of the game - login, loading, story, portraits - and the pictures its windows are made of. App inherits BigPicsMixin."""
from __future__ import annotations

import glob
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, pictools, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
LOGIN = (1, 6, 103, 104, 105, 106, 107)                      # the same picture for every size of the game window
GROUPS = [("Login and start", lambda n: n < 6 or n in LOGIN), ("Choosing a character", lambda n: 7 <= n <= 16), ("Map of the world", lambda n: 98 <= n <= 101),
          ("Loading and story", lambda n: n in (102, 108, 1005, 1020) or 504 <= n <= 509 or 517 <= n <= 520), ("Minigames", lambda n: 500 <= n <= 503),
          ("Arena", lambda n: 510 <= n <= 516), ("Specialist cards", lambda n: 2000 <= n < 3000), ("People who talk", lambda n: 5000 <= n < 6000), ("Others", lambda n: True)]


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


def fill(w: int, h: int, px: bytes, nw: int, nh: int) -> bytes:
    """A picture that fills nw x nh: enlarged or made smaller, what sticks out at the sides is cut off evenly."""
    k = max(nw / w, nh / h)
    cw, ch = min(w, round(nw / k)), min(h, round(nh / k))
    x, y = (w - cw) // 2, (h - ch) // 2
    if (cw, ch) != (w, h):
        w, h, px = pictools.cut(w, h, px, x, y, x + cw, y + ch)
    if (w, h) == (nw, nh):
        return px
    return (pictools.quick if px[3::4].count(255) == w * h else pictools.smooth)(w, h, px, nw, nh)[2]


class BigPicsMixin:
    BIG_TOOLS = [("Login, loading and other big pictures…", "open_big_pics")]

    def big_pics(self) -> list[tuple[str, str, int]]:
        """[(group, archive, number)] of every big picture and of the pictures the windows are cut from."""
        out = []
        path = os.path.join(self.game_path, "NS4BbData.NOS")
        if os.path.isfile(path):
            p, kind, es = self._read_any(path)
            for e in es:
                if len(e.raw) > 16:
                    out.append((next(g for g, fn in GROUPS if fn(e.id)), p, e.id))
        for f in sorted(glob.glob(os.path.join(self.game_path, "NStpuData*.NOS"))):
            p, _, es = self._read_any(f)
            out += [("Windows and buttons", p, e.id) for e in es]
        return out

    def big_pic(self, path: str, number: int):
        _, kind, es = self._read_any(path)
        e = next(e for e in es if e.id == number)
        try:
            return zlibnos.image(kind, e.data())
        except Exception:  # noqa: BLE001 - an empty entry
            return None

    def big_pic_put(self, path: str, number: int, w: int, h: int, px: bytes) -> bool:
        """Another picture; it is brought to the size the game expects."""
        path, kind, es = self._read_any(path)
        e = next(e for e in es if e.id == number)
        old = zlibnos.image(kind, e.data())
        if not old or not old[0]:
            return False
        zlibnos.set_data(e, zlibnos.encode_image(kind, e.data(), old[0], old[1], fill(w, h, px, old[0], old[1])))
        self.mark_dirty(path, f"picture #{number}")
        return True

    def open_big_pics(self):
        have = self.big_pics()
        if not have:
            messagebox.showinfo("Login, loading and other big pictures", "The files NS4BbData.NOS and NStpuData… are not in the game folder.")
            return None
        win = self.tool_window("Login, loading and other big pictures", "1060x760")
        tk.Label(win, text=T("Login, loading and other big pictures"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Click a picture, then put your own in its place. Any size will do: it is brought to the size of the game, what sticks out is cut off evenly. "
                             "Pictures of windows and buttons hold many small parts - save them, paint over them and put them back."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=self.z(1020), justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        left = tk.Frame(body, bg=G.PANEL)
        left.pack(side="left", fill="y")
        right = tk.Frame(body, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        big = tk.Label(right, bg=G.PANEL)
        big.pack(fill="x")
        info = tk.Label(right, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w")
        info.pack(fill="x", pady=4)
        hold = tk.Frame(right, bg=G.BG)
        hold.pack(fill="both", expand=True)
        cv = tk.Canvas(hold, bg=G.PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(hold, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(fill="both", expand=True)
        for ev, by in (("<Button-4>", -2), ("<Button-5>", 2)):
            cv.bind(ev, lambda _e, by=by: cv.yview_scroll(by, "units"))
        cv.bind("<MouseWheel>", lambda e: cv.yview_scroll(-e.delta // 120, "units"))
        st = {"group": have[0][0], "at": None, "run": 0, "pics": {}, "cells": []}
        names = {}

        def small(path, n):
            if (path, n) not in st["pics"]:
                img = self.big_pic(path, n)
                if not img or not img[0]:
                    st["pics"][path, n] = None
                else:
                    k = min(132 / img[0], 100 / img[1])
                    w, h = max(1, int(img[0] * k)), max(1, int(img[1] * k))
                    st["pics"][path, n] = self.photo(w, h, zlibnos.resize(*img[:3], w, h), 134)
            return st["pics"][path, n]

        def draw():
            st["run"] += 1
            run = st["run"]
            cv.delete("all")
            for g, lab in names.items():
                lab.configure(fg=G.ACCENT if g == st["group"] else G.TEXT)
            st["cells"] = cells = [(p, n) for g, p, n in have if g == st["group"]]
            cols = max(1, (max(cv.winfo_width(), 700) - 8) // 142)
            cv.configure(scrollregion=(0, 0, 10, 10 + (len(cells) // cols + 1) * 124))
            cv.yview_moveto(0)

            def some(at=0):
                if run != st["run"] or not cv.winfo_exists():
                    return
                for i in range(at, min(at + 4, len(cells))):
                    x, y, tag = 6 + i % cols * 142, 6 + i // cols * 124, f"c{i}"
                    p = small(*cells[i])
                    cv.create_rectangle(x, y, x + 136, y + 118, fill=G.FIELD, outline="", tags=(tag,))
                    if p:
                        cv.create_image(x + 68, y + 52, image=p, tags=(tag,))
                    cv.create_text(x + 68, y + 110, text=f"#{cells[i][1]}", fill=G.DIM, font=(G.UI, 8), tags=(tag,))
                    cv.tag_bind(tag, "<Button-1>", lambda _e, i=i: pick(i))
                if at + 4 < len(cells):
                    win.after(1, lambda: some(at + 4))
            some()

        def pick(i):
            st["at"] = st["cells"][i]
            show()

        def show():
            path, n = st["at"]
            img = self.big_pic(path, n)
            if not img or not img[0]:
                return
            k = min(700 / img[0], 300 / img[1], 1)
            w, h = max(1, int(img[0] * k)), max(1, int(img[1] * k))
            big.pic = self.photo(w, h, zlibnos.resize(*img[:3], w, h) if k < 1 else img[2], 720)
            big.configure(image=big.pic)
            info.configure(text=f"{os.path.basename(path)}  ·  #{n}  ·  {img[0]} × {img[1]}", fg=G.DIM)

        def picture(pic=None):
            return pic or self.read_picture_file("Your picture")

        def replace(pic=None):
            if not st["at"]:
                info.configure(text=T("Click a picture first."), fg=G.RED)
                return False
            pic = picture(pic)
            if not pic or not self.big_pic_put(*st["at"], *pic[:3]):
                return False
            st["pics"].pop(st["at"], None)
            show()
            draw()
            return True

        def login(pic=None):
            """One picture for the login in every size of the game window."""
            pic = picture(pic)
            if not pic:
                return 0
            n = 0
            for _, p, k in have:
                if os.path.basename(p).upper() == "NS4BBDATA.NOS" and k in LOGIN:
                    n += self.big_pic_put(p, k, *pic[:3])
                    st["pics"].pop((p, k), None)
            st["group"] = "Login and start"
            draw()
            info.configure(text=M(f"{n} login pictures are yours now. Press Save to write the file."), fg=G.GREEN)
            return n

        def save(path=None):
            if not st["at"]:
                info.configure(text=T("Click a picture first."), fg=G.RED)
                return None
            p, n = st["at"]
            path = path or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"{os.path.basename(p)[:-4]}_{n}.png", filetypes=[("PNG", "*.png")], parent=win)
            if path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*self.big_pic(p, n)[:3]))
            return path
        for g in dict.fromkeys(g for g, _, _ in have):
            lab = names[g] = tk.Label(left, text=f"{T(g)}  ({sum(x[0] == g for x in have)})", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10), anchor="w", cursor="hand2", padx=14, pady=6)
            lab.pack(fill="x")
            lab.bind("<Button-1>", lambda _e, g=g: (st.update(group=g), draw()))
        self.button(bar, "Put my picture here…", replace, "image", "Accent.TButton").pack(side="right")
        self.button(bar, "My picture for the login in every size…", login, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Save as PNG…", save, None, "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.after(30, draw)
        win.pick, win.replace, win.login, win.save, win.st, win.have, win.draw, win.info = pick, replace, login, save, st, have, draw, info
        return win
