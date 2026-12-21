"""Road map, stage 8: more for the map editor - select with a box, turn and line up a group, a palette of favourite
objects, light moods, layers, numbers of a map, mirrored walk grid.  App inherits Map3Mixin.
"""
from __future__ import annotations

import base64
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from . import i18n, maps, models
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

LAYERS = {"all": "Everything", "tall": "Trees, poles and walls", "large": "Houses and rocks", "small": "Small things",
          "flat": "Ground, water and paths", "animated": "Animated objects", "effect": "Effects"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Map3Mixin:
    def _need_map(self, cells: bool = False) -> bool:
        if not getattr(self, "mp_scene", None) or cells and not self.mp_cells:
            messagebox.showinfo("Map", "Load the maps and open a map first.")
            return False
        return True

    # ------------------------------------------------------------------ 88: box, turn a group
    def map_box(self, e, phase: str) -> bool:
        """Dragging on an empty place draws a box; everything that stands in it is selected."""
        c = self.mp_canvas
        if phase == "down":
            self._mp_boxsel = (e.x, e.y)
            return False
        start = getattr(self, "_mp_boxsel", None)
        if not start:
            return False
        c.delete("boxsel")
        if phase == "drag":
            c.create_rectangle(*start, e.x, e.y, outline=G.ACCENT, width=2, dash=(4, 3), tags="boxsel")
            return True
        self._mp_boxsel = None
        if abs(e.x - start[0]) + abs(e.y - start[1]) < 6:
            return True
        x0, z0 = self._s2w(min(start[0], e.x), min(start[1], e.y))
        x1, z1 = self._s2w(max(start[0], e.x), max(start[1], e.y))
        self.map_select_box(x0, z0, x1, z1)
        return True

    def map_select_box(self, x0: float, z0: float, x1: float, z1: float) -> int:
        """Objects whose middle is in the box. Ground and water are left out unless their layer is shown alone."""
        got = []
        for t in self.mp_scene.objects():
            n = t[0]
            if not (x0 <= n.pos[0] <= x1 and z0 <= n.pos[2] <= z1) or not self.map_layer_shows(n):
                continue
            if self.map_layer() == "all":
                b = n.bounds
                if (b[3] - b[0]) * (b[5] - b[2]) > 4 * max((x1 - x0) * (z1 - z0), 1):
                    continue                             # the ground below, not a thing in the box
            got.append(t)
        self.mp_sel, self.mp_multi = (got[0] if got else None), got[1:]
        self._map_mark_sel()
        self._map_obj_to_panel()
        self.status.set(M(f"{len(got)} objects selected - drag one to move them all."))
        return len(got)

    def map_turn_group(self, degrees: float | None = None) -> int:
        """Turn the selected objects together around their middle."""
        if not self._need_map():
            return 0
        sel = self.map_selected()
        if not sel:
            messagebox.showinfo("Map", "Select objects first (drag a box, or Ctrl + click).")
            return 0
        if degrees is None:
            degrees = simpledialog.askfloat(T("Turn the selected objects"), T("By how many degrees?"),
                                            initialvalue=90, parent=self)
            if not degrees:
                return 0
        self._map_push_undo()
        maps.turn_group(self.mp_scene, [(n, chain) for n, _, chain in sel], degrees)
        self._map_commit(f"turned {len(sel)} objects")
        return len(sel)

    # ------------------------------------------------------------------ 97: line up
    def map_line_up(self, how: str | None = None) -> int:
        if not self._need_map():
            return 0
        sel = self.map_selected()
        if how is None:
            if len(sel) < 2:
                messagebox.showinfo("Map", "Select at least two objects first (drag a box, or Ctrl + click).")
                return 0
            ways = (("One row, left to right", "row"), ("One column, top to bottom", "column"),
                    ("Even gaps between them", "even"), ("Onto the walk grid", "grid"),
                    ("All facing the same way as the first", "facing"), ("All as big as the first", "size"))
            self._menu(self.mp_canvas, [(t, lambda h=h: self.map_line_up(h)) for t, h in ways])
            return 0
        if len(sel) < (1 if how == "grid" else 2):
            return 0
        self._map_push_undo()
        n = maps.line_up(self.mp_scene, [(o, chain) for o, _, chain in sel], how)
        self._map_commit(f"lined up {len(sel)} objects")
        self._map_obj_to_panel()
        self.status.set(M(f"{n} objects lined up - Ctrl + Z takes it back"))
        return n

    # ------------------------------------------------------------------ 98: palette
    def palette(self) -> list[dict]:
        return self.settings().setdefault("map_palette", [])

    def palette_add(self, label: str | None = None) -> bool:
        if not self._need_map():
            return False
        if not self.mp_sel:
            messagebox.showinfo("Map", "Click an object on the map first.")
            return False
        n = self.mp_sel[0]
        key = self.mp_scene.model_key(n)
        if label is None:
            label = simpledialog.askstring(T("Favourite objects"), T("Name for this object:"),
                                           initialvalue=f"{T('model')} {key}", parent=self)
        if not label:
            return False
        self.palette().append({"label": label.strip()[:40], "model": key,
                               "node": base64.b64encode(maps.node_bytes(n)).decode()})
        self.settings_save()
        return True

    def palette_put(self, i: int) -> bool:
        if not self._need_map():
            return False
        p = self.palette()[i]
        c = self.mp_canvas
        x, z = self._s2w(c.winfo_width() / 2, c.winfo_height() / 2)
        self._map_push_undo()
        self.mp_sel, self.mp_multi = self.mp_scene.paste(maps.node_from(base64.b64decode(p["node"])), p["model"], x,
                                                         z), []
        self._map_commit(f"placed {p['label']}")
        self._map_obj_to_panel()
        self.status.set(T("Placed in the middle of the view - drag it into place."))
        return True

    def open_palette(self):
        if not self._need_map():
            return None
        win = self.tool_window("Favourite objects", "520x600")
        tk.Label(win, text=T("Favourite objects"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Objects you use often, for every map. Click one on the map and add it; double-click here "
                             "puts it into the middle of the view."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=480, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        pic = tk.Label(win, bg=G.FIELD)
        pic.pack(side="bottom", padx=16, pady=(8, 0))
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        tree = self.tree(box, ("name", "model"), (300, 100), icon_col=False)

        def fill():
            tree.delete(*tree.get_children())
            for i, p in enumerate(self.palette()):
                tree.insert("", "end", iid=str(i), values=(p["label"], p["model"]))

        def show(_e=None):
            sel = tree.selection()
            m = self.model_get(self.palette()[int(sel[0])]["model"]) if sel else None
            if m is not None and m.objects:
                win.photo = self.photo(*models.render(m, 0.6, 0.5, 160, self.model_texture), 160)
                pic.configure(image=win.photo)

        def put(_e=None):
            sel = tree.selection()
            return self.palette_put(int(sel[0])) if sel else False

        def add(label=None):
            ok = self.palette_add(label)
            fill()
            return ok

        def drop():
            sel = tree.selection()
            if sel:
                self.palette().pop(int(sel[0]))
                self.settings_save()
                fill()
        tree.bind("<<TreeviewSelect>>", show)
        tree.bind("<Double-1>", put)
        self.button(bar, "Put on the map", put, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Add the marked object…", add, None, "Small.TButton").pack(side="left")
        self.button(bar, "Remove", drop, None, "Small.TButton").pack(side="left", padx=8)
        fill()
        win.add, win.put, win.drop, win.tree, win.show = add, put, drop, tree, show
        return win

    # ------------------------------------------------------------------ 99: light
    def map_light(self, mood: str | None = None) -> bool:
        if not self._need_map():
            return False
        if mood is None:
            items = [(label, lambda k=k: self.map_light(k)) for k, (label, *_r) in maps.MOODS.items()]
            self._menu(self.mp_canvas, items + [None, ("Take the light of another map…", self.map_light_from)])
            return False
        self._map_push_undo()
        maps.set_mood(self.mp_scene, mood)
        self._map_commit(f"light: {mood}")
        self._map_scene_to_panel()
        self.status.set(T("Light and fog changed - Ctrl + Z takes it back. The picture of the map here does not show "
                          "light; look at it in the game."))
        return True

    def map_light_from(self, other: int | None = None) -> bool:
        if not self._need_map():
            return False
        if other is None:
            other = simpledialog.askinteger(T("Light of another map"), T("Map number:"), parent=self)
            if other is None:
                return False
        if other not in self.mp_entries_stu:
            messagebox.showinfo("Map", M(f"Map {other} is not in the game files."))
            return False
        src = maps.Scene(self.mp_entries_stu[other].data())
        self._map_push_undo()
        maps.copy_light(src, self.mp_scene)
        self._map_commit(f"light of map {other}")
        self._map_scene_to_panel()
        return True

    # ------------------------------------------------------------------ 91: layers
    def map_layer(self) -> str:
        return getattr(self, "_mp_layer", "all")

    def map_layer_shows(self, n) -> bool:
        layer = self.map_layer()
        if layer == "all":
            return True
        if layer in ("animated", "effect"):
            return n.kind == (2 if layer == "animated" else 3)
        shapes = self.__dict__.setdefault("_mp_shapes", {})
        key = self.mp_scene.model_key(n)
        if key not in shapes:
            m = self.model_get(key)
            shapes[key] = models.shape_of(m) if m is not None and m.objects else ""
        return shapes[key] == layer

    def map_show_layer(self, layer: str | None = None) -> str:
        if not self._need_map():
            return self.map_layer()
        if layer is None:
            self._menu(self.mp_canvas, [(("● " if k == self.map_layer() else "") + T(label),
                                         lambda k=k: self.map_show_layer(k)) for k, label in LAYERS.items()])
            return self.map_layer()
        self._mp_layer = layer
        self.mp_sel, self.mp_multi = None, []
        self.map_draw()
        self.status.set(T("Only this is shown now:") + " " + T(LAYERS[layer]))
        return layer

    # ------------------------------------------------------------------ 100, 89: numbers of the map
    def open_map_stats(self):
        if not self._need_map():
            return None
        sc, cl = self.mp_scene, self.mp_cells
        kinds: dict = {}
        shapes: dict = {}
        for n, _, _ in sc.objects():
            kinds[n.kind] = kinds.get(n.kind, 0) + 1
            m = self.model_get(sc.model_key(n))
            if m is not None and m.objects:
                s = models.shape_of(m)
                shapes[s] = shapes.get(s, 0) + 1
        rows = [(T("Objects"), f"{sum(kinds.values()):,}")]
        rows += [("    " + T(LAYERS[k]), f"{shapes[k]:,}") for k in ("tall", "large", "small", "flat") if k in shapes]
        rows += [("    " + T(LAYERS[label]), f"{kinds[k]:,}") for k, label in ((2, "animated"), (3, "effect"))
                 if k in kinds]
        rows.append((T("Different models"), f"{len(sc.keys):,}"))
        if cl:
            free = sum(1 for v in cl.cells if not v & maps.BLOCKED)
            rows += [(T("Size in cells"), f"{cl.w} × {cl.h}"),
                     (T("Walkable cells"), f"{free:,}  ({100 * free / max(1, cl.w * cl.h):.0f} %)"),
                     (T("Safe zone cells"), f"{sum(1 for v in cl.cells if maps.is_safe(v)):,}")]
        w = self._world()
        if w:
            here = [o for o in w["monsters"] if o["map"] == self.mp_id]
            rows += [(T("Monsters (server world)"), len(here)),
                     (T("NPCs (server world)"), sum(1 for o in w["npcs"] if o["map"] == self.mp_id)),
                     (T("Portals (server world)"), sum(1 for o in w["portals"] if o["map"] == self.mp_id))]
            if cl and here:
                rows.append((T("Walkable cells for each monster"), f"{free / len(here):.0f}"))
        return self._list_window("Numbers of the map", f"{self._map_name(self.mp_id) or ''}  #{self.mp_id}".strip(),
                                 ("what", "how many"), (420, 200), rows)

    # ------------------------------------------------------------------ 96: mirror
    def map_cells_mirror(self, how: str | None = None) -> bool:
        piece = getattr(self, "mp_cells_clip", None)
        if not piece:
            messagebox.showinfo("Cells", "Copy a box of the walk grid first.")
            return False
        if how is None:
            self._menu(self.mp_canvas, [("Left and right swapped", lambda: self.map_cells_mirror("x")),
                                        ("Top and bottom swapped", lambda: self.map_cells_mirror("y"))])
            return False
        self.mp_cells_clip = maps.cells_mirror(piece, how)
        self.status.set(T("The copied piece is mirrored - paste it now."))
        return True
