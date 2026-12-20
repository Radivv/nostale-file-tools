"""Editor for the texts of the client's own interface (buttons, windows, messages): conststring.dat in
NScliData_<language>.NOS, with a second language beside it.  App inherits ClientTextMixin.
"""
from __future__ import annotations

import glob
import os
import re
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from . import clienttext, i18n, nos
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class ClientTextMixin:
    CLIENT_TOOLS = [("Texts of the game window (buttons, menus, messages)…", "open_client_texts")]

    def client_langs(self) -> list[str]:
        out = []
        for p in sorted(glob.glob(os.path.join(self.game_dir.get(), "NScliData_*.NOS"))):
            m = re.match(r"NScliData_([A-Za-z]+)\.NOS$", os.path.basename(p), re.I)
            if m:
                out.append(m.group(1).upper())
        return out

    def client_strings(self, lang: str):
        """(archive path, ConstStrings) - the same object until it is saved, like every other open file."""
        path, e = self._entry(self.gpath(f"NScliData_{lang.upper()}.NOS"), "conststring.dat")
        if e is None:
            raise FileNotFoundError(f"conststring.dat not found in NScliData_{lang}.NOS")
        key = (path, e.name)
        if key not in self.pending or not isinstance(self.pending[key][1], clienttext.ConstStrings):
            self.pending[key] = (e, clienttext.ConstStrings(nos.decode(e), lang))
        return path, self.pending[key][1]

    def open_client_texts(self, lang: str | None = None, other: str | None = None):
        langs = self.client_langs()
        if not langs:
            messagebox.showinfo("Texts", "No NScliData file was found in the game folder.")
            return None
        mine = (self.db_lang or "uk").upper()
        lang = (lang or (mine if mine in langs else langs[0])).upper()
        other = (other or ("UK" if lang != "UK" and "UK" in langs else "")).upper()
        win = self.tool_window("Texts of the game window", "1060x720")
        tk.Label(win, text=T("Texts of the game window"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Everything the client itself writes on buttons, in menus, windows and messages. "
                             "Pick a text, change it below and press Apply; Save writes the file (the old one is "
                             "kept as .bak). Keep the same {0}, %d and %s marks the original has - the game fills "
                             "numbers and names in there."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=1000,
                 justify="left").pack(anchor="w", padx=16)
        bar = tk.Frame(win, bg=G.BG)
        bar.pack(fill="x", padx=16, pady=8)
        v_lang, v_other, v_q = tk.StringVar(value=lang), tk.StringVar(value=other or "-"), tk.StringVar()
        v_same = tk.BooleanVar(value=False)
        tk.Label(bar, text=T("Language"), bg=G.BG, fg=G.DIM).pack(side="left")
        ttk.Combobox(bar, textvariable=v_lang, values=langs, state="readonly", width=5).pack(side="left", padx=6)
        tk.Label(bar, text=T("beside it"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(10, 0))
        ttk.Combobox(bar, textvariable=v_other, values=["-"] + langs, state="readonly", width=5).pack(side="left",
                                                                                                    padx=6)
        tk.Label(bar, text=T("Search"), bg=G.BG, fg=G.DIM).pack(side="left", padx=(14, 4))
        ent_q = ttk.Entry(bar, textvariable=v_q, width=28)
        ent_q.pack(side="left")
        ttk.Checkbutton(bar, text=T("Only texts still as in the other language"), variable=v_same).pack(
            side="left", padx=12)
        bottom = self.card(win)
        bottom.pack(side="bottom", fill="x", padx=16, pady=(0, 12))
        box = tk.Frame(win, bg=G.BG)
        box.pack(fill="both", expand=True, padx=16)
        tree = self.tree(box, ("number", "text", "beside it"), (80, 460, 460), icon_col=False)
        info = tk.Label(bottom, text="", bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), anchor="w")
        info.pack(fill="x", padx=12, pady=(8, 2))
        row = tk.Frame(bottom, bg=G.PANEL)
        row.pack(fill="x", padx=12, pady=(0, 10))
        v_text = tk.StringVar()
        ent = ttk.Entry(row, textvariable=v_text)
        ent.pack(side="left", fill="x", expand=True)
        st = {"key": None, "rows": []}

        def strings():
            return self.client_strings(v_lang.get())

        def other_strings():
            o = v_other.get()
            if o in ("", "-") or o == v_lang.get():
                return None
            try:
                return self.client_strings(o)[1]
            except Exception:  # noqa: BLE001
                return None

        def fill(*_):
            try:
                _, cs = strings()
            except Exception as e:  # noqa: BLE001
                messagebox.showerror("Texts", str(e))
                return
            oc = other_strings()
            q = v_q.get().strip().lower()
            tree.delete(*tree.get_children())
            rows = []
            for k, text in cs.items():
                o = oc.get(k) if oc else ""
                if v_same.get() and (not oc or text != o or not text.strip() or text.strip().isdigit()):
                    continue
                if q and q not in text.lower() and q not in o.lower() and q != k:
                    continue
                rows.append((k, text, o))
            for i, r in enumerate(rows[:20000]):
                tree.insert("", "end", iid=r[0], values=r, tags=("odd",) if i % 2 else ())
            st["rows"] = rows
            info.configure(text=M(f"{len(rows)} of {len(cs.index)} texts"))

        def pick(_e=None):
            sel = tree.selection()
            if not sel:
                return
            st["key"] = sel[0]
            _, cs = strings()
            v_text.set(cs.get(sel[0]))
            info.configure(text=M(f"Text {sel[0]} in {v_lang.get()}"))

        def apply(_e=None):
            key = st["key"]
            if key is None:
                return False
            path, cs = strings()
            old, new = cs.get(key), v_text.get()
            if old == new:
                return True
            if not clienttext.marks_ok(old, new):
                if not messagebox.askyesno("Texts", "The new text does not have the same {0} / %d / %s marks as "
                                           "the old one. The game may show nonsense or crash there. Keep it anyway?"):
                    return False
            if not cs.set(key, new):
                messagebox.showerror("Texts", f"Some letters cannot be written in the {v_lang.get()} file "
                                     "(it has its own code page). Use other letters.")
                return False
            self.mark_dirty(path, f"interface text {key}")
            if tree.exists(key):
                vals = list(tree.item(key, "values"))
                vals[1] = new
                tree.item(key, values=vals)
            return True

        def replace_all():
            find = simpledialog.askstring(T("Find and replace"), T("Find:"), parent=win)
            if not find:
                return 0
            repl = simpledialog.askstring(T("Find and replace"), M(f"Replace “{find}” with:"), parent=win)
            if repl is None:
                return 0
            return replace_in(find, repl)

        def replace_in(find, repl):
            path, cs = strings()
            n = 0
            for k, text in cs.items():
                if find in text and cs.set(k, text.replace(find, repl)):
                    n += 1
            if n:
                self.mark_dirty(path, f"{n} interface texts")
            fill()
            self.status.set(M(f"Replaced in {n} texts - press Save to write the file."))
            return n

        win.fill, win.apply, win.replace_in, win.v_text, win.tree = fill, apply, replace_in, v_text, tree
        win.v_lang, win.v_other, win.v_q, win.v_same, win.pick = v_lang, v_other, v_q, v_same, pick
        self.button(row, "Apply", apply, "ok", "Accent.TButton").pack(side="left", padx=(8, 0))
        self.button(row, "Find and replace…", replace_all, None, "Small.TButton").pack(side="left", padx=6)
        ent.bind("<Return>", apply)
        tree.bind("<<TreeviewSelect>>", pick)
        for v in (v_lang, v_other, v_q, v_same):
            v.trace_add("write", lambda *_: fill())
        fill()
        return win



class FontsMixin:
    FONT_TOOLS = [("Fonts of the game…", "open_fonts")]

    def fonts_dir(self) -> str:
        return os.path.join(self.game_dir.get(), "Fonts")

    def font_replace(self, name: str, src: str) -> str:
        """Put another font file in place of one of the game's (same file name, the old one kept as .bak)."""
        import shutil
        dst = os.path.join(self.fonts_dir(), name)
        if not os.path.exists(dst + ".bak"):
            shutil.copy2(dst, dst + ".bak")
        shutil.copyfile(src, dst)
        return dst

    def font_restore(self, name: str) -> bool:
        import shutil
        dst = os.path.join(self.fonts_dir(), name)
        if not os.path.isfile(dst + ".bak"):
            return False
        shutil.copyfile(dst + ".bak", dst)
        os.remove(dst + ".bak")
        return True

    def open_fonts(self):
        from tkinter import filedialog
        folder = self.fonts_dir()
        if not os.path.isdir(folder):
            messagebox.showinfo("Fonts", "The game folder has no Fonts folder.")
            return None
        win = self.tool_window("Fonts of the game", "640x420")
        tk.Label(win, text=T("Fonts of the game"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(
            anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("The client writes its texts with these font files. Replace one with your own .ttf "
                             "(it gets the same file name, the old one is kept as .bak). Pick a font that has every "
                             "letter of your language. Close the game first."), bg=G.BG, fg=G.DIM, font=(G.UI, 9),
                 wraplength=600, justify="left").pack(anchor="w", padx=16)
        box = self.card(win)
        box.pack(fill="both", expand=True, padx=16, pady=12)

        def fill():
            for w in box.winfo_children():
                w.destroy()
            for name in sorted(f for f in os.listdir(folder) if f.lower().endswith((".ttf", ".ttc", ".otf"))):
                r = tk.Frame(box, bg=G.PANEL)
                r.pack(fill="x", padx=12, pady=6)
                p = os.path.join(folder, name)
                mine = os.path.isfile(p + ".bak")
                tk.Label(r, text=name, bg=G.PANEL, fg=G.ACCENT if mine else G.TEXT, font=(G.UI, 11, "bold"),
                         width=16, anchor="w").pack(side="left")
                tk.Label(r, text=f"{os.path.getsize(p) / 1024:,.0f} KB" + ("   ✎ " + T("replaced") if mine else ""),
                         bg=G.PANEL, fg=G.DIM, font=(G.UI, 9), width=22, anchor="w").pack(side="left")

                def rep(n=name):
                    src = filedialog.askopenfilename(parent=win, title=T("Your font"),
                                                     filetypes=[("Font", "*.ttf *.ttc *.otf")])
                    if src:
                        self.font_replace(n, src)
                        self.status.set(M(f"{n} replaced - start the game to see it"))
                        fill()

                def back(n=name):
                    if self.font_restore(n):
                        self.status.set(M(f"{n} is the original again"))
                        fill()
                self.button(r, "Replace…", rep, None, "Small.TButton").pack(side="left", padx=4)
                if mine:
                    self.button(r, "Original back", back, None, "Small.TButton").pack(side="left", padx=4)
        fill()
        win.fill = fill
        return win
