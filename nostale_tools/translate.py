"""Missing translations: find them, hand them to a translator as a table, read the table back.

No text is sent anywhere by this module. Written from scratch for this project.
"""
from __future__ import annotations

import csv
import io

from .datedit import LangFile


def missing(main: dict[str, LangFile], other: dict[str, LangFile]) -> list[tuple[str, str, str]]:
    """(table, key, text in the main language) for every text the other language lacks or has empty."""
    out = []
    for table, ref in sorted(main.items()):
        lf = other.get(table)
        if lf is None:
            continue
        for key in ref.index:
            if not key.startswith("zts"):
                continue
            text = ref.get(key)
            if text.strip() and (key not in lf.index or not lf.get(key).strip()):
                out.append((table, key, text))
    return out


def fill_from_main(rows: list[tuple[str, str, str]], other: dict[str, LangFile]) -> tuple[int, int]:
    """Copy the main-language text into the other language. Returns (written, could not be stored)."""
    done = bad = 0
    for table, key, text in rows:
        try:
            other[table].set(key, text)
            done += 1
        except UnicodeEncodeError:
            bad += 1
    return done, bad


def to_csv(rows: list[tuple[str, str, str]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["table", "key", "original", "translation"])
    for table, key, text in rows:
        w.writerow([table, key, text, ""])
    return buf.getvalue()


def from_csv(text: str, other: dict[str, LangFile]) -> dict:
    """Write the filled "translation" column into the language files. Returns {done, empty, bad: [(key, why)]}."""
    text = text.lstrip("\ufeff")
    first = text.split("\n", 1)[0]
    delim = ";" if first.count(";") >= first.count(",") and ";" in first else ("\t" if "\t" in first else ",")
    rd = csv.reader(io.StringIO(text), delimiter=delim)
    head = [h.strip().lower() for h in next(rd, [])]
    res = {"done": 0, "empty": 0, "bad": []}
    try:
        ci = {n: head.index(n) for n in ("table", "key", "translation")}
    except ValueError:
        res["bad"].append(("", "the table needs the columns table, key and translation"))
        return res
    for row in rd:
        if len(row) <= max(ci.values()):
            continue
        table, key, new = row[ci["table"]].strip(), row[ci["key"]].strip(), row[ci["translation"]]
        if not new.strip():
            res["empty"] += 1
            continue
        lf = other.get(table)
        if lf is None:
            res["bad"].append((key, f"no table {table}"))
            continue
        try:
            lf.set(key, new)
            res["done"] += 1
        except UnicodeEncodeError:
            res["bad"].append((key, "a character this language's game file cannot store"))
    return res
