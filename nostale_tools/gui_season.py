"""The season of a whole map. App inherits SeasonMixin."""
from __future__ import annotations


import hashlib
import os
import sys

from . import zlibnos, mapbox, mappics, modelmake, models, season
from .i18n import T


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class SeasonMixin:
    def _season_book(self) -> dict:
        return self._json("seasons.json").setdefault(self._ground_id().split("|")[0] if "|" in self._ground_id() else "all", {})

    def map_season(self, name: str) -> tuple[int, int]:
        """Give the open map a season ("" = the one of the game). Models and pictures get copies under new numbers, so every other
        map stays as it is. Returns (models, pictures) that changed."""
        if name and name not in season.SEASONS:
            raise ValueError("nothing to do")
        book, sc = self._season_book(), self.mp_scene
        back = {int(new): int(old) for s in book.values() for old, new in s.get("models", {}).items()}
        plain = [back.get(k, k) for k in sc.keys]             # the map as the game has it
        if not name:
            if plain == list(sc.keys):
                raise ValueError(T("This map has the season of the game already."))
            self._map_push_undo(True)
            self._season_light("")
            n = sum(a != b for a, b in zip(plain, sc.keys))
            sc.keys, sc.changed = plain, True
            self._map_commit("changed the season")
            return n, 0
        # which pictures are there, and does the ground wear them?
        ground, wears = set(), {}
        flat = {}
        for node, _, _ in sc.objects():
            k = sc.model_key(node)
            k = back.get(k, k)
            if k in wears:
                continue
            m = self.model_get(k)
            wears[k] = m.textures() if m is not None and m.objects else set()
            b = node.bounds
            flat[k] = node.kind == 1 and b[4] - b[1] < .6 * max(b[3] - b[0], b[5] - b[2], .1) or bool(wears[k]) and models.shape_of(m) == "flat"
            if flat[k]:
                ground |= set(wears[k])
        have = book.setdefault(name, {"models": {}, "textures": {}})
        tex: dict[int, int] = {}
        geo, pics = self._model_files()
        fresh, share_of = [], {}
        for t in sorted({t for ts in wears.values() for t in ts if t >= 0}):
            img = self.model_texture(t)
            if not img or not img[0]:
                continue
            share, _clear = share_of[t] = season.green_share(img[2])
            if share < .1 and not (name == "winter" and t in ground and share >= 0 and self._is_soil(img[2])):
                continue
            old = have["textures"].get(str(t))
            if old is not None and self.model_texture(old) and (self.map_texture(old) or b"")[:8] == (self.map_texture(t) or b"")[:8]:
                tex[t] = old                                 # a copy with another header is one of an older version: made again
            else:
                fresh.append((t, img))
        ids = self._free_ids(pics, self.texture_file, len(fresh)) if fresh else []
        if len(ids) < len(fresh):
            raise ValueError(T("There are no free model numbers."))
        puts: dict[str, dict[int, bytes]] = {}
        for (t, (w, h, px)), new in zip(fresh, ids):
            turned = season.change(px, name, t in ground, t, t not in ground and share_of[t][0] > .3 and share_of[t][1] > .15)
            old_data = self.map_texture(t)
            if old_data and len(old_data) > 8:
                # the header of the game's own picture stays (kind of colours, smaller copies, how see-through parts are drawn):
                # the layers of the ground are laid over each other by it, and with another one the game draws them black
                data = zlibnos.encode_image(7, old_data, w, h, turned)
            else:
                data = modelmake.texture_data(*modelmake.fitting(w, h, turned))
            puts.setdefault(self.texture_file(new), {})[new] = data
            tex[t] = have["textures"][str(t)] = new
        change = [k for k in wears if any(t in tex for t in wears[k])]
        if not change:
            raise ValueError(T("There is no grass and no tree on this map to change."))
        need, new_key = [], {}
        for k in change:
            old = have["models"].get(str(k))
            m = self.model_get(old) if old is not None else None
            if m is not None and set(m.textures()) == {tex.get(t, t) for t in wears[k]}:
                new_key[k] = old
            else:
                need.append(k)
        ids = self._free_ids(geo, self.geometry_file, len(need)) if need else []
        if len(ids) < len(need):
            raise ValueError(T("There are no free model numbers."))
        for k, new in zip(need, ids):
            data = mapbox.with_textures(bytes(self.big_entry(self.model_file(k), k)), tex)
            puts.setdefault(self.geometry_file(new), {})[new] = data
            new_key[k] = have["models"][str(k)] = new
        self._map_push_undo(True)
        self._season_light(name)
        for file, some in puts.items():
            self.big_put(file, some, f"season {name}")
        sc.keys, sc.changed = [new_key.get(k, k) for k in plain], True
        self._json_save("seasons.json")
        self._map_commit("changed the season")
        return len(change), len(tex)

    def _season_light(self, name: str) -> None:
        """The light of the ground and the small map in the colours of the season; the first ones are kept, to begin from them every time."""
        folder = os.path.join(G.CACHE, "seasons")
        for base in (mappics.GROUND, mappics.MINIMAP):
            keep = os.path.join(folder, hashlib.md5(f"{self._ground_id()}|{base}".encode()).hexdigest()[:16] + ".bin")
            now = self.map_pic_get(base)
            if not now or not now[0]:
                continue
            if os.path.isfile(keep):
                with open(keep, "rb") as f:
                    raw = f.read()
                w, h, px = int.from_bytes(raw[:4], "little"), int.from_bytes(raw[4:8], "little"), raw[8:]
            elif name:
                w, h, px = now[:3]
                os.makedirs(folder, exist_ok=True)
                with open(keep, "wb") as f:
                    f.write(w.to_bytes(4, "little") + h.to_bytes(4, "little") + px)
            else:
                continue
            new = px if not name else season.light(px, name) if base == mappics.GROUND else season.change(px, name, True)
            if self.map_pic_put(base, w, h, new, fmt=2 if base == mappics.GROUND else 1):
                self.m3_fresh(base + self.mp_id)
            if not name:
                os.remove(keep)

    @staticmethod
    def _is_soil(px: bytes) -> bool:
        """Earth, sand or a path: brown or yellow. Stone floors, water and carpets stay as they are."""
        n, step, soil, seen = len(px) // 4, max(1, len(px) // 4 // 2000), 0, 0
        for i in range(0, n, step):
            r, g, b, a = px[i * 4:i * 4 + 4]
            if a > 90:
                seen += 1
                soil += r >= g >= b and r - b > .22 * r
        return bool(seen) and soil / seen > .6


