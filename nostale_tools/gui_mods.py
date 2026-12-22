"""Mods with switches, and the launcher an owner of a server gives to the players. App inherits ModsMixin."""
from __future__ import annotations

import datetime
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, launcher, modpack, modswitch, safety
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ModsMixin:
    MOD_TOOLS = [("Mods with switches…", "open_mod_switches"), ("Launcher for the players of my server…", "open_launcher_maker")]

    # ------------------------------------------------------------------ 253: switches
    def open_mod_switches(self):
        root = os.path.dirname(os.path.abspath(self.game_dir.get().rstrip("/\\")))
        win = self.tool_window("Mods with switches", "840x640")
        tk.Label(win, text=T("Mods with switches"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Click a mod to switch it on or off, in any order. When two mods change the same thing, the lower one wins. Your own changes "
                             "are not lost: they become a mod of their own in this list."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(800),
                 justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        note = tk.Label(win, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 10), justify="left", anchor="w", wraplength=self.z(800))
        note.pack(side="bottom", fill="x", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(8, 4))
        tree = self.tree(box, ("switch", "mod", "version", "author", "clashes with"), (125, 250, 70, 130, 190), icon_col=False)
        for c in tree["columns"]:                            # the order means something here: no sorting
            tree.heading(c, command=lambda: None)
        tree.tag_configure("on", foreground=G.GREEN)
        tree.tag_configure("off", foreground=G.DIM)
        st = {"state": modswitch.load(G.CACHE, root)}
        saved = {m["id"]: m["on"] for m in st["state"]["mods"]}
        order = [m["id"] for m in st["state"]["mods"]]

        def mods():
            return st["state"]["mods"]

        def changed() -> bool:
            on = [m["id"] for m in mods() if m["on"]]
            return on != [i for i in order if saved[i]]

        def draw(pick: str | None = None):
            tree.delete(*tree.get_children())
            against: dict[str, list[str]] = {}
            for a, b, n in modswitch.clashes(G.CACHE, st["state"]):
                against.setdefault(a, []).append(f"{b} ({n})")
                against.setdefault(b, []).append(f"{a} ({n})")
            for m in mods():
                tree.insert("", "end", iid=m["id"], tags=("on" if m["on"] else "off",),
                            values=("●  " + T("on") if m["on"] else "○  " + T("off"), m["name"], m["version"], m["author"],
                                    ", ".join(against.get(m["name"], [])) if m["on"] else ""))
            if pick and tree.exists(pick):
                tree.selection_set(pick)
            if changed():
                note.configure(text=T("Not in the game yet: press \"Put it into the game\"."), fg=G.ACCENT)
            elif not mods():
                old = [r["name"] for r in self.packs_installed()]
                note.configure(text=T("Add mod packs (.ntmod files) with the button below.") +
                               ("\n" + M(f"Put on before without a switch: {', '.join(old)}. Take them off under \"Packs on this client\" first, then add them here.")
                                if old else ""), fg=G.DIM)
            else:
                note.configure(text="", fg=G.DIM)

        def flip(ident=None):
            ident = ident or (tree.selection() or [None])[0]
            for m in mods():
                if m["id"] == ident:
                    m["on"] = not m["on"]
            draw(ident)

        def click(e):
            row = tree.identify_row(e.y)
            if row and (tree.identify_column(e.x) == "#1" or e.type == tk.EventType.KeyPress):
                flip(row)
                return "break"
            return None

        def move(by: int):
            ident = (tree.selection() or [None])[0]
            i = next((i for i, m in enumerate(mods()) if m["id"] == ident), None)
            if i is not None and 0 <= i + by < len(mods()):
                mods().insert(i + by, mods().pop(i))
                draw(ident)

        def add(paths=None):
            paths = paths or filedialog.askopenfilenames(title=T("Mod packs"), parent=win,
                                                         filetypes=[("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
            row = None
            for p in paths or []:
                try:
                    man = modpack.check(modpack.describe(p))
                    prog = modpack.programs(man)
                    if prog and not messagebox.askyesno("Mod pack", T("This pack changes a program file. Only put it on when you trust the author") +
                                                        ": " + ", ".join(prog), parent=win):
                        continue
                    row = modswitch.add(G.CACHE, st["state"], p, on=True)
                except Exception as e:  # noqa: BLE001
                    messagebox.showerror("Mod pack", f"{os.path.basename(p)}\n\n{e}", parent=win)
            draw(row and row["id"])

        def drop():
            ident = (tree.selection() or [None])[0]
            m = next((m for m in mods() if m["id"] == ident), None)
            if m is None:
                return
            if m["on"]:
                messagebox.showinfo("Mods with switches", "Switch the mod off first.", parent=win)
                return
            mods().remove(m)
            if not changed():
                keep = modswitch.load(G.CACHE, root)
                keep["mods"] = list(mods())
                modswitch.save(G.CACHE, root, keep)
                modswitch.tidy(G.CACHE)
            draw()

        def go():
            if not self._need_saved():
                return
            if safety.game_running() and not messagebox.askyesno("Game", "The game is running. Close it first, then press Yes.", parent=win):
                return
            for b in win.buttons:
                b.configure(state="disabled")
            note.configure(text=T("One moment…"), fg=G.TEXT)
            self._mods_win = win
            self.busy(True, "Putting the mods in order…")
            self.run_bg("mods", lambda: modswitch.apply(G.CACHE, root, st["state"]))

        def done(res, err):
            for b in win.buttons:
                b.configure(state="normal")
            if err:
                text = T("The files cannot be written. Close the game and the launcher, or start this program as administrator, and try again.") \
                    if isinstance(err, PermissionError) else str(err)
                note.configure(text=text + "\n" + T("Nothing in the game was changed."), fg=G.RED)
                return
            st["state"] = modswitch.load(G.CACHE, root)
            saved.clear()
            saved.update({m["id"]: m["on"] for m in mods()})
            order[:] = [m["id"] for m in mods()]
            draw()
            lines = [T("Done. This is what the game uses now.")]
            bad = [f"{name}: {rel.split('/')[-1]} - {M(what)}" for name, r in res["mods"].items() for rel, what in r.items()
                   if "skipped" in what or "did not match" in what]
            if res["updated"]:
                lines.append(T("A game update had brought new files; the mods were put on those."))
            if res["own"]:
                lines.append(M(f"Your own changes are the mod \"{res['own']}\" now."))
            note.configure(text="\n".join(lines + bad), fg=G.RED if bad else G.GREEN)
        tree.bind("<Button-1>", click)
        tree.bind("<Double-1>", lambda e: tree.identify_column(e.x) != "#1" and flip(tree.identify_row(e.y)) or "break")
        tree.bind("<space>", lambda _e: flip() or "break")
        win.buttons = [self.button(bar, "Put it into the game", go, None, "Accent.TButton")]
        win.buttons[0].pack(side="right")
        for text, cmd in (("Add mods…", add), ("On / off", flip), ("▲", lambda: move(-1)), ("▼", lambda: move(1)), ("Out of the list", drop)):
            b = self.button(bar, text, cmd, None, "Small.TButton")
            b.pack(side="left", padx=(0, 6))
            win.buttons.append(b)
        win.tree, win.add, win.flip, win.move, win.go, win.done, win.note, win.drop, win.mods = tree, add, flip, move, go, done, note, drop, mods
        draw()
        return win

    def _done_mods(self, res, err) -> None:
        self.busy(False, "Ready")
        win = getattr(self, "_mods_win", None)
        if not err:
            self.cache.clear()
            self.pending.clear()
            self.raw_files.clear()
            self.files_changed(keep=win)
            if self.db:
                self.build_db()
        if win is not None and win.winfo_exists():
            win.done(res, err)

    # ------------------------------------------------------------------ 251: the launcher for players
    def open_launcher_maker(self):
        last = self._json("launcher_made.json")
        win = self._form("Launcher for the players of my server",
                         "Makes two folders. \"for players\": a small program with the name of your server - players start it, it fetches your mods and news and "
                         "opens the client. \"website\": upload it to the address below (GitHub Pages is free). When you change a mod later, make it "
                         "again and upload the folder - every player gets the change at the next start.",
                         [("name", "Name of the server", last.get("name", ""), None), ("url", "Address of the folder (https://…)", last.get("url", ""), None),
                          ("start", "Client program (.exe in the game folder)", last.get("start", "NostaleClientX.exe"), None),
                          ("args", "Start options (leave empty if you do not know)", last.get("args", ""), None),
                          ("site", "Page or Discord of the server (https://…)", last.get("site", ""), None)], "820x760")
        for w in win.winfo_children():                       # wider fields: addresses are long
            for e in w.winfo_children():
                if isinstance(e, ttk.Entry):
                    e.configure(width=46)
        st = {"packs": [p for p in last.get("packs", []) if os.path.isfile(p)], "picture": last.get("picture", ""), "old": last.get("news", [])}
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16)
        tk.Label(body, text=T("News for the players (first line = title; it is added above the older news)"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w")
        news = tk.Text(body, height=4, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.UI, 10), wrap="word", highlightthickness=0)
        news.pack(fill="x", pady=(2, 8))
        packs = tk.Label(body, bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w", wraplength=self.z(780))
        packs.pack(fill="x")
        row = tk.Frame(body, bg=G.BG)
        row.pack(fill="x", pady=6)
        win.out.pack(fill="x", padx=16, pady=4)

        def draw():
            packs.configure(text=T("Mods") + ": " + (", ".join(os.path.basename(p) for p in st["packs"]) or T("none yet")) + "\n" + T("Picture") + ": " +
                            (os.path.basename(st["picture"]) or T("none yet")))

        def pick(paths=None):
            paths = paths or filedialog.askopenfilenames(title=T("Mod packs"), parent=win, filetypes=[("NosTale mod pack", "*" + modpack.EXT)])
            st["packs"] = list(paths) or st["packs"]
            draw()

        def picture(path=None):
            st["picture"] = path or filedialog.askopenfilename(title=T("Picture"), parent=win, filetypes=[("PNG", "*.png")]) or st["picture"]
            draw()

        def go(folder=None):
            text = news.get("1.0", "end").strip()
            fresh = [{"date": datetime.date.today().isoformat(), "title": text.split("\n")[0], "text": "\n".join(text.split("\n")[1:]).strip()}] if text else []
            v = {k: x.get().strip() for k, x in win.v.items()}
            try:
                launcher.address(v["url"])
                launcher.exe_name(v["start"])
                if not v["name"]:
                    raise ValueError(T("Give the server a name."))
            except ValueError as e:
                win.out.configure(text=T(str(e)), fg=G.RED)
                return None
            folder = folder or filedialog.askdirectory(title=T("Where should the two folders go?"), parent=win)
            if not folder:
                return None
            exe = sys.executable if getattr(sys, "frozen", False) else None
            try:
                info = launcher.make(folder, v["name"], v["url"], v["start"], st["packs"], (fresh + st["old"])[:20], st["picture"], v["args"], v["site"], exe)
            except (OSError, ValueError) as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            st["old"] = info["news"]
            last.clear()
            last.update(v, packs=st["packs"], picture=st["picture"], news=info["news"])
            self._json_save("launcher_made.json")
            news.delete("1.0", "end")
            win.out.configure(fg=G.GREEN, text=T("Done. 1. Upload everything from the folder \"website\" to the address. 2. Zip the folder \"for players\" and give it to "
                                                 "your players.") + ("" if exe else "\n" + T("Copy NosTaleFileTools.exe into the folder \"for players\" - players "
                                                                                             "start that file.")))
            win.b_look.pack(side="left", padx=6)
            win.made = os.path.join(folder, "for players")
            return info

        def look():
            """The launcher as the player sees it, before anything is uploaded."""
            from .gui_launcher import preview
            return preview(self, win.made)
        self.button(row, "Choose the mods…", pick, None, "Small.TButton").pack(side="left")
        self.button(row, "Picture (PNG)…", picture, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Make both folders…", go, None, "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.b_look = self.button(win.bar, "See it as a player", look, None, "Small.TButton")
        win.go, win.pick, win.picture, win.news, win.look = go, pick, picture, news, look
        draw()
        return win
