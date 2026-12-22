"""One history for everything: what the files in memory looked like before and after every step. Written from scratch.

A file is a list of entries; the contents are kept as references to bytes that never change, so a step costs only what changed."""
from __future__ import annotations

import zlib

from . import nos

LIMIT, SPACE = 80, 400_000_000


def content(e, plain: dict) -> tuple:
    """("raw", the entry's bytes, ...) or ("text", packed text) for an entry whose parsed copy was changed and not put back yet."""
    f = plain.get(id(e))
    if f is not None and f.changed:
        return ("text", zlib.compress(f.to_bytes(), 1))
    return ("raw", e.data) if isinstance(e, nos.Entry) else ("raw", e.raw, e.size, e.packed)


def same(e, a: tuple, b: tuple) -> bool:
    if a is b or a[0] == b[0] and a[1] is b[1]:
        return True
    if a[0] == b[0]:
        return a[1] == b[1]
    raw, text = (a, b) if a[0] == "raw" else (b, a)          # the parsed copy was put back meanwhile: the same thing in another form
    return nos.decode(nos.Entry(e.number, e.name, e.is_dat, raw[1])) == zlib.decompress(text[1])


def snapshot(entries: list, plain: dict | None = None) -> dict:
    return {"list": list(entries), "of": {id(e): content(e, plain or {}) for e in entries}}


def difference(before: dict, after: dict) -> dict | None:
    """{"changed": [(entry, old, new)], "lists": (old, new) or None}; None when nothing differs. An entry that is new has old None."""
    changed = []
    for e in after["list"]:
        old, new = before["of"].get(id(e)), after["of"][id(e)]
        if old is None:
            changed.append((e, None, new))
        elif not same(e, old, new):
            changed.append((e, old, new))
    lists = None
    if len(before["list"]) != len(after["list"]) or any(a is not b for a, b in zip(before["list"], after["list"])):
        lists = before["list"], after["list"]
        changed += [(e, before["of"][id(e)], None) for e in before["list"] if id(e) not in after["of"]]
    return {"changed": changed, "lists": lists} if changed or lists else None


def put(e, what: tuple) -> None:
    if what[0] == "text":
        e.data = nos.encode(e.is_dat, zlib.decompress(what[1]))
    elif isinstance(e, nos.Entry):
        e.data = what[1]
    else:
        e.raw, e.size, e.packed = what[1:]


def weight(diff: dict) -> int:
    return sum(len(x[1]) for _, a, b in diff["changed"] for x in (a, b) if x) if diff else 0
