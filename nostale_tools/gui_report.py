"""Telling about a mistake with a picture of the window, and colours that change at once. App inherits ReportProblemMixin."""
from __future__ import annotations

import base64
import datetime
import os
import platform
import sys
import tkinter as tk
import urllib.parse
import webbrowser
from tkinter import ttk

from . import __version__, i18n, winshot, zlibnos
from .extras import private
from .i18n import T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
ISSUES = "https://github.com/Radivv/nostale-file-tools/issues/new"
NAMES = ("BG", "SIDE", "PANEL", "FIELD", "LINE", "TEXT", "DIM", "FAINT", "ACCENT", "BLUE", "GREEN", "RED")
OPTIONS = ("background", "foreground", "activebackground", "activeforeground", "selectcolor", "insertbackground", "selectbackground",
           "selectforeground", "highlightbackground", "highlightcolor", "disabledforeground", "buttonbackground", "troughcolor")


class ReportProblemMixin:
    PROBLEM_TOOLS = [("Report a problem…", "open_problem")]

    # ------------------------------------------------------------------ 176: a report with a picture
    def open_problem(self, error: str = "", shot=None):
        """shot: (w, h, rgba) or None; by default the main window is photographed before this one opens."""
        if shot is None:
            try:
                self.update_idletasks()
                shot = winshot.window(self.winfo_id())
            except (OSError, AttributeError, tk.TclError):
                shot = None
        win = self.tool_window("Report a problem", "760x700")
        tk.Label(win, text=T("Report a problem"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Nothing is sent from here. The button opens a page on GitHub with this text in it; you look at it there and "
                             "send it yourself. Everybody can read reports, so leave out what is private."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=self.z(720), justify="left").pack(anchor="w", padx=16, pady=(0, 8))
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        tk.Label(win, text=T("What did you do, and what happened?"), bg=G.BG, fg=G.TEXT, font=(G.UI, 10)).pack(anchor="w", padx=16)
        txt = tk.Text(win, height=6, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.UI, 10), wrap="word",
                      padx=8, pady=6)
        txt.pack(fill="x", padx=16, pady=(2, 8))
        facts = private(f"NosTale File Tools {__version__}\n{platform.platform()} · Python {platform.python_version()}\n"
                        f"language: {i18n.LANG}" + (f"\n\n{error}" if error else ""))
        tk.Label(win, text=T("This goes with it:"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        more = tk.Text(win, height=9 if error else 4, bg=G.PANEL, fg=G.DIM, relief="flat", font=(G.MONO, 9), wrap="none", padx=8, pady=6)
        more.insert("1.0", facts)
        more.configure(state="disabled")
        more.pack(fill="x", padx=16)
        v_pic = tk.BooleanVar(value=False)
        if shot:
            tk.Checkbutton(win, text=T("With this picture of the window (look whether something private is on it)"), variable=v_pic, bg=G.BG,
                           fg=G.TEXT, selectcolor=G.FIELD, activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0,
                           bd=0, font=(G.UI, 10)).pack(anchor="w", padx=12, pady=(8, 2))
            img = self.photo(*shot, self.z(420))
            pic = tk.Label(win, image=img, bg=G.BG)
            pic.image = img
            pic.pack(anchor="w", padx=16)

        def link() -> str:
            what = private(txt.get("1.0", "end").strip())
            last = error.strip().splitlines()[-1] if error.strip() else ""
            title = (f"Error: {last}" if last else what.splitlines()[0] if what else "Problem")[:80]
            body = (what + "\n\n" if what else "") + ("(picture of the window: drag the file problem.png in here)\n\n" if v_pic.get() and shot
                                                      else "") + "```\n" + facts[-4500:] + "\n```"
            return ISSUES + "?" + urllib.parse.urlencode({"title": private(title), "body": body[:6500]})

        def go():
            folder = os.path.join(G.CACHE, "errors", datetime.datetime.now().strftime("problem_%Y%m%d_%H%M%S"))
            path = None
            if v_pic.get() and shot:
                try:
                    os.makedirs(folder, exist_ok=True)
                    path = os.path.join(folder, "problem.png")
                    with open(path, "wb") as f:
                        f.write(zlibnos.png(*shot))
                except OSError:
                    path = None
            url = link()
            if not getattr(self, "_testing", False):
                webbrowser.open(url)
                if path and hasattr(os, "startfile"):
                    os.startfile(folder)                          # noqa: S606 - the folder with the picture, to drag it over
            self.status.set("The page is open in your browser." + (" Drag problem.png from the open folder into it." if path else ""))
            return url, path
        self.button(bar, "Open the page on GitHub", go, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        win.txt, win.v_pic, win.link, win.go, win.shot = txt, v_pic, link, go, shot
        txt.focus_set()
        return win

    # ------------------------------------------------------------------ 156: other colours without a new start
    def theme_switch(self, name: str) -> int:
        """"light" or "dark", at once. Returns how many colours changed."""
        gui = sys.modules[__package__ + ".gui"]
        if name not in ("light", "dark") or name == gui.THEME:
            return 0
        swap = dict(gui.LIGHT) if name == "light" else {v: k for k, v in gui.LIGHT.items()}
        gui.THEME = name
        for n in NAMES:
            c = getattr(gui, n)
            setattr(gui, n, swap.get(c.lower(), c))
        gui.SUPPORT.update({k: (t, swap.get(c.lower(), c)) for k, (t, c) in gui.SUPPORT.items()})
        self._style()
        self.theme_icons()
        count = 0
        todo: list = [self]
        while todo:
            w = todo.pop()
            todo += w.winfo_children()
            if isinstance(w, ttk.Treeview):
                self._theme_tree(w, swap)
                continue
            if isinstance(w, ttk.Combobox):
                self._theme_popdown(w)
            if isinstance(w, ttk.Widget):
                continue
            new = {}
            for o in OPTIONS:
                try:
                    c = str(w.cget(o)).lower()
                except tk.TclError:
                    continue
                if c in swap and (c != "#ffffff" or not o.endswith("foreground")):   # white letters stand on their own colour
                    new[o] = swap[c]
            if new:
                w.configure(**new)
                count += len(new)
            if isinstance(w, tk.Canvas):
                count += self._theme_canvas(w, swap)
            elif isinstance(w, tk.Text):
                for tag in w.tag_names():
                    for o in ("background", "foreground"):
                        c = str(w.tag_cget(tag, o)).lower()
                        if c in swap and (c != "#ffffff" or o == "background"):
                            w.tag_configure(tag, **{o: swap[c]})
            elif isinstance(w, tk.Menu) and w.index("end") is not None:
                for i in range(w.index("end") + 1):
                    for o in ("background", "foreground"):
                        try:
                            c = str(w.entrycget(i, o)).lower()
                        except tk.TclError:
                            continue
                        if c in swap:
                            w.entryconfigure(i, **{o: swap[c]})
        return count

    def theme_icons(self) -> None:
        """The arrow of "export" has the colour of the letters; all other icons are readable on both."""
        rgb = bytes.fromhex(G.TEXT[1:])
        for size, data in G.icons.ICONS["export"].items():
            w, h, px = zlibnos.read_png(base64.b64decode(data))
            px = b"".join(rgb + px[i + 3:i + 4] for i in range(0, len(px), 4))
            self.img[("export", size)].configure(data=base64.b64encode(zlibnos.png(w, h, px)).decode())

    @staticmethod
    def _theme_canvas(cv: tk.Canvas, swap: dict) -> int:
        n = 0
        for item in cv.find_all():
            for o in ("fill", "outline"):
                try:
                    c = str(cv.itemcget(item, o)).lower()
                except tk.TclError:                              # pictures have neither
                    continue
                if c in swap and c != "#ffffff":                 # white lines are drawn over pictures and stay white
                    cv.itemconfigure(item, **{o: swap[c]})
                    n += 1
        return n

    @staticmethod
    def _theme_tree(t: ttk.Treeview, swap: dict) -> None:
        tags, todo = {"odd"}, [""]
        while todo:
            for i in t.get_children(todo.pop()):
                tags.update(t.item(i, "tags") or ())
                if t.get_children(i):
                    todo.append(i)
        for tag in tags:
            for o in ("background", "foreground"):
                c = str(t.tag_configure(tag, o) or "").lower()
                if c in swap and (c != "#ffffff" or o == "background"):
                    t.tag_configure(tag, **{o: swap[c]})

    def _theme_popdown(self, box: ttk.Combobox) -> None:
        """The list of a combobox is a window of its own that Tk keeps after the first opening."""
        lst = f"{box}.popdown.f.l"
        if int(self.tk.call("winfo", "exists", lst)):
            self.tk.call(lst, "configure", "-background", G.FIELD, "-foreground", G.TEXT, "-selectbackground", G._c("#3a3220"))
