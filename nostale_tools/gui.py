"""NosTale File Tools - window (tkinter, part of standard Python).

Start:  python -m nostale_tools      (or double-click NosTaleFileTools.pyw / the .exe on Windows)

Pages: Home (your client at a glance), Explorer (any .NOS archive - view, edit texts, replace
pictures), Gallery (icons and textures), Database (items, monsters, drops, quests, skills, buffs,
maps), Search (everything at once), Splash (start-up pictures in EWSF.EWS) and About.
Changes are kept in memory until you press Save; the original file is copied to *.bak first.
"""
from __future__ import annotations

import base64
import glob
import os
import queue
import re
import shutil
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import __version__, icons, names, nos, splash, zlibnos

UI, MONO = ("Segoe UI", "Consolas") if sys.platform == "win32" else ("DejaVu Sans", "DejaVu Sans Mono")
BG, SIDE, PANEL, FIELD, LINE = "#121419", "#0d0f13", "#1b1e25", "#232731", "#2f3440"
TEXT, DIM, FAINT, ACCENT, BLUE, GREEN, RED = "#e8eaee", "#9aa1ad", "#5f6672", "#d6aa4c", "#7cc4ff", "#5fd38a", "#ff6b6b"

LANGS = [("uk", "English"), ("de", "Deutsch"), ("fr", "Français"), ("es", "Español"),
         ("it", "Italiano"), ("pl", "Polski"), ("cz", "Čeština"), ("tr", "Türkçe")]
DEFAULT_DIRS = [r"C:\Nostale\NostaleData", r"C:\Program Files (x86)\Gameforge4d\NosTale\NostaleData",
                r"C:\Program Files\Gameforge4d\NosTale\NostaleData", r"C:\GameforgeLive\Nostale\NostaleData"]
CACHE = os.path.join(os.path.expanduser("~"), ".nostale_file_tools")
PREVIEW_LIMIT = 8_000_000      # characters shown (and editable) in the text box

# what is inside each archive, for the Home page
GROUPS = [
    ("Game data", "dat", "Items, monsters, skills, quests", r"^NS(gtd|etc)Data", "text"),
    ("Languages", "globe", "Names and texts in 8 languages", r"^NS(lang|cli)Data_", "text"),
    ("Item icons", "items", "Every item, skill and buff icon", r"^NSipData", "image"),
    ("Textures & UI", "image", "Interface, textures, big pictures", r"^NS(tp|tpe|tpu|4Bb)Data", "image"),
    ("Maps", "maps", "Map cells, geometry, heights", r"^NS(tc|tg|tge|grd|tk|ts|tu)Data", "mixed"),
    ("Sprites & animation", "monsters", "Monster, NPC and player sprites", r"^NS(mp|pp|mc|pc|pm|mn|pn)Data", "list"),
    ("Effects", "skills", "Skill and spell effects", r"^NS(eff|ed|em|es)Data", "list"),
]
SUPPORT = {"text": ("Full support", GREEN), "image": ("View & export PNG", GREEN),
           "mixed": ("Map cells as image", BLUE), "list": ("List & extract", BLUE)}

