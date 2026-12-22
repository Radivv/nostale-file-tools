"""An archive of game versions: the data and text files as the game shipped them, kept after every update, so
two versions can be compared later ("what did update X change?"). Only the small text archives are kept.
Written from scratch for this project.
"""
from __future__ import annotations

import datetime
import glob
import hashlib
import json
import os
import shutil

from . import news

PATTERNS = ("NSgtdData.NOS", "NSlangData_*.NOS", "NScliData_*.NOS", "NSetcData.NOS")


def originals(data_dir: str) -> dict[str, str]:
    """name -> path of the file as the game shipped it (the .bak when you changed it, else the file)."""
    out = {}
    for pat in PATTERNS:
        for p in glob.glob(os.path.join(data_dir, pat)):
            out[os.path.basename(p)] = p + ".bak" if os.path.isfile(p + ".bak") else p
    return out


def fingerprint(files: dict[str, str]) -> str:
    h = hashlib.sha256()
    for name in sorted(files):
        with open(files[name], "rb") as f:
            h.update(name.encode() + hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:16]


def listing(store: str) -> list[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(store, "*", "version.json")), reverse=True):
        try:
            with open(p, encoding="utf-8") as f:
                info = json.load(f)
            info["path"] = os.path.dirname(p)
            out.append(info)
        except (OSError, ValueError):
            continue
    return out


def same(a: str, b: str) -> bool:
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as f, open(b, "rb") as g:
            return f.read() == g.read()
    except OSError:
        return False


def take(data_dir: str, store: str, note: str = "", files: dict[str, str] | None = None, contents: dict | None = None,
         force: bool = False) -> dict | None:
    """Keep this version unless the newest kept one is the same. Returns its info, or None when nothing new.

    contents: the numbers inside the picture and map archives (news.contents), kept next to the files."""
    files = files or originals(data_dir)
    if not files:
        return None
    fp = fingerprint(files)
    have = listing(store)
    if have and have[0].get("fingerprint") == fp and not force:
        return None
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dest, n = os.path.join(store, stamp), 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(store, f"{stamp}_{n}")
    stamp = os.path.basename(dest)
    os.makedirs(dest, exist_ok=True)
    for name, p in files.items():
        shutil.copy2(p, os.path.join(dest, name))
    info = {"time": stamp, "fingerprint": fp, "note": note, "files": sorted(files)}
    with open(os.path.join(dest, "version.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    if contents is not None:
        news.keep(dest, contents)
    info["path"] = dest
    return info


def diff(old_dir: str, new_dir: str, names: list[str] | None = None) -> list[dict]:
    """Every record / text line that differs between two folders (history.diff_entries rows + "archive")."""
    from . import history, nos
    out = []
    for name in sorted(names or {os.path.basename(p) for p in glob.glob(os.path.join(new_dir, "*.NOS"))}):
        a, b = os.path.join(old_dir, name), os.path.join(new_dir, name)
        if not (os.path.isfile(a) and os.path.isfile(b)):
            continue
        for ch in history.diff_entries(list(nos.read_archive(a)), list(nos.read_archive(b))):
            ch["archive"] = name
            out.append(ch)
    return out
