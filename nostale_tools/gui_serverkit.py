"""An own server from nothing, step by step. App inherits ServerKitMixin."""
from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import i18n, modpack, serverkit, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

TEXT = {
    "dotnet": ("Program .NET SDK", "The server is written in it. Install it once (the SDK, not the runtime), then press Check.", "Open the page"),
    "postgres": ("Program PostgreSQL", "The database that keeps the characters. Install it with the port 5432 and remember the password you choose.", "Open the page"),
    "source": ("The server", "Fetches NosCore, a free server by other people, into your folder. Do it again later to get their newest version - your settings stay.", "Fetch it"),
    "data": ("Data from your game", "Items, monsters, skills, quests, texts and maps out of your client - with everything you changed in it.", "Write the data"),
    "settings": ("Name and settings", "Name, notice for the players, how many may play, address.", "Set them…"),
    "build": ("Build the server", "Turns the source into a program. The first time takes a few minutes; it has to end without errors.", "Build"),
    "fill": ("Fill the database", "Makes the database and puts the game data in. Do it again after every change of items, monsters or quests.", "Fill"),
    "world": ("Your world", "Portals, monsters, NPCs, shops, recipes and boxes you placed on the maps in this program. Without them the maps are empty.", "Put it in"),
    "start": ("Start", "Opens three windows: master, login and world. The first accounts are admin and test, both with the password test - change that before others can play.", "Start"),
    "client": ("A client for your server", "The client of the game knows only the official address. The Client Creator of NosCore makes a copy that connects to yours.", "Open the page")}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ServerKitMixin:
    KIT_TOOLS = [("Own server from nothing, step by step…", "open_server_kit")]

    def open_server_kit(self, folder: str | None = None):
        s = self.settings()
        win = self.tool_window("Own server from nothing, step by step", "960x800")
        tk.Label(win, text=T("Own server from nothing, step by step"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("For playing at home and with friends. Go from top to bottom; a green dot means the step is done. The commands are written as small "
                             ".cmd files into your folder, so you can run them again without this program."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=self.z(920), justify="left").pack(anchor="w", padx=16)
        row = tk.Frame(win, bg=G.BG)
        row.pack(fill="x", padx=16, pady=8)
        v_dir = tk.StringVar(value=folder or s.get("server_folder", ""))
        tk.Label(row, text=T("Folder of the server"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        ttk.Entry(row, textvariable=v_dir, width=56).pack(side="left", padx=8, fill="x", expand=True)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w", wraplength=self.z(920))
        out.pack(side="bottom", fill="x", padx=16)
        body = self.card(win)
        body.pack(fill="both", expand=True, padx=16)
        dots, buttons, seen = {}, {}, {}

        def where() -> str | None:
            d = v_dir.get().strip()
            if not d:
                d = filedialog.askdirectory(title=T("Empty folder for the server"), parent=win)
                if not d:
                    return None
                v_dir.set(d)
            d = os.path.abspath(d)
            if os.path.normcase(d).startswith(os.path.normcase(os.path.dirname(os.path.abspath(self.game_dir.get().rstrip("/\\"))))):
                say(T("Not inside the game folder, please - choose another folder."), True)
                return None
            s["server_folder"] = d
            self.settings_save()
            os.makedirs(d, exist_ok=True)
            return d

        def say(text, bad=False):
            out.configure(text=text, fg=G.RED if bad else G.TEXT)

        def show(st):
            for k, (done, detail) in st.items():
                dots[k].configure(text="●" if done else "○", fg=G.GREEN if done else G.DIM if done is None else G.ACCENT)
                seen[k].configure(text=detail)

        def check():
            d = v_dir.get().strip()
            if d:
                self._kit_win = win
                self.run_bg("kit", lambda: ("state", serverkit.state(d)))

        def run(name):
            d = where()
            if not d:
                return
            files = serverkit.commands(d)
            path = os.path.join(d, files[name])
            if name == "world":
                w = self._world()
                if not w or not any(w.get(k) for k in ("portals", "monsters", "npcs", "recipes", "boxes")):
                    say(T("Your world is empty. Place portals, monsters and NPCs first (Maps, or Server world)."), True)
                    return
                with open(os.path.join(d, "world.sql"), "w", encoding="utf-8") as f:
                    f.write(world.to_sql(w))
            if name in ("fill", "world"):
                serverkit.mark(d, name)
            if os.name == "nt" and not getattr(self, "_testing", False):
                subprocess.Popen(["cmd", "/c", path], cwd=d, creationflags=0x00000010)      # a window of its own
                say(M(f"{files[name]} runs in a window of its own. Wait until it says that it is done, then press Check."))
            else:
                say(M(f"The file {files[name]} is in the folder - it is for Windows."))

        def do(k):
            if k in ("dotnet", "postgres", "client"):
                webbrowser.open(serverkit.PAGES[k])
            elif k == "source":
                d = where()
                if d:
                    say(T("Fetching the server…"))
                    self._kit_win = win
                    self.run_bg("kit", lambda: ("source", serverkit.fetch_source(d)))
            elif k == "data":
                d = where()
                if d and self._need_saved():
                    say(T("Writing the data of the game…"))
                    self._kit_win = win
                    data, lang = self.game_dir.get(), self.db_lang or "uk"
                    self.run_bg("kit", lambda: ("data", modpack.server_export(data, os.path.join(d, "parser"), lang, True)))
            elif k == "settings":
                d = where()
                if d:
                    settings(d)
            else:
                run(k)

        def settings(d):
            try:
                now = serverkit.settings(d)
            except OSError:
                say(T("Fetch the server first (step 3)."), True)
                return None
            f = self._form("Name and settings of the server", "The address is what players' clients connect to: 127.0.0.1 = only this computer, 192.168.… = your home "
                           "network. For friends over the internet your router has to pass on the ports 4000 and 1337.",
                           (("name", "Name (letters and numbers, no spaces)", now["name"], None), ("address", "Address", now["address"], None),
                            ("players", "Players at the same time", now["players"], None), ("all_classes", "Every class from the start", now["all_classes"], bool)), "720x560")
            tk.Label(f.box, text=T("Notice when a player comes in (up to 10 lines)"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w")
            t = tk.Text(f.box, height=6, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.UI, 10), highlightthickness=0)
            t.insert("1.0", "\n".join(now["notice"]))
            t.pack(fill="both", expand=True)

            def ok():
                try:
                    serverkit.set_settings(d, f.v["name"].get().strip(), int(f.v["players"].get() or 0), f.v["address"].get().strip(),
                                           t.get("1.0", "end").splitlines(), f.v["all_classes"].get())
                except (ValueError, OSError) as e:
                    f.out.configure(text=T(str(e)), fg=G.RED)
                    return False
                f.destroy()
                say(T("The settings are written. They count from the next start of the server."))
                check()
                return True
            self.button(f.bar, "Apply", ok, "ok", "Accent.TButton").pack(side="right")
            f.text, f.ok = t, ok
            return f

        def result(res, err):
            if err:
                say(str(err), True)
                return
            kind, r = res
            if kind == "state":
                show(r)
                return
            say(M(f"The server is there: {r} files.") if kind == "source" else M(f"The data is written: {r['data files']} files, {r['map grids']} maps."))
            check()
        for i, k in enumerate(serverkit.STEPS):
            title, text, word = TEXT[k]
            r = tk.Frame(body, bg=G.PANEL)
            r.pack(fill="x", padx=12, pady=5)
            dots[k] = tk.Label(r, text="○", bg=G.PANEL, fg=G.DIM, font=(G.UI, 14))
            dots[k].pack(side="left", padx=(0, 8))
            buttons[k] = self.button(r, word, lambda k=k: do(k), None, "Small.TButton")
            buttons[k].pack(side="right")
            seen[k] = tk.Label(r, text="", bg=G.PANEL, fg=G.DIM, font=(G.UI, 9))
            seen[k].pack(side="right", padx=8)
            c = tk.Frame(r, bg=G.PANEL)
            c.pack(side="left", fill="x", expand=True)
            tk.Label(c, text=f"{i + 1}. {T(title)}", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10, "bold"), anchor="w").pack(fill="x")
            tk.Label(c, text=T(text), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left", wraplength=self.z(610)).pack(fill="x")
        self.button(row, "Browse…", lambda: (v_dir.set(filedialog.askdirectory(parent=win) or v_dir.get()), check()), None, "Small.TButton").pack(side="left")
        self.button(bar, "Check", check, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Instructions of the server", lambda: webbrowser.open(serverkit.PAGES["help"]), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(bar, "Keep a copy of the characters", lambda: run("backup"), None, "Small.TButton").pack(side="left", padx=8)
        self.button(bar, "Go back to a copy", lambda: run("restore"), None, "Small.TButton").pack(side="left")
        win.do, win.check, win.result, win.settings, win.out, win.dots, win.v_dir = do, check, result, settings, out, dots, v_dir
        if v_dir.get():
            check()
        return win

    def _done_kit(self, res, err) -> None:
        win = getattr(self, "_kit_win", None)
        if win is not None and win.winfo_exists():
            win.result(res, err)
