"""Events of an own server: when they happen, as a list of times, a calendar file for phones and a page for players.
Written from scratch for this project."""
from __future__ import annotations

import datetime as dt
import html
import json

KINDS = {"boss": "Boss appears", "rates": "More XP, gold or drops", "monsters": "Many monsters on a map", "other": "Something else"}
REPEAT = {"once": "Once", "daily": "Every day", "weekly": "Every week on these days"}
DAYS = ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")


def parse(text: str) -> dt.datetime:
    """"2026-12-24 18:30" (also with dots or slashes, day first)."""
    t = " ".join(text.replace("T", " ").split())
    for f in ("%Y-%m-%d %H:%M", "%d.%m.%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(t, f)
        except ValueError:
            pass
    raise ValueError("Write the time like this: 2026-12-24 18:30")


def times(e: dict, start: dt.datetime, end: dt.datetime) -> list[dt.datetime]:
    """Every start of an event in [start, end)."""
    first, last = parse(e["start"]), parse(e["until"]) + dt.timedelta(days=1) if e.get("until") else end
    last = min(last, end)
    how = e.get("repeat", "once")
    if how == "once":
        return [first] if start <= first < end else []
    out, day = [], max(first.date(), (start - dt.timedelta(days=1)).date())
    while dt.datetime.combine(day, first.time()) < last:
        t = dt.datetime.combine(day, first.time())
        if t >= max(first, start) and (how == "daily" or day.weekday() in (e.get("days") or [first.weekday()])):
            out.append(t)
        day += dt.timedelta(days=1)
    return out


def clashes(events: list[dict], start: dt.datetime, end: dt.datetime) -> list[tuple[dt.datetime, dict, dict]]:
    """Two events at the same time on the same map, or two with rates."""
    rows = sorted(((t, i, e) for i, e in enumerate(events) for t in times(e, start, end)), key=lambda r: (r[0], r[1]))
    out, open_ = [], []
    for t, _, e in rows:
        open_ = [(a, x) for a, x in open_ if a + dt.timedelta(minutes=int(x.get("minutes") or 60)) > t]
        for _, x in open_:
            if (e["kind"] == x["kind"] == "rates") or (e.get("map") and e.get("map") == x.get("map")):
                out.append((t, x, e))
        open_.append((t, e))
    return out


def ics(events: list[dict], words=lambda e: e["name"]) -> str:
    """A calendar file (RFC 5545) for phones, Google and Outlook. The times are those of the clock on the wall."""
    def esc(t):
        return str(t).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    def fold(line):
        raw, out = line.encode(), []
        while len(raw) > 73:
            n = 73
            while raw[n] & 0xC0 == 0x80:
                n -= 1
            out.append(raw[:n].decode())
            raw = b" " + raw[n:]
        return "\r\n".join(out + [raw.decode()])
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//RG.LAB//NosTale File Tools//EN", "CALSCALE:GREGORIAN"]
    for i, e in enumerate(events):
        t = parse(e["start"])
        if e.get("repeat") == "weekly" and e.get("days") and t.weekday() not in e["days"]:
            t += dt.timedelta(days=min((d - t.weekday()) % 7 for d in e["days"]))      # the first time has to be one of the days
        L += ["BEGIN:VEVENT", f"UID:event-{i}-{t:%Y%m%dT%H%M}@nostale-file-tools", f"DTSTAMP:{t:%Y%m%dT%H%M%S}Z", f"DTSTART:{t:%Y%m%dT%H%M%S}",
              f"DURATION:PT{int(e.get('minutes') or 60)}M", "SUMMARY:" + esc(e["name"]), "DESCRIPTION:" + esc(words(e))]
        until = f";UNTIL={parse(e['until']):%Y%m%d}T235959" if e.get("until") else ""
        if e.get("repeat") == "daily":
            L.append("RRULE:FREQ=DAILY" + until)
        elif e.get("repeat") == "weekly":
            L.append("RRULE:FREQ=WEEKLY;BYDAY=" + ",".join(DAYS[d].upper() for d in sorted(e.get("days") or [t.weekday()])) + until)
        L.append("END:VEVENT")
    return "\r\n".join(fold(x) for x in L + ["END:VCALENDAR"]) + "\r\n"


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>
body{{margin:0;background:#121419;color:#e8eaee;font:16px system-ui,"Segoe UI",sans-serif}}main{{max-width:760px;margin:0 auto;padding:28px 16px 60px}}
h1{{color:#d6aa4c;margin:0 0 4px}}p{{color:#9aa1ad}}.e{{background:#1b1e25;border-left:5px solid #d6aa4c;padding:14px 16px;margin:10px 0}}.e.now{{border-color:#5fd38a}}
.e b{{font-size:18px;display:block}}.e span{{color:#9aa1ad}}.e i{{font-style:normal;float:right;color:#7cc4ff;font-variant-numeric:tabular-nums}}</style></head><body><main>
<h1>{title}</h1><p>{hint}</p><div id="l"></div></main><script>const E={data},W={words};
function next(e,now){{const f=new Date(e.start),L=e.minutes*6e4,until=e.until?new Date(e.until+'T23:59:59'):null;let d=new Date(Math.max(f,now-L));if(e.repeat==='once')return f.getTime()+L>now?f:null;
for(let i=0;i<9;i++){{const t=new Date(d.getFullYear(),d.getMonth(),d.getDate()+i,f.getHours(),f.getMinutes());if(t>=f&&t.getTime()+L>now&&(!until||t<=until)&&(e.repeat==='daily'||e.days.includes((t.getDay()+6)%7)))return t}}return null}}
function draw(){{const n=Date.now(),l=document.getElementById('l');l.replaceChildren();const r=E.map(e=>[next(e,n),e]).filter(x=>x[0]).sort((a,b)=>a[0]-b[0]);if(!r.length)l.textContent=W.none;for(const[t,e]of r){{const d=document.createElement('div'),on=t<=n;d.className='e'+(on?' now':'');
const i=document.createElement('i'),s=Math.max(0,Math.round((on?t.getTime()+e.minutes*6e4-n:t-n)/1e3)),h=Math.floor(s/3600);i.textContent=(on?W.ends+' ':W.starts+' ')+(h>47?Math.floor(h/24)+' '+W.days:h+':'+String(Math.floor(s/60)%60).padStart(2,'0')+':'+String(s%60).padStart(2,'0'));
const b=document.createElement('b');b.textContent=e.name;const p=document.createElement('span');p.textContent=t.toLocaleString([],{{weekday:'long',day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'}})+(e.text?'  ·  '+e.text:'');d.append(i,b,p);l.append(d)}}}}draw();setInterval(draw,1000);</script></body></html>"""


def page(events: list[dict], title: str, hint: str, words: dict, text=lambda e: "") -> str:
    """One page for players: what comes next, with a countdown. Nothing is loaded from elsewhere."""
    rows = [{"name": e["name"], "start": f"{parse(e['start']):%Y-%m-%dT%H:%M}", "minutes": int(e.get("minutes") or 60), "repeat": e.get("repeat", "once"),
             "days": e.get("days") or [parse(e["start"]).weekday()], "until": f"{parse(e['until']):%Y-%m-%d}" if e.get("until") else "", "text": text(e)}
            for e in events]
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")  # noqa: E731
    return PAGE.format(title=html.escape(title), hint=html.escape(hint), data=safe(rows), words=safe(words))
