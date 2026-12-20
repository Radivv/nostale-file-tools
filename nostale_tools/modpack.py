"""Mod packs: your changes to a client as one small file, to put on another (clean) client.

A pack is a zip (*.ntmod) with manifest.json and the changed parts only:
  text archives   .dat files: changed / new records; language files: changed / new lines;
                  other files whole
  binary archives changed / new entries (icons, textures, maps ...) by id
  plain files     (EWSF.EWS, the exe) changed byte runs, only when the size is the same
Nothing is deleted when a pack is applied. Written from scratch for this project.
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import shutil
import zipfile

from . import __version__, nos, zlibnos
from .datedit import SEP, DatFile

EXT = ".ntmod"


def find_pairs(game_root: str) -> list[tuple[str, str, str]]:
    """(relative name, changed file, original .bak) for every file that has a .bak next to it."""
    out = []
    for folder, rel in ((os.path.join(game_root, "NostaleData"), "NostaleData/"),
                        (os.path.join(game_root, "NostaleData", "wave"), "NostaleData/wave/"), (game_root, "")):
        for bak in sorted(glob.glob(os.path.join(folder, "*.bak"))):
            cur = bak[:-4]
            if os.path.isfile(cur):
                out.append((rel + os.path.basename(cur), cur, bak))
    return out


def _lang_lines(data: bytes) -> dict[str, str]:
    out = {}
    for line in data.decode("latin-1").split(SEP):
        if "\t" in line:
            out.setdefault(line.split("\t", 1)[0].strip(), line)
    return out


def _is_archive(path: str) -> str:
    if os.path.basename(path).lower() == "snd.pck":
        return "sounds"
    if os.path.basename(os.path.dirname(path)).lower() == "wave":
        return "file"
    if zlibnos.is_zlib_archive(path):
        return "binary"
    try:
        list(nos.read_archive(path))
        return "text"
    except Exception:  # noqa: BLE001
        return "raw"


def create(pairs: list[tuple[str, str, str]], out_path: str, name: str = "", author: str = "",
           description: str = "", picture: str | None = None) -> dict:
    manifest = {"format": 1, "name": name or "Mod pack", "author": author, "tool": f"nostale-file-tools {__version__}",
                "created": datetime.datetime.now().isoformat(timespec="seconds"), "description": description,
                "files": {}}
    summary = {}
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        if picture and os.path.isfile(picture):
            manifest["picture"] = "preview" + os.path.splitext(picture)[1].lower()
            z.write(picture, manifest["picture"])
        for rel, cur, orig in pairs:
            kind = _is_archive(cur)
            entry: dict = {"kind": kind}
            n = 0
            if kind == "text":
                old = {e.name: e for e in nos.read_archive(orig)}
                entry["entries"] = {}
                for e in nos.read_archive(cur):
                    o = old.get(e.name)
                    if o is not None and o.data == e.data:
                        continue
                    new_plain = nos.decode(e)
                    old_plain = nos.decode(o) if o is not None else b""
                    if new_plain == old_plain:
                        continue
                    nd = DatFile(new_plain)
                    if nd.index and o is not None:
                        od = DatFile(old_plain)
                        recs = {v: nd.block(v) for v in nd.index if v not in od.index or od.block(v) != nd.block(v)}
                        entry["entries"][e.name] = {"mode": "records", "records": recs}
                        n += len(recs)
                    elif e.name.lower().startswith("_code_") and o is not None:
                        ol, nl = _lang_lines(old_plain), _lang_lines(new_plain)
                        lines = {k: v for k, v in nl.items() if ol.get(k) != v}
                        entry["entries"][e.name] = {"mode": "lines", "lines": lines}
                        n += len(lines)
                    else:
                        arc = f"text/{rel}/{e.name}"
                        z.writestr(arc, new_plain)
                        entry["entries"][e.name] = {"mode": "whole", "file": arc, "is_dat": e.is_dat,
                                                    "number": e.number}
                        n += 1
            elif kind == "binary":
                _, olds = zlibnos.read_archive(orig)
                old = {e.id: e for e in olds}
                entry["ids"] = []
                for e in zlibnos.read_archive(cur)[1]:
                    o = old.get(e.id)
                    if o is not None and (o.raw == e.raw or o.data() == e.data()):
                        continue
                    z.writestr(f"bin/{rel}/{e.id}", e.data())
                    entry["ids"].append([e.id, e.date, bool(e.compressed)])
                    n += 1
            elif kind == "sounds":                         # only the sounds that differ, not the whole 260 MB pack
                from . import sounds
                new_p, old_p = sounds.Pack(cur), sounds.Pack(orig)
                entry["sounds"] = []
                if len(new_p) == len(old_p):
                    for i in range(len(new_p)):
                        if new_p.entries[i][3] != old_p.entries[i][3] or new_p.data(i) != old_p.data(i):
                            z.writestr(f"snd/{i}.wav", new_p.data(i))
                            entry["sounds"].append([i, new_p.entries[i][1]])
                            n += 1
                entry["count"] = len(new_p)
            elif kind == "file":                           # own music: the whole file
                z.write(cur, f"file/{rel}")
                n = 1
            else:
                a, b = open(cur, "rb").read(), open(orig, "rb").read()
                if len(a) != len(b):
                    summary[rel] = "skipped (file size changed)"
                    continue
                runs, i, size = [], 0, len(a)
                while i < size:
                    if a[i] != b[i]:
                        j = i
                        while j < size and (a[j] != b[j] or a[j:j + 8] != b[j:j + 8]):
                            j += 1
                        runs.append([i, b[i:j].hex(), a[i:j].hex()])
                        i = j
                    else:
                        i += 1
                entry["runs"] = runs
                entry["size"] = size
                n = len(runs)
            if n:
                manifest["files"][rel] = entry
                summary[rel] = f"{n} change{'s' if n != 1 else ''}"
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=True, indent=1))
    return summary


def describe(pack_path: str) -> dict:
    with zipfile.ZipFile(pack_path) as z:
        return json.loads(z.read("manifest.json"))


def apply(pack_path: str, game_root: str, backup: bool = True) -> dict:
    """Put the pack on a client. Returns {file: what happened}."""
    result = {}
    with zipfile.ZipFile(pack_path) as z:
        manifest = json.loads(z.read("manifest.json"))
        for rel, entry in manifest["files"].items():
            path = os.path.join(game_root, *rel.split("/"))
            if not os.path.isfile(path):
                result[rel] = "missing in this client - skipped"
                continue
            if backup and not os.path.exists(path + ".bak"):
                shutil.copy2(path, path + ".bak")
            n = 0
            if entry["kind"] == "text":
                entries = list(nos.read_archive(path))
                by = {e.name: e for e in entries}
                for name, ch in entry["entries"].items():
                    e = by.get(name)
                    if ch["mode"] == "whole":
                        data = z.read(ch["file"])
                        if e is None:
                            e = nos.Entry(ch.get("number", len(entries)), name, ch.get("is_dat", True), b"")
                            entries.append(e)
                        e.data = nos.encode(e.is_dat, data)
                        n += 1
                        continue
                    if e is None:
                        continue
                    if ch["mode"] == "records":
                        d = DatFile(nos.decode(e))
                        for v, block in ch["records"].items():
                            d.put_block(v, block)
                            n += 1
                        e.data = nos.encode(e.is_dat, d.to_bytes())
                    else:
                        lines = nos.decode(e).decode("latin-1").split(SEP)
                        where = {l.split("\t", 1)[0].strip(): i for i, l in enumerate(lines) if "\t" in l}
                        end = len(lines)
                        while end and lines[end - 1].strip() == "":
                            end -= 1
                        for k, line in ch["lines"].items():
                            if k in where:
                                lines[where[k]] = line
                            else:
                                lines.insert(end, line)
                                end += 1
                            n += 1
                        e.data = nos.encode(e.is_dat, SEP.join(lines).encode("latin-1"))
                tail = nos.trailer(path)
                nos.write_archive(path + ".tmp", entries, tail)
            elif entry["kind"] == "sounds":
                from . import sounds
                pack = sounds.Pack(path)
                if len(pack) != entry.get("count"):
                    result[rel] = "different client version - skipped"
                    continue
                changes = {i: z.read(f"snd/{i}.wav") for i, sid in entry["sounds"]
                           if i < len(pack) and pack.entries[i][1] == sid}
                pack.replace(changes, path + ".tmp")
                n = len(changes)
            elif entry["kind"] == "file":
                with open(path + ".tmp", "wb") as f:
                    f.write(z.read(f"file/{rel}"))
                n = 1
            elif entry["kind"] == "binary":
                header = zlibnos.header_of(path)
                _, entries = zlibnos.read_archive(path)
                by = {e.id: e for e in entries}
                for fid, date, comp in entry["ids"]:
                    data = z.read(f"bin/{rel}/{fid}")
                    e = by.get(fid)
                    if e is None:
                        e = zlibnos.ZEntry(fid, date, 0, 0, comp, b"")
                        entries.append(e)
                    zlibnos.set_data(e, data)
                    n += 1
                zlibnos.write_archive(path + ".tmp", header, entries)
            else:
                data = bytearray(open(path, "rb").read())
                if len(data) != entry.get("size"):
                    result[rel] = "different client version - skipped"
                    continue
                bad = 0
                for off, old_hex, new_hex in entry["runs"]:
                    old, new = bytes.fromhex(old_hex), bytes.fromhex(new_hex)
                    if data[off:off + len(old)] not in (old, new):
                        bad += 1
                        continue
                    data[off:off + len(new)] = new
                    n += 1
                with open(path + ".tmp", "wb") as f:
                    f.write(bytes(data))
                if bad:
                    result[rel] = f"{n} applied, {bad} did not match this client"
            os.replace(path + ".tmp", path)
            result.setdefault(rel, f"{n} change{'s' if n != 1 else ''} applied")
    return result


def make_update(old_pack: str, new_pack: str, out_path: str) -> dict:
    """A small pack for players who already have old_pack: only what new_pack changes beyond it.

    Returns {file: number of changes kept}. Bytes patches of a program file start from the old pack's result."""
    with zipfile.ZipFile(old_pack) as zo, zipfile.ZipFile(new_pack) as zn, \
            zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        mo, mn = json.loads(zo.read("manifest.json")), json.loads(zn.read("manifest.json"))
        old_names = set(zo.namelist())
        same = lambda name: name in old_names and zo.read(name) == zn.read(name)
        man = dict(mn)
        man["files"], man["update_of"] = {}, mo.get("name", "")
        kept = {}
        for rel, e in mn["files"].items():
            o = mo["files"].get(rel)
            e = json.loads(json.dumps(e))
            n = 0
            if e["kind"] == "text":
                for name, ch in list(e["entries"].items()):
                    oc = (o or {}).get("entries", {}).get(name)
                    if ch["mode"] == "records":
                        old = (oc or {}).get("records", {}) if (oc or {}).get("mode") == "records" else {}
                        ch["records"] = {k: v for k, v in ch["records"].items() if old.get(k) != v}
                        n_here = len(ch["records"])
                    elif ch["mode"] == "lines":
                        old = (oc or {}).get("lines", {}) if (oc or {}).get("mode") == "lines" else {}
                        ch["lines"] = {k: v for k, v in ch["lines"].items() if old.get(k) != v}
                        n_here = len(ch["lines"])
                    else:
                        n_here = 0 if same(ch["file"]) else 1
                        if n_here:
                            z.writestr(ch["file"], zn.read(ch["file"]))
                    if n_here:
                        n += n_here
                    else:
                        del e["entries"][name]
            elif e["kind"] == "binary":
                e["ids"] = [i for i in e["ids"] if not same(f"bin/{rel}/{i[0]}")]
                for i in e["ids"]:
                    z.writestr(f"bin/{rel}/{i[0]}", zn.read(f"bin/{rel}/{i[0]}"))
                n = len(e["ids"])
            elif e["kind"] == "sounds":
                e["sounds"] = [i for i in e["sounds"] if not same(f"snd/{i[0]}.wav")]
                for i in e["sounds"]:
                    z.writestr(f"snd/{i[0]}.wav", zn.read(f"snd/{i[0]}.wav"))
                n = len(e["sounds"])
            elif e["kind"] == "file":
                if not same(f"file/{rel}"):
                    z.writestr(f"file/{rel}", zn.read(f"file/{rel}"))
                    n = 1
            else:
                done = {r[0]: r for r in (o or {}).get("runs", [])}
                runs = []
                for r in e["runs"]:
                    prev = done.get(r[0])
                    if prev == r:
                        continue
                    if prev and len(prev[2]) == len(r[1]):
                        r = [r[0], prev[2], r[2]]          # the player has the old pack's bytes there now
                    runs.append(r)
                e["runs"] = runs
                n = len(runs)
            if n:
                man["files"][rel] = e
                kept[rel] = n
        if mn.get("picture") and mn["picture"] in zn.namelist():
            z.writestr(mn["picture"], zn.read(mn["picture"]))
        z.writestr("manifest.json", json.dumps(man, ensure_ascii=True, indent=1))
    return kept


