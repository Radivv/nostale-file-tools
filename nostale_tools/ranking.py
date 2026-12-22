"""A ranking page for the players of a NosCore server, made by the database itself: psql runs one SELECT and what comes out is the finished page.
Written from scratch; table and column names follow NosCore."""
from __future__ import annotations

import json
import os

PAGE = """<!doctype html><html lang="LANG"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title></title>
<style>:root{color-scheme:dark}*{box-sizing:border-box}body{margin:0;background:#14161b;color:#e8e6e1;font:16px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:860px;margin:auto;padding:28px 18px 60px}h1{margin:0;font-size:30px;color:#e0ac48}p{margin:2px 0 20px;color:#99a0ac}nav{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}
button{background:#22262f;color:#e8e6e1;border:0;border-radius:8px;padding:9px 15px;font:inherit;cursor:pointer}button[aria-selected=true]{background:#e0ac48;color:#14161b;font-weight:600}
.box{overflow-x:auto;background:#1b1e25;border-radius:12px}table{width:100%;border-collapse:collapse}th,td{padding:9px 14px;text-align:left;white-space:nowrap}th{color:#99a0ac;font-weight:500;font-size:14px}
tr+tr td{border-top:1px solid #262a33}td:first-child{width:52px;color:#99a0ac}td.n{text-align:right;font-variant-numeric:tabular-nums}th.n{text-align:right}tr:nth-child(-n+3) td:first-child{color:#e0ac48;font-weight:700}
.empty{padding:26px;color:#99a0ac}</style><main><h1></h1><p></p><nav role="tablist"></nav><div class="box"></div></main>
<script type="application/json" id="d">DATA</script><script>
const W=WORDS,D=JSON.parse(document.getElementById('d').textContent),el=(t,p,x,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;p.append(e);return e};
document.title=W.title;document.querySelector('h1').textContent=W.title;document.querySelector('p').textContent=W.made+' '+D.made;
const N=v=>typeof v==='number'?v.toLocaleString():v,T={players:[W.name,W.cls,W.level,W.hero,W.job,W.rep],families:[W.name,W.level,W.members,W.xp],arena:[W.name,W.level,W.kills,W.deaths,W.wins],places:[W.map,W.here]};
const nav=document.querySelector('nav'),box=document.querySelector('.box'),tabs={};
function show(k){for(const t in tabs)tabs[t].setAttribute('aria-selected',t===k);box.textContent='';const rows=D[k]||[];if(!rows.length){el('div',box,W.empty,'empty');return}
const t=el('table',box),h=el('tr',el('thead',t));el('th',h,'');T[k].forEach((x,i)=>el('th',h,x,typeof rows[0][i]==='number'&&!(k==='players'&&i===1)?'n':''));const b=el('tbody',t);
rows.forEach((r,i)=>{const l=el('tr',b);el('td',l,i+1);r.forEach((v,j)=>{if(k==='players'&&j===1)v=W.classes[v]??v;el('td',l,N(v),typeof v==='number'?'n':'')})})}
for(const k in T)if(D[k]){tabs[k]=el('button',nav,W[k]);tabs[k].setAttribute('role','tab');tabs[k].onclick=()=>show(k)}show('players');
</script></html>"""

WORDS = {"title": "Ranking", "made": "As of", "players": "Players", "families": "Families", "arena": "Frontier and arena", "places": "Where players are", "name": "Name", "cls": "Class", "level": "Level",
         "hero": "Hero level", "job": "Job level", "rep": "Reputation", "members": "Members", "xp": "Experience", "kills": "Kills", "deaths": "Deaths", "wins": "Arena wins", "map": "Map",
         "here": "Players (when last saved)", "empty": "Nobody yet."}
CLASSES = ("Adventurer", "Swordsman", "Archer", "Mage", "Martial artist")


def _dollar(text: str) -> str:
    tag = "rg"
    while f"${tag}$" in text:
        tag += "x"
    return f"${tag}${text}${tag}$"


