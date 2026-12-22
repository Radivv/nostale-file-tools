"""The launcher for players of an own server: a small program file next to launcher.json. It asks the web page of the server
what is new, fetches the mods, puts them on and starts the client.

On the web page lies a folder with server.json, the picture and the mod packs - any place for files with an https address
will do (GitHub Pages is free). Every file is checked against the code in server.json before it is used.

Written from scratch for this project.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import shutil
import urllib.parse
import urllib.request

from . import modpack, modswitch

LOCAL, REMOTE = "launcher.json", "server.json"
FORMAT = 1
MOST = 600 * 1024 * 1024


def address(url: str) -> str:
    """The address of server.json, or ValueError. Only https: over plain http anybody on the way could change the mods."""
    url = url.strip()
    p = urllib.parse.urlsplit(url)
    if not (p.scheme == "https" or (p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost"))) or not p.hostname:
        raise ValueError("the address must begin with https://")
    if not url.endswith(".json"):
        url = url.rstrip("/") + "/" + REMOTE
    return url


def exe_name(name: str) -> str:
    """The client program: a file name only, directly in the game folder."""
    if not re.fullmatch(r"[^\\/:*?\"<>|\x00-\x1f]+\.exe", name or "", re.I):
        raise ValueError("the client must be the name of an .exe in the game folder")
    return name


def local(folder: str) -> dict | None:
    try:
        with open(os.path.join(folder, LOCAL), encoding="utf-8-sig") as f:
            d = json.load(f)
        d["url"] = address(d["url"])
        return d
    except (OSError, ValueError, KeyError, TypeError):
        return None


def shop_address(url: str) -> str:
    """The address of the list of a mod page; an address on GitHub Pages or the page itself will do."""
    url = url.strip()
    url = url if url.endswith(".json") else re.sub(r"(index\.html)?$", "", url, count=1).rstrip("/") + "/mods.json"
    return address(url)


def fetch_shop(url: str, opener=None) -> dict:
    """{"title", "mods": [...]} of somebody's mod page (made with "Website with my packs")."""
    url = shop_address(url)
    with _open(url, opener) as r:
        raw = r.read(3_000_001)
    if len(raw) > 3_000_000:
        raise ValueError("this list is too big")
    d = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(d, dict) or int(d.get("format", 1)) > FORMAT:
        raise ValueError("this list was made by a newer version of the program")
    d["mods"] = [m for m in d.get("mods", []) if isinstance(m, dict) and re.fullmatch(r"[0-9a-f]{64}", str(m.get("sha256", ""))) and m.get("file") and m.get("name")][:2000]
    d["url"] = url
    return d


def fetch_mod(cache: str, shop: dict, mod: dict, progress=None, opener=None) -> str:
    path = os.path.join(cache, "mods", "downloads", mod["sha256"][:24] + modpack.EXT)
    return fetch_file(urllib.parse.urljoin(shop["url"], mod["file"]), path, mod["sha256"], progress, opener)


def _open(url: str, opener=None):
    r = (opener or urllib.request.urlopen)(urllib.request.Request(url, headers={"User-Agent": "nostale-file-tools", "Cache-Control": "no-cache"}), timeout=30)
    address(r.geturl() if r.geturl().endswith(".json") else r.geturl() + ".json")     # a redirect may not leave https either
    return r


def fetch_info(url: str, opener=None) -> dict:
    with _open(address(url), opener) as r:
        raw = r.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("server.json is too big")
    d = json.loads(raw.decode("utf-8-sig"))
    if int(d.get("format", 1)) > FORMAT:
        raise ValueError("this launcher is too old - get the new one from the page of the server")
    exe_name(d.get("start", ""))
    for m in d.get("mods", []):
        if not re.fullmatch(r"[0-9a-f]{64}", m.get("sha256", "")) or not m.get("file"):
            raise ValueError("server.json has a mod without a check code")
    return d


def fetch_file(url: str, dest: str, sha256: str, progress=None, opener=None) -> str:
    """Download into dest unless it is there already; the code has to match."""
    if os.path.isfile(dest) and modswitch._sha(dest) == sha256:
        return dest
    h, n = hashlib.sha256(), 0
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    try:
        with _open(url, opener) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            for part in iter(lambda: r.read(1 << 16), b""):
                n += len(part)
                if n > MOST:
                    raise ValueError("the file is too big")
                h.update(part)
                f.write(part)
                if progress:
                    progress(n, total)
        if h.hexdigest() != sha256:
            raise ValueError("a downloaded file is damaged or was changed on the way - it was not used")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return dest