def uninstall(pack_path: str, game_root: str) -> dict:
    """Take a pack off again: every file the pack changes goes back to its .bak. Returns {file: what happened}.

    This puts back the state from before the first change to that file - other changes made to the same file
    after the .bak was written go too, so the answer names every file it touched."""
    result = {}
    for rel in describe(pack_path)["files"]:
        path = os.path.join(game_root, *rel.split("/"))
        if os.path.isfile(path + ".bak"):
            shutil.copy2(path + ".bak", path + ".tmp")
            os.replace(path + ".tmp", path)
            os.remove(path + ".bak")
            result[rel] = "original put back"
        else:
            result[rel] = "no .bak - left as it is"
    return result


def touched(pack_path: str) -> dict[str, set]:
    """What a pack changes, as comparable keys: {file: {("record", entry, vnum), ("line", entry, key), ...}}."""
    out: dict[str, set] = {}
    for rel, entry in describe(pack_path)["files"].items():
        keys: set = set()
        kind = entry["kind"]
        if kind == "text":
            for name, ch in entry["entries"].items():
                if ch["mode"] == "records":
                    keys |= {("record", name, str(v)) for v in ch["records"]}
                elif ch["mode"] == "lines":
                    keys |= {("line", name, k) for k in ch["lines"]}
                else:
                    keys.add(("whole", name, ""))
        elif kind == "binary":
            keys |= {("entry", "", str(i[0])) for i in entry["ids"]}
        elif kind == "sounds":
            keys |= {("sound", "", str(i[1])) for i in entry["sounds"]}
        elif kind == "file":
            keys.add(("file", "", ""))
        else:
            keys |= {("bytes", "", str(r[0])) for r in entry.get("runs", [])}
        out[rel] = keys
    return out


