"""An icon from a description and a map furnished from a description (with the user's own AI key), and planting on any map. App inherits AiDrawMixin."""
from __future__ import annotations

import math
import random
import sys
import tkinter as tk
import webbrowser
from tkinter import ttk

from . import aidraw, assistant, maps, models, season, servertools, world
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
KEY_PAGE = "https://platform.claude.com/settings/keys"


class AiDrawMixin:
    AIDRAW_TOOLS = [("Icon from a description (AI, own key)…", "open_ai_icon"), ("Furnish this map from a description (AI, own key)…", "open_ai_map")]
    PLANT_TOOLS = [("Plant trees and flowers of another map here…", "open_plant")]

    # ------------------------------------------------------------------ planting, on any ground
    def map_plant(self, src: int, what: str, count: int, cx: int, cy: int, radius: int, seed: int = 1, block: bool = True) -> int:
        """Trees ("tall") or small things of another map on walkable cells around cx, cy of the open map."""
        if src not in self.mp_entries_stu:
            raise ValueError(T("This map is not in the game files."))
        rows, c, sc, rnd, k = self.map_decorations(src)[what], self.mp_cells, self.mp_scene, random.Random(seed), maps.CELLS_PER_UNIT
        if not rows:
            raise ValueError(T("No trees or small things were found on that map."))
        free = [(x, y) for y in range(max(0, cy - radius), min(c.h, cy + radius + 1)) for x in range(max(0, cx - radius), min(c.w, cx + radius + 1))
                if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius and not c.cells[y * c.w + x] & 1]
        marks = [(o["x"], o["y"]) for _k, _i, o in world.on_map(self._world() or world.EMPTY, self.mp_id)]
        stand: list[tuple[float, float, float]] = []
        self._map_push_undo()
        surface = self.ground_surface(False)
        n, under, weights = 0, [], [min(40, r[2]) for r in rows]
        for _ in range(count):
            groups, key, _n = rnd.choices(rows, weights)[0]
            group = rnd.choice(groups)
            like = group[0][1]
            b = like.bounds
            r = max(b[3] - b[0], b[5] - b[2]) / 2
            need = max(1.2, r * .6) if what == "tall" else .4
            for _try in range(25 if free else 0):
                x, y = rnd.choice(free)
                px, pz = (x + rnd.random()) / k, (y + rnd.random()) / k
                if any(math.dist((x, y), m) < 5 for m in marks) or any(math.dist((px, pz), s[:2]) < need + s[2] for s in stand):
                    continue
                h = surface.under(px, 1e9, pz) if surface else None
                if h is None:
                    continue
                new = []
                for k2, o in group:
                    dx, dy, dz = (o.pos[i] - like.pos[i] for i in range(3))
                    node, _sib, chain = sc.paste(o, k2, px + dx, pz + dz)
                    sc.set_pos(node, chain, px + dx, h[0] + dy, pz + dz)
                    new.append((node, chain))
                maps.turn_group(sc, new, rnd.uniform(0, 360))
                stand.append((px, pz, need))
                if what == "tall":
                    under.append((new[0][0].bounds, models.shape_of(self.model_get(key))))
                n += 1
                break
        if block and under:
            maps.block_cells(c, maps.cells_under(under, None, c.w, c.h))
            self._map_commit_cells()
        self._map_commit(f"planted {n} things of map {src}")
        return n

    def open_plant(self):
        if not self._need_map(True):
            return None
        c, kinds = self.mp_cells, [T("trees and tall things"), T("flowers, stones, small things")]
        win = self._form("Plant trees and flowers of another map here", "Works on every map: things are put on walkable cells inside the circle, on the ground, away from portals and people of your server world. "
                         "Cells under trees are blocked. Ctrl + Z takes it back.",
                         (("src", "Like map number", 2 if 2 in self.mp_entries_stu else min(self.mp_entries_stu), None), ("what", "What", kinds[0], kinds), ("count", "How many", 30, None),
                          ("x", "Middle, x (cell)", c.w // 2, None), ("y", "Middle, y (cell)", c.h // 2, None), ("r", "Radius in cells", max(c.w, c.h) // 2, None), ("seed", "Number of the pattern", 1, None)), "720x480")
        self._map_hint(win, "src")

        def go():
            nums = [self._num(win, key) for key in ("src", "count", "x", "y", "r", "seed")]
            if None in nums:
                return None
            src, count, x, y, r, seed = nums
            try:
                n = self.map_plant(src, "tall" if win.v["what"].get() == kinds[0] else "small", max(0, min(3000, count)), x, y, max(1, min(2000, r)), seed)
            except (ValueError, OSError) as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            win.out.configure(text=M(f"{n} things placed - look at them in the 3D map, then Save"), fg=G.GREEN)
            return n
        self.button(win.bar, "Put it on the map", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Undo", self.map_undo, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.go, win.kinds = go, kinds
        return win

    # ------------------------------------------------------------------ one window for both
    def _ai_window(self, title: str, intro: str, size: str):
        """A wish, the key, a line with the answer. win.ask(text) starts it; win.got(words) is called with the answer."""
        s = self.settings()
        win = self.tool_window(title, size)
        width = self.z(int(size.split("x")[0]) - 40)
        tk.Label(win, text=T(title), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T(intro) + " " + T("It works with your own Claude key; every try costs a little money there."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=width, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        win.v_key, win.v_model = tk.StringVar(value=s.get("ai_key", "")), tk.StringVar(value=s.get("ai_model") or assistant.MODELS[0])
        tk.Label(top, text=T("Your key"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        ttk.Entry(top, textvariable=win.v_key, width=28, show="•").pack(side="left", padx=6)
        self.button(top, "Get a key…", lambda: webbrowser.open(KEY_PAGE), None, "Small.TButton").pack(side="left")
        ttk.Combobox(top, textvariable=win.v_model, values=assistant.MODELS, width=20).pack(side="right")
        row = tk.Frame(win, bg=G.BG)
        row.pack(fill="x", padx=16)
        win.say = tk.Text(row, height=3, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.UI, 10), wrap="word", highlightthickness=0)
        win.say.pack(side="left", fill="x", expand=True)
        win.go_button = self.button(row, "Ask", lambda: win.ask(), None, "Accent.TButton")
        win.go_button.pack(side="right", padx=(8, 0))
        win.out = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), wraplength=width, justify="left", anchor="w")
        win.out.pack(fill="x", padx=16, pady=6)
        win.bar = tk.Frame(win, bg=G.BG)
        win.bar.pack(side="bottom", fill="x", padx=16, pady=12)
        win.box = tk.Frame(win, bg=G.BG)
        win.box.pack(fill="both", expand=True, padx=16)
        win.talk, win.busy = None, False

        def ask(text=None):
            text = (text or win.say.get("1.0", "end")).strip()
            key = win.v_key.get().strip()
            if win.busy or not text:
                return False
            if not key:
                win.out.configure(text=T("Put your key in first. \"Get a key\" opens the page where you make one."), fg=G.RED)
                return False
            s.update(ai_key=key, ai_model=win.v_model.get().strip())
            self.settings_save()
            if win.talk is None:
                win.talk = win.start()
            win.talk.key, win.talk.model, win.busy, self._aidraw_win = key, win.v_model.get().strip(), True, win
            win.say.delete("1.0", "end")
            win.out.configure(text=T("Thinking…"), fg=G.TEXT)
            self.run_bg("aidraw", lambda: win.talk.ask(text))
            return True

        def answer(res, err):
            win.busy = False
            win.out.configure(text=str(err) if err else res or T("Done."), fg=G.RED if err else G.TEXT)
            if not err:
                win.got()
        win.say.bind("<Return>", lambda e: None if e.state & 1 else (ask(), "break")[1])
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.ask, win.answer = ask, answer
        return win

    def _done_aidraw(self, res, err) -> None:
        win = getattr(self, "_aidraw_win", None)
        if win is not None and win.winfo_exists():
            win.answer(res, err)

    # ------------------------------------------------------------------ 240: an icon
    def open_ai_icon(self, send=None):
        win = self._ai_window("Icon from a description", "Say what the icon should show, for example “a green potion with a skull”. Then ask for changes: “darker, and more shine”. Only your words are sent.", "720x620")
        st = {"pic": None, "old": []}
        cv = tk.Canvas(win.box, bg="#50555f", highlightthickness=0, height=self.z(260))
        cv.pack(fill="both", expand=True)

        def use(_name, x):
            st["pic"] = aidraw.paint(x["shapes"])                # what cannot be drawn goes back to the AI as its mistake
            return "Drawn. The user sees it now."

        def show():
            cv.delete("all")
            if st["pic"]:
                st["old"].append(st["pic"])
                w, h, px = st["pic"]
                cv._keep = [self.photo(w, h, px, 230), self.photo(w, h, px, 40)]
                cv.create_image(self.z(200), self.z(130), image=cv._keep[0])
                cv.create_image(self.z(420), self.z(130), image=cv._keep[1])

        def earlier():
            if len(st["old"]) > 1:
                st["old"].pop()
                st["pic"] = st["old"].pop()
                show()

        def take():
            if not st["pic"]:
                win.out.configure(text=T("There is no picture yet."), fg=G.RED)
                return None
            return self.open_icon_maker(st["pic"])
        win.start = lambda: assistant.Talk("", "", use, system=aidraw.ICON_SYSTEM, tools=aidraw.ICON_TOOLS, **({"send": send} if send else {}))
        win.got = show
        self.button(win.bar, "Make an icon of it…", take, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "The one before", earlier, None, "Small.TButton").pack(side="right", padx=8)
        win.st, win.take, win.earlier = st, take, earlier
        return win

    # ------------------------------------------------------------------ 241: a map
    def map_steps_check(self, steps) -> list[dict]:
        """The steps of the AI, or a ValueError it can learn from."""
        from .gui_water import LOOKS
        c, out = self.mp_cells, []
        if not isinstance(steps, list) or not steps:
            raise ValueError("there are no steps")
        for i, s in enumerate(steps[:20], 1):
            do = s.get("do")
            if do == "season" and s.get("season") in season.SEASONS or do == "light" and s.get("light") in maps.MOODS:
                out.append(dict(s))
                continue
            if do not in ("pond", "waterfall", "plant"):
                raise ValueError(f"step {i}: do has to be season, light, pond, waterfall or plant, with its value")
            x, y = s.get("x"), s.get("y")
            if not isinstance(x, int) or not isinstance(y, int) or not (0 <= x < c.w and 0 <= y < c.h):
                raise ValueError(f"step {i}: x, y have to lie on the map (0 to {c.w - 1}, 0 to {c.h - 1})")
            if do != "waterfall" and servertools.walkable_near(c, x, y, 0, 6) is None:
                raise ValueError(f"step {i}: there is no free ground near {x}, {y}")
            s = dict(s)
            if do == "pond":
                s.update(width=max(4, min(80, int(s.get("width") or 14))), depth=max(4, min(80, int(s.get("depth") or 10))), look=s.get("look") if s.get("look") in LOOKS else next(iter(LOOKS)))
            elif do == "waterfall":
                s.update(width=max(2, min(40, int(s.get("width") or 8))), height=max(3.0, min(20.0, float(s.get("height") or 8))))
            else:
                if s.get("from_map") not in self.mp_entries_stu or s.get("what") not in ("tall", "small"):
                    raise ValueError(f"step {i}: plant needs from_map (a number of the list) and what (tall or small)")
                if not self.map_decorations(s["from_map"])[s["what"]]:
                    raise ValueError(f"step {i}: map {s['from_map']} has no {s['what']} things that stand alone; take another map")
                s.update(count=max(1, min(300, int(s.get("count") or 10))), radius=max(2, min(200, int(s.get("radius") or 15))))
            out.append(s)
        return out

    def map_step_do(self, s: dict, seed: int = 1) -> None:
        if s["do"] == "season":
            self.map_season(s["season"])
        elif s["do"] == "light":
            self.map_light(s["light"])
        elif s["do"] == "pond":
            self.water_pond(s["x"], s["y"], s["width"], s["depth"], True, s["look"])
        elif s["do"] == "waterfall":
            self.water_fall(s["x"], s["y"], s["width"], s["height"])
        else:
            self.map_plant(s["from_map"], s["what"], s["count"], s["x"], s["y"], s["radius"], seed)

    def map_step_words(self, s: dict) -> str:
        if s["do"] == "season":
            return T("Season") + ": " + T(season.SEASONS[s["season"]])
        if s["do"] == "light":
            return T("Light") + ": " + T(maps.MOODS[s["light"]][0])
        if s["do"] == "pond":
            return f"{T('pond')}  {s['width']} × {s['depth']}  ({s['x']}, {s['y']})  ·  {T(s['look'])}"
        if s["do"] == "waterfall":
            return f"{T('waterfall')}  {s['width']} × {s['height']:g}  ({s['x']}, {s['y']})"
        return f"{s['count']} × {T('trees and tall things' if s['what'] == 'tall' else 'flowers, stones, small things')}  ·  {self._map_name(s['from_map']) or s['from_map']}  ({s['x']}, {s['y']}; {s['radius']})"

    def open_ai_map(self, send=None):
        if not self._need_map(True):
            return None
        win = self._ai_window("Furnish this map from a description", "Say what the place should be like, for example “a quiet village green in autumn with a pond and birches”. The AI proposes steps; untick what you do not want, then apply. "
                              "Your words, a small plan of the map and the names of the maps are sent - no files and no pictures.", "860x700")
        tree = self.tree(win.box, ("step",), (780,), icon_col=False)
        st = {"steps": [], "on": [], "undo": 0, "map": self.mp_id}

        def use(_name, x):
            st["steps"] = self._on_main(lambda: self.map_steps_check(x["steps"]), 120)
            return "The user sees the list now."

        def start():
            marks = [("P" if k == "portals" else "N", o["x"], o["y"]) for k, _i, o in world.on_map(self._world() or world.EMPTY, self.mp_id) if k in ("portals", "npcs")]
            names = "; ".join(f"{m} {n}" for m in sorted(self.mp_entries_stu)[:700] if (n := str(self._map_name(m) or "")))
            note = aidraw.plan_of(self.mp_cells, marks) + f"\n\nThis map is number {self.mp_id}, {self._map_name(self.mp_id) or 'without a name'}. Maps to take things from: {names[:14000]}"
            from .gui_water import LOOKS
            return assistant.Talk("", "", use, note, system=aidraw.MAP_SYSTEM, tools=aidraw.map_tools(maps.MOODS, LOOKS, season.SEASONS), **({"send": send} if send else {}))

        def show(fresh=True):
            if fresh:
                st["on"] = [True] * len(st["steps"])
            tree.delete(*tree.get_children())
            for i, s in enumerate(st["steps"]):
                tree.insert("", "end", iid=str(i), values=(("✓  " if st["on"][i] else "✗  ") + self.map_step_words(s),), tags=("odd",) if i % 2 else ())

        def flip(*_):
            for i in tree.selection():
                st["on"][int(i)] = not st["on"][int(i)]
            show(False)

        def apply():
            if self.mp_id != st["map"]:
                win.out.configure(text=T("Another map is open now. Open this window again."), fg=G.RED)
                return None
            before, bad, n = len(self.mp_undo), [], 0
            for i, s in enumerate(st["steps"]):
                if st["on"][i]:
                    try:
                        self.map_step_do(s, i + 1)
                        n += 1
                    except (ValueError, OSError) as e:
                        bad.append(f"{self.map_step_words(s)}: {e}")
                    win.update_idletasks()
            st["undo"] = len(self.mp_undo) - before
            win.out.configure(text="\n".join([M(f"{n} steps are done. Look at the map in 3D, then press Save.")] + bad), fg=G.RED if bad else G.GREEN)
            return n

        def back():
            for _ in range(st["undo"]):
                self.map_undo()
            st["undo"] = 0
            win.out.configure(text=T("Taken back."), fg=G.DIM)
        win.start, win.got = start, show
        tree.bind("<Double-1>", flip)
        self.button(win.bar, "Apply", apply, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Take back", back, None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Look at it in 3D", self.open_map3d, None, "Small.TButton").pack(side="right")
        win.st, win.tree, win.flip, win.apply, win.back = st, tree, flip, apply, back
        return win
