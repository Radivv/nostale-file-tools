"""NosTale File Tools - window (tkinter, part of standard Python).

Start:  python -m nostale_tools      (or double-click NosTaleFileTools.pyw / the .exe on Windows)

Pages: Home (your client at a glance), Explorer (any .NOS archive - view, edit texts, replace
pictures), Gallery (icons and textures), Database (items, monsters, drops, quests, skills, buffs,
maps), Search (everything at once), Splash (start-up pictures in EWSF.EWS) and About.
Changes are kept in memory until you press Save; the original file is copied to *.bak first.
"""
from __future__ import annotations

import base64
import gc
import glob
import json
import os
import queue
import re
import shutil
import sys
import threading
import time
import tkinter as tk
import webbrowser
import zlib
from tkinter import filedialog, messagebox, ttk, simpledialog

from . import (__version__, client, compare, pictools, datedit, gamedata, gameedit, icons, maps, modpack, names, nos, splash, sprites,
               zlibnos)

from . import safety, backup, bulk, checks, effects, history, i18n, mappics, mappoints, patchguard, refs, transfer, world
from .gui_app import AppMixin
from .gui_chars import CharMixin
from .gui_db import DbMixin
from .gui_extra import ExtraMixin
from .gui_maps import MapMixin
from .gui_maps2 import Map2Mixin
from .gui_reports2 import Report2Mixin
from .gui_program import ProgramMixin
from .gui_clienttext import ClientTextMixin, FontsMixin
from .gui_edit2 import Edit2Mixin
from .gui_safety import SafetyMixin
from .gui_stage2 import Stage2Mixin
from .gui_stage4 import Stage4Mixin
from .gui_comfort import ComfortMixin
from .gui_update import UpdateMixin
from .gui_report import ReportProblemMixin
from .gui_walk import WalkMixin
from .gui_sets import SetsMixin
from .gui_story import StoryMixin
from .gui_events import EventsMixin
from .gui_assistant import AssistantMixin
from .gui_bigpics import BigPicsMixin
from .gui_timespace import TimeSpaceMixin
from .gui_stage9 import Stage9Mixin
from .gui_house import HouseMixin
from .gui_cursors import CursorMixin
from .gui_living import LivingMixin
from .gui_likegame import LikeGameMixin
from .gui_sky import SkyMixin
from .gui_tables import TableMixin
from .gui_water import WaterMixin
from .gui_aidraw import AiDrawMixin
from .gui_finer import FinerMixin
from .gui_modeledit import ModelEditMixin
from .gui_stage10 import Stage10Mixin
from .gui_balance import BalanceMixin
from .gui_itemtree import ItemTreeMixin
from .gui_mods import ModsMixin
from .gui_spread import SpreadMixin
from .gui_serverkit import ServerKitMixin
from .gui_ownsp import OwnSpMixin
from .gui_pets import PetsMixin
from .gui_steps import StepsMixin
from .gui_season import SeasonMixin
from .gui_fitting import FittingMixin
from .gui_mapwork import MapWorkMixin
from .gui_timeline import TimelineMixin
from .gui_effects import EffectsMixin
from .gui_terrain import TerrainMixin
from .gui_example import ExampleMixin
from .gui_help import HelpMixin
from .gui_ownmodel import OwnModelMixin
from .gui_looks import LooksMixin
from .gui_packs import PacksMixin
from .gui_pictures import PicturesMixin
from .gui_server import ServerMixin
from .gui_skills import SkillsMixin
from .gui_sounds import SoundsMixin
from .gui_stage7 import Stage7Mixin
from .gui_maps3 import Map3Mixin
from .gui_map3d import Map3DMixin
from .gui_models import ModelMixin
from .gui_more import MoreMixin
from .gui_reports import ReportMixin
from .gui_tools import ToolsMixin
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

UI, MONO = ("Segoe UI", "Consolas") if sys.platform == "win32" else ("DejaVu Sans", "DejaVu Sans Mono")
BG, SIDE, PANEL, FIELD, LINE = "#121419", "#0d0f13", "#1b1e25", "#232731", "#2f3440"
TEXT, DIM, FAINT, ACCENT, BLUE, GREEN, RED = "#e8eaee", "#9aa1ad", "#5f6672", "#d6aa4c", "#7cc4ff", "#5fd38a", "#ff6b6b"


def _read_theme() -> str:
    try:
        with open(os.path.join(os.path.expanduser("~"), ".nostale_file_tools", "settings.json"), encoding="utf-8") as f:
            return json.load(f).get("theme", "dark")
    except (OSError, ValueError):
        return "dark"


THEME = _read_theme()
LIGHT = {"#121419": "#f3f4f7", "#0d0f13": "#e6e8ec", "#1b1e25": "#ffffff", "#232731": "#eceef2",
         "#2f3440": "#d3d7de", "#e8eaee": "#1d2128", "#9aa1ad": "#555c69", "#5f6672": "#8a919d",
         "#d6aa4c": "#a8730f", "#7cc4ff": "#1f6fbf", "#5fd38a": "#1e8f4e", "#ff6b6b": "#c93a3a",
         "#2a2618": "#f6ecd2", "#3a3220": "#f0dfb4", "#1f232b": "#f6f7f9", "#171a20": "#dde0e6",
         "#20242c": "#e7e9ee", "#16181d": "#e9ebef"}


def _c(color: str) -> str:
    """A colour of the dark theme, or its counterpart when the light theme is chosen."""
    return LIGHT.get(color.lower(), color) if THEME == "light" else color


if THEME == "light":
    BG, SIDE, PANEL, FIELD, LINE = (_c(x) for x in (BG, SIDE, PANEL, FIELD, LINE))
    TEXT, DIM, FAINT, ACCENT, BLUE, GREEN, RED = (_c(x) for x in (TEXT, DIM, FAINT, ACCENT, BLUE, GREEN, RED))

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
    ("Sprites & animation", "monsters", "Monster, NPC and player sprites", r"^NS(mp|pp|mc|pc|pm|mn|pn)Data", "sprite"),
    ("Effects", "skills", "Skill and spell effects", r"^NS(eff|ed|em|es)Data", "list"),
]
SUPPORT = {"text": ("View & edit", GREEN), "image": ("View & replace", GREEN), "sprite": ("View & play", BLUE),
           "map": ("Map editor", GREEN), "list": ("List & extract", BLUE)}

ITEM_FIELDS = [
    ("type", "Type", ""), ("slot", "Slot", ""), ("classes", "Class", ""), ("attack_type", "Made for", ""),
    ("level", "Level", ""), ("job_level", "Job level", ""), ("sex", "Gender", ""),
    ("_", "Stats", ""), ("damage_min", "Damage min", ""), ("damage_max", "Damage max", ""),
    ("hit_rate", "Hit rate", ""), ("critical_luck", "Critical chance", "{} %"), ("critical_rate", "Critical damage", "{} %"),
    ("close_defence", "Melee defence", ""), ("distance_defence", "Ranged defence", ""),
    ("magic_defence", "Magic defence", ""), ("dodge", "Dodge", ""), ("hp", "HP", ""), ("mp", "MP", ""),
    ("element", "Element", ""), ("element_rate", "Element rate", ""), ("fire_resistance", "Fire resist.", ""),
    ("water_resistance", "Water resist.", ""), ("light_resistance", "Light resist.", ""),
    ("dark_resistance", "Dark resist.", ""), ("basic_upgrade", "Upgrade", "+{}"), ("speed", "Speed", ""),
    ("effect", "Effect", ""), ("effect_value", "Effect value", ""),
    ("_", "Rules", ""), ("tradable", "Tradable", ""), ("droppable", "Droppable", ""), ("heroic", "Heroic", ""),
    ("binds", "Binds on use", "")]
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
    ("then_buff_chance", "… with chance", "{} %")]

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


def text_encoding(name: str, archive: str = "") -> str:
    low = name.lower()
    arc = os.path.basename(archive).lower()
    for code, enc in names.ENCODINGS.items():
        if f"_{code}_" in low or arc.startswith(f"nsclidata_{code}."):   # conststring.dat of NScliData_PL ...
            return enc
    return "cp1252" if low.startswith("_code_") or low.startswith("const") else "cp1250"


class StatusVar(tk.StringVar):
    """The status line: every message goes through the translation table."""
    def set(self, value):  # noqa: A003
        super().set(M(value))


