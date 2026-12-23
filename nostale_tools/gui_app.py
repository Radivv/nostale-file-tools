"""Program comforts: recent game folders, working copy of the client, read-only mode, shortcuts, update check;
plus the mod pack extras (take a pack off, several packs, check code, pack page) and two server views.

Kept apart from gui.py only to keep that file readable; App inherits AppMixin.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import tkinter as tk
import urllib.request
import webbrowser
from tkinter import filedialog, messagebox

from . import __version__, i18n, modpack, world, zlibnos
from .extras import newer
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
RELEASES = "https://api.github.com/repos/Radivv/nostale-file-tools/releases/latest"
DOWNLOAD = "https://github.com/Radivv/nostale-file-tools/releases/latest"
SHORTCUTS = [("Ctrl + S", "Save all changes"), ("Ctrl + Z / Ctrl + Y", "Undo / redo (map editor, database records)"),
             ("Ctrl + F", "Jump to the filter box of the page"), ("Ctrl + 1 … 7", "Switch between the pages"),
             ("F5", "Build the database again"), ("F1", "This list"), ("Ctrl + K", "Find a tool"),
             ("Ctrl + T / Ctrl + W", "New tab / close the tab (database)"),
             ("Ctrl + click (map)", "Select several objects"), ("Shift + drag (map)", "Measure a distance"),
             ("Mouse wheel (map)", "Zoom"), ("Right mouse button (map)", "Move the view")]


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class AppMixin:
    # ------------------------------------------------------------------ settings
    def settings(self) -> dict:
        if getattr(self, "_settings", None) is None:
            try:
                with open(os.path.join(G.CACHE, "settings.json"), encoding="utf-8") as f:
                    self._settings = json.load(f)
            except (OSError, ValueError):
                self._settings = {}
        return self._settings

    def settings_save(self) -> None:
        os.makedirs(G.CACHE, exist_ok=True)
        with open(os.path.join(G.CACHE, "settings.json"), "w", encoding="utf-8") as f:
            json.dump(self.settings(), f, ensure_ascii=False)

    # ------------------------------------------------------------------ 78: recent folders
    def recent_add(self, folder: str) -> None:
        if not folder:
            return
        rec = [d for d in self.settings().get("recent", []) if os.path.normcase(d) != os.path.normcase(folder)]
        self.settings()["recent"] = ([folder] + rec)[:8]
        self.settings_save()

    def recent_start(self) -> None:
        """At start: open the folder used last, when it is still there."""
        for d in self.settings().get("recent", []):
            if os.path.isdir(d):
                if os.path.normcase(d) != os.path.normcase(self.game_dir.get() or ""):
                    self.game_dir.set(d)
                return

    def use_game_dir(self, folder: str) -> bool:
        if not os.path.isdir(folder):
            self.status.set("This folder is not there any more.")
            return False
        if not self._need_saved():
            return False
        self.game_dir.set(folder)
        self.recent_add(folder)
        self.cache.clear()
        self.steps_forget()
        self.pending.clear()
        for name in ("_looks", "_models", "_model_tex", "_model_thumbs", "_mon_photos", "_mon_gifs", "_model_col"):
            self.__dict__.pop(name, None)
        self._model_ids = self._model_use = self._sound_cache = self._look_items = self._my_changes = None
        self.mp_entries_stu, self.mp_entries_tc, self.mp_scene = {}, {}, None
        self.raw_files.clear()
        self.file_sigs.clear()
        self.icon_archive = None
        self.mp_id, self.mp_sel, self.mp_multi, self.mp_cells = None, None, [], None
        self.mp_undo.clear()
        self.mp_list.delete(*self.mp_list.get_children())
        self.map_draw()
        for path, reopen in ((self.ex_path, self.open_archive), (getattr(self, "ga_path", ""), self.gallery_open)):
            new = self.gpath(os.path.basename(path)) if path else ""     # the same file, of the other client
            if new and os.path.isfile(new) and os.path.abspath(new) != os.path.abspath(path):
                reopen(new)
        self.db_of_client()
        if self.current == "maps":
            self.show("maps")
        self.last_edited_draw()
        self.refresh_home()
        self.refresh_gallery_list()
        self.status.set(f"Game folder: {folder}")
        return True

    def recent_menu(self, widget) -> None:
        items = [((self.client_name(d) + "   " if self.client_name(d) else "") + d, lambda d=d: self.use_game_dir(d)) for d in self.settings().get("recent", []) if os.path.isdir(d)]
        self._menu(widget, items + [None, ("My clients…", self.open_clients), ("Make a working copy of the client…", self.working_copy)])

    # ------------------------------------------------------------------ 79: working copy
    def working_copy(self, dest: str | None = None):
        """Copy the whole client into another folder and work there - a launcher never touches the copy."""
        src = os.path.dirname(os.path.abspath(self.game_dir.get()).rstrip("/\\"))
        if not os.path.isdir(self.game_dir.get()):
            return None
        if dest is None:
            parent = filedialog.askdirectory(title=T("Where should the copy of the client go? (a new folder is made "
                                                     "inside)"))
            if not parent:
                return None
            dest = os.path.join(parent, os.path.basename(src) + "_RG")
        if os.path.exists(dest) and os.listdir(dest):
            messagebox.showerror("Working copy", "This folder already has files in it - choose another place.")
            return None
        total = 0
        for root, dirs, files in os.walk(src):
            dirs[:] = [d for d in dirs if d != "RGBackup"]
            total += sum(os.path.getsize(os.path.join(root, f)) for f in files if not f.endswith((".bak", ".tmp")))
        free = shutil.disk_usage(os.path.dirname(os.path.abspath(dest)) or ".").free
        if free < total * 1.05:
            messagebox.showerror("Working copy", f"Not enough room: the client needs {total / 1e9:.1f} GB, the disk "
                                 f"has {free / 1e9:.1f} GB free.")
            return None
        if not messagebox.askyesno("Working copy", f"Copy the whole client ({total / 1e9:.1f} GB) to\n{dest}\n\n"
                                   "and work on the copy from now on? The original stays untouched."):
            return None
        self.busy(True, f"Copying the client ({total / 1e9:.1f} GB) - this takes a few minutes…")

        def work():
            n = 0
            for root, dirs, files in os.walk(src):
                dirs[:] = [d for d in dirs if d != "RGBackup"]
                out = os.path.join(dest, os.path.relpath(root, src))
                os.makedirs(out, exist_ok=True)
                for f in files:
                    if f.endswith((".bak", ".tmp")):
                        continue
                    shutil.copy2(os.path.join(root, f), os.path.join(out, f))
                    n += 1
            return dest, n
        self.run_bg("working_copy", work)
        return dest

    def _done_working_copy(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Working copy", str(err))
            return
        dest, n = result
        self.working_copy_result = result
        data = os.path.join(dest, os.path.basename(os.path.abspath(self.game_dir.get()).rstrip("/\\")))
        self.use_game_dir(data)
        self.status.set(f"Working copy ready ({n} files) - you now work in {dest}")

    # ------------------------------------------------------------------ 80: read-only
    def read_only(self) -> bool:
        return bool(self.settings().get("read_only"))

    def read_only_set(self, on: bool) -> None:
        self.settings()["read_only"] = bool(on)
        self.settings_save()
        self.status.set("Read-only mode: the tool will not write to the game files." if on
                        else "Read-only mode is off - Save writes to the game files again.")

    def read_only_stop(self) -> bool:
        """True (and a message) when saving is switched off."""
        if not self.read_only():
            return False
        messagebox.showinfo("Read-only", "Read-only mode is on, so nothing is written to the game files.\n\n"
                            "Switch it off on the About page to save.")
        return True

    # ------------------------------------------------------------------ 76: shortcuts
    def bind_shortcuts(self) -> None:
        self.bind_all("<Control-s>", lambda e: self.save_all())
        self.bind_all("<F1>", lambda e: self.open_shortcuts())
        self.bind_all("<F5>", lambda e: self.build_db() if not self.dirty else None)
        self.bind_all("<Control-f>", lambda e: self.focus_filter())
        for i, key in enumerate(list(self.pages)[:7], start=1):
            self.bind_all(f"<Control-Key-{i}>", lambda e, k=key: self.show(k))

    def focus_filter(self) -> bool:
        name = {"database": "db_filter_entry", "gallery": "ga_filter_entry", "maps": "mp_filter_entry",
                "explorer": "ex_filter_entry", "search": "s_entry"}.get(self.current)
        w = getattr(self, name, None) if name else None
        if w is None:
            return False
        w.focus_set()
        return True

    def open_shortcuts(self):
        win = self.tool_window("Keyboard shortcuts", "560x620")
        tk.Label(win, text=T("Keyboard shortcuts"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 8))
        box = self.card(win)
        box.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        for r, (keys, what) in enumerate(SHORTCUTS):
            tk.Label(box, text=keys, bg=G.PANEL, fg=G.ACCENT, font=(G.UI, 10, "bold")).grid(row=r, column=0, sticky="w",
                                                                                         padx=14, pady=4)
            tk.Label(box, text=T(what), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10)).grid(row=r, column=1, sticky="w", padx=8)
        for r, (tool, seq) in enumerate(sorted(self.settings().get("keys", {}).items()), start=len(SHORTCUTS)):
            from .gui_comfort import nice_keys
            tk.Label(box, text=nice_keys(seq), bg=G.PANEL, fg=G.GREEN, font=(G.UI, 10, "bold")).grid(row=r, column=0, sticky="w",
                                                                                                 padx=14, pady=4)
            tk.Label(box, text=T(tool), bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10)).grid(row=r, column=1, sticky="w", padx=8)
        self.button(win, "Own keyboard shortcuts…", self.open_own_keys, None, "Small.TButton").pack(anchor="e", padx=16, pady=(0, 14))
        return win

    # ------------------------------------------------------------------ 74: new version
    def update_check(self, fetch=None, force: bool = False) -> None:
        """Ask GitHub for the newest release (one small request, nothing about you is sent). Can be switched off."""
        if not force and self.settings().get("check_updates") is False:
            return

        def work():
            try:
                if fetch:
                    tag = fetch()
                else:
                    req = urllib.request.Request(RELEASES, headers={"User-Agent": "nostale-file-tools"})
                    with urllib.request.urlopen(req, timeout=5) as r:  # noqa: S310 - fixed https address
                        tag = json.loads(r.read().decode("utf-8")).get("tag_name", "")
            except Exception:  # noqa: BLE001 - no network is not an error
                tag = ""
            self.jobs.put(("update_check", (tag, force), None))
        threading.Thread(target=work, daemon=True).start()

    def _done_update_check(self, result, err) -> None:
        tag, force = result
        self.latest_version = tag
        if tag and newer(tag, __version__):
            self.status.set(f"A newer version is out: {tag} (you have {__version__}) - see the About page.")
            if getattr(self, "update_btn", None) is not None:
                self.update_btn.configure(text=M(f"Download {tag}"))
                self.update_btn.pack(side="left", padx=8)
        elif force:
            self.status.set("You have the newest version." if tag else "Could not reach GitHub to check for a new version.")

    def open_download(self) -> None:
        """On Windows (the .exe): download the new version and put it in place by itself; else open the page."""
        if not (getattr(sys, "frozen", False) and sys.platform == "win32"):
            webbrowser.open(DOWNLOAD)
            return
        if not messagebox.askyesno("Update", "Download the new version and put it in place now? The program "
                                   "closes and starts again by itself (unsaved changes: save them first)."):
            return
        if self.dirty and not messagebox.askyesno("Update", "You have unsaved changes - they are lost. Go on?"):
            return
        from . import selfupdate
        new = os.path.splitext(sys.executable)[0] + ".new.exe"
        self.busy(True, "Downloading the new version…")
        self.run_bg("selfupdate", lambda: (selfupdate.download(new), new)[1])

    def _done_selfupdate(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Update", f"The new version could not be downloaded.\n\n{err}")
            return
        from . import selfupdate
        try:
            selfupdate.swap(sys.executable, result)
            selfupdate.start([sys.executable])
        except OSError as e:
            messagebox.showerror("Update", f"The new version could not be put in place.\n\n{e}\n\nDownload it from the project "
                                 "page instead.")
            return
        try:
            self.layout_save()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()

    def about_extras(self, parent) -> None:
        """Switches on the About page."""
        row = tk.Frame(parent, bg=G.BG)
        row.pack(fill="x", pady=(10, 0))
        v_ro = tk.BooleanVar(value=self.read_only())
        v_up = tk.BooleanVar(value=self.settings().get("check_updates") is not False)

        def set_up():
            self.settings()["check_updates"] = v_up.get()
            self.settings_save()
        for text, var, cmd in (("Read-only mode (never write to the game files)", v_ro,
                                lambda: self.read_only_set(v_ro.get())),
                               ("Look for a new version at start (asks GitHub once)", v_up, set_up)):
            tk.Checkbutton(row, text=T(text), variable=var, command=cmd, bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD,
                           activebackground=G.BG, activeforeground=G.TEXT, highlightthickness=0, bd=0,
                           font=(G.UI, 10)).pack(anchor="w")
        v_light = tk.BooleanVar(value=self.settings().get("theme") == "light")

        def set_theme():
            self.settings()["theme"] = "light" if v_light.get() else "dark"
            self.settings_save()
            self.theme_switch(self.settings()["theme"])
        tk.Checkbutton(row, text=T("Light colours"), variable=v_light, command=set_theme,
                       bg=G.BG, fg=G.TEXT, selectcolor=G.FIELD, activebackground=G.BG, activeforeground=G.TEXT,
                       highlightthickness=0, bd=0, font=(G.UI, 10)).pack(anchor="w")
        row2 = tk.Frame(parent, bg=G.BG)
        row2.pack(fill="x", pady=(8, 0))
        self.button(row2, "Keyboard shortcuts…", self.open_shortcuts, None, "Small.TButton").pack(side="left")
        self.button(row2, "Check for a new version now", lambda: self.update_check(force=True), None,
                    "Small.TButton").pack(side="left", padx=8)
        self.button(row2, "Report a problem…", self.open_problem, None, "Small.TButton").pack(side="left", padx=(0, 8))
        self.update_btn = self.button(row2, "Download", self.open_download, None, "Accent.TButton")
        self.about_vars = (v_ro, v_up, v_light)

    # ------------------------------------------------------------------ 69, 70, 72, 73: mod packs
    def modpack_remove(self, path: str | None = None):
        if not self._need_saved():
            return None
        path = path or filedialog.askopenfilename(title=T("The mod pack to take off again"),
                                                  filetypes=[("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
        if not path:
            return None
        try:
            files = list(modpack.describe(path)["files"])
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return None
        if not messagebox.askyesno("Mod pack", "Take this pack off?\n\nEvery file it changed goes back to its .bak "
                                   "copy - other changes you made to those files after that copy go too:\n\n"
                                   + "\n".join(f"  • {f}" for f in files) + "\n\nClose the game first."):
            return None
        try:
            res = modpack.uninstall(path, os.path.dirname(self.game_dir.get()))
        except PermissionError:
            messagebox.showerror("Cannot save", "A file is in use or read-only.\n\nClose the game (and the "
                                 "launcher) and try again.")
            return None
        self.cache.clear()
        self.steps_forget()
        self.pending.clear()
        self.files_changed()
        self.pack_note(path, on=False)
        back = sum(1 for v in res.values() if v == "original put back")
        self.status.set(f"Mod pack taken off: {back} of {len(res)} files put back. Build the database again.")
        return res

    def modpack_many(self, paths: list[str] | None = None):
        """Apply several packs in the order picked; tells first where two of them change the same thing."""
        if not self._need_saved():
            return None
        if paths is None:
            paths = list(filedialog.askopenfilenames(title=T("Mod packs to apply, in order"),
                                                     filetypes=[("NosTale mod pack", "*" + modpack.EXT)]))
        if not paths:
            return None
        try:
            clash = modpack.conflicts(paths)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return None
        text = f"{len(paths)} packs, applied in this order:\n" + "\n".join(f"  {i + 1}. {os.path.basename(p)}"
                                                                          for i, p in enumerate(paths))
        if clash:
            text += (f"\n\n{len(clash)} things are changed by two packs - there the later pack wins:\n"
                     + "\n".join(f"  • {a} / {b}: {rel} {k[2] or k[0]}" for a, b, rel, k in clash[:12]))
        if not messagebox.askyesno("Apply mod pack", text + "\n\nOriginals are kept as .bak. Close the game first. "
                                   "Apply them?"):
            return None
        root = os.path.dirname(self.game_dir.get())
        self.busy(True, "Applying the mod pack…")

        def work():
            out = {}
            for p in paths:
                out[os.path.basename(p)] = modpack.apply(p, root)
            return out
        self._many_paths = paths
        self.run_bg("applymany", work)
        return clash

    def _done_applymany(self, result, err) -> None:
        self.busy(False)
        if err:
            messagebox.showerror("Mod pack failed", f"{err}\n\nIf the game is running, close it and try again.")
            return
        self.cache.clear()
        self.steps_forget()
        self.pending.clear()
        self.files_changed()
        for p in getattr(self, "_many_paths", []):
            self.pack_note(p)
        self.applymany_result = result
        self.status.set(f"Applied {len(result)} mod packs. Build the database again.")

    def modpack_page(self, path: str | None = None, out: str | None = None):
        """Write a small web page for a pack (and say its check code)."""
        path = path or filedialog.askopenfilename(title=T("Mod pack"), filetypes=[("NosTale mod pack", "*" + modpack.EXT)])
        if not path:
            return None
        try:
            html = modpack.page(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return None
        out = out or filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("HTML", "*.html")],
                                                  initialfile=os.path.splitext(os.path.basename(path))[0] + ".html")
        if not out:
            return None
        with open(out, "w", encoding="utf-8") as f:
            f.write(html)
        code = modpack.fingerprint(path)
        self.status.set(f"Saved {os.path.basename(out)}")
        messagebox.showinfo("Mod pack", f"The page is written.\n\nCheck code of this pack:\n{code}\n\n"
                            "Publish the code next to the download so players can compare it.")
        return out, code

    def modpack_menu(self, widget) -> None:
        self._menu(widget, [("Apply several packs…", self.modpack_many), ("Take a pack off again…", self.modpack_remove),
                            ("Several packs into one…", self.modpack_merge),
                            ("Packs on this client…", self.open_installed_packs),
                            ("Website with my packs (GitHub Pages)…", self.modpack_site), None,
                            ("Web page and check code of a pack…", self.modpack_page),
                            ("Update pack (only what changed since an old version)…", self.modpack_make_update),
                            ("Look at a pack before applying it…", self.modpack_preview),
                            ("Gallery page of several packs…", self.modpack_gallery),
                            ("Test a pack on a copy of this client…", self.modpack_selftest),
                            ("Smaller pack: only texts…", lambda: self.modpack_keep("texts")),
                            ("Smaller pack: only game data…", lambda: self.modpack_keep("data")),
                            ("Smaller pack: only pictures, maps and models…", lambda: self.modpack_keep("graphics"))])

    def modpack_preview(self, path: str | None = None, on_apply=None):
        """Every change a pack would make on this client, before anything is written."""
        path = path or filedialog.askopenfilename(title=T("Open a mod pack"), filetypes=[
            ("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
        if not path:
            return None
        root = os.path.dirname(self.game_dir.get())
        try:
            man = modpack.describe(path)
            rows = modpack.preview(path, root)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", f"This is not a mod pack.\n\n{e}")
            return None
        words = {"new record": "new record", "same already": "same already", "missing in this client":
                 "missing in this client", "whole file": "whole file", "new file": "new file"}
        shown = [(r[0].split("/")[-1], r[1], r[2], T(words.get(r[3], r[3])) if r[3] in words or
                  r[3].startswith("changed lines") else r[3], T(r[4]) if r[4] in ("record", "replaced", "skipped", "look", "new sound", "who sounds how",
                  "sound", "whole file", "picture / map / model") else r[4]) for r in rows]
        shown = [(a, b, c, M(d) if d.startswith("changed lines") else d, e) for a, b, c, d, e in shown]
        win = self._list_window("Look at a pack before applying it", M(f"{man.get('name', 'Mod pack')}: what it "
                                f"changes on this client. Nothing is written yet."),
                                ("file", "part", "number / key", "now", "after"), (130, 150, 90, 250, 250), shown)
        if on_apply is not False:
            def go():
                win.destroy()
                (on_apply or (lambda: self._modpack_apply_path(path)))()
            self.button(win.bar, "Apply", go, None, "Accent.TButton").pack(side="right", padx=8)
        pics = modpack.picture_list(path)
        info = self.pack_warnings(man)
        try:
            look = self.pack_in_game(path)
        except Exception:  # noqa: BLE001
            look = []
        on = next((r for r in self.packs_installed() if r.get("name", "").lower() == man.get("name", "").lower()), None)
        try:
            same, total = modpack.still_on(path, root) if on else (0, 0)
        except (OSError, ValueError, KeyError):
            same, total = 0, 0
        gone = bool(on and total and same < total * .5)
        if gone:                                     # it was put on, yet most of it is not in the files any more
            info += "\n\n⚠ " + T("This pack was put on, but most of it is no longer in the files. The launcher of the game has probably put the original files back - put the pack on again.")
        if look:
            info += "\n\n" + T("In the game, look here") + ":\n" + "\n".join("   " + x for x in look)
        tk.Label(win, text=info, bg=G.BG, fg=G.RED if "⚠" in info else G.TEXT, font=(G.UI, 9), justify="left", anchor="w",
                 wraplength=780).pack(side="bottom", fill="x", padx=16, pady=(8, 0))
        if pics:
            self.button(win.bar, "Pictures", lambda: self.show_pack_pictures(pics), None, "Small.TButton").pack(side="left", padx=8)
        self.button(win.bar, "For the server…", lambda: self.modpack_server_part(path), None, "Small.TButton").pack(side="left", padx=8)
        win.preview, win.pictures, win.look, win.gone = rows, pics, look, gone
        return win

    def modpack_server_part(self, path: str, out: str | None = None):
        """What of this pack the server has to know as well, written into a folder."""
        out = out or filedialog.askdirectory(title=T("A folder for the server files"))
        if not out:
            return None
        try:
            res = modpack.server_part(path, out)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Mod pack", str(e))
            return None
        n = sum(len(v) for v in res["records"].values())
        self.status.set(M(f"For the server: {n} records and {len(res['maps'])} walk grids written to {out} - read FOR_THE_SERVER.txt there"))
        return res

    def show_pack_pictures(self, pics):
        """The pictures of a pack (PNG here; JPEG opens in the picture program of the system)."""
        import tempfile
        import webbrowser
        win = self.tool_window("Pictures", "900x640")
        lab = tk.Label(win, bg=G.BG)
        lab.pack(fill="both", expand=True)
        st = {"i": 0}

        def show(d=0):
            st["i"] = (st["i"] + d) % len(pics)
            name, data = pics[st["i"]]
            if name.endswith(".png"):
                try:
                    w, h, px = zlibnos.read_png(data)
                    k = min(1, 860 / w, 560 / h)
                    if k < 1:
                        nw, nh = max(1, int(w * k)), max(1, int(h * k))
                        w, h, px = nw, nh, zlibnos.resize(w, h, px, nw, nh)
                    lab._img = self.photo(w, h, px, max(w, h))
                    lab.configure(image=lab._img, text="")
                    return
                except Exception:  # noqa: BLE001
                    pass
            path = os.path.join(tempfile.mkdtemp(), os.path.basename(name))
            with open(path, "wb") as f:
                f.write(data)
            lab.configure(image="", text=os.path.basename(name), fg=G.TEXT)
            webbrowser.open("file://" + path.replace("\\", "/"))
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", pady=10)
        self.button(bar, "◀", lambda: show(-1), None, "Small.TButton").pack(side="left")
        self.button(bar, "▶", lambda: show(1), None, "Small.TButton").pack(side="left", padx=6)
        show()
        return win

    def modpack_selftest(self, path: str | None = None):
        import tempfile
        path = path or filedialog.askopenfilename(title=T("Open a mod pack"), filetypes=[
            ("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
        if not path:
            return None
        root = os.path.dirname(self.game_dir.get())
        with tempfile.TemporaryDirectory() as work:
            try:
                res = modpack.selftest(path, root, work)
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Mod pack", f"The test failed.\n\n{e}")
                return None
        if res["problems"]:
            rows = [(r[0].split("/")[-1], r[1], r[2], T(r[3])) for r in res["problems"]]
            self._list_window("Test of the pack", M(f"{len(rows)} of {res['changes']} changes did not get into a "
                              f"copy of this client."), ("file", "part", "number / key", "problem"),
                              (150, 170, 120, 260), rows)
        else:
            messagebox.showinfo("Mod pack", M(f"All {res['changes']} changes of the pack got into a copy of this "
                                              f"client ({res['files']} files). Your own files were not touched."))
        return res

    def modpack_gallery(self, paths: list[str] | None = None, out: str | None = None):
        paths = paths or list(filedialog.askopenfilenames(title=T("Open a mod pack"), filetypes=[
            ("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")]))
        if not paths:
            return None
        out = out or filedialog.asksaveasfilename(defaultextension=".html", initialfile="mod_packs.html",
                                                  filetypes=[("HTML", "*.html")])
        if not out:
            return None
        with open(out, "w", encoding="utf-8") as f:
            f.write(modpack.gallery(paths, T("Mod packs")))
        self.status.set(M(f"Saved {os.path.basename(out)}: {len(paths)} packs"))
        return out

    def modpack_keep(self, what: str, src: str | None = None, out: str | None = None):
        src = src or filedialog.askopenfilename(title=T("Open a mod pack"), filetypes=[
            ("NosTale mod pack", "*" + modpack.EXT), ("All files", "*.*")])
        if not src:
            return None
        base = os.path.splitext(os.path.basename(src))[0]
        out = out or filedialog.asksaveasfilename(defaultextension=modpack.EXT, initialfile=f"{base}_{what}"
                                                  + modpack.EXT, filetypes=[("NosTale mod pack", "*" + modpack.EXT)])
        if not out:
            return None
        res = modpack.keep_only(src, out, what)
        if not res:
            os.remove(out)
            messagebox.showinfo("Mod pack", "This pack has nothing of that kind.")
            return None
        self.status.set(M(f"Saved {os.path.basename(out)}: {len(res)} files"))
        return out, res

    # ------------------------------------------------------------------ 62, 64: server views
    def respawn_plan(self) -> list[tuple[int, int, int, int, float]]:
        """(map, monsters, lowest level, highest level, average level) of the server world, busiest map first."""
        path = self.world_path()
        if not os.path.isfile(path):
            return []
        w = world.load(path)
        by: dict[int, list[int]] = {}
        for m in w["monsters"]:
            mon = getattr(self, "mon_by", {}).get(str(m["vnum"]))
            level = int(mon[1]) if mon and str(mon[1]).isdigit() else 0
            by.setdefault(m["map"], []).append(level)
        out = [(mid, len(lv), min(lv), max(lv), sum(lv) / len(lv)) for mid, lv in by.items()]
        out.sort(key=lambda t: -t[1])
        return out

    def open_respawn_plan(self):
        rows = self.respawn_plan()
        win = self.tool_window("Monsters per map", "640x560")
        tk.Label(win, text=T("Monsters per map"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("How many monsters of the server world stand on each map and at which levels. "
                             "Build the database to see the levels."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=600, justify="left").pack(anchor="w", padx=16)
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16, pady=12)
        tree = self.tree(box, ("map", "monsters", "level from", "level to", "average"), (90, 110, 110, 110, 110),
                         icon_col=False)
        for i, (mid, n, lo, hi, avg) in enumerate(rows):
            tree.insert("", "end", values=(mid, n, lo, hi, f"{avg:.1f}"), tags=("odd",) if i % 2 else ())
        if not rows:
            tk.Label(win, text=T("The server world has no monsters yet (Tools - Server world)."), bg=G.BG, fg=G.DIM,
                     font=(G.UI, 10)).pack(pady=8)
        win.rows = rows
        return win

    def open_shop_preview(self, npc_index: int | None = None):
        """The shop of an NPC of the server world as a grid of icons, like the shop window in the game."""
        path = self.world_path()
        w = world.load(path) if os.path.isfile(path) else None
        shops = [(i, n) for i, n in enumerate(w["npcs"]) if (n.get("shop") or {}).get("items")] if w else []
        if not shops:
            messagebox.showinfo("Shop", "No NPC of the server world has a shop yet (Tools - Server world).")
            return None
        i, npc = next(((i, n) for i, n in shops if i == npc_index), shops[0])
        win = self.tool_window("Shop preview", "560x520")
        mon = getattr(self, "mon_by", {}).get(str(npc["vnum"]))
        tk.Label(win, text=T("Shop preview") + f"  ·  NPC {i + 1}" + (f"  ·  {mon[2]}" if mon else ""), bg=G.BG,
                 fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 8))
        grid = self.card(win)
        grid.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        win.photos, win.items = [], list(npc["shop"]["items"])
        for k, v in enumerate(win.items):
            cell = tk.Frame(grid, bg=G.FIELD, width=120, height=84)
            cell.grid(row=k // 4, column=k % 4, padx=6, pady=6)
            cell.grid_propagate(False)
            photo = self._item_photo(str(v)) if getattr(self, "icon_of", None) else None
            item = getattr(self, "items_by", {}).get(str(v))
            if photo:
                win.photos.append(photo)
                tk.Label(cell, image=photo, bg=G.FIELD).pack(pady=(6, 0))
            tk.Label(cell, text=(item[2] if item else f"#{v}")[:18], bg=G.FIELD, fg=G.TEXT, font=(G.UI, 8)).pack()
            if item and str(item[1]).isdigit():
                tk.Label(cell, text=f"{int(item[1]):,}", bg=G.FIELD, fg=G.ACCENT, font=(G.UI, 8)).pack()
        return win
