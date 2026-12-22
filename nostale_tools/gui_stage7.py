"""Road map, stage 7: quest lines, a quest like the player sees it, levels without quests, dialogs written as text
and a check of all dialogs.  App inherits Stage7Mixin.
"""
from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from . import datedit, gameedit, i18n, npctalk, questtools
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class Stage7Mixin:
    STAGE7_TOOLS = [("Quest lines…", "open_quest_lines"), ("Quest like the player sees it…", "open_quest_view"),
                    ("Quests by level (gaps)…", "open_quest_levels"), ("New NPC dialog as text…", "open_dialog_writer"),
                    ("Check all NPC dialogs…", "open_dialog_check")]

    # ------------------------------------------------------------------ shared
    def _quest_words(self, vnum) -> dict:
        """What the player reads and what the numbers mean."""
        _, dat = self.dat_file(self.kind_file("quest"))
        _, lf = self.lang_file(self.db_lang or "uk", "quest")
        rec = dat.record(vnum)
        q = gameedit.quest(rec)
        get = (lambda k: lf.get(k).replace("[n]", " ").strip() if lf and k else "")
        return {"title": get(q["name_key"]), "task": get(q["desc_key"]), "type": q["quest_type"],
                "goals": [questtools.goal_text(q["quest_type"], g, self._mname, self._iname, self._map_name)
                          for g in questtools.goals(dat, vnum)],
                "from": abs(q["level_min"]), "to": q["level_max"], "prizes": q["prizes"],
                "next": questtools.links(dat, vnum), "values": gameedit.values("quest", dat, vnum)[1]}

    def _prize_words(self, number) -> tuple[str, list[int]]:
        """(text of a quest prize, item numbers in it)"""
        _, dat = self.dat_file(self.kind_file("prize"))
        if str(number) not in dat.index:
            return M(f"prize {number} does not exist"), []
        p = gameedit.prize(dat.record(number))
        its = [x for x in (p["values"][:4] if p["prize_type"] in (7, 14) else p["values"]) if x > 0] \
            if p["prize_type"] in (7, 8, 14) else []
        return gameedit.prize_text(p, self._iname), its

    # ------------------------------------------------------------------ 76, 82: lines
    def copy_quest_line(self, quests: list[int], first: int, find: str = "", repl: str = "") -> dict[int, int]:
        """Copy quests under new numbers; links inside the line point to the copies. {old: new}"""
        path, dat = self.dat_file(self.kind_file("quest"))
        done = dict(self.copy_set("quest", quests, first, find, repl))
        questtools.relink(dat, done)
        self.mark_dirty(path, f"copy of a quest line ({len(done)} quests)")
        return done

    def open_quest_lines(self, quest: int | None = None):
        if not self._need_db():
            return None
        path, dat = self.dat_file(self.kind_file("quest"))
        win = self.tool_window("Quest lines", "1160x700")
        tk.Label(win, text=T("Quest lines"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16,
                                                                                               pady=(12, 0))
        tk.Label(win, text=T("Quests that follow each other. Pick a line on the left; on the right are its quests in "
                             "order. Double-click opens a quest. Quests that split by class are listed one after the "
                             "other."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=1100, justify="left").pack(
            anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(side="bottom", fill="x", padx=16, pady=12)
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        left = tk.Frame(body, bg=G.BG, width=self.z(380))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        flt = tk.StringVar()
        ttk.Entry(left, textvariable=flt).pack(fill="x", pady=(0, 6))
        llist = self.tree(left, ("quest", "title", "steps"), (60, 230, 50), icon_col=False)
        right = tk.Frame(body, bg=G.BG)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))
        steps = self.tree(right, ("step", "quest", "kind", "task", "level", "goal"), (50, 60, 190, 230, 70, 170),
                          icon_col=False)
        st = {"lines": [], "line": [], "words": {}}

        def words(v):
            if v not in st["words"]:
                st["words"][v] = self._quest_words(v)
            return st["words"][v]

        def fill(keep=None):
            st["lines"], st["words"] = questtools.lines(dat), {}
            show_lines(keep)

        def show_lines(keep=None):
            llist.delete(*llist.get_children())
            q = flt.get().strip().lower()
            for i, ln in enumerate(st["lines"]):
                title = words(ln[0])["title"]
                if q and q not in title.lower() and (not q.isdigit() or int(q) not in ln):
                    continue
                llist.insert("", "end", iid=str(i), values=(ln[0], title, len(ln)))
                if keep is not None and keep in ln:
                    llist.selection_set(str(i))
                    llist.see(str(i))
            if keep is not None and not llist.selection():
                show([keep])

        def show(line):
            st["line"] = line
            steps.delete(*steps.get_children())
            for n, v in enumerate(line, 1):
                w = words(v)
                steps.insert("", "end", iid=str(v), tags=("odd",) if n % 2 else (), values=(
                    n, v, T(questtools.TYPES.get(w["type"], "")) or w["type"], w["task"], f"{w['from']}-{w['to']}",
                    ",  ".join(w["goals"])))

        def pick(_e=None):
            sel = llist.selection()
            if sel:
                show(st["lines"][int(sel[0])])

        def chosen():
            sel = steps.selection()
            if not sel:
                messagebox.showinfo("Quest lines", "Pick a quest of the line first.", parent=win)
                return None
            return int(sel[0])

        def changed(quests, keep):
            self.mark_dirty(path, "quest line")
            self.refresh_records("quest", quests)
            fill(keep)

        def add(new=None):
            place = chosen()
            if place is None:
                return False
            new = new if new is not None else simpledialog.askinteger(
                T("Quest lines"), T("Number of the quest to put behind the marked one:"), parent=win)
            if new is None:
                return False
            try:
                questtools.insert_after(dat, new, place)
            except ValueError as e:
                messagebox.showerror("Quest lines", M(str(e)), parent=win)
                return False
            changed([place, new], place)
            return True

        def out():
            v = chosen()
            if v is None:
                return False
            rest = [q for q in st["line"] if q != v]
            try:
                quests = questtools.take_out(dat, v)
            except ValueError as e:
                messagebox.showerror("Quest lines", M(str(e)), parent=win)
                return False
            changed(quests, rest[0] if rest else v)
            return True

        def copy(first=None, find=None, repl=None):
            if not st["line"]:
                messagebox.showinfo("Quest lines", "Pick a line on the left first.", parent=win)
                return None
            if first is None:
                free = max((q for q in dat.vnums() if q < 9000), default=0) + 1
                first = simpledialog.askinteger(T("Copy the line"), T("First new number:"), initialvalue=free,
                                                parent=win)
                if first is None:
                    return None
                find = words(st["line"][0])["title"]
                repl = simpledialog.askstring(T("Copy the line"), T("Title of the new line:"), initialvalue=find,
                                              parent=win)
                if repl is None:
                    return None
            done = self.copy_quest_line(st["line"], first, find or "", repl or "")
            self.refresh_records("quest", list(done.values()))
            fill(next(iter(done.values()), None))
            self.status.set(M(f"{len(done)} quests copied - your server must know them too"))
            return done

        def view():
            v = chosen()
            return self.open_quest_view(v) if v is not None else None
        llist.bind("<<TreeviewSelect>>", pick)
        steps.bind("<Double-1>", lambda e: steps.selection() and self.open_editor("quest", steps.selection()[0]))
        flt.trace_add("write", lambda *_: show_lines())
        self.button(bar, "Copy the line…", copy, None, "Accent.TButton").pack(side="right")
        self.button(bar, "Put a quest behind this one…", add, None, "Small.TButton").pack(side="right", padx=8)
        self.button(bar, "Take out of the line", out, None, "Small.TButton").pack(side="right")
        self.button(bar, "Like the player sees it", view, None, "Small.TButton").pack(side="left")
        fill(quest)
        win.st, win.llist, win.steps, win.show, win.add, win.out, win.copy, win.fill = (
            st, llist, steps, show, add, out, copy, fill)
        return win

    # ------------------------------------------------------------------ 85, 78: like the player sees it
    def open_quest_view(self, quest: int | None = None):
        if not self._need_db():
            return None
        if quest is None:
            got = self._picked("quest")
            quest = int(got) if got else simpledialog.askinteger(T("Quest like the player sees it"),
                                                                 T("Quest number:"), parent=self)
            if quest is None:
                return None
        _, dat = self.dat_file(self.kind_file("quest"))
        if str(quest) not in dat.index:
            self._missing("quest", quest)
            return None
        w = self._quest_words(quest)
        win = self.tool_window("Quest like the player sees it", "560x640")
        win.photos = []
        box = self.card(win)
        box.pack(fill="both", expand=True, padx=16, pady=16)

        def line(text, colour=None, size=10, bold=False, pady=(0, 2)):
            tk.Label(box, text=text, bg=G.PANEL, fg=colour or G.TEXT, font=(G.UI, size, "bold" if bold else "normal"),
                     wraplength=490, justify="left", anchor="w").pack(fill="x", padx=16, pady=pady)
        line(w["title"] or "-", G.ACCENT, 14, True, (14, 0))
        line(M(f"Quest {quest}") + f"  ·  {T(questtools.TYPES.get(w['type'], '')) or w['type']}  ·  "
             + M(f"level {w['from']} to {w['to']}"), G.DIM, 9)
        line(w["task"] or "-", None, 12, False, (10, 4))
        for g in w["goals"]:
            if g:
                line("☐  " + g, G.GREEN, 10)
        x = w["values"]
        if (x.get("target_map") or 0) > 0:
            line("➤  " + M(f"arrow on the map: {self._map_name(x['target_map']) or x['target_map']} "
                           f"({x['target_x']}, {x['target_y']})"), G.BLUE, 9)
        line(T("Prizes"), G.DIM, 9, True, (12, 2))
        if not w["prizes"]:
            line(T("none"), G.DIM)
        for p in w["prizes"]:
            text, items = self._prize_words(p)
            row = tk.Frame(box, bg=G.PANEL)
            row.pack(fill="x", padx=16, pady=2)
            for it in items[:5]:
                photo = self._item_photo(str(it))
                if photo:
                    win.photos.append(photo)
                    tk.Label(row, image=photo, bg=G.FIELD).pack(side="left", padx=(0, 6))
            tk.Label(row, text=text, bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10), wraplength=300, justify="left").pack(
                side="left")
        try:
            _, talk = self.talk_file()
            _, lf = self.lang_file(self.db_lang or "uk", "npctalk")
            for key, label in (("start_dialog", "The NPC says at the start"), ("end_dialog",
                                                                              "The NPC says at the end")):
                n = x.get(key) or 0
                if n <= 0 or lf is None:
                    continue
                try:
                    a, b = talk.span(n)
                except KeyError:
                    line(M(f"dialog {n} does not exist"), G.RED, 9)
                    continue
                said = " ".join(lf.get(p["key"]).replace("[n]", " ") for p in map(npctalk.parse, talk.lines[a:b])
                                if p["kind"] == "text")
                line(T(label) + f"  ({n})", G.DIM, 9, True, (10, 2))
                line(said[:300] + ("…" if len(said) > 300 else ""), None, 9)
        except FileNotFoundError:
            pass
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=(0, 12))
        self.button(bar, "Edit…", lambda: self.open_editor("quest", str(quest)), None, "Accent.TButton").pack(
            side="right")
        for n in w["next"][:4]:
            self.button(bar, M(f"next: {n}"), lambda n=n: (win.destroy(), self.open_quest_view(n)), None,
                        "Small.TButton").pack(side="left", padx=(0, 6))
        win.words = w
        return win

    # ------------------------------------------------------------------ 83: levels
    def open_quest_levels(self):
        if not self._need_db():
            return None
        _, dat = self.dat_file(self.kind_file("quest"))
        levels = {}
        for v in dat.vnums():
            if v >= 9000:                                    # family missions and achievements
                continue
            q = gameedit.quest(dat.record(v))
            levels[v] = (q["level_min"], q["level_max"])
        name = self.name_fn("quest")
        rows = []
        for lv, starts, can in questtools.level_cover(levels):
            some = [f"{v} {(name(str(v)) or '')[:40]}" for v, (a, _) in levels.items() if abs(a) == lv][:3]
            rows.append((lv, starts or "-", can, ",  ".join(some)))
        gaps = [str(r[0]) for r in rows if r[1] == "-"]
        return self._list_window("Quests by level", M(f"How many quests begin at each level and how many a player of "
                                 f"that level can take. Nothing new begins at: {', '.join(gaps) or '-'}"),
                                 ("level", "begin here", "can be taken", "for example"), (70, 120, 130, 440), rows)

    # ------------------------------------------------------------------ 79: write a dialog
    def make_dialog(self, d: dict, number: int | None = None) -> int:
        """Write a parsed dialog under a free number; every language gets the texts (translate them later)."""
        path, talk = self.talk_file()
        taken = {n for n, _, _ in talk.dialogs()}
        if number is not None and number in taken:
            raise ValueError(f"dialog {number} already exists")
        new = number
        if new is None:                                      # servers keep the number in a small field: below 32767
            new = next(n for n in range(max((x for x in taken if x < 30000), default=0) + 1, 1 << 30)
                       if n not in taken)
        lfs = [x for x in ((lc, *self.lang_file(lc, "npctalk")) for lc, _ in G.LANGS) if x[2] is not None]
        k = [max((x[2].next_key() for x in lfs), default=1)]
        keys: dict[str, str] = {}

        def key(text):
            if text not in keys:
                keys[text] = f"zts{k[0]}e"
                k[0] += 1
                for _lc, _lp, lf in lfs:
                    try:
                        lf.set(keys[text], text)
                    except UnicodeEncodeError:
                        lf.set(keys[text], datedit.plain(text, lf.encoding))
            return keys[text]
        rows = questtools.dialog_lines(new, d, key)
        ds = talk.dialogs()
        end = ds[-1][2] if ds else len(talk.lines)
        talk.lines[end:end] = rows
        talk.changed = True
        self.mark_dirty(path, f"new dialog {new}")
        for _lc, lp, _lf in lfs:
            self.mark_dirty(lp, f"texts of dialog {new}")
        return new

    def open_dialog_writer(self):
        if not self._need_db():
            return None
        try:
            _, talk = self.talk_file()
            _, lf = self.lang_file(self.db_lang or "uk", "npctalk")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("NPC dialogs", str(e))
            return None
        win = self._form("New NPC dialog as text", "The first line is the title of the window. [0] starts the first "
                         "page, [1] the next one. Lines that begin with > are buttons:  > text = 1  opens page 1,  "
                         "= end  closes,  = shop 3  opens a shop,  = run 14  runs a server action. All languages get "
                         "this text; translate it on the NPC dialogs page.",
                         (("number", "Dialog number (empty = next free)", "", None),
                          ("from", "Start from dialog number (may stay empty)", "", None)), "900x680")
        text = tk.Text(win.box, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.MONO, 11),
                       highlightthickness=0, undo=True, wrap="word", width=46)
        text.pack(side="left", fill="both", expand=True)
        side = tk.Label(win.box, text="", bg=G.PANEL, fg=G.TEXT, font=(G.UI, 10), justify="left", anchor="nw",
                        wraplength=330, width=44, padx=10, pady=10)
        side.pack(side="left", fill="both", expand=True, padx=(10, 0))
        text.insert("1.0", "\n".join((T("Traveller"), "[0]", T("Hello! What brings you here?"),
                                      "> " + T("Tell me about this place") + " = 1", "> " + T("Goodbye") + " = end",
                                      "", "[1]", T("It is a quiet village."), "> " + T("Back") + " = 0")))

        def show(_e=None):
            try:
                d = questtools.parse_dialog(text.get("1.0", "end"))
            except ValueError as e:
                side.configure(text=M(str(e)), fg=G.RED)
                return None
            words = []
            for pg in sorted(d["pages"]):
                p = d["pages"][pg]
                words.append(M(f"page {pg}") + "\n" + "\n".join(p["texts"]) + "".join(
                    f"\n    [ {label} ]" for label, _ in p["buttons"]))
            side.configure(text="\n\n".join(words), fg=G.TEXT)
            return d

        def load(*_):
            t = win.v["from"].get().strip()
            if not t.isdigit():
                return
            try:
                a, b = talk.span(int(t))
            except KeyError:
                return
            text.delete("1.0", "end")
            text.insert("1.0", questtools.dialog_text(talk.lines[a:b], lf.get(talk.title_key(int(t))) if lf else "",
                                                      lambda k: lf.get(k) if lf else ""))
            show()

        def go():
            d = show()
            if d is None:
                messagebox.showerror("NPC dialogs", side.cget("text"), parent=win)
                return None
            number = self._num(win, "number", -1)
            if number is None:
                return None
            try:
                new = self.make_dialog(d, None if number < 0 else number)
            except ValueError as e:
                messagebox.showerror("NPC dialogs", M(str(e)), parent=win)
                return None
            win.out.configure(text=M(f"Dialog {new} made. Give this number to an NPC in the server world."),
                              fg=G.GREEN)
            self._last_dialog = new
            return new
        text.bind("<KeyRelease>", show)
        win.v["from"].trace_add("write", load)
        self.button(win.bar, "Make the dialog", go, "ok", "Accent.TButton").pack(side="right")
        self.button(win.bar, "Dialog as a tree…", lambda: self.open_dialog_tree(getattr(self, "_last_dialog", None)),
                    None, "Small.TButton").pack(side="right", padx=8)
        show()
        win.text, win.show, win.go = text, show, go
        return win

    # ------------------------------------------------------------------ 80: check them all
    def open_dialog_check(self):
        if not self._need_db():
            return None
        try:
            _, talk = self.talk_file()
            _, lf = self.lang_file(self.db_lang or "uk", "npctalk")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("NPC dialogs", str(e))
            return None
        get = (lambda k: lf.get(k) if lf else "")
        rows = []
        for n, a, b in talk.dialogs():
            for pg, what, detail in questtools.check_dialog(talk.lines[a:b], get):
                rows.append((n, get(talk.title_key(n)).strip(), pg, T(what), detail))
        win = self._list_window("Check all NPC dialogs", "Buttons that lead nowhere, missing texts, empty pages and "
                                "pages no button opens (some of those are opened by the server). Double-click shows the "
                                "dialog as a tree.", ("dialog", "title", "page", "problem", "detail"),
                                (60, 160, 60, 340, 110), rows)
        win.tree.bind("<Double-1>", lambda e: win.tree.selection() and self.open_dialog_tree(
            int(rows[int(win.tree.selection()[0])][0])))
        return win
