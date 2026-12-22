"""Everything that was done since the start, whatever page it was on, and the way back to any step. App inherits StepsMixin."""
from __future__ import annotations

import os
import sys
import time
from tkinter import messagebox

from . import datedit, gameedit, i18n, nos, steps
from .i18n import M

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class StepsMixin:
    STEP_TOOLS = [("Everything I did (go back to any step)…", "open_steps"), ("One step back, whatever it was", "steps_back_one")]

    # ------------------------------------------------------------------ watching
    def steps_begin(self, path: str) -> None:
        """A file was just read: this is what it looked like before anything was done."""
        self.__dict__.setdefault("_step_known", {})[path] = steps.snapshot(self.cache[path][1], self._step_plain(path))

    def steps_note(self, path: str, what: str) -> None:
        """Called by mark_dirty. What belongs together comes within a moment and becomes one step."""
        wait = self.__dict__.setdefault("_step_wait", {"files": {}, "what": []})
        wait["files"].setdefault(path, None)
        if what not in wait["what"]:
            wait["what"].append(what)
        if not getattr(self, "_step_job", None) and not getattr(self, "_step_busy", False):
            self._step_job = self.after(300, self.steps_take)

    def _step_plain(self, path: str) -> dict:
        return {id(e): f for (p, _), (e, f) in self.pending.items() if p == path}

    def steps_take(self) -> dict | None:
        """Look what is different now and keep it as a step."""
        job, self._step_job = getattr(self, "_step_job", None), None
        if job:
            self.after_cancel(job)
        wait, self._step_wait = self.__dict__.get("_step_wait") or {"files": {}, "what": []}, {"files": {}, "what": []}
        known, raws, files = self.__dict__.setdefault("_step_known", {}), self.__dict__.setdefault("_step_raw", {}), {}
        for path in wait["files"]:
            if path in self.raw_files:
                old, new = raws.get(path), self.raw_files[path]
                if old != new:
                    files[path] = {"raw": (old, new)}
                    raws[path] = new
                continue
            if path not in self.cache:
                continue
            now = steps.snapshot(self.cache[path][1], self._step_plain(path))
            before = known.get(path)
            known[path] = now
            d = steps.difference(before, now) if before else None
            if d:
                files[path] = d
        if not files:
            return None
        step = {"time": time.time(), "what": wait["what"], "files": files}
        done = self.__dict__.setdefault("_steps", [])
        done.append(step)
        while len(done) > steps.LIMIT or len(done) > 1 and sum(steps.weight(d) for s in done for d in s["files"].values() if "raw" not in d) > steps.SPACE:
            done.pop(0)
        return step

    def steps_saved(self, path: str) -> None:
        """The file on the disk is what is in memory now."""
        self.steps_take()
        self.__dict__.setdefault("_step_disk", {})[path] = self.raw_files.get(path) if path in self.raw_files else self.__dict__.get("_step_known", {}).get(path)

    def steps_forget(self) -> None:
        """Files were thrown out of memory or replaced on the disk: the old steps do not fit any more."""
        job = getattr(self, "_step_job", None)
        if job:
            self.after_cancel(job)
        self._step_job = None
        for k in ("_steps", "_step_known", "_step_raw", "_step_wait", "_step_disk"):
            self.__dict__.pop(k, None)
        for path in self.cache:
            self.steps_begin(path)

    # ------------------------------------------------------------------ going back
    def steps_back(self, n: int) -> int:
        """Take back the last n steps. Returns how many."""
        self.steps_take()
        done = self.__dict__.get("_steps", [])
        n = min(n, len(done))
        if not n:
            return 0
        self._step_busy = True
        texts: dict[tuple[str, str], bytes] = {}             # text files as they are now, to see which records come back
        touched = set()
        try:
            for path in {p for s in done[-n:] for p in s["files"]}:
                for (p, name), (e, f) in list(self.pending.items()):
                    if p == path:
                        texts[path, name] = f.to_bytes()
                        if f.changed:
                            e.data = nos.encode(e.is_dat, texts[path, name])
                        del self.pending[p, name]
            for s in reversed(done[-n:]):
                for path, d in s["files"].items():
                    touched.add(path)
                    if "raw" in d:
                        if d["raw"][0] is None:
                            self.raw_files.pop(path, None)
                            self._step_raw.pop(path, None)
                        else:
                            self.raw_files[path] = self._step_raw[path] = d["raw"][0]
                        continue
                    if d["lists"]:
                        self.cache[path][1][:] = d["lists"][0]
                    for e, old, _ in d["changed"]:
                        if old is not None:
                            steps.put(e, old)
            del done[-n:]
            for path in touched:
                if path in self.cache:
                    self._step_known[path] = steps.snapshot(self.cache[path][1])
                self._step_mark(path)
            self._step_views(touched, texts)
        finally:
            self._step_busy = False
            self._step_wait = {"files": {}, "what": []}
        self.update_dirty_bar()
        self.status.set(M(f"{n} steps taken back"))
        return n

    def _step_mark(self, path: str) -> None:
        """Is the file still different from the one on the disk?"""
        disk = self.__dict__.get("_step_disk", {}).get(path)
        left = [s for s in self._steps if path in s["files"]]
        if disk is None:                                     # not saved since it was read
            clean = not left if len(self._steps) < steps.LIMIT - 1 else False
        elif isinstance(disk, dict):
            clean = steps.difference(disk, self._step_known[path]) is None
        else:
            clean = self.raw_files.get(path) == disk
        if clean:
            self.dirty.pop(path, None)
        elif path in self.dirty:
            self.dirty[path].update(n=max(1, len(left)), what=[w for s in left for w in s["what"]] or self.dirty[path]["what"][:1])
        else:
            self.dirty[path] = {"n": max(1, len(left)), "what": ["steps taken back"]}

    def _step_views(self, touched: set[str], texts: dict) -> None:
        """Everything on the screen shows what is in the files now."""
        for k in ("_models", "_model_tex", "_model_thumbs", "_model_col", "_mon_gifs", "_mon_photos", "_looks", "_ground_top", "_m3_gear", "_m3_owners", "_name_fns", "_soundmap"):
            self.__dict__.pop(k, None)
        self._model_ids = None
        for st in ("undo_stack", "redo_stack"):
            getattr(self, st, []).clear()
        self.__dict__.get("_frames_were", {}).clear()
        self.mp_undo.clear()
        self.files_changed()
        if getattr(self, "m3_server", None):
            for k in list(self.__dict__.get("_m3_news", {})):
                self.m3_fresh(k)
            self.m3_touch()
        if not self.db:
            return
        self.db_fill = lambda *a, **k: None
        try:
            for path in touched:
                base = os.path.basename(path).lower()
                if base == "nsgtddata.nos":
                    for kind, info in gameedit.KINDS.items():
                        if not info["cat"] or (path, info["file"]) not in texts:
                            continue
                        old, new = datedit.DatFile(texts[path, info["file"]]), self.dat_file(info["file"])[1]
                        for v in set(old.index) | set(new.index):
                            if not v.lstrip("-").isdigit():
                                continue
                            if v not in new.index:
                                self._forget_record(kind, v)
                            elif v not in old.index or old.block(v) != new.block(v):
                                self._after_game_edit(kind, v, refresh=False)
                elif base == f"nslangdata_{self.db_lang or 'uk'}.nos":
                    for kind, info in gameedit.KINDS.items():
                        name = f"_code_{self.db_lang or 'uk'}_{info['table']}.txt"
                        if not info["cat"] or (path, name) not in texts:
                            continue
                        new = self.lang_file(self.db_lang or "uk", info["table"])[1]
                        old = datedit.LangFile(texts[path, name], new.encoding)
                        keys = {k for k in set(old.index) | set(new.index) if old.raw(k) != new.raw(k)}
                        dat = self.dat_file(info["file"])[1]
                        for v in dat.index if keys else ():
                            if v.lstrip("-").isdigit() and keys & set(gameedit.text_keys(kind, dat.record(v))):
                                self._after_game_edit(kind, v, refresh=False)
        finally:
            del self.db_fill
        self.db_fill()

    def steps_back_one(self) -> int:
        n = self.steps_back(1)
        if not n:
            self.status.set("Nothing to undo.")
        return n

    # ------------------------------------------------------------------ the list
    def open_steps(self):
        self.steps_take()
        done = list(reversed(self.__dict__.get("_steps", [])))
        rows = [(i + 1, time.strftime("%H:%M:%S", time.localtime(s["time"])), "; ".join(M(w) for w in s["what"][:3]) + (f"  (+{len(s['what']) - 3})" if len(s["what"]) > 3 else ""),
                 ", ".join(os.path.basename(p) for p in s["files"])) for i, s in enumerate(done)]
        win = self._list_window("Everything I did (go back to any step)", "The newest step is on top - items, monsters, texts, pictures, maps and sounds in one list. It also works "
                                "after saving: then the files have to be saved once more. Not in the list: your server world and notes of this program.",
                                ("step", "time", "what", "file"), (60, 90, 440, 200), rows)
        for c in win.tree["columns"]:
            win.tree.heading(c, command=lambda: None)

        def back():
            pick = win.tree.selection()
            if not pick:
                return 0
            n = max(int(i) for i in pick) + 1
            if n > 1 and not messagebox.askyesno("Everything I did (go back to any step)", M(f"Take back the last {n} steps?"), parent=win):
                return 0
            return self.steps_back(n)                        # closes this window: every open window is made anew
        win.tree.bind("<Double-1>", lambda _e: back())
        self.button(win.bar, "Take back everything up to here", back, "ok", "Accent.TButton").pack(side="right", padx=8)
        win.back = back
        return win
