"""A change of one frame on all the others. App inherits SpreadMixin."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox, ttk

from . import framespread, i18n, looktools, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class SpreadMixin:
    def frame_before(self, path: str, entry_id: int, index: int, frame) -> None:
        """Called before a frame is replaced: the first look of it is kept, to learn from the difference."""
        self.__dict__.setdefault("_frames_were", {}).setdefault((path, entry_id, index), frame)

    def open_frame_spread(self):
        sel = getattr(self, "ga_sel_entry", None)
        were = self.__dict__.get("_frames_were", {})
        if sel and getattr(self, "ga_kind", 0) in zlibnos.SPRITE_KINDS:
            e = sel[0]
            fr = zlibnos.frames(e.data())
            mine = [i for i in range(len(fr)) if (self.ga_path, e.id, i) in were and were[self.ga_path, e.id, i] != fr[i]]
        else:
            fr, mine = [], []
        if not mine or len(fr) < 2:
            messagebox.showinfo("Same change on the other frames",
                                "Change one frame of a sprite first: click the sprite, pick the frame with ◀ ▶, then \"Draw on the picture\" or \"Replace\". "
                                "Come back here and the other frames get the same change.")
            return None
        at = self.ga_frame_no if self.ga_frame_no in mine else mine[-1]
        old = were[self.ga_path, e.id, at]
        try:
            colors, drawn = framespread.learn(old, fr[at])
        except ValueError as ex:
            messagebox.showinfo("Same change on the other frames", str(ex))
            return None
        win = self.tool_window("Same change on the other frames", "960x700")
        tk.Label(win, text=T("Same change on the other frames") + f"  ·  #{e.id}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Above: the frames as they are. Below: with your change. A red frame means the spot was not found for sure - look at it. "
                             "Click a frame to leave it out."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(920), justify="left").pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        opts = tk.Frame(win, bg=G.BG)
        opts.pack(side="bottom", fill="x", padx=16)
        v_col, v_draw, v_all = tk.BooleanVar(value=bool(colors)), tk.BooleanVar(value=bool(drawn)), tk.BooleanVar(value=False)
        others = self._same_figure(e.id)
        hold = tk.Frame(win, bg=G.BG)
        hold.pack(fill="both", expand=True, padx=16, pady=10)
        cv = tk.Canvas(hold, bg=G._c("#16181d"), highlightthickness=0)
        sb = ttk.Scrollbar(hold, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(fill="both", expand=True)
        st = {"new": [], "off": set(), "pics": []}

        def work():
            st["new"] = framespread.spread(old, fr, at, v_col.get(), v_draw.get())
            draw()

        def draw():
            cv.delete("all")
            st["pics"] = []
            bw, bh = max(f[0] for f, _ in st["new"]), max(f[1] for f, _ in st["new"])
            z = max(1, min(3, 200 // max(bw, bh, 1)))
            cw, ch = bw * z + 16, bh * z * 2 + 40
            cols = max(1, (max(cv.winfo_width(), 800) - 8) // cw)
            for i, (new, sure) in enumerate(st["new"]):
                x, y = 8 + i % cols * cw, 8 + i // cols * ch
                off = i in st["off"]
                for k, f in enumerate((fr[i] if i != at else old, fr[i] if off else new)):
                    if not f[0] or not f[1]:
                        continue
                    img = self.photo(f[0] * z, f[1] * z, zlibnos.resize(f[0], f[1], f[4], f[0] * z, f[1] * z), max(f[0], f[1]) * z)
                    st["pics"].append(img)
                    cv.create_image(x + bw * z / 2, y + bh * z * (k + 1) + k * 6, image=img, anchor="s")
                color = G.ACCENT if i == at else G.LINE if off else G.RED if sure < .45 else G.GREEN
                cv.create_rectangle(x - 4, y - 4, x + cw - 12, y + ch - 14, outline=color, tags=f"f{i}")
                cv.create_text(x + bw * z / 2, y + ch - 22, text=f"{i + 1}" + (f"  ({T('yours')})" if i == at else f"  ({T('left out')})" if off else ""),
                               fill=G.DIM, font=(G.UI, 8))
            st["grid"] = (cw, ch, cols)
            cv.configure(scrollregion=(0, 0, 10, 8 + ((len(fr) - 1) // cols + 1) * ch))

        def click(ev):
            cw, ch, cols = st["grid"]
            i = int(cv.canvasy(ev.y) - 4) // ch * cols + (ev.x - 4) // cw
            if 0 <= i < len(fr) and i != at:
                st["off"] ^= {i}
                draw()

        def apply():
            out = [fr[i] if i in st["off"] else f for i, (f, _) in enumerate(st["new"])]
            zlibnos.set_data(e, zlibnos.encode_frames(out))
            self.mark_dirty(self.ga_path, f"the same change on {len(fr) - 1 - len(st['off'])} frames of sprite #{e.id}")
            n = 0
            if v_all.get() and v_col.get() and colors:
                kept = {old[4][i:i + 3] for i in range(0, len(old[4]), 4) if old[4][i + 3]} - set(colors)
                for path, x in others:
                    zlibnos.set_data(x, zlibnos.encode_frames([(*f[:4], framespread.recolor(f[4], colors, kept)) for f in zlibnos.frames(x.data())]))
                    self.mark_dirty(path, f"the same colours on sprite #{x.id}")
                    n += 1
            for i in range(len(fr)):
                were.pop((self.ga_path, e.id, i), None)
            self.gallery_layout()
            self.gallery_select(e, sel[1]) if hasattr(self, "gallery_select") else None
            self.status.set(M(f"{len(fr) - 1 - len(st['off'])} frames changed, {n} other poses recoloured. Press Save to write the file."))
            win.destroy()
            return n
        for text, var, on in (("New colours", v_col, bool(colors)), ("What I drew", v_draw, bool(drawn))):
            b = ttk.Checkbutton(opts, text=T(text), variable=var, command=work)
            b.pack(side="left", padx=(0, 14))
            if not on:
                b.configure(state="disabled")
        if others and colors:
            ttk.Checkbutton(opts, text=M(f"New colours also on the {len(others)} other poses of this figure"), variable=v_all).pack(side="left")
        self.button(bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        cv.bind("<Button-1>", click)
        cv.bind("<Configure>", lambda _e: st["new"] and draw())
        work()
        win.st, win.apply, win.v_all, win.work, win.colors, win.drawn, win.click, win.cv = st, apply, v_all, work, colors, drawn, click, cv
        return win

    def _same_figure(self, sprite: int) -> list[tuple]:
        """[(archive, entry)] of every other sprite of the monster this sprite belongs to."""
        try:
            _, entries = self._look_index()
        except Exception:  # noqa: BLE001 - no monster list in this game folder
            return []
        skins = {x["id"] >> 16 for x in entries if x["base"] == sprite or sprite in x["keys"]}
        if len(skins) != 1:
            return []
        want = set(looktools.sprite_numbers(looktools.looks_of_skin(entries, skins.pop()))) - {sprite}
        return [(self.ga_path, x) for x in self.ga_all if x.id in want]
