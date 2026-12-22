"""The small window for players: one mod pack, one button. Opened by a double-click on a .ntmod file, by "Install mod.bat"
of a folder made for players, or with  --apply pack.ntmod [game folder].
"""
from __future__ import annotations

import json
import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, modpack, patchguard, safety, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


def game_folder(path: str) -> str | None:
    """The game folder (with NostaleData in it) for a folder somebody picked, or None."""
    path = os.path.abspath(path) if path else ""
    for p in (path, os.path.dirname(path)):
        if p and os.path.isdir(os.path.join(p, "NostaleData")):
            return p
    return None


class Player:
    def __init__(self, pack: str, game: str | None = None) -> None:
        from . import gui
        self.g, self.pack, self.answer, self.jobs = gui, pack, 0, queue.Queue()
        self.root = tk.Tk()
        self.root.title("NosTale File Tools")
        self.root.configure(bg=gui.BG)
        self.root.resizable(False, False)
        ttk.Style(self.root).theme_use("clam")
        try:
            self.man = modpack.check(modpack.describe(pack))
        except Exception as e:  # noqa: BLE001
            self.root.withdraw()
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            self.man = None
            return
        found = game_folder(game or "") or self._last() or next((game_folder(d) for d in gui.DEFAULT_DIRS if game_folder(d)), "")
        self.folder = tk.StringVar(value=found or "")
        self.draw()

    def _last(self) -> str | None:
        try:
            with open(os.path.join(self.g.CACHE, "settings.json"), encoding="utf-8") as f:
                return next((game_folder(d) for d in json.load(f).get("recent", []) if game_folder(d)), None)
        except (OSError, ValueError):
            return None

    # ------------------------------------------------------------------ the window
    def label(self, parent, text: str, size: int = 10, fg: str | None = None, bold: bool = False, width: int = 520):
        lab = tk.Label(parent, text=text, bg=parent["bg"], fg=fg or self.g.TEXT, justify="left", anchor="w", wraplength=width,
                       font=(self.g.UI, size, "bold") if bold else (self.g.UI, size))
        lab.pack(fill="x", anchor="w")
        return lab

    def button(self, parent, text: str, cmd, main: bool = False):
        g = self.g
        return tk.Button(parent, text=T(text), command=cmd, bg=g.ACCENT if main else g.FIELD, fg="#1a1406" if main else g.TEXT,
                         activebackground=g.ACCENT if main else g.PANEL, activeforeground="#1a1406" if main else g.TEXT,
                         relief="flat", bd=0, padx=16, pady=8, font=(g.UI, 10, "bold") if main else (g.UI, 10),
                         disabledforeground=g.DIM, cursor="hand2", highlightthickness=0)

    def draw(self) -> None:
        g, man = self.g, self.man
        for w in self.root.winfo_children():
            w.destroy()
        box = tk.Frame(self.root, bg=g.BG)
        box.pack(padx=24, pady=20)
        top = tk.Frame(box, bg=g.BG)
        top.pack(fill="x")
        lang = ttk.Combobox(top, state="readonly", width=10, values=list(i18n.LANGUAGES.values()))
        lang.set(i18n.LANGUAGES.get(i18n.LANG, "English"))
        lang.pack(side="right", anchor="n")
        lang.bind("<<ComboboxSelected>>", lambda _e: self.language(list(i18n.LANGUAGES)[lang.current()]))
        head = tk.Frame(top, bg=g.BG)
        head.pack(side="left", fill="x", expand=True)
        self.label(head, f"{man.get('name') or T('Mod pack')}  {man.get('version', '')}".strip(), 17, g.ACCENT, True, 400)
        if man.get("author"):
            self.label(head, T("Author") + ": " + man["author"], 10, g.DIM, width=400)
        self.photo = self.picture()
        if self.photo:
            tk.Label(box, image=self.photo, bg=g.BG).pack(anchor="w", pady=(12, 0))
        if man.get("description"):
            self.label(box, "\n" + man["description"][:900])
        needs = [f"{n.get('name', '')} {n.get('version', '')}".strip() for n in man.get("needs", [])]
        if needs:
            self.label(box, "\n" + T("Needs these packs first") + ": " + ", ".join(needs), fg=g.RED)
        if modpack.programs(man):
            self.label(box, "\n⚠ " + T("This pack changes a program file. Only put it on when you trust the author") + ": " +
                       ", ".join(modpack.programs(man)), fg=g.RED)
        self.label(box, "\n" + T("Game folder"), 9, g.DIM)
        row = tk.Frame(box, bg=g.BG)
        row.pack(fill="x", pady=(2, 0))
        tk.Entry(row, textvariable=self.folder, bg=g.FIELD, fg=g.TEXT, insertbackground=g.TEXT, relief="flat", width=52, highlightthickness=0,
                 font=(g.UI, 10)).pack(side="left", ipady=6, fill="x", expand=True)
        self.button(row, "Browse…", self.browse).pack(side="left", padx=(8, 0))
        self.out = self.label(box, "\n" + T("Close the game first. The original files are kept, so the mod can be taken off again."),
                              fg=g.DIM)
        row = tk.Frame(box, bg=g.BG)
        row.pack(fill="x", pady=(16, 0))
        self.b_on = self.button(row, "Install", self.install, True)
        self.b_on.pack(side="right")
        self.b_off = self.button(row, "Take it off", self.remove)
        self.b_off.pack(side="right", padx=8)
        self.button(row, "Open the whole program", self.whole).pack(side="left")

    def picture(self):
        try:
            for _name, data in modpack.picture_list(self.pack):
                if data[:4] == b"\x89PNG":
                    w, h, px = zlibnos.read_png(data)
                    k = min(1.0, 520 / w, 260 / h)
                    if k < 1:
                        w, h, px = int(w * k), int(h * k), zlibnos.resize(w, h, px, int(w * k), int(h * k))
                    return tk.PhotoImage(master=self.root, data=zlibnos.png(w, h, px), format="png")
        except Exception:  # noqa: BLE001
            pass
        return None

    def language(self, code: str) -> None:
        i18n.save(code)
        i18n.use(code)
        self.draw()

    # ------------------------------------------------------------------ the work
    def browse(self) -> None:
        d = filedialog.askdirectory(title=T("Choose your game folder (the one with NostaleData inside)"), parent=self.root)
        if d:
            self.folder.set(game_folder(d) or d)

    def _go(self, fn, word: str) -> None:
        root = game_folder(self.folder.get().strip())
        if not root:
            messagebox.showerror("Not found", "The NostaleData folder was not found there.", parent=self.root)
            return
        if safety.game_running() and not messagebox.askyesno("Game", "The game is running. Close it first, then press Yes.",
                                                             parent=self.root):
            return
        self.folder.set(root)
        for b in (self.b_on, self.b_off):
            b.configure(state="disabled")
        self.out.configure(text="\n" + T("One moment…"), fg=self.g.TEXT)

        def work():
            try:
                self.jobs.put((fn(self.g.CACHE, root, self.pack), None))
            except Exception as e:  # noqa: BLE001
                self.jobs.put((None, e))
        threading.Thread(target=work, daemon=True).start()
        self.root.after(100, lambda: self._wait(word))

    def _wait(self, word: str) -> None:
        try:
            res, err = self.jobs.get_nowait()
        except queue.Empty:
            self.root.after(100, lambda: self._wait(word))
            return
        for b in (self.b_on, self.b_off):
            b.configure(state="normal")
        if isinstance(err, PermissionError):
            text, fg = T("The files cannot be written. Close the game and the launcher, or start this program as "
                         "administrator, and try again."), self.g.RED
        elif err:
            text, fg = str(err), self.g.RED
        else:
            lines = "\n".join(f"•  {k.split('/')[-1]}: {M(str(v))}" for k, v in res.items())
            text, fg = T(word) + "\n" + lines, self.g.GREEN
        self.result = res
        self.out.configure(text="\n" + text, fg=fg)

    def install(self) -> None:
        self._go(patchguard.pack_on, "The mod is on. Start the game.")

    def remove(self) -> None:
        self._go(patchguard.pack_off, "The mod is off. The original files are back.")

    def whole(self) -> None:
        self.answer = 2
        self.root.destroy()

    def run(self) -> int:
        if self.man is None:
            self.root.destroy()
            return 1
        self.root.mainloop()
        return self.answer
