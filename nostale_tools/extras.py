"""Small helpers around the database: favourites, templates, patch notes, the drop table, chart data.

Written from scratch for this project.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import statistics

from . import gameedit
from .datedit import DatFile

FILE_KIND = {"Item.dat": "item", "monster.dat": "monster", "Skill.dat": "skill", "Card.dat": "buff",
             "quest.dat": "quest", "qstprize.dat": "prize", "team.dat": "team", "fish.dat": "fish"}


# ---------------------------------------------------------------- small json stores
def _load(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


class Marks:
    """Favourites and recently opened records of one client: lists of [kind, vnum]."""
    def __init__(self, path: str) -> None:
        self.path = path
        d = _load(path, {})
        self.fav = [tuple(x) for x in d.get("fav", [])]
        self.recent = [tuple(x) for x in d.get("recent", [])]

    def save(self) -> None:
        _save(self.path, {"fav": self.fav, "recent": self.recent})

    def toggle(self, kind: str, vnum) -> bool:
        key = (kind, str(vnum))
        if key in self.fav:
            self.fav.remove(key)
            on = False
        else:
            self.fav.insert(0, key)
            on = True
        self.save()
        return on

    def touch(self, kind: str, vnum, keep: int = 40) -> None:
        key = (kind, str(vnum))
        if key in self.recent:
            self.recent.remove(key)
        self.recent.insert(0, key)
        del self.recent[keep:]
        self.save()


class Templates:
    """Named sets of field values per kind: {kind: {name: {field id: value}}}."""
    def __init__(self, path: str) -> None:
        self.path = path
        self.data = _load(path, {})

    def names(self, kind: str) -> list[str]:
        return sorted(self.data.get(kind, {}))

    def get(self, kind: str, name: str) -> dict:
        return dict(self.data.get(kind, {}).get(name, {}))

    def put(self, kind: str, name: str, values: dict) -> None:
        self.data.setdefault(kind, {})[name] = values
        _save(self.path, self.data)

    def remove(self, kind: str, name: str) -> None:
        self.data.get(kind, {}).pop(name, None)
        _save(self.path, self.data)


# ---------------------------------------------------------------- patch notes
def _values(kind: str, block: str) -> dict:
    """{label: value} of a record given as text."""
    d = DatFile(block.encode("latin-1"))
    if not d.index:
        return {}
    v = next(iter(d.index))
    fields, vals = gameedit.values(kind, d, v)
    out = {}
    for f in fields:
        if f[0] not in vals:
            continue
        x = vals[f[0]]
        if f[2] == "choice" and isinstance(f[5], dict):
            x = f[5].get(x, x)
        elif f[2] == "flag":
            x = "yes" if x else "no"
        out[f[1]] = x
    if kind == "monster":
        try:
            out["Drops"] = ", ".join(f"{i} ({c:g}% ×{a})" for i, c, a in gameedit.get_drops(d, v)) or "none"
        except KeyError:
            pass
    return out


def patch_notes(batches: list[dict], name_of=None, title: str = "Patch notes") -> str:
    """Readable list of what changed, from history batches (oldest first). name_of(kind, vnum) -> name."""
    first: dict = {}          # (file, type, key) -> oldest "old", newest "new"
    for b in batches:
        for ch in b["changes"]:
            k = (ch["file"], ch["type"], ch["key"])
            if k in first:
                first[k]["new"] = ch["new"]
            else:
                first[k] = {"old": ch["old"], "new": ch["new"]}
    sections: dict[str, list[str]] = {}
    texts = 0
    for (file, typ, key), ch in first.items():
        if ch["old"] == ch["new"]:
            continue
        if typ == "line":
            texts += 1
            continue
        kind = FILE_KIND.get(file)
        if not kind:
            sections.setdefault("Other data", []).append(f"- {file}: record {key} changed")
            continue
        nm = (name_of(kind, key) if name_of else "") or ""
        label = f"**{nm}** (#{key})" if nm else f"#{key}"
        head = gameedit.KINDS[kind]["title"] + "s"
        if ch["old"] is None:
            sections.setdefault(head, []).append(f"- New: {label}")
            continue
        if ch["new"] is None:
            sections.setdefault(head, []).append(f"- Removed: {label}")
            continue
        try:
            a, b = _values(kind, ch["old"]), _values(kind, ch["new"])
        except Exception:  # noqa: BLE001
            a, b = {}, {}
        diff = [f"{k} {a[k]} → {b[k]}" for k in b if k in a and a[k] != b[k]]
        sections.setdefault(head, []).append(f"- {label}: " + ("; ".join(diff) if diff else "changed"))
    out = [f"# {title}", ""]
    for head in sorted(sections):
        out += [f"## {head}", *sections[head], ""]
    if texts:
        out += [f"_{texts} texts were changed or added._", ""]
    if len(out) == 2:
        out.append("Nothing changed.")
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- drop table
def drop_table(monsters: DatFile, item_name=None, monster_name=None) -> list[dict]:
    """Every drop of every monster: {item, item_name, monster, monster_name, level, chance, amount}."""
    rows = []
    for v in sorted(monsters.vnums()):
        try:
            drops = gameedit.get_drops(monsters, v)
        except KeyError:
            continue
        if not drops:
            continue
        try:
            level = int(monsters.get(v, "LEVEL", 2))
        except (KeyError, ValueError):
            level = 0
        for item, chance, amount in drops:
            rows.append({"item": item, "item_name": (item_name(item) if item_name else "") or "",
                         "monster": v, "monster_name": (monster_name(v) if monster_name else "") or "",
                         "level": level, "chance": chance, "amount": amount})
    rows.sort(key=lambda r: (r["item"], -r["chance"]))
    return rows


def drops_csv(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(["item", "item name", "monster", "monster name", "monster level", "chance %", "amount"])
    for r in rows:
        w.writerow([r["item"], r["item_name"], r["monster"], r["monster_name"], r["level"], f"{r['chance']:g}",
                    r["amount"]])
    return buf.getvalue()


# ---------------------------------------------------------------- charts
CHARTS = {"hp": ("monster", "Monster HP by level", "hp"), "xp": ("monster", "Monster XP by level", "xp"),
          "price": ("item", "Item price by level", "price")}


def chart_points(kind: str, dat: DatFile, field: str) -> list[tuple[int, int, float]]:
    """(vnum, level, value) of every record that has both."""
    fn = gameedit.KINDS[kind]["fn"]
    out = []
    for v in dat.vnums():
        d = fn(dat.record(v))
        lv, val = d.get("level"), d.get(field)
        if lv is None or val is None or lv <= 0 or val <= 0:
            continue
        out.append((v, int(lv), float(val)))
    return out


def outliers(points: list[tuple[int, int, float]], factor: float = 10.0) -> set[int]:
    """vnums whose value is far from the middle value of their level (and its neighbours)."""
    by: dict[int, list[float]] = {}
    for _, lv, val in points:
        by.setdefault(lv, []).append(val)
    out = set()
    for v, lv, val in points:
        near = [x for d in (-2, -1, 0, 1, 2) for x in by.get(lv + d, [])]
        if len(near) < 4:
            continue
        mid = statistics.median(near)
        if mid > 0 and (val > mid * factor or val < mid / factor):
            out.add(v)
    return out


def newer(latest: str, current: str) -> bool:
    def parts(v):
        out = []
        for x in v.lstrip("vV").split("."):
            out.append(int("".join(c for c in x if c.isdigit()) or 0))
        return out
    return parts(latest) > parts(current)


# Short news of each version, shown once after the program was updated (newest first).
WHATS_NEW = {
    "3.86.1": ['A new map is put on the two small per-map lists of the game, like the map it is made from'],
    "3.86.0": ['A pack can write out what the server has to know as well'],
    "3.85.0": ['A pack tells where to look in the game after it is on',
               'A pack warns when the launcher has put the original files back'],
    "3.84.4": ['The two sides of a sign lie a hair apart, so each is drawn from its own side'],
    "3.84.3": ['Signs: the back side is built the way the game builds faces (it could show the picture twice, mirrored)'],
    "3.84.2": ["Smaller copies of ground pictures keep their colour under see-through parts, as the game's do"],
    "3.84.1": ['Unusual .wav files (24 or 32 bit, float) are turned into plain ones the game can play'],
    "3.84.0": ["A tool finds changed pictures that are written another way than the game's and repairs them"],
    "3.83.0": ["A picture put in place of a game picture keeps that picture's header"],
    "3.82.3": ["Water, ponds and see-through signs carry the same mark as the game's own see-through things"],
    "3.82.2": ["New pictures for the game get the header most of the game's own pictures have"],
    "3.82.1": ["Own ground gets pictures with the same header as the game's ground"],
    "3.82.0": ['Paint trees, grass or stones along a line with the mouse held down'],
    "3.81.0": ['A sign with your own picture is put up with a click in the 3D map'],
    "3.80.0": ['Falling leaves, fireflies and mist over the whole map with one click'],
    "3.79.0": ['Signs stand on two legs; ponds are not stretched and do not glow at night',
               'The 3D map shows the light of the map (night, evening) right away'],
    "3.78.2": ['A softer night for maps: moonlit, brighter and less blue'],
    "3.78.1": ['Another season no longer leaves black patches on the ground in the game'],
    "3.78.0": ['Snow, sparkles and bubbles over the whole map with one click in the 3D map'],
    "3.77.0": ['Fire, smoke and lights are put down with a click in the 3D map',
               'The icon file of the game folder (gficon.ico) gets your logo too'],
    "3.76.0": ['The icon of the game program: your own logo on the desktop and in the taskbar'],
    "3.75.0": ['Player figures are put together as the game does it: the weapon behind the body when the player looks away, and you can change what lies over what'],
    "3.74.1": ['Signs read the right way from the front'],
    "3.74.0": ["Snow, sparkles and bubbles over any map, or taken away - copied from the game's own maps, so players see them",
               'Camp fires, blue fire, smoke and lights at any place or at picked things',
               'Signs with your own picture on a map: a server logo, a notice - a GIF moves in the game',
               'The 3D map turns fire, smoke and glows to the camera, as the game does'],
    "3.73.0": ['Mouse cursors of the game: own pictures or other colours, the moving ones too'],
    "3.72.0": ['Bring maps to life: let water flow, lights glow and pictures change, with the 95 animations of the game or your own',
               'The 3D map now moves what the game moves: falling snow, waterfalls, lamps',
               'Small tables of the game to edit: who gives which quest, tabs of the shops, places on the world map, words of the mini game',
               'The gallery no longer stops the window, and pages you have seen come back at once'],
    "3.71.0": ['Icons from a description, drawn by the AI with your own key',
               'Furnish a map from a description: season, light, ponds, trees and flowers as a list you can untick',
               'Plant trees and flowers of another map on any map',
               'Big maps are drawn faster; short films in the help menu'],
    "3.70.0": ['Ponds that dig themselves into the ground, and waterfalls',
               'A workshop for 3D models: move, turn, enlarge, remove, double and paint pieces, join models',
               'Finer textures for a whole map'],
    "3.69.0": ['The inside of a house in one go: room, doors, furniture and somebody who lives there',
               'Clothes, hats and weapons in your colour as new items'],
    "3.68.0": ['Several people on one mod through a shared folder; you only decide about real clashes',
               'Your database on the phone with a QR code, unsaved changes included',
               'Windows open where you left them, on the second monitor too'],
    "3.67.0": ['A whole event in one go: coin, drops, exchange at an NPC, title, calendar',
               'Your last change on many other records, as a value or in percent',
               'Ranking page of your server: players, families, arena, who is where'],
    "3.66.0": ['Own time-spaces, room by room: monsters, levers, doors, prizes',
               'Own titles for players with colour and bonuses',
               'Things for coins: an exchange at an NPC',
               'Where every fish bites, with level, map and chance'],
    "3.65.0": ['Own specialist cards: looks, icons, effects and skills in your colour',
               'New effects out of pieces of others',
               'Your picture for the login, the loading screens and the portraits',
               'How strong an item is among the others, on a chart'],
    "3.64.0": ['Own pets and partners with the item that gives them',
               'The skills of a class or card as a tree'],
    "3.63.0": ['One history for everything: go back to any step, on every page and even after saving (Ctrl+Shift+Z)',
               'A mod catalogue out of web pages, and a page of its own for every mod',
               'The maps next door around the open map in 3D',
               'Own server: keep copies of the characters and go back to one'],
    "3.62.0": ['Try a quest out inside the 3D map: hunt, talk, get the reward',
               'Walk over the 3D map as any specialist card or mount'],
    "3.61.0": ['Own server from nothing, step by step, with your data and your world',
               'The strength of all monsters on one chart, and one button to even it out',
               'A group against a boss: how long the fight takes and how much healing it needs',
               'A whole set of equipment for a level in one go',
               'Can the story be finished: where a player gets stuck'],
    "3.60.0": ['Assistant: say in your own words what should change, with your own Claude key'],
    "3.59.0": ['Switch any mod on or off, in any order',
               'A launcher for the players of your server: news, mods and start in one button',
               'Winter, spring or autumn on a whole map with one click',
               'Change one frame of an animation, the others follow',
               'The tree of an item: from what and to what',
               'Another colour for the windows and buttons of the game'],
    "3.58.0": ['How long from level 1 to 99: hours per level for every class, with the XP rate of your server.',
               'Save and try it in the game: one entry in the Tools menu saves everything and starts the client of your own server.'],
    "3.57.0": ['3D map: paint the ground with every ground of the game - snow onto a meadow, a path of sand, a field.',
               '3D map: look for mistakes (things that hang in the air, places nobody can reach) and go back to any step.'],
    "3.56.0": ['Story board: all quests of the game as cards on one large sheet, with arrows for what follows. Drag an arrow to another card to change the line; the texts of the NPCs are beside it.',
               'The editor shows the item on a character, or the monster, while you type. Click the picture to turn it.',
               'For your server: a raid in one go and a calendar of events with a page and a calendar file for your players.',
               'All specialist looks, mounts and other transformations side by side.'],
    "3.55.0": ['3D map: NPCs talk and sell. Click one while you walk and see his dialog, page by page, and his shop with icons and prices.',
               '3D map: snow, rain or falling leaves, the map as it was before your changes, and short films of the map.'],
    "3.54.0": ['3D map: monsters come alive. They wander, chase and hit back with the values of the game; fight them with the skills of your class and see XP per hour and drops.',
               '3D map: new shadows from the objects after houses were moved.'],
    "3.53.0": ['3D map, sets: put any building of any map of the game - with its trees, stairs and lamps - on your map with one click, or keep your own sets.',
               '3D map, rows: a fence, wall or road along a line, corner after corner, turned and spaced by itself.'],
    "3.52.0": ['3D map: the walker casts the skills of every class and card - with the real effects and sounds of the game, by click or with the keys 1-9.',
               '3D map: music of the game while you walk.'],
    "3.51.0": ['Report a problem: a window with a picture of the program that you can add; you see everything before you send it yourself on GitHub.',
               'Light and dark colours change at once, without a new start.'],
    "3.50.0": ['3D map: "With what belongs to it" selects a house with its stairs, lamps, garlands and the trees at its walls, so that all of it moves together.',
               '3D map: wipe the shadow that stays on the ground when a house is gone, or paint a new one.'],
    "3.49.0": ['A timeline for animations: every picture is a block, drag it to another place or make it longer with the mouse and watch the result at once.'],
    "3.48.1": ['Fixed: the window with the effects of an item or monster (bonuses and so on) opened the new page of skill effects instead.'],
    "3.48.0": ['See the effects of skills and buffs play in 3D, all 3,553 of them: turn them, slow them down, look at single parts.',
               'Make your own effects: other colours, size and speed, other pictures, and give them to a skill. The old effect stays as it is.'],
    "3.47.0": ['Shop and dialog of an NPC straight from the 3D map: the server world opens with that NPC picked. Fixed: deleting an NPC in the 3D map mixed up which NPC has which recipe, and an open server world window could undo changes made in the 3D map.',
               'Own ground from a height picture: white is high, black is low.'],
    "3.46.0": ['Shape the ground of any map of the game in the 3D map, not only your own: paths and patches follow, trees and houses go up and down with it, and other maps stay as they are.'],
    "3.45.0": ['Double-click a tree in the 3D map to pick all of it, trunk and leaves, and plant more of it with a click - one, or a whole wood.'],
    "3.44.0": ['Decorate your own ground like a map you know: whole trees, bushes and flowers of that map are spread beside the roads, not in the water.'],
    "3.43.0": ['Own ground for a map: hills, ponds and roads from a few numbers, with a walk grid, light and a minimap that fit. Together with New empty map you make a whole map of your own from nothing.',
               'Shape the ground with a brush in the 3D map: raise, lower, smooth, make level. Trees, houses and the walk grid move with it.'],
    "3.42.0": ['A small wood with one click in the 3D map: choose a model, how many, how far apart, and they stand there turned and sized at random. The cells under picked objects can be blocked with one button.',
               'From a monster or NPC picked in the 3D map one button opens its editor, and a portal takes you to the other side.'],
    "3.41.0": ['A small map in the corner of the 3D map: see where you are, click to go there. Save the view as a picture, and choose which class walks over the map.'],
    "3.40.0": ['Make portals in the 3D map: click one end, pick the map, click the other end. The page can also open any other map by its name.'],
    "3.39.0": ['Walk over a map in the 3D view like in the game: click where to go or use W A S D, walls stop you, and portals of the server world take you to the next map.',
               'Put monsters and NPCs on the map in the 3D view: find them by name, choose how many, click. Pick one to copy or delete it.'],
    "3.38.0": ['An example mod made from your own game, step by step: a sword with its own icon, a boss with its own colour that drops it, a place on a map and a pack for friends. One button takes it all back.'],
    "3.37.0": ['Monsters and NPCs of the server world stand in the 3D map with their own moving pictures.'],
    "3.36.0": ['3D map: paint where players can walk with a brush, and drag portals, monsters and NPCs to their place.'],
    "3.35.0": ['Fixed: putting an object outside of the ground moved all shadows of the map in the game.',
               'Turning a whole map turns its minimap and its light too.',
               'Mod packs checked with random changes in every kind of file: what comes out of a pack is exactly what went in.'],
    "3.34.0": ['All maps of your server world on one sheet, joined by their portals; the website for players shows the maps too.',
               'The overview of the maps shows the real minimaps of the game.',
               'The program now takes care of updates and restarts itself without a helper file; every new version is started, installed and updated on a real Windows before it is published.'],
    "3.33.0": ['Mod packs for players: a double-click on a pack opens a small window with one button, in four languages.',
               'Drop files on the window: archives, packs, maps, models, pictures or a game folder.',
               'When a folder is protected by Windows the program says so, and a failed save leaves no half files behind.'],
    "3.32.0": ['Own 3D models: an OBJ or STL file (also from CAD or for 3D printing) becomes a model of the game, with your picture or colour.',
               'Pictures on a model: swap them and see the result on the model at once.',
               'Fixed: textures that repeat on a surface were stretched on many 3D models.'],
    "3.31.0": ['The 3D map moves: windmills, snow and lamps turn as in the game, and the ground has its real light and shadows.',
               'Fixed: about 100 3D models were drawn only in part.',
               'Fixed: weapons show their critical damage; it was missing before and stood on armour.',
               'Fixed: a new level no longer moves the HP, damage and XP that you see in the monster form, and XP can be raised from 0.',
               'Fixed: new pictures and maps from a mod pack were put at the end of the file, where the game may not find them.',
               'NPC dialogs open 30 times faster, and a damaged game file is named with advice.'],
    "3.30.0": ['Help inside the program: rest the mouse on a field to read what it does, words and questions, and guides that show the next button.',
               'The manual is now in English, German and French too.'],
    "3.29.0": ['New after a game update: icons, maps, monsters, models and records in one list, and a notice on the Home page when the game was updated.',
               'Minimap, light and shadows of every map: look, draw new ones, replace. New maps get them too.',
               'A whole map with its models and textures in one file, for another client.',
               'Fixed: textures of about half of the 3D models were the wrong ones, and replaced textures lost their smaller copies.'],
    "3.28.0": ['Comfort: tabs in the database, records edited last on the Home page, a to-do list for your mod, own keyboard shortcuts and larger letters.',
               'Several clients with names: each keeps its own database, and records can be copied from one to the other.'],
    "3.27.0": ['Mod packs: versions with a list of what is new, several pictures, packs that need other packs, several packs joined into one with a say in every clash, the packs on this client, and a finished website for GitHub Pages.',
               'New looks of monsters, who sounds how and new sounds are now part of mod packs. Packs can no longer name files outside the game folder.'],
    "3.26.0": ['Server: portals both ways, NPCs and sellers from templates, zones of monsters that can be changed later, a quest given by an NPC, how long players save for equipment, and everything for the server in one folder.',
               'The website for players now shows maps, shops and where every monster lives.'],
    "3.25.0": ['Sounds: the list shows who plays every sound, and "Who sounds how" gives monsters and skills other sounds. Copied monsters and skills now sound like the original.',
               'Many sounds louder, quieter or shorter at once, MP3 files straight into the sound pack, new sounds, and the music of the maps for your server.'],
    "3.24.0": ['Characters: a new look of a monster in other colours (its own number), all animations of a monster into a folder, clothes side by side, pets and partners.',
               'Animations: frames from one big sheet, and moving frames that jump.'],
    "3.23.0": ['Pictures: an icon from your own PNG (outline, shadow, background), icons that look alike, icon packs, icons of a category into a folder, and the old and new picture under one slider.',
               'Drawing on a picture: select a part, copy, cut, paste, mirror and turn. Your pictures are resized in much better quality.'],
    "3.22.0": ['Effects in words: every item, monster, skill and buff shows what it does in the sentences of the game with the real numbers. Effects can be looked up ("Who has this effect?") and put in by words.',
               'New skill step by step, two classes or specialist cards side by side, all specialist cards with their skills, and buffs nobody gives (Tools - Skills and buffs).'],
    "3.21.0": ['3D map: the open map in its own window with textures, light and fog - fly over it, click, drag, turn, lift, resize, copy, delete and add objects. Same map, same undo and same Save as the flat editor.',
               'Fixed: "turn" on the map page turned objects the wrong way round in the game, and models saved as OBJ were mirrored.'],
    "3.20.0": ['Safer saving: the program asks before closing with unsaved changes, keeps a copy of them every three minutes (offered after a crash), checks every written file, and warns when something else wrote the file meanwhile.',
               'Fixed: a text edited in the Explorer could be overwritten by a later change in the database, and the other way round.'],
    "3.19.1": ['Fixed: map changes could be lost on saving when something else read the same file at that moment, or after changes were discarded or a mod pack was put on.'],
    "3.19.0": ['Quests: lines in order (put in, take out, copy a whole line), a quest like the player sees it, levels without quests, and new quests to talk, collect or go somewhere.',
               'NPC dialogs can be written as simple text, and all of them can be checked at once.',
               'Maps: select with a box, turn and line up a group, favourite objects, light and fog moods, show only trees or houses, numbers of a map, mirrored walk grid.',
               'Fixed: the place a quest points at was read as map, x, y - the game keeps x, y, map. If you changed a quest target with an older version, check it again.'],
    "3.18.0": ['What boxes give (random prizes) can be written, tested and exported for the server.',
               'Items: a series for many levels, costumes for 1 / 7 / 30 days, copying values, +0 to +10, what is missing, and a card as a picture to show.',
               'Monsters: bosses, a whole map moved to a level, a fight, too strong or too weak ones, their skills, one drop everywhere, where to farm and XP per hour.',
               'The Tools menu is sorted into groups, with a search at the top.'],
    "3.17.0": ['Is my mod ready?: everything you changed is checked like a player meets it (names in every language, icons, prices, drops, prizes, monsters, maps), with fixes and a page for the team.',
               'List of your changes for players, made by itself.',
               'Game versions: the game files are kept after every update; compare any two and see where an update touched your own changes.'],
    "3.16.0": ['New quest and new monster step by step, records saved to a file to give to somebody (text numbers fit themselves in).',
               'A skill against monsters, prices that stand out with a suggested price, NPC dialogs as a tree.',
               'Maps: brush up to 30 cells, rectangle, circle and line, and the cell under the mouse always shown.',
               'Animation from a GIF, a Windows installer, update with one click, the database builds twice as fast, the map picture three times.',
               'Simple mode with fewer buttons, and a guide in Polish on the project page.'],
    "3.15.0": ['Edit many records in a table, copy a whole set of records at once (new numbers and names in every language), move a monster to another level, history of one record.',
               'Possible typos in the texts, automatic translation with DeepL or LibreTranslate (your own key), texts of the game window in the glossary checks.',
               'Pictures: draw on a picture, replace many pictures from a folder, change the colour of many pictures at once.',
               'Maps: turn a whole map, a new empty map, copy the walk grid between maps.',
               'Copies of the game files before big changes, test a mod pack on a copy of your client, find a tool (Ctrl + K) and pin your tools to the Start page, light colours without closing the program yourself.'],
    "3.14.0": ["Texts of the game window: every button, menu and message of the client, with a second language "
               "beside it, search, find and replace, and a check of the %d / %s marks.",
               "Fonts of the game: put your own font in place of the game's (and back)."],
    "3.13.0": ["Explorer: files you changed are marked with ✎ (compared with the .bak), and a gallery page for "
               "several mod packs."],
    "3.12.0": ["Server: fill a box with monsters in one go (only on walkable cells), and a list of all bosses with "
               "the maps where they stand."],
    "3.11.0": ["Mod packs: look at every change of a pack before applying it, and make smaller packs (only texts, "
               "only game data, only pictures and maps).",
               "Maps: where players cannot get from the portals (cut-off cells, monsters and NPCs on blocked "
               "cells).",
               "Characters: specialist card names next to the morph looks.",
               "Command line: sounds and report."],
    "3.10.0": ["Maps: block the walkable cells under trees and houses in one go, monster heat map, big picture "
               "with a grid for printing.",
               "3D models: models no map uses, two models side by side.",
               "Reports: difficulty by level (with a chart), quests with a wrong goal, loot by level, shop check, "
               "a bestiary web page.",
               "A short guide on the first start, this window after an update, an error report you can send, "
               "and the window keeps its size and page."],
}


def private(text: str) -> str:
    """Take the user's name out of paths before a report leaves the computer."""
    home = os.path.expanduser("~")
    for h in {home, home.replace("\\", "/")}:
        if h and len(h) > 3:
            text = text.replace(h, "~")
    return text



def news_since(seen: str) -> list[tuple[str, list[str]]]:
    def key(v):
        return tuple(int(x) for x in v.split(".") if x.isdigit())
    try:
        old = key(seen)
    except ValueError:
        old = ()
    return [(v, WHATS_NEW[v]) for v in sorted(WHATS_NEW, key=key, reverse=True) if key(v) > old]



def parse_numbers(text: str) -> list[int]:
    """"4, 5, 10-12" -> [4, 5, 10, 11, 12] (order kept, no doubles)."""
    out: list[int] = []
    for part in re.split(r"[,\s;]+", text.strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", part)
        nums = range(int(m.group(1)), int(m.group(2)) + 1) if m else ([int(part)] if part.isdigit() else [])
        for n in nums:
            if n not in out:
                out.append(n)
    return out


def picture_number(file_name: str) -> int | None:
    """Number a picture file stands for: "1234.png", "icon_1234.png", "1234 - sword.png" -> 1234."""
    m = re.search(r"(\d+)", os.path.splitext(os.path.basename(file_name))[0])
    return int(m.group(1)) if m else None