def conflicts(packs: list[str]) -> list[tuple[str, str, str, tuple]]:
    """(pack a, pack b, file, key) for everything two packs both change - the later pack would win there."""
    seen = [(os.path.basename(p), touched(p)) for p in packs]
    out = []
    for i, (na, a) in enumerate(seen):
        for nb, b in seen[i + 1:]:
            for rel in set(a) & set(b):
                whole_a = any(k[0] in ("whole", "file") for k in a[rel])
                whole_b = any(k[0] in ("whole", "file") for k in b[rel])
                both = a[rel] & b[rel]
                if (whole_a or whole_b) and not both:
                    both = {("whole", "", "")}
                out += [(na, nb, rel, k) for k in sorted(both)]
    return out


def fingerprint(pack_path: str) -> str:
    """SHA-256 over the contents of a pack (names and data, in order): the same pack always gives the same
    code, so players can check that nobody changed it on the way.  Not a signature - it proves nothing about
    who made the pack."""
    import hashlib
    h = hashlib.sha256()
    with zipfile.ZipFile(pack_path) as z:
        for name in sorted(z.namelist()):
            h.update(name.encode("utf-8") + b"\0" + z.read(name) + b"\0")
    return h.hexdigest()


def page(pack_path: str) -> str:
    """A small web page that presents a pack: name, author, description, what it changes, its check code."""
    import html
    man = describe(pack_path)
    rows = "".join(f"<li><b>{html.escape(rel)}</b> - {len(keys)} change{'s' if len(keys) != 1 else ''}</li>"
                   for rel, keys in sorted(touched(pack_path).items()))
    pic = f'<img src="{html.escape(man["picture"])}" alt="" style="max-width:100%;border-radius:8px">' if man.get(
        "picture") else ""
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><title>" + html.escape(man.get("name", "Mod pack"))
            + "</title><style>body{font:16px/1.6 system-ui,sans-serif;background:#14161b;color:#e8eaee;max-width:760px;"
            "margin:40px auto;padding:0 16px}h1{color:#d6aa4c}code{background:#20242c;padding:2px 6px;border-radius:4px;"
            "word-break:break-all}small{color:#9aa1ad}</style></head><body><h1>" + html.escape(man.get("name", "Mod pack"))
            + "</h1><p><small>" + html.escape(man.get("author", "")) + " · " + html.escape(man.get("created", ""))
            + " · " + html.escape(man.get("tool", "")) + "</small></p>" + pic + "<p>"
            + html.escape(man.get("description", "")).replace("\n", "<br>") + "</p><h2>What it changes</h2><ul>" + rows
            + "</ul><h2>How to install</h2><p>Open <b>NosTale File Tools</b>, press <b>Apply mod pack…</b> and pick "
            "<code>" + html.escape(os.path.basename(pack_path)) + "</code>. Close the game first. The originals are "
            "kept as .bak files, and the tool can take the pack off again.</p><h2>Check code</h2><p><code>"
            + fingerprint(pack_path) + "</code><br><small>The tool shows this code before it applies the pack. "
            "If it differs, the file is not the one the author published.</small></p></body></html>")


