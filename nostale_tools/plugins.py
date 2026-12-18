"""Plugins: your own tools inside the program.

A plugin is a .py file in the "plugins" folder (About page shows where it is). The program runs it at start
and calls its  register(app)  function:

    def register(app):
        app.add_tool("Count the swords", lambda: count(app))

    def count(app):
        dat = app.dat_file("Item.dat")[1]            # nostale_tools.datedit.DatFile
        swords = [v for v in dat.vnums() if "Sword" in app.name_fn("item")(v)]
        app.status.set(f"{len(swords)} swords")

Everything the program itself uses is open to a plugin: app.dat_file(), app.lang_file(), app.mark_dirty(),
the modules of nostale_tools. A plugin is ordinary Python and can do anything Python can - only use
plugins from people you trust.
"""
from __future__ import annotations

import importlib.util
import os
import sys
import traceback


def folders(settings_dir: str) -> list[str]:
    out = [os.path.join(settings_dir, "plugins")]
    base = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(sys.argv[0] or "."))
    out.append(os.path.join(base, "plugins"))
    return out


def load_all(app, settings_dir: str) -> list[tuple[str, str]]:
    """Load every plugin. Returns (file name, "ok" or the error)."""
    result = []
    seen = set()
    for folder in folders(settings_dir):
        if not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".py") or name.startswith("_") or name in seen:
                continue
            seen.add(name)
            path = os.path.join(folder, name)
            try:
                spec = importlib.util.spec_from_file_location("nostale_plugin_" + name[:-3], path)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if not hasattr(mod, "register"):
                    raise AttributeError("the plugin has no register(app) function")
                mod.register(app)
                result.append((name, "ok"))
            except Exception as e:  # noqa: BLE001  - a broken plugin must not stop the program
                traceback.print_exc()
                result.append((name, f"{type(e).__name__}: {e}"))
    return result
