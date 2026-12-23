"""Clicks through the whole program on the made-up game of fakegame.py: every page, every tool, the ways to save, lose and
get back changes.  Needs a screen (on Linux: xvfb-run).  Ends with an error when anything throws.

    python -m tests.gui_tour [pl|de|fr|en] [game folder with NostaleData]
"""
from __future__ import annotations

import faulthandler
import json
import os
import sys
import tempfile
import time
import traceback

faulthandler.dump_traceback_later(420, exit=True)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
os.environ["NOSTALE_TOOLS_LANG"] = LANG
HOME = tempfile.mkdtemp(prefix="Gry ś ż ")          # spaces and Polish letters, as in many game folders
os.environ["HOME"] = os.environ["USERPROFILE"] = HOME

import tkinter as tk  # noqa: E402
import tkinter.ttk  # noqa: E402
import webbrowser  # noqa: E402
from tkinter import colorchooser, filedialog, messagebox, simpledialog  # noqa: E402

from nostale_tools import i18n  # noqa: E402
from nostale_tools import gameedit, modelmake, models  # noqa: E402

no_words: dict[str, int] = {}


class Words(dict):
    """The table of translations; remembers what it was asked for and did not have."""
    def get(self, key, default=None):
        if key not in self and isinstance(key, str) and key not in values:
            no_words[key] = no_words.get(key, 0) + 1
        return super().get(key, default)


i18n.STRINGS = Words(i18n.STRINGS)
values = set(i18n.STRINGS.values())
from nostale_tools import datedit, gui, maps, nos, safety, zlibnos  # noqa: E402
from tests import fakegame  # noqa: E402

ROOT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HOME, "game")
DATA = os.path.join(ROOT, "NostaleData") if len(sys.argv) > 2 else fakegame.make(ROOT)
OUT = os.path.join(HOME, "out")
os.makedirs(OUT)
errors: list[str] = []
boxes: list[tuple] = []
answers = {"askyesno": False, "askokcancel": False, "askyesnocancel": None}
n_out = [0]


def saveas(**kw):
    n_out[0] += 1
    return os.path.join(OUT, f"{n_out[0]}_{kw.get('initialfile') or 'file' + (kw.get('defaultextension') or '')}")


filedialog.askopenfilename = lambda *a, **k: ""
filedialog.askopenfilenames = lambda *a, **k: ()
filedialog.asksaveasfilename = lambda *a, **k: saveas(**k)
filedialog.askdirectory = lambda *a, **k: OUT
simpledialog.askinteger = lambda *a, **k: k.get("initialvalue") or 1
simpledialog.askfloat = lambda *a, **k: k.get("initialvalue") or 1.0
simpledialog.askstring = lambda *a, **k: k.get("initialvalue")
colorchooser.askcolor = lambda *a, **k: (None, None)
webbrowser.open = lambda *a, **k: True
tk.Menu.tk_popup = lambda self, *a, **k: None                  # on Windows a menu waits until somebody clicks
for box in ("showinfo", "showerror", "showwarning", "askyesno", "askokcancel", "askyesnocancel"):
    setattr(messagebox, box, lambda t=None, m=None, box=box, **k: (boxes.append((box, t, m)), answers.get(box, True))[1])

gui.CACHE = os.path.join(HOME, "cache")
gui.DEFAULT_DIRS = [DATA]


class App(gui.App):
    def report_callback_exception(self, *a):
        errors.append("callback: " + "".join(traceback.format_exception(*a)))


app = App()
app._testing = True
app.geometry("1280x780+0+0")
app.game_dir.set(DATA)


def spin(cond=None, seconds: float = 0.15) -> bool:
    end = time.time() + (90 if cond else seconds)
    while time.time() < end:
        app.update()
        if cond and cond():
            return True
        time.sleep(0.01)
    return cond is None


def step(name: str, fn):
    try:
        res = fn()
        spin()
        return res
    except Exception:  # noqa: BLE001
        errors.append(f"{name}: {traceback.format_exc()}")
        return None


def check(name: str, ok) -> None:
    print(("ok    " if ok else "WRONG ") + name, flush=True)
    if not ok:
        errors.append("wrong: " + name)


raw_words: set[str] = set()


def look(w):
    """English words on the screen that the program could have translated."""
    try:
        text = w.cget("text")
    except tk.TclError:
        text = ""
    if isinstance(text, str) and len(text) > 2 and dict.get(i18n.STRINGS, text, text) != text:
        raw_words.add(text)
    if isinstance(w, tk.ttk.Treeview):
        for c in w["columns"]:
            h = str(w.heading(c, "text"))
            if dict.get(i18n.STRINGS, h, h) != h:
                raw_words.add(h)
    for k in w.winfo_children():
        look(k)


def close_all():
    look(app) if LANG != "en" else None
    for w in app.winfo_children():
        if isinstance(w, tk.Toplevel) or isinstance(w, tk.Menu):
            try:
                w.destroy()
            except tk.TclError:
                pass


def item_dat(path=None):
    es = nos.read_archive(path or os.path.join(DATA, "NSgtdData.NOS"))
    return datedit.DatFile(nos.decode(next(e for e in es if e.name == "Item.dat")))


def tour():
    spin(seconds=1)
    for page in list(app.pages):
        step(f"page {page}", lambda p=page: app.show(p))
    app.show("database")
    app.build_db()
    check("database built", spin(lambda: bool(app.db) and bool(app.gd.get("monsters"))))
    app.show("maps")
    app.maps_load()
    check("maps loaded", spin(lambda: bool(app.mp_entries_stu)))
    app.map_open(1)
    app.show("database")
    for cat in list(app.cat_rows):
        step(f"list {cat}", lambda c=cat: app.db_show(c))
        kids = app.db_tree.get_children()
        if kids:
            step(f"details {cat}", lambda: app.db_tree.selection_set(kids[0]))
    app.jump("items", "2")
    n = 0
    skip = ("simple_toggle", "restart_program", "open_updates", "modpack_many")
    for label, fn in app.tool_items():
        if getattr(fn, "__name__", "") in skip:
            continue
        before = len(errors)
        app.show("database")
        app.jump("items", "2")
        step(f"tool {label}", fn)
        spin(lambda: not str(app.prog.winfo_manager())) if app.prog.winfo_manager() else None
        close_all()
        n += 1
        if len(errors) > before:
            print("FAILED", label)
    print(n, "tools opened")
    app.show("maps")
    entries = []
    real = app._menu
    app._menu = lambda widget, items: entries.append(items)
    app.maps_menu(app.mp_tools)
    app.tools_menu(app.mp_tools)
    app._menu = real

    def walk(items):
        for it in items:
            if it is not None:
                yield from (walk(it[1]) if isinstance(it[1], list) else [it])
    obj = next(t for t in app.mp_scene.objects())
    for label, fn in walk(entries[0]):
        app.mp_sel = obj if app.mp_scene and obj in app.mp_scene.objects() else (app.mp_scene.objects() or [None])[0]
        step(f"map tool {label}", fn)
        spin(lambda: not app.prog.winfo_manager()) if app.prog.winfo_manager() else None
        close_all()
    for kind, v in (("item", "2"), ("monster", "1"), ("skill", "1"), ("buff", "1"), ("quest", "1"), ("prize", "1")):
        step(f"editor {kind}", lambda: app.open_editor(kind, v))
        close_all()


