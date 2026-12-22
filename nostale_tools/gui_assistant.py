"""The AI assistant with your own key: say what you want, look at the list, press Apply. App inherits AssistantMixin."""
from __future__ import annotations

import json
import sys
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from . import assistant, dbtools, gameedit, i18n, questtools
from .i18n import M, T

messagebox = i18n.Boxes(messagebox)
KEY_PAGE = "https://platform.claude.com/settings/keys"
IDEAS = ("Give every monster on level 50 to 60 a third more health and the same share of experience.",
         "Make a winter version of the first bow of the archer: new name, 10 % more damage, level one higher.",
         "Which quests give a specialist card, and on what level?")


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class AssistantMixin:
    AI_TOOLS = [("Assistant: say what to change (AI, own key)…", "open_assistant")]

    # ------------------------------------------------------------------ what the assistant may do
    def ai_name(self, kind: str, vnum) -> str:
        info = gameedit.KINDS[kind]
        if not info["table"]:
            return ""
        return self.ai_texts(kind, vnum)[0]

    def ai_texts(self, kind: str, vnum) -> tuple[str, str]:
        table = gameedit.KINDS[kind]["table"]
        lf = self.lang_file(self.db_lang or "uk", table)[1] if table else None
        if lf is None:
            return "", ""
        a, b = gameedit.text_keys(kind, self.dat_file(self.kind_file(kind))[1].record(vnum))
        return lf.get(a) if a.startswith("zts") else a, lf.get(b) if b.startswith("zts") else b

    def ai_find(self, kind: str, words: str = "", filter: str = "") -> list[tuple[str, str, dict]]:  # noqa: A002 - name of the tool's input
        """[(number, name, values)] in the order of the numbers."""
        conds = dbtools.parse_filter(filter or "")
        _, dat = self.dat_file(self.kind_file(kind))
        fn = gameedit.KINDS[kind]["fn"]
        words, out = (words or "").strip().lower(), []
        for v in sorted((v for v in dat.index if v.lstrip("-").isdigit()), key=int):
            shown = fn(dat.record(v))
            name = self.ai_name(kind, v)
            if words and words != v and words not in name.lower():
                continue
            if conds:
                missing = [c[0] for c in conds if c[0] != "name" and c[0] not in shown]
                if missing:
                    shown = {**shown, **gameedit.values(kind, dat, v)[1]}
                    if missing := [c for c in missing if c not in shown]:
                        raise ValueError(f"{kind} has no field {missing[0]}; ask `fields`")
                if not dbtools.matches(shown, name, conds):
                    continue
            out.append((v, name, shown))
        return out

    def ai_use(self, plan: list[dict], tool: str, x: dict) -> str:
        """Run one tool. `plan` is the list of proposals the user sees."""
        kind = x.get("kind", "item")
        if tool in ("find", "fields", "read") and kind not in assistant.KINDS:
            raise ValueError("no such kind")
        if tool == "find":
            rows, limit = self.ai_find(kind, x.get("words", ""), x.get("filter", "")), max(1, min(200, int(x.get("limit") or 40)))
            show = x.get("show") or {"item": ["level", "price", "type"], "monster": ["level", "hp", "xp"], "quest": ["level_min", "level_max"]}.get(kind, [])
            _, dat = self.dat_file(self.kind_file(kind))
            out = []
            for v, name, shown in rows[:limit]:
                have = {**shown, **(gameedit.values(kind, dat, v)[1] if any(k not in shown for k in show) else {})}
                out.append({"number": int(v), "name": name, **{k: have.get(k) for k in show}})
            return json.dumps({"matches": len(rows), "shown": out}, ensure_ascii=False)
        _, dat = self.dat_file(self.kind_file(kind))
        if tool == "fields":
            v = str(x.get("number") or next(v for v in dat.index if v.isdigit() and int(v) > 0))
            if v not in dat.index:
                raise ValueError(f"{kind} {v} does not exist")
            fields, now = gameedit.values(kind, dat, v)
            return json.dumps([{"field": f[0], "meaning": f[1], "example": now[f[0]],
                                **({"choices": {str(k): w for k, w in f[5].items()}} if f[2] == "choice" and isinstance(f[5], dict) else {})}
                               for f in fields if f[0] in now], ensure_ascii=False)
        if tool == "read":
            v = str(x["number"])
            if v not in dat.index:
                raise ValueError(f"{kind} {v} does not exist")
            name, desc = self.ai_texts(kind, v)
            out = {"number": int(v), "name": name, "description": desc, "values": gameedit.values(kind, dat, v)[1]}
            if kind == "monster":
                out["drops"] = [{"item": i, "name": self._iname(i), "chance": c, "amount": n} for i, c, n in gameedit.get_drops(dat, v)]
            if kind == "quest":
                q = gameedit.quest(dat.record(v))
                out["goals"] = [questtools.goal_text(q["quest_type"], g, self._mname, self._iname, self._map_name) for g in questtools.goals(dat, v)]
                pz = self.dat_file("qstprize.dat")[1]
                out["prizes"] = [gameedit.prize_text(gameedit.prize(pz.record(p)), self._iname) for p in q["prizes"] if str(p) in pz.index]
            return json.dumps(out, ensure_ascii=False)
        if tool != "propose":
            raise ValueError("no such tool")
        rows = [] if x.get("replace") else list(plan)
        labels = {r["label"]: r for r in rows if r["t"] == "copy"}

        def number(kind, n):
            n = str(n).strip()
            if n in labels:
                if labels[n]["kind"] != kind:
                    raise ValueError(f"{n} is a copy of a {labels[n]['kind']}")
                return n, str(labels[n]["from"])
            if n not in self.dat_file(self.kind_file(kind))[1].index:
                raise ValueError(f"{kind} {n} does not exist")
            return n, n
        for c in x.get("copies") or []:
            if c["kind"] == "prize" or str(c["from"]) not in self.dat_file(self.kind_file(c["kind"]))[1].index:
                raise ValueError(f"{c['kind']} {c['from']} cannot be copied")
            row = {"t": "copy", "kind": c["kind"], "from": int(c["from"]), "label": str(c["label"]), "on": True}
            labels[row["label"]] = row
            rows.append(row)
        want = [(c["kind"], c["number"], c["field"], c["value"]) for c in x.get("changes") or []]
        for s in x.get("scale") or []:
            for v, _, _ in self.ai_find(s["kind"], s.get("words", ""), s.get("filter", "")):
                now = gameedit.values(s["kind"], self.dat_file(self.kind_file(s["kind"]))[1], v)[1]
                if isinstance(now.get(s["field"]), (int, float)) and not isinstance(now[s["field"]], bool):
                    want.append((s["kind"], v, s["field"], round(now[s["field"]] * float(s["times"]), 1 if isinstance(now[s["field"]], float) else None)))
                elif s["field"] not in now:
                    raise ValueError(f"{s['kind']} {v} has no field {s['field']}")
        for kind, n, field, value in want:
            n, src = number(kind, n)
            fields, now = gameedit.values(kind, self.dat_file(self.kind_file(kind))[1], src)
            f = next((f for f in fields if f[0] == field and field in now), None)
            if f is None:
                raise ValueError(f"{kind} {n} has no field {field}; ask `fields`")
            new = self._ai_value(f, value)
            rows[:] = [r for r in rows if not (r["t"] == "value" and (r["kind"], r["number"], r["field"]) == (kind, n, field))]
            if new != now[field]:
                rows.append({"t": "value", "kind": kind, "number": n, "field": field, "word": f[1], "old": now[field], "new": new, "on": True,
                             "names": f[5] if f[2] == "choice" and isinstance(f[5], dict) else {}})
        lf_code = self.db_lang or "uk"
        for t in x.get("texts") or []:
            n, src = number(t["kind"], t["number"])
            table = gameedit.KINDS[t["kind"]]["table"]
            lf = self.lang_file(lf_code, table)[1] if table else None
            if lf is None:
                raise ValueError(f"{t['kind']} has no texts")
            for i, part in enumerate(("name", "description")):
                if part in t:
                    try:
                        str(t[part]).encode(lf.encoding)
                    except UnicodeEncodeError as e:
                        raise ValueError(f"the game language {lf_code} cannot show {e.object[e.start:e.end]!r}") from None
                    old = self.ai_texts(t["kind"], src)[i]
                    rows[:] = [r for r in rows if not (r["t"] == "text" and (r["kind"], r["number"], r["part"]) == (t["kind"], n, i))]
                    if old != t[part]:
                        rows.append({"t": "text", "kind": t["kind"], "number": n, "part": i, "old": old, "new": str(t[part]).replace("\n", "[n]"), "on": True})
        for d in x.get("drops") or []:
            n, src = number("monster", d["monster"])
            new = [(number("item", i["item"])[0], float(i["chance"]), int(i.get("amount") or 1)) for i in d["drops"]]
            if any(not 0 < c <= 100 for _, c, _ in new):
                raise ValueError("a chance must be above 0 and at most 100 percent")
            rows[:] = [r for r in rows if not (r["t"] == "drops" and r["number"] == n)]
            rows.append({"t": "drops", "kind": "monster", "number": n, "old": gameedit.get_drops(self.dat_file("monster.dat")[1], src), "new": new, "on": True})
        if len(rows) > 6000:
            raise ValueError("more than 6000 changes at once - do it in parts")
        plan[:] = rows
        return f"On the list now: {len(rows)} rows. The user decides."

    @staticmethod
    def _ai_value(field: tuple, value):
        kind, extra, text = field[2], field[5], str(value).strip()
        if kind == "flag":
            if text.lower() not in ("true", "false", "yes", "no", "1", "0"):
                raise ValueError(f"{field[0]} is yes or no")
            return text.lower() in ("true", "yes", "1")
        if kind == "choice" and isinstance(extra, dict):
            hit = next((k for k, w in extra.items() if text in (str(k), str(w)) or text.lower() == str(w).lower()), None)
            if hit is None:
                raise ValueError(f"{field[0]} is one of {extra}")
            return hit
        try:
            v = float(text.replace(",", "."))
        except ValueError:
            raise ValueError(f"{field[0]} must be a number") from None
        if not abs(v) < 2 ** 31:
            raise ValueError(f"{field[0]} is too large")
        return v if kind == "scaled" else round(v)

    def ai_apply(self, plan: list[dict]) -> tuple[list[dict], list[str]]:
        """Write the rows that are on. -> (steps to take it back, what did not work)"""
        numbers: dict[str, str] = {}
        steps, bad, snaps = [], [], {}
        rows = [r for r in plan if r["on"]]
        for r in (r for r in rows if r["t"] == "copy"):
            new = str(self._next_free(r["kind"]))
            snap = self.snap_record(r["kind"], new)
            if self.copy_record(r["kind"], r["from"], int(new)):
                numbers[r["label"]] = new
                snaps[r["kind"], new] = snap
            else:
                bad.append(f"{r['kind']} {r['from']}")
        gone = {r["label"] for r in plan if r["t"] == "copy"} - set(numbers)
        by: dict[tuple[str, str], dict] = {}
        for r in (r for r in rows if r["t"] != "copy"):
            if r["number"] in gone:
                continue
            n = numbers.get(r["number"], r["number"])
            if (r["kind"], n) not in snaps:
                snaps[r["kind"], n] = self.snap_record(r["kind"], n)
            if r["t"] == "value":
                by.setdefault((r["kind"], n), {})[r["field"]] = r["new"]
            elif r["t"] == "text":
                lang = self.db_lang or "uk"
                path, lf = self.lang_file(lang, gameedit.KINDS[r["kind"]]["table"])
                key = gameedit.text_keys(r["kind"], self.dat_file(self.kind_file(r["kind"]))[1].record(n))[r["part"]]
                if key.startswith("zts"):
                    lf.set(key, r["new"])
                    self.mark_dirty(path, f"text of {r['kind']} {n}")
                else:
                    bad.append(f"{r['kind']} {n}: {T('this record has no text of its own')}")
            else:
                path, dat = self.dat_file("monster.dat")
                gameedit.set_drops(dat, n, [(int(numbers.get(i, i)), c, a) for i, c, a in r["new"] if i not in gone])
                self.mark_dirty(path, f"drops of monster {n}")
        for (kind, n), new in by.items():
            try:
                self._set_values(kind, n, new)
            except (KeyError, ValueError) as e:
                bad.append(f"{kind} {n}: {e}")
        for (kind, n), snap in snaps.items():
            k = len(getattr(self, "undo_stack", []))
            self.push_undo(snap)
            if len(self.undo_stack) > k or k == 100:
                steps.append(self.undo_stack[-1])
            if self.db:
                self._after_game_edit(kind, n, refresh=False)
        if self.db:
            self.db_fill()
        return steps, bad

    def ai_back(self, steps: list[dict]) -> None:
        self.db_fill = lambda *a, **k: None                  # once at the end, not for every record
        try:
            for e in reversed(steps):
                self._put_state(e, "before")
                if e in getattr(self, "undo_stack", []):
                    self.undo_stack.remove(e)
        finally:
            del self.db_fill
        if self.db:
            self.db_fill()

    # ------------------------------------------------------------------ the window
    def open_assistant(self, send=None):
        if not self._need_db():
            return None
        s = self.settings()
        win = self.tool_window("Assistant", "1120x740")
        tk.Label(win, text=T("Assistant"), bg=G.BG, fg=G.ACCENT, font=(G.UI, 13, "bold")).pack(anchor="w", padx=16, pady=(12, 0))
        tk.Label(win, text=T("Say in your own words what should change. The assistant looks into the game data and makes a list; nothing changes before you press "
                             "Apply. It works with your own Claude key and each question costs you a little money there. Your words and the records it "
                             "looks up are sent to Anthropic - no files and no pictures."), bg=G.BG, fg=G.DIM, font=(G.UI, 9), wraplength=self.z(1080),
                 justify="left").pack(anchor="w", padx=16)
        top = tk.Frame(win, bg=G.BG)
        top.pack(fill="x", padx=16, pady=8)
        v_key, v_model = tk.StringVar(value=s.get("ai_key", "")), tk.StringVar(value=s.get("ai_model") or assistant.MODELS[0])
        tk.Label(top, text=T("Your key"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left")
        ttk.Entry(top, textvariable=v_key, width=34, show="•").pack(side="left", padx=(6, 6))
        self.button(top, "Get a key…", lambda: webbrowser.open(KEY_PAGE), None, "Small.TButton").pack(side="left")
        tk.Label(top, text=T("Model"), bg=G.BG, fg=G.DIM, font=(G.UI, 9)).pack(side="left", padx=(16, 6))
        ttk.Combobox(top, textvariable=v_model, values=assistant.MODELS, width=22).pack(side="left")
        used = tk.Label(top, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9))
        used.pack(side="right")
        body = tk.Frame(win, bg=G.BG)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        left = tk.Frame(body, bg=G.BG)
        left.place(relx=0, rely=0, relwidth=.44, relheight=1)
        right = tk.Frame(body, bg=G.BG)
        right.place(relx=.455, rely=0, relwidth=.545, relheight=1)
        foot = tk.Frame(left, bg=G.BG)
        foot.pack(side="bottom", fill="x")
        say = tk.Text(foot, height=4, bg=G.FIELD, fg=G.TEXT, insertbackground=G.TEXT, relief="flat", font=(G.UI, 10), wrap="word", highlightthickness=0, undo=True)
        say.pack(fill="x", pady=(8, 6))
        log = tk.Text(left, bg=G.PANEL, fg=G.TEXT, relief="flat", font=(G.UI, 10), wrap="word", padx=12, pady=10, highlightthickness=0, state="disabled")
        log.tag_configure("me", foreground=G.ACCENT, spacing1=8)
        log.tag_configure("dim", foreground=G.DIM)
        log.tag_configure("bad", foreground=G.RED)
        log.pack(fill="both", expand=True)
        low = tk.Frame(right, bg=G.BG)
        low.pack(side="bottom", fill="x", pady=(8, 0))
        note = tk.Label(low, text="", bg=G.BG, fg=G.DIM, font=(G.UI, 9), anchor="w", justify="left", wraplength=self.z(300))
        note.pack(side="left", fill="x", expand=True)
        tree = self.tree(right, ("record", "what", "now", "new"), (200, 130, 110, 150), icon_col=False)
        tree.tag_configure("off", foreground=G.DIM)
        plan: list[dict] = []
        st = {"talk": None, "steps": [], "busy": False, "shown": ""}

        def write(text, tag=""):
            log.configure(state="normal")
            log.insert("end", text + "\n", tag)
            log.configure(state="disabled")
            log.see("end")

        def text_of(r, v):
            if r["t"] == "drops":
                return ", ".join(f"{self._iname(i) or i} {c:g}%" for i, c, _ in v) or "-"
            if isinstance(v, bool):
                return T("yes") if v else T("no")
            return str(r.get("names", {}).get(v, v))

        def draw():
            tree.delete(*tree.get_children())
            for i, r in enumerate(plan[:4000]):
                if r["t"] == "copy":
                    row = (f"{r['label']}", T("new, copy of"), f"{self.ai_name(r['kind'], r['from'])} #{r['from']}", "")
                else:
                    n = r["number"]
                    row = (f"{self.ai_name(r['kind'], n)} #{n}" if n.isdigit() else n,
                           T(r["word"]) if r["t"] == "value" else T(("name", "description")[r["part"]]) if r["t"] == "text" else T("drops"),
                           text_of(r, r["old"]), text_of(r, r["new"]))
                tree.insert("", "end", iid=str(i), values=(("✓ " if r["on"] else "✗ ") + row[0], *row[1:]), tags=() if r["on"] else ("off",))
            note.configure(text=M(f"{sum(r['on'] for r in plan)} of {len(plan)} changes are ticked") if plan else "", fg=G.DIM)
            b_apply.configure(state="normal" if plan and not st["busy"] else "disabled")

        def flip(e=None):
            row = tree.identify_row(e.y) if e else None
            for i in [row] if row else tree.selection():
                plan[int(i)]["on"] = not plan[int(i)]["on"]
            draw()

        def busy(on):
            st["busy"] = on
            b_ask.configure(text=T("Stop") if on else T("Ask"))
            draw()

        def ask(text=None):
            if st["busy"]:
                st["talk"].stop = True
                return
            text = (text or say.get("1.0", "end")).strip()
            if not text:
                return
            key = v_key.get().strip()
            if not key:
                write(T("Put your key in first. \"Get a key\" opens the page where you make one."), "bad")
                return
            s.update(ai_key=key, ai_model=v_model.get().strip())
            self.settings_save()
            t = st["talk"]
            if t is None:
                t = st["talk"] = assistant.Talk(key, v_model.get().strip(), lambda n, x: self._on_main(lambda: self.ai_use(plan, n, x), 120),
                                                f"The open game language is {self.db_lang or 'uk'}.", **({"send": send} if send else {}))
            t.key, t.model = key, v_model.get().strip()
            say.delete("1.0", "end")
            write(text, "me")
            busy(True)
            words = {"find": "searching", "read": "reading", "fields": "reading", "propose": "writing the list"}
            self._ai_win = win
            self.run_bg("ai", lambda: t.ask(text, lambda n: self.jobs.put(("ai_step", T(words.get(n, "working")), None))))

        def answer(res, err):
            busy(False)
            if err:
                write(str(err), "bad")
            else:
                write(res or T("Done."))
            a, b = st["talk"].tokens
            used.configure(text=M(f"used so far: {a + b:,} tokens"))

        def apply():
            if not plan:
                return
            st["steps"], bad = self.ai_apply(plan)
            n = sum(r["on"] for r in plan)
            write(M(f"{n} changes are in the program. Press Save in the main window to write the files.") + ("\n" + "\n".join(bad[:12]) if bad else ""),
                  "bad" if bad else "dim")
            if st["talk"]:
                st["talk"].messages += [{"role": "user", "content": "(The user pressed Apply; the list is empty again.)"}, {"role": "assistant", "content": "OK."}]
            plan.clear()
            draw()
            b_back.configure(state="normal")

        def back():
            self.ai_back(st["steps"])
            st["steps"] = []
            b_back.configure(state="disabled")
            write(T("Taken back."), "dim")
            if st["talk"]:
                st["talk"].messages += [{"role": "user", "content": "(The user took the applied changes back.)"}, {"role": "assistant", "content": "OK."}]
        b_ask = self.button(foot, "Ask", ask, None, "Accent.TButton")
        b_ask.pack(side="right")
        self.button(foot, "Close", win.destroy, None, "Small.TButton").pack(side="left")
        b_apply = self.button(low, "Apply", apply, "ok", "Accent.TButton")
        b_apply.pack(side="right")
        b_back = self.button(low, "Take back", back, None, "Small.TButton")
        b_back.pack(side="right", padx=8)
        b_back.configure(state="disabled")
        tree.bind("<Double-1>", flip)
        tree.bind("<space>", lambda _e: flip())
        say.bind("<Return>", lambda e: None if e.state & 1 else (ask(), "break")[1])
        write(T("For example:"), "dim")
        for i in IDEAS:
            write("•  " + T(i), "dim")
        draw()
        win.ask, win.answer, win.apply, win.back, win.plan, win.tree, win.flip, win.log, win.st, win.v_key, win.draw, win.step = \
            ask, answer, apply, back, plan, tree, flip, log, st, v_key, draw, lambda t: note.configure(text=t + "…", fg=G.TEXT)
        return win

    def _done_ai(self, res, err) -> None:
        win = getattr(self, "_ai_win", None)
        if win is not None and win.winfo_exists():
            win.answer(res, err)

    def _done_ai_step(self, text, _err) -> None:
        win = getattr(self, "_ai_win", None)
        if win is not None and win.winfo_exists():
            win.step(text)
