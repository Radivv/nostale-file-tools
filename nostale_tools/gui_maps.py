"""Map editor extras: picture of the map under the objects, atlas of all maps, markers of the server world,
ruler, several objects at once, snapping, scatter brush, model swap, object list, comparing two versions.

Kept apart from gui.py only to keep that file readable; App inherits MapMixin.
"""
from __future__ import annotations

import base64
import copy
import math
import os
import random
import sys
import tkinter as tk
import zlib
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import i18n, maps, world, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
PPU = 4                    # pixels per world unit of the stored map pictures
STEPS = [(1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (1, 1), (5, 4), (4, 3), (3, 2), (2, 1), (5, 2), (3, 1), (4, 1),
         (5, 1), (6, 1), (8, 1), (10, 1), (12, 1)]          # zoom / subsample pairs tk can do exactly
MARK = {"portals": (80, 170, 255), "monsters": (255, 90, 90), "npcs": (255, 210, 70)}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class MapMixin:
    # ------------------------------------------------------------------ 1, 2: stored picture of a map
    def map_picture_file(self, mid: int, scene=None) -> str:
        scene = scene or self.mp_scene
        sig = zlib.crc32(scene.to_bytes()) & 0xFFFFFFFF
        base = os.path.basename(self.history_path())[8:-5]
        return os.path.join(G.CACHE, "maps", f"{base}_{mid}_{sig:08x}_{PPU}.png")

    def map_picture_get(self, mid: int, scene=None, make: bool = True):
        """(w, h, RGBA, (x0, z0)) from the cache, or drawn now (slow) when make is set; None if neither."""
        scene = scene or self.mp_scene
        path = self.map_picture_file(mid, scene)
        b = scene.scene_bounds
        if os.path.isfile(path):
            try:
                with open(path, "rb") as f:
                    w, h, px = zlibnos.read_png(f.read())
                return w, h, px, (b[0], b[2])
            except Exception:  # noqa: BLE001
                pass
        if not make:
            return None
        w, h, px, origin = self.map_top_view(scene, PPU)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "wb") as f:
            f.write(zlibnos.png(w, h, px))
        os.replace(path + ".tmp", path)
        return w, h, px, origin

    def map_picture_toggle(self) -> None:
        """The checkbox 'Picture of the map under objects'."""
        if not self.mp_scene or not self.mp_pic_on.get():
            self._mp_pic = None
            self.map_draw()
            return
        got = self.map_picture_get(self.mp_id, make=False)
        if got:
            self._map_picture_set(self.mp_id, got)
            return
        mid, scene = self.mp_id, self.mp_scene
        self.busy(True, f"Drawing map {mid} from above - this takes a while…")
        self.run_bg("map_underpic", lambda: (mid, self.map_picture_get(mid, scene)))

    def _done_map_underpic(self, result, err) -> None:
        self.busy(False)
        if err:
            self.mp_pic_on.set(False)
            messagebox.showerror("Map picture", str(err))
            return
        mid, got = result
        if mid == self.mp_id and self.mp_pic_on.get():
            self._map_picture_set(mid, got)
            self.status.set(f"Map {mid}: {got[0]} × {got[1]} px")

    def _map_picture_set(self, mid: int, got) -> None:
        w, h, px, origin = got
        img = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, px)).decode())
        self._mp_pic = {"map": mid, "img": img, "w": w, "h": h, "origin": origin}
        self.map_draw()

    def map_picture_snap(self) -> None:
        """With the picture on, the zoom moves in steps tk can scale a picture to exactly."""
        pic = getattr(self, "_mp_pic", None)
        if not pic or pic["map"] != self.mp_id or not self.mp_pic_on.get():
            return
        ox, oy, s = self.mp_view
        a, b = min(STEPS, key=lambda t: abs(PPU * t[0] / t[1] - s))
        s2 = PPU * a / b
        if abs(s2 - s) > 1e-9:
            c = self.mp_canvas
            cx, cy = max(c.winfo_width(), 300) / 2, max(c.winfo_height(), 300) / 2
            wx, wz = (cx - ox) / s, (cy - oy) / s
            self.mp_view = [cx - wx * s2, cy - wz * s2, s2]
        self._mp_pic["step"] = (a, b)

    def map_picture_draw(self) -> bool:
        """Put the visible part of the stored picture on the canvas. True when drawn."""
        pic = getattr(self, "_mp_pic", None)
        if not pic or pic["map"] != self.mp_id or not self.mp_pic_on.get() or "step" not in pic:
            return False
        c = self.mp_canvas
        cw, ch = max(c.winfo_width(), 300), max(c.winfo_height(), 300)
        ox, oy, s = self.mp_view
        a, b = pic["step"]
        x0w, z0w = pic["origin"]
        # picture pixel (i, j) covers world x0w + i / PPU; on the screen that is ox + world * s
        left, top = ox + x0w * s, oy + z0w * s
        i0 = max(0, int((-cw / 2 - left) / s * PPU) // b * b)
        j0 = max(0, int((-ch / 2 - top) / s * PPU) // b * b)
        i1 = min(pic["w"], int((cw * 1.5 - left) / s * PPU) + b)
        j1 = min(pic["h"], int((ch * 1.5 - top) / s * PPU) + b)
        if i1 - i0 < b or j1 - j0 < b:
            return False
        part = tk.PhotoImage()
        args = [part, "copy", pic["img"], "-from", i0, j0, i1, j1]
        if b > 1:
            args += ["-subsample", b, b]
        if a > 1:
            args += ["-zoom", a, a]
        part.tk.call(*args)
        self._mp_pic_part = part
        sx, sy = left + i0 / PPU * s, top + j0 / PPU * s
        c.create_image(int(round(sx)), int(round(sy)), anchor="nw", image=part, tags="under")
        c.tag_lower("under")
        self._mp_under = [sx, sy, sx + (i1 - i0) / PPU * s, sy + (j1 - j0) / PPU * s,
                          left + pic["w"] / PPU * s, top + pic["h"] / PPU * s]
        return True

    # ------------------------------------------------------------------ 4: server world on the picture
    def map_marks(self, mid: int) -> list[tuple[str, float, float, dict]]:
        """(kind, world x, world z, object) of portals, monsters and NPCs of the server world on a map."""
        try:
            path = self.world_path()
            w = world.load(path) if os.path.isfile(path) else None
        except Exception:  # noqa: BLE001
            w = None
        if not w:
            return []
        return [(kind, o["x"] / maps.CELLS_PER_UNIT, o["y"] / maps.CELLS_PER_UNIT, o)
                for kind, _, o in world.on_map(w, mid)]

    def map_marks_draw(self) -> None:
        if not getattr(self, "mp_marks_on", None) or not self.mp_marks_on.get() or not self.mp_scene:
            return
        c = self.mp_canvas
        for kind, x, z, o in self.map_marks(self.mp_id):
            sx, sy = self._w2s(x, z)
            col = "#%02x%02x%02x" % MARK[kind]
            if kind == "portals":
                c.create_rectangle(sx - 5, sy - 5, sx + 5, sy + 5, outline="#000", fill=col, tags="mark")
            else:
                c.create_oval(sx - 4, sy - 4, sx + 4, sy + 4, outline="#000", fill=col, tags="mark")

    @staticmethod
    def picture_with_marks(w: int, h: int, px: bytes, origin, marks, ppu: float = PPU) -> bytes:
        out = bytearray(px)
        for kind, x, z, _ in marks:
            cx, cy = int((x - origin[0]) * ppu), int((z - origin[1]) * ppu)
            r, g, b = MARK[kind]
            for yy in range(cy - 3, cy + 4):
                for xx in range(cx - 3, cx + 4):
                    if 0 <= xx < w and 0 <= yy < h:
                        edge = abs(xx - cx) == 3 or abs(yy - cy) == 3
                        out[(yy * w + xx) * 4:(yy * w + xx) * 4 + 4] = bytes((0, 0, 0, 255) if edge else (r, g, b, 255))
        return bytes(out)

    # ------------------------------------------------------------------ 3: atlas of all maps
    def map_atlas(self, out_dir: str | None = None, ids: list[int] | None = None):
        if not self.mp_entries_stu:
            messagebox.showinfo("Map atlas", "Press Load maps first.")
            return None
        out_dir = out_dir or filedialog.askdirectory(title=T("Folder for the map pictures"))
        if not out_dir:
            return None
        ids = sorted(ids or self.mp_entries_stu)
        os.makedirs(out_dir, exist_ok=True)
        self._atlas_stop = False
        self.busy(True, f"Drawing {len(ids)} maps - this takes long; the pictures appear in the folder one by one…")

        def work():
            done = 0
            for mid in ids:
                if self._atlas_stop:
                    break
                try:
                    scene = maps.Scene(self.mp_entries_stu[mid].data())
                    w, h, px, origin = self.map_picture_get(mid, scene)
                    px = self.picture_with_marks(w, h, px, origin, self.map_marks(mid))
                    with open(os.path.join(out_dir, f"map_{mid}.png"), "wb") as f:
                        f.write(zlibnos.png(w, h, px))
                    done += 1
                except Exception as e:  # noqa: BLE001
                    print("atlas:", mid, e)
            return done, len(ids), out_dir
        self.run_bg("map_atlas", work)
        return out_dir

    def _done_map_atlas(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Map atlas", str(err))
            return
        done, total, out_dir = result
        self.map_atlas_result = result
        self.status.set(f"Map atlas: {done} of {total} pictures in {out_dir}")

    # ------------------------------------------------------------------ 6, 12: several objects at once
    def map_selected(self) -> list:
        out, seen = [], set()
        for t in ([self.mp_sel] if self.mp_sel else []) + list(getattr(self, "mp_multi", [])):
            if id(t[0]) not in seen:
                seen.add(id(t[0]))
                out.append(t)
        return out

    def map_click_select(self, e, hit) -> bool:
        """Ctrl + click adds an object to the selection or takes it out. True when the click was used."""
        if not e.state & 0x4:
            if hit is None or id(hit[0]) not in {id(t[0]) for t in self.map_selected()}:
                self.mp_multi = []
            return False
        if hit is None:
            return True
        cur = self.map_selected()
        if id(hit[0]) in {id(t[0]) for t in cur}:
            cur = [t for t in cur if id(t[0]) != id(hit[0])]
        else:
            cur.append(hit)
        self.mp_sel = cur[0] if cur else None
        self.mp_multi = cur[1:]
        self._map_mark_sel()
        self._map_obj_to_panel()
        self.status.set(f"{len(cur)} objects selected - drag one to move them all.")
        return True

    def map_mark_multi(self) -> None:
        c = self.mp_canvas
        for n, _, _ in getattr(self, "mp_multi", []):
            mn = n.bounds
            ax, ay = self._w2s(mn[0], mn[2])
            bx, by = self._w2s(mn[3], mn[5])
            c.create_rectangle(ax - 2, ay - 2, bx + 2, by + 2, outline=G.ACCENT, width=2, dash=(3, 2), tags="sel")

    def map_snap(self, n, chain) -> None:
        """7: put an object exactly on a map cell (half a world unit)."""
        step = 1.0 / maps.CELLS_PER_UNIT
        x, y, z = n.pos
        self.mp_scene.set_pos(n, chain, round(x / step) * step, y, round(z / step) * step)

    def map_move_selected(self, dx: float, dz: float) -> int:
        sel = self.map_selected()
        if not sel:
            return 0
        self._map_push_undo()
        for n, _, chain in sel:
            self.mp_scene.move(n, chain, dx, 0, dz)
            if self.mp_snap_on.get():
                self.map_snap(n, chain)
        self._map_commit("moved an object" if len(sel) == 1 else f"moved {len(sel)} objects")
        return len(sel)

    def map_delete_selected(self) -> int:
        sel = self.map_selected()
        if not sel:
            return 0
        self._map_push_undo()
        for n, sib, _ in sel:
            if n in sib:
                self.mp_scene.delete(n, sib)
        self.mp_sel, self.mp_multi = None, []
        self._map_commit("deleted an object" if len(sel) == 1 else f"deleted {len(sel)} objects")
        self._map_obj_to_panel()
        return len(sel)

    def map_copy_selected(self) -> int:
        sel = self.map_selected()
        if not sel:
            self.status.set("Click an object first, then Copy.")
            return 0
        cx = sum(t[0].pos[0] for t in sel) / len(sel)
        cz = sum(t[0].pos[2] for t in sel) / len(sel)
        self.mp_clip_many = [(copy.deepcopy(n), self.mp_scene.model_key(n), n.pos[0] - cx, n.pos[2] - cz)
                             for n, _, _ in sel]
        self.mp_clip = (self.mp_clip_many[0][0], self.mp_clip_many[0][1])
        self.status.set(f"Copied {len(sel)} objects - open any map and press Paste.")
        return len(sel)

    def map_paste_many(self, x: float | None = None, z: float | None = None) -> int:
        many = getattr(self, "mp_clip_many", None)
        if not many or not self.mp_scene:
            self.status.set("Nothing copied yet - select an object and press Copy.")
            return 0
        if x is None:
            c = self.mp_canvas
            x, z = self._s2w(c.winfo_width() / 2, c.winfo_height() / 2)
        self._map_push_undo()
        placed = [self.mp_scene.paste(node, key, x + dx, z + dz) for node, key, dx, dz in many]
        self.mp_sel, self.mp_multi = placed[0], placed[1:]
        self._map_commit("pasted an object" if len(placed) == 1 else f"pasted {len(placed)} objects")
        self._map_obj_to_panel()
        self.status.set("Pasted in the middle of the view - drag it into place.")
        return len(placed)

    # ------------------------------------------------------------------ 5: ruler
    def map_ruler(self, e, phase: str) -> bool:
        """Shift + drag measures a distance. True when the event belongs to the ruler."""
        c = self.mp_canvas
        if phase == "down":
            if not e.state & 0x1 or self.mp_mode.get() != "objects":
                self._mp_ruler = None
                return False
            self._mp_ruler = (e.x, e.y)
            return True
        if not getattr(self, "_mp_ruler", None):
            return False
        x0, y0 = self._mp_ruler
        c.delete("ruler")
        (ax, az), (bx, bz) = self._s2w(x0, y0), self._s2w(e.x, e.y)
        d = math.hypot(bx - ax, bz - az)
        self.mp_ruler_last = (d, d * maps.CELLS_PER_UNIT)
        text = M(f"{d * maps.CELLS_PER_UNIT:.1f} cells")
        c.create_line(x0, y0, e.x, e.y, fill="#ffffff", width=2, tags="ruler")
        c.create_text(e.x + 10, e.y - 10, text=text, fill="#ffffff", anchor="w", font=(G.UI, 10, "bold"), tags="ruler")
        self.status.set(M(f"Distance: {d * maps.CELLS_PER_UNIT:.1f} cells ({d:.2f} world units)"))
        if phase == "up":
            self._mp_ruler = None
        return True

    # ------------------------------------------------------------------ 8: scatter
    def map_scatter(self, count: int | None = None, radius: float | None = None, only_walkable: bool = True,
                    seed: int | None = None) -> int:
        """Copies of the selected object spread at random around it (trees, grass, stones)."""
        if not self.mp_sel:
            messagebox.showinfo("Scatter", "Click the object to scatter first.")
            return 0
        if count is None:
            count = simpledialog.askinteger(T("Scatter"), T("How many copies?"), initialvalue=20, minvalue=1,
                                            maxvalue=500, parent=self)
            if not count:
                return 0
            radius = simpledialog.askfloat(T("Scatter"), T("Within how many cells around the object?"),
                                           initialvalue=20, minvalue=1, maxvalue=400, parent=self)
            if not radius:
                return 0
            radius /= maps.CELLS_PER_UNIT
        n, sib, chain = self.mp_sel
        rnd = random.Random(seed)
        x0, _, z0 = n.pos
        self._map_push_undo()
        made, tries = [], 0
        while len(made) < count and tries < count * 30:
            tries += 1
            ang, r = rnd.uniform(0, 2 * math.pi), radius * math.sqrt(rnd.random())
            dx, dz = math.cos(ang) * r, math.sin(ang) * r
            if only_walkable and self.mp_cells:
                cx, cy = int((x0 + dx) * maps.CELLS_PER_UNIT), int((z0 + dz) * maps.CELLS_PER_UNIT)
                cl = self.mp_cells
                if not (0 <= cx < cl.w and 0 <= cy < cl.h) or cl.cells[cy * cl.w + cx] & maps.BLOCKED:
                    continue
            m = self.mp_scene.duplicate(n, sib, chain, dx, dz)
            self.mp_scene.rotate_y(m, chain, rnd.uniform(0, 360))
            made.append((m, sib, chain))
        self.mp_multi = made
        self._map_commit(f"scattered {len(made)} objects")
        self.status.set(f"Placed {len(made)} copies - they are selected, so you can drag or delete them together.")
        return len(made)

    # ------------------------------------------------------------------ 9, 10: models of a map
    def map_models(self) -> list[tuple[int, int]]:
        """(model number, how many objects) of the open map, most used first."""
        count: dict[int, int] = {}
        for n, _, _ in self.mp_scene.objects():
            k = self.mp_scene.model_key(n)
            count[k] = count.get(k, 0) + 1
        return sorted(count.items(), key=lambda t: (-t[1], t[0]))

    def map_swap_model(self, old: int, new: int) -> int:
        """Every object that uses model old shows model new instead. Returns how many objects that is."""
        sc = self.mp_scene
        if old not in sc.keys or old == new:
            return 0
        n_obj = sum(1 for n, _, _ in sc.objects() if sc.model_key(n) == old)
        self._map_push_undo()
        if new in sc.keys:                                  # point the objects at the entry that is there
            target = sc.keys.index(new)
            src = sc.keys.index(old)
            for n, _, _ in sc.objects():
                if n.key_index == src:
                    n.geom[0] = target
        else:
            sc.keys[sc.keys.index(old)] = new
        sc.changed = True
        self._map_commit(f"model {old} swapped for {new} ({n_obj} objects)")
        return n_obj

    def open_map_objects(self):
        if not self.mp_scene:
            messagebox.showinfo("Objects of the map", "Load the maps and open a map first.")
            return None
        win = self.tool_window("Objects of the map", "560x600")
        tk.Label(win, text=T("Objects of the map") + f"  ·  {self.mp_id}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every 3D model this map uses and how often. Select picks all objects of a model; "
                             "Swap shows another model in their place."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=520, justify="left").pack(anchor="w", padx=16)
        flt = tk.StringVar()
        ttk.Entry(win, textvariable=flt, width=20).pack(anchor="w", padx=16, pady=8)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("model", "objects"), (200, 120), icon_col=False)

        def fill(*_):
            tree.delete(*tree.get_children())
            q = flt.get().strip()
            for i, (key, n) in enumerate(self.map_models()):
                if not q or q in str(key):
                    tree.insert("", "end", iid=str(key), values=(key, n), tags=("odd",) if i % 2 else ())

        def select():
            sel = tree.selection()
            if not sel:
                return 0
            key = int(sel[0])
            objs = [t for t in self.mp_scene.objects() if self.mp_scene.model_key(t[0]) == key]
            self.mp_sel, self.mp_multi = (objs[0] if objs else None), objs[1:]
            self.map_draw()
            self._map_obj_to_panel()
            self.status.set(f"{len(objs)} objects selected - drag one to move them all.")
            return len(objs)

        def swap(new=None):
            sel = tree.selection()
            if not sel:
                return 0
            if new is None:
                new = simpledialog.askinteger(T("Swap model"), T("Number of the model to show instead:"), parent=win)
            if new is None:
                return 0
            n = self.map_swap_model(int(sel[0]), int(new))
            fill()
            self.status.set(f"Model {sel[0]} swapped for {new} ({n} objects) - press Save to write the file.")
            return n
        def view():
            sel = tree.selection()
            return self.open_model(int(sel[0])) if sel else None
        self.button(bar, "Select these objects", select, None, "Accent.TButton").pack(side="right")
        self.button(bar, "3D view…", view, None, "Small.TButton").pack(side="right", padx=(8, 0))
        win.view = view
        self.button(bar, "Swap model…", swap, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        flt.trace_add("write", fill)
        fill()
        win.tree, win.select, win.swap = tree, select, swap
        return win

    # ------------------------------------------------------------------ 11: two versions of one map
    def map_compare(self, other: str | None = None):
        """What differs between the open map and the same map in another file (.bak or another client)."""
        if not self.mp_scene:
            messagebox.showinfo("Compare map", "Load the maps and open a map first.")
            return None
        if not other:
            other = filedialog.askopenfilename(title=T("NStuData.NOS of the other version (or its .bak)"),
                                               initialdir=self.game_dir.get(),
                                               filetypes=[("NStuData", "NStuData*"), ("All files", "*.*")])
        if not other:
            return None
        try:
            entry = next((e for e in zlibnos.read_archive(other)[1] if e.id == self.mp_id), None)
            if entry is None:
                messagebox.showinfo("Compare map", f"Map {self.mp_id} is not in that file.")
                return None
            diff = maps.diff_scenes(maps.Scene(entry.data()), self.mp_scene)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Compare map", str(e))
            return None
        self.map_compare_last = diff
        self.mp_compare_marks = diff
        self.map_draw()
        self.status.set(f"Compared with the other file: {len(diff['added'])} objects only here, "
                        f"{len(diff['removed'])} only there, {diff['same']} the same - marked on the map.")
        return diff

    def map_compare_draw(self) -> None:
        d = getattr(self, "mp_compare_marks", None)
        if not d or not self.mp_scene:
            return
        c = self.mp_canvas
        for key, col in (("added", "#5fd38a"), ("removed", "#ff6b6b")):
            for _, x, z in d[key][:4000]:
                sx, sy = self._w2s(x, z)
                c.create_line(sx - 5, sy - 5, sx + 5, sy + 5, fill=col, width=2, tags="mark")
                c.create_line(sx - 5, sy + 5, sx + 5, sy - 5, fill=col, width=2, tags="mark")

    # ------------------------------------------------------------------ 14, 15: the server world against the cells
    def map_world_problems(self) -> list[str]:
        path = self.world_path()
        if not os.path.isfile(path):
            return []
        cache: dict = {}

        def cells_of(m):
            if m not in cache:
                e = self.mp_entries_tc.get(m)
                cache[m] = maps.Cells(e.data()) if e else None
            return cache[m]
        ids = set(self.mp_entries_stu) or None
        return world.problems(world.load(path), cells_of, map_ids=ids)