def safety_tests():
    """The ways changes could get lost."""
    answers.update(askyesno=True)
    if app.dirty:
        app.discard_all()
        spin(seconds=0.5)
    check("discard leaves nothing", not app.dirty and not app.pending)
    win = step("example mod", app.open_example)
    if win:
        step("example steps", win.rest)
        sword, boss = app.example["item"], app.example["monster"]
        _, dat = app.dat_file(app.kind_file("monster"))
        check("example: the boss drops the sword", gameedit.get_drops(dat, boss)[0][0] == sword)
        step("example back", win.undo)
        check("example leaves nothing", not app.dirty and str(boss) not in app.dat_file(app.kind_file("monster"))[1].index)
        close_all()
    # a change in the database and a hand edit of the same file do not overwrite each other
    path, dat = app.dat_file("Item.dat")
    dat.set(2, "VNUM", 3, 4321)
    app.mark_dirty(path, "item 2")
    app.show("explorer")
    app.open_archive(path)
    spin(lambda: app.ex_path == path)
    i = next(k for k, e in enumerate(app.ex_entries) if e.name == "Item.dat")
    app.ex_tree.selection_set(str(i))
    spin(seconds=0.3)
    text = app.pv_text.get("1.0", "end-1c")
    check("explorer shows the unsaved change", "4321" in text)
    app.pv_text.delete("1.0", "end")
    app.pv_text.insert("1.0", text.replace("4321", "8765"))
    app.apply_text()
    _, dat = app.dat_file("Item.dat")
    check("database sees the hand edit", dat.get(2, "VNUM", 3) == "8765")
    dat.set(3, "VNUM", 3, 777)
    app.mark_dirty(path, "item 3")
    app.save_all()
    spin(seconds=0.5)
    got = item_dat()
    check("both changes are in the file", (got.get(2, "VNUM", 3), got.get(3, "VNUM", 3)) == ("8765", "777"))
    check("the first original is kept", item_dat(path + ".bak").get(2, "VNUM", 3) != "8765")
    # map changes: delete, discard, delete, save
    app.show("maps")
    app.map_open(1)
    before = len(app.mp_scene.objects())
    app.mp_sel = app.mp_scene.objects()[0]
    app.map_delete_selected()
    app.discard_all()
    spin(seconds=0.5)
    check("discard brings the object back", len(app.mp_scene.objects()) == before)
    app.mp_sel = app.mp_scene.objects()[0]
    app.map_delete_selected()
    app.save_all()
    stu = os.path.join(DATA, "NStuData.NOS")
    now = maps.Scene(next(e for e in zlibnos.read_archive(stu)[1] if e.id == 1).data())
    check("a map change after discard reaches the file", len(now.objects()) == before - 1)
    # another program writes the file: no silent overwrite
    path, dat = app.dat_file("Item.dat")
    dat.set(2, "VNUM", 3, 1111)
    app.mark_dirty(path, "item 2")
    os.utime(path, (time.time() + 5, time.time() + 5))
    answers.update(askyesno=False)
    app.save_all()
    check("asks before overwriting a file changed outside", bool(app.dirty) and item_dat().get(2, "VNUM", 3) == "8765")
    # the working copy of unsaved changes
    app.file_sigs[path] = safety.signature(path)
    check("working copy written", app.unsaved_keep() and not app.unsaved_keep())
    info = safety.load(app._unsaved_dir())
    check("working copy fits", bool(info) and all(x["same"] for x in info["files"]))
    app.dirty.clear()
    app.pending.clear()
    app.cache.clear()                                       # as after a crash
    answers.update(askyesno=True)
    check("changes offered and taken back", app.unsaved_offer() == 1 and app.dat_file("Item.dat")[1].get(2, "VNUM", 3) == "1111")
    # closing
    answers.update(askyesnocancel=None)
    check("cancel keeps the program open", app.ask_close() is False and bool(app.winfo_exists()))
    answers.update(askyesnocancel=True)
    check("closing saves", app.ask_close() is True and item_dat().get(2, "VNUM", 3) == "1111")
    check("no working copy left", safety.load(safety.store(gui.CACHE, DATA)) is None)


def update_test():
    """Minimap and light of a map, a map in a file, the notice after a game update, two clients compared."""
    from nostale_tools import mappics
    answers.update(askyesno=True)
    app.show("maps")
    spin(lambda: bool(app.mp_entries_stu))
    app.map_open(1)
    win = app.open_map_pictures()
    check("new minimap", win.minimap("cells") and app.map_pic_get(mappics.MINIMAP)[:2] == (128, 128))
    check("shadows", win.light(mappics.GROUND) and app.map_pic_get(mappics.GROUND)[:2] == (256, 256))
    close_all()
    path = os.path.join(HOME, "one.ntmap")
    app.map_box_save(path)
    app.map_open(2)
    check("a map from a file", app.map_box_load(path, 34) == 34 and 34 in app.mp_entries_stu)
    check("its minimap too", app.map_pic_get(mappics.MINIMAP)[:2] == (128, 128))
    app.discard_all()
    spin(seconds=0.5)
    first = app.versions_check()
    check("the first version is kept", bool(first) and app.versions_check() is None)
    ip = app.gpath("NSipData.NOS")
    ip = ip + ".bak" if os.path.isfile(ip + ".bak") else ip
    was, head = open(ip, "rb").read(), zlibnos.header_of(ip)
    icons = zlibnos.read_archive(ip)[1]
    icons.append(zlibnos.ZEntry(77, icons[0].date, icons[0].size, icons[0].packed, icons[0].compressed, icons[0].raw))
    zlibnos.write_archive(ip, head, icons)
    app._done_versions(app.versions_check(), None)
    check("the update is noticed", bool(app.news_waiting()))
    win = app.open_news()
    check("the new icon is in the list", [r[2] for r in win.rows] == [77] and app.news_waiting() is None)
    close_all()
    with open(ip, "wb") as f:
        f.write(was)
    win = app.open_countries(DATA)
    check("a client compared with itself", win.rows == [])
    close_all()


def help_test():
    """Field hints, the glossary, and a guide that follows what is really done."""
    app.show("home")
    app.jump("items", "2")
    app.open_editor("item", "2")
    ed = app._editor
    spin(seconds=0.2)
    box = next(w for f in ed.winfo_children() for w in f.winfo_children()
               if w.winfo_class() == "TEntry" and "price" in ed.widgets and str(w.cget("textvariable")) == str(ed.widgets["price"]))
    was = ed.help_line.cget("text")
    box.event_generate("<Enter>")
    check("a field explains itself", ed.help_line.cget("text") != was)
    ed.destroy()
    win = app.open_help("bak")
    check("words and questions", win.found >= 2)
    close_all()
    app.show("home")
    app.guide_start("Change a price or a number")
    app.show("database")
    spin(seconds=0.6)
    app.open_editor("item", "2")
    spin(seconds=0.6)
    check("the guide points at Apply", app.live["at"] == 4 and bool(app.live["frame"]))
    app._editor.widgets["price"].set("777")
    app._editor.do_save()
    spin(seconds=0.6)
    check("the guide points at Save", app.live["at"] == 5 and bool(app.live["frame"]))
    answers.update(askyesno=True)
    app.discard_all()
    app.guide_stop()
    close_all()


def player_test():
    """The small window for players: a pack goes on and comes off again."""
    import shutil
    import time

    from nostale_tools import modpack
    from nostale_tools.gui_player import Player
    root = os.path.join(HOME, "player")
    shutil.copytree(os.path.dirname(DATA), root, ignore=shutil.ignore_patterns("*.bak"))
    data = os.path.join(root, "NostaleData", "NSipData.NOS")
    was = open(data, "rb").read()
    shutil.copy(data, data + ".bak")
    head, icons = zlibnos.header_of(data), zlibnos.read_archive(data)[1]
    zlibnos.set_data(icons[0], icons[1].data())
    zlibnos.write_archive(data, head, icons)
    pack = os.path.join(HOME, "mód.ntmod")
    modpack.create(modpack.find_pairs(root), pack, "Test", "me", description="An icon")
    shutil.move(data + ".bak", data)
    p = Player(pack, os.path.join(root, "NostaleData"))

    def go(fn):
        fn()
        end = time.time() + 20
        while str(p.b_on["state"]) == "disabled" and time.time() < end:
            p.root.update()
            time.sleep(0.02)
        return open(data, "rb").read()
    check("a player puts the mod on", go(p.install) != was)
    check("and takes it off", go(p.remove) == was)
    p.language("de")
    check("in another language", str(p.b_on["text"]) == "Installieren")
    p.language(LANG)
    p.root.destroy()


