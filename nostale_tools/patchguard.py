"""Living with game updates: notice when the launcher or a patch replaced files this tool had changed.

After every save the size and time of the written file are remembered.  When a file later looks different,
something else wrote it - a game update or the launcher's "repair" - and three things follow:

* the old .bak next to it is from the previous game version and must not be put back (stale backup),
* the changes made with this tool are gone from that file,
* the history still knows them, so they can be put in again where the update did not touch the same record.

Written from scratch for this project.
"""
from __future__ import annotations

import hashlib
import json
import os

from . import history, nos
from .datedit import DatFile, LangFile

LAUNCHER_FILES = ("gf_wrapper.dll", "gameforge_api.dll", "gfclient_proxy0_msvc140.dll", "NostaleLauncher.exe")


def launcher_files(data_dir: str) -> list[str]:
    """Launcher parts found next to the data folder - such a client may check and repair its files at start."""
    root = os.path.dirname(os.path.abspath(data_dir).rstrip("/\\"))
    try:
        have = {f.lower(): f for f in os.listdir(root)}
    except OSError:
        return []
    return [have[n.lower()] for n in LAUNCHER_FILES if n.lower() in have]


def _path(cache: str, data_dir: str) -> str:
    h = hashlib.md5(os.path.abspath(data_dir).lower().encode()).hexdigest()[:12]
    return os.path.join(cache, f"saved_{h}.json")


def _load(cache: str, data_dir: str) -> dict:
    try:
        with open(_path(cache, data_dir), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _store(cache: str, data_dir: str, data: dict) -> None:
    os.makedirs(cache, exist_ok=True)
    tmp = _path(cache, data_dir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, _path(cache, data_dir))


def _sig(path: str) -> list:
    st = os.stat(path)
    return [st.st_size, int(st.st_mtime)]


def note_saved(cache: str, data_dir: str, path: str) -> None:
    """Call right after this tool wrote a file."""
    data = _load(cache, data_dir)
    data[os.path.basename(path)] = _sig(path)
    _store(cache, data_dir, data)


def replaced(cache: str, data_dir: str) -> list[str]:
    """Files this tool saved that something else has written since (names)."""
    out = []
    for name, sig in _load(cache, data_dir).items():
        p = os.path.join(data_dir, name)
        try:
            if _sig(p) != sig:
                out.append(name)
        except OSError:
            out.append(name)
    return sorted(out)


def own_without_backup(cache: str, data_dir: str) -> set[str]:
    """Files as this tool saved them that have no original next to them: they say nothing about the game's version."""
    gone = set(replaced(cache, data_dir))
    return {n for n in _load(cache, data_dir) if n not in gone and not os.path.isfile(os.path.join(data_dir, n + ".bak"))}


def is_replaced(cache: str, data_dir: str, path: str) -> bool:
    sig = _load(cache, data_dir).get(os.path.basename(path))
    try:
        return sig is not None and _sig(path) != sig
    except OSError:
        return False


def stale_backups(cache: str, data_dir: str) -> list[str]:
    """.bak files that belong to a file an update has replaced: full paths."""
    return [os.path.join(data_dir, n + ".bak") for n in replaced(cache, data_dir)
            if os.path.isfile(os.path.join(data_dir, n + ".bak"))]


def accept(cache: str, data_dir: str, names: list[str] | None = None, drop_backups: bool = True) -> list[str]:
    """Take the files as they are now as the new starting point; stale .bak files are deleted. Returns those."""
    data = _load(cache, data_dir)
    gone = []
    for name in (names or replaced(cache, data_dir)):
        p = os.path.join(data_dir, name)
        if drop_backups and os.path.isfile(p + ".bak"):
            os.remove(p + ".bak")
            gone.append(name + ".bak")
        if os.path.isfile(p):
            data[name] = _sig(p)
        else:
            data.pop(name, None)
    _store(cache, data_dir, data)
    return gone


def update_changes(data_dir: str, name: str) -> list[dict]:
    """What differs between the old .bak and the file as it is now (history.diff_entries format)."""
    p = os.path.join(data_dir, name)
    if not os.path.isfile(p + ".bak"):
        return []
    return history.diff_entries(list(nos.read_archive(p + ".bak")), list(nos.read_archive(p)))


def summary(changes: list[dict]) -> dict:
    out = {"new": 0, "changed": 0, "removed": 0}
    for ch in changes:
        out["new" if ch["old"] is None else "removed" if ch["new"] is None else "changed"] += 1
    return out


# ---------------------------------------------------------------- putting own changes back
def lost(history_file: str, archive: str, obj_of) -> list[tuple[dict, str]]:
    """Own changes (from the history) that are not in the file now.

    obj_of(change) -> DatFile / LangFile of the current file.  Returns (change, state) with state
    "clean" (the file holds what was there before the change: safe to put in again) or
    "conflict" (the update changed that record or text too).  Only the newest change per record counts."""
    newest: dict[tuple, dict] = {}
    for batch in history.load(history_file):
        if batch["archive"].lower() != archive.lower():
            continue
        for ch in batch["changes"]:
            newest[(ch["file"], ch["type"], str(ch["key"]))] = ch
    out = []
    for ch in newest.values():
        try:
            st = history.state(ch, obj_of(ch))
        except Exception:  # noqa: BLE001
            continue
        if st == "same":
            continue
        out.append((ch, "clean" if st == "undone" else "conflict"))
    return out


def reapply(ch: dict, obj) -> None:
    """Write a change of the history into a DatFile / LangFile again."""
    if ch["type"] == "record":
        if ch["new"] is None:
            if str(ch["key"]) in obj.index:
                obj.remove(ch["key"])
        else:
            obj.put_block(ch["key"], ch["new"])
    elif ch["new"] is None:
        obj.remove(ch["key"])
    else:
        obj._put(ch["key"], ch["new"])


__all__ = ["launcher_files", "note_saved", "replaced", "is_replaced", "stale_backups", "accept", "update_changes",
           "summary", "lost", "reapply", "DatFile", "LangFile"]


def pack_on(cache: str, game_root: str, pack: str) -> dict:
    """Put a mod pack on, with backups that are right after a game update too: a .bak from before the update would bring
    an old game file back when the mod is taken off, so it is dropped first. Returns {file: what happened}."""
    from . import modpack
    data_dir = os.path.join(game_root, "NostaleData")
    files = [os.path.basename(rel) for rel in modpack.describe(pack)["files"]]
    stale = [n for n in replaced(cache, data_dir) if n in files]
    if stale:
        accept(cache, data_dir, stale)
    res = modpack.apply(pack, game_root)
    for n in files:
        path = os.path.join(data_dir, n)
        if os.path.isfile(path):
            note_saved(cache, data_dir, path)
    return res


def pack_off(cache: str, game_root: str, pack: str) -> dict:
    """Take a mod pack off. A file that a game update has replaced since is the new game file already and stays."""
    from . import modpack
    data_dir = os.path.join(game_root, "NostaleData")
    files = [os.path.basename(rel) for rel in modpack.describe(pack)["files"]]
    stale = [n for n in replaced(cache, data_dir) if n in files]
    if stale:
        accept(cache, data_dir, stale)
    res = modpack.uninstall(pack, game_root)
    for n in files:
        path = os.path.join(data_dir, n)
        if os.path.isfile(path):
            note_saved(cache, data_dir, path)
    return res
