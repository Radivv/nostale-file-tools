"""The small line files of the game: one row in one line, cells between blanks. What is not touched stays as it is, byte for byte.

    qstnpc.dat     npc 1 quest 0 level          an NPC who has a side quest for players from that level
                   npc 0 script step level map  the NPC with whom a part of the main story starts
    shoptype.dat   shop tab tab ...             the tabs a kind of shop shows, at most 6
    MapIDData.dat  from to world place name     maps from - to lie at that place of the world map; next line "DATA n"
    MiniGame6WordData.dat                       the words of the typing game, one in each line
    TabooStr.lst                                what players cannot write
Found out by looking at the files; written from scratch for this project."""
from __future__ import annotations

import re

TABLES = {
    "givers": {"archive": "NSgtdData.NOS", "file": "qstnpc.dat", "cols": ("npc", "kind", "quest", "step", "level", "map"), "least": 5, "most": 6},
    "tabs": {"archive": "NSgtdData.NOS", "file": "shoptype.dat", "cols": ("shop", "tab 1", "tab 2", "tab 3", "tab 4", "tab 5", "tab 6"), "least": 2, "most": 7},
    "places": {"archive": "NSgtdData.NOS", "file": "MapIDData.dat", "cols": ("from map", "to map", "world map", "place", "name", "mark"), "least": 5, "most": 5, "under": 1},
    "words": {"archive": "NSetcData.NOS", "file": "MiniGame6WordData.dat", "cols": ("word",), "least": 1, "most": 1, "text": True},
    "taboo": {"archive": "NSetcData.NOS", "file": "TabooStr.lst", "cols": ("word",), "least": 1, "most": 1, "text": True},
}


class LineTable:
    """data <-> rows of one of the TABLES."""

    def __init__(self, data: bytes, kind: str) -> None:
        self.kind, self.spec, self.changed = kind, TABLES[kind], False
        self.sep = "\r" if "\r" in data.decode("latin-1") or self.spec["file"].endswith(".dat") else "\n"
        self.lines = data.decode("latin-1").split(self.sep)

    def to_bytes(self) -> bytes:
        return self.sep.join(self.lines).encode("latin-1")

    def _is_row(self, line: str) -> bool:
        if self.spec.get("text"):
            return bool(line.strip()) and line.strip() != "~"
        f = line.split()
        return len(f) >= self.spec["least"] and f[0].isdigit()

    def rows(self) -> list[tuple[int, list[str]]]:
        """[(line, cells)]"""
        out = []
        for i, line in enumerate(self.lines):
            if self._is_row(line):
                cells = [line.strip()] if self.spec.get("text") else line.split()[:self.spec["most"]]
                if self.spec.get("under"):
                    below = self.lines[i + 1].split() if i + 1 < len(self.lines) else []
                    cells.append(below[1] if len(below) > 1 and below[0] == "DATA" else "")
                out.append((i, cells))
        return out

    def _check(self, col: int, value: str) -> str:
        value = value.strip()
        if self.spec.get("text"):
            if not value or any(c in value for c in "\r\n") or value == "~":
                raise ValueError("a word is needed")
            value.encode("latin-1")
        elif not (self.kind == "places" and col == 4) and not re.fullmatch(r"-?\d{1,9}", value):
            raise ValueError("a whole number is needed")
        elif not value or " " in value or "\t" in value:
            raise ValueError("one word without blanks is needed")
        return value

    def set_cell(self, line: int, col: int, value: str) -> bool:
        """An empty value takes the last tab of a shop away. -> has something changed"""
        old = self.lines[line]
        if not self._is_row(old):
            raise ValueError("not a row")
        if self.spec.get("text"):
            new = self._check(col, value)
        elif self.spec.get("under") and col == self.spec["most"]:
            below = self.lines[line + 1] if line + 1 < len(self.lines) else ""
            if not below.startswith("DATA"):
                raise ValueError("this row has no mark")
            new_below = f"DATA {self._check(col, value)}"
            if new_below == below:
                return False
            self.lines[line + 1], self.changed = new_below, True
            return True
        else:
            parts = re.split(r"([ \t]+)", old.rstrip(" \t"))  # cells at 0, 2, 4 ... and what stands between them
            n = (len(parts) + 1) // 2
            if col >= self.spec["most"] or col > n:
                raise ValueError("fill the cell before it first")
            if not value.strip() and self.kind == "tabs" and col == n - 1 >= 2:
                del parts[-2:]
            elif not value.strip() and col == n:
                return False
            elif col == n:
                parts += [parts[1] if len(parts) > 1 else " ", self._check(col, value)]
            else:
                parts[col * 2] = self._check(col, value)
            new = "".join(parts) + old[len(old.rstrip(" \t")):]
        if new == old:
            return False
        self.lines[line], self.changed = new, True
        return True

    def _size(self, line: int) -> int:
        n = 1
        if self.spec.get("under"):
            while line + n < len(self.lines) and n < 3 and (self.lines[line + n].startswith("DATA") or not self.lines[line + n].strip()):
                n += 1
        return n

    def copy(self, line: int, cells: list[str] | None = None) -> int:
        """The row once more below it, or a new one like it with these cells. -> its line"""
        n, keep = self._size(line), (list(self.lines), self.changed)
        at = line + n
        self.lines[at:at] = self.lines[line:at]
        try:
            for col, value in enumerate(cells or []):
                self.set_cell(at, col, value)
        except ValueError:
            self.lines, self.changed = keep
            raise
        self.changed = True
        return at

    def delete(self, line: int) -> None:
        if len(self.rows()) < 2:
            raise ValueError("the last row has to stay")
        del self.lines[line:line + self._size(line)]
        self.changed = True

    def next_free(self) -> int:
        return max((int(c[0]) for _, c in self.rows() if c[0].isdigit()), default=0) + 1