def server_export(game_data_dir: str, out_dir: str, lang: str = "uk") -> dict:
    """Files in the layout the open-source server parsers read: decoded .dat files and
    _code_<lang>_*.txt in one folder, the cell grid of every map in map/<map id>, plus gamedata.json."""
    from . import gamedata
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    res["data files"] = len(nos.unpack(os.path.join(game_data_dir, "NSgtdData.NOS"), out_dir))
    lang_arc = os.path.join(game_data_dir, f"NSlangData_{lang.upper()}.NOS")
    res["language files"] = len(nos.unpack(lang_arc, out_dir)) if os.path.isfile(lang_arc) else 0
    tc = os.path.join(game_data_dir, "NStcData.NOS")
    n = 0
    if os.path.isfile(tc):
        os.makedirs(os.path.join(out_dir, "map"), exist_ok=True)
        for e in zlibnos.read_archive(tc)[1]:
            with open(os.path.join(out_dir, "map", str(e.id)), "wb") as f:
                f.write(e.data())
            n += 1
    res["map grids"] = n
    gamedata.save(gamedata.build(out_dir, out_dir, lang), os.path.join(out_dir, "gamedata.json"))
    res["gamedata.json"] = 1
    return res


KIT_BAT = """@echo off
rem Puts the mod on your game. Close the game first.
cd /d "%~dp0"
if not exist NosTaleFileTools.exe (
  echo NosTaleFileTools.exe is missing. Download it from
  echo https://github.com/Radivv/nostale-file-tools/releases/latest
  echo and put it into this folder, then start this file again.
  pause
  exit /b 1
)
start "" NosTaleFileTools.exe --apply "{pack}"
"""


