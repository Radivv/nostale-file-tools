"""Comfort: tabs in the database, records edited last on the Home page, own keyboard shortcuts, larger letters, the to-do list
of a mod, several clients with names, and records copied from one client to another.  App inherits ComfortMixin.
"""
from __future__ import annotations

import hashlib
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import gameedit, i18n, windrop
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
ZOOMS = (100, 115, 130, 150)
TAKEN_KEYS = {"Control-s", "Control-z", "Control-y", "Control-f", "Control-k", "Control-c", "Control-v", "Control-x", "Control-a",
              "Control-Shift-Z", "Control-t", "Control-w", "F1", "F5"} | {f"Control-Key-{i}" for i in range(1, 9)}


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ComfortMixin:
    COMFORT_TOOLS = [("To-do list of the mod…", "open_todo"), ("My clients…", "open_clients"),
                     ("Copy the picked records (for another client)", "records_copy"), ("Paste the copied records…", "records_paste"),
                     None, ("Own keyboard shortcuts…", "open_own_keys"), ("Size of the letters…", "open_zoom")]

    # ------------------------------------------------------------------ 151: larger letters
    def zoom_start(self) -> None:
        """Before anything is drawn: letters are measured in points, so one number makes all of them larger."""
        try:
            z = float(self.settings().get("zoom", 100)) / 100
        except (TypeError, ValueError):
            z = 1.0
        self.zoom = z if 0.8 <= z <= 2 else 1.0
        if self.zoom != 1.0:
            self.tk.call("tk", "scaling", float(self.tk.call("tk", "scaling")) * self.zoom)

    def z(self, n: int) -> int:
        """A width or height in pixels that has to grow with the letters."""
        return int(n * getattr(self, "zoom", 1.0))

    def z_size(self, size: str) -> str:
        """"860x600" for a window, larger with large letters but never larger than the screen."""
        w, h = (int(v) for v in size.split("x"))
        if getattr(self, "zoom", 1.0) == 1.0:
            return size
        return f"{min(self.z(w), self.winfo_screenwidth() - 20)}x{min(self.z(h), self.winfo_screenheight() - 80)}"

    def open_zoom(self, value: int | None = None):
        now = int(self.settings().get("zoom", 100))
        win = self._form("Size of the letters", "For tired eyes or a large screen. The program has to start again for it; unsaved "
                         "changes are asked about first.", (("zoom", "Size %", now, [str(z) for z in ZOOMS]),), "520x260")

        def go():
            z = int(win.v["zoom"].get())
            self.settings()["zoom"] = z
            self.settings_save()
            win.destroy()
            if not getattr(self, "_testing", False) and z != now and messagebox.askyesno(
                    "Size of the letters", "Start the program again now?"):
                self.restart_program()
            return z
        self.button(win.bar, "Apply", go, "ok", "Accent.TButton").pack(side="right")
        win.go = go
        return win

    # ------------------------------------------------------------------ 148: tabs in the database
    def tabs_build(self, parent) -> None:
        self.db_tabs = [{"cat": "items", "q": "", "sel": None}]
        self.db_tab = 0
        self.tab_bar = tk.Frame(parent, bg=G.BG)
        self.tab_bar.pack(fill="x", pady=(0, 6))
        self.bind_all("<Control-t>", lambda _e: self.tab_new() if self.current == "database" else None)
        self.bind_all("<Control-w>", lambda _e: self.tab_close() if self.current == "database" else None)
        self.tabs_draw()

    def tabs_draw(self) -> None:
        for w in self.tab_bar.winfo_children():
            w.destroy()
        titles = {k: t for k, _, t, _ in G.CATS}
        for i, t in enumerate(self.db_tabs):
            on = i == self.db_tab
            bg = G._c("#2a2618") if on else G.PANEL
            f = tk.Frame(self.tab_bar, bg=bg, cursor="hand2")
            f.pack(side="left", padx=(0, 4))
            text = T(titles.get(t["cat"], t["cat"])) + (f": {t['q'][:14]}" if t["q"] else "")
            lab = tk.Label(f, text=text, bg=bg, fg=G.ACCENT if on else G.DIM, font=(G.UI, 9, "bold" if on else "normal"), padx=10,
                           pady=4)
            lab.pack(side="left")
            lab.bind("<Button-1>", lambda _e, i=i: self.tab_go(i))
            lab.bind("<Button-2>", lambda _e, i=i: self.tab_close(i))
            if len(self.db_tabs) > 1:
                x = tk.Label(f, text="×", bg=bg, fg=G.DIM, font=(G.UI, 10), padx=6)
                x.pack(side="left")
                x.bind("<Button-1>", lambda _e, i=i: self.tab_close(i))
        plus = tk.Label(self.tab_bar, text="+", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10, "bold"), padx=10, pady=3, cursor="hand2")
        plus.pack(side="left")
        plus.bind("<Button-1>", lambda _e: self.tab_new())

    def tab_keep(self) -> None:
        """Remember what the current tab shows."""
        t = self.db_tabs[self.db_tab]
        t["cat"], t["q"] = self.db_cat, self.db_filter.get()
        sel = self.db_tree.selection() if self.db else ()
        t["sel"] = sel[0] if sel else None

    def tab_go(self, i: int, keep: bool = True) -> None:
        if keep:
            self.tab_keep()
        self.db_tab = max(0, min(i, len(self.db_tabs) - 1))
        t = self.db_tabs[self.db_tab]
        self._tab_moving = True
        try:
            self.db_filter.set(t["q"])
            self.db_show(t["cat"])
        finally:
            self._tab_moving = False
        if t["sel"] and self.db and self.db_tree.exists(t["sel"]):
            self.db_tree.selection_set(t["sel"])
            self.db_tree.see(t["sel"])
        self.tabs_draw()

    def tab_new(self) -> None:
        if len(self.db_tabs) >= 8:
            self.status.set("Eight tabs are the most.")
            return
        self.tab_keep()
        t = dict(self.db_tabs[self.db_tab], q="")
        self.db_tabs.insert(self.db_tab + 1, t)
        self.tab_go(self.db_tab + 1, keep=False)

    def tab_close(self, i: int | None = None) -> None:
        if len(self.db_tabs) < 2:
            return
        i = self.db_tab if i is None else i
        self.tab_keep()
        del self.db_tabs[i]
        self.tab_go(self.db_tab - 1 if i < self.db_tab or self.db_tab >= len(self.db_tabs) else self.db_tab, keep=False)

    def tab_changed(self) -> None:
        """The list or the filter changed: write it on the tab."""
        if getattr(self, "db_tabs", None) and not getattr(self, "_tab_moving", False):
            t = self.db_tabs[self.db_tab]
            if (t["cat"], t["q"]) != (self.db_cat, self.db_filter.get()):
                t["cat"], t["q"] = self.db_cat, self.db_filter.get()
                self.tabs_draw()

    # ------------------------------------------------------------------ 149: edited last, on the Home page
    def last_edited_draw(self) -> None:
        box = getattr(self, "last_box", None)
        if box is None:
            return
        for w in box.winfo_children():
            w.destroy()
        if self.news_waiting():
            self.button(box, "The game was updated: what is new…", self.open_news, "warn", "Accent.TButton").pack(
                side="left", padx=(0, 10))
        if not self.db or not self.marks().recent:                 # nothing done here yet
            self.button(box, "Show me how…", self.open_show_me, "ok", "Small.TButton").pack(side="left", padx=(0, 10))
        if not self.db:
            return
        rows = [(k, v) for k, v in self.marks().recent if k in gameedit.KINDS][:4]
        todo = [x for x in self.todo_list() if not x.get("done")]
        if todo:
            self.button(box, M(f"To do: {len(todo)}"), self.open_todo, "ok", "Small.TButton").pack(side="left", padx=(0, 10))
        if rows:
            tk.Label(box, text=T("Edited last") + ":", bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(0, 6))
        for k, v in rows:
            try:
                name = (self.name_fn(k)(int(v)) or "").replace("^", " ")
            except Exception:  # noqa: BLE001
                continue
            self.button(box, f"{name[:20] or T(gameedit.KINDS[k]['title'])}  #{v}", lambda k=k, v=v: self.open_editor(k, str(v)),
                        None, "Small.TButton").pack(side="left", padx=(0, 6))

    # ------------------------------------------------------------------ 150: own shortcuts
    def own_keys_bind(self) -> None:
        for seq in getattr(self, "_own_bound", []):
            self.unbind_all(f"<{seq}>")
        self._own_bound = []
        for label, seq in self.settings().get("keys", {}).items():
            try:
                self.bind_all(f"<{seq}>", lambda _e, label=label: self.run_tool(label))
                self._own_bound.append(seq)
            except tk.TclError:
                continue

    def run_tool(self, label: str):
        fn = dict(self.tool_items()).get(label)
        return fn() if fn else None

    def open_own_keys(self):
        win = self._form("Own keyboard shortcuts", "Pick a tool, click the field and press the keys (with Ctrl, Alt or F2 to F12). "
                         "Delete takes the keys away.", (("find", "Look for", "", None), ("keys", "Keys", "", None)), "760x640")
        tree = self.tree(win.box, ("tool", "keys"), (480, 180), icon_col=False)
        tools = [label for label, _ in self.tool_items()]
        keys = self.settings().setdefault("keys", {})

        def fill(*_):
            q = win.v["find"].get().strip().lower()
            keep = tree.selection()
            tree.delete(*tree.get_children())
            rows = sorted((t for t in tools if not q or q in T(t).lower()), key=lambda t: (t not in keys, T(t).lower()))
            for i, t in enumerate(rows):
                tree.insert("", "end", iid=str(tools.index(t)), values=(T(t), nice_keys(keys.get(t, ""))),
                            tags=("odd",) if i % 2 else ())
            tree.selection_set([i for i in keep if tree.exists(i)])

        def give(seq: str) -> bool:
            if not tree.selection():
                win.out.configure(text=T("Pick a tool in the list first."), fg=G.RED)
                return False
            tool = tools[int(tree.selection()[0])]
            if not seq:
                keys.pop(tool, None)
            else:
                if seq in TAKEN_KEYS:
                    win.out.configure(text=M(f"{nice_keys(seq)} is used by the program itself."), fg=G.RED)
                    return False
                for t in [t for t, s in keys.items() if s == seq]:
                    del keys[t]
                keys[tool] = seq
            self.settings_save()
            self.own_keys_bind()
            win.v["keys"].set(nice_keys(seq))
            win.out.configure(text=T(tool) + "  →  " + (nice_keys(seq) or "-"), fg=G.GREEN)
            fill()
            return True

        def press(ev):
            if ev.keysym in ("Delete", "BackSpace"):
                give("")
                return "break"
            seq = sequence(ev)
            if seq:
                give(seq)
            return "break"
        for w in win.winfo_children():
            for c in w.winfo_children():
                if isinstance(c, ttk.Entry) and str(c.cget("textvariable")) == str(win.v["keys"]):
                    c.bind("<KeyPress>", press)
        win.v["find"].trace_add("write", fill)
        fill()
        win.give, win.tree, win.tools = give, tree, tools
        return win

    # ------------------------------------------------------------------ 157: to-do list
    def _client_key(self) -> str:
        return os.path.normcase(os.path.abspath(self.game_dir.get() or "."))

    def todo_list(self) -> list[dict]:
        return self._json("todo.json").setdefault(self._client_key(), [])

    def open_todo(self):
        todo = self.todo_list()
        win = self._form("To-do list of the mod", "What is still to be done, for this client. A line can belong to a record: pick the "
                         "record in the database first and it is added with it. Double-click ticks a line off.",
                         (("text", "New line", "", None), ("with", "With the picked record", False, bool)), "780x620")
        tree = self.tree(win.box, ("done", "text", "record"), (50, 440, 200), icon_col=False)

        def fill():
            tree.delete(*tree.get_children())
            for i, x in enumerate(todo):
                rec = ""
                if x.get("kind"):
                    try:
                        rec = f"#{x['vnum']} " + (self.name_fn(x["kind"])(int(x["vnum"])) or "")
                    except Exception:  # noqa: BLE001
                        rec = f"{x['kind']} {x['vnum']}"
                tree.insert("", "end", iid=str(i), values=("✔" if x.get("done") else "", x["text"], rec), tags=("odd",) if i % 2 else ())
            left = sum(1 for x in todo if not x.get("done"))
            win.out.configure(text=M(f"{left} to do, {len(todo) - left} done"), fg=G.TEXT)
            self._json_save("todo.json")
            self.last_edited_draw()

        def add(*_):
            text = win.v["text"].get().strip()
            if not text:
                return None
            x = {"text": text[:300]}
            if win.v["with"].get() and self.db and self.db_cat in gameedit.CAT_KIND and self.db_tree.selection():
                x["kind"], x["vnum"] = self._selected_game_object()
            todo.append(x)
            win.v["text"].set("")
            fill()
            return x

        def tick(*_):
            for i in tree.selection():
                todo[int(i)]["done"] = not todo[int(i)].get("done")
            fill()

        def move(d):
            if not tree.selection():
                return
            i = int(tree.selection()[0])
            j = i + d
            if 0 <= j < len(todo):
                todo[i], todo[j] = todo[j], todo[i]
                fill()
                tree.selection_set(str(j))

        def drop(done_only=False):
            gone = [i for i, x in enumerate(todo) if x.get("done")] if done_only else [int(i) for i in tree.selection()]
            for i in sorted(gone, reverse=True):
                del todo[i]
            fill()

        def go():
            if tree.selection() and todo[int(tree.selection()[0])].get("kind"):
                x = todo[int(tree.selection()[0])]
                self.open_editor(x["kind"], str(x["vnum"]))

        def save(path=None):
            path = path or filedialog.asksaveasfilename(parent=win, defaultextension=".txt", initialfile="todo.txt",
                                                        filetypes=[("Text", "*.txt")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write("\n".join(f"[{'x' if x.get('done') else ' '}] {x['text']}" for x in todo) + "\n")
            return path
        win.bind("<Return>", add)
        tree.bind("<Double-1>", tick)
        self.button(win.bar, "Add", add, "ok", "Accent.TButton").pack(side="left")
        self.button(win.bar, "Done / not done", tick, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "▲", lambda: move(-1), None, "Small.TButton").pack(side="left")
        self.button(win.bar, "▼", lambda: move(1), None, "Small.TButton").pack(side="left", padx=(4, 6))
        self.button(win.bar, "Open the record", go, None, "Small.TButton").pack(side="left")
        self.button(win.bar, "Delete", drop, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Clear what is done", lambda: drop(True), None, "Small.TButton").pack(side="right")
        self.button(win.bar, "Save as text…", save, None, "Small.TButton").pack(side="right", padx=6)
        fill()
        win.add, win.tick, win.move, win.drop, win.save, win.tree = add, tick, move, drop, save, tree
        return win

    # ------------------------------------------------------------------ 158: several clients
    def tables_dir(self, lang: str, folder: str | None = None) -> str:
        """Where the database of a client is kept: every client has its own."""
        key = os.path.normcase(os.path.abspath(folder or self.game_dir.get() or "."))
        return os.path.join(G.CACHE, "db_" + hashlib.md5(key.encode("utf-8")).hexdigest()[:10], f"tables_{lang}")

    def db_of_client(self) -> bool:
        """Show the database built for the chosen client, or none. True when there is one."""
        want = self.settings().get("db_lang", {}).get(self._client_key())
        for code, _ in G.LANGS:                              # versions up to 3.27 kept one database for all clients
            old = os.path.join(G.CACHE, f"tables_{code}")
            if os.path.isdir(old) and self.game_dir.get() and not os.path.isdir(self.tables_dir(code)):
                os.makedirs(os.path.dirname(self.tables_dir(code)), exist_ok=True)
                os.replace(old, self.tables_dir(code))
        order = ([want] if want else []) + [c for c, _ in G.LANGS if c != want]
        for code in order:
            d = self.tables_dir(code)
            if os.path.isfile(os.path.join(d, "items.txt")):
                self.load_db(d, code)
                return True
        have = [i for i, (c, _) in enumerate(G.LANGS) if os.path.isfile(self.gpath(f"NSlangData_{c.upper()}.NOS"))]
        if have:                                              # names in the language of the program when the client has it
            self.db_lang_box.current(next((i for i in have if G.LANGS[i][0] == i18n.LANG), have[0]))
        self.db = {}
        self.gd = {"items": {}, "monsters": {}, "skills": {}, "buffs": {}}
        self.items_by, self.mon_by, self.icon_of, self.slot_of = {}, {}, {}, {}
        for w in self.db_box.winfo_children():
            if w is not self.db_empty:
                w.destroy()
        self.db_tree = self.tree(self.db_box, ("id", "value", "name"), (80, 80, 300))
        self.db_empty.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.db_empty.lift()
        for _row, _lab, cnt in self.cat_rows.values():
            cnt.configure(text="")
        self.db_count.configure(text="")
        return False

    def client_name(self, folder: str) -> str:
        return self.settings().get("client_names", {}).get(os.path.normcase(os.path.abspath(folder)), "")

    def open_clients(self):
        win = self._list_window("My clients", "Every game folder you used, with its own database, notes, to-do list and server "
                                "world. Give them names and switch with a double-click.",
                                ("now", "name", "changed files", "folder"), (50, 180, 100, 420),
                                [("", "", "", d) for d in self.settings().get("recent", []) if os.path.isdir(d)])
        st = {"rows": []}

        def fill():
            win.tree.delete(*win.tree.get_children())
            st["rows"] = [d for d in self.settings().get("recent", []) if os.path.isdir(d)]
            for i, d in enumerate(st["rows"]):
                here = os.path.normcase(d) == os.path.normcase(self.game_dir.get() or "")
                baks = sum(1 for f in os.listdir(d) if f.lower().endswith(".bak"))
                win.tree.insert("", "end", iid=str(i), values=("●" if here else "", self.client_name(d) or os.path.basename(
                    os.path.dirname(d)), baks or "", d), tags=("odd",) if i % 2 else ())

        def picked():
            return st["rows"][int(win.tree.selection()[0])] if win.tree.selection() else None

        def switch(*_):
            d = picked()
            if d and self.use_game_dir(d):
                fill()
                return True
            return False

        def name(text=None):
            d = picked()
            if not d:
                return None
            if text is None:
                text = simpledialog.askstring(T("My clients"), T("Name of this client:"), initialvalue=self.client_name(d), parent=win)
            if text is None:
                return None
            self.settings().setdefault("client_names", {})[os.path.normcase(os.path.abspath(d))] = text.strip()[:40]
            self.settings_save()
            fill()
            return text

        def add():
            d = filedialog.askdirectory(title=T("Game folder"), parent=win)
            if d and os.path.isdir(os.path.join(d, "NostaleData")):
                d = os.path.join(d, "NostaleData")
            if d:
                rec = self.settings().setdefault("recent", [])
                if os.path.normcase(d) not in [os.path.normcase(x) for x in rec]:
                    rec.append(os.path.normpath(d))
                    self.settings_save()
                fill()
            return d

        def forget():
            d = picked()
            if d and os.path.normcase(d) != os.path.normcase(self.game_dir.get() or ""):
                self.settings()["recent"] = [x for x in self.settings().get("recent", []) if x != d]
                self.settings_save()
                fill()
        win.tree.bind("<Double-1>", switch)
        self.button(win.bar, "Use this client", switch, "ok", "Accent.TButton").pack(side="right", padx=8)
        self.button(win.bar, "Name…", name, None, "Small.TButton").pack(side="left", padx=(8, 0))
        self.button(win.bar, "Add a folder…", add, None, "Small.TButton").pack(side="left", padx=6)
        self.button(win.bar, "Take off the list", forget, None, "Small.TButton").pack(side="left")
        fill()
        win.switch, win.name, win.fill = switch, name, fill
        return win

    # ------------------------------------------------------------------ 161: records from client to client
    def _record_clip(self) -> str:
        return os.path.join(G.CACHE, "copied_records.ntrec")

    def records_copy(self):
        os.makedirs(G.CACHE, exist_ok=True)
        out = self.export_records(out=self._record_clip())
        if out:
            self.status.set("Copied. Switch to the other client (My clients) and choose Paste the copied records.")
        return out

    # ------------------------------------------------------------------ 154: files dropped on the window
    def drop_start(self) -> None:
        try:
            self.drop_target = windrop.DropTarget(self, self.dropped)
        except Exception as e:  # noqa: BLE001  - only a convenience, the program works without it
            print("drag and drop:", e)

    def dropped(self, paths: list[str]) -> str:
        """Do the usual thing with files dropped on the window. Returns what it was."""
        path = paths[0]
        ext = os.path.splitext(path)[1].lower()
        self.lift()
        if os.path.isdir(path):
            inner = os.path.join(path, "NostaleData")
            if os.path.isdir(inner) or os.path.isfile(os.path.join(path, "NSgtdData.NOS")):
                self.use_game_dir(inner if os.path.isdir(inner) else path)
                self.show("home")
                return "game"
        elif ext == ".nos":
            self.show("explorer")
            self.open_archive(path)
            return "archive"
        elif ext == ".ntmod":
            if self._need_saved():
                self.modpack_preview(path)
            return "pack"
        elif ext == ".ntmap":
            self.map_box_load(path)
            return "map"
        elif ext == ".ntrec":
            if self._need_db():
                self.import_records(path)
            return "records"
        elif ext in (".obj", ".stl"):
            self.open_own_model(path)
            return "model"
        elif ext in (".png", ".bmp"):
            if self.current == "gallery" and getattr(self, "ga_sel_entry", None):
                self._dropped_picture = path
                self.gallery_replace()
                self._dropped_picture = ""
                return "picture"
            self.status.set(T("To replace a picture: click it in the Gallery first, then drop your file on the window."))
            return "hint"
        self.status.set(T("You can drop here: .NOS, mod packs, maps, records, OBJ and STL models, pictures and a game folder."))
        return ""

    def records_paste(self, on_taken=None):
        if not os.path.isfile(self._record_clip()):
            messagebox.showinfo("Record file", "Nothing is copied yet: pick records in the database and choose Copy the picked "
                                "records.")
            return []
        if not self._need_db():
            return []
        return self.import_records(self._record_clip(), on_taken)


# ---------------------------------------------------------------- keys as tkinter writes them
def sequence(ev) -> str:
    """A key press as a tkinter sequence: "Control-Shift-m", "F6"; "" for keys that cannot be a shortcut."""
    key = ev.keysym
    if key in ("Control_L", "Control_R", "Shift_L", "Shift_R", "Alt_L", "Alt_R", "ISO_Level3_Shift", "Caps_Lock", "Escape", "Tab"):
        return ""
    ctrl, alt = bool(ev.state & 0x4), bool(ev.state & (0x20000 if sys.platform == "win32" else 0x8))
    shift = bool(ev.state & 0x1)
    function = key[0] == "F" and key[1:].isdigit()
    if not (ctrl or alt or function):
        return ""
    if len(key) == 1:
        key = key.upper() if shift else key.lower()
        if key.isdigit():
            key = f"Key-{key}"
    return "-".join((["Control"] if ctrl else []) + (["Alt"] if alt else []) + (["Shift"] if shift else []) + [key])


def nice_keys(seq: str) -> str:
    return " + ".join({"Control": "Ctrl"}.get(p, p.upper() if len(p) == 1 else p) for p in seq.split("-") if p != "Key") if seq else ""