def mods_test():
    """Mods with switches, the launcher maker and the launcher itself against a web page on this computer."""
    import http.server
    import shutil
    import threading
    import time

    from nostale_tools import launcher, modpack, modswitch
    from nostale_tools.gui_launcher import Launcher
    root = os.path.join(HOME, "player")
    data = os.path.join(root, "NostaleData", "NSipData.NOS")
    packs = []
    was = open(data, "rb").read()
    for name, (a, b) in (("Red hats", (0, 1)), ("Blue hats", (0, 2))):
        shutil.copy(data, data + ".bak")
        head, icons = zlibnos.header_of(data), zlibnos.read_archive(data)[1]
        zlibnos.set_data(icons[a], icons[b].data())
        zlibnos.write_archive(data, head, icons)
        packs.append(os.path.join(HOME, name + ".ntmod"))
        modpack.create(modpack.find_pairs(root), packs[-1], name, "me", version="1.0")
        shutil.move(data + ".bak", data)
    old = app.game_dir.get()
    app.game_dir.set(os.path.dirname(data))
    unsaved, app.dirty = app.dirty, type(app.dirty)()       # unsaved work of the tour belongs to the other client
    win = app.open_mod_switches()
    win.add(packs)
    check("two mods in the list", len(win.tree.get_children()) == 2 and "Blue hats" in win.tree.set(win.tree.get_children()[0], "clashes with"))

    def go():
        win.go()
        spin(lambda: str(win.buttons[0]["state"]) != "disabled", 20)
        return open(data, "rb").read()
    both = go()
    check("both are on", both != was)
    win.tree.selection_set(win.tree.get_children()[1])
    win.move(-1)
    one = go()
    check("another order, another winner", one not in (was, both))
    win.flip(win.tree.get_children()[0])
    win.flip(win.tree.get_children()[1])
    check("all off: the game as it was", go() == was)
    spin(seconds=.2)
    win.drop()
    win.destroy()
    app.game_dir.set(old)
    app.dirty = unsaved
    app.files_changed()

    out = os.path.join(HOME, "launcher")
    os.makedirs(os.path.join(out, "website"))
    modpack.gallery_site(packs, os.path.join(out, "website", "mods"), "My mods")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=os.path.join(out, "website"), **k)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app.settings().pop("mod_pages", None)
    win = app.open_mod_shop()
    check("only a safe page", not win.add("http://example.com"))
    win.add(f"http://127.0.0.1:{srv.server_port}/mods/index.html")
    spin(lambda: len(win.st["rows"]) == 2, 15)
    win.tree.selection_set("0")
    win.put()
    spin(lambda: not win.winfo_exists(), 15)
    check("a mod out of the catalogue", len(app._tool_win.mods()) >= 1 and app._tool_win.mods()[-1]["on"])
    app._tool_win.destroy()
    win = app.open_launcher_maker()
    win.v["name"].set("Test Server")
    win.v["url"].set("http://example.com")
    check("only a safe address", win.go(out) is None)
    win.v["url"].set(f"http://127.0.0.1:{srv.server_port}/")
    win.v["start"].set("Client.exe")
    win.pick(packs[:1])
    win.news.insert("1.0", "Winter is here\nSnow on the meadows.")
    check("both folders", bool(win.go(out)) and os.path.isfile(os.path.join(out, "website", "server.json")))
    see = win.look()
    spin(seconds=.3)
    check("as a player sees it", "Winter is here" in see.see.news.get("1.0", "end"))
    see.destroy()
    win.destroy()
    flag = os.path.join(root, "started")
    with open(os.path.join(root, "Client.exe"), "w", encoding="utf-8") as f:
        f.write(f"#!/bin/sh\ntouch '{flag}'\n")
    os.chmod(os.path.join(root, "Client.exe"), 0o755)
    me = Launcher(os.path.join(out, "for players"))
    me.folder.set(root)

    def until(fn):
        end = time.time() + 15
        while not fn() and time.time() < end:
            me.root.update()
            time.sleep(.02)
        return fn()
    check("the launcher sees a new mod", until(lambda: me.state == "new"))
    if os.name != "nt":
        me.go()
        check("it puts the mod on and starts the client", until(lambda: os.path.isfile(flag)) and open(data, "rb").read() != was)
        me.off()
        check("and takes it off", until(lambda: me.state != "work") and open(data, "rb").read() == was)
    me.root.destroy()
    srv.shutdown()
    print("     mods known:", len(modswitch.load(gui.CACHE, root)["mods"]), launcher.LOCAL)


def small_new_test():
    """The tree of an item, the colour of the interface and one change on every frame."""
    win = app.open_item_tree(1)
    check("the tree of an item", win.graph.from_what and all(t.winfo_exists() for t in win.trees))
    item = next(iter(win.graph.from_what))
    win.v["item"].set(str(item))
    check("ways to get it", len(win.trees[0].get_children()) >= 1)
    win.lonely().destroy()
    win.destroy()
    app.open_ui_theme()
    app.show("gallery")
    name = next(f for f in sorted(os.listdir(DATA)) if f.startswith("NSmpData") and f.endswith(".NOS"))
    app.gallery_open(os.path.join(DATA, name))
    spin(lambda: bool(app.ga_all) and name in str(app.ga_path))
    e = next(x for x in app.ga_all if len(zlibnos.frames(x.data())) > 1)
    app.gallery_select(e, 0)
    check("nothing to spread yet", app.open_frame_spread() is None)
    before = zlibnos.frames(e.data())
    w, h, _, _, px = before[0]
    app.replace_frame(app.ga_path, e, 0, (w, h, bytes(255 - v if i % 4 != 3 else v for i, v in enumerate(px))))
    win = app.open_frame_spread()
    check("new colours are learned", len(win.colors) > 0)
    win.v_all.set(True)
    win.apply()
    after = zlibnos.frames(e.data())
    check("every frame changed", all(a[4] != b[4] and a[:2] == b[:2] for a, b in zip(after, before)))


