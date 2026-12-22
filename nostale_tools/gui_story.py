"""The story board: quests, what follows them and what the NPCs say, on one large sheet. App inherits StoryMixin."""
from __future__ import annotations

import json
import sys
import textwrap

from . import map3d, npctalk, questtools
from .i18n import M, T
from .story_page import PAGE, WORDS

JSON = "application/json"


class _Theme:
    def __getattr__(self, name):
        return getattr(sys.modules[__package__ + ".gui"], name)


G = _Theme()


class StoryMixin:
    STORY_TOOLS = [("Story board: all quests as cards…", "open_story")]

    def story_ask(self, name: str, data):
        if name == "":
            boot = {"words": {k: T(v) for k, v in WORDS.items()}, "first": getattr(self, "_story_first", 0)}
            return "text/html; charset=utf-8", PAGE.replace("/*BOOT*/null", json.dumps(boot, ensure_ascii=False).replace(
                "<", "\\u003c")).encode()
        if name == "board":
            return JSON, json.dumps(self._on_main(self.story_board, 90), ensure_ascii=False).encode()
        if name.startswith("talk/"):
            return JSON, json.dumps({"text": self._on_main(lambda: self.story_talk(int(name[5:])))}, ensure_ascii=False).encode()
        if name == "op" and data is not None:
            return JSON, json.dumps(self._on_main(lambda: self.story_op(data)), ensure_ascii=False).encode()
        raise KeyError(name)

    def story_board(self) -> dict:
        _, dat = self.dat_file(self.kind_file("quest"))
        _, prizes = self.dat_file(self.kind_file("prize"))
        self.__dict__.pop("_name_fns", None)
        cards, said = [], {}
        for v in dat.vnums():
            w = self._quest_words(v)
            for p in w["prizes"]:
                if p not in said:
                    said[p] = self._prize_words(p)[0] if str(p) in prizes.index else ""
            cards.append({"id": v, "t": w["title"].replace("^", " "), "task": w["task"], "y": w["type"], "k": T(questtools.TYPES.get(w["type"], "")),
                          "goals": w["goals"], "lv": [w["from"], w["to"]], "next": [n for n in w["next"] if n != v],
                          "prizes": [said[p] for p in w["prizes"] if said[p]],
                          "talk": [w["values"].get("start_dialog") or -1, w["values"].get("end_dialog") or -1]})
        return {"cards": cards, "dirty": bool(self.dirty)}

    def story_talk(self, number: int) -> str:
        """What an NPC says in a dialog, without the buttons."""
        try:
            _, talk = self.talk_file()
            a, b = talk.span(number)
        except (KeyError, FileNotFoundError):
            return M(f"dialog {number} does not exist")
        lf = self.lang_file(self.db_lang or "uk", "npctalk")[1]
        return "\n\n".join(lf.get(p["key"]).replace("[n]", "\n") for p in map(npctalk.parse, talk.lines[a:b]) if p["kind"] == "text") if lf else ""

    def story_text(self, quest: int) -> str:
        """The whole line of a quest to read or to print."""
        _, dat = self.dat_file(self.kind_file("quest"))
        first, seen = quest, set()
        while first not in seen:
            seen.add(first)
            first = next((q for q in questtools.before(dat, first) if q not in seen), first)
        out = []
        for i, v in enumerate(questtools.line_of(dat, first), 1):
            w = self._quest_words(v)
            out.append(f"{i}. {w['title']}   (#{v}, {T('Level')} {w['from']}-{w['to']})")
            for n in (w["values"].get("start_dialog"), w["values"].get("end_dialog")):
                if n and n > 0 and (t := self.story_talk(n)):
                    out += textwrap.indent(textwrap.fill(" ".join(t.split()), 96), "   „").splitlines()[:1] + textwrap.wrap(
                        " ".join(t.split()), 96, initial_indent="    ", subsequent_indent="    ")[1:]
            out += ["   " + x for x in ([w["task"]] if w["task"] else []) + w["goals"]]
            pr = [self._prize_words(p)[0] for p in w["prizes"]]
            out += ["   → " + ", ".join(pr)] if pr else []
            out.append("")
        return "\n".join(out)

    def story_op(self, d: dict) -> dict:
        path, dat = self.dat_file(self.kind_file("quest"))
        steps = self.__dict__.setdefault("_story_steps", [])
        op = d.get("op")
        if op in ("edit", "view"):
            v = int(d["id"])
            fn = (lambda: self.open_editor("quest", str(v))) if op == "edit" else (lambda: self.open_quest_view(v))
            self.after(10, lambda: (self.deiconify(), self.lift(), fn()))
            return {}
        if op == "text":
            return {"text": self.story_text(int(d["id"]))}
        if op == "undo":
            if not steps:
                raise ValueError(T("Nothing to undo."))
            q, rows = steps.pop()
            for c, x in rows:
                dat.set(q, "LINK", c, x)
        elif op == "link":
            q, to = int(d["from"]), int(d["to"])
            follow = questtools.links(dat, q)
            if to > 0:
                if str(to) not in dat.index:
                    raise ValueError(M(f"quest {to} does not exist"))
                if q in questtools.line_of(dat, to):
                    raise ValueError(T("That would make a circle: this quest comes before the other one already."))
            if len(follow) > 1:
                raise ValueError(T("After this quest every class goes its own way. Open the quest to change that."))
            steps.append((q, [(2, dat.get(q, "LINK", 2))]))
            dat.set(q, "LINK", 2, to if to > 0 else -1)
        else:
            raise ValueError("nothing to do")
        self.mark_dirty(path, f"what follows quest {q}")
        self.refresh_records("quest", [q])
        return {"changed": True}

    def open_story(self, quest: int | None = None, browser: bool = True) -> str | None:
        if not self._need_db():
            return None
        if quest is None and self.db_cat == "quests":
            got = self._picked("quest")
            quest = int(got) if got else None
        self._story_first = quest or 0
        if getattr(self, "story_server", None) is None:
            self.story_server = map3d.Server(self.story_ask)
        if browser and not getattr(self, "_testing", False):
            self._m3_window(self.story_server.url)
        self.status.set(T("The story board opens in its own window."))
        return self.story_server.url
