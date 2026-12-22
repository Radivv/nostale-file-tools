"""Textures of a map in twice the size. App inherits FinerMixin."""
from __future__ import annotations

import struct
import sys
import tkinter as tk
import zlib

from . import pictools, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
LARGEST = 512                                                # no texture of the game is larger


def finer_data(old: bytes) -> bytes | None:
    """The entry of a texture with twice the sides and 32 bits a point; None when it is as large as the game has them."""
    w, h = struct.unpack_from("<HH", old, 0)
    img = zlibnos.image(7, old)
    if not img or max(w, h) * 2 > LARGEST or min(w, h) < 16 or old[4] not in (0, 1, 2):
        return None
    nw, nh, px = pictools.finer(*img[:3])
    fmt = 2 if old[4] in (0, 2) else 1                       # shades of 16 steps are what makes old pictures look dirty
    return zlibnos.encode_image(7, struct.pack("<HH", nw, nh) + bytes((fmt,)) + old[5:8], nw, nh, px)


class FinerMixin:
    FINER_TOOLS = [("Finer textures for this map…", "open_finer")]

    def finer_list(self) -> list[tuple[int, str, bytes]]:
        """[(texture, file, its data)] of the pictures on the open map that can become finer, the most used models first."""
        sc, seen, out = self.mp_scene, set(), []
        for key in dict.fromkeys(sc.model_key(n) for n, _, _ in sc.objects()):
            m = self.model_get(key)
            for t in sorted(m.textures()) if m is not None else ():
                t = t if self.model_file(t, True) else t & 0xFFFFFF
                if t in seen:
                    continue
                seen.add(t)
                name = self.model_file(t, True)
                data = self.big_entry(name, t) if name else None
                if data and len(data) > 8 and data[4] in (0, 1, 2) and 16 <= min(struct.unpack_from("<HH", data)) and max(struct.unpack_from("<HH", data)) * 2 <= LARGEST:
                    out.append((t, name, data))
        return out

    def open_finer(self):
        if not self._need_map():
            return None
        rows = self.finer_list()
        win = self._form("Finer textures for this map", "Pictures of the ground, houses and trees in twice the size, with clearer edges and smoother shades. No new detail appears that was not painted, but what is "
                         "there looks less blurred from near. Pictures belong to models, so other maps with the same things get them, too. The files grow.", (), "860x640")
        if not rows:
            win.out.configure(text=T("Every picture here is as large as the game has them."))
            self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
            win.rows = rows
            return win
        more = sum(struct.unpack_from("<HH", d)[0] * struct.unpack_from("<HH", d)[1] * 4 * (4 if d[4] in (0, 2) else 2) for _, _, d in rows) / 1e6
        win.out.configure(text=M(f"{len(rows)} pictures can become finer; the files grow by up to {more * .6:.0f} MB."), fg=G.DIM)
        view = tk.Frame(win.box, bg=G.PANEL)
        view.pack(fill="both", expand=True)
        labs = []
        for words in ("before", "after"):
            f = tk.Frame(view, bg=G.PANEL)
            f.pack(side="left", expand=True)
            labs.append(tk.Label(f, bg=G.PANEL))
            labs[-1].pack()
            tk.Label(f, text=T(words), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).pack()
        full = lambda r: len(zlib.compress(r[2][8:], 1)) / len(r[2])  # noqa: E731
        st = {"i": max(range(min(50, len(rows))), key=lambda i: full(rows[i])), "stop": False, "busy": False, "at": 0}
        self._finer_win = win

        def show(step=0):
            """The middle of a picture before and after, as if seen from near."""
            st["i"] = (st["i"] + step) % len(rows)
            t, _, data = rows[st["i"]]
            w, h, px = zlibnos.image(7, data)[:3]
            x, y, cw, ch = w // 4, h // 4, max(8, w // 2), max(8, h // 2)
            a = pictools.cut(w, h, px, x, y, x + cw, y + ch)
            b = pictools.finer(*a)
            for lab, (aw, ah, p) in zip(labs, (a, b)):
                p = bytearray(p)
                p[3::4] = b"\xff" * (aw * ah)
                lab.pic = self.photo(384, 384 * ah // aw, pictools.quick(aw, ah, bytes(p), 384, 384 * ah // aw)[2], 384)
                lab.configure(image=lab.pic)

        def go(most=None):
            if st["busy"]:
                return False
            st["busy"], st["stop"] = True, False
            todo = rows[:most]

            def work():
                made = []
                for i, (t, name, data) in enumerate(todo):
                    if st["stop"]:
                        break
                    new = finer_data(data)
                    if new:
                        made.append((t, name, new))
                    st["at"] = i + 1
                return made
            def tick():
                if st["busy"] and win.winfo_exists():
                    win.out.configure(text=M(f"{st['at']} of {len(todo)} pictures…"), fg=G.TEXT)
                    win.after(300, tick)
            tick()
            self.run_bg("finer", work)
            return True

        def done(made, err):
            st["busy"] = False
            if err or not made:
                win.out.configure(text=str(err or T("Nothing was changed.")), fg=G.RED)
                return
            files: dict[str, dict] = {}
            for t, name, data in made:
                files.setdefault(name, {})[t] = data
            for name, entries in files.items():
                self.big_put(name, entries, f"{len(entries)} finer textures")
            for t, _, _ in made:
                self.m3_fresh(t)
            self.m3_touch()
            rows[:] = self.finer_list()
            win.made = len(made)
            win.out.configure(text=M(f"{len(made)} pictures are finer now. Look at the map in 3D, then press Save."), fg=G.GREEN)
        self.button(win.bar, "Make them finer", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Another picture", lambda: rows and show(1), None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Stop", lambda: st.update(stop=True), None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        show()
        win.rows, win.go, win.done, win.st, win.show, win.made = rows, go, done, st, show, 0
        return win

    def _done_finer(self, res, err) -> None:
        win = getattr(self, "_finer_win", None)
        if win is not None and win.winfo_exists():
            win.done(res, err)
