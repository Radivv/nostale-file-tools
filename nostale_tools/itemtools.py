"""Road map, stages 4 and 5: items and monsters - upgrade preview, series for many levels, costume durations,
an item card, fights, whole-map balance, where to farm.  Pure functions, no window.

Written from scratch for this project.  The upgrade percentages are the values every open server uses.
"""
from __future__ import annotations

import html
import json
import math

from . import calc, gameedit
from .datedit import DatFile

# extra attack / defence of +0 ... +10 in percent
UPGRADE_BONUS = [0, 10, 15, 22, 32, 43, 54, 65, 90, 120, 200]
POWER = ("damage_min", "damage_max", "close_defence", "distance_defence", "magic_defence")
DURATIONS = ((24, "1 day"), (72, "3 days"), (168, "7 days"), (720, "30 days"), (0, "for ever"))
GROW = POWER + ("hit_rate", "dodge", "price")


def upgrade_rows(it: dict) -> list[dict]:
    """The power values of an item at +0 ... +10."""
    out = []
    for n, pct in enumerate(UPGRADE_BONUS):
        row = {"plus": n, "percent": pct}
        for f in POWER:
            if it.get(f):
                row[f] = int(it[f]) + int(it[f]) * pct // 100
        out.append(row)
    return out


# ---------------------------------------------------------------- one item for many levels
def _like(items: dict, it: dict) -> list[dict]:
    key = lambda i: (i.get("type"), i.get("slot"), tuple(i.get("classes") or ()), bool(i.get("heroic")))
    k = key(it)
    return [i for i in items.values() if key(i) == k and int(i.get("level") or 0) > 0]


def curve(items: list[dict], field: str) -> tuple[float, float] | None:
    """(steepness, base) of value = base * level ** steepness through the items; None without enough of them."""
    pts = [(math.log(int(i["level"])), math.log(float(i[field]))) for i in items if float(i.get(field) or 0) > 0]
    if len({x for x, _ in pts}) < 3:
        return None
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    var = sum((x - mx) ** 2 for x, _ in pts)
    k = sum((x - mx) * (y - my) for x, y in pts) / var
    return max(0.0, k), math.exp(my - k * mx)


def for_level(items: dict, it: dict, level: int) -> dict:
    """Values for a copy of `it` at another level: they grow like the other items of the same slot and class."""
    old = max(1, int(it.get("level") or 1))
    peers = _like(items, it)
    out = {"level": int(level)}
    for f in GROW:
        if not it.get(f):
            continue
        c = curve(peers, f)
        k = c[0] if c else 1.0
        out[f] = max(1, int(round(float(it[f]) * (level / old) ** k)))
    if out.get("damage_min", 0) > out.get("damage_max", 1 << 30):
        out["damage_min"] = out["damage_max"]
    if out.get("price", 0) >= 1000:
        r = 10 ** (len(str(out["price"])) - 3)
        out["price"] = round(out["price"] / r) * r
    return out


def levels(first: int, last: int, count: int) -> list[int]:
    """count levels spread evenly from first to last, without doubles."""
    if count <= 1:
        return [first]
    return sorted({int(round(first + (last - first) * i / (count - 1))) for i in range(count)})


def copy_values(dat: DatFile, source: int, targets: list[int], ids: list[str]) -> dict[int, list[str]]:
    """Copy the given fields of one item to others that have them too. Returns {item: changed fields}."""
    _, have = gameedit.values("item", dat, source)
    out = {}
    for t in targets:
        if str(t) not in dat.index or int(t) == int(source):
            continue
        fields, old = gameedit.values("item", dat, t)
        new = {f: have[f] for f in ids if f in have and f in old and have[f] != old[f]}
        if new:
            changed = gameedit.apply(dat, t, fields, old, new, gameedit.KINDS["item"]["fn"])
            if changed:
                out[int(t)] = changed
    return out


