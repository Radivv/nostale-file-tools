"""Effects of skills and buffs: a page that plays them, new ones in other colours, sizes and speeds, and other pictures in them.
App inherits EffectsMixin.
"""
from __future__ import annotations

import base64
import json
import os
import re
import struct
import sys
from tkinter import messagebox
from urllib.parse import unquote

from . import fxfile, i18n, map3d, mapbox, modelmake, models, pixels, zlibnos
from .effects_page import PAGE, WORDS
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
JSON = "application/json"
OWN = 0x4FC00000                          # pictures made here: a block of numbers the game does not use


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class EffectsMixin:
    EFFECT_TOOLS = [("Effects: play and change them…", "open_fx"), ("New effect out of pieces of others…", "open_fx_mix")]

    # ------------------------------------------------------------------ reading
    def effect_get(self, number: int):
        data = self.big_entry("NSeffData.NOS", number)
        try:
            return fxfile.Effect(data) if data else None
        except Exception:  # noqa: BLE001
            return None

    def effect_shape(self, key: int):
        cache = self.__dict__.setdefault("_effect_shapes", {})
        if key not in cache:
            data = self.big_entry("NStgeData.NOS", key)
            try:
                cache[key] = models.Model(data) if data else None
            except Exception:  # noqa: BLE001
                cache[key] = None
        return cache[key]

    def effect_picture_file(self, key: int) -> str | None:
        name = f"NStpeData{key % 8:02d}.NOS"
        return name if os.path.isfile(os.path.join(self.game_path, name)) else None

    def effect_picture(self, key: int):
        data = self.big_entry(self.effect_picture_file(key), key)
        try:
            return zlibnos.image(7, data) if data else None
        except Exception:  # noqa: BLE001
            return None

    def effect_users(self) -> dict[int, list[tuple[int, str]]]:
        """{effect: [(skill or buff, name)]} - skills: while casting and on the target, buffs: while they last."""
        out: dict[int, list] = {}
        for kind, cols, sign in (("skill", (1, 3), 1), ("buff", (0,), -1)):
            _, dat = self.dat_file(self.kind_file(kind))
            name = self.name_fn(kind) if self.db else (lambda v: "")
            for v in dat.vnums():
                e = dat.record(v).get("EFFECT") or []
                for c in cols:
                    if c < len(e) and e[c].isdigit() and int(e[c]) > 0:
                        row = (v if sign > 0 else 0, (name(v) or f"#{v}") + ("" if sign > 0 else f"  ({T('Buff')} {v})"))
                        have = out.setdefault(int(e[c]), [])
                        if row not in have:
                            have.append(row)
        return out

    # ------------------------------------------------------------------ the page
    def fx_ask(self, name: str, data):
        if name == "":
            boot = {"words": {k: T(v) for k, v in WORDS.items()}, "first": getattr(self, "_fx_first", 0),
                    "skill": getattr(self, "_fx_skill", "")}
            return "text/html; charset=utf-8", PAGE.replace(
                "/*BOOT*/null", json.dumps(boot, ensure_ascii=False).replace("<", "\\u003c")).encode()
        if name.startswith("list/"):
            return JSON, json.dumps(self._on_main(lambda: self.fx_list(unquote(name[5:]))), ensure_ascii=False).encode()
        if name.startswith("fx/"):
            return JSON, json.dumps(self._on_main(lambda: self.fx_data(int(name[3:]))), ensure_ascii=False).encode()
        if name.startswith("models/"):
            keys = [int(k) for k in name[7:].split(",") if k]
            meta, data_ = self._on_main(lambda: map3d.build_models(keys, self.effect_shape))
            head = json.dumps(meta).encode()
            head += b" " * (-(len(head) + 4) % 4)
            return "application/octet-stream", len(head).to_bytes(4, "little") + head + data_
        if name.startswith("tex/"):
            img = self._on_main(lambda: self.effect_picture(int(name[4:])))
            if not img or not img[0]:
                raise KeyError(name)
            return "image/png", zlibnos.png(*img[:3])
        if name == "op" and data is not None:
            return JSON, json.dumps(self._on_main(lambda: self.fx_op(data)), ensure_ascii=False).encode()
        raise KeyError(name)

    def _fx_numbers(self) -> list[int]:
        path = os.path.abspath(self.gpath("NSeffData.NOS"))
        return sorted(e.id for e in self.cache[path][1]) if path in self.cache else sorted(self._lookup().table(path))

    def fx_list(self, text: str) -> list[list]:
        q, users, out = text.strip().lower(), self.__dict__.get("_fx_users") or self.effect_users(), []
        self._fx_users = users
        for n in self._fx_numbers():
            names = [r[1] for r in users.get(n, [])]
            if not q or q == str(n) or any(q in x.lower() for x in names) or q.isdigit() and str(n).startswith(q):
                hit = next((x for x in names if q in x.lower()), names[0] if names else "")
                out.append([n, hit])
        if q:
            out.sort(key=lambda r: (str(r[0]) != q, not r[1], r[0]))
        else:
            out.sort(key=lambda r: (not r[1], r[0]))
        return out[:400]

    def fx_data(self, number: int) -> dict:
        fx = self.effect_get(number)
        if fx is None:
            raise ValueError(M(f"Effect {number} is not in the game files or cannot be read."))
        users = self.__dict__.get("_fx_users") or self.effect_users()
        return {"id": number, "names": [r for r in users.get(number, []) if r[0]] or users.get(number, []), "length": fx.length(),
                "shapes": fx.shapes(), "pictures": fx.pictures(self.effect_shape),
                "layers": [{"blend": x.blend, "shape": x.shape, "stands": x.stands, "part": x.part, "frames": x.frames, "rate": x.rate,
                            "steps": x.steps, "start": x.start, "length": x.length,
                            "tracks": [[[k, *(round(c, 5) if isinstance(c, float) else c for c in v)] for k, v in t]
                                       for t in x.tracks]} for x in fx.layers]}

    # ------------------------------------------------------------------ changing
    def effect_make(self, number: int, hue: float = 0, sat: float = 1, bri: float = 1, size: float = 1, tempo: float = 1,
                    new: int | None = None) -> int:
        """A new effect made from an old one, with pictures of its own when the colours change. Returns its number."""
        fx = self.effect_get(number)
        if fx is None:
            raise ValueError(M(f"Effect {number} is not in the game files or cannot be read."))
        have = set(self._fx_numbers())
        if new is None:
            new = max((n for n in have if n < 60000), default=0) + 1
            while new in have:
                new += 1
        if hue or sat != 1 or bri != 1:
            taken = set()
            for i in range(8):
                name = f"NStpeData{i:02d}.NOS"
                path = os.path.abspath(self.gpath(name))
                if os.path.isfile(path):
                    taken |= {e.id for e in self.cache[path][1]} if path in self.cache else set(self._lookup().table(path))
            swap, puts, at = {}, {}, OWN
            for p in fx.pictures(self.effect_shape):
                img = self.effect_picture(p)
                if not img or not img[0]:
                    continue
                while at in taken or not self.effect_picture_file(at):
                    at += 1
                    if at > OWN + 0xFFFFF:
                        raise ValueError(T("There are no free picture numbers."))
                taken.add(at)
                w, h, px = img[:3]
                old = self.big_entry(self.effect_picture_file(p), p)
                puts.setdefault(self.effect_picture_file(at), {})[at] = self._fx_encode(old, w, h, pixels.recolor(px, hue, sat, bri))
                swap[p] = at
            for name, rows in puts.items():
                self.big_put(name, rows, f"pictures of effect {new}")
            shapes: dict[int, int] = {}
            for x in fx.layers:                              # layers without a picture of their own show the one of the shape
                m = self.effect_shape(x.shape) if not x.tracks[4] and x.shape != fxfile.NONE else None
                used = sorted(m.textures() & set(swap)) if m is not None else []
                if len(used) == 1 and len(m.textures()) == 1:
                    x.tracks[4] = [(0, (used[0],))]
                elif used:
                    if x.shape not in shapes:
                        shapes[x.shape] = self._fx_shape_copy(x.shape, swap)
                    x.shape = shapes[x.shape]
            for x in fx.layers:
                x.tracks[4] = [(k, (swap.get(v[0], v[0]),)) for k, v in x.tracks[4]]
                row = []
                for k, (b, g, r, a) in x.tracks[3]:
                    r, g, b, _ = pixels.recolor(bytes((r, g, b, 255)), hue, sat, bri)
                    row.append((k, (b, g, r, a)))
                x.tracks[3] = row
        if size != 1:
            for x in fx.layers:
                own = any(x.tracks[t] for t in (5, 6, 7))    # a layer that hangs on a second place grows with that one
                x.tracks[6 if own else 1] = [(k, tuple(c * size for c in v)) for k, v in x.tracks[6 if own else 1] or
                                             [(0, (1.0, 1.0, 1.0))]]
                x.tracks[7 if own else 2] = [(k, tuple(c * size for c in v)) for k, v in x.tracks[7 if own else 2]]
        if tempo != 1:
            for x in fx.layers:
                x.start = round(x.start / tempo)
                x.length = round(x.length / tempo) if x.length > 0 else x.length
                x.rate = max(1, min(65535, round(x.rate * tempo)))
        fx.number = new
        self.big_put("NSeffData.NOS", {new: fx.to_bytes()}, f"new effect {new} (from {number})")
        self._fx_users = None
        self.status.set(M(f"New effect {new} made from effect {number} - give it to a skill, then Save"))
        return new

    def effect_mix(self, pieces: list[dict]) -> int:
        """One new effect out of several: [{"id", "after" (ms), "size", "tempo", "hue", "layers": [places] or None}]. Returns its number."""
        if not 1 <= len(pieces) <= 12:
            raise ValueError("nothing to do")
        for p in pieces:
            if self.effect_get(p["id"]) is None:
                raise ValueError(M(f"Effect {p['id']} is not in the game files or cannot be read."))
        have = set(self._fx_numbers())
        new = max((n for n in have if n < 60000), default=0) + 1
        layers, first = [], None
        for p in pieces:
            self.effect_make(p["id"], p.get("hue", 0), 1, 1, p.get("size", 1), p.get("tempo", 1), new=new)     # pictures in another colour get numbers of their own
            fx = self.effect_get(new)
            first = first or fx
            pick = p.get("layers")
            for i, x in enumerate(fx.layers):
                if pick is None or i in pick:
                    x.start = max(0, x.start) + round(p.get("after", 0))
                    layers.append(x)
        if not layers:
            raise ValueError(T("Nothing is left of these pieces."))
        first.layers = layers[:250]
        self.big_put("NSeffData.NOS", {new: first.to_bytes()}, f"new effect {new} out of {len(pieces)} pieces")
        self._fx_users = None
        return new

    def open_fx_mix(self):
        if not os.path.isfile(self.gpath("NSeffData.NOS")) or not os.path.isfile(self.gpath("NStgeData.NOS")):
            messagebox.showinfo("Effects", "The effect files (NSeffData, NStgeData, NStpeData00 to 07) are not in the game folder.")
            return None
        rows = [(f"{k}{i}", f"{T('Piece')} {i + 1}: {T(word)}", start, None) for i in range(4) for k, word, start in (
            ("id", "effect number", ""), ("after", "starts after (milliseconds)", 0), ("size", "size ×", 1), ("hue", "turn the colours (degrees)", 0), ("part", "only these layers (empty = all)", ""))]
        win = self._form("New effect out of pieces of others", "For example the flash of one skill, half a second later the explosion of another in blue. The number of an effect stands in the "
                         "effect window; its layers are counted there from 1. Then give the new effect to a skill in the same window.", rows, "900x860")
        for i in range(4):
            def hint(*_, i=i):
                t = win.v[f"id{i}"].get().strip()
                fx = self.effect_get(int(t)) if t.isdigit() else None
                who = [n for _, n in self.effect_users().get(int(t), [])][:2] if fx else []
                win.hint[f"id{i}"].configure(text=(M(f"{len(fx.layers)} layers, {fx.length() / 1000:.1f} s") + ("  ·  " + ", ".join(who) if who else "")) if fx else T("not in the game") if t else "")
            win.v[f"id{i}"].trace_add("write", hint)

        def go():
            pieces = []
            for i in range(4):
                if not win.v[f"id{i}"].get().strip():
                    continue
                n = {k: self._num(win, f"{k}{i}", d, whole=k == "id") for k, d in (("id", None), ("after", 0), ("size", 1), ("hue", 0))}
                part = win.v[f"part{i}"].get().strip()
                if None in n.values() or not .05 <= n["size"] <= 20 or not 0 <= n["after"] <= 20000 or part and not re.fullmatch(r"[\d ,;]+", part):
                    win.out.configure(text=M(f"Piece {i + 1} has a number that cannot be used."), fg=G.RED)
                    return None
                pieces.append(dict(n, layers=[int(x) - 1 for x in re.findall(r"\d+", part)] if part else None))
            if not pieces:
                win.out.configure(text=T("Give at least one effect."), fg=G.RED)
                return None
            try:
                new = self.effect_mix(pieces)
            except ValueError as e:
                win.out.configure(text=str(e), fg=G.RED)
                return None
            win.out.configure(text=M(f"This is effect {new} now. It plays in the effect window; give it to a skill there, then press Save."), fg=G.GREEN)
            self.open_fx(new)
            return new
        self.button(win.bar, "Make and play it", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Find effects…", lambda: self.open_fx(), None, "Small.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        win.go = go
        return win

    def _fx_shape_copy(self, key: int, swap: dict[int, int]) -> int:
        """A copy of a shape with other pictures; returns its number."""
        data = bytearray(self.big_entry("NStgeData.NOS", key))
        for at, tex in mapbox.part_offsets(bytes(data)):
            struct.pack_into("<i", data, at, swap.get(tex, tex))
        path = os.path.abspath(self.gpath("NStgeData.NOS"))
        taken = {e.id for e in self.cache[path][1]} if path in self.cache else set(self._lookup().table(path))
        new = OWN
        while new in taken:
            new += 1
        self.big_put("NStgeData.NOS", {new: bytes(data)}, f"shape {new}")
        return new

    @staticmethod
    def _fx_encode(old: bytes, w: int, h: int, px: bytes) -> bytes:
        try:
            data = zlibnos.encode_image(7, old, w, h, px)
            if zlibnos.image(7, data)[:2] == (w, h):
                return data
        except Exception:  # noqa: BLE001  - a kind of picture that is only read
            pass
        return modelmake.texture_data(w, h, px)

    def effect_give(self, number: int, skill: int, where: int) -> None:
        """where: 1 = while casting, 3 = on the target."""
        path, dat = self.dat_file(self.kind_file("skill"))
        if str(skill) not in dat.index or where not in (1, 3):
            raise ValueError(M(f"Skill {skill} is not in the game files."))
        if number not in set(self._fx_numbers()):
            raise ValueError(M(f"Effect {number} is not in the game files or cannot be read."))
        dat.set(skill, "EFFECT", 2 + where, number)
        dat.changed = True
        self.mark_dirty(path, f"skill {skill}: effect {number}")
        self._fx_users = None
        if self.db:
            self.refresh_records("skill", [skill])
        self.status.set(M(f"Skill {skill} has effect {number} now - press Save to write it to the files"))

    def fx_op(self, d: dict) -> dict:
        op = d.get("op")
        num = (lambda k, lo, hi, default: max(lo, min(hi, float(d.get(k, default)))))
        if op == "make":
            return {"id": self.effect_make(int(d["id"]), num("hue", -360, 360, 0), num("sat", 0, 4, 1), num("bri", 0, 4, 1),
                                           num("size", .05, 20, 1), num("tempo", .1, 10, 1))}
        if op == "give":
            self.effect_give(int(d["id"]), int(d.get("skill") or 0), int(d.get("where") or 0))
            return {"ok": True}
        if op == "picture":
            key, pic = int(d["id"]), zlibnos.read_png(base64.b64decode(d.get("png") or ""))
            name = self.effect_picture_file(key)
            old = self.big_entry(name, key)
            if not pic or not old:
                raise ValueError(T("This picture cannot be read. Use a PNG or BMP file."))
            w, h, px = modelmake.fitting(*pic[:3])
            self.big_put(name, {key: self._fx_encode(old, w, h, px)}, f"picture {key}")
            return {"ok": True}
        raise ValueError("nothing to do")

    # ------------------------------------------------------------------ opening it
    def open_fx(self, number: int | None = None, skill: int | None = None, browser: bool = True) -> str | None:
        if not os.path.isfile(self.gpath("NSeffData.NOS")) or not os.path.isfile(self.gpath("NStgeData.NOS")):
            messagebox.showinfo("Effects", "The effect files (NSeffData, NStgeData, NStpeData00 to 07) are not in the game folder.")
            return None
        if number is None and skill is None and self.db and self.db_cat == "skills":
            got = self._picked("skill")
            skill = int(got) if got else None
        if skill is not None and number is None:
            _, dat = self.dat_file(self.kind_file("skill"))
            e = dat.record(skill).get("EFFECT") or []
            number = next((int(e[c]) for c in (3, 1) if c < len(e) and re.fullmatch(r"[1-9]\d*", e[c])), None)
        self._fx_first, self._fx_skill = number or 0, skill or ""
        self._fx_users = None
        if getattr(self, "fx_server", None) is None:
            self.fx_server = map3d.Server(self.fx_ask)
        url = self.fx_server.url
        if browser and not getattr(self, "_testing", False):
            self._m3_window(url)
        self.status.set(T("The effects open in their own window."))
        return url
