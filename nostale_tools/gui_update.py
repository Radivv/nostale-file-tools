"""Stage 10 of the night plan: what a game update brought (pictures and maps included), the notice about it, two
clients next to each other, the minimap and light pictures of a map, whole maps from client to client.
App inherits UpdateMixin.
"""
from __future__ import annotations

import os
import re
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog

from . import datedit, gameedit, i18n, mapbox, mappics, maps, models, names, news, nos, patchguard, transfer, versions, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

PICTURES = {mappics.MINIMAP: "Minimap", mappics.GROUND: "Light on the ground",
            mappics.PEOPLE: "Light on players and monsters"}
STATES = {"new": "added", "changed": "modified", "gone": "taken away"}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class UpdateMixin:
    UPDATE_TOOLS = [("New in the game…", "open_news"), ("Two clients side by side…", "open_countries"),
                    ("Pictures of the map (minimap, light)…", "open_map_pictures"),
                    ("Save the whole map to a file…", "map_box_save"), ("Put in a map from a file…", "map_box_load")]

    # ------------------------------------------------------------------ 32 + 34: news after an update
    def game_files(self) -> dict[str, str]:
        """The text files as the game shipped them; where an update wrote a fresh file over yours, that one counts."""
        data_dir = self.game_path
        files = versions.originals(data_dir)
        for name in patchguard.replaced(G.CACHE, data_dir):
            if name in files:
                files[name] = os.path.join(data_dir, name)
        return files

    def versions_check(self) -> dict | None:
        """(in a thread) Keep the game version when it is not the newest kept one. Returns its info when it is new."""
        data_dir, store = self.game_path, self.versions_store()
        files, have = self.game_files(), versions.listing(store)
        lists = news.contents(data_dir, set(patchguard.replaced(G.CACHE, data_dir)))
        if not have:
            return versions.take(data_dir, store, "first start", files, lists)
        # a file this program wrote and that has no original next to it says nothing about an update
        own = patchguard.own_without_backup(G.CACHE, data_dir)
        old = have[0]["path"]
        texts = [n for n, p in files.items() if n not in own and not versions.same(p, os.path.join(old, n))]
        before = news.kept(old)
        pics = [n for n in lists if before is not None and n not in own and before.get(n) != lists[n]]
        if before is None and not texts:
            news.keep(old, lists)                       # kept by an older version of the program: add the list
            return None
        if not texts and not pics:
            return None
        return versions.take(data_dir, store, "game update", files, lists, force=True)

    def versions_auto(self) -> None:
        """At start: keep the first version, and a new one whenever the files of the game are different."""
        if not os.path.isdir(self.game_dir.get()) or getattr(self, "_testing", False):
            return
        self.run_bg("versions", self.versions_check)

    def _done_versions(self, result, err) -> None:
        if result and not err:
            self.status.set(T("The game was updated - see what is new and check your mod (Home page).")
                            if result.get("note") == "game update" else
                            M(f"Game version kept for later comparisons ({result['time']})"))
            self.last_edited_draw()

    def news_waiting(self) -> dict | None:
        """The newest kept version when it came with an update nobody has looked at yet."""
        have = versions.listing(self.versions_store()) if os.path.isdir(self.game_dir.get()) else []
        if len(have) > 1 and have[0].get("note") == "game update" and \
                self.settings().get("news_seen", {}).get(self._client_key()) != have[0]["time"]:
            return have[0]
        return None

    def news_rows(self, old: str, new: str) -> list[tuple]:
        """(what, state, number, name, archive) between two kept versions."""
        file_kind = {info["file"].lower(): (k, info["title"]) for k, info in gameedit.KINDS.items()}
        rows = []
        for ch in versions.diff(old, new):
            kind = file_kind.get(ch["file"].lower())
            if not kind or ch["type"] != "record":
                continue
            state = STATES["new" if ch["old"] is None else "gone" if ch["new"] is None else "changed"]
            try:
                name = (self.name_fn(kind[0])(str(ch["key"])) or "").replace("^", " ")
            except Exception:  # noqa: BLE001
                name = ""
            rows.append((T(kind[1]), T(state), ch["key"], name, ch["archive"]))
        a, b = news.kept(old), news.kept(new)
        icons = self._icon_names() if self.db else {}
        for label, state, number, arc in news.diff(a, b) if a and b else []:
            name = self._map_name(number) if label == "map" else ", ".join(icons.get(str(number), [])[:3]) \
                if label == "item icon" else ""
            rows.append((T(label), T(STATES[state]), number, name, arc))
        first = {T(w): i for i, w in enumerate(STATES.values())}
        return sorted(rows, key=lambda r: first.get(r[1], 3))

    def open_news(self):
        if not os.path.isdir(self.game_dir.get()):
            messagebox.showinfo("New in the game", "Pick the game folder first.")
            return None
        have = versions.listing(self.versions_store())
        rows = self.news_rows(have[1]["path"], have[0]["path"]) if len(have) > 1 else []
        win = self._list_window("New in the game", "What the last update of the game added, changed or took away: records, and "
                                "also icons, maps, monster pictures, models and textures. Double-click shows it.",
                                ("what", "state", "number", "name", "file"), (150, 90, 90, 300, 140), rows)
        win.geometry("1000x640")
        if len(have) < 2:
            text = "Only one version of the game is kept so far. After the next update the list shows what is new."
        elif news.kept(have[1]["path"]) is None:
            text = "The older version was kept without the list of its pictures, so only records are compared this time."
        elif not rows:
            text = "No differences."
        else:
            text = ""
        win.note = tk.Label(win, text=T(text) if text else M(f"From {have[1]['time'][:10]} to {have[0]['time'][:10]}"),
                            bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w")
        win.note.pack(side="bottom", fill="x", padx=16)

        def go(_e=None):
            sel = win.tree.selection()
            return self.news_show(rows[int(sel[0])]) if sel else None

        def check():
            if have:
                self._setting_in("news_seen", self._client_key(), have[0]["time"])
                self.last_edited_draw()
            return self.check_problems()
        win.tree.bind("<Double-1>", go)
        self.button(win.bar, "Show it", go, "search", "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Check my mod…", check, "ok", "Accent.TButton").pack(side="right")
        win.go, win.check = go, check
        if have:
            self._setting_in("news_seen", self._client_key(), have[0]["time"])
            self.last_edited_draw()
        return win

    def _setting_in(self, group: str, key: str, value) -> None:
        cur = dict(self.settings().get(group, {}))
        cur[key] = value
        self.settings()[group] = cur
        self.settings_save()

    def news_show(self, row) -> bool:
        """Open the place in the program where a line of the news can be seen."""
        label, _state, number, _name, arc = row
        for kind, info in gameedit.KINDS.items():
            if label == T(info["title"]):
                if info["cat"] and self.db:
                    self.jump(info["cat"], str(number))
                    return True
                return False
        if label == T("map"):
            self.show("maps")
            if number in self.mp_entries_stu:
                self.map_open(number)
            return True
        kind = next((k for k, w in zlibnos.KINDS.items() if arc.startswith(w)), 0)
        if kind in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS:
            self._ga_want = str(number)
            self.show("gallery")
            self.gallery_open(arc)
            return True
        self.open_archive(self.gpath(arc))
        self.show("explorer")
        return True

    # ------------------------------------------------------------------ 35: two clients (countries)
    def client_tables(self, folder: str, lang: str) -> dict[str, tuple]:
        """{kind: (DatFile, LangFile | None)} of a client that is not open."""
        gtd = {e.name.lower(): e for e in nos.read_archive(os.path.join(folder, "NSgtdData.NOS"))}
        found = {m[1].lower(): f for f in os.listdir(folder) if (m := re.match(r"NSlangData_(\w+)\.NOS$", f, re.I))}
        code = lang if lang in found else next(iter(sorted(found)), "")
        texts = {e.name.lower(): e for e in nos.read_archive(os.path.join(folder, found[code]))} if code else {}
        out = {}
        for kind, info in gameedit.KINDS.items():
            e = gtd.get(info["file"].replace("{lang}", code or "uk").lower())
            if e is None:
                continue
            t = texts.get(f"_code_{code}_{info['table']}.txt".lower())
            lf = datedit.LangFile(nos.decode(t), names.ENCODINGS.get(code, "cp1252")) if t is not None else None
            out[kind] = (datedit.DatFile(nos.decode(e)), lf)
        return out

    @staticmethod
    def _table_name(kind: str, dat, lf, vnum) -> str:
        try:
            nk, dk = gameedit.text_keys(kind, dat.record(vnum))
            return (lf.get(dk if kind == "quest" and dk else nk) if lf else "").replace("[n]", " ").replace("^", " ")
        except Exception:  # noqa: BLE001
            return ""

    def countries_rows(self, other: str) -> list[tuple]:
        """(kind, number, name here, name there, state) for every record only one client has or both have differently."""
        self.flush_pending()
        lang = self.db_lang or "uk"
        mine, theirs = self.client_tables_open(lang), self.client_tables(other, lang)
        rows = []
        for kind in gameedit.KINDS:
            if kind not in mine or kind not in theirs:
                continue
            (a, la), (b, lb) = mine[kind], theirs[kind]
            title = T(gameedit.KINDS[kind]["title"])
            for v, state in transfer.candidates(kind, b, a):
                rows.append((title, v, self._table_name(kind, a, la, v) if state != "new" else "",
                             self._table_name(kind, b, lb, v), T("only there" if state == "new" else "different")))
            for v, state in transfer.candidates(kind, a, b):
                if state == "new":
                    rows.append((title, v, self._table_name(kind, a, la, v), "", T("only here")))
        return rows

    def client_tables_open(self, lang: str) -> dict[str, tuple]:
        out = {}
        for kind, info in gameedit.KINDS.items():
            try:
                out[kind] = (self.dat_file(self.kind_file(kind))[1], self.lang_file(lang, info["table"])[1])
            except FileNotFoundError:
                continue
        return out

    def open_countries(self, other: str | None = None):
        if not self._need_db():
            return None
        other = other or filedialog.askdirectory(title="NostaleData folder of the other client (another country or version)")
        if not other:
            return None
        if os.path.isdir(os.path.join(other, "NostaleData")):
            other = os.path.join(other, "NostaleData")
        if not os.path.isfile(os.path.join(other, "NSgtdData.NOS")):
            messagebox.showerror("Not found", "There is no NSgtdData.NOS in this folder. Pick a NostaleData folder.")
            return None
        rows = self.countries_rows(other)
        win = self._list_window("Two clients side by side", "Items, monsters, skills, quests and the rest that only one of the two "
                                "clients has, or that both have in a different way. Good for clients of two countries.",
                                ("what", "number", "name here", "name there", "state"), (110, 80, 260, 260, 100), rows)
        win.geometry("1000x640")
        count = {s: sum(r[4] == T(s) for r in rows) for s in ("only here", "only there", "different")}
        tk.Label(win, text=M(f"Only here: {count['only here']}   ·   only there: {count['only there']}   ·   "
                             f"different: {count['different']}"), bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w").pack(
            side="bottom", fill="x", padx=16)
        tk.Label(win, text=other, bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w").pack(side="bottom", fill="x", padx=16)

        def go(_e=None):
            sel = win.tree.selection()
            if sel and rows[int(sel[0])][4] != T("only there"):
                self.news_show((rows[int(sel[0])][0], "", rows[int(sel[0])][1], "", ""))
        win.tree.bind("<Double-1>", go)
        self.button(win.bar, "Take records from there…", lambda: self.take_records(other), "build", "Accent.TButton").pack(
            side="right", padx=8)
        win.count, win.go = count, go
        return win

    # ------------------------------------------------------------------ entries of the big archives
    def big_entry(self, name: str | None, key: int) -> bytes | None:
        """Data of one entry as it is now, unsaved changes included, without loading a big archive for it."""
        if not name:
            return None
        path = os.path.abspath(os.path.join(self.game_path, name))
        if path in self.cache:
            e = next((x for x in self.cache[path][1] if x.id == key), None)
            return e.data() if e else None
        try:
            return self._lookup().data(path, key)
        except (OSError, ValueError):
            return None

    def big_put(self, name: str, puts: dict[int, bytes], what: str) -> None:
        path, _kind, entries = self._read_any(os.path.join(self.game_path, name))
        by = {e.id: e for e in entries}
        for key, data in puts.items():
            e = by.get(key)
            if e is None:
                like = entries[0] if entries else None
                e = zlibnos.ZEntry(key, like.date if like else 0, len(data), 0, bool(like and like.compressed), b"")
                zlibnos.place(entries, e)
                by[key] = e
            elif os.path.basename(name).upper().startswith(("NSTP", "NSTU")):
                data = zlibnos.like_before(e.data(), data)
            zlibnos.set_data(e, data)
        for cache in ("_models", "_model_tex"):              # only what changed: reading all models again takes seconds
            have = self.__dict__.get(cache, {})
            for k in [k for k in have if k in puts or k & 0xFFFFFF in puts]:
                del have[k]
        for cache in ("_model_thumbs", "_model_col"):
            self.__dict__.pop(cache, None)
        self._model_ids = None
        self.mark_dirty(path, what)

    def texture_file(self, key: int) -> str | None:
        return mappics.file_of(self._model_files()[1], key)

    def geometry_file(self, key: int) -> str | None:
        files = self._model_files()[0]
        return files[key % len(files)] if len(files) == 4 else files[0] if files else None

    def map_texture(self, key: int) -> bytes | None:
        """A texture by its number, or by the number without the flags a few models keep in the top byte."""
        for k in (key, key & 0xFFFFFF) if key > 0xFFFFFF else (key,):
            data = self.big_entry(self.texture_file(k), k)
            if data is not None:
                return data
        return None

    # ------------------------------------------------------------------ 87: minimap and light
    def map_pic_get(self, base: int, mid: int | None = None):
        key = base + (self.mp_id if mid is None else mid)
        data = self.big_entry(self.texture_file(key), key)
        return zlibnos.image(7, data) if data else None

    def map_pic_put(self, base: int, w: int, h: int, rgba: bytes, mid: int | None = None, fmt: int = 1) -> bool:
        mid = self.mp_id if mid is None else mid
        key = base + mid
        name = self.texture_file(key)
        if not name:
            messagebox.showerror("Pictures of the map", M(f"The texture file NStpData{key % 32:02X}.NOS is not in the game "
                                                           f"folder, and this picture belongs into it."))
            return False
        old = self.big_entry(name, key)
        if old and zlibnos.image(7, old) and zlibnos.image(7, old)[:2] == (w, h) and old[4] == fmt:
            data = zlibnos.encode_image(7, old, w, h, rgba)
        else:
            data = zlibnos.texture(w, h, rgba, fmt)
        self.big_put(name, {key: data}, f"{PICTURES[base].lower()} of map {mid}")
        return True

    def map_minimap(self, how: str = "above") -> bytes | None:
        """A new minimap of the open map, 128 x 128: "above" from the 3D models, "cells" from the walk grid."""
        if how == "cells":
            return mappics.from_cells(self.mp_cells) if self.mp_cells else None
        scene = self.mp_scene
        b = scene.scene_bounds
        if self.mp_cells:
            size = (self.mp_cells.w / maps.CELLS_PER_UNIT, self.mp_cells.h / maps.CELLS_PER_UNIT)
        else:
            size = (b[3], b[5])
        w, h, px, _ = self.map_top_view(scene, 384 / max(size), (0, b[1], 0, size[0], b[4], size[1]))
        px = mappics.on_black(mappics.square(w, h, px))
        light = self.map_pic_get(mappics.GROUND)
        return mappics.lit(px, mappics.SIDE, size, light, (b[0], b[2], b[3], b[5])) if light else px

    def map_shadows(self) -> bytes:
        """Soft shadows under everything that stands on the open map."""
        b = self.mp_scene.scene_bounds
        things = []
        for n, _, _ in self.mp_scene.objects():
            x0, y0, z0, x1, y1, z1 = n.bounds
            if y1 - y0 < 0.4 or x1 - x0 > maps.MAX_BLOCK or z1 - z0 > maps.MAX_BLOCK:
                continue                                            # flat, or a piece of the ground
            m = self.model_get(self.mp_scene.model_key(n))
            keep = (1 - maps.KEEP.get(models.shape_of(m), 0.6)) / 2 if m is not None and m.objects else 0.15
            dx, dz = (x1 - x0) * keep, (z1 - z0) * keep
            things.append((x0 + dx, z0 + dz, x1 - dx, z1 - dz))
        return mappics.shadows(things, (b[0], b[2], b[3], b[5]))

    def map_pictures_copy(self, src: int, new: int) -> int:
        """A copied map gets the minimap and light of the map it was made from."""
        n = 0
        for base in mappics.ALL:
            data, name = self.big_entry(self.texture_file(base + src), base + src), self.texture_file(base + new)
            if data and name:
                self.big_put(name, {base + new: data}, f"{PICTURES[base].lower()} of map {new}")
                n += 1
        return n

    def map_pictures_turn(self, quarter_turns: int) -> int:
        """The minimap and the light turn with the map. The light on people is a view of the camera, which does not turn: it
        becomes one even light in its average colour."""
        n = 0
        for base in mappics.ALL:
            pic = self.map_pic_get(base)
            if not pic or not pic[0]:
                continue
            w, h, px = pic
            if base == mappics.PEOPLE:
                w, h, px = 16, 16, mappics.even(mappics.average(px))
            elif base == mappics.GROUND:
                w, h, px = mappics.turn(w, h, mappics.upside_down(w, h, px), quarter_turns)
                px = mappics.upside_down(w, h, px)
            else:
                w, h, px = mappics.turn(w, h, px, quarter_turns)
            n += self.map_pic_put(base, w, h, px, fmt=1 if base != mappics.GROUND else 2)
        return n

    def map_fit_light(self) -> bool:
        """Older versions moved the box the light lies on when an object was put outside of it; this puts it right."""
        if not self.mp_scene.fit_light():
            return False
        self._map_commit("light over the ground")
        return True

    def open_map_pictures(self):
        if not self._need_map():
            return None
        mid = self.mp_id
        win = self.tool_window("Pictures of the map", "1010x560")
        tk.Label(win, text=T("Pictures of the map") + f"   ·   {self._map_name(mid)}  #{mid}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The game keeps three pictures for every map: the minimap, the light and shadows on the ground "
                             "(upside down), and the light that falls on players and monsters. A new map without them has "
                             "no minimap and no shadows."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=960,
                 justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=10)
        win.labels, win.photos = {}, {}

        def draw():
            for base, lab in win.labels.items():
                name = self.texture_file(base + mid)
                pic = self.map_pic_get(base, mid)
                img = self.photo(*pic, self.z(256)) if pic and pic[0] else None
                win.photos[base] = img
                text = "" if img else T("not there yet") if name else \
                    M(f"NStpData{(base + mid) % 32:02X}.NOS is not in the game folder")
                lab.configure(image=img or self.ic("image", 24), text=text, compound="top")

        def put(base, rgba, side, fmt=1):
            ok = bool(rgba) and self.map_pic_put(base, side, side, rgba, mid, fmt)
            draw()
            return ok

        def minimap(how):
            try:
                self.busy(True, T("Drawing the minimap…"))
                self.update_idletasks()
                return put(mappics.MINIMAP, self.map_minimap(how), mappics.SIDE)
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Minimap", str(e), parent=win)
                return False
            finally:
                self.busy(False)

        def light(base):
            return put(base, self.map_shadows(), 256, 3)

        def even(base):
            rgb = colorchooser.askcolor(color="#ebebe1", parent=win)[0]
            return bool(rgb) and put(base, mappics.even(tuple(int(c) for c in rgb)), 16)

        def save(base, path=None):
            pic = self.map_pic_get(base, mid)
            if not pic:
                return None
            path = path or filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")],
                                                        initialfile=f"map{mid}_{PICTURES[base].split()[0].lower()}.png")
            if path:
                with open(path, "wb") as f:
                    f.write(zlibnos.png(*pic))
            return path

        def replace(base, pic=None):
            pic = pic or self.read_picture_file("Picture for the map")
            if not pic:
                return False
            old = self.map_pic_get(base, mid)
            side = max(old[:2]) if old else mappics.SIDE if base == mappics.MINIMAP else 256
            return put(base, mappics.square(*pic, side), side)

        def from_map(other=None):
            other = other if other is not None else simpledialog.askinteger(
                T("Pictures of the map"), T("Take the three pictures from which map (number)?"), parent=win)
            n = self.map_pictures_copy(other, mid) if other is not None and other != mid else 0
            draw()
            return n
        for base, title in PICTURES.items():
            col = self.card(body)
            col.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(col, text=T(title), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10, "bold")).pack(pady=(10, 4))
            lab = tk.Label(col, bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(240))
            lab.pack(expand=True)
            win.labels[base] = lab
            acts = [("Draw from above", lambda: minimap("above")), ("From the walk grid", lambda: minimap("cells"))] \
                if base == mappics.MINIMAP else \
                [("Shadows from the objects", lambda b=base: light(b))] if base == mappics.GROUND else []
            if base != mappics.MINIMAP:
                acts.append(("One even light…", lambda b=base: even(b)))
            row = tk.Frame(col, bg=G.PANEL)
            row.pack(pady=(4, 0))
            for text, fn in acts:
                self.button(row, text, fn, None, "Small.TButton").pack(side="left", padx=3)
            row = tk.Frame(col, bg=G.PANEL)
            row.pack(pady=(6, 10))
            self.button(row, "Replace…", lambda b=base: replace(b), None, "Small.TButton").pack(side="left", padx=3)
            self.button(row, "Save PNG…", lambda b=base: save(b), None, "Small.TButton").pack(side="left", padx=3)
        self.button(bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        if not self.mp_scene.light_fits():
            fit = self.button(bar, "The light lies beside the ground - put it right", lambda: (self.map_fit_light(), fit.destroy()),
                              "warn", "Accent.TButton")
            fit.pack(side="left", padx=12)
        self.button(bar, "Take all three from another map…", from_map, None, "Small.TButton").pack(side="right")
        win.minimap, win.light, win.save, win.replace, win.from_map, win.draw = minimap, light, save, replace, from_map, draw
        draw()
        return win

    # ------------------------------------------------------------------ 94: a whole map between clients
    def map_names_of(self, mid: int) -> dict[str, str]:
        """The name of a map in every language the client has."""
        path, e = self._entry(self.gpath("NSgtdData.NOS"), "MapIDData.dat")
        if e is None:
            return {}
        self.flush_pending(path)
        key = maps.name_key(nos.decode(e).decode("latin-1"), mid)
        out = {}
        for lc, _ in G.LANGS:
            lf = self.lang_file(lc, "MapIDData")[1]
            if key and lf is not None and lf.raw(key) is not None:
                out[lc] = lf.get(key)
        return out

    def map_box_save(self, path: str | None = None) -> str | None:
        if not self._need_map():
            return None
        mid = self.mp_id
        path = path or filedialog.asksaveasfilename(defaultextension=".ntmap", filetypes=[("Map", "*.ntmap")],
                                                    initialfile=f"map_{mid}.ntmap")
        if not path:
            return None
        self.busy(True, T("Collecting the map, its models and textures…"))
        self.update_idletasks()
        try:
            data, info = mapbox.pack(mid, self.map_names_of(mid), self.mp_scene.to_bytes(),
                                     self.mp_cells.to_bytes() if self.mp_cells else None,
                                     lambda k: self.big_entry(self.geometry_file(k), k), self.map_texture)
        finally:
            self.busy(False)
        with open(path, "wb") as f:
            f.write(data)
        text = M(f"Map {mid} saved with {info['models']} models and {info['textures']} textures")
        if info["missing"]:
            text += "   ·   " + M(f"not found in this client: {len(info['missing'])}")
        self.status.set(text)
        self.map_box_info = info
        return path

    def map_box_load(self, path: str | None = None, new: int | None = None) -> int | None:
        if not self._need_map():                               # the new line in the list of maps is made like this one
            return None
        path = path or filedialog.askopenfilename(title="Map file", filetypes=[("Map", "*.ntmap")])
        if not path:
            return None
        try:
            with open(path, "rb") as f:
                box = mapbox.read(f.read())
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Map file", str(e))
            return None
        info, want = box["info"], int(box["info"].get("map", 0))
        used = set(self.mp_entries_stu) | set(self.mp_entries_tc)
        if new is None:
            new = simpledialog.askinteger(T("Put in a map from a file"), T("Number of the new map:"), parent=self,
                                                 initialvalue=want if want not in used else max(used) + 1)
        if new is None:
            return None
        if new in used:
            messagebox.showerror("Map file", "This map number is taken - use a free one.")
            return None
        look, folder = self._lookup(), self.game_path
        def numbers(files):
            for f in files:
                p = os.path.abspath(os.path.join(folder, f))
                yield from (e.id for e in self.cache[p][1]) if p in self.cache else look.table(p)
        tables = [set(numbers(files)) for files in self._model_files()]
        plan = mapbox.fit(box, lambda k: self.big_entry(self.geometry_file(k), k),
                          lambda k: self.big_entry(self.texture_file(k), k), *tables)
        lost = [k for k in plan["models"] if not self.geometry_file(k)] + [k for k in plan["textures"] if not
                                                                           self.texture_file(k)]
        if lost and not messagebox.askyesno("Map file", f"{len(lost)} models or textures cannot be put in, because the archive "
                                            f"they belong into is not in the game folder.\n\nPut the map in anyway?"):
            return None
        lang_names = info.get("names", {})
        name = lang_names.get(self.db_lang or "uk") or next(iter(lang_names.values()), f"Map {new}")
        src = self.mp_id
        self._map_pictures_off = True
        try:
            self.new_map(src, new, name)
        finally:
            self._map_pictures_off = False
        key = None
        for lc, text in lang_names.items():                      # new_map gave every language the same name
            path, lf = self.lang_file(lc, "MapIDData") if lc in dict(G.LANGS) else (None, None)
            key = key or maps.name_key(nos.decode(self._entry(self.gpath("NSgtdData.NOS"), "MapIDData.dat")[1]).decode(
                "latin-1"), new)
            if lf is not None and key:
                try:
                    lf.set(key, text)
                except UnicodeEncodeError:
                    lf.set(key, datedit.plain(text, lf.encoding))
                self.mark_dirty(path, f"name of map {new}")
        zlibnos.set_data(self.mp_entries_stu[new], plan["scene"])
        if box["cells"] is not None and new in self.mp_entries_tc:
            zlibnos.set_data(self.mp_entries_tc[new], box["cells"])
        for group, where, what in (("models", self.geometry_file, "models"), ("textures", self.texture_file, "textures")):
            files: dict[str, dict] = {}
            for k, data in plan[group].items():
                if where(k):
                    files.setdefault(where(k), {})[k] = data
            for name_, puts in files.items():
                self.big_put(name_, puts, f"{len(puts)} {what} of map {new}")
        for base, data in box["pictures"].items():
            if base in mappics.ALL and self.texture_file(base + new):
                self.big_put(self.texture_file(base + new), {base + new: data}, f"{PICTURES[base].lower()} of map {new}")
        self.map_open(new)
        self.status.set(M(f"Map {new} put in: {len(plan['models'])} models and {len(plan['textures'])} textures were new here "
                          f"({plan['renamed']} got another number) - press Save"))
        self.map_box_plan = plan
        return new
