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
    """Entries of NSmnData.NOS / NSpnData.NOS: {id, base, remap, anim, keys, layers}.

    layers = 7 lists of (variant, sprite entry): the parts drawn over the base (clothes, hair, hat, mask,
    weapon ...), each in the variants the game can pick from; keys = all those entries in one flat list."""
    with open(path, "rb") as f:
        d = f.read()
    if d[:len(MAGIC)] != MAGIC:
        raise ValueError("not a CCINF index file")
    n = struct.unpack_from("<i", d, 0x19)[0]
    p, out = 0x1D, []
    for _ in range(n):
        eid, base, remap, anim = struct.unpack_from("<4i", d, p)
        p += 16
        keys, layers = [], []
        for _list in range(7):
            count = d[p]
            p += 1
            cells = []
            for _cell in range(count):
                sel, key = struct.unpack_from("<Hi", d, p)
                cells.append((sel, key))
                keys.append(key)
                p += 6
            layers.append(cells)
        out.append({"id": eid, "base": base, "remap": remap, "anim": anim, "keys": keys, "layers": layers})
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


PER_FILE = 2048          # sprite entries are spread over the numbered archives: file = (id // 2048) % files


class Looks:
    """Whole characters: the base sprite plus its layers (NSpnData + NSppData*, or NSmnData + NSmpData*)."""

    def __init__(self, folder: str, player: bool = True) -> None:
        self.folder = folder
        stem = "NSpp" if player else "NSmp"
        self.index = read_index(os.path.join(folder, "NSpnData.NOS" if player else "NSmnData.NOS"))
        self.by_id = {e["id"]: e for e in self.index}
        self.files = sorted(f for f in os.listdir(folder)
                            if f.lower().startswith(stem.lower() + "data") and f.lower().endswith(".nos"))
        self.lookup = zlibnos.Lookup()
        anim = os.path.join(folder, "NSpcData.NOS" if player else "NSmcData.NOS")
        self.anims = {e.id: e for e in zlibnos.read_archive(anim)[1]} if os.path.isfile(anim) else {}

    def entry(self, sprite_id: int) -> bytes | None:
        if sprite_id in self.__dict__.get("extra", {}):      # made in this session, not on the disk yet
            return self.extra[sprite_id].data()
        if not self.files:
            return None
        want = (sprite_id // PER_FILE) % 32                 # the file number is the hex end of its name
        first = next((f for f in self.files if f[8:-4].lower() == f"{want:02x}"), None)
        for name in ([first] if first else []) + [f for f in self.files if f != first]:
            try:
                data = self.lookup.data(os.path.join(self.folder, name), sprite_id)
            except (OSError, ValueError):
                continue
            if data is not None:
                return data
        return None

    def file_of(self, sprite_id: int) -> str | None:
        """Name of the archive that holds a sprite entry."""
        for name in self.files:
            try:
                if sprite_id in self.lookup.table(os.path.join(self.folder, name)):
                    return name
            except (OSError, ValueError):
                continue
        return None

    def parts(self, look_id: int, pick: dict[int, int] | None = None) -> list[int]:
        """Sprite entries of a look, bottom first: the base, then one variant of every layer that has any."""
        e = self.by_id[look_id]
        out = [e["base"]] if e["base"] >= 0 else []
        for n, cells in enumerate(e["layers"]):
            if cells:
                i = (pick or {}).get(n, 0)
                if i >= 0:                                # -1 = leave this layer out
                    out.append(cells[min(i, len(cells) - 1)][1])
        return out

    def order(self, look_id: int) -> tuple[list[int], bool]:
        e = self.by_id[look_id]
        if e["anim"] in self.anims:
            return animation(self.anims[e["anim"]].data())
        return [], False

    def frames(self, look_id: int, pick: dict[int, int] | None = None) -> list[tuple[int, int, int, int, bytes]]:
        """Every frame of the look with all layers drawn in: [(w, h, x, y, RGBA)]."""
        stacks = [zlibnos.frames(d) for d in (self.entry(k) for k in self.parts(look_id, pick)) if d]
        out = []
        for i in range(max((len(s) for s in stacks), default=0)):
            done = zlibnos.layer([s[i] for s in stacks if i < len(s)])
            out.append(done or (0, 0, 0, 0, b""))
        return out


# ---------------------------------------------------------------- what a look number means
CLASSES = {0: "Adventurer", 1: "Swordsman", 2: "Archer", 3: "Mage", 4: "Martial artist"}
# layer of a player look for every equipment slot of Item.dat (the look of the item picks the variant)
SLOT_LAYER = {"1": 0, "13": 0, "2": 2, "14": 2, "9": 3, "5": 4, "0": 5}


def split_id(look_id: int, player: bool = True) -> dict:
    """Parts of a look number.

    Players:  bits 0-7 direction, 8-15 pose, 16-22 class, 23 second gender, 24+ morph (specialist card, mount ...).
    Monsters: bits 0-7 direction, 8-15 pose, 16+ skin (the first number of SETTING in monster.dat)."""
    out = {"dir": look_id & 255, "pose": (look_id >> 8) & 255, "model": look_id >> 16}
    if player:
        out.update({"class": (look_id >> 16) & 127, "gender": (look_id >> 23) & 1, "morph": look_id >> 24})
    return out


def model_label(model: int, player: bool = True) -> str:
    if not player:
        return f"skin {model}"
    cls, gender, morph = model & 127, (model >> 7) & 1, model >> 8
    if morph:
        return f"morph {morph}" + (f" · {CLASSES[cls]}" if cls in CLASSES and cls else "") + (" · 2" if gender else "")
    return CLASSES.get(cls, f"class {cls}") + (" · 2" if gender else " · 1")


def write_animation(order: list[int], loop: bool, old: bytes = b"") -> bytes:
    """Entry data of NSmcData / NSpcData for a play order; other flag bits of the old entry are kept."""
    if not order or len(order) > 255 or max(order) > 255:
        raise ValueError("an animation needs 1 to 255 steps with frame numbers up to 255")
    flags = (old[1] if len(old) > 1 else 0) & 0x7F | (0x80 if loop else 0)
    body = bytearray()
    for i, f in enumerate(order):
        second = old[3 + 2 * i] if len(old) > 3 + 2 * i else 0
        body += bytes((f, second))
    return bytes((len(order), flags)) + bytes(body) + old[2 + 2 * old[0]:] if old else bytes((len(order), flags)) + bytes(body)
