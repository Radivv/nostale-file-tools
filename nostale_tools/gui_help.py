"""Help inside the program: what a field does while the mouse is on it, a glossary with common questions, and guides
that show the next button to press on the real windows.  App inherits HelpMixin.
"""
from __future__ import annotations

import sys
import tkinter as tk
import webbrowser
from tkinter import ttk

from . import helptexts, i18n
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()

# A step: (text, what to point at, how to know it is done). Points: "nav:page", "cat:category", a button's text or None.
GUIDES = {
    "Make a new item": [
        ("Open the Database page.", "nav:database", "page:database"),
        ("Press Build once. The program reads all names, icons and numbers of your game. This takes a moment.", "Build", "db"),
        ("Choose Items on the left.", "cat:items", "cat:items"),
        ("Type a word into the search field and click an item that is close to what you want.", None, "picked:item"),
        ("Press New from this. Give the copy a number and a name.", "New from this…", "editor"),
        ("Here is your new item. Change the price, the damage or whatever you like: rest the mouse on a field to read what it "
         "does. Then press Apply.", "editor:Apply", "no editor"),
        ("Press Save in the bar at the bottom. Close the game before you do.", "Save", "saved")],
    "Change a price or a number": [
        ("Open the Database page.", "nav:database", "page:database"),
        ("Press Build once. The program reads all names, icons and numbers of your game. This takes a moment.", "Build", "db"),
        ("Choose what you want to change on the left: items, monsters, skills or buffs.", "cat:items", "picked:"),
        ("Press Edit.", "Edit…", "editor"),
        ("Change the numbers, then press Apply.", "editor:Apply", "no editor"),
        ("Press Save in the bar at the bottom. Close the game before you do.", "Save", "saved")],
    "Let a monster drop an item": [
        ("Open the Database page.", "nav:database", "page:database"),
        ("Press Build once. The program reads all names, icons and numbers of your game. This takes a moment.", "Build", "db"),
        ("Choose Monsters on the left.", "cat:monsters", "cat:monsters"),
        ("Find your monster with the search field and click it.", None, "picked:monster"),
        ("Press Edit.", "Edit…", "editor"),
        ("In the drop list add a line with the item number, the chance in % and the amount, for example: 2 5 1. Then press "
         "Apply.", "editor:Apply", "no editor"),
        ("Press Save in the bar at the bottom. Close the game before you do.", "Save", "saved")],
    "Change a map in 3D": [
        ("Open the Maps page.", "nav:maps", "page:maps"),
        ("Pick a map in the list.", None, "map"),
        ("Press 3D map. It opens in its own window: click an object and drag it, turn it with Q and E.", "3D map", "3d"),
        ("Every change shows up here too. When you are done, press Save.", "Save", "saved")],
    "Give your changes to a friend": [
        ("Open the Home page.", "nav:home", "page:home"),
        ("Press Create mod pack, give it a name and choose where to keep the file. Your friend opens it with Apply mod pack.",
         "Create mod pack…", "next")],
}


