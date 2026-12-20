"""Road map, stage 2 and 3: is my mod ready (everything you changed, checked like a player meets it), the list
of changes, a page for the team; and what a game update changed.  App inherits Stage2Mixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import datedit, gameedit, i18n, maps, modready, nos, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

READY_KINDS = ("item", "monster", "skill", "buff", "quest")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Stage2Mixin:
    STAGE2_TOOLS = [("Is my mod ready?…", "open_mod_ready"), ("List of my changes (for players)…", "save_changelog"),
                    ("Game versions (what an update changed)…", "open_game_versions")]

    # ------------------------------------------------------------------ what you changed
    def _bak_dat(self, name: str):
        bak = self.gpath("NSgtdData.NOS") + ".bak"
        if not os.path.isfile(bak):
            return None
        for e in nos.read_archive(bak):
            if e.name.lower() == name.lower():
                return datedit.DatFile(nos.decode(e))
        return None

    def my_mod(self) -> dict:
        """{kind: (new numbers, changed numbers)} against the .bak files; {"maps": [new map numbers]}."""
        self.flush_pending()
        out: dict = {}
        for kind in READY_KINDS:
            try:
                _, dat = self.dat_file(self.kind_file(kind))
            except Exception:  # noqa: BLE001
                continue
            out[kind] = modready.changed_records(self._bak_dat(gameedit.KINDS[kind]["file"]), dat)
        new_maps = []
        stu = self.gpath("NStuData.NOS")
        if os.path.isfile(stu) and os.path.isfile(stu + ".bak"):
            try:
                old = {e.id for e in zlibnos.read_archive(stu + ".bak")[1]}
                cur = self._read_any(stu)[2]
                new_maps = sorted(e.id for e in cur if e.id not in old)
            except Exception:  # noqa: BLE001
                new_maps = []
        out["maps"] = new_maps
        return out

    def mod_ready_rows(self) -> tuple[list[dict], dict]:
        mod = self.my_mod()
        rows: list[dict] = []
        icon_ids = None
        ip = self.gpath("NSipData.NOS")
        if os.path.isfile(ip):
            try:
                icon_ids = {e.id for e in self._read_any(ip)[2]}
            except Exception:  # noqa: BLE001
                icon_ids = None
        ids = {}
        for kind in ("item", "monster"):
            try:
                ids[kind] = set(self.dat_file(self.kind_file(kind))[1].index)
            except Exception:  # noqa: BLE001
                ids[kind] = None
        w = self._world() if hasattr(self, "_world") else None
        placed = ({int(m["vnum"]) for m in w.get("monsters", [])} | {int(n["vnum"]) for n in w.get("npcs", [])}
                  if w else None)
        counts = {}
        for kind in READY_KINDS:
            added, changed = mod.get(kind, ([], []))
            if not added and not changed:
                continue
            counts[kind] = (len(added), len(changed))
            _, dat = self.dat_file(self.kind_file(kind))
            table = gameedit.KINDS[kind]["table"]
            langs = {}
            for lc, _ in G.LANGS:
                lf = self.lang_file(lc, table)[1] if table else None
                if lf is not None:
                    langs[lc] = lf
            rows += modready.check(kind, dat, added + changed, langs, "uk" if "uk" in langs else
                                   next(iter(langs), "uk"), icon_ids, ids.get("item"), ids.get("monster"),
                                   placed if kind == "monster" and added else None)
        if mod.get("maps"):
            walk = {}
            tc = self.gpath("NStcData.NOS")
            if os.path.isfile(tc):
                try:
                    ents = {e.id: e for e in self._read_any(tc)[2]}
                    for m in mod["maps"]:
                        if m in ents:
                            c = maps.Cells(ents[m].data())
                            walk[m] = sum(1 for v in c.cells if not v & maps.BLOCKED)
                except Exception:  # noqa: BLE001
                    pass
            rows += modready.check_maps(mod["maps"], {m: self._map_name(m) for m in mod["maps"]}, w, walk)
            counts["maps"] = (len(mod["maps"]), 0)
        rows.sort(key=lambda r: ({"error": 0, "warning": 1}.get(r["level"], 2), r["group"]))
        return rows, counts

    def mod_fix(self, rows: list[dict]) -> int:
        """Fix what can be fixed by itself: a missing translation gets the text of the main language."""
        n = 0
        for r in rows:
            fix = r.get("fix")
            if not fix or fix[0] != "copy_text":
                continue
            _, lc, key = fix
            table = gameedit.KINDS[r["kind"]]["table"]
            lp, lf = self.lang_file(lc, table)
            _, main = self.lang_file("uk", table)
            if lf is None or main is None or key not in main.index:
                continue
            try:
                lf.set(key, main.get(key))
            except UnicodeEncodeError:
                continue
            self.mark_dirty(lp, f"{r['kind']} {r['vnum']}: text copied from English")
            r["fix"] = None
            n += 1
        return n

    def open_mod_ready(self):
        if not self._need_db():
            return None
        try:
            rows, counts = self.mod_ready_rows()
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Check", str(e))
            return None
        win = self.tool_window("Is my mod ready?", "1060x680")
        tk.Label(win, text=T("Is my mod ready?"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Everything you changed or added (compared with the .bak files) is checked like a "
                             "player meets it: names and descriptions in every language, icons, prices, drops, "
                             "prizes, where monsters stand, new maps. Double-click a row to open it."), bg=G.BG,
                 fg=G.DIM, font=(G.UI, 9), wraplength=1000, justify="left").pack(anchor="w", padx=16)
        s = modready.score(rows)
        colour = {"error": G.RED, "warning": G.ACCENT, "ok": G.GREEN}[s]
        verdict = {"error": "Not ready: fix the red rows first.", "warning": "Ready, with warnings to look at.",
                   "ok": "Ready."}[s]
        if not counts:
            verdict, colour = "Nothing changed yet (no .bak files, or they are the same as the game files).", G.DIM
        tk.Label(win, text=T(verdict), bg=G.BG, fg=colour, font=(G.UI, 14, "bold")).pack(anchor="w", padx=16,
                                                                                       pady=(8, 0))
        words = {"item": "items", "monster": "monsters", "skill": "skills", "buff": "buffs", "quest": "quests",
                 "maps": "maps"}
        tk.Label(win, text="   ".join(M(f"{T(words[k])}: {a} new, {c} changed") for k, (a, c) in counts.items()),
                 bg=G.BG, fg=G.TEXT, font=(G.UI, 10)).pack(anchor="w", padx=16, pady=(2, 6))
        chips = tk.Frame(win, bg=G.BG)
        chips.pack(fill="x", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=8)
        tree = self.tree(box, ("", "group", "what", "number", "problem"), (30, 170, 80, 80, 640), icon_col=False)
        tree.tag_configure("error", foreground=G.RED)
        tree.tag_configure("warning", foreground=G.ACCENT)
        flt = {"g": ""}

        def fill():
            tree.delete(*tree.get_children())
            for i, r in enumerate(rows):
                if flt["g"] and r["group"] != flt["g"]:
                    continue
                tree.insert("", "end", iid=str(i), values=("●", T(r["group"]), T(r["kind"]), r["vnum"], M(r["text"])
                                                           + ("   ✔ " + T("can be fixed") if r.get("fix") else "")),
                            tags=(r["level"],))

        def pick(g):
            flt["g"] = "" if flt["g"] == g else g
            fill()
        groups: dict = {}
        for r in rows:
            groups[r["group"]] = groups.get(r["group"], 0) + 1
        for g, n in sorted(groups.items(), key=lambda kv: -kv[1]):
            lab = self.chip(chips, f"{T(g)}  {n}", G.TEXT)
            lab.configure(cursor="hand2")
            lab.bind("<Button-1>", lambda e, g=g: pick(g))
            lab.pack(side="left", padx=(0, 6))

        def open_row(_e=None):
            sel = tree.selection()
            if sel:
                r = rows[int(sel[0])]
                if r["kind"] in gameedit.KINDS:
                    self.open_editor(r["kind"], str(r["vnum"]))
                elif r["kind"] == "map":
                    self.show("maps")
                    if getattr(self, "mp_entries_stu", None):
                        self.map_open(int(r["vnum"]))

        def fix_all():
            n = self.mod_fix(rows)
            fill()
            self.status.set(M(f"{n} problems fixed - press Save to write the files"))
            return n

        def page(path=None):
            path = path or filedialog.asksaveasfilename(defaultextension=".html", initialfile="mod_check.html",
                                                        filetypes=[("HTML", "*.html")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(modready.page(rows, T("Is my mod ready?"), {T(words[k]): f"{a} / {c}"
                                                                         for k, (a, c) in counts.items()}))
                self.status.set(M(f"Saved {os.path.basename(path)}"))
            return path
        tree.bind("<Double-1>", open_row)
        self.button(bar, "Fix what can be fixed", fix_all, "ok", "Accent.TButton").pack(side="right")
        self.button(bar, "Page for the team (HTML)…", page, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "List of my changes…", self.save_changelog, None, "Small.TButton").pack(side="right")
        self.button(bar, "Check the whole game…", self.check_problems, None, "Small.TButton").pack(side="left")
        fill()
        win.rows, win.counts, win.tree, win.fix_all, win.page, win.score = rows, counts, tree, fix_all, page, s
        return win

    # ------------------------------------------------------------------ changelog
    def changelog_text(self, title: str = "") -> str:
        mod = self.my_mod()
        heads = {"item": "Items", "monster": "Monsters", "skill": "Skills", "buff": "Buffs", "quest": "Quests"}
        sections = []
        for kind in READY_KINDS:
            added, changed = mod.get(kind, ([], []))
            name = self.name_fn(kind)
            sections.append((T(heads[kind]), [(v, name(v) or "") for v in added], [(v, name(v) or "")
                                                                                   for v in changed]))
        if mod.get("maps"):
            sections.append((T("Maps"), [(str(m), self._map_name(m) or "") for m in mod["maps"]], []))
        return modready.changelog(sections, title or T("Changes"), (T("new"), T("changed")))

    def save_changelog(self, path: str | None = None):
        if not self._need_db():
            return None
        text = self.changelog_text()
        path = path or filedialog.asksaveasfilename(defaultextension=".md", initialfile="CHANGES.md",
                                                    filetypes=[("Markdown / text", "*.md *.txt")])
        if not path:
            return None
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.status.set(M(f"Saved {os.path.basename(path)}"))
        return path

    # ------------------------------------------------------------------ stage 3: archive of game versions
    def versions_store(self) -> str:
        import hashlib
        key = hashlib.sha1(os.path.abspath(self.game_dir.get()).lower().encode()).hexdigest()[:10]
        return os.path.join(G.CACHE, "versions", key)

    def versions_auto(self) -> None:
        """At start: keep the first version, and a new one whenever an update replaced the files."""
        from . import patchguard, versions
        data_dir = self.game_dir.get()
        if not os.path.isdir(data_dir) or getattr(self, "_testing", False):
            return
        try:
            first = not versions.listing(self.versions_store())
            updated = bool(patchguard.replaced(G.CACHE, data_dir))
        except Exception:  # noqa: BLE001
            return
        if not (first or updated):
            return
        files = versions.originals(data_dir)
        if updated:                         # the launcher wrote fresh files: those are the new game version
            files = {n: os.path.join(data_dir, n) for n in files}
        self.run_bg("versions", lambda: versions.take(data_dir, self.versions_store(),
                                                      "first start" if first else "game update", files))

    def _done_versions(self, result, err) -> None:
        if result and not err:
            self.status.set(M(f"Game version kept for later comparisons ({result['time']})"))

    def open_game_versions(self):
        from . import versions
        data_dir = self.game_dir.get()
        if not os.path.isdir(data_dir):
            messagebox.showinfo("Game versions", "Pick the game folder first.")
            return None
        win = self.tool_window("Game versions", "1100x680")
        tk.Label(win, text=T("Game versions"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The data and text files of the game are kept after every update (and when you press "
                             "Keep). Compare any two: what the update added, changed or took away, and where it "
                             "touched something you changed yourself."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=1050, justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        cur_label = T("the game files now")
        vlist = {"items": []}
        v_old, v_new = tk.StringVar(), tk.StringVar(value=cur_label)
        cb_old = ttk.Combobox(top, textvariable=v_old, state="readonly", width=28)
        cb_new = ttk.Combobox(top, textvariable=v_new, state="readonly", width=28)
        tk.Label(top, text=T("older"), bg=G.BG, fg=G.DIM).pack(side="left")
        cb_old.pack(side="left", padx=6)
        tk.Label(top, text=T("newer"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(10, 0))
        cb_new.pack(side="left", padx=6)
        info = tk.Label(win, text="", bg=G.BG, fg=G.TEXT, font=(G.UI, 10), anchor="w")
        info.pack(fill="x", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=8)
        tree = self.tree(box, ("file", "what", "number", "name", "you changed it too"), (190, 110, 110, 420, 160),
                         icon_col=False)
        tree.tag_configure("clash", foreground=G.RED)
        rows: list = []

        def refill_versions():
            vlist["items"] = versions.listing(self.versions_store())
            names = [f"{v['time'].replace('_', '  ')}  {T(v.get('note', ''))}" for v in vlist["items"]]
            cb_old.configure(values=names)
            cb_new.configure(values=[cur_label] + names)
            if names and not v_old.get():
                v_old.set(names[0])

        def folder_of(label):
            if label == cur_label or not label:
                tmp = os.path.join(G.CACHE, "versions_now")
                os.makedirs(tmp, exist_ok=True)
                import shutil
                self.flush_pending()
                for name, p in versions.originals(data_dir).items():
                    shutil.copy2(os.path.join(data_dir, name), os.path.join(tmp, name))
                return tmp
            for v in vlist["items"]:
                if label.startswith(v["time"].replace("_", "  ")):
                    return v["path"]
            return None

        def compare():
            a, b = folder_of(v_old.get()), folder_of(v_new.get())
            if not a or not b:
                messagebox.showinfo("Game versions", "Keep a version first, then compare.", parent=win)
                return []
            changes = versions.diff(a, b)
            mine = {}
            try:
                for kind, (added, changed) in self.my_mod().items():
                    if kind in gameedit.KINDS:
                        mine[gameedit.KINDS[kind]["file"].lower()] = set(added) | set(changed)
            except Exception:  # noqa: BLE001
                pass
            file_kind = {info["file"].lower(): k for k, info in gameedit.KINDS.items()}
            tree.delete(*tree.get_children())
            rows.clear()
            counts = {"added": 0, "modified": 0, "taken away": 0}
            for ch in changes:
                what = "added" if ch["old"] is None else "taken away" if ch["new"] is None else "modified"
                counts[what] += 1
                kind = file_kind.get(ch["file"].lower())
                name = ""
                if kind and ch["type"] == "record":
                    try:
                        name = self.name_fn(kind)(str(ch["key"])) or ""
                    except Exception:  # noqa: BLE001
                        name = ""
                elif ch["type"] == "line":
                    name = ((ch["new"] or ch["old"] or "").split("\t", 1) + [""])[1][:80]
                clash = kind and str(ch["key"]) in mine.get(ch["file"].lower(), set())
                rows.append(ch)
                tree.insert("", "end", iid=str(len(rows) - 1), tags=("clash",) if clash else (),
                            values=(f"{ch['archive']} / {ch['file']}", T(what), ch["key"], name,
                                    "✎ " + T("yes") if clash else ""))
                if len(rows) >= 20000:
                    break
            info.configure(text=M(f"{counts['added']} new, {counts['modified']} changed, {counts['taken away']} "
                                  f"taken away"))
            win.counts = counts
            return rows

        def keep():
            res = versions.take(data_dir, self.versions_store(), "kept by hand")
            refill_versions()
            self.status.set(M(f"Game version kept ({res['time']})") if res else
                            T("This version is kept already."))
            return res
        self.button(top, "Compare", compare, None, "Accent.TButton").pack(side="left", padx=10)
        self.button(bar, "Keep this game version now", keep, None, "Small.TButton").pack(side="left")
        refill_versions()
        win.compare, win.keep, win.v_old, win.v_new, win.tree, win.rows = compare, keep, v_old, v_new, tree, rows
        return win
