"""Is what you changed written the way the game writes it? App inherits LikeGameMixin.

Seen in the running game: a picture of the ground that was saved with another header than the game's own picture (no smaller
copies, another flag) was drawn black, while every preview showed it right. This tool finds such pictures by comparing the
picture files with their .bak copies and gives them the header of the original."""
from __future__ import annotations

import os
import sys
import tkinter as tk

from . import zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
KINDS = ("16 bit, soft edges", "16 bit", "32 bit", "grey", "grey")


def header_words(h: bytes) -> str:
    """The four bytes after the size, in words."""
    kind = KINDS[h[4]] if h[4] < len(KINDS) else str(h[4])
    return M(f"{T(kind)}, {h[7]} smaller copies, flag {h[6]}")


class LikeGameMixin:
    LIKEGAME_TOOLS = [("Is my mod written like the game? (pictures)…", "open_like_game")]

    def like_game_rows(self) -> list[tuple[str, int, bytes, bytes]]:
        """(file, number, header of the original, header now) of every changed picture whose header is another one."""
        rows = []
        for name in self._model_files()[1]:
            path = os.path.join(self.game_path, name)
            if not os.path.isfile(path + ".bak"):
                continue
            try:
                old = {e.id: e for e in zlibnos.read_archive(path + ".bak")[1]}
                new = self._read_any(path)[2]
            except (OSError, ValueError):
                continue
            for e in new:
                o = old.get(e.id)
                if o is None or o.raw == e.raw:
                    continue
                a, b = o.data()[:8], e.data()[:8]
                if len(a) == 8 and len(b) == 8 and a[:4] == b[:4] and a[4:] != b[4:]:
                    rows.append((name, e.id, a, b))
        return rows

    def like_game_repair(self, rows=None) -> int:
        """Give those pictures the header of the original (the picture itself stays yours). -> how many"""
        rows = self.like_game_rows() if rows is None else rows
        done = 0
        for name in sorted({r[0] for r in rows}):
            path = os.path.join(self.game_path, name)
            old = {e.id: e for e in zlibnos.read_archive(path + ".bak")[1]}
            now = {e.id: e for e in self._read_any(path)[2]}
            puts = {}
            for _, key, _a, _b in (r for r in rows if r[0] == name):
                img = zlibnos.image(7, now[key].data())
                if img and img[0]:
                    puts[key] = zlibnos.encode_image(7, old[key].data(), img[0], img[1], img[2])
            if puts:
                self.big_put(name, puts, f"{len(puts)} pictures written like the game's")
                done += len(puts)
        return done

    def open_like_game(self):
        if not self._need_db():
            return None
        win = self.tool_window("Is my mod written like the game?", "900x560")
        tk.Label(win, text=T("Is my mod written like the game?"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pictures you changed are compared with the .bak copies. A picture saved with another header than the game's own "
                             "(smaller copies, flag) can look right here and wrong in the game - the ground was drawn black that way. "
                             "The repair keeps your picture and gives it the header of the original."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=860, justify="left").pack(anchor="w", padx=16, pady=(2, 8))
        box = tk.Listbox(win, bg=G.FIELD, fg=G.TEXT, font=(G.MONO, 9), highlightthickness=0, borderwidth=0)
        box.pack(fill="both", expand=True, padx=16)
        out = tk.Label(win, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        out.pack(anchor="w", padx=16, pady=6)
        st = {"rows": []}

        def look():
            st["rows"] = self.like_game_rows()
            box.delete(0, "end")
            for name, key, a, b in st["rows"]:
                box.insert("end", f"{name}  {key}:   {T('game')}: {header_words(a)}   →   {T('now')}: {header_words(b)}")
            out.configure(text=M(f"{len(st['rows'])} pictures are written another way than the game's") if st["rows"]
                          else T("Every changed picture is written like the game's own."), fg=G.RED if st["rows"] else G.GREEN)

        def repair():
            n = self.like_game_repair(st["rows"])
            look()
            out.configure(text=M(f"{n} pictures now have the header of the game - save to keep it"), fg=G.GREEN)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=(0, 12))
        self.button(bar, "Give them the header of the game", repair).pack(side="left")
        self.button(bar, "Look again", look).pack(side="left", padx=8)
        win.look, win.repair, win.box = look, repair, box
        look()
        return win
