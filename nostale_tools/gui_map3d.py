"""The 3D map in the program: starts the page, answers it, and applies its changes to the open map.
App inherits Map3DMixin.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox
from urllib.parse import unquote

from . import i18n, map3d, mappics, maps, models, servertools, sky, sprites, world, zlibnos
from .i18n import M, T
from .map3d_page import PAGE, WORDS

messagebox = i18n.Boxes(messagebox)

JSON = "application/json"


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Map3DMixin:
    # ------------------------------------------------------------------ talking to the page
    def _on_main(self, fn, wait: float = 30):
        """Run fn in the window's thread (tkinter and the scene belong to it) and give its result back."""
        done, box = threading.Event(), {}

        def job():
            try:
                box["ok"] = fn()
            except Exception as e:  # noqa: BLE001
                box["err"] = e
            done.set()
        self.jobs.put(("call", job, None))
        if not done.wait(wait):
            raise RuntimeError("the program is busy")
        if "err" in box:
            raise box["err"]
        return box["ok"]

    def _done_call(self, job, _err) -> None:
        job()

    def m3_ask(self, name: str, data):
        """One request of the page (runs in a thread of the server)."""
        if name == "":
            words = {k: T(v) for k, v in WORDS.items()}
            moods = {k: T(v[0]) for k, v in maps.MOODS.items()}
            who = [[c << 16, T(sprites.CLASSES[c])] for c in sprites.CLASSES] + \
                  [[(c | 128) << 16, T(sprites.CLASSES[c]) + " · 2"] for c in sprites.CLASSES]
            boot = json.dumps({"words": words, "moods": moods, "who": who, "sky": [[k, T(k)] for k in ("camp fire", *sky.SPOT)], "air": [[k, T(k)] for k in sky.AIR]}, ensure_ascii=False).replace("<", "\\u003c")
            return "text/html; charset=utf-8", PAGE.replace("/*BOOT*/null", boot).encode()
        if name == "scene":
            return JSON, json.dumps(self._on_main(self.m3_scene), ensure_ascii=False).encode()
        if name == "rev":
            return JSON, json.dumps(self.m3_state()).encode()
        if got := self.m3_walk_ask(name):
            return got
        if name.startswith("models/"):
            keys = [int(k) for k in name[7:].split(",") if k]
            meta, data_ = self.m3_models(keys)
            head = json.dumps(meta).encode()
            head += b" " * (-(len(head) + 4) % 4)
            return "application/octet-stream", len(head).to_bytes(4, "little") + head + data_
        if name.startswith("tex/"):
            img = self.model_texture(int(name[4:]))
            if not img or not img[0]:
                raise KeyError(name)
            return "image/png", zlibnos.png(*img)
        if name.startswith("mon/"):
            pic = self._on_main(lambda: self.monster_gif(int(name[4:])))
            if not pic:
                raise KeyError(name)
            return "image/gif", pic
        if name.startswith("me/"):
            pic = self._on_main(lambda: self.walker_gif(int(name[3:])))
            if not pic:
                raise KeyError(name)
            return "image/gif", pic
        if name.startswith("find/"):
            return JSON, json.dumps(self._on_main(lambda: self.m3_find(unquote(name[5:]))), ensure_ascii=False).encode()
        if name.startswith("mini/"):
            pic = self._on_main(lambda: self.map_small_png(int(name[5:]), 192))
            if not pic:
                raise KeyError(name)
            return "image/png", pic
        if name.startswith("maps/"):
            return JSON, json.dumps(self._on_main(lambda: self.m3_maps(unquote(name[5:]))), ensure_ascii=False).encode()
        if name.startswith("grounds/"):
            return JSON, json.dumps(self._on_main(lambda: self.ground_kinds(int(name[8:])))).encode()
        if name.startswith("near/"):
            return JSON, json.dumps(self._on_main(lambda: self.map_near(name[5:]), 60)).encode()
        if name in ("check", "steps"):
            fn = {"check": self.map_check, "steps": self.map_steps}[name]
            return JSON, json.dumps(self._on_main(fn, 120), ensure_ascii=False).encode()
        if name.startswith("sets/"):
            return JSON, json.dumps(self._on_main(lambda: self.m3_sets(name[5:])), ensure_ascii=False).encode()
        if name == "cells":
            body = self._on_main(lambda: bytes(self.mp_cells.cells) if self.mp_cells else b"")
            return "application/octet-stream", body
        if name == "op" and data is not None:
            return JSON, json.dumps(self._on_main(lambda: self.m3_op(data), 240 if data.get("op") == "season" else 30), ensure_ascii=False).encode()
        raise KeyError(name)

    def m3_models(self, keys: list[int]) -> tuple[dict, bytes]:
        lock = self.__dict__.setdefault("_m3_lock", threading.Lock())
        with lock:
            return map3d.build_models(keys, self.model_get)

    def m3_state(self) -> dict:
        return {"rev": getattr(self, "_m3_rev", 0), "map": self.mp_id, "dirty": bool(self.dirty)}

    # ------------------------------------------------------------------ the scene as the page sees it
    def _m3_objects(self) -> dict[int, tuple]:
        """{number: (node, siblings, chain)}; numbers stay the same while the scene in memory does."""
        if getattr(self, "_m3_of", None) is not self.mp_scene:
            self._m3_of, self._m3_ids, self._m3_next = self.mp_scene, {}, 1
        known = {id(t[0]): i for i, t in self._m3_ids.items()}
        out = {}
        for t in self.mp_scene.objects():
            i = known.get(id(t[0]))
            if i is None:
                i, self._m3_next = self._m3_next, self._m3_next + 1
            out[i] = t
        self._m3_ids = out
        return out

    def m3_faced(self, rows: list) -> list:
        """Rows of things that always look at the camera get the turn that lays their picture upright."""
        book = self.__dict__.setdefault("_m3_faces", {})
        for r in rows:
            if len(r) > 17:
                if r[1] not in book:
                    m = self.model_get(r[1])
                    book[r[1]] = models.face_quat(m) if m is not None else None
                r[17] = book[r[1]]
        return rows

    def m3_scene(self) -> dict:
        if not getattr(self, "mp_scene", None):
            raise ValueError(T("Load the maps and open a map first."))
        objs = self._m3_objects()
        sc = self.mp_scene
        info = map3d.scene_info(sc, self.mp_cells)
        info["objects"] = self.m3_faced([map3d.obj_row(i, sc, t[0]) for i, t in objs.items()])
        info["anims"] = self.map_anims(objs)
        info["name"] = f"{self._map_name(self.mp_id) or T('map')}  #{self.mp_id}"
        shapes = {}
        for key in set(sc.keys):
            m = self.model_get(key)
            shapes[key] = models.shape_of(m) if m is not None and m.objects else ""
        info["shapes"] = shapes
        info["shade"] = mappics.GROUND + self.mp_id if self.model_texture(mappics.GROUND + self.mp_id) else 0
        info["marks"] = [[kind, round((o["x"] + .5) / maps.CELLS_PER_UNIT, 2), round((o["y"] + .5) / maps.CELLS_PER_UNIT, 2),
                          self._m3_mark_name(kind, o), None, f"{kind}:{i}", int(o.get("vnum") or 0), self._m3_way(o) if kind == "portals" else None]
                         for kind, i, o in world.on_map(self._world() or world.EMPTY, self.mp_id)]
        info["ground"] = any(t[0].kind == 1 for t in objs.values())
        info["fresh"] = getattr(self, "_m3_news", {})
        info["palette"] = [[p["label"], p["model"]] for p in self.palette()]
        chosen = {id(s[0]) for s in self.map_selected()}
        info["selected"] = [i for i, t in objs.items() if id(t[0]) in chosen]
        info.update(self.m3_state())
        return info

    def _m3_way(self, o: dict) -> list[int]:
        """Where a portal leads from this map: [map, x, y]. A portal is stored once and can be used from both ends only when
        the server world has a second one, so the far end of a one-way portal is not offered."""
        return [int(o.get(k) or 0) for k in ("to_map", "to_x", "to_y")] if o.get("map") == self.mp_id else []

    def m3_find(self, text: str) -> list[list]:
        """Monsters and NPCs for the search field of the page: [[number, name, level]]."""
        q, out = text.strip().lower(), []
        for r in getattr(self, "mon_by", {}).values():
            if not q or q == str(r[0]) or q in str(r[2]).lower():
                out.append([int(r[0]), str(r[2]), r[1]])
                if len(out) >= 24:
                    break
        if not out and q.isdigit():                          # the database was not built: the number is enough
            _, dat = self.dat_file("monster.dat")
            if q in dat.index:
                out.append([int(q), f"#{q}", (dat.record(q).get("LEVEL") or ["?"])[0]])
        return out

    def m3_maps(self, text: str) -> list[list]:
        """Maps for the portal window of the page: [[number, name]]."""
        q, out = text.strip().lower(), []
        for mid in sorted(getattr(self, "mp_entries_stu", {})):
            name = str(self._map_name(mid) or "")
            if not q or q == str(mid) or q in name.lower():
                out.append([mid, name or f"#{mid}"])
                if len(out) >= 40:
                    break
        return out

    def _m3_portal_new(self, a: tuple[int, int, int], b: tuple[int, int, int], both: bool) -> list[dict]:
        """A portal from a = (map, x, y) to b, and one back. Players come out beside the other portal, not on it."""
        w = self._world() or json.loads(json.dumps(world.EMPTY))
        ca, cb = self.world_cells(a[0]), self.world_cells(b[0])
        if ca is None or cb is None:
            raise ValueError(T("This map is not in the game files."))
        a, b = ((m, *(servertools.walkable_near(c, x, y) or (None, None))) for (m, x, y), c in ((a, ca), (b, cb)))
        if None in a or None in b:
            raise ValueError(T("There is no free walkable cell here."))
        la = servertools.walkable_near(ca, a[1], a[2], 4) or a[1:]
        lb = servertools.walkable_near(cb, b[1], b[2], 4) or b[1:]
        new = [world.portal(*a, b[0], *lb)] + ([world.portal(*b, a[0], *la)] if both else [])
        w["portals"] += new
        self._m3_world_put(w)
        return new

    def _m3_mark_new(self, kind: str, vnum: int, x: int, y: int, count: int) -> list[dict]:
        """New monsters around a point of the open map, or one NPC."""
        w = self._world() or json.loads(json.dumps(world.EMPTY))
        cells = self.mp_cells
        if cells is None or not (0 <= x < cells.w and 0 <= y < cells.h):
            raise ValueError(T("This place is outside of the map."))
        if kind == "npcs":
            new = [world.npc(self.mp_id, x, y, vnum)]
        elif count > 1:
            r = 2 + int(count ** .5 * 1.5)
            taken = {(o["x"], o["y"]) for o in w["monsters"] if o.get("map") == self.mp_id}
            new = world.spawn_zone(cells, self.mp_id, (x - r, y - r, x + r, y + r), vnum, count, len(w["monsters"]), taken)
        else:
            new = [world.monster(self.mp_id, x, y, vnum)]
        if not new:
            raise ValueError(T("There is no free walkable cell here."))
        w[kind] += new
        self._m3_world_put(w)
        return new

    def _m3_world_put(self, w: dict) -> None:
        self._m3_world_save(w)
        self._m3_draw()

    def _m3_world_save(self, w: dict) -> None:
        """Write the server world; its own window, when open, shows the same afterwards and must not undo it on saving."""
        win = getattr(self, "world_win", None)
        try:
            win = win if win is not None and win.winfo_exists() else None
        except tk.TclError:
            win = None
        if win is not None and win.st["dirty"]:
            raise ValueError(T("The window Server world has changes that are not saved. Save or close it first."))
        os.makedirs(os.path.dirname(self.world_path()), exist_ok=True)
        world.save(self.world_path(), w)
        if win is not None:
            win.W.clear()
            win.W.update(world.load(self.world_path()))
            win.st["sel"] = None
            win.load_map()

    def world_show(self, mid: int, kind: str, i: int):
        """The window of the server world with one thing on a map picked."""
        win = getattr(self, "world_win", None)
        try:
            alive = win is not None and win.winfo_exists()
        except tk.TclError:
            alive = False
        if not alive:
            self.open_world()
            if getattr(self, "world_win", None) is None:
                return None
            self.after(300, lambda: self.world_show(mid, kind, i))      # it draws its map a moment after it opens
            return self.world_win
        win.v_map.set(str(mid))
        win.load_map()
        if kind in ("portals", "monsters", "npcs") and 0 <= i < len(win.W[kind]):
            win.pick(kind, i)
        win.lift()
        return win

    def _m3_marks_back(self, step: tuple) -> None:
        """Undo of placed or deleted monsters, NPCs and portals."""
        what, kind, objs = step
        w = self._world() or json.loads(json.dumps(world.EMPTY))
        if what == "new":
            for o in objs:
                if o in w[kind]:
                    world.take_out(w, kind, len(w[kind]) - 1 - w[kind][::-1].index(o))
        else:
            for i, (o, lost) in objs:
                world.put_in(w, kind, i, o, lost)
        self._m3_world_put(w)

    def _m3_mark_name(self, kind: str, o: dict) -> str:
        if kind == "portals":
            to = o.get("to_map") if o.get("map") == self.mp_id else o.get("map")
            return "→ " + str(self._map_name(to) or to)
        return self._mname(o.get("vnum"))

    # ------------------------------------------------------------------ changes from the page
    def _m3_draw(self) -> None:
        self._m3_later = None
        self.map_draw()

    def _m3_mark_put(self, kind: str, i: int, x: int, y: int) -> tuple[int, int]:
        """Move a portal, monster or NPC of the server world (written at once, like in its own window). Returns the old place."""
        w = self._world()
        if not w or kind not in ("portals", "monsters", "npcs") or not 0 <= i < len(w[kind]) or \
                w[kind][i].get("map") != self.mp_id:
            raise ValueError(T("The server world was changed in the meantime."))
        o = w[kind][i]
        was = o["x"], o["y"]
        o["x"], o["y"] = max(0, x), max(0, y)
        self._m3_world_save(w)
        self._m3_draw() if not getattr(self, "_m3_later", None) else None
        return was

    def m3_op(self, d: dict) -> dict:
        self._m3_quiet = True
        try:
            return self._m3_op(d)
        finally:
            self._m3_quiet = False

    def _m3_op(self, d: dict) -> dict:
        if not getattr(self, "mp_scene", None):
            raise ValueError(T("Load the maps and open a map first."))
        op = d.get("op")
        if d.get("map") != self.mp_id and op not in ("save",):
            return dict(self.m3_state(), reload=True)
        objs, sc = self._m3_objects(), self.mp_scene
        sel = [objs[i] for i in d.get("ids", []) if i in objs]
        num = (lambda k, lo=-1e5, hi=1e5, default=0.0: max(lo, min(hi, float(d.get(k, default)))))
        if op == "select":
            self.mp_sel, self.mp_multi = (sel[0] if sel else None), sel[1:]
            self._map_mark_sel()
            self._map_obj_to_panel()
            return self.m3_state()
        moved = self.__dict__.setdefault("_m3_moved", [])         # (steps in the undo list then, map, kind, index, x, y)
        if op == "undo":
            if moved and moved[-1][:2] == (len(self.mp_undo), self.mp_id):
                step = moved.pop()[2:]
                self._m3_marks_back(step) if step[0] in ("new", "gone") else self._m3_mark_put(*step)
            else:
                self.map_undo()
            return dict(self.m3_state(), reload=True)
        if op == "mark":
            kind, _, i = str(d.get("mark", "")).partition(":")
            was = self._m3_mark_put(kind, int(i or -1), int(num("x")), int(num("y")))
            moved.append((len(self.mp_undo), self.mp_id, kind, int(i), *was))
            return self.m3_state()
        if op == "mark_new":
            kind = "npcs" if d.get("npc") else "monsters"
            new = self._m3_mark_new(kind, int(num("vnum", 0, 1e6)), int(num("x")), int(num("y")), int(num("count", 1, 200, 1)))
            moved.append((len(self.mp_undo), self.mp_id, "new", kind, new))
            return dict(self.m3_state(), reload=True, placed=len(new))
        if op == "portal_new":
            a = [int(num(k, 0, 1e6)) for k in ("map1", "x1", "y1")]
            new = self._m3_portal_new(tuple(a), (self.mp_id, int(num("x")), int(num("y"))), bool(d.get("both")))
            moved.append((len(self.mp_undo), self.mp_id, "new", "portals", new))
            return dict(self.m3_state(), reload=True, placed=len(new))
        if op == "mark_gone":
            kind, _, i = str(d.get("mark", "")).partition(":")
            w = self._world()
            i = int(i or -1)
            if not w or kind not in ("portals", "monsters", "npcs") or not 0 <= i < len(w[kind]) or w[kind][i].get("map") != self.mp_id:
                raise ValueError(T("The server world was changed in the meantime."))
            gone = world.take_out(w, kind, i)
            self._m3_world_put(w)
            moved.append((len(self.mp_undo), self.mp_id, "gone", kind, [(i, gone)]))
            return dict(self.m3_state(), reload=True)
        if op == "world":
            kind, _, i = str(d.get("mark", "")).partition(":")
            self.after(10, lambda: self.world_show(self.mp_id, kind, int(i or -1)))
            return self.m3_state()
        if op == "goto":
            mid = int(num("to", 0, 1e6))
            if mid not in getattr(self, "mp_entries_stu", {}):
                raise ValueError(T("This map is not in the game files."))
            self.map_open(mid)
            return dict(self.m3_state(), reload=True)
        if op == "cells":
            pts, mode = d.get("pts") or [], d.get("mode")
            if not self.mp_cells or mode not in ("block", "walk", "safe", "unsafe") or len(pts) > 20000:
                raise ValueError("nothing to do")
            self._map_push_undo()
            r = max(0, min(30, int(num("r"))))
            if sum(self.mp_cells.paint(int(x), int(y), r, mode) for x, y in pts):
                self._map_commit_cells()
            else:
                self.mp_undo.pop()
            return self.m3_state()
        if op == "save":
            self.save_all()
            return dict(self.m3_state(), saved=not self.dirty)
        if op == "light":
            self.map_light(d["mood"]) if d.get("mood") in maps.MOODS else None
            return dict(self.m3_state(), light=map3d.scene_info(sc))
        if op == "block_under" and sel:
            if not self.mp_cells:
                raise ValueError("nothing to do")
            under = [(n.bounds, models.shape_of(mo)) for n, mo in ((t[0], self.model_get(sc.model_key(t[0]))) for t in sel)
                     if mo is not None and mo.objects]
            where = maps.cells_under(under, None, self.mp_cells.w, self.mp_cells.h)
            n = maps.block_cells(self.mp_cells, where, dry=True)
            if n:
                self._map_push_undo()
                maps.block_cells(self.mp_cells, where)
                self._map_commit_cells()
            return dict(self.m3_state(), reload=bool(n), blocked=n)
        if op in ("family", "around") and sel:
            shape = {}
            for k in set(sc.keys):
                mo = self.model_get(k)
                shape[k] = models.shape_of(mo) if mo is not None and mo.objects else ""
            rows, num_of = [(sc.model_key(t[0]), t[0]) for t in objs.values()], {id(t[0]): i for i, t in objs.items()}
            ids: list[int] = []
            if op == "around":
                return dict(self.m3_state(), family=[num_of[id(n)] for n in maps.with_around(rows, shape, [t[0] for t in sel])])
            for t in sel[:60]:
                ids += [num_of[id(n)] for n in maps.family(rows, shape, t[0]) if num_of[id(n)] not in ids]
            return dict(self.m3_state(), family=ids)
        if op == "edit":
            v = str(int(num("vnum", 0, 1e6)))
            self.after(10, lambda: (self.deiconify(), self.lift(), self.open_editor("monster", v)))
            return self.m3_state()
        if op == "shape":
            pts = [(float(x), float(z)) for x, z in (d.get("pts") or [])[:4000]]
            if not pts:
                raise ValueError("nothing to do")
            if self.ground_get() is not None:
                n = self.ground_shape(str(d.get("mode")), pts, num("r", 1, 60, 5), bool(d.get("more")))
            else:
                n = self.ground_shape_any(str(d.get("mode")), pts[:400], num("r", 1, 60, 5), bool(d.get("more")), num("y"))
            return dict(self.m3_state(), reload=True, changed_models=n)
        if op == "shade":
            pts = [(float(x), float(z)) for x, z in (d.get("pts") or [])[:1500]]
            pic = self.map_pic_get(mappics.GROUND)
            if not pts or not pic:
                raise ValueError("nothing to do")
            b = sc.scene_bounds
            new = self.map_shadows() if d.get("mode") == "auto" else mappics.brush_light(*pic[:3], (b[0], b[2], b[3], b[5]), pts, num("r", .5, 60, 5), d.get("mode") == "dark")
            self._map_push_undo(True)
            size = (256, 256) if d.get("mode") == "auto" else pic[:2]
            if not self.map_pic_put(mappics.GROUND, *size, new, fmt=3 if size[0] == 256 and d.get("mode") == "auto" else 2):
                self.mp_undo.pop()
                raise ValueError("nothing to do")
            self.m3_fresh(mappics.GROUND + self.mp_id)
            return dict(self.m3_state(), fresh=self._m3_news)
        if op == "back":
            self.map_back(int(num("n", 1, 30, 1)))
            moved[:] = [m for m in moved if m[0] <= len(self.mp_undo)]
            return dict(self.m3_state(), reload=True, fresh=getattr(self, "_m3_news", {}))
        if op == "season":
            n, pics = self.map_season(str(d.get("season") or ""))
            return dict(self.m3_state(), reload=True, fresh=getattr(self, "_m3_news", {}), season=[n, pics])
        if op == "sky":
            kind, place = str(d.get("kind") or ""), [(num("x"), num("z"), None)]
            if kind == "camp fire":
                self.sky_camp(place, 2.0)                     # twice the size of the game's own small fires: seen from afar
            elif kind in sky.SPOT:
                self.sky_put(kind, place, 2.0)
            else:
                raise ValueError("nothing to do")
            return dict(self.m3_state(), reload=True, fresh=getattr(self, "_m3_news", {}))
        if op == "sign":
            import base64
            import tempfile
            ext = os.path.splitext(str(d.get("name") or ""))[1].lower()
            if ext not in (".png", ".gif", ".bmp"):
                raise ValueError(T("Check the numbers in the form."))
            raw = base64.b64decode(str(d.get("data") or ""))
            if not 0 < len(raw) < 8 << 20:
                raise ValueError(T("Check the numbers in the form."))
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                f.write(raw)
            try:
                k = maps.CELLS_PER_UNIT
                self.sign_make(f.name, int(num("x") * k), int(num("z") * k))
            finally:
                os.unlink(f.name)
            return dict(self.m3_state(), reload=True, fresh=getattr(self, "_m3_news", {}))
        if op == "air":
            kind = str(d.get("kind") or "")
            n = self.sky_fill(kind) if kind in sky.AIR else sum(self.sky_clear(k) for k in sky.AIR)
            return dict(self.m3_state(), reload=True, fresh=getattr(self, "_m3_news", {}), air=n)
        if op == "set_keep":
            self.set_keep(sel, str(d.get("name") or ""))
            return self.m3_state()
        if op == "set_drop":
            self.set_drop(int(d["set"]))
            return self.m3_state()
        if op == "set_put":
            self.set_nodes(str(d["set"]))                    # a set that is gone must not leave a step to undo
            self._map_push_undo()
            new = self.set_put(str(d["set"]), num("x"), num("y"), num("z"), num("deg", -36000, 36000))
            what = f"placed a set of {len(new)} objects"
        elif op == "paint":
            pts = [(float(x), float(y), float(z)) for x, y, z in (d.get("pts") or [])[:600]]
            if not pts:
                raise ValueError("nothing to do")
            new = [self.ground_paint(int(d["tex"]), int(d["model"]), pts, num("r", .5, 40, 4))]
            what = "painted the ground"
        elif op == "scatter":
            key, items = int(d["model"]), d.get("items") or []
            m = self.model_get(key)
            if m is None or not m.objects:
                raise ValueError(M(f"Model {key} is not in the game files or cannot be read."))
            if not 0 < len(items) <= 200:
                raise ValueError("nothing to do")
            self._map_push_undo()
            new = []
            for x, y, z, deg, scale in items:
                new.append(map3d.new_node(sc, key, m.box, *(max(-1e5, min(1e5, float(v))) for v in (x, y, z)),
                                          max(.01, min(100., float(scale)))))
                sc.rotate_y(new[-1][0], new[-1][2], float(deg) % 360)
            what = f"placed {len(new)} x model {key}"
        elif op == "add":
            key = int(d["model"])
            m = self.model_get(key)
            if m is None or not m.objects:
                raise ValueError(M(f"Model {key} is not in the game files or cannot be read."))
            self._map_push_undo()
            new = [map3d.new_node(sc, key, m.box, num("x"), num("y"), num("z"), num("scale", .01, 100, 1.0))]
            what = f"placed model {key}"
        elif op == "plant" and sel:
            spots = d.get("spots") or []
            if not 0 < len(spots) <= 200 or len(spots) * len(sel) > 6000:
                raise ValueError(T("That is too much at once."))
            self._map_push_undo()
            low = min(sel, key=lambda t: t[0].bounds[1])[0]                      # what stands on the ground
            cx, cy, cz = (low.bounds[0] + low.bounds[3]) / 2, low.pos[1], (low.bounds[2] + low.bounds[5]) / 2
            new = []
            for x, y, z, deg in spots:
                one = []
                for n, _, _ in sel:
                    c, sib, chain = sc.paste(n, sc.model_key(n), n.pos[0] + float(x) - cx, n.pos[2] + float(z) - cz)
                    sc.set_pos(c, chain, n.pos[0] + float(x) - cx, n.pos[1] + float(y) - cy, n.pos[2] + float(z) - cz)
                    one.append((c, sib, chain))
                maps.turn_group(sc, [(c, chain) for c, _, chain in one], float(deg) % 360)
                new += one
            what = f"planted {len(spots)} times {len(sel)} objects"
        elif op == "copy" and sel:
            self._map_push_undo()
            new = []
            for n, sib, chain in sel:
                c = sc.duplicate(n, sib, chain, num("dx"), num("dz"))
                new.append((c, sib, chain))
            what = f"copied {len(sel)} objects"
        elif op in ("move", "turn", "size", "adjust", "set", "delete") and sel:
            self._map_push_undo()
            new = []
            if op == "move":
                for n, _, chain in sel:
                    sc.move(n, chain, num("dx"), num("dy"), num("dz"))
            elif op == "turn":
                maps.turn_group(sc, [(n, chain) for n, _, chain in sel], num("deg", -36000, 36000))
            elif op == "size":
                for n, _, chain in sel:
                    sc.set_scale(n, chain, max(.005, min(200, n.scale * num("k", .01, 100, 1.0))))
            elif op == "adjust":                              # several quick key presses in one step
                if d.get("deg"):
                    maps.turn_group(sc, [(n, chain) for n, _, chain in sel], num("deg", -36000, 36000))
                for n, _, chain in sel:
                    if d.get("dy"):
                        sc.move(n, chain, 0, num("dy"), 0)
                    if d.get("k"):
                        sc.set_scale(n, chain, max(.005, min(200, n.scale * num("k", .01, 100, 1.0))))
            elif op == "set":
                n, _, chain = sel[0]
                if "scale" in d:
                    sc.set_scale(n, chain, num("scale", .005, 200, 1.0))
                if "deg" in d:
                    sc.rotate_y(n, chain, num("deg", -36000, 36000) - maps.heading(n))
                sc.set_pos(n, chain, num("x", default=n.pos[0]), num("y", default=n.pos[1]), num("z", default=n.pos[2]))
            else:
                for n, sib, _ in sel:
                    if n in sib:
                        sc.delete(n, sib)
                self.mp_sel, self.mp_multi = None, []
            what = {"move": "moved", "turn": "turned", "size": "resized", "set": "changed", "adjust": "changed",
                    "delete": "deleted"}[op] + f" {len(sel)} objects"
        else:
            raise ValueError("nothing to do")
        if new:
            self.mp_sel, self.mp_multi = new[0], new[1:]
        self._map_commit(what)
        self._map_obj_to_panel()
        now = self._m3_objects()
        those = {id(t[0]) for t in (new or sel)}
        rows = self.m3_faced([map3d.obj_row(i, sc, t[0]) for i, t in now.items() if id(t[0]) in those])
        gone = [i for i in d.get("ids", []) if i not in now]
        return dict(self.m3_state(), changed=rows, gone=gone, added=bool(new), fresh=getattr(self, "_m3_news", {}))

    # ------------------------------------------------------------------ opening it
    def open_map3d(self, browser: bool = True) -> str | None:
        if not self._need_map():
            return None
        if getattr(self, "m3_server", None) is None:
            self.m3_server = map3d.Server(self.m3_ask)
        url = self.m3_server.url
        if browser and not getattr(self, "_testing", False):
            self._m3_window(url)
        self.status.set(T("The 3D map opens in its own window. Changes there and here are the same map."))
        return url

    def _m3_window(self, url: str) -> None:
        """A window without tabs and address line when Edge or Chrome is there, otherwise the usual browser."""
        if sys.platform == "win32":
            for base in ("ProgramFiles(x86)", "ProgramFiles", "LocalAppData"):
                for exe in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                    path = os.path.join(os.environ.get(base, ""), exe)
                    if os.path.isfile(path):
                        try:
                            subprocess.Popen([path, f"--app={url}", "--window-size=1400,900"])
                            return
                        except OSError:
                            pass
        webbrowser.open(url)