def to_sql(title: str, say=lambda t: t, lang: str = "en", maps: dict | None = None, places: bool = True, top: int = 100) -> str:
    """One SELECT that gives the whole page. Accounts with more rights than a player are left out."""
    words = {k: say(v) for k, v in WORDS.items()} | {"title": title, "classes": [say(c) for c in CLASSES]}
    page = PAGE.replace("LANG", lang, 1).replace("WORDS", json.dumps(words, ensure_ascii=False).replace("<", "\\u003c"), 1)
    a, b = page.split("DATA", 1)
    top = max(1, min(1000, int(top)))
    names = ",".join("({},{})".format(int(k), _dollar(v)) for k, v in sorted((maps or {}).items(), key=lambda x: int(x[0])) if v) or "(-1,'')"
    who = '"Character" c JOIN "Account" a ON a."AccountId" = c."AccountId" WHERE c."State" = 1 AND a."Authority" = 0'

    def rows(fields: str, rest: str, order: str) -> str:
        return f"(SELECT coalesce(json_agg(x.j), '[]'::json) FROM (SELECT json_build_array({fields}) AS j FROM {rest} ORDER BY {order} LIMIT {top}) x)"
    parts = {"players": rows('c."Name", c."Class", c."Level", c."HeroLevel", c."JobLevel", c."Reput"', who, 'c."HeroLevel" DESC, c."Level" DESC, c."LevelXp" DESC, c."Name"'),
             "families": rows('f."Name", f."FamilyLevel", (SELECT count(*) FROM "FamilyCharacter" m WHERE m."FamilyId" = f."FamilyId"), f."FamilyExperience"', '"Family" f',
                              'f."FamilyLevel" DESC, f."FamilyExperience" DESC, f."Name"'),
             "arena": rows('c."Name", c."Level", c."Act4Kill", c."Act4Dead", c."TalentWin"', who + ' AND (c."Act4Kill" > 0 OR c."TalentWin" > 0)', 'c."Act4Kill" DESC, c."TalentWin" DESC, c."Name"')}
    if places:
        named = who.replace(' WHERE', ' LEFT JOIN n ON n.id = c."MapId" WHERE')
        parts["places"] = ("(SELECT coalesce(json_agg(x.j), '[]'::json) FROM (SELECT json_build_array(coalesce(max(n.name), '#' || c.\"MapId\"), count(*)) AS j "
                           f'FROM {named} GROUP BY c."MapId" ORDER BY count(*) DESC, c."MapId" LIMIT {top}) x)')
    data = ",\n ".join(f"'{k}', {v}" for k, v in parts.items())
    return ("-- Made by NosTale File Tools. Reads only.\nSET client_encoding = 'UTF8';\n"
            f"WITH n(id, name) AS (VALUES {names})\nSELECT {_dollar(a)} || replace(json_build_object('made', to_char(now(), 'YYYY-MM-DD HH24:MI'),\n {data})::text, '<', '\\u003c') || {_dollar(b)};\n")


def command(psql: str, minutes: int = 5) -> str:
    """The .cmd that writes the page again and again."""
    return ('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\nif not defined DB_PASSWORD set /p "DB_PASSWORD=Password of your PostgreSQL (Enter = password): "\r\n'
            'if not defined DB_PASSWORD set "DB_PASSWORD=password"\r\nset "PGPASSWORD=%DB_PASSWORD%"\r\nset "PGCLIENTENCODING=UTF8"\r\n:again\r\n'
            f'"{psql}" -h localhost -U postgres -d noscore -v ON_ERROR_STOP=1 -q -A -t -f "ranking.sql" -o "ranking.tmp"\r\n'
            'if errorlevel 1 (echo The page was not written. & pause & exit /b 1)\r\nmove /y "ranking.tmp" "ranking.html" >nul\r\n'
            f'echo %time%  ranking.html is fresh. Close this window to stop.\r\ntimeout /t {max(1, int(minutes)) * 60} /nobreak >nul\r\ngoto again\r\n')


def write(folder: str, sql: str, cmd: str) -> list[str]:
    os.makedirs(folder, exist_ok=True)
    out = []
    for name, text in (("ranking.sql", sql), ("ranking.cmd", cmd)):
        out.append(os.path.join(folder, name))
        with open(out[-1], "w", encoding="utf-8", newline="") as f:
            f.write(text)
    return out