CATS = [  # database categories: key, file, title, icon
    ("items", "items.txt", "Items", "items"), ("looks", "looks.txt", "Costumes & gear", "looks"),
    ("monsters", "monsters.txt", "Monsters", "monsters"), ("drops", "monster_info.txt", "Drops", "drops"),
    ("quests", "quests.txt", "Quests", "quests"), ("skills", "skills.txt", "Skills", "skills"),
    ("cards", "cards.txt", "Buffs", "cards"), ("maps", "maps.txt", "Maps", "maps")]


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def text_encoding(name: str) -> str:
    low = name.lower()
    for code, enc in names.ENCODINGS.items():
        if f"_{code}_" in low:
            return enc
    return "cp1252" if low.startswith("_code_") or low.startswith("const") else "cp1250"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"NosTale File Tools {__version__}")
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(bg=BG)
        self.img: dict = {}
        self._icons()
        self._style()
        self.jobs: queue.Queue = queue.Queue()
        self.game_dir = tk.StringVar(value=self._find_game_dir())
        self.db: dict[str, tuple[list[str], list[list[str]]]] = {}
        self.db_lang = ""
        self.icon_archive: tuple[int, dict[int, zlibnos.ZEntry]] | None = None

        self.side = tk.Frame(self, bg=SIDE, width=220)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.status = tk.StringVar(value="Ready.")
        bar = tk.Frame(self.main, bg=PANEL)
        bar.pack(side="bottom", fill="x")
        self.status_lbl = tk.Label(bar, textvariable=self.status, bg=PANEL, fg=DIM, anchor="w", font=(UI, 9),
                                   padx=14, pady=5)
        self.status_lbl.pack(side="left", fill="x", expand=True)
        self.prog = ttk.Progressbar(bar, mode="indeterminate", length=140)
        self.dirty_bar = tk.Frame(bar, bg="#2a2618")
        self.dirty_lbl = tk.Label(self.dirty_bar, bg="#2a2618", fg=ACCENT, font=(UI, 9, "bold"), padx=10)
        self.dirty_lbl.pack(side="left")
        self.button(self.dirty_bar, "Discard", self.discard_all, None, "Ghost.TButton").pack(side="right", padx=4, pady=3)
        self.btn_save_as = self.button(self.dirty_bar, "Save as…", self.save_as, None, "Ghost.TButton")
        self.btn_save_as.pack(side="right", padx=4, pady=3)
        self.button(self.dirty_bar, "Save", self.save_all, "export", "Accent.TButton").pack(side="right", padx=4, pady=3)
        self.dirty: dict[str, dict] = {}
        self.cache: dict[str, tuple] = {}

        self.pages: dict[str, tk.Frame] = {}
        self.pages_box = tk.Frame(self.main, bg=BG)
        self.pages_box.pack(fill="both", expand=True)
        self.nav: dict[str, tuple[tk.Frame, tk.Label, tk.Frame]] = {}
        self._sidebar()
        for key, build in (("home", self._home), ("explorer", self._explorer), ("gallery", self._gallery),
                           ("database", self._database), ("search", self._search), ("splash", self._splash),
                           ("about", self._about)):
            page = tk.Frame(self.pages_box, bg=BG)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pages[key] = page
            build(page)
        self.show("home")
        self.after(150, self._startup)
        self.after(100, self._poll)

    # ======================================================== look
    def _icons(self) -> None:
        for name, sizes in icons.ICONS.items():
            for size, data in sizes.items():
                self.img[(name, size)] = tk.PhotoImage(data=data)
        for size, data in icons.APP.items():
            self.img[("app", size)] = tk.PhotoImage(data=data)
        try:
            self.iconphoto(True, self.img[("app", 64)], self.img[("app", 32)])
        except tk.TclError:
            pass

    def ic(self, name: str, size: int = 18) -> tk.PhotoImage:
        return self.img[(name, size)]

    def _style(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, fieldbackground=FIELD, bordercolor=LINE,
                    lightcolor=LINE, darkcolor=LINE, troughcolor=PANEL, font=(UI, 10), focuscolor=ACCENT)
        s.configure("TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("TButton", background=FIELD, foreground=TEXT, padding=(12, 6), borderwidth=0)
        s.map("TButton", background=[("active", LINE), ("disabled", PANEL)], foreground=[("disabled", FAINT)])
        s.configure("Accent.TButton", background=ACCENT, foreground="#1a1406", font=(UI, 10, "bold"))
        s.map("Accent.TButton", background=[("active", "#e6bf68"), ("disabled", PANEL)])
        s.configure("Ghost.TButton", background=PANEL, foreground=TEXT, padding=(10, 5))
        s.map("Ghost.TButton", background=[("active", LINE)])
        s.configure("TEntry", fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT, padding=6, borderwidth=0)
        s.configure("TCombobox", fieldbackground=FIELD, background=FIELD, foreground=TEXT, arrowcolor=TEXT,
                    padding=5, borderwidth=0)
        s.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)],
              selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)])
        self.option_add("*TCombobox*Listbox.background", FIELD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", "#3a3220")
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=26,
                    borderwidth=0, font=(MONO, 10))
        s.map("Treeview", background=[("selected", "#3a3220")], foreground=[("selected", ACCENT)])
        s.configure("Treeview.Heading", background=FIELD, foreground=BLUE, borderwidth=0,
                    font=(UI, 10, "bold"), padding=6)
        s.map("Treeview.Heading", background=[("active", LINE)])
        s.configure("Vertical.TScrollbar", background=FIELD, arrowcolor=DIM, borderwidth=0, troughcolor=PANEL)
        s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL, borderwidth=0)
        s.configure("TPanedwindow", background=BG)

    # small builders
    def header(self, page: tk.Frame, icon: str, title: str, sub: str) -> tk.Frame:
        h = tk.Frame(page, bg=BG)
        h.pack(fill="x", padx=26, pady=(22, 12))
        tk.Label(h, image=self.ic(icon, 44), bg=BG).pack(side="left", padx=(0, 14))
        t = tk.Frame(h, bg=BG)
        t.pack(side="left")
        tk.Label(t, text=title, bg=BG, fg=TEXT, font=(UI, 18, "bold")).pack(anchor="w")
        tk.Label(t, text=sub, bg=BG, fg=DIM, font=(UI, 10)).pack(anchor="w")
        right = tk.Frame(h, bg=BG)
        right.pack(side="right")
        return right

    def card(self, parent, **kw) -> tk.Frame:
        return tk.Frame(parent, bg=PANEL, highlightthickness=1, highlightbackground=LINE, **kw)

    def chip(self, parent, text: str, color: str = DIM, bg: str = FIELD) -> tk.Label:
        return tk.Label(parent, text=f" {text} ", bg=bg, fg=color, font=(UI, 9, "bold"), padx=6, pady=2)

    def button(self, parent, text: str, cmd, icon: str | None = None, style: str = "TButton") -> ttk.Button:
        b = ttk.Button(parent, text=f" {text}" if icon else text, command=cmd, style=style)
        if icon:
            b.configure(image=self.ic(icon, 18), compound="left")
        return b

    def tree(self, parent, columns, widths, icon_col: bool = True) -> ttk.Treeview:
        box = tk.Frame(parent, bg=PANEL)
        box.pack(fill="both", expand=True)
        t = ttk.Treeview(box, columns=columns, show="tree headings" if icon_col else "headings",
                         selectmode="extended")
        if icon_col:
            t.column("#0", width=40, stretch=False, anchor="center")
            t.heading("#0", text="")
        for c, w in zip(columns, widths):
            t.heading(c, text=c, command=lambda c=c: self._sort(t, c))
            t.column(c, width=w, stretch=(w >= 200), anchor="w")
        bar = ttk.Scrollbar(box, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=bar.set)
        t.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        t.tag_configure("odd", background="#1f232b")
        return t

    @staticmethod
    def _sort(t: ttk.Treeview, col: str) -> None:
        rows = [(t.set(i, col), i) for i in t.get_children("")]

        def key(r):
            m = re.match(r"-?\d+(\.\d+)?", r[0].replace(",", ""))
            return (0, float(m.group()), "") if m else (1, 0, r[0].lower())
        desc = getattr(t, "_desc", {}).get(col, False)
        rows.sort(key=key, reverse=desc)
        for n, (_, i) in enumerate(rows):
            t.move(i, "", n)
            t.item(i, tags=("odd",) if n % 2 else ())
        t._desc = {col: not desc}

    def photo(self, w: int, h: int, rgba: bytes, box: int) -> tk.PhotoImage:
        """PhotoImage scaled by whole steps to fit a box."""
        p = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, rgba)).decode())
        side = max(w, h, 1)
        if side * 2 <= box:
            p = p.zoom(max(1, min(6, box // side)))
        elif side > box:
            p = p.subsample(-(-side // box))
        return p

    def busy(self, on: bool, text: str = "") -> None:
        if on:
            self.prog.pack(side="right", padx=12)
            self.prog.start(12)
        else:
            self.prog.stop()
            self.prog.pack_forget()
        if text:
            self.status.set(text)

    def run_bg(self, kind: str, fn, *args) -> None:
        def work():
            try:
                self.jobs.put((kind, fn(*args), None))
            except Exception as e:  # noqa: BLE001
                self.jobs.put((kind, None, e))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self) -> None:
        try:
            while True:
                kind, result, err = self.jobs.get_nowait()
                getattr(self, f"_done_{kind}")(result, err)
        except queue.Empty:
            pass
        self.after(80, self._poll)

    # ======================================================== sidebar
    def _sidebar(self) -> None:
        top = tk.Frame(self.side, bg=SIDE)
        top.pack(fill="x", padx=18, pady=(20, 22))
        tk.Label(top, image=self.ic("app", 32), bg=SIDE).pack(side="left")
        t = tk.Frame(top, bg=SIDE)
        t.pack(side="left", padx=10)
        tk.Label(t, text="NosTale", bg=SIDE, fg=TEXT, font=(UI, 13, "bold")).pack(anchor="w")
        tk.Label(t, text="File Tools", bg=SIDE, fg=ACCENT, font=(UI, 10, "bold")).pack(anchor="w")
        for key, label, icon in (("home", "Home", "home"), ("explorer", "Explorer", "archive"),
                                 ("gallery", "Gallery", "image"), ("database", "Database", "database"),
                                 ("search", "Search", "search"), ("splash", "Splash", "looks"),
                                 ("about", "About", "info")):
            row = tk.Frame(self.side, bg=SIDE, cursor="hand2")
            row.pack(fill="x", pady=1)
            mark = tk.Frame(row, bg=SIDE, width=4)
            mark.pack(side="left", fill="y")
            lab = tk.Label(row, text=f"   {label}", image=self.ic(icon, 24), compound="left", bg=SIDE,
                           fg=DIM, font=(UI, 11), anchor="w", padx=16, pady=9)
            lab.pack(fill="x")
            for w in (row, lab):
                w.bind("<Button-1>", lambda e, k=key: self.show(k))
                w.bind("<Enter>", lambda e, k=key: self._hover(k, True))
                w.bind("<Leave>", lambda e, k=key: self._hover(k, False))
            self.nav[key] = (row, lab, mark)
        foot = tk.Frame(self.side, bg=SIDE)
        foot.pack(side="bottom", fill="x", padx=18, pady=16)
        tk.Label(foot, text=f"v{__version__}  ·  by RG.LAB", bg=SIDE, fg=FAINT, font=(UI, 9)).pack(anchor="w")
        tk.Label(foot, text="MIT · no game files included", bg=SIDE, fg=FAINT, font=(UI, 8)).pack(anchor="w")
        self.current = ""

    def _hover(self, key: str, on: bool) -> None:
        if key == self.current:
            return
        row, lab, _ = self.nav[key]
        c = "#171a20" if on else SIDE
        row.configure(bg=c)
        lab.configure(bg=c, fg=TEXT if on else DIM)

    def show(self, key: str) -> None:
        self.current = key
        for k, (row, lab, mark) in self.nav.items():
            sel = k == key
            row.configure(bg="#1b1e25" if sel else SIDE)
            lab.configure(bg="#1b1e25" if sel else SIDE, fg=ACCENT if sel else DIM,
                          font=(UI, 11, "bold") if sel else (UI, 11))
            mark.configure(bg=ACCENT if sel else SIDE)
        self.pages[key].tkraise()

    # ======================================================== game folder
    @staticmethod
    def _find_game_dir() -> str:
        return next((d for d in DEFAULT_DIRS if os.path.isdir(d)), "")

    def gpath(self, name: str) -> str:
        return os.path.join(self.game_dir.get(), name)

    def archives(self) -> list[str]:
        d = self.game_dir.get()
        return sorted(os.path.basename(p) for p in glob.glob(os.path.join(d, "*.NOS"))) if os.path.isdir(d) else []

    def pick_game_dir(self) -> None:
        d = filedialog.askdirectory(title="NostaleData folder", initialdir=self.game_dir.get() or None)
        if d:
            self.game_dir.set(d)
            self.refresh_home()
            self.refresh_gallery_list()

    def _startup(self) -> None:
        self.refresh_home()
        self.refresh_gallery_list()
        for code, _ in LANGS:
            if os.path.isfile(os.path.join(CACHE, f"tables_{code}", "items.txt")):
                self.load_db(os.path.join(CACHE, f"tables_{code}"), code)
                break

    # ======================================================== HOME
    def _home(self, page: tk.Frame) -> None:
        hero = tk.Canvas(page, height=150, bg=BG, highlightthickness=0)
        hero.pack(fill="x", padx=26, pady=(22, 0))
        self.hero = hero
        hero.bind("<Configure>", lambda e: self._draw_hero())

        gf = self.card(page)
        gf.pack(fill="x", padx=26, pady=16)
        tk.Label(gf, image=self.ic("folder", 24), bg=PANEL).pack(side="left", padx=(16, 10), pady=14)
        tk.Label(gf, text="Game folder", bg=PANEL, fg=TEXT, font=(UI, 11, "bold")).pack(side="left")
        ttk.Entry(gf, textvariable=self.game_dir, width=40).pack(side="left", padx=14)
        self.button(gf, "Browse…", self.pick_game_dir, "open", "Ghost.TButton").pack(side="left")
        self.gf_state = tk.Label(gf, bg=PANEL, fg=DIM, font=(UI, 10), compound="left", padx=8)
        self.gf_state.pack(side="right", padx=16)

        tk.Label(page, text="What is in your client", bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(
            anchor="w", padx=28, pady=(2, 8))
        self.grid_box = tk.Frame(page, bg=BG)
        self.grid_box.pack(fill="x", padx=22)

        qa = tk.Frame(page, bg=BG)
        qa.pack(fill="x", padx=26, pady=(14, 0))
        tk.Label(qa, text="Quick actions", bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(anchor="w", pady=(0, 8))
        row = tk.Frame(qa, bg=BG)
        row.pack(anchor="w")
        self.button(row, "Build the database", lambda: (self.show("database"), self.build_db()), "build",
                    "Accent.TButton").pack(side="left", padx=(0, 8))
        self.button(row, "Open any .NOS file…", lambda: (self.show("explorer"), self.open_archive()),
                    "archive").pack(side="left", padx=8)
        self.button(row, "Browse item icons", lambda: (self.show("gallery"), self.gallery_open("NSipData.NOS")),
                    "items").pack(side="left", padx=8)
        self.button(row, "Search everything", lambda: self.show("search"), "search").pack(side="left", padx=8)

    def _draw_hero(self) -> None:
        c = self.hero
        c.delete("all")
        w, h = c.winfo_width(), 150
        steps = 60
        for i in range(steps):  # gradient
            t = i / steps
            col = "#%02x%02x%02x" % (int(0x2a + (0x15 - 0x2a) * t), int(0x22 + (0x18 - 0x22) * t),
                                     int(0x12 + (0x22 - 0x12) * t))
            c.create_rectangle(w * i / steps, 0, w * (i + 1) / steps + 1, h, fill=col, width=0)
        for x, y, r in ((w - 120, 30, 70), (w - 40, 120, 50), (w - 260, 140, 36)):
            c.create_oval(x - r, y - r, x + r, y + r, outline="#3a3220", width=2)
        c.create_image(48, 75, image=self.ic("app", 64))
        c.create_text(98, 50, anchor="w", text="NosTale File Tools", fill=TEXT, font=(UI, 22, "bold"))
        c.create_text(100, 84, anchor="w", fill=DIM, font=(UI, 11),
                      text="Open, edit and export the data, icons and textures of your NosTale client.")
        c.create_text(100, 112, anchor="w", fill=ACCENT, font=(UI, 10, "bold"),
                      text=f"v{__version__}   ·   Python, no install   ·   open source (MIT)")

    def refresh_home(self) -> None:
        for w in self.grid_box.winfo_children():
            w.destroy()
        files = self.archives()
        d = self.game_dir.get()
        if files:
            total = sum(os.path.getsize(os.path.join(d, f)) for f in files)
            self.gf_state.configure(image=self.ic("ok", 18), text=f"  {len(files)} archives · {human(total)}",
                                    fg=GREEN)
        else:
            self.gf_state.configure(image=self.ic("warn", 18), text="  NostaleData folder not found", fg=RED)
        for i, (title, icon, desc, pattern, support) in enumerate(GROUPS):
            match = [f for f in files if re.match(pattern, f)]
            size = sum(os.path.getsize(os.path.join(d, f)) for f in match)
            c = self.card(self.grid_box, cursor="hand2")
            c.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            self.grid_box.columnconfigure(i % 4, weight=1, uniform="g")
            top = tk.Frame(c, bg=PANEL)
            top.pack(fill="x", padx=14, pady=(14, 4))
            tk.Label(top, image=self.ic(icon, 44), bg=PANEL).pack(side="left")
            txt, col = SUPPORT[support]
            self.chip(top, txt, col).pack(side="right", anchor="n")
            tk.Label(c, text=title, bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
            tk.Label(c, text=desc, bg=PANEL, fg=DIM, font=(UI, 9)).pack(anchor="w", padx=14)
            tk.Label(c, text=f"{len(match)} files · {human(size)}" if match else "not found",
                     bg=PANEL, fg=ACCENT if match else FAINT, font=(UI, 10, "bold")).pack(anchor="w", padx=14,
                                                                                         pady=(6, 14))
            if match:
                first = match[0]
                if title == "Languages":
                    first = next((f for f in match if "lang" in f and "_UK" in f), first)
                if title == "Maps":
                    first = next((f for f in match if f.startswith("NStcData")), first)
                target = "gallery" if support == "image" or first.startswith("NStcData") else "explorer"

                def go(e=None, f=first, t=target):
                    self.show(t)
                    if t == "gallery":
                        self.gallery_open(f)
                    else:
                        self.open_archive(self.gpath(f))
                for w in [c] + list(c.winfo_children()) + list(top.winfo_children()):
                    w.bind("<Button-1>", go)
        wave = os.path.join(d, "wave") if d else ""
        n_wave = len(os.listdir(wave)) if wave and os.path.isdir(wave) else 0
        c = self.card(self.grid_box)
        c.grid(row=1, column=3, padx=6, pady=6, sticky="nsew")
        top = tk.Frame(c, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(top, image=self.ic("sound", 44), bg=PANEL).pack(side="left")
        self.chip(top, "Plain files", DIM).pack(side="right", anchor="n")
        tk.Label(c, text="Sounds & music", bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
        tk.Label(c, text="The wave folder", bg=PANEL, fg=DIM, font=(UI, 9)).pack(
            anchor="w", padx=14)
        tk.Label(c, text=f"{n_wave} files" if n_wave else "not found", bg=PANEL, fg=ACCENT if n_wave else FAINT,
                 font=(UI, 10, "bold")).pack(anchor="w", padx=14, pady=(6, 14))

    # ======================================================== EXPLORER
    def _explorer(self, page: tk.Frame) -> None:
        right = self.header(page, "archive", "Explorer",
                            "Any .NOS archive - edit texts, replace pictures.")
        self.button(right, "Extract all…", self.extract_all, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Extract selected…", self.extract_selected, "export").pack(side="right", padx=8)
        self.button(right, "Open .NOS…", self.open_archive, "open", "Accent.TButton").pack(side="right")

        info = tk.Frame(page, bg=BG)
        info.pack(fill="x", padx=26)
        self.ex_name = tk.Label(info, text="No archive open", bg=BG, fg=DIM, font=(UI, 12, "bold"))
        self.ex_name.pack(side="left")
        self.ex_chips = tk.Frame(info, bg=BG)
        self.ex_chips.pack(side="left", padx=12)
        self.ex_filter = tk.StringVar()
        self.ex_filter.trace_add("write", lambda *_: self.fill_explorer())
        ttk.Entry(info, textvariable=self.ex_filter, width=28).pack(side="right", padx=8)
        tk.Label(info, image=self.ic("search", 18), bg=BG).pack(side="right")

        panes = ttk.PanedWindow(page, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=26, pady=(10, 14))
        left = tk.Frame(panes, bg=BG)
        right = self.card(panes)
        panes.add(left, weight=2)
        panes.add(right, weight=3)
        self.ex_tree = self.tree(left, ("#", "type", "size", "name"), (60, 60, 90, 240))
        self.ex_tree.bind("<<TreeviewSelect>>", lambda e: self.preview())
        self.pv_title = tk.Label(right, text="Preview", bg=PANEL, fg=DIM, font=(UI, 10, "bold"), anchor="w")
        self.pv_title.pack(fill="x", padx=12, pady=(8, 0))
        head = tk.Frame(right, bg=PANEL)
        head.pack(fill="x", padx=12, pady=6)
        self.pv_save = self.button(head, "Save PNG…", self.save_preview_png, "export", "Ghost.TButton")
        self.pv_replace = self.button(head, "Replace…", self.replace_selected, "image", "Accent.TButton")
        self.pv_apply = self.button(head, "Apply changes", self.apply_text, "ok", "Accent.TButton")
        self.pv_import = self.button(head, "Import file…", self.import_file, "open", "Ghost.TButton")
        self.pv_buttons = (self.pv_save, self.pv_replace, self.pv_apply, self.pv_import)
        self.pv_body = tk.Frame(right, bg=PANEL)
        self.pv_body.pack(fill="both", expand=True)
        self.pv_text = tk.Text(self.pv_body, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat",
                               wrap="none", font=(MONO, 10), padx=12, pady=6, borderwidth=0,
                               highlightthickness=0, selectbackground="#3a3220")
        self.pv_text.tag_configure("dim", foreground=DIM)
        self.pv_text.bind("<<Modified>>", self._text_modified)
        self.pv_idx = -1
        self.pv_canvas = tk.Canvas(self.pv_body, bg="#16181d", highlightthickness=0)
        self.ex_entries: list = []
        self.ex_kind = 0
        self.ex_path = ""
        self.pv_rgba = None

    def open_archive(self, path: str = "") -> None:
        path = path or filedialog.askopenfilename(
            title="Open a NosTale archive", initialdir=self.game_dir.get() or None,
            filetypes=[("NosTale archive", "*.NOS"), ("All files", "*.*")])
        if not path:
            return
        self.busy(True, f"Reading {os.path.basename(path)}…")
        self.run_bg("open", self._read_any, path)

    def _read_any(self, path: str):
        path = os.path.abspath(path)
        if path not in self.cache:
            if zlibnos.is_zlib_archive(path):
                kind, entries = zlibnos.read_archive(path)
            else:
                kind, entries = 0, list(nos.read_archive(path))
            self.cache[path] = (kind, entries)
        kind, entries = self.cache[path]
        return path, kind, entries

    # ======================================================== editing & saving
    def mark_dirty(self, path: str, what: str) -> None:
        d = self.dirty.setdefault(path, {"n": 0, "what": []})
        d["n"] += 1
        d["what"].append(what)
        self.update_dirty_bar()
        self.status.set(f"Changed {what} in {os.path.basename(path)} - press Save to write it to the file.")

    def update_dirty_bar(self) -> None:
        if not self.dirty:
            self.dirty_bar.pack_forget()
            return
        n = sum(d["n"] for d in self.dirty.values())
        files = ", ".join(os.path.basename(p) for p in self.dirty)
        if len(files) > 34:
            files = f"{len(self.dirty)} files"
        self.dirty_lbl.configure(text=f"✎  {n} unsaved change{'s' if n > 1 else ''} · {files}")
        if len(self.dirty) == 1:
            self.btn_save_as.pack(side="right", padx=4, pady=3)
        else:
            self.btn_save_as.pack_forget()
        self.dirty_bar.pack(side="right", fill="y", before=self.status_lbl)

    def _write(self, path: str, target: str) -> None:
        tmp = target + ".tmp"
        if path.lower().endswith(".ews"):
            with open(tmp, "wb") as f:
                f.write(self.sp_data)
        else:
            kind, entries = self.cache[path]
            if kind:
                zlibnos.write_archive(tmp, zlibnos.header_of(path), entries)
            else:
                nos.write_archive(tmp, entries, nos.trailer(path))
        os.replace(tmp, target)

    def save_all(self) -> None:
        done, rebuild = [], False
        for path in list(self.dirty):
            try:
                backup = path + ".bak"
                if not os.path.exists(backup):
                    shutil.copy2(path, backup)
                self._write(path, path)
            except PermissionError:
                messagebox.showerror("Cannot save", f"{os.path.basename(path)} is in use or read-only.\n\n"
                                     "Close the game (and the launcher) and press Save again.")
                break
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Cannot save", f"{os.path.basename(path)}:\n\n{e}")
                break
            done.append(os.path.basename(path))
            rebuild |= bool(re.match(r"NS(gtd|lang)Data", os.path.basename(path)))
            del self.dirty[path]
        self.update_dirty_bar()
        if done:
            self.status.set(f"Saved {', '.join(done)} (the original is kept as .bak)" +
                            ("  ·  rebuild the database to see the new names" if rebuild else ""))

    def save_as(self) -> None:
        if len(self.dirty) != 1:
            return
        path = next(iter(self.dirty))
        target = filedialog.asksaveasfilename(initialfile=os.path.basename(path),
                                              initialdir=os.path.dirname(path),
                                              defaultextension=os.path.splitext(path)[1])
        if not target:
            return
        try:
            self._write(path, target)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot save", str(e))
            return
        self.status.set(f"Saved a copy as {target} - the original file is unchanged")

    def discard_all(self) -> None:
        if not messagebox.askyesno("Discard changes", "Forget all unsaved changes?"):
            return
        for path in list(self.dirty):
            self.cache.pop(path, None)
            del self.dirty[path]
        self.update_dirty_bar()
        if self.ex_path:
            self.open_archive(self.ex_path)
        if getattr(self, "ga_path", ""):
            self.gallery_open(self.ga_path)
        if getattr(self, "sp_path", ""):
            self.splash_load(self.sp_path)
        self.status.set("Changes discarded.")

    def read_picture_file(self, title: str):
        path = filedialog.askopenfilename(title=title, filetypes=[("Pictures", "*.png *.bmp"), ("All files", "*.*")])
        if not path:
            return None
        data = open(path, "rb").read()
        try:
            if data[:2] == b"BM":
                dec = splash.bmp_rgba(data)
                if not dec:
                    raise ValueError("unsupported BMP - save it as PNG")
                return dec
            return zlibnos.read_png(data)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot read the picture", str(e))
            return None

    def replace_picture(self, path: str, kind: int, e) -> bool:
        """Ask for a PNG/BMP and put it into entry e of a picture archive. True if changed."""
        old = e.data()
        cur = zlibnos.image(kind, old)
        if not cur or not cur[0]:
            return False
        dec = self.read_picture_file(f"New picture for #{e.id} - {cur[0]} x {cur[1]} px")
        if not dec:
            return False
        w, h, rgba = dec
        if (w, h) != (cur[0], cur[1]):
            messagebox.showerror("Wrong size", f"The new picture must be exactly {cur[0]} x {cur[1]} px.\n"
                                 f"Yours is {w} x {h} px.")
            return False
        try:
            zlibnos.set_data(e, zlibnos.encode_image(kind, old, w, h, rgba))
        except ValueError as ex:
            messagebox.showerror("Cannot replace", str(ex))
            return False
        self.mark_dirty(path, f"picture #{e.id}")
        return True

    def _done_open(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Cannot open", f"This file could not be read as a NosTale archive.\n\n{err}")
            self.status.set("Could not open the file.")
            return
        self.ex_path, self.ex_kind, self.ex_entries = result
        for w in self.ex_chips.winfo_children():
            w.destroy()
        name = os.path.basename(self.ex_path)
        if self.ex_kind:
            kname = zlibnos.KINDS.get(self.ex_kind, f"type {self.ex_kind}")
            size = sum(e.size for e in self.ex_entries)
            kind_txt = "images" if self.ex_kind in zlibnos.IMAGE_KINDS else "compressed data"
            self.chip(self.ex_chips, kname, BLUE).pack(side="left", padx=3)
            self.chip(self.ex_chips, kind_txt, GREEN if kind_txt == "images" else DIM).pack(side="left", padx=3)
        else:
            size = sum(len(e.data) for e in self.ex_entries)
            self.chip(self.ex_chips, "text archive", GREEN).pack(side="left", padx=3)
        self.chip(self.ex_chips, f"{len(self.ex_entries)} files").pack(side="left", padx=3)
        self.chip(self.ex_chips, human(size)).pack(side="left", padx=3)
        self.ex_name.configure(text=f"  {name}", fg=TEXT, image=self.ic("archive", 24), compound="left")
        self.fill_explorer()
        self.status.set(f"Opened {self.ex_path}")

    def fill_explorer(self) -> None:
        t = self.ex_tree
        t.delete(*t.get_children())
        q = self.ex_filter.get().lower()
        n = 0
        is_img = self.ex_kind in zlibnos.IMAGE_KINDS
        for i, e in enumerate(self.ex_entries):
            if self.ex_kind:
                label, size, typ = ("zlib" if e.compressed else "stored") + f", {human(e.packed)} packed", e.size, "image" if is_img else "data"
                icon = "image" if is_img else "model"
            else:
                label, size, typ = e.name, len(e.data), "dat" if e.is_dat else "lst"
                icon = typ
            if q and q not in label.lower():
                continue
            t.insert("", "end", iid=str(i), image=self.ic(icon, 18), tags=("odd",) if n % 2 else (),
                     values=(e.id if self.ex_kind else e.number, typ, human(size), label))
            n += 1
            if n >= 20000:
                break

    def preview(self) -> None:
        sel = self.ex_tree.selection()
        if not sel:
            return
        self.pv_idx = int(sel[0])
        e = self.ex_entries[self.pv_idx]
        self.pv_text.pack_forget()
        self.pv_canvas.pack_forget()
        for b in self.pv_buttons:
            b.pack_forget()
        self.pv_rgba = None
        if not self.ex_kind:
            raw = nos.decode(e)
            self.pv_nl = "\r\n" if b"\r\n" in raw else "\r" if b"\r" in raw else "\n"
            text = raw.decode(text_encoding(e.name), "replace").replace("\r\n", "\n").replace("\r", "\n")
            self.pv_title.configure(text=f"{e.name}   ·   {text.count(chr(10)) + 1:,} lines   ·   editable")
            self.pv_apply.pack(side="left")
            self.pv_import.pack(side="left", padx=6)
            self.pv_apply.state(["disabled"])
            self._show_text(text)
            self.pv_text.edit_modified(False)
            return
        data = e.data()
        img = zlibnos.image(self.ex_kind, data) if self.ex_kind in zlibnos.IMAGE_KINDS else None
        if img and img[0] and img[1]:
            w, h, rgba = img
            self.pv_rgba = (w, h, rgba, f"{os.path.basename(self.ex_path)[:-4]}_{e.id}.png")
            self.pv_title.configure(text=f"#{e.id}   ·   {w} × {h} px")
            self.pv_replace.pack(side="left")
            self.pv_save.pack(side="left", padx=6)
            self.pv_canvas.pack(fill="both", expand=True)
            self.after(10, lambda: self._draw_image(self.pv_canvas, w, h, rgba))
        else:
            self.pv_title.configure(text=f"#{e.id}   ·   {human(len(data))}   ·   first bytes (hex)")
            self.pv_import.pack(side="left")
            lines = []
            for o in range(0, min(len(data), 4096), 16):
                chunk = data[o:o + 16]
                lines.append(f"{o:06x}  {chunk.hex(' '):<48}  " +
                             "".join(chr(b) if 32 <= b < 127 else "." for b in chunk))
            self._show_text("\n".join(lines))

    def _text_modified(self, ev=None) -> None:
        if self.pv_text.edit_modified() and not self.ex_kind and self.pv_idx >= 0:
            self.pv_apply.state(["!disabled"])

    def apply_text(self) -> None:
        if self.ex_kind or self.pv_idx < 0:
            return
        e = self.ex_entries[self.pv_idx]
        text = self.pv_text.get("1.0", "end-1c")
        enc = text_encoding(e.name)
        try:
            plain = text.replace("\n", self.pv_nl).encode(enc)
        except UnicodeEncodeError as ex:
            bad = text[ex.start:ex.end]
            messagebox.showerror("Character not allowed", f"The game file uses the {enc} code page and "
                                 f"cannot store “{bad}”. Use another character.")
            return
        e.data = nos.encode(e.is_dat, plain)
        self.pv_text.edit_modified(False)
        self.pv_apply.state(["disabled"])
        self.ex_tree.set(str(self.pv_idx), "size", human(len(e.data)))
        self.mark_dirty(self.ex_path, e.name)

    def import_file(self) -> None:
        if self.pv_idx < 0:
            return
        e = self.ex_entries[self.pv_idx]
        name = e.name if not self.ex_kind else f"#{e.id}"
        path = filedialog.askopenfilename(title=f"File to put in place of {name}")
        if not path:
            return
        data = open(path, "rb").read()
        if self.ex_kind:
            zlibnos.set_data(e, data)
        else:
            e.data = nos.encode(e.is_dat, data)
        self.mark_dirty(self.ex_path, name)
        self.fill_explorer()
        self.ex_tree.selection_set(str(self.pv_idx))

    def replace_selected(self) -> None:
        if self.pv_idx < 0 or not self.ex_kind:
            return
        e = self.ex_entries[self.pv_idx]
        if self.replace_picture(self.ex_path, self.ex_kind, e):
            self.preview()

    def _show_text(self, text: str) -> None:
        self.pv_text.pack(fill="both", expand=True)
        self.pv_text.delete("1.0", "end")
        self.pv_text.insert("1.0", text[:PREVIEW_LIMIT])
        if len(text) > PREVIEW_LIMIT:
            self.pv_text.insert("end", f"\n\n… preview cut at {PREVIEW_LIMIT:,} characters - extract the file "
                                       "to see all of it.", "dim")

    def _draw_image(self, canvas: tk.Canvas, w: int, h: int, rgba: bytes) -> None:
        canvas.delete("all")
        cw, ch = max(canvas.winfo_width(), 200), max(canvas.winfo_height(), 200)
        for y in range(0, ch, 16):  # checkerboard
            for x in range(0, cw, 16):
                if (x // 16 + y // 16) % 2:
                    canvas.create_rectangle(x, y, x + 16, y + 16, fill="#1c1f25", width=0)
        p = self.photo(w, h, rgba, min(cw, ch) - 30)
        canvas._img = p
        canvas.create_image(cw // 2, ch // 2, image=p)

    def save_preview_png(self) -> None:
        if not self.pv_rgba:
            return
        w, h, rgba, name = self.pv_rgba
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=name,
                                            filetypes=[("PNG image", "*.png")])
        if path:
            with open(path, "wb") as f:
                f.write(zlibnos.png(w, h, rgba))
            self.status.set(f"Saved {path}")

    def _extract(self, items: list) -> None:
        out = filedialog.askdirectory(title="Extract to folder")
        if not out:
            return
        self.busy(True, f"Extracting {len(items)} files…")
        kind = self.ex_kind

        def work():
            n = 0
            for e in items:
                if kind:
                    data = e.data()
                    img = zlibnos.image(kind, data) if kind in zlibnos.IMAGE_KINDS else None
                    if img and img[0]:
                        open(os.path.join(out, f"{e.id}.png"), "wb").write(zlibnos.png(*img))
                    else:
                        open(os.path.join(out, f"{e.id}.bin"), "wb").write(data)
                else:
                    open(os.path.join(out, os.path.basename(e.name)), "wb").write(nos.decode(e))
                n += 1
            return n, out
        self.run_bg("extract", work)

    def _done_extract(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Extract failed", str(err))
            return
        self.status.set(f"Extracted {result[0]} files to {result[1]}")

    def extract_selected(self) -> None:
        items = [self.ex_entries[int(i)] for i in self.ex_tree.selection()]
        if not items:
            messagebox.showinfo("Extract", "Select one or more files first (Ctrl or Shift + click).")
            return
        self._extract(items)

    def extract_all(self) -> None:
        if self.ex_entries:
            self._extract(self.ex_entries)

    # ======================================================== GALLERY
    def _gallery(self, page: tk.Frame) -> None:
        right = self.header(page, "image", "Gallery", "Item icons, textures and pictures - view, export, replace.")
        self.button(right, "Save page as PNG…", self.gallery_save_page, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Open file…", lambda: self.gallery_open(""), "open").pack(side="right", padx=8)
        bar = tk.Frame(page, bg=BG)
        bar.pack(fill="x", padx=26)
        tk.Label(bar, text="Archive", bg=BG, fg=DIM).pack(side="left")
        self.ga_pick = ttk.Combobox(bar, state="readonly", width=24)
        self.ga_pick.bind("<<ComboboxSelected>>", lambda e: self.gallery_open(self.ga_pick.get()))
        self.ga_pick.pack(side="left", padx=8)
        tk.Label(bar, image=self.ic("search", 18), bg=BG).pack(side="left", padx=(14, 4))
        self.ga_filter = tk.StringVar()
        ttk.Entry(bar, textvariable=self.ga_filter, width=22).pack(side="left")
        self.ga_filter.trace_add("write", lambda *_: self.gallery_filter())
        tk.Label(bar, text="id or item name", bg=BG, fg=FAINT, font=(UI, 9)).pack(side="left", padx=6)
        self.ga_page_lbl = tk.Label(bar, text="", bg=BG, fg=DIM, font=(UI, 10, "bold"))
        nxt = ttk.Button(bar, text="▶", width=3, command=lambda: self.gallery_page(1), style="Ghost.TButton")
        prv = ttk.Button(bar, text="◀", width=3, command=lambda: self.gallery_page(-1), style="Ghost.TButton")
        nxt.pack(side="right")
        self.ga_page_lbl.pack(side="right", padx=8)
        prv.pack(side="right")

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=(10, 14))
        side = self.card(body, width=320)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        gbox = self.card(body)
        gbox.pack(side="left", fill="both", expand=True)
        self.ga_canvas = tk.Canvas(gbox, bg=PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(gbox, orient="vertical", command=self.ga_canvas.yview)
        self.ga_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.ga_canvas.pack(fill="both", expand=True)
        self.ga_canvas.bind("<Configure>", lambda e: self._ga_resize())
        self.ga_canvas.bind("<MouseWheel>", lambda e: self.ga_canvas.yview_scroll(-e.delta // 120, "units"))
        self.ga_canvas.bind("<Button-4>", lambda e: self.ga_canvas.yview_scroll(-2, "units"))
        self.ga_canvas.bind("<Button-5>", lambda e: self.ga_canvas.yview_scroll(2, "units"))
        self.ga_big = tk.Canvas(side, bg="#16181d", height=260, highlightthickness=0)
        self.ga_big.pack(fill="x", padx=12, pady=12)
        self.ga_info = tk.Label(side, text="Click a picture", bg=PANEL, fg=TEXT, font=(UI, 12, "bold"),
                                anchor="w", justify="left")
        self.ga_info.pack(fill="x", padx=14)
        self.ga_sub = tk.Label(side, text="", bg=PANEL, fg=DIM, font=(UI, 9), anchor="w", justify="left",
                               wraplength=290)
        self.ga_sub.pack(fill="x", padx=14, pady=(2, 10))
        btns = tk.Frame(side, bg=PANEL)
        btns.pack(side="bottom", fill="x", padx=12, pady=12)
        self.button(btns, "Save PNG…", self.gallery_save_one, "export", "Ghost.TButton").pack(
            side="left", fill="x", expand=True, padx=(0, 4))
        self.button(btns, "Replace…", self.gallery_replace, "image", "Accent.TButton").pack(
            side="left", fill="x", expand=True, padx=(4, 0))
        self.ga_used = tk.Text(side, bg=PANEL, fg=TEXT, relief="flat", height=10, font=(UI, 9),
                               highlightthickness=0, borderwidth=0, wrap="word", padx=4)
        self.ga_used.pack(fill="both", expand=True, padx=12)
        self.ga_kind, self.ga_all, self.ga_list, self.ga_pageno = 0, [], [], 0
        self.ga_thumbs: list = []
        self.ga_sel = None
        self.ga_name = ""
        self._ga_cols = 0

    def _ga_resize(self) -> None:
        cols = max(1, (self.ga_canvas.winfo_width() - 10) // self._cell()[0])
        if cols != self._ga_cols:
            self._ga_cols = cols
            self.gallery_layout()

    def refresh_gallery_list(self) -> None:
        files = [f for f in self.archives() if re.match(r"^NS(ip|tp|tpe|tpu|4Bb|tc)Data", f)]
        self.ga_pick.configure(values=files)

    def gallery_open(self, name: str) -> None:
        path = self.gpath(name) if name and not os.path.isabs(name) else name
        if not path or not os.path.isfile(path):
            path = filedialog.askopenfilename(title="Open an image archive", initialdir=self.game_dir.get() or None,
                                              filetypes=[("NosTale archive", "*.NOS"), ("All files", "*.*")])
        if not path:
            return
        self.ga_name = os.path.basename(path)
        self.ga_path = os.path.abspath(path)
        self.ga_pick.set(self.ga_name)
        self.busy(True, f"Reading {self.ga_name}…")
        self.run_bg("gallery", lambda p: self._read_any(p)[1:], path)

    def _done_gallery(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Cannot open", f"Not an image archive.\n\n{err}")
            return
        kind, entries = result
        if kind not in zlibnos.IMAGE_KINDS:
            messagebox.showinfo("No pictures", "This archive has no pictures - open it in the Explorer.")
            return
        self.ga_kind, self.ga_all = kind, entries
        if kind == 24:
            self.icon_archive = (kind, {e.id: e for e in entries})
        self.ga_filter.set("")
        self.gallery_filter()
        self.status.set(f"{self.ga_name}: {len(entries):,} pictures")

    def _icon_names(self) -> dict[str, list[str]]:
        if not self.db or "item_icons" not in self.db:
            return {}
        if getattr(self, "_icon_names_cache", None) is None:
            names_by_vnum = {r[0]: r[2] for r in self.db["items"][1] if len(r) > 2}
            out: dict[str, list[str]] = {}
            for vnum, icon in self.db["item_icons"][1]:
                if vnum in names_by_vnum:
                    out.setdefault(icon, []).append(names_by_vnum[vnum])
            self._icon_names_cache = out
        return self._icon_names_cache

    def gallery_filter(self) -> None:
        q = self.ga_filter.get().strip().lower()
        by_icon = self._icon_names() if self.ga_kind == 24 else {}
        if not q:
            self.ga_list = list(self.ga_all)
        else:
            self.ga_list = [e for e in self.ga_all if q in str(e.id) or
                            any(q in n.lower() for n in by_icon.get(str(e.id), []))]
        self.ga_pageno = 0
        self.gallery_layout()

    def gallery_page(self, step: int) -> None:
        per = self._per_page()
        last = max(0, (len(self.ga_list) - 1) // per)
        self.ga_pageno = min(last, max(0, self.ga_pageno + step))
        self.gallery_layout()

    def _per_page(self) -> int:
        cols = max(1, (self.ga_canvas.winfo_width() - 10) // self._cell()[0])
        return cols * (10 if self.ga_kind == 24 else 5)

    def _cell(self) -> tuple[int, int, int]:
        return (92, 112, 64) if self.ga_kind == 24 else (156, 176, 132)

    def gallery_layout(self) -> None:
        c = self.ga_canvas
        c.delete("all")
        self.ga_thumbs = []
        if not self.ga_list:
            c.create_text(30, 30, anchor="nw", fill=DIM, font=(UI, 11),
                          text="Pick an archive above - NSipData has the item icons." if not self.ga_all
                          else "Nothing matches the search.")
            self.ga_page_lbl.configure(text="")
            return
        cw, chh, box = self._cell()
        cols = max(1, (c.winfo_width() - 10) // cw)
        per = self._per_page()
        pages = (len(self.ga_list) - 1) // per + 1
        self.ga_page_lbl.configure(text=f"{self.ga_pageno + 1} / {pages}")
        self.status.set(f"{self.ga_name}: {len(self.ga_list):,} pictures")
        items = self.ga_list[self.ga_pageno * per:(self.ga_pageno + 1) * per]
        by_icon = self._icon_names() if self.ga_kind == 24 else {}
        rows = (len(items) - 1) // cols + 1
        c.configure(scrollregion=(0, 0, cols * cw, rows * chh + 10))
        c.yview_moveto(0)
        self._ga_job = getattr(self, "_ga_job", 0) + 1
        job = self._ga_job

        def draw(i: int = 0) -> None:
            if job != self._ga_job:
                return
            for k in range(i, min(i + 16, len(items))):
                e = items[k]
                x, y = 6 + (k % cols) * cw, 6 + (k // cols) * chh
                tag = f"t{k}"
                c.create_rectangle(x + 3, y + 3, x + cw - 3, y + chh - 3, fill="#20242c", outline="#20242c",
                                   width=2, tags=(tag, f"bg{k}"))
                try:
                    img = zlibnos.image(self.ga_kind, e.data())
                except Exception:  # noqa: BLE001
                    img = None
                if img and img[0] and img[1]:
                    p = self.photo(img[0], img[1], img[2], box)
                    self.ga_thumbs.append(p)
                    c.create_image(x + cw // 2, y + 10 + box // 2, image=p, tags=(tag,))
                c.create_text(x + cw // 2, y + chh - 28, text=f"#{e.id}", fill=ACCENT, font=(UI, 8, "bold"),
                              tags=(tag,))
                nm = by_icon.get(str(e.id))
                if nm:
                    s = nm[0] if len(nm[0]) <= 12 else nm[0][:11] + "…"
                    c.create_text(x + cw // 2, y + chh - 14, text=s, fill=DIM, font=(UI, 8), tags=(tag,))
                elif img:
                    c.create_text(x + cw // 2, y + chh - 14, text=f"{img[0]}×{img[1]}", fill=FAINT,
                                  font=(UI, 8), tags=(tag,))
                c.tag_bind(tag, "<Button-1>", lambda ev, e=e, k=k: self.gallery_select(e, k))
            if i + 16 < len(items):
                self.after(1, lambda: draw(i + 16))
        draw()

    def gallery_select(self, e, k: int) -> None:
        c = self.ga_canvas
        for item in c.find_withtag("selbox"):
            c.itemconfigure(item, outline="#20242c")
            c.dtag(item, "selbox")
        for item in c.find_withtag(f"bg{k}"):
            c.itemconfigure(item, outline=ACCENT)
            c.addtag_withtag("selbox", item)
        img = zlibnos.image(self.ga_kind, e.data())
        if not img or not img[0]:
            return
        w, h, rgba = img
        self.ga_sel = (w, h, rgba, f"{self.ga_name[:-4]}_{e.id}.png")
        self.ga_sel_entry = (e, k)
        self.ga_big.update_idletasks()
        self._draw_image(self.ga_big, w, h, rgba)
        used = self._icon_names().get(str(e.id), []) if self.ga_kind == 24 else []
        self.ga_info.configure(text=used[0] if used else f"Picture #{e.id}")
        kind = zlibnos.KINDS.get(self.ga_kind, "")
        self.ga_sub.configure(text=f"#{e.id}   ·   {w} × {h} px   ·   {kind}   ·   {human(e.size)}")
        self.ga_used.delete("1.0", "end")
        if used:
            self.ga_used.insert("end", f"Used by {len(used)} item{'s' if len(used) > 1 else ''}:\n\n")
            for n in used[:40]:
                self.ga_used.insert("end", f"•  {n}\n")
        elif self.ga_kind == 24 and not self.db:
            self.ga_used.insert("end", "Build the database to see which items use this icon.")

    def gallery_replace(self) -> None:
        sel = getattr(self, "ga_sel_entry", None)
        if not sel:
            messagebox.showinfo("Replace", "Click a picture first.")
            return
        e, k = sel
        if self.replace_picture(self.ga_path, self.ga_kind, e):
            pos = self.ga_canvas.yview()[0]
            self.gallery_layout()
            self.after(300, lambda: (self.ga_canvas.yview_moveto(pos), self.gallery_select(e, k)))

    def gallery_save_one(self) -> None:
        if not self.ga_sel:
            return
        w, h, rgba, name = self.ga_sel
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile=name,
                                            filetypes=[("PNG image", "*.png")])
        if path:
            open(path, "wb").write(zlibnos.png(w, h, rgba))
            self.status.set(f"Saved {path}")

    def gallery_save_page(self) -> None:
        if not self.ga_list:
            return
        out = filedialog.askdirectory(title="Save the pictures of this page to folder")
        if not out:
            return
        per = self._per_page()
        n = 0
        for e in self.ga_list[self.ga_pageno * per:(self.ga_pageno + 1) * per]:
            img = zlibnos.image(self.ga_kind, e.data())
            if img and img[0]:
                open(os.path.join(out, f"{self.ga_name[:-4]}_{e.id}.png"), "wb").write(zlibnos.png(*img))
                n += 1
        self.status.set(f"Saved {n} pictures to {out}")

    # ======================================================== DATABASE
    def _database(self, page: tk.Frame) -> None:
        right = self.header(page, "database", "Database",
                            "Items, monsters, drops, quests, skills, buffs and maps - linked together.")
        self.button(right, "Export tables…", self.export_db, "export").pack(side="right", padx=(8, 0))
        self.btn_build = self.button(right, "Build", self.build_db, "build", "Accent.TButton")
        self.btn_build.pack(side="right", padx=8)
        self.db_lang_box = ttk.Combobox(right, state="readonly", width=13,
                                        values=[f"{c}  {n}" for c, n in LANGS])
        self.db_lang_box.current(0)
        self.db_lang_box.pack(side="right")
        tk.Label(right, image=self.ic("globe", 18), bg=BG).pack(side="right", padx=6)

        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=(4, 14))
        cats = self.card(body, width=210)
        cats.pack(side="left", fill="y")
        cats.pack_propagate(False)
        tk.Label(cats, text="CATEGORIES", bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14,
                                                                                        pady=(12, 6))
        self.cat_rows: dict[str, tuple] = {}
        for key, _, title, icon in CATS:
            row = tk.Frame(cats, bg=PANEL, cursor="hand2")
            row.pack(fill="x", padx=6, pady=1)
            lab = tk.Label(row, text=f"  {title}", image=self.ic(icon, 24), compound="left", bg=PANEL, fg=TEXT,
                           font=(UI, 10), anchor="w", padx=8, pady=6)
            lab.pack(side="left", fill="x", expand=True)
            cnt = tk.Label(row, text="", bg=PANEL, fg=FAINT, font=(UI, 9))
            cnt.pack(side="right", padx=8)
            for w in (row, lab, cnt):
                w.bind("<Button-1>", lambda e, k=key: self.db_show(k))
            self.cat_rows[key] = (row, lab, cnt)

        det = self.card(body, width=330)
        det.pack(side="right", fill="y")
        det.pack_propagate(False)
        mid = tk.Frame(body, bg=BG)
        mid.pack(side="left", fill="both", expand=True, padx=12)
        sbar = tk.Frame(mid, bg=BG)
        sbar.pack(fill="x", pady=(0, 8))
        tk.Label(sbar, image=self.ic("search", 18), bg=BG).pack(side="left")
        self.db_filter = tk.StringVar()
        self.db_filter.trace_add("write", lambda *_: self.db_fill())
        ttk.Entry(sbar, textvariable=self.db_filter, width=34).pack(side="left", padx=8)
        self.db_count = tk.Label(sbar, text="", bg=BG, fg=DIM, font=(UI, 9))
        self.db_count.pack(side="right")
        self.db_box = tk.Frame(mid, bg=BG)
        self.db_box.pack(fill="both", expand=True)
        self.db_tree = self.tree(self.db_box, ("id", "value", "name"), (80, 80, 300))
        self.db_empty = tk.Label(self.db_box, bg=PANEL, fg=DIM, font=(UI, 11), justify="center",
                                 text="No database yet.\n\nChoose a language and press  Build  -\n"
                                      "it takes a few seconds and is remembered for next time.")
        self.db_empty.place(relx=0, rely=0, relwidth=1, relheight=1)

        top = tk.Frame(det, bg=PANEL)
        top.pack(fill="x", padx=14, pady=14)
        self.dt_icon = tk.Label(top, bg="#16181d", image=self.ic("database", 44), width=76, height=76)
        self.dt_icon.pack(side="left")
        tt = tk.Frame(top, bg=PANEL)
        tt.pack(side="left", padx=12, fill="x", expand=True)
        self.dt_title = tk.Label(tt, text="Details", bg=PANEL, fg=TEXT, font=(UI, 13, "bold"), anchor="w",
                                 justify="left", wraplength=200)
        self.dt_title.pack(fill="x")
        self.dt_cat = tk.Label(tt, text="pick a row", bg=PANEL, fg=DIM, font=(UI, 9), anchor="w")
        self.dt_cat.pack(fill="x")
        self.dt_fields = tk.Frame(det, bg=PANEL)
        self.dt_fields.pack(fill="x", padx=14)
        tk.Frame(det, bg=LINE, height=1).pack(fill="x", padx=14, pady=10)
        self.dt_rel_title = tk.Label(det, text="", bg=PANEL, fg=ACCENT, font=(UI, 10, "bold"), anchor="w")
        self.dt_rel_title.pack(fill="x", padx=14)
        rel = tk.Frame(det, bg=PANEL)
        rel.pack(fill="both", expand=True, padx=8, pady=(4, 10))
        self.dt_rel = ttk.Treeview(rel, columns=("a", "b"), show="tree", selectmode="browse")
        self.dt_rel.column("#0", width=34, stretch=False)
        self.dt_rel.column("a", width=200)
        self.dt_rel.column("b", width=70, anchor="e")
        self.dt_rel.pack(fill="both", expand=True)
        self.dt_rel.bind("<Double-1>", self._rel_jump)
        self._rel_targets: dict = {}
        self.db_cat = "items"

    def build_db(self) -> None:
        lang = self.db_lang_box.get().split()[0]
        gtd, lng = self.gpath("NSgtdData.NOS"), self.gpath(f"NSlangData_{lang.upper()}.NOS")
        missing = [p for p in (gtd, lng) if not os.path.isfile(p)]
        if missing:
            messagebox.showerror("Files not found", "Missing:\n" + "\n".join(missing) +
                                 "\n\nChoose the NostaleData folder of your client on the Home page.")
            self.show("home")
            return
        out = os.path.join(CACHE, f"tables_{lang}")
        self.btn_build.configure(state="disabled")
        self.busy(True, "Unpacking archives and building the database…")

        def work():
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:
                nos.unpack(gtd, os.path.join(tmp, "gtd"))
                nos.unpack(lng, os.path.join(tmp, "lang"))
                names.build(os.path.join(tmp, "gtd"), os.path.join(tmp, "lang"), out, lang)
            return out, lang
        self.run_bg("build", work)

    def _done_build(self, result, err) -> None:
        self.busy(False)
        self.btn_build.configure(state="normal")
        if err:
            messagebox.showerror("Build failed", str(err))
            return
        self.load_db(*result)

    def load_db(self, folder: str, lang: str) -> None:
        db = {}
        for key, file, _, _ in CATS + [("item_icons", "item_icons.txt", "", "")]:
            p = os.path.join(folder, file)
            if not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
            head = [h.split("  (")[0].split(" (")[0] for h in lines[0].lstrip("# ").split("\t")]
            db[key] = (head, [l.split("\t") for l in lines[1:] if l])
        if not db:
            return
        self.db, self.db_lang, self.db_dir = db, lang, folder
        self._icon_names_cache = None
        self.items_by = {r[0]: r for r in db.get("items", ([], []))[1]}
        self.mon_by = {r[0]: r for r in db.get("monsters", ([], []))[1]}
        self.icon_of = {r[0]: r[1] for r in db.get("item_icons", ([], []))[1]}
        self.slot_of = {r[1]: r[0] for r in db.get("looks", ([], []))[1]}
        self.drops_of, self.dropped_by = {}, {}
        for r in db.get("drops", ([], []))[1]:
            if len(r) < 3 or not r[2]:
                continue
            for d in r[2].split(";"):
                v, ch, am = (d.split(":") + ["", "", ""])[:3]
                self.drops_of.setdefault(r[0], []).append((v, ch, am))
                self.dropped_by.setdefault(v, []).append((r[0], ch, am))
        self.db_lang_box.set(next(f"{c}  {n}" for c, n in LANGS if c == lang))
        for key, (_, _, cnt) in self.cat_rows.items():
            cnt.configure(text=f"{len(db.get(key, ([], []))[1]):,}")
        self.db_empty.place_forget()
        self.db_show(self.db_cat)
        name = dict(LANGS)[lang]
        self.status.set(f"Database ready ({name}): " + ", ".join(
            f"{len(db[k][1]):,} {t.lower()}" for k, _, t, _ in CATS if k in db))
        if self.ga_kind == 24:
            self.gallery_layout()

    def db_show(self, key: str) -> None:
        self.db_cat = key
        for k, (row, lab, cnt) in self.cat_rows.items():
            sel = k == key
            bg = "#2a2618" if sel else PANEL
            for w in (row, lab, cnt):
                w.configure(bg=bg)
            lab.configure(fg=ACCENT if sel else TEXT, font=(UI, 10, "bold") if sel else (UI, 10))
        if key not in self.db:
            return
        head = self.db[key][0]
        for w in self.db_box.winfo_children():
            if w is not self.db_empty:
                w.destroy()
        widths = [80] * (len(head) - 1) + [320]
        if key == "drops":
            head, widths = ["vnum", "level", "monster", "drops"], [70, 60, 220, 120]
        self.db_tree = self.tree(self.db_box, tuple(head), tuple(widths))
        self.db_tree.bind("<<TreeviewSelect>>", lambda e: self.db_details())
        self.db_fill()

    def db_fill(self) -> None:
        if self.db_cat not in self.db:
            return
        t = self.db_tree
        t.delete(*t.get_children())
        q = self.db_filter.get().strip().lower()
        rows = self.db[self.db_cat][1]
        icon = dict((k, i) for k, _, _, i in CATS)[self.db_cat]
        n = 0
        for i, r in enumerate(rows):
            vals = r
            if self.db_cat == "drops":
                m = self.mon_by.get(r[0])
                vals = [r[0], r[1], m[2] if m else "?", f"{len(r[2].split(';')) if len(r) > 2 and r[2] else 0} items"]
            if q and not any(q in v.lower() for v in vals):
                continue
            t.insert("", "end", iid=str(i), image=self.ic(icon, 18), values=vals, tags=("odd",) if n % 2 else ())
            n += 1
            if n >= 20000:
                break
        self.db_count.configure(text=f"{n:,} of {len(rows):,}")

    def _item_photo(self, vnum: str):
        icon = self.icon_of.get(vnum)
        if icon is None:
            return None
        if self.icon_archive is None and os.path.isfile(self.gpath("NSipData.NOS")):
            try:
                kind, entries = zlibnos.read_archive(self.gpath("NSipData.NOS"))
                self.icon_archive = (kind, {e.id: e for e in entries})
            except Exception:  # noqa: BLE001
                self.icon_archive = (0, {})
        if not self.icon_archive:
            return None
        e = self.icon_archive[1].get(int(icon))
        img = zlibnos.image(24, e.data()) if e else None
        return self.photo(img[0], img[1], img[2], 64) if img and img[0] else None

    def db_details(self) -> None:
        sel = self.db_tree.selection()
        if not sel:
            return
        cat = self.db_cat
        r = self.db[cat][1][int(sel[0])]
        head = self.db[cat][0]
        for w in self.dt_fields.winfo_children():
            w.destroy()
        self.dt_rel.delete(*self.dt_rel.get_children())
        title_cat = dict((k, t) for k, _, t, _ in CATS)[cat]
        icon_name = dict((k, i) for k, _, _, i in CATS)[cat]
        photo = None
        fields: list[tuple[str, str]] = []
        rel_title, rel = "", []
        if cat in ("items", "looks"):
            vnum = r[0] if cat == "items" else r[1]
            item = self.items_by.get(vnum, [vnum, "", r[-1]])
            title = item[2]
            fields = [("Item vnum", vnum), ("Price", f"{int(item[1]):,} gold" if item[1].isdigit() else item[1])]
            slot = self.slot_of.get(vnum)
            if slot is not None:
                fields.append(("Equipment slot", f"{slot}  ({names.LOOK_SLOTS.get(slot, '')})"))
            if vnum in self.icon_of:
                fields.append(("Icon", f"#{self.icon_of[vnum]} in NSipData"))
            photo = self._item_photo(vnum)
            rel_title = "Dropped by"
            for m, ch, am in sorted(self.dropped_by.get(vnum, []), key=lambda x: -int(x[1] or 0))[:200]:
                mon = self.mon_by.get(m)
                rel.append(("monsters", f"{mon[2] if mon else '#' + m}  (lv {mon[1] if mon else '?'})",
                            f"{int(ch or 0) / 1000:g} %", ("monsters", m)))
        elif cat in ("monsters", "drops"):
            m = self.mon_by.get(r[0], [r[0], r[1], "?"])
            title = m[2]
            fields = [("Monster vnum", r[0]), ("Level", m[1])]
            rel_title = "Drops"
            for v, ch, am in sorted(self.drops_of.get(r[0], []), key=lambda x: -int(x[1] or 0)):
                it = self.items_by.get(v)
                rel.append(("items", f"{it[2] if it else '#' + v}" + (f"  ×{am}" if am not in ("", "1") else ""),
                            f"{int(ch or 0) / 1000:g} %", ("items", v)))
        else:
            title = r[-1]
            fields = list(zip(head[:-1], r[:-1]))
        self.dt_title.configure(text=title)
        self.dt_cat.configure(text=title_cat)
        if photo:
            self.dt_icon.configure(image=photo)
            self.dt_icon._img = photo
        else:
            self.dt_icon.configure(image=self.ic(icon_name, 44))
        for i, (k, v) in enumerate(fields):
            tk.Label(self.dt_fields, text=k, bg=PANEL, fg=DIM, font=(UI, 9), anchor="w").grid(
                row=i, column=0, sticky="w", pady=2)
            tk.Label(self.dt_fields, text=v, bg=PANEL, fg=TEXT, font=(MONO, 10), anchor="w").grid(
                row=i, column=1, sticky="w", padx=12, pady=2)
        self.dt_rel_title.configure(text=f"{rel_title}  ({len(rel)})" if rel_title else "")
        self._rel_targets = {}
        for ic, a, b, target in rel:
            iid = self.dt_rel.insert("", "end", image=self.ic(ic, 18), values=(a, b))
            self._rel_targets[iid] = target

    def _rel_jump(self, e=None) -> None:
        sel = self.dt_rel.selection()
        if sel and sel[0] in self._rel_targets:
            self.jump(*self._rel_targets[sel[0]])

    def jump(self, cat: str, ident: str) -> None:
        self.show("database")
        self.db_filter.set("")
        self.db_show(cat)
        col = 1 if cat == "looks" else 0
        for i, r in enumerate(self.db[cat][1]):
            if r[col] == ident:
                self.db_tree.selection_set(str(i))
                self.db_tree.see(str(i))
                break

    def export_db(self) -> None:
        if not self.db:
            messagebox.showinfo("Export", "Build the database first.")
            return
        out = filedialog.askdirectory(title="Copy the tables to folder")
        if out:
            import shutil
            for f in os.listdir(self.db_dir):
                shutil.copy2(os.path.join(self.db_dir, f), out)
            self.status.set(f"Tables copied to {out}")

    # ======================================================== SEARCH
    def _search(self, page: tk.Frame) -> None:
        self.header(page, "search", "Search", "One box for items, monsters, quests, skills, buffs and maps.")
        box = self.card(page)
        box.pack(fill="x", padx=26)
        tk.Label(box, image=self.ic("search", 24), bg=PANEL).pack(side="left", padx=(16, 8), pady=12)
        self.sq = tk.StringVar()
        self.s_entry = tk.Entry(box, textvariable=self.sq, bg=PANEL, fg=TEXT, insertbackground=ACCENT,
                                relief="flat", font=(UI, 15), highlightthickness=0)
        self.s_count = tk.Label(box, text="type at least 2 letters or a number", bg=PANEL, fg=FAINT, font=(UI, 9))
        self.s_count.pack(side="right", padx=16)
        self.s_entry.pack(side="left", fill="x", expand=True, padx=6)
        self.sq.trace_add("write", lambda *_: self._search_soon())
        self.s_chips = tk.Frame(page, bg=BG)
        self.s_chips.pack(fill="x", padx=26, pady=10)
        res = tk.Frame(page, bg=BG)
        res.pack(fill="both", expand=True, padx=26, pady=(0, 14))
        self.s_tree = self.tree(res, ("category", "id", "name", "info"), (150, 80, 380, 200))
        self.s_tree.bind("<Double-1>", self._search_open)
        self._s_after = None
        self._s_targets: dict = {}

    def _search_soon(self) -> None:
        if self._s_after:
            self.after_cancel(self._s_after)
        self._s_after = self.after(220, self.do_search)

    def do_search(self) -> None:
        t = self.s_tree
        t.delete(*t.get_children())
        for w in self.s_chips.winfo_children():
            w.destroy()
        q = self.sq.get().strip().lower()
        if not self.db:
            self.s_count.configure(text="build the database first (Database page)")
            return
        if len(q) < 2 and not q.isdigit():
            self.s_count.configure(text="type at least 2 letters or a number")
            return
        self._s_targets = {}
        total, n = 0, 0
        for key, _, title, icon in CATS:
            if key == "drops" or key not in self.db:
                continue
            found = 0
            for r in self.db[key][1]:
                ident = r[1] if key == "looks" else r[0]
                if q in r[-1].lower() or (q.isdigit() and q == ident):
                    info = ""
                    if key == "monsters":
                        info = f"level {r[1]}"
                    elif key == "items":
                        info = f"{int(r[1]):,} gold" if r[1].isdigit() else ""
                    elif key == "looks":
                        info = names.LOOK_SLOTS.get(r[0], "")
                    iid = t.insert("", "end", image=self.ic(icon, 18), values=(title, ident, r[-1], info),
                                   tags=("odd",) if n % 2 else ())
                    self._s_targets[iid] = (key, ident)
                    found += 1
                    n += 1
                    if found >= 500:
                        break
            if found:
                ch = tk.Label(self.s_chips, text=f"  {title}  {found}", image=self.ic(icon, 18), compound="left",
                              bg=PANEL, fg=TEXT, font=(UI, 9, "bold"), padx=8, pady=3)
                ch.pack(side="left", padx=(0, 6))
            total += found
        self.s_count.configure(text=f"{total:,} results  ·  double-click to open")

    def _search_open(self, e=None) -> None:
        sel = self.s_tree.selection()
        if sel and sel[0] in self._s_targets:
            self.jump(*self._s_targets[sel[0]])

    # ======================================================== SPLASH
    def _splash(self, page: tk.Frame) -> None:
        right = self.header(page, "looks", "Splash",
                            "The pictures shown while the client starts (inside EWSF.EWS) - export or replace.")
        self.button(right, "Export all…", self.splash_save, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Open EWSF.EWS…", lambda: self.splash_load(""), "open", "Accent.TButton").pack(side="right")
        self.sp_box = tk.Frame(page, bg=BG)
        self.sp_box.pack(fill="both", expand=True, padx=26, pady=(4, 14))
        self.sp_pics: list = []
        tk.Label(self.sp_box, bg=BG, fg=DIM, font=(UI, 11),
                 text="Open EWSF.EWS from your NosTale folder to see its start-up pictures.").pack(pady=40)

    def splash_load(self, path: str) -> None:
        guess = os.path.join(os.path.dirname(self.game_dir.get()), "EWSF.EWS") if self.game_dir.get() else ""
        path = path or filedialog.askopenfilename(
            title="Open EWSF.EWS", initialdir=os.path.dirname(guess) if guess else None,
            initialfile="EWSF.EWS", filetypes=[("EWSF.EWS", "*.EWS"), ("All files", "*.*")])
        if not path:
            return
        self.sp_path = os.path.abspath(path)
        if self.sp_path not in self.dirty:
            with open(path, "rb") as f:
                self.sp_data = f.read()
        self.splash_render()

    def splash_render(self) -> None:
        path = self.sp_path
        self.sp_pics = splash.find(self.sp_data)
        for w in self.sp_box.winfo_children():
            w.destroy()
        if not self.sp_pics:
            tk.Label(self.sp_box, text="No pictures found in this file.", bg=BG, fg=DIM, font=(UI, 11)).pack(pady=40)
            return
        row = tk.Frame(self.sp_box, bg=BG)
        row.pack(fill="x")
        self._sp_imgs = []
        for i, (off, ext, pic) in enumerate(self.sp_pics):
            c = self.card(row)
            c.pack(side="left", fill="both", expand=True, padx=(0 if i == 0 else 10, 0))
            dec = splash.bmp_rgba(pic) if ext == ".bmp" else None
            if dec:
                p = self.photo(dec[0], dec[1], dec[2], 330)
                self._sp_imgs.append(p)
                tk.Label(c, image=p, bg="#16181d").pack(padx=12, pady=12)
                size = f"{dec[0]} × {dec[1]} px"
            else:
                tk.Label(c, image=self.ic("image", 44), bg=PANEL).pack(pady=(40, 6))
                tk.Label(c, text="JPEG - save it to view", bg=PANEL, fg=DIM).pack(pady=(0, 30))
                size = "JPEG"
            tk.Label(c, text=f"Picture {i + 1}", bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
            tk.Label(c, text=f"{size}   ·   {ext[1:].upper()}   ·   {human(len(pic))}", bg=PANEL, fg=DIM,
                     font=(UI, 9)).pack(anchor="w", padx=14)
            hint = "same size, PNG or BMP" if ext == ".bmp" else f"a .jpg up to {human(len(pic))}"
            self.button(c, "Replace…", lambda i=i: self.splash_replace(i), "image", "Accent.TButton").pack(
                anchor="w", padx=14, pady=(8, 2))
            tk.Label(c, text=hint, bg=PANEL, fg=FAINT, font=(UI, 8)).pack(anchor="w", padx=14, pady=(0, 14))
        self.status.set(f"{len(self.sp_pics)} pictures in {path}")

    def splash_replace(self, i: int) -> None:
        off, ext, pic = self.sp_pics[i]
        ftypes = [("Pictures", "*.png *.bmp")] if ext == ".bmp" else [("JPEG", "*.jpg *.jpeg")]
        path = filedialog.askopenfilename(title=f"New picture {i + 1}", filetypes=ftypes + [("All files", "*.*")])
        if not path:
            return
        try:
            self.sp_data = splash.replace(self.sp_data, i, open(path, "rb").read())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot replace", str(e))
            return
        self.mark_dirty(self.sp_path, f"splash picture {i + 1}")
        self.splash_render()

    def splash_save(self) -> None:
        if not self.sp_pics:
            return
        out = filedialog.askdirectory(title="Save the splash pictures to folder")
        if out:
            for i, (_, ext, pic) in enumerate(self.sp_pics, 1):
                open(os.path.join(out, f"splash_{i}{ext}"), "wb").write(pic)
            self.status.set(f"Saved {len(self.sp_pics)} pictures to {out}")

    # ======================================================== ABOUT
    def _about(self, page: tk.Frame) -> None:
        self.header(page, "info", "About", f"NosTale File Tools {__version__} by RG.LAB - free and open source.")
        wrap = tk.Frame(page, bg=BG)
        wrap.pack(fill="both", expand=True, padx=26)
        c = self.card(wrap)
        c.pack(fill="x")
        tk.Label(c, image=self.ic("app", 128), bg=PANEL).pack(side="left", padx=20, pady=18)
        t = tk.Frame(c, bg=PANEL)
        t.pack(side="left", fill="x", expand=True)
        tk.Label(t, text="One tool for the NosTale client files", bg=PANEL, fg=TEXT, font=(UI, 15, "bold")).pack(
            anchor="w")
        tk.Label(t, bg=PANEL, fg=DIM, font=(UI, 10), justify="left", anchor="w", text=(
            "Text archives, item icons, textures, map cells, start-up pictures and a linked database of\n"
            "items, monsters, drops, quests and skills. Pure Python, nothing to install.\n\n"
            "No game files are included. NosTale is a trademark of Gameforge 4D GmbH / Entwell Co., Ltd.;\n"
            "this project is not affiliated with them.")).pack(anchor="w", pady=6)
        links = tk.Frame(t, bg=PANEL)
        links.pack(anchor="w", pady=(4, 0))
        self.button(links, "GitHub", lambda: webbrowser.open("https://github.com/Radivv/nostale-file-tools"),
                    "archive", "Ghost.TButton").pack(side="left", padx=(0, 6))
        self.button(links, "Releases", lambda: webbrowser.open(
            "https://github.com/Radivv/nostale-file-tools/releases"), "export", "Ghost.TButton").pack(side="left")
        tk.Label(wrap, text="Built on the work of", bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(anchor="w",
                                                                                              pady=(18, 8))
        grid = tk.Frame(wrap, bg=BG)
        grid.pack(fill="x")
        credits = [
            ("OnexExplorer", "Pumba98 & OnexTale", "Compressed archives and image formats - ported", "Boost 1.0",
             "https://github.com/OnexTale/OnexExplorer", "image"),
            ("NosSplash", "morsisko", "Start-up pictures in EWSF.EWS - ported", "MIT",
             "https://github.com/morsisko/NosSplash", "looks"),
            ("NosSmooth", "Rutherther", "Reference for item and monster fields", "MIT",
             "https://github.com/Rutherther/NosSmooth", "database"),
            ("taletool", "imxeno", "Most complete format list - linked, no code used", "AGPL-3.0",
             "https://github.com/imxeno/taletool", "info"),
        ]
        for i, (n, a, what, lic, url, icon) in enumerate(credits):
            cc = self.card(grid, cursor="hand2")
            cc.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            grid.columnconfigure(i, weight=1, uniform="c")
            top = tk.Frame(cc, bg=PANEL)
            top.pack(fill="x", padx=14, pady=(14, 4))
            tk.Label(top, image=self.ic(icon, 24), bg=PANEL).pack(side="left")
            self.chip(top, lic, GREEN if lic != "AGPL-3.0" else DIM).pack(side="right")
            tk.Label(cc, text=n, bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
            tk.Label(cc, text=a, bg=PANEL, fg=ACCENT, font=(UI, 9)).pack(anchor="w", padx=14)
            tk.Label(cc, text=what, bg=PANEL, fg=DIM, font=(UI, 9), wraplength=190, justify="left").pack(
                anchor="w", padx=14, pady=(4, 14))
            for w in [cc, top] + list(cc.winfo_children()):
                w.bind("<Button-1>", lambda e, u=url: webbrowser.open(u))


def main() -> int:
    app = App()
    arg = sys.argv[-1] if len(sys.argv) > 1 else ""
    if arg.lower().endswith(".nos") and os.path.isfile(arg):
        app.show("explorer")
        app.open_archive(arg)
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
