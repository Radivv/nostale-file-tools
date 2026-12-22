"""A small website with the items, monsters and drops of YOUR server, made from your client files.

It writes plain files (index.html, data.js, icons/) you can upload to any web host. The page has no server
part and loads nothing from other sites. The data and icons on it come from the game client - whether you
may publish them is for you to decide; this project ships none of them. Written from scratch.
"""
from __future__ import annotations

import html
import json
import os

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { --bg:#0e1014; --panel:#181b22; --panel2:#20242d; --line:#2e3440; --text:#e8eaee; --dim:#9aa1ad;
          --gold:#d6aa4c; --blue:#7cc4ff; --red:#ff8b7b; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--text); font:15px/1.5 "Segoe UI",system-ui,sans-serif; }
  header { padding:18px 20px 12px; border-bottom:1px solid var(--line); display:flex; gap:16px; align-items:center; flex-wrap:wrap; }
  h1 { margin:0; font-size:22px; text-wrap:balance; } h1 span { color:var(--gold); }
  .tabs { display:flex; gap:6px; }
  .tabs button, .more { background:var(--panel); color:var(--text); border:1px solid var(--line); border-radius:8px;
                 padding:9px 16px; font:inherit; cursor:pointer; min-height:40px; }
  .tabs button[aria-pressed=true] { background:var(--gold); color:#1a1406; border-color:var(--gold); font-weight:600; }
  input[type=search] { flex:1; min-width:200px; background:var(--panel); color:var(--text); border:1px solid var(--line);
          border-radius:8px; padding:10px 12px; font:inherit; }
  button:focus-visible, input:focus-visible, a:focus-visible { outline:2px solid var(--blue); outline-offset:2px; }
  main { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,420px); gap:16px; padding:16px 20px 40px; max-width:1300px; margin:0 auto; }
  @media (max-width:860px) { main { grid-template-columns:1fr; } #detail { order:-1; } }
  .list { background:var(--panel); border:1px solid var(--line); border-radius:12px; overflow:hidden; }
  .row { display:flex; gap:10px; align-items:center; width:100%; text-align:left; background:none; border:0;
         border-bottom:1px solid var(--line); color:var(--text); padding:8px 12px; font:inherit; cursor:pointer; min-height:44px; }
  .row:hover, .row[aria-current=true] { background:var(--panel2); }
  .row img, .row .noicon { width:32px; height:32px; flex:none; image-rendering:pixelated; }
  .row .name { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .row .meta { color:var(--dim); font-variant-numeric:tabular-nums; white-space:nowrap; }
  .count { color:var(--dim); padding:8px 12px; font-size:13px; }
  #detail { background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:18px; align-self:start; position:sticky; top:12px; }
  #detail h2 { margin:0 0 2px; font-size:20px; color:var(--gold); text-wrap:balance; }
  #detail .sub { color:var(--dim); margin-bottom:10px; }
  #detail p { color:var(--dim); white-space:pre-line; }
  table { width:100%; border-collapse:collapse; margin-top:8px; }
  td { padding:5px 0; border-bottom:1px solid var(--line); vertical-align:top; }
  td:last-child { text-align:right; font-variant-numeric:tabular-nums; }
  h3 { font-size:14px; color:var(--dim); margin:16px 0 4px; text-transform:uppercase; letter-spacing:.04em; }
  a.ref { color:var(--blue); text-decoration:none; } a.ref:hover { text-decoration:underline; }
  footer { color:#5f6672; font-size:12px; padding:0 20px 30px; max-width:1300px; margin:0 auto; }
a{color:#7cc4ff}.mapbox{position:relative;width:256px;height:256px;margin:12px 0}.mapbox img{display:block;border-radius:4px}
.dot{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;border:2px solid #000a;background:#7cc4ff}.dot.shop{background:#d6aa4c}
</style>
</head>
<body>
<header>
  <h1><span>__TITLE__</span> - database</h1>
  <div class="tabs" role="group" aria-label="What to show">
    <button id="t-items" aria-pressed="true">Items</button><button id="t-monsters" aria-pressed="false">Monsters</button><button id="t-maps" aria-pressed="false" hidden>Maps and shops</button>
  </div>
  <input type="search" id="q" placeholder="Search by name or number" aria-label="Search">
</header>
<main>
  <div><div class="list" id="list"></div><div class="count" id="count"></div><button class="more" id="more" hidden>Show more</button></div>
  <aside id="detail" aria-live="polite"><div class="sub">Pick a row to see its details.</div></aside>
</main>
<footer>__FOOT__</footer>
<script src="data.js"></script>
<script>
const items = DATA.items, monsters = DATA.monsters, hasIcons = DATA.icons;
const itemBy = new Map(items.map(i => [i.id, i])), monBy = new Map(monsters.map(m => [m.id, m]));
const droppedBy = new Map();
for (const m of monsters) for (const d of (m.drops || [])) {
  if (!droppedBy.has(d[0])) droppedBy.set(d[0], []);
  droppedBy.get(d[0]).push([m.id, d[1], d[2]]);
}
const maps = DATA.maps || [], mapBy = new Map(maps.map(m => [m.id, m])), soldAt = new Map(), livesOn = new Map();
for (const m of maps) {
  for (const n of m.npcs) for (const g of n.goods) { if (!soldAt.has(g)) soldAt.set(g, []); soldAt.get(g).push([m.id, n]); }
  for (const x of m.monsters) { if (!livesOn.has(x[0])) livesOn.set(x[0], []); livesOn.get(x[0]).push([m.id, x[1]]); }
}
let tab = "items", shown = 200;
const $ = id => document.getElementById(id);
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function icon(i) {
  if (!hasIcons || i.icon == null || i.icon < 0) return el("span", "noicon");
  const im = new Image(); im.src = "icons/" + i.icon + ".png"; im.alt = ""; im.loading = "lazy"; im.width = 32; im.height = 32; return im;
}
function fmt(n) { return typeof n === "number" ? n.toLocaleString("en") : n; }
function render() {
  const q = $("q").value.trim().toLowerCase(), src = tab === "items" ? items : tab === "maps" ? maps : monsters;
  const rows = q ? src.filter(r => r.name.toLowerCase().includes(q) || String(r.id) === q) : src;
  const list = $("list"); list.textContent = "";
  for (const r of rows.slice(0, shown)) {
    const b = el("button", "row");
    if (tab === "items") b.appendChild(icon(r));
    b.appendChild(el("span", "name", r.name || "#" + r.id));
    b.appendChild(el("span", "meta", tab === "items" ? (r.price ? fmt(r.price) + " g" : "") : tab === "maps" ? (r.npcs.some(n => n.goods.length) ? "shops" : "") : "lv " + r.level));
    b.onclick = () => { location.hash = (tab === "items" ? "item/" : tab === "maps" ? "map/" : "monster/") + r.id; };
    list.appendChild(b);
  }
  $("count").textContent = rows.length.toLocaleString("en") + " " + tab;
  $("more").hidden = rows.length <= shown;
}
function ref(kind, id, label) { const a = el("a", "ref", label); a.href = "#" + kind + "/" + id; return a; }
function table(obj) {
  const t = el("table");
  for (const [k, v] of Object.entries(obj || {})) { const tr = el("tr"); tr.appendChild(el("td", null, k)); tr.appendChild(el("td", null, fmt(v))); t.appendChild(tr); }
  return t;
}
function detail() {
  const m = location.hash.match(/^#(item|monster|map)\\/(-?\\d+)$/), d = $("detail");
  if (!m) return;
  const kind = m[1], r = (kind === "item" ? itemBy : kind === "map" ? mapBy : monBy).get(+m[2]);
  if (!r) return;
  d.textContent = "";
  if (kind === "map") { mapDetail(d, r); return; }
  if (kind === "item") d.appendChild(icon(r));
  d.appendChild(el("h2", null, r.name || "#" + r.id));
  d.appendChild(el("div", "sub", (kind === "item" ? "Item" : "Monster") + " #" + r.id + (kind === "monster" ? " · level " + r.level : "")));
  if (r.desc) d.appendChild(el("p", null, r.desc));
  d.appendChild(table(r.stats));
  const list = kind === "item" ? (droppedBy.get(r.id) || []) : (r.drops || []);
  if (list.length) {
    d.appendChild(el("h3", null, kind === "item" ? "Dropped by" : "Drops"));
    const t = el("table");
    for (const [id, chance, amount] of [...list].sort((a, b) => b[1] - a[1])) {
      const other = (kind === "item" ? monBy : itemBy).get(id), tr = el("tr"), td = el("td");
      td.appendChild(ref(kind === "item" ? "monster" : "item", id, other ? (other.name || "#" + id) : "#" + id));
      tr.appendChild(td); tr.appendChild(el("td", null, chance + "%" + (amount > 1 ? " ×" + amount : ""))); t.appendChild(tr);
    }
    d.appendChild(t);
  }
  const places = kind === "item" ? (soldAt.get(r.id) || []).map(([id, n]) => [id, n.name + " (" + n.x + ", " + n.y + ")"])
                                 : (livesOn.get(r.id) || []).map(([id, n]) => [id, "×" + n]);
  if (places.length) links(d, kind === "item" ? "Sold by" : "Lives on", places.map(([id, t]) => ["map", id, mapBy.get(id).name, t]));
}
function links(d, title, rows) {
  if (!rows.length) return;
  d.appendChild(el("h3", null, title));
  const t = el("table");
  for (const [kind, id, label, more] of rows) {
    const tr = el("tr"), td = el("td");
    td.appendChild(ref(kind, id, label || "#" + id)); tr.appendChild(td); tr.appendChild(el("td", null, more || "")); t.appendChild(tr);
  }
  d.appendChild(t);
}
function mapDetail(d, r) {
  d.appendChild(el("h2", null, r.name || "Map " + r.id));
  d.appendChild(el("div", "sub", "Map #" + r.id));
  if (r.pic) {
    const box = el("div", "mapbox"), im = new Image(); im.src = "maps/" + r.id + ".png"; im.alt = ""; im.width = im.height = 256; box.appendChild(im);
    const dot = (x, y, cls, text) => { if (!r.size) return; const s = el("span", "dot " + cls); s.title = text; s.style.left = 100 * x / r.size[0] + "%"; s.style.top = 100 * y / r.size[1] + "%"; box.appendChild(s); };
    for (const x of r.to) dot(x[1], x[2], "way", (mapBy.get(x[0]) || {}).name || "Map " + x[0]);
    for (const n of r.npcs) if (n.goods.length) dot(n.x, n.y, "shop", n.name);
    d.appendChild(box);
    if (DATA.world) { const a = el("a", null, "The whole world on one sheet"); a.href = "world.svg"; a.target = "_blank"; const p = el("p"); p.appendChild(a); d.appendChild(p); }
  }
  links(d, "Leads to", r.to.map(x => ["map", x[0], (mapBy.get(x[0]) || {}).name, x[1] + ", " + x[2]]));
  links(d, "Monsters", r.monsters.map(x => ["monster", x[0], (monBy.get(x[0]) || {}).name, "×" + x[1]]));
  for (const n of r.npcs) {
    if (!n.goods.length) continue;
    links(d, "Shop: " + n.name + " (" + n.x + ", " + n.y + ")", n.goods.map(g => ["item", g, (itemBy.get(g) || {}).name,
      itemBy.get(g) && itemBy.get(g).price ? fmt(itemBy.get(g).price) + " g" : ""]));
  }
}
function setTab(t) {
  tab = t; shown = 200;
  for (const k of ["items", "monsters", "maps"]) $("t-" + k).setAttribute("aria-pressed", t === k);
  render();
}
for (const k of ["items", "monsters", "maps"]) $("t-" + k).onclick = () => setTab(k);
$("t-maps").hidden = !maps.length;
$("q").oninput = () => { shown = 200; render(); };
$("more").onclick = () => { shown += 400; render(); };
const followHash = () => { const m = location.hash.match(/^#(item|monster|map)/); if (m && m[1] + "s" !== tab) setTab(m[1] + "s"); detail(); };
addEventListener("hashchange", followHash);
render(); followHash();
</script>
</body>
</html>
"""

ITEM_STATS = [("level", "Level"), ("price", "Price"), ("damage_min", "Damage min"), ("damage_max", "Damage max"),
              ("hit_rate", "Hit rate"), ("critical_luck", "Critical chance %"), ("critical_rate", "Critical damage %"),
              ("close_defence", "Melee defence"), ("distance_defence", "Ranged defence"),
              ("magic_defence", "Magic defence"), ("dodge", "Dodge"), ("fire_resistance", "Fire resistance"),
              ("water_resistance", "Water resistance"), ("light_resistance", "Light resistance"),
              ("dark_resistance", "Dark resistance")]
MON_STATS = [("hp", "HP"), ("mp", "MP"), ("xp", "XP"), ("job_xp", "Job XP"), ("damage_min", "Damage min"),
             ("damage_max", "Damage max"), ("close_defence", "Melee defence"), ("distance_defence", "Ranged defence"),
             ("magic_defence", "Magic defence"), ("respawn_seconds", "Respawn (s)")]


def _stats(d: dict, spec) -> dict:
    out = {}
    for key, label in spec:
        v = d.get(key)
        if isinstance(v, (int, float)) and v and v > 0:
            out[label] = int(v) if float(v).is_integer() else v
    return out


def places(world: dict, map_name, npc_name) -> list[dict]:
    """The maps of a server world for the page: where they lead, which monsters live there and what the shops sell."""
    out: dict[int, dict] = {}

    def at(m):
        return out.setdefault(int(m), {"id": int(m), "name": str(map_name(int(m)) or f"Map {m}"), "to": [], "monsters": {}, "npcs": []})
    for p in world.get("portals", []):
        if p["to_map"] != p["map"]:
            at(p["map"])["to"].append([p["to_map"], p["x"], p["y"]])
            at(p["to_map"])
    for m in world.get("monsters", []):
        d = at(m["map"])["monsters"]
        d[m["vnum"]] = d.get(m["vnum"], 0) + 1
    for n in world.get("npcs", []):
        at(n["map"])["npcs"].append({"name": npc_name(n["vnum"]) or f"NPC {n['vnum']}", "x": n["x"], "y": n["y"],
                                     "goods": list((n.get("shop") or {}).get("items", []))})
    for m in out.values():
        m["monsters"] = sorted(([v, c] for v, c in m["monsters"].items()), key=lambda x: -x[1])
    return sorted(out.values(), key=lambda m: m["id"])


def collect(gd: dict) -> dict:
    """Page data from the program's database (gd = {"items": {vnum: {...}}, "monsters": {...}})."""
    items, monsters = [], []
    for v, d in gd.get("items", {}).items():
        if not (d.get("name") or "").strip():
            continue
        items.append({"id": int(v), "name": d["name"], "desc": d.get("description", ""), "price": d.get("price", 0),
                      "icon": d.get("icon", -1), "stats": _stats(d, ITEM_STATS)})
    for v, d in gd.get("monsters", {}).items():
        if not (d.get("name") or "").strip():
            continue
        drops = [[int(x["item"]), x.get("chance_percent", x.get("chance", 0)), x.get("amount", 1)]
                 for x in d.get("drops", []) if "item" in x and x.get("amount", 1) > 0]
        monsters.append({"id": int(v), "name": d["name"], "level": d.get("level", 0), "stats": _stats(d, MON_STATS),
                         "drops": drops})
    items.sort(key=lambda r: r["id"])
    monsters.sort(key=lambda r: (r["level"], r["id"]))
    return {"items": items, "monsters": monsters}


def build(out_dir: str, title: str, data: dict, icon_png=None, footer: str = "", map_png=None, world_svg: str = "") -> dict:
    """Write the site. icon_png(icon id) and map_png(map id) -> PNG bytes or None (left out when they are None)."""
    os.makedirs(out_dir, exist_ok=True)
    n_icons = 0
    if icon_png:
        os.makedirs(os.path.join(out_dir, "icons"), exist_ok=True)
        for ident in sorted({i["icon"] for i in data["items"] if i.get("icon", -1) >= 0}):
            png = icon_png(ident)
            if png:
                with open(os.path.join(out_dir, "icons", f"{ident}.png"), "wb") as f:
                    f.write(png)
                n_icons += 1
    for m in data.get("maps", []):
        png = map_png(m["id"]) if map_png else None
        if png:
            os.makedirs(os.path.join(out_dir, "maps"), exist_ok=True)
            with open(os.path.join(out_dir, "maps", f"{int(m['id'])}.png"), "wb") as f:
                f.write(png)
            m["pic"] = 1
    if world_svg:
        with open(os.path.join(out_dir, "world.svg"), "w", encoding="utf-8") as f:
            f.write(world_svg)
    payload = dict(data, icons=bool(n_icons), world=bool(world_svg))
    with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as f:
        f.write("const DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
    page = PAGE.replace("__TITLE__", html.escape(title)).replace(
        "__FOOT__", html.escape(footer or "Made with NosTale File Tools from this server's client files."))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return {"items": len(data["items"]), "monsters": len(data["monsters"]), "icons": n_icons}
