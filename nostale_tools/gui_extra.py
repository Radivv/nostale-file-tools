"""Experience table, equipment set for a class and level, recipes with icons, client against a server database,
update of a mod pack.  Kept apart from gui.py only to keep that file readable; App inherits ExtraMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import calc, i18n, modpack, server, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
SET_SLOTS = ("Main weapon", "Secondary weapon", "Armor", "Hat", "Gloves", "Boots", "Necklace", "Ring", "Bracelet",
             "Mask")
CLASS_NAMES = ("Adventurer", "Swordsman", "Archer", "Mage", "Martial artist")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ExtraMixin:
    EXTRA_TOOLS = [("Experience: kills per level…", "open_xp_table"), ("Equipment set for a class and level…",
                                                                      "open_equipment_set"),
                   ("Recipes with icons (server)…", "open_recipe_preview"),
                   ("Client against a server database…", "open_server_compare")]

    # ------------------------------------------------------------------ 49: experience
    def xp_rows(self, vnum) -> list[tuple[int, int, int]]:
        m = self.gd.get("monsters", {}).get(str(vnum))
        if not m or not m.get("xp"):
            return []
        return calc.kills_per_level(int(m["xp"]), int(m.get("level", 1)))

    def open_xp_table(self, vnum=None):
        if not self._need_db():
            return None
        if vnum is None:
            got = self._selected_game_object()
            vnum = got[1] if got and got[0] == "monster" else None
        win = self.tool_window("Experience: kills per level", "620x620")
        tk.Label(win, text=T("Experience: kills per level"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("XP a character needs for the next level (the table of NosCore) and how many kills of the "
                             "chosen monster that is - with the usual cut when the monster is far below the player. "
                             "Server rates, group bonus and items are not counted."), bg=G.BG, fg=G.DIM,
                 font=(G.UI, 9), wraplength=580, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        tk.Label(top, text=T("Monster number"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        v = tk.StringVar(value=str(vnum or ""))
        ent = ttk.Entry(top, textvariable=v, width=10)
        ent.pack(side="left", padx=8)
        head = tk.Label(top, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10))
        head.pack(side="left", padx=8)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        tree = self.tree(box, ("level", "XP to next level", "kills"), (90, 200, 160), icon_col=False)

        def fill(*_):
            tree.delete(*tree.get_children())
            rows = self.xp_rows(v.get().strip())
            m = self.gd.get("monsters", {}).get(v.get().strip(), {})
            name = getattr(self, "mon_by", {}).get(v.get().strip(), [0, 0, ""])[2]
            head.configure(text=(f"{name}  ·  " + M(f"level {m.get('level')}, {m.get('xp')} XP per kill")) if rows
                           else (T("no monster with XP under this number") if v.get().strip() else ""))
            for i, (lv, need, kills) in enumerate(rows or [(lv, need, "") for lv, need in
                                                          zip(range(1, calc.MAX_LEVEL), calc.XP)]):
                tree.insert("", "end", values=(lv, f"{need:,}", f"{kills:,}" if kills != "" else ""),
                            tags=("odd",) if i % 2 else ())
            win.rows = rows
        ent.bind("<Return>", fill)
        fill()
        win.fill, win.v = fill, v
        return win

    # ------------------------------------------------------------------ 48: equipment set
    def equipment_set(self, cls: int, level: int, heroic: bool = False) -> list[tuple[str, dict | None]]:
        """(slot, best item) for a class (0-4) and level: highest level item that fits, then the best stats."""
        name = CLASS_NAMES[cls]
        best: dict[str, tuple] = {}
        for v, it in self.gd.get("items", {}).items():
            slot = it.get("slot")
            if slot not in SET_SLOTS:
                continue
            if it.get("heroic") and not heroic:
                continue
            classes = it.get("classes", ["all"])
            if "all" not in classes and name not in classes:
                continue
            lv = int(it.get("level", 0) or 0)
            if lv > level:
                continue
            power = (it.get("damage_max", 0) or 0) + (it.get("close_defence", 0) or 0) + \
                (it.get("distance_defence", 0) or 0) + (it.get("magic_defence", 0) or 0)
            key = (lv, power, -int(v))
            if slot not in best or key > best[slot][0]:
                best[slot] = (key, it)
        return [(s, best[s][1] if s in best else None) for s in SET_SLOTS]

    def open_equipment_set(self):
        if not self._need_db():
            return None
        win = self.tool_window("Equipment set", "760x560")
        tk.Label(win, text=T("Equipment set"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The best item of every slot that a class can wear at a level - handy to check that "
                             "each level range has gear, or to plan a starter set for your server."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=720, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        v_cls, v_lv, v_hero = tk.StringVar(value=T(CLASS_NAMES[1])), tk.StringVar(value="30"), tk.BooleanVar()
        ttk.Combobox(top, textvariable=v_cls, values=[T(c) for c in CLASS_NAMES], state="readonly", width=16).pack(
            side="left")
        tk.Label(top, text=T("Level"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(12, 4))
        ttk.Spinbox(top, from_=1, to=99, textvariable=v_lv, width=5).pack(side="left")
        tk.Checkbutton(top, text=T("Heroic items too"), variable=v_hero, bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD,
                       activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0, bd=0,
                       font=(G.UI, 9)).pack(side="left", padx=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        tree = self.tree(box, ("slot", "item", "level", "stats"), (150, 330, 60, 150), icon_col=False)
        win.photos = []

        def fill(*_):
            tree.delete(*tree.get_children())
            win.photos = []
            try:
                cls = [T(c) for c in CLASS_NAMES].index(v_cls.get())
                lv = int(v_lv.get())
            except ValueError:
                return []
            rows = self.equipment_set(cls, lv, v_hero.get())
            for slot, it in rows:
                if it is None:
                    tree.insert("", "end", values=(T(slot), T("nothing fits"), "", ""))
                    continue
                v = str(it["vnum"])
                stats = (f"{it.get('damage_min', 0)}-{it.get('damage_max', 0)}" if it.get("damage_max") else
                         "/".join(str(it.get(k, 0)) for k in ("close_defence", "distance_defence", "magic_defence"))
                         if it.get("close_defence") or it.get("magic_defence") else "")
                name = getattr(self, "items_by", {}).get(v, [0, 0, f"#{v}"])[2]
                tree.insert("", "end", iid=v, values=(T(slot), f"{name}  (#{v})",
                                                                        it.get("level", ""), stats))
            win.rows = rows
            return rows
        v_cls.trace_add("write", fill)
        v_lv.trace_add("write", fill)
        v_hero.trace_add("write", lambda *_: fill())
        tree.bind("<Double-1>", lambda e: tree.selection() and self.jump("items", tree.selection()[0]))
        fill()
        win.fill, win.v_cls, win.v_lv = fill, v_cls, v_lv
        return win

    # ------------------------------------------------------------------ 63: recipes with icons
    def open_recipe_preview(self):
        path = self.world_path()
        w = world.load(path) if os.path.isfile(path) else None
        recipes = w["recipes"] if w else []
        if not recipes:
            messagebox.showinfo("Recipes", "The server world has no recipes yet (Tools - Server world).")
            return None
        win = self.tool_window("Recipes with icons", "700x620")
        tk.Label(win, text=T("Recipes with icons"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 8))
        outer = tk.Frame(win, bg=G.BG)
        outer.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        cv = tk.Canvas(outer, bg=G.BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv, bg=G.BG)
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=inner, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        win.photos = []

        def item_cell(parent, vnum, amount):
            f = tk.Frame(parent, bg=G.FIELD)
            photo = self._item_photo(str(vnum)) if getattr(self, "icon_of", None) is not None else None
            if photo:
                win.photos.append(photo)
                tk.Label(f, image=photo, bg=G.FIELD).pack(side="left", padx=4, pady=2)
            name = getattr(self, "items_by", {}).get(str(vnum), [0, 0, f"#{vnum}"])[2]
            tk.Label(f, text=f"{amount} × {name}", bg=G.FIELD, fg=G.TEXT, font=(G.UI, 9)).pack(side="left", padx=4)
            return f
        for r in recipes:
            card = self.card(inner)
            card.pack(fill="x", pady=4)
            item_cell(card, r["item"], r["amount"]).pack(anchor="w", padx=10, pady=(8, 4))
            row = tk.Frame(card, bg=G.PANEL)
            row.pack(fill="x", padx=10, pady=(0, 8))
            tk.Label(row, text="←", bg=G.PANEL, fg=G.DIM, font=(G.UI, 11)).pack(side="left", padx=(0, 6))
            for g in r["ingredients"]:
                item_cell(row, g["item"], g["amount"]).pack(side="left", padx=3)
            if r.get("npc") is not None:
                tk.Label(row, text=M(f"NPC {r['npc'] + 1}"), bg=G.PANEL, fg=G.FAINT, font=(G.UI, 8)).pack(side="right")
        win.recipes = recipes
        return win

    # ------------------------------------------------------------------ 66: client against a server
    def client_numbers(self) -> dict[str, set[int]]:
        out = {k: set() for k in ("items", "monsters", "maps", "skills")}
        for kind, key in (("items", "items"), ("monsters", "monsters"), ("skills", "skills")):
            out[kind] = {int(v) for v in self.gd.get(key, {}) if str(v).lstrip("-").isdigit()}
        out["maps"] = set(getattr(self, "mp_entries_stu", {}) or {})
        return out

    def open_server_compare(self, path: str | None = None):
        if not self._need_db():
            return None
        path = path or filedialog.askopenfilename(title=T("Server database dump (.sql)"),
                                                  filetypes=[("SQL", "*.sql"), ("All files", "*.*")])
        if not path:
            return None
        with open(path, encoding="utf-8", errors="replace") as f:
            got = server.sql_numbers(f.read())
        res = server.compare(self.client_numbers(), got)
        if not res:
            messagebox.showinfo("Server database", "No INSERT statements for items, monsters, maps or skills were "
                                "found in this file.")
            return None
        win = self.tool_window("Client against a server database", "760x600")
        tk.Label(win, text=T("Client against a server database"), bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Only the numbers are compared. “Only in the client”: the game knows it, the server "
                             "does not (players never see it). “Only on the server”: the server sends it, the "
                             "client has no name or picture for it."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=720, justify="left").pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        tree = self.tree(box, ("what", "count", "numbers"), (220, 80, 400), icon_col=False)
        labels = {"items": "Items", "monsters": "Monsters", "maps": "Maps", "skills": "Skills"}
        for kind, r in res.items():
            for side, label in (("only_server", "only on the server"), ("only_client", "only in the client")):
                nums = r[side]
                tree.insert("", "end", values=(f"{T(labels[kind])}: {T(label)}", len(nums),
                                               ", ".join(map(str, nums[:40])) + (" …" if len(nums) > 40 else "")),
                            tags=("odd",) if side == "only_client" else ())
            tree.insert("", "end", values=(f"{T(labels[kind])}: {T('on both')}", r["both"], ""))
        win.result = res
        return win

    # ------------------------------------------------------------------ 71: pack update
    def modpack_make_update(self, old: str | None = None, new: str | None = None, out: str | None = None):
        ft = [("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")]
        old = old or filedialog.askopenfilename(title=T("The OLD version of the pack (what players have)"), filetypes=ft)
        if not old:
            return None
        new = new or filedialog.askopenfilename(title=T("The NEW version of the pack"), filetypes=ft)
        if not new:
            return None
        out = out or filedialog.asksaveasfilename(defaultextension=modpack.EXT, filetypes=ft,
                                                  initialfile=os.path.splitext(os.path.basename(new))[0] + "_update"
                                                  + modpack.EXT)
        if not out:
            return None
        try:
            kept = modpack.make_update(old, new, out)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return None
        n = sum(kept.values())
        self.status.set(f"Update pack written: {n} changes in {len(kept)} files "
                        f"({os.path.getsize(out) / 1024:,.0f} kB instead of {os.path.getsize(new) / 1024:,.0f} kB)")
        return kept
