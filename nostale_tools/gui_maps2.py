"""More map and model tools: block the cells under objects, monster heat map, big picture with a grid,
models no map uses, two models side by side.  App inherits Map2Mixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import re

from . import i18n, mappics, maps, models, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Map2Mixin:
    MAP2_TOOLS = [("Block the cells under objects…", "map_block_under"), ("Monster heat map…", "map_heat"),
                  ("Big picture with grid and labels…", "map_print"), ("Where players cannot get…", "map_reach"),
                  ("Turn the whole map…", "map_turn"), ("New empty map…", "map_new_empty"),
                  ("Copy the walk grid of a box…", "map_cells_copy"), ("Paste the walk grid…", "map_cells_paste")]

    # ------------------------------------------------------------------ 12
    def map_block_under(self, confirm: bool = True) -> int:
        if not getattr(self, "mp_scene", None) or not self.mp_cells:
            messagebox.showinfo("Cells", "Load the maps and open a map first.")
            return 0
        objs = []
        for n, _, _ in self.mp_scene.objects():
            m = self.model_get(self.mp_scene.model_key(n))
            if m is not None and m.objects:
                objs.append((n.bounds, models.shape_of(m)))
        where = maps.cells_under(objs, None, self.mp_cells.w, self.mp_cells.h)
        n = maps.block_cells(self.mp_cells, where, dry=True)
        if not n:
            self.status.set("All cells under objects are blocked already.")
            return 0
        if confirm and not messagebox.askyesno("Cells", f"{n} walkable cells lie under trees, houses, rocks and other "
                                               "objects. Block them?\n\nCheck the result on the map - an object "
                                               "players should walk through (a bridge, a gate) has to be painted "
                                               "walkable again by hand. Ctrl + Z takes it back."):
            return 0
        self._map_push_undo()
        maps.block_cells(self.mp_cells, where)
        self._map_commit_cells()
        self.status.set(f"Blocked {n} cells under objects - press Save to write the file.")
        return n

    # ------------------------------------------------------------------ 15
    def map_heat(self, out: str | None = None):
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Map", "Load the maps and open a map first.")
            return None
        marks = [(x * maps.CELLS_PER_UNIT, z * maps.CELLS_PER_UNIT) for kind, x, z, _ in self.map_marks(self.mp_id)
                 if kind == "monsters"]
        if not marks:
            messagebox.showinfo("Map", "No monsters of the server world stand on this map.")
            return None
        cl = self.mp_cells
        w, h = (cl.w, cl.h) if cl else (int(max(x for x, _ in marks)) + 8, int(max(y for _, y in marks)) + 8)
        grid = maps.heat(marks, w, h, 8)
        peak = max(max(r) for r in grid)
        px = bytearray(w * h * 4)
        base = cl.rgba() if cl else bytes(w * h * 4)
        for y in range(h):
            for x in range(w):
                v = grid[y // 8][x // 8] / peak
                i = (y * w + x) * 4
                r, g, b = base[i], base[i + 1], base[i + 2]
                if v:
                    r, g, b = int(r * (1 - v) + 255 * v), int(g * (1 - v) + 60 * v), int(b * (1 - v) + 40 * v)
                px[i:i + 4] = bytes((r, g, b, 255))
        out = out or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"map_{self.mp_id}_monsters.png",
                                                  filetypes=[("PNG", "*.png")])
        if not out:
            return None
        with open(out, "wb") as f:
            f.write(zlibnos.png(w, h, bytes(px)))
        self.status.set(f"Saved {os.path.basename(out)}: {len(marks)} monsters, at most {peak} in one place")
        return out, len(marks), peak

    # ------------------------------------------------------------------ 16
    def map_print(self, out: str | None = None, scale: int = 2):
        """The picture from above, larger, with a grid every 10 cells and the server world marked."""
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Map", "Load the maps and open a map first.")
            return None
        got = self.map_picture_get(self.mp_id, make=False)
        if not got:
            messagebox.showinfo("Map", "Draw the picture of the map first (tick “Picture of the map under objects”).")
            return None
        w, h, px, origin = got
        px = bytearray(self.picture_with_marks(w, h, px, origin, self.map_marks(self.mp_id)))
        step = 10 / maps.CELLS_PER_UNIT * 4                        # 10 cells in picture pixels (PPU 4)
        k = 0
        while k * step < max(w, h):
            p = int(k * step)
            for y in range(h):
                if p < w:
                    i = (y * w + p) * 4
                    px[i:i + 3] = bytes((255, 255, 255)) if k % 5 == 0 else bytes((150, 150, 150))
            for x in range(w):
                if p < h:
                    i = (p * w + x) * 4
                    px[i:i + 3] = bytes((255, 255, 255)) if k % 5 == 0 else bytes((150, 150, 150))
            k += 1
        W, H = w * scale, h * scale
        big = bytearray(W * H * 4)
        for y in range(H):
            row = px[(y // scale) * w * 4:(y // scale + 1) * w * 4]
            line = b"".join(row[i:i + 4] * scale for i in range(0, len(row), 4))
            big[y * W * 4:(y + 1) * W * 4] = line
        out = out or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"map_{self.mp_id}_print.png",
                                                  filetypes=[("PNG", "*.png")])
        if not out:
            return None
        with open(out, "wb") as f:
            f.write(zlibnos.png(W, H, bytes(big)))
        self.status.set(f"Saved {os.path.basename(out)}: {W} × {H} px, a line every 10 cells (bright every 50)")
        return out, W, H

    # ------------------------------------------------------------------ 14
    def map_reach(self, out: str | None = None):
        """From the portals of the server world on this map: cut-off walkable cells and things standing badly."""
        if not getattr(self, "mp_scene", None) or not self.mp_cells:
            messagebox.showinfo("Cells", "Load the maps and open a map first.")
            return None
        w = self._world() if hasattr(self, "_world") else None
        if not w:
            messagebox.showinfo("Server world", "The server world has no portals yet (Tools - Server world).")
            return None
        mid = self.mp_id
        portals = [(p["x"], p["y"]) for p in w.get("portals", []) if p["map"] == mid]
        portals += [(p["to_x"], p["to_y"]) for p in w.get("portals", []) if p["to_map"] == mid]
        if not portals:
            messagebox.showinfo("Server world", "No portal of the server world leads to this map.")
            return None
        things = [("portal", x, y) for x, y in portals]
        things += [("monster", m["x"], m["y"]) for m in w.get("monsters", []) if m["map"] == mid]
        things += [("NPC", n["x"], n["y"]) for n in w.get("npcs", []) if n["map"] == mid]
        mask, lost, bad = maps.reach_report(self.mp_cells, portals, things)
        cl = self.mp_cells
        base = bytearray(cl.rgba())
        for i, v in enumerate(cl.cells):
            if not v & maps.BLOCKED and not mask[i]:
                base[i * 4:i * 4 + 3] = bytes((230, 70, 60))
        for what, x, y, _ in bad:
            for yy in range(max(y - 1, 0), min(y + 2, cl.h)):
                for xx in range(max(x - 1, 0), min(x + 2, cl.w)):
                    base[(yy * cl.w + xx) * 4:(yy * cl.w + xx) * 4 + 3] = bytes((255, 220, 0))
        rows = [(T(what), x, y, T(p)) for what, x, y, p in bad]
        win = self._list_window("Where players cannot get", M(f"Map {mid}: {lost} walkable cells cannot be reached "
                                f"from its portals (red on the picture); things below stand on a blocked or a "
                                f"cut-off cell (yellow)."), ("what", "x", "y", "problem"), (120, 70, 70, 200), rows)
        photo = self.photo(cl.w, cl.h, bytes(base), 260)
        win.photo = photo
        tk.Label(win, image=photo, bg=G.FIELD).pack(after=win.winfo_children()[1], pady=6)

        def save_png(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"map_{mid}_reach.png",
                                                        filetypes=[("PNG", "*.png")])
            if path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(cl.w, cl.h, bytes(base)))
            return path
        self.button(win.bar, "Save picture…", save_png, None, "Small.TButton").pack(side="right", padx=6)
        win.lost, win.save_png = lost, save_png
        if out:
            save_png(out)
        return win

    # ------------------------------------------------------------------ 14 (new list): turn a whole map
    def map_turn(self, quarter_turns: int | None = None) -> int:
        if not getattr(self, "mp_scene", None) or not self.mp_cells:
            messagebox.showinfo("Map", "Load the maps and open a map first.")
            return 0
        if quarter_turns is None:
            deg = simpledialog.askinteger(T("Turn the whole map"), T("Turn clockwise by how many degrees? "
                                          "(90, 180 or 270) - objects, walk grid and all; a mirror image is not "
                                          "possible, the 3D models would be back to front."), initialvalue=90,
                                          parent=self)
            if deg is None or deg % 90:
                return 0
            quarter_turns = deg // 90
        q = quarter_turns % 4
        if not q:
            return 0
        self._map_push_undo(pictures=True)
        W, H = self.mp_cells.w / maps.CELLS_PER_UNIT, self.mp_cells.h / maps.CELLS_PER_UNIT
        n = maps.rotate_scene(self.mp_scene, W, H, q)
        self.mp_cells = maps.rotate_cells(self.mp_cells, q)
        self._map_commit(f"turned by {q * 90} degrees")
        self._map_commit_cells()
        self.map_pictures_turn(q)
        self.map_open(self.mp_id)
        self.status.set(M(f"Map turned by {q * 90}°: {n} objects and the walk grid - portals and monsters of "
                          f"your server must move too"))
        return n

    # ------------------------------------------------------------------ 15 (new list): an empty map
    def map_new_empty(self, new: int | None = None, name: str | None = None, w: int | None = None,
                      h: int | None = None) -> bool:
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Map", "Load the maps and open a map first (its light and fog are taken over).")
            return False
        if new is None:
            new = simpledialog.askinteger(T("New empty map"), T("Number of the new map:"),
                                          initialvalue=max(self.mp_entries_stu) + 1, parent=self)
            if new is None:
                return False
            name = simpledialog.askstring(T("New empty map"), T("Name:"), initialvalue=f"Map {new}", parent=self)
            if name is None:
                return False
            size = simpledialog.askstring(T("New empty map"), T("Size of the walk grid in cells (width x height):"),
                                          initialvalue="100 x 100", parent=self)
            if not size:
                return False
            nums = [int(x) for x in re.findall(r"\d+", size)]
            if len(nums) < 2:
                return False
            w, h = nums[0], nums[1]
        if new in self.mp_entries_stu or new in self.mp_entries_tc or not (4 <= w <= 2000 and 4 <= h <= 2000):
            messagebox.showerror("Map", "Use a free map number and a size from 4 to 2000 cells.")
            return False
        src = self.mp_id
        self.new_map(src, new, name or f"Map {new}")
        scene = maps.Scene(self.mp_entries_stu[new].data())
        maps.empty_scene(scene, w / maps.CELLS_PER_UNIT, h / maps.CELLS_PER_UNIT)
        zlibnos.set_data(self.mp_entries_stu[new], scene.to_bytes())
        if new in self.mp_entries_tc:
            zlibnos.set_data(self.mp_entries_tc[new], maps.empty_cells(w, h).to_bytes())
        self.map_open(new)
        if self.map_pic_get(mappics.MINIMAP, new):            # not the pictures of the map it was made from
            self.map_pic_put(mappics.MINIMAP, mappics.SIDE, mappics.SIDE, mappics.from_cells(self.mp_cells))
            for base in (mappics.GROUND, mappics.PEOPLE):
                self.map_pic_put(base, 16, 16, mappics.even((255, 255, 255)))
        self.status.set(M(f"Empty map {new} made ({w} x {h} cells, every cell walkable) - paste ground and objects "
                          f"from other maps, then Save"))
        return True

    # ------------------------------------------------------------------ 13 (new list): walk grid between maps
    def map_cells_copy(self, box: str | None = None):
        if not getattr(self, "mp_cells", None):
            messagebox.showinfo("Cells", "Load the maps and open a map first.")
            return None
        box = box or simpledialog.askstring(T("Copy the walk grid of a box"), T("Corners of the box in cells: "
                                            "x1 y1 x2 y2 (see the cell under the mouse on the map):"), parent=self)
        nums = [int(v) for v in re.findall(r"\d+", box or "")]
        if len(nums) < 4:
            return None
        self.mp_cells_clip = maps.cells_cut(self.mp_cells, *nums[:4])
        w, h, _ = self.mp_cells_clip
        self.status.set(M(f"Copied {w} x {h} cells - open any map and paste them (objects: Copy / Paste)"))
        return self.mp_cells_clip

    def map_cells_paste(self, where: str | None = None) -> int:
        piece = getattr(self, "mp_cells_clip", None)
        if not piece or not getattr(self, "mp_cells", None):
            messagebox.showinfo("Cells", "Copy a box of the walk grid first.")
            return 0
        where = where or simpledialog.askstring(T("Paste the walk grid"), T("Top left corner on this map: x y"),
                                                parent=self)
        nums = [int(v) for v in re.findall(r"\d+", where or "")]
        if len(nums) < 2:
            return 0
        self._map_push_undo()
        n = maps.cells_put(self.mp_cells, piece, nums[0], nums[1])
        self._map_commit_cells()
        self.status.set(M(f"{n} cells pasted - Ctrl + Z takes it back"))
        return n

    # ------------------------------------------------------------------ 21
    def unused_models(self) -> list[int]:
        used = set(self.model_keys_of_maps())
        return [k for k in self.model_ids() if k not in used]

    def open_unused_models(self):
        if not self.mp_entries_stu:
            messagebox.showinfo("3D models", "Press Load maps on the Maps page first.")
            return None
        rows = [(k, T(models.shape_of(self.model_get(k))) if self.model_get(k) else "?") for k in self.unused_models()]
        return self._list_window("Models no map uses", "3D models in the client that no map places. Some are "
                                 "used by the server or by events; the rest can be reused for your own maps.",
                                 ("model", "shape"), (120, 200), rows)

    # ------------------------------------------------------------------ 22
    def open_models_side(self, a: int | None = None, b: int | None = None):
        if a is None:
            a = simpledialog.askinteger(T("3D models"), T("First model number:"), parent=self)
            if a is None:
                return None
            b = simpledialog.askinteger(T("3D models"), T("Second model number:"), parent=self)
            if b is None:
                return None
        ma, mb = self.model_get(a), self.model_get(b)
        if ma is None or mb is None:
            messagebox.showinfo("3D models", "One of the two models is not in the game files.")
            return None
        win = self.tool_window("Two models side by side", "920x560")
        tk.Label(win, text=T("Two models side by side") + f"  ·  {a}  ↔  {b}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        row = tk.Frame(win, bg=G.BG)
        row.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        win.photos = []
        for key, m in ((a, ma), (b, mb)):
            box = self.card(row)
            box.pack(side="left", fill="both", expand=True, padx=6)
            w, h, px = models.render(m, 0.6, 0.5, 300, self.model_texture)
            photo = self.photo(w, h, px, 300)
            win.photos.append(photo)
            tk.Label(box, image=photo, bg=G.FIELD).pack(padx=10, pady=10)
            x0, y0, z0, x1, y1, z1 = m.box
            tk.Label(box, bg=G.PANEL, fg=G.TEXT, font=(G.UI, 9), justify="left",
                     text=f"{key}   ·   {T(models.shape_of(m))}\n" + M(f"{sum(len(g) for g in m.groups) // 3} triangles")
                     + f"   ·   {x1 - x0:.1f} × {y1 - y0:.1f} × {z1 - z0:.1f}\n" + T("textures") + ": "
                     + (", ".join(map(str, sorted(m.textures()))) or "-")).pack(padx=10, pady=(0, 10), anchor="w")
        return win
