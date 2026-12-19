"""Whole-client safety copies: every file this tool can change, copied to a dated folder and back.

The huge picture archives the tool never writes to are left out. Written from scratch for this project.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import time

FOLDER = "RGBackup"
EDITABLE = re.compile(r"^NS(gtd|lang|cli|etc|ip|tc|tu|4Bb|mp|pp)Data.*\.NOS$", re.I)
ROOT_FILES = ("EWSF.EWS", "NostaleClientX.exe")
BIG = 400_000_000          # sprite archives are only taken when they were changed (a .bak exists)


def root_of(data_dir: str) -> str:
    return os.path.dirname(os.path.abspath(data_dir).rstrip("/\\"))


def files_to_copy(data_dir: str) -> list[tuple[str, str]]:
    """(path, name inside the backup)"""
    out = []
    for p in sorted(glob.glob(os.path.join(data_dir, "*.NOS"))):
        name = os.path.basename(p)
        if not EDITABLE.match(name):
            continue
        if re.match(r"^NS(mp|pp)Data", name, re.I) and not os.path.exists(p + ".bak"):
            continue
        out.append((p, "NostaleData/" + name))
    for name in ROOT_FILES:
        p = os.path.join(root_of(data_dir), name)
        if os.path.isfile(p):
            out.append((p, name))
    return out


def make(data_dir: str, note: str = "", progress=None) -> str:
    """Copy the files into <game folder>/RGBackup/<date time>/. Returns the folder."""
    stamp = time.strftime("%Y-%m-%d %H.%M.%S")
    dest = os.path.join(root_of(data_dir), FOLDER, stamp)
    files = files_to_copy(data_dir)
    os.makedirs(os.path.join(dest, "NostaleData"), exist_ok=True)
    total = 0
    for path, name in files:
        if progress:
            progress(name)
        shutil.copy2(path, os.path.join(dest, name))
        total += os.path.getsize(path)
    with open(os.path.join(dest, "backup.json"), "w", encoding="utf-8") as f:
        json.dump({"time": stamp, "note": note, "files": [n for _, n in files], "bytes": total,
                   "game": game_stamp(data_dir)}, f)
    return dest


def game_stamp(data_dir: str) -> dict:
    """Sizes of the archives this tool never writes: they only change when the game itself is updated."""
    out = {}
    for p in sorted(glob.glob(os.path.join(data_dir, "*.NOS"))):
        name = os.path.basename(p)
        if not EDITABLE.match(name):
            out[name] = os.path.getsize(p)
    return out


def outdated(folder: str, data_dir: str) -> list[str]:
    """Untouched game archives that differ from the time of this backup: not empty = the game was updated
    since, and putting the backup back would mix two game versions."""
    try:
        with open(os.path.join(folder, "backup.json"), encoding="utf-8") as f:
            then = json.load(f).get("game") or {}
    except (OSError, ValueError):
        return []
    now = game_stamp(data_dir)
    return sorted(n for n in then if n in now and now[n] != then[n])


def list_all(data_dir: str) -> list[dict]:
    """Newest first: {folder, time, note, files, bytes}"""
    out = []
    for d in sorted(glob.glob(os.path.join(root_of(data_dir), FOLDER, "*")), reverse=True):
        try:
            with open(os.path.join(d, "backup.json"), encoding="utf-8") as f:
                info = json.load(f)
        except (OSError, ValueError):
            continue
        info["folder"] = d
        out.append(info)
    return out


def restore(folder: str, data_dir: str) -> list[str]:
    """Copy every file of a backup back over the client. Returns the names put back."""
    with open(os.path.join(folder, "backup.json"), encoding="utf-8") as f:
        info = json.load(f)
    root, done = root_of(data_dir), []
    for name in info["files"]:
        src = os.path.join(folder, name)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(data_dir, os.path.basename(name)) if name.startswith("NostaleData/") else os.path.join(root, name)
        tmp = dst + ".tmp"
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)
        done.append(name)
    return done


def remove(folder: str) -> None:
    if os.path.basename(os.path.dirname(folder)) == FOLDER and os.path.isfile(os.path.join(folder, "backup.json")):
        shutil.rmtree(folder)
