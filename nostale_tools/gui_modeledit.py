"""The workshop for 3D models: pieces are moved, turned, made larger, taken off, doubled, painted, and models joined. App inherits ModelEditMixin."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from . import i18n, modeledit, modelmake, models
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ModelEditMixin:
    WORKSHOP_TOOLS = [("Change a 3D model (pieces, size, pictures)…", "open_model_workshop")]

    def model_data(self, key: int) -> bytes | None:
        """The file of a model as it is now, changes that are not saved included."""
        name = self.model_file(key) or self.geometry_file(key)
        return self.big_entry(name, key) if name else None

    def model_store(self, data: bytes, number: int | None = None) -> int:
        """number: in place of that model; None: a new one. -> its number"""
        if number is None:
            free = self._free_ids(self._model_files()[0], self.geometry_file)
            if not free:
                raise ValueError(T("There are no free model numbers."))
            number = free[0]
        self.big_put(self.model_file(number) or self.geometry_file(number), {number: data}, f"model {number}")
        self.m3_fresh(number)
        return number

    def open_model_workshop(self, key: int | None = None):
        if key is None:
            sc = getattr(self, "mp_scene", None)
            key = sc.model_key(self.mp_sel[0]) if sc and getattr(self, "mp_sel", None) else None
        win = self.tool_window("Change a 3D model", "1120x760")
        tk.Label(win, text=T("Change a 3D model"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Type the number of a model (or mark an object on the map first). Click a piece in the picture or in the list, then change it. Moving parts keep moving. Right mouse button or the "
                             "arrow keys turn the view. Keep it as a new model, or put it in place of the old one on every map."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(1080), justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        out = tk.Label(win, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left")
        out.pack(side="bottom", fill="x", padx=16)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        size = self.z(520)
        cv = tk.Canvas(body, width=size, height=size, bg=G.FIELD, highlightthickness=0, takefocus=1)
        cv.pack(side="left", anchor="n")
        side = tk.Frame(body, bg=G.BG)
        side.pack(side="left", fill="both", expand=True, padx=(12, 0))
        st = {"key": None, "edit": None, "model": None, "at": 0, "undo": [], "yaw": .6, "pitch": .5, "drag": None, "job": None}
        v = {k: tk.StringVar(value=x) for k, x in (("key", str(key or "")), ("x", "0"), ("y", "0"), ("z", "0"), ("size", "100"), ("turn", "0"), ("tex", ""), ("join", ""), ("jx", "0"), ("jy", "0"), ("jz", "0"), ("js", "100"))}

        def field(box, words, k, row, col, width=7):
            tk.Label(box, text=T(words), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).grid(row=row, column=col, sticky="w", padx=(10, 4), pady=3)
            e = tk.Entry(box, textvariable=v[k], width=width, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", highlightthickness=0, font=(G.UI, 10))
            e.grid(row=row, column=col + 1, sticky="w", pady=3, ipady=3)
            return e
        top = self.card(side)
        top.pack(fill="x")
        field(top, "Model number", "key", 0, 0, 12).bind("<Return>", lambda _e: load())
        self.button(top, "Open", lambda: load(), None, "Small.TButton").grid(row=0, column=2, padx=6)
        self.button(top, "Pick from pictures…", self.open_model_catalogue, None, "Small.TButton").grid(row=0, column=3)
        holder = tk.Frame(side, bg=G.BG, height=self.z(190))
        holder.pack(fill="x", pady=(8, 0))
        holder.pack_propagate(False)
        tree = self.tree(holder, ("piece", "triangles", "textures", "moves"), (60, 80, 200, 70), icon_col=False)
        one = self.card(side)
        one.pack(fill="x", pady=(8, 0))
        for i, k in enumerate("xyz"):
            field(one, ("Move x", "up", "z")[i], k, 0, i * 2)
        field(one, "Size in %", "size", 1, 0)
        field(one, "Turn (degrees)", "turn", 1, 2)
        acts = tk.Frame(one, bg=G.PANEL)
        acts.grid(row=2, column=0, columnspan=8, sticky="w", padx=10, pady=6)
        field(one, "Texture number", "tex", 3, 0, 11)
        pics = tk.Frame(one, bg=G.PANEL)
        pics.grid(row=3, column=2, columnspan=6, sticky="w")
        two = self.card(side)
        two.pack(fill="x", pady=(8, 0))
        field(two, "Join model number", "join", 0, 0, 11)
        for i, k in enumerate(("jx", "jy", "jz")):
            field(two, ("at x", "up", "z")[i], k, 0, 2 + i * 2, 5)
        field(two, "Size in %", "js", 1, 0)

        def number(k, default=0.0):
            try:
                return float(v[k].get().replace(",", "."))
            except ValueError:
                return default

        def fresh(keep=True):
            """The model from the changed file; the list and the picture."""
            e = st["edit"]
            st["model"] = m = models.Model(e.to_bytes())
            n = len(m.objects)
            st["at"] = min(st["at"], n - 1) if keep else 0
            tree.delete(*tree.get_children())
            for i, o in enumerate(m.objects):
                tree.insert("", "end", iid=str(i), values=(i + 1, sum(len(m.groups[g]) // 3 for _, _, g in o["parts"] if g < len(m.groups)), ", ".join(str(t) for t, _, _ in o["parts"] if t >= 0),
                                                            "✓" if o.get("moves") else ""), tags=("odd",) if i % 2 else ())
            tree.selection_set(str(st["at"]))
            tree.see(str(st["at"]))
            draw()

        def load(k=None):
            t = str(k) if k is not None else v["key"].get().strip()
            data = self.model_data(int(t)) if t.isdigit() else None
            if not data:
                out.configure(text=T("There is no model with this number in the game folder.") if t else "", fg=G.RED)
                return False
            st.update(key=int(t), edit=modeledit.Edit(data), undo=[], at=0)
            v["key"].set(t)
            if not models.Model(data).objects:
                out.configure(text=T("This model has no pieces."), fg=G.RED)
                st["edit"] = None
                return False
            out.configure(text="")
            fresh(False)
            return True

        def draw():
            """Quick picture with the marked piece in the accent colour; every piece can be clicked."""
            cv.delete("all")
            m = st["model"]
            if m is None:
                return
            f, tris = models._view(st["yaw"], st["pitch"]), []
            for i, o in enumerate(m.objects):
                pts = [f(p) for p in models.world_vertices(m, o)]
                for tex, _flag, g in o["parts"]:
                    idx = m.groups[g] if g < len(m.groups) else ()
                    col = self.model_color(tex) if tex >= 0 else None
                    tris += [(i, col or models.flat_color(tex), pts[a], pts[b], pts[c]) for a, b, c in zip(idx[::3], idx[1::3], idx[2::3])]
            if not tris:
                return
            xs, ys = [p[0] for t in tris for p in t[2:]], [p[1] for t in tris for p in t[2:]]
            k = (size - 24) / max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
            cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            tris.sort(key=lambda t: t[2][2] + t[3][2] + t[4][2])
            for i, col, a, b, c in tris[-9000:]:
                ux, uy, uz, wx, wy, wz = b[0] - a[0], b[1] - a[1], b[2] - a[2], c[0] - a[0], c[1] - a[1], c[2] - a[2]
                nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
                ln = (nx * nx + ny * ny + nz * nz) ** .5 or 1
                light = .55 + .45 * abs(-.4 * nx + .6 * ny + .7 * nz) / ln
                r, g, bl = (int(q * light) for q in col)
                if i == st["at"]:
                    r, g, bl = (r + 224) // 2, (g + 172) // 2, (bl + 72) // 2
                cv.create_polygon([w for p in (a, b, c) for w in (size / 2 + (p[0] - cx) * k, size / 2 - (p[1] - cy) * k)], fill=f"#{min(r, 255):02x}{min(g, 255):02x}{min(bl, 255):02x}", outline="", tags=(f"o{i}",))

        def pick(i):
            st["at"] = i
            tree.selection_set(str(i))
            draw()

        def change(fn, words=""):
            """One change with a way back."""
            if st["edit"] is None:
                return False
            before = st["edit"].to_bytes()
            try:
                res = fn(st["edit"])
            except ValueError as e:
                st["edit"] = modeledit.Edit(before)
                out.configure(text=T(str(e)), fg=G.RED)
                return False
            if isinstance(res, int) and not isinstance(res, bool):
                st["at"] = res
            st["undo"].append(before)
            del st["undo"][:-40]
            out.configure(text=T(words), fg=G.DIM)
            fresh()
            return True

        def apply():
            def fn(e):
                if any(number(k) for k in "xyz"):
                    e.move(st["at"], number("x"), number("y"), number("z"))
                if number("size", 100) not in (0, 100):
                    e.size(st["at"], max(.01, number("size", 100) / 100))
                if number("turn"):
                    e.turn(st["at"], number("turn"))
            return change(fn)

        def all_of_it():
            return change(lambda e: e.whole(max(.01, number("size", 100) / 100), number("turn")))

        def off():
            return change(lambda e: e.remove(st["at"]))

        def twice():
            return change(lambda e: e.double(st["at"]), "The copy stands in the same place - move it.")

        def back():
            if st["undo"]:
                st["edit"] = modeledit.Edit(st["undo"].pop())
                st["edit"].touched = bool(st["undo"])
                fresh()

        def wear(tex=None):
            tex = int(number("tex", -1)) if tex is None else tex
            if tex < 0 or self.model_texture(tex) is None:
                out.configure(text=T("There is no texture with this number in the game folder."), fg=G.RED)
                return False

            def fn(e):
                for p in range(len(e.flat()[st["at"]][0]["parts"])):
                    e.texture(st["at"], p, tex)
            return change(fn)

        def picture(pic=None):
            """An own picture as a new texture, only for this piece."""
            pic = pic or self.read_picture_file("Picture for this piece")
            ids = self._free_ids(self._model_files()[1], self.texture_file) if pic and st["edit"] else []
            if not ids:
                return False
            self.big_put(self.texture_file(ids[0]), {ids[0]: modelmake.texture_data(*modelmake.fitting(*pic[:3]))}, f"texture {ids[0]}")
            v["tex"].set(str(ids[0]))
            return wear(ids[0])

        def join():
            data = self.model_data(int(number("join", -1))) if number("join", -1) >= 0 else None
            if not data:
                out.configure(text=T("There is no model with this number in the game folder."), fg=G.RED)
                return False
            return change(lambda e: (e.join(modeledit.Edit(data), number("jx"), number("jy"), number("jz"), max(.01, number("js", 100) / 100)) or [0])[0], "The joined model is marked - move it into place.")

        def real():
            """The same view with its pictures."""
            m = st["model"]
            if m:
                w, h, px = models.render(m, st["yaw"], st["pitch"], size // 2, self.model_texture)
                cv.pic = self.photo(w, h, px, size)
                cv.delete("all")
                cv.create_image(size / 2, size / 2, image=cv.pic)

        def save(new=True):
            if st["edit"] is None:
                return None
            if not new and not messagebox.askyesno("Change a 3D model", "Every map that has this model shows the changed one then. Do it?", parent=win):
                return None
            try:
                n = self.model_store(st["edit"].to_bytes(), None if new else st["key"])
            except ValueError as e:
                out.configure(text=str(e), fg=G.RED)
                return None
            st["key"], st["undo"] = n, []
            v["key"].set(str(n))
            out.configure(text=M(f"Kept as model {n}. Press Save to write the files."), fg=G.GREEN)
            return n

        def on_map():
            """The new model on the open map; the marked object gets it when it had the old one."""
            n = save() if st["undo"] or st["edit"] and st["edit"].touched else st["key"]
            return self.map_place_model(n) if n is not None else None

        def click(e):
            cv.focus_set()
            hit = cv.find_closest(e.x, e.y)
            tags = cv.gettags(hit[0]) if hit else ()
            i = next((int(t[1:]) for t in tags if t[0] == "o" and t[1:].isdigit()), None)
            if i is not None:
                pick(i)
            elif st["model"]:
                draw()

        def turn(dx, dy):
            st["yaw"] += dx
            st["pitch"] = max(-1.5, min(1.5, st["pitch"] + dy))
            draw()
        cv.bind("<Button-1>", click)
        cv.bind("<Button-3>", lambda e: st.update(drag=(e.x, e.y)))
        cv.bind("<B3-Motion>", lambda e: (turn((e.x - st["drag"][0]) * .012, (e.y - st["drag"][1]) * .012), st.update(drag=(e.x, e.y))))
        cv.bind("<ButtonRelease-3>", lambda _e: real())
        for k, d in (("<Left>", (-.2, 0)), ("<Right>", (.2, 0)), ("<Up>", (0, -.2)), ("<Down>", (0, .2))):
            cv.bind(k, lambda _e, d=d: turn(*d))
        tree.bind("<<TreeviewSelect>>", lambda _e: tree.selection() and int(tree.selection()[0]) != st["at"] and pick(int(tree.selection()[0])))
        for words, fn, style in (("Change this piece", apply, "Accent.TButton"), ("The whole model", all_of_it, "Small.TButton"), ("Take it off", off, "Small.TButton"), ("Double it", twice, "Small.TButton")):
            self.button(acts, words, fn, None, style).pack(side="left", padx=(0, 6))
        self.button(pics, "Wear it", wear, None, "Small.TButton").pack(side="left", padx=(10, 6))
        self.button(pics, "Own picture…", picture, "image", "Small.TButton").pack(side="left")
        self.button(two, "Join", join, None, "Small.TButton").grid(row=1, column=2, columnspan=3, sticky="w", padx=10, pady=6)
        self.button(bar, "Keep as a new model", save, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Put on the map", on_map, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "In place of the old one…", lambda: save(False), "warn", "Small.TButton").pack(side="right")
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        self.button(bar, "Undo", back, None, "Small.TButton").pack(side="left", padx=8)
        self.button(bar, "With its pictures", real, None, "Small.TButton").pack(side="left")
        win.st, win.v, win.load, win.apply, win.all_of_it, win.off, win.twice, win.back, win.wear, win.picture, win.join, win.save, win.real, win.pick, win.on_map, win.click = (
            st, v, load, apply, all_of_it, off, twice, back, wear, picture, join, save, real, pick, on_map, click)
        if key is not None:
            load()
        return win
