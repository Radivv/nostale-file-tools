"""An example mod made step by step from the user's own game: a sword with its own icon, a boss with its own colour that drops
it, a place on a map, and a pack for friends.  Nothing is written until Save; one button takes everything back.
App inherits ExampleMixin.
"""
from __future__ import annotations

import copy
import sys
import tkinter as tk
from tkinter import messagebox

from . import gamedata, gameedit, i18n, maps, pixels, world, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
SWORD = {"uk": "Golden Example Sword", "pl": "Złoty miecz z przykładu", "de": "Goldenes Beispielschwert",
         "fr": "Épée d'or d'exemple"}
BOSS = {"uk": "Example Boss", "pl": "Boss z przykładu", "de": "Beispiel-Boss", "fr": "Boss d'exemple"}

# (key, title, what happens, how to do the same yourself)
STEPS = [
    ("item", "A new sword", "A copy of a sword of your game with its own number and its own name in every language.",
     "Yourself: Database → Items → New from this."),
    ("icon", "Its own icon", "The old icon in gold, added to the icon file as a new picture.",
     "Yourself: Gallery → icons → change the colours, or Tools → Icon from your own picture."),
    ("values", "Stronger than before", "Half as much damage on top, and a higher price.",
     "Yourself: Database → Items → Edit."),
    ("monster", "A boss", "A copy of a monster: five levels higher, with ten times the HP and its own name.",
     "Yourself: Database → Monsters → New from this, then Edit."),
    ("look", "Its own colour", "The pictures of the monster in another colour, as a new look.",
     "Yourself: Tools → New look of a monster (other colours)."),
    ("drop", "The boss drops the sword", "A line in its drop list: the new sword with a chance of 25 %.",
     "Yourself: Database → Monsters → Edit → drop list."),
    ("place", "A place on a map", "The boss stands on map 1 of the server world. This part is for a server of your own.",
     "Yourself: Maps → paint monsters, or drag them in the 3D map."),
    ("pack", "A pack for friends", "All of it in one file. Others put it on with Apply mod pack.",
     "Yourself: Home → Create mod pack."),
]


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ExampleMixin:
    EXAMPLE_TOOLS = [("Make an example mod…", "open_example")]

    # ------------------------------------------------------------------ what the example is made from
    def example_sword(self) -> int:
        """A simple sword with a name and a picture."""
        _, dat = self.dat_file(self.kind_file("item"))
        name, best = self.name_fn("item"), None
        for v in sorted(dat.vnums()):
            rec = dat.record(v)
            info = gamedata.item(rec)
            if info["type_id"] != 0:
                continue
            _, val = gameedit.values("item", dat, v)
            if val.get("damage_min") and val.get("damage_max") and val.get("price") and name(v):
                if val.get("class_mask") == 2 and int(val.get("level") or 0) >= 10 and self.icon_picture(val.get("icon") or -1):
                    return v                                 # 2 = swordsman
                best = best or v
        if best is None:
            raise ValueError(T("No weapon was found in the game files."))
        return best

    def example_monster(self) -> int:
        """A low monster with a name; one whose pictures can be recoloured when there is one."""
        _, dat = self.dat_file(self.kind_file("monster"))
        name, best, looks = self.name_fn("monster"), None, self.looks_get(False)
        tried = 0
        for v in sorted(dat.vnums()):
            _, val = gameedit.values("monster", dat, v)
            if not name(v) or not 3 <= int(val.get("level") or 0) <= 99 or int(val.get("hp") or 0) <= 0:
                continue
            best = best or v
            if looks is None or tried > 3000:
                break
            tried += 1
            look = self.monster_look(v)
            if look is None or not any(d[0] > 0 for d in gameedit.get_drops(dat, v)):
                continue
            pics = [zlibnos.frames(d) for d in map(looks.entry, looks.parts(look)) if d]
            if pics and pics[0] and pics[0][0][0] * pics[0][0][1] > 900:
                return v
        if best is None:
            raise ValueError(T("No monster was found in the game files."))
        return best

    # ------------------------------------------------------------------ the steps
    def example_do(self, key: str) -> str:
        """One step; returns what was made, in words."""
        ex = self.example
        return getattr(self, "_example_" + key)(ex)

    def _example_item(self, ex) -> str:
        src = self.example_sword()
        ex["item"] = new = self._next_free("item")
        old = self._iname(src)
        self.copy_record("item", src, new, names_by_lang={lc: SWORD.get(lc, SWORD["uk"]) for lc, _ in G.LANGS})
        ex["item_src"] = src
        self.refresh_records("item", [new])
        return f"#{src} {old}  →  #{new} {self._iname(new)}"

    def _example_icon(self, ex) -> str:
        _, dat = self.dat_file(self.kind_file("item"))
        _, val = gameedit.values("item", dat, ex["item"])
        pic = self.icon_picture(val.get("icon") or -1)
        if not pic:
            return ""
        w, h, rgba = pic
        gold = pixels.recolor(rgba, 0, 0, 1.1)
        gold = b"".join(bytes((min(255, gold[i] * 5 // 4), gold[i + 1], gold[i + 2] * 2 // 5, gold[i + 3]))
                        for i in range(0, len(gold), 4))
        path, entries = self.icons_open()
        number, like = max(entries) + 1, next(iter(entries.values()))
        e = zlibnos.ZEntry(id=number, date=like.date, size=0, packed=0, compressed=like.compressed, raw=b"")
        zlibnos.set_data(e, zlibnos.encode_frames([(w, h, 0, 0, gold)]))
        zlibnos.place(self._read_any(path)[2], e)
        if getattr(self, "icon_archive", None):
            self.icon_archive[1][number] = e
        self.mark_dirty(path, f"new icon #{number}")
        self._set_values("item", ex["item"], {"icon": number})
        self.refresh_records("item", [ex["item"]])
        ex["icon"] = number
        return M(f"New icon #{number}")

    def _example_values(self, ex) -> str:
        _, dat = self.dat_file(self.kind_file("item"))
        _, val = gameedit.values("item", dat, ex["item"])
        new = {k: int(val[k]) * 3 // 2 + 1 for k in ("damage_min", "damage_max") if val.get(k)}
        new["price"] = int(val.get("price") or 0) * 3 + 1000
        self._set_values("item", ex["item"], new)
        self.refresh_records("item", [ex["item"]])
        return f"{T('Damage')} {val.get('damage_min')}-{val.get('damage_max')}  →  {new.get('damage_min')}-{new.get('damage_max')}"

    def _example_monster(self, ex) -> str:
        src = self.example_monster()
        ex["monster"] = new = self._next_free("monster")
        old = self.name_fn("monster")(src)
        self.copy_record("monster", src, new, names_by_lang={lc: BOSS.get(lc, BOSS["uk"]) for lc, _ in G.LANGS})
        _, dat = self.dat_file(self.kind_file("monster"))
        self._set_values("monster", new, {"level": int(gameedit.values("monster", dat, new)[1]["level"]) + 5})
        hp = int(gameedit.values("monster", dat, new)[1]["hp"]) * 10
        self._set_values("monster", new, {"hp": hp})
        self.refresh_records("monster", [new])
        return f"#{src} {old}  →  #{new} {self.name_fn('monster')(new)}, {hp} HP"

    def _example_look(self, ex) -> str:
        _, dat = self.dat_file(self.kind_file("monster"))
        skin = int(gameedit.values("monster", dat, ex["monster"])[1]["skin"])
        try:
            new = self.make_look(skin, 140, 1.2, 1.0)
        except (ValueError, OSError, AttributeError, TypeError, KeyError):
            return ""                                        # the pictures of this monster are not on this computer
        self._set_values("monster", ex["monster"], {"skin": new})
        self.refresh_records("monster", [ex["monster"]])
        return M(f"New look #{new}")

    def _example_drop(self, ex) -> str:
        path, dat = self.dat_file(self.kind_file("monster"))
        drops = gameedit.get_drops(dat, ex["monster"])[:19]
        gameedit.set_drops(dat, ex["monster"], [(ex["item"], 25.0, 1)] + [d for d in drops if d[0] > 0])
        dat.changed = True
        self.mark_dirty(path, f"monster {ex['monster']}: drops #{ex['item']}")
        self.refresh_records("monster", [ex["monster"]])
        return f"{self._iname(ex['item'])}  ·  25 %"

    def _example_place(self, ex) -> str:
        w = self._world() or copy.deepcopy(world.EMPTY)
        cells = self.world_cells(1)
        x, y = 80, 100
        if cells is not None:
            free = [(a, b) for b in range(cells.h) for a in range(cells.w) if not cells.cells[b * cells.w + a] & maps.BLOCKED]
            if free:
                x, y = min(free, key=lambda p: (p[0] - cells.w // 2) ** 2 + (p[1] - cells.h // 2) ** 2)
        w["monsters"].append(world.monster(1, x, y, ex["monster"]))
        self._world_saved(w, M(f"Monster {ex['monster']} on map 1"))
        return f"{self._map_name(1) or 'map 1'}  ·  {x}, {y}"

    def _example_pack(self, ex) -> str:
        self.after(50, self.modpack_create)
        return T("The window for the pack opens. Give it a name and choose where to keep it.")

    # ------------------------------------------------------------------ the window
    def open_example(self):
        if not self._need_db():
            return None
        if getattr(self, "example", None) is None and (self.dirty or self.pending_changed()):
            messagebox.showinfo("Example mod", "Save or discard your own changes first, so that the example does not mix with them.")
            return None
        if getattr(self, "example", None) is None:
            self.example = {"done": {}, "world": copy.deepcopy(self._world())}
        ex = self.example
        win = self.tool_window("Example mod", "860x690")
        tk.Label(win, text=T("Example mod"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("A small mod from zero to the pack for friends, made from your own game. Do it step by step and look at "
                             "each thing in the program. Nothing is written into the game until you press Save, and you can take "
                             "everything back."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(820), justify="left").pack(
            anchor="w", padx=16, pady=(0, 8))
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        rows = {}
        for n, (key, title, what, own) in enumerate(STEPS, start=1):
            card = tk.Frame(box, bg=G.PANEL)
            card.pack(fill="x", pady=2)
            mark = tk.Label(card, text=str(n), bg=G.PANEL, fg=G.DIM, font=(G.UI, 14, "bold"), width=3)
            mark.pack(side="left")
            text = tk.Frame(card, bg=G.PANEL)
            text.pack(side="left", fill="x", expand=True, pady=4)
            tk.Label(text, text=T(title) + "  -  " + T(what), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10), anchor="w", justify="left",
                     wraplength=self.z(640)).pack(fill="x")
            out = tk.Label(text, text=T(own), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left",
                           wraplength=self.z(640))
            out.pack(fill="x")
            show = self.button(card, "Show", lambda k=key: look(k), None, "Small.TButton")
            rows[key] = (mark, out, show, own)

        def look(key):
            kind = "monster" if key in ("monster", "look", "drop") else "item"
            if key == "place":
                self.show("maps")
            elif key == "pack":
                self.show("home")
            elif kind in ex:
                self.jump("monsters" if kind == "monster" else "items", str(ex[kind]))
            self.lift()

        def draw():
            for n, (key, *_rest) in enumerate(STEPS, start=1):
                mark, out, show, own = rows[key]
                if key in ex["done"]:
                    got = ex["done"][key]
                    mark.configure(text="✓" if got else "–", fg=G.GREEN if got else G.DIM)
                    out.configure(text=got or T("Skipped: the pictures for it are not on this computer."), fg=G.GREEN if got else G.DIM)
                    show.pack(side="right", padx=8)
                else:
                    mark.configure(text=str(n), fg=G.DIM)
                    out.configure(text=T(own), fg=G.DIM)
                    show.pack_forget()
            left = [s[0] for s in STEPS if s[0] not in ex["done"]]
            nxt.state(["!disabled"] if left else ["disabled"])
            back.state(["!disabled"] if ex["done"] else ["disabled"])

        def step():
            left = [s[0] for s in STEPS if s[0] not in ex["done"]]
            if not left:
                return None
            try:
                ex["done"][left[0]] = self.example_do(left[0])
            except (ValueError, OSError, KeyError) as e:
                messagebox.showerror("Example mod", str(e), parent=win)
                return None
            draw()
            return left[0]

        def rest():
            while len(ex["done"]) < len(STEPS) - 1 and step():
                self.update_idletasks()

        def undo():
            if ex["done"] and not self.dirty and not self.pending_changed():
                messagebox.showinfo("Example mod", "The example is already saved in the game. Take it back under Tools → "
                                    "History of changes, or with Restore on the Home page.", parent=win)
                self.example = None
                win.destroy()
                return False
            self.discard_all()
            if self.dirty:                                   # the question was answered with No
                return False
            if ex["world"] is not None or self._world() is not None:
                self._world_saved(ex["world"] or copy.deepcopy(world.EMPTY), "")
            self.example = None
            if win.winfo_exists():                           # dropping changes closes the windows that show them
                win.destroy()
            self.open_example()
            self.status.set("The example was taken back.")
            return True
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        back = self.button(bar, "Take everything back", undo, None, "Small.TButton")
        back.pack(side="left", padx=8)
        nxt = self.button(bar, "Do the next step", step, "ok", "Accent.TButton")
        nxt.pack(side="right")
        self.button(bar, "All steps at once", rest, None, "Small.TButton").pack(side="right", padx=8)
        draw()
        win.step, win.rest, win.undo, win.look = step, rest, undo, look
        return win

    def pending_changed(self) -> bool:
        return any(getattr(o, "changed", False) for _, o in self.pending.values())
