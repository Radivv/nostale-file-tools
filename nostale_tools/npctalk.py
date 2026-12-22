"""What NPCs say: npctalk.dat (in NSgtdData.NOS), with the texts in the language files (table "npctalk").

Layout of the file, one thing per line:
    % 12                    a dialog starts (number 12)
    t zts5e                 its title (text key)
    s 0                     a page of the dialog starts
    c zts14e                a line of text      (c <img=5001>, c <sound=100>, c <list>, c <end> are tags)
    b zts15e  . n_talk 2 0  a button: text key, then what it does
Every line that is not changed is kept byte for byte. Written from scratch for this project.
"""
from __future__ import annotations

import re

SEP = "\r"
KEY = re.compile(r"zts\d+e")
KINDS = {"%": "dialog", "t": "title", "s": "page", "c": "text", "b": "button"}


def parse(raw: str) -> dict:
    """{kind, key, rest}: key = text key in the line ("" if none); rest = tag / action without the key."""
    head = raw[:1]
    kind = KINDS.get(head, "other") if raw[1:2] in (" ", "\t", "") else "other"
    body = raw[2:] if kind != "other" else raw
    m = KEY.search(body) if kind in ("title", "text", "button") else None
    key = m.group(0) if m else ""
    rest = (body[:m.start()] + body[m.end():]).strip() if m else body.strip()
    if kind == "text" and not key:
        kind = "tag"
    return {"kind": kind, "key": key, "rest": rest}


class TalkFile:
    def __init__(self, data: bytes) -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.changed = False
        self._spans: dict[int, tuple[int, int]] | None = None
        self._dialogs: list[tuple[int, int, int]] = []

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def dialogs(self) -> list[tuple[int, int, int]]:
        """(number, first line, line after the last) of every dialog (kept until a line changes)."""
        if self._spans is not None:
            return list(self._dialogs)
        starts = []
        for i, line in enumerate(self.lines):
            if line.startswith("% "):
                try:
                    starts.append((int(line[2:].split()[0]), i))
                except (ValueError, IndexError):
                    pass
        end_all = len(self.lines)
        while end_all and self.lines[end_all - 1].strip() in ("", "~"):
            end_all -= 1
        self._dialogs = [(n, i, starts[k + 1][1] if k + 1 < len(starts) else end_all)
                         for k, (n, i) in enumerate(starts)]
        self._spans = {n: (a, b) for n, a, b in reversed(self._dialogs)}
        return list(self._dialogs)

    def span(self, number: int) -> tuple[int, int]:
        self.dialogs()
        if number not in self._spans:
            raise KeyError(f"dialog {number} not found")
        return self._spans[number]

    def title_key(self, number: int) -> str:
        a, b = self.span(number)
        for line in self.lines[a:b]:
            p = parse(line)
            if p["kind"] == "title":
                return p["key"]
        return ""

    def set_line(self, i: int, raw: str) -> None:
        if self.lines[i] != raw:
            self.lines[i] = raw
            self.changed, self._spans = True, None

    def set_action(self, i: int, action: str) -> None:
        """Change what a button does (the part after the text key), e.g. ". n_talk 2 0"."""
        p = parse(self.lines[i])
        if p["kind"] != "button":
            raise ValueError("not a button line")
        self.set_line(i, f"b {p['key']}  {action.strip()}")

    def insert(self, i: int, raw: str) -> None:
        self.lines.insert(i, raw)
        self.changed, self._spans = True, None

    def put_in(self, i: int, rows: list[str]) -> None:
        self.lines[i:i] = rows
        self.changed, self._spans = True, None

    def delete(self, i: int) -> None:
        if parse(self.lines[i])["kind"] == "dialog":
            raise ValueError("delete the whole dialog instead")
        del self.lines[i]
        self.changed, self._spans = True, None

    def keys_of(self, number: int) -> list[str]:
        a, b = self.span(number)
        out = []
        for line in self.lines[a:b]:
            k = parse(line)["key"]
            if k and k not in out:
                out.append(k)
        return out

    def duplicate(self, number: int, new_number: int, key_map: dict[str, str] | None = None) -> None:
        """Copy a dialog to the end of the file under a new number; key_map swaps the text keys."""
        if any(n == new_number for n, _, _ in self.dialogs()):
            raise ValueError(f"dialog {new_number} already exists")
        a, b = self.span(number)
        block = [f"% {new_number}"]
        for line in self.lines[a + 1:b]:
            if key_map:
                line = KEY.sub(lambda m: key_map.get(m.group(0), m.group(0)), line)
            block.append(line)
        while block and block[-1].strip() == "":
            block.pop()
        ds = self.dialogs()
        end = ds[-1][2] if ds else len(self.lines)
        self.lines[end:end] = block
        self.changed, self._spans = True, None

    def remove(self, number: int) -> None:
        a, b = self.span(number)
        del self.lines[a:b]
        self.changed, self._spans = True, None


def graph(lines: list[str]) -> tuple[dict[int, dict], list[tuple[int, str, str, int | None]]]:
    """Pages of one dialog and where its buttons lead.
    Returns ({page: {"texts": [keys], "tags": [..]}}, [(page, button key, action word, target page or None)])."""
    pages: dict[int, dict] = {}
    edges = []
    cur = None
    for raw in lines:
        p = parse(raw)
        if p["kind"] == "page":
            try:
                cur = int(p["rest"].split()[0])
            except (ValueError, IndexError):
                cur = len(pages)
            pages.setdefault(cur, {"texts": [], "tags": []})
        elif cur is None:
            continue
        elif p["kind"] == "text":
            pages[cur]["texts"].append(p["key"])
        elif p["kind"] == "tag":
            pages[cur]["tags"].append(p["rest"])
        elif p["kind"] == "button":
            words = p["rest"].lstrip(". ").split()
            act = words[0] if words else ""
            target = None
            if act == "n_talk" and len(words) > 1:
                try:
                    target = int(words[1].split("&")[0])
                except ValueError:
                    target = None
            edges.append((cur, p["key"], act, target))
    return pages, edges


def layers(pages: dict, edges: list, start: int = 0) -> list[list[int]]:
    """Pages in columns: the first page, then the pages its buttons open, and so on; pages nobody reaches last."""
    seen, out, now = set(), [], [start] if start in pages else sorted(pages)[:1]
    while now:
        out.append(now)
        seen.update(now)
        nxt = []
        for pg in now:
            for a, _k, _act, t in edges:
                if a == pg and t in pages and t not in seen and t not in nxt:
                    nxt.append(t)
        now = nxt
    rest = [p for p in sorted(pages) if p not in seen]
    if rest:
        out.append(rest)
    return out
