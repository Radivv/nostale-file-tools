"""Mods as switches and the launcher for players, on a made-up game."""
import hashlib
import http.server
import json
import os
import shutil
import threading

import pytest

from nostale_tools import launcher, modpack, modswitch, patchguard, zlibnos
from tests import fakegame


def edit(path, pairs):
    """Give picture a the data of picture b."""
    head, (_, icons) = zlibnos.header_of(path), zlibnos.read_archive(path)
    data = [e.data() for e in icons]
    for a, b in pairs:
        zlibnos.set_data(icons[a], data[b])
    zlibnos.write_archive(path, head, icons)


def pictures(path):
    return [hashlib.md5(e.data()).hexdigest() for e in zlibnos.read_archive(path)[1]]


@pytest.fixture
def game(tmp_path):
    folder = str(tmp_path / "game")
    os.makedirs(folder)
    fakegame.make(folder)
    for r, _d, fs in os.walk(folder):
        for f in fs:
            if f.endswith(".bak"):
                os.remove(os.path.join(r, f))
    data = os.path.join(folder, "NostaleData", "NSipData.NOS")
    packs = []
    for name, pair in (("One", (0, 1)), ("Two", (1, 2)), ("Three", (0, 2))):
        shutil.copy(data, data + ".bak")
        edit(data, [pair])
        packs.append(str(tmp_path / (name + ".ntmod")))
        modpack.create(modpack.find_pairs(folder), packs[-1], name, "me", version="1.0")
        shutil.move(data + ".bak", data)
    return folder, data, packs, str(tmp_path / "cache")


def switch(cache, folder, **on):
    st = modswitch.load(cache, folder)
    for m in st["mods"]:
        m["on"] = on.get(m["name"], m["on"])
    return modswitch.apply(cache, folder, st)


def test_switches_in_any_order(game):
    folder, data, packs, cache = game
    clean, raw = pictures(data), open(data, "rb").read()
    st = modswitch.load(cache, folder)
    for p in packs:
        modswitch.add(cache, st, p, on=True)
    assert modswitch.clashes(cache, st) == [("One", "Three", 1)]
    modswitch.apply(cache, folder, st)
    assert pictures(data)[:2] == [clean[2], clean[2]]                       # Three wins over One, Two is there as well
    assert open(data + ".bak", "rb").read() == raw
    switch(cache, folder, Three=False)                                      # out of the middle of it
    assert pictures(data)[:2] == [clean[1], clean[2]]
    switch(cache, folder, One=False)
    assert pictures(data)[:2] == [clean[0], clean[2]]
    out = switch(cache, folder, Two=False)
    assert open(data, "rb").read() == raw and out["off"] and not os.path.exists(data + ".bak")
    assert not any(f.endswith(".new") for f in os.listdir(os.path.dirname(data)))


def test_own_changes_become_a_mod(game):
    folder, data, packs, cache = game
    clean = pictures(data)
    st = modswitch.load(cache, folder)
    modswitch.add(cache, st, packs[0], on=True)
    modswitch.apply(cache, folder, st)
    edit(data, [(2, 0)])                                                    # the user goes on editing, on top of the mod
    patchguard.note_saved(cache, os.path.dirname(data), data)
    mine = pictures(data)[2]
    out = switch(cache, folder, One=False)
    assert out["own"].startswith("My changes")
    assert pictures(data) == [clean[0], clean[1], mine] + clean[3:]
    out = switch(cache, folder, **{out["own"]: False})
    assert pictures(data) == clean and not out["own"]


def test_after_a_game_update(game):
    folder, data, packs, cache = game
    st = modswitch.load(cache, folder)
    modswitch.add(cache, st, packs[0], on=True)
    modswitch.apply(cache, folder, st)
    shutil.copy(data + ".bak", data)
    edit(data, [(2, 1)])                                                    # the launcher brings a new file
    os.utime(data, (1, 1))
    new, raw = pictures(data), open(data, "rb").read()
    out = switch(cache, folder)
    assert out["updated"] == ["NostaleData/NSipData.NOS"] and not out["own"]
    assert pictures(data) == [new[1]] + new[1:]
    switch(cache, folder, One=False)
    assert open(data, "rb").read() == raw


def test_a_broken_mod_changes_nothing(game, monkeypatch):
    folder, data, packs, cache = game
    raw = open(data, "rb").read()
    st = modswitch.load(cache, folder)
    modswitch.add(cache, st, packs[0], on=True)
    monkeypatch.setattr(modpack, "apply", lambda *a, **k: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        modswitch.apply(cache, folder, st)
    assert open(data, "rb").read() == raw and not modswitch.load(cache, folder)["mods"]


def test_launcher(game, tmp_path):
    folder, data, packs, cache = game
    clean, out = pictures(data), str(tmp_path / "out")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=os.path.join(out, "website"), **k)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/"
    try:
        launcher.make(out, "My Server", url, "Client.exe", packs[:2], [{"date": "2026-12-22", "title": "Hello", "text": "World"}])
        me = launcher.local(os.path.join(out, "for players"))
        info = launcher.fetch_info(me["url"])
        assert len(launcher.waiting(cache, folder, info, me["url"])) == 2
        launcher.put_on(cache, folder, me["url"], launcher.download(cache, me["url"], info))
        assert pictures(data)[:2] == [clean[1], clean[2]] and not launcher.waiting(cache, folder, info, me["url"])
        launcher.make(out, "My Server", url, "Client.exe", packs[1:2])       # one mod less
        info = launcher.fetch_info(me["url"])
        assert launcher.waiting(cache, folder, info, me["url"])
        launcher.put_on(cache, folder, me["url"], launcher.download(cache, me["url"], info))
        assert pictures(data)[:2] == [clean[0], clean[2]]
        d = json.load(open(os.path.join(out, "website", "server.json"), encoding="utf-8"))
        d["mods"][0]["sha256"] = "0" * 64
        json.dump(d, open(os.path.join(out, "website", "server.json"), "w", encoding="utf-8"))
        with pytest.raises(ValueError, match="damaged"):
            launcher.download(cache, me["url"], launcher.fetch_info(me["url"]))
    finally:
        srv.shutdown()


@pytest.mark.parametrize("bad", ["http://example.com/", "ftp://x/", "file:///etc/passwd", ""])
def test_only_https(bad):
    with pytest.raises(ValueError):
        launcher.address(bad)


@pytest.mark.parametrize("bad", ["..\\x.exe", "a/b.exe", "x.bat", "C:x.exe", ""])
def test_only_a_client_in_the_folder(bad):
    with pytest.raises(ValueError):
        launcher.exe_name(bad)
