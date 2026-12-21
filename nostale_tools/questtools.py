"""Road map, stage 7: quests and dialogs - what a quest asks for in words, quest lines, levels without quests,
dialogs written as simple text, and a check of the dialogs.  Pure functions, no window.

What the quest types and the columns mean follows NosCore's QuestParser and QuestObjectiveLayout (MIT,
Copyright (c) NosCoreIO, see LICENSES/MIT-NosCore.txt); the rest is written for this project.
"""
from __future__ import annotations

from . import npctalk
from .datedit import DatFile

HUNT, COLLECT_SPECIAL, COLLECT_RAID, BRING, TIMESPACE, TALK, COLLECT_TS, DELIVER, WEAR, COLLECT, PAY, GOTO, TALK2 = (
    1, 2, 3, 4, 7, 12, 13, 14, 15, 17, 18, 19, 22)
TYPES = {1: "Hunt monsters", 2: "Collect from any monster", 3: "Collect in a raid", 4: "Bring items",
         5: "Weaken a monster", 6: "Catch a monster", 7: "Finish a time-space", 8: "Make an item",
         11: "Time-space with points", 12: "Talk to someone", 13: "Collect in a time-space", 14: "Hand over items",
         15: "Wear an item and talk", 16: "Show an item", 17: "Collect from a monster", 18: "Pay gold",
         19: "Go to a place", 20: "Collect on the map", 21: "Use an item", 22: "Talk to someone (report)",
         23: "End of a line", 24: "Examine something", 25: "Win a raid", 27: "Defeat enemies"}
BY_CLASS = 9999                                      # LINK 9999: one next quest per class in the next columns


def goals(dat: DatFile, vnum) -> list[tuple[int, int, int, int]]:
    """The numbers of every DATA line (a quest can have several goals)."""
    out = []
    for i in dat.lines_of(vnum, "DATA"):
        row = []
        for c in range(2, 6):
            try:
                row.append(int(dat.get_at(i, c)))
            except ValueError:
                row.append(-1)
        if row[0] != -1 or not out:
            out.append(tuple(row))
    return out


def goal_parts(qtype: int, g: tuple[int, int, int, int]) -> list[tuple[str, int]]:
    """What the numbers of one goal are: [("monster" | "item" | "npc" | "map" | "x" | "y" | "amount" | "gold", n)]"""
    a, b, c, d = g
    if qtype in (HUNT, 5, 6):
        return [("monster", a), ("amount", b if b > 0 else c)]
    if qtype == BRING:
        return [("item", a), ("npc", b), ("amount", c)]
    if qtype in (DELIVER, 16):
        return [("npc", a), ("item", b), ("amount", c)]
    if qtype in (COLLECT, COLLECT_RAID):
        return [("monster", a), ("item", b), ("amount", c)]
    if qtype in (20, 24):
        return [("npc", a), ("item", b), ("amount", c)]
    if qtype == COLLECT_TS:
        return [("item", b), ("amount", c)]
    if qtype in (COLLECT_SPECIAL, 8):
        return [("item", a), ("amount", b)]
    if qtype in (TALK, TALK2):
        return [("npc", a)]
    if qtype == WEAR:
        return [("npc", a), ("item", b)]
    if qtype == GOTO:
        return [("map", a), ("x", b), ("y", c)]
    return []


def goal_text(qtype: int, g: tuple, mname, iname, map_name) -> str:
    """One goal in short: "12 × Fox", "5 × Fox Tail → Malcolm Mix"."""
    p = dict(goal_parts(qtype, g))
    n = p.get("amount", 0)
    many = f"{n} × " if n and n > 0 else ""
    if "map" in p:
        return f"{map_name(p['map']) or p['map']} ({p['x']}, {p['y']})"
    if qtype in (COLLECT, COLLECT_RAID, 20, 24):
        return f"{many}{iname(p['item'])} ← {mname(p.get('monster', p.get('npc')))}"
    if "item" in p and "npc" in p:
        return f"{many}{iname(p['item'])} → {mname(p['npc'])}"
    if "item" in p:
        return many + iname(p["item"])
    if "monster" in p or "npc" in p:
        return many + mname(p.get("monster", p.get("npc")))
    if qtype in (TIMESPACE, 11):
        return f"#{g[0]}"
    if qtype == PAY:
        return " → ".join([str(g[1]), mname(g[0])])
    return " ".join(str(x) for x in g if x != -1)


def links(dat: DatFile, vnum) -> list[int]:
    """The quests that follow (several when each class gets its own)."""
    def num(c):
        try:
            return int(dat.get(vnum, "LINK", c))
        except (KeyError, ValueError):
            return -1
    first = num(2)
    if first == BY_CLASS:
        return [n for n in dict.fromkeys(num(c) for c in range(3, 7)) if n > 0]
    return [first] if first > 0 else []


