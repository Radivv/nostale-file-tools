"""Look for mistakes in the game data before the game or the server trips over them.

Written from scratch for this project.
"""
from __future__ import annotations

from . import gameedit
from .datedit import DatFile, LangFile

ERROR, WARNING = "error", "warning"


def _p(level, kind, vnum, text, group):
    return {"level": level, "kind": kind, "vnum": vnum, "text": text, "group": group}


def run(dats: dict[str, DatFile], langs: dict[str, dict[str, LangFile]], main_lang: str = "uk",
        icon_ids: set | None = None, prize_ids: set | None = None, limit_per_group: int = 300) -> list[dict]:
    """dats: {"Item.dat": DatFile, ...}; langs: {language: {table: LangFile}}; icon_ids: ids in NSipData.

    Returns [{level, kind, vnum, text, group}], errors first.
    """
    out: list[dict] = []
    count: dict[str, int] = {}

    def add(level, kind, vnum, text, group):
        count[group] = count.get(group, 0) + 1
        if count[group] <= limit_per_group:
            out.append(_p(level, kind, vnum, text, group))

    main = langs.get(main_lang, {})
    items = dats.get("Item.dat")
    item_ids = set(items.index) if items else set()

    for kind, info in gameedit.KINDS.items():
        dat = dats.get(info["file"])
        if not dat:
            continue
        for v in dat.duplicates():
            add(ERROR, kind, v, f"number {v} is used by more than one {kind} - the game reads only one of them",
                "Same number twice")
        lf = main.get(info["table"])
        for v in dat.index:
            rec = dat.record(v)
            name_key, desc_key = gameedit.text_keys(kind, rec)
            if lf is not None:
                if not name_key or name_key in ("zts0e", "-1"):
                    pass
                elif name_key not in lf.index:
                    add(WARNING, kind, v,
                        f"{kind} {v}: the name text {name_key} is not in the {main_lang.upper()} language file",
                        "No name")
                elif not lf.get(name_key).strip():
                    add(WARNING, kind, v, f"{kind} {v}: the name is empty", "No name")
                if desc_key and desc_key.startswith("zts") and desc_key not in lf.index:
                    add(WARNING, kind, v, f"{kind} {v}: the description text {desc_key} is missing",
                        "No description")
            if kind == "item":
                try:
                    icon = int((rec.get("INDEX") or ["0"] * 5)[4])
                    price = int((rec.get("VNUM") or ["0", "0"])[1])
                except (ValueError, IndexError):
                    add(ERROR, kind, v, f"item {v}: the INDEX or VNUM line is damaged", "Damaged record")
                    continue
                if icon_ids is not None and icon >= 0 and icon not in icon_ids:
                    add(WARNING, kind, v, f"item {v}: icon {icon} is not in NSipData", "No icon")
                if price < 0:
                    add(WARNING, kind, v, f"item {v}: the price is below zero ({price})", "Odd numbers")
            elif kind == "monster":
                try:
                    drops = gameedit.get_drops(dat, v)
                except KeyError:
                    drops = []
                for item, chance, amount in drops:
                    if items and str(item) not in item_ids:
                        add(ERROR, kind, v, f"monster {v}: drops item {item}, which does not exist", "Drop of nothing")
                    if chance > 100:
                        add(WARNING, kind, v, f"monster {v}: drop chance of item {item} is {chance:g}%",
                            "Odd numbers")
                    if amount <= 0:
                        add(WARNING, kind, v, f"monster {v}: drops {amount} of item {item}", "Odd numbers")
                try:
                    if int(dat.get(v, "LEVEL", 2)) < 0:
                        add(WARNING, kind, v, f"monster {v}: level below zero", "Odd numbers")
                except (KeyError, ValueError):
                    pass
            elif kind == "prize":
                pz = gameedit.prize(rec)
                if items and pz["prize_type"] in (7, 8, 14):
                    for x in (pz["values"][:4] if pz["prize_type"] != 8 else pz["values"]):
                        if x > 0 and str(x) not in item_ids:
                            add(ERROR, kind, v, f"prize {v}: gives item {x}, which does not exist", "Prize of nothing")
            elif kind == "quest":
                q = gameedit.quest(rec)
                if q["next_quest"] > 0 and str(q["next_quest"]) not in dat.index:
                    add(ERROR, kind, v, f"quest {v}: the next quest {q['next_quest']} does not exist",
                        "Broken quest chain")
                if q["level_min"] > q["level_max"] > 0:
                    add(WARNING, kind, v, f"quest {v}: level from {q['level_min']} to {q['level_max']}", "Odd numbers")

    # translations: what the main language has and another language does not
    for lc, tables in sorted(langs.items()):
        if lc == main_lang:
            continue
        for table, lf in sorted(tables.items()):
            ref = main.get(table)
            if ref is None:
                continue
            missing = [k for k in ref.index if k.startswith("zts") and k not in lf.index]
            if missing:
                ex = ", ".join(missing[:5]) + (" …" if len(missing) > 5 else "")
                add(WARNING, "text", "", f"{lc.upper()} {table}: {len(missing)} texts are missing ({ex})",
                    "Missing translation")
    out.sort(key=lambda r: (r["level"] != ERROR, r["group"]))
    for g, n in count.items():
        if n > limit_per_group:
            out.append(_p(WARNING, "", "", f"… and {n - limit_per_group} more of the kind “{g}”", g))
    return out


def summary(problems: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in problems:
        out[r["group"]] = out.get(r["group"], 0) + 1
    return out


def run_folder(data_dir: str, main_lang: str = "uk") -> list[dict]:
    """Check a NostaleData folder straight from its archives (used by the command line)."""
    import glob
    import os

    from . import names, nos, zlibnos
    dats, langs = {}, {}
    wanted = {info["file"] for info in gameedit.KINDS.values()}
    tables = {info["table"] for info in gameedit.KINDS.values() if info["table"]}
    for e in nos.read_archive(os.path.join(data_dir, "NSgtdData.NOS")):
        if e.name in wanted:
            dats[e.name] = DatFile(nos.decode(e))
    for path in glob.glob(os.path.join(data_dir, "NSlangData_*.NOS")):
        code = os.path.basename(path)[11:-4].lower()
        got = {}
        for e in nos.read_archive(path):
            parts = e.name[:-4].split("_", 3)
            if len(parts) == 4 and parts[3] in tables:
                got[parts[3]] = LangFile(nos.decode(e), names.ENCODINGS.get(code, "cp1252"))
        langs[code] = got
    icons = os.path.join(data_dir, "NSipData.NOS")
    icon_ids = {e.id for e in zlibnos.read_archive(icons)[1]} if os.path.isfile(icons) else None
    return run(dats, langs, main_lang, icon_ids)
