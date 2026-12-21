"""sndinfo.lst: which sound the game plays when - for every monster, skill, place (music and background) and voice.

The file (next to snd.pck) is a number of records, then records of 124 bytes, sorted:

    i32 kind      0 monster, 1 voices of players and the program itself, 2 skill, 3 music, 4 sounds of a place, 5 partners
    i32 number    monster or skill number; for 3 and 4 the music number the server sends with a map
    i32 when      see WHEN
    i32 sound     number of the sound in snd.pck, or of the music file (30000 and up); -1 = silent
    i32           not known, kept as it is
    104 bytes     Pascal string with the name of the sound file (EUC-KR), rest unused

Worked out for this project from the names of the sounds (attack, hurt, death ...)."""
from __future__ import annotations

import struct

SIZE = 124
KINDS = {0: "Monsters", 2: "Skills", 3: "Music", 4: "Sounds of places", 1: "Voices and the program", 5: "Partners"}
WHEN = {0: {0: "attacks", 1: "is hurt", 2: "dies", 3: "hits the target", 5: "walks", 6: "appears"},
        1: {0: "is hurt", 1: "dies", 2: "strikes"},
        2: {0: "is cast", 1: "goes off", 2: "hits the target"},
        3: {0: "plays"}, 4: {12: "steps"},
        5: {0: "attacks", 1: "is hurt", 2: "dies", 3: "hits the target", 4: "critical hit"}}


class SoundMap:
    def __init__(self, data: bytes) -> None:
        n = struct.unpack_from("<I", data, 0)[0] if len(data) >= 4 else 0
        if len(data) != 4 + n * SIZE:
            raise ValueError("not a sndinfo.lst file")
        self.rows: dict[tuple[int, int, int], bytes] = {}
        for i in range(n):
            r = data[4 + i * SIZE:4 + (i + 1) * SIZE]
            self.rows[struct.unpack_from("<3i", r, 0)] = r

    def to_bytes(self) -> bytes:
        return struct.pack("<I", len(self.rows)) + b"".join(self.rows[k] for k in sorted(self.rows))

    def sound(self, key: tuple[int, int, int]) -> int:
        r = self.rows.get(key)
        return struct.unpack_from("<i", r, 12)[0] if r else -1

    def name(self, key: tuple[int, int, int]) -> str:
        r = self.rows.get(key)
        return r[21:21 + r[20]].decode("euc-kr", "replace") if r else ""

    def set(self, key: tuple[int, int, int], sound: int, name: str = "") -> None:
        """Another sound for one moment; -1 = silence. A record that is not there yet is added."""
        raw = name.encode("euc-kr", "replace")[:103] if sound >= 0 else b""
        old = self.rows.get(key)
        extra = struct.unpack_from("<i", old, 16)[0] if old else 0
        self.rows[key] = struct.pack("<5i", *key, sound, extra) + (bytes([len(raw)]) + raw).ljust(104, b"\0")

    def moments(self, kind: int, number: int) -> list[tuple[int, int]]:
        """[(when, sound)] of one monster, skill ..."""
        return [(k[2], self.sound(k)) for k in sorted(self.rows) if k[0] == kind and k[1] == number]

    def copy(self, kind: int, like: int, new: int) -> int:
        """The new monster or skill sounds like another one. Returns how many records were written."""
        rows = [(k, r) for k, r in self.rows.items() if k[0] == kind and k[1] == like]
        for k, r in rows:
            self.rows[(kind, new, k[2])] = struct.pack("<3i", kind, new, k[2]) + r[12:]
        return len(rows)

    def users(self) -> dict[int, list[tuple[int, int, int]]]:
        """{sound: [(kind, number, when)]}"""
        out: dict[int, list] = {}
        for k in sorted(self.rows):
            s = self.sound(k)
            if s >= 0:
                out.setdefault(s, []).append(k)
        return out


def when_text(kind: int, when: int) -> str:
    return WHEN.get(kind, {}).get(when, f"{when}")
