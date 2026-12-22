"""Skills and buffs: what effects mean in words, effects put in by words, a new skill step by step, two classes or
specialist cards side by side, specialist cards, and buffs nobody gives.  App inherits SkillsMixin.
"""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox, ttk

from . import effects, gameedit, i18n, skilltools
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
KINDS = ("skill", "buff", "item", "monster")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class SkillsMixin:
    SKILL_TOOLS = [("New skill step by step…", "open_skill_wizard"), ("Two classes or cards side by side…", "open_class_compare"),
                   ("Specialist cards and their skills…", "open_sp_cards"), ("Who has this effect?…", "open_effect_search"),
                   ("Buffs nobody gives…", "open_unused_buffs"), ("Times and costs of many skills…", "open_skill_bulk")]

    # ------------------------------------------------------------------ words
    def _any_name(self, kind: str, v) -> str:
        fns = self.__dict__.setdefault("_name_fns", {})
        key = (kind, self.db_lang, self.gpath("x"))
        if key not in fns:
            fns[key] = self.name_fn(kind)
        return (fns[key](int(v)) or "").replace("^", " ")

    def effect_words(self, kind: str, vnum) -> list[str]:
        """What a record does, in the sentences of the game."""
        self.__dict__.pop("_name_fns", None)
        try:
            _, dat = self.dat_file(self.kind_file(kind))
            return effects.sentences(dat, kind, vnum, self.effect_names(), self._any_name)
        except (KeyError, FileNotFoundError):
            return []

    def _dats4(self) -> dict:
        return {k: self.dat_file(self.kind_file(k))[1] for k in KINDS}

    def effect_picker(self, parent, put) -> tk.Toplevel:
        """Choose an effect by its sentence and type the numbers as you mean them; put(type, variant, first, second)."""
        nm = self.effect_names()
        rows = nm.templates()
        win = self._form("Effect in words", "Look for an effect, type its numbers as you read them in the sentence, and "
                         "it is put into the first empty slot. For a buff, monster or skill type its number.",
                         (("find", "Look for", "", None), ("a", "First number", "10", None), ("b", "Second number", "0", None),
                          ("lv", "The first number grows with the level", False, bool)), "860x640")
        tree = self.tree(win.box, ("type", "variant", "sentence"), (60, 60, 680), icon_col=False)
        st = {"rows": []}

        def fill(*_):
            q = win.v["find"].get().strip().lower().split()
            tree.delete(*tree.get_children())
            st["rows"] = [r for r in rows if all(x in r[3].lower() for x in q)]
            for i, r in enumerate(st["rows"]):
                tree.insert("", "end", iid=str(i), values=(r[0], r[1], r[3].replace("%%", "%").replace("%s", "…")),
                            tags=("odd",) if i % 2 else ())

        def build():
            if not tree.selection():
                return None
            t, v, minus, _ = st["rows"][int(tree.selection()[0])]
            try:
                a, b = (float(win.v[k].get().replace(",", ".") or 0) for k in ("a", "b"))
            except ValueError:
                return None
            return t, v, effects.raw_value(a, minus, bool(win.v["lv"].get())), effects.raw_value(b)

        def show(*_):
            got = build()
            if got:
                t, v, a, b = got
                win.out.configure(text=nm.say(effects.FIVE, (t, a, b, v, 0), self._any_name) or "")

        def go():
            got = build()
            if got is None:
                messagebox.showinfo("Effects", "Pick an effect in the list and check the numbers.", parent=win)
                return None
            if put(*got):
                win.destroy()
            return got
        win.v["find"].trace_add("write", fill)
        for k in ("a", "b", "lv"):
            win.v[k].trace_add("write", show)
        tree.bind("<<TreeviewSelect>>", show)
        tree.bind("<Double-1>", lambda _e: go())
        self.button(win.bar, "Put it in", go, "ok", "Accent.TButton").pack(side="right")
        fill()
        win.go, win.tree, win.rows = go, tree, st
        return win

    # ------------------------------------------------------------------ who has this effect
    def open_effect_search(self):
        if not self._need_db():
            return None
        nm = self.effect_names()
        self.__dict__.pop("_name_fns", None)
        win = self._form("Who has this effect?", "Type words from the sentence, for example: movement speed, summons, or the "
                         "name of a buff. Double-click opens the record.",
                         (("find", "Look for", "", None),
                          ("kind", "In", T("all"), [T("all")] + [T(gameedit.KINDS[k]["title"]) for k in KINDS])), "980x680")
        tree = self.tree(win.box, ("kind", "number", "name", "effect"), (80, 70, 220, 560), icon_col=False)
        data = []
        for kind, dat in self._dats4().items():
            for v in dat.vnums():
                for r in effects.read(dat, kind, v):
                    if not effects.is_empty(r["values"], r["names"]):
                        data.append((kind, v, r))
        st = {"rows": [], "words": {}}

        def fill(*_):
            q = win.v["find"].get().strip().lower().split()
            only = win.v["kind"].get()
            tree.delete(*tree.get_children())
            st["rows"] = []
            if not q:
                win.out.configure(text=M(f"{len(data):,} effects in the game. Type what you look for."))
                return
            for i, (kind, v, r) in enumerate(data):
                if only != T("all") and only != T(gameedit.KINDS[kind]["title"]):
                    continue
                if i not in st["words"]:
                    st["words"][i] = nm.say(r["names"], r["values"], self._any_name)
                if all(x in st["words"][i].lower() for x in q):
                    st["rows"].append((kind, v, st["words"][i]))
            for i, (kind, v, text) in enumerate(st["rows"][:3000]):
                tree.insert("", "end", iid=str(i), values=(T(gameedit.KINDS[kind]["title"]), v, self._any_name(kind, v), text),
                            tags=("odd",) if i % 2 else ())
            win.out.configure(text=M(f"{len(st['rows']):,} found"))

        def later(*_):
            if st.get("job"):
                win.after_cancel(st["job"])
            st["job"] = win.after(300, fill)
        win.v["find"].trace_add("write", later)
        win.v["kind"].trace_add("write", later)
        tree.bind("<Double-1>", lambda _e: tree.selection() and self.open_editor(
            st["rows"][int(tree.selection()[0])][0], str(st["rows"][int(tree.selection()[0])][1])))
        fill()
        win.fill, win.tree, win.rows = fill, tree, st
        return win

    # ------------------------------------------------------------------ buffs nobody gives
    def open_unused_buffs(self):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        dats, nm = self._dats4(), self.effect_names()
        used = effects.given_buffs(dats, nm)
        try:
            _, team = self.dat_file("team.dat")
            for v in team.vnums():
                used.setdefault(gameedit.team(team.record(v))["buff"], []).append(("team", v))
        except FileNotFoundError:
            pass
        rows = []
        for v in dats["buff"].vnums():
            name = self._any_name("buff", v)
            if v in used or not name or name.startswith("zts"):
                continue
            rows.append((v, name, " ".join(effects.sentences(dats["buff"], "buff", v, nm, self._any_name))))
        return self._list_window("Buffs nobody gives", "No skill, item, monster, team or other buff in the game files gives "
                                 "these buffs. Some of them are given by the server itself (events, raids), the rest are "
                                 "left over - good numbers to reuse for your own buffs.",
                                 ("number", "name", "effect"), (70, 220, 480), rows, "cards")

    def open_skill_bulk(self):
        self.show("database")
        if self.db:
            self.db_show("skills")
        self.bulk_change()
        return self._tool_win

    # ------------------------------------------------------------------ classes and cards
    def _owner_list(self) -> tuple[dict, list[str], list[int]]:
        _, skills = self.dat_file(self.kind_file("skill"))
        _, items = self.dat_file(self.kind_file("item"))
        names = skilltools.owner_names(skills, items, lambda v: self._any_name("item", v))
        keys = sorted(names)
        labels = [f"{c}  {T(names[c][0])}" for c in keys]
        return names, labels, keys

    def open_class_compare(self, a: int = 1, b: int = 2):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        names, labels, keys = self._owner_list()
        pick = (lambda c: labels[keys.index(c)] if c in keys else labels[0])
        win = self._form("Two classes or cards side by side", "Skills in the order of the skill bar, with the average of all "
                         "active skills at the top. Double-click opens a skill.",
                         (("a", "Left", pick(a), labels), ("b", "Right", pick(b), labels)), "1180x720")
        cols = ("slot", "skill", "cooldown", "MP", "range", "area")
        trees = {}
        for side in "ab":
            f = tk.Frame(win.box, bg=G.BG)
            f.pack(side="left", fill="both", expand=True, padx=(0, 8) if side == "a" else 0)
            lab = tk.Label(f, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 9), justify="left", anchor="w")
            lab.pack(fill="x", pady=(0, 6))
            t = self.tree(f, cols, (50, 220, 80, 60, 60, 60), icon_col=False)
            t.bind("<Double-1>", lambda _e, t=t: t.selection() and self.open_editor("skill", t.selection()[0]))
            trees[side] = (lab, t)

        def fill(*_):
            _, dat = self.dat_file(self.kind_file("skill"))
            own = skilltools.owners(dat)
            fn = gameedit.KINDS["skill"]["fn"]
            for side, (lab, t) in trees.items():
                c = keys[labels.index(win.v[side].get())]
                shown = [fn(dat.record(v)) for v in own.get(c, [])]
                s = skilltools.summary(shown)
                lab.configure(text=M(f"{s['skills']} active skills  ·  cooldown {s['cooldown']} s  ·  MP {s['mp']}  ·  cast "
                                     f"{s['cast']} s\nrange {s['range']}  ·  {s['wide']} hit an area  ·  {s['supports']} help "
                                     f"yourself or allies"))
                t.delete(*t.get_children())
                for i, x in enumerate(shown):
                    t.insert("", "end", iid=str(x["vnum"]), values=(
                        x["cast_id"] if x["skill_type"] == 1 else T(skilltools.KIND.get(x["skill_type"], "")),
                        self._any_name("skill", x["vnum"]) or f"#{x['vnum']}", f"{x['cooldown_seconds']:g} s", x["mp_cost"],
                        x["range"], x["area"]), tags=("odd",) if i % 2 else ())
        for k in "ab":
            win.v[k].trace_add("write", fill)
        fill()
        win.trees, win.fill = trees, fill
        return win

    def open_sp_cards(self):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        names, _, keys = self._owner_list()
        win = self.tool_window("Specialist cards and their skills", "1100x700")
        tk.Label(win, text=T("Specialist cards and their skills"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pick a card on the left. The game files hold its skills, looks and resistances; the points "
                             "(attack, defence, element, HP/MP) and the upgrade bonus are counted by the server."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=1060, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        left = tk.Frame(body, bg=G.BG, width=self.z(360))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        cards = self.tree(left, ("item", "card", "job level"), (60, 210, 70), icon_col=False)
        right = tk.Frame(body, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        info = tk.Label(right, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="w")
        info.pack(fill="x", pady=(0, 6))
        skills = self.tree(right, ("slot", "number", "skill", "what it does"), (50, 60, 170, 400), icon_col=False)
        what = tk.Label(right, text="", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 9), justify="left", anchor="nw", wraplength=660,
                        height=6, padx=10, pady=8)
        what.pack(fill="x", pady=(8, 0))
        rows = [(c, names[c][1]) for c in keys if names[c][1]]
        for i, (c, item) in enumerate(rows):
            x = self._shown("item", item) or {}
            cards.insert("", "end", iid=str(c), values=(item, names[c][0], x.get("job_level") or x.get("level") or ""),
                         tags=("odd",) if i % 2 else ())

        def show(*_):
            if not cards.selection():
                return
            c = int(cards.selection()[0])
            item = names[c][1]
            x = self._shown("item", item) or {}
            el = [f"{T(n)} {x[k]}" for k, n in (("fire_resistance", "Fire"), ("water_resistance", "Water"),
                                                 ("light_resistance", "Light"), ("dark_resistance", "Dark")) if x.get(k)]
            info.configure(text=f"{names[c][0]}   #{item}" + (f"   ·   {T('Element')}: {T(x['element'])}" if x.get("element")
                                                             else "") + ("   ·   " + ", ".join(el) if el else ""))
            skills.delete(*skills.get_children())
            _, dat = self.dat_file(self.kind_file("skill"))
            fn, nm = gameedit.KINDS["skill"]["fn"], self.effect_names()
            for i, v in enumerate(skilltools.owners(dat).get(c, [])):
                s = fn(dat.record(v))
                skills.insert("", "end", iid=str(v), values=(
                    s["cast_id"] if s["skill_type"] == 1 else T(skilltools.KIND.get(s["skill_type"], "")), v,
                    self._any_name("skill", v), " ".join(effects.sentences(dat, "skill", v, nm, self._any_name))),
                    tags=("odd",) if i % 2 else ())

        def words(*_):
            if skills.selection():
                what.configure(text="\n".join(self.effect_words("skill", skills.selection()[0])))
        cards.bind("<<TreeviewSelect>>", show)
        skills.bind("<<TreeviewSelect>>", words)
        skills.bind("<Double-1>", lambda _e: skills.selection() and self.open_editor("skill", skills.selection()[0]))

        def edit_card():
            if cards.selection():
                self.open_editor("item", str(names[int(cards.selection()[0])][1]))

        def new_skill():
            if cards.selection():
                self.open_skill_wizard(owner=int(cards.selection()[0]))
        self.button(bar, "Edit the card…", edit_card, None, "Small.TButton").pack(side="left")
        self.button(bar, "New skill for this card…", new_skill, None, "Small.TButton").pack(side="left", padx=8)
        if rows:
            cards.selection_set(str(rows[0][0]))
        win.cards, win.skills = cards, skills
        return win

    # ------------------------------------------------------------------ new skill
    def make_skill(self, like: int, new: int, name: str, cls: int | None, slot: int, values: dict, buff: int = 0,
                   chance: float = 100) -> bool:
        """New skill `new` from `like`; cls None keeps the owner; buff 0 leaves the effects as they are."""
        if not self.copy_record("skill", like, new, rename=lambda _lc, old: name or old):
            return False
        path, dat = self.dat_file(self.kind_file("skill"))
        if cls is not None:
            skilltools.give_to(dat, new, cls, slot)
        self._set_values("skill", new, values)
        if buff:
            rows = effects.read(dat, "skill", new)
            nm = self.effect_names()
            old = [r for r in rows if not effects.is_empty(r["values"], r["names"])
                   and nm.meaning(r["values"][0], r["values"][1]) == "buff"]
            free = [r for r in rows if effects.is_empty(r["values"], r["names"])]
            row = (old or free or [None])[0]
            if row is not None:
                me = dat.get(new, "TARGET", 2) == "1" and dat.get(new, "TARGET", 3) == "0"        # a skill for yourself
                third = row["values"][4] if old else (0 if me else 3)
                effects.write(dat, row, [25, 0, effects.raw_value(chance), effects.raw_value(buff), third])
        self.mark_dirty(path, f"skill {new}")
        return True

    def open_skill_wizard(self, like: int | None = None, owner: int | None = None):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        names, labels, keys = self._owner_list()
        _, dat = self.dat_file(self.kind_file("skill"))
        same = T("(as in the copied skill)")
        if like is None:
            got = self._picked("skill")
            like = int(got) if got else (skilltools.owners(dat).get(owner or 1) or [0])[0]
        win = self._form("New skill step by step", "Pick a skill that already looks the way you want: the new one gets its "
                         "animation, effect and icon. Then change what it does. Empty fields stay as they are.",
                         (("like", "Copy skill number", like, None), ("new", "New number", self._next_free("skill"), None),
                          ("name", "Name", "", None),
                          ("owner", "Belongs to", labels[keys.index(owner)] if owner in keys else same, [same] + labels),
                          ("slot", "Place on the skill bar", "", None), ("level", "Level needed", "", None),
                          ("cp_cost", "CP cost", "", None), ("price", "Price (gold)", "", None),
                          ("mp_cost", "MP cost", "", None), ("cooldown_seconds", "Cooldown (seconds)", "", None),
                          ("cast_time_seconds", "Cast time (seconds)", "", None), ("range", "Range (cells)", "", None),
                          ("area", "Area (cells)", "", None), ("buff", "Gives buff number", "", None),
                          ("chance", "Chance of the buff %", "100", None)), "860x800")
        fields = ("level", "cp_cost", "price", "mp_cost", "cooldown_seconds", "cast_time_seconds", "range", "area")
        self._name_hint(win, "like", lambda v: self._any_name("skill", v))
        self._name_hint(win, "buff", lambda v: self._any_name("buff", v))

        def cls_now():
            t = win.v["owner"].get()
            return None if t == same else keys[labels.index(t)]

        def old(*_):
            t = win.v["like"].get().strip()
            s = self._shown("skill", t) if t.isdigit() else None
            for f in fields:
                win.hint[f].configure(text=f"({s[f]:g})" if s else "")
            win.out.configure(text="\n".join(self.effect_words("skill", t)) if s else "", fg=G.TEXT)

        def slots(*_):
            c = cls_now()
            free = skilltools.free_slots(dat, c) if c is not None else []
            win.v["slot"].set(str(free[0]) if free else "")
            win.hint["slot"].configure(text=(T("free") + ": " + ", ".join(map(str, free[:12]))) if free else
                                       (T("no free place") if c is not None else ""))

        def go():
            try:
                num = (lambda k, d=0: float(win.v[k].get().strip().replace(",", ".") or d))
                like_, new = int(num("like")), int(num("new"))
                values = {f: num(f) for f in fields if win.v[f].get().strip()}
                values = {f: (x if f.endswith("seconds") else int(x)) for f, x in values.items()}
                slot, buff, chance = int(num("slot")), int(num("buff")), num("chance", 100)
            except ValueError:
                messagebox.showinfo("Numbers", "Check the numbers in the form.", parent=win)
                return None
            _, d = self.dat_file(self.kind_file("skill"))
            if str(like_) not in d.index:
                return self._missing("skill", like_, win)
            if str(new) in d.index or not 0 < new < 32768:
                win.out.configure(text=T("This number is taken or out of range (1 to 32767)."), fg=G.RED)
                return None
            if buff and str(buff) not in self.dat_file(self.kind_file("buff"))[1].index:
                return self._missing("buff", buff, win)
            if not self.make_skill(like_, new, win.v["name"].get().strip(), cls_now(), slot, values, buff, chance):
                return None
            self.refresh_records("skill", [new])
            self.jump("skills", str(new))
            win.out.configure(text=M(f"Skill {new} is ready:") + "\n" + "\n".join(self.effect_words("skill", new)) + "\n" +
                              T("Your server must know the new skill too."), fg=G.GREEN)
            win.v["new"].set(str(self._next_free("skill")))
            return new
        win.v["like"].trace_add("write", old)
        win.v["owner"].trace_add("write", slots)
        old()
        slots()
        self.button(win.bar, "Make the skill", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win
