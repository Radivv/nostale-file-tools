"""An own specialist card: the card, its looks in another colour, and all of its skills. App inherits OwnSpMixin."""
from __future__ import annotations

import array
import os
import re
import sys
import tkinter as tk


from . import gamedata, looktools, pixels, skilltools, sprites, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


def clothes(px: bytes, hue: float, sat: float, light: float, skin: bool = True) -> bytes:
    """Another colour for everything but the skin of a figure."""
    new = pixels.recolor(px, hue, sat, light)
    if not skin:
        return new
    a, b = array.array("I", px), array.array("I", new)
    keep = {}
    for c in set(a):
        r, g, bl = c & 255, c >> 8 & 255, c >> 16 & 255
        keep[c] = r > 150 and r >= g > bl and .12 * r < r - bl < .62 * r and (g - bl) < .85 * (r - bl) and (g - bl) > .3 * (r - bl)
    return array.array("I", [c if keep[c] else d for c, d in zip(a, b)]).tobytes()


class OwnSpMixin:
    SP_TOOLS = [("Own specialist card…", "open_own_sp")]
    WEAR_TOOLS = [("Clothes, hats and weapons in your colour…", "open_own_wear")]

    # ------------------------------------------------------------------ the parts of it
    def sp_free(self) -> tuple[int, int]:
        """(a free look number, a free owner number for skills); both have to fit into one byte."""
        items, skills = self.dat_file(self.kind_file("item"))[1], self.dat_file(self.kind_file("skill"))[1]
        looks = self.looks_get(True)
        used = {i >> 24 for i in looks.by_id} if looks else set()
        used |= {gamedata.num(items.record(v), "INDEX", 7) for v in items.vnums() if gamedata.num(items.record(v), "INDEX", 5) == 12}
        used |= {gamedata.num(skills.record(v), "DATA", 3) for v in skills.vnums()}
        owners = set(skilltools.owners(skills))
        morph = next((m for m in range(2, 127) if m not in used and m > max((u for u in used if u < 100), default=1)), None) or next((m for m in range(2, 127) if m not in used), None)
        owner = next((c for c in range(max((o for o in owners if o < 126), default=31) + 1, 127) if c not in owners), None) or next((c for c in range(32, 127) if c not in owners), None)
        if morph is None or owner is None:
            raise ValueError(T("There is no free number for another specialist card."))
        return morph, owner

    def sp_files(self) -> dict[int, str]:
        """{number: name} of the archives with the pictures of players."""
        looks, out = self.looks_get(True), {}
        for f in looks.files if looks else ():
            m = re.match(r"NSppData([0-9A-F]{2})\.NOS$", f, re.I)
            if m:
                out[int(m[1], 16)] = f
        return out

    def sp_look_plan(self, morph: int) -> dict[int, bytes]:
        """{picture: its data} of everything a card's look is made of."""
        looks = self.looks_get(True)
        if looks is None:
            return {}
        want = {k for e in looks.index if e["id"] >> 24 == morph for k in [e["base"]] + e["keys"] if k >= 0}
        return {k: d for k, d in ((k, looks.entry(k)) for k in sorted(want)) if d is not None}

    def look_sprites_put(self, painted: dict[int, bytes], what: str) -> dict[int, int]:
        """New pictures of players: {old number: new data} -> {old number: new number}."""
        looks, files = self.looks_get(True), self.sp_files()
        held = set(looks.__dict__.get("extra", {}))
        for f in files.values():
            held |= set(looks.lookup.table(os.path.join(looks.folder, f)))
            p = os.path.abspath(self.gpath(f))
            if p in self.cache:
                held |= {e.id for e in self.cache[p][1]}
        entries = looks.index
        numbers = dict(zip(painted, looktools.free_sprites(entries, held, set(files), len(painted)))) if painted else {}
        extra, touched = looks.__dict__.setdefault("extra", {}), set()
        for k, data in painted.items():
            p, _, es = self._read_any(self.gpath(files[(numbers[k] // sprites.PER_FILE) % 32]))
            e = zlibnos.ZEntry(id=numbers[k], date=es[0].date if es else 0, size=0, packed=0, compressed=True, raw=b"")
            zlibnos.set_data(e, data)
            zlibnos.place(es, e)
            extra[numbers[k]] = e
            touched.add(p)
        for p in touched:
            self.mark_dirty(p, what)
        return numbers

    def look_index_put(self, entries: list[dict], what: str) -> None:
        looks, path = self.looks_get(True), os.path.abspath(self.gpath("NSpnData.NOS"))
        looks.by_id = {e["id"]: e for e in entries}
        raw = self.raw_files.get(path)
        if raw is None:
            with open(path, "rb") as f:
                raw = f.read()
        self.raw_files[path] = looktools.write_index(raw, entries)
        self.mark_dirty(path, what)

    def sp_look_put(self, morph: int, new_morph: int, painted: dict[int, bytes]) -> int:
        """The looks of a card again under a new number, with the pictures in `painted` ({old number: new data})."""
        numbers, entries = self.look_sprites_put(painted, f"looks of the new card {new_morph}"), self.looks_get(True).index
        n = 0
        for skin in sorted({e["id"] >> 16 for e in entries if e["id"] >> 24 == morph}):
            new = looktools.copy_skin(entries, skin, new_morph << 8 | skin & 255, numbers)
            entries.extend(new)
            n += len(new)
        entries.sort(key=lambda e: e["id"])
        self.look_index_put(entries, f"looks of the new card {new_morph}")
        return n

    def sp_data_put(self, card: int, owner: int, name: str, new_morph: int, new_owner: int, icon: int | None = None) -> tuple[int, dict[int, int]]:
        """The item and the skills. -> (item number, {old skill: new skill})"""
        old_name = self._any_name("item", card)
        path, items = self.dat_file(self.kind_file("item"))
        item = self._next_free("item")
        snap = self.snap_record("item", item)
        self.copy_record("item", card, item, rename=lambda _lc, _old: name)
        items.set(item, "INDEX", 7, new_morph)
        if icon:
            items.set(item, "INDEX", 6, icon)
        items.set(item, "DATA", 14, new_morph - 1)
        self.mark_dirty(path, f"new specialist card {item}")
        self.push_undo(snap)
        path, skills = self.dat_file(self.kind_file("skill"))
        made: dict[int, int] = {}
        for v in skilltools.owners(skills).get(owner, []):
            n = self._next_free("skill")
            snap = self.snap_record("skill", n)
            self.copy_record("skill", int(v), n)
            skills.set(n, "TYPE", 4, new_owner)
            if gamedata.num(skills.record(n), "DATA", 3) > 0:
                skills.set(n, "DATA", 3, new_morph)
            made[int(v)] = n
            self.push_undo(snap)
        for n in made.values():                              # what belongs together points at the new ones
            up = gamedata.num(skills.record(n), "DATA", 2)
            if up in made:
                skills.set(n, "DATA", 2, made[up])
        self.mark_dirty(path, f"{len(made)} skills of the new card {old_name or card}")
        return item, made

    def sp_icon(self, number: int, color: tuple) -> int | None:
        """The same icon in another colour under a new number."""
        pic = self.icon_picture(number)
        if not pic:
            return None
        path, by = self.icons_open()
        new = max(by) + 1
        like = by[max(by)]
        e = zlibnos.ZEntry(id=new, date=like.date, size=0, packed=0, compressed=like.compressed, raw=b"")
        zlibnos.set_data(e, zlibnos.encode_frames([(pic[0], pic[1], 0, 0, pixels.recolor(pic[2], *color))]))
        zlibnos.place(self._read_any(path)[2], e)
        self.mark_dirty(path, f"new icon #{new}")
        return new

    def sp_skill_colors(self, skills: list[int], color: tuple, tell=lambda i: None) -> int:
        """Icons and effects of these skills in another colour, as copies. Returns how many effects were made."""
        path, dat = self.dat_file(self.kind_file("skill"))
        there = all(os.path.isfile(self.gpath(f)) for f in ("NSeffData.NOS", "NStgeData.NOS", "NStpeData00.NOS"))
        made: dict[tuple[str, int], int | None] = {}
        for i, v in enumerate(skills):
            tell(i + 1)
            for col, kind in ((2, "icon"), (3, "fx"), (5, "fx")):
                old = gamedata.num(dat.record(v), "EFFECT", col)
                if old <= 0 or kind == "fx" and (not there or self.effect_get(old) is None):
                    continue
                if (kind, old) not in made:
                    try:
                        made[kind, old] = self.sp_icon(old, color) if kind == "icon" else self.effect_make(old, *color)
                    except ValueError:
                        made[kind, old] = None
                if made[kind, old]:
                    dat.set(v, "EFFECT", col, made[kind, old])
        self.mark_dirty(path, f"colours of {len(skills)} skills")
        return sum(1 for (k, _), n in made.items() if k == "fx" and n)

    # ------------------------------------------------------------------ clothes, hats and weapons in another colour
    def wear_plan(self, item: int) -> tuple[int, int, dict[int, bytes]]:
        """(layer, look number, {picture: its data}) of something a character wears or holds."""
        got, looks = self.item_look(item), self.looks_get(True)
        if not got or looks is None or got[1] <= 0:
            return -1, 0, {}
        layer = sprites.SLOT_LAYER[got[0]]
        want = {k for e in looks.index for sel, k in e["layers"][layer] if sel == got[1] and k >= 0}
        return layer, got[1], {k: d for k, d in ((k, looks.entry(k)) for k in sorted(want)) if d is not None}

    def wear_put(self, item: int, name: str, layer: int, look: int, painted: dict[int, bytes], color: tuple) -> tuple[int, int]:
        """The same thing as a new item in another colour. -> (item number, how many looks got it)"""
        entries = self.looks_get(True).index
        new = max((sel for e in entries for sel, _ in e["layers"][layer]), default=0) + 1
        n = 0
        if any(len(e["layers"][layer]) > 254 for e in entries if any(sel == look for sel, _ in e["layers"][layer])) or new > 65535:
            raise ValueError(T("There is no room for one more look of this kind."))
        numbers = self.look_sprites_put(painted, f"look of a new item from {item}")
        for e in entries:
            for sel, k in list(e["layers"][layer]):
                if sel == look:
                    e["layers"][layer].append((new, numbers.get(k, k)))
                    e["layers"][layer].sort(key=lambda c: c[0])
                    e["keys"].append(numbers.get(k, k))
                    n += 1
        self.look_index_put(entries, f"look of a new item from {item}")
        path, items = self.dat_file(self.kind_file("item"))
        num = self._next_free("item")
        snap = self.snap_record("item", num)
        self.copy_record("item", item, num, rename=lambda _lc, _old: name)
        items.set(num, "INDEX", 7, new)
        icon = self.sp_icon(gamedata.num(items.record(item), "INDEX", 6), color)
        if icon:
            items.set(num, "INDEX", 6, icon)
        self.mark_dirty(path, f"new item {num}")
        self.push_undo(snap)
        self._look_items = None
        return num, n

    def open_own_wear(self):
        if not self._need_db():
            return None
        win = self._form("Clothes, hats and weapons in your colour", "Makes a new item from one of the game: the same thing in another colour, on the character and as an icon. The old one stays as it is. "
                         "The number is the one of the item; skin that shows between the clothes keeps its colour.",
                         (("item", "Made from item", self._picked("item"), None), ("name", "Name of the new item", "", None), ("skin", "Leave the skin as it is", True, bool)), "900x680")
        self._name_hint(win, "item", self._iname)
        row = tk.Frame(win.box, bg=G.BG)
        row.pack(fill="x")
        vs = {}
        for k, word, lo, hi, start in (("hue", "Turn the colours", -180, 180, 120), ("sat", "How colourful", 0, 200, 100), ("light", "Light", 50, 150, 100)):
            tk.Label(row, text=T(word), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(0, 4))
            vs[k] = tk.DoubleVar(value=start)
            tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=vs[k], bg=G.BG, fg=G.DIM, troughcolor=G.FIELD, highlightthickness=0, bd=0, length=self.z(150),
                     activebackground=G.ACCENT, command=lambda _v: later()).pack(side="left", padx=(0, 14))
        view = tk.Frame(win.box, bg=G.PANEL)
        view.pack(fill="both", expand=True, pady=8)
        labs = [tk.Label(view, bg=G.PANEL) for _ in range(3)]
        for lab in labs:
            lab.pack(side="left", expand=True)
        st = {"job": None, "busy": False, "pic": {}}
        self._wear_win = win

        def color():
            return vs["hue"].get(), vs["sat"].get() / 100, vs["light"].get() / 100

        def paint(px):
            return clothes(px, *color(), win.v["skin"].get())

        def draw(*_):
            """Before, after, and the icon."""
            st["job"] = None
            t = win.v["item"].get().strip()
            got = self.item_look(t) if t.isdigit() else None
            if t not in st["pic"]:
                st["pic"][t] = None
                looks = self.looks_get(True)
                if got and looks:
                    layer = sprites.SLOT_LAYER[got[0]]
                    for e in sorted((e for e in looks.index if e["id"] >> 24 == 0 and any(s == got[1] for s, _ in e["layers"][layer])), key=lambda e: (e["id"] & 255 != 2, e["id"] >> 8 & 255, e["id"]))[:12]:
                        i = next(i for i, (s, _) in enumerate(e["layers"][layer]) if s == got[1])
                        raw = looks.entry(e["layers"][layer][i][1])
                        fr = next((f for f in zlibnos.frames(raw) if f[0] and f[1]), None) if raw else None
                        if fr:
                            st["pic"][t] = fr
                            break
            fr = st["pic"][t]
            icon = self.icon_picture(gamedata.num(self.dat_file(self.kind_file("item"))[1].record(t), "INDEX", 6)) if got else None
            for lab, pic in zip(labs, ((fr[0], fr[1], fr[4]) if fr else None, (fr[0], fr[1], paint(fr[4])) if fr else None, (icon[0], icon[1], pixels.recolor(icon[2], *color())) if icon else None)):
                lab.pic = self.photo(*pic, 240 if lab is not labs[2] else 96) if pic else None
                lab.configure(image=lab.pic or "")
            if not fr:
                win.out.configure(fg=G.DIM, text=T("The pictures of this item are not in the game folder.") if got else T("Pick clothes, a hat, a mask or a weapon.") if t else "")
            elif not st["busy"]:
                win.out.configure(text="")

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(120, draw)

        def go():
            t, name = win.v["item"].get().strip(), win.v["name"].get().strip()
            if not name or st["busy"]:
                win.out.configure(text=T("Give the new item a name."), fg=G.RED)
                return False
            layer, look, plan = self.wear_plan(int(t)) if t.isdigit() else (-1, 0, {})
            if not plan:
                draw()
                return False
            st["busy"], st["from"] = True, (int(t), name, layer, look, color())
            c, skin = color(), win.v["skin"].get()
            win.out.configure(text=M(f"Painting {len(plan)} pictures…"), fg=G.TEXT)
            self.run_bg("own_wear", lambda: {k: zlibnos.encode_frames([(*f[:4], clothes(f[4], *c, skin) if f[0] and f[1] else f[4]) for f in zlibnos.frames(d)]) for k, d in plan.items()})
            return True

        def done(painted, err):
            st["busy"] = False
            try:
                if err:
                    raise ValueError(str(err))
                item, name, layer, look, c = st["from"]
                win.made = num, n = self.wear_put(item, name, layer, look, painted, c)
            except (OSError, ValueError) as e:
                win.out.configure(text=str(e), fg=G.RED)
                return
            self.refresh_records("item", [num])
            win.out.configure(fg=G.GREEN, text=M(f"{name} is item {num} and shows in {n} poses. Press Save to write the files."))
        for v in (win.v["item"], win.v["skin"]):
            v.trace_add("write", later)
        self.button(win.bar, "Make the item", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        draw()
        win.go, win.done, win.made, win.st, win.vs, win.draw = go, done, None, st, vs, draw
        return win

    def _done_own_wear(self, res, err) -> None:
        win = getattr(self, "_wear_win", None)
        if win is not None and win.winfo_exists():
            win.done(res, err)

    # ------------------------------------------------------------------ the window
    def open_own_sp(self):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        names, _, keys = self._owner_list()
        cards = [(c, names[c][1]) for c in keys if names[c][1]]
        labels = [f"{names[c][0]}  #{item}" for c, item in cards]
        if not cards:
            self.status.set(T("There is no specialist card with skills in this game."))
            return None
        win = self._form("Own specialist card", "A new card made from one of the game: own number, own name, its looks in another colour, and copies of all its skills that you can change "
                         "without touching the old card. The server has to know new cards; NosCore reads them from the game data.",
                         (("card", "Made from", labels[0], labels), ("name", "Name of the new card", "", None), ("look", "New colour for its looks", True, bool), ("skin", "Leave the skin as it is", True, bool),
                          ("fx", "The same colour for its skills: icons and effects", True, bool)), "900x760")
        row = tk.Frame(win.box, bg=G.BG)
        row.pack(fill="x")
        vs = {}
        for k, word, lo, hi, start in (("hue", "Turn the colours", -180, 180, 120), ("sat", "How colourful", 0, 200, 100), ("light", "Light", 50, 150, 100)):
            tk.Label(row, text=T(word), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(0, 4))
            vs[k] = tk.DoubleVar(value=start)
            tk.Scale(row, from_=lo, to=hi, orient="horizontal", variable=vs[k], bg=G.BG, fg=G.DIM, troughcolor=G.FIELD, highlightthickness=0, bd=0, length=self.z(150),
                     activebackground=G.ACCENT, command=lambda _v: later()).pack(side="left", padx=(0, 14))
        view = tk.Frame(win.box, bg=G.PANEL)
        view.pack(fill="both", expand=True, pady=8)
        left, right = tk.Label(view, bg=G.PANEL), tk.Label(view, bg=G.PANEL)
        left.pack(side="left", expand=True)
        right.pack(side="left", expand=True)
        st = {"job": None, "busy": False, "plan": {}, "pic": {}}

        def card():
            return cards[labels.index(win.v["card"].get())]

        def morph_of(item) -> int:
            return gamedata.num(self.dat_file(self.kind_file("item"))[1].record(item), "INDEX", 7)

        def draw(*_):
            st["job"] = None
            looks, m = self.looks_get(True), morph_of(card()[1])
            if m not in st["pic"]:
                fr = None
                if looks:
                    ids = sorted((i for i in looks.by_id if i >> 24 == m), key=lambda i: (i & 255 != 2, i >> 8 & 255, i >> 16 & 255))
                    for i in ids[:6]:
                        try:
                            fr = next((f for f in looks.frames(i) if f[0] and f[1]), None)
                        except Exception:  # noqa: BLE001 - the picture file is not there
                            fr = None
                        if fr:
                            break
                st["pic"][m] = fr
            fr = st["pic"][m]
            if not fr:
                left.configure(image="", text=T("The pictures of this card are not in the game folder."), fg=G.DIM, font=(G.UI, 9))
                right.configure(image="", text="")
                return
            for lab, px in ((left, fr[4]), (right, clothes(fr[4], vs["hue"].get(), vs["sat"].get() / 100, vs["light"].get() / 100, win.v["skin"].get()) if win.v["look"].get() else fr[4])):
                lab.pic = self.photo(fr[0], fr[1], px, 260)
                lab.configure(image=lab.pic)

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(120, draw)

        def go():
            name = win.v["name"].get().strip()
            if not name:
                win.out.configure(text=T("Give the new card a name."), fg=G.RED)
                return False
            if st["busy"]:
                return False
            try:
                st["free"] = self.sp_free()
            except ValueError as e:
                win.out.configure(text=str(e), fg=G.RED)
                return False
            st["busy"], st["from"], st["name"] = True, card(), name
            win.out.configure(text=T("Painting the looks of the card… this can take a minute."), fg=G.TEXT)
            h, s, li = vs["hue"].get(), vs["sat"].get() / 100, vs["light"].get() / 100
            m, paint = morph_of(st["from"][1]), win.v["look"].get()
            self._sp_win = win

            plan, skin = self.sp_look_plan(m) if paint else {}, win.v["skin"].get()

            def work():
                return {k: zlibnos.encode_frames([(*f[:4], clothes(f[4], h, s, li, skin) if f[0] and f[1] else f[4]) for f in zlibnos.frames(d)]) for k, d in plan.items()}
            self.run_bg("own_sp", work)
            return True

        def done(painted, err):
            st["busy"] = False
            if err:
                win.out.configure(text=str(err), fg=G.RED)
                return
            (owner, item), (new_morph, new_owner) = st["from"], st["free"]
            m = morph_of(item)
            color = (vs["hue"].get(), vs["sat"].get() / 100, vs["light"].get() / 100)
            icon = self.sp_icon(gamedata.num(self.dat_file(self.kind_file("item"))[1].record(item), "INDEX", 6), color) if painted else None
            try:
                n = self.sp_look_put(m, new_morph, painted) if self.looks_get(True) else 0
            except (OSError, ValueError) as e:
                win.out.configure(text=str(e), fg=G.RED)
                return
            new, skills = self.sp_data_put(item, owner, st["name"], new_morph, new_owner, icon)
            if win.v["fx"].get():
                self.sp_skill_colors(list(skills.values()), color, lambda i: (win.out.configure(text=T("Painting the skills…") + f"  {i} / {len(skills)}"), win.update_idletasks()))
            self.refresh_records("skill", list(skills.values()))
            self.refresh_records("item", [new])
            win.made = (new, skills, new_morph, new_owner, n)
            win.out.configure(fg=G.GREEN, text=M(f"{st['name']} is item {new} with {len(skills)} own skills and {n} looks. Press Save to write the files."))
        for v in (win.v["card"], win.v["look"], win.v["skin"]):
            v.trace_add("write", later)
        self.button(win.bar, "Make the card", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        draw()
        win.go, win.done, win.made, win.st, win.vs, win.draw = go, done, None, st, vs, draw
        return win

    def _done_own_sp(self, res, err) -> None:
        win = getattr(self, "_sp_win", None)
        if win is not None and win.winfo_exists():
            win.done(res, err)
