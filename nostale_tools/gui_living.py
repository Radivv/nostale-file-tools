"""Living maps: water that flows, lights that glow, pictures that change - with the animations of the game or own ones. App inherits LivingMixin."""
from __future__ import annotations

import math
import os
import sys
import tkinter as tk
from tkinter import colorchooser, ttk

from . import animfile, models
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
NO_LIFE = [-1, -1, -1, 65535, 770, 771, 0]
WAYS = animfile.WAYS
KINDS = {"color": "Colour", "move": "Flow and size", "pictures": "Picture after picture"}


class LivingMixin:
    LIVING_TOOLS = [("Bring a map to life: flowing water, glowing lights…", "open_living")]

    def anims(self, kind: str) -> dict[int, animfile.Anim]:
        """Those of the game folder, new ones included."""
        name = animfile.FILES[kind]
        if not os.path.isfile(self.gpath(name)):
            return {}
        out = {}
        for e in self._read_any(self.gpath(name))[2]:
            try:
                out[e.id] = animfile.read(kind, e.data())
            except (ValueError, IndexError, animfile.struct.error):
                pass
        return out

    def map_anims(self, objs: dict[int, tuple]) -> dict:
        """What the 3D page needs to move the objects of this map."""
        out = {}
        for kind, slot in animfile.SLOT.items():
            want = {t[0].extra3[slot] for t in objs.values() if t[0].extra3} - {-1}
            have = self.anims(kind) if want else {}
            out[kind] = {str(n): animfile.page(have[n]) for n in want if n in have}
        return out

    def anim_new(self, a: animfile.Anim) -> int:
        """Keeps an own animation (an equal one is used again). -> its number"""
        data, name = animfile.write(a), animfile.FILES[a.kind]
        entries = self._read_any(self.gpath(name))[2]
        for e in entries:
            if e.id < 32768 and e.data() == data:
                return e.id
        n = max([e.id for e in entries if e.id < 32000] + [4999]) + 1
        self.big_put(name, {n: data}, f"new map animation {n}")
        return n

    def living_axes(self, node):
        """The two ways the picture of a thing lies on the map, one long each, or None."""
        m = self.model_get(self.mp_scene.model_key(node))
        axes = models.picture_axes(m) if m is not None else None
        if not axes:
            return None
        out = []
        for v in axes:
            v, n = models.rotate(node.quat, v), math.hypot(*v)
            out.append(tuple(c / n for c in v) if n > 1e-9 else (0.0, 0.0, 0.0))
        return out

    def anim_words(self, a: animfile.Anim, axes=None) -> str:
        time = f"{a.seconds:.3g} s"
        if a.kind == "color":
            shown = [f"#{r:02x}{g:02x}{b:02x} {round(al / 2.55)}%" for _, (r, g, b, al) in a.keys[:4]]
            return " → ".join(shown) + (" …" if len(a.keys) > 4 else "") + f"  ·  {time}"
        if a.kind == "pictures":
            return M(f"{len(a.keys)} pictures") + f"  ·  {time}"
        out = []
        if a.keys:
            du, dv = (a.keys[-1][1][i] - a.keys[0][1][i] for i in (0, 1))
            if max(abs(du), abs(dv)) < .01:
                out.append(T("sways"))
            else:
                way, sure = animfile.way(axes, du, dv) if axes else ("", 0)
                out.append(T("flows") + (" " + T(way) if sure > .5 else ""))
        if a.sizes:
            out.append(T("grows and shrinks") if len(a.sizes) > 1 else T("another size"))
        return ", ".join(out) + f"  ·  {time}"

    def living_put(self, nodes: list, kind: str, number: int) -> int:
        """Gives objects of the open map an animation (-1 = none). Trees and other movable things become effects first."""
        slot, n = animfile.SLOT[kind], 0
        for node in nodes:
            if node.kind not in (2, 3):
                continue
            if node.kind == 2:
                node.kind, node.extra3 = 3, list(NO_LIFE)
            node.extra3[slot] = number
            n += 1
        return n

    def open_living(self):
        if not self._need_map():
            return None
        if not all(os.path.isfile(self.gpath(f)) for f in animfile.FILES.values()):
            self.status.set(T("The animation files (NSedData, NSemData, NSesData) are not in the game folder."))
            return None
        win = self.tool_window("Bring a map to life", "980x700")
        tk.Label(win, text=T("Bring a map to life"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pick things on the map (also in the 3D map), then an animation. The game has many ready ones; below you make your own. Walls, houses and the ground cannot move; "
                             "trees and other single things become effects: they are drawn without light and shadow."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(940), justify="left").pack(anchor="w", padx=16)
        now = tk.Label(win, bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w", justify="left", wraplength=self.z(940))
        now.pack(fill="x", padx=16, pady=(8, 2))
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        out = tk.Label(win, bg=G.BG, fg=G.DIM, font=(G.UI, 10), anchor="w", justify="left", wraplength=self.z(940))
        out.pack(side="bottom", fill="x", padx=16)
        own = tk.Frame(win, bg=G.PANEL)
        own.pack(side="bottom", fill="x", padx=16, pady=8)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=4)
        words = {T(v): k for k, v in KINDS.items()}
        v_kind = tk.StringVar(value=T(KINDS["move"]))
        ttk.Combobox(top, textvariable=v_kind, values=list(words), state="readonly", width=24).pack(side="left")
        v_same = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text=T("All things of this kind on the map"), variable=v_same).pack(side="left", padx=12)
        tree = self.tree(win, ("number", "what it does", "on this map"), (80, 620, 110), icon_col=False)
        tree.master.pack_configure(padx=16, pady=4)
        st: dict = {"kind": "move", "colors": [(255, 255, 255, 255), (255, 160, 60, 120)], "seen": None}

        def picked() -> list:
            nodes = [s[0] for s in self.map_selected()]
            if v_same.get() and nodes:
                keys = {self.mp_scene.model_key(x) for x in nodes}
                nodes = [x for x, _, _ in self.mp_scene.objects() if x.kind in (2, 3) and self.mp_scene.model_key(x) in keys]
            return [x for x in nodes if x.kind in (2, 3)]

        def fill():
            st["kind"] = kind = words[v_kind.get()]
            slot = animfile.SLOT[kind]
            used: dict[int, int] = {}
            for x, _, _ in self.mp_scene.objects():
                if x.extra3:
                    k = x.extra3[slot]
                    used[k] = used.get(k, 0) + 1
            tree.delete(*tree.get_children())
            nodes = picked()
            st["axes"] = axes = self.living_axes(nodes[0]) if nodes and kind == "move" else None
            for i, (n, a) in enumerate(sorted(self.anims(kind).items())):
                if n < 32768:
                    tree.insert("", "end", iid=str(n), values=(n, self.anim_words(a, axes), used.get(n, "")), tags=("odd",) if i % 2 else ())
            for k, row in rows.items():
                row.pack_forget()
            rows[kind].pack(fill="x", padx=12, pady=(0, 10))
            show()

        def show():
            nodes = picked()
            st["seen"] = (self.mp_id, tuple(id(x) for x in nodes))
            if not nodes:
                now.configure(text=T("Nothing that can move is picked. Click water, a light, a flag or a tree on the map."), fg=G.ACCENT)
                return
            have = {k: sorted({x.extra3[s] if x.extra3 else -1 for x in nodes}) for k, s in animfile.SLOT.items()}
            now.configure(fg=G.TEXT, text=M(f"{len(nodes)} things picked") + "   ·   " + "   ·   ".join(f"{T(KINDS[k])}: {', '.join('—' if n == -1 else str(n) for n in v[:5])}" for k, v in have.items()))

        def give(number: int):
            nodes = picked()
            if not nodes:
                show()
                return 0
            self._map_push_undo()
            n = self.living_put(nodes, st["kind"], number)
            self._map_commit(f"animation {number} for {n} things")
            self.m3_touch()
            out.configure(text=M(f"{n} things have it now. Look at them in the 3D map, then press Save."), fg=G.GREEN)
            fill()
            return n

        def use():
            sel = tree.selection()
            if not sel:
                out.configure(text=T("Pick an animation in the list."), fg=G.RED)
                return 0
            return give(int(sel[0]))

        def make(build):
            try:
                a = build()
            except ValueError as e:
                out.configure(text=T(str(e)) if "invalid" not in str(e) and "convert" not in str(e) else T("Type a number."), fg=G.RED)
                return None
            if not picked():
                show()
                return None
            n = self.anim_new(a)
            give(n)
            if tree.exists(str(n)):
                tree.selection_set(str(n))
                tree.see(str(n))
            return n

        def num(v):
            return float(v.get().replace(",", "."))
        tk.Label(own, text=T("Make your own"), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9, "bold")).pack(anchor="w", padx=12, pady=(8, 4))
        rows = {k: tk.Frame(own, bg=G.PANEL) for k in KINDS}

        def say(row, text):
            tk.Label(row, text=T(text), bg=G.PANEL, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(0, 5))
        v = {"way": tk.StringVar(value=T("down")), "flow": tk.StringVar(value="4"), "size": tk.StringVar(value="110"), "breath": tk.StringVar(value="2"), "glow": tk.StringVar(value="2"),
             "pics": tk.StringVar(), "film": tk.StringVar(value="1")}
        r = tk.Frame(rows["move"], bg=G.PANEL)
        r.pack(side="top", fill="x")
        say(r, "flows")
        ttk.Combobox(r, textvariable=v["way"], values=[T(w) for w in WAYS], state="readonly", width=11).pack(side="left")
        say(r, " " + T("once around in seconds"))
        ttk.Entry(r, textvariable=v["flow"], width=5).pack(side="left")

        def flow():
            def build():
                nodes = picked()
                axes = self.living_axes(nodes[0]) if nodes else None
                want = next(w for w in WAYS if T(w) == v["way"].get())
                if not axes:
                    raise ValueError("Pick something with a picture first.")
                best = max(((1, 0), (-1, 0), (0, 1), (0, -1)), key=lambda d: sum(a * b for a, b in zip([-d[0] * p - d[1] * q for p, q in zip(*axes)], WAYS[want])))
                if animfile.way(axes, *best)[0] != want:
                    raise ValueError("The picture of this thing cannot run that way.")
                return animfile.slide(*best, num(v["flow"]))
            return make(build)

        def breath():
            return make(lambda: animfile.breathe(max(.05, min(20, num(v["size"]) / 100)), num(v["breath"])))
        self.button(r, "Let it flow", flow, None, "Small.TButton").pack(side="left", padx=8)
        r = tk.Frame(rows["move"], bg=G.PANEL)
        r.pack(side="top", fill="x", pady=(6, 0))
        say(r, "grows to percent")
        ttk.Entry(r, textvariable=v["size"], width=5).pack(side="left")
        say(r, " " + T("in seconds"))
        ttk.Entry(r, textvariable=v["breath"], width=5).pack(side="left")
        self.button(r, "Let it breathe", breath, None, "Small.TButton").pack(side="left", padx=8)
        r = rows["color"]
        boxes = []

        def paint():
            for b, (cr, cg, cb, al) in zip(boxes, st["colors"]):
                b.configure(bg=f"#{cr:02x}{cg:02x}{cb:02x}")

        def pick(i):
            got = colorchooser.askcolor(color="#%02x%02x%02x" % st["colors"][i][:3], parent=win)[0]
            if got:
                st["colors"][i] = (*(int(c) for c in got), st["colors"][i][3])
                paint()
        for i, word in enumerate(("from colour", "to colour")):
            say(r, word)
            b = tk.Label(r, width=5, cursor="hand2")
            b.pack(side="left", padx=(0, 6))
            b.bind("<Button-1>", lambda _e, i=i: pick(i))
            boxes.append(b)
            say(r, "strength %")
            v[f"a{i}"] = tk.StringVar(value=str(round(st["colors"][i][3] / 2.55)))
            ttk.Entry(r, textvariable=v[f"a{i}"], width=5).pack(side="left", padx=(0, 14))
        say(r, "and back in seconds")
        ttk.Entry(r, textvariable=v["glow"], width=5).pack(side="left")

        def glow():
            return make(lambda: animfile.colors([(*st["colors"][i][:3], max(0, min(255, round(num(v[f"a{i}"]) * 2.55)))) for i in (0, 1)], num(v["glow"])))
        self.button(r, "Let it glow", glow, None, "Small.TButton").pack(side="left", padx=8)
        r = rows["pictures"]
        say(r, "numbers of the textures, in order")
        ttk.Entry(r, textvariable=v["pics"], width=44).pack(side="left")
        say(r, " " + T("in seconds"))
        ttk.Entry(r, textvariable=v["film"], width=5).pack(side="left")

        def film():
            def build():
                ids = [int(x) for x in v["pics"].get().replace(",", " ").split() if x.isdigit()]
                bad = [str(x) for x in ids if not self.model_texture(x)]
                if bad:
                    raise ValueError(T("There is no such texture:") + " " + ", ".join(bad[:5]))
                return animfile.pictures(ids, num(v["film"]))
            return make(build)
        self.button(r, "Let them change", film, None, "Small.TButton").pack(side="left", padx=8)

        def tick():
            if win.winfo_exists():
                nodes = picked() if getattr(self, "mp_scene", None) else []
                if st["seen"] != (self.mp_id, tuple(id(x) for x in nodes)):
                    fill()
                win.after(600, tick)
        v_kind.trace_add("write", lambda *_: fill())
        v_same.trace_add("write", lambda *_: show())
        tree.bind("<Double-1>", lambda _e: use())
        self.button(bar, "Give it to the picked things", use, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Stand still", lambda: give(-1), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right")
        self.button(bar, "Undo", lambda: (self.map_undo(), self.m3_touch(), fill()), None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        paint()
        fill()
        tick()
        win.st, win.v, win.v_kind, win.v_same, win.tree, win.words = st, v, v_kind, v_same, tree, words
        win.use, win.give, win.flow, win.breath, win.glow, win.film, win.out, win.picked = use, give, flow, breath, glow, film, out, picked
        return win
