"""Window for NosTale File Tools (tkinter, part of standard Python).

Start:  python -m nostale_tools gui      (or double-click NosTaleFileTools.pyw on Windows)

Tab "Archive":     open a .NOS archive, browse and search its files, preview them as text,
                   extract the selected files or all of them.
Tab "Name tables": pick the NostaleData folder and a language, build the name tables
                   and browse / search them.
"""
from __future__ import annotations

import os
import queue
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, names, nos

LANGS = [("uk", "English"), ("de", "Deutsch"), ("fr", "Français"), ("es", "Español"),
         ("it", "Italiano"), ("pl", "Polski"), ("cz", "Čeština"), ("tr", "Türkçe")]
TABLES = ["items.txt", "looks.txt", "monsters.txt", "monster_info.txt",
          "quests.txt", "skills.txt", "cards.txt", "maps.txt"]
DEFAULT_DIRS = [r"C:\Nostale\NostaleData", r"C:\Program Files (x86)\Gameforge4d\NosTale\NostaleData",
                r"C:\Program Files\Gameforge4d\NosTale\NostaleData"]
PREVIEW_LIMIT = 400_000          # characters shown in the preview box

UI, MONO = ("Segoe UI", "Consolas") if sys.platform == "win32" else ("DejaVu Sans", "DejaVu Sans Mono")

# colours
BG, PANEL, FIELD, LINE = "#14161b", "#1c1f26", "#23272f", "#2e333d"
TEXT, DIM, ACCENT, ACCENT2 = "#e8eaee", "#9aa1ad", "#d6aa4c", "#7cc4ff"


def text_encoding(name: str) -> str:
    """Code page of a decoded file: language files by their language code."""
    low = name.lower()
    for code, enc in names.ENCODINGS.items():
        if f"_{code}_" in low:
            return enc
    return "cp1250" if not low.startswith("_code_") else "cp1252"


