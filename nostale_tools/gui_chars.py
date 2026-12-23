"""Characters and monsters in the GUI: look of a monster or an item from the database, own names for models
and poses, export of all looks, sheets, recolouring, own animation frames, frame order.

Kept apart from gui.py only to keep that file readable; App inherits CharMixin.
"""
from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from . import gif, i18n, pixels, sprites, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
POSES = {"p:0": "standing", "p:1": "sitting"}        # the two poses checked by eye; the rest get user names


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class CharMixin:
    # ------------------------------------------------------------------ shared readers
    def looks_get(self, player: bool = True):
        cache = self.__dict__.setdefault("_looks", {})
        key = (player, self.game_dir.get())
        if key not in cache:
            try:
                cache[key] = sprites.Looks(self.game_dir.get(), player)
            except (OSError, ValueError):
                cache[key] = None
        return cache[key]

    # ------------------------------------------------------------------ 25: own names
    def _labels_path(self) -> str:
        return os.path.join(G.CACHE, "look_names.json")

    def look_labels(self) -> dict:
        if getattr(self, "_look_labels", None) is None:
            try:
                with open(self._labels_path(), encoding="utf-8") as f:
                    self._look_labels = json.load(f)
            except (OSError, ValueError):
                self._look_labels = {}
        return self._look_labels

    def look_label(self, kind: str, player: bool, number: int) -> str:
        """Name of a model ("m") or pose ("p"): the user's own, else what is known, else ""."""
        key = f"{'p' if player else 'm'}:{kind}:{number}"
        own = self.look_labels().get(key)
        if own:
            return own
        if kind == "m":
            if not player:
                return ""
            cls, second, morph = number & 127, (number >> 7) & 1, number >> 8
            name = T(sprites.CLASSES[cls]) if cls in sprites.CLASSES else f"{T('class')} {cls}"
            if morph:
                sp = self.morph_names().get(morph, "")
                return (f"{T('morph')} {morph}" + (f" · {sp}" if sp else "") + (f" · {name}" if cls else "")
                        + (" · 2" if second else ""))
            return name + (" · 2" if second else " · 1")
        return T(POSES.get(f"p:{number}", "")) if player else ""

    def morph_names(self) -> dict[int, str]:
        """Morph number of a player look -> name of the specialist card that gives it (from the database)."""
        items = getattr(self, "gd", {}).get("items", {})
        if getattr(self, "_morph_src", None) is not items:
            out: dict[int, str] = {}
            for it in items.values():
                m = int(it.get("morph") or 0)
                if it.get("type") == "Specialist" and 0 < m < 256 and it.get("name") and m not in out:
                    out[m] = it["name"]
            self._morph_names, self._morph_src = out, items
        return self._morph_names

    def look_label_set(self, kind: str, player: bool, number: int, text: str) -> None:
        d = self.look_labels()
        key = f"{'p' if player else 'm'}:{kind}:{number}"
        if text.strip():
            d[key] = text.strip()[:60]
        else:
            d.pop(key, None)
        os.makedirs(G.CACHE, exist_ok=True)
        with open(self._labels_path(), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)

    def look_name_dialog(self, kind: str, player: bool, number: int, text: str | None = None) -> bool:
        if text is None:
            what = T("model") if kind == "m" else T("pose")
            text = simpledialog.askstring(T("Name"), M(f"Your name for {what} {number} (empty = none):"),
                                          initialvalue=self.look_labels().get(
                                              f"{'p' if player else 'm'}:{kind}:{number}", ""), parent=self)
        if text is None:
            return False
        self.look_label_set(kind, player, number, text)
        return True

    # ------------------------------------------------------------------ 29 - 31, 34: database <-> looks
    def monster_skin(self, vnum) -> int | None:
        try:
            _, dat = self.dat_file("monster.dat")
            for line in dat.block(str(vnum)).split("\r"):
                p = line.strip().split("\t")
                if p[0] == "SETTING" and len(p) > 1:
                    return int(p[1])
        except Exception:  # noqa: BLE001
            return None
        return None

    def monster_look(self, vnum) -> int | None:
        """A look number that shows a monster standing, facing the viewer where there is such a look."""
        skin = self.monster_skin(vnum)
        looks = self.looks_get(False)
        if skin is None or skin < 0 or looks is None:
            return None
        mine = [i for i in looks.by_id if i >> 16 == skin]
        if not mine:
            return None
        return min(mine, key=lambda i: (i & 255 != 2, (i >> 8) & 255, i & 255))

    def monster_gif(self, vnum) -> bytes | None:
        """A monster or NPC standing, as an animated picture with a see-through background."""
        cache = self.__dict__.setdefault("_mon_gifs", {})
        if vnum not in cache:
            data, look, looks = None, self.monster_look(vnum), self.looks_get(False)
            if look is not None and looks is not None:
                try:
                    w, h, pics = zlibnos.compose(looks.frames(look))
                    order = [i for i in looks.order(look)[0] if i < len(pics)] or list(range(len(pics)))
                    data = gif.encode(w, h, [pics[i] for i in order][:24], 140) if pics and w and h else None
                except Exception:  # noqa: BLE001  - the sprite file is not there
                    data = None
            cache[vnum] = data
        return cache[vnum]

    def walker_gif(self, look: int) -> bytes | None:
        """The adventurer standing or walking (pose << 8 | direction), for the walk through the 3D map."""
        cache = self.__dict__.setdefault("_mon_gifs", {})
        key = ("me", look)
        if key not in cache:
            data, looks = None, self.looks_get(True)
            try:
                if looks is not None and look in looks.by_id and all(looks.entry(k) for k in looks.parts(look)):
                    w, h, pics = zlibnos.compose(looks.frames(look))
                    data = gif.encode(w, h, pics, 90 if look >> 8 & 255 == 8 else 500) if pics and w and h else None
            except Exception:  # noqa: BLE001  - the sprite file is not there
                data = None
            cache[key] = data
        return cache[key]

    def monster_photo(self, vnum, box: int = 64):
        cache = self.__dict__.setdefault("_mon_photos", {})
        if vnum not in cache:
            photo = None
            look = self.monster_look(vnum)
            if look is not None:
                try:
                    fr = [f for f in self.looks_get(False).frames(look) if f[0] and f[1]]
                    if fr:
                        photo = self.photo(fr[0][0], fr[0][1], fr[0][4], box)
                except Exception:  # noqa: BLE001
                    photo = None
            cache[vnum] = photo
            if len(cache) > 400:
                cache.pop(next(iter(cache)))
        return cache[vnum]

    def item_look(self, vnum) -> tuple[str, int, int] | None:
        """(equipment slot, look number, class mask) of an item that changes how a character looks."""
        try:
            _, dat = self.dat_file("Item.dat")
            rec = {}
            for line in dat.block(str(vnum)).split("\r"):
                p = line.strip().split("\t")
                rec[p[0]] = p[1:]
            idx = rec.get("INDEX", [])
            if len(idx) >= 6 and idx[3] in sprites.SLOT_LAYER:
                mask = int((rec.get("TYPE") or ["0", "0"])[1]) if len(rec.get("TYPE", [])) > 1 else 0
                return idx[3], int(idx[5]), mask
        except Exception:  # noqa: BLE001
            return None
        return None

    def look_item_names(self) -> dict[tuple[int, int], list[str]]:
        """(layer, variant) -> names of the items that show this variant. Needs the database."""
        if getattr(self, "_look_items", None) is None:
            out: dict[tuple[int, int], list[str]] = {}
            try:
                _, dat = self.dat_file("Item.dat")
                for v in dat.index:
                    got = self.item_look(v)
                    if got:
                        item = getattr(self, "items_by", {}).get(str(v))
                        name = item[2] if item else f"#{v}"
                        out.setdefault((sprites.SLOT_LAYER[got[0]], got[1]), []).append(name)
            except Exception:  # noqa: BLE001
                pass
            self._look_items = out
        return self._look_items

    def show_look_selected(self):
        """Button in the database: the monster as it looks in the game, or the item put on a character."""
        got = self._selected_game_object()
        if not got:
            return None
        kind, vnum = got
        if kind == "monster":
            look = self.monster_look(vnum)
            if look is None:
                messagebox.showinfo("Look", "The picture of this monster is not in the game files.")
                return None
            win = self.open_character(False)
            if win:
                win.v_look.set(str(look))
                win.load()
            return win
        if kind == "item":
            got = self.item_look(vnum)
            if not got:
                messagebox.showinfo("Look", "This item does not change how a character looks.")
                return None
            slot, look, mask = got
            layer = sprites.SLOT_LAYER[slot]
            cls = next((c for c in (1, 2, 3, 4) if mask & (1 << c)), 0) if mask not in (0, 1) else 0
            win = self.open_character(True)
            if not win:
                return None
            start = cls << 16 | 2
            if start in win.looks.by_id:
                win.v_look.set(str(start))
                win.load()
            if not win.wear(layer, look):
                self.status.set("The picture of this item is not in the game files.")
            return win
        messagebox.showinfo("Look", "Pick a monster or an item that can be worn.")
        return None

    # ------------------------------------------------------------------ 27, 28: export
    def export_all_looks(self, player: bool = True, out_dir: str | None = None, limit: int | None = None,
                         as_gif: bool = True):
        looks = self.looks_get(player)
        if looks is None or not looks.index:
            self.status.set("The sprite index (NSpnData.NOS) and the NSppData files are needed for this." if player
                            else "The sprite index (NSmnData.NOS) and the NSmpData files are needed for this.")
            return None
        out_dir = out_dir or filedialog.askdirectory(title=T("Folder for the pictures"))
        if not out_dir:
            return None
        os.makedirs(out_dir, exist_ok=True)
        ids = [e["id"] for e in looks.index][:limit]
        self._looks_stop = False
        self.busy(True, f"Writing {len(ids)} looks - this takes long; the files appear in the folder one by one…")

        def work():
            done = 0
            for look in ids:
                if self._looks_stop:
                    break
                try:
                    w, h, pics = zlibnos.compose(looks.frames(look))
                    if not pics:
                        continue
                    order = [i for i in looks.order(look)[0] if i < len(pics)] or list(range(len(pics)))
                    name = os.path.join(out_dir, f"{'player' if player else 'monster'}_{look}")
                    if as_gif:
                        with open(name + ".gif", "wb") as f:
                            f.write(gif.encode(w, h, [pics[i] for i in order], 140, 2))
                    else:
                        with open(name + ".png", "wb") as f:
                            f.write(zlibnos.png(*gif.sheet(w, h, pics)))
                    done += 1
                except Exception as e:  # noqa: BLE001
                    print("looks:", look, e)
            return done, len(ids), out_dir
        self.run_bg("all_looks", work)
        return out_dir

    def _done_all_looks(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Export", str(err))
            return
        self.all_looks_result = result
        self.status.set(f"Looks: {result[0]} of {result[1]} files in {result[2]}")

    def look_sheet(self, looks, model: int, pick: dict | None = None) -> tuple[int, int, bytes] | None:
        """All poses (rows) and directions (columns) of one model in a single picture."""
        ids = [i for i in looks.by_id if i >> 16 == model]
        if not ids:
            return None
        poses = sorted({(i >> 8) & 255 for i in ids})
        dirs = sorted({i & 255 for i in ids})
        cells = {}
        cw = ch = 1
        for i in ids:
            fr = [f for f in looks.frames(i, pick) if f[0] and f[1]]
            if fr:
                cells[((i >> 8) & 255, i & 255)] = fr[0]
                cw, ch = max(cw, fr[0][0]), max(ch, fr[0][1])
        cw, ch = cw + 6, ch + 6
        W, H = cw * len(dirs), ch * len(poses)
        out = bytearray(W * H * 4)
        for (pose, d), (w, h, _, _, px) in cells.items():
            x0 = dirs.index(d) * cw + (cw - w) // 2
            y0 = poses.index(pose) * ch + (ch - h)
            for r in range(h):
                at = ((y0 + r) * W + x0) * 4
                out[at:at + w * 4] = px[r * w * 4:(r + 1) * w * 4]
        return W, H, bytes(out)

    # ------------------------------------------------------------------ 32, 35: gallery tools
    def gallery_more_menu(self, widget) -> None:
        self._menu(widget, [("Draw on the picture…", self.open_paint), ("Icon from your own picture…", self.open_icon_maker),
                            ("Icons that look like this one…", self.open_similar_icons),
                            ("Old and new picture with a slider…", self.open_before_after), None,
                            ("Save the pictures in the list as an icon pack…", self.save_icon_pack),
                            ("Put an icon pack in…", self.load_icon_pack), None,
                            ("Replace many pictures from a folder…", self.gallery_replace_folder),
                            ("Change the colour…", self.gallery_recolor),
                            ("Change the colour of all pictures in the list…", self.gallery_recolor_all),
                            ("Frames from my PNG files…", self.gallery_frames_from_files),
                            ("Frames from a GIF animation…", self.gallery_frames_from_gif),
                            ("Frames from one sheet (PNG)…", self.gallery_frames_from_sheet),
                            ("Same change on the other frames…", self.open_frame_spread),
                            ("Where the frames stand (move them)…", self.open_frame_shift)])

    def gallery_recolor(self, hue: float | None = None, saturation: float = 1.0, brightness: float = 1.0) -> bool:
        """Turn the colours of the picked picture (every frame of a sprite). The size stays the same."""
        sel = getattr(self, "ga_sel_entry", None)
        if not sel:
            messagebox.showinfo("Colour", "Click a picture first.")
            return False
        if hue is None:
            hue = simpledialog.askfloat(T("Colour"), T("Turn the colours by how many degrees? (0-360; 120 turns red "
                                                       "into green, 240 into blue)"), initialvalue=120, minvalue=0,
                                        maxvalue=360, parent=self)
            if hue is None:
                return False
        e, k = sel
        try:
            if self.ga_kind in zlibnos.SPRITE_KINDS:
                fr = [(w, h, x, y, pixels.recolor(px, hue, saturation, brightness) if w and h else px)
                      for w, h, x, y, px in zlibnos.frames(e.data())]
                zlibnos.set_data(e, zlibnos.encode_frames(fr))
            else:
                old = e.data()
                w, h, px = zlibnos.image(self.ga_kind, old)
                zlibnos.set_data(e, zlibnos.encode_image(self.ga_kind, old, w, h,
                                                         pixels.recolor(px, hue, saturation, brightness)))
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Cannot replace", str(ex))
            return False
        self.mark_dirty(self.ga_path, f"colour of #{e.id}")
        self.gallery_layout()
        self.after(300, lambda: self.gallery_select(e, k))
        self.status.set(f"Colour of #{e.id} changed - press Save to write the file.")
        return True

    def gallery_frames_from_gif(self, path: str | None = None) -> int:
        """Own animation from one GIF: its frames become the frames of the picked sprite."""
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or self.ga_kind not in zlibnos.SPRITE_KINDS:
            messagebox.showinfo("Frames", "Open a sprite archive (NSmpData, NSppData) and click a sprite first.")
            return 0
        path = path or filedialog.askopenfilename(title=T("Your animation (GIF)"), filetypes=[("GIF", "*.gif")])
        if not path:
            return 0
        try:
            with open(path, "rb") as f:
                w, h, frames = gif.decode(f.read())
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Frames", str(ex))
            return 0
        if not frames:
            return 0
        if len(frames) > 64:
            frames = frames[:64]
        return self.gallery_frames_from_files(pictures=[(w, h, px) for px in frames], label="GIF")

    def gallery_frames_from_files(self, paths: list[str] | None = None, pictures=None, label: str = "") -> int:
        """Own animation: every frame of the picked sprite is replaced by your PNG files (sorted by name)."""
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or self.ga_kind not in zlibnos.SPRITE_KINDS:
            messagebox.showinfo("Frames", "Open a sprite archive (NSmpData, NSppData) and click a sprite first.")
            return 0
        if pictures is None and paths is None:
            paths = list(filedialog.askopenfilenames(title=T("PNG files of the frames, in order"),
                                                     filetypes=[("PNG", "*.png")]))
        if pictures is None and not paths:
            return 0
        e, k = sel
        old = zlibnos.frames(e.data())
        real = [f for f in old if f[0] and f[1]]
        # feet of the old sprite: bottom centre of its first frame, measured from the hot spot
        foot_x = (real[0][0] // 2 - real[0][2]) if real else 0
        foot_y = (real[0][1] - real[0][3]) if real else 0
        new = []
        try:
            if pictures is None:
                pictures = []
                for p in sorted(paths):
                    with open(p, "rb") as f:
                        pictures.append(zlibnos.read_png(f.read()))
            for w, h, px in pictures:
                new.append((w, h, w // 2 - foot_x, h - foot_y, px))
            zlibnos.set_data(e, zlibnos.encode_frames(new))
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Cannot replace", str(ex))
            return 0
        self.mark_dirty(self.ga_path, f"{len(new)} own frames in sprite #{e.id}")
        self.gallery_layout()
        self.after(300, lambda: self.gallery_select(e, k))
        self.status.set(f"Sprite #{e.id} now has {len(new)} frames (it had {len(old)}) - check the frame order "
                        "in Tools, Whole character, then press Save.")
        return len(new)

    # ------------------------------------------------------------------ 36: frame order
    def layer_order_set(self, look_id: int, order: list[int], frame: int | None = None) -> int:
        """Which part of a player look lies over which (NSpmData), for one frame or for all. Other looks that share the
        list change with it. -> how many looks that are"""
        looks = self.looks_get(True)
        e = looks.orders.get(looks.by_id[look_id]["remap"]) if looks else None
        rows = sprites.read_orders(e.data()) if e is not None else []
        if not rows:
            raise ValueError(T("The game has no such list for this look."))
        if sorted(order) != list(range(8)):
            raise ValueError(T("Type each of the numbers 0 to 7 once, bottom first."))
        for i in range(len(rows)):
            if frame is None or i == frame:
                rows[i] = list(order)
        path, _, entries = self._read_any(self.gpath("NSpmData.NOS"))
        entry = next(x for x in entries if x.id == e.id)
        zlibnos.set_data(entry, sprites.write_orders(rows))
        looks.orders[entry.id] = entry
        self.mark_dirty(path, f"draw order of the parts, list {entry.id}")
        return sum(1 for x in looks.index if x["remap"] == entry.id)

    def animation_set(self, player: bool, look_id: int, order: list[int], loop: bool) -> bool:
        """Write another play order for the animation of a look (NSpcData / NSmcData)."""
        looks = self.looks_get(player)
        e_index = looks.by_id[look_id]
        name = "NSpcData.NOS" if player else "NSmcData.NOS"
        path, _, entries = self._read_any(self.gpath(name))
        entry = next((e for e in entries if e.id == e_index["anim"]), None)
        if entry is None:
            messagebox.showinfo("Animation", "This look has no animation of its own.")
            return False
        try:
            zlibnos.set_data(entry, sprites.write_animation(order, loop, entry.data()))
        except ValueError as ex:
            messagebox.showerror("Animation", str(ex))
            return False
        looks.anims[entry.id] = entry
        self.mark_dirty(path, f"frame order of animation {entry.id}")
        self.status.set(f"Frame order of animation {entry.id} changed - press Save to write the file.")
        return True
