"""More work on maps of the game: painting the ground, looking for mistakes, going back to any step. App inherits MapWorkMixin."""
from __future__ import annotations

import math

from . import groundpaint, map3d, maps, modelmake, models, terrain, world
from .i18n import M, T


class MapWorkMixin:
    # ------------------------------------------------------------------ the ground as triangles
    def ground_surface(self, layers: bool = True) -> terrain.Surface | None:
        """Everything players walk on, to ask how high it is. Made anew only when the map changed."""
        sc = self.mp_scene
        key = (id(sc), getattr(self, "_m3_rev", 0), layers, len(sc.keys))
        if getattr(self, "_ground_top", (None,))[0] == key:
            return self._ground_top[1]
        corners, tris = [], []
        for node, _, _ in sc.objects():
            if node.kind not in (1, 2):
                continue
            b = node.bounds
            m = self.model_get(sc.model_key(node))
            if m is None or not m.objects or max(b[3] - b[0], b[5] - b[2]) < 4 or node.kind == 2 and (not layers or models.shape_of(m) != "flat"):
                continue
            tf = models.node_transform(node)
            for o in m.objects:
                at = len(corners)
                corners += [tf(p) for p in models.world_vertices(m, o)]
                for _tex, _flag, group in o["parts"]:
                    idx = m.groups[group] if group < len(m.groups) else ()
                    tris += [(at + idx[i], at + idx[i + 1], at + idx[i + 2]) for i in range(0, len(idx) - 2, 3)]
        s = terrain.Surface(corners, tris, 1.5, 400) if tris else None
        self._ground_top = (key, s)
        return s

    # ------------------------------------------------------------------ painting it
    def ground_kinds(self, mid: int | None = None) -> list[list[int]]:
        """[[texture, a model that wears it]] of the ground of a map, the most used first."""
        if mid is not None and mid not in self.mp_entries_stu:
            return []
        sc, area = self.mp_scene if mid in (None, self.mp_id) else maps.Scene(self.mp_entries_stu[mid].data()), {}
        for node, _, _ in sc.objects():
            if node.kind == 1:
                k = sc.model_key(node)
                m = self.model_get(k)
                b = node.bounds
                if m is None or not m.objects or b[4] - b[1] > .6 * max(b[3] - b[0], b[5] - b[2], .1):
                    continue
                for o in m.objects:
                    for tex, _flag, group in o["parts"]:
                        if tex >= 0:
                            a = area.setdefault(tex, [0, k])
                            a[0] += len(m.groups[group]) if group < len(m.groups) else 0
        return [[t, k] for t, (_, k) in sorted(area.items(), key=lambda x: -x[1][0])][:40]

    def _ground_scale(self, model: int, tex: int) -> float:
        """How often the picture of a ground repeats in one unit, measured on the model that wears it."""
        m, got = self.model_get(model), []
        for o in (m.objects if m else []):
            v = models.world_vertices(m, o)
            for t, _flag, group in o["parts"]:
                if t != tex or group >= len(m.groups):
                    continue
                idx = m.groups[group]
                for i in range(0, min(len(idx) - 2, 900), 3):
                    a, b = idx[i], idx[i + 1]
                    d = math.hypot(v[a][0] - v[b][0], v[a][2] - v[b][2])
                    if d > .05:
                        got.append(math.dist(m.uv[a], m.uv[b]) / d)
        got.sort()
        s = got[len(got) // 2] if got else .25
        return s if .01 < s < 8 else .25

    def ground_paint(self, tex: int, model: int, points, r: float) -> tuple:
        """A stroke of another ground; points: [(x, y, z)]. Returns (node, siblings, chain); the step to undo is kept here."""
        sc = self.mp_scene
        s = self.ground_surface(False)
        if s is None:
            raise ValueError(T("There is no ground here that can be painted."))
        # the height where the brush went says which ground is meant: a bridge or a roof above must not catch the paint
        def height(x, z):
            px, py, pz = min(points, key=lambda p: (p[0] - x) ** 2 + (p[2] - z) ** 2)
            y = py + 1 + .9 * math.hypot(px - x, pz - z)
            hit = s.under(x, y, z) or s.under(x + .04, y, z + .03) or s.under(x - .04, y, z - .03)      # between two pieces of ground
            return hit[0] if hit else None
        store = self._json("own_ground.json").setdefault("patches|" + self._ground_id(), [])
        lift = .12 + .012 * (sum(1 for k in store if k in sc.keys) % 12)
        mesh = groundpaint.sheet([(p[0], p[2]) for p in points], r, height, self._ground_scale(model, tex), lift)
        if not mesh.tris:
            raise ValueError(T("There is no ground here that can be painted."))
        made = self.__dict__.setdefault("_patches_new", set())
        again = [k for k in store if k not in sc.keys and k in made]
        ids = again[:1] or self._free_ids(self._model_files()[0], self.geometry_file, 1)
        if not ids:
            raise ValueError(T("There are no free model numbers."))
        key = ids[0]
        data = modelmake.build(mesh, {"ground": tex})
        self._map_push_undo()
        self.big_put(self.geometry_file(key), {key: data}, "painted ground")
        self.m3_fresh(key)
        made.add(key)
        if key not in store:
            store.append(key)
            self._json_save("own_ground.json")
        m = self.model_get(key)
        return map3d.new_node(sc, key, m.box, 0, 0, 0)

    # ------------------------------------------------------------------ looking for mistakes
    def map_check(self) -> list[dict]:
        """[{kind, text, x, y, z, ids}] of the open map; what the user changed comes first."""
        sc, out = self.mp_scene, []
        s, cells = self.ground_surface(), self.mp_cells
        objs = self._m3_objects()
        old = {(r[1], *(round(v, 2) for v in r[3:6])) for r in self.m3_before()}
        rows = [(i, t[0], sc.model_key(t[0])) for i, t in objs.items() if t[0].kind == 2]
        shape = {k: models.shape_of(m) if (m := self.model_get(k)) is not None and m.objects else "" for k in {r[2] for r in rows}}
        mine = {i for i, n, k in rows if (k, *(round(v, 2) for v in n.pos)) not in old}
        for i, n, k in rows:
            if shape[k] == "":
                out.append({"kind": "model", "text": M(f"model {k} is not in the game files"), "at": n.pos, "ids": [i], "mine": i in mine})
        if s is not None:
            near: dict[tuple[int, int], list] = {}
            for i, n, k in rows:
                b = n.bounds
                for a in range(int(b[0] // 4), int(b[3] // 4) + 1):
                    for c in range(int(b[2] // 4), int(b[5] // 4) + 1):
                        near.setdefault((a, c), []).append((i, b))
            for i, n, k in rows:
                b = n.bounds
                if i not in mine or shape[k] in ("", "flat") or max(b[3] - b[0], b[5] - b[2]) > maps.MAX_BLOCK:
                    continue
                x, z = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
                hit = s.under(x, b[4] + 60, z)
                if hit is None:
                    out.append({"kind": "nothing", "text": T("stands where there is no ground"), "at": [x, b[1], z], "ids": [i], "mine": True})
                    continue
                under = s.under(x, b[1] + .4, z)
                if b[4] < hit[0] - .1 and under is None:
                    out.append({"kind": "buried", "text": T("is below the ground"), "at": [x, b[1], z], "ids": [i], "mine": True})
                elif b[1] > (under or hit)[0] + .7 and not any(
                        j != i and q[0] - .3 < x < q[3] + .3 and q[2] - .3 < z < q[5] + .3 and q[1] - .1 < b[1] and q[4] > b[1] - .5
                        for j, q in near.get((int(x // 4), int(z // 4)), ())):
                    out.append({"kind": "floats", "text": M(f"hangs {b[1] - (under or hit)[0]:.1f} above the ground"), "at": [x, b[1], z], "ids": [i], "mine": True})
        if cells:
            w = self._world() or world.EMPTY
            here = world.on_map(w, self.mp_id)
            gates = [(o["x"], o["y"]) for kind, _, o in here if kind == "portals"] + [
                (p["to_x"], p["to_y"]) for p in w.get("portals", []) if p.get("to_map") == self.mp_id]
            if gates:
                things = [(kind, o["x"], o["y"]) for kind, _, o in here]
                mask, _, bad = maps.reach_report(cells, gates, things)
                word = {"portals": "portal", "monsters": "monster", "npcs": "NPC"}
                for kind, x, y, why in bad:
                    out.append({"kind": "cell", "text": f"{T(word[kind])}: {T('stands on a blocked cell') if why == 'blocked' else T('cannot be reached from the portals')}",
                                "at": [(x + .5) / 2, 0, (y + .5) / 2], "ids": [], "mine": True})
            else:
                mask = bytearray(len(cells.cells))
            seen = bytearray(mask)
            parts = []
            for start in range(len(cells.cells)):
                if seen[start] or cells.cells[start] & maps.BLOCKED:
                    continue
                seen[start], part, j = 1, [start], 0
                while j < len(part):
                    c = part[j]
                    j += 1
                    for q in ((c - 1) if c % cells.w else -1, (c + 1) if c % cells.w < cells.w - 1 else -1, c - cells.w, c + cells.w if c + cells.w < len(seen) else -1):
                        if q >= 0 and not seen[q] and not cells.cells[q] & maps.BLOCKED:
                            seen[q] = 1
                            part.append(q)
                parts.append(part)
            parts.sort(key=len, reverse=True)
            for part in (parts if gates else parts[1:])[:12]:
                if len(part) >= 12:
                    c = part[len(part) // 2]
                    out.append({"kind": "island", "text": M(f"{len(part)} walkable cells nobody can get to"),
                                "at": [(c % cells.w + .5) / 2, 0, (c // cells.w + .5) / 2], "ids": [], "mine": False})
            if s is not None:
                holes = []
                for y in range(1, cells.h, 4):
                    for x in range(1, cells.w, 4):
                        if not cells.cells[y * cells.w + x] & maps.BLOCKED and s.under((x + .5) / 2, 1e6, (y + .5) / 2) is None:
                            holes.append((x, y))
                if holes:
                    x, y = holes[len(holes) // 2]
                    out.append({"kind": "hole", "text": M(f"no ground under about {len(holes) * 16} walkable cells"), "at": [(x + .5) / 2, 0, (y + .5) / 2],
                                "ids": [], "mine": False})
        out.sort(key=lambda r: not r["mine"])
        return [dict(r, at=[round(float(v), 2) for v in r["at"]]) for r in out[:200]]

    # ------------------------------------------------------------------ steps
    def map_steps(self) -> list[str]:
        """What was done on the open map, the newest first; taking back the first n is map_back(n)."""
        words = self.__dict__.get("_map_words", {})
        n = len(self.mp_undo)
        return [words.get(id(self.mp_undo[i]), "") for i in range(n - 1, -1, -1) if self.mp_undo[i][0] == self.mp_id]

    def map_back(self, n: int) -> int:
        done = 0
        while done < n and self.mp_undo and self.mp_undo[-1][0] == self.mp_id:
            self.map_undo()
            done += 1
        return done
