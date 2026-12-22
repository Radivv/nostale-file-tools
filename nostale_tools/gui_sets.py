"""Sets for the 3D map: a house with its garden, a market, a camp - kept from any map and put on another one.
App inherits SetsMixin."""
from __future__ import annotations

import base64
import math

from . import map3d, maps, models
from .i18n import M, T

MOST = 400                                 # objects in one set


class SetsMixin:
    def _sets_shape(self, sc) -> dict[int, str]:
        out = {}
        for k in set(sc.keys):
            m = self.model_get(k)
            out[k] = models.shape_of(m) if m is not None and m.objects else ""
        return out

    def set_nodes(self, name: str) -> list[tuple]:
        """[(node, model)] of a set: "own:3" = kept by the user, "map:1:7" = the seventh building of map 1."""
        kind, *rest = name.split(":")
        if kind == "own":
            rows = self._json("map_sets.json").get("sets", [])
            s = next((s for s in rows if s["id"] == int(rest[0])), None)
            if s is None:
                raise ValueError(T("This set is not there any more."))
            return [(maps.node_from(base64.b64decode(n)), k) for k, n in s["nodes"]]
        mid, i = int(rest[0]), int(rest[1])
        found = self.sets_of_map(mid)
        if not 0 <= i < len(found):
            raise ValueError(T("This set is not there any more."))
        return found[i]

    @staticmethod
    def set_middle(nodes: list) -> tuple[float, float, float]:
        """The point of a set that is put on the ground: under the middle of its largest part."""
        big = max((n for n, _ in nodes), key=lambda n: math.prod(max(.05, n.bounds[i + 3] - n.bounds[i]) for i in range(3)))
        b = big.bounds
        feet = sorted(n.bounds[1] for n, _ in nodes if abs(n.bounds[1] - b[1]) < 1.2)     # models may hang far from their own zero
        return (b[0] + b[3]) / 2, feet[len(feet) // 2], (b[2] + b[5]) / 2

    def sets_of_map(self, mid: int) -> list[list[tuple]]:
        """The buildings of a map of the game, each with all that belongs to it. Every kind of building once."""
        cache = self.__dict__.setdefault("_sets_maps", {})
        if mid in cache:
            return cache[mid]
        if mid not in getattr(self, "mp_entries_stu", {}):
            raise ValueError(T("This map is not in the game files."))
        sc = maps.Scene(self.mp_entries_stu[mid].data())
        shape = self._sets_shape(sc)
        rows = [(sc.model_key(n), n) for n, _, _ in sc.objects() if n.kind == 2]
        key_of = {id(n): k for k, n in rows}
        size = {id(n): (max(n.bounds[3] - n.bounds[0], n.bounds[5] - n.bounds[2]), n.bounds[4] - n.bounds[1]) for _, n in rows}
        big = [(k, n) for k, n in rows if shape.get(k) == "large" and 3 <= size[id(n)][0] <= 26 and size[id(n)][1] >= 2.4]
        big.sort(key=lambda r: -size[id(r[1])][0] * size[id(r[1])][1])
        out, used, kinds = [], set(), set()
        for k, n in big:
            if id(n) in used:
                continue
            got = maps.with_around(rows, shape, [n])
            used.update(id(m) for m in got)
            if k in kinds or len(got) > MOST:
                continue
            kinds.add(k)
            out.append([(m, key_of[id(m)]) for m in got])
            if len(out) >= 24:
                break
        cache.clear()                                        # one map at a time is enough
        cache[mid] = out
        return out

    def _set_rows(self, name: str, label: str, nodes: list) -> dict:
        class Keys:                                          # obj_row asks a scene for the model of a node
            @staticmethod
            def model_key(n):
                return by[id(n)]
        by = {id(n): k for n, k in nodes}
        cx, cy, cz = self.set_middle(nodes)
        rows = [map3d.obj_row(i + 1, Keys, n) for i, (n, _) in enumerate(nodes)]
        for r in rows:
            r[3], r[4], r[5] = round(r[3] - cx, 3), round(r[4] - cy, 3), round(r[5] - cz, 3)
        return {"id": name, "name": label, "rows": rows}

    def m3_sets(self, what: str) -> list[dict]:
        """what: "own" or the number of a map."""
        if what == "own":
            return [self._set_rows(f"own:{s['id']}", s["name"], self.set_nodes(f"own:{s['id']}"))
                    for s in self._json("map_sets.json").get("sets", [])]
        return [self._set_rows(f"map:{what}:{i}", "", nodes) for i, nodes in enumerate(self.sets_of_map(int(what)))]

    def set_keep(self, sel: list, name: str) -> int:
        """Keep the selected objects as a set for every map."""
        sel = [t for t in sel if t[0].kind != 1]
        if not sel or len(sel) > MOST:
            raise ValueError(M(f"A set has 1 to {MOST} objects (no ground)."))
        d = self._json("map_sets.json")
        rows = d.setdefault("sets", [])
        new = {"id": max((s["id"] for s in rows), default=0) + 1, "name": name.strip()[:40] or M(f"Set {len(rows) + 1}"),
               "nodes": [[self.mp_scene.model_key(t[0]), base64.b64encode(maps.node_bytes(t[0])).decode()] for t in sel]}
        rows.append(new)
        self._json_save("map_sets.json")
        return new["id"]

    def set_drop(self, number: int) -> None:
        d = self._json("map_sets.json")
        d["sets"] = [s for s in d.get("sets", []) if s["id"] != number]
        self._json_save("map_sets.json")

    def set_put(self, name: str, x: float, y: float, z: float, deg: float = 0.0) -> list[tuple]:
        """Put a set on the open map. Returns [(node, siblings, chain)]; the caller keeps the step to undo."""
        nodes, sc = self.set_nodes(name), self.mp_scene
        cx, cy, cz = self.set_middle(nodes)
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        out = []
        for n, key in nodes:
            dx, dz = n.pos[0] - cx, n.pos[2] - cz
            px, pz = x + dx * c + dz * s, z - dx * s + dz * c
            new, sib, chain = sc.paste(n, key, px, pz)
            if deg % 360:
                sc.rotate_y(new, chain, deg)
            sc.set_pos(new, chain, px, y + n.pos[1] - cy, pz)
            out.append((new, sib, chain))
        return out
