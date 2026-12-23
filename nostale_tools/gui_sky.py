"""Things that stay in the game: snow and sparkles in the air, fire, smoke and lights, signs with an own picture. App inherits SkyMixin.

Nothing is invented: every such thing is a copy of one the game has on its own maps (found by its model and the way it moves),
so it looks and moves as there."""
from __future__ import annotations

import os
import random
import sys
import tkinter as tk
from tkinter import colorchooser

from . import animfile, gif, maps, modelmake, models, pictools, sky, zlibnos
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
AIR, SPOT, CAMP, SIGN_STILL, WAYS, fits, sign_mesh = sky.AIR, sky.SPOT, sky.CAMP, sky.SIGN_STILL, sky.WAYS, sky.fits, sky.sign_mesh


class SkyMixin:
    SKY_TOOLS = [("Snow, sparkles, fire and lights on this map…", "open_sky"), ("Sign or screen with your picture (also a moving GIF)…", "open_sign")]

    def sky_samples(self, kind: str) -> list:
        """Up to 60 such things of the game as (node bytes, model, height over the ground there), and how many stand on one unit of ground."""
        book = self.__dict__.setdefault("_sky_samples", {})
        key = (kind, self.game_path)
        if key in book:
            return book[key]
        spec = {**AIR, **SPOT}[kind]
        order = [spec[2]] + [m for m in sorted(self.mp_entries_stu) if m != spec[2]]
        out, per = [], 0.0
        for m in order:
            if m not in self.mp_entries_stu:
                continue
            try:
                sc = maps.Scene(self.mp_entries_stu[m].data())
            except Exception:  # noqa: BLE001
                continue
            got = [n for n, _, _ in sc.objects() if fits(sc, n, spec) and all(v == v for v in n.pos)]
            if got and all(self.model_get(sc.model_key(n)) is not None for n in got[:3]):
                floor = sorted(n.bounds[1] for n, _, _ in sc.objects() if n.kind == 1) or [0.0]
                low = floor[len(floor) // 2]                  # where things stand on that map
                box = sc.scene_bounds                         # the built ground of that map
                per = len(got) / max(400.0, (box[3] - box[0]) * (box[5] - box[2]))
                step = max(1, len(got) // 60)
                out = [(maps.node_bytes(n), sc.model_key(n), max(0.0, n.pos[1] - low)) for n in got[::step][:60]]
                break
        book[key] = (out, per)
        return book[key]

    def sky_count(self, kind: str) -> int:
        sc, spec = self.mp_scene, {**AIR, **SPOT}[kind]
        return sum(1 for n, _, _ in sc.objects() if fits(sc, n, spec))

    def sky_fill(self, kind: str, percent: int = 100) -> int:
        """Snow (or sparkles, bubbles) over the whole open map, as thick as the game has it x percent. -> how many"""
        samples, per = self.sky_samples(kind)
        if not samples:
            raise ValueError(T("The game files have no map with this; it cannot be copied from there."))
        k, c = maps.CELLS_PER_UNIT, self.mp_cells
        if c:
            x0, z0, x1, z1 = -12.0, -12.0, c.w / k + 12, c.h / k + 12
        else:
            b = self.mp_scene.scene_bounds
            x0, z0, x1, z1 = b[0], b[2], b[3], b[5]
        n = min(6000, round((x1 - x0) * (z1 - z0) * per * sky.THIN.get(kind, 1) * percent / 100))
        if n < 1:
            raise ValueError(T("Check the numbers in the form."))
        rnd, sc = random.Random(f"{self.mp_id} {kind} {self.sky_count(kind)}"), self.mp_scene   # more of it falls elsewhere
        surface = self.ground_surface(False)
        cache = {}
        self._map_push_undo()
        for _ in range(n):
            data, key, up = rnd.choice(samples)
            if data not in cache:
                cache[data] = maps.node_from(data)
            x, z = rnd.uniform(x0, x1), rnd.uniform(z0, z1)
            under = surface.under(x, 1e9, z) if surface else None
            node, _sib, chain = sc.paste(cache[data], key, x, z)
            sc.set_pos(node, chain, x, (under[0] if under else 0.0) + up, z)
        sc.changed = True
        self._map_commit(f"{kind}: {n}")
        return n

    def sky_clear(self, kind: str) -> int:
        sc, spec = self.mp_scene, {**AIR, **SPOT}[kind]
        gone = [(n, sib) for n, sib, _ in sc.objects() if fits(sc, n, spec)]
        if not gone:
            return 0
        self._map_push_undo()
        for n, sib in gone:
            if n in sib:
                sc.delete(n, sib)
        self.mp_sel, self.mp_multi = None, []
        self._map_commit(f"{kind} taken away: {len(gone)}")
        return len(gone)

    def sky_put(self, kind: str, places: list[tuple[float, float, float | None]], size: float = 1.0, color=None, lift: float = 0.0, undo: bool = True) -> int:
        """Fire, smoke or a light at places (x, z, height or None = on the ground), in units of the map."""
        samples, _ = self.sky_samples(kind)
        if not samples:
            raise ValueError(T("The game files have no map with this; it cannot be copied from there."))
        sc, surface = self.mp_scene, self.ground_surface(False)
        node0, key = maps.node_from(samples[0][0]), samples[0][1]
        flat, plain, half = kind == "light on the ground", kind in ("fire", "blue fire", "smoke"), None
        if node0.extra3[6]:
            axes = models.picture_axes(self.model_get(key))
            if axes:
                v = axes[1]
                ln = sum(c * c for c in v) ** .5 or 1.0
                box = self.model_get(key).box
                half = sum(abs(v[i] / ln) * (box[i + 3] - box[i]) for i in range(3)) / 2
        if undo:
            self._map_push_undo()
        for x, z, y in places:
            if y is None:
                under = surface.under(x, 1e9, z) if surface else None
                y = under[0] if under else 0.0
            node, _sib, chain = sc.paste(node0, key, x, z)
            if size != 1.0:
                sc.set_scale(node, chain, node.scale * size)
            if half is not None:                             # it looks at the camera: its middle is where it stands
                sc.set_pos(node, chain, x, y + lift + half * node.scale, z)
            else:
                sc.set_pos(node, chain, x, node.pos[1], z)
                sc.set_pos(node, chain, x, node.pos[1] + (y + lift + (.06 if flat else 0)) - node.bounds[1], z)
            if color or plain:
                sc.set_color(node, (*(color or (255, 255, 255)), node.color[3]))
        sc.changed = True
        if undo:
            self._map_commit(f"{kind}: {len(places)}")
        return len(places)

    def sky_camp(self, places, size: float = 1.0) -> int:
        """A fire with its light on the ground and smoke over it."""
        self._map_push_undo()
        self.sky_put("light on the ground", places, size * 3, (255, 190, 110), undo=False)
        self.sky_put("fire", places, size, undo=False)
        try:
            self.sky_put("smoke", places, size * 1.5, lift=1.3 * size, undo=False)
        except ValueError:
            pass
        self._map_commit(f"camp fire: {len(places)}")
        return len(places)

    def open_sky(self):
        if not self._need_map():
            return None
        c = self.mp_cells
        air, spot = {T(k): k for k in AIR}, {T(k): k for k in (*SPOT, "camp fire")}
        win = self._form("Snow, sparkles, fire and lights", "All of this is copied from the maps of the game itself, so it looks and moves as there - and it stays: players see it in the game. "
                         "Undo takes each step back at once.",
                         (("air", "In the air", list(air)[0], list(air)), ("thick", "How thick, in % of the game's own", 100, None),
                          ("spot", "At a place", list(spot)[-1], list(spot)), ("picked", "At the picked things of the map", False, bool),
                          ("x", "or at cell x", (c.w // 2) if c else 0, None), ("y", "cell y", (c.h // 2) if c else 0, None),
                          ("size", "Size in %", 100, None), ("lift", "Higher by (units)", 0, None)), "860x640")
        st = {"color": None}
        sw = tk.Label(win.box, text=T("Colour of the light (click)"), bg=G.FIELD, fg=G.DIM, font=(G.UI, 9), cursor="hand2", padx=10, pady=4)
        sw.pack(anchor="w", pady=6)

        def pick(_e=None):
            got = colorchooser.askcolor(parent=win)[0]
            if got:
                st["color"] = tuple(int(v) for v in got)
                sw.configure(bg="#%02x%02x%02x" % st["color"], fg="#000000")
        sw.bind("<Button-1>", pick)

        def say(text, ok=True):
            win.out.configure(text=text, fg=G.GREEN if ok else G.RED)

        def have():
            kind = air[win.v["air"].get()]
            win.hint_now.configure(text=M(f"On this map now: {self.sky_count(kind)}"))

        def fall():
            thick = self._num(win, "thick")
            if thick is None or not 5 <= thick <= 400:
                say(T("Check the numbers in the form."), False)
                return 0
            try:
                n = self.sky_fill(air[win.v["air"].get()], thick)
            except ValueError as e:
                say(str(e), False)
                return 0
            say(M(f"{n} pieces are on the map now. Look at it in 3D, then press Save."))
            have()
            return n

        def clear():
            n = self.sky_clear(air[win.v["air"].get()])
            say(M(f"{n} pieces taken away.") if n else T("There is none of it on this map."), bool(n))
            have()
            return n

        def put():
            size, lift = self._num(win, "size"), self._num(win, "lift", whole=False)
            if size is None or lift is None or not 10 <= size <= 1000:
                say(T("Check the numbers in the form."), False)
                return 0
            if win.v["picked"].get():
                places = [(t[0].pos[0], t[0].pos[2], t[0].bounds[1]) for t in self.map_selected()]
                if not places:
                    say(T("Pick things on the map first."), False)
                    return 0
            else:
                x, y = self._num(win, "x"), self._num(win, "y")
                if x is None or y is None:
                    return 0
                k = maps.CELLS_PER_UNIT
                places = [((x + .5) / k, (y + .5) / k, None)]
            kind = spot[win.v["spot"].get()]
            try:
                if kind == "camp fire":
                    n = self.sky_camp(places, size / 100)
                else:
                    n = self.sky_put(kind, places, size / 100, st["color"] if "light" in kind or "glow" in kind else None, lift)
            except ValueError as e:
                say(str(e), False)
                return 0
            say(M(f"Done at {n} places. Look at it in 3D, then press Save."))
            return n
        win.hint_now = tk.Label(win.box, bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        win.hint_now.pack(anchor="w")
        win.v["air"].trace_add("write", lambda *_: have())
        self.button(win.bar, "Let it fall on the whole map", fall, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Take it away from this map", clear, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Put it at the place", put, None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        have()
        win.fall, win.clear, win.put, win.air, win.spot, win.st = fall, clear, put, air, spot, st
        return win

    # ------------------------------------------------------------------ signs
    def sign_frames(self, path: str, most: int = 12) -> list[tuple[int, int, bytes]]:
        """The pictures of a file: one of a PNG or BMP, up to `most` of a GIF, all of one size that the game takes."""
        with open(path, "rb") as f:
            data = f.read()
        if data[:3] == b"GIF":
            w, h, all_ = gif.decode(data)
            step = max(1, -(-len(all_) // most))
            frames = [(w, h, bytes(px)) for px in all_[::step]]
        elif data[:2] == b"BM":
            from . import splash
            dec = splash.bmp_rgba(data)
            if not dec:
                raise ValueError(T("This BMP cannot be read - save it as PNG."))
            frames = [dec]
        else:
            frames = [zlibnos.read_png(data)]
        if not frames or not frames[0][0]:
            raise ValueError(T("There is no picture in this file."))
        side = 256 if len(frames) == 1 else 128                # many pictures: smaller ones, the archive grows by each
        out = []
        for w, h, px in frames:
            k = min(1.0, side / max(w, h))
            if k < 1:
                w, h, px = pictools.smooth(w, h, px, max(4, round(w * k)), max(4, round(h * k)))
            out.append(modelmake.fitting(w, h, bytes(px)))
        return out

    def sign_make(self, path: str, cx: int, cy: int, width: float = 4.0, post: float = 2.0, way: int = 0, seconds: float = 0.0) -> dict:
        """A board with the picture of the file at cells cx, cy. -> {model, textures, moves}"""
        with open(path, "rb") as f:
            head = f.read(24)
        frames = self.sign_frames(path)
        if head[:3] == b"GIF":
            w0, h0 = int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
        elif head[:2] == b"BM":
            w0, h0 = frames[0][:2]
        else:
            w0, h0 = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        height = width * h0 / max(1, w0)
        free = self._free_ids(self._model_files()[1], self.texture_file, len(frames))
        if len(free) < len(frames):
            raise ValueError(T("There are no free picture numbers."))
        k = maps.CELLS_PER_UNIT
        x, z = (cx + .5) / k, (cy + .5) / k
        y = self._ground_at(x, z)
        if y is None:
            raise ValueError(T("There is no ground at that place."))
        self._map_push_undo()
        for no, (w, h, px) in zip(free, frames):
            self.big_put(self.texture_file(no), {no: modelmake.texture_data(w, h, px)}, f"sign picture {no}")
        moves = list(SIGN_STILL)
        if len(frames) > 1:
            moves[2] = self.anim_new(animfile.pictures(free, seconds or len(frames) * .12))
        if post > .3:                                        # legs, so that the board does not hang in the air (seen in the game)
            wood = self._free_ids(self._model_files()[1], self.texture_file, len(frames) + 1)
            wood = [t for t in wood if t not in free][:1]
            if wood:
                px = b"".join(bytes((104 + (i * 7 + i // 8 * 3) % 5 * 6, 74 + (i * 7) % 5 * 4, 46 + (i * 3) % 4 * 3, 255)) for i in range(64))
                self.big_put(self.texture_file(wood[0]), {wood[0]: modelmake.texture_data(8, 8, px)}, f"sign legs {wood[0]}")
                self._water_put(sky.post_mesh(width, post), wood[0], self._water_light(), 255, list(SIGN_STILL), x, y, z, "sign legs", (0, 90, 180, 270)[way % 4])
        key = self._water_put(sign_mesh(width, height, post), free[0], (255, 255, 255), 255, moves, x, y, z, "sign", (0, 90, 180, 270)[way % 4])
        self._map_commit("put a sign up")
        return {"model": key, "textures": free, "moves": moves[2], "height": height}

    def open_sign(self):
        if not self._need_map(True):
            return None
        c, ways = self.mp_cells, [T(w) for w in WAYS]
        win = self._form("Sign or screen with your picture", "A board with your own picture on the open map: a logo of your server, a notice, an arrow. A GIF moves in the game (up to 12 of its pictures are taken). "
                         "See-through parts of a PNG stay see-through. The sign is drawn without the light of the map, so it is bright at night as well.",
                         (("file", "Picture (PNG, BMP or GIF)", "", None), ("x", "Cell x", c.w // 2, None), ("y", "Cell y", c.h // 2, None), ("w", "Width in units (2 cells each)", 4, None),
                          ("post", "Lower edge above the ground", 2, None), ("way", "It looks", ways[0], ways), ("sec", "One round of a GIF in seconds (0 = as it comes)", 0, None)), "780x560")

        def choose():
            path = G.filedialog.askopenfilename(title=T("Picture for the sign"), filetypes=[("Pictures", "*.png *.bmp *.gif"), ("All files", "*.*")], parent=win)
            if path:
                win.v["file"].set(path)

        def go():
            nums = [self._num(win, key, whole=False) for key in ("x", "y", "w", "post", "sec")]
            path = win.v["file"].get().strip()
            if None in nums:
                return None
            x, y, w, post, sec = nums
            if not os.path.isfile(path):
                win.out.configure(text=T("Choose a picture first."), fg=G.RED)
                return None
            if not (0 <= x < c.w and 0 <= y < c.h and .3 <= w <= 60 and 0 <= post <= 40 and 0 <= sec <= 120):
                win.out.configure(text=T("Check the numbers in the form."), fg=G.RED)
                return None
            try:
                res = self.sign_make(path, int(x), int(y), w, post, ways.index(win.v["way"].get()), sec)
            except (ValueError, OSError, IndexError) as e:
                win.out.configure(text=T("The picture could not be used:") + " " + str(e), fg=G.RED)
                return None
            win.out.configure(text=M(f"The sign stands, with {len(res['textures'])} pictures. Move and turn it in the 3D map, then press Save."), fg=G.GREEN)
            return res
        self.button(win.bar, "Put the sign up", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Choose a picture…", choose, "image", "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.go = go
        return win