def line_of(dat: DatFile, start: int) -> list[int]:
    """The quest and everything that follows it, in order (branches one after the other)."""
    out, todo = [], [int(start)]
    while todo:
        q = todo.pop(0)
        if q in out or str(q) not in dat.index:
            continue
        out.append(q)
        todo = links(dat, q) + todo
    return out


def lines(dat: DatFile) -> list[list[int]]:
    """Every quest line with at least two quests, by the number of its first quest."""
    after = {int(v): links(dat, v) for v in dat.index if v.lstrip("-").isdigit()}
    led_to = {n for q, ns in after.items() for n in ns if n != q}
    return [line_of(dat, q) for q in sorted(after) if after[q] and q not in led_to]


def before(dat: DatFile, vnum: int) -> list[int]:
    return [q for q in dat.vnums() if int(vnum) in links(dat, q)]


def set_link(dat: DatFile, vnum: int, old: int, new: int) -> None:
    """Whoever follows vnum as `old` is `new` from now on (also in the columns of a class)."""
    if str(dat.get(vnum, "LINK", 2)) == str(BY_CLASS):
        for c in range(3, 7):
            if str(dat.get(vnum, "LINK", c)) == str(old):
                dat.set(vnum, "LINK", c, new)
    else:
        dat.set(vnum, "LINK", 2, new)


def insert_after(dat: DatFile, quest: int, place: int) -> None:
    """Put a quest behind another one; what followed there follows the new one."""
    if int(quest) == int(place):
        raise ValueError("a quest cannot follow itself")
    if str(quest) not in dat.index or str(place) not in dat.index:
        raise ValueError(f"quest {quest if str(quest) not in dat.index else place} does not exist")
    follow = links(dat, place)
    if len(follow) > 1:
        raise ValueError("after this quest every class goes its own way - add the new one to one of the branches")
    if place in line_of(dat, quest) or quest in line_of(dat, place):
        raise ValueError("the quest is in this line already - take it out first")
    if links(dat, quest):
        raise ValueError("the quest leads to another one already - take it out of its line first")
    dat.set(quest, "LINK", 2, follow[0] if follow else -1)
    dat.set(place, "LINK", 2, int(quest))


def take_out(dat: DatFile, quest: int) -> list[int]:
    """Take a quest out of its line; the quests before it lead to the one after it. Returns the quests changed."""
    follow, prev = links(dat, quest), before(dat, quest)
    if len(follow) > 1:
        raise ValueError("after this quest every class goes its own way - it cannot be taken out")
    for p in prev:
        set_link(dat, p, quest, follow[0] if follow else -1)
    dat.set(quest, "LINK", 2, -1)
    return prev + [int(quest)]


def relink(dat: DatFile, new_of: dict[int, int]) -> None:
    """After copying a line: every number inside the copies that means a quest of the line becomes the new one."""
    for new in new_of.values():
        for key, cols in (("LINK", range(2, 7)), ("VNUM", (5, 6))):       # VNUM 5 = first of the line, 6 = needed
            n = len(dat.record(new).get(key) or [])
            for c in cols:
                if c - 2 >= n:
                    continue
                try:
                    v = int(dat.get(new, key, c))
                except ValueError:
                    continue
                if v in new_of and not (key == "VNUM" and v == 1):        # 1 there = "no line", not quest 1
                    dat.set(new, key, c, new_of[v])


def level_cover(levels: dict[int, tuple[int, int]], top: int = 99) -> list[tuple[int, int, int]]:
    """(level, quests that start there, quests one can take at that level); levels: quest -> (from, to)."""
    out = []
    for lv in range(1, top + 1):
        starts = sum(1 for a, _ in levels.values() if abs(a) == lv)
        out.append((lv, starts, sum(1 for a, b in levels.values() if abs(a) <= lv <= b)))
    return out


# ---------------------------------------------------------------- dialogs
CLOSE = 100                                          # n_talk 100 closes the window (854 buttons of the game do)


def check_dialog(rows: list[str], text) -> list[tuple[int, str, str]]:
    """(page, problem, detail) of one dialog; text(key) -> what the player reads."""
    pages, edges = npctalk.graph(rows)
    out = []
    for pg, key, act, target in edges:
        if act == "n_talk" and target not in pages and target != CLOSE:
            out.append((pg, "a button opens a page that does not exist", str(target)))
        if key and not text(key).strip():
            out.append((pg, "a button has no text", key))
        if not act:
            out.append((pg, "a button does nothing", text(key).strip()[:60]))
    opened = {t for _, _, act, t in edges if act == "n_talk"}
    first = min(pages) if pages else 0
    for pg, p in pages.items():
        for k in p["texts"]:
            if not text(k).strip():
                out.append((pg, "a line has no text", k))
        if not p["texts"] and not p["tags"] and not any(e[0] == pg for e in edges):
            out.append((pg, "an empty page", ""))
        if pg != first and pg not in opened and any(e[2] == "n_talk" for e in edges):
            out.append((pg, "no button opens this page", ""))
    if not pages:
        out.append((0, "the dialog has no page", ""))
    return out


