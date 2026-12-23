"""A tiny game folder made from nothing (no file, text or picture of the real game), for tests that anyone may run.

    python -m tests.fakegame FOLDER        writes FOLDER/NostaleData and FOLDER/RGWorld
"""
from __future__ import annotations

import os
import random
import struct
import sys
import zlib

from nostale_tools import maps, nos, sprites, world, zlibnos  # noqa: F401

ITEMS = [  # number, price, name, pocket, category, slot, class mask, DATA
    (1, 70, "Test Stick", 0, 0, 0, 1, [1, 20, 28, 20, 4, 70]), (2, 400, "Test Sword", 0, 0, 0, 2, [10, 60, 80, 40, 5, 80]),
    (3, 900, "Test Sword Two", 0, 0, 0, 2, [20, 110, 150, 80, 5, 80]), (4, 1900, "Test Sword Three", 0, 0, 0, 2,
                                                                      [40, 230, 300, 170, 5, 80]),
    (5, 800, "Test Coat", 0, 1, 1, 2, [10, 20, 18, 15, 12]), (6, 50, "Test Hat (7 Days)", 0, 2, 14, 0,
                                                          [1] + [0] * 10 + [168]),
    (7, 20, "Test Potion", 1, 5, 0, 0, [300, 0, 100]), (8, 0, "Test Box", 0, 5, 0, 0, [0]),
    (9, 5, "Test Tail", 1, 0, 0, 0, [0])]
MONSTERS = [(1, 1, "Test Fox"), (2, 3, "Test Wolf"), (3, 5, "Test Bear"), (4, 5, "Test Boar"), (10, 10, "Test Trainer")]


def _dat(records) -> bytes:
    return ("#====\r" + "#====\r".join("".join(f"\t{line}\r" if line and not line.startswith("zts") else f"{line}\r"
                                           for line in r) for r in records) + "#====\r~\r").encode("latin-1")


def _tab(*x) -> str:
    return "\t".join(str(v) for v in x)


def icon(seed: int) -> bytes:
    r = random.Random(seed)
    px = b"".join(struct.pack("<H", 0xF000 | r.randrange(0x1000)) for _ in range(32 * 32))
    return b"\0" + struct.pack("<HH", 32, 32) + bytes(8) + px


def scene(seed: int) -> bytes:
    r = random.Random(seed)
    head = bytearray(133)
    struct.pack_into("<6f", head, 0x1F, 0, 0, 0, 40, 10, 40)
    head[0x5F:0x63], head[0x63:0x67] = bytes([102, 102, 102, 255]), bytes([255, 255, 255, 255])
    head[0x77], head[0x78] = 150, 200
    out = bytes(head) + struct.pack("<H", 2) + struct.pack("<2i", 100, 101) + struct.pack("<H", 1)
    objs = b""
    for i in range(30):
        x, z = r.uniform(2, 38), r.uniform(2, 38)
        objs += bytes([1]) + maps.GEOM.pack(i % 2, bytes([255] * 4), x - .5, 0, z - .5, x + .5, 2, z + .5, x, 1, z, 1.2,
                                            x, 0, z, 0, 0, 0, 32767) + struct.pack("<H", 0)
    return out + bytes([0]) + maps.GROUP.pack(20, 0, 20, 30) + struct.pack("<H", 30) + objs


def cells(w: int = 80, h: int = 80) -> bytes:
    return struct.pack("<hh", w, h) + bytes(1 if x in (0, w - 1) or y in (0, h - 1) else 0 for y in range(h) for x in range(w))


def _z(path: str, head: bytes, files: dict[int, bytes]) -> None:
    es = []
    for i, data in files.items():
        e = zlibnos.ZEntry.__new__(zlibnos.ZEntry)
        e.id, e.date, e.compressed = i, 0x20260101, True
        zlibnos.set_data(e, data)
        es.append(e)
    zlibnos.write_archive(path, head.ljust(zlibnos.HEADER_SIZE, b"\0"), es)


def figure(r: int, g: int, b: int, n: int = 3) -> bytes:
    """A sprite entry: n frames of a small coloured blob that hops."""
    fr = []
    for k in range(n):
        w, h = 12, 16
        px = b"".join(bytes((r, g, b, 255)) if (x - 6) ** 2 * 2 + (y - 8) ** 2 < 60 else bytes(4) for y in range(h) for x in range(w))
        fr.append((w, h, 6, 16 + k % 2, px))
    return zlibnos.encode_frames(fr)