def human(n: int) -> str:
    for unit in ("B", "KB", "MB"):
        if n < 1024 or unit == "MB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"NosTale File Tools {__version__}")
        self.geometry("1180x720")
        self.minsize(900, 560)
        self.configure(bg=BG)
        self._style()
        self.jobs: queue.Queue = queue.Queue()
        self.entries: list[nos.Entry] = []
        self.archive_path = ""
        self.table_rows: list[list[str]] = []
        self.tables_dir = ""

        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=18, pady=(14, 6))
        tk.Label(head, text="NosTale File Tools", bg=BG, fg=TEXT,
                 font=(UI, 17, "bold")).pack(side="left")
        tk.Label(head, text="  by RG.LAB · unpack .NOS archives and build name tables", bg=BG, fg=DIM,
                 font=(UI, 10)).pack(side="left", pady=(6, 0))

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=(0, 4))
        self.tabs.add(self._archive_tab(), text="  Archive  ")
        self.tabs.add(self._names_tab(), text="  Name tables  ")

        self.status = tk.StringVar(value="Open a .NOS archive from your NostaleData folder.")
        tk.Label(self, textvariable=self.status, bg=PANEL, fg=DIM, anchor="w",
                 font=(UI, 9), padx=12, pady=5).pack(fill="x", side="bottom")
        self.after(100, self._poll)

    # ---------- look ----------
    def _style(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=TEXT, fieldbackground=FIELD, bordercolor=LINE,
                    lightcolor=LINE, darkcolor=LINE, troughcolor=PANEL, font=(UI, 10))
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", background=PANEL, foreground=DIM, padding=(14, 7), borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", FIELD)], foreground=[("selected", ACCENT)])
        s.configure("TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=TEXT)
        s.configure("Panel.TLabel", background=PANEL, foreground=DIM)
        s.configure("TButton", background=FIELD, foreground=TEXT, padding=(12, 6), borderwidth=1)
        s.map("TButton", background=[("active", LINE), ("disabled", PANEL)],
              foreground=[("disabled", "#5b616c")])
        s.configure("Accent.TButton", background=ACCENT, foreground="#1a1406", font=(UI, 10, "bold"))
        s.map("Accent.TButton", background=[("active", "#e6bf68"), ("disabled", PANEL)])
        s.configure("TEntry", fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT, padding=5)
        s.configure("TCombobox", fieldbackground=FIELD, background=FIELD, foreground=TEXT,
                    arrowcolor=TEXT, padding=4)
        s.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)])
        self.option_add("*TCombobox*Listbox.background", FIELD)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                    rowheight=24, borderwidth=0, font=(MONO, 10))
        s.map("Treeview", background=[("selected", "#3a3220")], foreground=[("selected", ACCENT)])
        s.configure("Treeview.Heading", background=FIELD, foreground=ACCENT2, borderwidth=0,
                    font=(UI, 10, "bold"), padding=5)
        s.map("Treeview.Heading", background=[("active", LINE)])
        s.configure("Vertical.TScrollbar", background=FIELD, arrowcolor=DIM, borderwidth=0)
        s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL, borderwidth=0)

    def _tree(self, parent, columns, widths) -> ttk.Treeview:
        box = ttk.Frame(parent, style="Panel.TFrame")
        box.pack(fill="both", expand=True)
        tree = ttk.Treeview(box, columns=columns, show="headings", selectmode="extended")
        for c, w in zip(columns, widths):
            tree.heading(c, text=c, command=lambda c=c: self._sort(tree, c))
            tree.column(c, width=w, stretch=(w >= 200), anchor="w")
        bar = ttk.Scrollbar(box, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        tree.tag_configure("odd", background="#20232b")
        return tree

    @staticmethod
    def _sort(tree: ttk.Treeview, col: str) -> None:
        rows = [(tree.set(i, col), i) for i in tree.get_children("")]
        numeric = all(v.replace(" ", "").replace(".", "").replace("KB", "").replace("MB", "")
                      .replace("B", "").lstrip("-").isdigit() for v, _ in rows if v)
        key = (lambda r: float(r[0].split()[0]) if r[0] else 0) if numeric else (lambda r: r[0].lower())
        desc = getattr(tree, "_desc", {}).get(col, False)
        rows.sort(key=key, reverse=desc)
        for n, (_, i) in enumerate(rows):
            tree.move(i, "", n)
            tree.item(i, tags=("odd",) if n % 2 else ())
        tree._desc = {col: not desc}

    # ---------- Archive tab ----------
    def _archive_tab(self) -> ttk.Frame:
        tab = ttk.Frame(self.tabs, padding=12)
        bar = ttk.Frame(tab)
        bar.pack(fill="x")
        ttk.Button(bar, text="Open .NOS…", style="Accent.TButton", command=self.open_archive).pack(side="left")
        self.arch_label = ttk.Label(bar, text="No archive open", foreground=DIM)
        self.arch_label.pack(side="left", padx=12)
        self.btn_all = ttk.Button(bar, text="Extract all…", command=self.extract_all, state="disabled")
        self.btn_all.pack(side="right")
        self.btn_sel = ttk.Button(bar, text="Extract selected…", command=self.extract_selected, state="disabled")
        self.btn_sel.pack(side="right", padx=8)

        find = ttk.Frame(tab)
        find.pack(fill="x", pady=(10, 8))
        ttk.Label(find, text="Search").pack(side="left")
        self.arch_filter = tk.StringVar()
        self.arch_filter.trace_add("write", lambda *_: self.fill_archive())
        ttk.Entry(find, textvariable=self.arch_filter, width=36).pack(side="left", padx=8)

        panes = ttk.PanedWindow(tab, orient="horizontal")
        panes.pack(fill="both", expand=True)
        left = ttk.Frame(panes)
        right = ttk.Frame(panes, style="Panel.TFrame")
        panes.add(left, weight=2)
        panes.add(right, weight=3)
        self.arch_tree = self._tree(left, ("#", "type", "size", "name"), (50, 50, 80, 260))
        self.arch_tree.bind("<<TreeviewSelect>>", lambda e: self.preview())
        self.prev_title = ttk.Label(right, text="Preview", style="Panel.TLabel", padding=(10, 6))
        self.prev_title.pack(fill="x")
        self.prev = tk.Text(right, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat", wrap="none",
                            font=(MONO, 10), padx=10, pady=6, borderwidth=0,
                            selectbackground="#3a3220", highlightthickness=0)
        ys = ttk.Scrollbar(right, orient="vertical", command=self.prev.yview)
        self.prev.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        self.prev.pack(fill="both", expand=True)
        self.prev.tag_configure("dim", foreground=DIM)
        return tab

    def open_archive(self, path: str = "") -> None:
        path = path or filedialog.askopenfilename(
            title="Open a NosTale archive", initialdir=self._game_dir() or None,
            filetypes=[("NosTale archive", "*.NOS"), ("All files", "*.*")])
        if not path:
            return
        try:
            entries = list(nos.read_archive(path))
        except Exception as e:  # noqa: BLE001 - shown to the user
            messagebox.showerror("Cannot open", f"{os.path.basename(path)} is not a text archive this tool "
                                 f"can read.\n\nSupported: NSgtdData, NSlangData_*, NScliData_*, NSetcData…\n\n{e}")
            return
        self.entries, self.archive_path = entries, path
        total = sum(len(e.data) for e in entries)
        self.arch_label.configure(text=f"{os.path.basename(path)}   ·   {len(entries)} files   ·   {human(total)}",
                                  foreground=TEXT)
        self.btn_all.configure(state="normal")
        self.btn_sel.configure(state="normal")
        self.fill_archive()
        self.status.set(f"Opened {path}")

    def fill_archive(self) -> None:
        t = self.arch_tree
        t.delete(*t.get_children())
        q = self.arch_filter.get().lower()
        n = 0
        for i, e in enumerate(self.entries):
            if q and q not in e.name.lower():
                continue
            t.insert("", "end", iid=str(i), tags=("odd",) if n % 2 else (),
                     values=(e.number, "dat" if e.is_dat else "lst", human(len(e.data)), e.name))
            n += 1

    def preview(self) -> None:
        sel = self.arch_tree.selection()
        if not sel:
            return
        e = self.entries[int(sel[0])]
        try:
            text = nos.decode(e).decode(text_encoding(e.name), "replace").replace("\r\n", "\n").replace("\r", "\n")
        except Exception as ex:  # noqa: BLE001
            text = f"Cannot decode this file: {ex}"
        self.prev_title.configure(text=f"{e.name}   ·   {text.count(chr(10)) + 1} lines")
        self.prev.delete("1.0", "end")
        self.prev.insert("1.0", text[:PREVIEW_LIMIT])
        if len(text) > PREVIEW_LIMIT:
            self.prev.insert("end", f"\n\n… preview cut at {PREVIEW_LIMIT:,} characters - extract the file "
                                    "to see all of it.", "dim")

    def _extract(self, items: list[nos.Entry]) -> None:
        out = filedialog.askdirectory(title="Extract to folder")
        if not out:
            return
        for e in items:
            with open(os.path.join(out, os.path.basename(e.name)), "wb") as f:
                f.write(nos.decode(e))
        self.status.set(f"Extracted {len(items)} files to {out}")

    def extract_selected(self) -> None:
        items = [self.entries[int(i)] for i in self.arch_tree.selection()]
        if not items:
            messagebox.showinfo("Extract", "Select one or more files first (Ctrl or Shift + click).")
            return
        self._extract(items)

    def extract_all(self) -> None:
        self._extract(self.entries)

    # ---------- Name tables tab ----------
    def _names_tab(self) -> ttk.Frame:
        tab = ttk.Frame(self.tabs, padding=12)
        row = ttk.Frame(tab)
        row.pack(fill="x")
        ttk.Label(row, text="NostaleData folder").pack(side="left")
        self.game_dir = tk.StringVar(value=self._game_dir())
        ttk.Entry(row, textvariable=self.game_dir, width=46).pack(side="left", padx=8)
        ttk.Button(row, text="Browse…", command=self.pick_game_dir).pack(side="left")
        ttk.Label(row, text="Language").pack(side="left", padx=(18, 6))
        self.lang = ttk.Combobox(row, state="readonly", width=14, values=[f"{c}  {n}" for c, n in LANGS])
        self.lang.current(0)
        self.lang.pack(side="left")
        self.btn_build = ttk.Button(row, text="Build tables…", style="Accent.TButton", command=self.build)
        self.btn_build.pack(side="right")
        self.progress = ttk.Progressbar(row, mode="indeterminate", length=120)

        view = ttk.Frame(tab)
        view.pack(fill="x", pady=(12, 8))
        ttk.Label(view, text="Table").pack(side="left")
        self.table = ttk.Combobox(view, state="readonly", width=18, values=TABLES)
        self.table.bind("<<ComboboxSelected>>", lambda e: self.load_table())
        self.table.pack(side="left", padx=8)
        ttk.Label(view, text="Search").pack(side="left", padx=(12, 0))
        self.tab_filter = tk.StringVar()
        self.tab_filter.trace_add("write", lambda *_: self.fill_table())
        ttk.Entry(view, textvariable=self.tab_filter, width=32).pack(side="left", padx=8)
        ttk.Button(view, text="Open tables folder…", command=self.open_tables).pack(side="right")
        self.count = ttk.Label(view, text="", foreground=DIM)
        self.count.pack(side="right", padx=12)

        self.tab_box = ttk.Frame(tab)
        self.tab_box.pack(fill="both", expand=True)
        self.tab_tree = self._tree(self.tab_box, ("a", "b", "c"), (90, 90, 600))
        return tab

    @staticmethod
    def _game_dir() -> str:
        return next((d for d in DEFAULT_DIRS if os.path.isdir(d)), "")

    def pick_game_dir(self) -> None:
        d = filedialog.askdirectory(title="NostaleData folder", initialdir=self.game_dir.get() or None)
        if d:
            self.game_dir.set(d)

    def build(self) -> None:
        src, lang = self.game_dir.get(), self.lang.get().split()[0]
        gtd = os.path.join(src, "NSgtdData.NOS")
        lng = os.path.join(src, f"NSlangData_{lang.upper()}.NOS")
        missing = [p for p in (gtd, lng) if not os.path.isfile(p)]
        if missing:
            messagebox.showerror("Files not found", "Missing:\n" + "\n".join(missing) +
                                 "\n\nChoose the NostaleData folder of your client.")
            return
        out = filedialog.askdirectory(title="Save the tables to folder")
        if not out:
            return
        self.btn_build.configure(state="disabled")
        self.progress.pack(side="right", padx=10)
        self.progress.start(12)
        self.status.set("Unpacking archives and building tables…")

        def work() -> None:
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    nos.unpack(gtd, os.path.join(tmp, "gtd"))
                    nos.unpack(lng, os.path.join(tmp, "lang"))
                    result = names.build(os.path.join(tmp, "gtd"), os.path.join(tmp, "lang"), out, lang)
                self.jobs.put(("built", out, result))
            except Exception as e:  # noqa: BLE001
                self.jobs.put(("error", str(e), None))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self) -> None:
        try:
            while True:
                kind, a, b = self.jobs.get_nowait()
                self.progress.stop()
                self.progress.pack_forget()
                self.btn_build.configure(state="normal")
                if kind == "built":
                    self.tables_dir = a
                    self.status.set(f"Saved to {a}:   " + ",  ".join(f"{k[:-4]} {v}" for k, v in b.items()))
                    self.table.set("items.txt")
                    self.load_table()
                else:
                    messagebox.showerror("Build failed", a)
                    self.status.set("Build failed.")
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def open_tables(self) -> None:
        d = filedialog.askdirectory(title="Folder with items.txt, monsters.txt…")
        if d:
            self.tables_dir = d
            self.table.set("items.txt")
            self.load_table()

    def load_table(self, name: str = "") -> None:
        name = name or self.table.get()
        path = os.path.join(self.tables_dir, name)
        if not os.path.isfile(path):
            self.status.set(f"{name} not found in {self.tables_dir or 'the tables folder'}")
            return
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        header = lines[0].lstrip("# ").split("\t") if lines and lines[0].startswith("#") else ["a", "b", "c"]
        header = [h.split("  (")[0] for h in header]
        self.table_rows = [l.split("\t") for l in lines[1:] if l]
        for w in self.tab_box.winfo_children():
            w.destroy()
        widths = [90] * (len(header) - 1) + [600]
        if name == "monster_info.txt":
            widths = [90, 90, 700]
        self.tab_tree = self._tree(self.tab_box, tuple(header), tuple(widths))
        self.fill_table()

    def fill_table(self) -> None:
        t = self.tab_tree
        t.delete(*t.get_children())
        q = self.tab_filter.get().lower()
        n = 0
        for r in self.table_rows:
            if q and not any(q in v.lower() for v in r):
                continue
            t.insert("", "end", values=r, tags=("odd",) if n % 2 else ())
            n += 1
            if n >= 20000:
                break
        self.count.configure(text=f"{n} of {len(self.table_rows)} rows")


def main() -> int:
    app = App()
    if len(sys.argv) > 1 and sys.argv[-1].lower().endswith(".nos"):
        app.open_archive(sys.argv[-1])
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
