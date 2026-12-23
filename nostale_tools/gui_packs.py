"""Mod packs: the window that makes one (version, what is new, pictures, packs it needs), several packs into one with a say
in every clash, the packs that are on this client, and a finished website with packs.  App inherits PacksMixin.
"""
from __future__ import annotations

import datetime
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import i18n, modpack
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


def file_types():
    return [("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")]


class PacksMixin:
    PACK_TOOLS = [("Create mod pack…", "modpack_create"), ("Apply mod pack…", "modpack_apply"),
                  ("Several packs into one…", "modpack_merge"), ("Packs on this client…", "open_installed_packs"),
                  ("Website with my packs (GitHub Pages)…", "modpack_site")]

    # ------------------------------------------------------------------ 147, 142, 145, 141: making one
    def modpack_dialog(self, pairs) -> None:
        win = tk.Toplevel(self, bg=G.BG)
        win.title(T("Mod pack"))
        self._pack_win = win
        tk.Label(win, text=T("Create mod pack"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(14, 2))
        last = self._json("last_pack.json")
        v = {k: tk.StringVar() for k in ("name", "author", "version", "needs", "picture")}
        v["name"].set(last.get("name") or "My mod")
        v["author"].set(last.get("author") or "")
        v["version"].set(modpack.next_version(last["version"]) if last.get("version") else "1.0")
        st = {"changes": last.get("changes", []), "pictures": [], "of": last.get("name", "")}

        def lab(row, text, where="w"):
            tk.Label(win, text=T(text), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).grid(row=row, column=0, sticky=where, padx=18, pady=4)

        def area(row, height, text=""):
            t = tk.Text(win, width=52, height=height, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat",
                        font=(G.UI, 10), highlightthickness=0, wrap="word")
            t.insert("1.0", text)
            t.grid(row=row, column=1, columnspan=2, sticky="w", padx=(0, 18), pady=4)
            return t
        for r, (key, label) in enumerate((("name", "Name"), ("author", "Author"), ("version", "Version")), start=1):
            lab(r, label)
            ttk.Entry(win, textvariable=v[key], width=44 if key != "version" else 12).grid(row=r, column=1, sticky="w")
        self.button(win, "Next version of a pack…", lambda: load_old(), None, "Small.TButton").grid(
            row=3, column=2, sticky="e", padx=(6, 18))
        lab(4, "Description", "nw")
        t_desc = area(4, 5, last.get("description", ""))
        lab(5, "What is new in this version", "nw")
        t_new = area(5, 4)
        lab(6, "Pictures")
        l_pic = tk.Label(win, text="-", bg=G.BG, fg=G.TEXT, font=(G.UI, 9))
        l_pic.grid(row=6, column=1, sticky="w")
        self.button(win, "Browse…", lambda: pick(), None, "Small.TButton").grid(row=6, column=2, sticky="e", padx=(6, 18))
        lab(7, "Needs these packs first")
        ttk.Entry(win, textvariable=v["needs"], width=44).grid(row=7, column=1, sticky="w")
        tk.Label(win, text=T("name 1.0, other name"), bg=G.BG, fg=G.DIM, font=(G.UI, 8)).grid(row=7, column=2, sticky="w", padx=6)
        v_kit = tk.BooleanVar(value=True)
        tk.Checkbutton(win, text=T("Also make a folder for players (pack + file to double-click + readme)"), variable=v_kit,
                       bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD, activebackground=G.BG, activeforeground=G.TEXT,
                       highlightthickness=0).grid(row=8, column=0, columnspan=3, sticky="w", padx=18, pady=8)

        def show_pics():
            l_pic.configure(text=", ".join(os.path.basename(p) for p in st["pictures"])[:60] or "-")

        def pick(paths=None):
            paths = paths or filedialog.askopenfilenames(parent=win, filetypes=[("Picture", "*.png *.jpg *.jpeg")])
            st["pictures"] = [p for p in paths if p][:12]
            show_pics()

        def load_old(path=None):
            path = path or filedialog.askopenfilename(parent=win, filetypes=file_types())
            if not path:
                return None
            try:
                man = modpack.describe(path)
            except Exception as ex:  # noqa: BLE001
                messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{ex}", parent=win)
                return None
            v["name"].set(man.get("name", ""))
            v["author"].set(man.get("author", ""))
            v["version"].set(modpack.next_version(man.get("version", "")))
            v["needs"].set(needs_text(man.get("needs", [])))
            t_desc.delete("1.0", "end")
            t_desc.insert("1.0", man.get("description", ""))
            st["changes"], st["of"] = man.get("changes", []), man.get("name", "")
            return man

        def create(out=None):
            name = v["name"].get().strip() or "My mod"
            out = out or filedialog.asksaveasfilename(
                title="Save the mod pack", defaultextension=modpack.EXT, parent=win,
                initialfile="".join(c if c.isalnum() or c in " ._-" else "_" for c in f"{name} {v['version'].get()}".strip())
                + modpack.EXT, filetypes=file_types()[:1])
            if not out:
                return None
            pics = ([v["picture"].get()] if v["picture"].get() else []) + st["pictures"]
            news = t_new.get("1.0", "end").strip()
            ver = v["version"].get().strip()
            info = {"name": name, "author": v["author"].get().strip(), "description": t_desc.get("1.0", "end").strip(),
                    "version": ver, "changes": list(st["changes"]) if name == st["of"] else []}          # another mod has a history of its own
            if news:
                info["changes"] = [{"version": ver, "date": datetime.date.today().isoformat(), "text": news}] + [
                    c for c in info["changes"] if c.get("version") != ver]
            needs, kit = parse_needs(v["needs"].get()), v_kit.get()
            win.destroy()
            self.busy(True, "Building the mod pack…")

            def work():
                res = modpack.create(pairs, out, info["name"], info["author"], info["description"], pics[0] if pics else None,
                                     ver, info["changes"], needs, pics[1:])
                kit_dir = None
                if kit and res:
                    kit_dir = os.path.splitext(out)[0] + " - for players"
                    modpack.make_kit(out, kit_dir, sys.executable if getattr(sys, "frozen", False) else None)
                return res, out, kit_dir
            self._json("last_pack.json").update(info)
            self._json_save("last_pack.json")
            self.run_bg("pack_kit", work)
            return out
        bar = tk.Frame(win, bg=G.BG)
        bar.grid(row=9, column=0, columnspan=3, sticky="e", padx=18, pady=(4, 14))
        self.button(bar, "Create", create, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Cancel", win.destroy, None, "Small.TButton").pack(side="right", padx=8)
        win.v, win.t_desc, win.t_new, win.create, win.v_kit, win.pick, win.load_old = v, t_desc, t_new, create, v_kit, pick, load_old

    # ------------------------------------------------------------------ what is on this client
    def packs_installed(self) -> list[dict]:
        return self._json("packs.json").setdefault(os.path.normcase(os.path.abspath(self.game_dir.get())), [])

    def pack_note(self, path: str, on: bool = True) -> None:
        """Remember that a pack was put on (or taken off) this client."""
        try:
            man = modpack.describe(path)
        except Exception:  # noqa: BLE001
            return
        rows = self.packs_installed()
        rows[:] = [r for r in rows if r.get("name", "").lower() != man.get("name", "").lower()]
        if on:
            rows.append({"name": man.get("name", ""), "version": man.get("version", ""), "author": man.get("author", ""),
                         "time": datetime.datetime.now().isoformat(sep=" ", timespec="minutes"), "path": os.path.abspath(path)})
        self._json_save("packs.json")

    def pack_in_game(self, path: str) -> list[str]:
        """Where to look in the running game after this pack is on - and what only shows when the server has it too."""
        maps_, recs, other = set(), {}, set()
        for rel, keys in modpack.touched(path).items():
            name = os.path.basename(rel).upper()
            for kind, entry, key in keys:
                if name.startswith(("NSTUDATA", "NSTCDATA")) and kind == "entry" and key.isdigit():
                    maps_.add(int(key))
                elif kind == "record":
                    recs.setdefault(entry.lower().replace(".dat", ""), set()).add(key)
                elif name.startswith("NSLANG"):
                    other.add("texts")
                elif "wave" in rel.lower():
                    other.add("sounds")
                elif name.startswith(("NSIP", "NSMN", "NSMP", "NSPP", "NSPN")):
                    other.add("pictures of items, monsters or players")
        lines = []
        if maps_:
            lines.append(T("Maps to walk to") + ": " + ", ".join(f"{self._map_name(m)} ({m})" if self.mp_entries_stu else str(m) for m in sorted(maps_)[:12])
                         + (" …" if len(maps_) > 12 else ""))
        for kind in sorted(recs):
            nums = sorted(recs[kind], key=lambda v: int(v) if v.lstrip("-").isdigit() else 0)
            lines.append(f"{T(kind)}: " + ", ".join(nums[:10]) + (" …" if len(nums) > 10 else ""))
        if other:
            lines.append(T("Also changed") + ": " + ", ".join(T(o) for o in sorted(other)))
        if recs:
            lines.append("⚠ " + T("Strength, drops, shops, quests and where monsters stand come from the server: they only change in the game when the server has the same data."))
        return lines

    def pack_warnings(self, man: dict) -> str:
        """Lines for the question before a pack goes on: who made it, what it needs, programs it changes."""
        lines = [f"{man.get('name', 'Mod pack')} {man.get('version', '')}".strip()]
        lines.append(T("Author") + ": " + (man.get("author") or T("not given")))
        for m in man.get("made_of", []):
            lines.append(f"   • {m.get('name', '')} {m.get('version', '')}  ({m.get('author') or '?'})")
        if man.get("changes"):
            c = man["changes"][0]
            lines += ["", T("What is new in this version") + ":", c.get("text", "")[:500]]
        miss = modpack.missing_needs(man, self.packs_installed())
        if miss:
            lines += ["", "⚠ " + T("Needs these packs first") + ": " + ", ".join(miss)]
        prog = modpack.programs(man)
        if prog:
            lines += ["", "⚠ " + T("This pack changes a program file. Only put it on when you trust the author") + ": " + ", ".join(prog)]
        old = next((r for r in self.packs_installed() if r.get("name", "").lower() == man.get("name", "").lower()), None)
        if old and old.get("version") and man.get("version"):
            lines += ["", M(f"On this client now: version {old['version']}")]
        return "\n".join(lines)

    def open_installed_packs(self):
        rows = [(r["name"], r.get("version", ""), r.get("author", ""), r.get("time", ""), r.get("path", ""))
                for r in self.packs_installed()]
        win = self._list_window("Packs on this client", "Packs this program put on the chosen client, newest last.",
                                ("name", "version", "author", "when", "file"), (200, 70, 130, 130, 300), rows)

        def off():
            if not win.tree.selection():
                return None
            path = rows[int(win.tree.selection()[0])][4]
            if not os.path.isfile(path):
                messagebox.showinfo("Mod pack", "The file of this pack is no longer there. Pick it under Take a pack off again.",
                                    parent=win)
                return None
            res = self.modpack_remove(path)
            if res is not None:
                win.destroy()
            return res
        self.button(win.bar, "Take it off…", off, None, "Small.TButton").pack(side="right", padx=8)
        win.off = off
        return win

    # ------------------------------------------------------------------ 146: several into one
    def modpack_merge(self, paths: list[str] | None = None):
        paths = paths or list(filedialog.askopenfilenames(title=T("Packs to join, in order"), filetypes=file_types()))
        if len(paths) < 2:
            if paths:
                messagebox.showinfo("Mod pack", "Pick at least two packs.")
            return None
        try:
            mans = [modpack.check(modpack.describe(p)) for p in paths]
            keys = [modpack.touched(p) for p in paths]
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{ex}")
            return None
        names = [f"{m.get('name', '')} {m.get('version', '')}".strip() or os.path.basename(p) for m, p in zip(mans, paths)]
        clash: dict[tuple, list[int]] = {}
        for i, t in enumerate(keys):
            for rel, ks in t.items():
                for k in ks:
                    clash.setdefault((rel, k), []).append(i)
        clash = {k: v for k, v in clash.items() if len(v) > 1}
        winners = {k: v[-1] for k, v in clash.items()}
        win = self._form("Several packs into one", "Everything of all packs goes into the new one. The list shows what more than one "
                         "of them changes: double-click a row to let another pack win there.",
                         (("name", "Name", " + ".join(m.get("name", "") for m in mans)[:60], None), ("author", "Author", ", ".join(
                             dict.fromkeys(m["author"] for m in mans if m.get("author"))), None), ("version", "Version", "1.0", None),
                          ("desc", "Description", "", None)), "900x640")
        tree = self.tree(win.box, ("file", "part", "number / key", "wins"), (180, 200, 120, 260), icon_col=False)
        order = sorted(clash, key=lambda k: (k[0], k[1][1], len(k[1][2]), k[1][2]))
        for i, (rel, k) in enumerate(order[:5000]):
            tree.insert("", "end", iid=str(i), values=(rel.split("/")[-1], k[1] or k[0], k[2], names[winners[(rel, k)]]),
                        tags=("odd",) if i % 2 else ())
        win.out.configure(text=M(f"{len(paths)} packs, {len(clash)} things are changed by more than one"), fg=G.TEXT)

        def flip(*_):
            for iid in tree.selection():
                key = order[int(iid)]
                who = clash[key]
                winners[key] = who[(who.index(winners[key]) + 1) % len(who)]
                tree.set(iid, "wins", names[winners[key]])

        def all_from(i):
            for iid in tree.get_children():
                key = order[int(iid)]
                if i in clash[key]:
                    winners[key] = i
                    tree.set(iid, "wins", names[i])

        def go(out=None):
            out = out or filedialog.asksaveasfilename(defaultextension=modpack.EXT, parent=win, filetypes=file_types()[:1],
                                                      initialfile="joined" + modpack.EXT)
            if not out:
                return None
            if os.path.abspath(out) in [os.path.abspath(p) for p in paths]:
                messagebox.showerror("Mod pack", "Choose a new file - this one is one of the packs.", parent=win)
                return None
            try:
                res = modpack.merge(paths, out, win.v["name"].get().strip() or "Mod pack", win.v["author"].get().strip(),
                                    win.v["desc"].get().strip(), win.v["version"].get().strip(), winners)
            except (OSError, ValueError) as ex:
                messagebox.showerror("Mod pack", str(ex), parent=win)
                return None
            win.out.configure(text=M(f"Joined pack saved: {sum(res.values())} changes in {len(res)} files"), fg=G.GREEN)
            return res
        tree.bind("<Double-1>", flip)
        self.button(win.bar, "Join them…", go, "ok", "Accent.TButton").pack(side="right")
        if clash:
            self.button(win.bar, "Another pack wins here", flip, None, "Small.TButton").pack(side="left")
            for i, n in enumerate(names[:3]):
                self.button(win.bar, M(f"Always {n[:18]}"), lambda i=i: all_from(i), None, "Small.TButton").pack(side="left", padx=(6, 0))
        win.go, win.flip, win.all_from, win.tree, win.clash = go, flip, all_from, tree, clash
        return win

    # ------------------------------------------------------------------ 140: website
    def modpack_site(self, paths: list[str] | None = None, out: str | None = None):
        paths = paths or list(filedialog.askopenfilenames(title=T("Open a mod pack"), filetypes=file_types()))
        if not paths:
            return None
        out = out or filedialog.askdirectory(title=T("Empty folder for the website"))
        if not out:
            return None
        files = modpack.gallery_site(paths, out, T("Mod packs"))
        text = M(f"The website is in {out}. Put its files into a GitHub repository and turn on Settings → Pages, or upload them to "
                 f"any web host.")
        self.status.set(text)
        messagebox.showinfo("Mod pack", text)
        return files


def parse_needs(text: str) -> list[dict]:
    """"Base mod 1.2, Icons" -> [{"name": "Base mod", "version": "1.2"}, {"name": "Icons", "version": ""}]"""
    out = []
    for part in text.split(","):
        words = part.split()
        if not words:
            continue
        ver = words.pop() if len(words) > 1 and words[-1].replace(".", "").isdigit() else ""
        out.append({"name": " ".join(words), "version": ver})
    return out


def needs_text(needs: list[dict]) -> str:
    return ", ".join(f"{n['name']} {n.get('version', '')}".strip() for n in needs)
