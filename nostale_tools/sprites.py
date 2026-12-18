"""Sprite animations: which frames of a sprite are shown, in which order.

NSmnData / NSpnData ("CCINF") say for every look of a monster or player which sprite entry holds its
frames and which animation plays them; NSmcData / NSpcData hold the animations (a list of frame numbers).
Written from scratch for this project; the file layouts were checked against the format notes of the
taletool project (documentation only, no code taken).
"""
from __future__ import annotations

import os
import struct

from . import zlibnos

MAGIC = b"CCINF V1.20"


def read_index(path: str) -> list[dict]:
    """Entries of NSmnData.NOS / NSpnData.NOS: {id, base, remap, anim, keys} (keys = extra sprite entries)."""
    with open(path, "rb") as f:
        d = f.read()
    if d[:len(MAGIC)] != MAGIC:
        raise ValueError("not a CCINF index file")
    n = struct.unpack_from("<i", d, 0x19)[0]
    p, out = 0x1D, []
    for _ in range(n):
        eid, base, remap, anim = struct.unpack_from("<4i", d, p)
        p += 16
        keys = []
        for _list in range(7):
            count = d[p]
            p += 1
            for _cell in range(count):
                keys.append(struct.unpack_from("<i", d, p + 2)[0])
                p += 6
        out.append({"id": eid, "base": base, "remap": remap, "anim": anim, "keys": keys})
    return out


def animation(data: bytes) -> tuple[list[int], bool]:
    """(frame numbers in play order, loops?) of one NSmcData / NSpcData entry."""
    if len(data) < 2:
        return [], False
    n = data[0]
    return list(data[2:2 + 2 * n:2]), bool(data[1] & 0x80)


class Animations:
    """Look-up: sprite entry number -> the animations that use it."""
    def __init__(self, index_path: str, anim_path: str) -> None:
        self.by_sprite: dict[int, list[tuple[int, int]]] = {}
        for e in read_index(index_path):
            for key in [e["base"]] + e["keys"]:
                if key >= 0:
                    self.by_sprite.setdefault(key, []).append((e["id"], e["anim"]))
        self.anims = {e.id: e for e in zlibnos.read_archive(anim_path)[1]}

    def of(self, sprite_id: int) -> list[tuple[int, list[int], bool]]:
        """[(animation number, frame order, loops)] without repeats."""
        out, seen = [], set()
        for _, anim in self.by_sprite.get(sprite_id, []):
            if anim in seen or anim not in self.anims:
                continue
            seen.add(anim)
            order, loop = animation(self.anims[anim].data())
            if order:
                out.append((anim, order, loop))
        return out


def for_archive(sprite_archive: str):
    """Animations for an NSmpData* / NSppData* archive, or None when the index files are not next to it."""
    folder, name = os.path.dirname(sprite_archive), os.path.basename(sprite_archive).lower()
    pair = ("NSmnData.NOS", "NSmcData.NOS") if name.startswith("nsmp") else (
        ("NSpnData.NOS", "NSpcData.NOS") if name.startswith("nspp") else None)
    if not pair:
        return None
    a, b = os.path.join(folder, pair[0]), os.path.join(folder, pair[1])
    if not (os.path.isfile(a) and os.path.isfile(b)):
        return None
    try:
        return Animations(a, b)
    except Exception:  # noqa: BLE001
        return None
