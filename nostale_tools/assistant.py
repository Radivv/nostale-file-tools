"""The AI assistant: you say what should change, it looks into the game data and proposes a list; you decide.

It talks to the Claude API with your own key (https://platform.claude.com). What is sent: your words and the records the
assistant looked up for them - no files, no pictures. Nothing is written before you press Apply.
Written from scratch for this project."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

URL = "https://api.anthropic.com/v1/messages"
MODELS = ("claude-sonnet-5-6", "claude-haiku-5-5", "claude-opus-5-6")
ROUNDS = 24
KINDS = ("item", "monster", "skill", "buff", "quest", "prize")

SYSTEM = """You help the owner of a private NosTale server change the data of the game client. The program you work in keeps records \
(items, monsters, skills, buffs, quests, quest prizes) with numbers and fields.

- Look things up with the tools before you propose anything; never guess a number or a field name.
- Put every change into `propose`. Nothing is changed until the user presses Apply, so do not ask for permission first: propose, then \
say in a few short sentences what you proposed and why.
- When the wish is unclear in a way that changes the result a lot, ask one short question instead.
- Names and texts of the game keep their marks ([n], %s, %d, <pname>, {0}) unchanged. The game's fonts know only the letters of the \
game language that is open.
- Many effects are decided by the server, not by these files. Say so when it matters for the wish.
- Answer in the language of the user, in plain words, without field names where a normal word exists."""

_CHANGE = {"type": "object", "properties": {
    "kind": {"type": "string", "enum": list(KINDS)},
    "number": {"type": "string", "description": "record number, or the label of a copy from `copies`"},
    "field": {"type": "string"},
    "value": {"type": "string", "description": "new value, written like the old one"}}, "required": ["kind", "number", "field", "value"]}
TOOLS = [
    {"name": "find", "description": "Search records of one kind. Returns number, name and the main values of up to `limit` records and how many match in all.",
     "input_schema": {"type": "object", "properties": {
         "kind": {"type": "string", "enum": list(KINDS)},
         "words": {"type": "string", "description": "part of the name or a number; empty = all"},
         "filter": {"type": "string", "description": "conditions such as: level>=50, damage_max>500 (field names as `fields` gives them)"},
         "show": {"type": "array", "items": {"type": "string"}, "description": "fields to show for every hit"},
         "limit": {"type": "integer", "description": "at most 200"}}, "required": ["kind"]}},
    {"name": "fields", "description": "The fields of a kind that can be changed, with their meaning and the allowed choices, for one example record.",
     "input_schema": {"type": "object", "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "number": {"type": "integer"}}, "required": ["kind"]}},
    {"name": "read", "description": "All values, name and description of one record; for monsters the drops, for quests the goals.",
     "input_schema": {"type": "object", "properties": {"kind": {"type": "string", "enum": list(KINDS)}, "number": {"type": "integer"}},
                      "required": ["kind", "number"]}},
    {"name": "propose", "description": "Put changes on the list the user sees. Call it again to add more; `replace` starts the list anew.",
     "input_schema": {"type": "object", "properties": {
         "replace": {"type": "boolean"},
         "copies": {"type": "array", "description": "new records made as copies", "items": {"type": "object", "properties": {
             "kind": {"type": "string", "enum": list(KINDS)}, "from": {"type": "integer"},
             "label": {"type": "string", "description": "a short word that stands for the new number in `changes` and `texts`"}},
             "required": ["kind", "from", "label"]}},
         "changes": {"type": "array", "items": _CHANGE},
         "scale": {"type": "array", "description": "multiply a number field on many records at once", "items": {"type": "object", "properties": {
             "kind": {"type": "string", "enum": list(KINDS)}, "filter": {"type": "string", "description": "conditions, as in `find`"},
             "words": {"type": "string"}, "field": {"type": "string"}, "times": {"type": "number"}}, "required": ["kind", "field", "times"]}},
         "texts": {"type": "array", "items": {"type": "object", "properties": {
             "kind": {"type": "string", "enum": list(KINDS)}, "number": {"type": "string"}, "name": {"type": "string"},
             "description": {"type": "string"}}, "required": ["kind", "number"]}},
         "drops": {"type": "array", "description": "the complete new drop list of a monster", "items": {"type": "object", "properties": {
             "monster": {"type": "string"}, "drops": {"type": "array", "items": {"type": "object", "properties": {
                 "item": {"type": "string"}, "chance": {"type": "number", "description": "percent"}, "amount": {"type": "integer"}},
                 "required": ["item", "chance"]}}}, "required": ["monster", "drops"]}}}}},
]


class Trouble(ValueError):
    """Something the user can do something about."""


def post(key: str, body: dict, opener=None, timeout: int = 180) -> dict:
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            text = json.loads(e.read().decode("utf-8"))["error"]["message"]
        except Exception:  # noqa: BLE001
            text = str(e)
        hint = {401: "The key was not accepted. ", 404: "This model is not available for your key. ", 429: "Too many questions at once - wait a minute. ",
                529: "The service is busy - try again in a minute. "}.get(e.code, "")
        raise Trouble(hint + text) from None
    except urllib.error.URLError as e:
        raise Trouble(f"The service cannot be reached: {e.reason}") from None


class Talk:
    """One conversation. use(name, input) -> str runs a tool and may raise ValueError / KeyError with a text for the assistant."""

    def __init__(self, key: str, model: str, use, note: str = "", send=post, system: str = SYSTEM, tools: list | None = None) -> None:
        self.key, self.model, self.use, self.send = key, model, use, send
        self.tools = TOOLS if tools is None else tools
        self.system, self.messages, self.stop = system + ("\n\n" + note if note else ""), [], False
        self.tokens = [0, 0]

    def ask(self, text: str, tell=lambda t: None) -> str:
        """Send a message, let the assistant use the tools until it is done, and return its words."""
        start, self.stop = len(self.messages), False
        self.messages.append({"role": "user", "content": text})
        said: list[str] = []
        try:
            for _ in range(ROUNDS):
                r = self.send(self.key, {"model": self.model, "max_tokens": 8000, "system": self.system, "tools": self.tools, "messages": self.messages})
                u = r.get("usage", {})
                self.tokens[0] += u.get("input_tokens", 0)
                self.tokens[1] += u.get("output_tokens", 0)
                self.messages.append({"role": "assistant", "content": r["content"]})
                said += [b["text"] for b in r["content"] if b.get("type") == "text" and b["text"].strip()]
                calls = [b for b in r["content"] if b.get("type") == "tool_use"]
                if r.get("stop_reason") != "tool_use" or not calls:
                    return "\n\n".join(said)
                back = []
                for c in calls:
                    tell(c["name"])
                    if self.stop:
                        raise Trouble("Stopped.")
                    try:
                        res, bad = self.use(c["name"], c.get("input") or {}), False
                    except (ValueError, KeyError, TypeError) as e:
                        res, bad = f"{type(e).__name__}: {e}", True
                    back.append({"type": "tool_result", "tool_use_id": c["id"], "content": res[:60000], "is_error": bad})
                self.messages.append({"role": "user", "content": back})
            raise Trouble("The assistant needed too many steps. Ask for a smaller part.")
        except Exception:
            del self.messages[start:]                        # a half finished exchange cannot be continued
            raise
