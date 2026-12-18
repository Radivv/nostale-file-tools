"""Take records (items, monsters, skills ...) from one client into another, texts included.

Written from scratch for this project.
"""
from __future__ import annotations

import re

from . import gameedit
from .datedit import DatFile, LangFile

KEY = re.compile(r"^zts\d+e$")


def candidates(kind: str, src: DatFile, dst: DatFile) -> list[tuple[int, str]]:
    """(vnum, "new" | "different") for the records the other client has that this one lacks or has differently."""
    out = []
    for v in sorted(src.vnums()):
        if str(v) not in dst.index:
            out.append((v, "new"))
        elif _plain(src.block(v)) != _plain(dst.block(v)):
            out.append((v, "different"))
    return out


def _plain(block: str) -> str:
    lines = [ln.rstrip() for ln in block.split("\r")]
    while lines and (not lines[-1] or lines[-1].lstrip().startswith("#") or lines[-1].strip() in ("BEGIN", "END")):
        lines.pop()
    return "\r".join(lines)


def text_keys_in(block: str) -> list[str]:
    out = []
    for line in block.split("\r"):
        for tok in line.split("\t"):
            tok = tok.strip()
            if KEY.match(tok) and tok not in out:
                out.append(tok)
    return out


def copy_record(kind: str, vnum, src: DatFile, dst: DatFile, src_langs: dict[str, LangFile],
                dst_langs: dict[str, LangFile]) -> dict:
    """Copy one record with its texts. Text keys that mean something else in the target get new keys.

    src_langs / dst_langs: {language code: LangFile of the kind's table}. Returns {"keys": {old: new}, "replaced": bool}.
    """
    block = src.block(vnum)
    # keep only the record itself (the index range can end with the header of the next record)
    lines = block.split("\r")
    while lines and (lines[-1].strip() in ("", "BEGIN") or lines[-1].lstrip().startswith("#")):
        lines.pop()
    key_map = {}
    langs = [c for c in dst_langs if c in src_langs] or list(dst_langs)
    next_key = max((lf.next_key() for lf in dst_langs.values()), default=1)
    for key in text_keys_in("\r".join(lines)):
        same = all(src_langs[c].raw(key) is None or
                   (dst_langs[c].raw(key) is not None and dst_langs[c].get(key) == src_langs[c].get(key))
                   for c in langs if c in src_langs)
        free = all(dst_langs[c].raw(key) is None for c in dst_langs)
        if same or free:
            key_map[key] = key
        else:
            key_map[key] = f"zts{next_key}e"
            next_key += 1
    for old, new in key_map.items():
        for c, lf in dst_langs.items():
            s = src_langs.get(c) or next(iter(src_langs.values()), None)
            if s is None or s.raw(old) is None:
                continue
            line = s.raw(old).split("\t", 1)[1]
            if lf.raw(new) != f"{new}\t{line}":
                lf._put(new, f"{new}\t{line}")
    out = []
    for line in lines:
        parts = [key_map.get(q.strip(), q) if q.strip() in key_map and key_map[q.strip()] != q.strip() else q
                 for q in line.split("\t")]
        out.append("\t".join(parts))
    replaced = str(vnum) in dst.index
    if replaced:
        a, b = dst.index[str(vnum)]
        tail = []
        cur = dst.lines[a:b]
        while cur and (cur[-1].strip() in ("", "BEGIN") or cur[-1].lstrip().startswith("#")):
            tail.insert(0, cur.pop())
        dst.put_block(vnum, "\r".join(out + tail))
    else:
        quest_style = any(ln.strip() == "BEGIN" for ln in dst.lines[:200])
        if quest_style:
            body = dst.lines[:dst._end]
            while body and (body[-1].strip() in ("", "BEGIN") or body[-1].lstrip().startswith("#")):
                body.pop()
            keep = [t for t in dst.lines[dst._end:] if t.strip() == "~"]
            dst.lines = body + ["", "#=======\t ", "BEGIN"] + out + [""] + keep + [""]
        else:
            if not any(ln.lstrip().startswith("#") for ln in out[-1:]):
                out.append("#========================================================")
            dst.lines[dst._end:dst._end] = out
        dst.changed = True
        dst._index()
    return {"keys": {k: v for k, v in key_map.items() if k != v}, "replaced": replaced}
