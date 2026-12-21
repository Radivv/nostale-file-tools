"""Sounds: which monster, skill or place plays what (sndinfo.lst), many sounds louder, quieter or shorter at once, new
sounds in the pack, and the music of a map for the server.  App inherits SoundsMixin.
"""
from __future__ import annotations

import os
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from . import i18n, soundmap, sounds, world
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()
KIND_OF = {"monster": 0, "skill": 2}


class SoundsMixin:
    SOUND_TOOLS = [("All sounds and music…", "open_sounds"), ("Who sounds how (monsters, skills, places)…", "open_sound_map"),
                   ("New sound in the pack…", "add_sound"), ("Music of the maps (server)…", "open_map_music")]

    # ------------------------------------------------------------------ the file
    def soundmap_path(self) -> str | None:
        self.sound_files()
        if getattr(self, "sound_pack", None):
            p = os.path.join(os.path.dirname(self.sound_pack.path), "sndinfo.lst")
            if os.path.isfile(p):
                return os.path.abspath(p)
        return None

    def soundmap_get(self) -> soundmap.SoundMap | None:
        path = self.soundmap_path()
        if path is None:
            return None
        raw = self.raw_files.get(path)
        key = (path, id(raw) if raw is not None else os.path.getmtime(path))
        if getattr(self, "_soundmap", (None, None))[0] != key:
            try:
                if raw is None:
                    with open(path, "rb") as f:
                        raw = f.read()
                self._soundmap = (key, soundmap.SoundMap(raw))
            except (OSError, ValueError):
                return None
        return self._soundmap[1]

    def soundmap_changed(self, what: str) -> None:
        path, m = self.soundmap_path(), self._soundmap[1]
        self.raw_files[path] = m.to_bytes()
        self._soundmap = ((path, id(self.raw_files[path])), m)
        self.mark_dirty(path, what)

    def copy_sounds(self, kind: str, like: int, new: int) -> None:
        """A copied monster or skill sounds like the one it was copied from."""
        m = self.soundmap_get()
        if m is not None and m.copy(KIND_OF[kind], like, new):
            self.soundmap_changed(f"sounds of {kind} {new}")

    # ------------------------------------------------------------------ names
    def sound_number(self, path: str) -> int:
        if path.startswith("pck:"):
            return self.sound_pack.entries[int(path[4:])][1]
        ext = os.path.splitext(path)[1][1:]
        return int(ext) if ext.isdigit() else -1

    def sound_owner(self, kind: int, number: int) -> str:
        if kind in (0, 2):
            k = "monster" if kind == 0 else "skill"
            try:
                name = self._any_name(k, number)
            except Exception:  # noqa: BLE001
                name = ""
            return name if name and not name.startswith("zts") else f"{T(k)} {number}"
        if kind == 3:
            return M(f"music {number}")
        if kind == 4:
            return M(f"place {number}")
        return f"{T(soundmap.KINDS[kind])} {number}"

    def sound_uses(self) -> dict[int, str]:
        """{sound number: "Fox attacks, Wolf attacks +3"}"""
        m = self.soundmap_get()
        if m is None:
            return {}
        self.__dict__.pop("_name_fns", None)
        out = {}
        for s, keys in m.users().items():
            seen = []
            for k in keys:
                t = f"{self.sound_owner(k[0], k[1])}: {T(soundmap.when_text(k[0], k[2]))}"
                if t not in seen:
                    seen.append(t)
                if len(seen) > 12:
                    break
            out[s] = ", ".join(seen[:4]) + (f"  +{len(keys) - 4}" if len(keys) > 4 else "")
        return out

    def play_number(self, sound: int) -> str:
        path = next((p for _, p in self.sound_files() if self.sound_number(p) == sound), None)
        return self.play_sound(path) if path else ""

    # ------------------------------------------------------------------ 123: who sounds how
    def open_sound_map(self, kind: int = 0, find: str = ""):
        m = self.soundmap_get()
        if m is None:
            messagebox.showinfo("Sounds", "The files snd.pck and sndinfo.lst (folder wave) are needed for this.")
            return None
        self.__dict__.pop("_name_fns", None)
        kinds = list(soundmap.KINDS)
        labels = [T(soundmap.KINDS[k]) for k in kinds]
        win = self._form("Who sounds how", "Which sound the game plays when. Double-click plays it. You can give another sound, "
                         "silence it, or make one monster or skill sound like another. Copies of monsters and skills made in this "
                         "program get the sounds of the original by themselves.",
                         (("kind", "What", labels[kinds.index(kind)], labels), ("find", "Name or number", find, None)), "980x700")
        tree = self.tree(win.box, ("number", "name", "when", "sound", "file"), (70, 230, 120, 70, 380), icon_col=False)
        names = {sid: n for n, sid, *_ in self.sound_pack.entries}
        names.update({self.sound_number(p): n for n, p in self.sound_files() if not p.startswith("pck:")})
        st = {"job": None}

        def now() -> int:
            return kinds[labels.index(win.v["kind"].get())]

        def fill(*_):
            st["job"] = None
            tree.delete(*tree.get_children())
            k, q = now(), win.v["find"].get().strip().lower()
            shown = 0
            for key in sorted(x for x in m.rows if x[0] == k):
                s = m.sound(key)
                if s < 0 and not q:
                    continue
                name = self.sound_owner(k, key[1])
                if q and not (q == str(key[1]) or (not q.isdigit() and q in name.lower())):
                    continue
                tree.insert("", "end", iid=f"{key[0]},{key[1]},{key[2]}", values=(
                    key[1], name, T(soundmap.when_text(k, key[2])), s if s >= 0 else "-", names.get(s, m.name(key)) if s >= 0 else ""),
                    tags=("odd",) if shown % 2 else ())
                shown += 1
                if shown >= 4000:
                    break
            win.out.configure(text=M(f"{shown:,} sounds"), fg=G.DIM)

        def later(*_):
            if st["job"]:
                win.after_cancel(st["job"])
            st["job"] = win.after(250, fill)

        def keys():
            return [tuple(int(x) for x in i.split(",")) for i in tree.selection()]

        def play(*_):
            if keys():
                self.play_number(m.sound(keys()[0]))

        def give(sound: int | None = None):
            ks = keys()
            if not ks:
                win.out.configure(text=T("Pick a row first."), fg=G.RED)
                return False
            if sound is None:
                sound = simpledialog.askinteger(T("Another sound"), T("Number of the sound (see the list of all sounds), -1 = "
                                                "silence:"), initialvalue=m.sound(ks[0]), minvalue=-1, parent=win)
            if sound is None:
                return False
            if sound >= 0 and sound not in names:
                win.out.configure(text=M(f"There is no sound {sound}."), fg=G.RED)
                return False
            text = names.get(sound, "").split("  ")[-1]
            for key in ks:
                m.set(key, sound, text)
            self.soundmap_changed(f"{len(ks)} sounds")
            sel = tree.selection()
            fill()
            tree.selection_set([i for i in sel if tree.exists(i)])
            return True

        def like(src: int | None = None, to: int | None = None):
            k = now()
            if k not in (0, 2):
                win.out.configure(text=T("This works for monsters and skills."), fg=G.RED)
                return 0
            ks = keys()
            if to is None:
                to = simpledialog.askinteger(T("Sound like another one"), T("Number that gets new sounds:"),
                                             initialvalue=ks[0][1] if ks else 1, parent=win)
            if to is not None and src is None:
                src = simpledialog.askinteger(T("Sound like another one"), T("It should sound like number:"), parent=win)
            if to is None or src is None:
                return 0
            n = m.copy(k, src, to)
            if n:
                self.soundmap_changed(f"sounds of {to} like {src}")
                win.v["find"].set(str(to))
                fill()
            else:
                win.out.configure(text=T("That one has no sounds."), fg=G.RED)
            return n
        tree.bind("<Double-1>", play)
        self.button(win.bar, "Play", play, None, "Accent.TButton").pack(side="left")
        self.button(win.bar, "Stop", self.stop_sound, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Another sound…", give, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Silence", lambda: give(-1), None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Sound like another one…", like, None, "Small.TButton").pack(side="left")
        for v in win.v.values():
            v.trace_add("write", later)
        fill()
        win.give, win.like, win.tree, win.fill = give, like, tree, fill
        return win

    # ------------------------------------------------------------------ 124, 128: many sounds at once
    def change_sounds(self, paths: list[str], volume: float = 1.0, longest: float | None = None, fade: float = 0.0,
                      each=None) -> tuple[int, int]:
        """(changed, left out) - the pack is written once, the first original stays as .bak."""
        new, skipped = {}, 0
        for n, p in enumerate(paths):
            if not p.startswith("pck:"):
                skipped += 1
                continue
            i = int(p[4:])
            try:
                new[i] = sounds.change(self.sound_pack.data(i), volume, longest, fade)
            except ValueError:
                skipped += 1
            if each:
                each(n + 1)
        if new:
            self.stop_sound()
            target = self.sound_pack.path
            if not os.path.exists(target + ".bak"):
                shutil.copy2(target, target + ".bak")
            self.sound_pack.replace(new)
            self._sound_cache = None
            self.sound_files()
        return len(new), skipped

    def open_sound_change(self, paths: list[str], done=None):
        if not paths:
            messagebox.showinfo("Sounds", "Pick the sounds first (Ctrl or Shift for several).")
            return None
        win = self._form("Louder, quieter, shorter", M(f"{len(paths)} sounds. 100 % = as loud as now, 0 = silent. The first "
                         f"original of the sound pack stays next to it as .bak. Close the game first."),
                         (("volume", "Loudness %", 70, None), ("longest", "At most seconds (empty = all)", "", None),
                          ("fade", "Fade out over seconds", 0, None)), "640x420")

        def go():
            vol = self._num(win, "volume", 100, whole=False)
            fade = self._num(win, "fade", 0, whole=False)
            longest = None
            if win.v["longest"].get().strip():
                longest = self._num(win, "longest", whole=False)
                if longest is None:
                    return None
            if vol is None or fade is None:
                return None

            def each(n):
                if n % 20 == 0:
                    win.out.configure(text=f"{n} / {len(paths)}", fg=G.TEXT)
                    win.update_idletasks()
            try:
                got = self.change_sounds(paths, max(0.0, min(10.0, vol / 100)), longest, max(0.0, fade), each)
            except PermissionError:
                messagebox.showerror("Cannot save", "The sound pack is in use or read-only.\n\nClose the game (and the launcher) "
                                     "and try again.", parent=win)
                return None
            except (OSError, ValueError) as ex:
                messagebox.showerror("Sounds", str(ex), parent=win)
                return None
            win.out.configure(text=M(f"{got[0]} sounds changed, {got[1]} left out (music files and special formats)"), fg=G.GREEN)
            if done:
                done()
            return got
        self.button(win.bar, "Change them", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win

    # ------------------------------------------------------------------ a new sound
    def add_sound(self, path: str | None = None, name: str | None = None) -> int | None:
        self.sound_files()
        if not getattr(self, "sound_pack", None):
            messagebox.showinfo("Sounds", "No sound pack (snd.pck) found next to the game data.")
            return None
        path = path or filedialog.askopenfilename(title=T("Your sound file"), filetypes=[
            (T("Sounds"), "*.wav *.mp3 *.ogg *.m4a *.flac"), ("All files", "*.*")])
        if not path:
            return None
        try:
            data = sounds.to_wav(path)
            sid = max((e[1] for e in self.sound_pack.entries if e[1] < 30000), default=0) + 1
            target = self.sound_pack.path
            self.stop_sound()
            if not os.path.exists(target + ".bak"):
                shutil.copy2(target, target + ".bak")
            from . import pictools
            self.sound_pack.add(name or pictools.safe_name(os.path.splitext(os.path.basename(path))[0], 30), sid, data)
        except (OSError, ValueError) as ex:
            messagebox.showerror("Sounds", str(ex))
            return None
        self._sound_cache = None
        text = M(f"New sound {sid} is in the pack. Give it to a monster or skill in “Who sounds how”.")
        self.status.set(text)
        messagebox.showinfo("Sounds", text)
        return sid

    # ------------------------------------------------------------------ 125: music of the maps
    def open_map_music(self):
        m = self.soundmap_get()
        if m is None:
            messagebox.showinfo("Sounds", "The files snd.pck and sndinfo.lst (folder wave) are needed for this.")
            return None
        w = world.load(self.world_path())
        win = self._form("Music of the maps (server)", "The server tells the game which music number a map has; the number also "
                         "picks the sounds of the place (wind, birds, steps). Pick maps on the left and a number on the right: it "
                         "is kept in your server world and written to its SQL export (Map.Music).",
                         (("find", "Map name or number", "", None),), "1000x700")
        maps_t = self.tree(win.box, ("map", "name", "music"), (60, 260, 70), icon_col=False)
        maps_t.master.pack_configure(side="left")
        music = self.tree(win.box, ("number", "file", "sounds of the place"), (70, 180, 330), icon_col=False)
        files = {self.sound_number(p): n.split("/")[-1] for n, p in self.sound_files() if not p.startswith("pck:")}
        for i, key in enumerate(sorted(k for k in m.rows if k[0] == 3 and k[2] == 0)):
            around = []
            for _, s in m.moments(4, key[1]):
                if s >= 0:
                    e = next((e[0] for e in self.sound_pack.entries if e[1] == s), "")
                    around.append(e.rsplit(".", 2)[0] if e else str(s))
            music.insert("", "end", iid=str(key[1]), values=(key[1], files.get(m.sound(key), m.name(key)),
                                                             ", ".join(dict.fromkeys(around))[:120]), tags=("odd",) if i % 2 else ())
        ids = sorted({int(r[0]) for r in (self.db or {}).get("maps", ([], []))[1] if str(r[0]).isdigit()}
                     or {o["map"] for k in ("portals", "monsters", "npcs") for o in w[k]})

        def fill(*_):
            q = win.v["find"].get().strip().lower()
            keep = maps_t.selection()
            maps_t.delete(*maps_t.get_children())
            for i, v in enumerate(ids):
                name = str(self._map_name(v) or "")
                if q and q != str(v) and q not in name.lower():
                    continue
                maps_t.insert("", "end", iid=str(v), values=(v, name, w.get("music", {}).get(str(v), "")),
                              tags=("odd",) if i % 2 else ())
            maps_t.selection_set([i for i in keep if maps_t.exists(i)])

        def give(clear=False):
            sel, num = maps_t.selection(), music.selection()
            if not sel or not (num or clear):
                win.out.configure(text=T("Pick maps on the left and one music number on the right."), fg=G.RED)
                return 0
            d = w.setdefault("music", {})
            for v in sel:
                if clear:
                    d.pop(v, None)
                else:
                    d[v] = int(num[0])
            world.save(self.world_path(), w)
            fill()
            win.out.configure(text=M(f"Music set for {len(sel)} maps"), fg=G.GREEN)
            return len(sel)
        music.bind("<Double-1>", lambda _e: music.selection() and self.play_number(m.sound((3, int(music.selection()[0]), 0))))
        win.v["find"].trace_add("write", fill)
        self.button(win.bar, "Play", lambda: music.selection() and self.play_number(m.sound((3, int(music.selection()[0]), 0))),
                    None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Stop", self.stop_sound, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "No music number", lambda: give(True), None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Give this music to the picked maps", give, "ok", "Accent.TButton").pack(side="right")
        fill()
        win.maps, win.music, win.give = maps_t, music, give
        return win
