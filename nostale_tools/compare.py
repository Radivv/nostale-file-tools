"""Compare two clients (two NostaleData folders) and say what differs.

Written from scratch for this project.
"""
from __future__ import annotations

import glob
import hashlib
import os

from . import nos, zlibnos
from .datedit import DatFile
from .modpack import _is_archive, _lang_lines


def _hash(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _short(ids, limit: int = 12) -> str:
    ids = [str(i) for i in ids]
    return ", ".join(ids[:limit]) + (f" … (+{len(ids) - limit})" if len(ids) > limit else "")


def diff(old_dir: str, new_dir: str, progress=None) -> list[dict]:
    """Rows: {archive, file, added, removed, changed, detail}. `file` is "" for whole-archive rows."""
    rows = []
    a = {os.path.basename(p).lower(): p for p in glob.glob(os.path.join(old_dir, "*.NOS"))}
    b = {os.path.basename(p).lower(): p for p in glob.glob(os.path.join(new_dir, "*.NOS"))}
    for name in sorted(set(a) | set(b)):
        shown = os.path.basename(b.get(name) or a[name])
        if progress:
            progress(shown)
        if name not in a:
            rows.append({"archive": shown, "file": "", "added": 1, "removed": 0, "changed": 0,
                         "detail": "archive only in the second client"})
            continue
        if name not in b:
            rows.append({"archive": shown, "file": "", "added": 0, "removed": 1, "changed": 0,
                         "detail": "archive only in the first client"})
            continue
        pa, pb = a[name], b[name]
        if os.path.getsize(pa) == os.path.getsize(pb) and _hash(pa) == _hash(pb):
            continue
        kind = _is_archive(pb)
        if kind == "text" and _is_archive(pa) == "text":
            old = {e.name: e for e in nos.read_archive(pa)}
            new = {e.name: e for e in nos.read_archive(pb)}
            for fn in sorted(set(old) | set(new)):
                if fn not in old or fn not in new:
                    rows.append({"archive": shown, "file": fn, "added": int(fn in new), "removed": int(fn in old),
                                 "changed": 0, "detail": "file added" if fn in new else "file removed"})
                    continue
                if old[fn].data == new[fn].data:
                    continue
                da, db = nos.decode(old[fn]), nos.decode(new[fn])
                if da == db:
                    continue
                ra, rb = DatFile(da), DatFile(db)
                if ra.index or rb.index:
                    add = [v for v in rb.index if v not in ra.index]
                    rem = [v for v in ra.index if v not in rb.index]
                    chg = [v for v in rb.index if v in ra.index and ra.block(v) != rb.block(v)]
                    what = "records"
                else:
                    la, lb = _lang_lines(da), _lang_lines(db)
                    add = [k for k in lb if k not in la]
                    rem = [k for k in la if k not in lb]
                    chg = [k for k in lb if k in la and la[k] != lb[k]]
                    what = "lines"
                detail = "; ".join(f"{t} {what}: {_short(x)}" for t, x in (("new", add), ("removed", rem),
                                                                             ("changed", chg)) if x)
                rows.append({"archive": shown, "file": fn, "added": len(add), "removed": len(rem),
                             "changed": len(chg), "detail": detail or "different bytes"})
        elif kind == "binary" and _is_archive(pa) == "binary":
            old = {e.id: e for e in zlibnos.read_archive(pa)[1]}
            new = {e.id: e for e in zlibnos.read_archive(pb)[1]}
            add = sorted(i for i in new if i not in old)
            rem = sorted(i for i in old if i not in new)
            chg = sorted(i for i in new if i in old and old[i].raw != new[i].raw and old[i].data() != new[i].data())
            if add or rem or chg:
                detail = "; ".join(f"{t}: {_short(x)}" for t, x in (("new", add), ("removed", rem), ("changed", chg))
                                   if x)
                rows.append({"archive": shown, "file": "", "added": len(add), "removed": len(rem),
                             "changed": len(chg), "detail": detail})
        else:
            rows.append({"archive": shown, "file": "", "added": 0, "removed": 0, "changed": 1,
                         "detail": "different file"})
    return rows


def pairs(old_dir: str, new_dir: str) -> list[tuple[str, str, str]]:
    """Input for modpack.create: every archive of new_dir that differs from old_dir."""
    out = []
    for p in sorted(glob.glob(os.path.join(new_dir, "*.NOS"))):
        o = os.path.join(old_dir, os.path.basename(p))
        if os.path.isfile(o) and not (os.path.getsize(o) == os.path.getsize(p) and _hash(o) == _hash(p)):
            out.append(("NostaleData/" + os.path.basename(p), p, o))
    return out


def search_text(paths: list[str], query: str, limit: int = 2000) -> list[tuple[str, str, int, str]]:
    """Find text inside every file of the given text archives: (archive, file, line number, line)."""
    q = query.lower().encode("latin-1", "ignore")
    out = []
    for path in paths:
        try:
            entries = list(nos.read_archive(path))
        except Exception:  # noqa: BLE001
            continue
        for e in entries:
            if not e.data:
                continue
            plain = nos.decode(e)
            low = plain.lower()
            if q not in low:
                continue
            for n, line in enumerate(plain.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n"), 1):
                if q in line.lower():
                    out.append((os.path.basename(path), e.name, n, line.decode("cp1250", "replace").strip()[:200]))
                    if len(out) >= limit:
                        return out
    return out
