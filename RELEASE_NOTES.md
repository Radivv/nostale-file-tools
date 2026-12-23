Try it in the browser first: https://radivv.github.io/nostale-file-tools/ (English, Polish, German, French).

New in 3.86.1 (new maps on the game's lists):

- Two small files of the game turned out to be lists of maps (NStkData, NStsData). A map made with the program was missing on them; now it is put on when the map it is made from is there.

New in 3.86.0 (for the server):

- "Look at a pack before applying it" has a button **For the server…**: it writes the changed records of the data files (for example monster.changed.dat), the walk grids of the changed maps and a list (FOR_THE_SERVER.txt) into a folder.
- The list "In the game, look here" shows the names of the maps also when the maps were not opened before.

New in 3.85.0 (where to look in the game):

- "Look at a pack before applying it" now says where to look in the game: the maps by name, the numbers of monsters and items, and what only changes when the server has the same data.
- The same window warns when a pack that was put on is no longer in the files (the launcher of the game repaired them).

New in 3.84.4 (sign sides apart):

- The front and the back of a sign no longer lie in exactly the same place.

New in 3.84.3 (faces turn like the game's):

- Counted on the game's models: the corners of nearly every face run the way the face looks. The back of a sign and half the faces of its legs ran the other way - in the game the back could be drawn towards the front, the picture twice and mirrored. Built the game's way now; a test guards it.

New in 3.84.2 (smaller copies like the game's):

- Put side by side with the game's own smaller copies: the game keeps the colour (grass) under the fully see-through parts of its ground layers, the program wrote black there. From far away that could show as dark patches. Now the colour stays.

New in 3.84.1 (plain wav):

- A .wav that is not plain 8 or 16 bit was put into the game as it was; now it is turned into a plain one like an .mp3 is.

New in 3.84.0 (written like the game):

- New tool **Is my mod written like the game? (pictures)**: compares the pictures you changed with the .bak copies and lists those saved with another header than the game's own (smaller copies, flag) - the kind of difference that showed black ground in the game. One button gives them the header of the original; your picture stays.

New in 3.83.0 (a replaced picture keeps the header):

- Whatever tool replaces a picture of the game with a plain new one of the same size: the header of the game's picture (smaller copies, flag) stays. This closes the kind of fault that showed black ground in the game for every tool at once.

New in 3.82.3 (see-through mark like the game's):

- Counted on the game's maps: the parts of its waterfall, smoke, snow and leaves carry a mark that the program's own water, ponds and see-through signs did not have. They carry it now. This may be why the pond looked solid and bright in the game.

New in 3.82.2 (headers like the game's):

- Counted on the game's own maps: new 32-bit pictures (own models, signs, effects) now get the header most such pictures of the game have; coloured water keeps the header of the sea it is made from. A test guards the headers.

New in 3.82.1 (ground pictures like the game's):

- Pictures of an own ground are written like the game's ground pictures (32 bit, 8 smaller copies, no see-through flag).
- A season made with an older version is made again instead of reusing its pictures, so the black patches go away when the season is set once more.

New in 3.82.0 (object brush):

- 3D map, "Plant more of it": hold the mouse button and move - the selected objects are planted along the line (with "Several at once" as loose groups). The count shows in the corner; one "Undo" takes the whole stroke back.

New in 3.81.0 (sign with a click):

- 3D map, "Fire and lights": **Sign with your picture…** - pick a PNG, GIF or BMP and click where the sign should stand. One "Undo" takes it away.

New in 3.80.0 (leaves, fireflies, mist):

- "Snow and fire" window and the 3D map: **falling leaves, fireflies, mist** join snow, sparkles and bubbles. They are copies of what the game's own maps have, so they move as in the game. The maps of the game have no rain, so there is none to copy.

New in 3.79.0 (after the first test in the game):

- Signs get two wooden legs, so the board no longer hangs in the air.
- Ponds: the waves repeat about twice on a small pond instead of one stretched piece; water takes the light of the map, so it does not glow on a night map.
- The 3D map switches "light" on by itself when the map has another light than the plain day - what you see is nearer to the game.

New in 3.78.2 (moonlit night):

- New light for maps: **Moonlit night**. The plain night came out very blue in the game; the light of the 3D preview was compared with a picture from the game and matches it.

New in 3.78.1 (season fix from the first test in the game):

- First test in the running game: the changed map shows up as saved. One fault found there and fixed: after a change of season the layers of the ground came out black in the game. The repainted pictures now keep the header of the game's own picture (kind of colours, smaller copies, see-through flag).

New in 3.78.0 (snow with a click):

- 3D map, "Fire and lights": **+ snow, + sparkles, + bubbles** cover the whole map as thick as the game has it; another click adds more in other places; "Clear the air" takes them away. One "Undo" takes a whole fall back.

New in 3.77.0 (fire with a click):

- In the 3D map, under "Add": **Fire and lights** - pick camp fire, fire, blue fire, smoke, a glow or a light and click where it should stand.
- The icon tool writes `gficon.ico` of the game folder too (16 to 256 points), so shortcuts show your logo.

New in 3.76.0 (your logo as the icon of the game):

- **The icon of the game program** (inside `NostaleClientX.exe`): give it your own picture and the program makes all five sizes the game has. The file keeps its size, the old one stays as `.bak`.

New in 3.75.0 (figures as in the game):

- **`NSpmData` worked out**: for every frame of a player the game says which of the 8 parts (head, body with clothes, hair, hat, mask, weapons, extra) lies over which. All 576 lists are read; every picture of a player in the program - wardrobe, own clothes, GIFs - is put together with them now. Before, the weapon was always on top.
- In "Whole character from layers" you can change this order, for one frame or for all.

New in 3.74.1 (signs read the right way):

- The picture of a sign was mirrored when read from the front; it reads the right way now.

New in 3.74.0 (snow, fire and signs):

- **Snow, sparkles and bubbles over any map** - or taken away from a map that has them (the Christmas snow of NosVille, for example). They are copies of what the game has on its own maps, as thick as there or thicker, so players see them in the game.
- **Camp fires, blue fire, smoke and lights** at a cell or at every picked thing, in any size; lights in any colour.
- **A sign or a screen with your own picture**: a server logo, a notice, an arrow. See-through parts stay see-through; a GIF moves in the game (up to 12 of its pictures).
- The 3D map turns fire, smoke and glows to the camera as the game does, and shows the first picture of such a thing when moving parts are switched off.

New in 3.73.0 (mouse cursors):

- **The mouse cursors of the game** (inside `NostaleClientX.exe`): all ten, the four moving ones play in the window. Give one your own picture, set the point that clicks, turn the colours of all, or save them as PNG. The program keeps its size, the old one stays as `.bak`.

New in 3.72.0 (maps come to life):

- **Maps come to life.** The files with the animations of the maps (`NSedData`, `NSemData`, `NSesData`) are worked out: all 95 entries are read and written back byte for byte. Give any water, light, flag or tree of a map one of them, or make your own: which way it flows and how fast, from which colour to which, which pictures one after the other.
- **The 3D map moves what the game moves**: snow falls over NosVille, waterfalls run, lamps glow.
- **Small tables** that could only be edited as raw text: who gives which quest, tabs of the shops, places on the world map, words of the typing game.
- The gallery draws in small steps and no longer stops the window (up to five seconds before with large pictures).
- Checked: many changes saved to a copy of a whole game folder, every archive compared with its original - nothing but the changes differs.

New in 3.71.0 (icons and maps from a description):

- **An icon from a description** and **a map furnished from a description**: both work with your own Claude key. The map tool shows its steps as a list; you untick what you do not want, and "Take back" undoes all of it.
- **Plant trees and flowers of another map** on any map, around portals and people, with the cells under trees blocked.
- Waters in more colours, big maps are drawn in about half the time.
- Short films of the program in the help menu and on the web page (recorded with a made-up game).

New in 3.70.0 (water, a workshop for 3D models):

* **Water and waterfalls** – a pond digs itself into the ground, wears the water of the game in the colour you like and blocks the cells under it; a waterfall of any width and height. One Undo takes it back.
* **Workshop for 3D models** – click a piece of a model and move, turn, enlarge, remove, double or paint it; put another model on it. Movements (a windmill, a boat) are kept. Checked on all 7,183 models of the game: what is not touched is written back to the byte.
* **Finer textures** – the pictures of a map in twice the size, with clearer edges and smoother shades.

New in 3.69.0 (houses inside, clothes in your colour):

* **Inside of a house** – one of the game's rooms as a new map, joined to a door outside with two portals, with somebody who lives there and furniture of other rooms among your favourites.
* **Clothes, hats and weapons in your colour** – a new item with recoloured looks for every class and pose and a matching icon; skin keeps its colour.

New in 3.68.0 (team work, phone, windows that stay):

* **Several people on one mod** – everybody puts the own changes into a shared folder (Google Drive, Dropbox, OneDrive, network) and takes those of the others. You are only asked where two people changed the same thing. Everybody can have a range of numbers of their own, so two new items never clash.
* **My database on the phone** – a QR code for a phone in the same Wi-Fi; it shows unsaved changes too. Read only, behind an address nobody can guess, and gone when the window closes.
* **Windows stay where you put them** – size and place are remembered, on a second monitor too.

New in 3.67.0 (events in one go, ranking page):

* **A whole event in one go** – Christmas, Halloween, Easter, summer or your server's birthday: a coin of its own, monsters that drop it, an NPC who swaps coins for things, a title in the colour of the event and an entry in the calendar. One click ends it.
* **My last change on other records too** – the same value or the same percentage on as many items, monsters or skills as you like.
* **Ranking page** – players, families, arena and how many players are on which map, written by the database every few minutes (checked on PostgreSQL 16 with NosCore's tables).
* A new icon shows in the database at once.

New in 3.66.0 (own time-spaces, titles, things for coins):

* **Own time-space** – put rooms on a grid, open the ways between them, add monsters, a second wave, levers, dialogs, extra time and prizes. The result is a script for the `instances` folder of a NosCore server and the SQL for the stone that leads in. The program checks that every room can be reached. (Written after NosCore's own scripts; not yet run on a live server.)
* **Own title** – name, colour, description and up to three bonuses, made from a title of the game.
* **Things for coins** – an NPC that swaps items for coins, tokens or anything else.
* **Where every fish bites** – all catches with level, maps, chance and price.

New in 3.65.0 (own specialist cards, your login picture):

* **Own specialist card** – made from any card of the game: own number and name, its looks in another colour (the skin stays), and copies of all its skills with icons and effects in the same colour.
* **New effects out of pieces** – up to four effects or single layers of them, each with its own start, size and colour.
* **Login, loading and other big pictures** – sorted by where they appear; your picture is fitted by itself, and one button puts it on the login in every window size.
* **How strong is this item** – a chart of everything for the same place and class.

New in 3.64.0 (own pets, the tree of skills):

* **Own pets and partners** – pick one to begin with, give it a name, the looks of any monster, stars and strength; the item that gives it is made too.
* **Skills as a tree** – what follows what for every class and specialist card, with levels you change with the mouse wheel.
* Maps next door no longer lie on top of each other when a map has a wide plate of snow or water under it.

New in 3.63.0 (one history for everything, a mod catalogue):

* **One history for everything** – items, monsters, texts, pictures, maps and sounds in one list with the time; go back to any step, also after saving. Ctrl+Shift+Z takes one step back.
* **Mod catalogue** – add the web pages of people you trust, see their mods with picture and version, and put them on with a switch. "Website with my packs" now makes such a page, with a page of its own for every mod.
* **Maps next door** – in the 3D map the neighbours stand around the open map, where the portals lead or where you put them.
* **Own server** – copies of the characters, and going back to one.

New in 3.62.0 (quests on trial in the 3D map):

* **Try a quest out in the 3D map** – pick a quest for this map or search any; hunting, collecting, talking and going somewhere count, then the reward and the next quest.
* **Walk as any transformation** – every specialist card and mount whose pictures are in your game folder.

New in 3.61.0 (an own server step by step, balance):

* **Own server from nothing** – ten steps with a green dot for what is done: the two programs it needs, the server (NosCore), the data of your client, name and settings, build, database, your world, start, and a client for it.
* **Fixed: the SQL of the server world works with today's NosCore again** (the column "IsMoving" of its monsters is gone), and it can be run again and again: what an earlier run put in goes first.
* **Strength of all monsters on one chart** – the odd ones are red; one button brings them into the band, another takes it back. Raid bosses and traps are left alone.
* **A group against a boss** – how long the fight takes, how much healing it needs, and the health for a fight as long as you want.
* **Whole set of equipment for a level** – weapon, armour and jewellery of a class as copies with your name, level and strength.
* **Can the story be finished?** – quests that ask for something that does not exist or that nobody gives.

New in 3.60.0 (an assistant you talk to):

* **Assistant** – say in your own words what should change ("give every monster on level 50 to 60 a third more health"). It looks into the game data, makes a list with old and new values, and nothing changes before you press Apply; one button takes everything back. It needs your own Claude API key, which costs money per question.

New in 3.59.0 (mods with switches, a launcher for players, seasons):

* **Mods with switches** – any number of mods, each on or off, in the order you like; your own changes are kept as a mod, and after a game update the mods go onto the new files.
* **Launcher for the players of your server** – a small program with the name of your server: news, picture, one button. It fetches your mods over https, checks them, puts them on and starts the client.
* **Season of a whole map** – winter, spring or autumn with one click in the 3D map; no other map changes.
* **The same change on the other frames** – recolour or draw on one frame, the rest of the animation follows.
* **From what and to what** – the tree of an item, and a list of items that are needed but given by nobody.
* **Colour of the game's interface** – buttons, bars and windows in another colour.
* Light painted on the ground and pictures changed twice are shown at once in the 3D map.

New in 3.58.0 (how long from level 1 to 99, save and try it in the game):

- **How long from level 1 to 99** (Tools -> Server): a chart with the hours of plain hunting for every level and class, with the XP your monsters give now and the rate of your server. It shows where players get stuck. XP and HP per level come from NosCore.Algorithm (MIT).
- **Save and try it in the game**: choose the client of your own server once; from then on one entry saves all changes and starts it.
- 3D map: the fights use the real HP of every class and level; the steps in "What I did" are in your language; painted grounds lie in the order you painted them.

New in 3.57.0 (paint the ground, look for mistakes, go back to any step):

- **3D map, paint the ground**: choose one of the grounds of this map or of any other map and paint it with a brush. It becomes a thin sheet that follows hills and has an uneven edge like the paths of the game, and it repeats as finely as on the map it comes from.
- **3D map, mistakes**: a list of things that hang in the air, lie below the ground or stand where there is none, of monsters and portals on blocked cells, of walkable places nobody can reach and of holes in the ground. A click goes there and selects it.
- **3D map, what I did**: the last steps with a name; a click takes back everything up to there.

New in 3.56.0 (story board, raid in one go, calendar of events):

- **Story board** (Tools -> Quests and dialogs): all quests as cards on one large sheet. Arrows show what follows; drag the gold dot of a card to another card to link them, or cut a line. Task, goals, prizes and what the NPCs say are beside it, search goes over everything, and a whole line can be copied as text.
- **Fitting room in the editor**: while you edit an item, you see it on a character of its class; a monster shows its look. New field: the look number on the character. Click the picture to turn it.
- **A raid step by step** (Tools -> Server): a copy of a map, waves of monsters along the longest way, a strong boss at the end, a box with prizes and the portals, all in one go.
- **Calendar of events**: plan bosses, double XP and more by day or week; it warns when two happen at the same time. Export as a calendar file for phones, as a page with a countdown for players and as a list for the server.
- **Specialist looks, mounts and other transformations** side by side, with your own names for those that have none.

New in 3.55.0 (NPCs talk and sell on the 3D map, weather, films):

- **3D map, NPCs**: click an NPC while you walk: the walker goes to him, and his dialog opens with the texts of the game. Buttons that lead to another page work, and so does his shop with icons, names and prices.
- **3D map, weather**: snow, rain or falling leaves over the picture (only for the eyes, not written to the game).
- **3D map, as it was before**: one button shows the map as it is in the file, a second click brings your changes back.
- **3D map, film**: the camera flies once around the middle of the view and the film lands in your downloads. While you walk, it records your walk.

New in 3.54.0 (monsters come alive on the 3D map):

- **3D map, try it out**: while you walk, "Monsters come alive" lets the monsters of your server world wander, notice you, chase and hit, with the HP, damage, speed and range of the game (and your changes to them). You fight with the skill bar or by clicking a monster, as a character of a level you choose with the best plain weapon of that level. XP per hour and drops are counted. It is a rough estimate and nothing of it is saved.
- **3D map, new shadows from the objects**: draws the shadows of the whole map again after you moved houses or put new ones down.

New in 3.53.0 (buildings of every map as sets, fences along a line):

- **3D map, sets**: choose a map and see its buildings as small pictures, each with the trees, stairs, lamps and garlands that belong to it. Pick one, it follows the mouse, Q / E turn it, a click puts it down and blocks the cells below. Own sets: select what you like, give it a name, and it can be put on every map.
- **3D map, rows**: select one piece of a fence, wall or road, click where the row begins and then corner after corner.

New in 3.52.0 (skills with effects and sounds on the 3D map):

- **3D map, skills**: while you walk, a skill bar with the icons of the game shows the skills of every class and specialist card. Click one or press 1-9: the casting effect plays on the walker, the hit on the nearest monster (or in front of him), with the sounds of the game. Your own effects can be tried this way too.
- **3D map, music**: pick a piece of music that plays while you walk; the one your server world gives to the map stands first.

New in 3.51.0 (report a problem with a picture, colours change at once):

- **Report a problem** (About page and Tools menu, also after an error): write what happened, add a picture of the window if you like (Windows), and the page on GitHub opens with the text in it. Nothing is sent by the program itself, and your user name is taken out of paths.
- **Light and dark colours change at once**, without a new start. The light colours are also complete now: the banner, the arrow buttons and the export icon can be read.
- Second big check: random changes and undo on all 779 maps of the game (4,350 changes) gave back every map byte for byte, and all 147 tools open without an error.

New in 3.50.0 (houses move with all that belongs to them):

- **3D map, "With what belongs to it"**: click a house, press the button, and its stairs, lamps, garlands and the trees at its walls are selected too. Moving, copying and deleting then takes all of it, and nothing stays behind.
- **3D map, shadows on the ground**: the games' maps have the shadows of houses painted on the ground. A brush now wipes the one that stays when a house is gone, and another one makes new shadows.

New in 3.49.0 (a timeline for animations):

- **Timeline of an animation** (Characters and animations -> a look -> Timeline). Every picture is a block as wide as it is shown: drag it to another place, drag its edge to make it longer or shorter, add pictures with a click, make everything slower or faster, take steps back. The animation plays above it all the time.

New in 3.48.1 (a fix):

- Fixed: the window with the bonuses of an item or monster opened the new page of skill effects instead.

New in 3.48.0 (effects of skills in 3D):

- **Effects of skills in 3D** (Tools -> Skills and buffs -> Effects). All 3,553 effects of the game play in their own window: search by the name of a skill, turn, zoom, slow down, stop, look at the start and the hit alone. The format was worked out for this version and every effect of the game is written back byte for byte.
- **Your own effects**: other colours, size and speed, or your own pictures. The new effect gets its own number and its own pictures, the old one stays as it is. One button gives it to a skill, while casting or on the target.
- 3D map: people and monsters have the right size now (they were twice too large).

New in 3.47.0 (shops from the 3D map):

- 3D map: a picked NPC has a button for its shop and dialog. The server world opens with that NPC.
- Own ground: **Heights from a picture** (PNG or BMP) - white is high, black is low.
- Fixed: deleting an NPC in the 3D map could give recipes to the wrong NPC. Fixed: an open *Server world* window and the 3D map now always show the same, and neither can undo the work of the other.

New in 3.46.0 (hills on every map):

- 3D map: **Shape the ground** works on every map of the game now. Raise a hill in NosVille, dig a hollow, smooth or level a place. The thin paths and patches on the ground follow it, trees (trunk and leaves together) and houses go with it, and the map gets its own copies of the ground models, so other maps that use the same ones stay as they are. Everything can be undone.
- Changing one model no longer makes the program read all models again: faster work on large maps.

New in 3.45.0 (whole trees):

- 3D map: trees of the game are a trunk and up to thirty leaves. **Whole tree** (or a double-click) picks all of them, so a tree can be moved, turned, copied or deleted in one go.
- 3D map: **Plant more of it** puts more of what is picked wherever you click; with *Several at once* a whole wood.

New in 3.44.0 (trees for your own map):

- Maps -> More -> **Decorate like another map**: pick a map you like and how many things you want. Whole trees (trunk and crown), bushes, stones and flowers of that map are spread over your own ground - beside the roads, not in the water, not on portals or monsters - and the cells under the trees are blocked.
- Shaping the ground moves whole trees: a crown goes with its trunk.

New in 3.43.0 (a whole map of your own):

- Maps -> More -> **Own ground for this map**: hills, ponds, roads and seven kinds of ground (or your own picture), all from a few numbers with a preview. The walk grid, the light and the minimap are made to fit. With *New empty map* before it and the 3D map after it you build a whole map from nothing.
- 3D map: **Shape the ground** with a brush - raise, lower, smooth, make level. Trees and houses go up and down with it, steep slopes and deep water become blocked by themselves, and everything can be undone. Works on grounds made with this program.

New in 3.42.0 (a wood with one click):

- 3D map: **Several at once**. One click puts down a small wood (or a field of flowers, or rocks): how many, how far apart, turned and sized at random, never inside something else. **Block the cells under it** makes sure nobody walks through the trunks.
- 3D map: a picked monster or NPC has an Edit button that opens its editor in the program; a picked portal takes you to its other side.
- 3D map: the walkable cells are drawn only on the ground now, not on roofs and trees.
- New: [the 3D map as a live demo](https://radivv.github.io/nostale-file-tools/demo/map3d.html), with a small world of its own.

New in 3.41.0 (a small map in the 3D map):

- 3D map: a small map in the corner with all portals, monsters and NPCs. Click or drag on it to go there; while walking, a click sends the character there.
- 3D map: **Save as picture**, and a choice of who walks (every class, both looks).

New in 3.40.0 (portals in the 3D map):

- 3D map: **New portal**. Click where it should stand, pick the map it leads to by name, click where the other end should stand. With one tick you also get the way back. Then walk through it.
- 3D map: go to any other map without leaving the page. Portals are drawn as a ring on the ground.

New in 3.39.0 (walk over the maps):

- 3D map: **Walk on the map**. The adventurer of your own game walks where you click (or with W A S D, Shift is faster), walls and water stop him as in the walk grid, and portals of the server world take you to the next map. The quickest way to see whether a map works.
- 3D map: put monsters and NPCs on the map. Find them by name or number, choose how many, click. Click one to pick it, then copy or delete it. Everything can be undone.

New in 3.38.0 (an example mod to learn from):

- Tools -> Make an example mod: a small mod from zero to the pack, made from your own game in eight steps: a sword, its own icon, better values, a boss, its own colour, the drop, a place on a map, the pack. After each step you can look at the result in the program, and every step says how to do the same yourself. One button takes everything back.

New in 3.37.0 (monsters in the 3D map):

- 3D map: every monster and NPC of the server world stands on the map with its animated picture and its name. Drag it by the name; switch the pictures off under Show.

New in 3.36.0 (painting in the 3D map):

- 3D map: choose Block, Walkable, Safe from monsters or Not safe, set the size of the brush and paint on the ground. One stroke is one step to undo.
- 3D map: portals, monsters and NPCs of the server world can be dragged by their names; Undo works for them too.

New in 3.35.0 (light stays in place):

- Fixed: the light and shadow picture of a map lies over a box in the map file. Putting an object outside of the built ground made that box larger, and all shadows of the map moved in the game. The box now stays; maps edited before get a button for it under Pictures of the map.
- The box and the sphere of the whole map now grow with new objects, so nothing disappears at the edge of the view.
- Turning a whole map turns its minimap and ground light; Undo brings them back.
- Mod packs: textures of one archive with several empty entries no longer cause false changes. Checked with random changes in 13 kinds of files.

New in 3.34.0 (the whole world on one sheet):

- All maps on one sheet: every map of the server world stands on the side of its neighbour where the portal is, with names and arrows; portals that lead only one way are red. Double-click opens the map. Save it as one picture (SVG) for your players.
- Website for players: every map page has its picture with shops and portals, and a link to the sheet of the whole world.
- Overview of the maps with the real minimaps.
- One-click update and "start again" (colours, letter size) of the .exe rewritten: it works in folders with Polish letters and no longer needs a batch file. If the update button of an older version does not work, download this version once by hand.
- Every new .exe and installer is now started, installed, updated and removed on a real Windows before it is published.

New in 3.33.0 (for players, drag and drop):

- For players: a mod pack opens with a double-click (after the installer) or with "Install mod.bat" of the players' folder. One small window: name, picture, description, game folder, Install, Take it off. English, Polish, German, French.
- Taking a mod off is right after a game update too: an old backup from before the update is never put back.
- Drag and drop on the window: .NOS, mod packs, maps, records, OBJ / STL, pictures (onto the picture picked in the Gallery), a game folder.
- Saving into a folder that Windows protects (Program Files): a clear message what to do; your changes stay. The history only lists saves that worked.
- Tested in folders with spaces and Polish letters.

New in 3.32.0 (own 3D models):

- Own 3D model from a file: OBJ (with its MTL and PNG pictures) or STL. Choose the height on the map, give every surface a picture or a colour, look at it from all sides, and put it into the game as a new model or in place of an existing one. Very detailed files are made simpler by themselves.
- Pictures on the model: every texture of a model side by side; replace one and see the model at once.
- 3D models are drawn with light and shade.
- Fixed: textures that repeat on a surface were stretched on about 40 % of the 3D models (viewer, 3D map, OBJ export).
- A model put on the map stands on the ground and can be made larger or smaller.

New in 3.31.0 (moving 3D map, big check-up):

- 3D map: moving models (115 of them: windmills, snow, lamps, doors) really move, and the ground shows the light and shadow picture of the map. Both can be switched off under Show.
- The 3D model format is now read to the last byte on every model of the game: moving parts and parts that hang on other parts. About 100 models were drawn only in part before.
- Weapons: critical damage is shown and can be edited (it was wrongly listed on armour, where the same place is the fire resistance).
- Monster form: the numbers you see are the numbers you get, also when you change the level; XP and job XP can be raised from 0.
- Mod packs: new pictures, maps and textures are put where the game looks for them. Archives written by an older version are put in order at the next save.
- NPC dialogs open 30 times faster.
- A damaged or half-copied game file is named, with advice what to do.
- Written archives are now the same as the original to the last byte when nothing was changed, for every archive of the game.

New in 3.30.0 (help):

- Every field of the editors explains itself in one sentence when the mouse rests on it.
- Show me how: five guides (make a new item, change a price, monster drops, 3D map, mod pack). A small window gives the step and a golden frame shows the button; the guide notices by itself when a step is done.
- Words and questions: a glossary in simple words and the most common questions, with a search field.
- Manual in English, German and French next to the Polish one.
- The database is built in the language of the program by default.

New in 3.29.0 (game updates and map pictures):

- New in the game: after an update the Home page says so, and one list shows what was added, changed or taken away - records, item icons, maps, monster pictures, models, textures.
- Two clients side by side: what only one of two clients (countries, versions) has.
- Pictures of the map: every map has a minimap and two light pictures among the textures. See them, draw a minimap from the 3D models or the walk grid, make shadows from the objects, replace them. New maps now get them too - before they had no minimap and no shadows.
- Save a whole map to a file (`.ntmap`) and put it into another client, with its 3D models and textures; numbers that mean something else there are changed automatically.
- Fixed: about half of the textures on 3D models (all with a number above 16 million) were mixed up with others, in the model viewer, the 3D map and map pictures.
- Fixed: a replaced texture lost its smaller copies, which the game expects in the file.
- Grey light pictures (two more texture formats) can be seen and changed.

New in 3.28.0 (comfort):

- Database: tabs (Ctrl+T, Ctrl+W), each with its own list and search.
- Home page: the records you edited last and the number of open to-do lines.
- To-do list of the mod, own keyboard shortcuts for any tool, larger letters (up to 150 %).
- My clients: names, quick switching, one database per client; copy records from one client and paste them into another.
- Fixed: after switching the game folder the program still showed the old client's database and map list.

New in 3.27.0 (mod packs):

- **Versions**: every pack has a version and a list of what is new; the next version of a pack starts from the old one.
- **Author, contents and warnings before a pack goes on**: who made it, what is new, which other packs it needs, and a clear
  warning when it changes a program file.
- **Several pictures** in a pack, shown before it is put on and on the web page.
- **Packs that need other packs** ("Base mod 1.2") - the program says what is missing on this client.
- **Several packs into one**: everything they change, with a list of clashes where you choose which pack wins.
- **Packs on this client**: name, version, when; take one off from the list.
- **Website with my packs**: a finished folder for GitHub Pages or any web host, with downloads.
- New looks of monsters, `sndinfo.lst` and new sounds **now go into packs** (they were left out before).
- **Security:** a pack can no longer name files outside the game folder, nor replace whole files other than music. Update
  before you put on packs from people you do not know.

New in 3.26.0 (the server):

- **Two portals that lead to each other** in one step, and a list of **portals without a way back** with a button that
  makes it. Players never land on a blocked cell or on the other portal.
- **NPC from a template**: sellers of weapons, armour, jewels, potions and food with goods of the levels and class you choose, or
  your own NPCs kept as templates.
- **Zones of monsters** are remembered: change the box, the monster or the number later and only that zone is placed again.
- **Quest from an NPC**: a button in the dialog that hands out the quest; an NPC without a dialog gets one.
- **How long players save for equipment**: gold an hour on the best map against the price of a set, for every ten levels.
- **Everything for the server in one folder**: data for the parser, map grids, `world.sql` and a short readme.
- The **website with your database** has a page of maps: where they lead, which monsters live there, what the shops sell.
- Fixed: saving the server world window no longer drops boxes or music set in another window meanwhile.

New in 3.25.0 (sounds):

- **Who sounds how**: the file `sndinfo.lst` is worked out - it says which sound a monster makes when it attacks, is hurt,
  dies, walks or appears, what a skill sounds like when it is cast, goes off and hits, and the music and background of the
  places. Give another sound, silence it, or make one sound like another.
- The **list of sounds** shows for each of the 2,653 sounds who plays it and when; the search finds monsters by name.
- **Copied monsters and skills** (copy, wizard, boss, new look) get the sounds of the original - before, they were silent.
- **Louder, quieter, shorter** for as many sounds as you pick, with a fade out.
- **MP3, OGG, M4A and FLAC** files can go straight into the sound pack (Windows 10 and 11 convert them, no extra program);
  **new sounds** under new numbers.
- **Music of the maps** for your server world, in its SQL export.
- Steadier: memory is now cleaned up only in the thread of the window, which could close the program before.

New in 3.24.0 (characters and animations):

- **New look of a monster**: move the colour sliders, and the game gets a copy of all pictures of that monster in the new
  colours under its own look number - worn by a monster you choose or by a new one. The old monster stays as it was.
- **All animations of a monster into a folder**: every pose and direction as a GIF and a PNG sheet, plus one picture of all.
- **Frames from one sheet (PNG)**: put a whole animation in from one picture; sheets saved by this program come back
  without moving a single pixel.
- **Where the frames stand**: move frames that make a figure jump, with the frame before shown faintly.
- **Pets and partners** with stars, pictures, skills and effects; **clothes side by side** on any class.

New in 3.23.0 (pictures and icons):

- **Icon from your own picture**: any PNG (or the number of an icon) is cut to its edges, resized, and gets an outline, a
  shadow and, if you like, a background colour or the background and frame of another icon - and goes to an item at once.
- **Icons that look like this one**, found by shape and colours among all icons of the game.
- **Icon packs**: save the pictures in the list as a zip with their names, put a pack in under the same or new numbers.
- **Icons of items into a folder**: whole categories as PNG files named after the items, also four times larger.
- **Old and new picture** under one slider.
- **Draw on the picture**: select a part, copy, cut, paste (also between pictures), mirror, turn; Ctrl + C / X / V / Z.
- Pictures you put in are resized smoothly (no more blocky edges or dark fringes).

New in 3.22.0 (skills and buffs in words):

- **What it does**: items, monsters, skills and buffs show their effects as the sentences the game itself uses, in the
  language of your database, with the real numbers and names - "Has a 50% probability of causing [Iron Skin (#71)]" instead
  of "25 0 200 284 0". Also in the effects editor, live while you type.
- **Add an effect in words**: look for a sentence, type the numbers as you mean them, done.
- **Who has this effect?**: a search over all 17,000 effects of the game.
- **New skill step by step**, also for a chosen class or specialist card (it shows the free places on the skill bar).
- **Two classes or cards side by side**, **specialist cards and their skills**, **buffs nobody gives**.
- "Where used" now also finds what gives a buff and which monsters use a skill.

New in 3.21.0 (the map in 3D):

- **3D map** (Maps page → *3D map*): the open map with textures, light and fog in its own window (Edge or Chrome without
  the address line, or your usual browser). Click, Ctrl + drag a box, drag to move, Shift + drag for the height, Q / E turn,
  R / F up and down, + / - size, Ctrl + D copy, Delete, Ctrl + Z, Ctrl + S. New objects from thumbnails of the models of the
  map or by number. The walkable cells can be shown on the ground, portals, monsters and NPCs as labels.
- It is the same map as in the flat editor: changes appear on both sides, with one undo and one Save.
- The window talks only to the program on your own computer, with a secret address; nothing goes to the internet.
- **Fixed:** the files keep the *opposite* turn of an object. Turning objects or a whole map went the wrong way round in the
  game (the position was right, the direction was not), and OBJ files came out mirrored. Checked against 35,905 objects.
- Closing the program no longer leaves an error message in the console.

New in 3.20.0 (safe changes):

- The window **asks before closing** with unsaved changes (it used to close without a word).
- A **working copy** of unsaved changes every three minutes; after a crash or a power cut the program offers them again.
- Every written file is **read back and compared** before it replaces the old one.
- A warning when a game update, the launcher or another program **wrote the same file** since it was read here.
- **Fixed:** a text edited in the Explorer could be overwritten by a later change in the database, and the other way round.
- After Discard, a mod pack or a restored backup all open views read the files again.
- For developers: a made-up game folder (`tests/fakegame.py`) and an automatic tour that clicks through every page and
  tool (`tests/gui_tour.py`), run on GitHub for every change.

New in 3.19.1:

- **Fixed: lost map changes.** When two parts of the program read the same file at the same moment (opening the maps
  while something else still loaded), edits went into one copy in memory and Save wrote the other - without a word.
  The same could happen on the map page after putting a mod pack on, taking one off, or restoring a backup. Both are fixed.

New in 3.19.0 (road map stages 7 and 8):

- **Fixed:** the place a quest points at was read as map, x, y; the game keeps **x, y, map**. If you changed a quest
  target with an older version, check it again. In "bring" quests the second number is the NPC who wants the item,
  not the monster that drops it.
- **Quest lines**: every line with its quests in order, put a quest in, take one out, copy a whole line under new
  numbers (the links inside point to the copies). A quest **like the player sees it** with goal, prizes, map arrow and
  what the NPC says; which **levels** have no new quests. New quest kinds in the wizard: collect from a monster,
  talk to an NPC, go to a place. New quests no longer take over the dialogs of the quest they were copied from.
- **NPC dialogs as simple text**, also starting from an existing one, and a **check of all dialogs**.
- **Maps**: select with a box, turn a group, line objects up, favourite objects for every map, light and fog moods or
  the light of another map, show only trees / houses / ground, numbers of a map, mirrored walk grid.
- Letters a language file cannot hold lose their mark instead of becoming "?".

New in 3.18.0 (road map stages 4 and 5):

- **What is inside a box**: random prizes with chances, items given together, a test of 1000 openings; kept in the
  server world and written to its SQL export (NosCore's `RollGeneratedItem`), read back from SQL too.
- **Items**: a series for many levels (values grow like the other items of that slot and class), costumes for
  1 / 3 / 7 / 30 days and for ever with the time in the name in every language, copying values to many items, +0 to
  +10 side by side, a list of what is missing, and an item card you can save as a PNG. The editor now shows how
  long a costume works and the SP points food gives back.
- **Monsters**: boss from a monster, a whole map moved to a level (with own copies for monsters that also stand
  elsewhere), a fight estimate for both sides, too strong / too weak ones, skills of a monster, the chance of one
  drop everywhere, where to farm an item, XP and loot per hour on every map (the last ones need the server world).
- The **Tools** menu is sorted into groups with a search at the top.

New in 3.17.0 (road map stages 2 and 3):

- **Is my mod ready?** Everything you changed or added (against the `.bak` files) is checked the way a player
  meets it: a name and description in every language, still-English names, too long texts, icons, prices,
  drops of missing items, monsters nobody places, quests without prizes or with a wrong goal, new maps without
  a name, a way in or walkable cells. Red / yellow / green verdict, double-click opens the record,
  **Fix what can be fixed** (missing translations get the English text), a **page for the team** (HTML).
- **List of my changes** for players (Markdown), new and changed records with their names.
- **Game versions**: the data and text files are kept at the first start and after every game update (or
  by hand); compare any two - what was added, changed or taken away - with the places where you changed the
  same record yourself in red.

New in 3.16.0:

- **New quest step by step** (hunting or bringing: target, amount, levels, title and task text, prizes) and
  **new monster step by step** (looks like another monster, strength for the level you give, name, drops).
- **Records to a file** (`.ntrec`) to give to somebody, and **take records in from a file** - the text numbers
  get free numbers in the other client, so nothing of theirs is overwritten.
- **A skill against monsters**: hits with a normal attack and with the skill (its extra attack) for the
  monsters around a level. **Prices that stand out**, with a suggested price you can take over.
- **NPC dialog as a tree**: pages as boxes, buttons as arrows.
- **Maps**: brush up to 30 cells, **rectangle, circle and line**, and the **cell under the mouse** is always shown.
- **Animation from a GIF** for a sprite.
- **Windows installer** (`NosTaleFileTools-Setup.exe`: Start menu, desktop shortcut, uninstall), and the
  **update button installs the new version by itself**.
- Faster: the database builds about twice as fast, the map picture three times as fast.
- **Simple mode** (fewer pages and a short Tools menu) and a **guide in Polish** (`docs/INSTRUKCJA.md`).

New in 3.15.0 (more editing):

- **Edit many records in a table**: pick the columns, double-click a number, type - items, monsters, skills,
  buffs, quests.
- **Copy a whole set of records** at once (for example helmet, armour, gloves and boots): new numbers, and names
  in every language with a word swapped or something added.
- **Move a monster to another level**: every value keeps its distance from the usual monster of that level.
- **History of the picked record**, and a search box in the history.
- **Possible typos in the texts** (no dictionary needed: rare words one letter away from common ones), with
  "Not a mistake" to hide real words.
- **Translate automatically** with DeepL or LibreTranslate (your own key or server; the marks `[n]`, `%s`,
  `<pname>` are kept). The texts of the game window now count in the glossary check and the side-by-side view.
- **Pictures**: draw on a picture (pencil, eraser, fill, colour picker, undo), replace many pictures from a
  folder (named by picture or item number), change the colour of every picture in the filtered list.
- **Maps**: turn a whole map by 90 / 180 / 270 degrees (objects and walk grid), a new empty map of any size,
  copy and paste the walk grid of a box between maps.
- **Copies of the game files** before big changes, put back with one click.
- **Test a mod pack** on a throw-away copy of your client.
- **Find a tool** (Ctrl + K) and **pin** your favourite tools to the Start page.
- Light colours: the program restarts by itself when you switch.

New in 3.14.0 (editing the client):

- **Texts of the game window** (More tools): every button, menu, window title and message of the client
  (`conststring.dat` in `NScliData_<language>.NOS`, about 7900 texts), with a second language beside it,
  search, **find and replace**, "only texts still as in the other language", and a warning when a new text
  lost a `%d` / `%s` / `{0}` mark. The Explorer now also reads these files in the right code page (Polish,
  Czech, Turkish letters).
- **Fonts of the game**: put your own .ttf in place of one of the game's fonts, and back.
- The "map for Unity" export was taken out again.

New in 3.13.0:

- **Explorer** marks the files you changed (compared with the `.bak`) with ✎ and an accent colour.
- **Gallery page of several mod packs** - one web page with a card for every pack (picture, author,
  description, changes, check code).

New in 3.12.0 (server, Linux):

- **Zone of monsters** in the server world: drag a box on the map, say how many - they are put on random
  walkable cells (never two on one cell).
- **Bosses**: every boss of the game files, its level, HP and the maps where your server world places it.
- A **Linux build** (`NosTaleFileTools-linux`) next to the Windows .exe.

New in 3.11.0 (mod packs, maps, Unity):

- **Look at a mod pack before applying it**: every record, text line (now → after), picture and sound it
  changes on your client; **Apply** right from that list.
- **Smaller packs** from a pack: only texts (for translators), only game data, or only pictures, maps and models.
- **Where players cannot get**: from the portals of your server world, the walkable cells nobody can reach
  (red) and monsters, NPCs or portals standing on blocked or cut-off cells (yellow).
- **Map for Unity**: every model of the map once as OBJ with textures, `scene.json` with every object, and an
  editor script - copy the folder into `Assets`, menu **NosTale → Import map scene**.
- Specialist card names next to the morph looks in the character window.

New in 3.10.0 (maps, models, reports, program):

- **Maps**: block the walkable cells under trees, houses and rocks in one go (Ctrl + Z takes it back),
  **monster heat map** of the server world, **big picture with a grid** (a line every 10 cells) for printing.
- **3D models**: models no map uses, **two models side by side** (triangles, size, textures).
- **Reports**: **difficulty by level** with a chart (HP, damage, kills per level), **quests with a wrong goal**,
  **loot by level**, **shop check** (missing items, price 0, items twice), **bestiary web page** with search.
- **Program**: a four-step guide on the first start, "What is new" after an update, an **error report** that
  is saved to a file and can be sent to GitHub (your user name is taken out), the window keeps its size and page,
  and it asks before closing with unsaved changes.
- **Command line**: `sounds` (every sound as .wav) and `report` (difficulty, loot, unobtainable as CSV).

New in 3.9.0 (reports):

- **Items nobody can get**, **monsters that stand nowhere**, **quest chains** (and links to missing quests),
  **map network** of the portals with maps you cannot reach and one-way portals.
- **Upgrading: chances and costs** (values of NosCore, MIT): tries and gold on average, chance to reach a level.
- **Texts in two languages side by side**, texts left in English, and a **glossary check** of a translation.
- **Whole database to Excel** (.xlsx, one sheet per kind) and **changes from Excel** back into the game files.

New in 3.8.0:

- **Experience: kills per level** - XP needed for every level (table ported from NosCore.Algorithm, MIT) and
  how many kills of a monster that is.
- **Equipment set** - the best item of every slot a class can wear at a level.
- **Recipes with icons** of the server world, and **client against a server database** (.sql dump): which
  items, monsters, maps and skills only one side has.
- **Update pack** - a small pack with only what changed since an older version of your pack.
- **Light colours** (About page, from the next start).

New in 3.7.0 (mod packs, server, program):

- **Mod packs**: apply several packs at once (the tool says where two packs change the same thing), **take a
  pack off again**, and write a **web page with a check code** for a pack so players can see it was not changed.
- **Server**: monsters per map with their levels, and a shop preview with item icons and prices.
- **Program**: recent game folders, a **working copy** of the whole client (a launcher never touches it),
  **read-only mode**, keyboard shortcuts (Ctrl + S, Ctrl + F, Ctrl + 1…7, F1, F5) and a check for a new
  version at start (can be switched off on the About page).

New in 3.6.1 (database):

- **Filter by fields** with saved filters (`level>=50, damage_max>500, name~sword`), **compare two records**,
  your own **notes** on records, and the records you changed are coloured in the list.
- **Value of the drops** (gold worth of one kill), **rates of the whole game** (XP, job XP, drop chances),
  **search and replace in all languages**, **text check** (double spaces, open brackets, too long names).
- **Guided new item, monster or quest**.
- **History**: put changes in again, and switch a whole save off and on.
- **After a game update**: the tool offers at start to put your lost changes in again, and writes a
  **report page** of what the update added and changed, with item icons.

New in 3.5.0 (sounds):

- **Sounds & music**: stars and your own notes for sounds (searchable), **Play all** one after the other,
  a replaced sound is made as loud as the original, and **Cut my file…** trims your own .wav first.
- **Mod packs carry sounds and music**: only the sounds you changed go into the pack, not the whole
  260 MB sound file.

New in 3.4.0 (characters and monsters):

- **Monsters show their picture** in the database, and **How it looks in the game…** opens the animated look
  of a monster or puts an item (clothes, hat, mask, weapon) on a character of the right class.
- The monster editor has the field **Look (skin number)**: give a monster the graphics of another one.
- **Whole character**: class names, your own names for models and poses, item names in the layer lists,
  **all poses and directions in one picture**, **export every look as GIF**, saving twice as large with
  smoothed edges, and an editor for the **frame order** of an animation.
- **Gallery**: change the colour of a picture or a whole sprite, and replace all frames of a sprite with
  your own PNG files.
- What the look numbers mean is documented in `nostale_tools/sprites.py`.

New in 3.3.0:

- **Map editor**: the picture of the map can lie under the objects (kept on disk, so it is instant the second
  time); portals, monsters and NPCs of the server world are marked; **Ctrl + click** selects several objects to
  move, copy, paste or delete together; **Shift + drag** measures a distance; snapping to cells; **scatter**
  copies of an object; list of the models of a map with **select all** and **swap model**; compare the open
  map with another version; **atlas**: pictures of all maps into a folder.
- **3D models**: turn a model with the mouse, catalogue of all models with pictures and a shape filter, put a
  model on the open map, see on which maps it is used, jump to its texture in the Gallery.
- **Export to OBJ** (Blender, Unity): one model or a whole map, with materials and textures as PNG.

New in 3.2.0:

- **After a game update** (Tools): the tool notices when a game update or the launcher's file check wrote
  fresh files over the ones you changed. It lists what the update added and changed, shows which of your
  changes are gone, and puts them in again where the update did not touch the same record.
- **Launcher warning** before the first save in a client that has the Gameforge launcher files.
- **Backups know the game version**: an old `.bak` is replaced instead of kept after an update, and restoring
  a whole-client backup made before an update asks first.
- **Picture of the map from above** (Maps - More): the map drawn from its 3D models and textures. The model
  format of `NStgData` is documented in `nostale_tools/models.py`.
- **Whole character**: pick model, pose and direction, named layers, monsters and NPCs, **Save GIF**,
  **Save all frames**, and a jump to the Gallery to replace a layer with your own picture.
- **Replace sounds and music** with your own `.wav` / `.mp3` (the pack `snd.pck` is rebuilt).

New in 3.1.0:

- **Whole character from layers** (Tools): a player look put together from its base sprite and the layers the
  game draws over it (clothes, hair, hat, mask, weapon), with the variant of every layer, the animation and
  Save PNG. Checked on a real client.
- **Sprite animations sit still now**: the frame position is a hot spot, so feet stay on the ground in Play.
- **Sounds & music finds the real game files**: the music in `NostaleData/wave` (MP3 files named by number)
  and the 2,600+ sound effects inside `snd.pck`. Play them, or **Export sounds…** to .wav files.
- The home page counters, editor window titles and editor hints follow the chosen language.

New in 3.0.0:

- **Website with your database** - items, monsters, drops and icons as a small site for any web host.
- **Patch notes** written from the history of saved changes.
- **Drop table of the whole game**, **charts** (HP, XP, price by level) and a rough **damage calculator**.
- **Mod packs** with a description and picture, a **folder for players** with `Install mod.bat`, and
  `NosTaleFileTools.exe --apply pack.ntmod`.
- **Favourites and recent**, **templates**, **Ctrl+Z / Ctrl+Y** for record edits.
- **Tutorial script and acts** editor, **missing translations** table.
- **Plugins**: your own tools in a small Python file.

Download `NosTaleFileTools.exe` below (Windows, no Python needed). No game files are included.