def sprites_of(data: str) -> None:
    """Looks of the monsters (skins 1 - 10) and of an adventurer with two hats."""
    from nostale_tools import looktools
    head = b"CCINF V1.20" + bytes(18)
    mon = [{"id": s << 16 | pose << 8 | d, "base": s, "remap": -1, "anim": 0, "layers": [[] for _ in range(7)]}
           for s in range(1, 11) for pose in (1, 2) for d in range(3)]
    hats = [[], [], [(0, 21), (1, 22)], [], [], [], []]
    man = [{"id": 1 << 8 | d, "base": 20, "remap": 0 if d == 0 else -1, "anim": 0, "layers": hats} for d in range(3)]
    # the first look draws its hat (part 3) below the body (part 0) in the second of its frames
    _z(os.path.join(data, "NSpmData.NOS"), b"NT Data 15", {0: bytes((3,)) + bytes(range(8)) + bytes((3, 0, 1, 2, 4, 5, 6, 7)) + bytes(range(8))})
    for idx, anim, pics, looks, kinds, colours in (("NSmnData", "NSmcData", "NSmpData00", mon, (16, 17), range(1, 11)),
                                                   ("NSpnData", "NSpcData", "NSppData00", man, (13, 14), range(20, 23))):
        with open(os.path.join(data, idx + ".NOS"), "wb") as f:
            f.write(looktools.write_index(head, looks))
        _z(os.path.join(data, anim + ".NOS"), b"NT Data %d" % kinds[0], {0: bytes((3, 0x80, 0, 0, 1, 0, 2, 0))})
        _z(os.path.join(data, pics + ".NOS"), b"NT Data %d" % kinds[1],
           {c: figure(c * 23 % 256, c * 57 % 256, 200) for c in colours})


def beep(hz: int = 440, ms: int = 120, rate: int = 8000) -> bytes:
    import math
    n = rate * ms // 1000
    body = struct.pack(f"<{n}h", *(int(9000 * math.sin(2 * math.pi * hz * i / rate)) for i in range(n)))
    return (b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16)
            + b"data" + struct.pack("<I", len(body)) + body)


def sounds_of(data: str) -> None:
    """snd.pck with four beeps and sndinfo.lst that says who plays them."""
    from nostale_tools import soundmap
    os.makedirs(os.path.join(data, "wave"), exist_ok=True)
    waves = [(n, beep(200 + 100 * n)) for n in range(1, 5)]
    out, at = bytearray(b"\x0fDelDX Pack File".ljust(20, b"\0") + struct.pack("<II", 10, len(waves))), 28 + 76 * len(waves)
    for n, w in waves:
        name = f"beep.{n}.wav".encode()
        out += (bytes([len(name)]) + name).ljust(68, b"\0") + struct.pack("<II", at, len(w))
        at += len(w)
    with open(os.path.join(data, "wave", "snd.pck"), "wb") as f:
        f.write(bytes(out) + b"".join(w for _, w in waves))
    m = soundmap.SoundMap(struct.pack("<I", 0))
    for key, s in (((0, 1, 0), 1), ((0, 1, 2), 2), ((2, 1, 1), 3), ((3, 1, 0), 30001), ((4, 1, 12), 4)):
        m.set(key, s, f"beep.{s}.wav")
    with open(os.path.join(data, "wave", "sndinfo.lst"), "wb") as f:
        f.write(m.to_bytes())


