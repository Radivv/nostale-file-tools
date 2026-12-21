"""Road map, stages 4 and 5: items (boxes, series, costumes, upgrades, gaps, card) and monsters (boss, whole-map
balance, fights, farming, drop chances, skills).  App inherits Stage4Mixin.
"""
from __future__ import annotations

import base64
import os
import sys
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import analysis, calc, gameedit, i18n, itemtools, world, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

STATS = (("damage_min", "Damage min"), ("damage_max", "Damage max"), ("close_defence", "Melee defence"),
         ("distance_defence", "Ranged defence"), ("magic_defence", "Magic defence"))


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Stage4Mixin:
    STAGE4_TOOLS = [("What is inside a box (server)…", "open_boxes"),
                    ("Series of items for many levels…", "open_item_series"),
                    ("Costume for 1, 7, 30 days and for ever…", "open_costume_set"),
                    ("Copy values from one item to many…", "open_copy_values"),
                    ("An item at +0 to +10…", "open_upgrade_preview"),
                    ("Items that lack something…", "open_item_gaps"),
                    ("Item card (picture to show)…", "open_item_card"), None,
                    ("Boss from a monster…", "open_boss_maker"),
                    ("Move all monsters of a map to a level…", "open_map_balance"),
                    ("A fight against a monster…", "open_fight"),
                    ("Monsters too strong or too weak…", "open_odd_monsters"),
                    ("Skills of a monster…", "open_monster_skills"),
                    ("Chance of one drop everywhere…", "open_item_drop"),
                    ("Where to farm an item…", "open_farm"),
                    ("XP and loot per hour on the maps…", "open_map_yield")]

    # ------------------------------------------------------------------ small helpers
    def _form(self, title: str, intro: str, rows, size: str = "760x600"):
        """Window with a title, a hint and a form. rows: (key, label, start value, None | choices | bool)."""
        win = self.tool_window(title, size)
        tk.Label(win, text=T(title), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                        pady=(12, 0))
        width = int(size.split("x")[0]) - 40
        tk.Label(win, text=T(intro), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=width, justify="left").pack(
            anchor="w", padx=16)
        win.bar = tk.Frame(win, bg=G.BG)
        win.bar.pack(side="bottom", fill="x", padx=16, pady=12)
        form = self.card(win)
        form.pack(fill="x", padx=16, pady=10)
        win.v, win.hint = {}, {}
        for r, (key, label, start, how) in enumerate(rows):
            tk.Label(form, text=T(label), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=r, column=0, sticky="w",
                                                                                   padx=12, pady=4)
            if how is bool:
                v = tk.BooleanVar(value=bool(start))
                ttk.Checkbutton(form, variable=v).grid(row=r, column=1, sticky="w")
            else:
                v = tk.StringVar(value=str(start))
                if how:
                    ttk.Combobox(form, textvariable=v, values=how, state="readonly", width=26).grid(row=r, column=1,
                                                                                                  sticky="w")
                else:
                    ttk.Entry(form, textvariable=v, width=28).grid(row=r, column=1, sticky="w")
            h = tk.Label(form, text="", bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 9))
            h.grid(row=r, column=2, sticky="w", padx=8)
            win.v[key], win.hint[key] = v, h
        win.out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w",
                           wraplength=width)
        win.out.pack(fill="x", padx=16)
        win.box = tk.Frame(win, bg=G.BG)
        win.box.pack(fill="both", expand=True, padx=16, pady=(6, 0))
        return win

    def _name_hint(self, win, key: str, fn) -> None:
        """Show the name of the number typed into a field next to it."""
        def show(*_):
            t = win.v[key].get().strip()
            win.hint[key].configure(text=(fn(t) or "")[:44] if t.lstrip("-").isdigit() else "")
        win.v[key].trace_add("write", show)
        show()

    def _num(self, win, key: str, default=None, whole: bool = True):
        t = win.v[key].get().strip().replace(",", ".")
        if not t and default is not None:
            return default
        try:
            return int(t) if whole else float(t)
        except ValueError:
            messagebox.showinfo("Numbers", "Check the numbers in the form.", parent=win)
            return None

    def _picked(self, kind: str, default: str = "") -> str:
        """Number of the record picked in the database when it is of this kind."""
        if self.db and self.db_cat in gameedit.CAT_KIND and gameedit.CAT_KIND[self.db_cat] == kind \
                and self.db_tree.selection():
            r = self.db[self.db_cat][1][int(self.db_tree.selection()[0])]
            return str(r[1] if self.db_cat == "looks" else r[0])
        return default

    def _shown(self, kind: str, vnum) -> dict | None:
        """Values of a record as they are now, with changes that are not saved yet."""
        _, dat = self.dat_file(self.kind_file(kind))
        return gameedit.KINDS[kind]["fn"](dat.record(vnum)) if str(vnum) in dat.index else None

    def _all_shown(self, kind: str) -> dict:
        _, dat = self.dat_file(self.kind_file(kind))
        fn = gameedit.KINDS[kind]["fn"]
        return {v: fn(dat.record(v)) for v in dat.index if v.lstrip("-").isdigit()}

    def _missing(self, kind: str, vnum, win=None) -> None:
        messagebox.showerror("Not found", M(f"{T(kind)} {vnum} does not exist."), parent=win or self)

    def _set_values(self, kind: str, vnum, new: dict) -> list[str]:
        path, dat = self.dat_file(self.kind_file(kind))
        fields, old = gameedit.values(kind, dat, vnum)
        new = {k: x for k, x in new.items() if k in old}
        changed = gameedit.apply(dat, vnum, fields, old, new, gameedit.KINDS[kind]["fn"])
        if changed:
            self.mark_dirty(path, f"{kind} {vnum}")
        return changed

    def _next_free(self, kind: str) -> int:
        _, dat = self.dat_file(self.kind_file(kind))
        return max(dat.vnums()) + 1

    # ------------------------------------------------------------------ 36: boxes
    def open_boxes(self):
        if not self._need_db():
            return None
        win = self._form("What is inside a box (server)", "The game files hold no box contents - the server decides. "
                         "Write one prize per line:  chance : item number amount.  Join items that are given together "
                         "with + .  Opening gives exactly one line; the chances need not add up to 100. It is kept in "
                         "the server world and goes into its SQL export.",
                         (("box", "Box (item number)", self._picked("item"), None),), "980x660")
        path = self.world_path()
        left = tk.Frame(win.box, bg=G.BG)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(win.box, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        text = tk.Text(left, width=34, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                       font=(G.MONO, 10), highlightthickness=0, undo=True)
        text.pack(fill="both", expand=True)
        tree = self.tree(right, ("chance", "prize", "test"), (80, 330, 90), icon_col=False)
        known = ttk.Combobox(win.bar, state="readonly", width=34)
        known.pack(side="left")
        st = {"got": None}

        def refresh_known():
            boxes = world.load(path)["boxes"]
            known.configure(values=[f"{b['box']}  {self._iname(b['box'])}" for b in boxes])
            known.set(M(f"{len(boxes)} boxes so far"))

        def prizes():
            return world.box_from_text(text.get("1.0", "end"))

        def show(*_):
            tree.delete(*tree.get_children())
            try:
                ps = prizes()
            except ValueError as e:
                win.out.configure(text=M(str(e)), fg=G.RED)
                return []
            got = st["got"] if st["got"] and len(st["got"]) == len(ps) else None
            items = getattr(self, "items_by", {})
            unknown = sorted({i["item"] for p in ps for i in p["items"] if str(i["item"]) not in items})
            for n, (p, c) in enumerate(zip(ps, world.box_chances(ps))):
                tree.insert("", "end", values=(f"{c:.2f} %", " + ".join(
                    f"{i['amount']} × {self._iname(i['item'])}" for i in p["items"]), got[n] if got else ""))
            win.out.configure(text=M(f"These items do not exist: {', '.join(map(str, unknown[:12]))}") if unknown
                              else M(f"{len(ps)} prizes"), fg=G.RED if unknown else G.TEXT)
            return ps

        def typed(_e=None):
            st["got"] = None
            show()

        def load(*_):
            v = win.v["box"].get().strip()
            b = world.box_of(world.load(path), int(v)) if v.isdigit() else None
            text.delete("1.0", "end")
            if b:
                text.insert("1.0", world.box_to_text(b["prizes"]))
            typed()

        def pick(_e=None):
            win.v["box"].set(known.get().split()[0])

        def test():
            try:
                st["got"] = world.open_boxes(prizes(), 1000)
            except ValueError:
                return None
            show()
            return st["got"]

        def save():
            box = self._num(win, "box")
            if box is None:
                return False
            if str(box) not in getattr(self, "items_by", {}):
                self._missing("item", box, win)
                return False
            try:
                ps = prizes()
            except ValueError as e:
                messagebox.showerror("Box", M(str(e)), parent=win)
                return False
            w = world.load(path)
            world.set_box(w, box, ps)
            world.save(path, w)
            other = getattr(self, "world_win", None)             # an open server world window must not undo this
            if other is not None and getattr(other, "W", None) is not None:
                other.W["boxes"] = w["boxes"]
            refresh_known()
            self.status.set(M(f"Box {box} saved in the server world ({len(ps)} prizes)"))
            return True
        self._name_hint(win, "box", self._iname)
        win.v["box"].trace_add("write", load)
        known.bind("<<ComboboxSelected>>", pick)
        text.bind("<KeyRelease>", typed)
        self.button(win.bar, "Save the box", save, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Open 1000 for a test", test, None, "Small.TButton").pack(side="right", padx=8)
        refresh_known()
        load()
        win.text, win.show, win.test, win.save, win.tree = text, show, test, save, tree
        return win

    # ------------------------------------------------------------------ 39, 50: series
    def make_series(self, like: int, lvls: list[int], first: int, name: str = "") -> list[tuple[int, int, dict]]:
        """Copies of an item for each level. name may hold {level} and {n}. Returns (number, level, values)."""
        items = self._all_shown("item")
        it = items[str(like)]
        out, nxt = [], first
        for n, lv in enumerate(lvls, 1):
            while str(nxt) in items:
                nxt += 1
            new = itemtools.for_level(items, it, lv)
            pattern = name

            def rename(_lc, old, n=n, lv=lv):
                t = pattern or "{name} {level}"
                return t.replace("{name}", old).replace("{level}", str(lv)).replace("{n}", str(n))
            if self.copy_record("item", like, nxt, rename=rename):
                self._set_values("item", nxt, new)
                out.append((nxt, lv, new))
                nxt += 1
        return out

    def open_item_series(self):
        if not self._need_db():
            return None
        win = self._form("Series of items for many levels", "Pick one weapon, armour or accessory: you get copies for "
                         "other levels. Their values grow with the level like the other items of the same slot and "
                         "class. In the name, {name} is the old name, {level} the level and {n} the position.",
                         (("like", "Copy item number", self._picked("item"), None), ("from", "First level", 10, None),
                          ("to", "Last level", 90, None), ("count", "How many", 9, None),
                          ("first", "First new number", self._next_free("item"), None),
                          ("name", "Name", "{name} {level}", None)), "860x680")
        cols = ("level", "damage", "defence", "hit rate", "price")
        tree = self.tree(win.box, cols, (70, 150, 200, 90, 130), icon_col=False)

        def plan():
            tree.delete(*tree.get_children())
            nums = [self._num(win, k) for k in ("like", "from", "to", "count")]
            if None in nums:
                return None
            like, a, b, count = nums
            it = self._shown("item", like)
            if it is None:
                self._missing("item", like, win)
                return None
            if not it.get("level") or not any(it.get(f) for f in itemtools.POWER):
                win.out.configure(text=T("This item has no level or no attack and defence values, so there is nothing "
                                         "to grow."), fg=G.RED)
                return None
            if not 1 <= a <= 255 or not 1 <= b <= 255 or not 1 <= count <= 100:
                win.out.configure(text=T("Levels go from 1 to 255, and at most 100 items at once."), fg=G.RED)
                return None
            lvls = itemtools.levels(min(a, b), max(a, b), count)
            items = self._all_shown("item")
            for lv in lvls:
                x = itemtools.for_level(items, it, lv)
                tree.insert("", "end", values=(lv, f"{x['damage_min']} - {x['damage_max']}" if x.get("damage_max")
                            else "", " / ".join(str(x.get(f, 0)) for f in itemtools.POWER[2:])
                            if x.get("close_defence") else "", x.get("hit_rate", ""), f"{x.get('price', 0):,}"))
            win.out.configure(text=M(f"{len(lvls)} items will be made"), fg=G.TEXT)
            return lvls

        def go():
            lvls = plan()
            first = self._num(win, "first")
            if not lvls or first is None:
                return None
            done = self.make_series(self._num(win, "like"), lvls, first, win.v["name"].get().strip())
            self.refresh_records("item", [d[0] for d in done])
            win.out.configure(text=M(f"{len(done)} items made: {done[0][0]} to {done[-1][0]}. Your server must know "
                                     f"the new numbers too."), fg=G.GREEN)
            win.v["first"].set(str(self._next_free("item")))
            return done
        self._name_hint(win, "like", self._iname)
        self.button(win.bar, "Make the items", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Show the values", plan, None, "Small.TButton").pack(side="right", padx=8)
        win.plan, win.go, win.tree = plan, go, tree
        return win

    # ------------------------------------------------------------------ 43, 51: costumes
    def make_costumes(self, like: int, hours: list[int], first: int, name: str) -> list[tuple[int, int]]:
        words = dict(itemtools.DURATIONS)
        # the client writes the time into the name, so every language gets its own words
        per_lang = {"uk": {24: "(1 Day)", 72: "(3 Days)", 168: "(7 Days)", 720: "(30 Days)", 0: "(Permanent)"},
                    "pl": {24: "(1 dzień)", 72: "(3 dni)", 168: "(7 dni)", 720: "(30 dni)", 0: "(na stałe)"},
                    "de": {24: "(1 Tag)", 72: "(3 Tage)", 168: "(7 Tage)", 720: "(30 Tage)", 0: "(permanent)"},
                    "fr": {24: "(1 jour)", 72: "(3 jours)", 168: "(7 jours)", 720: "(30 jours)", 0: "(permanent)"}}
        import re
        out, nxt = [], first
        _, dat = self.dat_file(self.kind_file("item"))
        for h in hours:
            while str(nxt) in dat.index:
                nxt += 1

            def rename(lc, old, h=h):
                base = name or re.sub(r"\s*\([^()]*\)\s*$", "", old)
                return f"{base} {per_lang.get(lc, per_lang['uk']).get(h, words.get(h, ''))}".strip()
            if self.copy_record("item", like, nxt, rename=rename):
                self._set_values("item", nxt, {"valid_hours": h})
                out.append((nxt, h))
                nxt += 1
        return out

    def open_costume_set(self):
        if not self._need_db():
            return None
        win = self._form("Costume for 1, 7, 30 days and for ever", "Pick a costume, hat, weapon skin or wings: you get "
                         "one copy for each time you tick, with the time in the name in every language. The time runs "
                         "from the moment the player puts it on.",
                         [("like", "Copy item number", self._picked("item"), None),
                          ("name", "New name (empty = the old one)", "", None),
                          ("first", "First new number", self._next_free("item"), None)]
                         + [(str(h), t, h != 72, bool) for h, t in itemtools.DURATIONS], "680x520")

        def go():
            like, first = self._num(win, "like"), self._num(win, "first")
            if like is None or first is None:
                return None
            it = self._shown("item", like)
            if it is None:
                self._missing("item", like, win)
                return None
            if "valid_hours" not in it:
                win.out.configure(text=T("This item is not a costume, costume hat, weapon skin or wings."), fg=G.RED)
                return None
            done = self.make_costumes(like, [h for h, _ in itemtools.DURATIONS if win.v[str(h)].get()], first,
                                      win.v["name"].get().strip())
            if not done:
                return None
            self.refresh_records("item", [d[0] for d in done])
            name = self.name_fn("item")
            win.out.configure(text="\n".join(f"{v}   {name(v)}" for v, _ in done), fg=G.GREEN)
            win.v["first"].set(str(self._next_free("item")))
            return done
        self._name_hint(win, "like", self._iname)
        self.button(win.bar, "Make the costumes", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win

    # ------------------------------------------------------------------ 41: copy values
    def open_copy_values(self):
        if not self._need_db():
            return None
        from .gui_edit2 import parse_numbers
        win = self._form("Copy values from one item to many", "Tick the values to copy. Items that do not have a value "
                         "(a potion has no attack) keep theirs.",
                         (("from", "From item number", self._picked("item"), None),
                          ("to", "To items (4, 5, 10-12)", "", None)), "720x620")
        lb = tk.Listbox(win.box, bg=G.FIELD, fg=G.TEXT, selectbackground=G.ACCENT, selectforeground="#111", bd=0,
                        highlightthickness=0, font=(G.UI, 10), selectmode="multiple", activestyle="none",
                        exportselection=False)
        lb.pack(fill="both", expand=True)
        ids: list[str] = []

        def fill(*_):
            lb.delete(0, "end")
            ids.clear()
            v = win.v["from"].get().strip()
            _, dat = self.dat_file(self.kind_file("item"))
            if v not in dat.index:
                return
            fields, vals = gameedit.values("item", dat, v)
            for f in fields:
                if f[0] in vals:
                    ids.append(f[0])
                    lb.insert("end", f"{T(f[1])}:   {vals[f[0]]}")
                    if f[0] in itemtools.POWER + ("hit_rate", "dodge"):
                        lb.selection_set("end")

        def go():
            src = self._num(win, "from")
            targets = parse_numbers(win.v["to"].get())
            if src is None:
                return None
            path, dat = self.dat_file(self.kind_file("item"))
            if str(src) not in dat.index:
                self._missing("item", src, win)
                return None
            done = itemtools.copy_values(dat, src, targets, [ids[i] for i in lb.curselection()])
            for v in done:
                self.mark_dirty(path, f"item {v}")
            self.refresh_records("item", list(done))
            win.out.configure(text=M(f"{len(done)} of {len(targets)} items changed"), fg=G.GREEN if done else G.TEXT)
            return done
        self._name_hint(win, "from", self._iname)
        win.v["from"].trace_add("write", fill)
        self.button(win.bar, "Copy the values", go, "ok", "Accent.TButton").pack(side="right")
        fill()
        win.go, win.lb, win.ids = go, lb, ids
        return win

    # ------------------------------------------------------------------ 38: +0 ... +10
    def open_upgrade_preview(self):
        if not self._need_db():
            return None
        win = self._form("An item at +0 to +10", "Attack or defence of a weapon or armour at every upgrade, with the "
                         "percentages open servers commonly use (+10 = 200 % more). Your server may use others.",
                         (("item", "Item number", self._picked("item"), None),), "960x560")
        cols = ("upgrade", "bonus") + tuple(label for _, label in STATS)
        tree = self.tree(win.box, cols, (100, 80, 130, 130, 150, 150, 150), icon_col=False)

        def fill(*_):
            tree.delete(*tree.get_children())
            v = win.v["item"].get().strip()
            it = self._shown("item", v) if v.isdigit() else None
            if not it or not any(it.get(f) for f, _ in STATS):
                win.out.configure(text=T("Type the number of a weapon or armour."))
                return []
            win.out.configure(text="")
            rows = itemtools.upgrade_rows(it)
            for r in rows:
                tree.insert("", "end", values=(f"+{r['plus']}", f"{r['percent']} %") + tuple(
                    r.get(f, "") for f, _ in STATS), tags=("odd",) if r["plus"] % 2 else ())
            return rows
        self._name_hint(win, "item", self._iname)
        win.v["item"].trace_add("write", fill)
        fill()
        win.fill, win.tree = fill, tree
        return win

    # ------------------------------------------------------------------ 46: gaps
    def _desc_fn(self, kind: str):
        _, dat = self.dat_file(self.kind_file(kind))
        _, lf = self.lang_file(self.db_lang or "uk", gameedit.KINDS[kind]["table"])

        def desc(v):
            try:
                return lf.get(gameedit.text_keys(kind, dat.record(v))[1]) if lf else ""
            except KeyError:
                return ""
        return desc

    def open_item_gaps(self):
        if not self._need_db():
            return None
        icon_ids = None
        ip = self.gpath("NSipData.NOS")
        if os.path.isfile(ip):
            try:
                icon_ids = {e.id for e in self._read_any(ip)[2]}
            except Exception:  # noqa: BLE001
                icon_ids = None
        found = itemtools.gaps(self._all_shown("item"), self.name_fn("item"), self._desc_fn("item"), icon_ids)
        rows = [(v, nm) + tuple("✖" if x else "" for x in lacks) for v, nm, *lacks in found]
        return self._list_window("Items that lack something", "Items without a name, description, icon or price (only "
                                 "items that can be sold need a price). The game itself has many unused ones. Click a "
                                 "column title to sort.",
                                 ("vnum", "name", "no name", "no description", "no icon", "no price"),
                                 (70, 240, 110, 130, 110, 100), rows, "items")

    # ------------------------------------------------------------------ 52: item card
    def item_card(self, vnum: int) -> str | None:
        it = self._shown("item", vnum)
        if it is None:
            return None
        _, dat = self.dat_file(self.kind_file("item"))
        fields, vals = gameedit.values("item", dat, vnum)
        skip = {"icon", "class_mask", "tradable", "droppable", "soldable", "basic_upgrade", "heroic", "sp_type"}
        rows = []
        if it.get("damage_max"):
            rows.append((T("Damage"), f"{it.get('damage_min', 0)} - {it['damage_max']}"))
            skip |= {"damage_min", "damage_max"}
        for f in fields:
            x = vals.get(f[0])
            if f[0] in skip or not x and f[0] != "valid_hours":
                continue
            if f[0] == "valid_hours":
                rows.append((T("Works for"), T(dict(itemtools.DURATIONS).get(x, "")) or f"{x} h"))
            else:
                rows.append((T(f[1]), f"{x:,}" if isinstance(x, int) else str(x)))
        icon = ""
        if self.icon_archive is None:
            self._item_photo(str(vnum))
        e = self.icon_archive[1].get(int(it.get("icon") or 0)) if self.icon_archive else None
        img = zlibnos.image(24, e.data()) if e else None
        if img and img[0]:
            icon = "data:image/png;base64," + base64.b64encode(zlibnos.png(*img)).decode()
        sub = "  ·  ".join([T(it.get("slot") or it.get("type") or "")] + [T(c) for c in it.get("classes", [])
                                                                          if c != "all"])
        return itemtools.card_page(self.name_fn("item")(vnum) or f"#{vnum}", sub, rows,
                                   (self._desc_fn("item")(vnum) or "").replace("[n]", "\n").strip(), icon, f"#{vnum}",
                                   f"item_{vnum}.png", T("Save as PNG"))

    def open_item_card(self, vnum: int | None = None, path: str | None = None):
        if not self._need_db():
            return None
        if vnum is None:
            got = self._picked("item")
            if not got:
                messagebox.showinfo("Item card", "Pick an item in the database first.")
                return None
            vnum = int(got)
        page = self.item_card(vnum)
        if page is None:
            self._missing("item", vnum)
            return None
        path = path or os.path.join(G.CACHE, f"item_{vnum}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(page)
        self.status.set(T("The card opens in your browser - press the button under it to save the picture."))
        if not getattr(self, "_testing", False):
            webbrowser.open("file:///" + os.path.abspath(path).replace("\\", "/"))
        return path

    # ------------------------------------------------------------------ 59: boss
    def make_boss(self, like: int, name: str, times: dict, drops=None, number: int | None = None) -> int:
        path, dat = self.dat_file(self.kind_file("monster"))
        new = number if number is not None and str(number) not in dat.index else max(dat.vnums()) + 1
        if not self.copy_record("monster", like, new, rename=lambda _lc, old: name or old):
            raise ValueError(f"monster {like} does not exist")
        self._set_values("monster", new, itemtools.boss(self._shown("monster", new), **times))
        if drops is not None:
            gameedit.set_drops(dat, new, drops)
        self.mark_dirty(path, f"new boss {new}")
        return new

    def open_boss_maker(self):
        if not self._need_db():
            return None
        win = self._form("Boss from a monster", "A stronger copy with its own number and name. The numbers say how many "
                         "times more it has than the monster it comes from. Drops: one per line - item number, chance "
                         "in %, amount.",
                         (("like", "Copy monster number", self._picked("monster"), None),
                          ("name", "Name of the boss", "", None), ("hp", "HP ×", 10, None),
                          ("damage", "Damage ×", 1.5, None), ("defence", "Defence ×", 1.2, None),
                          ("xp", "XP ×", 8, None)), "720x640")
        text = tk.Text(win.box, height=6, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                       font=(G.MONO, 10), highlightthickness=0)
        text.pack(fill="both", expand=True)

        def show(*_):
            v = win.v["like"].get().strip()
            m = self._shown("monster", v) if v.isdigit() else None
            if not m:
                win.out.configure(text="")
                return
            try:
                b = itemtools.boss(m, *(float(win.v[k].get().replace(",", ".")) for k in ("hp", "damage", "defence",
                                                                                        "xp")))
            except ValueError:
                return
            win.out.configure(fg=G.TEXT, text=f"HP {m['hp']:,} → {b['hp']:,}     {T('Damage')} "
                              f"{m['damage_min']}-{m['damage_max']} → {b['damage_min']}-{b['damage_max']}     "
                              f"XP {m['xp']:,} → {b['xp']:,}")

        def like_changed(*_):
            v = win.v["like"].get().strip()
            _, dat = self.dat_file(self.kind_file("monster"))
            if v in dat.index:
                text.delete("1.0", "end")
                text.insert("1.0", "\n".join(f"{i} {c:g} {a}" for i, c, a in gameedit.get_drops(dat, v)))
            show()

        def go():
            like = self._num(win, "like")
            times = {k: self._num(win, k, whole=False) for k in ("hp", "damage", "defence", "xp")}
            if like is None or None in times.values():
                return None
            try:
                new = self.make_boss(like, win.v["name"].get().strip(), times,
                                     gameedit.parse_drops(text.get("1.0", "end")))
            except (ValueError, UnicodeEncodeError) as e:
                messagebox.showerror("Monster", M(f"Check the numbers.\n\n{e}"), parent=win)
                return None
            self.refresh_records("monster", [new])
            win.destroy()
            self.jump("monsters", str(new))
            return new
        self._name_hint(win, "like", self._mname)
        win.v["like"].trace_add("write", like_changed)
        for k in ("hp", "damage", "defence", "xp"):
            win.v[k].trace_add("write", show)
        self.button(win.bar, "Make the boss", go, "ok", "Accent.TButton").pack(side="right")
        like_changed()
        win.go, win.text = go, text
        return win

    # ------------------------------------------------------------------ 54: a whole map
    def _need_world(self) -> dict | None:
        w = self._world()
        if not w or not w.get("monsters"):
            messagebox.showinfo("Server world", "The game files do not say where monsters stand. Import your server's "
                                "SQL file first or place monsters: Tools → Server world.")
            return None
        return w

    def balance_map(self, map_id: int, low: int, high: int, copies: bool = False) -> list[tuple[int, int, int, int]]:
        """Every monster of a map to levels low..high (their order stays). copies: monsters that also stand on other
        maps get their own record for this map. Returns (old number, number now, old level, new level)."""
        w = self._world()
        places = itemtools.spots(w)
        here = sorted(v for v, m in places.items() if map_id in m)
        _, dat = self.dat_file(self.kind_file("monster"))
        old = {v: int(self._shown("monster", v).get("level") or 1) for v in here if str(v) in dat.index}
        if not old:
            return []
        a, b = min(old.values()), max(old.values())
        out, swap = [], {}
        for v, lv in old.items():
            new = low if a == b else round(low + (high - low) * (lv - a) / (b - a))
            to = v
            if copies and len(places[v]) > 1:
                to = max(dat.vnums()) + 1
                self.copy_record("monster", v, to)
                swap[v] = to
            if new != lv:
                self.monster_relevel(to, new)
            out.append((v, to, lv, new))
        if swap:
            for m in w["monsters"]:
                if int(m["map"]) == map_id and int(m["vnum"]) in swap:
                    m["vnum"] = swap[int(m["vnum"])]
            world.save(self.world_path(), w)
            other = getattr(self, "world_win", None)
            if other is not None and getattr(other, "W", None) is not None:
                other.W["monsters"] = w["monsters"]
        return out

    def open_map_balance(self):
        if not self._need_db() or not self._gd_ok():
            return None
        w = self._need_world()
        if not w:
            return None
        win = self._form("Move all monsters of a map to a level", "The weakest monster of the map gets the first level, "
                         "the strongest the last, the others fall in between. Every monster stays as tough for its level "
                         "as it was.",
                         (("map", "Map number", getattr(self, "mp_id", None) or "", None),
                          ("low", "Lowest level", 20, None), ("high", "Highest level", 25, None),
                          ("copies", "Own copies for monsters that also stand on other maps", True, bool)), "820x620")
        tree = self.tree(win.box, ("vnum", "name", "level", "other maps"), (80, 330, 80, 200), icon_col=False)

        def fill(*_):
            tree.delete(*tree.get_children())
            t = win.v["map"].get().strip()
            if not t.isdigit():
                return []
            places = itemtools.spots(self._world())
            rows = []
            for v, m in sorted(places.items()):
                s = self._shown("monster", v) if int(t) in m else None
                if s:
                    rows.append((v, self._mname(v), s.get("level"), ", ".join(str(x) for x in sorted(m) if x != int(t))))
                    tree.insert("", "end", values=rows[-1])
            win.out.configure(text=M(f"{len(rows)} kinds of monsters on this map"), fg=G.TEXT)
            return rows

        def go():
            nums = [self._num(win, k) for k in ("map", "low", "high")]
            if None in nums:
                return None
            if not 1 <= nums[1] <= nums[2] <= 255:
                win.out.configure(text=T("The lowest level must be at least 1 and not above the highest."), fg=G.RED)
                return None
            done = self.balance_map(*nums, copies=win.v["copies"].get())
            self.refresh_records("monster", [d[1] for d in done])
            fill()
            win.out.configure(text=M(f"{len(done)} monsters moved, {sum(d[0] != d[1] for d in done)} of them as own "
                                     f"copies"), fg=G.GREEN)
            return done
        self._name_hint(win, "map", lambda t: self._map_name(int(t)))
        win.v["map"].trace_add("write", fill)
        self.button(win.bar, "Move the monsters", go, "ok", "Accent.TButton").pack(side="right")
        fill()
        win.go, win.fill, win.tree = go, fill, tree
        return win

    # ------------------------------------------------------------------ 55: a fight
    def open_fight(self):
        if not self._need_db():
            return None
        classes = [T(x) for x in calc.CLASSES.values()]
        win = self._form("A fight against a monster", "A rough estimate of both sides: base attack of the class plus the "
                         "weapon against the monster's defence, and the monster's damage against the armour. No upgrades, "
                         "skills, elements, dodging or critical hits - use it to compare.",
                         (("cls", "Class", classes[1], classes), ("level", "Level", 30, None),
                          ("weapon", "Weapon (item number)", self._picked("item", "20"), None),
                          ("armour", "Armour (item number)", "", None),
                          ("monster", "Monster number", self._picked("monster", "24"), None),
                          ("speed", "Your hits per second", 1, None), ("hp", "Your HP (empty = not known)", "", None)),
                         "720x560")

        def run(*_):
            def num(k, d, fn=int):
                try:
                    return fn(win.v[k].get().strip().replace(",", "."))
                except ValueError:
                    return d
            m = self._shown("monster", num("monster", -1))
            if not m:
                win.out.configure(text=T("There is no monster with that number."), fg=G.RED)
                return None
            r = itemtools.fight(classes.index(win.v["cls"].get()), num("level", 1),
                                self._shown("item", num("weapon", -1)) or {}, self._shown("item", num("armour", -1)) or {},
                                m, num("speed", 1.0, float), num("hp", 0))
            lines = [M(f"You hit for {r['hit_min']:,} - {r['hit_max']:,}: {r['hits']:,} hits, about "
                       f"{r['seconds']:.0f} seconds."),
                     M(f"It hits you for {r['got_min']:,} - {r['got_max']:,}, about {r['got_hits']:,} times: "
                       f"{r['lost']:,} HP lost.")]
            if r["wins"] is not None:
                lines.append(T("You win.") if r["wins"] else T("You lose without potions."))
            win.out.configure(text="\n\n".join(lines), fg=G.TEXT if r["wins"] is None else G.GREEN if r["wins"]
                              else G.RED, font=(G.UI, 12))
            return r
        self._name_hint(win, "weapon", self._iname)
        self._name_hint(win, "armour", self._iname)
        self._name_hint(win, "monster", self._mname)
        for v in win.v.values():
            v.trace_add("write", run)
        run()
        win.run = run
        return win

    # ------------------------------------------------------------------ 56: too strong, too weak
    def open_odd_monsters(self):
        if not self._need_db() or not self._gd_ok():
            return None
        ms = self._all_shown("monster")
        med = analysis.level_medians(ms)
        found = [r for r in itemtools.odd_monsters(ms, med) if self._mname(r[0]).strip() and not
                 self._mname(r[0]).startswith("#")]                 # nameless ones are leftovers
        rows = [(v, self._mname(v), lv, f"{s:g} ×", f"{h:g} ×", f"{d:g} ×") for v, lv, s, h, d in found]
        win = self._list_window("Monsters too strong or too weak", "Compared with the usual (middle) monster of the same "
                                "level: 1 × = usual, 3 × = three times as strong. Bosses are left out; guards, pets and "
                                "event monsters are often odd on purpose.",
                                ("vnum", "name", "level", "strength", "HP", "damage"), (70, 300, 70, 100, 100, 100),
                                rows, "monsters")

        def fix():
            done = []
            for i in win.tree.selection():
                v = found[int(i)][0]
                if self._set_values("monster", v, itemtools.usual(self._shown("monster", v), med)):
                    done.append(v)
            self.refresh_records("monster", done)
            self.status.set(M(f"{len(done)} monsters now have the usual values of their level"))
            return done
        self.button(win.bar, "Give the marked ones usual values", fix, None, "Accent.TButton").pack(side="right",
                                                                                                  padx=8)
        win.fix, win.found = fix, found
        return win

    # ------------------------------------------------------------------ 57: skills of a monster
    def open_monster_skills(self):
        if not self._need_db():
            return None
        win = self._form("Skills of a monster", "One skill per line: skill number, chance in %. A third number of the "
                         "game's file is kept as it is. At most five.",
                         (("monster", "Monster number", self._picked("monster"), None),), "720x480")
        text = tk.Text(win.box, height=6, width=22, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                       font=(G.MONO, 11), highlightthickness=0)
        text.pack(side="left", fill="both", expand=True)
        names = tk.Label(win.box, text="", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 11), justify="left", anchor="nw", width=44)
        names.pack(side="left", fill="both", expand=True, padx=(10, 0))
        skill_name = self.name_fn("skill")
        _, sdat = self.dat_file(self.kind_file("skill"))

        def show(_e=None):
            try:
                rows = itemtools.parse_skills(text.get("1.0", "end"))
            except ValueError as e:
                names.configure(text=M(str(e)), fg=G.RED)
                return None
            names.configure(fg=G.TEXT, text="\n".join(
                f"{s}  {skill_name(s) or '-'}   {c} %" if str(s) in sdat.index else M(f"{T('skill')} {s} does not exist.")
                for s, c, _ in rows))
            return rows

        def load(*_):
            v = win.v["monster"].get().strip()
            _, dat = self.dat_file(self.kind_file("monster"))
            text.delete("1.0", "end")
            if v in dat.index:
                text.insert("1.0", "\n".join(f"{s} {c} {t}" for s, c, t in itemtools.monster_skills(dat, v)))
            show()

        def go():
            v, rows = self._num(win, "monster"), show()
            if v is None or rows is None:
                return False
            path, dat = self.dat_file(self.kind_file("monster"))
            if str(v) not in dat.index:
                self._missing("monster", v, win)
                return False
            bad = [s for s, _, _ in rows if str(s) not in sdat.index]
            if bad:
                self._missing("skill", bad[0], win)
                return False
            if itemtools.monster_skills(dat, v) != rows:
                itemtools.set_monster_skills(dat, v, rows)
                self.mark_dirty(path, f"skills of monster {v}")
                self.refresh_records("monster", [v])
            return True
        self._name_hint(win, "monster", self._mname)
        win.v["monster"].trace_add("write", load)
        text.bind("<KeyRelease>", show)
        self.button(win.bar, "Apply", go, "ok", "Accent.TButton").pack(side="right")
        load()
        win.go, win.text, win.show = go, text, show
        return win

    # ------------------------------------------------------------------ 60: one drop everywhere
    def open_item_drop(self):
        if not self._need_db():
            return None
        ops = {T("Multiply the chance by"): "multiply", T("Set the chance to (%)"): "set",
               T("Take it out of all drops"): "remove", T("Give it to monsters of these levels (%)"): "add"}
        win = self._form("Chance of one drop everywhere", "Change one item in the drops of all monsters at once. The "
                         "levels limit which monsters are touched (empty = all).",
                         (("item", "Item number", self._picked("item"), None),
                          ("op", "What to do", list(ops)[0], list(ops)), ("amount", "How much", 2, None),
                          ("low", "Monster level from", "", None), ("high", "Monster level to", "", None)), "820x640")
        tree = self.tree(win.box, ("vnum", "name", "level", "now", "after"), (80, 320, 70, 100, 100), icon_col=False)

        def run(dry=True):
            tree.delete(*tree.get_children())
            item = self._num(win, "item")
            amount = self._num(win, "amount", 0, whole=False)
            low, high = self._num(win, "low", 0), self._num(win, "high", 999)
            if None in (item, amount, low, high):
                return None
            op = ops[win.v["op"].get()]
            if str(item) not in getattr(self, "items_by", {}):
                self._missing("item", item, win)
                return None
            if op != "remove" and amount <= 0:
                win.out.configure(text=T("The number must be above 0."), fg=G.RED)
                return None
            if op == "add" and not (win.v["low"].get().strip() and win.v["high"].get().strip()):
                win.out.configure(text=T("Write both levels - otherwise every monster would drop it."), fg=G.RED)
                return None
            path, dat = self.dat_file(self.kind_file("monster"))
            lv = {v: int(m.get("level") or 0) for v, m in self._all_shown("monster").items()}
            res = itemtools.item_drop(dat, item, op, amount, [int(v) for v, x in lv.items() if low <= x <= high], dry)
            for v, a, b in res[:3000]:
                tree.insert("", "end", values=(v, self._mname(v), lv[str(v)], f"{a:g} %", f"{b:g} %"))
            if not dry and res:
                self.mark_dirty(path, f"drops of item {item}")
                self.refresh_records("monster", [r[0] for r in res])
            win.out.configure(text=M(f"{len(res)} monsters changed") if not dry else
                              M(f"{len(res)} monsters would change"), fg=G.TEXT if dry else G.GREEN)
            return res
        self._name_hint(win, "item", self._iname)
        self.button(win.bar, "Change the drops", lambda: run(False), "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Show first", run, None, "Small.TButton").pack(side="right", padx=8)
        win.run, win.ops = run, {o: t for t, o in ops.items()}
        return win

    # ------------------------------------------------------------------ 65, 58: farming
    def open_farm(self):
        if not self._need_db():
            return None
        win = self._form("Where to farm an item", "Monsters that drop it and the maps they stand on. Per hour = the most "
                         "you can get if every monster dies the moment it comes back; it needs the server world.",
                         (("item", "Item number", self._picked("item"), None),), "960x600")
        tree = self.tree(win.box, ("monster", "level", "per kill", "map", "monsters there", "per hour"),
                         (270, 70, 110, 220, 130, 110), icon_col=False)
        w = self._world()
        ms = self._all_shown("monster")

        def fill(*_):
            tree.delete(*tree.get_children())
            t = win.v["item"].get().strip()
            rows = itemtools.farm(int(t), ms, w) if t.isdigit() else []
            for i, r in enumerate(rows[:3000]):
                tree.insert("", "end", iid=str(i), values=(
                    f"{self._mname(r['monster'])}  (#{r['monster']})", r["level"], f"{r['each']:.3g}",
                    f"{r['map']}  {self._map_name(r['map'])}" if r["map"] is not None else T("not placed"),
                    r["count"] or "", f"{r['hour']:,.1f}" if r["hour"] else ""))
            win.rows = rows
            win.out.configure(text=M(f"{len({r['monster'] for r in rows})} monsters drop it"))
            return rows
        self._name_hint(win, "item", self._iname)
        win.v["item"].trace_add("write", fill)
        tree.bind("<Double-1>", lambda e: tree.selection() and self.jump(
            "monsters", str(win.rows[int(tree.selection()[0])]["monster"])))
        fill()
        win.fill, win.tree = fill, tree
        return win

    def open_map_yield(self):
        if not self._need_db():
            return None
        w = self._need_world()
        if not w:
            return None
        items = self._all_shown("item")
        found = itemtools.map_yield(self._all_shown("monster"), w, lambda i: items.get(str(i), {}).get("price", 0))
        rows = [(r["map"], self._map_name(r["map"]), r["count"], f"{r['low']}-{r['high']}", round(r["xp"]),
                 round(r["gold"])) for r in found]
        return self._list_window("XP and loot per hour on the maps", "The most an hour can give when every monster dies "
                                 "the moment it comes back - real players get a part of it, but the maps can be compared. "
                                 "Loot = shop price of the drops; server rates are not counted.",
                                 ("map", "name", "monsters", "levels", "XP per hour", "loot per hour"),
                                 (60, 260, 90, 90, 130, 130), rows)
