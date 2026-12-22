"""What the one who walks over the 3D map can do: skills with their effects and sounds, the music of the map.
App inherits WalkMixin."""
from __future__ import annotations

import json
import os
from urllib.parse import unquote

from . import calc, effects, gameedit, gif, map3d, maps, npctalk, questtools, skilltools, sprites, world, zlibnos
from .i18n import M, T


class WalkMixin:
    def m3_skills(self, owner: str) -> dict:
        """The skill bar of a class or a specialist card; "w" + the number of the walker = his class."""
        if not getattr(self, "_m3_owners", None) or self._m3_owners[0] != id(self.dat_file(self.kind_file("skill"))[1]):
            self.__dict__.pop("_name_fns", None)
            self._m3_owners = (id(self.dat_file(self.kind_file("skill"))[1]), *self._owner_list())
        names, _, keys = self._m3_owners[1:]
        key = int(owner[1:]) >> 16 & 15 if owner[:1] == "w" else int(owner)
        key = key if key in keys else keys[0] if keys else 0
        _, dat = self.dat_file(self.kind_file("skill"))
        fn, snd, out = gameedit.KINDS["skill"]["fn"], self.soundmap_get(), []
        for v in skilltools.owners(dat).get(key, []):
            rec = dat.record(v)
            s, e = fn(rec), rec.get("EFFECT") or []
            fx = [int(e[c]) if len(e) > c and e[c].isdigit() else 0 for c in (1, 3)]
            if s["skill_type"] != 1 or not any(fx):
                continue
            when = dict(snd.moments(2, int(v))) if snd else {}
            out.append({"id": int(v), "name": self._any_name("skill", v) or f"#{v}", "cast": fx[0], "hit": fx[1], "time": s["cast_time_seconds"],
                        "cool": s["cooldown_seconds"], "area": s["area"], "dmg": sum(
                            r["values"][2] // 4 for r in effects.read(dat, "skill", v) if r["values"][0] in (3, 7) and r["values"][2] > 0),
                        "range": s["range"], "self": s["range"] == 0, "sounds": [when.get(i, -1) for i in (0, 1, 2)],
                        "icon": int(e[0]) if e and e[0].isdigit() else 0})
        return {"owner": key, "owners": [[k, T(names[k][0])] for k in keys], "skills": out[:36]}

    def m3_sound(self, name: str) -> bytes:
        """A sound of the game by its number; "m" + number = a piece of music."""
        paths = self.__dict__.get("_m3_sounds")
        files = self.sound_files()
        if paths is None or paths[0] != len(files):
            paths = self._m3_sounds = (len(files), {self.sound_number(p): p for _, p in files})
        n = int(name.lstrip("m"))
        if name[:1] == "m":
            m = self.soundmap_get()
            n = m.sound((3, n, 0)) if m else -1
        path = paths[1].get(n)
        if not path:
            raise KeyError(name)
        if path.startswith("pck:"):
            return self.sound_pack.data(int(path[4:]))
        with open(path, "rb") as f:
            return f.read()

    def m3_music(self) -> list[list]:
        m = self.soundmap_get()
        if m is None:
            return []
        have = {self.sound_number(p): os.path.basename(n) for n, p in self.sound_files()}
        mine = (self._world() or world.EMPTY).get("music", {}).get(str(self.mp_id))
        rows = [[k[1], f"{k[1]}  {have[m.sound(k)]}"] for k in sorted(m.rows) if k[0] == 3 and k[2] == 0 and m.sound(k) in have]
        rows.sort(key=lambda r: r[0] != mine)
        return [[r[0], r[1] + ("  ★" if r[0] == mine else "")] for r in rows]

    def m3_walk_ask(self, name: str):
        """Requests of the page for all this; None = not one of them."""
        for start in ("fx/", "fxmodels/", "fxtex/"):
            if name.startswith(start):
                return self.fx_ask({"fx/": "fx/", "fxmodels/": "models/", "fxtex/": "tex/"}[start] + name[len(start):], None)
        if name.startswith("skills/"):
            return "application/json", json.dumps(self._on_main(lambda: self.m3_skills(name[7:])), ensure_ascii=False).encode()
        if name.startswith("snd/"):
            body = self._on_main(lambda: self.m3_sound(name[4:]))
            return "audio/wav" if body[:4] == b"RIFF" else "audio/ogg" if body[:4] == b"OggS" else "audio/mpeg", body
        if name.startswith("mobpic/"):
            v, pose, way = (int(x) for x in name[7:].split("/"))
            pic = self._on_main(lambda: self.m3_mob_gif(v, pose, way))
            if not pic:
                raise KeyError(name)
            return "image/gif", pic
        if name.startswith("mob/"):
            return "application/json", json.dumps(self._on_main(lambda: self.m3_mob(int(name[4:]))), ensure_ascii=False).encode()
        if name.startswith("hero/"):
            a, b = (int(x) for x in name[5:].split("/"))
            return "application/json", json.dumps(self._on_main(lambda: self.m3_hero(a, b)), ensure_ascii=False).encode()
        if name.startswith("npc/"):
            return "application/json", json.dumps(self._on_main(lambda: self.m3_npc(int(name[4:]))), ensure_ascii=False).encode()
        if name.startswith("quests/"):
            return "application/json", json.dumps(self._on_main(lambda: self.m3_quests(unquote(name[7:]))), ensure_ascii=False).encode()
        if name.startswith("quest/"):
            return "application/json", json.dumps(self._on_main(lambda: self.m3_quest(int(name[6:]))), ensure_ascii=False).encode()
        if name == "rides":
            return "application/json", json.dumps(self._on_main(self.m3_rides), ensure_ascii=False).encode()
        if name == "before":
            return "application/json", json.dumps(self._on_main(self.m3_before)).encode()
        if name == "music":
            return "application/json", json.dumps(self._on_main(self.m3_music), ensure_ascii=False).encode()
        if name.startswith("icon/"):
            img = self._on_main(lambda: self.icon_picture(int(name[5:])))
            if not img:
                raise KeyError(name)
            return "image/png", zlibnos.png(*img[:3])
        return None

    # ------------------------------------------------------------------ monsters that live
    def m3_mob(self, vnum: int) -> dict:
        s = self._shown("monster", vnum)
        if not s:
            raise KeyError(vnum)
        snd = self.soundmap_get()
        when = dict(snd.moments(0, vnum)) if snd else {}
        name = self.name_fn("item") if self.db else (lambda v: "")
        return {"hp": max(1, s["hp"]), "speed": max(1, s["speed"]), "aggressive": s["aggressive"], "notice": s["notice_range"],
                "range": s["attack_range"], "pause": s["attack_cooldown_seconds"], "min": s["damage_min"], "max": max(s["damage_min"], s["damage_max"]),
                "kind": {"Ranged": 1, "Magic": 2}.get(s["attack_type"], 0), "xp": s["xp"], "respawn": s["respawn_seconds"],
                "defence": [s["close_defence"], s["distance_defence"], s["magic_defence"]],
                "drops": [[name(d["item"]) or f"#{d['item']}", d["chance_percent"], d["amount"]] for d in s.get("drops", [])],
                "sounds": [when.get(i, -1) for i in (0, 1, 2)]}

    def m3_hero(self, cls: int, level: int) -> dict:
        """The walker with the best plain weapon and armour of his level (no upgrades), and a round number of HP."""
        cls, level = cls if cls in calc.CLASSES else 0, max(1, min(99, level))
        best: dict = {}
        if not getattr(self, "_m3_gear", None) or self._m3_gear[0] != id(self.dat_file("Item.dat")[1]):
            self._m3_gear = (id(self.dat_file("Item.dat")[1]), [s for s in self._all_shown("item").values() if s.get("slot") in (
                "Weapon", "Main weapon", "Armour", "Armor") or s.get("damage_max") or s.get("close_defence")])
        for s in self._m3_gear[1]:
            if s.get("heroic") or (s.get("level") or 0) > level or not self._m3_wears(s, cls):
                continue
            if s.get("damage_max") and s["damage_max"] > best.get("w", {}).get("damage_max", 0) and str(s.get("attack_type", "")).lower() in (
                    "", calc.ATTACK[cls]):
                best["w"] = s
            elif not s.get("damage_max") and (s.get("close_defence") or 0) > best.get("a", {}).get("close_defence", 0):
                best["a"] = s
        w, a = best.get("w", {}), best.get("a", {})
        base = calc.base_attack(cls, level)
        name = self.name_fn("item") if self.db else (lambda v: "")
        return {"min": base + (w.get("damage_min") or 0), "max": base + (w.get("damage_max") or 0), "kind": {"melee": 0, "ranged": 1, "magic": 2}[
            calc.ATTACK[cls]], "guard": [int(a.get(k) or 0) for k in ("close_defence", "distance_defence", "magic_defence")],
            "hp": calc.hp(cls, level),
            "weapon": (name(w["vnum"]) or f"#{w['vnum']}") if w else ""}

    @staticmethod
    def _m3_wears(s: dict, cls: int) -> bool:
        c = s.get("classes")
        if not c:
            return True
        have = c if isinstance(c, (list, tuple, set)) else str(c).split(",")
        words = {str(x).strip().lower() for x in have}
        return "all" in words or calc.CLASSES[cls].lower() in words or str(cls) in words

    def m3_mob_gif(self, vnum: int, pose: int, way: int) -> bytes | None:
        """A monster in a pose (2 stands, 4 lies dead, 8 walks, 10 hits, 11 is hurt), seen from a side."""
        cache = self.__dict__.setdefault("_mon_gifs", {})
        key = (vnum, pose, way)
        if key not in cache:
            data, skin, looks = None, self.monster_skin(vnum), self.looks_get(False)
            if skin is not None and skin >= 0 and looks is not None:
                tries = [(pose, way), (pose, 0), (pose, 2), (2, way), (2, 2), (2, 0)]
                look = next((i for p, d in tries if (i := skin << 16 | p << 8 | d) in looks.by_id), None)
                look = look if look is not None else self.monster_look(vnum)
                if look is not None:
                    try:
                        w, h, pics = zlibnos.compose(looks.frames(look))
                        order = [i for i in looks.order(look)[0] if i < len(pics)] or list(range(len(pics)))
                        data = gif.encode(w, h, [pics[i] for i in order][:24], 110 if pose == 8 else 90 if pose in (10, 11) else 140) \
                            if pics and w and h else None
                    except Exception:  # noqa: BLE001  - the sprite file is not there
                        data = None
            cache[key] = data
        return cache[key]

    # ------------------------------------------------------------------ talking and shopping
    def m3_npc(self, i: int) -> dict:
        """What an NPC of the server world says and sells: {name, title, pages: {number: {text, buttons}}, shop}."""
        w = self._world() or world.EMPTY
        if not 0 <= i < len(w["npcs"]):
            raise KeyError(i)
        n, out = w["npcs"][i], {"title": "", "pages": {}, "shop": []}
        out["name"] = self._mname(n["vnum"])
        if n.get("dialog") is not None:
            _, talk = self.talk_file()
            lf = self.lang_file(self.db_lang or "uk", "npctalk")[1]
            if lf is not None and any(d[0] == n["dialog"] for d in talk.dialogs()):
                a, b = talk.span(n["dialog"])
                out["title"], cur = lf.get(talk.title_key(n["dialog"])), None
                for line in talk.lines[a + 1:b]:
                    p = npctalk.parse(line)
                    if p["kind"] == "page":
                        cur = out["pages"].setdefault(p["rest"].split()[0] if p["rest"] else "0", {"text": [], "buttons": []})
                    elif cur is not None and p["kind"] == "text":
                        cur["text"].append(lf.get(p["key"]).replace("[n]", "\n"))
                    elif cur is not None and p["kind"] == "button":
                        cur["buttons"].append([lf.get(p["key"]), p["rest"].split()])
        name = self.name_fn("item") if self.db else (lambda v: "")
        for v in (n.get("shop") or {}).get("items", []):
            s = self._shown("item", v) or {}
            out["shop"].append([v, name(v) or f"#{v}", s.get("price") or 0, s.get("icon") or 0])
        return out

    def m3_quests(self, words: str) -> list[list]:
        """[[number, what the player reads, level]]: quests for what stands on the open map, or found by words."""
        _, dat = self.dat_file(self.kind_file("quest"))
        lf = self.lang_file(self.db_lang or "uk", "quest")[1]
        here = {o["vnum"] for kind, _, o in world.on_map(self._world() or world.EMPTY, self.mp_id) if kind != "portals"}
        words, out = words.strip().lower(), []
        for v in sorted((v for v in dat.index if v.isdigit()), key=int):
            q = gameedit.quest(dat.record(v))
            text = (lf.get(q["name_key"]) or lf.get(q["desc_key"])).replace("[n]", " ").strip() if lf else ""
            if words:
                if words != v and words not in text.lower() and words not in (lf.get(q["desc_key"]).lower() if lf else ""):
                    continue
            elif not any(k in ("monster", "npc") and n in here or k == "map" and n == self.mp_id
                         for g in questtools.goals(dat, v) for k, n in questtools.goal_parts(q["quest_type"], g)):
                continue
            out.append([int(v), text[:90], abs(q["level_min"])])
            if len(out) >= 120:
                break
        return out

    def m3_quest(self, vnum: int) -> dict:
        _, dat = self.dat_file(self.kind_file("quest"))
        if str(vnum) not in dat.index:
            raise KeyError(vnum)
        q, goals = self._quest_words(vnum), []
        for g, text in zip(questtools.goals(dat, vnum), q["goals"]):
            p = dict(questtools.goal_parts(q["type"], g))
            goals.append({"text": text, "amount": max(1, p.get("amount", 1)), "monster": p.get("monster", 0), "npc": p.get("npc", 0), "item": p.get("item", 0),
                          "map": p.get("map", 0), "x": p.get("x", -1), "y": p.get("y", -1), "any": q["type"] == questtools.COLLECT_SPECIAL})
        lf = self.lang_file(self.db_lang or "uk", "quest")[1]
        name = lambda n: (lf.get(gameedit.quest(dat.record(n))["name_key"]) or f"#{n}").replace("[n]", " ") if lf and str(n) in dat.index else ""  # noqa: E731
        return {"id": vnum, "name": q["title"], "task": q["task"] if q["task"] != q["title"] else "", "goals": goals,
                "prizes": [M(self._prize_words(p)[0]) for p in q["prizes"]], "next": [[n, name(n)] for n in q["next"] if name(n) and n != vnum]}

    def m3_rides(self) -> list[list]:
        """[[look without pose, name]] of every transformation of a player whose pictures are in the game folder."""
        looks = self.looks_get(True)
        if looks is None:
            return []
        out, labels, names = [], self.look_labels(), self.morph_names()
        for m in sorted({i >> 16 for i in looks.by_id if i >> 24 and i >> 8 & 255 in (0, 8)}, key=lambda m: (m >> 8, m & 255)):
            look = next((m << 16 | pose << 8 | way for pose in (0, 8) for way in (2, 1, 0) if m << 16 | pose << 8 | way in looks.by_id), None)
            try:
                if m & 128 or look is None or any(looks.entry(k) is None for k in looks.parts(look)):
                    continue
            except Exception:  # noqa: BLE001  - the sprite file is not there
                continue
            c = m & 127
            out.append([m << 16, (labels.get(f"p:m:{m}") or names.get(m >> 8) or f"#{m >> 8}") + (f" · {T(sprites.CLASSES[c])}" if c and c in sprites.CLASSES else "")])
        return out

    def m3_before(self) -> list[list]:
        """The objects of the open map as they are in the file on the disk (the .bak when there is one)."""
        path = self.mp_stu_path
        path = path + ".bak" if os.path.isfile(path + ".bak") else path
        data = self._lookup().data(path, self.mp_id)
        if not data:
            return []
        sc = maps.Scene(data)
        return [map3d.obj_row(i + 1, sc, n) for i, (n, _, _) in enumerate(sc.objects())]
