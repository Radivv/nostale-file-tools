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

from . import __version__, client, gamedata, icons, maps, names, nos, splash, zlibnos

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
    ("Maps", "maps", "Objects, light, fog, walkable cells", r"^NS(tc|tg|tge|grd|tk|ts|tu)Data", "map"),
    ("Sprites & animation", "monsters", "Monster, NPC and player sprites", r"^NS(mp|pp|mc|pc|pm|mn|pn)Data", "list"),
    ("Effects", "skills", "Skill and spell effects", r"^NS(eff|ed|em|es)Data", "list"),
]
SUPPORT = {"text": ("Full support", GREEN), "image": ("View & export PNG", GREEN),
           "map": ("Map editor", GREEN), "list": ("List & extract", BLUE)}

ITEM_FIELDS = [
    ("type", "Type", ""), ("slot", "Slot", ""), ("classes", "Class", ""), ("attack_type", "Made for", ""),
    ("level", "Level", ""), ("job_level", "Job level", ""), ("sex", "Gender", ""),
    ("_", "Stats", ""), ("damage_min", "Damage min", ""), ("damage_max", "Damage max", ""),
    ("hit_rate", "Hit rate", ""), ("critical_luck", "Critical chance", "{} %"), ("critical_rate", "Critical", "{} %"),
    ("close_defence", "Melee defence", ""), ("distance_defence", "Ranged defence", ""),
    ("magic_defence", "Magic defence", ""), ("dodge", "Dodge", ""), ("hp", "HP", ""), ("mp", "MP", ""),
    ("element", "Element", ""), ("element_rate", "Element rate", ""), ("fire_resistance", "Fire resist.", ""),
    ("water_resistance", "Water resist.", ""), ("light_resistance", "Light resist.", ""),
    ("dark_resistance", "Dark resist.", ""), ("basic_upgrade", "Upgrade", "+{}"), ("speed", "Speed", ""),
    ("effect", "Effect", ""), ("effect_value", "Effect value", ""),
    ("_", "Rules", ""), ("tradable", "Tradable", ""), ("droppable", "Droppable", ""), ("heroic", "Heroic", ""),
    ("binds", "Binds on use", ""), ("bcards", "Buff cards", "")]
MONSTER_FIELDS = [
    ("level", "Level", ""), ("race", "Race", ""), ("element", "Element", ""), ("boss", "Boss", ""),
    ("hp", "HP", "{:,}"), ("mp", "MP", "{:,}"), ("xp", "XP", "{:,}"), ("job_xp", "Job XP", "{:,}"),
    ("_", "Attack", ""), ("attack_type", "Type", ""), ("damage_min", "Damage min", ""),
    ("damage_max", "Damage max", ""), ("hit_rate", "Hit rate", ""), ("attack_range", "Range", "{} cells"),
    ("critical_chance", "Critical chance", "{} %"),
    ("_", "Defence", ""), ("close_defence", "Melee", ""), ("distance_defence", "Ranged", ""),
    ("magic_defence", "Magic", ""), ("dodge", "Dodge", ""), ("fire_resistance", "Fire resist.", ""),
    ("water_resistance", "Water resist.", ""), ("light_resistance", "Light resist.", ""),
    ("dark_resistance", "Dark resist.", ""),
    ("_", "Behaviour", ""), ("aggressive", "Attacks first", ""), ("notice_range", "Notices you at", "{} cells"),
    ("speed", "Speed", ""), ("respawn_seconds", "Respawn", "{} s")]
SKILL_FIELDS = [
    ("level", "Level", ""), ("element", "Element", ""), ("mp_cost", "MP cost", ""), ("cp_cost", "CP cost", ""),
    ("price", "Price", "{:,} gold"), ("range", "Range", "{} cells"), ("area", "Area", "{} cells"),
    ("cast_time_seconds", "Cast time", "{} s"), ("cooldown_seconds", "Cooldown", "{} s"),
    ("upgrade_of", "Upgrades skill", "#{}"), ("item_needed", "Needs item", "#{}")]
