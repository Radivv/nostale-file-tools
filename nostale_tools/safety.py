"""Keeping changes safe: check what was written, notice files that something else changed, a working copy of
unsaved changes for the case of a crash, and whether the game is running.  Written from scratch for this project.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time

from . import nos, zlibnos

GAME_EXE = ("nostaleclientx.exe", "nostaleclient.exe", "nostale.exe", "nostaleclientgl.exe")


def signature(path: str) -> list | None:
    """Size and time of a file, to notice that somebody else wrote it."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


def can_write(folder: str) -> bool:
    """Whether a new file can be made in a folder (os.access says yes for Program Files on Windows)."""
    name = os.path.join(folder, f".rgtest{os.getpid()}")
    try:
        with open(name, "wb"):
            pass
        os.remove(name)
        return True
    except OSError:
        return False


def verify(path: str, kind: int, entries: list) -> None:
    """Read an archive that was just written and compare it with what should be in it."""
    if kind:
        _, back = zlibnos.read_archive(path)
        same = len(back) == len(entries) and all(a.id == b.id and a.raw == b.raw for a, b in zip(back, entries))
    else:
        back = list(nos.read_archive(path))
        same = len(back) == len(entries) and all(a.name == b.name and a.data == b.data for a, b in zip(back, entries))
    if not same:
        raise OSError("the written file does not match - nothing was replaced, your old file is still there")


# ---------------------------------------------------------------- working copy of unsaved changes
def store(cache: str, data_dir: str) -> str:
    key = hashlib.sha1(os.path.abspath(data_dir).lower().encode()).hexdigest()[:12]
    return os.path.join(cache, "unsaved", key)


def keep(folder: str, items: list[tuple[str, list | None, int, list[str]]], write) -> dict:
    """items: (path of the game file, its signature, number of changes, notes); write(path, target) writes the
    file with the changes. The old copy stays until the new one is complete."""
    tmp = folder + ".new"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    info = {"time": time.strftime("%Y-%m-%d %H:%M"), "files": []}
    for i, (path, sig, n, notes) in enumerate(items):
        name = f"{i}_{os.path.basename(path)}"
        write(path, os.path.join(tmp, name))
        info["files"].append({"path": os.path.abspath(path), "copy": name, "sig": sig, "n": n, "what": notes[-20:]})
    with open(os.path.join(tmp, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False)
    shutil.rmtree(folder, ignore_errors=True)
    os.replace(tmp, folder)
    return info


def load(folder: str) -> dict | None:
    """The kept copy, with "same" = the game file is still the one the changes were made to."""
    try:
        with open(os.path.join(folder, "info.json"), encoding="utf-8") as f:
            info = json.load(f)
        for x in info["files"]:
            x["copy"] = os.path.join(folder, x["copy"])
            if not os.path.isfile(x["copy"]):
                return None
            x["same"] = signature(x["path"]) == x["sig"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return info if info["files"] else None


def drop(folder: str) -> None:
    shutil.rmtree(folder, ignore_errors=True)
    shutil.rmtree(folder + ".new", ignore_errors=True)


def game_running(listing: str | None = None) -> bool:
    """Is a NosTale client open? (Windows only; anywhere else, or when it cannot be told: False)"""
    if listing is None:
        if sys.platform != "win32":
            return False
        import subprocess
        try:
            listing = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=4,
                                     creationflags=0x08000000, errors="replace").stdout
        except Exception:  # noqa: BLE001
            return False
    names = {line.split('","')[0].strip('" ').lower() for line in listing.splitlines()}
    return any(n in names for n in GAME_EXE)
