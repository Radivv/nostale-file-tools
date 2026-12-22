"""Strength of all monsters over the levels, a group against a boss, and whether a story can be finished.
Simple models to compare with - the server has the last word. Written from scratch for this project."""
from __future__ import annotations

import math

from . import analysis, calc, gameedit, questtools

FIELDS = ("hp", "damage_min", "damage_max", "xp", "job_xp")
_GUARD = {"Melee": "close_defence", "Ranged": "distance_defence", "Magic": "magic_defence"}


def lines(monsters: dict, fields=FIELDS, wide: int = 3) -> dict[str, dict[int, float]]:
    """{field: {level: value}}: a smooth line through the usual monsters, never falling while the level rises."""
    med = analysis.level_medians(monsters, fields)
    out: dict[str, dict[int, float]] = {}
    for f in fields:
        pts = {lv: row[f] for lv, row in med.items() if row.get(f, 0) > 0}
        line, last = {}, 0.0
        for lv in range(1, max(pts, default=0) + 1):
            near = [(math.log(v), 1 / (1 + abs(k - lv))) for k, v in pts.items() if abs(k - lv) <= wide]
            if near:
                last = max(last, math.exp(sum(a * b for a, b in near) / sum(b for _, b in near)))
            if last:
                line[lv] = last
        out[f] = line
    return out


def usable(m: dict) -> bool:
    """A normal monster: no boss, no thing, no helper with a handful of health."""
    return not m.get("boss") and m.get("race_type") != 8 and int(m.get("level") or 0) > 0 and int(m.get("hp") or 0) > 0


def bossy(m: dict, line: dict, times: float = 15) -> bool:
    """So much health for its level that it must be a boss of a raid, even without the mark of one - or a trap or totem."""
    mid = line.get("hp", {}).get(int(m.get("level") or 0))
    return bool(mid) and not .02 <= int(m.get("hp") or 0) / mid <= times


def smooth(monsters: dict, line: dict, factor: float = 3.0, pull: float = 1.0, low: int = 1, high: int = 255, fields=FIELDS) -> list[tuple]:
    """[(number, field, now, new)] for monsters more than `factor` times above or below the line. pull: 1 = right to the edge of
    what is allowed, 2 = onto the line itself."""
    out = []
    for v, m in monsters.items():
        lv = int(m.get("level") or 0)
        if not usable(m) or not low <= lv <= high or bossy(m, line):
            continue
        for f in fields:
            now, mid = float(m.get(f) or 0), line.get(f, {}).get(lv)
            if not mid or now <= 0:
                continue
            k = now / mid
            if 1 / factor <= k <= factor:
                continue
            edge = factor if k > 1 else 1 / factor
            new = round(mid * edge ** max(0.0, 2 - pull))
            if new != round(now) and new > 0:
                out.append((int(v), f, round(now), new))
    return out


# ---------------------------------------------------------------- a group against a boss
def group(players: list[dict], boss: dict, per_second: float = 1.0) -> dict:
    """players: [{"cls", "level", "weapon": (min, max), "guard": {defence: n}, "count"}]. One of them, the one that stands it best,
    takes the hits. -> {"seconds", "per_second", "hit", "lost_per_second", "holds", "row"}"""
    dps, rows = 0.0, []
    for p in players:
        e = calc.estimate(p["cls"], p["level"], *p["weapon"], boss)
        one = (e["hit_min"] + e["hit_max"]) / 2 * per_second
        dps += one * p["count"]
        guard = int(p.get("guard", {}).get(_GUARD.get(boss.get("attack_type"), "close_defence")) or 0)
        lo, hi = (max(1, int(boss.get(k) or 0) - guard) for k in ("damage_min", "damage_max"))
        pause = float(boss.get("attack_cooldown_seconds") or 0) or 1.0
        lost = (lo + hi) / 2 / pause
        life = calc.hp(p["cls"], p["level"])
        rows.append({"damage": one, "hit": (lo, hi), "lost": lost, "hp": life, "holds": life / lost})
    seconds = int(boss.get("hp") or 0) / dps if dps else math.inf
    best = max(rows, key=lambda r: r["holds"]) if rows else None
    return {"seconds": seconds, "per_second": dps, "rows": rows, "holds": best["holds"] if best else 0,
            "heal": max(0.0, best["lost"] - best["hp"] / seconds) if best and seconds < math.inf else 0.0}


def hp_for(result: dict, minutes: float) -> int:
    """Health a boss needs so that this group fights for so long."""
    hp = result["per_second"] * minutes * 60
    r = 10 ** max(0, len(str(int(hp))) - 3)
    return max(1, round(hp / r) * r)


# ---------------------------------------------------------------- can the story be finished?
def story_problems(quest, monsters: dict, items: set[int], maps: set[int], sources: dict | None = None, world: dict | None = None,
                   quests=None) -> list[tuple[int, str, tuple]]:
    """[(quest, kind of problem, details)] - "monster gone", "item gone", "map gone", "next gone", "loop", "levels", "nowhere", "no source"."""
    here = {int(m["vnum"]) for m in (world or {}).get("monsters", [])}
    people = {int(m["vnum"]) for m in (world or {}).get("npcs", [])}
    out: list[tuple[int, str, tuple]] = []
    have = {int(v) for v in quest.index if v.lstrip("-").isdigit()}
    for q in sorted(quests if quests is not None else have):
        rec = gameedit.quest(quest.record(q))
        for g in questtools.goals(quest, q):
            parts = questtools.goal_parts(rec["quest_type"], g)
            for what, n in parts:
                if n <= 0:
                    continue
                if what in ("monster", "npc") and str(n) not in monsters:
                    out.append((q, "monster gone", (n,)))
                elif what == "item" and n not in items:
                    out.append((q, "item gone", (n,)))
                elif what == "map" and n not in maps:
                    out.append((q, "map gone", (n,)))
                elif world is not None and (what == "monster" and here and n not in here or what == "npc" and people and n not in people):
                    out.append((q, "nowhere", (n,)))
            got = dict(parts)
            if sources is not None and got.get("item", 0) in items and rec["quest_type"] in (questtools.BRING, questtools.DELIVER, 16) and got["item"] not in sources:
                out.append((q, "no source", (got["item"],)))
        for n in questtools.links(quest, q):
            if n not in have:
                out.append((q, "next gone", (n,)))
                continue
            after = gameedit.quest(quest.record(n))
            if after["level_max"] > 0 and rec["level_min"] > after["level_max"]:
                out.append((q, "levels", (n, rec["level_min"], after["level_max"])))
        if q in questtools.links(quest, q):                  # it follows itself: a quest that can be taken again and again
            continue
        seen, at = {q}, q
        while True:                                          # follow the first way until it ends or comes back
            nxt = [n for n in questtools.links(quest, at) if n in have]
            if not nxt:
                break
            at = nxt[0]
            if at == q:
                out.append((q, "loop", ()))
                break
            if at in seen:
                break
            seen.add(at)
    return out