def gaps(items: dict, name, desc, icon_ids: set | None = None) -> list[tuple]:
    """(number, name, no name?, no description?, no icon?, no price?) of every item that lacks something."""
    out = []
    for v, it in items.items():
        nm, ds = (name(v) or "").strip(), (desc(v) or "").strip()
        icon = int(it.get("icon") or 0)
        row = (not nm, not ds, icon <= 0 or (icon_ids is not None and icon not in icon_ids),
               bool(it.get("soldable")) and int(it.get("price") or 0) <= 0)
        if any(row):
            out.append((int(v), nm) + row)
    return sorted(out)


# ---------------------------------------------------------------- item card
CARD = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title><style>
body{{background:#0f1115;color:#e8eaee;font:15px system-ui,sans-serif;text-align:center;padding:32px}}
canvas{{display:block;margin:0 auto 20px;max-width:100%}}
button{{background:#d6aa4c;border:0;padding:12px 22px;font:600 15px system-ui,sans-serif;cursor:pointer}}</style></head>
<body><canvas id="c"></canvas><button id="b">{save}</button><script>
const D={data};
const c=document.getElementById('c'),x=c.getContext('2d'),W=520,P=28,S=2;
function wrap(t,f,w){{x.font=f;const out=[];for(const part of t.split('\\n')){{let l='';for(const word of part.split(' ')){{
const n=l?l+' '+word:word;if(x.measureText(n).width>w&&l){{out.push(l);l=word}}else l=n}}out.push(l)}}return out}}
function draw(img){{
const body='15px system-ui,sans-serif',head='600 24px system-ui,sans-serif';
const names=wrap(D.name,head,W-2*P-84),text=D.text?wrap(D.text,body,W-2*P):[];
const top=Math.max(92,34+names.length*30+26),H=top+20+D.rows.length*27+(text.length?20+text.length*22:0)+46;
c.width=W*S;c.height=H*S;c.style.width=W+'px';x.scale(S,S);
x.fillStyle='#171a21';x.fillRect(0,0,W,H);x.strokeStyle='#d6aa4c';x.lineWidth=2;x.strokeRect(1,1,W-2,H-2);
x.fillStyle='#0f1115';x.fillRect(P,P,64,64);
if(img){{x.imageSmoothingEnabled=false;const k=Math.min(64/img.width,64/img.height);
x.drawImage(img,P+(64-img.width*k)/2,P+(64-img.height*k)/2,img.width*k,img.height*k)}}
x.fillStyle='#d6aa4c';x.font=head;names.forEach((l,i)=>x.fillText(l,P+84,P+22+i*30));
x.fillStyle='#9aa1ad';x.font=body;x.fillText(D.sub,P+84,P+22+names.length*30-4);
let y=top+20;for(const [k,v] of D.rows){{x.textAlign='left';x.fillStyle='#9aa1ad';x.font=body;x.fillText(k,P,y);
x.textAlign='right';x.fillStyle='#e8eaee';x.font='600 15px system-ui,sans-serif';x.fillText(v,W-P,y);y+=27}}
x.textAlign='left';if(text.length){{y+=12;x.fillStyle='#c9cdd6';x.font=body;for(const l of text){{x.fillText(l,P,y);y+=22}}}}
x.fillStyle='#6d7480';x.font='12px system-ui,sans-serif';x.fillText(D.foot,P,H-16)}}
if(D.icon){{const i=new Image();i.onload=()=>draw(i);i.onerror=()=>draw(null);i.src=D.icon}}else draw(null);
document.getElementById('b').onclick=()=>{{const a=document.createElement('a');a.download=D.file;
a.href=c.toDataURL('image/png');a.click()}};
</script></body></html>"""


def card_page(name: str, sub: str, rows: list[tuple[str, str]], text: str = "", icon: str = "", foot: str = "",
              file: str = "item.png", save: str = "Save as PNG") -> str:
    """A page that draws the item as a picture and saves it as a PNG (nothing is sent anywhere)."""
    data = json.dumps({"name": name, "sub": sub, "rows": [[str(a), str(b)] for a, b in rows], "text": text,
                       "icon": icon, "foot": foot, "file": file}, ensure_ascii=False).replace("<", "\\u003c")
    return CARD.format(title=html.escape(name), data=data, save=html.escape(save))


# ---------------------------------------------------------------- fights and balance
def fight(cls: int, level: int, weapon: dict, armour: dict, monster: dict, per_second: float = 1.0,
          hp: int = 0) -> dict:
    """How long one fight takes and what it costs. The same simple model as calc.estimate, both ways."""
    a = calc.estimate(cls, level, weapon.get("damage_min", 0) or 0, weapon.get("damage_max", 0) or 0, monster)
    seconds = a["hits"] / max(0.05, per_second)
    kind = {"Melee": "close_defence", "Ranged": "distance_defence", "Magic": "magic_defence"}.get(
        monster.get("attack_type"), "close_defence")
    guard = int(armour.get(kind) or 0)
    lo = max(1, int(monster.get("damage_min") or 0) - guard)
    hi = max(1, int(monster.get("damage_max") or 0) - guard)
    pause = float(monster.get("attack_cooldown_seconds") or 0) or 1.0
    got = int(seconds / pause)
    lost = round(got * (lo + hi) / 2)
    return {"hits": a["hits"], "hit_min": a["hit_min"], "hit_max": a["hit_max"], "seconds": seconds,
            "guard": guard, "got_min": lo, "got_max": hi, "got_hits": got, "lost": lost,
            "wins": None if not hp else lost < hp}


def odd_monsters(monsters: dict, medians: dict, factor: float = 3.0) -> list[tuple]:
    """(number, level, strength against the usual monster of that level, HP x, damage x) - 1.0 = usual."""
    out = []
    for v, m in monsters.items():
        lv = int(m.get("level") or 0)
        mid = medians.get(lv)
        if not mid or m.get("boss") or not int(m.get("hp") or 0):
            continue
        if not mid.get("hp") or not mid.get("damage_max") or m.get("race_type") == 8:    # 8 = things, not monsters
            continue
        h, d = float(m.get("hp") or 0) / mid["hp"], float(m.get("damage_max") or 0) / mid["damage_max"]
        if h < 0.02 or d <= 0:                              # traps, totems and other helpers
            continue
        s = math.sqrt(h * d)
        if s >= factor or s <= 1 / factor:
            out.append((int(v), lv, round(s, 2), round(h, 2), round(d, 2)))
    out.sort(key=lambda t: (t[2] < 1, -abs(math.log(max(t[2], 1e-4)))))
    return out


def usual(shown: dict, medians: dict) -> dict:
    """The values of the usual monster of this level."""
    mid = medians.get(int(shown.get("level") or 0), {})
    return {f: int(round(x)) for f, x in mid.items() if f in shown and x}


def boss(shown: dict, hp: float = 10, damage: float = 1.5, defence: float = 1.2, xp: float = 8) -> dict:
    """Values of a boss made from an ordinary monster: each group multiplied."""
    out = {}
    for ids, k in ((("hp",), hp), (("damage_min", "damage_max"), damage),
                   (("close_defence", "distance_defence", "magic_defence"), defence), (("xp", "job_xp"), xp)):
        for f in ids:
            if f in shown:
                out[f] = int(round(float(shown[f]) * k))
    return out


# ---------------------------------------------------------------- places
def spots(world: dict | None) -> dict[int, dict[int, int]]:
    """monster -> {map: how many stand there}"""
    out: dict[int, dict[int, int]] = {}
    for m in (world or {}).get("monsters", []):
        d = out.setdefault(int(m["vnum"]), {})
        d[int(m["map"])] = d.get(int(m["map"]), 0) + 1
    return out


def per_hour(count: int, respawn: float) -> float:
    """The most kills an hour gives when `count` monsters come back after `respawn` seconds."""
    return count * 3600 / max(1.0, float(respawn or 0))


def farm(item: int, monsters: dict, world: dict | None) -> list[dict]:
    """Every monster that drops the item, with the maps it stands on. Best place first."""
    where, out = spots(world), []
    for v, m in monsters.items():
        each = sum(min(100.0, float(d.get("chance_percent") or 0)) / 100 * max(1, int(d.get("amount") or 1))
                   for d in m.get("drops") or [] if int(d["item"]) == int(item))
        if not each:
            continue
        base = {"monster": int(v), "level": int(m.get("level") or 0), "each": each}
        for mp, n in (where.get(int(v)) or {None: 0}).items():
            out.append(dict(base, map=mp, count=n, hour=each * per_hour(n, m.get("respawn_seconds")) if n else 0))
    out.sort(key=lambda r: (-r["hour"], -r["each"], r["level"]))
    return out


def map_yield(monsters: dict, world: dict, price) -> list[dict]:
    """Per map: monsters, levels, and the most XP and drop worth an hour can give (all killed at once)."""
    by: dict[int, dict] = {}
    for v, places in spots(world).items():
        m = monsters.get(str(v))
        if not m:
            continue
        worth = sum(min(100.0, float(d.get("chance_percent") or 0)) / 100 * max(1, int(d.get("amount") or 1))
                    * float(price(int(d["item"])) or 0) for d in m.get("drops") or [])
        for mp, n in places.items():
            r = by.setdefault(mp, {"map": mp, "count": 0, "low": 999, "high": 0, "xp": 0.0, "gold": 0.0})
            k = per_hour(n, m.get("respawn_seconds"))
            lv = int(m.get("level") or 0)
            r["count"] += n
            r["low"], r["high"] = min(r["low"], lv), max(r["high"], lv)
            r["xp"] += k * float(m.get("xp") or 0)
            r["gold"] += k * worth
    return sorted(by.values(), key=lambda r: -r["xp"])


# ---------------------------------------------------------------- one item in all the drops
def item_drop(dat: DatFile, item: int, op: str, amount: float = 0, vnums=None, dry: bool = False) -> list[tuple]:
    """Change the chance of one item at every monster that drops it (op "set", "multiply", "remove"), or give it
    to monsters that do not drop it yet (op "add"; vnums needed). Returns (monster, old %, new %)."""
    out = []
    for v in (vnums if vnums is not None else dat.vnums()):
        if not dat.lines_of(v, "ITEM"):
            continue
        drops = gameedit.get_drops(dat, v)
        has = [d for d in drops if d[0] == item]
        if op == "add":
            if has or len(drops) >= 20:
                continue
            new = drops + [(item, min(100.0, amount), 1)]
            out.append((int(v), 0.0, min(100.0, amount)))
        else:
            if not has:
                continue
            if op == "remove":
                new = [d for d in drops if d[0] != item]
                out.append((int(v), has[0][1], 0.0))
            else:
                f = (lambda c: amount) if op == "set" else (lambda c: c * amount)
                new = [(i, round(min(100.0, max(0.001, f(c))), 3), a) if i == item else (i, c, a)
                       for i, c, a in drops]
                if new == drops:
                    continue
                out.append((int(v), has[0][1], next(c for i, c, _ in new if i == item)))
        if not dry:
            gameedit.set_drops(dat, v, new)
    return out


# ---------------------------------------------------------------- skills of a monster
def monster_skills(dat: DatFile, vnum) -> list[tuple[int, int, int]]:
    """(skill, chance in %, third number of the file) - at most five."""
    out = []
    for g in range(5):
        s, c, t = (gameedit._int(dat.get(vnum, "SKILL", 2 + g * 3 + k)) for k in range(3))
        if s > 0:
            out.append((s, c, t))
    return out


def set_monster_skills(dat: DatFile, vnum, rows: list[tuple[int, int, int]]) -> None:
    rows = [r for r in rows if r[0] > 0]
    if len(rows) > 5:
        raise ValueError("a monster can have at most 5 skills")
    for g in range(5):
        for k, x in enumerate(rows[g] if g < len(rows) else (0, 0, 0)):
            dat.set(vnum, "SKILL", 2 + g * 3 + k, int(x))


def parse_skills(text: str) -> list[tuple[int, int, int]]:
    out = []
    for line in text.replace(";", " ").replace(",", " ").splitlines():
        p = line.split("#")[0].split()
        if not p:
            continue
        if len(p) < 2:
            raise ValueError(f"'{line.strip()}': write the skill number and the chance in %")
        out.append((int(p[0]), int(p[1].rstrip("%")), int(p[2]) if len(p) > 2 else 0))
    if len(out) > 5:
        raise ValueError("a monster can have at most 5 skills")
    return out
