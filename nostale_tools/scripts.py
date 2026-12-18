"""The beginner's tutorial script (tutorial.dat) and the list of acts (act_desc.dat), both in NSgtdData.NOS.

tutorial.dat:   "script 1" starts a script; then lines "number<TAB>command arguments", e.g. "10<TAB>talk 9000".
act_desc.dat:   "Data id act part amount" lines, then "A<TAB>act<TAB>text key" lines with the act titles.
Lines that are not changed are kept byte for byte. Written from scratch for this project.
"""
from __future__ import annotations

SEP = "\r"
# what the commands of the tutorial script do, as far as their names and use show
COMMANDS = {"talk": "NPC dialog", "quest": "give quest", "q_complete": "wait until quest is done",
            "q_pay": "pay out quest prize", "web": "show help page", "openwin": "open a window", "run": "run action",
            "time": "wait (seconds)", "targetoff": "hide the target arrow", "target": "show the target arrow"}


class Tutorial:
    def __init__(self, data: bytes) -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.changed = False

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def steps(self) -> list[dict]:
        """{script, line, number, command, args} for every step that is not commented out."""
        out, script = [], None
        for i, raw in enumerate(self.lines):
            s = raw.strip()
            if s.lower().startswith("script"):
                parts = s.split()
                script = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
                continue
            if not s or s.startswith("#") or script is None:
                continue
            f = s.split(None, 2)
            if len(f) >= 2 and f[0].isdigit():
                out.append({"script": script, "line": i, "number": int(f[0]), "command": f[1],
                            "args": f[2].strip() if len(f) > 2 else ""})
        return out

    def scripts(self) -> list[int]:
        return sorted({s["script"] for s in self.steps()})

    def set_step(self, line: int, number: int, command: str, args: str = "") -> None:
        new = f"{int(number)}\t{command.strip()}" + (f" {args.strip()}" if args.strip() else "")
        if self.lines[line].strip() != new.strip():
            self.lines[line] = new
            self.changed = True

    def insert_after(self, line: int, number: int, command: str, args: str = "") -> int:
        self.lines.insert(line + 1, f"{int(number)}\t{command.strip()}" + (f" {args.strip()}" if args.strip() else ""))
        self.changed = True
        return line + 1

    def delete(self, line: int) -> None:
        del self.lines[line]
        self.changed = True


class Acts:
    def __init__(self, data: bytes) -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.changed = False

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def parts(self) -> list[dict]:
        """{line, id, act, part, amount}"""
        out = []
        for i, raw in enumerate(self.lines):
            f = raw.split()
            if len(f) >= 5 and f[0] == "Data":
                try:
                    out.append({"line": i, "id": int(f[1]), "act": int(f[2]), "part": int(f[3]), "amount": int(f[4])})
                except ValueError:
                    pass
        return out

    def titles(self) -> dict[int, str]:
        """act number -> text key"""
        out = {}
        for raw in self.lines:
            f = raw.split()
            if len(f) >= 3 and f[0] == "A" and f[1].isdigit():
                out[int(f[1])] = f[2]
        return out

    def set_part(self, line: int, act: int, part: int, amount: int) -> None:
        f = self.lines[line].split()
        new = f"Data {f[1]} {int(act)} {int(part)} {int(amount)}"
        if new != self.lines[line]:
            self.lines[line] = new
            self.changed = True
