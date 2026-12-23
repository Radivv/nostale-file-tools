"""The window "Own ground for this map".  App inherits TerrainMixin."""
from __future__ import annotations

import math
import os
import random
import struct
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

from . import i18n, mappics, maps, modelmake, models, terrain, world, zlibnos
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
            self.big_put(self.texture_file(t), {t: (modelmake.texture_data if k == "water" else modelmake.ground_texture_data)(*modelmake.fitting(*pictures[k]))}, f"texture {t}")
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

    @staticmethod
    def _ground_layers(big, spans, corners, new) -> None:
        """Paths and patches of the game are thin models just above the ground. They must follow the triangles below them, or the
        ground would come through."""
        def triangles(k):
            at, m = spans[k][0], big[k][2]
            for _tex, _flag, group in m.objects[0]["parts"]:
                idx = m.groups[group] if group < len(m.groups) else ()
                for i in range(0, len(idx) - 2, 3):
                    yield at + idx[i], at + idx[i + 1], at + idx[i + 2]
        every = [list(triangles(k)) for k in range(len(big))]
        thin, whole = set(), terrain.Surface(corners, [t for rows in every for t in rows], 1.5)
        for k, (at, n) in enumerate(spans):
            look = range(at, at + n, max(1, n // 40))
            on = [h for i in look if (h := whole.under(*corners[i], -.004, (at, at + n))) and corners[i][1] - h[0] < .7]
            if len(on) > .6 * len(look):
                thin.add(k)
        if not thin or len(thin) == len(big):
            return
        base = terrain.Surface(corners, [t for k in range(len(big)) if k not in thin for t in every[k]], 1.5)
        for k in thin:
            at, n = spans[k]
            for i in range(at, at + n):
                hit = base.under(*corners[i])
                if hit:
                    h, t, part = hit
                    now = sum(new[j] * f for j, f in zip(t, part))
                    if abs(now - h) > 1e-4:
                        new[i] = now + max(corners[i][1] - h, .06 + min(.16, abs(now - h) * .08))

    def ground_shape_any(self, how: str, points, r: float, more: bool = False, level: float = 0.0) -> int:
        """The brush on the ground of a map of the game. Its models can stand on other maps as well, so this map gets copies of
        its own the first time. The walk grid stays as it is."""
        sc = self.mp_scene
        x0, x1 = min(p[0] for p in points) - r, max(p[0] for p in points) + r
        z0, z1 = min(p[1] for p in points) - r, max(p[1] for p in points) + r
        big, rest = [], []
        for node, _, chain in sc.objects():
            b = node.bounds
            if b[3] < x0 or b[0] > x1 or b[5] < z0 or b[2] > z1:
                continue
            m = self.model_get(sc.model_key(node)) if node.kind == 1 and max(b[3] - b[0], b[5] - b[2]) >= 8 else None
            if m is not None and len(m.objects) == 1 and not m.objects[0].get("moves"):
                big.append((node, chain, m))
            else:
                rest.append((node, chain))
        corners, spans = [], []
        for node, _, m in big:
            tf = models.node_transform(node)
            spans.append((len(corners), len(m.pos)))
            corners += [tf(p) for p in models.world_vertices(m, m.objects[0])]
        if not corners:
            raise ValueError(T("There is no ground here that can be shaped."))
        new = terrain.reshape(how, points, r, corners, level)
        self._ground_layers(big, spans, corners, new)
        moved = [(c[0], c[2], y - c[1]) for c, y in zip(corners, new) if abs(y - c[1]) > 1e-5]
        if not moved:
            return 0
        if getattr(self, "_ground_stroke", None) != (self.mp_id, len(self.mp_undo)) or not self.mp_undo:
            self._map_push_undo()
        self._ground_stroke = (self.mp_id, len(self.mp_undo)) if more else None
        store = self._json("own_ground.json")
        own = store.setdefault("copies|" + self._ground_id(), [])
        todo = [(i, node, chain, m) for i, (node, chain, m) in enumerate(big)
                if any(abs(new[k] - corners[k][1]) > 1e-5 for k in range(spans[i][0], sum(spans[i])))]
        fresh = [sc.model_key(node) for _, node, _, _ in todo if sc.model_key(node) not in own]
        ids = self._free_ids(self._model_files()[0], self.geometry_file, len(fresh)) if fresh else []
        if len(ids) < len(fresh):
            raise ValueError(T("There are no free model numbers."))
        keep, files = self.mp_undo[-1][3], {}
        for i, node, chain, m in todo:
            key = old = sc.model_key(node)
            if key not in own:
                key = ids.pop(0)
                own.append(key)
                sc.keys.append(key)
                node.geom[0] = len(sc.keys) - 1
            before = self.big_entry(self.geometry_file(old) if self.geometry_file(old) else self.model_file(old), old)
            data, o, (at, n) = bytearray(before), m.objects[0], spans[i]
            k = (node.scale or 1.0) * (o["scale"][1] or 1.0)
            flip = -1 if models.rotate(node.quat, models.rotate(o["quat"], (0, 1, 0)))[1] < 0 else 1
            ys = []
            for j in range(n):
                y = m.pos[j][1] + flip * (new[at + j] - corners[at + j][1]) / k
                struct.pack_into("<f", data, 0x36 + j * 12 + 4, y)
                ys.append(new[at + j])
            box = models.Model(bytes(data))
            pts = models.world_vertices(box, box.objects[0])
            lo, hi = [min(p[c] for p in pts) for c in range(3)], [max(p[c] for p in pts) for c in range(3)]
            mid = [(a + b) / 2 for a, b in zip(lo, hi)]
            struct.pack_into("<10f", data, 0, *lo, *hi, *mid, max(math.dist(mid, p) for p in pts))
            name = self.geometry_file(key)
            if key == old:
                keep.setdefault((name, key), before)
            files.setdefault(name, {})[key] = bytes(data)
            self.m3_fresh(key)
            node.geom[3], node.geom[6] = min(ys), max(ys)
            node.geom[9] = (node.geom[3] + node.geom[6]) / 2
            node.geom[11] = math.dist(node.geom[2:5], node.geom[5:8]) / 2
            sc.move(node, chain, 0, 0, 0)
        for name, entries in files.items():
            self.big_put(name, entries, "shape of the ground")
        self._json_save("own_ground.json")
        near: dict[tuple[int, int], list] = {}
        for x, z, dy in moved:
            near.setdefault((int(x // 1), int(z // 1)), []).append((x, z, dy))

        def lift(x, z):
            """How far the ground moved at a place: as its nearest corner did."""
            for far in (1, 3):
                got = [p for i in range(-far, far + 1) for j in range(-far, far + 1)
                       for p in near.get((int(x // 1) + i, int(z // 1) + j), ())]
                if got:
                    a, b, dy = min(got, key=lambda p: (p[0] - x) ** 2 + (p[1] - z) ** 2)
                    away = math.dist((a, b), (x, z))
                    return dy * min(1.0, max(0.0, (4 - away) / 3))
            return 0.0
        shape = {key: models.shape_of(m) if (m := self.model_get(key)) is not None and m.objects else "" for key in set(sc.keys)}
        hang = {id(o): trunk for trunk, rows in maps.crowns([(sc.model_key(n), n) for n, _ in rest], shape).items() for _, o in rows}
        middle = {id(n): ((n.bounds[0] + n.bounds[3]) / 2, (n.bounds[2] + n.bounds[5]) / 2) for n, _ in rest}
        for node, chain in rest:
            trunk = hang.get(id(node))
            dy = lift(*middle[trunk if trunk in middle else id(node)])
            if abs(dy) > 1e-4:
                sc.move(node, chain, 0, dy, 0)
        sc.fit_light()
        sc.changed = True
        self._map_commit("shaped the ground")
        return len(todo)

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
        rows, moves = [], []
        for node, _, chain in sc.objects():
            key = sc.model_key(node)
            if key in sizes and node.kind == 1:
                node.geom[3], node.geom[6] = sizes[key][1], sizes[key][4]
                node.geom[9] = (node.geom[3] + node.geom[6]) / 2
            elif key not in mine:
                b = node.bounds
                px, pz = (node.pos[0], node.pos[2]) if b[0] <= node.pos[0] <= b[3] else ((b[0] + b[3]) / 2, (b[2] + b[5]) / 2)
                if x0 - 8 <= px <= x1 + 8 and z0 - 8 <= pz <= z1 + 8:
                    rows.append((node, chain, px, pz, b[1] - was.at(px, pz) > .8, g.at(px, pz) - was.at(px, pz)))
        trunks = [r for r in rows if not r[4]]
        for node, chain, px, pz, hangs, dy in rows:
            if hangs:                                        # a crown goes with its trunk, or the tree falls apart
                own = min((t for t in trunks if t[0].bounds[0] - .5 <= px <= t[0].bounds[3] + .5 and
                           t[0].bounds[2] - .5 <= pz <= t[0].bounds[5] + .5 and t[0].bounds[4] - t[0].bounds[1] > 1),
                          key=lambda t: math.dist((px, pz), (t[2], t[3])), default=None)
                dy = own[5] if own else dy
            moves.append((node, chain, dy))
        for node, chain, dy in moves:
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

    # ------------------------------------------------------------------ trees and flowers like on another map
    def map_decorations(self, src: int) -> dict[str, list[tuple]]:
        """What stands around on a map: {"tall": [(groups, model, how often)], "small": [...]}. A group is a list of objects
        that belong together: many trees of the game are a trunk and one or more crowns that hang in the air."""
        sc = maps.Scene(self.mp_entries_stu[src].data())
        seen: dict[int, list] = {}
        for n, _, _ in sc.objects():
            if n.kind == 2 and .2 < n.scale < 50:
                seen.setdefault(sc.model_key(n), []).append(n)
        shape, sides = {}, {}
        for key, nodes in seen.items():
            m = self.model_get(key)
            b = nodes[0].bounds
            sides[key] = max(b[3] - b[0], b[5] - b[2]), b[4] - b[1]
            shape[key] = models.shape_of(m) if m is not None and m.objects else ""
        friends = maps.crowns([(key, n) for key, nodes in seen.items() for n in nodes], shape)
        crowns: dict[int, int] = {}
        for rows in friends.values():
            for k2, _ in rows:
                crowns[k2] = crowns.get(k2, 0) + 1
        out: dict[str, list[tuple]] = {"tall": [], "small": []}
        for key, nodes in seen.items():
            if len(nodes) < 3 or sides[key][0] >= 9 or crowns.get(key, 0) * 2 > len(nodes):
                continue
            if shape[key] in ("tall", "large") and sides[key][1] > 1.5:
                groups = [[(key, n)] + friends.get(id(n), []) for n in nodes[:200]]
                most = max(len(g) for g in groups)
                out["tall"].append(([g for g in groups if len(g) * 2 >= most], key, len(nodes)))
            elif shape[key] == "small":
                out["small"].append(([[(key, n)] for n in nodes[:200]], key, len(nodes)))
        return out

    def map_decorate(self, src: int, tall: int, small: int, seed: int = 1, block: bool = True) -> int:
        """Put trees and small things of another map on the own ground: not on roads, not in water, not on each other."""
        g = self.ground_get()
        if g is None:
            raise ValueError(T("This needs a ground made with Own ground for this map."))
        if src not in self.mp_entries_stu:
            raise ValueError(T("This map is not in the game files."))
        kinds, rnd, sc = self.map_decorations(src), random.Random(seed), self.mp_scene
        if not kinds["tall"] and not kinds["small"]:
            raise ValueError(T("No trees or small things were found on that map."))
        marks = [(o["x"] / maps.CELLS_PER_UNIT, o["y"] / maps.CELLS_PER_UNIT)
                 for _k, _i, o in world.on_map(self._world() or world.EMPTY, self.mp_id)]
        mine = set(self._ground[2])
        stand = []                                           # (x, z, radius) of what is there already
        for n, _, _ in sc.objects():
            if sc.model_key(n) not in mine:
                b = n.bounds
                stand.append(((b[0] + b[3]) / 2, (b[2] + b[5]) / 2, min(6.0, max(b[3] - b[0], b[5] - b[2]) / 2)))
        self._map_push_undo()
        placed, under = 0, []
        for what, count in (("tall", tall), ("small", small)):
            rows = kinds[what]
            if not rows:
                continue
            weights = [min(40, r[2]) for r in rows]          # one model used a thousand times must not be everything
            for _ in range(count):
                groups, key, _n = rnd.choices(rows, weights)[0]
                group = rnd.choice(groups)
                like = group[0][1]
                b = like.bounds
                r = max(b[3] - b[0], b[5] - b[2]) / 2
                need = max(.8, r * .55) if what == "tall" else .3
                for _try in range(30):
                    x, z = rnd.uniform(.5, g.w - .5), rnd.uniform(.5, g.d - .5)
                    if g.wet(x, z, .3) or g.to_road(x, z) < 1.9 + need or g.normal(x, z)[1] < .6 or \
                            any(math.dist((x, z), p) < 2 + need for p in marks) or \
                            any(math.dist((x, z), (a, c)) < need + q * .55 for a, c, q in stand):
                        continue
                    new = []
                    for k2, o in group:
                        dx, dy, dz = (o.pos[i] - like.pos[i] for i in range(3))
                        node, _sib, chain = sc.paste(o, k2, x + dx, z + dz)
                        sc.set_pos(node, chain, x + dx, g.at(x, z) + dy, z + dz)
                        new.append((node, chain))
                    maps.turn_group(sc, new, rnd.uniform(0, 360))
                    node = new[0][0]
                    if what == "tall":
                        stand.append((x, z, r))
                        under.append((node.bounds, models.shape_of(self.model_get(key))))
                    placed += 1
                    break
        if block and self.mp_cells:
            maps.block_cells(self.mp_cells, maps.cells_under(under, None, self.mp_cells.w, self.mp_cells.h))
            self._map_commit_cells()
        self._map_commit(f"decorated with {placed} things of map {src}")
        self.map_info_show()
        self.map_draw()
        return placed

    def open_decorate(self):
        if not self._need_map():
            return None
        if self.ground_get() is None:
            messagebox.showinfo("Decorate like another map", "This needs a ground made with Own ground for this map.")
            return None
        size = self.ground_get()
        win = self._form("Decorate like another map", "Trees, bushes and flowers of a map you like are spread over your own ground: "
                         "beside the roads, not in the water, not on portals or monsters. Ctrl + Z takes it back.",
                         (("src", "Like map number", 2 if 2 in self.mp_entries_stu else min(self.mp_entries_stu), None),
                          ("tall", "Trees and other tall things", max(5, int(size.w * size.d / 60)), None),
                          ("small", "Small things", max(10, int(size.w * size.d / 25)), None),
                          ("seed", "Number of the pattern", "1", None),
                          ("block", "Block the cells under trees", True, bool)), "700x430")
        self._map_hint(win, "src")

        def go():
            num = {k: self._num(win, k) for k in ("src", "tall", "small", "seed")}
            if None in num.values():
                return None
            try:
                n = self.map_decorate(num["src"], max(0, min(5000, num["tall"])), max(0, min(8000, num["small"])), num["seed"],
                                      bool(win.v["block"].get()))
            except (ValueError, OSError) as e:
                messagebox.showerror("Decorate like another map", str(e), parent=win)
                return None
            text = M(f"{n} things placed - look at them in the 3D map, then Save")
            win.out.configure(text=text, fg=G.GREEN)
            self.status.set(text)
            return n
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Put it on the map", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Undo", self.map_undo, None, "Small.TButton").pack(side="right", padx=8)
        win.go = go
        return win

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
        win.file = win.relief = None
        cv = tk.Label(win.box, bg=G.FIELD)
        cv.pack()
        kinds, ways = {T(k): k for k in terrain.KINDS}, {T(k): k for k in terrain.ROADS}

        def ready():
            num = {k: self._num(win, k, None, k in ("ponds", "seed")) for k in ("hills", "wide", "edge", "ponds", "seed")}
            if None in num.values():
                return None
            return terrain.Ground(*size, max(0, min(12, num["hills"])), max(4, min(200, num["wide"])), max(0, min(12, num["edge"])),
                                  max(0, min(12, num["ponds"])), ways.get(win.v["roads"].get(), "None"), num["seed"], win.relief)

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

        def read(path):
            path = path or filedialog.askopenfilename(title=T("Picture"), filetypes=[("PNG / BMP", "*.png *.bmp")], parent=win)
            if not path:
                return None
            with open(path, "rb") as f:
                data = f.read()
            pic = bmp_rgba(data) if data[:2] == b"BM" else zlibnos.read_png(data)
            if not pic:
                messagebox.showerror("Picture", "This picture cannot be read. Use a PNG or BMP file.", parent=win)
                return None
            return pic[:3]

        def choose(path=None):
            pic = read(path)
            if pic:
                win.file = modelmake.fitting(*pic)
                draw()

        def heights(path=None):
            pic = read(path)
            if pic:
                win.relief = pic
                win.v["edge"].set("0")
                if self._num(win, "hills", 0, False) < 3:
                    win.v["hills"].set("8")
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
        self.button(win.bar, "Heights from a picture…", heights, "maps", "Small.TButton").pack(side="left")
        win.draw, win.put, win.choose, win.other, win.heights = draw, put, choose, other, heights
        draw()
        return win