def fetch_picture(url: str, info: dict, opener=None) -> bytes | None:
    if not info.get("picture"):
        return None
    with _open(urllib.parse.urljoin(address(url), info["picture"]), opener) as r:
        raw = r.read(8_000_001)
    return raw if len(raw) <= 8_000_000 else None


def _source(url: str) -> str:
    return "launcher:" + address(url)


def waiting(cache: str, game_root: str, info: dict, url: str) -> list[dict]:
    """Mods of the server that are not on this client yet (or in another version)."""
    have = {m.get("sha256") for m in modswitch.load(cache, game_root)["mods"] if m["on"] and m.get("from") == _source(url)}
    want = [m["sha256"] for m in info.get("mods", [])]
    gone = have - set(want)
    return [m for m in info.get("mods", []) if m["sha256"] not in have] or ([{"name": "", "gone": len(gone)}] if gone else [])


def download(cache: str, url: str, info: dict, progress=None, opener=None) -> list[tuple[dict, str, dict]]:
    """Fetch every mod. -> [(entry, path, manifest)]"""
    out = []
    mods = info.get("mods", [])
    for i, m in enumerate(mods):
        path = os.path.join(cache, "mods", "downloads", m["sha256"][:24] + modpack.EXT)
        fetch_file(urllib.parse.urljoin(address(url), m["file"]), path, m["sha256"],
                   (lambda n, t, i=i: progress(i, len(mods), n, t)) if progress else None, opener)
        out.append((m, path, modpack.check(modpack.describe(path))))
    return out


def put_on(cache: str, game_root: str, url: str, got: list[tuple[dict, str, dict]], say=lambda t: None) -> dict:
    """The server's mods go on in the server's order; mods the player added himself stay as they are, after them."""
    st, src = modswitch.load(cache, game_root), _source(url)
    mine = [m for m in st["mods"] if m.get("from") != src]
    st["mods"] = []
    for m, path, _man in got:
        row = modswitch.add(cache, st, path, on=True)
        row["from"], row["sha256"] = src, m["sha256"]
    names = {m["name"].lower() for m in st["mods"]}
    st["mods"] += [m for m in mine if m["name"].lower() not in names]
    return modswitch.apply(cache, game_root, st, say)


# ---------------------------------------------------------------- for the owner of the server
def make(out_dir: str, name: str, url: str, start: str, packs: list[str], news: list[dict] | None = None, picture: str | None = None,
         args: str = "", site: str = "", exe: str | None = None) -> dict:
    """Two folders: "website" (upload it to the address) and "for players" (zip it and hand it out)."""
    url, start = address(url), exe_name(start)
    web, give = os.path.join(out_dir, "website"), os.path.join(out_dir, "for players")
    os.makedirs(web, exist_ok=True)
    os.makedirs(give, exist_ok=True)
    mods = []
    for i, p in enumerate(packs, 1):
        man = modpack.check(modpack.describe(p))
        file = f"{i:02d}_" + (re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(p))[0]).strip("_.") or "mod") + modpack.EXT
        shutil.copyfile(p, os.path.join(web, file))
        mods.append({"file": file, "name": man.get("name", ""), "version": man.get("version", ""), "sha256": modswitch._sha(os.path.join(web, file)),
                     "size": os.path.getsize(p)})
    for f in os.listdir(web):                                # packs of an earlier version of the launcher
        if f.endswith(modpack.EXT) and f not in {m["file"] for m in mods}:
            os.remove(os.path.join(web, f))
    info = {"format": FORMAT, "name": name, "start": start, "args": args.split(), "site": site if site.startswith("https://") else "",
            "made": datetime.date.today().isoformat(), "news": news or [], "mods": mods}
    if picture and os.path.isfile(picture):
        info["picture"] = "picture.png"
        if os.path.abspath(picture) != os.path.abspath(os.path.join(web, "picture.png")):
            shutil.copyfile(picture, os.path.join(web, "picture.png"))
    elif os.path.isfile(os.path.join(web, "picture.png")):
        info["picture"] = "picture.png"
    with open(os.path.join(web, REMOTE), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    with open(os.path.join(give, LOCAL), "w", encoding="utf-8") as f:
        json.dump({"name": name, "url": url}, f, ensure_ascii=False, indent=1)
    if exe and os.path.isfile(exe):
        safe = re.sub(r'[\\/:*?"<>|]+', " ", name).strip(" .") or "Launcher"
        shutil.copyfile(exe, os.path.join(give, safe + ".exe"))
        info["program"] = safe + ".exe"
    return info