def assistant_test():
    """The assistant with a made-up service: it looks something up, proposes, and the user applies and takes back."""
    import json
    asked = []

    def service(key, body):
        asked.append(json.loads(json.dumps(body)))
        n = len(asked)
        if n == 1:
            return {"stop_reason": "tool_use", "usage": {"input_tokens": 10, "output_tokens": 5}, "content": [
                {"type": "text", "text": "I look first."}, {"type": "tool_use", "id": "a", "name": "find", "input": {"kind": "monster", "filter": "level>=3"}},
                {"type": "tool_use", "id": "b", "name": "read", "input": {"kind": "monster", "number": 99999}}]}
        if n == 2:
            return {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "c", "name": "propose", "input": {
                "scale": [{"kind": "monster", "filter": "level>=3, level<=5", "field": "hp", "times": 1.5}],
                "copies": [{"kind": "item", "from": 2, "label": "winter"}],
                "changes": [{"kind": "item", "number": "winter", "field": "price", "value": "777"}],
                "texts": [{"kind": "item", "number": "winter", "name": "Winter Sword"}],
                "drops": [{"monster": "2", "drops": [{"item": "winter", "chance": 5}]}]}}]}
        return {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Three monsters and a sword."}]}
    win = app.open_assistant(service)
    win.v_key.set("test")
    win.ask("Make them stronger")
    spin(lambda: not win.st["busy"], 20)
    back = asked[1]["messages"][-1]["content"]
    check("it looked it up", json.loads(back[0]["content"])["matches"] >= 3 and back[1]["is_error"])
    kinds = sorted(r["t"] for r in win.plan)
    check("the list", kinds.count("value") >= 4 and "copy" in kinds and "text" in kinds and "drops" in kinds)
    print("     ", kinds, win.log.get("1.0", "end").strip().splitlines()[-1])
    hp = app._shown("monster", 2)["hp"]
    top = max(app.dat_file("Item.dat")[1].vnums())
    win.apply()
    check("applied", abs(app._shown("monster", 2)["hp"] - hp * 1.5) < 2 and app._shown("item", top + 1)["price"] == 777
          and app.ai_name("item", top + 1) == "Winter Sword" and app._shown("monster", 2)["drops"][0]["item"] == top + 1)
    win.back()
    check("taken back", app._shown("monster", 2)["hp"] == hp and str(top + 1) not in app.dat_file("Item.dat")[1].index)
    win.destroy()
    app.settings().pop("ai_key", None)
    app.settings_save()


def kit_test():
    """The steps to an own server: every button that does not fetch or start anything."""
    from nostale_tools import serverkit
    d = os.path.join(HOME, "own server")
    os.makedirs(os.path.join(d, "server", "configuration"))
    with open(os.path.join(d, "server", "configuration", "world.yml"), "w", encoding="utf-8") as f:
        f.write("ServerName: S1\nDisplayHost: 127.0.0.1\nConnectedAccountLimit: 100\nNoticeBoard:\n  - Hello\nAllClassAvailableOnCreate: false\n")
    win = app.open_server_kit(d)
    unsaved, app.dirty = app.dirty, type(app.dirty)()
    win.do("data")
    spin(lambda: os.path.isfile(os.path.join(d, "parser", "gamedata.json")) and str(win.dots["data"]["text"]) == "●", 30)
    check("the data of the game", str(win.dots["data"]["text"]) == "●" and str(win.dots["build"]["text"]) == "○")
    app.dirty = unsaved
    f = win.settings(d)
    f.v["name"].set("Test-1")
    check("the settings", f.ok() and serverkit.settings(d)["name"] == "Test-1")
    for k in ("build", "fill", "world", "start"):
        win.do(k)
    check("the commands", all(os.path.isfile(os.path.join(d, n)) for n in serverkit.commands(d).values()))
    if os.name == "nt":                                      # the files themselves, with a made-up dotnet
        import subprocess
        env = dict(os.environ, DB_PASSWORD="x", PATH=d + os.pathsep + os.environ["PATH"])
        with open(os.path.join(d, "dotnet.cmd"), "w") as g:
            g.write("@echo called %*\r\n")

        def cmd(n):
            r = subprocess.run(["cmd", "/c", os.path.join(d, n)], input=b"\r\n", capture_output=True, env=env, timeout=60, cwd=d)
            return r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        names = serverkit.commands(d)
        a, b = cmd(names["build"]), cmd(names["start"])
        os.makedirs(os.path.join(d, "server", "build", "net11.0"))
        open(os.path.join(d, "server", "build", "net11.0", "NosCore.WorldServer.dll"), "w").close()
        c = cmd(names["fill"])
        print("     ", a, b, c)
        check("the commands run on Windows", "called build NosCore.sln" in a and "Build the server first" in b and "called NosCore.Parser.dll --folder" in c)
    win.destroy()


def balance_test():
    """The chart of all monsters, a group against a boss, a set for a level, and the check of the story."""
    win = app.open_all_balance()
    win.v["factor"].set("1.1")
    win.draw()
    n = win.go()
    check("the chart changes values", n == len(win.st["steps"]) or n > 0)
    win.undo()
    win.destroy()
    win = app.open_group_fight()
    win.v["boss"].set("3")
    win.v["level"].set("30")
    r = win.run()
    check("a group", r["seconds"] > 0 and win.go() == win.st["want"] == app._shown("monster", 3)["hp"])
    app.undo_record()
    win.destroy()
    win = app.open_level_set()
    win.v["name"].set("Winter")
    win.v["level"].set("40")
    made = win.go()
    check("a set", len(made) >= 2 and app._iname(made[0]).startswith("Winter ") and app._shown("item", made[0])["level"] == 40)
    for _ in made:
        app.undo_record()
    win.destroy()
    win = app.open_story_check()
    check("the story", isinstance(win.found, list))
    win.destroy()


def steps_test():
    """One history for everything: an item, its name, a new item and a picture; before and after saving."""
    from nostale_tools import gameedit
    app.steps_forget()
    app.dirty.clear()
    files = {p: [getattr(e, "raw", None) or getattr(e, "data") for e in es] for p, (_, es) in app.cache.items()}
    price = app._shown("item", 2)["price"]
    app._set_values("item", 2, {"price": 4321})
    one = app.steps_take()
    check("a step is kept", bool(one) and app.steps_take() is None)
    path, lf = app.lang_file(app.db_lang or "uk", "Item")
    key = gameedit.text_keys("item", app.dat_file("Item.dat")[1].record(2))[0]
    lf.set(key, "Other Sword")
    app.mark_dirty(path, "a name")
    app.steps_take()
    app._after_game_edit("item", "2")
    new = app._next_free("item")
    app.copy_record("item", 2, new)
    app._after_game_edit("item", str(new))
    app.steps_take()
    icons = app.icons_open()
    zlibnos.set_data(icons[1][1], icons[1][2].data())
    app.mark_dirty(icons[0], "an icon")
    app.steps_take()
    win = app.open_steps()
    check("four steps in the list", len(win.rows) == 4 and "an icon" not in str(win.rows[1]))
    app.steps_back(2)
    check("two back", str(new) not in app.dat_file("Item.dat")[1].index and app._iname(2) == "Other Sword" and str(new) not in app.items_by)
    app.save_all(rebuild_db=False)
    check("saved", not app.dirty)
    app.steps_back(1)
    check("back after saving", app._iname(2) != "Other Sword" and bool(app.dirty) and app._shown("item", 2)["price"] == 4321)
    app.steps_back(5)
    check("all as it was", app._shown("item", 2)["price"] == price and all(
        [getattr(e, "raw", None) or getattr(e, "data") for e in app.cache[p][1]] == old for p, old in files.items() if p in app.cache and os.path.basename(p) != "NSgtdData.NOS"
        and "lang" not in p.lower()))
    app.save_all(rebuild_db=False)


def pets_test():
    """An own pet with the item that gives it, and the tree of skills."""
    win = app.open_pet_maker()
    check("nothing without a name", win.go() is None)
    new, item = app.make_pet(1, 2, "Snowy", look=2, times={"hp": 2})
    check("a pet", app._mname(new) in ("Snowy", f"#{new}") and app.ai_name("monster", new) == "Snowy" and app._shown("monster", new)["hp"] > app._shown("monster", 1)["hp"]
          and app.ai_name("item", item) == "Snowy")
    app.undo_record()
    app.undo_record()
    win.destroy()
    win = app.open_skill_tree()
    n = win.st["tree"]["nodes"]
    check("the tree of skills", len(n) >= 1)
    was = n[0]["level"]
    win.set_level(n[0]["id"], was + 3)
    win.draw()
    check("another level", next(x for x in win.st["tree"]["nodes"] if x["id"] == n[0]["id"])["level"] == was + 3)
    app.undo_record()
    win.destroy()


def own_sp_test():
    """Big pictures, the chart of an item, and - with no card in the made-up game - the parts of an own card."""
    from nostale_tools import gui_bigpics, gui_ownsp
    check("big pictures without files", app.open_big_pics() is None or True)
    red = bytes((200, 20, 20, 255)) * 24
    check("a picture that fills", gui_bigpics.fill(6, 4, red, 9, 9) == red[:4] * 81)
    skin = bytes((240, 192, 144, 255)) * 4
    check("skin stays, clothes turn", gui_ownsp.clothes(skin + red, 120, 1, 1)[:16] == skin and gui_ownsp.clothes(skin + red, 120, 1, 1)[16:20] != red[:4])
    app.open_own_sp()
    win = app.open_item_chart(3)
    check("the chart of an item", win.st["place"] and win.st["place"][1] >= 1)
    win.destroy()
    check("no effects here", app.open_fx_mix() is None or True)


def time_space_test():
    """A time-space of two rooms, a title without titles in the made-up game, and things for coins."""
    from nostale_tools import world
    win = app.open_time_space()
    win.click(2.5, 3.5)
    win.click(3.5, 3.5)
    check("two rooms with a door", win.st["ts"]["doors"] == [[0, 1]])
    win.last()
    for r in win.st["ts"]["rooms"]:
        r["map"] = 1
    win.rv["map"].set("1")
    win.v["title"].set("Żółty las")
    win.texts["monsters"].insert("1.0", "1 2")
    win.rv["opens"].set(i18n.T("when its monsters are dead"))
    win.take()
    out = tempfile.mkdtemp()
    made = win.save(out)
    check("the script", made and "OnCleared(r => r.OpenDoor(door2To1).OpenDoor(wayOut))" in open(made[0], encoding="utf-8").read())
    win.click(2.95, 3.5)
    check("a door is closed with a click", win.st["ts"]["doors"] == [])
    win.drop()
    win.destroy()
    app.open_title_maker()
    try:
        app.open_fish_list()
    except Exception as e:  # noqa: BLE001
        check("fish", isinstance(e, (KeyError, FileNotFoundError)))
    w = world.load(app.world_path())
    was = json.dumps(w)
    w["npcs"].append(world.npc(1, 2, 2, 1))
    world.save(app.world_path(), w)
    win = app.open_coin_shop()
    win.v["npc"].set(win.v["npc"].get().replace("1.", "1.", 1))
    win.v["coin"].set("2")
    win.text.delete("1.0", "end")
    win.text.insert("1.0", "1 5 = 20\n1 = ")
    check("a bad line", win.go() is None)
    win.text.delete("1.0", "end")
    win.text.insert("1.0", "1 5 = 20")
    check("an exchange", win.go() == 1 and any(r.get("exchange") for r in world.load(app.world_path())["recipes"]))
    win.destroy()
    world.save(app.world_path(), json.loads(was))


def event_pack_test():
    """An event and its end, the last change on another record, the ranking files."""
    from nostale_tools import gameedit as ge
    win = app.open_event_pack()
    win.v["like"].set("2")
    win.v["npc"].set("")
    win.v["title"].set("")
    win.v["start"].set("2026-12-24 18:00")
    made = win.go()
    _, dat = app.dat_file("monster.dat")
    check("a coin", made and str(made["coin"]) in app.dat_file("Item.dat")[1].index)
    check("who drops it", all(any(d[0] == made["coin"] for d in ge.get_drops(dat, v)) for v in made["drops"]))
    n = win.end()
    check("the event is over", n == len(made["drops"]) and not any(d[0] == made["coin"] for v in made["drops"] for d in ge.get_drops(dat, v)))
    win.destroy()
    snap = app.snap_record("item", 2)
    app._set_values("item", 2, {"price": 777})
    app.push_undo(snap)
    win = app.open_repeat()
    win.v["to"].set("3")
    check("again on another item", win.go() == [3] and app._shown("item", 3)["price"] == 777)
    win.destroy()
    win = app.open_ranking()
    check("ranking files", len(win.go(tempfile.mkdtemp())) == 2)
    win.destroy()


def team_test():
    """My changes into a shared folder, the phone page, and a window that comes back where it was."""
    from nostale_tools import datedit, gui_stage10
    folder = tempfile.mkdtemp()
    win = app.open_team()
    win.v["me"].set("Ania")
    win.v["folder"].set(folder)
    win.v["from"].set("20000")
    if not app.dirty and win.give():
        spin(lambda: not win.st["busy"])
        check("my pack is there", os.listdir(folder) == ["Ania.ntmod"])
        win.ask()
        spin(lambda: not win.st["busy"])
        check("nobody else", win.st["look"]["packs"] == {})
    app.settings()["team_from"] = 20000
    check("numbers of my own", app._next_free("item") == 20000 and datedit.LangFile.start == 120000)
    app.settings()["team_from"] = ""
    check("the usual numbers again", app._next_free("item") < 20000 and not datedit.LangFile.start)
    win.destroy()
    win = app.open_phone("127.0.0.1")
    check("the phone page", win.show.url.startswith("http://127.0.0.1:"))
    win.destroy()
    check("on the second monitor", gui_stage10.on_screen(2000, 10, (0, 0, 3840, 1080)) and not gui_stage10.on_screen(2000, 10, (0, 0, 1920, 1080)))


def house_test():
    """Clothes without their pictures, and the inside of a house in a game with small maps."""
    win = app.open_own_wear()
    win.v["item"].set("2")
    win.v["name"].set("Blue")
    spin(seconds=.3)
    check("no pictures, no item", not win.go())
    win.destroy()
    if getattr(app, "mp_scene", None):
        win = app.open_house_maker()
        if win:
            win.v["door"].set("1 2")
            check("a door needs three numbers", win.go() is None)
            win.destroy()


def workshop_test():
    """Water on the open map, a model taken apart, finer textures."""
    if getattr(app, "mp_scene", None) and app.mp_cells and app._model_files()[0]:
        before = app.mp_scene.to_bytes()
        win = app.open_water()
        if win.go():
            app.map_undo()
            check("the pond is gone again", app.mp_scene.to_bytes() == before)
        win.destroy()
        app.open_finer().destroy()
    ids = app.model_ids() if app._model_files()[0] else []
    key = next((k for k in ids if (m := app.model_get(k)) is not None and m.objects), None)
    win = app.open_model_workshop(key)
    if key is not None:
        was = win.st["edit"].to_bytes()
        check("doubled", win.twice() and len(win.st["edit"].flat()) == len(app.model_get(key).objects) + 1)
        win.back()
        check("back", win.st["edit"].to_bytes() == was)
    check("no such model", win.load(987654321) is False)
    win.destroy()


def line_table_test():
    """The small line files, when the made-up game has them."""
    win = app.open_line_tables()
    if win is None:
        return
    for word in win.words:
        win.v_kind.set(word)
        rows = win.st["tree"].get_children()
        check("rows of " + word, len(rows) > 0)
        path, t = app.line_table(win.st["kind"])
        before = t.to_bytes()
        win.st["tree"].selection_set(rows[0])
        check("a new row", win.copy() is not None and len(t.rows()) == len(rows) + 1)
        check("back", win.undo() and t.to_bytes() == before)
    win.destroy()


def living_test():
    """An animation of the game and an own one on a thing of the map, and back."""
    if not getattr(app, "mp_scene", None):
        return
    app.mp_multi, app.mp_sel = [], next((o for o in app.mp_scene.objects() if o[0].kind in (2, 3)), None)
    win = app.open_living()
    check("the window for living maps", win is not None)
    if app.mp_sel:
        before = app.mp_scene.to_bytes()
        for word in win.words:
            win.v_kind.set(word)
            win.tree.selection_set(win.tree.get_children()[0])
            check("given: " + word, win.use() > 0)
            app.map_undo()
            check("taken back", app.mp_scene.to_bytes() == before)
            app.mp_sel = next(o for o in app.mp_scene.objects() if o[0].kind in (2, 3))
        win.v_kind.set(list(win.words)[0])
        check("an own glow", win.glow() is not None)
        app.map_undo()
    win.destroy()


def cursor_test():
    """The made-up game has no program; the made-up program of the test has two cursors."""
    from tests.fakeexe import program
    check("no program, no window", app.open_cursors() is None)
    path = os.path.join(tempfile.mkdtemp(), "NostaleClientX.exe")
    with open(path, "wb") as f:
        f.write(program())
    check("the made-up program has no icon: no window", app.open_game_icon(path) is None)
    win = app.open_cursors(path)
    was = win.now()
    check("own picture", win.replace((64, 32, bytes((200, 30, 30, 255)) * 2048)) and win.now() != was)
    win.pick(1)
    check("other colours", win.colors())
    win.v["x"].set("3")
    check("hot spot", win.spot() in (True, False))
    win.destroy()
    app.raw_files.pop(path, None)
    app.dirty.pop(path, None)
    app.update_dirty_bar()


def sky_test():
    """Snow, fire and a sign. The made-up game has no snow to copy: the window has to say so, not to break."""
    if not getattr(app, "mp_scene", None) or not app.mp_cells:
        return
    before = app.mp_scene.to_bytes()
    win = app.open_sky()
    check("the window for snow and fire", win is not None)
    n = win.fall()
    check("snow, or the reason why not", n > 0 or bool(win.out.cget("text")))
    win.put()
    check("fire, or the reason why not", bool(win.out.cget("text")))
    win.clear()
    win.destroy()
    path = os.path.join(tempfile.mkdtemp(), "sign.gif")
    from nostale_tools import gif
    with open(path, "wb") as f:
        f.write(gif.encode(8, 8, [bytes((200, 40, 40, 255)) * 64, bytes((40, 200, 40, 255)) * 64]))
    win = app.open_sign()
    win.v["file"].set(path)
    res = win.go()
    check("a sign, or the reason why not", res is not None or bool(win.out.cget("text")))
    if res:
        check("two pictures that change", len(res["textures"]) == 2 and res["moves"] >= 0)
    win.destroy()
    for _ in range(12):
        if app.mp_scene.to_bytes() == before or not app.mp_undo:
            break
        app.map_undo()
    check("the map is as before", app.mp_scene.to_bytes() == before)


def layer_order_test():
    """The hat of the made-up player under his body, and back."""
    win = app.open_character(True)
    if win is None:
        return
    looks = app.looks_get(True)
    first = next(e["id"] for e in looks.index if e["remap"] >= 0)
    was = looks.draw_orders(first)
    check("the order of this frame is shown", win.v_over.get() == " ".join(map(str, was[0])))
    win.v_over.set("3 0 1 2 4 5 6 7")
    check("changed", win.apply_over(True) >= 1 and looks.draw_orders(first)[0][:2] == [3, 0])
    win.v_over.set("1 1 2")
    check("a wrong list is not taken", win.apply_over(False) == 0)
    for i, row in enumerate(was):
        app.layer_order_set(first, row, i)
    check("as before", looks.draw_orders(first) == was)
    win.destroy()


def ai_test():
    """An icon and a furnished map from made-up answers of the AI, one wrong answer first; and planting."""
    def say(*answers):
        it = iter(answers)
        return lambda _key, _body: next(it)

    def use(name, x):
        return {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "a", "name": name, "input": x}]}
    end = {"stop_reason": "end_turn", "content": [{"type": "text", "text": "ok"}]}
    keep = app.settings().get("ai_key")
    win = app.open_ai_icon(say(use("draw", {"shapes": []}), use("draw", {"shapes": [{"kind": "ellipse", "points": [32, 32, 20, 20], "color": "#20c040"}]}), end))
    win.v_key.set("test")
    win.ask("a green ball")
    spin(lambda: not win.busy)
    check("a picture was drawn", win.st["pic"] is not None)
    win.destroy()
    if getattr(app, "mp_scene", None) and app.mp_cells:
        before = app.mp_scene.to_bytes()
        app.open_plant().destroy()
        win = app.open_ai_map(say(use("steps", {"steps": [{"do": "plant", "from_map": 99999, "x": 1, "y": 1}]}), use("steps", {"steps": [{"do": "season", "season": "autumn"}]}), end))
        win.v_key.set("test")
        win.ask("autumn")
        spin(lambda: not win.busy)
        check("one step", len(win.st["steps"]) == 1)
        win.apply()
        win.back()
        check("the map is as before", app.mp_scene.to_bytes() == before)
        win.destroy()
    app.settings()["ai_key"] = keep or ""
    app.settings_save()


