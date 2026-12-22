"""Characters and animations: all animations of a monster into a folder, a new look by recolouring, frames from one sheet,
the point frames stand on, pets and partners, and clothes side by side.  App inherits LooksMixin.
"""
from __future__ import annotations

import os
import re
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import gif, i18n, looktools, sprites, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class LooksMixin:
    LOOK_TOOLS = [("All animations of a monster into a folder…", "export_monster_animations"),
                  ("New look of a monster (other colours)…", "open_new_look"),
                  ("Pets and partners…", "open_companions"), ("Clothes side by side…", "open_wardrobe"), None,
                  ("Frames from one sheet (PNG)…", "gallery_frames_from_sheet"),
                  ("Same change on the other frames…", "open_frame_spread"),
                  ("Where the frames stand (move them)…", "open_frame_shift")]

    def _monster_or_ask(self, title: str):
        got = self._picked("monster")
        v = simpledialog.askinteger(T(title), T("Monster number:"), initialvalue=int(got) if got else 24, parent=self)
        return v

    def _need_looks(self, player: bool = False):
        looks = self.looks_get(player)
        if looks is None or not looks.index or not looks.files:
            messagebox.showinfo("Look", "The sprite files (NSpnData and NSppData, for monsters NSmnData and NSmpData) are not in "
                                "the game folder.")
            return None
        return looks

    # ------------------------------------------------------------------ 116
    def export_monster_animations(self, vnum: int | None = None, folder: str | None = None):
        if not self._need_db():
            return None
        looks = self._need_looks()
        if looks is None:
            return None
        vnum = vnum if vnum is not None else self._monster_or_ask("All animations of a monster into a folder")
        if vnum is None:
            return None
        skin = self.monster_skin(vnum)
        ids = [i for i in looks.by_id if i >> 16 == skin]
        if not ids:
            messagebox.showinfo("Look", "The picture of this monster is not in the game files.")
            return None
        folder = folder or filedialog.askdirectory(title=T("Folder for the pictures"))
        if not folder:
            return None
        from . import pictools
        out = os.path.join(folder, f"{vnum} {pictools.safe_name(self._mname(vnum))}".strip())
        os.makedirs(out, exist_ok=True)
        self.busy(True, f"Writing {len(ids)} animations…")

        def work():
            n = 0
            for i in ids:
                data = looktools.look_gif(looks, i)
                if data is None:
                    continue
                name = os.path.join(out, f"pose{(i >> 8) & 255:02d}_direction{i & 255}")
                with open(name + ".gif", "wb") as f:
                    f.write(data)
                w, h, pics = zlibnos.compose(looks.frames(i))
                with open(name + ".png", "wb") as f:
                    f.write(zlibnos.png(*gif.sheet(w, h, pics)))
                n += 1
            sheet = self.look_sheet(looks, skin)
            if sheet:
                with open(os.path.join(out, "all.png"), "wb") as f:
                    f.write(zlibnos.png(*sheet))
            return n, out
        self.run_bg("monster_anims", work)
        return out

    def _done_monster_anims(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Export", str(err))
            return
        self.monster_anims_result = result
        self.status.set(M(f"{result[0]} animations (GIF and PNG) saved in {result[1]}"))

    # ------------------------------------------------------------------ 114
    def _look_index(self) -> tuple[str, list[dict]]:
        """(path of NSmnData, its entries with the changes that are not saved yet)"""
        path = os.path.abspath(self.gpath("NSmnData.NOS"))
        looks = self.looks_get(False)
        return path, looks.index

    def make_look(self, skin: int, hue: float, saturation: float, brightness: float) -> int:
        """A recoloured copy of every sprite of a skin under a new skin number. Returns that number."""
        path, entries = self._look_index()
        looks = self.looks_get(False)
        old = looktools.sprite_numbers(looktools.looks_of_skin(entries, skin))
        files = {}
        for f in looks.files:
            m = re.match(r"NSmpData([0-9A-F]{2})\.NOS$", f, re.I)
            if m:
                files[int(m[1], 16)] = f
        held = set(looks.__dict__.get("extra", {}))
        for f in files.values():                              # only the lists of the archives: they are big
            held |= set(looks.lookup.table(os.path.join(looks.folder, f)))
            p = os.path.abspath(self.gpath(f))
            if p in self.cache:
                held |= {e.id for e in self.cache[p][1]}
        src = {k: d for k, d in ((k, looks.entry(k)) for k in old) if d is not None}
        if not src:
            raise ValueError(T("The picture of this monster is not in the game files."))
        new = dict(zip(src, looktools.free_sprites(entries, held, set(files), len(src))))
        touched = set()
        for k, data in src.items():
            p, _, es = self._read_any(self.gpath(files[(new[k] // sprites.PER_FILE) % 32]))
            e = zlibnos.ZEntry(id=new[k], date=es[0].date if es else 0, size=0, packed=0, compressed=True, raw=b"")
            zlibnos.set_data(e, looktools.recolor_frames(data, hue, saturation, brightness))
            zlibnos.place(es, e)
            touched.add(p)
        for p in touched:
            self.mark_dirty(p, f"new look: {len(src)} sprites")
        new_skin = max(e["id"] >> 16 for e in entries) + 1
        entries.extend(looktools.copy_skin(entries, skin, new_skin, new))
        entries.sort(key=lambda e: e["id"])
        looks.by_id = {e["id"]: e for e in entries}
        raw = self.raw_files.get(path)
        if raw is None:
            with open(path, "rb") as f:
                raw = f.read()
        self.raw_files[path] = looktools.write_index(raw, entries)
        self.mark_dirty(path, f"new skin {new_skin}")
        # the pictures of the new look are not on the disk yet: read them from memory
        extra = looks.__dict__.setdefault("extra", {})
        for k, n in new.items():
            extra[n] = next(e for e in self._read_any(self.gpath(files[(n // sprites.PER_FILE) % 32]))[2] if e.id == n)
        return new_skin

    def open_new_look(self, vnum: int | None = None):
        if not self._need_db():
            return None
        looks = self._need_looks()
        if looks is None:
            return None
        if vnum is None:
            vnum = self._picked("monster") or 24
        win = self._form("New look of a monster (other colours)", "Move the sliders until the monster looks right. The game gets "
                         "a copy of all its pictures in these colours under a new look number, and the monster you name here "
                         "wears it. The old look stays for everybody else. Try the new look in the game before you share it.",
                         (("like", "Look of monster number", vnum, None),
                          ("to", "Give the new look to monster number", vnum, None),
                          ("copy", "Make a new monster for it (number above = free number)", False, bool),
                          ("name", "Name of the new monster", "", None)), "820x700")
        self._name_hint(win, "like", self._mname)
        self._name_hint(win, "to", lambda v: self._mname(v) if str(v) in self.mon_by else T("free number"))
        sliders = tk.Frame(win.box, bg=G.BG)
        sliders.pack(fill="x")
        vals = {}
        for key, label, lo, hi, start in (("hue", "Colour (turn)", 0, 360, 120), ("sat", "Strength of the colours %", 0, 250, 100),
                                          ("bri", "Brightness %", 20, 200, 100)):
            f = tk.Frame(sliders, bg=G.BG)
            f.pack(fill="x")
            tk.Label(f, text=T(label), bg=G.BG, fg=G.DIM, font=(G.UI, 9), width=26, anchor="w").pack(side="left")
            vals[key] = tk.IntVar(value=start)
            tk.Scale(f, from_=lo, to=hi, orient="horizontal", variable=vals[key], bg=G.BG, fg=G.TEXT, troughcolor=G.FIELD,
                     highlightthickness=0, bd=0, sliderrelief="flat").pack(side="left", fill="x", expand=True)
        cv = tk.Canvas(win.box, bg=G._c("#16181d"), highlightthickness=0, height=240)
        cv.pack(fill="both", expand=True, pady=(8, 0))
        st = {"job": None, "src": None}

        def frame():
            t = win.v["like"].get().strip()
            if st["src"] and st["src"][0] == t:
                return st["src"][1]
            look = self.monster_look(t) if t.isdigit() else None
            pic = None
            if look is not None:
                fr = [f for f in looks.frames(look) if f[0] and f[1]]
                pic = (fr[0][0], fr[0][1], fr[0][4]) if fr else None
            st["src"] = (t, pic)
            return pic

        def draw(*_):
            st["job"] = None
            if not cv.winfo_exists():
                return
            pic = frame()
            cv.delete("all")
            if not pic:
                cv.create_text(20, 20, anchor="nw", text=T("The picture of this monster is not in the game files."), fill=G.DIM)
                return
            from . import pixels
            w, h, px = pic
            new = pixels.recolor(px, vals["hue"].get(), vals["sat"].get() / 100, vals["bri"].get() / 100)
            box = max(w, h) * max(1, min(4, 230 // max(w, h)))
            a, b = self.photo(w, h, px, box), self.photo(w, h, new, box)
            cv.create_image(200, 125, image=a)
            cv.create_text(390, 125, text="→", fill=G.TEXT, font=(G.UI, 24))
            cv.create_image(580, 125, image=b)
            cv._keep = (a, b)

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(60, draw)

        def go():
            like, to = self._num(win, "like"), self._num(win, "to")
            if like is None or to is None:
                return None
            skin = self.monster_skin(like)
            if skin is None or not frame():
                return self._missing("monster", like, win)
            _, dat = self.dat_file(self.kind_file("monster"))
            if win.v["copy"].get():
                if str(to) in dat.index:
                    win.out.configure(text=T("This number is taken."), fg=G.RED)
                    return None
                name = win.v["name"].get().strip()
                self.copy_record("monster", like, to, rename=lambda _lc, old: name or old)
            elif str(to) not in dat.index:
                return self._missing("monster", to, win)
            self.busy(True, T("Making the new look…"))
            self.update_idletasks()
            try:
                new = self.make_look(skin, vals["hue"].get(), vals["sat"].get() / 100, vals["bri"].get() / 100)
            except ValueError as ex:
                messagebox.showerror("Look", str(ex), parent=win)
                return None
            finally:
                self.busy(False)
            self._set_values("monster", to, {"skin": new})
            self.__dict__.get("_mon_photos", {}).pop(str(to), None)
            self.refresh_records("monster", [to])
            win.out.configure(text=M(f"New look {new} is ready and monster {to} wears it. Press Save to write the files."),
                              fg=G.GREEN)
            return new
        for v in vals.values():
            v.trace_add("write", later)
        win.v["like"].trace_add("write", later)
        self.button(win.bar, "Make the new look", go, "ok", "Accent.TButton").pack(side="right")
        win.after(50, draw)
        win.go, win.vals, win.draw = go, vals, draw
        return win

    # ------------------------------------------------------------------ 117
    def open_companions(self):
        if not self._need_db():
            return None
        _, dat = self.dat_file(self.kind_file("monster"))
        rows = looktools.companions(dat)
        win = self.tool_window("Pets and partners", "1000x660")
        tk.Label(win, text=T("Pets and partners") + f"   ·   {len(rows)}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pets have stars in the game files. Partners are found by their growth numbers, so a few other "
                             "helpers are in the list too. Double-click opens the record."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=960, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        side = self.card(body, width=260)
        side.pack(side="right", fill="y", padx=(12, 0))
        side.pack_propagate(False)
        pic = tk.Label(side, bg=G.PANEL)
        pic.pack(pady=14)
        words = tk.Label(side, bg=G.PANEL, fg=G.TEXT, font=(G.UI, 9), justify="left", wraplength=230, anchor="nw")
        words.pack(fill="both", expand=True, padx=12)
        tree = self.tree(body, ("number", "name", "kind", "stars", "level", "HP", "element"), (70, 220, 80, 70, 60, 80, 80),
                         icon_col=False)
        for i, (v, kind, stars) in enumerate(rows):
            x = self._shown("monster", v) or {}
            tree.insert("", "end", iid=str(v), values=(v, self._mname(v).replace("^", " "), T(kind), "★" * stars, x.get("level"),
                                                       x.get("hp"), T(x.get("element") or "")), tags=("odd",) if i % 2 else ())

        def show(*_):
            if not tree.selection():
                return
            v = tree.selection()[0]
            photo = self.monster_photo(v, 200)
            pic.configure(image=photo or "")
            pic._keep = photo
            x = self._shown("monster", v) or {}
            sk = [self._any_name("skill", s["skill"]) for s in x.get("skills", [])]
            words.configure(text="\n".join([self._mname(v).replace("^", " "), ""] + ([T("Skills") + ": " + ", ".join(filter(None, sk)), ""]
                                                                               if any(sk) else []) + self.effect_words("monster", v)))
        tree.bind("<<TreeviewSelect>>", show)
        tree.bind("<Double-1>", lambda _e: tree.selection() and self.open_editor("monster", tree.selection()[0]))

        def act(fn):
            return lambda: tree.selection() and fn(int(tree.selection()[0]))
        self.button(bar, "New look (other colours)…", act(self.open_new_look), None, "Small.TButton").pack(side="left")
        self.button(bar, "All animations into a folder…", act(self.export_monster_animations), None, "Small.TButton").pack(
            side="left", padx=8)
        if rows:
            tree.selection_set(str(rows[0][0]))
        win.tree = tree
        return win

    # ------------------------------------------------------------------ 119
    def open_wardrobe(self, cls: int = 0, layer: int = 5):
        looks = self._need_looks(True)
        if looks is None:
            return None
        models = sorted({i >> 16 for i in looks.by_id if i >> 24 == 0})
        labels = [f"{m}  {self.look_label('m', True, m)}" for m in models]
        lay = [T(x) for x in self.LAYER_NAMES]
        win = self._form("Clothes side by side", "One character in every variant of a layer, with the names of the items. Click a "
                         "picture to open that item.",
                         (("who", "Character", labels[models.index(cls)] if cls in models else labels[0], labels),
                          ("layer", "What changes", lay[layer], lay), ("find", "Name has", "", None)), "1020x720")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(win.box, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(fill="both", expand=True)
        cv.bind("<MouseWheel>", lambda e: cv.yview_scroll(-e.delta // 120, "units"))
        cv.bind("<Button-4>", lambda _e: cv.yview_scroll(-2, "units"))
        cv.bind("<Button-5>", lambda _e: cv.yview_scroll(2, "units"))
        st = {"run": 0, "shown": 0}
        items = self.look_item_names()

        def fill(*_):
            st["run"] += 1
            run = st["run"]
            cv.delete("all")
            cv._keep = []
            model, n = models[labels.index(win.v["who"].get())], lay.index(win.v["layer"].get())
            look = min((i for i in looks.by_id if i >> 16 == model), key=lambda i: (i & 255 != 2, (i >> 8) & 255, i & 255))
            q = win.v["find"].get().strip().lower()
            cells = [(i, sel, items.get((n, sel), [])) for i, (sel, _) in enumerate(looks.by_id[look]["layers"][n])]
            cells = [c for c in cells if not q or any(q in x.lower() for x in c[2])]
            st["shown"] = 0
            win.out.configure(text=M(f"{len(cells)} variants"), fg=G.DIM)
            cols = max(1, (max(cv.winfo_width(), 900) - 10) // 122)
            cv.configure(scrollregion=(0, 0, cols * 122, 10 + (len(cells) // cols + 1) * 170))
            cv.yview_moveto(0)

            def some(at: int = 0):
                if run != st["run"] or not cv.winfo_exists():
                    return
                for k in range(at, min(at + 6, len(cells))):
                    i, sel, names = cells[k]
                    x, y = 6 + (k % cols) * 122, 6 + (k // cols) * 170
                    tag = f"c{k}"
                    cv.create_rectangle(x, y, x + 116, y + 164, fill=G._c("#20242c"), outline="", tags=(tag,))
                    try:
                        fr = [f for f in looks.frames(look, {n: i}) if f[0] and f[1]]
                        if fr:
                            p = self.photo(fr[0][0], fr[0][1], fr[0][4], 124)
                            cv._keep.append(p)
                            cv.create_image(x + 58, y + 64, image=p, tags=(tag,))
                    except Exception:  # noqa: BLE001
                        pass
                    cv.create_text(x + 58, y + 134, text=f"#{sel}", fill=G.ACCENT, font=(G.UI, 8), tags=(tag,))
                    cv.create_text(x + 58, y + 150, text=(names or [""])[0][:18], fill=G.DIM, font=(G.UI, 8), tags=(tag,))
                    cv.tag_bind(tag, "<Button-1>", lambda _e, nn=names: nn and self._open_item_named(nn[0]))
                    st["shown"] += 1
                if at + 6 < len(cells):
                    win.after(1, lambda: some(at + 6))
            some()
        for v in win.v.values():
            v.trace_add("write", fill)
        win.after(60, fill)
        win.st, win.fill = st, fill
        return win

    def _open_item_named(self, name: str) -> None:
        v = next((k for k, r in getattr(self, "items_by", {}).items() if r[2] == name), None)
        if v:
            self.open_editor("item", v)

    # ------------------------------------------------------------------ 122
    def gallery_frames_from_sheet(self, path: str | None = None, cols: int | None = None, rows: int | None = None) -> int:
        """One big PNG with all frames in rows and columns -> the frames of the picked sprite."""
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or getattr(self, "ga_kind", 0) not in zlibnos.SPRITE_KINDS:
            messagebox.showinfo("Frames", "Open a sprite archive (NSmpData, NSppData) and click a sprite first.")
            return 0
        path = path or filedialog.askopenfilename(title=T("Picture with all frames"), filetypes=[("PNG", "*.png")])
        if not path:
            return 0
        try:
            with open(path, "rb") as f:
                w, h, px = zlibnos.read_png(f.read())
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Frames", str(ex))
            return 0
        if cols is None:
            cols = simpledialog.askinteger(T("Frames"), T("How many frames in one row?"), initialvalue=max(1, round(w / max(h, 1))),
                                           minvalue=1, maxvalue=64, parent=self)
        if cols and rows is None:
            rows = simpledialog.askinteger(T("Frames"), T("How many rows?"), initialvalue=max(1, round(h / (w / cols))), minvalue=1,
                                           maxvalue=64, parent=self)
        if not cols or not rows:
            return 0
        e, k = sel
        old = zlibnos.frames(e.data())
        real = [f for f in old if f[0] and f[1]]
        foot_x = (real[0][0] // 2 - real[0][2]) if real else 0
        foot_y = (real[0][1] - real[0][3]) if real else 0
        try:
            cells = looktools.split_sheet(w, h, px, cols, rows)[:255]
            # a sheet saved by this program has cells of the size of the old figure: then nothing moves at all
            same = real and tuple(cells[0][:2]) == tuple(zlibnos.compose(old)[:2])
            origin = (max(f[2] for f in real), max(f[3] for f in real)) if same else None
            zlibnos.set_data(e, zlibnos.encode_frames(looktools.frames_from_cells(cells, foot_x, foot_y, origin)))
        except ValueError as ex:
            messagebox.showerror("Frames", str(ex))
            return 0
        self.mark_dirty(self.ga_path, f"{len(cells)} frames from a sheet in sprite #{e.id}")
        self.gallery_layout()
        self.after(300, lambda: self.gallery_select(e, k))
        self.status.set(M(f"Sprite #{e.id} now has {len(cells)} frames (it had {len(old)}). Press Save to write the file."))
        return len(cells)

    # ------------------------------------------------------------------ 121
    def open_frame_shift(self):
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or getattr(self, "ga_kind", 0) not in zlibnos.SPRITE_KINDS:
            messagebox.showinfo("Frames", "Open a sprite archive (NSmpData, NSppData) and click a sprite first.")
            return None
        e, k = sel
        data = e.data()
        fr = zlibnos.frames(data)
        if not any(f[0] for f in fr):
            return None
        win = self.tool_window("Where the frames stand (move them)", "900x700")
        tk.Label(win, text=T("Where the frames stand (move them)") + f"  ·  #{e.id}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The cross is the point the game puts on the ground. When a figure jumps while it is animated, move "
                             "that frame with the arrow keys until it stands like the one before (shown faintly)."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=860, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        cv = tk.Canvas(win, bg=G._c("#16181d"), highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=16, pady=(10, 0))
        st = {"at": 0, "moves": {}, "play": False}
        every = tk.BooleanVar(value=False)
        lab = tk.Label(bar, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10))
        big = max(max(f[0], f[1]) for f in fr)
        z = max(1, min(4, 420 // max(1, big)))

        def pos(i):
            w, h, x, y, _ = fr[i]
            a, b = st["moves"].get(-1, (0, 0)), st["moves"].get(i, (0, 0))
            return -x + a[0] + b[0], -y + a[1] + b[1]

        def draw():
            cv.delete("all")
            cx, cy = max(cv.winfo_width(), 600) // 2, max(cv.winfo_height(), 400) * 3 // 4
            cv._keep = []
            i = st["at"]
            for j, faint in (((i - 1) % len(fr), True), (i, False)):
                w, h, _, _, px = fr[j]
                if not w or (faint and (st["play"] or len(fr) < 2)):
                    continue
                if faint:
                    px = b"".join(px[p:p + 3] + bytes([px[p + 3] // 4]) for p in range(0, len(px), 4))
                img = self.photo(w * z, h * z, zlibnos.resize(w, h, px, w * z, h * z), max(w, h) * z)
                cv._keep.append(img)
                x, y = pos(j)
                cv.create_image(cx + x * z, cy + y * z, image=img, anchor="nw")
            cv.create_line(cx - 30, cy, cx + 30, cy, fill=G.ACCENT)
            cv.create_line(cx, cy - 30, cx, cy + 30, fill=G.ACCENT)
            m = st["moves"].get(i, (0, 0))
            lab.configure(text=f"{T('frame')} {i + 1} / {len(fr)}   ·   {m[0]:+d}, {m[1]:+d}")

        def step(d):
            st["at"] = (st["at"] + d) % len(fr)
            draw()

        def nudge(dx, dy):
            key = -1 if every.get() else st["at"]
            a = st["moves"].get(key, (0, 0))
            st["moves"][key] = (a[0] + dx, a[1] + dy)
            draw()

        def play():
            st["play"] = not st["play"]

            def tick():
                if st["play"] and cv.winfo_exists():
                    step(1)
                    win.after(120, tick)
                elif cv.winfo_exists():
                    draw()
            tick()

        def apply():
            if any(m != (0, 0) for m in st["moves"].values()):
                zlibnos.set_data(e, looktools.shift_frames(data, st["moves"]))
                self.mark_dirty(self.ga_path, f"moved frames of sprite #{e.id}")
                self.gallery_layout()
            win.destroy()
            return True
        for key, d in (("<Left>", (-1, 0)), ("<Right>", (1, 0)), ("<Up>", (0, -1)), ("<Down>", (0, 1))):
            win.bind(key, lambda _e, d=d: nudge(*d))
        self.button(bar, "◀", lambda: step(-1), None, "Small.TButton").pack(side="left")
        self.button(bar, "Play", play, None, "Small.TButton").pack(side="left", padx=4)
        self.button(bar, "▶", lambda: step(1), None, "Small.TButton").pack(side="left")
        lab.pack(side="left", padx=12)
        ttk.Checkbutton(bar, text=T("Arrows move all frames"), variable=every).pack(side="left", padx=8)
        self.button(bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        cv.bind("<Configure>", lambda _e: draw())
        win.focus_set()
        win.step, win.nudge, win.apply, win.st, win.every = step, nudge, apply, st, every
        return win
