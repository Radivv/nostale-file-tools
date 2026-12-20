"""Copies of the game files before big changes, and putting them back.

Only what this tool can change is copied: the data and text archives (NSgtdData, NSlangData, NScliData,
NSetcData ...), every archive you changed (it has a .bak next to it) and the archives you name.
Written from scratch for this project.
"""
from __future__ import annotations

import datetime
import json
import os
import shutil

SMALL = 60 * 1024 * 1024                      # archives up to this size are always copied


def wanted(data_dir: str, extra: list[str] | None = None) -> list[str]:
    out = []
    for name in sorted(os.listdir(data_dir)):
        p = os.path.join(data_dir, name)
        if not name.upper().endswith(".NOS") or not os.path.isfile(p):
            continue
        if os.path.getsize(p) <= SMALL or os.path.isfile(p + ".bak") or name in (extra or []):
            out.append(name)
    return out


def take(data_dir: str, store: str, note: str = "", extra: list[str] | None = None) -> dict:
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    dest, n = os.path.join(store, stamp), 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(store, f"{stamp}_{n}")
    os.makedirs(dest, exist_ok=True)
    files = {}
    for name in wanted(data_dir, extra):
        shutil.copy2(os.path.join(data_dir, name), os.path.join(dest, name))
        files[name] = os.path.getsize(os.path.join(dest, name))
    info = {"time": stamp, "folder": data_dir, "note": note, "files": files}
    with open(os.path.join(dest, "snapshot.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    return info


def listing(store: str) -> list[dict]:
    out = []
    if not os.path.isdir(store):
        return out
    for name in sorted(os.listdir(store), reverse=True):
        p = os.path.join(store, name, "snapshot.json")
        if os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    info = json.load(f)
                info["path"] = os.path.join(store, name)
                out.append(info)
            except (OSError, ValueError):
                continue
    return out


def restore(info: dict, data_dir: str, only: list[str] | None = None) -> list[str]:
    done = []
    for name in info["files"]:
        if only and name not in only:
            continue
        shutil.copy2(os.path.join(info["path"], name), os.path.join(data_dir, name))
        done.append(name)
    return done


def remove(info: dict) -> None:
    shutil.rmtree(info["path"], ignore_errors=True)


def size(info: dict) -> int:
    return sum(info["files"].values())
