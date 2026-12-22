"""3D models of the maps in the GUI: turn a model with the mouse, catalogue of all models, where a model is
used, OBJ export of one model or a whole map.

Kept apart from gui.py only to keep that file readable; App inherits ModelMixin.
"""
from __future__ import annotations

import base64
import math
import os
import re
import struct
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, map3d, maps, models, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
SHAPES = ("all", "flat", "small", "tall", "large")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ModelMixin:
    # ------------------------------------------------------------------ reading
    def _model_files(self) -> tuple[list[str], list[str]]:
        folder = self.game_path
        names = os.listdir(folder) if os.path.isdir(folder) else []
        geo = sorted(f for f in names if re.match(r"NStgData[0-9A-F]+\.NOS$", f, re.I))
        tex = sorted(f for f in names if re.match(r"NStpData[0-9A-F]+\.NOS$", f, re.I))
        return geo, tex

    def _lookup(self):
        look = getattr(self, "_model_lookup", None) or zlibnos.Lookup()
        self._model_lookup = look
        return look

    def model_file(self, key: int, textures: bool = False) -> str | None:
        """Name of the archive that holds a model (or a texture)."""
        files = self._model_files()[1 if textures else 0]
        want = files[key % len(files)] if len(files) in (4, 32) else None
        for name in ([want] if want else []) + [f for f in files if f != want]:
            if self.big_entry(name, key) is not None:
                return name
        return None

    def model_get(self, key: int):
        cache = self.__dict__.setdefault("_models", {})
        if key not in cache:
            name = self.model_file(key)
            data = self.big_entry(name, key) if name else None
            try:
                cache[key] = models.Model(data) if data else None
            except Exception:  # noqa: BLE001
                cache[key] = None
            if len(cache) > 3000:
                cache.pop(next(iter(cache)))
        return cache[key]

    def model_texture(self, key: int):
        cache, asked = self.__dict__.setdefault("_model_tex", {}), key
        if asked not in cache:
            name = self.model_file(key, True)
            if name is None and key > 0xFFFFFF:              # a few models keep flags in the top byte
                name, key = self.model_file(key & 0xFFFFFF, True), key & 0xFFFFFF
            data = self.big_entry(name, key) if name else None
            try:
                cache[asked] = zlibnos.image(7, data) if data else None
            except Exception:  # noqa: BLE001
                cache[asked] = None
            if len(cache) > 400:
                cache.pop(next(iter(cache)))
        return cache[asked]

    def model_color(self, tex: int):
        cache = self.__dict__.setdefault("_model_col", {})
        if tex not in cache:
            img = self.model_texture(tex) if tex >= 0 else None
            cache[tex] = models.average_color(img) if img else None
        return cache[tex]

    def model_ids(self) -> list[int]:
        if getattr(self, "_model_ids", None) is None:
            folder, look, out = self.game_path, self._lookup(), []
            for name in self._model_files()[0]:
                path = os.path.abspath(os.path.join(folder, name))
                try:
                    out += [e.id for e in self.cache[path][1]] if path in self.cache else list(look.table(path))
                except (OSError, ValueError):
                    pass
            self._model_ids = sorted(out)
        return self._model_ids

    def model_thumb(self, key: int, size: int = 96):
        """PhotoImage of a model seen from the front-left, or None."""
        cache = self.__dict__.setdefault("_model_thumbs", {})
        if (key, size) not in cache:
            m = self.model_get(key)
            if m is None or not m.objects:
                cache[(key, size)] = None
            else:
                w, h, px = models.render(m, 0.6, 0.5, size, self.model_texture)
                cache[(key, size)] = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, px)).decode())
            if len(cache) > 600:
                cache.pop(next(iter(cache)))
        return cache[(key, size)]

    # ------------------------------------------------------------------ 22: where a model is used
    def model_usage(self, key: int) -> list[tuple[int, int]]:
        """(map, how many objects) for every map that uses a model. Needs Load maps."""
        index = getattr(self, "_model_use", None)
        if index is None:
            index = {}
            for mid, e in self.mp_entries_stu.items():
                try:
                    sc = maps.Scene(e.data())
                except Exception:  # noqa: BLE001
                    continue
                for n, _, _ in sc.objects():
                    k = sc.model_key(n)
                    index.setdefault(k, {})
                    index[k][mid] = index[k].get(mid, 0) + 1
            self._model_use = index
        return sorted(index.get(key, {}).items())

    def model_keys_of_maps(self) -> dict[int, list[int]]:
        """Fast: model -> maps, read from the key list at the start of each scene (no object counts)."""
        out: dict[int, list[int]] = {}
        for mid, e in self.mp_entries_stu.items():
            d = e.data()
            n = struct.unpack_from("<H", d, maps.HEADER)[0]
            for k in struct.unpack_from(f"<{n}i", d, maps.HEADER + 2):
                out.setdefault(k, []).append(mid)
        return out

    # ------------------------------------------------------------------ 16, 17, 19: one model
    def open_model(self, key: int):
        m = self.model_get(key)
        if m is None or not m.objects:
            messagebox.showinfo("3D model", f"Model {key} is not in the game files or cannot be read.")
            return None
        win = self.tool_window("3D model", "720x640")
        win.key, win.yaw, win.pitch, win.model = key, 0.6, 0.5, m
        tris = sum(len(g) for g in m.groups) // 3
        tk.Label(win, text=T("3D model") + f"  ·  {key}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        x0, y0, z0, x1, y1, z1 = m.box
        tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 9), justify="left",
                 text=M(f"{tris} triangles") + f"   ·   {x1 - x0:.1f} × {y1 - y0:.1f} × {z1 - z0:.1f}   ·   "
                 + T("textures") + ": " + (", ".join(str(t) for t in sorted(m.textures())) or "-") + "\n"
                 + T("Drag with the mouse to turn the model. When you let go it is drawn with its textures.")
                 ).pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        size = 460
        cv = tk.Canvas(win, width=size, height=size, bg=G.FIELD, highlightthickness=0)
        cv.pack(padx=16, pady=8)

        def quick():
            cv.delete("all")
            for _, pts, col in models.outline(m, win.yaw, win.pitch, size, self.model_color)[-6000:]:
                cv.create_polygon(pts, fill=col, outline="")

        def full():
            w, h, px = models.render(m, win.yaw, win.pitch, size // 2, self.model_texture)
            win.picture = (w, h, px)
            win.photo = tk.PhotoImage(data=base64.b64encode(zlibnos.png(w, h, px)).decode()).zoom(2)
            cv.delete("all")
            cv.create_image(0, 0, anchor="nw", image=win.photo)

        def down(e):
            win.drag = (e.x, e.y)

        def move(e):
            x, y = win.drag
            win.yaw += (e.x - x) * 0.012
            win.pitch = max(-1.5, min(1.5, win.pitch + (e.y - y) * 0.012))
            win.drag = (e.x, e.y)
            quick()

        def save_png(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"model_{key}.png",
                                                        filetypes=[("PNG", "*.png")])
            if path:
                w, h, px = models.render(m, win.yaw, win.pitch, 512, self.model_texture)
                with open(path, "wb") as f:
                    f.write(zlibnos.png(w, h, px))
                self.status.set(f"Saved {os.path.basename(path)}")
            return path

        def save_obj(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".obj", initialfile=f"model_{key}.obj",
                                                        filetypes=[("Wavefront OBJ", "*.obj")])
            if not path:
                return None
            res = models.write_obj(path, [(f"model_{key}", m, None)], self.model_texture, zlibnos.png)
            self.status.set(f"Saved {os.path.basename(path)}: {res['triangles']} triangles, {res['textures']} textures")
            return res

        def usage():
            if not self.mp_entries_stu:
                messagebox.showinfo("3D model", "Press Load maps on the Maps page first.", parent=win)
                return None
            use = self.model_usage(key)
            text = ", ".join(f"{mid} ({n}×)" for mid, n in use[:60]) or T("no map uses this model")
            messagebox.showinfo("3D model", M(f"Model {key} is on {len(use)} maps:") + "\n\n" + text, parent=win)
            return use

        def texture():
            tex = sorted(m.textures())
            if not tex:
                return None
            name = self.model_file(tex[0], True)
            if not name:
                self.status.set("The texture file of this model is not in the game folder.")
                return None
            self._ga_want = str(tex[0])
            self.show("gallery")
            self.gallery_open(os.path.join(self.game_path, name))
            self.lift()
            return tex[0]
        cv.bind("<ButtonPress-1>", down)
        cv.bind("<B1-Motion>", move)
        cv.bind("<ButtonRelease-1>", lambda e: full())
        self.button(bar, "Export OBJ…", save_obj, "export", "Accent.TButton").pack(side="right")
        self.button(bar, "Save PNG…", save_png, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Pictures on the model…", lambda: self.open_model_pictures(key, win), None, "Small.TButton").pack(
            side="right")
        self.button(bar, "Change it…", lambda: self.open_model_workshop(key), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "On which maps?", usage, None, "Small.TButton").pack(side="left")
        win.quick, win.full, win.save_png, win.save_obj, win.usage, win.texture = (
            quick, full, save_png, save_obj, usage, texture)
        full()
        self.model_win = win
        return win

    # ------------------------------------------------------------------ 20, 21: catalogue
    def open_model_catalogue(self):
        ids = self.model_ids()
        if not ids:
            messagebox.showinfo("3D models", "The model archives (NStgData) are not in the game folder.")
            return None
        win = self.tool_window("3D models", "900x700")
        tk.Label(win, text=T("3D models"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Every 3D model of the maps. Filter by number or by shape; click a picture to turn "
                             "the model, export it or put it on the open map."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=860, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        flt, shape = tk.StringVar(), tk.StringVar(value=T("all"))
        ttk.Entry(top, textvariable=flt, width=12).pack(side="left")
        ttk.Combobox(top, textvariable=shape, values=[T(x) for x in SHAPES], state="readonly", width=12).pack(
            side="left", padx=8)
        only_map = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text=T("Only models of the open map"), variable=only_map, bg=G.BG, fg=G.TEXT,
                       selectcolor=G.FIELD, activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0,
                       bd=0, font=(G.UI, 10)).pack(side="left", padx=8)
        info = tk.Label(top, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        info.pack(side="right")
        grid = tk.Frame(win, bg=G.BG)
        grid.pack(fill="both", expand=True, padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        win.page, win.list, win.cells, cols, rows = 0, [], [], 6, 4

        def matches() -> list[int]:
            q = flt.get().strip()
            want = SHAPES[[T(x) for x in SHAPES].index(shape.get())] if shape.get() in [T(x) for x in SHAPES] else "all"
            pool = ids
            if only_map.get() and getattr(self, "mp_scene", None):
                pool = sorted({self.mp_scene.model_key(n) for n, _, _ in self.mp_scene.objects()})
            out = [k for k in pool if not q or q in str(k)]
            if want != "all":
                kept = []
                for k in out:
                    m = self.model_get(k)
                    if m is not None and models.shape_of(m) == want:
                        kept.append(k)
                out = kept
            return out

        def show():
            for w in grid.winfo_children():
                w.destroy()
            win.cells = []
            per = cols * rows
            pages = max(1, -(-len(win.list) // per))
            win.page = max(0, min(win.page, pages - 1))
            part = win.list[win.page * per:(win.page + 1) * per]
            for i, key in enumerate(part):
                cell = tk.Frame(grid, bg=G.PANEL)
                cell.grid(row=i // cols, column=i % cols, padx=4, pady=4)
                img = self.model_thumb(key, 112)
                lab = tk.Label(cell, image=img, bg=G.FIELD, width=120, height=120) if img else tk.Label(
                    cell, text="?", bg=G.FIELD, fg=G.DIM, width=14, height=7)
                lab.pack()
                tk.Label(cell, text=str(key), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 9)).pack()
                lab.bind("<Button-1>", lambda _e, k=key: pick(k))
                win.cells.append((key, lab))
            info.configure(text=M(f"{len(win.list)} models") + f"   ·   {win.page + 1} / {pages}")

        def refresh(*_):
            win.list = matches()
            win.page = 0
            show()

        def turn(step):
            win.page += step
            show()

        def pick(key):
            win.picked = key
            for k, lab in win.cells:
                lab.configure(bg=G.ACCENT if k == key else G.FIELD)
            self.status.set(f"Model {key} picked.")

        def view():
            return self.open_model(win.picked) if getattr(win, "picked", None) is not None else None

        def place():
            if getattr(win, "picked", None) is None:
                return None
            return self.map_place_model(win.picked)
        self.button(bar, "◀", lambda: turn(-1), None, "Small.TButton").pack(side="left")
        self.button(bar, "▶", lambda: turn(1), None, "Small.TButton").pack(side="left", padx=4)
        self.button(bar, "Show", refresh, None, "Small.TButton").pack(side="left", padx=8)
        self.button(bar, "Turn and export…", view, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Put on the open map", place, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Own model from a file…", self.open_own_model, "model", "Small.TButton").pack(side="right")
        win.refresh, win.turn, win.pick, win.view, win.place, win.flt, win.shape, win.only_map = (
            refresh, turn, pick, view, place, flt, shape, only_map)
        refresh()
        self.model_cat = win
        return win

    def map_place_model(self, key: int):
        """A new object with this model in the middle of the map view; it can be turned and made larger."""
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("3D models", "Load the maps and open a map first.")
            return None
        m = self.model_get(key)
        if m is None or not m.objects:
            messagebox.showinfo("3D model", M(f"Model {key} is not in the game files or cannot be read."))
            return None
        c = self.mp_canvas
        x, z = self._s2w(max(c.winfo_width(), 300) / 2, max(c.winfo_height(), 300) / 2)
        # as high as the nearest small thing around: that one stands on the ground
        near, y = 1e18, 0.0
        for n, _, _ in self.mp_scene.objects():
            d = (n.pos[0] - x) ** 2 + (n.pos[2] - z) ** 2
            if n.kind == 2 and d < near:
                shape = self.model_get(self.mp_scene.model_key(n))
                if shape is not None and shape.objects and models.shape_of(shape) == "small":
                    near, y = d, n.pos[1]
        self._map_push_undo()
        node, sib, chain = map3d.new_node(self.mp_scene, key, m.box, x, y, z)
        self.mp_sel, self.mp_multi = (node, sib, chain), []
        self._map_commit(f"new object with model {key}")
        self._map_obj_to_panel()
        self.status.set(f"Model {key} put in the middle of the view - drag it into place.")
        return node

    # ------------------------------------------------------------------ 18: a whole map as OBJ
    def map_export_obj(self, path: str | None = None):
        if not getattr(self, "mp_scene", None):
            messagebox.showinfo("Export map", "Load the maps and open a map first.")
            return None
        mid, scene = self.mp_id, self.mp_scene
        path = path or filedialog.asksaveasfilename(defaultextension=".obj", initialfile=f"map_{mid}.obj",
                                                    filetypes=[("Wavefront OBJ", "*.obj")])
        if not path:
            return None
        self.busy(True, f"Writing map {mid} as OBJ - this takes a while…")

        def work():
            items = []
            for i, (n, _, _) in enumerate(scene.objects()):
                m = self.model_get(scene.model_key(n))
                if m is not None and m.objects:
                    items.append((f"obj_{i}_model_{scene.model_key(n)}", m, models.node_transform(n)))
            return path, models.write_obj(path, items, self.model_texture, zlibnos.png)
        self.run_bg("map_obj", work)
        return path

    def _done_map_obj(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Export map", str(err))
            return
        path, res = result
        self.map_obj_result = res
        self.status.set(f"Saved {os.path.basename(path)}: {res['triangles']} triangles, {res['textures']} textures")
