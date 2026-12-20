"""Texts of the client's own interface: conststring.dat in NScliData_<language>.NOS.

One line per text: number, a vertical tab (0x0B), the text; lines end with CR. Buttons, window titles,
messages of the client itself. Written from scratch for this project.
"""
from __future__ import annotations

import re

from .names import ENCODINGS

SEP = "\x0b"


def encoding(lang: str) -> str:
    return ENCODINGS.get(lang.lower(), "cp1252")


class ConstStrings:
    """The texts in their order; changed lines are written back, every other byte stays as it was."""

    def __init__(self, data: bytes, lang: str = "uk") -> None:
        self.enc = encoding(lang)
        self.nl = b"\r\n" if b"\r\n" in data else b"\r"
        self.lines = data.split(self.nl)
        self.index: dict[str, int] = {}
        for i, raw in enumerate(self.lines):
            if b"\x0b" in raw:
                self.index[raw.split(b"\x0b", 1)[0].decode("ascii", "replace").strip()] = i
        self.changed = False

    def ids(self) -> list[str]:
        return list(self.index)

    def get(self, key: str) -> str:
        i = self.index.get(str(key))
        return "" if i is None else self.lines[i].split(b"\x0b", 1)[1].decode(self.enc, "replace")

    def items(self) -> list[tuple[str, str]]:
        return [(k, self.get(k)) for k in self.index]

    def set(self, key: str, text: str) -> bool:
        """False when the text cannot be written in this language's code page (then nothing changes)."""
        key = str(key)
        if "\r" in text or "\n" in text:
            text = text.replace("\r", " ").replace("\n", " ")
        try:
            raw = key.encode("ascii") + b"\x0b" + text.encode(self.enc)
        except UnicodeEncodeError:
            return False
        if key in self.index:
            if self.lines[self.index[key]] == raw:
                return True
            self.lines[self.index[key]] = raw
        else:                                       # a new number: before the empty lines at the end
            at = len(self.lines)
            while at and not self.lines[at - 1].strip():
                at -= 1
            self.lines.insert(at, raw)
            self.index = {k: (j + 1 if j >= at else j) for k, j in self.index.items()}
            self.index[key] = at
        self.changed = True
        return True

    def to_bytes(self) -> bytes:
        return self.nl.join(self.lines)


_MARK = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?[a-zA-Z]|\{\d*\}")


def marks_ok(old: str, new: str) -> bool:
    """The game fills numbers and names into %d, %s, {0}: a translation must keep the same ones."""
    return sorted(_MARK.findall(old)) == sorted(_MARK.findall(new))
