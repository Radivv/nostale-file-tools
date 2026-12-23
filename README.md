# NosTale File Tools

**One tool for the files of the NosTale game client** - text archives, item icons, textures, map cells,
start-up pictures and a linked database of items, monsters, drops, quests and skills.
**View, export and edit**: change texts and item names, replace icons, textures and the start-up picture,
and edit maps - move, copy and delete objects, change light, fog and camera, paint walkable cells.

A window with icons for everyday use, a command line for scripts. Pure Python 3.10+, standard library
only - nothing to install. On Windows there is also a ready **`NosTaleFileTools.exe`** on the
[Releases](https://github.com/Radivv/nostale-file-tools/releases) page.

**▶ [Try the click-through demo in your browser](https://radivv.github.io/nostale-file-tools/)** - real
screens of the program, no download needed ([Polski](https://radivv.github.io/nostale-file-tools/demo/?lang=pl) · [Deutsch](https://radivv.github.io/nostale-file-tools/demo/?lang=de) · [Français](https://radivv.github.io/nostale-file-tools/demo/?lang=fr)).

**▶ [Try the 3D map in your browser](https://radivv.github.io/nostale-file-tools/demo/map3d.html)** - walk around, move houses,
put monsters down, make portals. The small world in it was made for the demo; the program shows the maps of your own game.

[![The 3D map](docs/map3d_demo.gif)](https://radivv.github.io/nostale-file-tools/demo/map3d.html)

![Changing a monster in 20 seconds](docs/edit_demo.gif)

[More short films](https://radivv.github.io/nostale-file-tools/films.html)

Made by **RG.LAB** while building [NosTale Client Studio](https://github.com/Radivv/NosTale-Client-Studio).
It brings together what several open-source NosTale projects could do, in one place, where their licences
allow it - see [Built on](#built-on).

> This repository contains **no game files** and nothing taken from them. Point the tool at your own
> `NostaleData` folder. The screenshots below avoid the game's art on purpose.

![Home](docs/home.png)

## What it can do

| Page | What you get |
|---|---|
| **Home** | Finds your `NostaleData` folder and shows what is inside, grouped: game data, languages, item icons, textures, maps, sprites, effects, sounds |
| **Explorer** | Opens **any** `.NOS` archive: text files are decoded and **editable**, pictures are shown, saved as PNG and **replaceable**, other data as a hex view (replace it with a file). Extract selected files or all of them |
| **Gallery** | Thumbnails of item icons (`NSipData`), textures and UI (`NStpData`, `NStpeData`, `NStpuData`), big pictures (`NS4BbData`) and map cells (`NStcData`). Search icons by **item name**, see which items use an icon, save PNG, **replace** with your own PNG |
| **Maps** | All 779 maps seen from above: **select, drag, copy, delete, rotate and resize objects**, change light, fog and camera, and **paint walkable cells and safe zones**. Undo with Ctrl+Z |
| **Database** | Items, costumes & gear, monsters, drops, quests, skills, buffs and maps in 8 languages - **linked**: an item shows its icon, **full stats** (damage, defence, resistances, level, class, trade rules, description) and the monsters that drop it; a monster shows **HP, MP, XP, damage, defence, dodge, element, behaviour**, its skills and drops. Double-click to jump. Exports everything as JSON |
| **Search** | One box across all categories |
| **Client** | The start-up pictures stored in `EWSF.EWS` - export or **replace** them - and the **GM name colour** in `NostaleClientX.exe` |

![Database: a monster with its drops](docs/db_monster.png)

![Search across everything](docs/search.png)

![Gallery: map cells](docs/gallery_maps.png)

![Explorer: a text archive](docs/explorer.png)

## Editing

1. **Texts** (item names, descriptions, NPC talk, game data): open the archive in **Explorer**, click a file,
   type in the text box, press **Apply changes**. Or **Import file…** to put in a file you edited elsewhere
   (export it first with *Extract selected…*).
2. **Pictures** (icons, textures, UI, map cells): click a picture in **Gallery** or **Explorer**, press
   **Replace…** and choose a PNG or BMP. A picture of another size can be resized to fit. Transparency is kept.
3. **Start-up pictures**: **Client** → *Open EWSF.EWS…* → **Replace…** (same size for BMP; for the JPEG,
   a `.jpg` file that is not bigger than the old one).
4. Changes wait in memory - the bar at the bottom shows how many. **Save** writes them; the first time,
   the original file is copied next to it as **`.bak`** (rename it back to undo). **Save as…** writes a copy
   instead, **Discard** forgets the changes. Close the game before saving.

![Editing item names](docs/edit_text.png)

Saving an archive you did not change gives a byte-for-byte identical file, so nothing else is touched.
Change files only for your own or a private server - on official servers modified client files break
the terms of service.

## Game data editor and tools

![Editing a monster](docs/demo/edit.png)

- **Edit items, monsters, skills, buffs and quests in a form** (Database → **Edit…**): name and description,
  price, level, damage, defence, resistances, class, trade rules, icon; for monsters HP, MP, XP, damage,
  defence, element, behaviour, respawn time and the **drop list**; for skills cost, cooldown, cast time, range;
  for buffs duration and kind; for quests levels, goals, prizes and the next quest. For values the game works out from a formula (monster HP,
  XP, damage…) you type the final number and the tool sets the right bonus.
- **New items, monsters, skills, buffs and quests** (Database → **New from this…**): a copy with its own number, and its own name
  and description in every language file of your client.
- **Mod packs** (Home → *Create mod pack…* / *Apply mod pack…*): all your changes as one small `.ntmod` file
  that can be put on a clean client - only the changed records, lines, pictures and maps are stored.
- **Export for server**: decoded `.dat` files, `_code_<lang>_*.txt`, the cell grid of every map in
  `map/<id>` and `gamedata.json` - the layout the open-source server parsers read, so client and server match.
- **Compare two clients**: which records, texts, pictures and maps were added, removed or changed; the
  difference can be saved as a mod pack.
- **Translations**: every text in all languages side by side, with a filter for missing ones.
- **Search inside game files**: find any text in all data and language files and jump to the line.
- **Tables for Client Studio**: one click writes the name tables into `RGData` for
  [NosTale Client Studio](https://github.com/Radivv/NosTale-Client-Studio).
- **Sprites** (Gallery → `NSmpData` / `NSppData`): every frame of monster, NPC and player sprites. **Play**
  shows them in the order the game uses (read from `NSmnData`/`NSmcData`), **Replace…** swaps a frame for your
  own PNG of any size, and frames can be saved as PNG.
- **Database tools**: filters by fields, compare two records, notes, value of the drops, rates of the whole game,
  search and replace in all languages, text check, experience table, equipment set for a class and level.
- **Mod packs**: several at once with conflict check, take a pack off again, check code and web page, update packs.
- **Program**: recent folders, working copy of the client, read-only mode, light colours, shortcuts, update check.
- **3D models and OBJ export**: turn the models of the maps with the mouse, browse them in a catalogue, and
  export one model or a whole map as Wavefront OBJ with textures.
- **Skills and buffs** (Tools → *Skills and buffs*): every effect as the sentence the game shows, with its real numbers
  ("Has a 50% probability of causing [Iron Skin]"), a search over all effects, effects put in by words, a new skill step by
  step (also for a specialist card), two classes or cards side by side, all specialist cards, buffs nobody gives.
- **Pictures and icons** (Tools → *Pictures and icons*): an icon from your own PNG with outline, shadow and background, icons
  that look alike, icon packs, the icons of a whole category into a folder, the old and the new picture under one slider;
  drawing on a picture with select, copy, paste, mirror and turn.
- **Characters and animations** (Tools → *Characters and animations*): a new look of a monster in other colours under its own
  number, all animations of a monster as GIF and PNG, frames from one big sheet, moving frames that jump, pets and partners
  with pictures, clothes side by side.
- **Sounds** (Tools → *Sounds*): the list says who plays every sound of the pack ("Fox: attacks"), monsters and skills can get
  other sounds or sound like another one, many sounds louder, quieter or shorter at once, MP3 files straight into the pack,
  and the music of the maps for your server.
- **Server** (Tools → *Server*): two portals that lead to each other, portals without a way back, NPCs and sellers from
  templates, zones of monsters, a quest handed out by an NPC, how long players save for equipment, and one folder with
  everything the server needs. The website for players shows maps, shops and where monsters live.
- **Mod packs with versions** (Tools → *Mod packs*): what is new, author, several pictures, packs a pack needs, several packs
  joined into one with a say in every clash, the list of packs on your client, and a finished website for GitHub Pages.
- **Help inside the program**: rest the mouse on a field to read what it does, words and questions, and guides that put a golden
  frame around the next button to press.
- **After a game update**: a notice on the Home page and one list with everything new - records, icons, maps, monsters,
  models; two clients (countries, versions) side by side.
- **Minimap, light and shadows of a map**: look, draw new ones from the 3D models or the walk grid, replace; a whole map with its
  models and textures in one file for another client.
- **Comfort**: tabs in the database, records edited last on the Home page, a to-do list for the mod, own keyboard shortcuts,
  larger letters, several clients with names and a database each, records copied from one client to another.
- **Effects of skills in 3D**: play all 3,553 of them, make new ones in other colours, sizes and speeds or with your own pictures, and
  give them to a skill.
- **A map of your own from nothing**: a new empty map, your own ground (hills, ponds, roads, seven kinds of ground), trees and
  flowers taken over from a map you like, shaped with a
  brush in the 3D map; then trees by the dozen, houses, monsters and portals.
- **Walk over any map** in the 3D view like in the game: click where to go, walls stop you, portals take you to the next map.
- **An example mod** made step by step from your own game, to learn from.
- **3D map**: paint where players can walk with a brush, and drag portals, monsters and NPCs of your server world into place.
- **All maps of your server on one sheet**, joined by their portals; the website for players shows the maps with shops and portals.
- **For players**: a double-click on a mod pack opens a small window with one button (four languages) that puts the mod on and takes
  it off. **Drop files on the window**: archives, packs, maps, models, pictures.
- **Own 3D models**: an `.obj` or `.stl` file becomes a model of the game, with its pictures or a colour; swap the pictures on any
  model and see the result on it.
- **Moving 3D map** with the real light and shadows of every map; damaged game files are named instead of a crash.
- **3D map** (Maps page → *3D map*): the open map in its own window, with textures, light and fog. Fly over it, click and
  drag objects, turn, lift, resize, copy, delete and add them, show the walkable cells on the ground. It is the same map as
  in the flat editor, with one undo and one Save. The page runs on your computer only and needs no internet.
- **Map editor extras**: map picture under the objects, several objects at once, ruler, snapping, scatter,
  model swap, compare two versions of a map, atlas of all maps.
- **After a game update**: notices when an update or the launcher replaced files you had changed, shows what
  the update changed, and puts your own changes in again. Old `.bak` files of a previous game version are
  not put back by mistake.
- **Picture of the map from above**: a map drawn from its 3D models (`NStgData`) and textures (`NStpData`).
- **Replace sounds and music** with your own files; export a character animation as GIF or a frame sheet.
- **Whole character from layers** (Tools): a player look drawn from its base sprite and up to 7 layers
  (`NSpnData` says which sprites of `NSppData*` belong together), with variants, animation and Save PNG.
- **Sounds & music**: the music in `NostaleData/wave` (MP3 files the game names by number) and the sound
  effects packed in `snd.pck` ("DelDX Pack File"), with Play / Stop / Next and **Export sounds…** to `.wav`.
- **Change many at once** (Tools → *Change many at once…*): pick records by level, name or number and set,
  add to, multiply or change by a percentage one of their numbers - "all monsters of level 50-60: HP +20%".
  A preview lists every old and new value first.
- **Check for problems**: drops of items that do not exist, quest chains that lead nowhere, the same number
  used twice, missing names, descriptions, icons and translations. Double-click a row to open the record.
- **Tables for Excel**: export items, monsters, skills, buffs or quests as CSV, edit them in a spreadsheet and
  import the file back - only the cells you changed are written.
- **History of changes**: every saved change to records and texts is noted (what it was, what it is now) and
  can be taken back one by one, also weeks later.
- **Server world**: portals, monsters and NPCs on the maps, what the NPCs sell, and recipes are not in the
  client files - the server keeps them. Put them on the walk grid with the mouse, check them (blocked cells,
  unknown numbers) and export them as JSON and SQL (table and column names of the open-source NosCore server).
  **Import SQL…** reads the portals, monsters, NPCs, shops and recipes of an existing database dump
  (NosCore or OpenNos column names), so you can go on from what your server already has.
- **Is my mod ready?** (Tools → *Check my mod and the game*): everything you changed is checked like a player meets
  it, with fixes, a list of changes for players and a comparison of game versions.
- **Items** (Tools → *Items*): box contents for the server, a series for many levels, costumes for 1 / 7 / 30 days,
  copying values, +0 to +10, an item card as a PNG.
- **Monsters and maps** (Tools → *Monsters and maps*): bosses, a whole map moved to a level, a fight estimate, skills,
  one drop everywhere, where to farm an item, XP and loot per hour.
- **Quests and dialogs** (Tools → *Quests and dialogs*): quest lines, a quest like the player sees it, levels without
  quests, NPC dialogs written as text and a check of all dialogs.
- **Quest prizes** (Tools → *Quest prizes…*): what a quest gives - gold, XP, items, reputation - in the same
  kind of form; new prizes from a copy.
- **NPC dialogs** (Tools → *NPC dialogs…*): what an NPC says and what its buttons do; change texts, add lines
  and buttons, copy a whole dialog, and **Preview** it as a window you can click through.
- **Effects (BCards)** of items, monsters, skills and buffs (in the form: **Effects…**): every effect slot
  with its type, variant and numbers, and next to it the name the game itself uses for that type.
- **Where used / Delete** (Database): which monsters drop an item, which quests and prizes give it, who sells
  it, which recipes need it - shown on demand and before a record is deleted.
- **Teams, fishing spots, NosMall offers** (Tools → *Teams, fishing, NosMall…*) and **world map places**
  (Tools → *World map places…*): the remaining small data files, in the same kind of form.
- **Take records from another client**: lists what another client has new or different and copies the picked
  items, monsters, skills, buffs or quests over - with their texts in every language.
- **New icons**: Gallery → `NSipData` → *Add a new icon…* puts a PNG under a free number.
- **Backups of the client**: one click copies every file the tool can change into a dated folder; *Restore*
  puts them all back.
- **Website with your database**: one click writes a small site (items, monsters, drops, search, icons) made
  from your server's client - plain files for any web host.
- **Patch notes**: "Rat: HP 765 → 5000, new drop…" written out from the history of saved changes.
- **Drop table of the whole game** (with CSV export), **charts** of HP / XP / price by level with the odd ones
  marked, and a rough **damage calculator**.
- **Edit many records in a table**, **copy a whole set** (armour sets with new names in every language),
  **move a monster to another level**, **possible typos**, **automatic translation** (DeepL / LibreTranslate,
  your own key), **draw on a picture**, pictures from a folder, **turn a whole map**, **new empty map**,
  **copies of the game files**, **find a tool** (Ctrl + K) with pinned tools on the Start page.
- **Texts of the game window**: every button, menu and message of the client, two languages side by side,
  find and replace, with a check that `%d` / `%s` marks stay. **Fonts of the game** can be swapped for your own.
- **Look at a mod pack before applying it** (every change, old and new text side by side) and make **smaller
  packs** from it (only texts, only game data, only pictures and maps).
- **Mod packs with a description and a picture**, and a **folder for players**: pack + `Install mod.bat`;
  `NosTaleFileTools.exe --apply pack.ntmod` puts a pack on a game without opening the program.
- **Favourites and recent**, **templates** (save a set of stats, put it on another record), **Ctrl+Z / Ctrl+Y**
  for record edits, several forms open side by side.
- **Tutorial script and acts** editor; **missing translations**: fill with the original, or export a table for
  a translator and import it back (nothing is sent anywhere).
- **Reports**: difficulty by level (chart), quests with a wrong goal, loot by level, shop check, a bestiary
  web page with search - besides items nobody can get, quest chains, map network and the upgrade table.
- **Error reports**: when something breaks, the details go to a file and can be sent as a GitHub issue (you see
  it first; your user name is taken out). The window keeps its size and page between starts.
- **Plugins**: add your own tools with a small Python file - see [docs/PLUGINS.md](docs/PLUGINS.md).
- **Four languages**: the interface, its messages and the demo in English, Polish, German and French
  (About → Language).

**Po polsku: [instrukcja krok po kroku](docs/INSTRUKCJA.md) · [plan dalszej pracy](docs/ROADMAP.md).**

**Manual: [English](docs/MANUAL.md) · [Polski](docs/INSTRUKCJA.md) · [Deutsch](docs/MANUAL.de.md) · [Français](docs/MANUAL.fr.md)**

**New here? Follow [Your own item, from nothing to the server](docs/TUTORIAL.md)**
([Polski](docs/TUTORIAL.pl.md) · [Deutsch](docs/TUTORIAL.de.md) · [Français](docs/TUTORIAL.fr.md)).

New items and monsters must also exist on your server. A mod pack holds the parts of the game data you
changed - share it only where that is allowed.

## Map editor

![All maps at a glance](docs/overview.png)

**Overview** shows every map as a small picture of its walk grid - click one to open it. **More → New map
from this one…** makes a copy of the open map under a new number, with its own name in every language. In the object view
the walk grid is drawn under the objects (one unit of an object position is two cells), so you see at once
whether a tree or a house stands where players walk.

![Maps: objects](docs/maps_edit.png)

The **Maps** page reads `NStuData` (what stands on each map) and `NStcData` (where you can walk).

- **Objects** - every tree, house, fence and effect is a box seen from above (blue static, green animated,
  purple effects). Click to select, drag to move, or type the exact position and size. Rotate in 15° steps,
  **Duplicate** to add more of the same model (a forest in a minute), **Copy** / **Paste** to bring a model
  from another map, **Delete** to remove. Light, sun,
  fog colour and distance and the camera tilt are in the panel on the right.
- **Walkable cells** - paint with a brush: *Block*, *Walkable*, *Safe zone* (monsters do not attack) or
  remove a safe zone. Other bits of each cell are kept. **Path test**: click two cells and see the
  shortest walk between them, to check that a path you painted really connects.
- **Block the cells under objects** in one go (trees only at the trunk, houses most of their ground; big ground
  pieces are left walkable), a **monster heat map** of your server world and a **big picture with a grid**
  for printing, **where players cannot get** from the portals.
  **Models no map uses** and **two models side by side** are in the same menu.
- Saving works like everywhere else: changes wait until **Save**, the original is kept as `.bak`.
  Unchanged maps are written back byte for byte.

![Maps: walkable cells and a path test](docs/maps_path.png)

Good to know:

- Objects can be copied from any map of the client; brand-new 3D models must first be added to `NStgData`,
  which this tool does not do.
- NPCs, monsters and portals are **not** in the client files - the server places them. If you change the
  walkable cells, put the same grid on your server, or players and server will disagree on where one can walk.
- There is no 3D view. For that use [taletool](https://github.com/imxeno/taletool) (JSON export of maps and
  models) or a dedicated editor such as NosPlacer / Memorium Placer (closed source, see below). A NosPlacer
  `.bin` export can be put into `NStuData` with **Explorer → Import file…**.

## Start

- **Windows:** download `NosTaleFileTools-Setup.exe` (installer with Start menu shortcut and uninstaller) or just
  `NosTaleFileTools.exe` from [Releases](https://github.com/Radivv/nostale-file-tools/releases) and run it. New
  versions install themselves with one click on the About page.
- **Linux:** download `NosTaleFileTools-linux` from the same page, `chmod +x` it and run it.
- **With Python:** `git clone https://github.com/Radivv/nostale-file-tools`, then double-click **`NosTaleFileTools.pyw`** or run `python -m nostale_tools`.

The database is built once per language (a few seconds) and kept in `~/.nostale_file_tools`.

## Supported archives

| Archive | Contains | Support |
|---|---|---|
| `NSgtdData`, `NSetcData` | Game data: items, monsters, skills, quests, maps… | decode, database |
| `NSlangData_*`, `NScliData_*` | Names and client texts (uk, de, fr, es, it, pl, cz, tr) | decode, database |
| `NSipData` | Item, skill and buff icons | pictures → PNG |
| `NStpData*`, `NStpeData*`, `NStpuData*` | Textures and interface | pictures → PNG |
| `NS4BbData` | Big pictures (loading screens…) | pictures → PNG |
| `NStuData` | What stands on each map: objects, light, fog, camera | **map editor** |
| `NStcData` | Map cells (walkable / blocked / safe zone) | **map editor**, picture → PNG |
| `NSmpData`, `NSppData` (+ `NSmnData`, `NSpnData`, `NSmcData`, `NSpcData`) | Monster, NPC and player sprites and their animations | frames → PNG, play, **replace a frame** |
| `NStgData` | 3D models | **pieces, size, pictures**, OBJ / STL in and out |
| `NSeffData`, `NStgeData` | Effects of skills and items and their shapes | play, **colour, size, speed, mix** |
| `NSpmData` | Which part of a player lies over which, frame by frame | **read (figures are put together as in the game), change** |
| `NSedData`, `NSemData`, `NSesData` | What moves on the maps: glowing colours, flowing water, picture after picture | **read, give to things on a map, make new ones** |
| `EWSF.EWS` | Start-up (splash) pictures | extract |

The formats were worked out by comparing the files; nothing of the game is in this repository.

## Command line

```bash
# what is inside an archive (text or compressed)
python -m nostale_tools list "C:/Nostale/NostaleData/NSlangData_UK.NOS"

# decode an archive to a folder - text files as text, pictures as PNG
python -m nostale_tools unpack "C:/Nostale/NostaleData/NSgtdData.NOS"  out/gtd
python -m nostale_tools unpack "C:/Nostale/NostaleData/NSipData.NOS"   out/icons

# name tables (English); use de, fr, es, it, pl, cz, tr for other languages
python -m nostale_tools unpack "C:/Nostale/NostaleData/NSlangData_UK.NOS" out/lang
python -m nostale_tools names out/gtd out/lang out/tables uk

# full item / monster / skill / buff data (stats, drops, descriptions) as JSON
python -m nostale_tools gamedata out/gtd out/lang out/gamedata.json uk

# look for mistakes (drops of missing items, broken quest chains ...); exit code 1 when errors are found
python -m nostale_tools check "C:/Nostale/NostaleData"

# files for a server, and mod packs
python -m nostale_tools server-export "C:/Nostale/NostaleData" out/server uk
python -m nostale_tools modpack-create "C:/Nostale" my-mod.ntmod "My mod"
python -m nostale_tools modpack-apply  my-mod.ntmod "D:/CleanClient"

# start-up pictures
python -m nostale_tools splash "C:/Nostale/EWSF.EWS" out/splash

# every sound as .wav, and reports as tables (from the gamedata.json made above)
python -m nostale_tools sounds "C:/Nostale/NostaleData/wave/snd.pck" out/sounds
python -m nostale_tools report out/gamedata.json difficulty out/difficulty.csv   # also: loot, unobtainable
```

![Command line](docs/terminal.png)

`names` writes UTF-8, tab separated tables:

| Table | Columns |
|---|---|
| `items.txt` | vnum, price, name |
| `item_icons.txt` | vnum, icon (file id in `NSipData`) |
| `looks.txt` | equipment slot, vnum, name - wearable gear only (weapons, armor, hats, wings, costumes…) |
| `monsters.txt` | vnum, level, name |
| `monster_info.txt` | vnum, level, drops (`vnum:chance:amount;...`, chance in 1/1000 %) |
| `quests.txt` | vnum, name |
| `skills.txt` | vnum, cast id, name |
| `cards.txt` | id, 0, effect name (buffs / debuffs) |
| `maps.txt` | first map id, last map id, name |

As a library:

```python
from nostale_tools import nos, zlibnos

for entry in nos.read_archive("NSgtdData.NOS"):              # text archives
    text = nos.decode(entry).decode("cp1250")

kind, entries = zlibnos.read_archive("NSipData.NOS")          # compressed archives
w, h, rgba = zlibnos.image(kind, entries[0].data())
open("icon.png", "wb").write(zlibnos.png(w, h, rgba))
```

## File formats (short)

**Text archives** (`NSgtdData`, `NSlangData_*`, …):

```
int32 file count, then per file: int32 number, int32 name length, name,
int32 is_dat (1 = .dat text, 0 = .lst list), int32 data length, data
```

- `.dat`: every block starts with a byte. `0xFF` = new line; bit 7 set = packed block, two characters
  per byte from a 16 entry table (digits, space, `-`, `.`, new line); otherwise every byte XOR `0x33`.
- `.lst`: count, then length-prefixed lines, every byte XOR `0x01`.
- Language files use the Windows code page of the language: cp1250 (pl, cz), cp1254 (tr), cp1252 (others).

**Compressed archives** (`NT Data NN` or `32GBS V1.0` header): 16 byte header, int32 file count, a
separator byte, then `id, offset` pairs; at each offset `date, size, packed size, compressed flag`
and the data (zlib). Pictures: `NSipData` 4444 colour, `NStpData` 4444 / 1555 / 8888 by a format byte,
`NS4BbData` 8888 in 256 px wide strips, `NStcData` one byte per map cell.

All numbers are little endian.

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

The tests build small fake archives, so they need no game files.

## Built on

Other open-source NosTale projects that work with `.NOS` files, what this tool took from them, and why.
Licences as stated in each repository when this was written; check the repository itself.

| Project | What it is | Licence | Used here |
|---|---|---|---|
| [OnexExplorer](https://github.com/OnexTale/OnexExplorer) (Pumba98 / OnexTale) | Windows GUI to open and repack `.NOS` archives | Boost 1.0 | **Code ported** to Python: compressed archives, picture formats, picture replacing and repacking (`nostale_tools/zlibnos.py`). Licence in [`LICENSES/`](LICENSES/BSL-1.0-OnexExplorer.txt) |
| [NosSplash](https://github.com/morsisko/NosSplash) (morsisko) | Extracts / replaces the splash picture in `EWSF.EWS` | MIT | **Code ported** and changed to replace pictures in place (works with clients that have several splash pictures): `nostale_tools/splash.py`. Licence in [`LICENSES/`](LICENSES/MIT-NosSplash.txt) |
| NosPlacer (Bejine, Quarry) and Memorium Placer | 3D map editors for NosTale, closed source | none published | Not used. Their `.bin` exports can be imported with Explorer → Import file… |
| [NosCore](https://github.com/NosCoreIO/NosCore) and [NosCore.Algorithm](https://github.com/NosCoreIO/NosCore.Algorithm) (NosCoreIO) | Server emulator; its parser reads the client data files | MIT | **Code ported**: which column of `Item.dat`, `monster.dat`, `Skill.dat`, `Card.dat` holds which stat, the monster HP / MP / defence / damage formulas (`nostale_tools/gamedata.py`), the effect group layouts (`effects.py`) the base attack per class and level used by the damage calculator, and the XP table with its level cut (`calc.py`). Licence in [`LICENSES/`](LICENSES/MIT-NosCore.txt) |
| [Notale-Text-Picker](https://github.com/Elendan/Notale-Text-Picker) (Elendan, Fizo55) | Changes the GM name colour in the client | MIT | **Code ported**: `nostale_tools/client.py`. Licence in [`LICENSES/`](LICENSES/MIT-Notale-Text-Picker.txt) |
| [NosSmooth](https://github.com/Rutherther/NosSmooth) (Rutherther) | C# libraries for NosTale, incl. a `.NOS` data reader | MIT | Reference only: which inventory bags hold wearable gear |
| [taletool](https://github.com/imxeno/taletool) (imxeno) | Rust CLI for almost every client format, incl. sprites and geometry | AGPL-3.0 | **No code used** - copying it would force this whole project to AGPL-3.0. Its published format notes helped to understand the map layout; the map and sprite code here (`nostale_tools/maps.py`, `sprites.py`) is written from scratch |
| [nosapi](https://github.com/zakuciael/nosapi) (zakuciael) | Rust tools; `nosapi_data` parsed `.NOS` files | Apache-2.0 | Not used |
| [devtale](https://github.com/imxeno/devtale) (imxeno) | Toolkit for NosTale development | GPL-3.0 | Not used |
| [NosTaleSDK](https://github.com/ApourtArtt/NosTaleSDK) (ApourtArtt) | C++ SDK for client mods | MIT on the `V1` branch; newer default branch has no licence file | Not used here (used in NosTale Client Studio) |
| [NosTale Client Studio](https://github.com/Radivv/NosTale-Client-Studio) | My client mod and window editor, uses the tables made by this tool | MIT | Sister project |

Also looked at and **not** used: OpenNos, SaltyEmu, ChickenAPI, NosWings (GPL - would force GPL on this
project), imxeno/nosdata (AGPL), NosTale-Data-Picker (GPL), NosResolution (patches the running game, not files),
NostaleMap (no licence) and many bots, launchers and packet tools that do not touch the client files.

Thanks to all of them - the knowledge they shared made this possible.

## Is it legal to use or change code from these projects?

Short answer: **it depends on each project's licence.** General information, not legal advice.

| Licence | Can I copy and change it? | What I must do |
|---|---|---|
| MIT, Boost | Yes, also in closed or paid projects | Keep the copyright notice and licence text |
| Apache-2.0 | Yes, also in closed or paid projects | Keep the licence and `NOTICE` file, mark files you changed |
| GPL-3.0 | Yes | Your whole program must also be GPL-3.0 and you must publish its source when you share it |
| AGPL-3.0 | Yes | Like GPL, and also when people only use it over a network |
| No licence file | **No** - all rights reserved by default | Ask the author |

So this project **ported code only from Boost and MIT projects** (OnexExplorer, NosSplash, NosCore,
Notale-Text-Picker), kept their
licence texts in [`LICENSES/`](LICENSES/) and names them at the top of the ported files. Everything else
was written from scratch. GPL/AGPL projects are linked, not copied, so this project can stay MIT.

Reading a file format and writing your own reader is normal reverse engineering for interoperability.
**Game files are a different matter**: the archives, texts, pictures and data inside them belong to
Gameforge / Entwell. Using your own copy for yourself is one thing; **publishing what you extract** can
break copyright and the game's terms of service. That is why `.gitignore` here blocks `.NOS`, `.dat` and
output folders. The official terms may also forbid modifying the client.

## Disclaimer

NosTale is a registered trademark of Gameforge 4D GmbH / Entwell Co., Ltd. This project is not affiliated
with, endorsed by or connected to Gameforge or Entwell. It contains no game assets.

## Licence

MIT - see [LICENSE](LICENSE). © 2026 Radivv (RG.LAB). Ported parts keep their own licences:
Boost Software License 1.0 (OnexExplorer) and MIT (NosSplash, NosCore, Notale-Text-Picker), see
[`LICENSES/`](LICENSES/).
The GUI icons are original drawings made for this project (`tools/make_icons.py`).