def parse_dialog(text: str) -> dict:
    """A dialog written as simple text:

        Title of the window
        [0]
        Hello, traveller!
        > Who are you? = 1
        > Show me your goods = shop 3
        > Bye = end
        [1]
        ...
    Returns {"title", "pages": {number: {"texts": [...], "buttons": [(text, action)]}}}."""
    out: dict = {"title": "", "pages": {}}
    cur = None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            try:
                cur = int(line[1:-1])
            except ValueError:
                raise ValueError(f"line {n}: write the page number in brackets, for example [1]") from None
            if cur in out["pages"]:
                raise ValueError(f"line {n}: page {cur} is there twice")
            if cur == CLOSE or cur < 0:
                raise ValueError(f"line {n}: use a page number from 0 to 99")
            out["pages"][cur] = {"texts": [], "buttons": []}
        elif cur is None:
            if out["title"]:
                raise ValueError(f"line {n}: start the first page with [0]")
            out["title"] = line
        elif line.startswith(">"):
            left, eq, right = line[1:].rpartition("=")
            words = right.split()
            if not eq or not left.strip() or not words:
                raise ValueError(f"line {n}: write a button as  > text = page")
            what = words[0].lower()
            nums = [w for w in words[1:]]
            if any(not w.lstrip("-").isdigit() for w in nums):
                raise ValueError(f"line {n}: write a button as  > text = page")
            if what == "end":
                action = f". n_talk {CLOSE} 0"
            elif what in ("shop", "run") and nums:
                action = f". {'shopping' if what == 'shop' else 'n_run'} {nums[0]} {nums[1] if len(nums) > 1 else 0}"
            elif what.isdigit():
                action = f". n_talk {int(what)} 0"
            else:
                raise ValueError(f"line {n}: write a button as  > text = page")
            out["pages"][cur]["buttons"].append((left.strip(), action))
        else:
            out["pages"][cur]["texts"].append(line)
    if not out["pages"]:
        raise ValueError("the dialog has no page - start one with [0]")
    if 0 not in out["pages"]:
        raise ValueError("the first page must be [0]")
    for pg, p in out["pages"].items():
        if not p["texts"] and not p["buttons"]:
            raise ValueError(f"page {pg} is empty")
        for label, action in p["buttons"]:
            w = action.split()
            if w[1] == "n_talk" and int(w[2]) not in out["pages"] and int(w[2]) != CLOSE:
                raise ValueError(f"the button “{label}” opens page {w[2]}, which is not there")
    return out


def dialog_lines(number: int, d: dict, new_key) -> list[str]:
    """Lines for npctalk.dat; new_key(text) stores a text and returns its key."""
    out = [f"% {number}", f"t {new_key(d['title'] or 'NPC')}"]
    for pg in sorted(d["pages"]):
        p = d["pages"][pg]
        out.append(f"s {pg}")
        out += ([f"c {new_key(t)}" for t in p["texts"]] or ["c <list>"]) + ["c <end>"]
        out += [f"b {new_key(label)}  {action}" for label, action in p["buttons"]]
    return out


def dialog_text(rows: list[str], title: str, text) -> str:
    """An existing dialog as simple text, to start a new one from (pictures and sounds are left out)."""
    out, cur = [title or "NPC"], None
    for raw in rows:
        p = npctalk.parse(raw)
        if p["kind"] == "page":
            cur = p["rest"].split()[0] if p["rest"] else "0"
            out += ["", f"[{cur}]"]
        elif cur is None or not p["key"]:
            continue
        elif p["kind"] == "text":
            out += [x for x in text(p["key"]).replace("[n]", "\n").splitlines() if x.strip()]
        elif p["kind"] == "button":
            w = p["rest"].lstrip(". ").split()
            if len(w) < 2:
                continue
            arg = w[1].split("&")[0]
            act = {"n_talk": "end" if arg == str(CLOSE) else arg, "shopping": f"shop {arg}",
                   "n_run": f"run {' '.join(x for x in w[1:3] if x.lstrip('-').isdigit())}"}.get(w[0])
            if act:
                out.append(f"> {text(p['key']).replace('[n]', ' ').strip()} = {act}")
    return "\n".join(out) + "\n"
