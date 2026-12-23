"""Water for the maps: ponds that dig themselves into the ground, and waterfalls. App inherits WaterMixin."""
from __future__ import annotations

import math
import sys
import tkinter as tk

from . import maps, modelmake, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
# pictures the waters of the game wear: (texture, how it moves - the numbers its own water has)
SEA, FALL = 134, 123
STILL = [-1, -1, -1, 65535, 770, 771, 0]
FLOWS = [-1, 14, -1, 65535, 770, 771, 0]                     # 14 is what both waterfalls of the game have here
LOOKS = {"clear, like the sea": (SEA, (255, 255, 255)), "deep blue": (SEA, (50, 120, 255)), "green swamp": (SEA, (120, 200, 110)), "lava red": (SEA, (255, 90, 30)), "violet magic": (SEA, (200, 110, 255))}
WAYS = ("to the front", "to the right", "to the back", "to the left")


def pond_mesh(w: float, d: float, round_: bool, tile: float = 10.0) -> modelmake.Mesh:
    """A flat piece of water around 0, 0; the picture lies on it once every `tile` units."""
    mesh, n = modelmake.Mesh(), 28
    mesh.materials["water"] = {"color": (90, 150, 230)}
    if round_:                                               # a shore is no compass circle
        rim = [(math.cos(a) * w / 2 * k, math.sin(a) * d / 2 * k) for i in range(n) for a in [2 * math.pi * i / n] for k in [1 + .05 * math.sin(3 * a + 1) + .03 * math.sin(5 * a)]]
    else:
        rim = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    c = lambda x, z: ((x, 0.0, z), (x / tile, z / tile), (0.0, 1.0, 0.0))  # noqa: E731
    for i, a in enumerate(rim):
        b = rim[(i + 1) % len(rim)]
        mesh.tris.append(("water", (c(0.0, 0.0), c(*b), c(*a))))
    return mesh


def fall_mesh(w: float, h: float, tile: float = 8.0) -> modelmake.Mesh:
    """Water that comes over an edge, falls h down towards +z and runs out below. The edge is at 0, h, 0."""
    mesh = modelmake.Mesh()
    mesh.materials["water"] = {"color": (190, 220, 240)}
    line = [(-3.0, h), (-1.0, h), (0.0, h - .15), (.8, h - .6), (1.3, h - 1.4)]
    steps = max(2, int((h - 1.6) / 2))
    line += [(1.3 + .35 * i / steps, (h - 1.4) * (1 - i / steps) + .35 * i / steps) for i in range(1, steps + 1)]
    line += [(2.6, .12), (4.2, .05)]
    line = [p for i, p in enumerate(line) if not i or p[1] <= line[i - 1][1] + 1e-6]
    at, rows = 0.0, []
    for i, (z, y) in enumerate(line):
        at += math.dist(line[i - 1], (z, y)) if i else 0
        wide = w / 2 * (1 + (.12 if i >= len(line) - 2 else 0))
        rows.append([((x, y, z), (u * w / tile, at / tile), None) for x, u in ((-wide, 0.0), (0.0, .5), (wide, 1.0))])
    for a, b in zip(rows, rows[1:]):
        for i in (0, 1):
            mesh.tris += [("water", (a[i], b[i], b[i + 1])), ("water", (a[i], b[i + 1], a[i + 1]))]
    return mesh


