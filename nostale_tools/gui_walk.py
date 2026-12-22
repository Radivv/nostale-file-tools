"""What the one who walks over the 3D map can do: skills with their effects and sounds, the music of the map.
App inherits WalkMixin."""
from __future__ import annotations

import json
import os

from . import gameedit, skilltools, world
from .i18n import T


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
        if name == "music":
            return "application/json", json.dumps(self._on_main(self.m3_music), ensure_ascii=False).encode()
        if name.startswith("icon/"):
            from . import zlibnos
            img = self._on_main(lambda: self.icon_picture(int(name[5:])))
            if not img:
                raise KeyError(name)
            return "image/png", zlibnos.png(*img[:3])
        return None
