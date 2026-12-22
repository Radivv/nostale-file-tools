"""Mods as switches: any number of mod packs in a library, each one on or off, in an order the user chooses.

For every file a mod touches, a clean copy from before the first mod is kept. Whenever a switch moves, the file is made
anew: clean copy -> all mods that are on, in order. So a mod can be taken out of the middle, and nothing piles up.

* The work happens in a folder of its own; the game files are only replaced when every mod went on without an error.
* A game update replaced a file: the new file is the new clean copy.
* The user changed a file with this program meanwhile: those changes become a mod of their own, so they are not lost.

Written from scratch for this project.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import tempfile

from . import modpack, patchguard


def _home(cache: str, game_root: str) -> str:
    h = hashlib.md5(os.path.abspath(game_root).lower().encode()).hexdigest()[:12]
    return os.path.join(cache, "mods", h)


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def load(cache: str, game_root: str) -> dict:
    """{"mods": [{"id", "name", "version", "author", "on"}], "wrote": {file: sha256 as this module left it}, "bak": [files]}"""
    try:
        with open(os.path.join(_home(cache, game_root), "state.json"), encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {}
    st.setdefault("mods", [])
    st.setdefault("wrote", {})
    st.setdefault("bak", [])
    return st


def save(cache: str, game_root: str, st: dict) -> None:
    home = _home(cache, game_root)
    os.makedirs(home, exist_ok=True)
    tmp = os.path.join(home, "state.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(home, "state.json"))


def pack_path(cache: str, ident: str) -> str:
    return os.path.join(cache, "mods", "library", ident + modpack.EXT)


def add(cache: str, st: dict, path: str, on: bool = False) -> dict:
    """Copy a pack into the library. A pack with the same name takes the place (and the switch) of the older one."""
    man = modpack.check(modpack.describe(path))
    ident = modpack.fingerprint(path)[:16]
    dest = pack_path(cache, ident)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if not os.path.isfile(dest):
        shutil.copyfile(path, dest + ".part")
        os.replace(dest + ".part", dest)
    row = {"id": ident, "name": man.get("name") or "Mod pack", "version": man.get("version", ""), "author": man.get("author", ""), "on": on}
    for i, m in enumerate(st["mods"]):
        if m["name"].lower() == row["name"].lower():
            row["on"] = on or m["on"]
            st["mods"][i] = row
            return row
    st["mods"].append(row)
    return row


def files_of(cache: str, st: dict) -> list[str]:
    """Every file the mods that are on change."""
    out: list[str] = []
    for m in st["mods"]:
        if m["on"]:
            out += [rel for rel in modpack.describe(pack_path(cache, m["id"]))["files"] if rel not in out]
    return out


def clashes(cache: str, st: dict) -> list[tuple[str, str, int]]:
    """(mod, later mod that wins, in how many places) for mods that are on."""
    on = [m for m in st["mods"] if m["on"]]
    names = {m["id"] + modpack.EXT: m["name"] for m in on}
    count: dict[tuple[str, str], int] = {}
    for a, b, _rel, _key in modpack.conflicts([pack_path(cache, m["id"]) for m in on]):
        count[names[a], names[b]] = count.get((names[a], names[b]), 0) + 1
    return [(a, b, n) for (a, b), n in count.items()]


def _build(cache: str, mods: list[dict], bases: dict[str, str], work: str) -> dict[str, dict]:
    """Make the files in the folder `work`: clean copies plus the mods. Returns {mod name: {file: what happened}}."""
    for rel, base in bases.items():
        dest = modpack.safe_path(work, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(base, dest)
    return {m["name"]: modpack.apply(pack_path(cache, m["id"]), work, backup=False) for m in mods}


def apply(cache: str, game_root: str, st: dict, say=lambda text: None) -> dict:
    """Make the game folder match the switches in st (and save st).

    -> {"mods": {name: {file: what happened}}, "own": name of the mod made from the user's own changes or "",
        "updated": [files a game update had replaced], "off": [files that are clean again]}"""
    home = _home(cache, game_root)
    data_dir = os.path.join(game_root, "NostaleData")
    base_of = lambda rel: modpack.safe_path(os.path.join(home, "clean"), rel)  # noqa: E731
    before = load(cache, game_root)
    out: dict = {"mods": {}, "own": "", "updated": [], "off": []}
    parent = home if os.path.isdir(home) else None
    # 1. what happened to our files since the last time?
    own = []
    for rel, sha in before["wrote"].items():
        path = modpack.safe_path(game_root, rel)
        if not os.path.isfile(path) or not os.path.isfile(base_of(rel)) or _sha(path) == sha:
            continue
        in_data = os.path.dirname(rel).lower() == "nostaledata"
        if in_data and patchguard.is_replaced(cache, data_dir, path):
            out["updated"].append(rel)                       # not written by this program: a game update
        else:
            own.append(rel)
    if own:
        say("own")
        with tempfile.TemporaryDirectory(dir=parent) as work:
            _build(cache, [m for m in before["mods"] if m["on"]], {rel: base_of(rel) for rel in before["wrote"] if os.path.isfile(base_of(rel))}, work)
            name = "My changes " + datetime.datetime.now().strftime("%Y-%m-%d %H.%M")
            pack = os.path.join(work, "own" + modpack.EXT)
            made = modpack.create([(rel, modpack.safe_path(game_root, rel), modpack.safe_path(work, rel)) for rel in own], pack, name)
            if made:
                add(cache, st, pack, on=True)
                out["own"] = name
    # 2. clean copies
    want = files_of(cache, st)
    bases = {}
    for rel in dict.fromkeys(want + list(before["wrote"])):
        path = modpack.safe_path(game_root, rel)
        if not os.path.isfile(path):
            continue
        base = base_of(rel)
        if rel in out["updated"] or not os.path.isfile(base) or rel not in before["wrote"]:
            os.makedirs(os.path.dirname(base), exist_ok=True)
            shutil.copy2(path, base + ".part")
            os.replace(base + ".part", base)
        bases[rel] = base
    # 3. build, and only then touch the game
    os.makedirs(home, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as work:
        say("build")
        out["mods"] = _build(cache, [m for m in st["mods"] if m["on"]], bases, work)
        say("copy")
        ready = []
        try:
            for rel in bases:                                # first next to the game files (this is where a full disk shows) ...
                path = modpack.safe_path(game_root, rel)
                shutil.copyfile(modpack.safe_path(work, rel), path + ".new")
                ready.append(path + ".new")
                with open(path, "r+b"):                      # ... and is every one of them free?
                    pass
        except OSError:
            for p in ready:
                os.remove(p)
            raise
        wrote, bak = {}, set(before["bak"])
        stale = {os.path.basename(r) for r in out["updated"]}
        if stale:
            patchguard.accept(cache, data_dir, sorted(stale))
        done: list[str] = []
        try:
            for rel, base in bases.items():
                path = modpack.safe_path(game_root, rel)
                if rel in want:
                    if not os.path.isfile(path + ".bak"):        # the rest of the program looks for the original here
                        shutil.copy2(base, path + ".bak")
                        bak.add(rel)
                    wrote[rel] = _sha(path + ".new")
                else:
                    out["off"].append(rel)
                    if rel in bak and os.path.isfile(path + ".bak"):
                        os.remove(path + ".bak")
                    bak.discard(rel)
                os.replace(path + ".new", path)
                if os.path.dirname(rel).lower() == "nostaledata":
                    patchguard.note_saved(cache, data_dir, path)
                if rel not in want:
                    os.remove(base)
                done.append(rel)
        except OSError:                                      # remember what is ours already, so that it is not taken for the user's own work
            before["wrote"].update({r: wrote[r] for r in done if r in wrote})
            save(cache, game_root, before)
            raise
    st["wrote"], st["bak"] = wrote, sorted(bak)
    save(cache, game_root, st)
    return out


def tidy(cache: str) -> int:
    """Delete packs of the library that no client uses any more. Returns how many."""
    top = os.path.join(cache, "mods")
    used, n = set(), 0
    for d in (os.listdir(top) if os.path.isdir(top) else []):
        try:
            with open(os.path.join(top, d, "state.json"), encoding="utf-8") as f:
                used |= {m["id"] for m in json.load(f).get("mods", [])}
        except (OSError, ValueError):
            pass
    lib = os.path.join(top, "library")
    for f in (os.listdir(lib) if os.path.isdir(lib) else []):
        if os.path.splitext(f)[0] not in used:
            os.remove(os.path.join(lib, f))
            n += 1
    return n
