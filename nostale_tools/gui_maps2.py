"""More map and model tools: block the cells under objects, monster heat map, big picture with a grid,
models no map uses, two models side by side.  App inherits Map2Mixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from . import i18n, maps, models, zlibnos
from .unity_script import write_unity
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Map2Mixin:
    MAP2_TOOLS = [("Block the cells under objects…", "map_block_under"), ("Monster heat map…", "map_heat"),
                  ("Big picture with grid and labels…", "map_print"), ("Where players cannot get…", "map_reach"),
                  ("Map for Unity (models + scene)…", "map_export_unity")]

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

    # ------------------------------------------------------------------ 19
    def map_export_unity(self, out_dir: str | None = None):
        """Every model of the map once as OBJ, scene.json with where each object stands, and an editor script
        that builds the map in Unity from it."""
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Map", "Load the maps and open a map first.")
            return None
        out_dir = out_dir or filedialog.askdirectory(title=T("Folder for the Unity export"))
        if not out_dir:
            return None
        mid, scene = self.mp_id, self.mp_scene
        out = os.path.join(out_dir, f"NosTaleMap{mid}")
        self.busy(True, M(f"Writing map {mid} for Unity…"))

        w = self._world() if hasattr(self, "_world") else None
        marks = []
        for kind, key, num in (("portals", "portal", "to_map"), ("monsters", "monster", "vnum"), ("npcs", "npc", "vnum")):
            marks += [(key, o[num], o["x"], o["y"]) for o in (w or {}).get(kind, []) if o["map"] == mid]

        def work():
            return out, write_unity(out, mid, scene, self.model_get, self.model_texture, self.mp_cells, marks)
        self.run_bg("map_unity", work)
        return out

    def _done_map_unity(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Map", str(err))
            return
        out, res = result
        self.map_unity_result = res
        self.status.set(M(f"Saved {os.path.basename(out)}: {res['objects']} objects, {res['models']} models - copy "
                          f"the folder into Assets and use the menu NosTale, Import map scene"))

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
