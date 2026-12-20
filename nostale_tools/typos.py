"""Likely typos in the game texts, without a dictionary: a word that appears once or twice while a word one
letter away appears many times is most likely a mistake ("Swrod" next to 300 times "Sword").
Written from scratch for this project.
"""
from __future__ import annotations

import re
from collections import Counter

WORD = re.compile(r"[^\W\d_]{4,}", re.UNICODE)


def words(text: str) -> list[str]:
    return WORD.findall(text.replace("[n]", " ").replace("^", " "))


def _deletes(w: str) -> set[str]:
    return {w[:i] + w[i + 1:] for i in range(len(w))}


def distance1(a: str, b: str) -> bool:
    """True when b is a with one letter changed, added, removed or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


PAIRS = {frozenset(p) for p in ("aą", "cć", "eę", "lł", "nń", "oó", "sś", "zź", "zż", "ae", "ue", "oe",
                                 "ıi", "gğ", "sş", "cç", "uü", "oö")}


def ending_only(a: str, b: str) -> bool:
    """The words differ only in their last two letters and not by a missing accent: most likely two forms of
    one word (Polish, German, French endings), not a typo."""
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    if i < min(len(a), len(b)) - 2:
        return False
    if len(a) == len(b) and frozenset((a[i], b[i])) in PAIRS:
        return False
    return True


def find(texts: dict[str, str], rare: int = 1, common: int = 8) -> list[tuple[str, str, str, int]]:
    """texts: key -> text. Returns (word, probably meant, key of a text with it, how often the other word is)."""
    count: Counter = Counter()
    where: dict[str, str] = {}
    for key, t in texts.items():
        for w in words(t):
            lw = w.lower()
            count[lw] += 1
            where.setdefault(lw, key)
    index: dict[str, list[str]] = {}
    for w, n in count.items():
        if n >= common:
            for k in _deletes(w) | {w}:
                index.setdefault(k, []).append(w)
    out = []
    for w, n in count.items():
        if n > rare or len(w) < 5:
            continue
        best = None
        for k in _deletes(w) | {w}:
            for cand in index.get(k, ()):
                if cand != w and distance1(w, cand) and (best is None or count[cand] > count[best]):
                    best = cand
        if best and not ending_only(w, best):
            out.append((w, best, where[w], count[best]))
    out.sort(key=lambda r: -r[3])
    return out
