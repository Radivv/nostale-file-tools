"""The launcher the players of a server see: news, the state of the mods, one button. It opens by itself when launcher.json lies
next to the program (see launcher.py), or with  --launcher FOLDER.
"""
from __future__ import annotations

import json
import os
import subprocess
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from . import i18n, launcher, modpack, safety, zlibnos
from .gui_player import Player, game_folder
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class Launcher(Player):
    def __init__(self, folder: str, root: tk.Misc | None = None, test: dict | None = None) -> None:
        """root: a window to draw in (else an own one); test: server.json as already read, nothing is fetched or started."""
        import queue

        from . import gui
        self.g, self.answer, self.jobs, self.man = gui, 0, queue.Queue(), None
        self.me = launcher.local(folder) or {}
        self.test, self.info, self.wait, self.state, self.raw = test, test, [], "ask", None
        self.root = root or tk.Tk()
        self.root.title(self.me.get("name") or "NosTale File Tools")
        self.root.configure(bg=gui.BG)
        self.root.resizable(False, False)
        ttk.Style(self.root).theme_use("clam")
        ttk.Style(self.root).configure("L.Horizontal.TProgressbar", background=gui.ACCENT, troughcolor=gui.FIELD, borderwidth=0, thickness=8)
        self.keep = os.path.join(gui.CACHE, "launcher.json")
        try:
            with open(self.keep, encoding="utf-8") as f:
                self.mem = json.load(f)
        except (OSError, ValueError):
            self.mem = {}
        found = game_folder(self.mem.get(self.me.get("url", ""), {}).get("game", "")) or game_folder(folder) or self._last() or \
            next((game_folder(d) for d in gui.DEFAULT_DIRS if game_folder(d)), "")
        self.folder = tk.StringVar(master=self.root, value=found or "")
        self.draw()
        if test is None:
            self.root.after(100, self.ask)
            self.root.after(80, self.poll)
        else:
            self.ready()

    # ------------------------------------------------------------------ the window
    def draw(self) -> None:
        g = self.g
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
        self.label(head, self.me.get("name") or "?", 19, g.ACCENT, True, 420)
        self.pic = tk.Label(box, bg=g.BG, bd=0)
        self.pic.pack(anchor="w", pady=(12, 0))
        self.photo = self.server_picture()
        if self.photo:
            self.pic.configure(image=self.photo)
        self.news = tk.Text(box, width=64, height=9, bg=g.PANEL, fg=g.TEXT, relief="flat", font=(g.UI, 10), wrap="word", padx=14, pady=10,
                            highlightthickness=0, cursor="arrow")
        self.news.tag_configure("h", foreground=g.ACCENT, font=(g.UI, 11, "bold"))
        self.news.tag_configure("d", foreground=g.DIM, font=(g.UI, 9))
        self.news.pack(fill="x", pady=(12, 0))
        self.write_news()
        row = tk.Frame(box, bg=g.BG)
        row.pack(fill="x", pady=(12, 0))
        tk.Label(row, text=T("Game folder"), bg=g.BG, fg=g.DIM, font=(g.UI, 9)).pack(side="left")
        tk.Entry(row, textvariable=self.folder, bg=g.FIELD, fg=g.TEXT, insertbackground=g.TEXT, relief="flat", highlightthickness=0,
                 font=(g.UI, 9)).pack(side="left", ipady=4, padx=8, fill="x", expand=True)
        self.button(row, "Browse…", self.browse).pack(side="left")
        self.bar = ttk.Progressbar(box, style="L.Horizontal.TProgressbar", maximum=1000)
        self.bar.pack(fill="x", pady=(14, 0))
        row = tk.Frame(box, bg=g.BG)
        row.pack(fill="x", pady=(10, 0))
        self.b_go = self.button(row, "Play", self.go, True)
        self.b_go.configure(font=(g.UI, 13, "bold"), padx=34)
        self.b_go.pack(side="right")
        self.b_off = self.button(row, "Take the mods off", self.off)
        self.b_off.pack(side="right", padx=8)
        if (self.info or {}).get("site", "").startswith("https://"):
            self.button(row, "Page of the server", lambda: webbrowser.open(self.info["site"])).pack(side="right")
        self.out = tk.Label(row, text="", bg=g.BG, fg=g.DIM, justify="left", anchor="w", wraplength=250, font=(g.UI, 9))
        self.out.pack(side="left", fill="x", expand=True)
        self.show()

    def server_picture(self):
        if not self.raw:
            return None
        try:
            w, h, px = zlibnos.read_png(self.raw)
            k = min(560 / w, 240 / h, 1.0)
            if k < 1:
                w, h, px = int(w * k), int(h * k), zlibnos.resize(w, h, px, int(w * k), int(h * k))
            return tk.PhotoImage(master=self.root, data=zlibnos.png(w, h, px), format="png")
        except Exception:  # noqa: BLE001
            return None

    def write_news(self) -> None:
        t = self.news
        t.configure(state="normal")
        t.delete("1.0", "end")
        for n in (self.info or {}).get("news", [])[:20]:
            t.insert("end", str(n.get("title", ""))[:200], "h")
            t.insert("end", f"   {str(n.get('date', ''))[:20]}\n", "d")
            t.insert("end", str(n.get("text", ""))[:3000].rstrip() + "\n\n")
        if not (self.info or {}).get("news"):
            t.insert("end", T("No news.") if self.info else T("Asking the server what is new…"), "d")
        t.configure(state="disabled")

    def show(self) -> None:
        """The button and the line beside it, for the state we are in."""
        g = self.g
        text, on, line, fg = {"ask": ("Play", False, T("Asking the server what is new…"), g.DIM),
                              "away": ("Play anyway", True, T("The page of the server does not answer. You can play with the mods you have."), g.RED),
                              "new": ("Update and play", True, "", g.TEXT), "ok": ("Play", True, T("Everything is up to date."), g.GREEN),
                              "work": ("Play", False, T("One moment…"), g.TEXT)}[self.state]
        if self.state == "new":
            size = sum(int(m.get("size", 0)) for m in self.wait) / 1e6
            names = ", ".join(m["name"] for m in self.wait if m.get("name"))
            line = T("New") + f": {names}" + (f"  ({size:.1f} MB)" if size >= 0.1 else "") if names else T("The server took a mod away.")
        self.b_go.configure(text=T(text), state="normal" if on else "disabled")
        self.b_off.configure(state="disabled" if self.state in ("ask", "work") else "normal")
        self.out.configure(text=line[:300], fg=fg)

    # ------------------------------------------------------------------ the work
    def thread(self, kind: str, fn) -> None:
        def work():
            try:
                self.jobs.put((kind, fn(), None))
            except Exception as e:  # noqa: BLE001
                self.jobs.put((kind, None, e))
        threading.Thread(target=work, daemon=True).start()

    def poll(self) -> None:
        import queue
        try:
            while True:
                kind, res, err = self.jobs.get_nowait()
                getattr(self, "got_" + kind)(res, err)
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

    def ask(self) -> None:
        def work():
            info = launcher.fetch_info(self.me["url"])
            try:
                pic = launcher.fetch_picture(self.me["url"], info)
            except Exception:  # noqa: BLE001
                pic = None
            return info, pic
        self.thread("info", work)

    def got_info(self, res, err) -> None:
        if err:
            self.state = "away"
            self.info = self.mem.get(self.me["url"], {}).get("info")
            self.draw()
            if isinstance(err, ValueError):
                self.out.configure(text=T(str(err)))
            return
        self.info, self.raw = res
        self.ready()

    def ready(self) -> None:
        root = game_folder(self.folder.get().strip())
        self.wait = launcher.waiting(self.g.CACHE, root, self.info, self.me["url"]) if root and self.test is None else self.info.get("mods", [])
        self.state = "new" if self.wait else "ok"
        self.draw()

    def browse(self) -> None:
        super().browse()
        if self.info and self.state in ("new", "ok"):
            self.ready()

    def got_step(self, res, _err) -> None:
        self.bar["value"], text = res
        if text:
            self.out.configure(text=text)

    def _free(self) -> str | None:
        root = game_folder(self.folder.get().strip())
        if not root:
            messagebox.showerror("Not found", "The NostaleData folder was not found there.", parent=self.root)
            return None
        self.folder.set(root)
        return root

    def go(self) -> None:
        if self.test is not None:
            return
        root = self._free()
        if not root:
            return
        if self.info:
            self.wait = launcher.waiting(self.g.CACHE, root, self.info, self.me["url"])
        if self.state == "away" or not self.wait:
            self.play(root)
            return
        if safety.game_running() and not messagebox.askyesno("Game", "The game is running. Close it first, then press Yes.", parent=self.root):
            return
        self.state = "work"
        self.show()

        def tell(i, count, n, total):
            self.jobs.put(("step", (900 * (i + (n / total if total else 0)) / max(1, count), T("Fetching") + f"  {i + 1}/{count}"), None))
        self.thread("packs", lambda: (root, launcher.download(self.g.CACHE, self.me["url"], self.info, tell)))

    def got_packs(self, res, err) -> None:
        if err:
            self.fail(err)
            return
        root, got = res
        prog = sorted({p for _m, _path, man in got for p in modpack.programs(man)})
        said = self.mem.setdefault(self.me["url"], {}).setdefault("programs", [])
        if set(prog) - set(said):
            if not messagebox.askyesno("Mod pack", T("The mods of this server change a program file of the game. Only go on when you trust the server") + ": " +
                                       ", ".join(prog), parent=self.root):
                self.state = "new"
                self.show()
                return
            said[:] = prog
        self.bar["value"] = 920
        self.out.configure(text=T("Putting the mods in order…"))
        self.thread("on", lambda: (root, launcher.put_on(self.g.CACHE, root, self.me["url"], got)))

    def got_on(self, res, err) -> None:
        if err:
            self.fail(err)
            return
        self.bar["value"] = 1000
        self.wait, self.state = [], "ok"
        self.show()
        root, r = res
        bad = [f"{rel.split('/')[-1]}: {M(what)}" for x in r["mods"].values() for rel, what in x.items() if "skipped" in what]
        if bad:                                              # do not start a half changed game without a word
            self.out.configure(text="\n".join(bad[:4]), fg=self.g.RED)
            return
        self.play(root)

    def fail(self, err) -> None:
        self.state = "new"
        self.show()
        self.bar["value"] = 0
        self.out.configure(text=T("The files cannot be written. Close the game and the launcher, or start this program as administrator, and try again.")
                           if isinstance(err, PermissionError) else T(str(err)), fg=self.g.RED)

    def remember(self, root: str) -> None:
        self.mem.setdefault(self.me["url"], {}).update(game=root, info=self.info)
        try:
            os.makedirs(os.path.dirname(self.keep), exist_ok=True)
            with open(self.keep, "w", encoding="utf-8") as f:
                json.dump(self.mem, f, ensure_ascii=False)
        except OSError:
            pass

    def play(self, root: str) -> None:
        self.remember(root)
        info = self.info or {}
        try:
            exe = os.path.join(root, launcher.exe_name(info.get("start", "")))
            if not os.path.isfile(exe):
                raise ValueError(T("This file is not in the game folder") + ": " + info["start"])
            subprocess.Popen([exe, *[str(a) for a in info.get("args", [])]], cwd=root, close_fds=True)
        except (OSError, ValueError) as e:
            self.out.configure(text=T(str(e)), fg=self.g.RED)
            return
        self.root.after(1500, self.root.destroy)

    def off(self) -> None:
        """The game as it was: every mod of this server off (mods the player added stay)."""
        root = self._free() if self.test is None else None
        if not root:
            return
        self.state = "work"
        self.show()
        self.thread("off", lambda: launcher.put_on(self.g.CACHE, root, self.me["url"], []))

    def got_off(self, _res, err) -> None:
        if err:
            self.fail(err)
            return
        self.ready() if self.info else self.show()
        self.out.configure(text=T("The mod is off. The original files are back."), fg=self.g.GREEN)

    def run(self) -> int:
        if not self.me:
            self.root.withdraw()
            messagebox.showerror("NosTale File Tools", "The file launcher.json next to this program cannot be read.")
            self.root.destroy()
            return 1
        self.root.mainloop()
        return 0


def preview(app, folder: str):
    """The launcher in a window of the program, with the files that were just made - nothing is fetched."""
    web = os.path.join(os.path.dirname(folder), "website")
    with open(os.path.join(web, launcher.REMOTE), encoding="utf-8") as f:
        info = json.load(f)
    win = tk.Toplevel(app)
    see = Launcher(folder, win, info)
    if info.get("picture"):
        with open(os.path.join(web, info["picture"]), "rb") as f:
            see.raw = f.read()
        see.draw()
    win.see = see
    return win