def make(folder: str) -> str:
    data = os.path.join(folder, "NostaleData")
    os.makedirs(data, exist_ok=True)
    texts: dict[str, list[str]] = {}

    def text(table: str, value: str) -> str:
        rows = texts.setdefault(table, [])
        rows.append(value)
        return f"zts{len(rows)}e"
    items = []
    for v, price, name, pocket, cat, slot, mask, d in ITEMS:
        items.append([_tab("VNUM", v, price), _tab("NAME", text("Item", name)), _tab("INDEX", pocket, cat, 0, slot, v, 0),
                      _tab("TYPE", 0, mask), _tab("FLAG", *[0] * 25), _tab("DATA", *(d + [0] * (20 - len(d)))),
                      _tab("BUFF", *[-1, 0, 0, 0, 0] * 5), _tab("LINEDESC", 1), text("Item", f"About {name}.[n]Made for tests."),
                      "END"])
    mons = []
    for v, lv, name in MONSTERS:
        mons.append([_tab("VNUM", v), _tab("NAME", text("monster", name)), _tab("LEVEL", lv), _tab("RACE", 0, 1, 0),
                     _tab("ATTRIB", 0, 0, 0, 0, 0, 0), _tab("HP/MP", 0, 0), _tab("EXP", 0, 0), _tab("PREATT", 0, 0, 8, 5, 40),
                     _tab("SETTING", v, 0, -1, 0, 0, 0), _tab("ETC", *[0] * 8), _tab("PETINFO", 0, 0, 0, 0, 3),
                     _tab("EFF", 200, 0, 0), _tab("ZSKILL", 0, 1, 3, 2, 12, 0, 0), _tab("WINFO", 0, 0, 0),
                     _tab("WEAPON", lv, 1, 0, 0, 0, 0, 0), _tab("AINFO", 0, 0), _tab("ARMOR", lv, 0, 0, 0, 0),
                     _tab("SKILL", *([1, 50, 0] + [0] * 12)), _tab("PARTNER", *[0] * 20), _tab("BASIC", *[0] * 50),
                     _tab("CARD", *[0] * 20), _tab("MODE", *[0] * 32), _tab("ITEM", 9, 20000, 1, *[-1, 0, 0] * 19)])
    skills = [[_tab("VNUM", v), _tab("NAME", text("Skill", f"Test Hit {v}")), _tab("TYPE", 0, v, 0, 0, 0, 0),
               _tab("COST", *[0] * 20), _tab("LEVEL", v, *[0] * 19), _tab("EFFECT", *[0] * 20), _tab("TARGET", *[0] * 5),
               _tab("DATA", *[0] * 20)] + [_tab("BASIC", n, 3, 0, 40, 0, 0) for n in range(5)]
              + [_tab("FCOMBO", *[0] * 20), _tab("CELL", 0, 0), _tab("Z_DESC", 1), text("Skill", "Hits."), "END"]
              for v in (1, 2, 3)]
    cards = [[_tab("VNUM", v), _tab("NAME", text("Card", f"Test Buff {v}")), _tab("GROUP", 0, 1), _tab("STYLE", 0, 0),
              _tab("EFFECT", 0, 0), _tab("TIME", 600, 0), _tab("1ST", *[0] * 18), _tab("2ST", *[0] * 12), _tab("LAST", 0, 0),
              _tab("DESC", text("Card", "Feels good.")), "END"] for v in (1, 2)]
    title = text("quest", "Test Line")
    quests = "".join(f"#=======\t \rBEGIN\rVNUM\t{v}\t{t}\t0\t-1\t-1\t-1\rLEVEL\t{lv}\t99\rTITLE\t{title}\rDESC\t"
                     f"{text('quest', what)}\rTALK\t1\t-1\t-1\t-1\rTARGET\t-1\t-1\t-1\rDATA\t{d}\rPRIZE\t1\t2\t-1\t-1\r"
                     f"LINK\t{link}\rEND\r\r" for v, t, lv, what, d, link in (
                         (1, 1, 1, "Hunt foxes!", "1\t5\t5\t-1", 2), (2, 4, 3, "Bring tails!", "9\t10\t3\t3", 3),
                         (3, 12, 5, "Talk to the trainer!", "10\t-1\t-1\t-1", -1),
                         (4, 17, 7, "Collect tails!", "1\t9\t2\t1000", -1), (5, 19, 9, "Go there!", "2\t10\t10\t-1", -1)))
    prizes = "#=======\t1\rBEGIN\rVNUM\t1\t1\rDATA\t100\t-1\t-1\t-1\t-1\rEND\r\r#=======\t2\rBEGIN\rVNUM\t2\t7\rDATA\t7\t-1\t-1\t-1\t3\rEND\r\r"
    t = lambda s: text("npctalk", s)  # noqa: E731
    talk = (f"# talk\r% 1\rt {t('Trainer')}\rs 0\rc {t('Hello!')}\rc <end>\rb {t('More')}  . n_talk 1 0\r"
            f"b {t('Bye')}  . n_talk 100 0\rs 1\rc {t('That is all.')}\rc <end>\r% 2\rt {t('Shop')}\rs 0\rc <list>\rc <end>\r"
            f"b {t('Buy')}  . shopping 1 0\r~\r")
    mall = f"VNUM\t1\t100\t0\t0\t0\t1\t1\rITEM\t0\t0\t7\t7\t1\t1\rID\t0\rTITLE1\t{text('nosmall', 'Potions')}\rCOST\t10\t0\rEND\r"
    team = f"#=======\t \rVNUM\t1\t1\rTITLE\t{text('team', 'Test Team')}\rDESC\t{text('team', 'Four friends.')}\rTARGET\t1\t2\t3\t4\rBUFF\t0\t1\t0\t1\rEND\r"
    fish = "#=======\rVNUM\t1\rLEVEL\t1\t99\rMAPT\t100\t1\t1\t1\rMAP\t0\t1\t100\rITEMT\t1\rITEM\t0\t9\t10000\rBASICT\t0\rEND\r"
    mapid = f"# maps\r\r1 1 1 0 {text('MapIDData', 'Test Town')}\r2 2 1 1 {text('MapIDData', 'Test Meadow')}\rDATA 0\r\r"
    point = f"# points\r\rS 1\rD 0 100 100 {text('MapPointData', 'Town')}\rD 1 200 100 {text('MapPointData', 'Meadow')}\rE\r"
    act = "# Act Data\rData 1 1 1 1\r"
    texts["act_desc"] = ["Act one"]
    tut = "# tutorial\r\rscript 1\r\ttalk 1\rend\r"
    bc = [[_tab("VNUM", v), _tab("ICON", -1), _tab("NAME", text("BCard", name)), _tab("DESC", *[code] * 5)] +
          [_tab(f"{key}{n}{tail}", text("BCard", s)) for n in range(1, 6) for key, tail, s in (
              ("SUBJ", "", name), ("LIST", "-1", plus), ("LIST", "-2", minus))] + ["END"]
          for v, name, code, plus, minus in ((3, "Attack", 1, "Attack is up by %s.", "Attack is down by %s."),
                                             (25, "Buffs", 4, "Has a %s%% chance of [%s].", "%s%% to lose %s."))]
    files = {"BCard.dat": _dat(bc), "act_desc.dat": act.encode(), "Card.dat": _dat(cards), "Item.dat": _dat(items), "monster.dat": _dat(mons),
             "npctalk.dat": talk.encode(), "Skill.dat": _dat(skills), "quest.dat": quests.encode(),
             "qstprize.dat": prizes.encode(), "tutorial.dat": tut.encode(), "MapIDData.dat": mapid.encode(),
             "MapPointData.dat": point.encode(), "qstnpc.dat": b"#x\r1 1 1 0 5\r2 0 1 1 9 1\r~\r", "shoptype.dat": b"#x\r1 14\r2 1 2 3\r~\r", "uk_nosmall.dat": mall.encode(), "pl_nosmall.dat": mall.encode(),
             "team.dat": team.encode(), "fish.dat": fish.encode()}
    nos.write_archive(os.path.join(data, "NSgtdData.NOS"),
                      [nos.Entry(i, n, True, nos.encode(True, b)) for i, (n, b) in enumerate(files.items())])
    for lc, enc in (("uk", "cp1252"), ("pl", "cp1250")):
        nos.write_archive(os.path.join(data, f"NSlangData_{lc.upper()}.NOS"), [
            nos.Entry(i, f"_code_{lc}_{table}.txt", True, nos.encode(True, "".join(
                f"zts{k}e\t{v}\r" for k, v in enumerate(rows, 1)).encode(enc)))
            for i, (table, rows) in enumerate(sorted(texts.items()))])
    _z(os.path.join(data, "NSipData.NOS"), b"NT Data 24", {v: icon(v) for v in range(1, 12)})
    from nostale_tools import animfile
    for no, a in ((20, animfile.colors([(255, 255, 255, 255), (255, 90, 0, 90)], 1.5)), (21, animfile.slide(0, -1, 5)), (22, animfile.pictures([1, 2], 1))):
        _z(os.path.join(data, animfile.FILES[a.kind]), f"NT Data {no}".encode(), {0: animfile.write(a)})
    _z(os.path.join(data, "NStuData.NOS"), b"NT Data 02", {1: scene(1), 2: scene(2)})
    for m in (1, 2):                    # minimap, light on the ground, light on people
        _z(os.path.join(data, f"NStpData{m:02X}.NOS"), b"NT Data 07",
           {base + m: zlibnos.texture(16, 16, bytes((60 * m, 90, 40, 255)) * 256, 1, 3)
            for base in (0x5551D000, 0x7FD00000, 0x7FD20000)})
    _z(os.path.join(data, "NStcData.NOS"), b"NT Data 05", {1: cells(), 2: cells()})
    sprites_of(data)
    sounds_of(data)
    w = world.load("")
    w["monsters"] = [world.monster(1, 10 + i, 12, 1 + i % 3) for i in range(9)] + [world.monster(2, 20, 20, 1)]
    w["npcs"] = [world.npc(1, 30, 30, 10, dialog=1)]
    world.set_shop(w["npcs"][0], [1, 7])
    w["portals"] = [world.portal(1, 70, 40, 2, 5, 40), world.portal(2, 4, 40, 1, 69, 40)]
    w["recipes"] = [world.recipe(2, 1, [(9, 3)], 0)]
    world.save(os.path.join(folder, "RGWorld", world.FILE), w)
    return data


if __name__ == "__main__":
    print(make(sys.argv[1]))