class HelpMixin:
    HELP_TOOLS = [("Show me how…", "open_show_me"), ("Words and questions…", "open_help"), ("Short films (web page)…", "open_films")]

    # ------------------------------------------------------------------ 162: what a field does
    def field_help(self, win, parent, kind: str, spots: list[tuple[tk.Misc, str]]) -> tk.Label:
        """One line under a form that explains the field the mouse or the cursor is on."""
        start = T("Rest the mouse on a field to read what it does.")
        line = tk.Label(parent, text=start, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left", anchor="nw", height=2,
                        wraplength=self.z(560))
        for w, fid in spots:
            text = helptexts.field(kind, fid)
            if not text:
                continue
            for event in ("<Enter>", "<FocusIn>"):
                w.bind(event, lambda _e, t=text: line.configure(text=T(t), fg=G.TEXT), add="+")
            w.bind("<Leave>", lambda _e: line.configure(text=start, fg=G.DIM), add="+")
        win.help_line = line
        return line

    # ------------------------------------------------------------------ 166 + 168: words and questions
    def open_help(self, find: str = ""):
        win = self.tool_window("Words and questions", "820x640")
        tk.Label(win, text=T("Words and questions"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        tk.Label(top, text=T("Look for"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        win.v_find = tk.StringVar(value=find)
        ttk.Entry(top, textvariable=win.v_find, width=34).pack(side="left", padx=8)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(bar, "Show me how…", self.open_show_me, "ok", "Accent.TButton").pack(side="right")
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        sb = ttk.Scrollbar(box)
        sb.pack(side="right", fill="y")
        txt = tk.Text(box, bg=G.FIELD, fg=G.TEXT, font=(G.UI, 10), wrap="word", relief="flat", padx=14, pady=10,
                      yscrollcommand=sb.set, highlightthickness=0)
        txt.pack(side="left", fill="both", expand=True)
        sb.configure(command=txt.yview)
        txt.tag_configure("part", foreground=G.ACCENT, font=(G.UI, 13, "bold"), spacing1=8, spacing3=6)
        txt.tag_configure("head", foreground=G.TEXT, font=(G.UI, 11, "bold"), spacing1=8)
        txt.tag_configure("body", foreground=G.DIM, spacing3=4, lmargin1=10, lmargin2=10)
        win.text = txt

        def fill(*_):
            q = win.v_find.get().strip().lower()
            txt.configure(state="normal")
            txt.delete("1.0", "end")
            win.found = 0
            for title, rows in (("Common questions", helptexts.FAQ), ("What the words mean", helptexts.GLOSSARY)):
                hits = [(T(a), T(b)) for a, b in rows if q in T(a).lower() or q in T(b).lower()]
                if hits:
                    txt.insert("end", T(title) + "\n", "part")
                for a, b in hits:
                    txt.insert("end", a + "\n", "head", b + "\n", "body")
                win.found += len(hits)
            if not win.found:
                txt.insert("end", T("Nothing found."), "body")
            txt.configure(state="disabled")
        win.v_find.trace_add("write", fill)
        fill()
        return win

    # ------------------------------------------------------------------ 167: live guides
    def open_films(self) -> None:
        webbrowser.open("https://radivv.github.io/nostale-file-tools/films" + (".pl" if i18n.LANG == "pl" else "") + ".html")

    def open_show_me(self):
        win = self.tool_window("Show me how", "560x420")
        tk.Label(win, text=T("Show me how"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                              pady=(12, 0))
        tk.Label(win, text=T("Pick what you want to do. A small window tells you each step, and a golden frame shows what to "
                             "press. You do it yourself, with your own files."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=520, justify="left").pack(anchor="w", padx=16, pady=(0, 10))
        for name in GUIDES:
            self.button(win, name, lambda n=name: (win.destroy(), self.guide_start(n)), "ok", "TButton").pack(
                fill="x", padx=16, pady=3)
        self.button(win, "Four steps to start…", lambda: (win.destroy(), self.open_guide()), "info", "Ghost.TButton").pack(
            fill="x", padx=16, pady=(10, 3))
        return win

    def guide_start(self, name: str) -> None:
        self.guide_stop()
        win = tk.Toplevel(self)
        win.title(T(name))
        win.configure(bg=G.PANEL)
        win.attributes("-topmost", True)
        win.resizable(False, False)
        head = tk.Label(win, bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 10, "bold"), anchor="w")
        head.pack(fill="x", padx=14, pady=(10, 2))
        body = tk.Label(win, bg=G.PANEL, fg=G.TEXT, font=(G.UI, 11), wraplength=self.z(330), justify="left", anchor="w")
        body.pack(fill="x", padx=14)
        row = tk.Frame(win, bg=G.PANEL)
        row.pack(fill="x", padx=14, pady=10)
        self.button(row, "Stop", self.guide_stop, None, "Small.TButton").pack(side="left")
        nxt = self.button(row, "Next", lambda: self.guide_next(), None, "Small.TButton")
        nxt.pack(side="right")
        self.live = {"name": name, "steps": GUIDES[name], "at": 0, "win": win, "head": head, "body": body, "next": nxt,
                     "frame": [], "dirty": False}
        win.protocol("WM_DELETE_WINDOW", self.guide_stop)
        self.guide_draw()
        self.update_idletasks()
        x = self.winfo_rootx() + self.winfo_width() - win.winfo_reqwidth() - 30
        y = self.winfo_rooty() + self.winfo_height() - win.winfo_reqheight() - 90
        win.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.guide_tick()

    def guide_draw(self) -> None:
        g = self.live
        if g["at"] >= len(g["steps"]):
            g["head"].configure(text=T("Done!"))
            g["body"].configure(text=T("That is all. Show me how has more of these, and History of changes takes anything back."))
            g["next"].configure(text=T("Close"), command=self.guide_stop)
            return
        g["head"].configure(text=M(f"Step {g['at'] + 1} of {len(g['steps'])}") + "   ·   " + T(g["name"]))
        g["body"].configure(text=T(g["steps"][g["at"]][0]))

    def guide_next(self) -> None:
        g = getattr(self, "live", None)
        if g:
            g["at"] += 1
            self.guide_frame(None)
            self.guide_draw()

    def guide_stop(self) -> None:
        g, self.live = getattr(self, "live", None), None
        if g:
            self.live_frame_off(g)
            if g.get("timer"):
                self.after_cancel(g["timer"])
            g["win"].destroy()

    @staticmethod
    def live_frame_off(g) -> None:
        for f in g["frame"]:
            try:
                f.destroy()
            except tk.TclError:
                pass
        g["frame"] = []

    def guide_tick(self) -> None:
        g = getattr(self, "live", None)
        if not g:
            return
        while g["at"] < len(g["steps"]) and self.guide_done(g["steps"][g["at"]][2]):
            self.guide_next()
        if g["at"] < len(g["steps"]):
            self.guide_frame(self.guide_target(g["steps"][g["at"]][1]))
        g["timer"] = self.after(350, self.guide_tick)

    def guide_editor(self):
        ed = getattr(self, "_editor", None)
        try:
            return ed if ed is not None and ed.winfo_exists() else None
        except tk.TclError:
            return None

    def guide_done(self, want: str) -> bool:
        what, _, arg = want.partition(":")
        if what == "page":
            return self.current == arg
        if what == "db":
            return bool(self.db)
        if what == "cat":
            return bool(self.db) and self.db_cat == arg
        if what == "picked":
            return bool(self.db) and bool(self.db_tree.selection()) and (not arg or bool(self._picked(arg)))
        if what == "editor":
            return self.guide_editor() is not None
        if what == "no editor":
            return self.guide_editor() is None
        if what == "map":
            return bool(self.mp_scene)
        if what == "3d":
            return getattr(self, "m3_server", None) is not None
        if what == "saved":
            g = self.live
            g["dirty"] = g["dirty"] or bool(self.dirty)
            return g["dirty"] and not self.dirty
        return False

    def guide_target(self, spot: str | None):
        """The widget a step points at, when it can be seen."""
        if not spot:
            return None
        kind, _, arg = spot.partition(":")
        if kind == "nav" and arg in self.nav:
            return self.nav[arg][0]
        if kind == "cat" and arg in self.cat_rows:
            return self.cat_rows[arg][0]
        root = self.guide_editor() if kind == "editor" else self
        words = {T(arg if kind == "editor" else spot).strip()}
        if kind == "nav" or root is None:
            return None
        todo = [root]
        while todo:
            w = todo.pop()
            if w is not root and isinstance(w, tk.Toplevel):
                continue
            if isinstance(w, ttk.Button) and str(w.cget("text")).strip() in words and w.winfo_viewable():
                x, y = w.winfo_rootx() + w.winfo_width() // 2, w.winfo_rooty() + w.winfo_height() // 2
                if root is not self or w.winfo_containing(x, y) in (w, None):
                    return w
            todo += w.winfo_children()
        return None

    def guide_frame(self, w) -> None:
        """A golden frame around a widget: four thin strips in its window."""
        g = self.live
        if w is None or not w.winfo_viewable():
            self.live_frame_off(g)
            return
        top = w.winfo_toplevel()
        if not g["frame"] or g["frame"][0].master is not top:
            self.live_frame_off(g)
            g["frame"] = [tk.Frame(top, bg="#ffd257") for _ in range(4)]
        x, y = w.winfo_rootx() - top.winfo_rootx() - 4, w.winfo_rooty() - top.winfo_rooty() - 4
        ww, hh = w.winfo_width() + 8, w.winfo_height() + 8
        for f, (a, b, c, d) in zip(g["frame"], ((x, y, ww, 3), (x, y + hh - 3, ww, 3), (x, y, 3, hh), (x + ww - 3, y, 3, hh))):
            f.place(x=a, y=b, width=c, height=d)
            f.lift()
