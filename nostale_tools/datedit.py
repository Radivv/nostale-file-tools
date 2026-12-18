"""Editing of decoded game data files without touching anything else.

DatFile  - Item.dat, monster.dat, Skill.dat, Card.dat ...: records that start with a VNUM line.
LangFile - _code_<lang>_*.txt: "key<TAB>text" lines.

Both keep every line they do not change byte for byte (the text is handled as latin-1,
so unknown bytes survive). Written from scratch for this project.
"""
from __future__ import annotations

import re

SEP = "\r"


class DatFile:
    def __init__(self, data: bytes) -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.changed = False
        self._index()

    def _index(self) -> None:
        self.index: dict[str, tuple[int, int]] = {}
        starts = []
        for i, line in enumerate(self.lines):
            f = line.strip().split("\t")
            if f[0] == "VNUM" and len(f) > 1:
                starts.append((i, f[1]))
        end_all = len(self.lines)
        while end_all and self.lines[end_all - 1].strip() in ("", "~"):
            end_all -= 1
        for n, (i, vnum) in enumerate(starts):
            end = starts[n + 1][0] if n + 1 < len(starts) else end_all
            self.index.setdefault(vnum, (i, end))
        self._end = end_all

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def vnums(self) -> list[int]:
        return [int(v) for v in self.index if v.lstrip("-").isdigit()]

    def _line(self, vnum, key: str) -> int:
        a, b = self.index[str(vnum)]
        for i in range(a, b):
            if self.lines[i].strip().split("\t")[0] == key:
                return i
        raise KeyError(f"{key} not found in record {vnum}")

    def get(self, vnum, key: str, col: int) -> str:
        """col as in NosCore: 2 = first value after the key."""
        f = self.lines[self._line(vnum, key)].strip().split("\t")
        return f[col - 1] if col - 1 < len(f) else "0"

    def set(self, vnum, key: str, col: int, value) -> None:
        i = self._line(vnum, key)
        parts = self.lines[i].split("\t")
        k = next(n for n, p in enumerate(parts) if p.strip())
        j = k + col - 1
        while len(parts) <= j:
            parts.append("0")
        if parts[j] != str(value):
            parts[j] = str(value)
            self.lines[i] = "\t".join(parts)
            self.changed = True

    def record(self, vnum) -> dict[str, list[str]]:
        a, b = self.index[str(vnum)]
        rec: dict = {}
        for line in self.lines[a:b]:
            f = line.strip().split("\t")
            if f[0] == "VNUM":
                rec["VNUM"] = f[1:]
            elif f[0].startswith("zts") and len(f) == 1:
                rec.setdefault("_desc", f[0])
            elif f[0]:
                rec.setdefault(f[0], f[1:])
        return rec

    def block(self, vnum) -> str:
        a, b = self.index[str(vnum)]
        return SEP.join(self.lines[a:b])

    def put_block(self, vnum, block: str) -> None:
        """Replace the record, or add it at the end when the vnum is new."""
        new = block.split(SEP)
        if str(vnum) in self.index:
            a, b = self.index[str(vnum)]
            if self.lines[a:b] == new:
                return
            self.lines[a:b] = new
        else:
            self.lines[self._end:self._end] = new
        self.changed = True
        self._index()

    def duplicate(self, vnum, new_vnum, replace: dict[str, str] | None = None) -> None:
        """Copy a record under a new vnum; `replace` swaps whole tokens (name / description keys)."""
        if str(new_vnum) in self.index:
            raise ValueError(f"vnum {new_vnum} already exists")
        a, b = self.index[str(vnum)]
        out = []
        for line in self.lines[a:b]:
            parts = line.split("\t")
            if line.strip().split("\t")[0] == "VNUM":
                k = next(n for n, p in enumerate(parts) if p.strip())
                parts[k + 1] = str(new_vnum)
            elif replace:
                parts = [replace.get(p.strip(), p) if p.strip() in replace else p for p in parts]
            out.append("\t".join(parts))
        if not any(line.lstrip().startswith("#") for line in out):
            out.append("#========================================================")
        self.lines[self._end:self._end] = out
        self.changed = True
        self._index()


class LangFile:
    def __init__(self, data: bytes, encoding: str = "cp1252") -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.encoding = encoding
        self.changed = False
        self.index = {}
        for i, line in enumerate(self.lines):
            if "\t" in line:
                self.index.setdefault(line.split("\t", 1)[0].strip(), i)

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def get(self, key: str) -> str:
        i = self.index.get(key)
        if i is None:
            return ""
        return self.lines[i].split("\t", 1)[1].encode("latin-1").decode(self.encoding, "replace")

    def set(self, key: str, text: str) -> None:
        raw = text.replace("\r", "").replace("\n", "[n]").encode(self.encoding).decode("latin-1")
        self._put(key, f"{key}\t{raw}")

    def copy(self, src: str, dst: str) -> None:
        raw = self.lines[self.index[src]].split("\t", 1)[1] if src in self.index else ""
        self._put(dst, f"{dst}\t{raw}")

    def _put(self, key: str, line: str) -> None:
        if key in self.index:
            if self.lines[self.index[key]] == line:
                return
            self.lines[self.index[key]] = line
        else:
            end = len(self.lines)
            while end and self.lines[end - 1].strip() == "":
                end -= 1
            self.lines.insert(end, line)
            self.index[key] = end
        self.changed = True

    def next_key(self) -> int:
        nums = [int(m.group(1)) for k in self.index if (m := re.fullmatch(r"zts(\d+)e", k))]
        return max(nums, default=0) + 1