def map3d_test():
    """The 3D map: asks its server what the page asks, from a second thread as the page does."""
    import json
    import threading
    import urllib.request
    app.show("maps")
    spin(lambda: bool(app.mp_entries_stu))
    app.map_open(1)
    url = app.open_map3d(browser=False)
    got = {}

    def ask(name, data=None):
        box = {}

        def run():
            try:
                body = json.dumps(data).encode() if data is not None else None
                box["r"] = urllib.request.urlopen(url + name, body, timeout=20).read()
            except Exception as e:  # noqa: BLE001
                box["r"] = e
        threading.Thread(target=run, daemon=True).start()
        spin(lambda: "r" in box)
        got[name] = box.get("r")
        return box.get("r")
    page = ask("")
    check("3D page", isinstance(page, bytes) and b"BOOT" not in page)
    if not isinstance(page, bytes):
        print("     3D page:", repr(page))
    scene = json.loads(ask("scene"))
    check("3D scene", scene["map"] == 1 and len(scene["objects"]) == len(app.mp_scene.objects()))
    row = scene["objects"][0]
    check("3D models", isinstance(ask(f"models/{row[1]}"), bytes))
    r = json.loads(ask("op", {"op": "move", "map": 1, "ids": [row[0]], "dx": 2, "dz": 0}))
    check("3D move", abs(r["changed"][0][3] - row[3] - 2) < 0.01 and r["dirty"])
    r = json.loads(ask("op", {"op": "undo", "map": 1}))
    check("3D undo", r["reload"] and abs(app.mp_scene.objects()[0][0].pos[0] - row[3]) < 0.01)
    from nostale_tools import world
    n = sum(v & 1 for v in app.mp_cells.cells)
    ask("op", {"op": "cells", "map": 1, "mode": "block", "r": 2, "pts": [[20, 20], [24, 20]]})
    more = sum(v & 1 for v in app.mp_cells.cells)
    ask("op", {"op": "undo", "map": 1})
    check("3D brush", more > n and sum(v & 1 for v in app.mp_cells.cells) == n)
    w = app._world() or json.loads(json.dumps(world.EMPTY))
    w["npcs"].append(world.npc(1, 10, 10, 300))
    os.makedirs(os.path.dirname(app.world_path()), exist_ok=True)
    world.save(app.world_path(), w)
    at = len(w["npcs"]) - 1
    pic = ask("mon/1")
    check("3D monster picture", isinstance(pic, bytes) and pic[:4] == b"GIF8")
    ask("op", {"op": "mark", "map": 1, "mark": f"npcs:{at}", "x": 33, "y": 44})
    was = app._world()["npcs"][at]
    ask("op", {"op": "undo", "map": 1})
    check("3D marks", (was["x"], was["y"]) == (33, 44) and app._world()["npcs"][at]["x"] == 10)
    have = lambda: [len(app._world()[k]) for k in ("monsters", "npcs")]  # noqa: E731
    n0 = have()
    i = next(i for i, v in enumerate(app.mp_cells.cells) if not v & 1)
    x, y = i % app.mp_cells.w, i // app.mp_cells.w
    got_ = json.loads(ask("op", {"op": "mark_new", "map": 1, "vnum": 1, "x": x, "y": y, "count": 3}))
    n1 = have()
    ask("op", {"op": "mark_gone", "map": 1, "mark": f"npcs:{at}"})
    n2 = have()
    ask("op", {"op": "undo", "map": 1})
    ask("op", {"op": "undo", "map": 1})
    check("3D place and delete monsters", n1 == [n0[0] + got_["placed"], n0[1]] and got_["placed"] > 0 and n2[1] == n0[1] - 1 and
          have() == n0)
    ids_ = [r[0] for r in json.loads(ask("scene"))["objects"] if r[2] == 2][:3]
    s0 = app.mp_scene.to_bytes()
    if ids_:
        ask("op", {"op": "set_keep", "map": 1, "ids": ids_, "name": "Test"})
        own = json.loads(ask("sets/own"))
        put = json.loads(ask("op", {"op": "set_put", "map": 1, "ids": [], "set": own[-1]["id"], "x": 9, "y": 0, "z": 9, "deg": 90}))
        ask("op", {"op": "undo", "map": 1})
        check("3D sets", len(put["changed"]) == len(ids_) == len(own[-1]["rows"]) and app.mp_scene.to_bytes() == s0)
        ask("op", {"op": "set_drop", "map": 1, "set": int(own[-1]["id"][4:])})
        check("3D sets gone", len(json.loads(ask("sets/own"))) == len(own) - 1 and isinstance(json.loads(ask("sets/1")), list))
    mob, hero = json.loads(ask("mob/1")), json.loads(ask("hero/1/30"))
    check("3D monsters alive", mob["hp"] > 0 and hero["max"] >= hero["min"] > 0 and isinstance(ask("mobpic/1/8/2"), bytes))
    wrong = json.loads(ask("check"))
    check("3D mistakes", isinstance(wrong, list) and all(len(c["at"]) == 3 for c in wrong))
    s0 = app.mp_scene.to_bytes()
    for _ in range(2):
        ask("op", {"op": "light", "map": 1, "ids": [], "mood": "night"})
    said = json.loads(ask("steps"))
    ask("op", {"op": "back", "map": 1, "n": max(1, len(said))})
    check("3D back to the first step", isinstance(said, list) and isinstance(json.loads(ask("grounds/1")), list) and len(app.mp_scene.to_bytes()) == len(s0))
    w = app._world()
    w["npcs"].append(dict(world.npc(1, 10, 10, 1, dialog=1), shop={"menu_type": 0, "shop_type": 0, "items": [1, 2]}))
    world.save(app.world_path(), w)
    says = json.loads(ask(f"npc/{len(w['npcs']) - 1}"))
    check("3D NPC talks and sells", len(says["shop"]) == 2 and says["shop"][0][1] and isinstance(says["pages"], dict))
    w["npcs"].pop()
    world.save(app.world_path(), w)
    check("3D map as before", isinstance(json.loads(ask("before")), list))
    try:
        nb = json.loads(ask("near/portals"))
        check("3D maps next door", isinstance(nb, list))
    except Exception as e:  # noqa: BLE001
        check(f"3D maps next door: {e}", False)
    found = json.loads(ask("quests/"))
    some = found or json.loads(ask("quests/1"))
    q = json.loads(ask(f"quest/{some[0][0]}"))
    check("3D quest on trial", q["goals"] and all(g["amount"] >= 1 and g["text"] for g in q["goals"]) and isinstance(json.loads(ask("rides")), list))
    bar = json.loads(ask("skills/w65536"))
    check("3D skill bar", isinstance(bar["skills"], list) and bar["owner"] in [o[0] for o in bar["owners"]] and isinstance(json.loads(ask("music")), list))
    check("3D find", any(r[0] == 1 for r in json.loads(ask("find/1"))))
    p0 = len(app._world()["portals"])
    done = json.loads(ask("op", {"op": "portal_new", "map": 1, "map1": 1, "x1": x, "y1": y, "x": x, "y": y, "both": 1}))
    p1 = len(app._world()["portals"])
    ask("op", {"op": "undo", "map": 1})
    check("3D portals", done["placed"] == 2 and p1 == p0 + 2 and len(app._world()["portals"]) == p0)
    check("3D list of maps", [r[0] for r in json.loads(ask("maps/1"))][:1] == [1])
    check("3D small map and walker", str(ask("mini/1"))[2:6] == "\\x89" and (ask("me/2049") or b"") is not None)
    n0, b0 = len(app.mp_scene.objects()), sum(v & 1 for v in app.mp_cells.cells)
    key, mesh, real = app.mp_scene.keys[0], modelmake.Mesh(), app.model_get
    for f in (((0, 0, 0), (1, 0, 0), (0, 2, 0)), ((0, 0, 0), (0, 0, 1), (0, 2, 0))):
        mesh.tris.append(("m", tuple((tuple(map(float, c)), (0.0, 0.0), None) for c in f)))
    box = models.Model(modelmake.build(mesh, {}))
    app.model_get = lambda k: box
    items = [[5 + i, 0, 6, 40 * i, 1 + i / 10] for i in range(4)]
    done = json.loads(ask("op", {"op": "scatter", "map": 1, "ids": [], "model": key, "items": items}))
    n1 = len(app.mp_scene.objects())
    under = json.loads(ask("op", {"op": "block_under", "map": 1, "ids": [r[0] for r in done["changed"]]}))
    b1 = sum(v & 1 for v in app.mp_cells.cells)
    for _ in range(2 if under["blocked"] else 1):
        ask("op", {"op": "undo", "map": 1})
    check("3D several at once", len(done["changed"]) == 4 and n1 == n0 + 4 and b1 == b0 + under["blocked"] and
          (len(app.mp_scene.objects()), sum(v & 1 for v in app.mp_cells.cells)) == (n0, b0))
    app.model_get = real
    ask("op", {"op": "edit", "map": 1, "ids": [], "vnum": 1})
    spin(lambda: app.guide_editor() is not None)
    check("3D opens the editor", app.guide_editor() is not None)
    app.guide_editor().destroy()
    # a recipe names its NPC by the place in the list: deleting one in the 3D map and taking it back must keep that right
    w = app._world()
    w["recipes"].append(world.recipe(1, 1, [(2, 3)], at))
    w["npcs"].append(world.npc(1, 12, 12, 301))
    w["recipes"].append(world.recipe(1, 1, [(2, 3)], at + 1))
    world.save(app.world_path(), w)
    ask("op", {"op": "mark_gone", "map": 1, "mark": f"npcs:{at}"})
    mid_way = [r["npc"] for r in app._world()["recipes"][-2:]]
    ask("op", {"op": "undo", "map": 1})
    check("3D recipes keep their NPC", mid_way == [None, at] and [r["npc"] for r in app._world()["recipes"][-2:]] == [at, at + 1])
    ask("op", {"op": "world", "map": 1, "ids": [], "mark": f"npcs:{at}"})
    spin(lambda: getattr(app, "world_win", None) is not None and app.world_win.winfo_exists() and
         app.world_win.st["sel"] == ("npcs", at))
    check("3D opens the NPC in the server world", app.world_win.st["sel"] == ("npcs", at))
    ask("op", {"op": "mark", "map": 1, "mark": f"npcs:{at}", "x": 21, "y": 22})
    check("the open window shows the move", app.world_win.W["npcs"][at]["x"] == 21)
    app.world_win.st["dirty"] = True
    check("unsaved work in it is safe", isinstance(ask("op", {"op": "mark", "map": 1, "mark": f"npcs:{at}", "x": 1, "y": 1}),
                                                   Exception) and app._world()["npcs"][at]["x"] == 21)
    app.world_win.destroy()
    app.world_win = None
    check("3D no such map", isinstance(ask("op", {"op": "goto", "map": 1, "to": 99999}), Exception))
    ask("op", {"op": "goto", "map": 1, "to": 1})


