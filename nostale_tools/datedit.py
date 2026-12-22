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

    def lines_of(self, vnum, key: str) -> list[int]:
        """Line numbers of every line of the record that starts with this key (some keys repeat)."""
        a, b = self.index[str(vnum)]
        return [i for i in range(a, b) if self.lines[i].strip().split("\t")[0] == key]

    def get_at(self, line: int, col: int) -> str:
        f = self.lines[line].strip().split("\t")
        return f[col - 1] if col - 1 < len(f) else "0"

    def set_at(self, line: int, col: int, value) -> None:
        parts = self.lines[line].split("\t")
        k = next(n for n, q in enumerate(parts) if q.strip())
        j = k + col - 1
        while len(parts) <= j:
            parts.append("0")
        if parts[j] != str(value):
            parts[j] = str(value)
            self.lines[line] = "\t".join(parts)
            self.changed = True

    def set_lines(self, vnum, key: str, rows: list[list], count_key: str | None = None) -> None:
        """Replace all lines of a repeated key by new ones ("KEY<TAB>index<TAB>values..."); count_key = the line
        that holds how many there are (fish.dat: ITEMT before ITEM)."""
        old = self.lines_of(vnum, key)
        new = ["\t".join([key, str(n)] + [str(x) for x in row]) for n, row in enumerate(rows)]
        if old:
            at = old[0]
            if [self.lines[i] for i in old] == new:
                return
            for i in reversed(old):
                del self.lines[i]
        elif count_key and self.lines_of(vnum, count_key):
            at = self.lines_of(vnum, count_key)[0] + 1
        else:
            at = self.index[str(vnum)][1]
        self.lines[at:at] = new
        self.changed = True
        self._index()
        if count_key and self.lines_of(vnum, count_key):
            self.set_at(self.lines_of(vnum, count_key)[0], 2, len(rows))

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

    def remove(self, vnum) -> None:
        """Take a record out of the file."""
        a, b = self.index[str(vnum)]
        del self.lines[a:b]
        self.changed = True
        self._index()

    def duplicates(self) -> list[str]:
        """Numbers that start more than one record (the game uses only one of them)."""
        seen, out = set(), []
        for line in self.lines:
            f = line.strip().split("\t")
            if f[0] == "VNUM" and len(f) > 1:
                if f[1] in seen and f[1] not in out:
                    out.append(f[1])
                seen.add(f[1])
        return out

    def duplicate(self, vnum, new_vnum, replace: dict[str, str] | None = None) -> None:
        """Copy a record under a new vnum; `replace` swaps whole tokens (name / description keys)."""
        if str(new_vnum) in self.index:
            raise ValueError(f"vnum {new_vnum} already exists")
        a, b = self.index[str(vnum)]
        if any(line.strip() == "BEGIN" for line in self.lines[:a]):       # quest.dat style: BEGIN ... END
            end = next((i for i in range(a, b) if self.lines[i].strip() == "END"), b - 1)
            out = []
            for line in self.lines[a:end + 1]:
                parts = line.split("\t")
                if parts[0].strip() == "VNUM":
                    parts[1] = str(new_vnum)
                elif replace:
                    parts = [replace.get(q.strip(), q) if q.strip() in replace else q for q in parts]
                out.append("\t".join(parts))
            tail = self.lines[self._end:]
            body = self.lines[:self._end]
            while body and body[-1].strip() in ("", "BEGIN") or (body and body[-1].lstrip().startswith("#")):
                body.pop()
            self.lines = body + ["", "#=======\t ", "BEGIN"] + out + [""] + [t for t in tail if t.strip() == "~"] + [""]
            self.changed = True
            self._index()
            return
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


def plain(text: str, encoding: str) -> str:
    """The text with letters a language file cannot hold written without their marks (Polish z for a dotted one)."""
    import unicodedata
    out = []
    for ch in text:
        try:
            ch.encode(encoding)
            out.append(ch)
        except UnicodeEncodeError:
            base = {"\u0142": "l", "\u0141": "L", "\u0111": "d", "\u0110": "D", "\u0131": "i"}.get(ch) or "".join(
                c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
            out.append(base.encode(encoding, "replace").decode(encoding) if base else "?")
    return "".join(out)


class LangFile:
    start = 0                                                # members of a team give new texts numbers of their own range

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

    def remove(self, key: str) -> None:
        i = self.index.get(key)
        if i is None:
            return
        del self.lines[i]
        self.index = {}
        for n, line in enumerate(self.lines):
            if "\t" in line:
                self.index.setdefault(line.split("\t", 1)[0].strip(), n)
        self.changed = True

    def raw(self, key: str):
        i = self.index.get(key)
        return None if i is None else self.lines[i]

    def next_key(self) -> int:
        nums = [int(m.group(1)) for k in self.index if (m := re.fullmatch(r"zts(\d+)e", k))]
        own = [n for n in nums if LangFile.start <= n < LangFile.start + 2500] if LangFile.start else []
        if LangFile.start and max(own, default=0) + 1 < LangFile.start + 2500:
            return max(own, default=LangFile.start - 1) + 1
        return max(nums, default=0) + 1
