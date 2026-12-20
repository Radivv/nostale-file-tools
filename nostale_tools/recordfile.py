"""One record (an item, a monster, a skill ...) as a small file to give to somebody: the record itself and its
name and description in every language. Text numbers (zts...e) are given new free numbers when the file is put
into another client, so nothing of theirs is overwritten. Written from scratch for this project.
"""
from __future__ import annotations

import json
import re

FORMAT = "nostale-record 1"
EXT = ".ntrec"
KEY = re.compile(r"zts\d+e")


def make(records: list[dict], tool: str = "") -> str:
    """records: [{kind, file, vnum, block, texts: {lang: {key: text}}}] -> file content (JSON)."""
    return json.dumps({"format": FORMAT, "tool": tool, "records": records}, ensure_ascii=False, indent=1)


def read(text: str) -> list[dict]:
    data = json.loads(text)
    if data.get("format") != FORMAT:
        raise ValueError("not a record file of NosTale File Tools")
    return data["records"]


def text_keys(block: str) -> list[str]:
    seen: list[str] = []
    for k in KEY.findall(block):
        if k not in seen:
            seen.append(k)
    return seen


def remap(block: str, keymap: dict[str, str], new_vnum: int | None = None) -> str:
    """The record with its text numbers (and its own number, when given) changed."""
    out = KEY.sub(lambda m: keymap.get(m.group(0), m.group(0)), block)
    if new_vnum is not None:
        out = re.sub(r"(VNUM\t)-?\d+", lambda m: m.group(1) + str(new_vnum), out, count=1)
    return out
