"""Is my mod ready?  Everything you changed (compared with the .bak files) is checked the way a player would
meet it: names and descriptions in every language, icons, drops, prizes, where monsters stand, maps with portals,
texts that are too long. Also the list of changes (changelog) and a page to show the team.
Written from scratch for this project.
"""
from __future__ import annotations

import html
import re

from . import gameedit
from .datedit import DatFile, LangFile

ERROR, WARNING, OK = "error", "warning", "ok"
NAME_MAX = 40            # longer names do not fit the name line of the game window
TEXT_MAX = 600           # one description longer than this does not fit its window


def changed_records(old: DatFile | None, new: DatFile) -> tuple[list[str], list[str]]:
    """(new numbers, changed numbers) of a .dat file against its backup."""
    if old is None:
        return [], []
    def body(d, v):          # the last record also holds the end of the file - leave that out
        lines = d.block(v).split("\r")
        while lines and (lines[-1].strip() in ("", "BEGIN", "~") or lines[-1].lstrip().startswith("#")):
            lines.pop()
        return lines
    added = [v for v in new.index if v not in old.index]
    changed = [v for v in new.index if v in old.index and body(old, v) != body(new, v)]
    return added, changed


def changed_lines(old: LangFile | None, new: LangFile) -> list[str]:
    if old is None:
        return []
    return [k for k in new.index if old.raw(k) != new.raw(k)]


def row(level, group, kind, vnum, text, fix=None) -> dict:
    return {"level": level, "group": group, "kind": kind, "vnum": vnum, "text": text, "fix": fix}


def check(kind: str, dat: DatFile, vnums: list[str], langs: dict[str, LangFile], main_lang: str = "uk",
          icon_ids: set | None = None, item_ids: set | None = None, monster_ids: set | None = None,
          placed: set | None = None) -> list[dict]:
    """Rows for the given records of one kind. langs: {language: LangFile of this kind's table}."""
    out = []
    main = langs.get(main_lang)
    for v in vnums:
        rec = dat.record(v)
        nk, dk = gameedit.text_keys(kind, rec)
        if nk and nk.startswith("zts"):
            ref = main.get(nk) if main else ""
            if main is not None and not ref.strip():
                out.append(row(ERROR, "No name", kind, v, f"no name in {main_lang.upper()}"))
            for lc, lf in sorted(langs.items()):
                if lc == main_lang:
                    continue
                if nk not in lf.index or not lf.get(nk).strip():
                    out.append(row(WARNING, "Missing translation", kind, v, f"no name in {lc.upper()}",
                                   ("copy_text", lc, nk)))
                elif ref and lf.get(nk) == ref and re.search(r"[A-Za-z]{3}", ref):
                    out.append(row(WARNING, "Not translated", kind, v,
                                   f"the {lc.upper()} name is still “{ref[:40]}”"))
            if ref and len(ref) > NAME_MAX:
                out.append(row(WARNING, "Text too long", kind, v, f"the name has {len(ref)} letters "
                                                                    f"(more than {NAME_MAX} may not fit)"))
        if dk and dk.startswith("zts"):
            for lc, lf in sorted(langs.items()):
                if dk not in lf.index:
                    out.append(row(WARNING, "Missing translation", kind, v, f"no description in "
                                                                            f"{lc.upper()}", ("copy_text", lc, dk)))
                elif len(lf.get(dk)) > TEXT_MAX:
                    out.append(row(WARNING, "Text too long", kind, v, f"the {lc.upper()} description has "
                                                                        f"{len(lf.get(dk))} letters"))
        if kind == "item":
            try:
                icon = int((rec.get("INDEX") or ["0"] * 5)[4])
                price = int((rec.get("VNUM") or ["0", "0"])[1])
            except (ValueError, IndexError):
                out.append(row(ERROR, "Damaged record", kind, v, f"the INDEX or VNUM line is damaged"))
                continue
            if icon_ids is not None and icon >= 0 and icon not in icon_ids:
                out.append(row(ERROR, "No icon", kind, v, f"icon {icon} is not in NSipData"))
            if price <= 0:
                out.append(row(WARNING, "No price", kind, v, f"price {price} - shops give it away or "
                                                              f"cannot sell it"))
        elif kind == "monster":
            drops = gameedit.get_drops(dat, v)
            if not drops:
                out.append(row(WARNING, "No drops", kind, v, f"drops nothing"))
            for item, chance, _amount in drops:
                if item_ids is not None and str(item) not in item_ids:
                    out.append(row(ERROR, "Drop of nothing", kind, v, f"drops item {item}, which does "
                                                                       f"not exist"))
                if chance > 100:
                    out.append(row(WARNING, "Odd numbers", kind, v, f"drop chance {chance:g} %"))
            if placed is not None and int(v) not in placed:
                out.append(row(WARNING, "Stands nowhere", kind, v, f"no map of the server world uses it"))
        elif kind == "quest":
            q = gameedit.quest(rec)
            if not q["prizes"]:
                out.append(row(WARNING, "No prize", kind, v, f"gives no prize"))
            if q["next_quest"] > 0 and q["next_quest"] != 9999 and str(q["next_quest"]) not in dat.index:
                out.append(row(ERROR, "Broken quest chain", kind, v, f"next quest {q['next_quest']} "
                                                                       f"does not exist"))
            if q["level_min"] > q["level_max"] > 0:
                out.append(row(WARNING, "Odd numbers", kind, v, f"level {q['level_min']} to "
                                                                 f"{q['level_max']}"))
            qt = int((rec.get("VNUM") or ["0", "0"])[1] or 0)
            goal = int((rec.get("DATA") or ["0"])[0] or 0)
            if qt == 1 and monster_ids is not None and goal > 0 and str(goal) not in monster_ids:
                out.append(row(ERROR, "Wrong goal", kind, v, f"hunts monster {goal}, which does not exist"))
            if qt == 4 and item_ids is not None and goal > 0 and str(goal) not in item_ids:
                out.append(row(ERROR, "Wrong goal", kind, v, f"wants item {goal}, which does not exist"))
    return out