class App(LikeGameMixin, SafetyMixin, ReportProblemMixin, WalkMixin, SetsMixin, StoryMixin, ModsMixin, EventsMixin, FittingMixin, MapWorkMixin, SeasonMixin, SpreadMixin, ItemTreeMixin, AssistantMixin, Stage10Mixin, ModelEditMixin, FinerMixin, AiDrawMixin, CursorMixin, LivingMixin, SkyMixin, TableMixin, WaterMixin, HouseMixin, Stage9Mixin, TimeSpaceMixin, BigPicsMixin, OwnSpMixin, PetsMixin, StepsMixin, BalanceMixin, ServerKitMixin, ProgramMixin, Map3DMixin, Map3Mixin, ComfortMixin, UpdateMixin, HelpMixin, ExampleMixin, TerrainMixin, EffectsMixin, TimelineMixin, OwnModelMixin, LooksMixin, PacksMixin, PicturesMixin, SoundsMixin, ServerMixin, SkillsMixin, Stage7Mixin, Stage4Mixin, Stage2Mixin, Edit2Mixin, ClientTextMixin, FontsMixin, AppMixin, CharMixin, DbMixin, ExtraMixin, ReportMixin, Report2Mixin, MapMixin, Map2Mixin, ModelMixin, MoreMixin, ToolsMixin, tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"NosTale File Tools {__version__}")
        self.zoom_start()
        self.geometry(self.z_size("1280x780"))
        self.minsize(1100, 680)
        self.configure(bg=BG)
        self.img: dict = {}
        self._icons()
        self._style()
        self.jobs: queue.Queue = queue.Queue()
        self.game_dir = tk.StringVar(value=self._find_game_dir())
        self.game_path = self.game_dir.get()                 # the same as plain text, for work in other threads
        self.game_dir.trace_add("write", lambda *_: setattr(self, "game_path", self.game_dir.get()))
        self.db: dict[str, tuple[list[str], list[list[str]]]] = {}
        self.db_lang = ""
        self.icon_archive: tuple[int, dict[int, zlibnos.ZEntry]] | None = None

        self.side = tk.Frame(self, bg=SIDE, width=self.z(220))
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.status = StatusVar(value=M("Ready."))
        bar = tk.Frame(self.main, bg=PANEL)
        bar.pack(side="bottom", fill="x")
        self.status_lbl = tk.Label(bar, textvariable=self.status, bg=PANEL, fg=DIM, anchor="w", font=(UI, 9),
                                   padx=14, pady=5)
        self.status_lbl.pack(side="left", fill="x", expand=True)
        self.prog = ttk.Progressbar(bar, mode="indeterminate", length=140)
        self.dirty_bar = tk.Frame(bar, bg=_c("#2a2618"))
        self.dirty_lbl = tk.Label(self.dirty_bar, bg=_c("#2a2618"), fg=ACCENT, font=(UI, 9, "bold"), padx=10)
        self.dirty_lbl.pack(side="left")
        self.button(self.dirty_bar, "Discard", self.discard_all, None, "Ghost.TButton").pack(side="right", padx=4, pady=3)
        self.btn_save_as = self.button(self.dirty_bar, "Save as…", self.save_as, None, "Ghost.TButton")
        self.btn_save_as.pack(side="right", padx=4, pady=3)
        self.button(self.dirty_bar, "Save", self.save_all, "export", "Accent.TButton").pack(side="right", padx=4, pady=3)
        self.dirty: dict[str, dict] = {}
        self.cache: dict[str, tuple] = {}
        self.cache_lock = threading.RLock()
        self.file_sigs: dict[str, list] = {}
        self.raw_files: dict[str, bytes] = {}
        self.pending: dict[tuple, tuple] = {}
        self.gd: dict = {"items": {}, "monsters": {}, "skills": {}, "buffs": {}}
        self.items_by, self.mon_by, self.icon_of, self.slot_of = {}, {}, {}, {}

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
        gc.disable()                      # rubbish is swept here in the window's thread (see _poll): tkinter objects that
        self._swept = [time.time(), 0]    # another thread throws away can take the whole program down
        self.after(100, self._poll)
        self.after(300, self.load_plugins)
        self.after(900, self.update_notice)
        self.after(4000, self.versions_auto)
        self.after(700, self.drop_start)
        self.safety_start()

    # ======================================================== look
    def _icons(self) -> None:
        for name, sizes in icons.ICONS.items():
            for size, data in sizes.items():
                self.img[(name, size)] = tk.PhotoImage(data=data)
        for size, data in icons.APP.items():
            self.img[("app", size)] = tk.PhotoImage(data=data)
        self.theme_icons()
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
        self.option_add("*TCombobox*Listbox.selectBackground", _c("#3a3220"))
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=self.z(26),
                    borderwidth=0, font=(MONO, 10))
        s.map("Treeview", background=[("selected", _c("#3a3220"))], foreground=[("selected", ACCENT)])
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
        tk.Label(t, text=T(title), bg=BG, fg=TEXT, font=(UI, 18, "bold")).pack(anchor="w")
        tk.Label(t, text=T(sub), bg=BG, fg=DIM, font=(UI, 10)).pack(anchor="w")
        right = tk.Frame(h, bg=BG)
        right.pack(side="right")
        return right

    def card(self, parent, **kw) -> tk.Frame:
        if "width" in kw:
            kw["width"] = self.z(kw["width"])
        return tk.Frame(parent, bg=PANEL, highlightthickness=1, highlightbackground=LINE, **kw)

    def chip(self, parent, text: str, color: str | None = None, bg: str | None = None) -> tk.Label:
        color, bg = color or DIM, bg or FIELD
        return tk.Label(parent, text=f" {T(text)} ", bg=bg, fg=color, font=(UI, 9, "bold"), padx=6, pady=2)

    def button(self, parent, text: str, cmd, icon: str | None = None, style: str = "TButton") -> ttk.Button:
        text = T(text)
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
            w = self.z(w)
            t.heading(c, text=T(c), command=lambda c=c: self._sort(t, c))
            t.column(c, width=w, stretch=(w >= 200), anchor="w")
        bar = ttk.Scrollbar(box, orient="vertical", command=t.yview)
        t.configure(yscrollcommand=bar.set)
        t.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        t.tag_configure("odd", background=_c("#1f232b"))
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
        side = max(w, h, 1)
        if side > box and len(rgba) >= w * h * 4:            # every n-th point is taken before Tk gets it: large pictures take a tenth of the time
            n, points = -(-side // box), memoryview(bytes(rgba)).cast("I")
            rgba = b"".join(points[y * w:(y + 1) * w][::n].tobytes() for y in range(0, h, n))
            w, h = -(-w // n), -(-h // n)
        p = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, rgba)).decode())
        return p.zoom(max(1, min(6, box // side))) if side * 2 <= box else p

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
            now = time.time()
            if now - self._swept[0] > 5:
                self._swept = [now, self._swept[1] + 1]
                gc.collect(2 if self._swept[1] % 36 == 0 else 1)
        finally:                          # one job that fails must not stop all the later ones
            if not self.__dict__.get("_gone"):
                self._poll_id = self.after(25 if getattr(self, "m3_server", None) else 80, self._poll)

    def destroy(self) -> None:
        self._gone = True
        if getattr(self, "drop_target", None):
            self.drop_target.stop()
        if getattr(self, "_poll_id", None):
            self.after_cancel(self._poll_id)
        if getattr(self, "m3_server", None):
            self.m3_server.stop()
        super().destroy()

    # ======================================================== sidebar
    def _sidebar(self) -> None:
        top = tk.Frame(self.side, bg=SIDE)
        top.pack(fill="x", padx=18, pady=(20, 22))
        tk.Label(top, image=self.ic("app", 32), bg=SIDE).pack(side="left")
        t = tk.Frame(top, bg=SIDE)
        t.pack(side="left", padx=10)
        tk.Label(t, text=T("NosTale"), bg=SIDE, fg=TEXT, font=(UI, 13, "bold")).pack(anchor="w")
        tk.Label(t, text=T("File Tools"), bg=SIDE, fg=ACCENT, font=(UI, 10, "bold")).pack(anchor="w")
        for key, label, icon in (("home", "Home", "home"), ("explorer", "Explorer", "archive"),
                                 ("gallery", "Gallery", "image"), ("maps", "Maps", "maps"),
                                 ("database", "Database", "database"),
                                 ("search", "Search", "search"), ("splash", "Client", "looks"),
                                 ("about", "About", "info")):
            row = tk.Frame(self.side, bg=SIDE, cursor="hand2")
            row.pack(fill="x", pady=1)
            mark = tk.Frame(row, bg=SIDE, width=4)
            mark.pack(side="left", fill="y")
            lab = tk.Label(row, text=f"   {T(label)}", image=self.ic(icon, 24), compound="left", bg=SIDE,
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
        tk.Label(foot, text=T("MIT · no game files included"), bg=SIDE, fg=FAINT, font=(UI, 8)).pack(anchor="w")
        self.current = ""

    def _hover(self, key: str, on: bool) -> None:
        if key == self.current:
            return
        row, lab, _ = self.nav[key]
        c = _c("#171a20") if on else SIDE
        row.configure(bg=c)
        lab.configure(bg=c, fg=TEXT if on else DIM)

    def show(self, key: str) -> None:
        self.current = key
        for k, (row, lab, mark) in self.nav.items():
            sel = k == key
            row.configure(bg=_c("#1b1e25") if sel else SIDE)
            lab.configure(bg=_c("#1b1e25") if sel else SIDE, fg=ACCENT if sel else DIM,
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
            self.use_game_dir(d)

    def _startup(self) -> None:
        self.recent_start()
        if self.game_dir.get():
            self.recent_add(self.game_dir.get())
        self.bind_shortcuts()
        self.program_start()
        self.pins_refresh()
        self.bind_all("<Control-k>", lambda e: self.open_tool_search())
        self.after(1500, self.update_check)
        self.refresh_home()
        self.refresh_gallery_list()
        self.own_keys_bind()
        self.db_of_client()
        self.last_edited_draw()

    # ======================================================== HOME
    def _home(self, page: tk.Frame) -> None:
        hero = tk.Canvas(page, height=112, bg=BG, highlightthickness=0)
        hero.pack(fill="x", padx=26, pady=(22, 0))
        self.hero = hero
        hero.bind("<Configure>", lambda e: self._draw_hero())

        gf = self.card(page)
        gf.pack(fill="x", padx=26, pady=16)
        tk.Label(gf, image=self.ic("folder", 24), bg=PANEL).pack(side="left", padx=(16, 10), pady=14)
        tk.Label(gf, text=T("Game folder"), bg=PANEL, fg=TEXT, font=(UI, 11, "bold")).pack(side="left")
        ttk.Entry(gf, textvariable=self.game_dir, width=40).pack(side="left", padx=14)
        self.button(gf, "Browse…", self.pick_game_dir, "open", "Ghost.TButton").pack(side="left")
        rb = self.button(gf, "Recent ▾", None, None, "Ghost.TButton")
        rb.configure(command=lambda: self.recent_menu(rb))
        rb.pack(side="left", padx=(6, 0))
        self.gf_state = tk.Label(gf, bg=PANEL, fg=DIM, font=(UI, 10), compound="left", padx=8)
        self.gf_state.pack(side="right", padx=16)

        tk.Label(page, text=T("What is in your client"), bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(
            anchor="w", padx=28, pady=(2, 8))
        self.grid_box = tk.Frame(page, bg=BG)
        self.grid_box.pack(fill="x", padx=22)

        qa = tk.Frame(page, bg=BG)
        qa.pack(fill="x", padx=26, pady=(14, 0))
        head = tk.Frame(qa, bg=BG)
        head.pack(fill="x", pady=(0, 8))
        tk.Label(head, text=T("Quick actions"), bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(side="left")
        self.button(head, "Find a tool…  (Ctrl + K)", self.open_tool_search, "search", "Ghost.TButton").pack(
            side="left", padx=14)
        self.last_box = tk.Frame(head, bg=BG)
        self.last_box.pack(side="left", padx=(0, 6))
        self.pin_box = tk.Frame(qa, bg=BG)
        self.pin_box.pack(anchor="w", pady=(0, 8))
        row = tk.Frame(qa, bg=BG)
        row.pack(anchor="w")
        self.button(row, "Build the database", lambda: (self.show("database"), self.build_db()), "build",
                    "Accent.TButton").pack(side="left", padx=(0, 8))
        self.button(row, "Open any .NOS file…", lambda: (self.show("explorer"), self.open_archive()),
                    "archive").pack(side="left", padx=8)
        self.button(row, "Browse item icons", lambda: (self.show("gallery"), self.gallery_open("NSipData.NOS")),
                    "items").pack(side="left", padx=8)
        self.button(row, "Search everything", lambda: self.show("search"), "search").pack(side="left", padx=8)
        row2 = tk.Frame(qa, bg=BG)
        row2.pack(anchor="w", pady=(8, 0))
        self.button(row2, "Export for server…", self.server_export, "export").pack(side="left", padx=(0, 8))
        self.button(row2, "Create mod pack…", self.modpack_create, "archive").pack(side="left", padx=8)
        self.button(row2, "Apply mod pack…", self.modpack_apply, "open").pack(side="left", padx=8)
        pm = self.button(row2, "Packs ▾", None, None, "Ghost.TButton")
        pm.configure(command=lambda: self.modpack_menu(pm))
        pm.pack(side="left")
        row3 = tk.Frame(qa, bg=BG)
        row3.pack(anchor="w", pady=(8, 0))
        self.button(row3, "Compare two clients…", self.compare_clients, "search").pack(side="left", padx=(0, 8))
        self.button(row3, "Translations…", self.open_translations, "globe").pack(side="left", padx=8)
        self.button(row3, "Tables for Client Studio", self.studio_tables, "database").pack(side="left", padx=8)
        b = self.button(row3, "More tools ▾", None, "build")
        b.configure(command=lambda b=b: self.tools_menu(b))
        b.pack(side="left", padx=8)


    def _draw_hero(self) -> None:
        c = self.hero
        c.delete("all")
        w, h = c.winfo_width(), 112
        steps = 60
        for i in range(steps):  # gradient
            t = i / steps
            col = "#%02x%02x%02x" % (int(0x2a + (0x15 - 0x2a) * t), int(0x22 + (0x18 - 0x22) * t),
                                     int(0x12 + (0x22 - 0x12) * t))
            c.create_rectangle(w * i / steps, 0, w * (i + 1) / steps + 1, h, fill=col, width=0)
        for x, y, r in ((w - 120, 30, 70), (w - 40, 120, 50), (w - 260, 140, 36)):
            c.create_oval(x - r, y - r, x + r, y + r, outline=_c("#3a3220"), width=2)
        c.create_image(48, 56, image=self.ic("app", 64))
        c.create_text(98, 32, anchor="w", text=T("NosTale File Tools"), fill="#eceef3", font=(UI, 20, "bold"))
        c.create_text(100, 62, anchor="w", fill="#a5acb8", font=(UI, 11),
                      text=T("Open, edit and export the data, icons and textures of your NosTale client."))
        c.create_text(100, 88, anchor="w", fill="#dcb058", font=(UI, 10, "bold"),
                      text=f"v{__version__}   ·   Python, no install   ·   open source (MIT)")

    def refresh_home(self) -> None:
        for w in self.grid_box.winfo_children():
            w.destroy()
        files = self.archives()
        d = self.game_dir.get()
        if files:
            total = sum(os.path.getsize(os.path.join(d, f)) for f in files)
            self.gf_state.configure(image=self.ic("ok", 18), text=M(f"  {len(files)} archives · {human(total)}"),
                                    fg=GREEN)
        else:
            self.gf_state.configure(image=self.ic("warn", 18), text=T("  NostaleData folder not found"), fg=RED)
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
            tk.Label(c, text=T(title), bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
            tk.Label(c, text=T(desc), bg=PANEL, fg=DIM, font=(UI, 9)).pack(anchor="w", padx=14)
            tk.Label(c, text=M(f"{len(match)} files · {human(size)}") if match else T("not found"),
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
                if support == "sprite":
                    first = next((f for f in match if re.match(r"^NS(mp|pp)Data", f)), first)
                    target = "gallery" if re.match(r"^NS(mp|pp)Data", first) else "explorer"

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
        n_wave = len(self.sound_files()) if d else 0
        c = self.card(self.grid_box)
        c.grid(row=1, column=3, padx=6, pady=6, sticky="nsew")
        top = tk.Frame(c, bg=PANEL)
        top.pack(fill="x", padx=14, pady=(14, 4))
        tk.Label(top, image=self.ic("sound", 44), bg=PANEL).pack(side="left")
        self.chip(top, "Plain files", DIM).pack(side="right", anchor="n")
        tk.Label(c, text=T("Sounds & music"), bg=PANEL, fg=TEXT, font=(UI, 12, "bold")).pack(anchor="w", padx=14)
        tk.Label(c, text=T("Listen to the game sounds"), bg=PANEL, fg=DIM, font=(UI, 9)).pack(
            anchor="w", padx=14)
        tk.Label(c, text=M(f"{n_wave} files") if n_wave else T("not found"), bg=PANEL, fg=ACCENT if n_wave else FAINT,
                 font=(UI, 10, "bold")).pack(anchor="w", padx=14, pady=(6, 14))
        if n_wave:
            c.configure(cursor="hand2")
            for w in [c] + list(c.winfo_children()) + list(top.winfo_children()):
                w.bind("<Button-1>", lambda e: self.open_sounds())

    # ======================================================== EXPLORER
    def _explorer(self, page: tk.Frame) -> None:
        right = self.header(page, "archive", "Explorer",
                            "Any .NOS archive - edit texts, replace pictures.")
        self.button(right, "Extract all…", self.extract_all, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Extract selected…", self.extract_selected, "export").pack(side="right", padx=8)
        self.button(right, "Open .NOS…", self.open_archive, "open", "Accent.TButton").pack(side="right")

        info = tk.Frame(page, bg=BG)
        info.pack(fill="x", padx=26)
        self.ex_name = tk.Label(info, text=T("No archive open"), bg=BG, fg=DIM, font=(UI, 12, "bold"))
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
        self.pv_title = tk.Label(right, text=T("Preview"), bg=PANEL, fg=DIM, font=(UI, 10, "bold"), anchor="w")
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
                               highlightthickness=0, selectbackground=_c("#3a3220"))
        self.pv_text.tag_configure("dim", foreground=DIM)
        self.pv_text.bind("<<Modified>>", self._text_modified)
        self.pv_idx = -1
        self.pv_canvas = tk.Canvas(self.pv_body, bg=_c("#16181d"), highlightthickness=0)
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
        with self.cache_lock:             # two readers at once would edit one copy and save the other
            return self._read_locked(path)

    def _read_locked(self, path: str):
        if path not in self.cache:
            self.file_sigs[path] = safety.signature(path)
            if zlibnos.is_zlib_archive(path):
                kind, entries = zlibnos.read_archive(path)
            else:
                kind, entries = 0, list(nos.read_archive(path))
            self.cache[path] = (kind, entries)
            self.steps_begin(path)
        kind, entries = self.cache[path]
        return path, kind, entries

    # ======================================================== editing & saving
    def mark_dirty(self, path: str, what: str) -> None:
        d = self.dirty.setdefault(path, {"n": 0, "what": []})
        d["n"] += 1
        d["what"].append(what)
        self.steps_note(path, what)
        self.update_dirty_bar()
        self.status.set(f"Changed {M(what)} in {os.path.basename(path)} - press Save to write it to the file.")

    def update_dirty_bar(self) -> None:
        if not self.dirty:
            self.dirty_bar.pack_forget()
            return
        n = sum(d["n"] for d in self.dirty.values())
        files = ", ".join(os.path.basename(p) for p in self.dirty)
        if len(files) > 34:
            files = M(f"{len(self.dirty)} files")
        self.dirty_lbl.configure(text=M(f"✎  {n} unsaved change{'s' if n > 1 else ''} · {files}"))
        if len(self.dirty) == 1:
            self.btn_save_as.pack(side="right", padx=4, pady=3)
        else:
            self.btn_save_as.pack_forget()
        self.dirty_bar.pack(side="right", fill="y", before=self.status_lbl)

    def _write(self, path: str, target: str) -> None:
        tmp = target + ".tmp"
        try:
            self._write_tmp(path, tmp)
            os.replace(tmp, target)
        except BaseException:                            # full disk, no permission: leave no half file behind
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise

    def _write_tmp(self, path: str, tmp: str) -> None:
        if path in self.raw_files:
            with open(tmp, "wb") as f:
                f.write(self.raw_files[path])
        else:
            self.flush_pending(path)
            kind, entries = self.cache[path]
            if kind:
                zlibnos.write_archive(tmp, zlibnos.header_of(path), entries)
            else:
                nos.write_archive(tmp, entries, nos.trailer(path))
            safety.verify(tmp, kind, entries)

    def save_all(self, rebuild_db: bool = True) -> None:
        done, rebuild = [], False
        if self.dirty and self.read_only_stop():
            return
        if self.dirty and not self.launcher_warning():
            return
        outside = [os.path.basename(p) for p in self.dirty if self.changed_outside(p)]
        if outside and not messagebox.askyesno("Changed by something else", M(
                f"Since it was read here, something else (a game update, the launcher, another program) has written:"
                f"\n\n{', '.join(outside)}\n\nSaving replaces that with your version. Save anyway?")):
            return
        for path in list(self.dirty):
            try:
                backup = path + ".bak"
                # an update replaced the file since our last save: the old .bak is from the previous game version
                if not os.path.exists(backup) or patchguard.is_replaced(CACHE, self.game_dir.get(), path):
                    shutil.copy2(path, backup)
                note = self._note_history(path)
                self._my_changes = None
                self._write(path, path)
                note()
                if os.path.dirname(os.path.abspath(path)) == os.path.abspath(self.game_dir.get()):
                    patchguard.note_saved(CACHE, self.game_dir.get(), path)
            except PermissionError:
                if safety.can_write(os.path.dirname(path)):
                    messagebox.showerror("Cannot save", f"{os.path.basename(path)} is in use or read-only.\n\n"
                                         "Close the game (and the launcher) and press Save again.")
                else:
                    messagebox.showerror("Cannot save", f"Windows does not let programs write into this folder:\n"
                                         f"{os.path.dirname(path)}\n\nStart the program as administrator, or copy the game "
                                         f"out of Program Files and choose the copy. Your changes are kept until then.")
                break
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Cannot save", f"{os.path.basename(path)}:\n\n{e}")
                break
            self.file_sigs[path] = safety.signature(path)
            self.steps_saved(path)
            done.append(os.path.basename(path))
            rebuild |= bool(re.match(r"NS(gtd|lang)Data", os.path.basename(path)))
            del self.dirty[path]
        self.update_dirty_bar()
        if done:
            if not self.dirty:
                self.unsaved_drop()
            self.status.set(f"Saved {', '.join(done)} (the original is kept as .bak)")
            if safety.game_running():
                self.status.set(T("Saved. The game is running now - it shows the changes after you start it again."))
            if rebuild_db and rebuild and self.db and not self.dirty:
                self.build_db()

    def launcher_warning(self) -> bool:
        """Once per game folder, before the first save: a client with the launcher may put its files back."""
        found = patchguard.launcher_files(self.game_dir.get())
        flag = os.path.join(CACHE, "launcher_" + os.path.basename(self.history_path())[8:-5] + ".ok")
        if not found or os.path.exists(flag):
            return True
        ok = messagebox.askokcancel(
            "Launcher", "This client has the Gameforge launcher files (" + ", ".join(found[:2]) + ").\n\n"
            "If you start the game through that launcher, it checks the files at start and puts the originals "
            "back - your changes would be gone. Changes stay when the client is started without that check "
            "(for example a private server client).\n\nThe tool notices when that happens and can put your "
            "changes in again (Tools - After a game update).\n\nSave now?")
        if ok:
            try:
                os.makedirs(CACHE, exist_ok=True)
                open(flag, "w").close()
            except OSError:
                pass
        return ok

    def history_path(self) -> str:
        return history.path_for(CACHE, self.game_dir.get())

    def _note_history(self, path: str):
        """Before a text archive is overwritten: which records and lines are about to change. Returns a function that
        writes them into the history - to be called when the save has worked."""
        nothing = lambda: None  # noqa: E731
        try:
            if path in self.raw_files or path not in self.cache or self.cache[path][0]:
                return nothing
            self.flush_pending(path)
            changes = history.diff_entries(list(nos.read_archive(path)), self.cache[path][1])
            note = "; ".join(dict.fromkeys(self.dirty.get(path, {}).get("what", [])))[:300]
        except Exception as e:  # noqa: BLE001  - the history must never stop a save
            print("history:", e)
            return nothing

        def write() -> None:
            try:
                history.add(self.history_path(), os.path.basename(path), changes, note)
            except Exception as e:  # noqa: BLE001
                print("history:", e)
        return write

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
            for k in [k for k in self.pending if k[0] == path]:
                del self.pending[k]
            del self.dirty[path]
        self.steps_forget()
        self.update_dirty_bar()
        self.unsaved_drop()
        self.files_changed()
        if self.db:
            self.load_db(self.db_dir, self.db_lang)
        self.status.set("Changes discarded.")

    def read_picture_file(self, title: str):
        path, self._dropped_picture = getattr(self, "_dropped_picture", ""), ""
        path = path or filedialog.askopenfilename(title=title, filetypes=[("Pictures", "*.png *.bmp"), ("All files", "*.*")])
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
            if not messagebox.askyesno("Different size", f"The picture in the game is {cur[0]} x {cur[1]} px, "
                                       f"yours is {w} x {h} px.\n\nResize yours to fit?"):
                return False
            w, h, rgba = pictools.smooth(w, h, rgba, cur[0], cur[1])
        try:
            zlibnos.set_data(e, zlibnos.encode_image(kind, old, w, h, rgba))
        except ValueError as ex:
            messagebox.showerror("Cannot replace", str(ex))
            return False
        self.mark_dirty(path, f"picture #{e.id}")
        return True

    def replace_frame(self, path: str, e, index: int, picture=None) -> bool:
        """Swap one frame of a sprite entry for a PNG/BMP of any size (its place on the sprite is kept)."""
        fr = zlibnos.frames(e.data())
        if not (0 <= index < len(fr)):
            return False
        dec = picture or self.read_picture_file(f"New picture for frame {index + 1} of sprite #{e.id} - "
                                                f"{fr[index][0]} x {fr[index][1]} px")
        if not dec:
            return False
        w, h, rgba = dec
        self.frame_before(path, e.id, index, fr[index])
        fr[index] = (w, h, fr[index][2], fr[index][3], rgba)
        try:
            zlibnos.set_data(e, zlibnos.encode_frames(fr))
        except ValueError as ex:
            messagebox.showerror("Cannot replace", str(ex))
            return False
        self.mark_dirty(path, f"frame {index + 1} of sprite #{e.id}")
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
            kind_txt = "images" if self.ex_kind in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS else "compressed data"
            self.chip(self.ex_chips, kname, BLUE).pack(side="left", padx=3)
            self.chip(self.ex_chips, kind_txt, GREEN if kind_txt == "images" else DIM).pack(side="left", padx=3)
        else:
            size = sum(len(e.data) for e in self.ex_entries)
            self.chip(self.ex_chips, "text archive", GREEN).pack(side="left", padx=3)
        self.chip(self.ex_chips, M(f"{len(self.ex_entries)} files")).pack(side="left", padx=3)
        self.chip(self.ex_chips, human(size)).pack(side="left", padx=3)
        self.ex_changed = self.changed_since_backup(self.ex_path, self.ex_kind, self.ex_entries)
        if self.ex_changed:
            self.chip(self.ex_chips, M(f"{len(self.ex_changed)} changed by you"), ACCENT).pack(side="left", padx=3)
        self.ex_name.configure(text=f"  {name}", fg=TEXT, image=self.ic("archive", 24), compound="left")
        self.fill_explorer()
        self.status.set(f"Opened {self.ex_path}")
        goto, self._ex_goto = getattr(self, "_ex_goto", None), None
        if goto and not self.ex_kind:
            for i, e in enumerate(self.ex_entries):
                if e.name == goto[0] and self.ex_tree.exists(str(i)):
                    self.ex_tree.selection_set(str(i))
                    self.ex_tree.see(str(i))

                    def mark(line=goto[1]):
                        self.pv_text.see(f"{line}.0")
                        self.pv_text.tag_configure("hit", background="#5a4a1c", foreground="#ffffff")
                        self.pv_text.tag_add("hit", f"{line}.0", f"{line}.end")
                    self.after(400, mark)
                    break

    def changed_since_backup(self, path: str, kind: int, entries) -> set:
        """Entries (names or ids) that differ from the .bak next to the archive: what you changed in it."""
        bak = path + ".bak"
        if not os.path.isfile(bak):
            return set()
        try:
            if kind:
                _, old = zlibnos.read_archive(bak)
                before = {e.id: e.raw for e in old}
                return {e.id for e in entries if before.get(e.id) != e.raw}
            before = {e.name: e.data for e in nos.read_archive(bak)}
            return {e.name for e in entries if before.get(e.name) != e.data}
        except Exception:  # noqa: BLE001
            return set()

    def fill_explorer(self) -> None:
        t = self.ex_tree
        t.tag_configure("mine", foreground=ACCENT)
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
            key = e.id if self.ex_kind else e.name
            mine = key in getattr(self, "ex_changed", set())
            tags = (("odd",) if n % 2 else ()) + (("mine",) if mine else ())
            t.insert("", "end", iid=str(i), image=self.ic(icon, 18), tags=tags,
                     values=(e.id if self.ex_kind else e.number, typ + (" ✎" if mine else ""), human(size), label))
            n += 1
            if n >= 20000:
                break

    def preview(self) -> None:
        self.flush_pending(self.ex_path)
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
            self._pv_data = e.data
            self.pv_nl = "\r\n" if b"\r\n" in raw else "\r" if b"\r" in raw else "\n"
            text = raw.decode(text_encoding(e.name, self.ex_path), "replace").replace("\r\n", "\n").replace("\r", "\n")
            self.pv_title.configure(text=f"{e.name}   ·   {text.count(chr(10)) + 1:,} lines   ·   editable")
            self.pv_apply.pack(side="left")
            self.pv_import.pack(side="left", padx=6)
            self.pv_apply.state(["disabled"])
            self._show_text(text)
            self.pv_text.edit_modified(False)
            return
        data = e.data()
        img = zlibnos.image(self.ex_kind, data) if self.ex_kind in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS else None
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
        enc = text_encoding(e.name, self.ex_path)
        try:
            plain = text.replace("\n", self.pv_nl).encode(enc)
        except UnicodeEncodeError as ex:
            bad = text[ex.start:ex.end]
            messagebox.showerror("Character not allowed", f"The game file uses the {enc} code page and "
                                 f"cannot store “{bad}”. Use another character.")
            return
        self.flush_pending(self.ex_path)
        if getattr(self, "_pv_data", e.data) != e.data and not messagebox.askyesno(
                "File changed", "This file was changed in another part of the program after you opened it here. "
                "Your text here does not have those changes. Replace them?"):
            return
        e.data = self._pv_data = nos.encode(e.is_dat, plain)
        self.raw_edit(self.ex_path, e.name)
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
            self.raw_edit(self.ex_path, e.name)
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
                    img = zlibnos.image(kind, data) if kind in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS else None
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
        tk.Label(bar, text=T("Archive"), bg=BG, fg=DIM).pack(side="left")
        self.ga_pick = ttk.Combobox(bar, state="readonly", width=24)
        self.ga_pick.bind("<<ComboboxSelected>>", lambda e: self.gallery_open(self.ga_pick.get()))
        self.ga_pick.pack(side="left", padx=8)
        tk.Label(bar, image=self.ic("search", 18), bg=BG).pack(side="left", padx=(14, 4))
        self.ga_filter = tk.StringVar()
        self.ga_filter_entry = ttk.Entry(bar, textvariable=self.ga_filter, width=22)
        self.ga_filter_entry.pack(side="left")
        self.ga_filter.trace_add("write", lambda *_: self.gallery_filter())
        tk.Label(bar, text=T("id or item name"), bg=BG, fg=FAINT, font=(UI, 9)).pack(side="left", padx=6)
        self.ga_page_lbl = tk.Label(bar, text="", bg=BG, fg=DIM, font=(UI, 10, "bold"))
        nxt = ttk.Button(bar, text=T("▶"), width=3, command=lambda: self.gallery_page(1), style="Ghost.TButton")
        prv = ttk.Button(bar, text=T("◀"), width=3, command=lambda: self.gallery_page(-1), style="Ghost.TButton")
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
        self.ga_big = tk.Canvas(side, bg=_c("#16181d"), height=260, highlightthickness=0)
        self.ga_big.pack(fill="x", padx=12, pady=12)
        self.ga_info = tk.Label(side, text=T("Click a picture"), bg=PANEL, fg=TEXT, font=(UI, 12, "bold"),
                                anchor="w", justify="left")
        self.ga_info.pack(fill="x", padx=14)
        self.ga_sub = tk.Label(side, text="", bg=PANEL, fg=DIM, font=(UI, 9), anchor="w", justify="left",
                               wraplength=290)
        self.ga_sub.pack(fill="x", padx=14, pady=(2, 10))
        self.ga_frames_box = tk.Frame(side, bg=PANEL)
        self.button(self.ga_frames_box, "◀", lambda: self.gallery_frame(-1), None, "Small.TButton").pack(side="left")
        self.ga_play_btn = self.button(self.ga_frames_box, "Play", self.gallery_play, None, "Small.TButton")
        self.ga_play_btn.pack(side="left", padx=4)
        self.button(self.ga_frames_box, "▶", lambda: self.gallery_frame(1), None, "Small.TButton").pack(side="left")
        self.ga_frame_lbl = tk.Label(self.ga_frames_box, text="", bg=PANEL, fg=DIM, font=(UI, 9))
        self.ga_frame_lbl.pack(side="left", padx=8)
        self.ga_frames, self.ga_frame_no, self._ga_playing = None, 0, False
        btns = tk.Frame(side, bg=PANEL)
        btns.pack(side="bottom", fill="x", padx=12, pady=12)
        self.button(btns, "Save PNG…", self.gallery_save_one, "export", "Ghost.TButton").pack(
            side="left", fill="x", expand=True, padx=(0, 4))
        self.button(btns, "Replace…", self.gallery_replace, "image", "Accent.TButton").pack(
            side="left", fill="x", expand=True, padx=(4, 0))
        gm = self.button(side, "Colour, own frames ▾", None, None, "Small.TButton")
        gm.configure(command=lambda: self.gallery_more_menu(gm))
        gm.pack(side="bottom", fill="x", padx=12, pady=(0, 6))
        self.ga_add_btn = self.button(side, "Add a new icon…", self.gallery_add_icon, None, "Small.TButton")
        self.ga_add_btn.pack(side="bottom", fill="x", padx=12)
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
        files = [f for f in self.archives() if re.match(r"^NS(ip|tp|tpe|tpu|4Bb|tc|mp|pp)Data", f)]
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
        def work(p):
            res = self._read_any(p)[1:]
            self.ga_anims = sprites.for_archive(p) if res[0] in zlibnos.SPRITE_KINDS else None
            return res
        self.ga_anims = None
        self.run_bg("gallery", work, path)

    def _done_gallery(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Cannot open", f"Not an image archive.\n\n{err}")
            return
        kind, entries = result
        if kind not in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS:
            messagebox.showinfo("No pictures", "This archive has no pictures - open it in the Explorer.")
            return
        self.ga_kind, self.ga_all = kind, entries
        if kind == 24:
            self.icon_archive = (kind, {e.id: e for e in entries})
        self.ga_filter.set(getattr(self, "_ga_want", "") or "")
        self._ga_want = ""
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
        job, seen = self._ga_job, self.__dict__.setdefault("_ga_seen", {})

        def draw(i: int = 0) -> None:
            if job != self._ga_job:
                return
            until, k = time.perf_counter() + .03, i          # a slice of time, not of pictures: a large one takes long
            while k < len(items) and (k == i or time.perf_counter() < until):
                e = items[k]
                x, y = 6 + (k % cols) * cw, 6 + (k // cols) * chh
                tag = f"t{k}"
                c.create_rectangle(x + 3, y + 3, x + cw - 3, y + chh - 3, fill=_c("#20242c"), outline=_c("#20242c"),
                                   width=2, tags=(tag, f"bg{k}"))
                key = (self.ga_path, e.id, box, zlib.crc32(e.raw))
                img, p = seen.get(key, (None, None))
                if key not in seen:
                    try:
                        full = zlibnos.image(self.ga_kind, e.data())
                    except Exception:  # noqa: BLE001
                        full = None
                    img = full[:2] if full else None
                    p = self.photo(*full, box) if full and full[0] and full[1] else None
                    seen[key] = img, p
                    while len(seen) > 500:
                        seen.pop(next(iter(seen)))
                if p:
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
                k += 1
            if k < len(items):
                self.after(1, lambda: draw(k))
        draw()

    def gallery_select(self, e, k: int) -> None:
        c = self.ga_canvas
        for item in c.find_withtag("selbox"):
            c.itemconfigure(item, outline=_c("#20242c"))
            c.dtag(item, "selbox")
        for item in c.find_withtag(f"bg{k}"):
            c.itemconfigure(item, outline=ACCENT)
            c.addtag_withtag("selbox", item)
        self._ga_playing = False
        self.ga_frames = None
        self.ga_frames_box.pack_forget()
        if self.ga_kind in zlibnos.SPRITE_KINDS:
            bw, bh, pics = zlibnos.compose(zlibnos.frames(e.data()))
            if not pics:
                return
            self.ga_frames, self.ga_frame_no = (bw, bh, pics, e.id), 0
            anims = self.ga_anims.of(e.id) if getattr(self, "ga_anims", None) else []
            anims = [a for a in anims if max(a[1]) < len(pics)]
            self.ga_order = anims[0] if anims else None
            self.ga_frames_box.pack(fill="x", padx=14, pady=(0, 8), after=self.ga_sub)
            self.ga_play_btn.configure(text=T("Play"))
            self.ga_sel_entry = (e, k)
            self.gallery_frame(0)
            self.ga_info.configure(text=f"Sprite #{e.id}")
            self.ga_sub.configure(text=f"#{e.id}   ·   {len(pics)} frames   ·   {bw} × {bh} px   ·   "
                                       f"{zlibnos.KINDS.get(self.ga_kind, '')}   ·   {human(e.size)}")
            self.ga_used.delete("1.0", "end")
            if self.ga_order:
                self.ga_used.insert("end", M(f"Animation #{self.ga_order[0]}: {len(self.ga_order[1])} steps") +
                                    (M(", loops") if self.ga_order[2] else "") + "\n" +
                                    M("Play shows the frames in the order the game uses.") + "\n\n")
            self.ga_used.insert("end", M("One entry holds the frames of one look. Replace… swaps the frame you "
                                         "see for your own PNG."))
            return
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

    def gallery_add_icon(self, picture=None, number=None):
        """New entry in NSipData under a free number, from a PNG/BMP."""
        if self.ga_kind != 24:
            messagebox.showinfo("New icon", "Open NSipData.NOS in the Gallery first - new icons go there.")
            return None
        ids = {e.id for e in self.ga_all}
        dec = picture or self.read_picture_file("Picture for the new icon (icons in the game are 32 x 32 px)")
        if not dec:
            return None
        w, h, rgba = dec
        if number is None:
            number = max(ids) + 1
        if number in ids:
            messagebox.showerror("Number", "Use a whole number that is not taken yet.")
            return None
        like = self.ga_all[0]
        raw = zlibnos.encode_frames([(w, h, 0, 0, rgba)])
        e = zlibnos.ZEntry(id=number, date=like.date, size=0, packed=0, compressed=like.compressed, raw=b"")
        zlibnos.set_data(e, raw)
        zlibnos.place(self.ga_all, e)
        if self.icon_archive:
            self.icon_archive[1][number] = e
        self.mark_dirty(self.ga_path, f"new icon #{number}")
        self.ga_filter.set(str(number))
        self.gallery_filter()
        self.status.set(f"New icon #{number} - type this number as Icon number in an item.")
        return number

    def gallery_frame(self, step: int) -> None:
        if not self.ga_frames:
            return
        bw, bh, pics, eid = self.ga_frames
        self.ga_frame_no = (self.ga_frame_no + step) % len(pics)
        px = pics[self.ga_frame_no]
        self.ga_sel = (bw, bh, px, f"{self.ga_name[:-4]}_{eid}_{self.ga_frame_no}.png")
        self.ga_big.update_idletasks()
        self._draw_image(self.ga_big, bw, bh, px)
        self.ga_frame_lbl.configure(text=f"{self.ga_frame_no + 1} / {len(pics)}")

    def gallery_play(self) -> None:
        if not self.ga_frames:
            return
        self._ga_playing = not self._ga_playing
        self.ga_play_btn.configure(text=T("Stop") if self._ga_playing else T("Play"))
        frames = self.ga_frames
        order = (getattr(self, "ga_order", None) or (0, None, True))[1]
        pos = [0]

        def tick():
            if self._ga_playing and self.ga_frames is frames and self.current == "gallery":
                if order:
                    self.ga_frame_no = order[pos[0] % len(order)]
                    pos[0] += 1
                    self.gallery_frame(0)
                else:
                    self.gallery_frame(1)
                self.after(110, tick)
            elif self.ga_frames is frames:
                self._ga_playing = False
                self.ga_play_btn.configure(text=T("Play"))
        if self._ga_playing:
            tick()

    def gallery_replace(self) -> None:
        sel = getattr(self, "ga_sel_entry", None)
        if not sel:
            messagebox.showinfo("Replace", "Click a picture first.")
            return
        if self.ga_kind in zlibnos.SPRITE_KINDS:
            e, k = sel
            if self.replace_frame(self.ga_path, e, self.ga_frame_no):
                no = self.ga_frame_no
                self.gallery_layout()
                self.after(300, lambda: (self.gallery_select(e, k), self.gallery_frame(no)))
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
                            "Objects, light, fog and walkable cells.")
        self.button(right, "Undo", self.map_undo, None, "Ghost.TButton").pack(side="right", padx=(8, 0))
        self.button(right, "Load maps", self.maps_load, "open", "Accent.TButton").pack(side="right")
        self.button(right, "3D map", self.open_map3d, "model", "Ghost.TButton").pack(side="right", padx=(0, 8))
        self.button(right, "Overview", self.maps_overview, None, "Ghost.TButton").pack(side="right", padx=(0, 8))
        mb = self.button(right, "More ▾", None, None, "Ghost.TButton")
        mb.configure(command=lambda: self.maps_menu(mb))
        mb.pack(side="right", padx=(0, 8))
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
        self.mp_list.heading("id", text=T("id"))
        self.mp_list.heading("name", text=T("map"))
        self.mp_list.column("id", width=46, stretch=False)
        self.mp_list.column("name", width=140)
        bar = ttk.Scrollbar(lb, orient="vertical", command=self.mp_list.yview)
        self.mp_list.configure(yscrollcommand=bar.set)
        self.mp_list.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.mp_list.tag_configure("odd", background=_c("#1f232b"))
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
        self.mp_tools = tools
        self.mp_brushbox = tk.Frame(mid, bg=BG)
        tk.Label(self.mp_brushbox, text=T("Brush"), bg=BG, fg=DIM).pack(side="left", padx=(0, 2))
        self.mp_brush = ttk.Combobox(self.mp_brushbox, state="readonly", width=11,
                                     values=["Block", "Walkable", "Safe zone (no aggro)", "Remove safe zone",
                                             "Path test"])
        self.mp_brush.current(0)
        self.mp_brush.pack(side="left")
        tk.Label(self.mp_brushbox, text=T("Size"), bg=BG, fg=DIM).pack(side="left", padx=(6, 2))
        self.mp_bsize = tk.Spinbox(self.mp_brushbox, from_=0, to=30, width=3, bg=FIELD, fg=TEXT,
                                   buttonbackground=FIELD, relief="flat", insertbackground=TEXT)
        self.mp_bsize.delete(0, "end")
        self.mp_bsize.insert(0, "1")
        self.mp_bsize.pack(side="left")
        tk.Label(self.mp_brushbox, text=T("Shape"), bg=BG, fg=DIM).pack(side="left", padx=(6, 2))
        self.mp_shape = ttk.Combobox(self.mp_brushbox, state="readonly", width=8,
                                     values=[T("Free"), T("Rectangle"), T("Circle"), T("Line")])
        self.mp_shape.current(0)
        self.mp_shape.pack(side="left")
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
        c.bind("<Motion>", self._map_coords)
        self.bind_all("<Control-z>", lambda e: self.map_undo() if self.current == "maps" else (
            self.undo_record() if self.current == "database" and not isinstance(e.widget, (tk.Text, tk.Entry)) else None))
        self.bind_all("<Control-Shift-Z>", lambda _e: self.steps_back_one())
        self.bind_all("<Control-y>", lambda e: self.redo_record() if self.current == "database" and not isinstance(
            e.widget, (tk.Text, tk.Entry)) else None)
        hint_row = tk.Frame(mid, bg=BG)
        hint_row.pack(fill="x", pady=(6, 0))
        self.mp_coord = tk.Label(hint_row, text="", bg=BG, fg=ACCENT, font=(UI, 9, "bold"))
        self.mp_coord.pack(side="right", padx=(8, 0))
        self.mp_hint = tk.Label(hint_row, text="", bg=BG, fg=FAINT, font=(UI, 9), anchor="w")
        self.mp_hint.pack(side="left", fill="x", expand=True)

        # side panel: map + scene
        self.mp_title = tk.Label(side, text=T("No map"), bg=PANEL, fg=TEXT, font=(UI, 13, "bold"), anchor="w",
                                 wraplength=320, justify="left")
        self.mp_title.pack(fill="x", padx=14, pady=(14, 0))
        self.mp_info = tk.Label(side, text=T("Load the maps, then pick one on the left."), bg=PANEL, fg=DIM,
                                font=(UI, 9), anchor="w", justify="left", wraplength=320)
        self.mp_info.pack(fill="x", padx=14, pady=(2, 8))
        tk.Label(side, text=T("SCENE"), bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14)
        sc = tk.Frame(side, bg=PANEL)
        sc.pack(fill="x", padx=14, pady=4)
        self.mp_sw = {}
        for i, (key, label) in enumerate((("ambient", "Shadow"), ("diffuse", "Sun"),
                                          ("fog_color", "Fog"))):
            tk.Label(sc, text=T(label), bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=0, column=i * 2, sticky="w", pady=2)
            sw = tk.Label(sc, text=T("    "), bg="#000000", relief="flat", cursor="hand2",
                          highlightthickness=1, highlightbackground=LINE)
            sw.grid(row=0, column=i * 2 + 1, sticky="w", padx=(4, 10))
            sw.bind("<Button-1>", lambda e, k=key: self.map_pick_color(k))
            self.mp_sw[key] = sw
        self.mp_vars = {}
        for i, (key, label, lo, hi) in enumerate((("fog_start", "Fog start", 0, 255), ("fog_end", "Fog end", 0, 255),
                                                  ("pitch", "Tilt °", -90, 90),
                                                  ("yaw", "Turn °", -180, 180)), start=3):
            r, col = 3 + (i - 3) // 2, ((i - 3) % 2) * 2
            tk.Label(sc, text=T(label), bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=r, column=col, sticky="w", pady=2)
            v = tk.StringVar()
            tk.Spinbox(sc, from_=lo, to=hi, textvariable=v, width=4, bg=FIELD, fg=TEXT, buttonbackground=FIELD,
                       relief="flat", insertbackground=TEXT).grid(row=r, column=col + 1, sticky="w", padx=(4, 10),
                                                                  pady=2)
            self.mp_vars[key] = v
        self.button(side, "Apply scene", self.map_apply_scene, "ok", "Ghost.TButton").pack(anchor="w", padx=14,
                                                                                           pady=(4, 8))
        tk.Frame(side, bg=LINE, height=1).pack(fill="x", padx=14, pady=4)
        tk.Label(side, text=T("SELECTED OBJECT"), bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14)
        self.mp_obj = tk.Label(side, text=T("click an object on the map"), bg=PANEL, fg=DIM, font=(UI, 9),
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
        tk.Label(of, text=T("size"), bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=1, column=0, sticky="w", pady=4)
        self.mp_ov["scale"] = tk.StringVar()
        ttk.Entry(of, textvariable=self.mp_ov["scale"], width=6).grid(row=1, column=1, sticky="w", padx=(2, 6))
        tk.Label(of, text=T("colour"), bg=PANEL, fg=DIM, font=(UI, 9)).grid(row=1, column=2, columnspan=2, sticky="e")
        self.mp_ocol = tk.Label(of, text=T("      "), bg="#000000", cursor="hand2", highlightthickness=1,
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
        r3 = tk.Frame(side, bg=PANEL)
        r3.pack(fill="x", padx=14, pady=(0, 10))
        self.button(r3, "Copy", self.map_copy, None, "Small.TButton").pack(side="left")
        self.button(r3, "Paste (any map)", self.map_paste, None, "Small.TButton").pack(
            side="left", padx=6)
        self.mp_clip = None
        self.mp_grid_on = tk.BooleanVar(value=True)
        tk.Checkbutton(side, text=T("Show the walk grid under objects"), variable=self.mp_grid_on,
                       command=lambda: self.map_draw(), bg=PANEL, fg=TEXT, selectcolor=FIELD, activebackground=PANEL,
                       activeforeground=TEXT, highlightthickness=0, bd=0, font=(UI, 10)).pack(
            anchor="w", padx=14, pady=(0, 2))
        self.mp_pic_on, self.mp_marks_on, self.mp_snap_on = (tk.BooleanVar(value=False), tk.BooleanVar(value=True),
                                                             tk.BooleanVar(value=False))
        self.mp_multi, self._mp_pic, self._mp_ruler, self.mp_compare_marks = [], None, None, None
        for text, var, cmd in (("Picture of the map under objects", self.mp_pic_on, self.map_picture_toggle),
                               ("Portals, monsters and NPCs of the server", self.mp_marks_on, self.map_draw),
                               ("Snap moved objects to cells", self.mp_snap_on, None)):
            tk.Checkbutton(side, text=T(text), variable=var, command=cmd, bg=PANEL, fg=TEXT, selectcolor=FIELD,
                           activebackground=PANEL, activeforeground=TEXT, highlightthickness=0, bd=0,
                           font=(UI, 10)).pack(anchor="w", padx=14, pady=(0, 2))
        tk.Label(side, text=T("Drag on an empty place: select with a box.\nCtrl + click: several objects.\nShift + drag: measure."), bg=PANEL, fg=FAINT,
                 font=(UI, 9), justify="left").pack(anchor="w", padx=14, pady=(2, 10))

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

    def maps_refresh(self) -> None:
        """After files were put back or replaced: the map page must work on what is in the files now, or its next
        edits would never reach the save."""
        if not getattr(self, "mp_entries_stu", None):
            return
        mid, mode = self.mp_id, self.mp_mode.get()
        try:
            got = [self._read_any(p) if os.path.isfile(p) else (p, 0, []) for p in (self.mp_stu_path, self.mp_tc_path)]
        except Exception as e:  # noqa: BLE001
            self.mp_entries_stu, self.mp_entries_tc, self.mp_scene = {}, {}, None
            self.map_draw()
            self.status.set(str(e))
            return
        self.mp_undo.clear()
        self.mp_sel, self.mp_multi = None, []
        self._done_maps(got, None)
        if mid in self.mp_entries_stu:
            self.map_open(mid)
        else:
            self.mp_id = self.mp_scene = self.mp_cells = None
        self.map_mode(mode)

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

    def map_info_show(self) -> None:
        objs = self.mp_scene.objects()
        self.mp_title.configure(text=f"{self._map_name(self.mp_id) or T('Map')}  #{self.mp_id}")
        cells = M(f"{self.mp_cells.w} × {self.mp_cells.h} cells") if self.mp_cells else T("no cell grid")
        self.mp_info.configure(text=M(f"{len(objs):,} objects") + " · " + M(f"{len(self.mp_scene.keys)} models") + " · " + cells)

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
        self.m3_touch()
        self.mp_multi, self.mp_compare_marks = [], None
        if getattr(self, "_mp_pic", None) and self._mp_pic["map"] != mid:
            self._mp_pic = None
            self.mp_pic_on.set(False)
        self.map_info_show()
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
            self.mp_brushbox.pack(fill="x", pady=(0, 8), after=self.mp_tools)
            items = (("walkable", "#ded6be"), ("blocked", "#343842"), ("safe zone", "#96d6a0"))
            self.mp_hint.configure(text=T("Left drag: paint · right drag: pan · wheel: zoom · Ctrl+Z: undo"))
        else:
            self.mp_brushbox.pack_forget()
            items = (("static", "#6b7fa8"), ("animated", "#5fa86b"), ("effect", "#b07fd0"), ("walkable", "#6a6454"))
            self.mp_hint.configure(text=T("Click: select · drag: move · right drag: pan · wheel: zoom · Ctrl+Z: undo"))
        for t, col in items:
            tk.Label(self.mp_legend, text=T("■"), fg=col, bg=BG, font=(UI, 12)).pack(side="left")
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
                self.mp_view = [cw / 2 - (x0 + x1) / 2 * s, ch / 2 - (z0 + z1) / 2 * s, s]
        if self.mp_cells:
            z = max(1, min(12, min((cw - 20) // self.mp_cells.w, (ch - 20) // self.mp_cells.h)))
            self.mp_cell_zoom = z
            self.mp_cell_off = [(cw - self.mp_cells.w * z) // 2, (ch - self.mp_cells.h * z) // 2]
        self.map_draw()

    def _w2s(self, x: float, z: float) -> tuple[float, float]:
        ox, oy, s = self.mp_view
        return ox + x * s, oy + z * s      # z grows downwards, like the walk grid and the minimap

    def _s2w(self, sx: float, sy: float) -> tuple[float, float]:
        ox, oy, s = self.mp_view
        return (sx - ox) / s, (sy - oy) / s

    def map_draw(self) -> None:
        c = self.mp_canvas
        c.delete("all")
        self.mp_items = {}
        if not self.mp_scene:
            c.create_text(30, 30, anchor="nw", fill="#a5acb8", font=(UI, 11),
                          text=T("Press  Load maps , then choose a map from the list."))
            return
        if self.mp_mode.get() == "cells":
            self._map_draw_cells()
            return
        cols = {1: ("#4f5f80", "#6b7fa8"), 2: ("#3f7a4b", "#5fa86b"), 3: ("#7a4f96", "#b07fd0")}
        objs = [t for t in self.mp_scene.objects() if self.map_layer_shows(t[0])]
        b = self.mp_scene.scene_bounds
        self.map_picture_snap()
        with_pic = self.map_picture_draw()
        if not with_pic:
            self._map_underlay()
        x0, y0 = self._w2s(b[0], b[2])
        x1, y1 = self._w2s(b[3], b[5])
        c.create_rectangle(x0, y0, x1, y1, outline="#2a2f38", dash=(4, 4))
        area_all = max((b[3] - b[0]) * (b[5] - b[2]), 1)
        objs.sort(key=lambda t: -(t[0].bounds[3] - t[0].bounds[0]) * (t[0].bounds[5] - t[0].bounds[2]))
        ox, oy, k = self.mp_view
        dots, make = " -stipple gray12" if with_pic else "", []      # over the picture the boxes are see-through, so the map itself stays visible
        name = f"{c._w} create rectangle"
        for n, _sib, _chain in objs:
            _i, _c, wx0, _y0, wz0, wx1, _y1, wz1 = n.geom[:8]
            ax, ay, bx, by = ox + wx0 * k, oy + wz0 * k, ox + wx1 * k, oy + wz1 * k
            if (bx - ax) * (by - ay) > 1600 or (wx1 - wx0) * (wz1 - wz0) > area_all * 0.02:
                make.append(f"{name} {ax:.1f} {ay:.1f} {bx:.1f} {by:.1f} -outline #2a303b")
                continue
            if bx - ax < 3:
                px, py = ox + n.geom[12] * k, oy + n.geom[14] * k
                ax, ay, bx, by = px - 1.5, py - 1.5, px + 1.5, py + 1.5
            fill, line = cols.get(n.kind, ("#555", "#777"))
            make.append(f"{name} {ax:.1f} {ay:.1f} {bx:.1f} {by:.1f} -outline {line} -fill {fill}{dots}")
        if make:                                             # one call for all of them: the canvas numbers its items one after another
            last = int(c.tk.eval("\n".join(make)))
            self.mp_items = dict(zip(range(last - len(make) + 1, last + 1), objs))
        self.map_marks_draw()
        self.map_compare_draw()
        self._map_mark_sel()

    def _map_underlay(self) -> None:
        """Walk grid under the objects: shows where players can walk while you place things."""
        self._mp_under = None
        if not (self.mp_cells and self.mp_grid_on.get()):
            return
        c = self.mp_canvas
        cw, ch = max(c.winfo_width(), 300), max(c.winfo_height(), 300)
        ox, oy, s = self.mp_view
        ppc = s / maps.CELLS_PER_UNIT
        gw, gh = self.mp_cells.w * ppc, self.mp_cells.h * ppc
        # the part of the grid in view plus half a screen around it, so panning rarely needs a redraw
        ax, ay = max(ox, -cw // 2), max(oy, -ch // 2)
        bx, by = min(ox + gw, cw + cw // 2), min(oy + gh, ch + ch // 2)
        w, h = int(bx - ax), int(by - ay)
        if w < 2 or h < 2:
            return
        data = maps.underlay_png(self.mp_cells, ppc, int(ax - ox), int(ay - oy), w, h)
        self._mp_under_img = tk.PhotoImage(data=base64.b64encode(data).decode())
        c.create_image(int(ax), int(ay), anchor="nw", image=self._mp_under_img, tags="under")
        c.tag_lower("under")
        self._mp_under = [ax, ay, bx, by, ox + gw, oy + gh]

    def _map_under_check(self) -> None:
        """After panning: redraw when the view has left the part of the grid that was painted."""
        u = getattr(self, "_mp_under", None)
        if not u or self.mp_mode.get() != "objects":
            return
        c = self.mp_canvas
        cw, ch = c.winfo_width(), c.winfo_height()
        ox, oy = self.mp_view[0], self.mp_view[1]
        gx1, gy1 = u[4], u[5]
        need = (max(ox, 0), max(oy, 0), min(gx1, cw), min(gy1, ch))
        if need[0] < need[2] and need[1] < need[3] and (
                need[0] < u[0] - 1 or need[1] < u[1] - 1 or need[2] > u[2] + 1 or need[3] > u[3] + 1):
            self.map_draw()

    def _map_mark_sel(self) -> None:
        c = self.mp_canvas
        c.delete("sel")
        if not self.mp_sel:
            return
        self.map_mark_multi()
        n = self.mp_sel[0]
        mn = n.bounds
        ax, ay = self._w2s(mn[0], mn[2])
        bx, by = self._w2s(mn[3], mn[5])
        c.create_rectangle(ax - 2, ay - 2, bx + 2, by + 2, outline=ACCENT, width=2, tags="sel")
        px, py = self._w2s(n.pos[0], n.pos[2])
        c.create_oval(px - 4, py - 4, px + 4, py + 4, fill=ACCENT, outline="", tags="sel")

    def _map_draw_cells(self) -> None:
        c = self.mp_canvas
        if not self.mp_cells:
            c.create_text(30, 30, anchor="nw", fill="#a5acb8", font=(UI, 11), text=T("This map has no cell grid."))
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
            self.mp_view = [e.x - wx * s, e.y - wz * s, s]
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
            u = getattr(self, "_mp_under", None)
            if u:
                for i in (0, 2, 4):
                    u[i] += dx
                    u[i + 1] += dy
        self.mp_canvas.move("all", dx, dy)
        self._map_under_check()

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
                if self._map_shape() != "free":
                    self._mp_shape_start = self._map_cell_at(e)
                    return
                self._map_paint(e)
            return
        if self.map_ruler(e, "down"):
            return
        hits = [i for i in self.mp_canvas.find_overlapping(e.x - 2, e.y - 2, e.x + 2, e.y + 2) if i in self.mp_items]
        if hits:
            def _area(i):
                x0, y0, x1, y1 = self.mp_canvas.coords(i)
                return (x1 - x0) * (y1 - y0)
            first = self.mp_items[min(hits, key=_area)]
        else:
            first = None
        if self.map_click_select(e, first):
            return
        if not hits:
            self.mp_sel = None
            self.map_box(e, "down")
            self._map_mark_sel()
            self._map_obj_to_panel()
            return

        def area(i):
            x0, y0, x1, y1 = self.mp_canvas.coords(i)
            return (x1 - x0) * (y1 - y0)
        best = min(hits, key=area)
        if self.mp_multi:                                    # clicked one of several: keep the group, drag it
            group = self.map_selected()
            hit = self.mp_items[best]
            self.mp_sel = hit
            self.mp_multi = [t for t in group if t[0] is not hit[0]]
        else:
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
            if self.mp_cells and getattr(self, "_mp_shape_start", None):
                self._map_shape_preview(e)
            elif self.mp_cells:
                self._map_paint(e)
            return
        if self.map_ruler(e, "drag") or self.map_box(e, "drag"):
            return
        if not self._mp_drag:
            return
        sx, sy, lx, ly, item = self._mp_drag
        if self.mp_multi:
            ids = {id(t[0]) for t in self.mp_multi}
            for it, t in self.mp_items.items():
                if id(t[0]) in ids:
                    self.mp_canvas.move(it, e.x - lx, e.y - ly)
        self.mp_canvas.move(item, e.x - lx, e.y - ly)
        self.mp_canvas.move("sel", e.x - lx, e.y - ly)
        self._mp_drag = (sx, sy, e.x, e.y, item)

    def _map_up(self, e) -> None:
        if self.mp_mode.get() == "cells" and self.mp_brush.get() == "Path test":
            return
        if self.mp_mode.get() == "cells":
            start = getattr(self, "_mp_shape_start", None)
            if self.mp_cells and start:
                self._mp_shape_start = None
                self.mp_canvas.delete("shape")
                x1, y1 = self._map_cell_at(e)
                mode = {"Block": "block", "Walkable": "walk", "Safe zone (no aggro)": "safe",
                        "Remove safe zone": "unsafe"}[self.mp_brush.get()]
                try:
                    r = int(self.mp_bsize.get())
                except ValueError:
                    r = 1
                self._mp_painted = maps.paint_shape(self.mp_cells, self._map_shape(), *start, x1, y1, mode, r)
            if self.mp_cells and getattr(self, "_mp_painted", 0):
                self._map_commit_cells()
            return
        if self.map_ruler(e, "up") or self.map_box(e, "up"):
            return
        if not self._mp_drag or not self.mp_sel:
            self._mp_drag = None
            return
        sx, sy, _, _, _ = self._mp_drag
        self._mp_drag = None
        if abs(e.x - sx) + abs(e.y - sy) < 3:
            return
        s = self.mp_view[2]
        self.map_move_selected((e.x - sx) / s, (e.y - sy) / s)
        self._map_obj_to_panel()

    def _map_shape(self) -> str:
        return {T("Rectangle"): "rect", T("Circle"): "circle", T("Line"): "line"}.get(
            getattr(self, "mp_shape", None) and self.mp_shape.get(), "free")

    def _map_shape_preview(self, e) -> None:
        c, z = self.mp_canvas, self.mp_cell_zoom
        ox, oy = self.mp_cell_off
        (a, b), (x, y) = self._mp_shape_start, self._map_cell_at(e)
        c.delete("shape")
        shape = self._map_shape()
        if shape == "line":
            c.create_line(ox + a * z + z / 2, oy + b * z + z / 2, ox + x * z + z / 2, oy + y * z + z / 2,
                          fill=ACCENT, width=2, tags="shape")
        else:
            box = (ox + min(a, x) * z, oy + min(b, y) * z, ox + (max(a, x) + 1) * z, oy + (max(b, y) + 1) * z)
            (c.create_oval if shape == "circle" else c.create_rectangle)(*box, outline=ACCENT, width=2,
                                                                         dash=(4, 3), tags="shape")
        self._map_coords(e)

    def _map_coords(self, e) -> None:
        """The cell under the mouse, in both modes - for copying boxes, portals and spawns."""
        if not self.mp_scene:
            return
        try:
            if self.mp_mode.get() == "cells" and self.mp_cells:
                x, y = self._map_cell_at(e)
            else:
                wx, wz = self._s2w(e.x, e.y)
                x, y = int(wx * maps.CELLS_PER_UNIT), int(wz * maps.CELLS_PER_UNIT)
        except Exception:  # noqa: BLE001
            return
        start = getattr(self, "_mp_shape_start", None)
        extra = f"   ·   {abs(x - start[0]) + 1} × {abs(y - start[1]) + 1}" if start else ""
        self.mp_coord.configure(text=M(f"cell {x}, {y}") + extra)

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
    def _map_push_undo(self, pictures: bool = False) -> None:
        """pictures: the step changes the minimap and the light as well."""
        keys = [base + self.mp_id for base in mappics.ALL] if pictures else []
        self.mp_undo.append((self.mp_id, self.mp_scene.to_bytes(), self.mp_cells.to_bytes() if self.mp_cells else None,
                             {k: d for k in keys if (d := self.big_entry(self.texture_file(k), k)) is not None}))
        del self.mp_undo[:-30]

    def m3_touch(self) -> None:
        """The map changed: the 3D page asks for this number and reads the map again."""
        self._m3_rev = getattr(self, "_m3_rev", 0) + 1

    def m3_fresh(self, key: int) -> None:
        """A model or picture has new data under its old number: the 3D page has to ask for it again."""
        f = self.__dict__.setdefault("_m3_news", {})
        f[key] = f.get(key, 0) + 1

    def _map_commit(self, what: str) -> None:
        self.m3_touch()
        zlibnos.set_data(self.mp_entries_stu[self.mp_id], self.mp_scene.to_bytes())
        self.mark_dirty(self.mp_stu_path, f"map {self.mp_id}: {what}")
        if self.mp_undo:
            self.__dict__.setdefault("_map_words", {})[id(self.mp_undo[-1])] = what
        if getattr(self, "_m3_quiet", False):        # the change came from the 3D page: draw here when it is calm
            if getattr(self, "_m3_later", None):
                self.after_cancel(self._m3_later)
            self._m3_later = self.after(700, self._m3_draw)
        else:
            self.map_draw()

    def _map_commit_cells(self) -> None:
        self.m3_touch()
        zlibnos.set_data(self.mp_entries_tc[self.mp_id], self.mp_cells.to_bytes())
        self.mark_dirty(self.mp_tc_path, f"cells of map {self.mp_id}")
        self.mp_canvas.delete("cells")
        self._map_draw_cells()

    def map_undo(self) -> None:
        self.mp_multi = []
        self.m3_touch()
        if not self.mp_undo:
            self.status.set("Nothing to undo.")
            return
        mid, scene, cells, pictures = self.mp_undo.pop()
        for key, data in pictures.items():
            if isinstance(key, tuple):                       # (archive, model): the ground was shaped
                self.big_put(key[0], {key[1]: data}, f"model {key[1]}")
                self.m3_fresh(key[1])
            else:
                self.big_put(self.texture_file(key), {key: data}, f"pictures of map {mid}")
                self.m3_fresh(key)
        self._ground = None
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
            self.mp_obj.configure(text=T("click an object on the map"))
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
        if self.mp_multi:
            self.map_turn_group(deg)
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

    def map_copy(self) -> None:
        self.map_copy_selected()

    def map_paste(self) -> None:
        self.map_paste_many()

    def map_delete(self) -> None:
        self.map_delete_selected()

    # ======================================================== DATABASE
    def _database(self, page: tk.Frame) -> None:
        right = self.header(page, "database", "Database",
                            "Items, monsters, drops, quests, skills, buffs and maps - linked together.")
        self.button(right, "Export tables…", self.export_db, "export").pack(side="right", padx=(8, 0))
        tb = self.button(right, "Tools ▾", None, None, "Ghost.TButton")
        tb.configure(command=lambda: self.tools_menu(tb))
        tb.pack(side="right", padx=(8, 0))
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
        tk.Label(cats, text=T("CATEGORIES"), bg=PANEL, fg=FAINT, font=(UI, 8, "bold")).pack(anchor="w", padx=14,
                                                                                        pady=(12, 6))
        self.cat_rows: dict[str, tuple] = {}
        for key, _, title, icon in CATS:
            row = tk.Frame(cats, bg=PANEL, cursor="hand2")
            row.pack(fill="x", padx=6, pady=1)
            lab = tk.Label(row, text=f"  {T(title)}", image=self.ic(icon, 24), compound="left", bg=PANEL, fg=TEXT,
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
        self.db_filter_entry = ttk.Entry(sbar, textvariable=self.db_filter, width=28)
        self.db_filter_entry.pack(side="left", padx=8)
        self.db_count = tk.Label(sbar, text="", bg=BG, fg=DIM, font=(UI, 9))
        self.db_count.pack(side="right")
        self.tabs_build(mid)
        self.db_box = tk.Frame(mid, bg=BG)
        self.db_box.pack(fill="both", expand=True)
        self.db_tree = self.tree(self.db_box, ("id", "value", "name"), (80, 80, 300))
        self.db_empty = tk.Label(self.db_box, bg=PANEL, fg=DIM, font=(UI, 11), justify="center",
                                 text=T("No database yet.\n\nChoose a language and press  Build  -\n"
                                        "it takes a few seconds and is remembered for next time."))
        self.db_empty.place(relx=0, rely=0, relwidth=1, relheight=1)

        top = tk.Frame(det, bg=PANEL)
        top.pack(fill="x", padx=14, pady=14)
        self.dt_icon = tk.Label(top, bg=_c("#16181d"), image=self.ic("database", 44), width=76, height=76)
        self.dt_icon.pack(side="left")
        tt = tk.Frame(top, bg=PANEL)
        tt.pack(side="left", padx=12, fill="x", expand=True)
        self.dt_title = tk.Label(tt, text=T("Details"), bg=PANEL, fg=TEXT, font=(UI, 13, "bold"), anchor="w",
                                 justify="left", wraplength=200)
        self.dt_title.pack(fill="x")
        self.dt_cat = tk.Label(tt, text=T("pick a row"), bg=PANEL, fg=DIM, font=(UI, 9), anchor="w")
        self.dt_cat.pack(fill="x")
        eb = tk.Frame(det, bg=PANEL)
        eb.pack(fill="x", padx=14, pady=(0, 6))
        self.button(eb, "Edit…", self.edit_selected, None, "Accent.TButton").pack(side="left")
        self.button(eb, "New from this…", self.duplicate_selected, None, "Small.TButton").pack(side="left", padx=6)
        eb2 = tk.Frame(det, bg=PANEL)
        eb2.pack(fill="x", padx=14, pady=(0, 6))
        self.fav_btn = self.button(eb2, "☆", self.fav_toggle_selected, None, "Ghost.TButton")
        self.fav_btn.configure(width=3)
        self.fav_btn.pack(side="left", padx=(0, 6))
        self.button(eb2, "Where used…", self.where_used_selected, None, "Ghost.TButton").pack(side="left")
        self.button(eb2, "Delete…", self.delete_selected, "warn", "Ghost.TButton").pack(side="left", padx=6)
        eb3 = tk.Frame(det, bg=PANEL)
        eb3.pack(fill="x", padx=14, pady=(0, 6))
        self.button(eb3, "How it looks in the game…", self.show_look_selected, None, "Ghost.TButton").pack(side="left")
        self.button(eb3, "Note…", self.note_selected, None, "Ghost.TButton").pack(side="left", padx=6)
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
        out = self.tables_dir(lang)
        self.settings().setdefault("db_lang", {})[self._client_key()] = lang
        self.settings_save()
        self.btn_build.configure(state="disabled")
        self.busy(True, "Unpacking archives and building the database…")

        def work():
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:
                nos.unpack(gtd, os.path.join(tmp, "gtd"))
                nos.unpack(lng, os.path.join(tmp, "lang"))
                names.build(os.path.join(tmp, "gtd"), os.path.join(tmp, "lang"), out, lang)
                gamedata.save(gamedata.build(os.path.join(tmp, "gtd"), os.path.join(tmp, "lang"), lang),
                              os.path.join(out, "gamedata.json"), pretty=False)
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
            bg = _c("#2a2618") if sel else PANEL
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
        self.db_tree.bind("<<TreeviewSelect>>", lambda e: (self.db_details(), self.fav_refresh()))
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
        self.db_count.configure(text=f"{n:,} / {len(rows):,}")
        self.db_mark_mine()
        self.tab_changed()

    def _item_photo(self, vnum: str):
        icon = self.icon_of.get(vnum)
        if icon is None:
            return None
        if os.path.abspath(self.gpath("NSipData.NOS")) in self.cache:       # opened for changes: a new icon is only there
            pic = self.icon_picture(int(icon))
            return self.photo(*pic, 64) if pic else None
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
            photo = self.monster_photo(r[0])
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
        if cat in gameedit.CAT_KIND and gameedit.CAT_KIND[cat] in effects.LAYOUT:
            words = self.effect_words(gameedit.CAT_KIND[cat], r[1] if cat == "looks" else r[0])
            if words:
                fields = list(fields) + [("_head", T("What it does"))] + [("_line", w) for w in words]
        if cat in gameedit.CAT_KIND:
            note = self.record_note(gameedit.CAT_KIND[cat], r[1] if cat == "looks" else r[0])
            if note:
                fields = [("_desc", "✎ " + note)] + list(fields)
        self.dt_title.configure(text=title)
        self.dt_cat.configure(text=T(title_cat))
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
            elif k == "_line":
                t.insert("end", "• " + v + "\n")
            else:
                t.insert("end", f"{k}\t", "k")
                t.insert("end", f"{v}\n")
        t.configure(state="disabled")
        self.dt_rel_title.configure(text=f"{rel_title}  ({len(rel)})" if rel_title else "")
        self.dt_rel.configure(height=7 if rel_title else 1)            # more room for the text when nothing is linked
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
            label = T(label)
            if key.startswith("_"):
                out.append(("_head", label))
                continue
            v = g.get(key)
            if v in (None, "", 0, [], False) and key not in ("tradable", "droppable"):
                continue
            if isinstance(v, bool):
                v = T("yes") if v else T("no")
            elif isinstance(v, list):
                v = ", ".join(map(str, v))
            elif fmt:
                v = fmt.format(v)
            out.append((label, v))
        return out

    # ======================================================== game data editing
    def _entry(self, arc_path: str, name: str):
        path, _, entries = self._read_any(arc_path)
        return path, next((x for x in entries if getattr(x, "name", "").lower() == name.lower()), None)

    def kind_file(self, kind: str) -> str:
        return gameedit.KINDS[kind]["file"].replace("{lang}", self.db_lang or "uk")

    def dat_file(self, name: str):
        path, e = self._entry(self.gpath("NSgtdData.NOS"), name)
        if e is None:
            raise FileNotFoundError(f"{name} not found in NSgtdData.NOS")
        key = (path, e.name)
        if key not in self.pending:
            self.pending[key] = (e, datedit.DatFile(nos.decode(e)))
        return path, self.pending[key][1]

    def lang_file(self, lc: str, table: str):
        arc = self.gpath(f"NSlangData_{lc.upper()}.NOS")
        if not os.path.isfile(arc):
            return None, None
        path, e = self._entry(arc, f"_code_{lc}_{table}.txt")
        if e is None:
            return None, None
        key = (path, e.name)
        if key not in self.pending:
            self.pending[key] = (e, datedit.LangFile(nos.decode(e), names.ENCODINGS.get(lc, "cp1252")))
        return path, self.pending[key][1]

    def flush_pending(self, path: str | None = None) -> None:
        for (p, _), (e, f) in self.pending.items():
            if (path is None or p == path) and f.changed:
                e.data = nos.encode(e.is_dat, f.to_bytes())
                f.changed = False

    def _selected_game_object(self):
        sel = self.db_tree.selection() if self.db else ()
        if not sel or self.db_cat not in gameedit.CAT_KIND:
            messagebox.showinfo("Edit", "Pick an item, monster, skill, buff or quest in the list first.")
            return None
        r = self.db[self.db_cat][1][int(sel[0])]
        return gameedit.CAT_KIND[self.db_cat], (r[1] if self.db_cat == "looks" else r[0])

    def edit_selected(self) -> None:
        got = self._selected_game_object()
        if got:
            self.open_editor(*got)

    def _index_drops(self) -> None:
        self.drops_of, self.dropped_by = {}, {}
        for r in self.db.get("drops", ([], []))[1]:
            if len(r) < 3 or not r[2]:
                continue
            for d in r[2].split(";"):
                v, ch, am = (d.split(":") + ["", "", ""])[:3]
                self.drops_of.setdefault(r[0], []).append((v, ch, am))
                self.dropped_by.setdefault(v, []).append((r[0], ch, am))

    def _after_game_edit(self, kind: str, vnum: str, refresh: bool = True) -> None:
        """Refresh the in-memory database for one changed or new record."""
        vnum = str(vnum)
        info = gameedit.KINDS[kind]
        if info["cat"] is None:                       # prizes, teams ...: no database page, only their own list
            hook = getattr(self, "_list_refresh", {}).get(kind)
            if hook:
                hook(vnum)
            return
        file, table, fn, cat = info["file"], info["table"], info["fn"], info["cat"]
        _, dat = self.dat_file(file)
        rec = dat.record(vnum)
        d = fn(rec)
        _, lf = self.lang_file(self.db_lang or "uk", table)
        d["name"] = lf.get(d.pop("name_key", "")) if lf else ""
        desc = lf.get(d.get("desc_key", "")) if lf and d.get("desc_key") else ""
        d.pop("desc_key", None)
        if desc:
            d["description"] = desc.replace("[n]", "\n").strip()
        if info["gd"]:
            self.gd.setdefault(info["gd"], {})[vnum] = d

        def upsert(key, match_col, row):
            rows = self.db.setdefault(key, ([], []))[1]
            for r in rows:
                if r[match_col] == vnum:
                    r[:] = row
                    return r
            rows.append(row)
            return row
        if kind == "item":
            self.items_by[vnum] = upsert("items", 0, [vnum, str(d["price"]), d["name"]])
            upsert("item_icons", 0, [vnum, str(d["icon"])])
            self.icon_of[vnum] = str(d["icon"])
            for r in self.db.get("looks", ([], []))[1]:
                if r[1] == vnum:
                    r[2] = d["name"]
            self._icon_names_cache = None
        elif kind == "skill":
            upsert("skills", 0, [vnum, str(d.get("cast_id", 0)), d["name"]])
        elif kind == "buff":
            upsert("cards", 0, [vnum, "0", d["name"]])
        elif kind == "quest":
            upsert("quests", 0, [vnum, (d.get("description") or d["name"]).replace("\n", " ")])
        else:
            self.mon_by[vnum] = upsert("monsters", 0, [vnum, str(d["level"]), d["name"]])
            drops = ";".join(f"{x['item']}:{round(x['chance_percent'] * 1000)}:{x['amount']}"
                             for x in d.get("drops", []))
            upsert("drops", 0, [vnum, str(d["level"]), drops])
            self._index_drops()
        if not refresh:
            return
        for key, (_, _, cnt) in self.cat_rows.items():
            cnt.configure(text=f"{len(self.db.get(key, ([], []))[1]):,}")
        self.db_fill()
        if self.db_cat not in self.db:
            return
        col = 1 if self.db_cat == "looks" else 0
        idx = next((i for i, r in enumerate(self.db[self.db_cat][1]) if r[col] == vnum), None)
        if idx is not None and not self.db_tree.exists(str(idx)):
            self.db_filter.set("")
        for i, r in enumerate(self.db[self.db_cat][1]):
            if r[col] == vnum and self.db_tree.exists(str(i)):
                self.db_tree.selection_set(str(i))
                self.db_tree.see(str(i))
                break

    def open_editor(self, kind: str, vnum: str) -> None:
        vnum = str(vnum)
        info = gameedit.KINDS[kind]
        file, table, shown_fn = self.kind_file(kind), info["table"], info["fn"]
        try:
            path, dat = self.dat_file(file)
            if vnum not in dat.index:
                raise KeyError(f"{kind} {vnum} is not in {file}")
            fields = gameedit.fields_for(kind, dat, vnum)
            rec = dat.record(vnum)
            old = gameedit.read(dat, vnum, fields, shown_fn(rec))
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot edit", str(e))
            return
        lc = self.db_lang or "uk"
        lpath, lf = self.lang_file(lc, table)
        name_key, desc_key = gameedit.text_keys(kind, rec)
        old_name = lf.get(name_key) if lf else ""
        old_desc = lf.get(desc_key).replace("[n]", "\n") if lf and desc_key else ""
        old_drops = gameedit.get_drops(dat, vnum) if kind == "monster" else []

        win = tk.Toplevel(self)
        win.title(M(f"Edit {kind} #{vnum}"))
        win.configure(bg=BG)
        self._editor = win
        self.place_editor(win)
        self.touch_record(kind, vnum)
        tk.Label(win, text=f"{T(info['title'])} #{vnum}", bg=BG, fg=ACCENT,
                 font=(UI, 13, "bold")).pack(anchor="w", padx=18, pady=(14, 6))
        top = tk.Frame(win, bg=BG)
        top.pack(fill="x", padx=18)
        tk.Label(top, text=f"{T('Title') if kind == 'quest' else T('Name')} ({lc})", bg=BG, fg=DIM,
                 font=(UI, 9)).grid(row=0, column=0, sticky="w")
        v_name = tk.StringVar(value=old_name)
        name_entry = ttk.Entry(top, textvariable=v_name, width=52)
        name_entry.grid(row=0, column=1, sticky="we", padx=8, pady=3)
        if not name_key:
            top.pack_forget()
        t_desc = None
        if kind == "item" or (desc_key and lf is not None and desc_key in lf.index):
            tk.Label(top, text=T("Description"), bg=BG, fg=DIM, font=(UI, 9)).grid(row=1, column=0, sticky="nw")
            t_desc = tk.Text(top, width=52, height=3, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat",
                             font=(UI, 10), wrap="word", highlightthickness=0)
            t_desc.insert("1.0", old_desc)
            t_desc.grid(row=1, column=1, sticky="we", padx=8, pady=3)
        grid = self.card(win)
        grid.pack(fill="x", padx=18, pady=10)
        widgets, spots = {}, []
        half = (len(fields) + 1) // 2
        for i, (fid, label, fkind, _, _, extra) in enumerate(fields):
            if fid not in old:
                continue
            r, c = i % half, (i // half) * 2
            if fkind == "flag":
                var = tk.BooleanVar(value=old[fid])
                box = tk.Checkbutton(grid, text=T(label), variable=var, bg=PANEL, fg=TEXT, selectcolor=FIELD,
                                     activebackground=PANEL, activeforeground=TEXT, font=(UI, 10), highlightthickness=0)
                box.grid(row=r, column=c, columnspan=2, sticky="w", padx=12, pady=2)
            else:
                lab = tk.Label(grid, text=T(label), bg=PANEL, fg=DIM, font=(UI, 9))
                lab.grid(row=r, column=c, sticky="w", padx=(12, 6), pady=3)
                spots.append((lab, fid))
                if fkind == "choice":
                    var = tk.StringVar(value=extra.get(old[fid], str(old[fid])))
                    var.set(T(extra[old[fid]]) if old[fid] in extra else str(old[fid]))
                    box = ttk.Combobox(grid, textvariable=var, values=[T(x) for x in extra.values()], state="readonly",
                                       width=max(10, min(40, max(len(T(x)) for x in extra.values()))))
                else:
                    shown = old[fid]
                    var = tk.StringVar(value=f"{shown:g}" if isinstance(shown, float) else str(shown))
                    box = ttk.Entry(grid, textvariable=var, width=12)
                box.grid(row=r, column=c + 1, sticky="w", padx=(0, 14))
            spots.append((box, fid))
            widgets[fid] = var
        self.editor_picture(win, top, kind, vnum, widgets)
        self.field_help(win, win, kind, spots).pack(fill="x", padx=18)
        if kind == "prize":
            tk.Label(win, bg=BG, fg=FAINT, font=(UI, 8), justify="left", wraplength=560,
                     text=T("Which numbers are used depends on the kind: an amount, a percentage and a level, or item "
                            "numbers. -1 = not used. The kinds are named after the notes in the game file itself."
                            )).pack(anchor="w", padx=18)
        if kind == "quest":
            self.button(win, "Prizes…", self.open_prizes, None, "Small.TButton").pack(anchor="w", padx=18, pady=(0, 4))
            shared = sum(1 for v in dat.index if (dat.record(v).get("TITLE") or [""])[0] == name_key) if name_key else 0
            tk.Label(win, bg=BG, fg=FAINT, font=(UI, 8), justify="left", wraplength=560,
                     text=(f"The title is shared by {shared} quests - changing it changes all of them. " if shared > 1
                           else "") + "What the goal numbers mean depends on the quest type (monster or item number, "
                          "amount…). Prizes are numbers from qstprize.dat.").pack(anchor="w", padx=18)
        if kind == "item":
            tk.Label(win, bg=BG, fg=FAINT, font=(UI, 8), justify="left",
                     text=T("Class mask: 0 = everyone, 1 adventurer, 2 swordsman, 4 archer, 8 mage, 16 martial artist - add the numbers up.")).pack(anchor="w", padx=18)
        t_drops = None
        if kind == "monster":
            tk.Label(win, text=T("Drops - one per line: item number, chance in %, amount (up to 20)"), bg=BG, fg=DIM,
                     font=(UI, 9)).pack(anchor="w", padx=18)
            t_drops = tk.Text(win, width=60, height=7, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat",
                              font=(MONO, 10), highlightthickness=0)
            for item, chance, amount in old_drops:
                nm = self.items_by.get(str(item), ["", "", ""])[2]
                t_drops.insert("end", f"{item}  {chance:g}  {amount}    # {nm}\n")
            t_drops.pack(fill="x", padx=18, pady=(2, 6))
            tk.Label(win, bg=BG, fg=FAINT, font=(UI, 8), justify="left",
                     text=T("HP, XP, damage and defence: type the final number you want - the tool works out the rest.")
                     ).pack(anchor="w", padx=18)

        t_fish = {}
        if kind == "fish":
            for key, label in (("ITEM", "Fish - one per line: item number, chance in %"),
                               ("BASIC", "Other catches - one per line: item number, chance in %")):
                tk.Label(win, text=T(label), bg=BG, fg=DIM, font=(UI, 9)).pack(anchor="w", padx=18)
                t = tk.Text(win, width=60, height=6, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat",
                            font=(MONO, 10), highlightthickness=0)
                for item, chance in gameedit.get_catch(dat, vnum, key):
                    nm = self.items_by.get(str(item), ["", "", ""])[2]
                    t.insert("end", f"{item}  {chance:g}    # {nm}\n")
                t.pack(fill="x", padx=18, pady=(2, 6))
                t_fish[key] = t
        if kind in effects.LAYOUT:
            self.button(win, "Effects…", lambda: self.open_effects(kind, vnum), None, "Small.TButton").pack(
                anchor="w", padx=18, pady=(0, 4))

        def save() -> None:
            new = {}
            snap = self.snap_record(kind, vnum)
            try:
                for fid, label, fkind, _, _, extra in fields:
                    if fid not in widgets:
                        continue
                    raw = widgets[fid].get()
                    if fkind == "flag":
                        new[fid] = bool(raw)
                    elif fkind == "choice":
                        new[fid] = next((k for k, v in extra.items() if raw in (v, T(v))), old[fid])
                    elif fkind == "scaled":
                        new[fid] = float(str(raw).replace(",", "."))
                    else:
                        new[fid] = int(str(raw).strip())
                drops = gameedit.parse_drops(t_drops.get("1.0", "end")) if t_drops else []
                catch = {k: gameedit.parse_catch(t.get("1.0", "end")) for k, t in t_fish.items()}
            except ValueError as ex:
                messagebox.showerror("Check the numbers", f"Use whole numbers.\n\n{ex}", parent=win)
                return
            name = v_name.get().strip()
            desc = t_desc.get("1.0", "end-1c").strip() if t_desc else old_desc
            try:
                if lf and name != old_name and name_key:
                    lf.set(name_key, name)
                if lf and t_desc and desc != old_desc.strip() and desc_key:
                    lf.set(desc_key, desc)
            except UnicodeEncodeError as ex:
                messagebox.showerror("Character not allowed", f"The {lc} game files cannot store "
                                     f"“{name[ex.start:ex.end] or desc[ex.start:ex.end]}”.", parent=win)
                return
            changed = gameedit.apply(dat, vnum, fields, old, new, shown_fn)
            if t_drops is not None and drops != old_drops:
                gameedit.set_drops(dat, vnum, drops)
                changed.append("drops")
            for k, rows in catch.items():
                if rows != gameedit.get_catch(dat, vnum, k):
                    gameedit.set_catch(dat, vnum, k, rows)
                    changed.append(k)
            if kind == "mall" and changed:
                self.mall_copy_numbers(vnum, fields, new, changed)
            if changed:
                self.mark_dirty(path, f"{kind} {vnum}")
            if lf and lf.changed:
                self.mark_dirty(lpath, f"name of {kind} {vnum}")
            self.push_undo(snap)
            win.destroy()
            self._after_game_edit(kind, vnum)

        bar = tk.Frame(win, bg=BG)
        bar.pack(fill="x", padx=18, pady=(6, 14))
        self.button(bar, "Apply", save, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Cancel", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        tb = self.button(bar, "Template ▾", None, None, "Small.TButton")
        tb.configure(command=lambda: self.template_menu(tb, kind, fields, widgets))
        tb.pack(side="left")
        win.do_save = save
        win.t_fish = t_fish
        win.widgets = widgets
        win.t_drops = t_drops
        win.v_name = v_name

    def duplicate_selected(self) -> None:
        got = self._selected_game_object()
        if not got:
            return
        kind, vnum = got
        file, table = self.kind_file(kind), gameedit.KINDS[kind]["table"]
        try:
            path, dat = self.dat_file(file)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Cannot copy", str(e))
            return
        _, lf0 = self.lang_file(self.db_lang or "uk", table)
        rec = dat.record(vnum)
        name_key, desc_key = gameedit.text_keys(kind, rec)
        if not desc_key.startswith("zts"):
            desc_key = ""
        win = tk.Toplevel(self)
        win.title(M(f"New {kind} from #{vnum}"))
        win.configure(bg=BG)
        win.transient(self)
        self._editor = win
        tk.Label(win, text=f"New {kind} - a copy of #{vnum}", bg=BG, fg=ACCENT, font=(UI, 13, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 8))
        v_num = tk.StringVar(value=str(self._next_free(kind)))
        v_name = tk.StringVar(value=((lf0.get(name_key) if lf0 else "") + " (new)").strip())
        for r, (label, var, w) in enumerate((("Number (vnum)", v_num, 10), ("Name", v_name, 40)), start=1):
            tk.Label(win, text=label, bg=BG, fg=DIM, font=(UI, 9)).grid(row=r, column=0, sticky="w", padx=18, pady=4)
            ttk.Entry(win, textvariable=var, width=w).grid(row=r, column=1, sticky="w", padx=(0, 18))
        tk.Label(win, bg=BG, fg=FAINT, font=(UI, 8), justify="left", wraplength=420,
                 text="The copy gets its own name and description in every language of your client. "
                      "Your server must know the new number too.").grid(row=3, column=0, columnspan=2, sticky="w",
                                                                         padx=18, pady=4)

        def create() -> None:
            try:
                new = int(v_num.get())
                if new < 0 or str(new) in dat.index:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Number", "Use a whole number that is not taken yet.", parent=win)
                return
            name = v_name.get().strip() or f"New {kind}"
            lfs = [(lc, *self.lang_file(lc, table)) for lc, _ in LANGS]
            lfs = [x for x in lfs if x[2] is not None]
            k = max((x[2].next_key() for x in lfs), default=1)
            replace = {}
            if name_key:
                replace[name_key] = f"zts{k}e"
            if desc_key:
                replace[desc_key] = f"zts{k + 1}e"
            for lc, lp, lf in lfs:
                try:
                    lf.set(f"zts{k}e", name)
                except UnicodeEncodeError:
                    lf.set(f"zts{k}e", datedit.plain(name, lf.encoding))
                if desc_key:
                    lf.copy(desc_key, f"zts{k + 1}e")
                self.mark_dirty(lp, f"name of new {kind} {new}")
            dat.duplicate(vnum, new, replace)
            self.mark_dirty(path, f"new {kind} {new}")
            win.destroy()
            if self.db_cat in ("looks", "drops"):
                self.db_show("items" if kind == "item" else "monsters")
            self.db_rows_changed = True
            self.db_filter.set("")
            self._after_game_edit(kind, str(new))
            self.open_editor(kind, str(new))

        bar = tk.Frame(win, bg=BG)
        bar.grid(row=4, column=0, columnspan=2, sticky="e", padx=18, pady=(8, 14))
        self.button(bar, "Create", create, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Cancel", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        win.do_create = create
        win.v_num, win.v_name = v_num, v_name

    # ======================================================== compare, translations, misc tools
    def compare_clients(self) -> None:
        other = filedialog.askdirectory(title="NostaleData folder of the OTHER (original / older) client")
        if not other:
            return
        if os.path.isdir(os.path.join(other, "NostaleData")):
            other = os.path.join(other, "NostaleData")
        self.flush_pending()
        self.busy(True, "Comparing the two clients…")
        mine = self.game_dir.get()
        self.run_bg("compare", lambda: (compare.diff(other, mine), other, mine))

    def _done_compare(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Compare failed", str(err))
            return
        rows, other, mine = result
        self.status.set(f"Compared with {other}: {len(rows)} differences")
        win = tk.Toplevel(self)
        win.title("Compare clients")
        win.geometry("1000x560")
        win.configure(bg=BG)
        self._tool_win = win
        tk.Label(win, text=T("What your client has compared with the other one"), bg=BG, fg=ACCENT,
                 font=(UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=f"{mine}   ⟷   {other}", bg=BG, fg=DIM, font=(UI, 9)).pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=10)

        def as_pack() -> None:
            out = filedialog.asksaveasfilename(title="Save the difference as a mod pack",
                                               defaultextension=modpack.EXT, initialfile="difference" + modpack.EXT,
                                               filetypes=[("NosTale mod pack", "*" + modpack.EXT)])
            if out:
                self.busy(True, "Building the mod pack…")
                self.run_bg("pack", lambda: (modpack.create(compare.pairs(other, mine), out,
                                                            os.path.splitext(os.path.basename(out))[0]), out))
        self.button(bar, T("Save the difference as a mod pack…"), as_pack, "archive", "Accent.TButton").pack(
            side="right")
        box = tk.Frame(win, bg=BG)
        box.pack(fill="both", expand=True, padx=16, pady=10)
        t = self.tree(box, ("archive", "file", "new", "removed", "changed", "what"), (170, 170, 60, 70, 70, 400),
                      icon_col=False)
        if not rows:
            t.insert("", "end", values=("", "", "", "", "", T("The two clients are the same.")))
        for n, r in enumerate(rows):
            t.insert("", "end", values=(r["archive"], r["file"], r["added"] or "", r["removed"] or "",
                                        r["changed"] or "", r["detail"]), tags=("odd",) if n % 2 else ())
        win.rows = rows

    def open_translations(self) -> None:
        present = [lc for lc, _ in LANGS if os.path.isfile(self.gpath(f"NSlangData_{lc.upper()}.NOS"))]
        if not present:
            messagebox.showerror("Translations", "No NSlangData_*.NOS files in the game folder.")
            return
        _, _, entries = self._read_any(self.gpath(f"NSlangData_{present[0].upper()}.NOS"))
        prefix = f"_code_{present[0]}_"
        tables = [e.name[len(prefix):-4] for e in entries if e.name.lower().startswith(prefix)]
        win = tk.Toplevel(self)
        win.title("Translations")
        win.geometry("1180x620")
        win.configure(bg=BG)
        self._tool_win = win
        top = tk.Frame(win, bg=BG)
        top.pack(fill="x", padx=16, pady=12)
        tk.Label(top, text=T("Translations"), bg=BG, fg=ACCENT, font=(UI, 13, "bold")).pack(side="left")
        v_table = tk.StringVar(value="Item" if "Item" in tables else tables[0])
        cb = ttk.Combobox(top, textvariable=v_table, values=tables, state="readonly", width=16)
        cb.pack(side="left", padx=12)
        tk.Label(top, image=self.ic("search", 18), bg=BG).pack(side="left")
        v_filter = tk.StringVar()
        ttk.Entry(top, textvariable=v_filter, width=26).pack(side="left", padx=6)
        v_missing = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=T("Only missing"), variable=v_missing, bg=BG, fg=TEXT, selectcolor=FIELD,
                       activebackground=BG, activeforeground=TEXT, highlightthickness=0).pack(side="left", padx=8)
        info = tk.Label(top, text="", bg=BG, fg=DIM, font=(UI, 9))
        info.pack(side="right")
        tk.Label(win, text=T("Double-click a row to edit it in every language."), bg=BG, fg=FAINT,
                 font=(UI, 9)).pack(side="bottom", anchor="w", padx=16, pady=(0, 8))
        box = tk.Frame(win, bg=BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("key", *present), (90, *([max(120, 1000 // len(present))] * len(present))),
                         icon_col=False)
        state = {"lfs": {}, "keys": []}

        def load(*_):
            state["lfs"] = {lc: self.lang_file(lc, v_table.get()) for lc in present}
            first = state["lfs"][present[0]][1]
            keys = list(first.index) if first else []
            seen = set(keys)
            for lc in present[1:]:
                lf = state["lfs"][lc][1]
                for k in (lf.index if lf else ()):
                    if k not in seen:
                        seen.add(k)
                        keys.append(k)
            state["keys"] = keys
            fill()

        def texts(k):
            return [(lf.get(k) if lf else "") for _, lf in (state["lfs"][lc] for lc in present)]

        def fill(*_):
            tree.delete(*tree.get_children())
            q, only = v_filter.get().lower(), v_missing.get()
            n = miss = 0
            for k in state["keys"]:
                tx = texts(k)
                missing = any(not x.strip() for x in tx)
                miss += missing
                if (only and not missing) or (q and q not in k.lower() and not any(q in x.lower() for x in tx)):
                    continue
                if n < 3000:
                    tree.insert("", "end", iid=k, values=(k, *tx), tags=("odd",) if n % 2 else ())
                n += 1
            info.configure(text=f"{n:,} rows · {miss:,} with a missing language")

        def edit(_=None):
            sel = tree.selection()
            if not sel:
                return
            k = sel[0]
            dlg = tk.Toplevel(win)
            dlg.title(k)
            dlg.configure(bg=BG)
            dlg.transient(win)
            win.dlg = dlg
            cur = texts(k)
            vs = []
            for r, (lc, tx) in enumerate(zip(present, cur)):
                tk.Label(dlg, text=f"{lc}  {dict(LANGS)[lc]}", bg=BG, fg=DIM, font=(UI, 9)).grid(
                    row=r, column=0, sticky="w", padx=(16, 8), pady=3)
                v = tk.StringVar(value=tx)
                ttk.Entry(dlg, textvariable=v, width=90).grid(row=r, column=1, padx=(0, 16), pady=3)
                vs.append(v)

            def ok():
                for lc, v, old in zip(present, vs, cur):
                    lp, lf = state["lfs"][lc]
                    if lf is None or v.get() == old:
                        continue
                    try:
                        lf.set(k, v.get())
                    except UnicodeEncodeError as ex:
                        messagebox.showerror("Character not allowed", f"{lc}: “{v.get()[ex.start:ex.end]}” cannot "
                                             "be stored in this language's game file.", parent=dlg)
                        return
                    self.mark_dirty(lp, f"{k} ({lc})")
                dlg.destroy()
                tree.item(k, values=(k, *texts(k)))
            b = tk.Frame(dlg, bg=BG)
            b.grid(row=len(present), column=0, columnspan=2, sticky="e", padx=16, pady=12)
            self.button(b, T("Apply"), ok, "ok", "Accent.TButton").pack(side="right")
            self.button(b, T("Cancel"), dlg.destroy, None, "Small.TButton").pack(side="right", padx=8)
            dlg.vs, dlg.ok = vs, ok
        tree.bind("<Double-1>", edit)
        cb.bind("<<ComboboxSelected>>", load)
        v_filter.trace_add("write", fill)
        v_missing.trace_add("write", fill)
        win.tree, win.edit, win.v_missing, win.v_filter = tree, edit, v_missing, v_filter
        load()

    def studio_tables(self) -> None:
        if not self.db:
            messagebox.showinfo("Client Studio", "Build the database first (Database page).")
            return
        out = os.path.join(os.path.dirname(self.game_dir.get()), "RGData")
        try:
            os.makedirs(out, exist_ok=True)
            n = 0
            for f in os.listdir(self.db_dir):
                if f.endswith(".txt"):
                    shutil.copy2(os.path.join(self.db_dir, f), out)
                    n += 1
        except OSError as e:
            messagebox.showerror("Client Studio", str(e))
            return
        self.status.set(f"{n} tables for NosTale Client Studio written to {out}")

    def maps_overview(self) -> None:
        """All maps as small pictures of their walk grid; click one to open it."""
        if not getattr(self, "mp_entries_tc", None):
            self.status.set("Load the maps first (Load maps).")
            return
        win = tk.Toplevel(self, bg=BG)
        win.title(T("Map overview"))
        win.geometry("1000x680")
        top = tk.Frame(win, bg=BG)
        top.pack(fill="x", padx=14, pady=10)
        tk.Label(top, text=T("Map overview"), bg=BG, fg=TEXT, font=(UI, 14, "bold")).pack(side="left")
        info = tk.Label(top, text="", bg=BG, fg=DIM, font=(UI, 10))
        info.pack(side="left", padx=12)
        flt = tk.StringVar()
        e = ttk.Entry(top, textvariable=flt, width=24)
        e.pack(side="right")
        tk.Label(top, text=T("Filter"), bg=BG, fg=DIM, font=(UI, 10)).pack(side="right", padx=6)
        box = tk.Frame(win, bg=BG)
        box.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        cv = tk.Canvas(box, bg=PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(box, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)
        cv.bind("<MouseWheel>", lambda ev: cv.yview_scroll(-1 if ev.delta > 0 else 1, "units"))
        cv.bind("<Button-4>", lambda ev: cv.yview_scroll(-1, "units"))
        cv.bind("<Button-5>", lambda ev: cv.yview_scroll(1, "units"))
        win.thumbs, win.canvas, state = {}, cv, {"job": 0}
        cell_w, cell_h, pic = 122, 132, 96

        def pick(mid):
            self.show("maps")
            if self.mp_list.exists(str(mid)):
                self.mp_list.selection_set(str(mid))
                self.mp_list.see(str(mid))
            self.map_open(mid)
            self.map_mode("cells")
            self.lift()

        def fill():
            state["job"] += 1
            job = state["job"]
            cv.delete("all")
            q = flt.get().strip().lower()
            ids = []
            for mid in sorted(self.mp_entries_tc):
                name = self._map_name(mid)
                if not q or q in name.lower() or q == str(mid):
                    ids.append((mid, name))
            cols = max(1, (cv.winfo_width() or 960) // cell_w)
            rows = -(-len(ids) // cols)
            cv.configure(scrollregion=(0, 0, cols * cell_w, rows * cell_h + 10))
            cv.yview_moveto(0)
            info.configure(text=f"{len(ids)} maps")

            def batch(start):
                if job != state["job"] or not win.winfo_exists():
                    return
                for k in range(start, min(start + 24, len(ids))):
                    mid, name = ids[k]
                    x, y = (k % cols) * cell_w + 8, (k // cols) * cell_h + 8
                    ph = win.thumbs.get(mid)
                    if ph is None:
                        try:
                            mini = self.map_pic_get(mappics.MINIMAP, mid)          # the game's own minimap when it is there
                            w, h, px = (pic, pic, mappics.square(*mini, pic)) if mini and mini[0] else maps.thumb(
                                maps.Cells(self.mp_entries_tc[mid].data()), pic)
                            ph = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, px)).decode())
                        except Exception:  # noqa: BLE001
                            ph = False
                        win.thumbs[mid] = ph
                    tag = f"m{mid}"
                    cv.create_rectangle(x, y, x + cell_w - 12, y + cell_h - 10, fill=FIELD, outline=LINE, tags=tag)
                    if ph:
                        cv.create_image(x + (cell_w - 12) // 2, y + 6 + pic // 2, image=ph, tags=tag)
                    label = f"{mid}  {name}" if name else str(mid)
                    cv.create_text(x + (cell_w - 12) // 2, y + pic + 15, text=label[:19], fill=TEXT, font=(UI, 8),
                                   tags=tag)
                    cv.tag_bind(tag, "<Button-1>", lambda ev, m=mid: pick(m))
                if start + 24 < len(ids):
                    win.after(15, lambda: batch(start + 24))

            batch(0)

        win.refill = fill
        win.pick = pick
        flt.trace_add("write", lambda *a: fill())
        win.after(120, fill)
        self.overview_win = win

    def sound_files(self) -> list[tuple[str, str]]:
        """Music files next to the data (also the ones named by number) and the sounds inside snd.pck."""
        from . import sounds
        root = self.game_dir.get()
        key = root
        cached = getattr(self, "_sound_cache", None)
        if cached and cached[0] == key:
            return cached[1]
        out = []
        self.sound_pack = None
        for base in {root, os.path.dirname(root.rstrip("/\\"))}:
            for sub in ("wave", "music", "sound", "bgm"):
                folder = os.path.join(base, sub)
                if not os.path.isdir(folder):
                    continue
                for f in sorted(os.listdir(folder)):
                    full = os.path.join(folder, f)
                    low = f.lower()
                    if low == "snd.pck":
                        try:
                            self.sound_pack = sounds.Pack(full)
                        except (OSError, ValueError):
                            pass
                    elif low.endswith((".wav", ".mp3", ".ogg", ".mid")) or (
                            low.startswith("bgm") and sounds.kind_of(full)):
                        out.append((f"{sub}/{f}", full))
        if self.sound_pack:
            for i, (name, sid, _, _) in enumerate(self.sound_pack.entries):
                label = f"snd.pck/{sid if sid >= 0 else i:>5}  {name}"
                out.append((label, f"pck:{i}"))
        self._sound_cache = (key, out)
        return out

    def sound_size(self, path: str) -> int:
        if path.startswith("pck:"):
            return self.sound_pack.entries[int(path[4:])][3]
        try:
            return os.path.getsize(path)
        except OSError:
            return 0

    def play_sound(self, path: str) -> str:
        """Plays a file: .wav inside the program on Windows, anything else in the system player."""
        from . import sounds
        try:
            if path.startswith("pck:"):                   # a sound from snd.pck: write it out first
                i = int(path[4:])
                tmp = os.path.join(CACHE, "sound_preview.wav")
                os.makedirs(CACHE, exist_ok=True)
                self.stop_sound()
                with open(tmp, "wb") as f:
                    f.write(self.sound_pack.data(i))
                path = tmp
            kind = sounds.kind_of(path)
            if sys.platform == "win32" and kind == "wav":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                return "playing"
            if sys.platform == "win32" and kind in ("mp3", "mid"):
                import ctypes
                mci = ctypes.windll.winmm.mciSendStringW
                mci("close rgsound", None, 0, None)
                how = "type mpegvideo " if kind == "mp3" else ""    # the game names music by number, not .mp3
                if mci(f'open "{path}" {how}alias rgsound', None, 0, None) == 0 and \
                        mci("play rgsound", None, 0, None) == 0:
                    return "playing"
            if sys.platform == "win32":
                os.startfile(path)  # noqa: S606
            else:
                import subprocess
                subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "opened"
        except Exception as e:  # noqa: BLE001
            return f"error: {e}"

    def replace_sound(self, path: str, new_file: str | None = None) -> bool:
        """Put your own file in place of a game sound (.wav for snd.pck, .mp3 for the music). Close the game first."""
        from . import sounds
        in_pack = path.startswith("pck:")
        want = "wav" if in_pack else (sounds.kind_of(path) or "mp3")
        if not new_file:
            kinds = "*.wav *.mp3 *.ogg *.m4a *.flac" if in_pack else f"*.{want}"
            new_file = filedialog.askopenfilename(title=T("Your sound file"),
                                                  filetypes=[(T("Sounds"), kinds), ("All files", "*.*")])
        if not new_file:
            return False
        if not in_pack and sounds.kind_of(new_file) != want:
            messagebox.showerror("Sound", f"This sound needs a .{want} file.")
            return False
        try:
            self.stop_sound()
            target = self.sound_pack.path if in_pack else path
            if not os.path.exists(target + ".bak"):
                shutil.copy2(target, target + ".bak")
            if in_pack:
                data = sounds.to_wav(new_file)                 # MP3 and others are turned into a .wav
                match = getattr(self, "_sound_match", None)
                if match is None or match.get():           # as loud as the sound it replaces
                    data = sounds.match_volume(data, self.sound_pack.data(int(path[4:])))
                self.sound_pack.replace({int(path[4:]): data})
            else:
                shutil.copyfile(new_file, target + ".tmp")
                os.replace(target + ".tmp", target)
        except PermissionError:
            messagebox.showerror("Cannot save", f"{os.path.basename(target)} is in use or read-only.\n\n"
                                 "Close the game (and the launcher) and press Save again.")
            return False
        except (OSError, ValueError) as e:
            messagebox.showerror("Sound", str(e))
            return False
        self._sound_cache = None
        self.status.set(f"Replaced the sound with {os.path.basename(new_file)} (the original is kept as .bak)")
        return True

    def sound_notes(self) -> dict:
        """Own stars and notes for sounds: {"snd.pck/ 3018": {"fav": True, "note": "yeti"}}."""
        if getattr(self, "_sound_notes", None) is None:
            try:
                with open(os.path.join(CACHE, "sound_notes.json"), encoding="utf-8") as f:
                    self._sound_notes = json.load(f)
            except (OSError, ValueError):
                self._sound_notes = {}
        return self._sound_notes

    def sound_notes_save(self) -> None:
        os.makedirs(CACHE, exist_ok=True)
        with open(os.path.join(CACHE, "sound_notes.json"), "w", encoding="utf-8") as f:
            json.dump(self._sound_notes, f, ensure_ascii=False)

    def sound_ms(self, path: str) -> int:
        """How long a sound plays, in milliseconds (a guess of 3 s for music the tool cannot measure)."""
        from . import sounds
        try:
            if path.startswith("pck:"):
                info = sounds.wav_info(self.sound_pack.data(int(path[4:])))
            else:
                with open(path, "rb") as f:
                    info = sounds.wav_info(f.read(200_000_000))
            return int(info["seconds"] * 1000) + 250 if info else 3000
        except Exception:  # noqa: BLE001
            return 3000

    def cut_sound_file(self, src: str | None = None, start: float | None = None, end: float | None = None,
                       out: str | None = None):
        """Cut one of your own .wav files to a part of it and save that as a new file."""
        from . import sounds
        src = src or filedialog.askopenfilename(title=T("Your sound file"), filetypes=[("WAV", "*.wav")])
        if not src:
            return None
        with open(src, "rb") as f:
            data = f.read()
        info = sounds.wav_info(data)
        if not info:
            messagebox.showerror("Sound", "This sound needs a .wav file.")
            return None
        if start is None:
            start = simpledialog.askfloat(T("Cut"), M(f"The file is {info['seconds']:.2f} s long. Start at second:"),
                                          initialvalue=0.0, minvalue=0.0, parent=self)
            if start is None:
                return None
            end = simpledialog.askfloat(T("Cut"), T("End at second:"), initialvalue=round(info["seconds"], 2),
                                        minvalue=0.0, parent=self)
            if end is None:
                return None
        try:
            cut = sounds.trim(data, start, end)
        except ValueError as e:
            messagebox.showerror("Sound", str(e))
            return None
        out = out or filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("WAV", "*.wav")],
                                                  initialfile=os.path.splitext(os.path.basename(src))[0] + "_cut.wav")
        if not out:
            return None
        with open(out, "wb") as f:
            f.write(cut)
        self.status.set(f"Saved {os.path.basename(out)}")
        return out

    def export_sounds(self) -> None:
        """Writes every sound of snd.pck as a .wav file into a folder you pick."""
        if not getattr(self, "sound_pack", None):
            self.status.set("No sound pack (snd.pck) found next to the game data.")
            return
        out = filedialog.askdirectory(title=T("Folder for the sound files"))
        if not out:
            return
        n = self.sound_pack.extract_all(out)
        self.status.set(f"Extracted {n} files to {out}")

    def stop_sound(self) -> None:
        if sys.platform == "win32":
            try:
                import ctypes
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
                ctypes.windll.winmm.mciSendStringW("close rgsound", None, 0, None)
            except Exception:  # noqa: BLE001
                pass

    def open_sounds(self) -> None:
        files = self.sound_files()
        if not files:
            self.status.set("No sound files found next to the game data.")
            return
        win = tk.Toplevel(self, bg=BG)
        win.title(T("Sounds & music"))
        win.geometry("1040x640")
        uses = self.sound_uses()
        top = tk.Frame(win, bg=BG)
        top.pack(fill="x", padx=14, pady=10)
        tk.Label(top, text=T("Sounds & music"), bg=BG, fg=TEXT, font=(UI, 14, "bold")).pack(side="left")
        flt = tk.StringVar()
        only_fav, v_match = tk.BooleanVar(value=False), tk.BooleanVar(value=True)
        notes = self.sound_notes()
        ttk.Entry(top, textvariable=flt, width=20).pack(side="right")
        tk.Label(top, text=T("Filter"), bg=BG, fg=DIM, font=(UI, 10)).pack(side="right", padx=6)
        bar = tk.Frame(win, bg=BG)
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        now = tk.Label(bar, text=T("Double-click a file to play it."), bg=BG, fg=DIM, font=(UI, 10))
        box = tk.Frame(win, bg=BG)
        box.pack(fill="both", expand=True, padx=14)
        tree = ttk.Treeview(box, columns=("fav", "file", "size", "use", "note"), show="headings", selectmode="extended")
        tree.heading("fav", text="★")
        tree.heading("file", text=T("File"))
        tree.heading("size", text=T("Size"))
        tree.heading("note", text=T("Note"))
        tree.heading("use", text=T("When it plays"))
        tree.column("fav", width=30, anchor="center", stretch=False)
        tree.column("file", width=270)
        tree.column("size", width=70, anchor="e", stretch=False)
        tree.column("use", width=380)
        tree.column("note", width=140)
        sb = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        paths = dict(files)

        def key_of(name: str) -> str:
            path = paths[name]
            if path.startswith("pck:"):                     # the sound number stays the same after an update
                i = int(path[4:])
                sid = self.sound_pack.entries[i][1]
                return f"snd:{sid}" if sid >= 0 else f"snd:#{i}"
            return os.path.basename(path)

        def fill(*_):
            tree.delete(*tree.get_children())
            q = flt.get().strip().lower()
            for n, (name, path) in enumerate(files):
                info = notes.get(key_of(name), {})
                if only_fav.get() and not info.get("fav"):
                    continue
                use = uses.get(self.sound_number(path), "")
                if q and q not in name.lower() and q not in info.get("note", "").lower() and q not in use.lower():
                    continue
                size = f"{self.sound_size(path) / 1024:,.0f} kB"
                tree.insert("", "end", iid=name, values=("★" if info.get("fav") else "", name, size, use,
                                                         info.get("note", "")), tags=("odd",) if n % 2 else ())

        def play(*_):
            sel = tree.selection()
            if sel:
                res = self.play_sound(paths[sel[0]])
                now.configure(text=f"▶ {sel[0]}" if not res.startswith("error") else res)
                win.last = (sel[0], res)

        def step(d):
            kids = tree.get_children()
            if not kids:
                return
            sel = tree.selection()
            i = (kids.index(sel[0]) + d) % len(kids) if sel else 0
            tree.selection_set(kids[i])
            tree.see(kids[i])
            play()

        self.button(bar, "Play", play, None, "Accent.TButton").pack(side="left")
        self.button(bar, "Stop", self.stop_sound, None, "Ghost.TButton").pack(side="left", padx=6)
        self.button(bar, "Next", lambda: step(1), None, "Small.TButton").pack(side="left")

        def swap(new_file=None):
            sel = tree.selection()
            if not sel:
                now.configure(text=T("Pick a file first."))
                return False
            done = self.replace_sound(paths[sel[0]], new_file)
            if done:
                keep = tree.index(sel[0])
                fill()
                kids = tree.get_children()
                if kids:
                    tree.selection_set(kids[min(keep, len(kids) - 1)])
            return done
        self.button(bar, "Replace…", swap, None, "Small.TButton").pack(side="left", padx=6)
        win.swap = swap

        def mark(fav=None, note=None, ask=False):
            sel = tree.selection()
            if not sel:
                now.configure(text=T("Pick a file first."))
                return False
            info = notes.setdefault(key_of(sel[0]), {})
            if ask:
                note = simpledialog.askstring(T("Note"), T("What is this sound? (your own note)"),
                                              initialvalue=info.get("note", ""), parent=win)
                if note is None:
                    return False
            if note is not None:
                info["note"] = note.strip()[:80]
            else:
                info["fav"] = (not info.get("fav")) if fav is None else fav
            self.sound_notes_save()
            keep = sel[0]
            fill()
            if tree.exists(keep):
                tree.selection_set(keep)
            return True

        def play_all():
            """One after the other from the picked row; Stop ends it."""
            win.auto = not getattr(win, "auto", False)
            b_all.configure(text=T("Stop the run") if win.auto else T("Play all"))
            if win.auto:
                play()
                win.after(self.sound_ms(paths[tree.selection()[0]]) if tree.selection() else 800, run_next)

        def run_next():
            if not getattr(win, "auto", False) or not win.winfo_exists():
                return
            kids = tree.get_children()
            sel = tree.selection()
            if not kids or not sel or kids.index(sel[0]) == len(kids) - 1:
                win.auto = False
                b_all.configure(text=T("Play all"))
                return
            step(1)
            win.after(self.sound_ms(paths[tree.selection()[0]]), run_next)
        bar2 = tk.Frame(win, bg=BG)
        bar2.pack(side="bottom", fill="x", padx=14)
        b_all = self.button(bar2, "Play all", play_all, None, "Small.TButton")
        b_all.pack(side="left")
        self.button(bar2, "★", lambda: mark(), None, "Small.TButton").pack(side="left", padx=6)
        self.button(bar2, "Note…", lambda: mark(ask=True), None, "Small.TButton").pack(side="left")
        for text, var, cmd in (("Only favourites", only_fav, fill), ("Same loudness as the original", v_match, None)):
            tk.Checkbutton(bar2, text=T(text), variable=var, command=cmd, bg=BG, fg=TEXT, selectcolor=FIELD,
                           activebackground=BG, activeforeground=TEXT, highlightthickness=0, bd=0,
                           font=(UI, 9)).pack(side="left", padx=8)
        bar3 = tk.Frame(win, bg=BG)
        bar3.pack(side="bottom", fill="x", padx=14, pady=(8, 6), before=bar2)
        self.button(bar3, "Louder, quieter, shorter…", lambda: self.open_sound_change(
            [paths[i] for i in tree.selection()], fill), None, "Small.TButton").pack(side="left")
        self.button(bar3, "Who sounds how…", self.open_sound_map, None, "Small.TButton").pack(side="left", padx=6)
        self.button(bar3, "New sound in the pack…", lambda: (self.add_sound(), win.destroy(), self.open_sounds()), None,
                    "Small.TButton").pack(side="left")
        self.button(bar3, "Cut my file…", lambda: self.cut_sound_file(), None, "Small.TButton").pack(side="right")
        win.mark, win.play_all, win.only_fav, win.v_match, win.fill = mark, play_all, only_fav, v_match, fill
        self._sound_match = v_match
        if getattr(self, "sound_pack", None):
            self.button(bar, "Export sounds…", self.export_sounds, None, "Small.TButton").pack(side="right")
        now.pack(side="left", padx=12)
        tree.bind("<Double-1>", play)
        tree.bind("<Return>", play)
        flt.trace_add("write", fill)
        win.protocol("WM_DELETE_WINDOW", lambda: (self.stop_sound(), win.destroy()))
        win.tree, win.play, win.last = tree, play, None
        fill()
        self.sounds_win = win

    def search_files(self) -> None:
        q = self.sq.get().strip()
        if len(q) < 2:
            self.s_count.configure(text=T("type at least 2 letters or a number"))
            return
        lang = (self.db_lang or "uk").upper()
        paths = [p for p in (self.gpath("NSgtdData.NOS"), self.gpath(f"NSlangData_{lang}.NOS"),
                             self.gpath(f"NScliData_{lang}.NOS"), self.gpath("NSetcData.NOS")) if os.path.isfile(p)]
        self.flush_pending()
        self.busy(True, f"Searching the game files for “{q}”…")
        self.run_bg("fsearch", lambda: (compare.search_text(paths, q), paths))

    def _done_fsearch(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Search failed", str(err))
            return
        hits, paths = result
        by = {os.path.basename(p): p for p in paths}
        t = self.s_tree
        t.delete(*t.get_children())
        for w in self.s_chips.winfo_children():
            w.destroy()
        self._s_targets = {}
        for n, (arc, file, line, text) in enumerate(hits):
            iid = t.insert("", "end", image=self.ic("dat", 18), values=(file, line, text, arc),
                           tags=("odd",) if n % 2 else ())
            self._s_targets[iid] = ("file", by[arc], file, line)
        self.s_count.configure(text=f"{len(hits):,} lines in the game files  ·  double-click to open")
        self.status.set(f"Found {len(hits):,} lines.")

    # ======================================================== server export, mod packs
    def _need_saved(self) -> bool:
        if self.dirty:
            messagebox.showinfo("Save first", "You have unsaved changes - press Save (or Discard) first.")
            return False
        return True

    def server_export(self) -> None:
        if not self._need_saved():
            return
        out = filedialog.askdirectory(title="Folder for the server files")
        if not out:
            return
        lang = self.db_lang_box.get().split()[0]
        self.busy(True, "Exporting data for the server…")
        self.run_bg("srv", lambda: (modpack.server_export(self.game_dir.get(), out, lang), out))

    def _done_srv(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Export failed", str(err))
            return
        res, out = result
        self.status.set(f"Server files in {out}: " + ", ".join(f"{v} {k}" for k, v in res.items() if v != 1))

    def modpack_create(self) -> None:
        if not self._need_saved():
            return
        root = os.path.dirname(self.game_dir.get())
        pairs = modpack.find_pairs(root)
        if not pairs:
            messagebox.showinfo("Mod pack", "Nothing to pack yet.\n\nA pack holds the difference between your files "
                                "and their .bak originals - change something and save it first.")
            return
        self.modpack_dialog(pairs)

    def _done_pack_kit(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Mod pack failed", str(err))
            return
        res, out, kit = result
        if not res:
            self.status.set("Mod pack: no differences found.")
            return
        self.status.set(f"Mod pack saved ({human(os.path.getsize(out))}): " +
                        ", ".join(f"{k.split('/')[-1]} {v}" for k, v in res.items()) +
                        (f"   ·   player kit: {kit}" if kit else ""))

    def _done_pack(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Mod pack failed", str(err))
            return
        res, out = result
        if not res:
            self.status.set("Mod pack: no differences found.")
            return
        self.status.set(f"Mod pack saved ({human(os.path.getsize(out))}): " +
                        ", ".join(f"{k.split('/')[-1]} {v}" for k, v in res.items()))

    def modpack_apply(self) -> None:
        if not self._need_saved():
            return
        path = filedialog.askopenfilename(title="Open a mod pack",
                                          filetypes=[("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
        if not path:
            return
        try:
            man = modpack.describe(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return
        self.modpack_preview(path)

    def _modpack_apply_path(self, path: str) -> None:
        man = modpack.describe(path)
        if not messagebox.askyesno("Apply mod pack", self.pack_warnings(man) + "\n\n" +
                                   T("Originals are kept as .bak. Close the game first. Apply it?")):
            return
        root = os.path.dirname(self.game_dir.get())
        self.busy(True, "Applying the mod pack…")
        self._pack_path = path
        self.run_bg("applypack", lambda: patchguard.pack_on(CACHE, root, path))

    def _done_applypack(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Mod pack failed", f"{err}\n\nIf the game is running, close it and try again.")
            return
        self.cache.clear()
        self.steps_forget()
        self.pending.clear()
        self.raw_files.clear()
        self.files_changed()
        if getattr(self, "_pack_path", None):
            self.pack_note(self._pack_path)
        self.status.set("Mod pack applied: " + ", ".join(f"{k.split('/')[-1]} - {v}" for k, v in result.items()))
        if self.db:
            self.build_db()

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
        self.s_count = tk.Label(box, text=T("type at least 2 letters or a number"), bg=PANEL, fg=FAINT, font=(UI, 9))
        self.button(box, "Search inside game files", self.search_files, "dat", "Ghost.TButton").pack(
            side="right", padx=(0, 12))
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
            self.s_count.configure(text=T("build the database first (Database page)"))
            return
        if len(q) < 2 and not q.isdigit():
            self.s_count.configure(text=T("type at least 2 letters or a number"))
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
            target = self._s_targets[sel[0]]
            if target[0] == "file":
                self._ex_goto = (target[2], target[3])
                self.show("explorer")
                self.open_archive(target[1])
                return
            self.jump(*target)

    # ======================================================== SPLASH
    def _splash(self, page: tk.Frame) -> None:
        right = self.header(page, "looks", "Client",
                            "Start-up pictures (EWSF.EWS) and the GM name colour (NostaleClientX.exe).")
        self.button(right, "Export all…", self.splash_save, "export").pack(side="right", padx=(8, 0))
        self.button(right, "Open EWSF.EWS…", lambda: self.splash_load(""), "open", "Accent.TButton").pack(side="right")
        gm = self.card(page)
        gm.pack(fill="x", padx=26, pady=(0, 10))
        tk.Label(gm, image=self.ic("cards", 24), bg=PANEL).pack(side="left", padx=(14, 8), pady=12)
        tk.Label(gm, text=T("GM name colour"), bg=PANEL, fg=TEXT, font=(UI, 11, "bold")).pack(side="left")
        self.gm_sw = tk.Label(gm, text=T("      "), bg=PANEL, highlightthickness=1, highlightbackground=LINE,
                              cursor="hand2")
        self.gm_sw.pack(side="left", padx=12)
        self.gm_sw.bind("<Button-1>", lambda e: self.gm_change())
        self.gm_info = tk.Label(gm, text=T("Open NostaleClientX.exe to change it."), bg=PANEL, fg=DIM, font=(UI, 9))
        self.gm_info.pack(side="left", padx=6)
        self.button(gm, "Change…", self.gm_change, None, "Ghost.TButton").pack(side="right", padx=(4, 14))
        self.button(gm, "Open NostaleClientX.exe…", lambda: self.gm_load(""), "open", "Ghost.TButton").pack(
            side="right")
        self.gm_path, self.gm_off = "", -1
        self.sp_box = tk.Frame(page, bg=BG)
        self.sp_box.pack(fill="both", expand=True, padx=26, pady=(4, 14))
        self.sp_pics: list = []
        tk.Label(self.sp_box, bg=BG, fg=DIM, font=(UI, 11),
                 text=T("Open EWSF.EWS from your NosTale folder to see its start-up pictures.")).pack(pady=40)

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
            tk.Label(self.sp_box, text=T("No pictures found in this file."), bg=BG, fg=DIM, font=(UI, 11)).pack(pady=40)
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
                tk.Label(c, image=p, bg=_c("#16181d")).pack(padx=12, pady=12)
                size = f"{dec[0]} × {dec[1]} px"
            else:
                tk.Label(c, image=self.ic("image", 44), bg=PANEL).pack(pady=(40, 6))
                tk.Label(c, text=T("JPEG - save it to view"), bg=PANEL, fg=DIM).pack(pady=(0, 30))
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
        tk.Label(wrap, text=T("Plugins folder") + ":  " + self.plugin_folder(), bg=BG, fg=FAINT, font=(UI, 8)).pack(
            side="bottom", anchor="w", pady=(0, 6))
        c = self.card(wrap)
        c.pack(fill="x")
        extras_box = tk.Frame(wrap, bg=BG)
        extras_box.pack(side="bottom", fill="x", pady=(0, 10))
        self.about_extras(extras_box)
        tk.Label(c, image=self.ic("app", 64), bg=PANEL).pack(side="left", padx=20, pady=14)
        t = tk.Frame(c, bg=PANEL)
        t.pack(side="left", fill="x", expand=True)
        tk.Label(t, text=T("One tool for the NosTale client files"), bg=PANEL, fg=TEXT, font=(UI, 15, "bold")).pack(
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
        self.button(links, "Words and questions…", self.open_help, "info", "Ghost.TButton").pack(side="left", padx=(6, 0))
        tk.Label(links, text=T("Language"), bg=PANEL, fg=DIM, font=(UI, 9)).pack(side="left", padx=(18, 6))
        lang_box = ttk.Combobox(links, state="readonly", width=10, values=list(i18n.LANGUAGES.values()))
        lang_box.set(i18n.LANGUAGES.get(i18n.LANG, "English"))
        lang_box.pack(side="left")

        def set_lang(_=None):
            code = next(k for k, v in i18n.LANGUAGES.items() if v == lang_box.get())
            i18n.save(code)
            self.status.set(T("Restart the program to change the language."))
        lang_box.bind("<<ComboboxSelected>>", set_lang)
        tk.Label(wrap, text=T("Built on the work of"), bg=BG, fg=TEXT, font=(UI, 13, "bold")).pack(anchor="w",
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


def selftest(out: str, game: str = "") -> int:
    """`NosTaleFileTools.exe --selftest result.txt [NostaleData]`: open every page (and the database of a game folder) and
    write down how it went - run on every new .exe before it is published."""
    import traceback
    lines, bad = [], 0
    try:
        app = App()
        app._testing = True
        if game:
            app.use_game_dir(game)
        for page in app.pages:
            app.show(page)
            app.update()
            lines.append(f"ok {page}")
        if game:
            app.build_db()
            end = time.time() + 120
            while not app.db and time.time() < end:
                app.update()
                time.sleep(0.02)
            bad += not app.db
            lines.append(f"database: {len(app.db['items'][1]) if app.db else 'NOT BUILT'} items")
        lines.append(f"drag and drop: {bool(getattr(app, 'drop_target', None) and app.drop_target.ok) or 'not started yet'}")
        app.destroy()
    except Exception:  # noqa: BLE001
        bad += 1
        lines.append(traceback.format_exc())
    from . import __version__
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join([f"version {__version__}", *lines, "FAILED" if bad else "PASSED"]) + "\n")
    return int(bool(bad))


def main() -> int:
    if "--selftest-update" in sys.argv:                  # the .exe replaces itself with another one and starts that
        from . import selfupdate
        new, out = sys.argv[sys.argv.index("--selftest-update") + 1:][:2]
        selfupdate.swap(sys.executable, new)
        selfupdate.start([sys.executable, "--selftest", out])
        return 0
    if "--selftest" in sys.argv:
        return selftest(*sys.argv[sys.argv.index("--selftest") + 1:][:2])
    if "--apply" in sys.argv:
        rest = sys.argv[sys.argv.index("--apply") + 1:]
        if rest:
            from .gui_player import Player
            return Player(rest[0], rest[1] if len(rest) > 1 else None).run()
    from . import launcher
    where = sys.argv[sys.argv.index("--launcher") + 1] if "--launcher" in sys.argv[:-1] else os.path.dirname(sys.executable) if getattr(
        sys, "frozen", False) and len(sys.argv) == 1 else ""
    if where and os.path.isfile(os.path.join(where, launcher.LOCAL)):      # the launcher of a server, handed out to players
        from .gui_launcher import Launcher
        return Launcher(where).run()
    arg = sys.argv[-1] if len(sys.argv) > 1 else ""
    if arg.lower().endswith(modpack.EXT) and os.path.isfile(arg):           # a pack was double-clicked
        from .gui_player import Player
        if Player(arg).run() != 2:
            return 0
        arg = ""
    app = App()
    if arg.lower().endswith(".nos") and os.path.isfile(arg):
        app.show("explorer")
        app.open_archive(arg)
    app.mainloop()
    return 0


if __name__ == "__main__":                                # python -m nostale_tools.gui: the windows look this module up by name
    from nostale_tools import gui
    sys.exit(gui.main())
