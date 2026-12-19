"""History of saved changes to the text game files, with a way to take a single change back.

Every time a text archive is saved, the records and lines that differ from the file on disk are noted:
what it was before and what it is now. Taking a change back puts the old record or line in again.
Pictures and maps are not covered (their backup is the .bak file). Written from scratch for this project.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

from . import nos
from .datedit import DatFile, LangFile

MAX_BYTES = 12_000_000


def diff_entries(old_entries: list, new_entries: list) -> list[dict]:
    """Changes between two lists of archive entries: {file, type, key, old, new} (old/new None = did not exist)."""
    out = []
    old = {e.name: e for e in old_entries}
    for e in new_entries:
        o = old.get(e.name)
        if o is None or o.data == e.data:
            continue
        a, b = nos.decode(o), nos.decode(e)
        if a == b:
            continue
        da, db = DatFile(a), DatFile(b)
        if da.index or db.index:
            for v in db.index:
                nb = db.block(v)
                if v not in da.index:
                    out.append({"file": e.name, "type": "record", "key": v, "old": None, "new": nb})
                elif da.block(v) != nb:
                    out.append({"file": e.name, "type": "record", "key": v, "old": da.block(v), "new": nb})
            for v in da.index:
                if v not in db.index:
                    out.append({"file": e.name, "type": "record", "key": v, "old": da.block(v), "new": None})
        else:
            la, lb = LangFile(a), LangFile(b)
            for k in lb.index:
                if k not in la.index:
                    out.append({"file": e.name, "type": "line", "key": k, "old": None, "new": lb.raw(k)})
                elif la.raw(k) != lb.raw(k):
                    out.append({"file": e.name, "type": "line", "key": k, "old": la.raw(k), "new": lb.raw(k)})
            for k in la.index:
                if k not in lb.index:
                    out.append({"file": e.name, "type": "line", "key": k, "old": la.raw(k), "new": None})
    return out


def describe(ch: dict) -> str:
    what = "record" if ch["type"] == "record" else "text"
    if ch["old"] is None:
        if ch["type"] == "line":
            return f"new text {ch['key']}: “{ch['new'].split(chr(9), 1)[-1][:60]}”"
        return f"new {what} {ch['key']}"
    if ch["new"] is None:
        return f"removed {what} {ch['key']}"
    if ch["type"] == "line":
        a = ch["old"].split("\t", 1)[-1][:40]
        b = ch["new"].split("\t", 1)[-1][:40]
        return f"text {ch['key']}: “{a}” → “{b}”"
    la, lb = ch["old"].split("\r"), ch["new"].split("\r")
    keys = []
    for x, y in zip(la, lb):
        if x != y:
            k = (y.strip().split("\t") or [""])[0]
            if k and k not in keys:
                keys.append(k)
    return f"record {ch['key']}: changed {', '.join(keys[:6]) or 'lines'}"


def path_for(folder: str, game_dir: str) -> str:
    h = hashlib.md5(os.path.abspath(game_dir).lower().encode()).hexdigest()[:12]
    return os.path.join(folder, f"history_{h}.json")


def load(path: str) -> list[dict]:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def add(path: str, archive: str, changes: list[dict], note: str = "") -> None:
    """Append one saved batch: {time, archive, note, changes}. Old batches go when the file grows too big."""
    if not changes:
        return
    data = load(path)
    data.append({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "archive": archive, "note": note, "changes": changes})
    text = json.dumps(data, ensure_ascii=False)
    while len(text) > MAX_BYTES and len(data) > 1:
        data.pop(0)
        text = json.dumps(data, ensure_ascii=False)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def state(ch: dict, obj) -> str:
    """"same" = the file still holds what this change wrote; "other" = it was changed again since; "gone"."""
    if ch["type"] == "record":
        cur = obj.block(ch["key"]) if str(ch["key"]) in obj.index else None
    else:
        cur = obj.raw(ch["key"])
    if cur == ch["new"]:
        return "same"
    return "undone" if cur == ch["old"] else "other"


def revert(ch: dict, obj) -> None:
    """Put the old record / line back into a DatFile / LangFile."""
    if ch["type"] == "record":
        if ch["old"] is None:
            if str(ch["key"]) in obj.index:
                obj.remove(ch["key"])
        else:
            obj.put_block(ch["key"], ch["old"])
    else:
        if ch["old"] is None:
            obj.remove(ch["key"])
        else:
            obj._put(ch["key"], ch["old"])
