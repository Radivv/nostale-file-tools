# NosTale File Tools

Small Python tools for the data files of the **NosTale** game client (the `.NOS` archives in `NostaleData`).

- **list** the files inside a `.NOS` archive
- **unpack** an archive and decode every file to plain text
- **names** - build clean, tab separated tables of item, monster, quest, skill, card, costume and map names in any client language
- a simple **window** for all of it - no command line needed

Pure Python 3.10+, standard library only, no install needed. On Windows there is also a ready `.exe` on the [Releases](https://github.com/Radivv/nostale-file-tools/releases) page. Made by **RG.LAB** while building [NosTale Client Studio](https://github.com/Radivv/NosTale-Client-Studio).

> This project does not contain any game files or any data taken from them. You need your own copy of the game client.

![nostale-file-tools in a terminal](docs/terminal.png)

## Window (GUI)

![Archive tab](docs/gui-archive.png)

Start it with **`NosTaleFileTools.exe`** from Releases, by double-clicking **`NosTaleFileTools.pyw`**, or with `python -m nostale_tools`.

- **Archive** - open any text `.NOS` archive (`NSgtdData`, `NSlangData_*`, `NScliData_*`, ...), search its files, preview them as text, extract the selected files or all of them. Click a column header to sort.
- **Name tables** - pick your `NostaleData` folder (found automatically in the usual install places) and a language, press **Build tables…**, then browse and search the result. **Open tables folder…** shows tables you built earlier.

![Name tables tab](docs/gui-tables.png)

## Command line

```bash
git clone https://github.com/Radivv/nostale-file-tools
cd nostale-file-tools

# what is inside an archive
python -m nostale_tools list "C:/Nostale/NostaleData/NSlangData_UK.NOS"

# decode archives to text files
python -m nostale_tools unpack "C:/Nostale/NostaleData/NSgtdData.NOS"     out/gtd
python -m nostale_tools unpack "C:/Nostale/NostaleData/NSlangData_UK.NOS" out/lang

# name tables (English); use de, fr, es, it, pl, cz, tr for other languages
python -m nostale_tools names out/gtd out/lang out/tables uk
```

Example output of `names` on a 0.9.3 client:

```
items.txt            6964 rows
looks.txt            6243 rows
monsters.txt         2683 rows
monster_info.txt     2724 rows
quests.txt           3273 rows
skills.txt           1578 rows
cards.txt            2767 rows
maps.txt              404 rows
```

| Table | Columns |
|---|---|
| `items.txt` | vnum, price, name |
| `looks.txt` | equipment slot, vnum, name (weapons, armor, hats, wings, costumes, ...) |
| `monsters.txt` | vnum, level, name |
| `monster_info.txt` | vnum, level, drops (`vnum:chance:amount;...`) |
| `quests.txt` | vnum, name |
| `skills.txt` | vnum, cast id, name |
| `cards.txt` | id, 0, effect name (buffs / debuffs) |
| `maps.txt` | first map id, last map id, name |

A few rows of the generated tables (screenshot from my own client; the tables themselves are not part of this repository):

![Generated tables](docs/tables.png)

It can also be used as a library:

```python
from nostale_tools import nos
for entry in nos.read_archive("NSgtdData.NOS"):
    text = nos.decode(entry).decode("cp1250")
```

## File format (short)

```
int32  file count
repeat:
  int32  file number
  int32  name length, then the name
  int32  is_dat   (1 = .dat text, 0 = .lst list)
  int32  data length, then the data
```

- `.dat` (and the `_code_<lang>_*.txt` language files): every block starts with a byte.
  `0xFF` = new line; bit 7 set = packed block, two characters per byte from a 16 entry table
  (digits, space, `-`, `.`, new line); otherwise plain block, every byte XOR `0x33`.
- `.lst`: count, then length-prefixed lines, every byte XOR `0x01`.
- Language files are in the Windows code page of the language: cp1250 (pl, cz), cp1254 (tr), cp1252 (the rest).

All numbers are little endian. Archives with images, models and maps (`NSipData`, `NSmpData`, `NStpData`, ...) use other formats and are not covered.

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

The tests build small fake archives, so they need no game files.

## Related projects

Other open-source projects around NosTale files and clients. Thanks to their authors - the community knowledge they shared made this kind of tool possible. Licences as stated in each repository at the time of writing; always check the repository itself.

| Project | What it is | Licence |
|---|---|---|
| [OnexExplorer](https://github.com/Pumba98/OnexExplorer) (Pumba98) | Windows GUI to open, export and repack `.NOS` archives, including images and models | Boost Software License 1.0 |
| [nosapi_data](https://github.com/zakuciael/nosapi/tree/main/crates/nosapi_data) (zakuciael) | Rust library for parsing `.NOS` files | Apache-2.0 |
| [NosSmooth](https://github.com/Rutherther/NosSmooth) (Rutherther) | C# libraries for NosTale, with a `.NOS` file reader (`NosSmooth.Data.NOSFiles`) | MIT |
| [devtale](https://github.com/imxeno/devtale) (imxeno) | Toolkit for NosTale development | GPL-3.0 |
| [NosTaleSDK](https://github.com/ApourtArtt/NosTaleSDK) (ApourtArtt) | C++ SDK for client mods | MIT on the `V1` branch; the newer default branch has no licence file |
| [NosCore](https://github.com/NosCoreIO/NosCore) | Server emulator (C#) that also reads the client data | MIT |
| [NosTale Client Studio](https://github.com/Radivv/NosTale-Client-Studio) | My client mod and window editor, uses tables made by this tool | MIT |

## Is it legal to use or change code from these projects?

Short answer: **it depends on the licence of each project.** This is general information, not legal advice.

**This repository** is an independent implementation. It was written from the description of the file format and checked against my own game client; **no code was copied** from the projects above. A file format is not protected by copyright the way code is - knowing how bytes are laid out and writing your own reader is normal reverse engineering for interoperability. You may use this code under the MIT licence.

**If you want to reuse or change code from another project:**

| Licence | Can I copy and change it? | What I must do |
|---|---|---|
| MIT, Boost | Yes, also in closed or paid projects | Keep the copyright notice and licence text (Boost: in source copies) |
| Apache-2.0 | Yes, also in closed or paid projects | Keep the licence and `NOTICE` file, mark files you changed |
| GPL-3.0 | Yes | Your whole program must also be GPL-3.0 and you must publish its source when you share it |
| No licence file | **No** - all rights reserved by default | Ask the author for permission |

**Game files are a different matter.** The archives, texts, images and data inside them belong to Gameforge / Entwell. Reading your own copy for your own use is one thing, but **publishing extracted data** (for example the generated tables) can break copyright and the game's terms of service. That is why `.gitignore` here blocks `.NOS`, `.dat` and output folders. Also note that the official game terms may forbid modifying the client; private servers are a grey area at best.

## Disclaimer

NosTale is a registered trademark of Gameforge 4D GmbH / Entwell Co., Ltd. This project is not affiliated with, endorsed by or connected to Gameforge or Entwell. It contains no game assets.

## Licence

MIT - see [LICENSE](LICENSE). © 2026 Radivv (RG.LAB)
