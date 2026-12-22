"""Own pets and partners, and the skills of a class as a tree. App inherits PetsMixin."""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

from . import gamedata, gameedit, looktools, skilltools
from .i18n import M, T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class PetsMixin:
    PET_TOOLS = [("Own pet or partner…", "open_pet_maker"), ("Skills of a class as a tree…", "open_skill_tree")]

    # ------------------------------------------------------------------ 221
    def pet_boxes(self) -> dict[int, int]:
        """{pet or partner: the item that gives it}"""
        out: dict[int, int] = {}
        for v, it in self._all_shown("item").items():
            if it.get("type_id") == 5 and it.get("subtype") in (0, 1) and it.get("effect_value"):
                out.setdefault(int(it["effect_value"]), int(v))
        return out

    def make_pet(self, like: int, box: int | None, name: str, look: int | None = None, stars: int = 0, times: dict | None = None, speed: int = 0) -> tuple[int, int | None]:
        """A new pet from `like`, with the item that gives it. look: a monster whose looks it gets. -> (monster number, item number)"""
        path, dat = self.dat_file(self.kind_file("monster"))
        new = self._next_free("monster")
        snap = self.snap_record("monster", new)
        if not self.copy_record("monster", like, new, rename=lambda _lc, _old: name):
            raise ValueError(f"monster {like} does not exist")
        if look:
            dat.set(new, "SETTING", 2, dat.get(look, "SETTING", 2))
        if stars and 1 <= gamedata.num(dat.record(like), "PETINFO", 6) <= 5:
            dat.set(new, "PETINFO", 6, stars)
        shown, want = self._shown("monster", new), {}
        for k, fields in (("hp", ("hp",)), ("damage", ("damage_min", "damage_max")), ("defence", ("close_defence", "distance_defence", "magic_defence"))):
            f = float((times or {}).get(k, 1))
            if f != 1:
                want.update({x: max(1, round(shown[x] * f)) for x in fields if shown.get(x)})
        if speed:
            want["speed"] = speed
        if want:
            self._set_values("monster", new, want)
        self.mark_dirty(path, f"new pet {new}")
        self.push_undo(snap)
        item = None
        if box is not None:
            item = self._next_free("item")
            snap = self.snap_record("item", item)
            self.copy_record("item", box, item, rename=lambda _lc, _old: name)
            self._set_values("item", item, {"effect_value": new})
            self.push_undo(snap)
        return new, item

    def open_pet_maker(self):
        if not self._need_db():
            return None
        dat = self.dat_file(self.kind_file("monster"))[1]
        boxes = self.pet_boxes()
        have = [(v, k, s) for v, k, s in looktools.companions(dat)]
        win = self._form("Own pet or partner", "Pick a pet on the left to begin with. The new one gets its own number, its name in every language and an item that gives it. "
                         "How it fights and grows comes from the pet you picked; the server decides what a pet can learn.",
                         (("name", "Name", "", None), ("look", "Looks like monster number (empty = as it is)", "", None), ("stars", "Stars", 3, None),
                          ("hp", "HP ×", 1, None), ("damage", "Damage ×", 1, None), ("defence", "Defence ×", 1, None), ("speed", "Speed (0 = as it is)", 0, None)), "980x740")
        left = tk.Frame(win.box, bg=G.BG)
        left.pack(side="left", fill="both", expand=True)
        find = tk.StringVar()
        ttk.Entry(left, textvariable=find).pack(fill="x", pady=(0, 6))
        tree = self.tree(left, ("number", "name", "kind", "stars", "item"), (70, 200, 80, 90, 220), icon_col=False)
        pic = tk.Label(win.box, bg=G.PANEL, width=self.z(200), height=self.z(200), image=self.ic("looks", 24))
        pic.pack(side="left", padx=(12, 0), anchor="n")

        def fill(*_):
            tree.delete(*tree.get_children())
            q = find.get().strip().lower()
            for v, kind, stars in sorted(have, key=lambda r: (r[0] not in boxes, r[1], r[0])):
                name = self._mname(v)
                if not q or q == str(v) or q in name.lower():
                    tree.insert("", "end", iid=str(v), values=(v, name, T(kind), "★" * stars, f"{self._iname(boxes[v])} #{boxes[v]}" if v in boxes else T("no item")))

        def picked() -> int | None:
            return int(tree.selection()[0]) if tree.selection() else None

        def show(*_):
            t = win.v["look"].get().strip()
            v = int(t) if t.isdigit() else picked()
            p = self.monster_photo(v, 200) if v is not None else None
            pic.image = p
            pic.configure(image=p or self.ic("looks", 24))

        def chosen(_e=None):
            v = picked()
            if v is not None:
                stars = next(s for x, _, s in have if x == v)
                win.v["stars"].set(str(stars))
            show()

        def go():
            v, name = picked(), win.v["name"].get().strip()
            if v is None or not name:
                win.out.configure(text=T("Pick a pet on the left and give the new one a name."), fg=G.RED)
                return None
            look = win.v["look"].get().strip()
            n = {k: self._num(win, k, 1 if k in ("hp", "damage", "defence") else 0, whole=k in ("stars", "speed")) for k in ("stars", "hp", "damage", "defence", "speed")}
            if None in n.values() or not 0 <= n["stars"] <= 5 or not 0 <= n["speed"] <= 59 or min(n["hp"], n["damage"], n["defence"]) <= 0 or look and look not in dat.index:
                win.out.configure(text=T("One of the numbers cannot be used: stars 0 to 5, speed 0 to 59, the others above 0."), fg=G.RED)
                return None
            new, item = self.make_pet(v, boxes.get(v), name, int(look) if look else None, n["stars"], n, n["speed"])
            self.refresh_records("monster", [new])
            if item is not None:
                self.refresh_records("item", [item])
            have.append((new, next(k for x, k, _ in have if x == v), n["stars"]))
            if item is not None:
                boxes[new] = item
            fill()
            win.out.configure(fg=G.GREEN, text=M(f"{name} is monster {new}, the item that gives it is {item}. Press Save to write the files.") if item is not None else
                              M(f"{name} is monster {new}. The pet you picked has no item, so give it with your server."))
            return new, item
        find.trace_add("write", fill)
        win.v["look"].trace_add("write", show)
        self._name_hint(win, "look", self._mname)
        tree.bind("<<TreeviewSelect>>", chosen)
        self.button(win.bar, "Make it", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        fill()
        win.go, win.tree, win.have, win.pic = go, tree, have, pic
        return win

    # ------------------------------------------------------------------ 220
    def skill_tree(self, owner: int) -> dict:
        """{"nodes": [{id, name, level, row, col, icon, type}], "lines": [(from, to)]}"""
        dat = self.dat_file(self.kind_file("skill"))[1]
        rows = {}
        for v in skilltools.owners(dat).get(owner, []):
            rec = dat.record(v)
            s = gameedit.KINDS["skill"]["fn"](rec)
            e = rec.get("EFFECT") or []
            rows[int(v)] = dict(s, icon=int(e[0]) if e and e[0].isdigit() else 0)
        kids: dict[int, list[int]] = {}
        for v, s in rows.items():
            up = s["upgrade_of"]
            kids.setdefault(up if up in rows and up != v else 0, []).append(v)
        order = lambda v: (rows[v]["skill_type"] != 1, rows[v]["level"], v)  # noqa: E731
        nodes, lines, seen, at = [], [], set(), 0

        def put(v, row, depth):
            nonlocal at
            seen.add(v)
            s = rows[v]
            nodes.append({"id": v, "name": self._any_name("skill", v) or f"#{v}", "level": s["level"], "row": row, "col": depth, "icon": s["icon"], "type": s["skill_type"]})
            first = True
            for k in sorted(kids.get(v, []), key=order):
                if k in seen:
                    continue
                if not first:
                    at += 1
                lines.append((v, k))
                put(k, row if first else at, depth + 1)
                first = False
        for v in sorted(kids.get(0, []), key=order) + sorted(rows, key=order):
            if v not in seen:                                # the second list: a ring of upgrades hangs on nothing
                put(v, at, 0)
                at += 1
        return {"nodes": nodes, "lines": lines}

    def open_skill_tree(self, owner: int | None = None):
        if not self._need_db():
            return None
        self.__dict__.pop("_name_fns", None)
        _, labels, keys = self._owner_list()
        first = labels[keys.index(owner)] if owner in keys else labels[min(1, len(labels) - 1)]
        win = self._form("Skills of a class as a tree", "A line leads from a skill to the ones that replace or strengthen it. The number is the level at which it can be learned: turn the wheel with Ctrl over a skill "
                         "to change it. Click a skill to edit everything else.", (("who", "Class or card", first, labels),), "1120x740")
        cv = tk.Canvas(win.box, bg=G.PANEL, highlightthickness=0)
        sx, sy = ttk.Scrollbar(win.box, orient="horizontal", command=cv.xview), ttk.Scrollbar(win.box, orient="vertical", command=cv.yview)
        cv.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        cv.pack(fill="both", expand=True)
        for ev, by in (("<Button-4>", -2), ("<Button-5>", 2)):
            cv.bind(ev, lambda _e, by=by: cv.yview_scroll(by, "units"))
        cv.bind("<MouseWheel>", lambda e: cv.yview_scroll(-e.delta // 120, "units"))
        st = {"tree": None, "pics": []}
        W, H = self.z(236), self.z(52)

        def draw(*_):
            cv.delete("all")
            st["pics"] = []
            t = st["tree"] = self.skill_tree(keys[labels.index(win.v["who"].get())])
            pos = {n["id"]: (10 + n["col"] * W, 10 + n["row"] * H) for n in t["nodes"]}
            for a, b in t["lines"]:
                (x0, y0), (x1, y1) = pos[a], pos[b]
                cv.create_line(x0 + W - 24, y0 + 20, x1 - 14, y0 + 20, x1 - 14, y1 + 20, x1, y1 + 20, fill=G.DIM, arrow="last", smooth=False)
            for n in t["nodes"]:
                x, y = pos[n["id"]]
                tag = f"n{n['id']}"
                cv.create_rectangle(x, y, x + W - 22, y + 42, fill=G.FIELD, outline=G.ACCENT if n["type"] == 1 else G.LINE, tags=(tag, "node"))
                p = self.icon_picture(n["icon"]) if n["icon"] else None
                if p:
                    img = self.photo(*p, 32)
                    st["pics"].append(img)
                    cv.create_image(x + 20, y + 21, image=img, tags=(tag, "node"))
                cv.create_text(x + 40, y + 21, text=n["name"], anchor="w", width=W - 100, fill=G.TEXT, font=(G.UI, 8), tags=(tag, "node"))
                cv.create_text(x + W - 30, y + 21, text=str(n["level"]), anchor="e", fill=G.ACCENT, font=(G.UI, 10, "bold"), tags=(tag, "node"))
            cv.configure(scrollregion=(0, 0, 20 + (max((n["col"] for n in t["nodes"]), default=0) + 1) * W, 20 + (max((n["row"] for n in t["nodes"]), default=0) + 1) * H))
            kinds = [n["type"] for n in t["nodes"]]
            win.out.configure(fg=G.TEXT, text=M(f"{len(kinds)} skills, {sum(k == 1 for k in kinds)} of them on the skill bar"))

        def node(e):
            for i in cv.find_overlapping(cv.canvasx(e.x), cv.canvasy(e.y), cv.canvasx(e.x), cv.canvasy(e.y)):
                for t in cv.gettags(i):
                    if t[:1] == "n" and t[1:].isdigit():
                        return int(t[1:])
            return None

        def click(e):
            v = node(e)
            if v is not None:
                self.open_editor("skill", str(v))

        def set_level(v, level):
            snap = self.snap_record("skill", v)
            self._set_values("skill", v, {"level": level})
            self.push_undo(snap)
            self.refresh_records("skill", [v])

        def turn(e, by):
            v = node(e)
            if v is not None:
                now = next(n["level"] for n in st["tree"]["nodes"] if n["id"] == v)
                set_level(v, max(0, min(99, now + by)))
                at = cv.yview()[0]
                draw()
                cv.yview_moveto(at)
            return "break"
        cv.bind("<Button-1>", click)
        cv.bind("<Control-MouseWheel>", lambda e: turn(e, 1 if e.delta > 0 else -1))
        cv.bind("<Control-Button-4>", lambda e: turn(e, 1))
        cv.bind("<Control-Button-5>", lambda e: turn(e, -1))
        win.v["who"].trace_add("write", draw)
        self.button(win.bar, "Draw again", draw, None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        draw()
        win.draw, win.st, win.set_level, win.cv = draw, st, set_level, cv
        return win
