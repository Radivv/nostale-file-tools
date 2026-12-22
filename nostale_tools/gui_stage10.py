"""Several people on one mod, the database on a phone, and windows that stay where they were put. App inherits Stage10Mixin."""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import datedit, gameedit, i18n, modpack, patchguard, phone, qr, team
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


def on_screen(x: int, y: int, area: tuple[int, int, int, int]) -> bool:
    """Is the title bar of a window that starts at x, y inside the area of all monitors (left, top, width, height)?"""
    return area[0] - 40 <= x <= area[0] + area[2] - 160 and area[1] - 8 <= y <= area[1] + area[3] - 80


class Stage10Mixin:
    TEAM_TOOLS = [("Several people on one mod (shared folder)…", "open_team")]
    PHONE_TOOLS = [("My database on the phone (QR code)…", "open_phone")]
    PLACE_TOOLS = [("Forget where my windows stood", "windows_forget")]

    # ------------------------------------------------------------------ 259: windows stay where they were put
    def all_monitors(self) -> tuple[int, int, int, int]:
        if sys.platform == "win32":
            try:
                import ctypes
                m = ctypes.windll.user32.GetSystemMetrics
                return m(76), m(77), m(78), m(79)
            except Exception:  # noqa: BLE001
                pass
        return 0, 0, self.winfo_screenwidth(), self.winfo_screenheight()

    def window_place(self, win, title: str, size: str) -> None:
        """Put a tool window where one of this name stood the last time, and remember where it is left."""
        book = self.settings().setdefault("windows", {})
        was = book.get(title)
        if was and was[0] == size and on_screen(was[1], was[2], self.all_monitors()):
            win.geometry(f"{was[3]}x{was[4]}+{was[1]}+{was[2]}")
        st = {"first": None, "now": None}

        def moved(e):
            if e.widget is win:
                now = (win.winfo_x(), win.winfo_y(), win.winfo_width(), win.winfo_height())
                if st["now"] is None and now[2] < 20:
                    return
                st["now"] = now

        def settled():
            st["first"] = st["now"]

        def gone(e):
            if e.widget is win and st["first"] and st["now"] and st["now"] != st["first"]:
                book[title] = [size, *st["now"]]
                try:
                    self.settings_save()
                except (OSError, tk.TclError):
                    pass
        win.bind("<Configure>", moved, add="+")
        win.bind("<Destroy>", gone, add="+")
        win.after(700, settled)

    def windows_forget(self) -> None:
        self.settings().pop("windows", None)
        self.settings_save()
        self.status.set(T("Windows open in their usual places again."))

    # ------------------------------------------------------------------ 261: the phone
    def open_phone(self, host: str | None = None):
        if not self._need_db():
            return None
        folder = tempfile.mkdtemp(prefix="rgphone")
        res = self.export_site(folder, self.settings().get("server_name") or "NosTale")
        if not res:
            return None
        try:
            show = phone.Show(folder, host)
        except OSError as e:
            messagebox.showerror("My database on the phone", str(e))
            return None
        win = self.tool_window("My database on the phone", "460x620")
        tk.Label(win, text=T("My database on the phone"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Scan the code with the camera of a phone in the same Wi-Fi. It shows the items and monsters as they are in the program now, saved or not. "
                             "Windows may ask whether the program may use the network - allow private networks. It ends when you close this window."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=self.z(420), justify="left").pack(anchor="w", padx=16)
        w, h, px = qr.rgba(show.url, 8)
        lab = tk.Label(win, bg=G.BG)
        lab.pic = self.photo(w, h, px, max(w, h))
        lab.configure(image=lab.pic)
        lab.pack(pady=14)
        line = ttk.Entry(win, justify="center", width=44)
        line.insert(0, show.url)
        line.configure(state="readonly")
        line.pack()
        say = tk.Label(win, text="", bg=G.BG, fg=G.GREEN, font=(G.UI, 9))
        say.pack(pady=6)
        if show.host.startswith("127."):
            say.configure(text=T("This computer is in no network, so a phone cannot reach it."), fg=G.RED)

        def look():
            if win.winfo_exists():
                if show.seen:
                    say.configure(text=T("Somebody is looking at it."), fg=G.GREEN)
                win.after(1000, look)

        def again():
            self.export_site(folder, self.settings().get("server_name") or "NosTale")
            win.lift()

        def end(e):
            if e.widget is win:
                show.stop()
                shutil.rmtree(folder, ignore_errors=True)
        win.bind("<Destroy>", end, add="+")
        self.button(win, "Show my latest changes", again, None, "Small.TButton").pack(pady=(4, 0))
        self.button(win, "Close", win.destroy, None, "Small.TButton").pack(side="bottom", pady=12)
        look()
        win.show, win.again = show, again
        return win

    # ------------------------------------------------------------------ 255: a team
    def _next_free(self, kind: str) -> int:
        """A free number; members of a team can have ranges of their own, so that two people do not make the same new number."""
        _, dat = self.dat_file(self.kind_file(kind))
        used = dat.vnums()
        start = self.team_ranges()
        if start:
            mine = [v for v in used if start <= v < start + 1000]
            if (max(mine) if mine else start - 1) + 1 < start + 1000:
                return max(mine) + 1 if mine else start
        return max(used) + 1

    def team_ranges(self) -> int:
        """Where my own numbers start (0 = no team); texts get a range that belongs to it."""
        start = int(self.settings().get("team_from") or 0)
        datedit.LangFile.start = 60000 + start * 3 if start else 0
        return start

    def team_name(self, key: tuple, text: str = "") -> str:
        word, file, number = key
        if text:
            return text
        kind = next((k for k, i in gameedit.KINDS.items() if i["file"].lower() == file.lower()), None)
        if word == "record" and kind and number.isdigit():
            try:
                return self._any_name(kind, number)
            except Exception:  # noqa: BLE001 - a new record has no name here yet
                return ""
        return ""

    def team_look(self, folder: str, me: str, work: str) -> dict:
        """What the others changed. -> {"rows": [[member, file, key, clash]], "theirs": {member: values}, "packs": {member: path}, "mine": n}"""
        root = os.path.dirname(self.game_dir.get())
        own = os.path.join(work, "mine" + modpack.EXT)
        modpack.create(modpack.find_pairs(root), own, me, me)
        mine = team.values(own)
        st = self._json("team.json").setdefault(f"{os.path.abspath(folder)}|{me}", {"seen": {}, "base": []})
        base = team.unpack_state(st["base"])
        out = {"rows": [], "theirs": {}, "packs": {}, "words": {}, "mine": len(mine)}
        for name, path in team.members(folder, me):
            theirs = team.values(path)
            out["theirs"][name], out["packs"][name] = theirs, path
            take, clash = team.news(mine, theirs, team.unpack_state(st["seen"].get(name, [])), base)
            for rel, k in sorted(take | clash):
                out["rows"].append([name, rel, k, (rel, k) in clash])
            for k in take | clash:
                mine[k] = theirs[k]
            out["words"] |= team.words(path)
        return out

    def team_take(self, folder: str, me: str, look: dict, keep_mine: set, work: str):
        """Put the changes of the others into the game files. keep_mine: numbers of the rows where the own value stays."""
        parts = []
        for name in look["packs"]:
            keys = {(r[1], r[2]) for i, r in enumerate(look["rows"]) if r[0] == name and i not in keep_mine}
            if keys:
                parts.append(os.path.join(work, f"take{len(parts)}{modpack.EXT}"))
                team.subset(look["packs"][name], parts[-1], keys)
        if not parts:
            return {}
        one = parts[0]
        if len(parts) > 1:
            one = os.path.join(work, "all" + modpack.EXT)
            modpack.merge(parts, one, "team")
        return patchguard.pack_on(G.CACHE, os.path.dirname(self.game_dir.get()), one)

    def team_note(self, folder: str, me: str, look: dict) -> None:
        st = self._json("team.json")[f"{os.path.abspath(folder)}|{me}"]
        base = team.unpack_state(st["base"])
        for name, rel, k, _ in look["rows"]:
            base[rel, k] = look["theirs"][name][rel, k]
        st["base"] = team.pack_state(base)
        for name, theirs in look["theirs"].items():
            st["seen"][name] = team.pack_state(theirs)
        self._json_save("team.json")

    def open_team(self):
        if not self._need_db():
            return None
        s = self.settings()
        win = self._form("Several people on one mod", "Choose a folder all of you see (Google Drive, Dropbox, OneDrive or a network folder). Everybody puts the own changes there and takes those of the others. "
                         "Only when two people changed the same thing, you decide. Everybody needs the same game version.",
                         (("me", "My name", s.get("team_me", ""), None), ("folder", "Shared folder", s.get("team_folder", ""), None),
                          ("from", "My new things get numbers from (each a different one, e.g. 20000, 21000)", s.get("team_from", ""), None)), "980x700")
        for w in win.hint["folder"].master.grid_slaves(column=1):
            w.configure(width=52)
        tree = self.tree(win.box, ("who", "file", "part", "number / key", "name", "wins"), (110, 150, 80, 110, 230, 200), icon_col=False)
        st = {"look": None, "mine": set(), "busy": False}
        self._team_win = win

        def known():
            me, folder = win.v["me"].get().strip(), win.v["folder"].get().strip()
            if not me or not os.path.isdir(folder):
                win.out.configure(text=T("Type your name and choose the shared folder first."), fg=G.RED)
                return None
            n = win.v["from"].get().strip()
            if n and (not n.isdigit() or not 1000 <= int(n) <= 31000):
                win.out.configure(text=T("The first number has to lie between 1000 and 31000."), fg=G.RED)
                return None
            s["team_me"], s["team_folder"], s["team_from"] = me, folder, int(n) if n else ""
            self.settings_save()
            self.team_ranges()
            return (me, folder) if self._need_saved() else None

        def browse():
            p = filedialog.askdirectory(title=T("Shared folder"), parent=win)
            if p:
                win.v["folder"].set(p)

        def give():
            k = known()
            if not k or st["busy"]:
                return False
            st["busy"], root = True, os.path.dirname(self.game_dir.get())
            win.out.configure(text=T("Collecting my changes…"), fg=G.TEXT)

            def work():
                tmp = os.path.join(tempfile.mkdtemp(), "x" + modpack.EXT)
                modpack.create(modpack.find_pairs(root), tmp, k[0], k[0])
                n = len(team.values(tmp))
                target = os.path.join(k[1], team.file_name(k[0]))
                with open(tmp, "rb") as f, open(target + ".part", "wb") as g:       # the others never see half a file
                    g.write(f.read())
                os.replace(target + ".part", target)
                return "give", n
            self.run_bg("team", work)
            return True

        def ask():
            k = known()
            if not k or st["busy"]:
                return False
            st["busy"] = True
            win.out.configure(text=T("Comparing with the others…"), fg=G.TEXT)
            self._json("team.json")
            work = tempfile.mkdtemp()
            game = self.game_dir.get()                       # read here, not in the thread

            class Here:
                pass
            here = Here()
            here.game_dir = type("V", (), {"get": staticmethod(lambda: game)})
            here._json = self._json
            self.run_bg("team", lambda: ("look", Stage10Mixin.team_look(here, k[1], k[0], work)))
            return True

        def fill():
            tree.delete(*tree.get_children())
            for i, (name, rel, key, clash) in enumerate(st["look"]["rows"][:4000]):
                tree.insert("", "end", iid=str(i), values=(name, key[1] or rel.split("/")[-1], T(key[0]), key[2], self.team_name(key, st["look"]["words"].get((rel, key), "")), (T("mine") if i in st["mine"] else name) if clash else ""),
                            tags=("odd",) if i % 2 else ())

        def flip(*_):
            for iid in tree.selection():
                if st["look"]["rows"][int(iid)][3]:
                    st["mine"] ^= {int(iid)}
            fill()

        def take():
            k = known()
            if not k or st["busy"] or not st["look"] or not st["look"]["rows"]:
                win.out.configure(text=T("Look what is new first."), fg=G.RED)
                return False
            st["busy"], work, look, mine = True, tempfile.mkdtemp(), st["look"], set(st["mine"])
            game = self.game_dir.get()
            here = type("Here", (), {})()
            here.game_dir = type("V", (), {"get": staticmethod(lambda: game)})
            win.out.configure(text=T("Putting the changes in…"), fg=G.TEXT)
            self.run_bg("team", lambda: ("take", Stage10Mixin.team_take(here, k[1], k[0], look, mine, work)))
            return True

        def done(res, err):
            st["busy"] = False
            if err:
                win.out.configure(text=str(err), fg=G.RED)
                return
            what, got = res
            if what == "give":
                win.out.configure(text=M(f"{got} changes are in the shared folder now."), fg=G.GREEN)
            elif what == "look":
                st["look"], st["mine"] = got, set()
                fill()
                n, c = len(got["rows"]), sum(r[3] for r in got["rows"])
                win.out.configure(text=T("Nobody else has put anything there yet.") if not got["packs"] else T("Nothing new.") if not n else
                                  M(f"{n} new changes, {c} of them you changed as well. Double-click those to keep yours."), fg=G.TEXT)
                if not n and got["packs"]:
                    self.team_note(s["team_folder"], s["team_me"], got)
            else:
                self.team_note(s["team_folder"], s["team_me"], st["look"])
                n = len(st["look"]["rows"]) - len(st["mine"])
                st["look"], st["mine"] = None, set()
                tree.delete(*tree.get_children())
                self._pack_path = None
                text = M(f"{n} changes of the others are in your game files.")
                win.out.configure(text=text, fg=G.GREEN)
                if got:                                      # reads the game again and closes the windows that showed the old one
                    self.__dict__.pop("_name_fns", None)
                    self._done_applypack(got, None)
                self.status.set(text)
        tree.bind("<Double-1>", flip)
        self.button(win.bar, "Put them in", take, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "What is new from the others?", ask, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Put my changes there", give, "export", "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Shared folder…", browse, None, "Small.TButton").pack(side="left", padx=8)
        win.give, win.ask, win.take, win.done, win.st, win.tree, win.flip = give, ask, take, done, st, tree, flip
        return win

    def _done_team(self, res, err) -> None:
        win = getattr(self, "_team_win", None)
        if win is not None and win.winfo_exists():
            win.done(res, err)
