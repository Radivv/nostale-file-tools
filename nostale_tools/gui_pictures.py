"""Pictures: icons made from your own picture, icons that look alike, all icons of a category into a folder, icon packs,
and the old and the new picture under one slider.  App inherits PicturesMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from . import i18n, pictools, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class PicturesMixin:
    PICTURE_TOOLS = [("Icon from your own picture…", "open_icon_maker"), ("Icons that look like this one…", "open_similar_icons"),
                     ("Old and new picture with a slider…", "open_before_after"), None,
                     ("Icons of items into a folder (by name)…", "open_icon_export"),
                     ("Save the pictures in the list as an icon pack…", "save_icon_pack"),
                     ("Put an icon pack in…", "load_icon_pack")]

    # ------------------------------------------------------------------ the icon archive
    def icons_open(self) -> tuple[str, dict]:
        """(path of NSipData, {icon number: entry}) - the same entries the Gallery and the item editor use."""
        path = self.gpath("NSipData.NOS")
        path, _, entries = self._read_any(path)
        return path, {e.id: e for e in entries}

    def icon_picture(self, number: int):
        try:
            _, by = self.icons_open()
            img = zlibnos.image(24, by[int(number)].data())
            return img[:3] if img and img[0] else None
        except (KeyError, OSError, ValueError):
            return None

    def _to_gallery(self, want: str = "") -> None:
        """Show the icon archive in the Gallery."""
        self._ga_want = want
        self.show("gallery")
        self.gallery_open("NSipData.NOS")

    # ------------------------------------------------------------------ 108: icon from a picture
    def open_icon_maker(self, picture=None):
        try:
            _, by = self.icons_open()
        except Exception:  # noqa: BLE001
            messagebox.showinfo("Pictures", "NSipData.NOS was not found in the game folder.")
            return None
        sel = getattr(self, "ga_sel_entry", None)
        start = sel[0].id if sel and getattr(self, "ga_kind", 0) == 24 else ""
        win = self._form("Icon from your own picture", "Pick a PNG (best with a transparent background) or the number of an "
                         "icon. It is cut to its edges, resized in good quality, and gets an outline and a shadow like the "
                         "icons of the game.",
                         (("own", "Picture: icon number", start, None), ("size", "Size of the icon in pixels", 36, None),
                          ("percent", "How much of the icon it fills %", 88, None),
                          ("back", "Background: icon number (empty = none)", "", None),
                          ("border", "Edge of the background kept on top (pixels)", 0, None),
                          ("line", "Thin outline", True, bool), ("dark", "Shadow", True, bool),
                          ("item", "Give it to item number (empty = nobody)", self._picked("item"), None)), "760x720")
        st = {"file": picture, "color": None, "out": None}
        self._name_hint(win, "item", self._iname)
        cv = tk.Canvas(win.box, bg="#50555f", highlightthickness=0, height=240)
        cv.pack(fill="both", expand=True)

        def make(*_):
            num = (lambda k, d=0: int(win.v[k].get().strip()) if win.v[k].get().strip().lstrip("-").isdigit() else d)
            pic = st["file"] or self.icon_picture(num("own", -1))
            cv.delete("all")
            st["out"] = None
            if pic is None:
                win.out.configure(text=T("Pick a picture first."), fg=G.DIM)
                return None
            size = max(8, min(128, num("size", 36)))
            back = self.icon_picture(num("back", -1)) if win.v["back"].get().strip() else None
            st["out"] = pictools.make_icon(pic, size, max(5, min(200, num("percent", 88))), back, st["color"],
                                           max(0, min(size // 2, num("border"))), bool(win.v["line"].get()),
                                           bool(win.v["dark"].get()))
            big = self.photo(*pictools.smooth(*pic, *(max(1, pic[0] * 200 // max(pic[:2])), max(1, pic[1] * 200 // max(pic[:2])))),
                             200)
            k = max(1, 200 // size)
            w, h, px = st["out"]
            zoom = self.photo(w * k, h * k, zlibnos.resize(w, h, px, w * k, h * k), w * k)
            real = self.photo(w, h, px, size)
            cv.create_image(120, 120, image=big)
            cv.create_text(245, 120, text="→", fill="#ffffff", font=(G.UI, 24))
            cv.create_image(380, 120, image=zoom)
            cv.create_image(560, 120, image=real)
            cv.create_text(560, 120 + size, text=f"{size} × {size}", fill="#ffffff", font=(G.UI, 9))
            cv._keep = (big, zoom, real)
            win.out.configure(text=T("Left your picture, then the icon enlarged and in its real size."), fg=G.DIM)
            return st["out"]

        def pick_file():
            dec = self.read_picture_file(T("Picture for the icon"))
            if dec:
                if max(dec[:2]) > 1200:                       # a photo: first down to a size that is quick to work with
                    f = 600 / max(dec[:2])
                    nw, nh = max(1, int(dec[0] * f)), max(1, int(dec[1] * f))
                    dec = (nw, nh, zlibnos.resize(*dec, nw, nh))
                st["file"] = dec
                make()

        def pick_color():
            got = colorchooser.askcolor(parent=win)
            st["color"] = tuple(int(c) for c in got[0]) if got and got[0] else None
            make()

        def go():
            pic = make()
            if pic is None:
                return None
            path, entries = self.icons_open()
            number = max(entries) + 1
            like = next(iter(entries.values()))
            e = zlibnos.ZEntry(id=number, date=like.date, size=0, packed=0, compressed=like.compressed, raw=b"")
            zlibnos.set_data(e, zlibnos.encode_frames([(pic[0], pic[1], 0, 0, pic[2])]))
            self._read_any(path)[2].append(e)
            if getattr(self, "ga_kind", 0) == 24 and self.ga_all is not self._read_any(path)[2]:
                self.ga_all.append(e)
            if getattr(self, "icon_archive", None):
                self.icon_archive[1][number] = e
            self.mark_dirty(path, f"new icon #{number}")
            text = M(f"New icon #{number}")
            item = win.v["item"].get().strip()
            if item.isdigit() and self._shown("item", item):
                self._set_values("item", item, {"icon": number})
                self.refresh_records("item", [item])
                text += "  →  " + self._iname(item)
            win.out.configure(text=text, fg=G.GREEN)
            self.status.set(text)
            return number
        for v in win.v.values():
            v.trace_add("write", make)
        own = win.v["own"]
        own.trace_add("write", lambda *_: (st.update(file=None), make()) if own.get().strip() else None)
        self.button(win.bar, "Your picture (PNG)…", pick_file, "open", "Small.TButton").pack(side="left")
        self.button(win.bar, "Colour under it…", pick_color, None, "Small.TButton").pack(side="left", padx=8)
        self.button(win.bar, "Add the icon to the game", go, "ok", "Accent.TButton").pack(side="right")
        make()
        win.make, win.go, win.st = make, go, st
        return win

    # ------------------------------------------------------------------ 109: icons that look alike
    def open_similar_icons(self, number: int | None = None):
        sel = getattr(self, "ga_sel_entry", None)
        if number is None and sel and getattr(self, "ga_kind", 0) == 24:
            number = sel[0].id
        if number is None and self.db:
            item = self._picked("item")
            number = int(self.icon_of.get(str(item), -1)) if item else None
        if number is None or number < 0:
            messagebox.showinfo("Pictures", "Click an icon in the Gallery (NSipData) or pick an item in the Database first.")
            return None
        try:
            _, by = self.icons_open()
            mine = pictools.look_of(*zlibnos.image(24, by[number].data())[:3])
        except Exception:  # noqa: BLE001
            mine = None
        if mine is None:
            messagebox.showinfo("Pictures", "This icon is empty or missing.")
            return None
        win = self.tool_window("Icons that look like this one", "860x640")
        tk.Label(win, text=T("Icons that look like this one") + f"  ·  #{number}", bg=G.BG, fg=G.ACCENT,
                 font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Compared by shape and colours, the closest first. Click one to open it in the Gallery."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        cv = tk.Canvas(win, bg=G.PANEL, highlightthickness=0)
        sb = ttk.Scrollbar(win, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y", pady=12)
        cv.pack(fill="both", expand=True, padx=(16, 0), pady=12)
        wait = cv.create_text(20, 20, anchor="nw", text=T("Comparing…"), fill=G.DIM, font=(G.UI, 11))
        store = self.__dict__.setdefault("_icon_looks", {})
        todo = list(by.items())

        def work(i: int = 0):
            if not cv.winfo_exists():
                return
            for n, e in todo[i:i + 400]:
                key = (n, e.size)
                if key not in store:
                    try:
                        store[key] = pictools.look_of(*zlibnos.image(24, e.data())[:3])
                    except Exception:  # noqa: BLE001
                        store[key] = None
            if i + 400 < len(todo):
                win.after(1, lambda: work(i + 400))
            else:
                show()

        def show():
            cv.delete(wait)
            near = sorted((pictools.distance(mine, store[(n, e.size)]), n) for n, e in todo if n != number and store.get((n, e.size)))
            win.found = near[:84]
            names, cv._keep = self._icon_names(), []
            for k, (d, n) in enumerate([(0.0, number)] + win.found):
                x, y = 8 + (k % 7) * 114, 8 + (k // 7) * 104
                tag = f"i{n}"
                cv.create_rectangle(x, y, x + 106, y + 96, fill=G._c("#20242c"), outline=G.ACCENT if not k else G._c("#20242c"),
                                    tags=(tag,))
                p = self.photo(*zlibnos.image(24, by[n].data())[:3], 56)
                cv._keep.append(p)
                cv.create_image(x + 53, y + 36, image=p, tags=(tag,))
                nm = (names.get(str(n)) or [""])[0]
                cv.create_text(x + 53, y + 72, text=f"#{n}", fill=G.ACCENT, font=(G.UI, 8, "bold"), tags=(tag,))
                cv.create_text(x + 53, y + 86, text=nm[:15], fill=G.DIM, font=(G.UI, 8), tags=(tag,))
                cv.tag_bind(tag, "<Button-1>", lambda _e, n=n: self._to_gallery(str(n)))
            cv.configure(scrollregion=(0, 0, 810, 8 + ((len(win.found) + 7) // 7) * 104))
        win.found = None
        work()
        return win

    # ------------------------------------------------------------------ 110: icons of a category
    def icon_groups(self) -> dict[str, list[tuple[int, int, str]]]:
        """{type of item: [(item, icon, name)]}"""
        out: dict[str, list] = {}
        for v, it in self.gd.get("items", {}).items():
            if it.get("icon") is not None and str(v).isdigit() and int(it["icon"]) >= 0:
                kind = " - ".join(str(x) for x in (it.get("type"), it.get("slot")) if x) or "other"
                out.setdefault(kind, []).append((int(v), int(it["icon"]), it.get("name") or self._iname(v)))
        return dict(sorted(out.items()))

    def export_icons(self, rows, folder: str, scale: int = 1) -> int:
        """rows [(item, icon, name)] -> PNG files "<item> <name>.png"."""
        _, by = self.icons_open()
        os.makedirs(folder, exist_ok=True)
        n = 0
        for item, icon, name in rows:
            try:
                w, h, px = zlibnos.image(24, by[icon].data())[:3]
            except Exception:  # noqa: BLE001
                continue
            if not w:
                continue
            if scale > 1:
                w, h, px = pictools.smooth(w, h, px, w * scale, h * scale)
            with open(os.path.join(folder, f"{item} {pictools.safe_name(name)}".strip() + ".png"), "wb") as f:
                f.write(zlibnos.png(w, h, px))
            n += 1
        return n

    def open_icon_export(self):
        if not self._need_db():
            return None
        groups = self.icon_groups()
        win = self.tool_window("Icons of items into a folder", "640x640")
        tk.Label(win, text=T("Icons of items into a folder"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Pick one or more kinds of items (Ctrl + click). Every icon becomes a PNG named after its item."),
                 bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=600, justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        tree = self.tree(box, ("kind", "items"), (440, 100), icon_col=False)
        keys = list(groups)
        for i, k in enumerate(keys):
            tree.insert("", "end", iid=str(i), values=(" - ".join(T(x) for x in k.split(" - ")), len(groups[k])),
                        tags=("odd",) if i % 2 else ())
        big = tk.BooleanVar(value=False)
        ttk.Checkbutton(bar, text=T("Four times larger"), variable=big).pack(side="left")

        def go(folder: str | None = None):
            sel = [keys[int(i)] for i in tree.selection()]
            if not sel:
                messagebox.showinfo("Pictures", "Pick a kind of items in the list first.", parent=win)
                return 0
            folder = folder or filedialog.askdirectory(title=T("Folder for the icons"))
            if not folder:
                return 0
            n = sum(self.export_icons(groups[k], os.path.join(folder, pictools.safe_name(k)), 4 if big.get() else 1)
                    for k in sel)
            self.status.set(M(f"{n} icons saved in {folder}"))
            return n
        self.button(bar, "Save the icons…", go, "export", "Accent.TButton").pack(side="right")
        win.tree, win.go = tree, go
        return win

    # ------------------------------------------------------------------ 105: icon packs
    def save_icon_pack(self, path: str | None = None, title: str | None = None, author: str | None = None) -> int:
        rows = list(getattr(self, "ga_list", []) or [])
        if getattr(self, "ga_kind", 0) not in zlibnos.IMAGE_KINDS or not rows or len(rows) > 2000:
            messagebox.showinfo("Pictures", "Open an archive in the Gallery and narrow the list with the filter box first (up to "
                                "2000 pictures).")
            return 0
        path = path or filedialog.asksaveasfilename(defaultextension=".zip", initialfile="icons.zip",
                                                    filetypes=[("Icon pack", "*.zip")])
        if not path:
            return 0
        names = self._icon_names() if self.ga_kind == 24 else {}
        pics = []
        for e in rows:
            img = zlibnos.image(self.ga_kind, e.data())
            if img and img[0]:
                pics.append((e.id, (names.get(str(e.id)) or [""])[0], img[:3]))
        n = pictools.write_pack(path, pics, {"title": title or os.path.splitext(os.path.basename(path))[0],
                                             "author": author or "", "archive": os.path.basename(self.ga_path)})
        self.status.set(M(f"{n} pictures saved in {path}"))
        return n

    def load_icon_pack(self, path: str | None = None, new_numbers: bool | None = None) -> list[tuple[int, int]]:
        """Pictures of a pack under their own numbers, or under new ones: [(number in the pack, number here)]."""
        path = path or filedialog.askopenfilename(filetypes=[("Icon pack", "*.zip"), ("All files", "*.*")])
        if not path:
            return []
        try:
            info, pics = pictools.read_pack(path)
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Pictures", str(ex))
            return []
        if not pics:
            messagebox.showinfo("Pictures", "There are no pictures named by number in this file.")
            return []
        arc = os.path.basename(str(info.get("archive") or "NSipData.NOS"))
        target, kind, entries = self._read_any(self.gpath(arc))
        if kind not in zlibnos.IMAGE_KINDS:
            messagebox.showerror("Pictures", "This archive holds no pictures.")
            return []
        by = {e.id: e for e in entries}
        taken = sum(1 for n in pics if n in by)
        if new_numbers is None and kind == 24 and taken:
            ans = messagebox.askyesnocancel("Icon pack", f"{len(pics)} pictures, {taken} of their numbers are already used "
                                            f"here.\n\nYes = replace the pictures under these numbers\nNo = add all of them "
                                            f"under new numbers")
            if ans is None:
                return []
            new_numbers = not ans
        done, nxt = [], max(by, default=0) + 1
        for n, (w, h, px) in sorted(pics.items()):
            try:
                if n in by and not new_numbers:
                    old = by[n].data()
                    cur = zlibnos.image(kind, old)
                    if kind == 24:
                        zlibnos.set_data(by[n], zlibnos.encode_frames([(w, h, 0, 0, px)]))
                    else:
                        if (w, h) != tuple(cur[:2]):
                            w, h, px = pictools.smooth(w, h, px, cur[0], cur[1])
                        zlibnos.set_data(by[n], zlibnos.encode_image(kind, old, w, h, px))
                    done.append((n, n))
                elif kind == 24:
                    to = nxt if new_numbers else n
                    nxt = max(nxt, to) + 1
                    like = entries[0]
                    e = zlibnos.ZEntry(id=to, date=like.date, size=0, packed=0, compressed=like.compressed, raw=b"")
                    zlibnos.set_data(e, zlibnos.encode_frames([(w, h, 0, 0, px)]))
                    entries.append(e)
                    by[to] = e
                    if getattr(self, "icon_archive", None):
                        self.icon_archive[1][to] = e
                    done.append((n, to))
            except ValueError:
                continue
        entries.sort(key=lambda e: e.id)
        if done:
            self.mark_dirty(target, f"{len(done)} pictures from {os.path.basename(path)}")
            if getattr(self, "ga_kind", 0) and os.path.normcase(getattr(self, "ga_path", "")) == os.path.normcase(
                    os.path.abspath(target)):
                self.ga_all = entries
                self.gallery_filter()
        rows = [(a, b, next((x.get("name", "") for x in info["icons"] if x.get("number") == a), "")) for a, b in done]
        self._list_window("Icon pack", M(f"{info.get('title') or os.path.basename(path)}  {info.get('author') or ''}: "
                          f"{len(done)} pictures are in. Press Save to write the file. To use a new icon, type its new number as "
                          f"Icon number in an item."), ("number in the pack", "number here", "name"), (140, 140, 420), rows)
        return done

    # ------------------------------------------------------------------ 112: old and new
    def open_before_after(self):
        sel = getattr(self, "ga_sel_entry", None)
        if not sel or self.ga_kind not in zlibnos.IMAGE_KINDS | zlibnos.SPRITE_KINDS:
            messagebox.showinfo("Pictures", "Click a picture in the Gallery first.")
            return None
        e = sel[0]
        new = self.ga_sel[:3]
        bak = self.ga_path + ".bak"
        old = None
        for src in (bak, self.ga_path):                       # the first original, or the file before the unsaved change
            if os.path.isfile(src) and old is None:
                try:
                    x = next((o for o in zlibnos.read_archive(src)[1] if o.id == e.id), None)
                    if x is not None:
                        if self.ga_kind in zlibnos.SPRITE_KINDS:
                            bw, bh, pics = zlibnos.compose(zlibnos.frames(x.data()))
                            old = (bw, bh, pics[min(self.ga_frame_no, len(pics) - 1)])
                        else:
                            old = zlibnos.image(self.ga_kind, x.data())[:3]
                except Exception:  # noqa: BLE001
                    old = None
        if old is None:
            messagebox.showinfo("Pictures", "This picture is new - there is no older one to compare with.")
            return None
        win = self.tool_window("Old and new picture", "860x680")
        tk.Label(win, text=T("Old and new picture") + f"  ·  #{e.id}", bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        same = tuple(old) == tuple(new)
        tk.Label(win, text=T("Both pictures are the same.") if same else T("Move the mouse over the picture: left of the line "
                 "is the old one, right of it the new one."), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(anchor="w", padx=16)
        cv = tk.Canvas(win, bg=G._c("#16181d"), highlightthickness=0)
        cv.pack(fill="both", expand=True, padx=16, pady=12)
        w, h = max(old[0], new[0]), max(old[1], new[1])
        k = max(1, min(820 // max(1, w), 560 // max(1, h)))
        if w * k < 820 and h * k < 560 or k > 1:
            size = (w * k, h * k)
        else:
            f = min(820 / w, 560 / h, 1)
            size = (max(1, int(w * f)), max(1, int(h * f)))
        fit = (lambda p: zlibnos.resize(*p, *size))
        a, b = fit(old), fit(new)
        W, H = size

        def show(x: int):
            x = max(0, min(W, x))
            rows = b"".join(a[y * W * 4:(y * W + x) * 4] + b[(y * W + x) * 4:(y + 1) * W * 4] for y in range(H))
            p = self.photo(W, H, rows, max(W, H))
            cv.delete("all")
            cv.create_image(0, 0, image=p, anchor="nw")
            cv.create_line(x, 0, x, H, fill=G.ACCENT, width=2)
            cv.create_text(8, H + 14, anchor="nw", text=T("old"), fill=G.DIM, font=(G.UI, 10))
            cv.create_text(W - 8, H + 14, anchor="ne", text=T("new"), fill=G.DIM, font=(G.UI, 10))
            cv._keep = p
            win.at = x
        cv.bind("<Motion>", lambda ev: show(ev.x))
        show(W // 2)
        win.show, win.same = show, same
        return win
