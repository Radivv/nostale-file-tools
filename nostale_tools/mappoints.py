"""Places on the big world map: MapPointData.dat (in NSgtdData.NOS), names in the "MapPointData" language table.

    S 1                  a world map starts
    D 4 530 284 zts1e    a place: number, x, y on the world map picture, text key of its name
    E                    end of the file
A map says which place it belongs to in MapIDData.dat. Unchanged lines are kept as they are.
Written from scratch for this project.
"""
from __future__ import annotations

SEP = "\r"


class PointFile:
    def __init__(self, data: bytes) -> None:
        self.lines = data.decode("latin-1").split(SEP)
        self.changed = False

    def to_bytes(self) -> bytes:
        return SEP.join(self.lines).encode("latin-1")

    def points(self) -> list[dict]:
        """{world, number, x, y, key, line}"""
        out, world = [], None
        for i, line in enumerate(self.lines):
            f = line.split()
            if len(f) >= 2 and f[0] == "S":
                world = int(f[1]) if f[1].lstrip("-").isdigit() else None
            elif len(f) >= 5 and f[0] == "D" and world is not None:
                try:
                    out.append({"world": world, "number": int(f[1]), "x": int(f[2]), "y": int(f[3]), "key": f[4],
                                "line": i})
                except ValueError:
                    pass
        return out

    def worlds(self) -> list[int]:
        return sorted({p["world"] for p in self.points()})

    def set_point(self, line: int, x: int, y: int, key: str | None = None) -> None:
        f = self.lines[line].split()
        new = f"D {f[1]} {int(x)} {int(y)} {key or f[4]}"
        if new != self.lines[line]:
            self.lines[line] = new
            self.changed = True

    def add_point(self, world: int, x: int, y: int, key: str) -> int:
        """New place at the end of a world map. Returns its number."""
        pts = [p for p in self.points() if p["world"] == world]
        if not pts:
            raise ValueError(f"world map {world} is not in the file")
        number = max(p["number"] for p in pts) + 1
        self.lines.insert(max(p["line"] for p in pts) + 1, f"D {number} {int(x)} {int(y)} {key}")
        self.changed = True
        return number

    def delete_point(self, line: int) -> None:
        if not self.lines[line].startswith("D "):
            raise ValueError("not a place")
        del self.lines[line]
        self.changed = True


def set_map_point(mapid_text: str, map_id: int, world: int, number: int) -> str:
    """MapIDData.dat text with the place of one map changed (only when the map has a line of its own)."""
    lines = mapid_text.split("\r")
    for i, line in enumerate(lines):
        f = line.split()
        if len(f) >= 5 and f[0] == f[1] == str(map_id):
            lines[i] = f"{f[0]} {f[1]} {world} {number} {f[4]}"
            return "\r".join(lines)
    raise KeyError(f"map {map_id} has no line of its own in MapIDData.dat")
