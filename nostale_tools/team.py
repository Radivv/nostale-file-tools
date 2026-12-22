"""Several people on one mod: everybody puts a pack of all own changes into a shared folder and takes what the others changed since the last time.
Written from scratch. What was taken is remembered as {file: {key: mark of the value}}, so that only real clashes are asked about."""
from __future__ import annotations

import hashlib
import json
import os
import re
import zipfile

from . import modpack, names


def _mark(x) -> str:
    return hashlib.sha256(x if isinstance(x, bytes) else json.dumps(x, sort_keys=True, ensure_ascii=True).encode()).hexdigest()[:16]


def _walk(z: zipfile.ZipFile, man: dict):
    """(file, key, value as something to compare) of every change; keys are those of modpack.touched."""
    for rel, e in man["files"].items():
        kind = e["kind"]
        if kind == "text":
            for name, ch in e["entries"].items():
                if ch["mode"] == "whole":
                    yield rel, ("whole", name, ""), z.read(ch["file"])
                else:
                    part, word = ("records", "record") if ch["mode"] == "records" else ("lines", "line")
                    for k, v in ch[part].items():
                        yield rel, (word, name, str(k)), v
        elif kind == "binary":
            for x in e["ids"]:
                yield rel, ("entry", "", str(x[0])), z.read(f"bin/{rel}/{x[0]}")
        elif kind == "sounds":
            for part, arc in (("sounds", lambda x: f"snd/{x[0]}.wav"), ("added", lambda x: f"snd/new_{x[1]}.wav")):
                for x in e.get(part, []):
                    yield rel, ("sound", "", str(x[1])), z.read(arc(x))
        elif kind == "soundmap":
            for k, v in e["rows"].items():
                yield rel, ("sound of", "", k), v
        elif kind == "looks":
            for r in e["looks"]:
                yield rel, ("look", "", str(r[0])), r
        elif kind == "file":
            yield rel, ("file", "", ""), z.read(f"file/{rel}")
        else:
            for r in e.get("runs", []):
                yield rel, ("bytes", "", str(r[0])), r[2]


def values(pack: str) -> dict[tuple, str]:
    """{(file, key): mark of the value} of everything a pack changes."""
    with zipfile.ZipFile(pack) as z:
        return {(rel, k): _mark(v) for rel, k, v in _walk(z, modpack.check(json.loads(z.read("manifest.json"))))}


def words(pack: str) -> dict[tuple, str]:
    """{(file, key): the text} of every changed text, for a list."""
    def say(name: str, line: str) -> str:
        code = (name.lower().split("_") + ["", "", ""])[2]
        return line.split("\t", 1)[-1].encode("latin-1", "replace").decode(names.ENCODINGS.get(code, "cp1252"), "replace").strip()[:80]
    with zipfile.ZipFile(pack) as z:
        return {(rel, k): say(k[1], v) for rel, k, v in _walk(z, json.loads(z.read("manifest.json"))) if k[0] == "line"}


def subset(pack: str, out: str, keep: set) -> int:
    """The same pack with only these changes. Returns how many there are."""
    n = 0
    with zipfile.ZipFile(pack) as z, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
        man = modpack.check(json.loads(z.read("manifest.json")))
        files, blobs = {}, set()
        for rel, e in man["files"].items():
            want = {k for r, k in keep if r == rel}
            if not want:
                continue
            n += len(want)
            kind, e = e["kind"], json.loads(json.dumps(e))
            if kind == "text":
                for name, ch in list(e["entries"].items()):
                    if ch["mode"] == "whole":
                        if ("whole", name, "") in want:
                            blobs.add(ch["file"])
                        else:
                            del e["entries"][name]
                        continue
                    part, word = ("records", "record") if ch["mode"] == "records" else ("lines", "line")
                    ch[part] = {k: v for k, v in ch[part].items() if (word, name, str(k)) in want}
                    if not ch[part]:
                        del e["entries"][name]
            elif kind == "binary":
                e["ids"] = [x for x in e["ids"] if ("entry", "", str(x[0])) in want]
                blobs |= {f"bin/{rel}/{x[0]}" for x in e["ids"]}
            elif kind == "sounds":
                for part in ("sounds", "added"):             # added sounds stand one after another, so all of them come along
                    if part in e:
                        e[part] = [x for x in e[part] if part == "added" or ("sound", "", str(x[1])) in want]
                blobs |= {f"snd/{x[0]}.wav" for x in e["sounds"]} | {f"snd/new_{x[1]}.wav" for x in e.get("added", [])}
            elif kind == "soundmap":
                e["rows"] = {k: v for k, v in e["rows"].items() if ("sound of", "", k) in want}
            elif kind == "looks":
                e["looks"] = [r for r in e["looks"] if ("look", "", str(r[0])) in want]
            elif kind == "file":
                blobs.add(f"file/{rel}")
            else:
                e["runs"] = [r for r in e["runs"] if ("bytes", "", str(r[0])) in want]
            files[rel] = e
        man["files"] = files
        for b in sorted(blobs):
            o.writestr(b, z.read(b))
        o.writestr("manifest.json", json.dumps(man, ensure_ascii=True, indent=1))
    return n


def file_name(member: str) -> str:
    """The pack of a member in the shared folder."""
    return (re.sub(r"[^\w .-]", "_", member.strip(), flags=re.U).strip(" .") or "member") + modpack.EXT


def members(folder: str, me: str) -> list[tuple[str, str]]:
    """[(name, path)] of the packs of the others."""
    mine = file_name(me).lower()
    return [(f[:-len(modpack.EXT)], os.path.join(folder, f)) for f in sorted(os.listdir(folder)) if f.lower().endswith(modpack.EXT) and f.lower() != mine]


def news(mine: dict, theirs: dict, seen: dict, base: dict) -> tuple[set, set]:
    """(what can simply be taken, what both changed). seen: what this member had the last time; base: marks of what was taken from anybody."""
    take, clash = set(), set()
    for k, v in theirs.items():
        if seen.get(k) == v or mine.get(k) == v:
            continue
        (clash if k in mine and mine[k] != base.get(k) else take).add(k)
    return take, clash


def pack_state(d: dict) -> list:
    return [[rel, *k, v] for (rel, k), v in d.items()]


def unpack_state(rows: list) -> dict:
    return {(r[0], tuple(r[1:4])): r[4] for r in rows}