def check_maps(new_maps: list[int], map_names: dict[int, str], world: dict | None, walkable: dict[int, int]
               ) -> list[dict]:
    """New maps: a name, a way in (portal of the server world), cells players can walk on."""
    out = []
    ins = {p["to_map"] for p in (world or {}).get("portals", [])}
    for m in new_maps:
        if not map_names.get(m):
            out.append(row(WARNING, "No name", "map", m, "no name"))
        if world is not None and m not in ins:
            out.append(row(WARNING, "No way in", "map", m, "no portal of the server world leads here"))
        if walkable.get(m, 1) == 0:
            out.append(row(ERROR, "No walkable cells", "map", m, "every cell is blocked"))
    return out


def score(rows: list[dict]) -> str:
    if any(r["level"] == ERROR for r in rows):
        return ERROR
    if any(r["level"] == WARNING for r in rows):
        return WARNING
    return OK


def changelog(sections: list[tuple[str, list[tuple[str, str]], list[tuple[str, str]]]], title: str = "",
              words: tuple[str, str] = ("new", "changed")) -> str:
    """sections: [(heading, [(number, name) new], [(number, name) changed])] -> text for players (Markdown)."""
    lines = [f"# {title or 'Changes'}", ""]
    for head, added, changed in sections:
        if not added and not changed:
            continue
        lines += [f"## {head}", ""]
        lines += [f"- {words[0]}: {n} {nm}".rstrip() for n, nm in added]
        lines += [f"- {words[1]}: {n} {nm}".rstrip() for n, nm in changed]
        lines.append("")
    return "\n".join(lines)


def page(rows: list[dict], title: str, counts: dict) -> str:
    e = html.escape
    colour = {ERROR: "#ff6b6b", WARNING: "#e7b549", OK: "#5fd38a"}
    s = score(rows)
    verdict = {ERROR: "Not ready: fix the red rows first.", WARNING: "Ready, with warnings to look at.",
               OK: "Ready."}[s]
    head = f"<p class='big' style='color:{colour[s]}'>{e(verdict)}</p>"
    summary = " · ".join(f"{e(k)}: {v}" for k, v in counts.items())
    body = "".join(f"<tr><td style='color:{colour[r['level']]}'>●</td><td>{e(r['group'])}</td><td>{e(str(r['kind']))}"
                   f"</td><td>{e(str(r['vnum']))}</td><td>{e(r['text'])}</td></tr>" for r in rows)
    return ("<!doctype html><meta charset='utf-8'><title>" + e(title) + "</title><style>body{font:14px system-ui;"
            "background:#15171c;color:#e8e8e8;max-width:1100px;margin:auto;padding:20px}h1{color:#e7b549}"
            ".big{font-size:20px;font-weight:bold}table{border-collapse:collapse;width:100%}td{padding:4px 8px;"
            "border-bottom:1px solid #2a2d35}</style><h1>" + e(title) + "</h1>" + head + "<p>" + summary
            + "</p><table>" + body + "</table>")
