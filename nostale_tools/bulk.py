"""Changes to many records at once, and CSV export / import (for Excel, LibreOffice, Google Sheets).

Written from scratch for this project.
"""
from __future__ import annotations

import csv
import io

from . import gameedit
from .datedit import DatFile

OPS = {"set": "Set to", "add": "Add", "percent": "Change by %", "multiply": "Multiply by"}
NUMERIC = ("int", "derived", "scaled")


def field_list(kind: str, dat: DatFile, vnums=None) -> list[tuple[str, str]]:
    """(id, label) of every number field this kind can have (items: over the given records)."""
    out: dict[str, str] = {}
    if kind == "item":
        seen_types = set()
        for v in (vnums or dat.vnums()):
            rec = dat.record(v)
            key = tuple((rec.get("INDEX") or [])[1:2] + (rec.get("INDEX") or [])[3:4])      # item type + slot
            if key in seen_types:
                continue
            seen_types.add(key)
            for f in gameedit.item_fields(dat, v):
                if f[2] in NUMERIC:
                    out.setdefault(f[0], f[1])
    else:
        for f in gameedit.fields_for(kind, dat, None):
            if f[2] in NUMERIC:
                out[f[0]] = f[1]
    return list(out.items())


def select(kind: str, dat: DatFile, level_from=None, level_to=None, name_has: str = "", name_of=None,
           vnum_from=None, vnum_to=None) -> list[int]:
    """Numbers of the records that match."""
    fn = gameedit.KINDS[kind]["fn"]
    q = name_has.strip().lower()
    out = []
    for v in sorted(dat.vnums()):
        if vnum_from is not None and v < vnum_from or vnum_to is not None and v > vnum_to:
            continue
        if level_from is not None or level_to is not None:
            lv = gameedit.level_of(kind, fn(dat.record(v)))
            if lv is None or (level_from is not None and lv < level_from) or (level_to is not None and lv > level_to):
                continue
        if q and (name_of is None or q not in (name_of(v) or "").lower()):
            continue
        out.append(v)
    return out


def new_value(old: float, op: str, amount: float) -> float:
    if op == "set":
        return amount
    if op == "add":
        return old + amount
    if op == "percent":
        return old * (100 + amount) / 100
    if op == "multiply":
        return old * amount
    raise ValueError(op)


def change(kind: str, dat: DatFile, vnums: list, field: str, op: str, amount: float, dry: bool = False
           ) -> list[tuple[int, float, float]]:
    """Apply to every record that has the field. Returns (vnum, old, new) for the records that change."""
    fn = gameedit.KINDS[kind]["fn"]
    out = []
    for v in vnums:
        fields = [f for f in gameedit.fields_for(kind, dat, v) if f[0] == field]
        if not fields or fields[0][2] not in NUMERIC:
            continue
        old = gameedit.read(dat, v, fields, fn(dat.record(v)))
        if field not in old:
            continue
        nv = new_value(float(old[field]), op, amount)
        nv = round(nv, 1) if fields[0][2] == "scaled" else int(round(nv))
        if fields[0][2] != "scaled":
            nv = max(nv, 0) if old[field] >= 0 else nv
        if nv == old[field]:
            continue
        out.append((v, old[field], nv))
        if not dry:
            gameedit.apply(dat, v, fields, old, {field: nv}, fn)
    return out


# ---------------------------------------------------------------- CSV
def to_csv(kind: str, dat: DatFile, vnums: list, name_of=None) -> str:
    """Table with one record per row: vnum, name, then every field. Opens in Excel (separator ;)."""
    rows, cols = [], []
    for v in vnums:
        fields, vals = gameedit.values(kind, dat, v)
        for f in fields:
            if f[0] in vals and f[0] not in cols:
                cols.append(f[0])
        rows.append((v, vals, {f[0]: f for f in fields}))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["vnum", "name"] + cols)
    for v, vals, fmap in rows:
        line = [v, (name_of(v) if name_of else "") or ""]
        for c in cols:
            x = vals.get(c, "")
            if isinstance(x, bool):
                x = int(x)
            elif c in fmap and fmap[c][2] == "choice":
                x = int(x)
            elif isinstance(x, float):
                x = f"{x:g}"
            line.append(x)
        w.writerow(line)
    return buf.getvalue()


def _number(text: str):
    t = str(text).strip().replace(",", ".").replace("\u00a0", "").replace(" ", "")
    if t == "":
        return None
    return float(t)


def from_csv(kind: str, dat: DatFile, text: str, dry: bool = False) -> dict:
    """Read a table made by to_csv (edited in a spreadsheet) and apply what differs.

    Returns {"changed": [(vnum, field, old, new)], "names": {vnum: new name}, "unknown": [vnums not in the file],
    "errors": [text]}. Names are returned, not written (they live in the language files).
    """
    text = text.lstrip("\ufeff")
    first = text.split("\n", 1)[0]
    delim = ";" if first.count(";") >= first.count(",") and ";" in first else ("\t" if "\t" in first else ",")
    rd = csv.reader(io.StringIO(text), delimiter=delim)
    head = [h.strip() for h in next(rd, [])]
    res = {"changed": [], "names": {}, "unknown": [], "errors": []}
    if not head or head[0].lower() != "vnum":
        res["errors"].append("The first column must be called vnum.")
        return res
    fn = gameedit.KINDS[kind]["fn"]
    for n, row in enumerate(rd, 2):
        if not row or not row[0].strip():
            continue
        try:
            v = int(float(row[0].strip()))
        except ValueError:
            res["errors"].append(f"line {n}: '{row[0]}' is not a number")
            continue
        if str(v) not in dat.index:
            res["unknown"].append(v)
            continue
        fields = gameedit.fields_for(kind, dat, v)
        fmap = {f[0]: f for f in fields}
        old = gameedit.read(dat, v, fields, fn(dat.record(v)))
        new = {}
        for c, cell in zip(head[1:], row[1:]):
            if c == "name":
                res["names"][v] = cell
                continue
            if c not in fmap or c not in old or cell.strip() == "":
                continue
            try:
                x = _number(cell)
            except ValueError:
                res["errors"].append(f"line {n}, {c}: '{cell}' is not a number")
                continue
            f = fmap[c]
            if f[2] == "flag":
                x = bool(x)
            elif f[2] != "scaled":
                x = int(round(x))
            if x != old[c]:
                new[c] = x
                res["changed"].append((v, c, old[c], x))
        if new and not dry:
            gameedit.apply(dat, v, fields, old, new, fn)
    return res
