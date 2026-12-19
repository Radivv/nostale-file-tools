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
