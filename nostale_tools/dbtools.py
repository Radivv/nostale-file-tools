"""Database helpers without a window: filters by fields, drop values, drop rates, text checks, search and
replace, the report page after a game update.  Written from scratch for this project.
"""
from __future__ import annotations

import html
import re

from .datedit import DatFile, LangFile

_COND = re.compile(r"^\s*([A-Za-z_]+)\s*(>=|<=|!=|=|>|<|~)\s*(.+?)\s*$")
FULL_CHANCE = 100000                      # a drop chance of 100 % in monster.dat


def parse_filter(text: str) -> list[tuple[str, str, str]]:
    """"level>=50, damage_max>500, name~sword" -> [(field, op, value)].  ~ means "contains"."""
    out = []
    for part in re.split(r"[,;\n]+", text):
        if not part.strip():
            continue
        m = _COND.match(part)
        if not m:
            raise ValueError(f"cannot read the condition “{part.strip()}” - write it like level>=50 or name~sword")
        out.append((m.group(1).lower(), m.group(2), m.group(3)))
    return out


def matches(shown: dict, name: str, conds: list[tuple[str, str, str]]) -> bool:
    for field, op, value in conds:
        have = name if field == "name" else shown.get(field)
        if have is None:
            return False
        if op == "~":
            if value.lower() not in str(have).lower():
                return False
            continue
        try:
            a, b = float(have), float(value)
        except (TypeError, ValueError):
            a, b = str(have).lower(), value.lower()
            if op not in ("=", "!="):
                return False
        ok = {"=": a == b, "!=": a != b, ">": a > b, "<": a < b, ">=": a >= b, "<=": a <= b}[op]
        if not ok:
            return False
    return True


def drops_of(dat: DatFile, vnum) -> list[tuple[int, int, int]]:
    """(item, chance, amount) of a monster; chance 100000 = 100 %."""
    out = []
    for line in dat.block(vnum).split("\r"):
        p = line.strip().split("\t")
        if p[0] == "ITEM":
            vals = p[1:]
            for i in range(0, len(vals) - 2, 3):
                try:
                    item, chance, amount = int(vals[i]), int(vals[i + 1]), int(vals[i + 2])
                except ValueError:
                    continue
                if item >= 0 and chance > 0:
                    out.append((item, chance, amount))
    return out


def drop_value(dat: DatFile, vnum, price_of) -> float:
    """Gold worth of what one kill drops on average (chance x amount x shop price)."""
    return sum(min(ch, FULL_CHANCE) / FULL_CHANCE * max(am, 1) * (price_of(item) or 0)
               for item, ch, am in drops_of(dat, vnum))


def scale_drops(dat: DatFile, vnums, factor: float, dry: bool = False) -> int:
    """Multiply every drop chance of the given monsters; a chance never goes above 100 %. Returns changed drops."""
    n = 0
    for v in vnums:
        a, b = dat.index[str(v)]
        for li in range(a, b):
            p = dat.lines[li].split("\t")
            if len(p) < 3 or p[1] != "ITEM":
                continue
            changed = False
            for i in range(2, len(p) - 2, 3):
                try:
                    item, chance = int(p[i]), int(p[i + 1])
                except ValueError:
                    continue
                if item < 0 or chance <= 0:
                    continue
                new = max(1, min(FULL_CHANCE, int(round(chance * factor))))
                if new != chance:
                    p[i + 1] = str(new)
                    changed = True
                    n += 1
            if changed and not dry:
                dat.lines[li] = "\t".join(p)
                dat.changed = True
    return n


# ---------------------------------------------------------------- texts
def text_issues(lang: LangFile, max_len: int = 0) -> list[tuple[str, str, str]]:
    """(key, problem, text) for texts with slips a player would see."""
    out = []
    for key in lang.index:
        text = lang.get(key)
        if not text:
            continue
        plain = text.replace("[n]", " ")
        if text != text.strip():
            out.append((key, "space at the start or the end", text))
        if "  " in plain.strip():
            out.append((key, "two spaces in a row", text))
        if re.search(r"[a-zà-ÿ][,;!?][A-Za-zà-ÿ]", plain):
            out.append((key, "no space after a comma or mark", text))
        if text.count("[") != text.count("]"):
            out.append((key, "a [ ] bracket is not closed", text))
        if text.count("%") % 2 and "%s" not in text and "%d" not in text and not re.search(r"\d\s?%", text):
            out.append((key, "a single % sign", text))
        # the length only matters for names and labels, not for sentences of a description
        if max_len and "[n]" not in text and len(text) > max_len and len(text.split()) <= 6 and not text.endswith("."):
            out.append((key, f"longer than {max_len} letters ({len(text)})", text))
    return out


def replace_text(lang: LangFile, find: str, repl: str, match_case: bool = False, dry: bool = False) -> list[str]:
    """Replace in every text of a language file. Returns the keys that change."""
    if not find:
        return []
    pat = re.compile(re.escape(find), 0 if match_case else re.IGNORECASE)
    keys = []
    for key in list(lang.index):
        text = lang.get(key)
        if text and pat.search(text):
            keys.append(key)
            if not dry:
                lang.set(key, pat.sub(lambda _m: repl, text))
    return keys


# ---------------------------------------------------------------- report after an update
PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title><style>
body{{font:15px/1.5 system-ui,sans-serif;background:#14161b;color:#e8eaee;max-width:980px;margin:32px auto;padding:0 16px}}
h1{{color:#d6aa4c}}h2{{margin-top:28px;border-bottom:1px solid #2a2f38;padding-bottom:4px}}
table{{border-collapse:collapse;width:100%}}td{{padding:4px 8px;border-bottom:1px solid #20242c;vertical-align:top}}
td.k{{color:#9aa1ad;white-space:nowrap}}img{{image-rendering:pixelated;width:32px;height:32px}}
.n{{color:#5fd38a}}.c{{color:#d6aa4c}}.r{{color:#ff6b6b}}small{{color:#9aa1ad}}</style></head><body>
<h1>{title}</h1><p><small>{intro}</small></p>{body}</body></html>"""


def report_html(title: str, intro: str, sections: list[tuple[str, list[tuple[str, str, str, str]]]]) -> str:
    """sections: [(heading, [(kind "n"/"c"/"r", key, text, icon data-URI or "")])]."""
    body = []
    for heading, rows in sections:
        if not rows:
            continue
        body.append(f"<h2>{html.escape(heading)} <small>({len(rows)})</small></h2><table>")
        for kind, key, text, icon in rows:
            pic = f'<img src="{icon}" alt="">' if icon else ""
            body.append(f'<tr><td>{pic}</td><td class="k {kind}">{html.escape(str(key))}</td>'
                        f"<td>{html.escape(text)}</td></tr>")
        body.append("</table>")
    return PAGE.format(title=html.escape(title), intro=html.escape(intro), body="".join(body))