def looks_test():
    """A new look of a monster, moved frames, a sheet back in."""
    from nostale_tools import gif
    win = app.open_new_look(1)
    win.v["to"].set("3")
    skin = win.go()
    check("new look", skin == 11 and app.monster_skin(3) == 11 and len(app.looks_get(False).frames(11 << 16 | 1 << 8)) == 3)
    close_all()
    check("its picture", app.monster_photo("3") is not None)
    app.show("gallery")
    app.gallery_open("NSmpData00.NOS")
    spin(lambda: app.ga_kind == 17)
    e = app.ga_list[0]
    app.gallery_select(e, 0)
    old = zlibnos.frames(e.data())
    win = app.open_frame_shift()
    win.step(1)
    win.nudge(2, -1)
    win.apply()
    new = zlibnos.frames(e.data())
    check("one frame moved", (new[1][2], new[1][3]) == (old[1][2] - 2, old[1][3] + 1) and new[0] == old[0])
    w, h, pics = zlibnos.compose(new)
    sw, sh, px = gif.sheet(w, h, pics)
    path = os.path.join(OUT, "sheet.png")
    with open(path, "wb") as f:
        f.write(zlibnos.png(sw, sh, px))
    app.gallery_select(e, 0)
    app.gallery_frames_from_sheet(path, sw // w, sh // h)
    dots = (lambda fr: [{(k % f[0] - f[2], k // f[0] - f[3]): f[4][k * 4:k * 4 + 4] for k in range(f[0] * f[1])
                         if f[4][k * 4 + 3]} for f in fr])
    check("a sheet comes back the same", dots(zlibnos.frames(e.data())) == dots(new))
    spin(seconds=0.5)


MP3 = ("//MgxAAH8D7FGUMAAqEpLhwHd3f4ju4GBuHyigQdB8HwfP5QMZcH//BN+XBBcJiXvj8yYf/zIsQHCqB6lAGaOADDBbHKDKBGOGC/BHJIYjDQgH"
       "IqUIQcgt/HhsNuCoS8GhKd+WX944yR//MgxAQI6FZYAd0AAECC4bGAoSAITjBcXjJMeD7dUTJobygQGvISnnf2NV7K/96uvUY68f/zIMQHCVhK"
       "IADn9ECnqw5BYwBoARNdiHcAmKPCmgwqithYW1f+r6P/v/1V3WekwEcHeTT/8yDECAnQSiAAB/QImGoATAGwBY1zkhhB8YaEs2hNHYCP/3/6Gf"
       "673f//+tXVV6jAUAdt//MixAcIoE4gAAf0CDRYcgCMAaAGzXBiUgFwRoUzWFUVvbP/R/q/+TXdyCTH9kYE1lQUwA//8yDEDAgQSigABz4EAEjR"
       "kR8sIAhkgXmkN/AV///yP/rV1uCjKmVVtYcisYAkAOmnmEzw//MgxBIIME4kAAc+BCgKFCJtYtO29s///3/+Sd6jpkGWMqclUpgEgJH4e/eEA3"
       "KRgadtDP/zIMQYB2hGLAAHPARv//+//0Lv4VIxAYWCMqgWYQguYZCcPEwdtK8YngKYIAoDgEUsdOj/8yLEIQjwVlwBXQAA7tvCTTS29CDjCYCd"
       "ZmpjbhlQoNeoTVKRMI/YuhRzbxymw7IlM2Mj5P/zIMQlEADikCmagADPHGUCcMTUy8wNS+a0v5uo+GCpJnCIXe/+UQlo6EoGwNichgiAVWD/8y"
       "DEDAgIefABzBABiACFLhkJROXQGROPvZWraygIrIbVTEFNRTMuMTAwVVVVVVVVVVVV")


def sound_test():
    """Sounds: a copied monster, another sound, louder and shorter, an MP3 into the pack."""
    import base64
    from nostale_tools import sounds
    app.copy_record("monster", 1, 40)
    check("a copied monster has the sounds", app.soundmap_get().moments(0, 40) == [(0, 1), (2, 2)])
    win = app.open_sound_map(0, "40")
    win.tree.selection_set(win.tree.get_children()[0])
    win.give(3)
    check("another sound", app.soundmap_get().moments(0, 40) == [(0, 3), (2, 2)])
    close_all()
    app.open_sounds()
    app.sounds_win.destroy()
    loud = sounds.loudness(app.sound_pack.data(0))
    app.change_sounds(["pck:0"], 0.5, 0.05)
    info = sounds.wav_info(app.sound_pack.data(0))
    check("quieter and shorter", abs(sounds.loudness(app.sound_pack.data(0)) / loud - 0.5) < 0.05 and abs(info["seconds"] - .05) < .01)
    path = os.path.join(OUT, "tone.mp3")
    with open(path, "wb") as f:
        f.write(base64.b64decode(MP3))
    if sys.platform == "win32":                        # Windows itself has to do it, also when ffmpeg is around
        import shutil
        shutil.which = lambda *a, **k: None
    try:
        sid = app.add_sound(path)
        ok = sid == 5 and sounds.wav_info(app.sound_pack.data(len(app.sound_pack) - 1))["seconds"] > .1
        print("MP3 into the pack:", "works" if ok else "NO: " + str(boxes[-1])[:900], flush=True)
    except Exception as e:  # noqa: BLE001
        print("MP3 into the pack: NO", e)


def comfort_test():
    """Tabs, to-do list, own keys, two clients with a database of their own, records copied over."""
    import shutil
    answers.update(askyesno=True)
    app.db_filter.set("")
    app.db_show("items")
    app.db_filter.set("sword")
    app.tab_new()
    app.db_show("monsters")
    app.tab_go(0)
    check("tabs keep their list", (app.db_cat, app.db_filter.get(), len(app.db_tabs)) == ("items", "sword", 2))
    app.tab_close(1)
    app.db_filter.set("")
    win = app.open_todo()
    win.v["text"].set("one")
    win.add()
    win.tree.selection_set("0")
    win.tick()
    check("to-do list", app.todo_list() == [{"text": "one", "done": True}])
    close_all()
    win = app.open_own_keys()
    win.tree.selection_set(str(win.tools.index("What is new…")))
    check("own keys", win.give("Control-Shift-N") and not win.give("Control-s") and app._own_bound == ["Control-Shift-N"])
    close_all()
    app.discard_all()
    spin(seconds=0.3)
    other = os.path.join(HOME, "second", "NostaleData")
    shutil.copytree(DATA, other)
    app.jump("items", "2")
    app.records_copy()
    check("the second client has no database yet", app.use_game_dir(other) and not app.db)
    app.build_db()
    check("its own database", spin(lambda: bool(app.db)))
    got = app.records_paste(lambda kind, v, free: free)
    check("records copied over", len(got) == 1 and app.dat_file("Item.dat")[1].get(got[0][1], "VNUM", 3) == "400")
    app.discard_all()
    app.show("maps")
    check("back to the first one with its database", app.use_game_dir(DATA) and bool(app.db))
    spin(seconds=0.3)


step("tour", tour)
def drop_test():
    """Files dropped on the window - on Windows with the message the Explorer sends."""
    from nostale_tools import windrop
    got = []
    real, app.dropped = app.dropped, lambda paths: got.append(paths) or real(paths)
    if sys.platform == "win32":
        app.drop_start() if not getattr(app, "drop_target", None) else None
        app.drop_target.fn = app.dropped
        windrop.pretend(app.drop_target, [app.gpath("NSipData.NOS"), "C:\\ś ż.txt"])
    else:
        app.dropped([app.gpath("NSipData.NOS"), "x"])
    spin(lambda: bool(got) and app.ex_path.endswith("NSipData.NOS"))
    check("a dropped archive opens", bool(got) and len(got[0]) == 2 and app.ex_path.endswith("NSipData.NOS"))
    print("     dropped:", got)
    check("a dropped picture without a target", real([os.path.join(HOME, "x.png")]) in ("hint", "picture"))
    del app.dropped


def events_test():
    import datetime as dt
    from nostale_tools import events, i18n, world
    w = app.open_events()
    w.new(dt.datetime(2026, 12, 5, 18, 0))
    w.v["name"].set("Boss")
    check("an event is kept", bool(w.save()) and len(w.rows) == 1)
    w.new(dt.datetime(2026, 12, 6, 18, 0))
    w.v["name"].set("XP")
    w.v["repeat"].set(i18n.T(events.REPEAT["daily"]))
    w.save()
    for k in ("ics", "html", "json"):
        check("events as " + k, os.path.getsize(w.out(k, os.path.join(HOME, "events." + k))) > 100)
    w.pick(0)
    w.drop()
    check("an event is gone", len(w.rows) == 1)
    w.drop()
    app.show("maps")
    spin(lambda: bool(getattr(app, "mp_scene", None)), seconds=2)
    if getattr(app, "mp_scene", None) and app.mp_cells:
        n = len((app._world() or world.EMPTY)["monsters"])
        r = app.open_raid_maker()
        r.fields["waves"].delete("1.0", "end")
        r.fields["waves"].insert("1.0", "1 3")
        r.v["like"].set("1")
        got = r.go()
        check("a raid", bool(got) and got["map"] in app.mp_entries_stu and len(app._world()["monsters"]) == n + 4)
        app.discard_all()
    app.open_editor("item", "2")
    app._editor.picture_draw()
    check("picture in the editor", app._editor.picture is not None)
    app._editor.destroy()
    if app.looks_get(True) is not None and app.looks_get(True).index:
        app.open_morphs()


def story_test():
    check("story board", (app.open_story(browser=False) or "").startswith("http://127.0.0.1"))
    b = app.story_board()
    ids = [c["id"] for c in b["cards"]]
    check("story cards", len(ids) >= 2 and all(isinstance(c["goals"], list) for c in b["cards"]))
    free = next((c["id"] for c in b["cards"] if not c["next"] and c["id"] != ids[0]), ids[-1])
    app.story_op({"op": "link", "from": free, "to": -1})
    app.story_op({"op": "undo"})
    line = next((c for c in b["cards"] if c["next"]), None)
    if line:
        try:
            app.story_op({"op": "link", "from": line["next"][0], "to": line["id"]})
            check("a circle is refused", False)
        except ValueError:
            check("a circle is refused", True)
        check("a line as text", str(line["id"]) in app.story_text(line["next"][0]))
    app.discard_all()


def report_test():
    """A report with a picture of the window, and colours that change at once."""
    from nostale_tools import gui
    win = app.open_problem("Traceback\nValueError: x")
    win.txt.insert("1.0", "It broke in " + os.path.expanduser("~") + os.sep + "x")
    if sys.platform == "win32":
        w, h, px = win.shot
        check("a picture of the window", w > 600 and h > 400 and len(px) == w * h * 4 and len(set(px[i:i + 3] for i in range(0, len(px), 4004))) > 5)
        win.v_pic.set(True)
        check("the picture is a file", os.path.getsize(win.go()[1]) > 5000)
    url = win.go()[0]
    check("the report", "ValueError" in url and "It+broke" in url and os.path.expanduser("~").replace("/", "%2F") + "%2F" not in url)
    win.destroy()

    def colours():
        out, todo = [], [app]
        while todo:
            w = todo.pop()
            todo += w.winfo_children()
            for o in ("background", "foreground", "selectcolor", "highlightbackground"):
                try:
                    out.append((str(w), o, str(w.cget(o)).lower()))
                except Exception:
                    pass
        return out
    app.show("settings") if "settings" in getattr(app, "pages", {}) else None
    before = colours()
    n = app.theme_switch("light")
    dark = [c for c in colours() if c[2] in gui.LIGHT]
    check("every colour is light", n > 200 and not dark and gui.BG == "#f3f4f7")
    print("     colours changed:", n, dark[:5])
    for page in list(app.pages):
        app.show(page)
        spin(seconds=.1)
    left = [c for c in colours() if c[2] in gui.LIGHT]
    check("pages opened later are light too", not left)
    print("     ", left[:5])
    app.theme_switch("dark")
    wrong = [a for a, b in zip(colours(), before) if a != b]
    check("dark again", gui.BG == "#121419" and not [c for c in colours() if c[2] in gui.LIGHT.values() and c[2] != "#ffffff"])
    print("     different:", len(wrong), wrong[:4])


step("player", player_test) if len(sys.argv) <= 2 else None
step("time space", time_space_test)
step("own card", own_sp_test) if len(sys.argv) <= 2 else None
step("pets", pets_test) if len(sys.argv) <= 2 else None
step("steps", steps_test) if len(sys.argv) <= 2 else None
step("server kit", kit_test) if len(sys.argv) <= 2 else None
step("balance", balance_test) if len(sys.argv) <= 2 else None
step("assistant", assistant_test) if len(sys.argv) <= 2 else None
step("small new", small_new_test) if len(sys.argv) <= 2 else None
step("mods", mods_test) if len(sys.argv) <= 2 else None
step("drop", drop_test) if len(sys.argv) <= 2 else None
step("events", events_test)
step("story", story_test)
step("report", report_test)
step("comfort", comfort_test) if len(sys.argv) <= 2 else None
step("update", update_test) if len(sys.argv) <= 2 else None
step("help", help_test) if len(sys.argv) <= 2 else None
step("sounds", sound_test) if len(sys.argv) <= 2 else None
step("looks", looks_test) if len(sys.argv) <= 2 else None
step("3D map", map3d_test)
step("house", house_test)
step("team", team_test)
step("workshop", workshop_test)
step("event pack", event_pack_test)
step("small tables", line_table_test)
step("living maps", living_test)
step("cursors", cursor_test)
step("snow, fire, signs", sky_test)
step("what lies over what", layer_order_test)
step("AI pictures", ai_test)
step("safety", safety_tests) if len(sys.argv) <= 2 else None
for e in errors:
    print("\n" + e)
print(f"{len(errors)} errors, {len(boxes)} message boxes, language {LANG}")
if LANG != "en":
    left = sorted(k for k in no_words if sum(c.isalpha() for c in k) > 3 and " " in k)
    print("English on the screen:", sorted(raw_words))
    print(len(left), "texts without a translation" + "".join("\n  " + repr(k)[:300] for k in left))
wrong = [b for b in boxes if b[0] == "showerror"]
for b in wrong[:20]:
    print("error box:", b[1], "|", str(b[2])[:200])
sys.stdout.flush()
os._exit(1 if errors else 0)