class WaterMixin:
    WATER_TOOLS = [("Water and waterfalls…", "open_water")]

    def _water_put(self, mesh, texture: int, color, see: int, moves: list, x: float, y: float, z: float, words: str, turn: float = 0.0) -> int:
        """The mesh as a new model and one object of it on the open map (the step for Undo is already there)."""
        free = self._free_ids(self._model_files()[0], self.geometry_file)
        if not free:
            raise ValueError(T("There are no free model numbers."))
        key = free[0]
        img = self.model_texture(texture) if see >= 255 else None
        soft = see < 255 or bool(img and img[0] and min(img[2][3::4]) < 215)
        data = modelmake.build(mesh, {"water": texture}, soft)
        self.big_put(self.geometry_file(key), {key: data}, f"{words}: model {key}")
        box = self.model_get(key).box
        r = math.dist(box[:3], box[3:]) / 2
        n = maps.Node(3, geom=[0, bytes((color[2], color[1], color[0], max(1, min(255, see)))), *box, *[(box[i] + box[i + 3]) / 2 for i in range(3)], r, 0.0, 0.0, 0.0, 0, 0, 0, 32767],
                      extra2=[1.0, 0], extra3=list(moves))
        sc = self.mp_scene
        node, sib, chain = sc.paste(n, key, x, z)
        sc.set_pos(node, chain, x, y, z)
        if turn:
            sc.rotate_y(node, chain, turn)
        sc.changed = True
        self.mp_sel, self.mp_multi = (node, sib, chain), []
        return key

    def _water_picture(self, look: str) -> int:
        """The texture of a kind of water; coloured ones are made from the sea of the game, once."""
        tex, tint = LOOKS[look]
        if tint == (255, 255, 255) or not (pic := self.model_texture(tex)):
            return tex
        book = self._json("own_ground.json").setdefault("water|" + self._ground_id(), {})
        have = book.get(look)
        if have is not None and self.model_texture(have):
            return have
        free = self._free_ids(self._model_files()[1], self.texture_file)
        if not free:
            return tex
        w, h, px = pic[:3]
        out = bytearray(px)
        for i in range(3):                                   # bright lines stay bright, the rest takes the colour
            row = bytes(min(255, v * tint[i] // 255 + max(0, v - 200) * 2) for v in range(256))
            out[i::4] = px[i::4].translate(row)
        out[3::4] = px[3::4].translate(bytes(max(v, 215) for v in range(256)))
        old = self.map_texture(tex)                          # the coloured copy keeps the header of the sea it is made from
        data = zlibnos.encode_image(7, old, w, h, bytes(out)) if old and len(old) > 8 else modelmake.texture_data(w, h, bytes(out))
        self.big_put(self.texture_file(free[0]), {free[0]: data}, f"water picture {free[0]}")
        book[look] = free[0]
        self._json_save("own_ground.json")
        return free[0]

    def _water_light(self) -> tuple[int, int, int]:
        """The colour for water on the open map: the game draws water without the light of the map, so on a map with a dark
        light (night, cave) it would glow. Seen in the game on the first test."""
        sc = self.mp_scene
        try:
            return tuple(max(40, min(255, round(a + d * .85))) for a, d in zip(sc.ambient[:3], sc.diffuse[:3]))
        except Exception:  # noqa: BLE001
            return 255, 255, 255

    def _ground_at(self, x: float, z: float) -> float | None:
        s = self.ground_surface(False)
        got = s.under(x, 1e9, z) if s else None
        return got[0] if got else None

    def water_pond(self, cx: int, cy: int, w: int, d: int, round_: bool = True, look: str = "clear, like the sea", see: int = 75, deep: float = 1.2, block: bool = True) -> dict:
        """A pond in the middle of cells cx, cy, w x d cells large. see: how strong the water is, in percent. -> {model, level, blocked}"""
        k = maps.CELLS_PER_UNIT
        x, z, wu, du = cx / k, cy / k, w / k, d / k
        inside = lambda px, pz, m=1.0: ((px - x) / (wu / 2 * m)) ** 2 + ((pz - z) / (du / 2 * m)) ** 2 <= 1 if round_ else abs(px - x) <= wu / 2 * m and abs(pz - z) <= du / 2 * m  # noqa: E731
        rim = [h for i in range(24) for a in [math.pi * i / 12] if (h := self._ground_at(x + math.cos(a) * wu / 2 * 1.05, z + math.sin(a) * du / 2 * 1.05)) is not None]
        if not rim:
            raise ValueError(T("There is no ground at that place."))
        level = min(rim) - .15
        self._map_push_undo()
        dug = False
        if deep > 0:
            r = max(1.5, min(wu, du) / 3.2)
            step = r * .7
            spots = [(x + i * step, z + j * step) for i in range(-60, 61) for j in range(-60, 61) if inside(x + i * step, z + j * step, max(.2, 1 - r * .9 / (min(wu, du) / 2)))] or [(x, z)]
            self._ground_stroke = (self.mp_id, len(self.mp_undo))
            for _ in range(14):
                h = self._ground_at(x, z)
                if h is None or h <= level - deep:
                    break
                try:
                    if self.ground_shape_any("down", spots, r, True) == 0:
                        break
                    dug = True
                except ValueError:                           # a ground that cannot be shaped: the water lies on it
                    break
        self._ground_stroke = None
        if not dug:
            level = max(rim) + .05
        tile = max(3.0, min(10.0, min(wu, du) * .6))        # a small pond shows the waves about twice, not one stretched piece of them
        key = self._water_put(pond_mesh(wu * 1.12, du * 1.12, round_, tile), self._water_picture(look), self._water_light(), round(see * 2.55), STILL, x, level, z, "pond")
        n = 0
        if block and self.mp_cells:
            c = self.mp_cells
            for yy in range(max(0, int(cy - d)), min(c.h, int(cy + d) + 1)):
                for xx in range(max(0, int(cx - w)), min(c.w, int(cx + w) + 1)):
                    if inside((xx + .5) / k, (yy + .5) / k) and not c.cells[yy * c.w + xx] & 1:
                        c.cells[yy * c.w + xx] |= 1
                        n += 1
            if n:
                self._map_commit_cells()
        self._map_commit("made a pond")
        return {"model": key, "level": level, "blocked": n, "dug": dug}

    def water_fall(self, cx: int, cy: int, w: float, h: float, way: int = 0, see: int = 90) -> dict:
        """A waterfall whose foot stands at cells cx, cy; w cells wide, h units high; it runs towards WAYS[way]."""
        k = maps.CELLS_PER_UNIT
        x, z = cx / k, cy / k
        y = self._ground_at(x, z)
        if y is None:
            raise ValueError(T("There is no ground at that place."))
        self._map_push_undo()
        key = self._water_put(fall_mesh(w / k, h), FALL, self._water_light(), round(see * 2.55), FLOWS, x, y + .05, z, "waterfall", (0, 90, 180, 270)[way % 4])
        self._map_commit("made a waterfall")
        return {"model": key, "foot": y}

    def open_water(self):
        if not self._need_map(True):
            return None
        kinds = [T("pond"), T("waterfall")]
        looks, ways = {T(k): k for k in LOOKS}, [T(w) for w in WAYS]
        c = self.mp_cells
        win = self._form("Water and waterfalls", "A pond digs itself into the ground, gets the water picture of the game and blocks the cells under it. A waterfall stands with its foot on the ground "
                         "and moves like those of the game. Undo takes all of it back at once.",
                         (("what", "What", kinds[0], kinds), ("x", "Middle, x (cell)", c.w // 2, None), ("y", "Middle, y (cell)", c.h // 2, None), ("w", "Width in cells", 16, None),
                          ("d", "Depth in cells (pond)", 12, None), ("round", "Round shore (pond)", True, bool), ("look", "Colour (pond)", list(looks)[0], list(looks)), ("see", "How strong the water is, in %", 75, None),
                          ("deep", "How deep the ground goes down (0 = not)", 1.2, None), ("h", "Height (waterfall)", 8, None), ("way", "The water runs (waterfall)", ways[0], ways)), "760x620")
        need = [t for t in (SEA, FALL) if self.model_texture(t) is None]
        if need:
            win.out.configure(text=T("The water pictures of the game are not in this folder; the water will be of one colour."), fg=G.RED)
        cv = tk.Canvas(win.box, bg=G.FIELD, highlightthickness=0, width=self.z(190), height=self.z(120))
        cv.pack()

        def show(*_):
            cv.delete("all")
            pic = self.model_texture(FALL if win.v["what"].get() == kinds[1] else LOOKS[looks[win.v["look"].get()]][0])
            if pic:
                w, h = 120, 120
                px = bytearray(zlibnos.resize(*pic[:3], w, h))
                tint = (255, 255, 255) if win.v["what"].get() == kinds[1] else LOOKS[looks[win.v["look"].get()]][1]
                for i in range(3):
                    px[i::4] = bytes(v * tint[i] // 255 for v in px[i::4])
                px[3::4] = b"\xff" * (w * h)
                cv.pic = self.photo(w, h, bytes(px), 120)
                cv.create_image(self.z(95), self.z(60), image=cv.pic)

        def go():
            nums = [self._num(win, key) for key in ("x", "y", "w", "d", "see")]
            deep, h = self._num(win, "deep", whole=False), self._num(win, "h", whole=False)
            if None in nums or deep is None or h is None:
                return None
            x, y, w, d, see = nums
            if not (0 <= x < c.w and 0 <= y < c.h and 2 <= w <= 200 and 2 <= d <= 200 and 1 <= see <= 100 and 1.5 <= h <= 60 and 0 <= deep <= 10):
                win.out.configure(text=T("Check the numbers in the form."), fg=G.RED)
                return None
            try:
                if win.v["what"].get() == kinds[0]:
                    res = self.water_pond(x, y, w, d, win.v["round"].get(), looks[win.v["look"].get()], see, deep)
                    win.out.configure(text=M(f"The pond is there; {res['blocked']} cells under it are blocked now. Look at it in 3D, then press Save."), fg=G.GREEN)
                else:
                    res = self.water_fall(x, y, w, h, ways.index(win.v["way"].get()), see)
                    win.out.configure(text=T("The waterfall is there. Move and turn it in the 3D map, then press Save."), fg=G.GREEN)
            except ValueError as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            return res
        for key in ("what", "look"):
            win.v[key].trace_add("write", show)
        self.button(win.bar, "Make it", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        show()
        win.go, win.kinds, win.ways = go, kinds, ways
        return win
