"""Keeping changes safe in the window: a question before closing, a working copy every few minutes, a check that nobody
else wrote the file, and views that never work on old data.  App inherits SafetyMixin.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import messagebox

from . import i18n, nos, safety, zlibnos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)

EVERY = 3 * 60 * 1000                                # a working copy every three minutes, when something changed


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class SafetyMixin:
    def safety_start(self) -> None:
        self.protocol("WM_DELETE_WINDOW", self.ask_close)
        self._kept_n = 0
        self.after(EVERY, self._safety_tick)
        self.after(1800, lambda: None if getattr(self, "_testing", False) else self.unsaved_offer())

    # ------------------------------------------------------------------ closing
    def ask_close(self) -> bool:
        """Closing the window with unsaved changes asks first. True when the program really closes."""
        if self.dirty:
            files = "\n".join(f"  • {os.path.basename(p)}  ({d['n']})" for p, d in self.dirty.items())
            ans = messagebox.askyesnocancel("Unsaved changes", M(f"You have unsaved changes in:\n\n{files}\n\nSave "
                                                                 f"them before closing?"))
            if ans is None:
                return False
            if ans:
                self.save_all(rebuild_db=False)
                if self.dirty:                       # could not save: stay open, the changes are still here
                    return False
        safety.drop(self._unsaved_dir())
        self.destroy()
        return True

    # ------------------------------------------------------------------ working copy
    def _unsaved_dir(self) -> str:
        return safety.store(G.CACHE, self.game_dir.get())

    def _safety_tick(self) -> None:
        try:
            self.unsaved_keep()
        finally:
            self.after(EVERY, self._safety_tick)

    def unsaved_keep(self) -> bool:
        n = sum(d["n"] for d in self.dirty.values())
        if not n or n == getattr(self, "_kept_n", 0) or not self.game_dir.get():
            return False
        try:
            items = [(p, self.file_sigs.get(p) or safety.signature(p), d["n"], d["what"]) for p, d in self.dirty.items()]
            safety.keep(self._unsaved_dir(), items, self._write)
        except Exception as e:  # noqa: BLE001  - a full disk must not stop the work
            print("working copy:", e)
            return False
        self._kept_n = n
        return True

    def unsaved_drop(self) -> None:
        self._kept_n = 0
        safety.drop(self._unsaved_dir())

    def unsaved_offer(self) -> int:
        """At start: changes that were not saved last time (crash, power cut). Returns files taken back."""
        info = safety.load(self._unsaved_dir()) if self.game_dir.get() else None
        if not info or self.dirty:
            return 0
        good = [x for x in info["files"] if x["same"]]
        lines = "\n".join(f"  • {os.path.basename(x['path'])}  ({x['n']})" + ("" if x["same"] else "  ✖")
                          for x in info["files"])
        if not good:
            messagebox.showinfo("Unsaved changes", M(f"There are unsaved changes from {info['time']}, but the game "
                                f"files were changed since then, so they do not fit any more:\n\n{lines}\n\nThe copy "
                                f"stays here until you make new changes:\n{self._unsaved_dir()}"))
            return 0
        if not messagebox.askyesno("Unsaved changes", M(f"Last time the program closed without saving. These changes "
                                   f"from {info['time']} were kept:\n\n{lines}\n\nTake them back? (Nothing is written "
                                   f"to the game until you press Save.)")):
            self.unsaved_drop()
            return 0
        return self.unsaved_take(good)

    def unsaved_take(self, files: list[dict]) -> int:
        for x in files:
            path = x["path"]
            if not path.lower().endswith(".nos"):               # the start picture, the game program
                with open(x["copy"], "rb") as f:
                    self.raw_files[path] = f.read()
            elif zlibnos.is_zlib_archive(x["copy"]):
                self.cache[path] = zlibnos.read_archive(x["copy"])
            else:
                self.cache[path] = (0, list(nos.read_archive(x["copy"])))
            if path in self.cache:
                self.steps_begin(path)
            self.file_sigs[path] = x["sig"]
            self.dirty[path] = {"n": x["n"], "what": list(x["what"])}
        self.files_changed()
        self.update_dirty_bar()
        self.status.set(M(f"{len(files)} files with unsaved changes are back - look them over and press Save"))
        return len(files)

    # ------------------------------------------------------------------ somebody else wrote the file
    def changed_outside(self, path: str) -> bool:
        sig = self.file_sigs.get(path)
        return sig is not None and os.path.isfile(path) and safety.signature(path) != sig

    # ------------------------------------------------------------------ views after files were replaced
    def files_changed(self, keep: tk.Misc | None = None) -> None:
        """The files in memory were replaced (discarded, a pack put on, a backup restored): every open view reads
        them again. Tool windows still hold the old records, so they close (except `keep`)."""
        for w in list(self.winfo_children()):
            if isinstance(w, tk.Toplevel) and w is not keep:
                w.destroy()
        self.icon_archive = None
        self._my_changes = None
        self.maps_refresh()
        if getattr(self, "ex_path", ""):
            if os.path.isfile(self.ex_path):
                self.open_archive(self.ex_path)
        for attr, fn in (("ga_path", "gallery_open"), ("sp_path", "splash_load"), ("gm_path", "gm_load")):
            path = getattr(self, attr, "")
            if path and os.path.isfile(path):
                getattr(self, fn)(path)

    def raw_edit(self, path: str, name: str) -> None:
        """A whole text file was replaced by hand: a parsed copy of it must not overwrite that later."""
        if self.pending.pop((path, name), None) is not None:
            for w in list(self.winfo_children()):
                if isinstance(w, tk.Toplevel):
                    w.destroy()
            self.status.set(T("Open windows were closed, because the file they show was replaced."))