BUFF_FIELDS = [
    ("buff_type", "Kind", ""), ("level", "Level", ""), ("duration_seconds", "Lasts", "{} s"),
    ("delay_seconds", "Starts after", "{} s"), ("then_buff", "Then buff", "#{}"),
    ("then_buff_chance", "… with chance", "{} %"), ("bcards", "Effects (raw)", "")]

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
        self.raw_files: dict[str, bytes] = {}

        self.pages: dict[str, tk.Frame] = {}
        self.pages_box = tk.Frame(self.main, bg=BG)
        self.pages_box.pack(fill="both", expand=True)
        self.nav: dict[str, tuple[tk.Frame, tk.Label, tk.Frame]] = {}
        self._sidebar()
        for key, build in (("home", self._home), ("explorer", self._explorer), ("gallery", self._gallery),
                           ("maps", self._maps), ("database", self._database), ("search", self._search), ("splash", self._splash),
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
        s.configure("Small.TButton", background=FIELD, foreground=TEXT, padding=(6, 5))
        s.map("Small.TButton", background=[("active", LINE)])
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
                                 ("gallery", "Gallery", "image"), ("maps", "Maps", "maps"),
                                 ("database", "Database", "database"),
                                 ("search", "Search", "search"), ("splash", "Client", "looks"),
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
        if key == "maps" and not self.mp_entries_stu and os.path.isfile(self.gpath("NStuData.NOS")):
            self.maps_load()
        if key == "splash" and not self.gm_path:
            guess = os.path.join(os.path.dirname(self.game_dir.get()), "NostaleClientX.exe")
            if self.game_dir.get() and os.path.isfile(guess):
                self.gm_load(guess)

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
                target = "gallery" if support == "image" else "explorer"
                if title == "Maps":
                    target = "maps"

                def go(e=None, f=first, t=target):
                    self.show(t)
                    if t == "gallery":
                        self.gallery_open(f)
                    elif t == "maps":
                        pass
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
        if path in self.raw_files:
            with open(tmp, "wb") as f:
                f.write(self.raw_files[path])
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
            self.raw_files.pop(path, None)
            del self.dirty[path]
        self.update_dirty_bar()
        if self.ex_path:
            self.open_archive(self.ex_path)
        if getattr(self, "ga_path", ""):
            self.gallery_open(self.ga_path)
        if getattr(self, "sp_path", ""):
            self.splash_load(self.sp_path)
        if getattr(self, "gm_path", ""):
            self.gm_load(self.gm_path)
        if self.mp_entries_stu:
            mid = self.mp_id
            self.mp_scene, self.mp_undo = None, []
            self.maps_load()
            if mid is not None:
                self.after(1500, lambda: self.map_open(mid))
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

    # ======================================================== MAPS
    def _maps(self, page: tk.Frame) -> None:
        right = self.header(page, "maps", "Maps",
                            "Map objects, light, fog, camera and walkable cells - view and edit.")
        self.button(right, "Undo", self.map_undo, None, "Ghost.TButton").pack(side="right", padx=(8, 0))
        self.button(right, "Load maps", self.maps_load, "open", "Accent.TButton").pack(side="right")
        body = tk.Frame(page, bg=BG)
        body.pack(fill="both", expand=True, padx=26, pady=(0, 14))

        left = self.card(body, width=220)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        sb = tk.Frame(left, bg=PANEL)
        sb.pack(fill="x", padx=10, pady=10)
        tk.Label(sb, image=self.ic("search", 18), bg=PANEL).pack(side="left")
        self.mp_filter = tk.StringVar()
        self.mp_filter.trace_add("write", lambda *_: self.maps_fill())
        ttk.Entry(sb, textvariable=self.mp_filter).pack(side="left", fill="x", expand=True, padx=6)
        lb = tk.Frame(left, bg=PANEL)
        lb.pack(fill="both", expand=True, padx=4, pady=(0, 6))
        self.mp_list = ttk.Treeview(lb, columns=("id", "name"), show="headings", selectmode="browse")
        self.mp_list.heading("id", text="id")
        self.mp_list.heading("name", text="map")
        self.mp_list.column("id", width=46, stretch=False)
        self.mp_list.column("name", width=140)
        bar = ttk.Scrollbar(lb, orient="vertical", command=self.mp_list.yview)
        self.mp_list.configure(yscrollcommand=bar.set)
        self.mp_list.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.mp_list.tag_configure("odd", background="#1f232b")
        self.mp_list.bind("<<TreeviewSelect>>", lambda e: self.map_open())

        side = self.card(body, width=350)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        mid = tk.Frame(body, bg=BG)
        mid.pack(side="left", fill="both", expand=True, padx=12)

        tools = tk.Frame(mid, bg=BG)
        tools.pack(fill="x", pady=(0, 8))
        self.mp_mode = tk.StringVar(value="objects")
        self.mp_btn_obj = self.button(tools, "Objects", lambda: self.map_mode("objects"), "model")
        self.mp_btn_obj.pack(side="left")
        self.mp_btn_cell = self.button(tools, "Walkable cells", lambda: self.map_mode("cells"), "maps")
        self.mp_btn_cell.pack(side="left", padx=6)
        self.button(tools, "Fit", self.map_fit, None, "Small.TButton").pack(side="left", padx=6)
        self.mp_brushbox = tk.Frame(tools, bg=BG)
        tk.Label(self.mp_brushbox, text="Brush", bg=BG, fg=DIM).pack(side="left", padx=(8, 4))
        self.mp_brush = ttk.Combobox(self.mp_brushbox, state="readonly", width=16,
                                     values=["Block", "Walkable", "Safe zone (no aggro)", "Remove safe zone",
                                             "Path test"])
        self.mp_brush.current(0)
        self.mp_brush.pack(side="left")
        tk.Label(self.mp_brushbox, text="Size", bg=BG, fg=DIM).pack(side="left", padx=(10, 4))
        self.mp_bsize = tk.Spinbox(self.mp_brushbox, from_=0, to=8, width=3, bg=FIELD, fg=TEXT,
                                   buttonbackground=FIELD, relief="flat", insertbackground=TEXT)
        self.mp_bsize.delete(0, "end")
        self.mp_bsize.insert(0, "1")
        self.mp_bsize.pack(side="left")
        self.mp_legend = tk.Frame(tools, bg=BG)
        self.mp_legend.pack(side="right")

        cbox = self.card(mid)
        cbox.pack(fill="both", expand=True)
        self.mp_canvas = tk.Canvas(cbox, bg="#101216", highlightthickness=0, cursor="crosshair")
        self.mp_canvas.pack(fill="both", expand=True)
        c = self.mp_canvas
        c.bind("<ButtonPress-1>", self._map_down)
        c.bind("<B1-Motion>", self._map_drag)
        c.bind("<ButtonRelease-1>", self._map_up)
        for b in ("<ButtonPress-2>", "<ButtonPress-3>"):
            c.bind(b, lambda e: setattr(self, "_mp_pan", (e.x, e.y)))
        for b in ("<B2-Motion>", "<B3-Motion>"):
            c.bind(b, self._map_pan)
        c.bind("<MouseWheel>", lambda e: self._map_zoom(e, 1 if e.delta > 0 else -1))
        c.bind("<Button-4>", lambda e: self._map_zoom(e, 1))
        c.bind("<Button-5>", lambda e: self._map_zoom(e, -1))
        c.bind("<Configure>", lambda e: self.map_draw())
        self.bind_all("<Control-z>", lambda e: self.map_undo() if self.current == "maps" else None)
        self.mp_hint = tk.Label(mid, text="", bg=BG, fg=FAINT, font=(UI, 9), anchor="w")
        self.mp_hint.pack(fill="x", pady=(6, 0))

        # side panel: map + scene
        self.mp_title = tk.Label(side, text="No map", bg=PANEL, fg=TEXT, font=(UI, 13, "bold"), anchor="w",
                                 wraplength=320, justify="left")
        self.mp_title.pack(fill="x", padx=14, pady=(14, 0))
        self.mp_info = tk.Label(side, text="Load the maps, then pick one on the left.", bg=PANEL, fg=DIM,
                                font=(UI, 9), anchor="w", justify="left", wraplength=320)
        self.mp_info.pack(fill="x", padx=14, pady=(2, 8))
        tk.Label(side, text="SCENE", bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14)
        sc = tk.Frame(side, bg=PANEL)
        sc.pack(fill="x", padx=14, pady=4)
        self.mp_sw = {}
        for i, (key, label) in enumerate((("ambient", "Shadow"), ("diffuse", "Sun"),
                                          ("fog_color", "Fog"))):
            tk.Label(sc, text=label, bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=0, column=i * 2, sticky="w", pady=2)
            sw = tk.Label(sc, text="    ", bg="#000000", relief="flat", cursor="hand2",
                          highlightthickness=1, highlightbackground=LINE)
            sw.grid(row=0, column=i * 2 + 1, sticky="w", padx=(4, 10))
            sw.bind("<Button-1>", lambda e, k=key: self.map_pick_color(k))
            self.mp_sw[key] = sw
        self.mp_vars = {}
        for i, (key, label, lo, hi) in enumerate((("fog_start", "Fog start", 0, 255), ("fog_end", "Fog end", 0, 255),
                                                  ("pitch", "Tilt °", -90, 90),
                                                  ("yaw", "Turn °", -180, 180)), start=3):
            r, col = 3 + (i - 3) // 2, ((i - 3) % 2) * 2
            tk.Label(sc, text=label, bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=r, column=col, sticky="w", pady=2)
            v = tk.StringVar()
            tk.Spinbox(sc, from_=lo, to=hi, textvariable=v, width=4, bg=FIELD, fg=TEXT, buttonbackground=FIELD,
                       relief="flat", insertbackground=TEXT).grid(row=r, column=col + 1, sticky="w", padx=(4, 10),
                                                                  pady=2)
            self.mp_vars[key] = v
        self.button(side, "Apply scene", self.map_apply_scene, "ok", "Ghost.TButton").pack(anchor="w", padx=14,
                                                                                           pady=(4, 8))
        tk.Frame(side, bg=LINE, height=1).pack(fill="x", padx=14, pady=4)
        tk.Label(side, text="SELECTED OBJECT", bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14)
        self.mp_obj = tk.Label(side, text="click an object on the map", bg=PANEL, fg=DIM, font=(UI, 9),
                               anchor="w", justify="left")
        self.mp_obj.pack(fill="x", padx=14, pady=(2, 4))
        of = tk.Frame(side, bg=PANEL)
        of.pack(fill="x", padx=14)
        self.mp_ov = {}
        for i, key in enumerate(("x", "y", "z")):
            tk.Label(of, text=key if key != "y" else "y↑", bg=PANEL, fg=DIM, font=(UI, 9)).grid(
                row=0, column=i * 2, sticky="w")
            v = tk.StringVar()
            ttk.Entry(of, textvariable=v, width=6).grid(row=0, column=i * 2 + 1, sticky="w", padx=(2, 6))
            self.mp_ov[key] = v
        tk.Label(of, text="size", bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=1, column=0, sticky="w", pady=4)
        self.mp_ov["scale"] = tk.StringVar()
        ttk.Entry(of, textvariable=self.mp_ov["scale"], width=6).grid(row=1, column=1, sticky="w", padx=(2, 6))
        tk.Label(of, text="colour", bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=1, column=2, columnspan=2, sticky="e")
        self.mp_ocol = tk.Label(of, text="      ", bg="#000000", cursor="hand2", highlightthickness=1,
                                highlightbackground=LINE)
        self.mp_ocol.grid(row=1, column=4, sticky="w", padx=4)
        self.mp_ocol.bind("<Button-1>", lambda e: self.map_obj_color())
        r1 = tk.Frame(side, bg=PANEL)
        r1.pack(fill="x", padx=14, pady=(4, 2))
        self.button(r1, "Apply", self.map_apply_obj, None, "Accent.TButton").pack(side="left")
        self.button(r1, "⟲15°", lambda: self.map_rotate(-15), None, "Small.TButton").pack(side="left", padx=(6, 2))
        self.button(r1, "⟳15°", lambda: self.map_rotate(15), None, "Small.TButton").pack(side="left")
        r2 = tk.Frame(side, bg=PANEL)
        r2.pack(fill="x", padx=14, pady=(4, 10))
        self.button(r2, "Duplicate", self.map_duplicate, "export", "Ghost.TButton").pack(side="left")
        self.button(r2, "Delete", self.map_delete, "warn", "Ghost.TButton").pack(side="left", padx=6)

        self.mp_entries_stu: dict = {}
        self.mp_entries_tc: dict = {}
        self.mp_scene = None
        self.mp_cells = None
        self.mp_id = None
        self.mp_sel = None          # (node, siblings, chain)
        self.mp_view = [0.0, 0.0, 4.0]   # offset x, offset y, pixels per unit
        self.mp_cell_zoom = 3
        self.mp_cell_off = [10, 10]
        self.mp_undo: list = []
        self.mp_items: dict = {}
        self._mp_drag = None
        self.map_mode("objects")

    # ---- loading
    def maps_load(self) -> None:
        stu, tc = self.gpath("NStuData.NOS"), self.gpath("NStcData.NOS")
        if not os.path.isfile(stu):
            messagebox.showerror("Not found", f"{stu} not found.\n\nChoose the NostaleData folder on the Home page.")
            return
        self.busy(True, "Reading the maps…")

        def work():
            a = self._read_any(stu)
            b = self._read_any(tc) if os.path.isfile(tc) else (tc, 0, [])
            return a, b
        self.run_bg("maps", work)

    def _done_maps(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Cannot read the maps", str(err))
            return
        (self.mp_stu_path, _, stu), (self.mp_tc_path, _, tc) = result
        self.mp_entries_stu = {e.id: e for e in stu}
        self.mp_entries_tc = {e.id: e for e in tc}
        self.maps_fill()
        self.status.set(f"{len(stu)} maps · pick one on the left")

    def _map_name(self, mid: int) -> str:
        for r in self.db.get("maps", ([], []))[1] if self.db else []:
            try:
                if int(r[0]) <= mid <= int(r[1]):
                    return r[2]
            except ValueError:
                pass
        return ""

    def maps_fill(self) -> None:
        t = self.mp_list
        t.delete(*t.get_children())
        q = self.mp_filter.get().strip().lower()
        n = 0
        for mid in sorted(self.mp_entries_stu):
            name = self._map_name(mid) or "-"
            if q and q not in name.lower() and q != str(mid):
                continue
            t.insert("", "end", iid=str(mid), values=(mid, name), tags=("odd",) if n % 2 else ())
            n += 1

    def map_open(self, mid: int | None = None) -> None:
        if mid is None:
            sel = self.mp_list.selection()
            if not sel:
                return
            mid = int(sel[0])
        try:
            self.mp_scene = maps.Scene(self.mp_entries_stu[mid].data())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot read this map", str(e))
            return
        tce = self.mp_entries_tc.get(mid)
        self.mp_cells = maps.Cells(tce.data()) if tce else None
        self.mp_id, self.mp_sel = mid, None
        objs = self.mp_scene.objects()
        name = self._map_name(mid)
        self.mp_title.configure(text=f"{name or 'Map'}  #{mid}")
        cells = f"{self.mp_cells.w} × {self.mp_cells.h} cells" if self.mp_cells else "no cell grid"
        self.mp_info.configure(text=f"{len(objs):,} objects · {len(self.mp_scene.keys)} models · {cells}")
        self._map_scene_to_panel()
        self._map_obj_to_panel()
        self.map_fit()

    # ---- view
    def map_mode(self, mode: str) -> None:
        self.mp_mode.set(mode)
        on, off = (self.mp_btn_obj, self.mp_btn_cell) if mode == "objects" else (self.mp_btn_cell, self.mp_btn_obj)
        on.configure(style="Accent.TButton")
        off.configure(style="TButton")
        for w in self.mp_legend.winfo_children():
            w.destroy()
        if mode == "cells":
            self.mp_brushbox.pack(side="left", padx=8)
            items = (("walkable", "#ded6be"), ("blocked", "#343842"), ("safe zone", "#96d6a0"))
            self.mp_hint.configure(text="Left drag: paint · right drag: pan · wheel: zoom · Ctrl+Z: undo")
        else:
            self.mp_brushbox.pack_forget()
            items = (("static", "#6b7fa8"), ("animated", "#5fa86b"), ("effect", "#b07fd0"))
            self.mp_hint.configure(text="Click: select · drag: move · right drag: pan · wheel: zoom · Ctrl+Z: undo")
        for t, col in items:
            tk.Label(self.mp_legend, text="■", fg=col, bg=BG, font=(UI, 12)).pack(side="left")
            tk.Label(self.mp_legend, text=t, fg=DIM, bg=BG, font=(UI, 9)).pack(side="left", padx=(0, 10))
        self.map_draw()

    def map_fit(self) -> None:
        c = self.mp_canvas
        cw, ch = max(c.winfo_width(), 300), max(c.winfo_height(), 300)
        if self.mp_scene:
            xs, zs = [], []
            for n, _, _ in self.mp_scene.objects():
                xs.append(n.pos[0])
                zs.append(n.pos[2])
            if xs:
                xs.sort()
                zs.sort()
                k = len(xs)
                x0, x1 = xs[int(k * 0.01)], xs[int(k * 0.99) - 1 if k > 1 else 0]
                z0, z1 = zs[int(k * 0.01)], zs[int(k * 0.99) - 1 if k > 1 else 0]
                s = min((cw - 40) / max(x1 - x0, 1), (ch - 40) / max(z1 - z0, 1))
                self.mp_view = [cw / 2 - (x0 + x1) / 2 * s, ch / 2 + (z0 + z1) / 2 * s, s]
        if self.mp_cells:
            z = max(1, min(12, min((cw - 20) // self.mp_cells.w, (ch - 20) // self.mp_cells.h)))
            self.mp_cell_zoom = z
            self.mp_cell_off = [(cw - self.mp_cells.w * z) // 2, (ch - self.mp_cells.h * z) // 2]
        self.map_draw()

    def _w2s(self, x: float, z: float) -> tuple[float, float]:
        ox, oy, s = self.mp_view
        return ox + x * s, oy - z * s

    def _s2w(self, sx: float, sy: float) -> tuple[float, float]:
        ox, oy, s = self.mp_view
        return (sx - ox) / s, (oy - sy) / s

    def map_draw(self) -> None:
        c = self.mp_canvas
        c.delete("all")
        self.mp_items = {}
        if not self.mp_scene:
            c.create_text(30, 30, anchor="nw", fill=DIM, font=(UI, 11),
                          text="Press  Load maps , then choose a map from the list.")
            return
        if self.mp_mode.get() == "cells":
            self._map_draw_cells()
            return
        cols = {1: ("#4f5f80", "#6b7fa8"), 2: ("#3f7a4b", "#5fa86b"), 3: ("#7a4f96", "#b07fd0")}
        objs = self.mp_scene.objects()
        b = self.mp_scene.scene_bounds
        x0, y0 = self._w2s(b[0], b[5])
        x1, y1 = self._w2s(b[3], b[2])
        c.create_rectangle(x0, y0, x1, y1, outline="#2a2f38", dash=(4, 4))
        area_all = max((b[3] - b[0]) * (b[5] - b[2]), 1)
        objs.sort(key=lambda t: -(t[0].bounds[3] - t[0].bounds[0]) * (t[0].bounds[5] - t[0].bounds[2]))
        for n, sib, chain in objs:
            mn = n.bounds
            ax, ay = self._w2s(mn[0], mn[5])
            bx, by = self._w2s(mn[3], mn[2])
            fill, line = cols.get(n.kind, ("#555", "#777"))
            if (bx - ax) * (by - ay) > 1600 or (mn[3] - mn[0]) * (mn[5] - mn[2]) > area_all * 0.02:
                it = c.create_rectangle(ax, ay, bx, by, outline="#2a303b", fill="")
            else:
                if bx - ax < 3:
                    px, py = self._w2s(n.pos[0], n.pos[2])
                    ax, ay, bx, by = px - 1.5, py - 1.5, px + 1.5, py + 1.5
                it = c.create_rectangle(ax, ay, bx, by, outline=line, fill=fill)
            self.mp_items[it] = (n, sib, chain)
        self._map_mark_sel()

    def _map_mark_sel(self) -> None:
        c = self.mp_canvas
        c.delete("sel")
        if not self.mp_sel:
            return
        n = self.mp_sel[0]
        mn = n.bounds
        ax, ay = self._w2s(mn[0], mn[5])
        bx, by = self._w2s(mn[3], mn[2])
        c.create_rectangle(ax - 2, ay - 2, bx + 2, by + 2, outline=ACCENT, width=2, tags="sel")
        px, py = self._w2s(n.pos[0], n.pos[2])
        c.create_oval(px - 4, py - 4, px + 4, py + 4, fill=ACCENT, outline="", tags="sel")

    def _map_draw_cells(self) -> None:
        c = self.mp_canvas
        if not self.mp_cells:
            c.create_text(30, 30, anchor="nw", fill=DIM, font=(UI, 11), text="This map has no cell grid.")
            return
        cl = self.mp_cells
        p = tk.PhotoImage(data=base64.b64encode(zlibnos.png(cl.w, cl.h, cl.rgba())).decode())
        if self.mp_cell_zoom > 1:
            p = p.zoom(self.mp_cell_zoom)
        self._mp_cell_img = p
        c.create_image(self.mp_cell_off[0], self.mp_cell_off[1], anchor="nw", image=p, tags="cells")

    def _map_zoom(self, e, step: int) -> None:
        if self.mp_mode.get() == "cells":
            if not self.mp_cells:
                return
            z0 = self.mp_cell_zoom
            z1 = max(1, min(16, z0 + step))
            if z1 == z0:
                return
            cx, cy = (e.x - self.mp_cell_off[0]) / z0, (e.y - self.mp_cell_off[1]) / z0
            self.mp_cell_zoom = z1
            self.mp_cell_off = [e.x - cx * z1, e.y - cy * z1]
        else:
            k = 1.25 if step > 0 else 0.8
            wx, wz = self._s2w(e.x, e.y)
            s = max(0.3, min(200, self.mp_view[2] * k))
            self.mp_view = [e.x - wx * s, e.y + wz * s, s]
        self.map_draw()

    def _map_pan(self, e) -> None:
        x0, y0 = getattr(self, "_mp_pan", (e.x, e.y))
        dx, dy = e.x - x0, e.y - y0
        self._mp_pan = (e.x, e.y)
        if self.mp_mode.get() == "cells":
            self.mp_cell_off = [self.mp_cell_off[0] + dx, self.mp_cell_off[1] + dy]
        else:
            self.mp_view[0] += dx
            self.mp_view[1] += dy
        self.mp_canvas.move("all", dx, dy)

    # ---- mouse: select, drag, paint
    def _map_cell_at(self, e) -> tuple[int, int]:
        z = self.mp_cell_zoom
        return int((e.x - self.mp_cell_off[0]) // z), int((e.y - self.mp_cell_off[1]) // z)

    def _map_down(self, e) -> None:
        if not self.mp_scene:
            return
        if self.mp_mode.get() == "cells":
            if self.mp_cells and self.mp_brush.get() == "Path test":
                self._map_path_click(e)
                return
            if self.mp_cells:
                self._map_push_undo()
                self._mp_painted = 0
                self._map_paint(e)
            return
        hits = [i for i in self.mp_canvas.find_overlapping(e.x - 2, e.y - 2, e.x + 2, e.y + 2) if i in self.mp_items]
        if not hits:
            self.mp_sel = None
            self._map_mark_sel()
            self._map_obj_to_panel()
            return

        def area(i):
            x0, y0, x1, y1 = self.mp_canvas.coords(i)
            return (x1 - x0) * (y1 - y0)
        best = min(hits, key=area)
        self.mp_sel = self.mp_items[best]
        self._mp_drag = (e.x, e.y, e.x, e.y, best)
        self._map_mark_sel()
        self._map_obj_to_panel()

    def _map_path_click(self, e) -> None:
        x, y = self._map_cell_at(e)
        cl = self.mp_cells
        if not (0 <= x < cl.w and 0 <= y < cl.h):
            return
        if cl.cells[y * cl.w + x] & maps.BLOCKED:
            self.status.set("Path test: that cell is blocked - click a light (walkable) cell.")
            return
        pts = getattr(self, "_mp_path_pts", [])
        pts = [(x, y)] if len(pts) != 1 else pts + [(x, y)]
        self._mp_path_pts = pts
        c, z = self.mp_canvas, self.mp_cell_zoom
        c.delete("path")
        ox, oy = self.mp_cell_off
        for px, py in pts:
            c.create_oval(ox + px * z - 4, oy + py * z - 4, ox + px * z + z + 4, oy + py * z + z + 4,
                          outline=ACCENT, width=2, tags="path")
        if len(pts) < 2:
            self.status.set("Path test: now click the end point.")
            return
        path = maps.find_path(cl, pts[0], pts[1])
        if not path:
            self.status.set("Path test: there is no way between these two points.")
            return
        flat = []
        for px, py in path:
            flat += [ox + px * z + z / 2, oy + py * z + z / 2]
        c.create_line(*flat, fill="#ff5a5a", width=max(2, z // 2), tags="path")
        steps = len(path) - 1
        self.status.set(f"Path test: {steps} steps between ({pts[0][0]}, {pts[0][1]}) and ({pts[1][0]}, {pts[1][1]}).")

    def _map_drag(self, e) -> None:
        if self.mp_mode.get() == "cells" and self.mp_brush.get() == "Path test":
            return
        if self.mp_mode.get() == "cells":
            if self.mp_cells:
                self._map_paint(e)
            return
        if not self._mp_drag:
            return
        sx, sy, lx, ly, item = self._mp_drag
        self.mp_canvas.move(item, e.x - lx, e.y - ly)
        self.mp_canvas.move("sel", e.x - lx, e.y - ly)
        self._mp_drag = (sx, sy, e.x, e.y, item)

    def _map_up(self, e) -> None:
        if self.mp_mode.get() == "cells" and self.mp_brush.get() == "Path test":
            return
        if self.mp_mode.get() == "cells":
            if self.mp_cells and getattr(self, "_mp_painted", 0):
                self._map_commit_cells()
            return
        if not self._mp_drag or not self.mp_sel:
            self._mp_drag = None
            return
        sx, sy, _, _, _ = self._mp_drag
        self._mp_drag = None
        if abs(e.x - sx) + abs(e.y - sy) < 3:
            return
        s = self.mp_view[2]
        n, sib, chain = self.mp_sel
        self._map_push_undo()
        self.mp_scene.move(n, chain, (e.x - sx) / s, 0, -(e.y - sy) / s)
        self._map_commit(f"moved an object")
        self._map_obj_to_panel()

    def _map_paint(self, e) -> None:
        x, y = self._map_cell_at(e)
        mode = {"Block": "block", "Walkable": "walk", "Safe zone (no aggro)": "safe",
                "Remove safe zone": "unsafe"}[self.mp_brush.get()]
        try:
            r = int(self.mp_bsize.get())
        except ValueError:
            r = 1
        if self.mp_cells.paint(x, y, r, mode):
            self._mp_painted += 1
            now = self.tk.call("clock", "milliseconds")
            if now - getattr(self, "_mp_last_draw", 0) > 60:
                self._mp_last_draw = now
                self.mp_canvas.delete("cells")
                self._map_draw_cells()

    # ---- commit / undo
    def _map_push_undo(self) -> None:
        self.mp_undo.append((self.mp_id, self.mp_scene.to_bytes(),
                             self.mp_cells.to_bytes() if self.mp_cells else None))
        del self.mp_undo[:-30]

    def _map_commit(self, what: str) -> None:
        zlibnos.set_data(self.mp_entries_stu[self.mp_id], self.mp_scene.to_bytes())
        self.mark_dirty(self.mp_stu_path, f"map {self.mp_id}: {what}")
        self.map_draw()

    def _map_commit_cells(self) -> None:
        zlibnos.set_data(self.mp_entries_tc[self.mp_id], self.mp_cells.to_bytes())
        self.mark_dirty(self.mp_tc_path, f"cells of map {self.mp_id}")
        self.mp_canvas.delete("cells")
        self._map_draw_cells()

    def map_undo(self) -> None:
        if not self.mp_undo:
            self.status.set("Nothing to undo.")
            return
        mid, scene, cells = self.mp_undo.pop()
        zlibnos.set_data(self.mp_entries_stu[mid], scene)
        if cells is not None and mid in self.mp_entries_tc:
            zlibnos.set_data(self.mp_entries_tc[mid], cells)
        sel = self.mp_sel
        self.map_open(mid) if mid != self.mp_id else None
        self.mp_scene = maps.Scene(scene)
        self.mp_scene.changed = True
        if cells is not None:
            self.mp_cells = maps.Cells(cells)
        self.mp_sel = None
        self._map_scene_to_panel()
        self._map_obj_to_panel()
        self.map_draw()
        self.status.set(f"Undone - map {mid}" + (" (select the object again)" if sel else ""))

    # ---- scene panel
    def _map_scene_to_panel(self) -> None:
        sc = self.mp_scene
        if not sc:
            return
        for key in ("ambient", "diffuse", "fog_color"):
            self.mp_sw[key].configure(bg="#%02x%02x%02x" % getattr(sc, key))
        self.mp_vars["fog_start"].set(sc.fog[0])
        self.mp_vars["fog_end"].set(sc.fog[1])
        self.mp_vars["pitch"].set(round(sc.pitch[0] * 180 / 32767))
        self.mp_vars["yaw"].set(round(sc.yaw[0] * 180 / 32767))

    def map_pick_color(self, key: str) -> None:
        if not self.mp_scene:
            return
        from tkinter import colorchooser
        cur = "#%02x%02x%02x" % getattr(self.mp_scene, key)
        rgb, _ = colorchooser.askcolor(color=cur, title="Choose a colour")
        if rgb:
            self._map_push_undo()
            setattr(self.mp_scene, key, tuple(int(v) for v in rgb))
            self._map_scene_to_panel()
            self._map_commit(key.replace("_", " "))

    def map_apply_scene(self) -> None:
        sc = self.mp_scene
        if not sc:
            return
        try:
            fs, fe = int(self.mp_vars["fog_start"].get()), int(self.mp_vars["fog_end"].get())
            pitch = float(self.mp_vars["pitch"].get()) * 32767 / 180
            yaw = float(self.mp_vars["yaw"].get()) * 32767 / 180
        except ValueError:
            messagebox.showerror("Scene", "Use whole numbers.")
            return
        self._map_push_undo()
        sc.fog = (fs, fe)
        p = sc.pitch
        sc.pitch = (pitch, p[1], p[2])
        y = sc.yaw
        sc.yaw = (yaw, y[1], y[2])
        self._map_commit("light / fog / camera")

    # ---- object panel
    def _map_obj_to_panel(self) -> None:
        if not self.mp_sel:
            self.mp_obj.configure(text="click an object on the map")
            for v in self.mp_ov.values():
                v.set("")
            self.mp_ocol.configure(bg=PANEL)
            return
        n = self.mp_sel[0]
        key = self.mp_scene.model_key(n)
        self.mp_obj.configure(text=f"{maps.KIND_NAMES[n.kind].capitalize()}  ·  model #{key} (NStgData)")
        for k, v in zip("xyz", n.pos):
            self.mp_ov[k].set(f"{v:.2f}")
        self.mp_ov["scale"].set(f"{n.scale:.2f}" if n.kind >= 2 else "-")
        b, g, r, a = n.color
        self.mp_ocol.configure(bg="#%02x%02x%02x" % (r, g, b))

    def map_apply_obj(self) -> None:
        if not self.mp_sel:
            return
        n, sib, chain = self.mp_sel
        try:
            x, y, z = (float(self.mp_ov[k].get().replace(",", ".")) for k in "xyz")
            sc = self.mp_ov["scale"].get().replace(",", ".")
            scale = float(sc) if n.kind >= 2 and sc not in ("", "-") else None
        except ValueError:
            messagebox.showerror("Object", "Use numbers, for example 12.5")
            return
        self._map_push_undo()
        self.mp_scene.set_pos(n, chain, x, y, z)
        if scale:
            self.mp_scene.set_scale(n, chain, scale)
        self._map_commit("object position / size")
        self._map_obj_to_panel()

    def map_obj_color(self) -> None:
        if not self.mp_sel:
            return
        from tkinter import colorchooser
        n = self.mp_sel[0]
        b, g, r, a = n.color
        rgb, _ = colorchooser.askcolor(color="#%02x%02x%02x" % (r, g, b), title="Object colour")
        if rgb:
            self._map_push_undo()
            self.mp_scene.set_color(n, (int(rgb[0]), int(rgb[1]), int(rgb[2]), a))
            self._map_commit("object colour")
            self._map_obj_to_panel()

    def map_rotate(self, deg: float) -> None:
        if not self.mp_sel:
            return
        n, sib, chain = self.mp_sel
        self._map_push_undo()
        self.mp_scene.rotate_y(n, chain, deg)
        self._map_commit("rotated an object")

    def map_duplicate(self) -> None:
        if not self.mp_sel:
            return
        n, sib, chain = self.mp_sel
        self._map_push_undo()
        m = self.mp_scene.duplicate(n, sib, chain)
        self.mp_sel = (m, sib, chain)
        self._map_commit("duplicated an object")
        self._map_obj_to_panel()
        self.status.set("Copy placed next to the original - drag it where you want it.")

    def map_delete(self) -> None:
        if not self.mp_sel:
            return
        n, sib, chain = self.mp_sel
        self._map_push_undo()
        self.mp_scene.delete(n, sib)
        self.mp_sel = None
        self._map_commit("deleted an object")
        self._map_obj_to_panel()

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
        self.dt_fields = tk.Text(det, bg=PANEL, fg=TEXT, relief="flat", height=8, font=(UI, 9), wrap="word",
                                 highlightthickness=0, borderwidth=0, padx=2, tabs=("120",), cursor="arrow")
        self.dt_fields.tag_configure("k", foreground=DIM)
        self.dt_fields.tag_configure("d", foreground=DIM, font=(UI, 9, "italic"), spacing3=6)
        self.dt_fields.tag_configure("h", foreground=ACCENT, font=(UI, 9, "bold"), spacing1=4)
        rel = tk.Frame(det, bg=PANEL)
        rel.pack(side="bottom", fill="x", padx=8, pady=(4, 10))
        self.dt_rel_title = tk.Label(det, text="", bg=PANEL, fg=ACCENT, font=(UI, 10, "bold"), anchor="w")
        self.dt_rel_title.pack(side="bottom", fill="x", padx=14)
        tk.Frame(det, bg=LINE, height=1).pack(side="bottom", fill="x", padx=14, pady=6)
        self.dt_fields.pack(fill="both", expand=True, padx=14)
        self.dt_rel = ttk.Treeview(rel, columns=("a", "b"), show="tree", selectmode="browse", height=7)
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
                gamedata.save(gamedata.build(os.path.join(tmp, "gtd"), os.path.join(tmp, "lang"), lang),
                              os.path.join(out, "gamedata.json"))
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
        self.gd = {"items": {}, "monsters": {}, "skills": {}, "buffs": {}}
        gp = os.path.join(folder, "gamedata.json")
        if os.path.isfile(gp):
            try:
                import json
                with open(gp, encoding="utf-8") as f:
                    raw = json.load(f)
                for k in self.gd:
                    self.gd[k] = {str(x.get("vnum", x.get("id"))): x for x in raw.get(k, [])}
            except (OSError, ValueError):
                pass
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
        self.dt_fields.configure(state="normal")
        self.dt_fields.delete("1.0", "end")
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
            g = getattr(self, "gd", {}).get("items", {}).get(vnum)
            if g:
                fields = self._gd_fields(g, ITEM_FIELDS, fields)
            else:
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
            g = getattr(self, "gd", {}).get("monsters", {}).get(r[0])
            if g:
                fields = self._gd_fields(g, MONSTER_FIELDS, [("Monster vnum", r[0])])
                for sk in g.get("skills", []):
                    sname = self.gd["skills"].get(str(sk["skill"]), {}).get("name", f"#{sk['skill']}")
                    fields.append(("Skill", f"{sname} ({'basic attack' if sk['basic_attack'] else str(sk['chance']) + ' %'})"))
            rel_title = "Drops"
            for v, ch, am in sorted(self.drops_of.get(r[0], []), key=lambda x: -int(x[1] or 0)):
                it = self.items_by.get(v)
                rel.append(("items", f"{it[2] if it else '#' + v}" + (f"  ×{am}" if am not in ("", "1") else ""),
                            f"{int(ch or 0) / 1000:g} %", ("items", v)))
        else:
            title = r[-1]
            fields = list(zip(head[:-1], r[:-1]))
            g = None
            if cat == "skills":
                g = getattr(self, "gd", {}).get("skills", {}).get(r[0])
                spec = SKILL_FIELDS
            elif cat == "cards":
                g = getattr(self, "gd", {}).get("buffs", {}).get(r[0])
                spec = BUFF_FIELDS
            if g:
                fields = self._gd_fields(g, spec, fields)
        self.dt_title.configure(text=title)
        self.dt_cat.configure(text=title_cat)
        if photo:
            self.dt_icon.configure(image=photo)
            self.dt_icon._img = photo
        else:
            self.dt_icon.configure(image=self.ic(icon_name, 44))
        t = self.dt_fields
        for k, v in fields:
            if k == "_desc":
                t.insert("end", v + "\n", "d")
            elif k == "_head":
                t.insert("end", v + "\n", "h")
            else:
                t.insert("end", f"{k}\t", "k")
                t.insert("end", f"{v}\n")
        t.configure(state="disabled")
        self.dt_rel_title.configure(text=f"{rel_title}  ({len(rel)})" if rel_title else "")
        self._rel_targets = {}
        for ic, a, b, target in rel:
            iid = self.dt_rel.insert("", "end", image=self.ic(ic, 18), values=(a, b))
            self._rel_targets[iid] = target

    @staticmethod
    def _gd_fields(g: dict, spec: list, base: list) -> list:
        out = []
        if g.get("description"):
            out.append(("_desc", g["description"]))
        out += base
        for key, label, fmt in spec:
            if key.startswith("_"):
                out.append(("_head", label))
                continue
            v = g.get(key)
            if v in (None, "", 0, [], False) and key not in ("tradable", "droppable"):
                continue
            if isinstance(v, bool):
                v = "yes" if v else "no"
            elif isinstance(v, list):
                v = ", ".join(map(str, v))
            elif fmt:
                v = fmt.format(v)
            out.append((label, v))
        return out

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
        right = self.header(page, "looks", "Client",
                            "Start-up pictures (EWSF.EWS) and the GM name colour (NostaleClientX.exe).")
        self.button(right, "Export all…", self.splash_save, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Open EWSF.EWS…", lambda: self.splash_load(""), "open", "Accent.TButton").pack(side="right")
        gm = self.card(page)
        gm.pack(fill="x", padx=26, pady=(0, 10))
        tk.Label(gm, image=self.ic("cards", 24), bg=PANEL).pack(side="left", padx=(14, 8), pady=12)
        tk.Label(gm, text="GM name colour", bg=PANEL, fg=TEXT, font=(UI, 11, "bold")).pack(side="left")
        self.gm_sw = tk.Label(gm, text="      ", bg=PANEL, highlightthickness=1, highlightbackground=LINE,
                              cursor="hand2")
        self.gm_sw.pack(side="left", padx=12)
        self.gm_sw.bind("<Button-1>", lambda e: self.gm_change())
        self.gm_info = tk.Label(gm, text="Open NostaleClientX.exe to change it.", bg=PANEL, fg=DIM, font=(UI, 9))
        self.gm_info.pack(side="left", padx=6)
        self.button(gm, "Change…", self.gm_change, None, "Ghost.TButton").pack(side="right", padx=(4, 14))
        self.button(gm, "Open NostaleClientX.exe…", lambda: self.gm_load(""), "open", "Ghost.TButton").pack(
            side="right")
        self.gm_path, self.gm_off = "", -1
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
        if self.sp_path in self.raw_files:
            self.sp_data = self.raw_files[self.sp_path]
        else:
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
            self.raw_files[self.sp_path] = self.sp_data
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot replace", str(e))
            return
        self.mark_dirty(self.sp_path, f"splash picture {i + 1}")
        self.splash_render()

    def gm_load(self, path: str = "") -> None:
        guess = os.path.join(os.path.dirname(self.game_dir.get()), "NostaleClientX.exe") if self.game_dir.get() else ""
        if not path and guess and os.path.isfile(guess) and not self.gm_path:
            path = guess
        path = path or filedialog.askopenfilename(title="Open NostaleClientX.exe",
                                                  filetypes=[("Client", "*.exe"), ("All files", "*.*")])
        if not path:
            return
        self.gm_path = os.path.abspath(path)
        data = self.raw_files.get(self.gm_path) or open(path, "rb").read()
        original = open(path + ".bak", "rb").read() if os.path.isfile(path + ".bak") else data
        self.gm_off = client.find(original, "gm")
        if self.gm_off < 0:
            self.gm_sw.configure(bg=PANEL)
            self.gm_info.configure(text=f"{os.path.basename(path)}: the GM colour was not found in this client "
                                        "version (it is in the newer NostaleClientX.exe).")
            return
        self.gm_sw.configure(bg="#%02x%02x%02x" % client.get_color(data, self.gm_off))
        self.gm_info.configure(text=f"{os.path.basename(path)} - click the colour to change it")

    def gm_change(self) -> None:
        if not self.gm_path:
            self.gm_load("")
        if self.gm_off < 0:
            return
        from tkinter import colorchooser
        data = self.raw_files.get(self.gm_path) or open(self.gm_path, "rb").read()
        rgb, _ = colorchooser.askcolor(color="#%02x%02x%02x" % client.get_color(data, self.gm_off),
                                       title="GM name colour")
        if not rgb:
            return
        self.raw_files[self.gm_path] = client.set_color(data, self.gm_off, tuple(int(v) for v in rgb))
        self.gm_sw.configure(bg="#%02x%02x%02x" % tuple(int(v) for v in rgb))
        self.mark_dirty(self.gm_path, "GM name colour")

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
        tk.Label(c, image=self.ic("app", 64), bg=PANEL).pack(side="left", padx=20, pady=14)
        t = tk.Frame(c, bg=PANEL)
        t.pack(side="left", fill="x", expand=True)
        tk.Label(t, text="One tool for the NosTale client files", bg=PANEL, fg=TEXT, font=(UI, 15, "bold")).pack(
            anchor="w")
        tk.Label(t, bg=PANEL, fg=DIM, font=(UI, 10), justify="left", anchor="w", text=(
            "Text archives, icons, textures, a map editor, start-up pictures and a linked database with full\n"
            "item, monster, skill and buff stats - view, edit and export. Pure Python, nothing to install.\n\n"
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
            ("NosCore", "NosCoreIO", "Item, monster, skill and buff fields, monster stat formulas - ported", "MIT",
             "https://github.com/NosCoreIO/NosCore", "items"),
            ("Notale-Text-Picker", "Elendan, Fizo55", "GM name colour in NostaleClientX.exe - ported", "MIT",
             "https://github.com/Elendan/Notale-Text-Picker", "cards"),
            ("taletool", "imxeno", "Format notes helped with maps - no code used", "AGPL-3.0",
             "https://github.com/imxeno/taletool", "info"),
        ]
        for i, (n, a, what, lic, url, icon) in enumerate(credits):
            cc = self.card(grid, cursor="hand2")
            cc.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0 if i % 3 == 0 else 10, 0), pady=(0, 10))
            grid.columnconfigure(i % 3, weight=1, uniform="c")
            top = tk.Frame(cc, bg=PANEL)
            top.pack(fill="x", padx=14, pady=(14, 4))
            tk.Label(top, image=self.ic(icon, 24), bg=PANEL).pack(side="left")
            self.chip(top, lic, GREEN if lic != "AGPL-3.0" else DIM).pack(side="right")
            tk.Label(cc, text=n, bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
            tk.Label(cc, text=a, bg=PANEL, fg=ACCENT, font=(UI, 9)).pack(anchor="w", padx=14)
            tk.Label(cc, text=what, bg=PANEL, fg=DIM, font=(UI, 9), wraplength=260, justify="left").pack(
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
