# Plugins

A plugin is one `.py` file that adds your own tool to the program. Put it into the plugins folder (its path is
shown at the bottom of the **About** page; a `plugins` folder next to `NosTaleFileTools.exe` works too) and
start the program again. Your tool appears at the end of the **Tools ▾** menu.

```python
# count_swords.py
def register(app):
    app.add_tool("Count the swords", lambda: count(app))


def count(app):
    dat = app.dat_file("Item.dat")[1]                 # nostale_tools.datedit.DatFile
    name = app.name_fn("item")                         # number -> name in the database language
    swords = [v for v in dat.vnums() if "Sword" in name(v)]
    app.status.set(f"{len(swords)} swords")
```

## What a plugin can use

| Call | What it gives |
|---|---|
| `app.dat_file("monster.dat")` | `(archive path, DatFile)` - records of a data file, editable |
| `app.lang_file("uk", "Item")` | `(archive path, LangFile)` - texts of one language table |
| `app.name_fn("monster")` | function: number → name |
| `app.mark_dirty(path, "what changed")` | tells the program there is something to save |
| `app.refresh_records("monster", [1, 2])` | updates the database lists after a change |
| `app.gd` | the database: `app.gd["items"]["21"]`, `app.gd["monsters"]["42"]` |
| `app.status.set("text")` | the line at the bottom of the window |
| `nostale_tools.gameedit`, `bulk`, `checks`, `maps`, `zlibnos`, … | every module of the program |

A change example - all bosses get 10% more HP:

```python
from nostale_tools import bulk, gamedata


def register(app):
    app.add_tool("Bosses: HP +10%", lambda: go(app))


def go(app):
    path, dat = app.dat_file("monster.dat")
    bosses = [v for v in dat.vnums() if gamedata.monster(dat.record(v)).get("boss")]
    changed = bulk.change("monster", dat, bosses, "hp", "percent", 10)
    if changed:
        app.mark_dirty(path, f"{len(changed)} bosses: HP +10%")
        app.refresh_records("monster", [c[0] for c in changed])
```

Nothing is written to the game files until **Save** is pressed, as with every other tool.

A plugin is ordinary Python and can do anything Python can. Only use plugins from people you trust.
