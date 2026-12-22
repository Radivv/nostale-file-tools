"""The program itself: a guide on the first start, what is new after an update, error reports,
window size and last page kept between starts.  App inherits ProgramMixin.
"""
from __future__ import annotations

import datetime
import os
import platform
import sys
import tkinter as tk
import traceback
import urllib.parse
import webbrowser
from tkinter import messagebox

from . import __version__, extras, i18n, selfupdate
from .extras import WHATS_NEW, private
from .i18n import M, T
from .nos import Damaged

messagebox = i18n.Boxes(messagebox)

ISSUES = "https://github.com/Radivv/nostale-file-tools/issues/new"

GUIDE = [("1", "Pick the game folder", "Home page - Browse… - the NostaleData folder of your client."),
         ("2", "Build the database", "Database page - Build. Names, icons and numbers of everything in the game."),
         ("3", "Change something", "Edit an item, a text or a map. Nothing is written until you press Save; the old "
          "file is kept as .bak next to it."),
         ("4", "Watch the launcher", "The Gameforge launcher puts its own files back. The tool notices it and can "
          "put your changes in again (Tools - After a game update).")]


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


SIMPLE_HIDE = ("explorer", "search", "splash")
SIMPLE_TOOLS = ["Is my mod ready?…", "New quest step by step…", "New monster step by step…", "Copy a whole set of records…",
                "Edit many records in a table…", "Texts of the game window (buttons, menus, messages)…",
                "Copies of the game files (before big changes)…", "Find a tool…", "What is new…"]


