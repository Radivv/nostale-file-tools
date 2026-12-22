"""The timeline of an animation: every picture is a block, as wide as it is shown. App inherits TimelineMixin."""
from __future__ import annotations

import sys
try:
    import tkinter as tk
except ImportError:                         # the checks without a screen use only the two functions below
    tk = None

from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
MOST = 255                                 # steps an animation of the game can have
TICK = 100                                 # one step on the screen of this program, in milliseconds


def blocks_of(order: list[int]) -> list[list[int]]:
    """[0, 0, 1, 2, 2] -> [[0, 2], [1, 1], [2, 2]]: picture and how many steps it stays."""
    out: list[list[int]] = []
    for f in order:
        if out and out[-1][0] == f:
            out[-1][1] += 1
        else:
            out.append([f, 1])
    return out


def order_of(blocks: list[list[int]]) -> list[int]:
    return [f for f, n in blocks for _ in range(n)]


class TimelineMixin:
    def open_timeline(self, frames: list[bytes], size: tuple[int, int], order: list[int], loop: bool, apply):
        """apply(order, loop) -> bool writes it."""
        win = self.tool_window("Timeline of the animation", "980x660")
        tk.Label(win, text=T("Timeline of the animation"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every block is a picture; the wider it is, the longer it stays. Drag a block to another place, drag its "
                             "right edge to make it longer or shorter. Click a picture below to add it."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=self.z(940), justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        w, h = size
        view = tk.Label(win, bg=G.FIELD)
        view.pack(pady=10)
        st = {"blocks": blocks_of(order), "sel": 0, "play": True, "at": 0, "drag": None, "past": []}
        v_loop = tk.BooleanVar(value=loop)
        side = self.z(56)
        k = min(1.0, side / max(w, h, 1))
        small = [self.photo(w, h, px, max(8, int(max(w, h) * k))) if px else None for px in frames]
        line = tk.Canvas(win, bg=G.FIELD, height=side + self.z(40), highlightthickness=0)
        line.pack(fill="x", padx=16)
        info = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w")
        info.pack(fill="x", padx=16, pady=(4, 8))
        strip = tk.Canvas(win, bg=G.BG, height=side + self.z(22), highlightthickness=0)
        strip.pack(fill="x", padx=16)

        def unit() -> float:
            """Pixels of one step."""
            total = max(12, sum(n for _, n in st["blocks"]))
            return max(3.0, min(self.z(46), (max(line.winfo_width(), 700) - 8) / total))

        def places() -> list[tuple[float, float]]:
            x, u, out = 4.0, unit(), []
            for _, n in st["blocks"]:
                out.append((x, x + n * u))
                x += n * u
            return out

        def draw():
            line.delete("all")
            top, low = self.z(20), self.z(20) + side
            for i, ((a, b), (f, n)) in enumerate(zip(places(), st["blocks"])):
                line.create_rectangle(a + 1, top, b - 1, low, fill=G.PANEL if i != st["sel"] else G.LINE,
                                      outline=G.ACCENT if i == st["sel"] else G.LINE, width=2 if i == st["sel"] else 1)
                if small[f] is not None and b - a > 14:
                    line.create_image((a + b) / 2, (top + low) / 2, image=small[f])
                line.create_text((a + b) / 2, top - 9, text=str(f), fill=G.DIM, font=(G.UI, 8))
                if n > 1 and b - a > 24:
                    line.create_text((a + b) / 2, low + 10, text=f"× {n}", fill=G.DIM, font=(G.UI, 8))
            line.tag_raise(line.create_line(0, 0, 0, 0, fill=G.ACCENT, width=2, tags="now"))
            steps = sum(n for _, n in st["blocks"])
            info.configure(text=M(f"{steps} steps of at most {MOST}"), fg=G.RED if steps > MOST or not steps else G.TEXT)

        def strip_draw():
            strip.delete("all")
            for i, img in enumerate(small):
                x = 4 + i * (side + 6)
                strip.create_rectangle(x, 2, x + side, 2 + side, fill=G.PANEL, outline=G.LINE)
                if img is not None:
                    strip.create_image(x + side / 2, 2 + side / 2, image=img)
                strip.create_text(x + side / 2, side + 12, text=str(i), fill=G.DIM, font=(G.UI, 8))

        def keep():
            st["past"].append([list(b) for b in st["blocks"]])
            del st["past"][:-60]

        def join():
            """Two blocks of the same picture side by side become one; the picked one stays picked."""
            out, sel = [], st["sel"]
            for i, b in enumerate(st["blocks"]):
                if out and out[-1][0] == b[0]:
                    out[-1][1] += b[1]
                else:
                    out.append(list(b))
                if i == st["sel"]:
                    sel = len(out) - 1
            st["blocks"], st["sel"] = out, max(0, min(sel, len(out) - 1))

        def hit(x):
            for i, (a, b) in enumerate(places()):
                if a <= x < b:
                    return i, b - x < min(9, (b - a) / 3)
            return None, False

        def down(e):
            i, edge = hit(e.x)
            if i is None:
                return
            keep()
            st["sel"], st["drag"] = i, ("edge" if edge else "move", e.x, st["blocks"][i][1])
            draw()

        def move(e):
            if not st["drag"]:
                return
            how, x0, n = st["drag"]
            i = st["sel"]
            if how == "edge":
                st["blocks"][i][1] = max(1, min(MOST, n + round((e.x - x0) / unit())))
            else:
                j, _ = hit(e.x)
                if j is not None and j != i:
                    st["blocks"].insert(j, st["blocks"].pop(i))
                    st["sel"] = j
            draw()

        def up(_e=None):
            if st["drag"]:
                st["drag"] = None
                join()
                if st["past"] and st["past"][-1] == st["blocks"]:
                    st["past"].pop()
                draw()

        def add(f):
            if small[f] is None:
                return
            keep()
            at = st["sel"] + 1 if st["blocks"] else 0
            st["blocks"].insert(at, [f, 1])
            st["sel"] = at
            join()
            draw()

        def delete(_e=None):
            if st["blocks"]:
                keep()
                st["blocks"].pop(st["sel"])
                st["sel"] = max(0, min(st["sel"], len(st["blocks"]) - 1))
                join()
                draw()

        def undo(_e=None):
            if st["past"]:
                st["blocks"] = st["past"].pop()
                st["sel"] = max(0, min(st["sel"], len(st["blocks"]) - 1))
                draw()

        def tempo(k2):
            keep()
            st["blocks"] = [[f, max(1, round(n * k2))] for f, n in st["blocks"]]
            draw()

        def tick():
            if not view.winfo_exists():
                return
            seq = order_of(st["blocks"])
            if seq:
                if st["play"] and not st["drag"]:
                    st["at"] += 1
                    if st["at"] >= len(seq) + (0 if v_loop.get() else 6):
                        st["at"] = 0
                n = min(st["at"], len(seq) - 1)
                img = self.photo(w, h, frames[seq[n]], 260)
                view.configure(image=img)
                view.image = img
                x = 4 + (n + .5) * unit()
                line.coords("now", x, 2, x, side + self.z(38))
            win.after(TICK, tick)

        def write():
            seq = order_of(st["blocks"])
            if not seq or len(seq) > MOST:
                win.bell()
                return False
            if apply(seq, v_loop.get()):
                win.destroy()
                return True
            return False
        line.bind("<ButtonPress-1>", down)
        line.bind("<B1-Motion>", move)
        line.bind("<ButtonRelease-1>", up)
        line.bind("<Motion>", lambda e: line.configure(cursor="sb_h_double_arrow" if hit(e.x)[1] else "hand2"))
        line.bind("<Configure>", lambda _e: draw())
        strip.bind("<ButtonPress-1>", lambda e: int((e.x - 4) // (side + 6)) < len(small) and add(int((e.x - 4) // (side + 6))))
        win.bind("<Delete>", delete)
        win.bind("<Control-z>", undo)
        win.bind("<space>", lambda _e: st.update(play=not st["play"]))
        self.button(bar, "Play / stop", lambda: st.update(play=not st["play"]), None, "Small.TButton").pack(side="left")
        self.button(bar, "Slower", lambda: tempo(2), None, "Small.TButton").pack(side="left", padx=(8, 0))
        self.button(bar, "Faster", lambda: tempo(.5), None, "Small.TButton").pack(side="left", padx=4)
        self.button(bar, "Delete the block", delete, None, "Small.TButton").pack(side="left", padx=4)
        self.button(bar, "Undo", undo, None, "Small.TButton").pack(side="left")
        tk.Checkbutton(bar, text=T("Loops"), variable=v_loop, bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD, activebackground=G.BG,
                       activeforeground=G.TEXT, highlightthickness=0, bd=0, font=(G.UI, 9)).pack(side="left", padx=12)
        self.button(bar, "Apply", write, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        strip_draw()
        draw()
        tick()
        win.focus_set()
        win.st, win.down, win.move, win.up, win.add, win.delete, win.undo, win.tempo, win.write, win.places, win.v_loop = \
            st, down, move, up, add, delete, undo, tempo, write, places, v_loop
        return win
