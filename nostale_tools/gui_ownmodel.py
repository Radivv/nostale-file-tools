"""Own 3D models in the game: an .obj or .stl file becomes a model of the maps, and the pictures on any model can be
swapped with the result shown on the model.  App inherits OwnModelMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

from . import i18n, modelmake, models, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
LOW = 0x1000000                           # numbers of the first series; own ones follow its last


class OwnModelMixin:
    MODEL_TOOLS = [("Own 3D model from a file (OBJ, STL)…", "open_own_model"),
                   ("Own ground for this map…", "open_own_ground"),
                   ("Decorate like another map…", "open_decorate")]

    # ------------------------------------------------------------------ 180: own models
    def _free_ids(self, files: list[str], where, n: int = 1) -> list[int]:
        """Free numbers after the last one of the first series whose archive is in the game folder."""
        have = set()
        for f in files:
            path = os.path.abspath(os.path.join(self.game_path, f))
            have.update([e.id for e in self.cache[path][1]] if path in self.cache else self._lookup().table(path))
        out, at = [], max((i for i in have if 0 <= i < LOW), default=0) + 1
        while len(out) < n and at < LOW:
            if at not in have and where(at):
                out.append(at)
            at += 1
        return out

    def model_texture_put(self, tex: int, w: int, h: int, px: bytes) -> bool:
        """Another picture for a texture; sides are brought to powers of two, up to 512."""
        name = self.model_file(tex, True) or self.texture_file(tex)
        if not name:
            messagebox.showerror("3D model", "The texture file of this model is not in the game folder.")
            return False
        old = self.big_entry(name, tex)
        w, h, px = modelmake.fitting(w, h, px)
        if old and zlibnos.image(7, old) and zlibnos.image(7, old)[:2] == (w, h):
            data = zlibnos.encode_image(7, old, w, h, px)
        else:
            data = modelmake.texture_data(w, h, px)
        self.big_put(name, {tex: data}, f"texture {tex}")
        return True

    def own_model_put(self, mesh, number: int | None = None) -> int | None:
        """Write a mesh and its pictures into the archives (unsaved). number: put it in place of that model."""
        geo, tex_files = self._model_files()
        if not geo or not tex_files:
            messagebox.showinfo("3D models", "The model archives (NStgData, NStpData) are not in the game folder.")
            return None
        used = [m for m in mesh.materials if any(t[0] == m for t in mesh.tris)]
        ids = self._free_ids(tex_files, self.texture_file, len(used))
        if len(ids) < len(used):
            messagebox.showerror("3D models", "There are no free texture numbers.")
            return None
        textures = dict(zip(used, ids))
        data = modelmake.build(mesh, textures)
        if number is None:
            free = self._free_ids(geo, self.geometry_file)
            if not free:
                messagebox.showerror("3D models", "There are no free model numbers.")
                return None
            number = free[0]
        for m, t in textures.items():
            self.big_put(self.texture_file(t), {t: modelmake.texture_data(*modelmake.picture(mesh.materials[m]))},
                         f"texture {t}")
        self.big_put(self.model_file(number) or self.geometry_file(number), {number: data}, f"model {number}")
        return number

    def open_own_model(self, path: str | None = None):
        if not self._model_files()[0]:
            messagebox.showinfo("3D models", "The model archives (NStgData) are not in the game folder.")
            return None
        path = path or filedialog.askopenfilename(title=T("Own 3D model"), filetypes=[("3D", "*.obj *.stl"), ("*", "*.*")])
        if not path:
            return None
        try:
            mesh = modelmake.read(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("3D model", str(e))
            return None
        lo, hi = mesh.box()
        tall = hi[1] - lo[1]
        stl = path.lower().endswith(".stl")
        win = self._form("Own 3D model", "Your model becomes a model of the game: it can stand on any map and be turned, made "
                         "larger and copied like the others. For comparison: a street lamp is about 3 high, a tree 5, a house 8.",
                         (("height", "Height on the map", f"{tall:.2f}" if 0.3 < tall < 40 and not stl else "3", None),
                          ("zup", "The file has Z as height (CAD, 3D print)", stl, bool),
                          ("number", "In place of model (empty = new)", "", None)), "760x720")
        win.mesh, win.path, win.yaw, win.pitch = mesh, path, 0.6, 0.45
        win.points = modelmake.simpler(mesh)
        row = tk.Frame(win.box, bg=G.BG)
        row.pack(fill="both", expand=True)
        cv = tk.Label(row, bg=G.FIELD)
        cv.pack(side="left", padx=(0, 12))
        side = tk.Frame(row, bg=G.BG)
        side.pack(side="left", fill="both", expand=True)
        tk.Label(side, text=T("Surfaces"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w")
        tree = self.tree(side, ("name", "picture"), (110, 150), icon_col=False)

        def names():
            return [m for m in mesh.materials if any(t[0] == m for t in mesh.tris)]

        def fill():
            tree.delete(*tree.get_children())
            for i, m in enumerate(names()):
                mat = mesh.materials[m]
                tree.insert("", "end", iid=str(i), values=(m or "-", os.path.basename(mat["picture"]) if mat["picture"] else
                                                           "#%02x%02x%02x" % tuple(mat["color"])))
            tree.selection_set("0")

        def ready():
            """A copy of the mesh, turned and sized as the form says."""
            h = self._num(win, "height", whole=False)
            if h is None or not 0.01 <= h <= 500:
                return None
            out = modelmake.Mesh()
            out.tris, out.materials = list(mesh.tris), mesh.materials
            modelmake.place(out, h, bool(win.v["zup"].get()))
            return modelmake.unwrap(out)

        def draw(*_):
            out = ready()
            if out is None:
                return
            ids = {m: i for i, m in enumerate(names())}
            try:
                m = models.Model(modelmake.build(out, ids))
            except ValueError as e:
                win.out.configure(text=str(e))
                return
            pics = {i: modelmake.picture(mesh.materials[n]) for n, i in ids.items()}
            win.photo = self.photo(*models.render(m, win.yaw, win.pitch, 300, pics.get), self.z(380))
            cv.configure(image=win.photo)
            x0, y0, z0, x1, y1, z1 = m.box
            win.out.configure(text=M(f"{sum(len(g) for g in m.groups) // 3} triangles") +
                              f"   ·   {x1 - x0:.1f} × {y1 - y0:.1f} × {z1 - z0:.1f}")

        def chosen():
            sel = tree.selection()
            return names()[int(sel[0])] if sel else None

        def picture(file=None):
            m = chosen()
            file = file or filedialog.askopenfilename(title=T("Picture"), filetypes=[("PNG / BMP", "*.png *.bmp")], parent=win)
            if m is None or not file:
                return
            mesh.materials[m] = {**mesh.materials[m], "picture": file}
            fill()
            draw()

        def color(rgb=None):
            m = chosen()
            rgb = rgb or colorchooser.askcolor(color="#%02x%02x%02x" % tuple(mesh.materials[m]["color"]), parent=win)[0]
            if m is None or not rgb:
                return
            mesh.materials[m] = {"color": tuple(int(c) for c in rgb), "picture": ""}
            fill()
            draw()

        def put():
            out = ready()
            if out is None:
                return None
            text = win.v["number"].get().strip()
            if text and (not text.isdigit() or not self.model_file(int(text))):
                messagebox.showinfo("3D model", M(f"Model {text} is not in the game files or cannot be read."), parent=win)
                return None
            try:
                number = self.own_model_put(out, int(text) if text else None)
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("3D model", str(e), parent=win)
                return None
            if number is None:
                return None
            self.status.set(M(f"Your model is number {number} now - press Save to write it to the files"))
            win.number = number
            if not text and getattr(self, "mp_scene", None):
                win.destroy()
                self.show("maps")
                self.map_place_model(number)
            return number

        def down(e):
            win.drag = (e.x, e.y)

        def move(e):
            win.yaw += (e.x - win.drag[0]) * 0.012
            win.pitch = max(-1.5, min(1.5, win.pitch + (e.y - win.drag[1]) * 0.012))
        cv.bind("<ButtonPress-1>", down)
        cv.bind("<ButtonRelease-1>", lambda e: (move(e), draw()))
        row2 = tk.Frame(side, bg=G.BG)
        row2.pack(fill="x", pady=6)
        self.button(row2, "Picture…", picture, None, "Small.TButton").pack(side="left")
        self.button(row2, "Colour…", color, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Put it into the game", put, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Show", draw, None, "Small.TButton").pack(side="right", padx=8)
        for k in ("zup",):
            win.v[k].trace_add("write", draw)
        win.draw, win.put, win.picture, win.color = draw, put, picture, color
        fill()
        draw()
        return win

    # ------------------------------------------------------------------ 111: pictures on a model
    def open_model_pictures(self, key: int, view=None):
        m = self.model_get(key)
        tex = sorted(m.textures()) if m else []
        if not tex:
            messagebox.showinfo("3D model", "This model has no pictures.")
            return None
        win = self.tool_window("Pictures on the model", "560x620")
        tk.Label(win, text=T("Pictures on the model") + f"  ·  {key}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Replace a picture and look at the model again. Other models can use the same picture: they "
                             "change too."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=520, justify="left").pack(
            anchor="w", padx=16, pady=(0, 8))
        self.button(win, "Close", win.destroy, None, "Small.TButton").pack(side="bottom", anchor="w", padx=16, pady=12)
        grid = tk.Frame(win, bg=G.BG)
        grid.pack(fill="both", expand=True, padx=16)
        win.photos = []

        def replace(t, pic=None):
            pic = pic or self.read_picture_file("Picture for the model")
            if not pic or not self.model_texture_put(t, *pic):
                return False
            draw()
            if view is not None and view.winfo_exists():
                view.full()
            return True

        def save(t, path=None):
            img = self.model_texture(t)
            path = path or filedialog.asksaveasfilename(defaultextension=".png", initialfile=f"texture_{t}.png",
                                                        filetypes=[("PNG", "*.png")], parent=win)
            if img and path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*img))
            return path

        def draw():
            for w in grid.winfo_children():
                w.destroy()
            win.photos.clear()
            for i, t in enumerate(tex[:12]):
                cell = self.card(grid)
                cell.grid(row=i // 3, column=i % 3, padx=5, pady=5, sticky="n")
                img = self.model_texture(t)
                win.photos.append(self.photo(*img, self.z(130)) if img else self.ic("image", 24))
                tk.Label(cell, image=win.photos[-1], bg=G.PANEL).pack(padx=10, pady=(10, 4))
                tk.Label(cell, text=f"{t}   {img[0]} × {img[1]}" if img else f"{t}   " + T("file missing"), bg=G.PANEL,
                         fg=G.DIM, font=(G.UI, 9)).pack()
                row = tk.Frame(cell, bg=G.PANEL)
                row.pack(pady=(4, 8))
                self.button(row, "Replace…", lambda t=t: replace(t), None, "Small.TButton").pack(side="left", padx=2)
                self.button(row, "PNG…", lambda t=t: save(t), None, "Small.TButton").pack(side="left", padx=2)
        win.replace, win.save, win.textures = replace, save, tex
        draw()
        return win