class ProgramMixin:
    PROGRAM_TOOLS = [("What is new…", "open_whats_new"), ("Four steps to start…", "open_guide"),
                     ("Simple mode on / off…", "simple_toggle")]

    def simple(self) -> bool:
        return bool(self.settings().get("simple"))

    def simple_apply(self) -> None:
        """Simple mode: fewer pages in the side bar and a short Tools menu (everything stays in Find a tool)."""
        nav = getattr(self, "nav", {})
        for key, (row, _lab, _mark) in nav.items():
            row.pack_forget()
        for key, (row, _lab, _mark) in nav.items():
            if not (self.simple() and key in SIMPLE_HIDE):
                row.pack(fill="x", pady=1)
        if self.simple() and getattr(self, "current", "") in SIMPLE_HIDE:
            self.show("home")

    def simple_toggle(self, on: bool | None = None) -> bool:
        s = self.settings()
        s["simple"] = (not s.get("simple")) if on is None else bool(on)
        self.settings_save()
        self.simple_apply()
        self.status.set("Simple mode is on: fewer pages and a short Tools menu (Find a tool still finds everything)."
                        if s["simple"] else "Simple mode is off: every page and tool is back.")
        return s["simple"]
    # ------------------------------------------------------------------ start and close
    def program_start(self) -> None:
        s = self.settings()
        geo = s.get("geometry")
        if geo and "x" in geo:
            try:
                self.geometry(geo)
            except tk.TclError:
                pass
        page = s.get("page")
        if page and page in getattr(self, "pages", {}):
            try:
                self.show(page)
            except Exception:  # noqa: BLE001
                pass
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        if getattr(sys, "frozen", False):
            selfupdate.clean(sys.executable)
            self.after(8000, lambda: selfupdate.clean(sys.executable))     # right after an update the old one still closes
        if self.simple():
            self.simple_apply()
        if getattr(self, "_testing", False):
            return
        seen = s.get("seen_version")
        if not seen:
            self.after(600, self.open_guide)
        elif seen != __version__ and self.news_since(seen):
            self.after(600, self.open_whats_new)
        if seen != __version__:
            s["seen_version"] = __version__
            self.settings_save()

    def layout_save(self) -> None:
        s = self.settings()
        if self.state() == "normal":
            s["geometry"] = self.geometry()
        cur = getattr(self, "current", None)
        if cur:
            s["page"] = cur
        self.settings_save()

    def on_close(self) -> None:
        n = len(getattr(self, "dirty", {}))
        if n and not messagebox.askyesno("Close", f"{n} files have changes that are not saved. Close anyway?"):
            return
        try:
            self.layout_save()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()

    def restart_program(self) -> bool:
        """Close and start the program again (new colours). Asks about unsaved changes first."""
        import subprocess
        n = len(getattr(self, "dirty", {}))
        if n and not messagebox.askyesno("Close", f"{n} files have changes that are not saved. Close anyway?"):
            return False
        try:
            self.layout_save()
        except Exception:  # noqa: BLE001
            pass
        frozen = getattr(sys, "frozen", False)
        try:
            if frozen:
                selfupdate.start([sys.executable])
            else:
                subprocess.Popen([sys.executable, "-m", "nostale_tools"], close_fds=True)
        except OSError:
            return False
        self.destroy()
        return True

    # ------------------------------------------------------------------ guide and news
    news_since = staticmethod(extras.news_since)

    def _info_window(self, title: str, size: str):
        win = self.tool_window(title, size)
        tk.Label(win, text=T(title), bg=G.BG, fg=G.ACCENT, font=(G.UI, 14, "bold")).pack(anchor="w", padx=18,
                                                                                      pady=(14, 6))
        return win

    def open_guide(self):
        win = self._info_window("Four steps to start", "620x460")
        for num, head, text in GUIDE:
            row = self.card(win)
            row.pack(fill="x", padx=18, pady=4)
            tk.Label(row, text=num, bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 20, "bold"), width=2).pack(side="left",
                                                                                               padx=(10, 6), pady=8)
            box = tk.Frame(row, bg=G.PANEL)
            box.pack(side="left", fill="x", expand=True, pady=8)
            tk.Label(box, text=T(head), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 11, "bold"), anchor="w").pack(fill="x")
            tk.Label(box, text=T(text), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left",
                     wraplength=500).pack(fill="x")
        row = tk.Frame(win, bg=G.BG)
        row.pack(pady=12)
        self.button(row, "Show me how…", lambda: (win.destroy(), self.open_show_me()), None, "Small.TButton").pack(
            side="left", padx=6)
        self.button(row, "Start", win.destroy, None, "Accent.TButton").pack(side="left", padx=6)
        return win

    def open_whats_new(self, since: str | None = None):
        news = self.news_since(since or "0") if since is not None else list(
            (v, WHATS_NEW[v]) for v in list(WHATS_NEW)[:1])
        if since is None:
            news = self.news_since(self.settings().get("seen_version") or "0") or news
        win = self._info_window("What is new", "640x420")
        self.button(win, "Close", win.destroy, None, "Small.TButton").pack(side="bottom", pady=10)
        txt = tk.Text(win, bg=G.FIELD, fg=G.TEXT, font=(G.UI, 10), wrap="word", relief="flat", padx=12, pady=10)
        txt.pack(fill="both", expand=True, padx=18)
        for v, lines in news:
            txt.insert("end", f"{v}\n", "head")
            for line in lines:
                txt.insert("end", "•  " + T(line) + "\n")
            txt.insert("end", "\n")
        txt.tag_configure("head", foreground=G.ACCENT, font=(G.UI, 11, "bold"))
        txt.configure(state="disabled")
        win.news = news
        return win

    # ------------------------------------------------------------------ errors
    def report_callback_exception(self, exc, val, tb):
        if isinstance(val, Damaged):                             # not a mistake of the program: say what to do
            messagebox.showerror("Damaged file", f"{val}\n\nPut a copy back (Copies of the game files), or let the launcher "
                                 f"repair the game.")
            return
        text = "".join(traceback.format_exception(exc, val, tb))
        sys.stderr.write(text)
        self.error_report(text)

    def error_report(self, text: str, ask=None) -> str | None:
        body = private(f"NosTale File Tools {__version__}\n{platform.platform()} · Python {platform.python_version()}"
                       f"\nlanguage: {i18n.LANG}\n\n{text}")
        folder = os.path.join(G.CACHE, "errors")
        try:
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, datetime.datetime.now().strftime("error_%Y%m%d_%H%M%S.txt"))
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
        except OSError:
            path = None
        last = text.strip().splitlines()[-1] if text.strip() else ""
        self.status.set(M(f"Something went wrong: {last[:120]}"))
        ask = ask or messagebox.askyesno
        if getattr(self, "_testing", False):
            return path
        if ask("Error", f"Something went wrong:\n\n{last[:300]}\n\nThe details are saved in {path}.\n\nOpen a "
               "page to report it on GitHub? You see the whole report there before anything is sent - your "
               "user name is taken out of it."):
            url = ISSUES + "?" + urllib.parse.urlencode({"title": f"Error: {last[:80]}",
                                                         "body": "```\n" + body[-5000:] + "\n```"})
            webbrowser.open(url)
        return path
