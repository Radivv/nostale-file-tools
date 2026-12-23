"""The mouse cursors of the game: look, own picture, other colours. App inherits CursorMixin."""
from __future__ import annotations

import os
import sys
import tkinter as tk

from . import cursors, pictools, pixels, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class CursorMixin:
    CURSOR_TOOLS = [("Mouse cursors of the game…", "open_cursors"), ("Icon of the game program (own logo)…", "open_game_icon")]

    def cursor_exe(self) -> str:
        d = os.path.dirname(os.path.abspath(self.game_dir.get())) if self.game_dir.get() else ""
        return next((p for n in ("NostaleClientX.exe", "NostaleClient.exe") if os.path.isfile(p := os.path.join(d, n))), "") if d else ""

    def open_cursors(self, path: str | None = None):
        path = os.path.abspath(path or self.cursor_exe() or ".")
        try:
            data = self.raw_files.get(path) or open(path, "rb").read()
            rows = cursors.find(data)
        except (OSError, ValueError, IndexError, cursors.struct.error):
            rows = []
        if not rows:
            self.status.set(T("No cursors were found: NostaleClientX.exe has to lie next to the folder NostaleData."))
            return None
        win = self._form("Mouse cursors of the game", "They are inside the program of the game (NostaleClientX.exe). Pick one, give it an own picture or turn the colours of all. The picture becomes 32 x 32 points; "
                         "the hot spot is the point that clicks. The old program is kept as .bak.", (("x", "Hot spot, x", 0, None), ("y", "Hot spot, y", 0, None)), "860x640")
        st = {"at": 0, "frame": 0, "job": None}
        shelf = tk.Frame(win.box, bg=G.PANEL)
        shelf.pack(fill="x", pady=(4, 8))
        big = tk.Label(win.box, bg="#50555f")
        big.pack(fill="both", expand=True)
        labels = []

        def now() -> bytes:
            return self.raw_files.get(path) or data

        def keep(new: bytes, what: str) -> bool:
            if new == now():
                return False
            self.raw_files[path] = new
            self.mark_dirty(path, what)
            win.out.configure(text=T("Changed. Close the game, then press Save."), fg=G.GREEN)
            show()
            return True

        def word(i):
            return T(cursors.WORDS.get(rows[i]["name"], rows[i]["name"]))

        def show():
            for lab, r in zip(labels, rows):
                lab.pic = self.photo(*cursors.picture(now(), r["frames"][0][0]), 64)
                lab.configure(image=lab.pic)
            pick(st["at"])

        def pick(i):
            st["at"], st["frame"] = i, 0
            x, y = cursors.hot(now(), rows[i]["frames"][0][1])
            win.v["x"].set(str(x))
            win.v["y"].set(str(y))
            for k, lab in enumerate(labels):
                lab.configure(bg=G.ACCENT if k == i else G.PANEL)
            if st["job"]:
                win.after_cancel(st["job"])
            play()

        def play():
            frames = rows[st["at"]]["frames"]
            big.pic = self.photo(*cursors.picture(now(), frames[st["frame"] % len(frames)][0]), 192)
            big.configure(image=big.pic)
            st["frame"] += 1
            st["job"] = win.after(250, play) if len(frames) > 1 else None

        def replace(pic=None):
            pic = pic or self.read_picture_file(T("Own picture for the cursor") + f": {word(st['at'])}")
            if not pic:
                return False
            w, h, px = pic
            if (w, h) != (32, 32):                           # the whole picture, not squeezed
                k = 32 / max(w, h)
                nw, nh = max(1, round(w * k)), max(1, round(h * k))
                small, base = pictools.smooth(w, h, px, nw, nh), bytearray(32 * 32 * 4)
                pictools.put(base, 32, 32, small, 0, 0)
                px = bytes(base)
            new = now()
            for dib, _ in rows[st["at"]]["frames"]:
                new = cursors.with_picture(new, dib, bytes(px))
            return keep(new, f"cursor {rows[st['at']]['name']}")

        def spot():
            x, y = self._num(win, "x"), self._num(win, "y")
            if None in (x, y):
                return False
            new = now()
            try:
                for _, at in rows[st["at"]]["frames"]:
                    new = cursors.with_hot(new, at, x, y)
            except ValueError as e:
                win.out.configure(text=T(str(e)), fg=G.RED)
                return False
            return keep(new, f"hot spot of cursor {rows[st['at']]['name']}")

        def colors(turn=60):
            new = now()
            for r in rows:
                for dib, _ in r["frames"]:
                    new = cursors.with_picture(new, dib, pixels.recolor(cursors.picture(new, dib)[2], turn))
            return keep(new, "colours of the cursors")

        def folder(out=None):
            out = out or G.filedialog.askdirectory(title=T("Save the cursors to folder"))
            if not out:
                return 0
            n = 0
            for r in rows:
                for i, (dib, _) in enumerate(r["frames"], 1):
                    with open(os.path.join(out, f"{r['name']}_{i}.png"), "wb") as f:
                        f.write(zlibnos.png(*cursors.picture(now(), dib)))
                    n += 1
            win.out.configure(text=M(f"{n} pictures saved"), fg=G.GREEN)
            return n
        for i in range(len(rows)):
            box = tk.Frame(shelf, bg=G.PANEL)
            box.pack(side="left", padx=5, pady=6)
            lab = tk.Label(box, bg=G.PANEL, cursor="hand2", bd=2)
            lab.pack()
            lab.bind("<Button-1>", lambda _e, i=i: pick(i))
            tk.Label(box, text=word(i), bg=G.PANEL, fg=G.DIM, font=(G.UI, 8), wraplength=self.z(72)).pack()
            labels.append(lab)
        self.button(win.bar, "Own picture…", replace, "image", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Set the hot spot", spot, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Other colours for all", colors, None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Save as PNG…", folder, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        show()
        win.rows, win.st, win.pick, win.replace, win.spot, win.colors, win.folder, win.now = rows, st, pick, replace, spot, colors, folder, now
        return win

    def open_game_icon(self, path: str | None = None):
        path = os.path.abspath(path or self.cursor_exe() or ".")
        try:
            data = self.raw_files.get(path) or open(path, "rb").read()
            rows = cursors.icons(data)
        except (OSError, ValueError, IndexError, cursors.struct.error):
            rows = []
        if not rows:
            self.status.set(T("No icon was found: NostaleClientX.exe has to lie next to the folder NostaleData."))
            return None
        win = self._form("Icon of the game program", "The icon players see on the desktop, in the taskbar and in the corner of the game window. Give it your own picture - best a square PNG, "
                         "256 points or larger; the program makes every size the game has from it. The old program is kept as .bak. Windows may show the old icon for a while (it keeps a store of icons).",
                         (), "760x420")
        shelf = tk.Frame(win.box, bg="#50555f")
        shelf.pack(fill="both", expand=True, pady=8)
        labels = []

        def now() -> bytes:
            return self.raw_files.get(path) or data

        def show():
            for lab, r in zip(labels, rows):
                lab.pic = self.photo(*cursors.icon_picture(now(), r), r["size"] * (2 if r["size"] < 40 else 1))
                lab.configure(image=lab.pic)

        def replace(pic=None):
            pic = pic or self.read_picture_file(T("Own picture for the icon of the game"))
            if not pic:
                return False
            w, h, px = pic
            new = now()
            for r in rows:
                n = r["size"]
                k = n / max(w, h)
                nw, nh = max(1, round(w * k)), max(1, round(h * k))
                small, base = pictools.smooth(w, h, bytes(px), nw, nh), bytearray(n * n * 4)
                self._icon_put(base, n, small, nw, nh)
                new = cursors.with_icon(new, r, bytes(base))
            if new == now():
                return False
            self.raw_files[path] = new
            self.mark_dirty(path, "icon of the game program")
            ico = os.path.join(os.path.dirname(path), "gficon.ico")      # what shortcuts of the game show
            if os.path.isfile(ico):
                sides = []
                for n in (16, 32, 48, 64, 256):
                    k = n / max(w, h)
                    nw, nh = max(1, round(w * k)), max(1, round(h * k))
                    base = bytearray(n * n * 4)
                    self._icon_put(base, n, pictools.smooth(w, h, bytes(px), nw, nh), nw, nh)
                    sides.append((n, bytes(base)))
                self.raw_files[ico] = cursors.make_ico(sides, zlibnos.png)
                self.mark_dirty(ico, "icon file of the game")
            win.out.configure(text=T("Changed. Close the game, then press Save."), fg=G.GREEN)
            show()
            return True

        def folder(out=None):
            out = out or G.filedialog.askdirectory(title=T("Save the icons to folder"))
            if not out:
                return 0
            for r in rows:
                with open(os.path.join(out, f"{r['name']}_{r['size']}.png"), "wb") as f:
                    f.write(zlibnos.png(*cursors.icon_picture(now(), r)))
            win.out.configure(text=M(f"{len(rows)} pictures saved"), fg=G.GREEN)
            return len(rows)
        for r in rows:
            box = tk.Frame(shelf, bg="#50555f")
            box.pack(side="left", padx=14, pady=14)
            lab = tk.Label(box, bg="#50555f")
            lab.pack()
            tk.Label(box, text=f"{r['size']} × {r['size']}", bg="#50555f", fg="#e8e6e1", font=(G.UI, 8)).pack()
            labels.append(lab)
        self.button(win.bar, "Own picture…", replace, "image", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Save as PNG…", folder, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        show()
        win.rows, win.replace, win.folder, win.now = rows, replace, folder, now
        return win

    @staticmethod
    def _icon_put(base: bytearray, n: int, small, nw: int, nh: int) -> None:
        """The small picture into the middle of an empty n x n one."""
        px = small[2] if isinstance(small, tuple) else small
        x0, y0 = (n - nw) // 2, (n - nh) // 2
        for y in range(nh):
            base[((y0 + y) * n + x0) * 4:((y0 + y) * n + x0 + nw) * 4] = px[y * nw * 4:(y + 1) * nw * 4]