def make_kit(pack_path: str, out_dir: str, exe_path: str | None = None) -> list[str]:
    """A folder to give to players: the pack, a file to double-click and a short readme.

    NosTaleFileTools.exe is copied in when its path is given (it is, when the program itself runs as .exe).
    """
    info = describe(pack_path)
    os.makedirs(out_dir, exist_ok=True)
    name = os.path.basename(pack_path)
    files = [name, "Install mod.bat", "README.txt"]
    shutil.copy2(pack_path, os.path.join(out_dir, name))
    with open(os.path.join(out_dir, "Install mod.bat"), "w", encoding="ascii", errors="replace", newline="\r\n") as f:
        f.write(KIT_BAT.format(pack=name))
    lines = [info.get("name", "Mod pack"), "=" * len(info.get("name", "Mod pack")), ""]
    if info.get("author"):
        lines += [f"By {info['author']}", ""]
    if info.get("description"):
        lines += [info["description"], ""]
    lines += ["How to install", "--------------", "1. Close the game.", "2. Double-click  Install mod.bat",
              "3. Choose your game folder if you are asked, and confirm.", "",
              "The files that change are first kept as .bak copies next to the originals.",
              "To remove the mod, rename those .bak files back.", ""]
    if not exe_path:
        lines += ["NosTaleFileTools.exe must be in this folder. Get it from",
                  "https://github.com/Radivv/nostale-file-tools/releases/latest", ""]
    with open(os.path.join(out_dir, "README.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines))
    if exe_path and os.path.isfile(exe_path):
        shutil.copy2(exe_path, os.path.join(out_dir, "NosTaleFileTools.exe"))
        files.append("NosTaleFileTools.exe")
    return files


# ---------------------------------------------------------------- look before applying, smaller packs
def preview(pack_path: str, game_root: str, limit: int = 5000) -> list[tuple[str, str, str, str, str]]:
    """What the pack would change on this client, without changing anything:
    (file, part, key, now, after). Texts show the old and the new line; records say new or changed."""
    rows: list[tuple[str, str, str, str, str]] = []
    with zipfile.ZipFile(pack_path) as z:
        manifest = json.loads(z.read("manifest.json"))
        for rel, entry in manifest["files"].items():
            path = os.path.join(game_root, *rel.split("/"))
            if not os.path.isfile(path):
                rows.append((rel, "", "", "missing in this client", "skipped"))
                continue
            kind = entry["kind"]
            if kind == "text":
                by = {e.name: e for e in nos.read_archive(path)}
                for name, ch in entry["entries"].items():
                    e = by.get(name)
                    if ch["mode"] == "whole":
                        rows.append((rel, name, "", "new file" if e is None else "whole file", "replaced"))
                    elif e is None:
                        rows.append((rel, name, "", "missing in this client", "skipped"))
                    elif ch["mode"] == "records":
                        d = DatFile(nos.decode(e))
                        for v, block in ch["records"].items():
                            if v not in d.index:
                                state = "new record"
                            elif d.block(v) == block:
                                state = "same already"
                            else:
                                old = d.block(v).split("\r")
                                new = block.split("\r")
                                diff = sum(1 for a, b in zip(old, new) if a != b) + abs(len(old) - len(new))
                                state = f"changed lines: {diff}"
                            rows.append((rel, name, str(v), state, "record"))
                    else:
                        now = _lang_lines(nos.decode(e))
                        for k, line in ch["lines"].items():
                            new = line.split("\t", 1)[1] if "\t" in line else line
                            old = now.get(k)
                            old = old.split("\t", 1)[1] if old and "\t" in old else (old or "")
                            if old != new:
                                rows.append((rel, name, k, old, new))
                    if len(rows) >= limit:
                        return rows
            elif kind == "binary":
                rows += [(rel, "", str(i[0]), "", "picture / map / model") for i in entry["ids"]]
            elif kind == "sounds":
                rows += [(rel, "", str(i[1]), "", "sound") for i in entry["sounds"]]
            elif kind == "file":
                rows.append((rel, "", "", "", "whole file"))
            else:
                rows.append((rel, "", "", "", f"{len(entry.get('runs', []))} byte runs"))
            if len(rows) >= limit:
                break
    return rows


def keep_only(pack_path: str, out_path: str, what: str = "texts") -> dict:
    """A smaller pack from a pack: "texts" keeps only the language files (for translators), "data" only the
    .dat records, "graphics" only pictures, maps and models."""
    with zipfile.ZipFile(pack_path) as z:
        man = json.loads(z.read("manifest.json"))
        out_man = dict(man, files={}, name=f"{man.get('name', 'Mod pack')} ({what})")
        keep_arcs: list[str] = []
        summary = {}
        for rel, entry in man["files"].items():
            kind = entry["kind"]
            if what == "graphics":
                if kind != "binary":
                    continue
                out_man["files"][rel] = entry
                keep_arcs += [f"bin/{rel}/{i[0]}" for i in entry["ids"]]
                summary[rel] = f"{len(entry['ids'])} entries"
                continue
            if kind != "text":
                continue
            ents = {}
            for name, ch in entry["entries"].items():
                is_lang = name.lower().startswith("_code_")
                if (what == "texts") == is_lang:
                    ents[name] = ch
                    if ch["mode"] == "whole":
                        keep_arcs.append(ch["file"])
            if ents:
                out_man["files"][rel] = dict(entry, entries=ents)
                summary[rel] = f"{len(ents)} files"
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as o:
            if man.get("picture"):
                o.writestr(man["picture"], z.read(man["picture"]))
            for a in keep_arcs:
                o.writestr(a, z.read(a))
            o.writestr("manifest.json", json.dumps(out_man, ensure_ascii=True, indent=1))
    return summary


def gallery(pack_paths: list[str], title: str = "Mod packs") -> str:
    """One web page with a card for every pack: picture, name, author, description, what it changes, check code.
    Pictures are put into the page itself, so the page is one file."""
    import base64
    import html
    e = html.escape
    cards = []
    for path in pack_paths:
        try:
            man = describe(path)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            continue
        pic = ""
        if man.get("picture"):
            with zipfile.ZipFile(path) as z:
                data = z.read(man["picture"])
            kind = "png" if man["picture"].endswith(".png") else "jpeg"
            pic = f'<img src="data:image/{kind};base64,{base64.b64encode(data).decode()}" alt="">'
        changes = sum(len(k) for k in touched(path).values())
        cards.append(f'<article>{pic}<h2>{e(man.get("name", "Mod pack"))}</h2><p class="by">'
                     f'{e(man.get("author", "") or "-")} · {e(man.get("created", "")[:10])} · {changes} changes · '
                     f'{len(man["files"])} files</p><p>{e(man.get("description", "")).replace(chr(10), "<br>")}</p>'
                     f'<p class="by"><b>{e(os.path.basename(path))}</b><br>check code <code>{fingerprint(path)[:16]}…'
                     f'</code></p></article>')
    return ("<!doctype html><html><head><meta charset='utf-8'><title>" + e(title) + "</title><style>body{font:15px/1.5 "
            "system-ui,sans-serif;background:#14161b;color:#e8eaee;max-width:1100px;margin:30px auto;padding:0 16px}"
            "h1{color:#d6aa4c}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px}"
            "article{background:#1d2027;border-radius:10px;padding:14px}article img{width:100%;border-radius:8px}"
            "h2{margin:6px 0;font-size:18px}.by{color:#9aa1ad;font-size:13px}code{background:#262a33;padding:1px 5px;"
            "border-radius:4px}</style></head><body><h1>" + e(title) + "</h1><main>" + "".join(cards)
            + "</main></body></html>")


def selftest(pack_path: str, game_root: str, work: str) -> dict:
    """Put the pack on a throw-away copy of the files it touches and look whether every change got in.
    Returns {"files": n, "changes": n, "problems": [(file, part, key, what)]}. The real client is not touched."""
    man = describe(pack_path)
    for rel in man["files"]:
        src = os.path.join(game_root, *rel.split("/"))
        dst = os.path.join(work, *rel.split("/"))
        if os.path.isfile(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    apply(pack_path, work, backup=False)
    rows = preview(pack_path, work)
    problems = []
    for rel, part, key, now, after in rows:
        if now == "missing in this client":
            problems.append((rel, part, key, "missing in this client"))
        elif after == "record" and now != "same already":
            problems.append((rel, part, key, "record not taken over"))
        elif part.lower().startswith("_code_") and after not in ("record", "replaced", "skipped"):
            problems.append((rel, part, key, "text not taken over"))
    return {"files": len(man["files"]), "changes": sum(len(k) for k in touched(pack_path).values()),
            "problems": problems}
