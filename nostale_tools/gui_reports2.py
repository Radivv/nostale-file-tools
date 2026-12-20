"""Second set of reports: difficulty by level, quest goals, gold and loot by level, shop check, bestiary page.
App inherits Report2Mixin (after ReportMixin, whose _list_window it uses).
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox

from . import analysis, gameedit, i18n, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Report2Mixin:
    REPORT2_TOOLS = [("Difficulty by level…", "open_difficulty"), ("Quests with a wrong goal…", "open_quest_goals"),
                     ("Loot by level…", "open_economy"), ("Check the shops…", "open_shop_check"),
                     ("Bestiary page (HTML)…", "export_bestiary"), ("Bosses…", "open_bosses")]

    def _gd_ok(self) -> bool:
        if not self._need_db():
            return False
        if not self.gd.get("monsters"):
            messagebox.showinfo("Database", "These numbers come from gamedata.json - build the database again "
                                "(Database → Build) to make it.")
            return False
        return True

    # ------------------------------------------------------------------ 39
    def open_difficulty(self):
        if not self._gd_ok():
            return None
        d = analysis.difficulty(self.gd["monsters"])
        rows = [(r["level"], r["monsters"], r["hp"], r["damage"], r["defence"], r["xp"], r["kills"] or "") for r in d]
        win = self._list_window("Difficulty by level", "Average normal monster (no bosses) of each level. Kills = how "
                                "many such monsters a player kills for one level, with the XP of NosCore and no "
                                "level penalty. Jumps in the lines show levels where the game suddenly gets harder.",
                                ("level", "monsters", "HP", "damage", "defence", "XP", "kills"),
                                (60, 80, 90, 90, 90, 90, 90), rows)
        c = tk.Canvas(win, height=190, bg=G.FIELD, highlightthickness=0)
        c.pack(fill="x", padx=16, pady=(8, 0), after=win.winfo_children()[1])
        win.update_idletasks()
        W, H = max(c.winfo_width(), 780), 190
        lines = (("hp", G.RED, "HP"), ("damage", G.ACCENT, "damage"), ("kills", G.BLUE, "kills"))
        for n, (key, col, label) in enumerate(lines):
            vals = [(r["level"], r[key]) for r in d if r[key]]
            if len(vals) < 2:
                continue
            top = max(v for _, v in vals) or 1
            pts = []
            for lv, v in vals:
                pts += [30 + (lv - 1) / 98 * (W - 60), H - 20 - v / top * (H - 40)]
            c.create_line(*pts, fill=col, width=2)
            c.create_text(40 + n * 110, 12, text="■ " + T(label), fill=col, anchor="w", font=(G.UI, 9))
        for lv in (1, 20, 40, 60, 80, 99):
            c.create_text(30 + (lv - 1) / 98 * (W - 60), H - 8, text=str(lv), fill=G.DIM, font=(G.UI, 8))
        win.data = d
        return win

    # ------------------------------------------------------------------ 40
    def open_quest_goals(self):
        if not self._need_db():
            return None
        _, q = self.dat_file(self.kind_file("quest"))
        _, md = self.dat_file(self.kind_file("monster"))
        _, idat = self.dat_file(self.kind_file("item"))
        goals = {}
        for v in q.index:
            try:
                _, s = gameedit.values("quest", q, v)
                goals[int(v)] = (int(s["quest_type"]), int(s["goal_1"]))
            except Exception:  # noqa: BLE001
                continue
        bad = analysis.quest_goal_problems(goals, set(md.vnums()), set(idat.vnums()))
        name = self.name_fn("quest")
        rows = [(qv, T("hunt") if t == analysis.HUNT else T("bring"), g,
                 M(f"no monster {g}") if what == "monster" else M(f"no item {g}"), name(str(qv)) or "")
                for qv, t, g, what in bad]
        return self._list_window("Quests with a wrong goal", "Hunting quests whose monster and bringing quests whose "
                                 "item is not in the game files - players could never finish them. Other quest types "
                                 "are not checked.", ("quest", "kind", "goal", "problem", "name"),
                                 (80, 80, 80, 200, 300), rows, "quests")

    # ------------------------------------------------------------------ 42
    def open_economy(self):
        if not self._gd_ok():
            return None
        e = analysis.economy(self.gd["monsters"], self.gd["items"])
        rows = [(r["levels"], r["monsters"], r["items_worth"]) for r in e]
        return self._list_window("Loot by level", "What the items one kill of a normal monster drops are worth on "
                                 "average, at shop price (a shop buys them back for less). The gold on the ground is "
                                 "given by the server, not by the game files. Compare it with the prices in your "
                                 "shops.", ("levels", "monsters", "items worth"), (120, 120, 200), rows)

    # ------------------------------------------------------------------ 46
    def open_shop_check(self):
        if not self._gd_ok():
            return None
        w = self._world()
        if not w or not any(n.get("shop") for n in w.get("npcs", [])):
            messagebox.showinfo("Server world", "The server world has no shops yet (Tools - Server world).")
            return None
        words = {"missing": "item does not exist", "price 0": "price is 0", "twice": "sold twice in one shop"}
        rows = [(npc, mp, v, self._iname(v), T(words[p])) for npc, mp, v, p in analysis.shop_problems(w, self.gd["items"])]
        return self._list_window("Check the shops", "Shops of the server world: items that do not exist, items that "
                                 "cost nothing and items listed twice in one shop.",
                                 ("NPC", "map", "item", "name", "problem"), (60, 60, 80, 300, 220), rows, "items")

    # ------------------------------------------------------------------ 37
    def export_bestiary(self, out: str | None = None):
        if not self._gd_ok():
            return None
        w = self._world() or {}
        places: dict[int, list[int]] = {}
        for m in w.get("monsters", []):
            places.setdefault(int(m["vnum"]), [])
            if m["map"] not in places[int(m["vnum"])]:
                places[int(m["vnum"])].append(m["map"])
        mons = [m for m in self.gd["monsters"].values() if int(m.get("level") or 0) > 0 and int(m.get("hp") or 0) > 0
                and (not places or int(m["vnum"]) in places)]
        mons.sort(key=lambda m: (int(m.get("level") or 0), int(m["vnum"])))
        out = out or filedialog.asksaveasfilename(defaultextension=".html", initialfile="bestiary.html",
                                                  filetypes=[("HTML", "*.html")])
        if not out:
            return None
        page = analysis.bestiary_html(mons, self._mname, self._iname, places, T("Bestiary"))
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        self.status.set(M(f"Saved {os.path.basename(out)}: {len(mons)} monsters of the server world") if places
                        else M(f"Saved {os.path.basename(out)}: {len(mons)} monsters"))
        if not getattr(self, "_testing", False):
            try:
                webbrowser.open("file://" + os.path.abspath(out))
            except Exception:  # noqa: BLE001
                pass
        return out, len(mons)

    # ------------------------------------------------------------------ 59
    def open_bosses(self):
        if not self._gd_ok():
            return None
        w = self._world()
        rows = [(v, self._mname(v), lv, hp, ", ".join(map(str, maps_)) or "-")
                for v, lv, hp, maps_ in world.bosses(self.gd["monsters"], w)]
        return self._list_window("Bosses", "Every monster the game files mark as a boss, and the maps where your server "
                                 "world places it (- = nowhere yet; raids and events place bosses on their own).",
                                 ("vnum", "name", "level", "HP", "maps"), (80, 320, 70, 110, 180), rows, "monsters")
