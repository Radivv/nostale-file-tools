"""The window "Own ground for this map".  App inherits TerrainMixin."""
from __future__ import annotations

import os
import random
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from . import i18n, mappics, maps, modelmake, models, terrain, zlibnos
from .i18n import M, T
from .splash import bmp_rgba

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class TerrainMixin:
    def ground_put(self, ground, pictures: dict[str, tuple[int, int, bytes]], clean: bool = True, light: bool = True) -> int | None:
        """Write the models and pictures of an own ground and lay it on the open map. Returns how many models it has."""
        geo, tex_files = self._model_files()
        parts = ground.pieces()
        kinds = [k for k in ("ground", "road", "water") if any(p[0] == k for p in parts)]
        tex = self._free_ids(tex_files, self.texture_file, len(kinds)) if tex_files else []
        keys = self._free_ids(geo, self.geometry_file, len(parts)) if geo else []
        if len(tex) < len(kinds) or len(keys) < len(parts):
            raise ValueError(T("The model archives (NStgData, NStpData) are not in the game folder."))
        ids = dict(zip(kinds, tex))
        for k, t in ids.items():
            self.big_put(self.texture_file(t), {t: modelmake.texture_data(*modelmake.fitting(*pictures[k]))}, f"texture {t}")
        self._map_push_undo()
        sc = self.mp_scene
        if clean:                                            # the ground that was there
            for n, sib, _ in list(sc.objects()):
                if n.kind == 1 and n in sib:
                    sc.delete(n, sib)
        files: dict[str, dict] = {}
        for key, (kind, mesh, x, z) in zip(keys, parts):
            data = modelmake.build(mesh, {kind: ids[kind]})
            files.setdefault(self.geometry_file(key), {})[key] = data
            x0, y0, z0, x1, y1, z1 = models.Model(data).box
            r = ((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2) ** .5 / 2
            node = maps.Node(1, geom=[0, b"\xff" * 4, x0, y0, z0, x1, y1, z1, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, r,
                                      0.0, 0.0, 0.0, 0, 0, 0, 32767])
            node, _, chain = sc.paste(node, key, x, z)
            sc.set_pos(node, chain, x, 0.0, z)
        for name, entries in files.items():
            self.big_put(name, entries, f"{len(entries)} models of an own ground")
        sc.fit_light()
        sc.changed = True
        self._json("own_ground.json")[self._ground_id()] = ground.note(keys)
        self._json_save("own_ground.json")
        self._ground = None
        if self.mp_cells:
            ground.block(self.mp_cells)
            self._map_commit_cells()
        self._map_commit("own ground")
        if light and self.map_pic_get(mappics.GROUND, self.mp_id):
            self.map_pic_put(mappics.GROUND, 128, 128, ground.light())
            if self.mp_cells and self.map_pic_get(mappics.MINIMAP, self.mp_id):
                self.map_pic_put(mappics.MINIMAP, mappics.SIDE, mappics.SIDE, mappics.from_cells(self.mp_cells))
        self.map_info_show()
        self.map_draw()
        self.m3_touch()
        return len(parts)

    # ------------------------------------------------------------------ shaping it in the 3D map
    def _ground_id(self) -> str:
        return f"{os.path.normcase(os.path.abspath(self.game_path))}|{self.mp_id}"

    def ground_get(self):
        """The own ground of the open map, read from its models; None when the map has none."""
        note = self._json("own_ground.json").get(self._ground_id())
        if not note:
            return None
        got = getattr(self, "_ground", None)
        if got is None or got[0] != self.mp_id:
            on_map = set(self.mp_scene.keys)
            g = terrain.Ground.again(note, self.model_get) if on_map.issuperset(note["keys"]) else None
            self._ground = got = (self.mp_id, g, note["keys"])
        return got[1]

    def ground_shape(self, how: str, points, r: float, more: bool = False) -> int:
        """One stroke (or a part of it) with the brush of the 3D map. Things on the ground move with it."""
        g = self.ground_get()
        if g is None:
            raise ValueError(T("Only a ground made with Own ground for this map can be shaped."))
        keys, old = self._ground[2], [list(row) for row in g.h]
        was = terrain.Ground.__new__(terrain.Ground)
        was.__dict__.update(g.__dict__, h=old)
        box = g.shape(how, points, r)
        if box is None:
            return 0
        x0, z0, x1, z1 = box[0] - g.step, box[1] - g.step, box[2] + g.step, box[3] + g.step
        if getattr(self, "_ground_stroke", None) != (self.mp_id, len(self.mp_undo)) or not self.mp_undo:
            self._map_push_undo(True)
        self._ground_stroke = (self.mp_id, len(self.mp_undo)) if more else None
        keep, files, sizes, n = self.mp_undo[-1][3], {}, {}, 0
        for key, (kind, mesh, x, z) in zip(keys, g.pieces()):
            lo, hi = mesh.box()
            if x + hi[0] < x0 or x + lo[0] > x1 or z + hi[2] < z0 or z + lo[2] > z1 or kind == "water":
                continue
            name = self.geometry_file(key)
            before = self.big_entry(name, key)
            tex = sorted(self.model_get(key).textures())
            data = modelmake.build(mesh, {kind: tex[0] if tex else -1})
            if data == before:
                continue
            keep.setdefault((name, key), before)
            files.setdefault(name, {})[key] = data
            sizes[key] = models.Model(data).box
            self.m3_fresh(key)
            n += 1
        for name, entries in files.items():
            self.big_put(name, entries, "shape of the own ground")
        sc, mine = self.mp_scene, set(keys)
        for node, _, chain in sc.objects():
            key = sc.model_key(node)
            if key in sizes and node.kind == 1:
                node.geom[3], node.geom[6] = sizes[key][1], sizes[key][4]
                node.geom[9] = (node.geom[3] + node.geom[6]) / 2
            elif key not in mine:
                b = node.bounds
                px, pz = (node.pos[0], node.pos[2]) if b[0] <= node.pos[0] <= b[3] else ((b[0] + b[3]) / 2, (b[2] + b[5]) / 2)
                if x0 <= px <= x1 and z0 <= pz <= z1:
                    dy = g.at(px, pz) - was.at(px, pz)
                    if abs(dy) > 1e-4:
                        sc.move(node, chain, 0, dy, 0)
        sc.fit_light()
        sc.changed = True
        if self.mp_cells:                                    # only where the ground itself says something new
            c, k = self.mp_cells, maps.CELLS_PER_UNIT
            for y in range(max(0, int(z0 * k)), min(c.h, int(z1 * k) + 1)):
                for x in range(max(0, int(x0 * k)), min(c.w, int(x1 * k) + 1)):
                    a, b = (x + .5) / k, (y + .5) / k
                    now = g.stop(a, b)
                    if now != was.stop(a, b):
                        i = y * c.w + x
                        c.cells[i] = c.cells[i] | maps.BLOCKED if now else c.cells[i] & ~maps.BLOCKED
                        c.changed = True
            self._map_commit_cells()
        self._map_commit("shaped the ground")
        if not more and self.map_pic_get(mappics.GROUND, self.mp_id):
            self.map_pic_put(mappics.GROUND, 128, 128, g.light())
            self.m3_fresh(mappics.GROUND + self.mp_id)
        return n

    def open_own_ground(self):
        if not self._need_map():
            return None
        if not all(self._model_files()):
            messagebox.showinfo("3D models", "The model archives (NStgData, NStpData) are not in the game folder.")
            return None
        cells = self.mp_cells
        if cells:
            size = cells.w / maps.CELLS_PER_UNIT, cells.h / maps.CELLS_PER_UNIT
        else:
            b = self.mp_scene.scene_bounds
            size = max(20.0, b[3]), max(20.0, b[5])
        win = self._form("Own ground for this map", "Hills, ponds and roads made from a few numbers. Best on an empty map (Maps → "
                         "More → New empty map); then add trees, houses and monsters in the 3D map. The walk grid, the light and the "
                         "minimap are made to fit.",
                         (("kind", "Ground", T("Grass"), [T(k) for k in terrain.KINDS]), ("hills", "Height of the hills", "1.5", None),
                          ("wide", "Width of the hills", "16", None), ("edge", "Hills around the edge", "3", None),
                          ("ponds", "Ponds", "1", None), ("roads", "Roads", T("Across"), [T(k) for k in terrain.ROADS]),
                          ("seed", "Number of the pattern", "1", None),
                          ("clean", "Take away the ground that is there now", True, bool)), "820x760")
        win.file = None
        cv = tk.Label(win.box, bg=G.FIELD)
        cv.pack()
        kinds, ways = {T(k): k for k in terrain.KINDS}, {T(k): k for k in terrain.ROADS}

        def ready():
            num = {k: self._num(win, k, None, k in ("ponds", "seed")) for k in ("hills", "wide", "edge", "ponds", "seed")}
            if None in num.values():
                return None
            return terrain.Ground(*size, max(0, min(12, num["hills"])), max(4, min(200, num["wide"])), max(0, min(12, num["edge"])),
                                  max(0, min(12, num["ponds"])), ways.get(win.v["roads"].get(), "None"), num["seed"])

        def picture():
            if win.file:
                return win.file
            kind = kinds.get(win.v["kind"].get(), "Grass")
            return terrain.picture(terrain.KINDS[kind], 3, kind in ("Grass", "Meadow", "Leaves in autumn"))

        def draw(*_):
            g = ready()
            if g is None:
                return None
            w, h, px = picture()
            step = max(1, w * h // 4000)
            q = [px[i * 4:i * 4 + 3] for i in range(0, w * h, step)]
            mean = tuple(sum(p[c] for p in q) // len(q) for c in range(3))
            win.photo = self.photo(*g.view(230, mean), self.z(230))
            cv.configure(image=win.photo)
            win.out.configure(text=f"{size[0] * 2:.0f} × {size[1] * 2:.0f}   ·   " + M(f"{len(g.pieces())} models"))
            return g

        def later(*_):
            if getattr(win, "wait", None):
                win.after_cancel(win.wait)
            win.wait = win.after(350, draw)

        def other():
            win.v["seed"].set(str(random.randrange(1, 100000)))

        def choose(path=None):
            path = path or filedialog.askopenfilename(title=T("Picture"), filetypes=[("PNG / BMP", "*.png *.bmp")], parent=win)
            if not path:
                return
            with open(path, "rb") as f:
                data = f.read()
            pic = bmp_rgba(data) if data[:2] == b"BM" else zlibnos.read_png(data)
            if not pic:
                messagebox.showerror("Picture", "This picture cannot be read. Use a PNG or BMP file.", parent=win)
                return
            win.file = modelmake.fitting(*pic)
            draw()

        def put():
            g = ready()
            if g is None:
                return None
            try:
                n = self.ground_put(g, {"ground": picture(), "road": terrain.picture(terrain.ROAD, 5),
                                        "water": terrain.picture(terrain.POND, 7, ripples=True)}, bool(win.v["clean"].get()))
            except (ValueError, OSError) as e:
                messagebox.showerror("Own ground for this map", str(e), parent=win)
                return None
            win.destroy()
            self.status.set(M(f"Own ground made of {n} models - look at it in the 3D map, then Save"))
            return n
        for k in win.v:
            win.v[k].trace_add("write", later)
        win.v["kind"].trace_add("write", lambda *_: setattr(win, "file", None))
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Own picture for the ground…", choose, "image", "Small.TButton").pack(side="left", padx=8)
        self.button(win.bar, "Put it on the map", put, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Another one", other, None, "Small.TButton").pack(side="right", padx=8)
        win.draw, win.put, win.choose, win.other = draw, put, choose, other
        draw()
        return win
