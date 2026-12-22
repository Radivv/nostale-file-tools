import os
import random
import struct
import tempfile
import unittest

import zlib

from nostale_tools import (backup, bulk, calc, checks, effects, extras, modpack, plugins, scripts, site, translate, mappoints, refs, transfer, client, compare, datedit, history, i18n, npctalk, sprites, world, gamedata, gameedit, maps, modpack, names, nos, splash,
                           zlibnos)

CODES = {ch: i for i, ch in enumerate(nos.NIBBLE_TABLE) if i not in (0, 15)}


def encode_dat(text: bytes) -> bytes:
    """Test helper: pack text the way the client does (digits packed, the rest XOR 0x33)."""
    out, i = bytearray(), 0
    while i < len(text):
        if text[i] == 0x0D:
            out.append(0xFF); i += 1; continue
        j = i
        while j < len(text) and text[j] in CODES and j - i < 0x7E:
            j += 1
        if j - i >= 2:
            chunk = text[i:j]
            out.append(0x80 | len(chunk))
            for k in range(0, len(chunk), 2):
                hi = CODES[chunk[k]] << 4
                lo = CODES[chunk[k + 1]] if k + 1 < len(chunk) else 0
                out.append(hi | lo)
            i = j
        else:
            j = i
            while j < len(text) and j - i < 0x7E and text[j] != 0x0D and not (
                    j + 1 < len(text) and text[j] in CODES and text[j + 1] in CODES):
                j += 1
            j = max(j, i + 1)
            out.append(j - i)
            out.extend(b ^ 0x33 for b in text[i:j])
            i = j
    return bytes(out)


def encode_lst(lines):
    out = bytearray(struct.pack("<i", len(lines)))
    for line in lines:
        out += struct.pack("<i", len(line)) + bytes(b ^ 1 for b in line)
    return bytes(out)


def make_archive(path, files):
    out = bytearray(struct.pack("<i", len(files)))
    for n, (name, is_dat, data) in enumerate(files):
        raw = name.encode("latin-1")
        out += struct.pack("<ii", n, len(raw)) + raw + struct.pack("<ii", int(is_dat), len(data)) + data
    open(path, "wb").write(bytes(out))


class NosTest(unittest.TestCase):
    def test_dat_round_trip(self):
        text = b"VNUM\t1\t500\r\nNAME\tzts1e\r\nINDEX\t0 1 2 16\r\n-1.5 #END\r\n"
        self.assertEqual(nos.decode_dat(encode_dat(text)), text)

    def test_lst(self):
        self.assertEqual(nos.decode_lst(encode_lst([b"a b", b"c"])), b"a b\nc")

    def test_unpack(self):
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "x.NOS")
            make_archive(arc, [("Item.dat", True, encode_dat(b"VNUM\t1\t10\r\n")),
                               ("../evil.lst", False, encode_lst([b"x"]))])
            self.assertEqual([e.name for e in nos.read_archive(arc)], ["Item.dat", "../evil.lst"])
            files = nos.unpack(arc, os.path.join(d, "out"))
            self.assertEqual(files, ["Item.dat", "evil.lst"])          # no path escape
            self.assertFalse(os.path.exists(os.path.join(d, "evil.lst")))


class NamesTest(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            gtd, lang, out = (os.path.join(d, x) for x in ("gtd", "lang", "out"))
            os.makedirs(gtd); os.makedirs(lang)
            w = lambda p, s: open(p, "wb").write(s.encode("cp1252"))
            w(os.path.join(gtd, "Item.dat"), "VNUM\t1\t500\nNAME\tzts1e\nINDEX\t0\t0\t0\t16\n#END\n")
            w(os.path.join(gtd, "monster.dat"), "VNUM\t1\nNAME\tzts1m\nLEVEL\t3\nITEM\t1\t5000\t1\t-1\t0\t0\n")
            w(os.path.join(gtd, "quest.dat"), "VNUM\t2\nTITLE\tzts1q\n")
            w(os.path.join(gtd, "Skill.dat"), "VNUM\t200\nNAME\tzts1s\nTYPE\t0\t7\n")
            w(os.path.join(gtd, "Card.dat"), "VNUM\t9\nNAME\tzts1c\n")
            w(os.path.join(gtd, "MapIDData.dat"), "1 1 0 0 zts1p\n")
            for table, key, value in [("Item", "zts1e", "Wings"), ("monster", "zts1m", "Fox"),
                                      ("quest", "zts1q", "First quest"), ("Skill", "zts1s", "Slash"),
                                      ("Card", "zts1c", "Burn"), ("MapIDData", "zts1p", "NosVille")]:
                w(os.path.join(lang, f"_code_uk_{table}.txt"), f"{key}\t{value}\n")
            result = names.build(gtd, lang, out, "uk")
            self.assertEqual(result["items.txt"], 1)
            self.assertEqual(result["looks.txt"], 1)
            read = lambda n: open(os.path.join(out, n), encoding="utf-8").read().splitlines()[1:]
            self.assertEqual(read("items.txt"), ["1\t500\tWings"])
            self.assertEqual(read("looks.txt"), ["16\t1\tWings"])
            self.assertEqual(read("monster_info.txt"), ["1\t3\t1:5000:1"])
            self.assertEqual(read("skills.txt"), ["200\t7\tSlash"])
            self.assertEqual(read("maps.txt"), ["1\t1\tNosVille"])


def make_zlib_archive(path, header, files):
    """files: list of (id, data, compressed)"""
    head = header.ljust(16, b"\0")
    table, body = bytearray(), bytearray()
    first = 16 + 4 + 1 + 8 * len(files)
    for fid, data, comp in files:
        stored = zlib.compress(data) if comp else data
        table += struct.pack("<ii", fid, first + len(body))
        body += struct.pack("<iii", 0, len(data), len(stored)) + bytes([int(comp)]) + stored
    open(path, "wb").write(head + struct.pack("<i", len(files)) + b"\0" + bytes(table) + bytes(body))


class ZlibTest(unittest.TestCase):
    def test_icon_archive(self):
        # NSipData icon 2 x 1: pixel 1 opaque red, pixel 2 transparent
        icon = b"\0" + struct.pack("<HH", 2, 1) + b"\0" * 8 + bytes([0x00, 0xFF, 0x00, 0x00])
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "NSipData.NOS")
            make_zlib_archive(arc, b"NT Data 24", [(7, icon, True), (8, b"raw", False)])
            self.assertTrue(zlibnos.is_zlib_archive(arc))
            kind, entries = zlibnos.read_archive(arc)
            self.assertEqual(kind, 24)
            self.assertEqual([e.id for e in entries], [7, 8])
            w, h, rgba = zlibnos.image(kind, entries[0].data())
            self.assertEqual((w, h), (2, 1))
            self.assertEqual(rgba, bytes([255, 0, 0, 255, 0, 0, 0, 0]))
            self.assertEqual(entries[1].data(), b"raw")
            self.assertTrue(zlibnos.png(w, h, rgba).startswith(b"\x89PNG"))

    def test_texture_formats(self):
        # NStpData, format 2 (BGRA 8888), 1 x 2 px, non-square on purpose
        tex = struct.pack("<HH", 1, 2) + bytes([2, 0, 0, 0]) + bytes([1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(zlibnos.image(7, tex), (1, 2, bytes([3, 2, 1, 4, 7, 6, 5, 8])))
        # format 1 (ARGB 1555): 0x8000 | red 31
        tex = struct.pack("<HH", 1, 1) + bytes([1, 0, 0, 0]) + struct.pack("<H", 0x8000 | 31 << 10)
        self.assertEqual(zlibnos.image(7, tex), (1, 1, bytes([248, 0, 0, 255])))
        self.assertIsNone(zlibnos.image(16, b"anything"))

    def test_text_archive_is_not_zlib(self):
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "x.NOS")
            make_archive(arc, [("a.lst", False, encode_lst([b"x"]))])
            self.assertFalse(zlibnos.is_zlib_archive(arc))


class SplashTest(unittest.TestCase):
    def test_find_and_bmp(self):
        # 1 x 1 BMP, 24 bit, blue pixel
        px = bytes([255, 0, 0, 0])
        bmp = (b"BM" + struct.pack("<IHHI", 54 + len(px), 0, 0, 54) +
               struct.pack("<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, len(px), 0, 0, 0, 0) + px)
        blob = b"junk" + b"Picture.Data" + b"\x0a" + b"\0\0\0\0" + bytes([7]) + b"TBitmap" + \
            struct.pack("<I", len(bmp)) + bmp + b"tail"
        found = splash.find(blob)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1], ".bmp")
        self.assertEqual(splash.bmp_rgba(found[0][2]), (1, 1, bytes([0, 0, 255, 255])))


class EditTest(unittest.TestCase):
    def test_dat_encode_round_trip(self):
        random.seed(3)
        alphabet = b"VNUM 0123456789-.\t\r\nabcXYZ\xe9\xb9"
        for _ in range(300):
            text = bytes(random.choice(alphabet) for _ in range(random.randrange(0, 400)))
            self.assertEqual(nos.decode_dat(nos.encode_dat(text)), text)

    def test_lst_encode_round_trip(self):
        self.assertEqual(nos.decode_lst(nos.encode_lst(b"one\ntwo 2\n")), b"one\ntwo 2\n")

    def test_text_archive_rewrite_is_identical(self):
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "x.NOS")
            make_archive(arc, [("a.dat", True, encode_dat(b"VNUM\t1\r\n")), ("b.lst", False, encode_lst([b"x"]))])
            with open(arc, "ab") as f:
                f.write(b"FOOTER123456")
            entries = list(nos.read_archive(arc))
            self.assertEqual(nos.trailer(arc), b"FOOTER123456")
            out = os.path.join(d, "y.NOS")
            nos.write_archive(out, entries, nos.trailer(arc))
            self.assertEqual(open(out, "rb").read(), open(arc, "rb").read())
            entries[0].data = nos.encode_dat(b"VNUM\t2\r\n")
            nos.write_archive(out, entries, nos.trailer(arc))
            self.assertEqual(nos.decode(list(nos.read_archive(out))[0]), b"VNUM\t2\r\n")

    def test_zlib_rewrite_and_image_replace(self):
        icon = b"\0" + struct.pack("<HH", 2, 1) + b"\0" * 8 + bytes([0x00, 0xFF, 0x00, 0x00])
        with tempfile.TemporaryDirectory() as d:
            arc = os.path.join(d, "NSipData.NOS")
            make_zlib_archive(arc, b"NT Data 24", [(7, icon, True), (8, b"raw", False)])
            kind, entries = zlibnos.read_archive(arc)
            out = os.path.join(d, "out.NOS")
            zlibnos.write_archive(out, zlibnos.header_of(arc), entries)
            self.assertEqual(open(out, "rb").read(), open(arc, "rb").read())
            new = bytes([0, 255, 0, 255, 0, 0, 255, 255])            # green, blue
            zlibnos.set_data(entries[0], zlibnos.encode_image(kind, entries[0].data(), 2, 1, new))
            zlibnos.write_archive(out, zlibnos.header_of(arc), entries)
            kind2, again = zlibnos.read_archive(out)
            self.assertEqual(zlibnos.image(kind2, again[0].data()), (2, 1, new))
            self.assertEqual(again[1].data(), b"raw")

    def test_png_reader_all_filters(self):
        w, h = 3, 5
        rgba = bytes(random.Random(1).randrange(256) for _ in range(w * h * 4))
        stride, rows, prev = w * 4, [], bytes(w * 4)
        for y in range(h):
            line, ft = rgba[y * stride:(y + 1) * stride], y % 5
            enc = bytearray()
            for i, v in enumerate(line):
                a = line[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                if ft == 0:
                    p = 0
                elif ft == 1:
                    p = a
                elif ft == 2:
                    p = b
                elif ft == 3:
                    p = (a + b) >> 1
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else b if pb <= pc else c
                enc.append((v - p) & 255)
            rows.append(bytes([ft]) + bytes(enc))
            prev = line
        def chunk(t, dd):
            return struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t + dd))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))
        self.assertEqual(zlibnos.read_png(png), (w, h, rgba))
        self.assertEqual(zlibnos.read_png(zlibnos.png(w, h, rgba)), (w, h, rgba))

    def test_splash_replace_same_size(self):
        px = bytes([255, 0, 0, 0])
        bmp = (b"BM" + struct.pack("<IHHI", 54 + len(px), 0, 0, 54) +
               struct.pack("<IiiHHIIiiII", 40, 1, 1, 1, 24, 0, len(px), 0, 0, 0, 0) + px)
        blob = b"junk" + b"Picture.Data" + b"\x0a" + b"\0\0\0\0" + bytes([7]) + b"TBitmap" + \
            struct.pack("<I", len(bmp)) + bmp + b"tail"
        new = splash.replace(blob, 0, zlibnos.png(1, 1, bytes([10, 20, 30, 255])))
        self.assertEqual(len(new), len(blob))
        self.assertEqual(splash.bmp_rgba(splash.find(new)[0][2]), (1, 1, bytes([10, 20, 30, 255])))
        with self.assertRaises(ValueError):
            splash.replace(blob, 0, zlibnos.png(2, 1, bytes(8)))


def make_scene():
    """Tiny map scene: one group with one static object, plus one animated root object."""
    header = bytearray(133)
    struct.pack_into("<6f", header, 0x1F, -1, -1, -1, 1, 1, 1)
    header[0x5F:0x63] = bytes([10, 20, 30, 255])
    struct.pack_into("<I", header, 0x67, 0x00B3B3B3)
    header[0x77], header[0x78] = 150, 200
    body = bytearray(header) + struct.pack("<H", 2) + struct.pack("<2i", 369, 2775)
    geom = maps.GEOM.pack(0, bytes([255, 255, 255, 255]), -0.5, 0, -0.5, 0.5, 1, 0.5, 0, 0.5, 0, 0.8,
                          0, 0, 0, 0, 0, 0, 32767)
    body += struct.pack("<H", 2)
    body += bytes([0]) + maps.GROUP.pack(0, 0, 0, 1) + struct.pack("<H", 1)
    body += bytes([1]) + geom + struct.pack("<H", 0)
    body += bytes([2]) + geom + maps.EXTRA2.pack(1.0, 0) + struct.pack("<H", 0)
    return bytes(body)


class MapTest(unittest.TestCase):
    def test_round_trip_and_edits(self):
        data = make_scene()
        sc = maps.Scene(data)
        self.assertEqual(sc.to_bytes(), data)
        sc.changed = True
        self.assertEqual(sc.to_bytes(), data)                     # re-encoding gives the same bytes
        self.assertEqual(sc.ambient, (30, 20, 10))
        self.assertEqual(sc.fog, (150, 200))
        objs = sc.objects()
        self.assertEqual([o[0].kind for o in objs], [1, 2])
        n, sib, chain = objs[0]
        sc.move(n, chain, 5, 0, 0)
        self.assertEqual(n.pos[0], 5)
        self.assertGreaterEqual(chain[0].sphere[3], 5)            # group sphere grew
        self.assertGreaterEqual(sc.whole_bounds[3], 5.5)          # the box of the map grew
        self.assertEqual(sc.scene_bounds[3], 1.0)                 # the box the light lies on did not
        sc.rotate_y(n, chain, 90)
        self.assertNotEqual(n.quat, [0, 0, 0, 32767])
        m = sc.duplicate(n, sib, chain)
        sc.set_scale(objs[1][0], objs[1][2], 2.0)
        sc.fog_color = (1, 2, 3)
        again = maps.Scene(sc.to_bytes())
        self.assertEqual(len(again.objects()), 3)
        self.assertEqual(again.fog_color, (1, 2, 3))
        self.assertEqual(again.objects()[2][0].scale, 2.0)
        sc.delete(m, sib)
        self.assertEqual(len(maps.Scene(sc.to_bytes()).objects()), 2)

    def test_cells_paint(self):
        raw = struct.pack("<hh", 4, 3) + bytes([0, 1, 0x0B, 0] * 3)
        c = maps.Cells(raw)
        self.assertEqual(c.to_bytes(), raw)
        c.paint(0, 0, 0, "block")
        self.assertEqual(c.cells[0], 1)
        c.paint(2, 0, 0, "walk")
        self.assertEqual(c.cells[2], 0x0A)                         # other bits kept
        c.paint(3, 2, 0, "safe")
        self.assertEqual(c.cells[11], 0x08)
        self.assertEqual(len(c.rgba()), 4 * 3 * 4)


class GameDataTest(unittest.TestCase):
    def test_item_and_monster(self):
        with tempfile.TemporaryDirectory() as d:
            gtd, lang = os.path.join(d, "g"), os.path.join(d, "l")
            os.makedirs(gtd); os.makedirs(lang)
            w = lambda p, s: open(p, "wb").write(s.encode("cp1252"))
            w(os.path.join(gtd, "Item.dat"), "VNUM\t1\t70\nNAME\tzts3e\nINDEX\t0\t0\t0\t0\t1\t0\nTYPE\t0\t1\n"
              "FLAG\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\n"
              "DATA\t1\t20\t28\t20\t4\t70\t0\t0\t0\t0\t0\t0\nLINEDESC\t1\nzts4e\nEND\n")
            w(os.path.join(gtd, "monster.dat"), "VNUM\t1\nNAME\tzts2e\nLEVEL\t22\nRACE\t0\t1\t0\n"
              "ATTRIB\t0\t0\t11\t0\t0\t2\nHP/MP\t0\t0\nEXP\t0\t0\nPREATT\t0\t0\t8\t8\t600\n"
              "ZSKILL\t0\t1\t3\t2\t12\t0\t0\nWEAPON\t22\t1\t0\t0\t0\t11\t-20\nARMOR\t22\t0\t-25\t0\t0\n"
              "ITEM\t2000\t9000\t1\t69\t600\t1\t-1\t0\t0\n")
            w(os.path.join(lang, "_code_uk_Item.txt"), "zts3e\tWooden Stick\nzts4e\tFirst weapon.\n")
            w(os.path.join(lang, "_code_uk_monster.txt"), "zts2e\tFox\n")
            data = gamedata.build(gtd, lang, "uk")
            it = data["items"][0]
            self.assertEqual((it["name"], it["damage_min"], it["damage_max"], it["level"]), ("Wooden Stick", 20, 28, 1))
            self.assertEqual(it["description"], "First weapon.")
            self.assertEqual(it["slot"], "Main weapon")
            m = data["monsters"][0]
            self.assertEqual((m["name"], m["level"], m["hp"], m["xp"]), ("Fox", 22, 765, 1540))
            self.assertEqual([x["item"] for x in m["drops"]], [2000, 69])
            self.assertEqual(m["drops"][0]["chance_percent"], 9.0)


class ClientTest(unittest.TestCase):
    def test_gm_colour(self):
        exe = b"xx" + bytes.fromhex("00FFFFFF") + bytes.fromhex("FF6CBFFF") + b"yy"
        off = client.find(exe, "gm")
        self.assertEqual(client.get_color(exe, off), (0xBF, 0x6C, 0xFF))
        new = client.set_color(exe, off, (1, 2, 3))
        self.assertEqual(client.get_color(new, off), (1, 2, 3))
        self.assertEqual(len(new), len(exe))
        self.assertEqual(client.find(b"nothing", "gm"), -1)


class PathTest(unittest.TestCase):
    def test_find_path(self):
        grid = [0, 0, 0, 0,
                1, 1, 1, 0,
                0, 0, 0, 0]
        c = maps.Cells(struct.pack("<hh", 4, 3) + bytes(grid))
        path = maps.find_path(c, (0, 0), (0, 2))
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (0, 2))
        self.assertTrue(all(not c.cells[y * 4 + x] & 1 for x, y in path))
        self.assertEqual(maps.find_path(c, (0, 0), (0, 1)), [])


ITEM_DAT = ("\tVNUM\t1\t70\r\tNAME\tzts3e\r\tINDEX\t0\t0\t0\t0\t1\t0\r\tTYPE\t0\t1\r"
            "\tFLAG" + "\t0" * 25 + "\r\tDATA\t1\t20\t28\t20\t4\t70" + "\t0" * 14 + "\r\tLINEDESC\t1\rzts4e\r\tEND\r"
            "#====\r\tVNUM\t2\t400\r\tNAME\tzts5e\r\tINDEX\t0\t0\t0\t0\t2\t0\r\tTYPE\t0\t1\r\tFLAG" + "\t0" * 25 +
            "\r\tDATA\t4\t29\t43\t32\t4\t70" + "\t0" * 14 + "\r\tEND\r#====\r~\r").encode()
MON_DAT = ("#====\r\tVNUM\t1\r\tNAME\tzts2e\r\tLEVEL\t22\r\tRACE\t0\t1\t0\r\tATTRIB\t0\t0\t11\t0\t0\t2\r"
           "\tHP/MP\t0\t0\r\tEXP\t0\t0\r\tPREATT\t0\t0\t8\t8\t600\r\tZSKILL\t0\t1\t3\t2\t12\t0\t0\r"
           "\tWEAPON\t22\t1\t0\t0\t0\t11\t-20\r\tARMOR\t22\t0\t-25\t0\t0\r\tITEM\t2000\t9000\t1" + "\t-1\t0\t0" * 19 +
           "\r#====\r~\r").encode()


class EditorTest(unittest.TestCase):
    def test_datfile_keeps_bytes_and_edits(self):
        d = datedit.DatFile(ITEM_DAT)
        self.assertEqual(d.to_bytes(), ITEM_DAT)
        self.assertEqual(sorted(d.vnums()), [1, 2])
        f = gameedit.item_fields(d, 1)
        old = gameedit.read(d, 1, f)
        self.assertEqual((old["price"], old["damage_min"], old["tradable"]), (70, 20, True))
        gameedit.apply(d, 1, f, old, dict(old, damage_min=99, tradable=False))
        it = gamedata.item(d.record(1))
        self.assertEqual((it["damage_min"], it["tradable"], it["damage_max"]), (99, False, 28))
        self.assertEqual(d.block(2), datedit.DatFile(ITEM_DAT).block(2))        # other record untouched
        d.duplicate(1, 50, {"zts3e": "zts90e", "zts4e": "zts91e"})
        self.assertEqual(d.record(50)["NAME"], ["zts90e"])
        self.assertEqual(d.record(50)["_desc"], "zts91e")
        self.assertTrue(d.to_bytes().endswith(b"~\r"))
        with self.assertRaises(ValueError):
            d.duplicate(1, 2)

    def test_monster_derived_and_drops(self):
        d = datedit.DatFile(MON_DAT)
        old = gameedit.read(d, 1, gameedit.MONSTER_FIELDS, gamedata.monster(d.record(1)))
        self.assertEqual((old["hp"], old["xp"]), (765, 1540))
        gameedit.apply(d, 1, gameedit.MONSTER_FIELDS, old, dict(old, hp=5000, respawn_seconds=5, aggressive=True),
                       gamedata.monster)
        m = gamedata.monster(d.record(1))
        self.assertEqual((m["hp"], m["xp"], m["respawn_seconds"], m["aggressive"]), (5000, 1540, 5.0, True))
        gameedit.set_drops(d, 1, gameedit.parse_drops("2000 50 2  # tail\n7; 1,5"))
        self.assertEqual(gameedit.get_drops(d, 1), [(2000, 50.0, 2), (7, 1.5, 1)])

    def test_langfile(self):
        raw = "zts1e\tOne\rzts2e\tTwo[n]lines\r".encode("cp1250")
        lf = datedit.LangFile(raw, "cp1250")
        self.assertEqual(lf.to_bytes(), raw)
        lf.set("zts2e", "Żółw\nnew")
        lf.set("zts9e", "Added")
        lf.copy("zts1e", "zts10e")
        again = datedit.LangFile(lf.to_bytes(), "cp1250")
        self.assertEqual((again.get("zts2e"), again.get("zts9e"), again.get("zts10e")), ("Żółw[n]new", "Added", "One"))
        self.assertEqual(again.next_key(), 11)


class PackTest(unittest.TestCase):
    def _client(self, root, item=ITEM_DAT):
        data = os.path.join(root, "NostaleData")
        os.makedirs(data)
        nos.write_archive(os.path.join(data, "NSgtdData.NOS"), [nos.Entry(0, "Item.dat", True, nos.encode_dat(item))])
        nos.write_archive(os.path.join(data, "NSlangData_UK.NOS"),
                          [nos.Entry(0, "_code_uk_Item.txt", True, nos.encode_dat(b"zts3e\tStick\rzts5e\tClub\r"))])
        icon = b"\0" + struct.pack("<HH", 1, 1) + b"\0" * 8 + bytes([0x00, 0xFF])
        make_zlib_archive(os.path.join(data, "NSipData.NOS"), b"NT Data 24", [(1, icon, True), (2, icon, True)])
        open(os.path.join(root, "EWSF.EWS"), "wb").write(b"A" * 64)
        return data

    def test_create_apply_compare(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a"), os.path.join(d, "b")
            da, db = self._client(a), self._client(b)
            import shutil
            for f in ("NSgtdData.NOS", "NSlangData_UK.NOS", "NSipData.NOS"):
                shutil.copy2(os.path.join(da, f), os.path.join(da, f + ".bak"))
            shutil.copy2(os.path.join(a, "EWSF.EWS"), os.path.join(a, "EWSF.EWS.bak"))
            # change client a
            dat = datedit.DatFile(ITEM_DAT)
            dat.set(1, "VNUM", 3, 999)
            dat.duplicate(2, 77)
            nos.write_archive(os.path.join(da, "NSgtdData.NOS"), [nos.Entry(0, "Item.dat", True,
                                                                           nos.encode_dat(dat.to_bytes()))])
            nos.write_archive(os.path.join(da, "NSlangData_UK.NOS"), [nos.Entry(
                0, "_code_uk_Item.txt", True, nos.encode_dat(b"zts3e\tRG Stick\rzts5e\tClub\rzts8e\tNew\r"))])
            kind, es = zlibnos.read_archive(os.path.join(da, "NSipData.NOS"))
            zlibnos.set_data(es[1], b"\0" + struct.pack("<HH", 1, 1) + b"\0" * 8 + bytes([0xF0, 0xFF]))
            zlibnos.write_archive(os.path.join(da, "NSipData.NOS"), b"NT Data 24", es)
            open(os.path.join(a, "EWSF.EWS"), "wb").write(b"A" * 10 + b"ZZ" + b"A" * 52)

            rows = compare.diff(db, da)
            self.assertEqual({(r["archive"], r["added"], r["changed"]) for r in rows},
                             {("NSgtdData.NOS", 1, 1), ("NSlangData_UK.NOS", 1, 1), ("NSipData.NOS", 0, 1)})
            pack = os.path.join(d, "p.ntmod")
            summary = modpack.create(modpack.find_pairs(a), pack, "t")
            self.assertEqual(len(summary), 4)
            self.assertLess(os.path.getsize(pack), 3000)
            pv = modpack.preview(pack, b)
            self.assertIn(("NostaleData/NSlangData_UK.NOS", "_code_uk_Item.txt", "zts8e", "", "New"), pv)
            self.assertTrue(any(r[2] == "77" and r[3] == "new record" for r in pv), pv)
            self.assertTrue(any(r[2] == "1" and r[3].startswith("changed lines") for r in pv), pv)
            tp = os.path.join(d, "t.ntmod")
            self.assertEqual(list(modpack.keep_only(pack, tp, "texts")), ["NostaleData/NSlangData_UK.NOS"])
            self.assertEqual(list(modpack.describe(tp)["files"]), ["NostaleData/NSlangData_UK.NOS"])
            self.assertEqual(list(modpack.keep_only(pack, os.path.join(d, "g.ntmod"), "graphics")),
                             ["NostaleData/NSipData.NOS"])
            st = modpack.selftest(pack, b, os.path.join(d, "work"))
            self.assertEqual(st["problems"], [])
            self.assertEqual(st["files"], 4)
            gal = modpack.gallery([pack, tp, os.path.join(d, "nothing.ntmod")], "My packs")
            self.assertEqual(gal.count("<article>"), 2)
            self.assertIn("My packs", gal)
            res = modpack.apply(pack, b)
            self.assertTrue(all("applied" in v for v in res.values()), res)
            self.assertEqual(compare.diff(da, db), [])
            self.assertEqual(open(os.path.join(b, "EWSF.EWS"), "rb").read(), open(os.path.join(a, "EWSF.EWS"), "rb").read())
            self.assertTrue(os.path.exists(os.path.join(db, "NSgtdData.NOS.bak")))
            hits = compare.search_text([os.path.join(db, "NSlangData_UK.NOS")], "rg stick")
            self.assertEqual(hits[0][1:3], ("_code_uk_Item.txt", 1))

    def test_resize(self):
        self.assertEqual(zlibnos.resize(2, 2, bytes([10, 20, 30, 255] * 4), 1, 1), bytes([10, 20, 30, 255]))
        self.assertEqual(len(zlibnos.resize(1, 1, bytes([1, 2, 3, 255]), 3, 2)), 24)


class MapViewTest(unittest.TestCase):
    def test_thumb_and_underlay(self):
        raw = struct.pack("<hh", 4, 2) + bytes([0, 1, 8, 1, 1, 0, 0, 9])
        c = maps.Cells(raw)
        w, h, px = maps.thumb(c, 96)
        self.assertEqual((w, h, len(px)), (4, 2, 32))
        self.assertEqual(px[:8], bytes((222, 214, 190, 255, 52, 56, 66, 255)))
        w, h, px = maps.thumb(c, 2)
        self.assertEqual((w, h), (2, 1))
        png = maps.underlay_png(c, 2.0, 0, 0, 8, 4)
        w, h, rgba = zlibnos.read_png(png) if False else (8, 4, None)
        self.assertTrue(png.startswith(b"\x89PNG") and b"PLTE" in png)
        import zlib
        idat = png[png.index(b"IDAT") + 4:png.index(b"IEND") - 8]
        rows = zlib.decompress(idat)
        self.assertEqual(rows[:9], bytes([0, 1, 1, 0, 0, 2, 2, 0, 0]))      # filter byte + two pixels per cell
        self.assertEqual(len(rows), 4 * 9)


class SpriteTest(unittest.TestCase):
    def test_frames_and_compose(self):
        # two frames: 1x1 red at (0, 0) and 2x1 green+blue at (1, 1); one empty frame between them
        px1 = bytes([0x00, 0xFF])                       # A=F R=F G=0 B=0
        px2 = bytes([0xF0, 0xF0, 0x0F, 0xF0])           # green, blue
        head = bytes([3])
        table = (struct.pack("<HHhhI", 1, 1, 0, 0, 37) + struct.pack("<HHhhI", 0, 5, 9, 9, 0)
                 + struct.pack("<HHhhI", 2, 1, 1, 1, 39))
        data = head + table + px1 + px2
        fr = zlibnos.frames(data)
        self.assertEqual([(f[0], f[1], f[2], f[3]) for f in fr], [(1, 1, 0, 0), (0, 0, 9, 9), (2, 1, 1, 1)])
        self.assertEqual(fr[0][4], bytes([255, 0, 0, 255]))
        self.assertEqual(fr[2][4], bytes([0, 255, 0, 255, 0, 0, 255, 255]))
        w, h, pics = zlibnos.compose(fr)
        # x, y are hot spots: the second picture sits one pixel up and left of the first
        self.assertEqual((w, h, len(pics)), (2, 2, 3))
        self.assertEqual(pics[0], bytes(12) + bytes([255, 0, 0, 255]))
        self.assertEqual(pics[1], bytes(16))
        self.assertEqual(pics[2], bytes([0, 255, 0, 255, 0, 0, 255, 255]) + bytes(8))
        both = zlibnos.layer([fr[0], fr[2]])
        self.assertEqual(both[:4], (2, 2, 1, 1))
        self.assertEqual(both[4], bytes([0, 255, 0, 255, 0, 0, 255, 255]) + bytes(4) + bytes([255, 0, 0, 255]))
        self.assertEqual(zlibnos.image(17, data), (1, 1, bytes([255, 0, 0, 255])))
        self.assertEqual(zlibnos.frames(b""), [])
        self.assertEqual(zlibnos.frames(bytes([2]) + bytes(5)), [])           # cut file: no crash


SKILL_DAT = ("\tVNUM\t240\r\tNAME\tzts158e\r\tTYPE\t1\t0\t2\t1\t0\t0\r\tCOST\t0\t7\t0\r\tLEVEL\t3\t0\t0\t0\t0\r"
             "\tTARGET\t0\t0\t8\t0\t0\r\tDATA\t0\t0\t0\t0\t0\t7\t0\t0\t0\t0\t0\t8\t0\t0\t0\r\tZ_DESC\t2\rzts159e\r\r"
             "#=========================================================\r~\r").encode()
CARD_DAT = ("\tVNUM\t50\r\tNAME\tzts99e\r\tGROUP\t38\t1\r\tSTYLE\t0\t0\t0\t0\t0\r\tEFFECT\t-1\t10170\r\tTIME\t600\t0\r"
            "\t1ST\t36\t2\t0\t0\t0\t0\r\t2ST\t0\t0\r\tLAST\t0\t0\r\tDESC\t\r\tEND\r#====\r~\r").encode()
QUEST_DAT = ("#=======\t \rBEGIN\rVNUM\t1\t7\t0\t1\t-1\t-1\rLEVEL\t1\t99\rTITLE\tzts1e\rDESC\tzts2e\rTALK\t3500\t-1\t0\t0\r"
             "TARGET\t0\t0\t0\rDATA\t0\t1\t-1\t1\rPRIZE\t-1\t-1\t-1\t-1\rLINK\t2\rEND\r\r#=======\t \rBEGIN\r"
             "VNUM\t2\t6\t1\t1\t-1\t-1\rLEVEL\t1\t99\rTITLE\tzts1e\rDESC\tzts3e\rTALK\t3501\t-1\t0\t0\rTARGET\t0\t0\t0\r"
             "DATA\t333\t1\t1\t-1\rPRIZE\t2\t-1\t-1\t-1\rLINK\t9\rEND\r\r~\r").encode()


class MoreKindsTest(unittest.TestCase):
    def test_skill_buff_quest_fields(self):
        d = datedit.DatFile(SKILL_DAT)
        f, old = gameedit.values("skill", d, 240)
        self.assertEqual((old["level"], old["price"], old["cooldown_seconds"], old["range"]), (3, 7, 0.7, 8))
        gameedit.apply(d, 240, f, old, dict(old, cooldown_seconds=12.5, mp_cost=77, element=1))
        new = gameedit.values("skill", d, 240)[1]
        self.assertEqual((new["cooldown_seconds"], new["mp_cost"], new["element"]), (12.5, 77, 1))
        gameedit.apply(d, 240, f, new, old)
        self.assertEqual(d.to_bytes(), SKILL_DAT)
        self.assertEqual(gameedit.text_keys("skill", d.record(240)), ("zts158e", "zts159e"))

        c = datedit.DatFile(CARD_DAT)
        f, old = gameedit.values("buff", c, 50)
        self.assertEqual((old["duration_seconds"], old["group"], old["buff_type"]), (60.0, 38, 0))
        gameedit.apply(c, 50, f, old, dict(old, duration_seconds=30, buff_type=2))
        self.assertEqual(gamedata.card(c.record(50))["duration_seconds"], 30.0)

        q = datedit.DatFile(QUEST_DAT)
        self.assertEqual(q.to_bytes(), QUEST_DAT)
        f, old = gameedit.values("quest", q, 2)
        self.assertEqual((old["quest_type"], old["goal_1"], old["prize_1"], old["next_quest"]), (6, 333, 2, 9))
        self.assertEqual(gameedit.text_keys("quest", q.record(2)), ("zts1e", "zts3e"))
        q.duplicate(2, 7, {"zts3e": "zts50e"})
        again = datedit.DatFile(q.to_bytes())
        self.assertEqual(sorted(again.vnums()), [1, 2, 7])
        self.assertEqual(gameedit.text_keys("quest", again.record(7)), ("zts1e", "zts50e"))
        self.assertEqual(again.block(1), datedit.DatFile(QUEST_DAT).block(1))
        self.assertTrue(again.to_bytes().rstrip(b"\r").endswith(b"~"))
        self.assertIn(b"BEGIN\rVNUM\t7\t", again.to_bytes())

    def test_bulk_and_csv(self):
        d = datedit.DatFile(ITEM_DAT)
        self.assertEqual(bulk.select("item", d, vnum_from=2), [2])
        self.assertEqual(bulk.select("item", d, name_has="cl", name_of={1: "Stick", 2: "Club"}.get), [2])
        self.assertEqual(bulk.change("item", d, [1, 2], "price", "percent", 50, dry=True), [(1, 70, 105), (2, 400, 600)])
        self.assertFalse(d.changed)
        bulk.change("item", d, [1, 2], "price", "multiply", 2)
        self.assertEqual([gamedata.item(d.record(v))["price"] for v in (1, 2)], [140, 800])
        self.assertEqual(bulk.change("item", d, [1], "no_such_field", "set", 1), [])
        m = datedit.DatFile(MON_DAT)
        self.assertEqual(bulk.select("monster", m, 20, 30), [1])
        self.assertEqual(bulk.select("monster", m, 30, 40), [])
        bulk.change("monster", m, [1], "hp", "set", 5000)
        self.assertEqual(gamedata.monster(m.record(1))["hp"], 5000)

        d = datedit.DatFile(ITEM_DAT)
        text = bulk.to_csv("item", d, [1, 2], {1: "Stick", 2: "Club"}.get)
        self.assertEqual(bulk.from_csv("item", d, text)["changed"], [])            # untouched table: nothing changes
        self.assertEqual(d.to_bytes(), ITEM_DAT)
        lines = text.splitlines()
        head = lines[0].split(";")
        row = lines[1].split(";")
        row[head.index("price")] = "123"
        row[head.index("tradable")] = "0"
        row[1] = "Big stick"
        res = bulk.from_csv("item", d, "\ufeff" + "\n".join([lines[0], ";".join(row), "999;x;1"]))
        self.assertEqual(sorted(res["changed"]), [(1, "price", 70, 123), (1, "tradable", True, False)])
        self.assertEqual((res["names"][1], res["unknown"]), ("Big stick", [999]))
        it = gamedata.item(d.record(1))
        self.assertEqual((it["price"], it["tradable"]), (123, False))
        self.assertTrue(bulk.from_csv("item", d, "id;name\n1;x")["errors"])
        self.assertEqual(bulk.from_csv("item", d, text.replace(";", ","))["changed"][0][:2], (1, "price"))  # comma file


class ChecksHistoryTest(unittest.TestCase):
    def test_checks(self):
        items, mon, q = datedit.DatFile(ITEM_DAT), datedit.DatFile(MON_DAT), datedit.DatFile(QUEST_DAT)
        uk = {"Item": datedit.LangFile(b"zts3e\tStick\rzts4e\tDesc\r"),
              "monster": datedit.LangFile(b"zts2e\tRat\r"), "quest": datedit.LangFile(b"zts1e\tT\rzts2e\tA\rzts3e\tB\r")}
        pl = {"Item": datedit.LangFile(b"zts3e\tKij\r", "cp1250")}
        got = checks.run({"Item.dat": items, "monster.dat": mon, "quest.dat": q}, {"uk": uk, "pl": pl}, "uk",
                         icon_ids={1})
        texts = [r["text"] for r in got]
        self.assertTrue(any("monster 1: drops item 2000" in t for t in texts))       # item 2000 does not exist
        self.assertTrue(any("item 2" in t and "zts5e" in t for t in texts))          # no name text
        self.assertTrue(any("item 2: icon 2" in t for t in texts))
        self.assertTrue(any("quest 2: the next quest 9" in t for t in texts))
        self.assertTrue(any(t.startswith("PL Item: 1 texts are missing") for t in texts))
        self.assertEqual(got[0]["level"], checks.ERROR)
        self.assertFalse(any("item 1:" in t for t in texts))
        twice = datedit.DatFile(ITEM_DAT.replace(b"\tVNUM\t2\t", b"\tVNUM\t1\t"))
        self.assertEqual(twice.duplicates(), ["1"])

    def test_history(self):
        old = [nos.Entry(0, "Item.dat", True, nos.encode_dat(ITEM_DAT)),
               nos.Entry(1, "_code_uk_Item.txt", True, nos.encode_dat(b"zts3e\tStick\rzts5e\tClub\r"))]
        d = datedit.DatFile(ITEM_DAT)
        d.set(1, "VNUM", 3, 999)
        d.duplicate(2, 9)
        lf = datedit.LangFile(b"zts3e\tStick\rzts5e\tClub\r")
        lf.set("zts3e", "Big stick")
        lf.set("zts7e", "New")
        new = [nos.Entry(0, "Item.dat", True, nos.encode_dat(d.to_bytes())),
               nos.Entry(1, "_code_uk_Item.txt", True, nos.encode_dat(lf.to_bytes()))]
        ch = history.diff_entries(old, new)
        self.assertEqual(sorted((c["file"], c["type"], c["key"], c["old"] is None) for c in ch),
                         [("Item.dat", "record", "1", False), ("Item.dat", "record", "9", True),
                          ("_code_uk_Item.txt", "line", "zts3e", False), ("_code_uk_Item.txt", "line", "zts7e", True)])
        self.assertIn("changed VNUM", history.describe(next(c for c in ch if c["key"] == "1")))
        with tempfile.TemporaryDirectory() as tmp:
            path = history.path_for(tmp, "C:/Game/NostaleData")
            history.add(path, "NSgtdData.NOS", ch, "test")
            history.add(path, "NSgtdData.NOS", [])
            loaded = history.load(path)
            self.assertEqual((len(loaded), len(loaded[0]["changes"])), (1, 4))
            ch = loaded[0]["changes"]
        for c in ch:
            obj = d if c["type"] == "record" else lf
            self.assertEqual(history.state(c, obj), "same")
            history.revert(c, obj)
            self.assertEqual(history.state(c, obj), "undone")
        self.assertEqual(d.to_bytes(), ITEM_DAT)
        self.assertEqual(lf.to_bytes(), b"zts3e\tStick\rzts5e\tClub\r")


class WorldTest(unittest.TestCase):
    def test_world(self):
        w = world.load("/no/such/file.json")
        w["portals"].append(world.portal(1, 5, 5, 2, 0, 0))
        w["monsters"].append(world.monster(1, 1, 1, 24))
        n = world.npc(1, 2, 0, 300, dialog=3)
        world.set_shop(n, [1, 2, 77])
        w["npcs"].append(n)
        w["recipes"] = world.recipes_from_text("1012 1 : 2038 5, 2042 3 @ 1\n# note\n5 2 : 6")
        self.assertEqual(w["recipes"][0], {"item": 1012, "amount": 1, "npc": 0,
                                           "ingredients": [{"item": 2038, "amount": 5}, {"item": 2042, "amount": 3}]})
        self.assertEqual(world.recipes_from_text(world.recipes_to_text(w)), w["recipes"])
        with self.assertRaises(ValueError):
            world.recipes_from_text("nonsense")
        cells = maps.Cells(struct.pack("<hh", 3, 2) + bytes([0, 0, 1, 0, 0, 0]))
        pr = world.problems(w, {1: cells, 2: cells}.get, item_ids={1, 2, 1012, 2038, 2042, 5, 6},
                            monster_ids={24}, map_ids={1, 2})
        self.assertEqual(pr, ["portal 1: 5,5 is outside map 1 (3 x 2)", "NPC 1: 2,0 on map 1 is a blocked cell",
                              "NPC 1: number 300 is not in monster.dat", "NPC 1: sells item 77, which does not exist"])
        sql = world.to_sql(w)
        self.assertEqual(sql.count("INSERT INTO"), 1 + 1 + 1 + 1 + 3 + 2 + 3)
        self.assertIn('"MapNpc"', sql)
        self.assertIn("VALUES (100000,1,5,5,2,0,0,-1,FALSE);", sql)
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "RGWorld", world.FILE)
            world.save(p, w)
            self.assertEqual(world.load(p), w)
        self.assertEqual([k for k, _, _ in world.on_map(w, 1)], ["portals", "monsters", "npcs"])

    def test_new_map_row(self):
        text = "# head\r\r1 1 1 4 zts1e\rDATA 0\r\r4400 4499 1 -1 zts95e\rDATA 0\r"
        out = maps.add_map_row(text, 20000, "zts500e", 1)
        self.assertTrue(out.startswith(text.rstrip("\r")))
        self.assertTrue(out.endswith("\r\r20000 20000 1 4 zts500e\rDATA 0\r"))
        self.assertEqual(maps.add_map_row(text, 7, "k", 4450).split("\r")[-3], "7 7 1 -1 k")
        self.assertEqual(len(maps.map_ids_in(out)), 1 + 100 + 1)

    def test_messages(self):
        table = i18n._compile(i18n.MSG_PL)
        for lang, msgs in i18n.MSG_TABLES.items():
            for en, loc in msgs.items():
                self.assertEqual(en.count("{}"), loc.count("{}"), (lang, en))   # every changing part is kept
        for lang in ("de", "fr"):                                              # same texts in every language
            self.assertEqual(set(i18n.MSG_TABLES[lang]), set(i18n.MSG_PL))
            self.assertFalse({k for k in i18n.PL if len(k) > 3} - set(i18n.TABLES[lang]))
        rx = next(r for _, r, _ in table if r.fullmatch("Reading NSgtdData.NOS…"))
        self.assertEqual(rx.fullmatch("Reading NSgtdData.NOS…").group(1), "NSgtdData.NOS")


def make_ccinf(path, entries):
    """entries: (id, base, remap, anim, [extra keys])"""
    body = struct.pack("<i", len(entries))
    for eid, base, remap, anim, keys in entries:
        body += struct.pack("<4i", eid, base, remap, anim)
        body += bytes([len(keys)]) + b"".join(struct.pack("<Hi", n, k) for n, k in enumerate(keys)) + bytes(6)
    head = bytes.fromhex("4343494E462056312E32301A14110420") + struct.pack("<II", len(body), len(body)) + b"\0"
    with open(path, "wb") as f:
        f.write(head + body)


class AnimationTest(unittest.TestCase):
    def test_index_and_animation(self):
        with tempfile.TemporaryDirectory() as d:
            make_ccinf(os.path.join(d, "NSmnData.NOS"), [(256, 9, -1, 0, []), (257, 17, -1, 1, [9]), (258, 5, -1, 7, [])])
            make_zlib_archive(os.path.join(d, "NSmcData.NOS"), b"NT Data 16",
                              [(0, bytes([4, 0x80, 0, 0, 2, 0, 4, 1, 6, 0]), True), (1, bytes([2, 0, 1, 0, 0, 0]), True)])
            open(os.path.join(d, "NSmpData00.NOS"), "wb").close()
            a = sprites.for_archive(os.path.join(d, "NSmpData00.NOS"))
            self.assertEqual(a.of(9), [(0, [0, 2, 4, 6], True), (1, [1, 0], False)])
            self.assertEqual(a.of(17), [(1, [1, 0], False)])
            self.assertEqual(a.of(5), [])                         # its animation file does not exist
            self.assertIsNone(sprites.for_archive(os.path.join(d, "NSipData.NOS")))
            self.assertEqual(sprites.read_index(os.path.join(d, "NSmnData.NOS"))[1]["keys"], [9])

    def test_encode_frames(self):
        fr = [(1, 1, -3, 4, bytes([255, 0, 0, 255])), (0, 0, 9, 9, b""), (2, 1, 1, 1, bytes([0, 255, 0, 255, 0, 0, 255, 0]))]
        data = zlibnos.encode_frames(fr)
        self.assertEqual(zlibnos.frames(data), fr)
        self.assertEqual(zlibnos.encode_frames(zlibnos.frames(data)), data)
        with self.assertRaises(ValueError):
            zlibnos.encode_frames([(2, 2, 0, 0, b"1234")])


TALK = ("# NPC talk\r% 1\rt zts1e\rs 0\rc <img=5001>\rc zts14e\rc <img ilst=-1>\tzts22e\rc <end>\r"
        "b zts15e  . n_talk 2 0\rb zts16e  . shopping 3 0\r% 2\rt zts1e\rs 0\rc zts30e\r").encode()
PRIZE_DAT = ("#=======\tnote\rBEGIN\rVNUM\t1\t1\rDATA\t500\t-1\t-1\t-1\t-1\rEND\r\r#=======\tx\rBEGIN\r"
             "VNUM\t2\t7\rDATA\t1\t2\t-1\t-1\t3\rEND\r\r~\r").encode()


class TalkPrizeSqlTest(unittest.TestCase):
    def test_npctalk(self):
        t = npctalk.TalkFile(TALK)
        self.assertEqual(t.to_bytes(), TALK)
        self.assertEqual([(n, b - a) for n, a, b in t.dialogs()], [(1, 9), (2, 4)])
        self.assertEqual(t.title_key(1), "zts1e")
        self.assertEqual(t.keys_of(1), ["zts1e", "zts14e", "zts22e", "zts15e", "zts16e"])
        a, _ = t.span(1)
        self.assertEqual(npctalk.parse(t.lines[a + 3]), {"kind": "tag", "key": "", "rest": "<img=5001>"})
        self.assertEqual(npctalk.parse(t.lines[a + 5]), {"kind": "text", "key": "zts22e", "rest": "<img ilst=-1>"})
        self.assertEqual(npctalk.parse(t.lines[a + 7]), {"kind": "button", "key": "zts15e", "rest": ". n_talk 2 0"})
        t.set_action(a + 7, ". n_run 5 0")
        self.assertEqual(t.lines[a + 7], "b zts15e  . n_run 5 0")
        with self.assertRaises(ValueError):
            t.set_action(a + 2, "x")
        t.insert(a + 8, "c zts99e")
        t.delete(a + 8)
        t.duplicate(1, 7, {"zts14e": "zts80e"})
        again = npctalk.TalkFile(t.to_bytes())
        self.assertEqual([n for n, _, _ in again.dialogs()], [1, 2, 7])
        self.assertEqual(again.keys_of(7)[:2], ["zts1e", "zts80e"])
        self.assertEqual(again.lines[again.span(2)[0]:again.span(2)[1]], npctalk.TalkFile(TALK).lines[10:14])
        with self.assertRaises(ValueError):
            t.duplicate(1, 2)

    def test_prizes(self):
        d = datedit.DatFile(PRIZE_DAT)
        f, old = gameedit.values("prize", d, 2)
        self.assertEqual((old["prize_type"], old["value_1"], old["value_5"]), (7, 1, 3))
        self.assertEqual(gameedit.prize_text(gameedit.prize(d.record(2)), {1: "Stick", 2: "Club"}.get),
                         "3 × Stick / Club")
        self.assertEqual(gameedit.prize_text(gameedit.prize(d.record(1))), "500 gold")
        gameedit.apply(d, 2, f, old, dict(old, prize_type=1, value_1=900))
        self.assertEqual(gameedit.prize(d.record(2))["prize_type"], 1)
        d.duplicate(1, 9)
        self.assertEqual(sorted(datedit.DatFile(d.to_bytes()).vnums()), [1, 2, 9])
        items = datedit.DatFile(ITEM_DAT)
        got = checks.run({"Item.dat": items, "qstprize.dat": datedit.DatFile(PRIZE_DAT.replace(b"DATA\t1\t2", b"DATA\t1\t77"))},
                         {"uk": {}}, "uk")
        self.assertEqual([r["text"] for r in got if r["kind"] == "prize"], ["prize 2: gives item 77, which does not exist"])

    def test_sql_round_trip(self):
        w = world.load("/no/such/file")
        w["portals"].append(world.portal(1, 5, 5, 2, 0, 0))
        w["monsters"] += [world.monster(1, 1, 1, 24), world.monster(2, 3, 4, 25, 5)]            # whether they walk is not kept by the server
        n = world.npc(1, 2, 0, 300, dialog=3)
        world.set_shop(n, [1, 2, 77], 1, 4)
        w["npcs"] += [world.npc(9, 9, 9, 301), n]
        w["recipes"] = world.recipes_from_text("1012 1 : 2038 5, 2042 3 @ 2\n5 2 : 6")
        back, notes = world.from_sql(world.to_sql(w))
        self.assertEqual((back, notes), (w, []))
        other = ("INSERT INTO [dbo].[MapMonster] ([MapMonsterId], [IsMoving], [MapId], [MapX], [MapY], [MonsterVNum], "
                 "[Position]) VALUES (1, 1, 1, 10, 20, 24, 2), (2, 0, 1, 11, 21, 25, 3);\n"
                 "INSERT INTO `Portal` (`DestinationMapId`,`DestinationX`,`DestinationY`,`SourceMapId`,`SourceX`,"
                 "`SourceY`,`Type`) VALUES (2,1,2,1,3,4,-1);\nINSERT INTO Recipe VALUES (1,2,3);\n"
                 "INSERT INTO \"Account\" (\"Name\") VALUES (N'it''s; (x)');")
        got, notes = world.from_sql(other)
        self.assertEqual(got["monsters"], [world.monster(1, 10, 20, 24, 2, True), world.monster(1, 11, 21, 25, 3, False)])
        self.assertEqual(got["portals"], [world.portal(1, 3, 4, 2, 1, 2)])
        self.assertEqual(notes, ["Recipe: an INSERT without a column list was skipped"])
        self.assertEqual((world.merge(w, got), world.merge(w, got)), (3, 0))
        self.assertTrue(world.from_sql("select 1")[1])


FISH_DAT = ("#=======\rVNUM\t0\rLEVEL\t1\t50\rMAPT\t1\rMAP\t0\t1\rPOST\t0\t1\rPOS\t0\t0\t10\t146\t3\rITEMT\t2\r"
            "ITEM\t0\t10433\t1200\rITEM\t1\t10401\t8800\rBASICT\t1\rBASIC\t0\t9196\t1000\r#=======\r"
            "VNUM\t1\rLEVEL\t5\t50\rITEMT\t1\rITEM\t0\t7\t10000\rBASICT\t0\r~\r").encode()
TEAM_DAT = ("#=======\t \rVNUM\t1\t1\rTITLE\tzts1e\rDESC\tzts2e\rTARGET\t1\t769\t1384\t844\t//note\r"
            "BUFF\t0\t1\t4\t50\t/// note\r\r~\r").encode()
BCARD_DAT = ("#====\r\tVNUM\t3\r\tICON\t-1\r\tNAME\tzts23e\r\tSUBJ1\tzts24e\r\tSUBJ2\tzts25e\r\tEND\r#====\r~\r").encode()


class EffectsRefsTest(unittest.TestCase):
    def test_effects(self):
        item = ITEM_DAT.replace(b"\tLINEDESC\t1", b"\tBUFF\t25\t128\t4\t1\t0" + b"\t0" * 20 + b"\r\tLINEDESC\t1")
        d = datedit.DatFile(item)
        rows = effects.read(d, "item", 1)
        self.assertEqual((len(rows), rows[0]["values"], rows[1]["values"]), (5, [25, 128, 4, 1, 0], [0] * 5))
        self.assertTrue(effects.is_empty(rows[1]["values"]))
        self.assertTrue(effects.write(d, rows[1], [3, 50, 0, 1, 0]))
        self.assertFalse(effects.write(d, rows[1], [3, 50, 0, 1, 0]))
        self.assertEqual(effects.read(d, "item", 1)[1]["values"], [3, 50, 0, 1, 0])
        effects.write(d, rows[1], [0] * 5)
        self.assertEqual(d.to_bytes(), item)
        self.assertEqual(effects.read(d, "item", 2), [])                      # record without a BUFF line
        c = datedit.DatFile(CARD_DAT)
        self.assertEqual([r["values"][:2] for r in effects.read(c, "buff", 50)][:1], [[36, 2]])
        skill = SKILL_DAT.replace(b"\tZ_DESC", b"\tBASIC\t0\t3\t2\t80\t0\t0\r\tBASIC\t1\t0\t0\t0\t0\t0\r\tZ_DESC")
        sk = datedit.DatFile(skill)
        rows = effects.read(sk, "skill", 240)
        self.assertEqual([r["values"] for r in rows], [[3, 2, 80, 0, 0], [0] * 5])
        effects.write(sk, rows[1], [5, 1, 10, 0, 0])
        self.assertIn(b"\tBASIC\t1\t5\t1\t10\t0\t0", sk.to_bytes())
        names = effects.Names(datedit.DatFile(BCARD_DAT),
                              datedit.LangFile(b"zts23e\tChanges attack power.\rzts24e\tAll attacks\rzts25e\tMelee\r"))
        self.assertEqual(names.of(3, 1), "Changes attack power.: Melee")
        self.assertEqual((names.of(3), names.of(99), names.all_types()), ("Changes attack power.", "", [(3, "Changes attack power.")]))

    def test_usage(self):
        prize = datedit.DatFile(PRIZE_DAT)                                   # prize 2 gives items 1 and 2
        quest = datedit.DatFile(QUEST_DAT)                                   # quest 2 has prize 2, quest 1 -> quest 2
        mon = datedit.DatFile(MON_DAT.replace(b"\tITEM\t2000\t9000\t1", b"\tITEM\t1\t9000\t1"))
        w = {"npcs": [{"vnum": 1, "map": 3, "shop": {"items": [1]}}], "monsters": [{"vnum": 1}],
             "recipes": [{"item": 9, "ingredients": [{"item": 1, "amount": 2}]}]}
        dats = {"monster.dat": mon, "quest.dat": quest, "qstprize.dat": prize, "team.dat": datedit.DatFile(TEAM_DAT)}
        got = refs.usage("item", 1, dats, w, lambda k, v: "X")
        self.assertEqual(got, ["dropped by monster 1 X (9%)", "given by quest prize 2", "prize of quest 2 X",
                               "sold by NPC 1 (1 X) on map 3", "ingredient of recipe 1 (makes 9 X)"])
        self.assertEqual(refs.usage("item", 555, dats, w), [])
        self.assertEqual(refs.usage("monster", 1, dats, w),
                         ["member of team 1", "stands on the maps 1 times as a monster (server world)",
                          "stands on the maps 1 times as an NPC (server world)"])
        self.assertEqual(refs.usage("quest", 2, dats), ["comes after quest 1"])
        self.assertEqual(refs.usage("prize", 2, dats), ["prize of quest 2"])
        self.assertEqual(refs.usage("buff", 50, dats), ["given by team 1"])

    def test_team_fish(self):
        t = datedit.DatFile(TEAM_DAT)
        f, old = gameedit.values("team", t, 1)
        self.assertEqual((old["member_2"], old["where"], old["who"], old["buff"]), (769, 1, 4, 50))
        gameedit.apply(t, 1, f, old, dict(old, buff=51, who=0))
        self.assertIn(b"BUFF\t0\t1\t0\t51\t/// note", t.to_bytes())
        d = datedit.DatFile(FISH_DAT)
        self.assertEqual(gameedit.get_catch(d, 0, "ITEM"), [(10433, 12.0), (10401, 88.0)])
        self.assertEqual(gameedit.get_catch(d, 0, "BASIC"), [(9196, 1.0)])
        gameedit.set_catch(d, 0, "ITEM", gameedit.get_catch(d, 0, "ITEM"))
        self.assertEqual(d.to_bytes(), FISH_DAT)
        gameedit.set_catch(d, 0, "ITEM", gameedit.parse_catch("5 50\n6 25 # x\n7; 25"))
        self.assertEqual(gameedit.get_catch(d, 0, "ITEM"), [(5, 50.0), (6, 25.0), (7, 25.0)])
        self.assertEqual(d.get(0, "ITEMT", 2), "3")
        gameedit.set_catch(d, 1, "BASIC", [(9, 2.5)])                         # a list that was empty
        self.assertEqual((gameedit.get_catch(d, 1, "BASIC"), d.get(1, "BASICT", 2)), ([(9, 2.5)], "1"))
        self.assertEqual(gameedit.get_catch(d, 1, "ITEM"), [(7, 100.0)])
        self.assertEqual(gameedit.get_catch(d, 0, "BASIC"), [(9196, 1.0)])


class TransferPointsBackupTest(unittest.TestCase):
    def test_transfer(self):
        src = datedit.DatFile(ITEM_DAT)
        src.set(2, "VNUM", 3, 777)
        src.duplicate(1, 50, {"zts3e": "zts9e"})
        sl = {"uk": datedit.LangFile(b"zts3e\tStick\rzts4e\tDesc\rzts5e\tClub\rzts9e\tNew sword\r")}
        dst = datedit.DatFile(ITEM_DAT)
        dl = {"uk": datedit.LangFile(b"zts3e\tStick\rzts4e\tDesc\rzts5e\tClub\rzts9e\tTaken already\r")}
        self.assertEqual(transfer.candidates("item", src, dst), [(2, "different"), (50, "new")])
        self.assertEqual(transfer.copy_record("item", 2, src, dst, sl, dl), {"keys": {}, "replaced": True})
        got = transfer.copy_record("item", 50, src, dst, sl, dl)
        self.assertEqual(got, {"keys": {"zts9e": "zts10e"}, "replaced": False})
        self.assertEqual(dl["uk"].get("zts10e"), "New sword")
        self.assertEqual(dl["uk"].get("zts9e"), "Taken already")
        again = datedit.DatFile(dst.to_bytes())
        self.assertEqual(sorted(again.vnums()), [1, 2, 50])
        self.assertEqual(gamedata.item(again.record(2))["price"], 777)
        self.assertEqual(gameedit.text_keys("item", again.record(50))[0], "zts10e")
        self.assertEqual(again.block(1), datedit.DatFile(ITEM_DAT).block(1))
        self.assertTrue(again.to_bytes().endswith(b"~\r"))
        q_src = datedit.DatFile(QUEST_DAT)
        q_src.duplicate(2, 8)
        q_dst = datedit.DatFile(QUEST_DAT)
        ql = {"uk": datedit.LangFile(b"zts1e\tT\rzts3e\tB\r")}
        transfer.copy_record("quest", 8, q_src, q_dst, ql, {"uk": datedit.LangFile(b"zts1e\tT\rzts3e\tB\r")})
        self.assertEqual(sorted(datedit.DatFile(q_dst.to_bytes()).vnums()), [1, 2, 8])

    def test_map_points(self):
        raw = b"# note\r\rS 1\rD 1 516 349 zts46e\rD 4 530 284 zts1e\rS 2\rD 1 5 6 zts2e\rE\r"
        p = mappoints.PointFile(raw)
        self.assertEqual(p.to_bytes(), raw)
        self.assertEqual([(q["world"], q["number"], q["x"]) for q in p.points()], [(1, 1, 516), (1, 4, 530), (2, 1, 5)])
        self.assertEqual(p.worlds(), [1, 2])
        self.assertEqual(p.add_point(1, 100, 200, "zts9e"), 5)
        p.set_point(p.points()[1]["line"], 531, 285)
        self.assertEqual(p.to_bytes(), b"# note\r\rS 1\rD 1 516 349 zts46e\rD 4 531 285 zts1e\rD 5 100 200 zts9e\rS 2\r"
                                        b"D 1 5 6 zts2e\rE\r")
        with self.assertRaises(ValueError):
            p.add_point(7, 1, 1, "k")
        text = "1 1 1 4 zts1e\rDATA 0\r\r20 29 1 7 zts2e\rDATA 0\r"
        self.assertEqual(mappoints.set_map_point(text, 1, 2, 9).split("\r")[0], "1 1 2 9 zts1e")
        with self.assertRaises(KeyError):
            mappoints.set_map_point(text, 25, 1, 1)                           # part of a range, no line of its own

    def test_backup(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "NostaleData")
            os.makedirs(data)
            for name, body in (("NSgtdData.NOS", b"one"), ("NStpData00.NOS", b"big"), ("NSmpData00.NOS", b"sprites")):
                with open(os.path.join(data, name), "wb") as f:
                    f.write(body)
            with open(os.path.join(root, "EWSF.EWS"), "wb") as f:
                f.write(b"splash")
            dest = backup.make(data, "first")
            got = backup.list_all(data)
            self.assertEqual((len(got), got[0]["note"], sorted(got[0]["files"])),
                             (1, "first", ["EWSF.EWS", "NostaleData/NSgtdData.NOS"]))
            with open(os.path.join(data, "NSgtdData.NOS"), "wb") as f:
                f.write(b"broken")
            self.assertEqual(len(backup.restore(dest, data)), 2)
            with open(os.path.join(data, "NSgtdData.NOS"), "rb") as f:
                self.assertEqual(f.read(), b"one")
            backup.remove(dest)
            self.assertEqual(backup.list_all(data), [])


class ExtrasTest(unittest.TestCase):
    def test_marks_and_templates(self):
        with tempfile.TemporaryDirectory() as d:
            m = extras.Marks(os.path.join(d, "marks.json"))
            self.assertTrue(m.toggle("item", 5))
            for v in range(50):
                m.touch("monster", v)
            m.touch("monster", 3)
            again = extras.Marks(os.path.join(d, "marks.json"))
            self.assertEqual((again.fav, again.recent[0], len(again.recent)), ([("item", "5")], ("monster", "3"), 40))
            self.assertFalse(again.toggle("item", 5))
            t = extras.Templates(os.path.join(d, "t.json"))
            t.put("monster", "boss", {"hp": "9000", "aggressive": True})
            t2 = extras.Templates(os.path.join(d, "t.json"))
            self.assertEqual((t2.names("monster"), t2.get("monster", "boss")["hp"], t2.names("item")), (["boss"], "9000", []))
            t2.remove("monster", "boss")
            self.assertEqual(extras.Templates(os.path.join(d, "t.json")).names("monster"), [])

    def test_patch_notes(self):
        old = [nos.Entry(0, "monster.dat", True, nos.encode_dat(MON_DAT)),
               nos.Entry(1, "Item.dat", True, nos.encode_dat(ITEM_DAT)),
               nos.Entry(2, "_code_uk_Item.txt", True, nos.encode_dat(b"zts3e\tStick\r"))]
        m = datedit.DatFile(MON_DAT)
        f, o = gameedit.values("monster", m, 1)
        gameedit.apply(m, 1, f, o, dict(o, hp=5000), gamedata.monster)
        gameedit.set_drops(m, 1, [(2000, 9.0, 1), (7, 1.5, 2)])
        it = datedit.DatFile(ITEM_DAT)
        it.duplicate(1, 50)
        it.remove(2)
        new = [nos.Entry(0, "monster.dat", True, nos.encode_dat(m.to_bytes())),
               nos.Entry(1, "Item.dat", True, nos.encode_dat(it.to_bytes())),
               nos.Entry(2, "_code_uk_Item.txt", True, nos.encode_dat(b"zts3e\tBig stick\r"))]
        notes = extras.patch_notes([{"time": "2026-01-01", "changes": history.diff_entries(old, new)}],
                                   lambda k, v: {"1": "Rat", "50": "New sword"}.get(str(v), ""))
        self.assertIn("- **Rat** (#1): HP 765 → 5000; Drops 2000 (9% ×1) → 2000 (9% ×1), 7 (1.5% ×2)", notes)
        self.assertIn("- New: **New sword** (#50)", notes)
        self.assertIn("- Removed: #2", notes)
        self.assertIn("_1 texts were changed or added._", notes)
        self.assertIn("Nothing changed.", extras.patch_notes([]))

    def test_drop_table_and_charts(self):
        m = datedit.DatFile(MON_DAT)
        rows = extras.drop_table(m, {2000: "Seed"}.get, {1: "Rat"}.get)
        self.assertEqual(rows, [{"item": 2000, "item_name": "Seed", "monster": 1, "monster_name": "Rat", "level": 22,
                                 "chance": 9.0, "amount": 1}])
        self.assertEqual(extras.drops_csv(rows).splitlines()[1], "2000;Seed;1;Rat;22;9;1")
        self.assertEqual(extras.chart_points("monster", m, "hp"), [(1, 22, 765.0)])
        pts = [(i, 10, 100.0) for i in range(8)] + [(99, 10, 5000.0), (98, 11, 2.0)]
        self.assertEqual(extras.outliers(pts), {99, 98})

    def test_calc(self):
        self.assertEqual([calc.base_attack(c, 1) for c in range(5)], [10, 10, 60, 10, 10])
        self.assertEqual((calc.base_attack(0, 30), calc.base_attack(1, 99) > calc.base_attack(1, 50)), (39, True))
        r = calc.estimate(1, 1, 20, 30, {"hp": 100, "close_defence": 5})
        self.assertEqual((r["attack_min"], r["attack_max"], r["hit_min"], r["hit_max"], r["hits"]), (30, 40, 25, 35, 4))
        self.assertEqual(calc.estimate(3, 1, 0, 0, {"hp": 50, "magic_defence": 999})["hit_min"], 1)

    def test_translate(self):
        main = {"Item": datedit.LangFile(b"zts1e\tStick\rzts2e\tClub\rzts3e\t\r")}
        other = {"Item": datedit.LangFile(b"zts1e\tKij\r", "cp1250")}
        rows = translate.missing(main, other)
        self.assertEqual(rows, [("Item", "zts2e", "Club")])
        table = translate.to_csv(rows)
        res = translate.from_csv(table, other)
        self.assertEqual((res["done"], res["empty"]), (0, 1))
        res = translate.from_csv(table.replace("Club;", "Club;Pa\u0142ka"), other)
        self.assertEqual((res["done"], other["Item"].get("zts2e")), (1, "Pa\u0142ka"))
        self.assertEqual(translate.missing(main, other), [])
        other2 = {"Item": datedit.LangFile(b"zts1e\tKij\r", "cp1250")}
        self.assertEqual(translate.fill_from_main(rows, other2), (1, 0))
        self.assertTrue(translate.from_csv("a;b\n1;2", other)["bad"])

    def test_scripts(self):
        raw = b"# note\r\rscript 1 \t\r\t\r#first\r10\ttalk 9000\r20\tweb t01\r#30\tquest 5\r40\tquest 1500\r\rscript 2\r10\ttime 3\r~\r"
        t = scripts.Tutorial(raw)
        self.assertEqual(t.to_bytes(), raw)
        self.assertEqual([(s["script"], s["number"], s["command"], s["args"]) for s in t.steps()],
                         [(1, 10, "talk", "9000"), (1, 20, "web", "t01"), (1, 40, "quest", "1500"), (2, 10, "time", "3")])
        first = t.steps()[0]["line"]
        t.set_step(first, 10, "talk", "9001")
        t.insert_after(first, 11, "time", "2")
        self.assertIn(b"10\ttalk 9001\r11\ttime 2\r20\tweb t01", t.to_bytes())
        t.delete(first + 1)
        self.assertEqual(len(t.steps()), 4)
        araw = b"# Act Data\rData 1 1 1 10\rData 2 1 2 6\rend\r# Title\rA\t1\tzts1e\r~\r"
        a = scripts.Acts(araw)
        self.assertEqual((a.to_bytes(), a.titles(), a.parts()[1]["amount"]), (araw, {1: "zts1e"}, 6))
        a.set_part(a.parts()[0]["line"], 1, 1, 12)
        self.assertIn(b"Data 1 1 1 12\r", a.to_bytes())

    def test_site_and_kit(self):
        gd = {"items": {"1": {"name": "Stick", "price": 70, "icon": 3, "damage_min": 20, "description": "A stick"},
                        "2": {"name": "", "price": 1}},
              "monsters": {"5": {"name": "Rat", "level": 3, "hp": 100, "close_defence": 4,
                                 "drops": [{"item": 1, "chance_percent": 9.0, "amount": 2},
                                           {"item": 9, "chance_percent": 0.0, "amount": 0}]}}}
        data = site.collect(gd)
        self.assertEqual((len(data["items"]), data["items"][0]["stats"], data["monsters"][0]["drops"]),
                         (1, {"Price": 70, "Damage min": 20}, [[1, 9.0, 2]]))
        with tempfile.TemporaryDirectory() as d:
            res = site.build(os.path.join(d, "www"), "My <server>", data, {3: b"png"}.get)
            self.assertEqual(res, {"items": 1, "monsters": 1, "icons": 1})
            page = open(os.path.join(d, "www", "index.html"), encoding="utf-8").read()
            self.assertIn("My &lt;server&gt;", page)
            self.assertNotIn("__TITLE__", page)
            self.assertTrue(open(os.path.join(d, "www", "data.js"), encoding="utf-8").read().startswith("const DATA = {"))
            self.assertTrue(os.path.isfile(os.path.join(d, "www", "icons", "3.png")))
            # player kit
            root = os.path.join(d, "game")
            os.makedirs(os.path.join(root, "NostaleData"))
            cur = os.path.join(root, "EWSF.EWS")
            with open(cur, "wb") as f:
                f.write(b"A" * 10 + b"ZZ" + b"A" * 52)
            with open(cur + ".bak", "wb") as f:
                f.write(b"A" * 64)
            pack = os.path.join(d, "m.ntmod")
            modpack.create(modpack.find_pairs(root), pack, "RG Mod", "RG", "Makes it better.")
            info = modpack.describe(pack)
            self.assertEqual((info["name"], info["description"]), ("RG Mod", "Makes it better."))
            files = modpack.make_kit(pack, os.path.join(d, "kit"))
            self.assertEqual(files, ["m.ntmod", "Install mod.bat", "README.txt"])
            self.assertIn('--apply "m.ntmod"', open(os.path.join(d, "kit", "Install mod.bat")).read())
            self.assertIn("Makes it better.", open(os.path.join(d, "kit", "README.txt"), encoding="utf-8").read())

    def test_plugins(self):
        class App:
            tools = []

            def add_tool(self, label, fn):
                self.tools.append(label)
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "plugins"))
            with open(os.path.join(d, "plugins", "good.py"), "w") as f:
                f.write("def register(app):\n    app.add_tool('Hello', lambda: None)\n")
            with open(os.path.join(d, "plugins", "bad.py"), "w") as f:
                f.write("x = 1\n")
            import contextlib
            import io
            app = App()
            with contextlib.redirect_stderr(io.StringIO()):
                res = dict(plugins.load_all(app, d))
            self.assertEqual((res["good.py"], app.tools), ("ok", ["Hello"]))
            self.assertTrue(res["bad.py"].startswith("AttributeError"))


if __name__ == "__main__":
    unittest.main()


def test_sound_pack_and_music_detection(tmp_path):
    import struct
    from nostale_tools import sounds
    wavs = [b"RIFF" + struct.pack("<I", 4 + n) + b"WAVE" + bytes(n) for n in (10, 30)]
    names = ["\ubc84\ud2bc.1.wav".encode("euc-kr"), b"yeti_hurt.3018.wav"]
    head = bytes([16]) + b"DelDX Pack File " + bytes(3) + struct.pack("<II", 10, 2)
    offset = len(head) + 2 * 76
    table = b""
    for name, wav in zip(names, wavs):
        table += bytes([len(name)]) + name.ljust(67, b"\0") + struct.pack("<II", offset, len(wav))
        offset += len(wav)
    pck = tmp_path / "snd.pck"
    pck.write_bytes(head + table + b"".join(wavs))
    pack = sounds.Pack(str(pck))
    assert [(e[1], e[3]) for e in pack.entries] == [(1, len(wavs[0])), (3018, len(wavs[1]))]
    assert pack.data(1) == wavs[1] and pack.file_name(1) == "sound_3018.wav"
    assert pack.extract_all(str(tmp_path / "out")) == 2
    new = b"RIFF" + struct.pack("<I", 4 + 50) + b"WAVE" + bytes(range(50))
    pack.replace({0: new})
    again = sounds.Pack(str(pck))
    assert again.data(0) == new and again.data(1) == wavs[1] and [e[1] for e in again.entries] == [1, 3018]
    try:
        pack.replace({1: b"ID3 not a wav"})
        raise AssertionError("an mp3 must be refused")
    except ValueError:
        pass
    music = tmp_path / "BGM (1).30000"
    music.write_bytes(b"ID3\x03\x00" + bytes(20))
    assert sounds.kind_of(str(music)) == "mp3" and sounds.kind_of(str(pck)) == ""


def test_whole_character_from_layers(tmp_path):
    import struct
    from nostale_tools import sprites, zlibnos
    red, blue = bytes([255, 0, 0, 255]), bytes([0, 0, 255, 255])
    body = zlibnos.encode_frames([(1, 1, 0, 0, red)])
    hat = zlibnos.encode_frames([(1, 1, 0, 1, blue)])           # hot spot one lower = drawn one pixel higher
    index = b"CCINF V1.20".ljust(0x19, b"\0") + struct.pack("<i", 1) + struct.pack("<4i", 7, 100, 0, 0)
    index += bytes([0]) + bytes([2]) + struct.pack("<Hi", 0, 200) + struct.pack("<Hi", 1, 201) + bytes(5)
    (tmp_path / "NSpnData.NOS").write_bytes(index)
    e = sprites.read_index(str(tmp_path / "NSpnData.NOS"))[0]
    assert e["layers"][1] == [(0, 200), (1, 201)] and e["base"] == 100

    def entry(i, data):
        z = zlibnos.ZEntry(i, 0, 0, 0, True, b"")
        zlibnos.set_data(z, data)
        return z
    header = b"NT Data 14".ljust(zlibnos.HEADER_SIZE, b"\0")
    zlibnos.write_archive(str(tmp_path / "NSppData00.NOS"), header, [entry(100, body), entry(200, hat), entry(201, hat)])
    looks = sprites.Looks(str(tmp_path))
    assert looks.parts(7) == [100, 200] and looks.parts(7, {1: 1}) == [100, 201] and looks.parts(7, {1: -1}) == [100]
    w, h, x, y, px = looks.frames(7)[0]
    assert (w, h) == (1, 2) and px == blue + red


def test_patchguard_update_replaces_file_and_changes_go_back(tmp_path):
    """Save a change, let 'the launcher' write a newer original over it, find and re-apply the change."""
    import shutil
    from nostale_tools import datedit, history, nos, patchguard
    data_dir = tmp_path / "NostaleData"
    data_dir.mkdir()
    cache = str(tmp_path / "cache")
    (tmp_path / "gf_wrapper.dll").write_bytes(b"x")
    assert patchguard.launcher_files(str(data_dir)) == ["gf_wrapper.dll"]

    def write(path, text):
        nos.write_archive(str(path), [nos.Entry(name="_code_uk_Item.txt", number=0, is_dat=True,
                                                data=nos.encode(True, text.encode("cp1252")))], b"")
    v1 = "zts1e\tWooden Stick\rzts2e\tSword\r"
    v2 = "zts1e\tWooden Stick\rzts2e\tLong Sword\rzts3e\tSnow Sword\r"           # the update: 1 changed, 1 new
    arc = data_dir / "NSlangData_UK.NOS"
    write(arc, v1)
    shutil.copy2(arc, str(arc) + ".bak")
    old = list(nos.read_archive(str(arc)))
    write(arc, v1.replace("Wooden Stick", "RG Test Stick"))
    hist = str(tmp_path / "h.json")
    history.add(hist, arc.name, history.diff_entries(old, list(nos.read_archive(str(arc)))))
    patchguard.note_saved(cache, str(data_dir), str(arc))
    assert patchguard.replaced(cache, str(data_dir)) == []

    write(arc, v2)                                                                 # launcher repairs the file
    assert patchguard.replaced(cache, str(data_dir)) == [arc.name]
    assert patchguard.stale_backups(cache, str(data_dir)) == [str(arc) + ".bak"]
    assert patchguard.summary(patchguard.update_changes(str(data_dir), arc.name)) == {"new": 1, "changed": 1, "removed": 0}
    lang = datedit.LangFile(nos.decode(list(nos.read_archive(str(arc)))[0]))
    mine = patchguard.lost(hist, arc.name, lambda ch: lang)
    assert [(c["key"], st) for c, st in mine] == [("zts1e", "clean")]
    patchguard.reapply(mine[0][0], lang)
    assert lang.raw("zts1e").endswith("RG Test Stick") and lang.raw("zts3e").endswith("Snow Sword")
    assert patchguard.accept(cache, str(data_dir)) == [arc.name + ".bak"]
    assert patchguard.replaced(cache, str(data_dir)) == [] and not (tmp_path / "NostaleData" / (arc.name + ".bak")).exists()


def test_model_parse_gif_and_top_view():
    import struct
    from nostale_tools import gif, models

    # one square model, 2 x 2 units, lying flat, one texture
    pos = [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]
    data = struct.pack("<6f4f", -1, 0, -1, 1, 0, 1, 0, 0, 0, 1.5) + bytes(12) + struct.pack("<H", 4)
    data += b"".join(struct.pack("<3f", *p) for p in pos)
    data += struct.pack("<8h", 0, 0, 32767, 0, 32767, 32767, 0, 32767) + bytes([0, 127, 0] * 4)
    data += struct.pack("<HH6H", 1, 6, 0, 1, 2, 2, 3, 0)
    data += struct.pack("<H3f4h3f", 1, 0, 0, 0, 0, 0, 0, 32767, 1, 1, 1) + bytes(6)
    data += struct.pack("<HiBH", 1, 828, 0, 0) + bytes(2)
    m = models.Model(data)
    assert len(m.pos) == 4 and m.groups == [(0, 1, 2, 2, 3, 0)] and m.textures() == {828}
    assert models.rotate((0, 0, 0, 32767), (1, 2, 3)) == (1, 2, 3)

    class Node:
        pos, quat, scale = (5.0, 0.0, 5.0), (0, 0, 0, 32767), 1.0

    class Scene:
        scene_bounds = (0, 0, 0, 10, 1, 10)
        def objects(self): return [(Node, [], [])]
        def model_key(self, n): return 7
    red = (2, 2, bytes([200, 10, 10, 255] * 4))
    w, h, px, origin = models.top_view(Scene(), lambda k: m, lambda t: red, ppu=2)
    assert (w, h, origin) == (21, 21, (0, 0))
    assert px[(10 * w + 10) * 4:(10 * w + 10) * 4 + 4] == bytes([200, 10, 10, 255])      # centre of the square
    assert px[:4] == bytes(4)                                                            # outside: empty

    frames = [bytes([255, 0, 0, 255, 0, 0, 0, 0]), bytes([0, 0, 0, 0, 0, 255, 0, 255])]
    g = gif.encode(2, 1, frames, 100, 2)
    assert g[:6] == b"GIF89a" and struct.unpack_from("<HH", g, 6) == (4, 2) and g[-1:] == b";"
    assert g.count(b"\x21\xF9\x04") == 2
    assert gif.sheet(2, 1, frames) == (4, 1, frames[0] + frames[1])


def test_model_views_obj_and_scene_diff(tmp_path):
    import struct
    from nostale_tools import maps, models
    pos = [(-1, 0, -1), (1, 0, -1), (1, 2, 1), (-1, 2, 1)]
    data = struct.pack("<6f4f", -1, 0, -1, 1, 2, 1, 0, 1, 0, 1.7) + bytes(12) + struct.pack("<H", 4)
    data += b"".join(struct.pack("<3f", *p) for p in pos)
    data += struct.pack("<8h", 0, 0, 32767, 0, 32767, 32767, 0, 32767) + bytes([0, 127, 0] * 4)
    data += struct.pack("<HH6H", 1, 6, 0, 1, 2, 2, 3, 0)
    data += struct.pack("<H3f4h3f", 1, 0, 0, 0, 0, 0, 0, 32767, 1, 1, 1) + bytes(6)
    data += struct.pack("<HiBH", 1, 5, 0, 0) + bytes(2)
    m = models.Model(data)
    assert len(list(models.triangles(m))) == 2 and models.shape_of(m) == "large"
    w, h, px = models.render(m, 0.0, 0.0, 32, lambda t: (1, 1, bytes([9, 8, 7, 255])))
    r, g, b, a = px[(16 * 32 + 16) * 4:(16 * 32 + 16) * 4 + 4]            # 9, 8, 7 with light and shade
    assert (w, h) == (32, 32) and a == 255 and 9 >= r >= g >= b >= 4
    shapes = models.outline(m, 0.3, 0.4, 100)
    assert len(shapes) == 2 and len(shapes[0][1]) == 6 and shapes[0][2].startswith("#")
    res = models.write_obj(str(tmp_path / "a.obj"), [("one", m, lambda p: (p[0] + 10, p[1], p[2]))],
                           lambda t: (1, 1, bytes([9, 8, 7, 255])), lambda w, h, p: b"PNG")
    text = (tmp_path / "a.obj").read_text()
    assert res == {"vertices": 6, "triangles": 2, "textures": 1} and "v 9.0000 0.0000 -1.0000" in text
    assert "map_Kd a_tex_5.png" in (tmp_path / "a.mtl").read_text() and (tmp_path / "a_tex_5.png").read_bytes() == b"PNG"

    class N:
        def __init__(self, x, z): self.pos = [x, 0.0, z]

    class S:
        def __init__(self, objs): self._o = objs
        def objects(self): return [(n, [], []) for n, _ in self._o]
        def model_key(self, n): return dict((id(a), k) for a, k in self._o)[id(n)]
    a = S([(N(1, 1), 7), (N(2, 2), 7), (N(3, 3), 8)])
    b = S([(N(1, 1), 7), (N(2.5, 2), 7), (N(3, 3), 8), (N(9, 9), 8)])
    d = maps.diff_scenes(a, b)
    assert d["same"] == 2 and sorted(d["added"]) == [(7, 2.5, 2), (8, 9, 9)] and d["removed"] == [(7, 2, 2)]


def test_pixels_look_numbers_and_animation_order():
    from nostale_tools import pixels, sprites
    red = bytes([255, 0, 0, 255])
    assert pixels.recolor(red + bytes(4), 120) == bytes([0, 255, 0, 255]) + bytes(4)        # red -> green, hole kept
    assert pixels.recolor(red, 0) == red
    w, h, px = pixels.scale2x(2, 2, red + bytes(4) + bytes(4) + red)
    assert (w, h, len(px)) == (4, 4, 64) and px[:4] == red and px[-4:] == red
    assert sprites.split_id(0x66802801)["morph"] == 0x66 and sprites.split_id(0x66802801)["gender"] == 1
    assert sprites.split_id(65538) == {"dir": 2, "pose": 0, "model": 1, "class": 1, "gender": 0, "morph": 0}
    assert sprites.split_id(40239362, False) == {"dir": 2, "pose": 1, "model": 614}
    assert sprites.model_label(1) == "Swordsman · 1" and sprites.model_label(128) == "Adventurer · 2"
    old = bytes([3, 0x80, 0, 9, 1, 9, 2, 9])
    assert sprites.animation(old) == ([0, 1, 2], True)
    assert sprites.write_animation([0, 1, 2], True, old) == old
    new = sprites.write_animation([2, 2], False, old)
    assert sprites.animation(new) == ([2, 2], False) and new[3] == 9
    assert sprites.SLOT_LAYER["14"] == 2 and sprites.SLOT_LAYER["0"] == 5


def test_wav_trim_volume_and_sounds_in_mod_pack(tmp_path):
    import struct
    from nostale_tools import modpack, sounds

    def wav(samples, rate=1000):
        body = struct.pack(f"<{len(samples)}h", *samples)
        return (b"RIFF" + struct.pack("<I", 36 + len(body)) + b"WAVE" + b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate,
                rate * 2, 2, 16) + b"data" + struct.pack("<I", len(body)) + body)
    loud, quiet = wav([8000, -8000] * 500), wav([800, -800] * 1000)
    info = sounds.wav_info(quiet)
    assert info["rate"] == 1000 and abs(info["seconds"] - 2.0) < 1e-6 and info["pcm"]
    cut = sounds.trim(quiet, 0.5, 1.0)
    assert abs(sounds.wav_info(cut)["seconds"] - 0.5) < 1e-6 and cut[:4] == b"RIFF"
    assert abs(sounds.loudness(sounds.match_volume(quiet, loud)) - sounds.loudness(loud)) < 10
    assert sounds.match_volume(b"ID3", loud) == b"ID3"

    def pack_file(path, wavs):
        head = bytes([16]) + b"DelDX Pack File " + bytes(3) + struct.pack("<II", 10, len(wavs))
        off, table = len(head) + len(wavs) * 76, b""
        for i, w in enumerate(wavs):
            name = f"s.{i + 1}.wav".encode()
            table += bytes([len(name)]) + name.ljust(67, b"\0") + struct.pack("<II", off, len(w))
            off += len(w)
        path.write_bytes(head + table + b"".join(wavs))
    game = tmp_path / "game"
    wave = game / "NostaleData" / "wave"
    wave.mkdir(parents=True)
    pack_file(wave / "snd.pck.bak", [loud, quiet])
    pack_file(wave / "snd.pck", [loud, cut])
    (wave / "BGM (1).30000.bak").write_bytes(b"ID3old")
    (wave / "BGM (1).30000").write_bytes(b"ID3new music")
    pairs = modpack.find_pairs(str(game))
    assert sorted(p[0] for p in pairs) == ["NostaleData/wave/BGM (1).30000", "NostaleData/wave/snd.pck"]
    out = tmp_path / "mod.zip"
    summary = modpack.create(pairs, str(out))
    assert summary == {"NostaleData/wave/BGM (1).30000": "1 change", "NostaleData/wave/snd.pck": "1 change"}
    assert out.stat().st_size < 4000                                  # only the changed sound, not the pack
    other = tmp_path / "other" / "NostaleData" / "wave"
    other.mkdir(parents=True)
    pack_file(other / "snd.pck", [loud, quiet])
    (other / "BGM (1).30000").write_bytes(b"ID3old")
    modpack.apply(str(out), str(tmp_path / "other"))
    assert sounds.Pack(str(other / "snd.pck")).data(1) == cut and sounds.Pack(str(other / "snd.pck")).data(0) == loud
    assert (other / "BGM (1).30000").read_bytes() == b"ID3new music" and (other / "snd.pck.bak").exists()


def test_dbtools_filters_drops_texts_report():
    from nostale_tools import datedit, dbtools
    conds = dbtools.parse_filter("level>=50, damage_max > 500; name~sword")
    assert conds == [("level", ">=", "50"), ("damage_max", ">", "500"), ("name", "~", "sword")]
    assert dbtools.matches({"level": 60, "damage_max": 900}, "Long Sword", conds)
    assert not dbtools.matches({"level": 60, "damage_max": 100}, "Long Sword", conds)
    assert not dbtools.matches({"level": 60}, "Long Sword", conds)                 # field missing
    try:
        dbtools.parse_filter("level big")
        raise AssertionError("bad condition must be refused")
    except ValueError:
        pass
    dat = datedit.DatFile(b"\tVNUM\t1\r\tNAME\tzts1e\r\tITEM\t10\t50000\t2\t11\t90000\t1\t-1\t0\t0\r\tEND\r")
    assert dbtools.drops_of(dat, 1) == [(10, 50000, 2), (11, 90000, 1)]
    assert dbtools.drop_value(dat, 1, {10: 100, 11: 10}.get) == 0.5 * 2 * 100 + 0.9 * 10
    assert dbtools.scale_drops(dat, [1], 2.0) == 2 and dbtools.drops_of(dat, 1) == [(10, 100000, 2), (11, 100000, 1)]
    lang = datedit.LangFile(b"zts1e\tGood  name\rzts2e\tBroken [n text\rzts3e\tFine\rzts4e\tA very long name here\r")
    issues = {(k, p) for k, p, _ in dbtools.text_issues(lang, 12)}
    assert ("zts1e", "two spaces in a row") in issues and ("zts2e", "a [ ] bracket is not closed") in issues
    assert ("zts4e", "longer than 12 letters (21)") in issues and not any(k == "zts3e" for k, _ in issues)
    assert dbtools.replace_text(lang, "fine", "Great", dry=True) == ["zts3e"] and lang.get("zts3e") == "Fine"
    assert dbtools.replace_text(lang, "fine", "Great") == ["zts3e"] and lang.get("zts3e") == "Great"
    assert dbtools.replace_text(lang, "fine", "x", match_case=True) == []
    page = dbtools.report_html("Update", "intro", [("New items", [("n", "zts9e", "Snow <Sword>", "")]), ("Empty", [])])
    assert "Snow &lt;Sword&gt;" in page and "Empty" not in page and "New items" in page


def test_mod_pack_uninstall_conflicts_fingerprint_page(tmp_path):
    import shutil
    from nostale_tools import modpack, nos

    def client(root, text):
        d = root / "NostaleData"
        d.mkdir(parents=True, exist_ok=True)
        nos.write_archive(str(d / "NSlangData_UK.NOS"), [nos.Entry(0, "_code_uk_Item.txt", True,
                                                                  nos.encode(True, text.encode("cp1252")))], b"")
        return d / "NSlangData_UK.NOS"
    base = "zts1e\tStick\rzts2e\tSword\rzts3e\tBow\r"

    def make(name, text):
        root = tmp_path / name
        arc = client(root, base)
        shutil.copy2(arc, str(arc) + ".bak")
        client(root, text)
        out = tmp_path / f"{name}.zip"
        modpack.create(modpack.find_pairs(str(root)), str(out), name=name, description="line one\nline two")
        return str(out)
    a = make("a", base.replace("Stick", "Big Stick"))
    b = make("b", base.replace("Stick", "Small Stick").replace("Bow", "Long Bow"))
    c = make("c", base.replace("Sword", "Blade"))
    assert modpack.touched(a) == {"NostaleData/NSlangData_UK.NOS": {("line", "_code_uk_Item.txt", "zts1e")}}
    assert modpack.conflicts([a, b, c]) == [("a.zip", "b.zip", "NostaleData/NSlangData_UK.NOS",
                                             ("line", "_code_uk_Item.txt", "zts1e"))]
    assert modpack.conflicts([a, c]) == []
    assert modpack.fingerprint(a) == modpack.fingerprint(a) and modpack.fingerprint(a) != modpack.fingerprint(b)
    html = modpack.page(a)
    assert "<h1>a</h1>" in html and modpack.fingerprint(a) in html and "line one<br>line two" in html
    game = tmp_path / "game"
    arc = client(game, base)
    original = arc.read_bytes()
    modpack.apply(a, str(game))
    assert arc.read_bytes() != original and (game / "NostaleData" / "NSlangData_UK.NOS.bak").exists()
    assert modpack.uninstall(a, str(game)) == {"NostaleData/NSlangData_UK.NOS": "original put back"}
    assert arc.read_bytes() == original and not (game / "NostaleData" / "NSlangData_UK.NOS.bak").exists()
    assert modpack.uninstall(a, str(game)) == {"NostaleData/NSlangData_UK.NOS": "no .bak - left as it is"}


def test_version_compare():
    from nostale_tools.extras import newer
    assert newer("v3.10.0", "3.9.2") and newer("3.6.1", "3.6.0") and not newer("v3.6.0", "3.6.0")
    assert not newer("", "3.6.0") and not newer("v3.5.9", "3.6.0")


def test_xp_table_server_compare_and_pack_update(tmp_path):
    import shutil
    from nostale_tools import calc, modpack, nos, server
    assert calc.XP[:3] == [300, 840, 1800] and len(calc.XP) == 99 and calc.XP[-1] > calc.XP[-2]
    assert calc.xp_penalty(30, 28) == 1.0 and calc.xp_penalty(30, 23) == 0.7 and calc.xp_penalty(50, 1) == 0.1
    assert calc.kills_per_level(100, 5, [1, 2]) == [(1, 300, 3), (2, 840, 9)]
    dump = ('INSERT INTO "Item" ("ItemId","VNum","Price") VALUES (1,1,70),(2,2,400),(3,99999,1);\n'
            'INSERT INTO [NpcMonster] ([NpcMonsterVNum],[Name]) VALUES (1,\'a\'),(2,\'b\');\n')
    got = server.sql_numbers(dump)
    assert got["items"] == {1, 2, 99999} and got["monsters"] == {1, 2} and not got["maps"]
    res = server.compare({"items": {1, 2, 3}, "monsters": {1, 2}, "maps": {1}}, got)
    assert res["items"] == {"only_client": [3], "only_server": [99999], "both": 2} and "maps" not in res

    def client(root, text):
        d = root / "NostaleData"
        d.mkdir(parents=True, exist_ok=True)
        nos.write_archive(str(d / "NSlangData_UK.NOS"), [nos.Entry(0, "_code_uk_Item.txt", True,
                                                                  nos.encode(True, text.encode("cp1252")))], b"")
        return d / "NSlangData_UK.NOS"
    base = "zts1e\tStick\rzts2e\tSword\rzts3e\tBow\r"

    def make(name, text):
        root = tmp_path / name
        arc = client(root, base)
        shutil.copy2(arc, str(arc) + ".bak")
        client(root, text)
        modpack.create(modpack.find_pairs(str(root)), str(tmp_path / f"{name}.zip"), name=name)
        return str(tmp_path / f"{name}.zip")
    v1 = make("v1", base.replace("Stick", "Big Stick"))
    v2 = make("v2", base.replace("Stick", "Big Stick").replace("Bow", "Long Bow"))
    assert modpack.make_update(v1, v2, str(tmp_path / "up.zip")) == {"NostaleData/NSlangData_UK.NOS": 1}
    assert modpack.touched(str(tmp_path / "up.zip")) == {"NostaleData/NSlangData_UK.NOS": {("line", "_code_uk_Item.txt", "zts3e")}}
    assert modpack.make_update(v1, v1, str(tmp_path / "none.zip")) == {}
    game = tmp_path / "game"
    arc = client(game, base)
    modpack.apply(v1, str(game))
    modpack.apply(str(tmp_path / "up.zip"), str(game))
    text = nos.decode(list(nos.read_archive(str(arc)))[0]).decode("cp1252")
    assert "Big Stick" in text and "Long Bow" in text


def test_analysis_and_xlsx(tmp_path):
    from nostale_tools import analysis, xlsx
    t = analysis.upgrade_table()
    assert len(t) == 13 and t[0]["attempts"] == 1 and t[2]["reach"] == 0.9 and t[12]["gem"] == "Dimensional force"
    assert abs(t[7]["attempts"] - 12.5) < 1e-9 and t[7]["fail"] == 92
    items = {"1": {"type": "Weapon"}, "2": {"type": "Armor"}, "3": {"type": "Weapon"}, "4": {"type": "Potion"}}
    world = {"npcs": [{"vnum": 9, "shop": {"items": [2]}}], "recipes": [], "monsters": [{"vnum": 7}]}
    assert analysis.unobtainable(items, {7: [1]}, world) == [3]
    assert analysis.monsters_not_placed({"7": {}, "8": {}, "9": {}}, world) == [8]
    chains, broken = analysis.quest_chains({1: 2, 2: 3, 3: -1, 5: 6, 6: 99, 7: -1})
    assert chains == [[1, 2, 3], [5, 6]] and broken == [(6, 99)]
    g = analysis.portal_graph({"portals": [{"map": 1, "to_map": 2}, {"map": 2, "to_map": 1}, {"map": 2, "to_map": 3},
                                           {"map": 4, "to_map": 1}]})
    assert analysis.unreachable(g, 1) == [4] and analysis.one_way(g) == [(2, 3), (4, 1)]
    assert len(analysis.layout(list(g), 100, 100)) == 4
    assert analysis.same_as_english({"a": "Sword", "b": "Bow", "c": "123"}, {"a": "Sword", "b": "Łuk", "c": "123"}) == ["a"]
    gl = analysis.parse_glossary("Act 4 = Akt 4\nbad line\nNosVille ; NosVille")
    assert gl == {"Act 4": "Akt 4", "NosVille": "NosVille"}
    assert analysis.glossary_misses(gl, {"k": "Go to Act 4"}, {"k": "Idź do Aktu 4"}) == [("k", "Act 4", "Akt 4")]
    assert analysis.glossary_misses({"Act": "Akt"}, {"k": "No impact", "j": "Act now"}, {"k": "x", "j": "y"}) == [("j", "Act", "Akt")]
    p = str(tmp_path / "t.xlsx")
    xlsx.write(p, [("Items", ["vnum", "name"], [[1, "Wooden <Stick> & co"], ["2", "Łuk"]]), ("Mon/sters", ["a"], [])])
    back = xlsx.read(p)
    assert back == {"Items": [["vnum", "name"], ["1", "Wooden <Stick> & co"], ["2", "Łuk"]], "Mon_sters": [["a"]]}


def test_cells_under_objects_and_heat():
    from nostale_tools import maps
    import struct
    cells = maps.Cells(struct.pack("<hh", 10, 10) + bytes(100))
    objs = [((0, 0, 0, 2, 3, 2), "large"), ((3, 0, 3, 4, 5, 4), "tall"), ((0, 0, 0, 5, 0.1, 5), "flat")]
    where = maps.cells_under(objs, None, 10, 10)
    assert (2, 2) in where and (7, 7) in where and (0, 0) not in where and (9, 9) not in where
    n = maps.block_cells(cells, where, dry=True)
    assert n == len(where) and not cells.changed
    assert maps.block_cells(cells, where) == n and cells.changed and maps.block_cells(cells, where) == 0
    g = maps.heat([(1, 1), (2, 2), (9, 9)], 16, 16, 8)
    assert g == [[2, 0], [0, 1]]


def test_difficulty_quests_economy_shops_bestiary():
    from nostale_tools import analysis
    mons = {"1": {"vnum": 1, "level": 1, "hp": 100, "xp": 60, "damage_min": 5, "damage_max": 7, "close_defence": 3,
                  "drops": [{"item": 1046, "chance_percent": 50, "amount": 10}, {"item": 2, "chance_percent": 10, "amount": 1}]},
            "2": {"vnum": 2, "level": 1, "hp": 300, "xp": 60, "boss": True}}
    items = {"2": {"price": 100}, "3": {"price": 0}}
    d = analysis.difficulty(mons)
    assert d == [{"level": 1, "monsters": 1, "hp": 100, "damage": 6, "defence": 3, "xp": 60, "kills": 5}]
    assert analysis.quest_goal_problems({5: (1, 1), 6: (1, 9), 7: (4, 3), 8: (4, 8), 9: (12, 77)}, {1}, {3}) == \
        [(6, 1, 9, "monster"), (8, 4, 8, "item")]
    assert analysis.gold_per_kill(mons["1"]) == 5
    assert analysis.economy(mons, items) == [{"levels": "1-10", "monsters": 1, "gold": 5.0, "items_worth": 10.0}]
    w = {"npcs": [{"map": 1, "shop": {"items": [2, 3, 3, 9]}}]}
    assert analysis.shop_problems(w, items) == [(1, 1, 3, "price 0"), (1, 1, 3, "price 0"), (1, 1, 3, "twice"),
                                                (1, 1, 9, "missing")]
    page = analysis.bestiary_html([mons["1"]], lambda v: "Kliff", lambda v: "Gold" if v == 1046 else "Wood", {1: [1, 2]})
    assert "Kliff" in page and "<b>Maps</b> 1, 2" in page and "50 %" in page


def test_program_news_and_private_paths():
    import os
    from nostale_tools import extras as gp
    old = dict(gp.WHATS_NEW)
    gp.WHATS_NEW.clear()
    gp.WHATS_NEW.update({"3.10.0": ["a"], "3.9.0": ["b"], "3.11.0": ["c"]})
    try:
        assert [v for v, _ in gp.news_since("3.9.0")] == ["3.11.0", "3.10.0"]
        assert gp.news_since("3.11.0") == []
    finally:
        gp.WHATS_NEW.clear()
        gp.WHATS_NEW.update(old)
    home = os.path.expanduser("~")
    assert home not in gp.private(f"File {home}/x.py, line 3") and "~/x.py" in gp.private(f"{home}/x.py")


def test_reach_from_portals():
    from nostale_tools import maps
    import struct
    # 5 x 3: a wall in column 2 cuts the right side off
    g = bytes([0, 0, 1, 0, 0,
               0, 0, 1, 0, 0,
               0, 0, 1, 0, 0])
    c = maps.Cells(struct.pack("<hh", 5, 3) + g)
    mask, lost, bad = maps.reach_report(c, [(0, 0)], [("monster", 4, 1), ("npc", 2, 0), ("monster", 1, 2)])
    assert lost == 6 and mask[0] and not mask[4]
    assert bad == [("monster", 4, 1, "cut off"), ("npc", 2, 0, "blocked")]


def test_spawn_zone_and_bosses():
    from nostale_tools import maps, world
    import struct
    c = maps.Cells(struct.pack("<hh", 4, 4) + bytes([1, 0, 0, 0] * 4))
    got = world.spawn_zone(c, 3, (0, 0, 3, 3), 24, 20, seed=1, taken={(1, 1)})
    assert len(got) == 11 and len({(m["x"], m["y"]) for m in got}) == 11
    assert all(m["x"] > 0 and m["map"] == 3 and m["vnum"] == 24 for m in got) and (1, 1) not in {(m["x"], m["y"]) for m in got}
    b = world.bosses({"1": {"boss": True, "level": 50, "hp": 9}, "2": {"level": 3}}, {"monsters": [world.monster(5, 1, 1, 1)]})
    assert b == [(1, 50, 9, [5])]


def test_client_texts():
    from nostale_tools import clienttext
    raw = "0\x0bInfo\r1\x0bOk\r2\x0bPrzerwij\r\r".encode("cp1250")
    c = clienttext.ConstStrings(raw, "pl")
    assert c.items() == [("0", "Info"), ("1", "Ok"), ("2", "Przerwij")] and c.to_bytes() == raw
    assert c.set("2", "Przerwać") and c.get("2") == "Przerwać" and c.changed
    assert not c.set("1", "日本")          # not in the Polish code page: refused, nothing changed
    assert c.get("1") == "Ok"
    assert c.set("9", "Nowy")
    assert c.to_bytes() == "0\x0bInfo\r1\x0bOk\r2\x0bPrzerwać\r9\x0bNowy\r\r".encode("cp1250")
    assert clienttext.ConstStrings(c.to_bytes(), "pl").get("9") == "Nowy"


def test_client_text_marks():
    from nostale_tools.clienttext import marks_ok
    assert marks_ok("Gold: %d (%s)", "Złoto: %s (%d)") and marks_ok("{0} won", "{0} wygrał")
    assert not marks_ok("Gold: %d", "Złoto") and not marks_ok("{0}", "{1}")


def test_relevel_and_snapshot(tmp_path):
    from nostale_tools import analysis, snapshot
    mons = {"1": {"level": 10, "hp": 100, "xp": 600}, "2": {"level": 10, "hp": 300, "xp": 600},
            "3": {"level": 20, "hp": 400, "xp": 1400}, "4": {"level": 20, "hp": 400, "xp": 1400, "boss": True}}
    med = analysis.level_medians(mons, ("hp", "xp"))
    assert med == {10: {"hp": 200, "xp": 600}, 20: {"hp": 400, "xp": 1400}}
    new = analysis.relevel({"hp": 300, "xp": 600, "damage_min": 9, "damage_max": 5}, 10, 19, med)
    assert new["level"] == 19 and new["hp"] == 600 and new["xp"] == 1400 and new["damage_min"] == 5
    game = tmp_path / "NostaleData"
    game.mkdir()
    (game / "NSgtdData.NOS").write_bytes(b"one")
    (game / "Big.NOS").write_bytes(b"x")
    (game / "notes.txt").write_text("no")
    store = tmp_path / "snaps"
    old, snapshot.SMALL = snapshot.SMALL, 2
    try:
        info = snapshot.take(str(game), str(store), "before test")
    finally:
        snapshot.SMALL = old
    assert list(info["files"]) == ["Big.NOS"]                       # 3 bytes is "too big" here
    (game / "NSgtdData.NOS.bak").write_bytes(b"one")
    info = snapshot.take(str(game), str(store), "second")
    assert set(info["files"]) == {"Big.NOS", "NSgtdData.NOS"}
    (game / "NSgtdData.NOS").write_bytes(b"changed")
    got = snapshot.listing(str(store))
    assert len(got) >= 1 and got[0]["note"] in ("second", "before test")
    snap = next(s for s in got if s["note"] == "second")
    assert snapshot.restore(snap, str(game)) and (game / "NSgtdData.NOS").read_bytes() == b"one"
    snapshot.remove(snap)
    assert all(s["note"] != "second" for s in snapshot.listing(str(store)))


def test_edit2_helpers():
    from nostale_tools.extras import parse_numbers, picture_number
    assert parse_numbers("4, 5 10-12;5") == [4, 5, 10, 11, 12]
    assert picture_number("icon_1234.png") == 1234 and picture_number("1234 - sword.png") == 1234
    assert picture_number("sword.png") is None


def test_typos():
    from nostale_tools import typos
    assert typos.distance1("swrod", "sword") and typos.distance1("swords", "sword") and not typos.distance1("abc", "abc")
    texts = {f"k{i}": "A long Sword of power" for i in range(10)}
    texts["bad"] = "A long Swrod of power"
    texts["plural"] = "Two Swords"
    got = typos.find(texts)
    assert ("swrod", "sword", "bad", 10) in got and all(r[0] != "swords" for r in got)


def test_rotate_cells_and_points():
    from nostale_tools import maps
    import struct
    c = maps.Cells(struct.pack("<hh", 3, 2) + bytes([1, 2, 3, 4, 5, 6]))
    r1 = maps.rotate_cells(c, 1)
    assert (r1.w, r1.h) == (2, 3) and bytes(r1.cells) == bytes([4, 1, 5, 2, 6, 3])
    assert bytes(maps.rotate_cells(c, 2).cells) == bytes([6, 5, 4, 3, 2, 1])
    assert bytes(maps.rotate_cells(maps.rotate_cells(c, 1), 3).cells) == bytes(c.cells)
    # cell (0,0) top-left goes to the top-right after a clockwise turn: same rule for world points
    assert maps.turn_point(0.5, 0.5, 1.5, 1.0, 1) == (0.5, 0.5) and maps.turn_point(1.5, 0, 1.5, 1.0, 1) == (1.0, 1.5)
    e = maps.empty_cells(4, 2)
    assert e.to_bytes() == struct.pack("<hh", 4, 2) + bytes(8)


def test_cells_cut_put():
    from nostale_tools import maps
    import struct
    a = maps.Cells(struct.pack("<hh", 3, 3) + bytes(range(9)))
    piece = maps.cells_cut(a, 2, 2, 1, 1)
    assert piece == (2, 2, bytes([4, 5, 7, 8]))
    b = maps.empty_cells(3, 3)
    assert maps.cells_put(b, piece, 2, 0) == 2 and bytes(b.cells) == bytes([0, 0, 4, 0, 0, 7, 0, 0, 0])


def test_flood():
    from nostale_tools import pixels
    px = bytearray([0, 0, 0, 255] * 4 + [9, 9, 9, 255] * 0)
    px[4:8] = bytes([1, 1, 1, 255])            # 2 x 2: one odd pixel
    assert pixels.flood(px, 2, 2, 0, 0, (255, 0, 0, 255)) == 3
    assert px[4:8] == bytes([1, 1, 1, 255]) and px[0:4] == bytes([255, 0, 0, 255])


def test_mt_marks(monkeypatch):
    from nostale_tools import mt
    t, found = mt.protect("Gold: %d[n]<pname> wins ^S{0}")
    assert found == ["%d", "[n]", "<pname>", "^S", "{0}"] and "%d" not in t
    assert mt.restore(t.replace("Gold", "Złoto"), found) == "Złoto: %d[n]<pname> wins ^S{0}"

    def fake(url, data, headers, timeout=60):
        import urllib.parse
        q = urllib.parse.parse_qs(data.decode())
        assert q["target_lang"] == ["PL"] and headers["Authorization"].endswith("k:fx")
        return {"translations": [{"text": x.upper()} for x in q["text"]]}
    monkeypatch.setattr(mt, "_post", fake)
    assert mt.translate(["sword %d"], "uk", "pl", "deepl", "k:fx") == ["SWORD %d"]


def test_paint_shapes():
    from nostale_tools import maps
    assert maps.shape_cells("line", 0, 0, 3, 0) == [(0, 0), (1, 0), (2, 0), (3, 0)]
    assert len(maps.shape_cells("rect", 2, 2, 0, 0)) == 9
    circ = maps.shape_cells("circle", 0, 0, 4, 4)
    assert (2, 2) in circ and (0, 0) not in circ
    c = maps.empty_cells(5, 5)
    assert maps.paint_shape(c, "rect", 1, 1, 2, 2, "block") == 4 and c.cells[6] & maps.BLOCKED


def test_selfupdate(tmp_path):
    import io
    from nostale_tools import selfupdate

    class R(io.BytesIO):
        headers = {"Content-Length": "1200000"}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    dest = tmp_path / "new.exe"
    seen = []
    n = selfupdate.download(str(dest), opener=lambda req, timeout: R(b"MZ" + b"x" * 1_199_998),
                            progress=lambda a, b: seen.append(a))
    assert n == 1_200_000 and dest.read_bytes()[:2] == b"MZ" and seen[-1] == n
    try:
        selfupdate.download(str(tmp_path / "bad.exe"), opener=lambda req, timeout: R(b"<html>"))
        assert False
    except ValueError:
        assert not (tmp_path / "bad.exe").exists()
    exe = tmp_path / "N ś.exe"
    exe.write_bytes(b"old")
    selfupdate.swap(str(exe), str(dest))
    assert exe.read_bytes()[:2] == b"MZ" and not dest.exists() and (tmp_path / "N ś.exe.old").read_bytes() == b"old"
    try:
        selfupdate.swap(str(exe), str(tmp_path / "missing.exe"))              # the running one stays when it fails
        assert False
    except OSError:
        assert exe.read_bytes()[:2] == b"MZ"
    selfupdate.clean(str(exe))
    assert [f.name for f in tmp_path.iterdir()] == ["N ś.exe"]


def test_recordfile():
    from nostale_tools import recordfile
    block = "#========\r\tVNUM\t77\t100\r\tNAME\tzts5e\r\tDESC\tzts6e\tzts5e\r#========"
    assert recordfile.text_keys(block) == ["zts5e", "zts6e"]
    out = recordfile.remap(block, {"zts5e": "zts900e", "zts6e": "zts901e"}, 1234)
    assert "VNUM\t1234\t100" in out and "zts900e" in out and "zts5e" not in out
    rec = {"kind": "item", "file": "Item.dat", "vnum": 77, "block": block, "texts": {"uk": {"zts5e": "Sword"}}}
    assert recordfile.read(recordfile.make([rec]))[0]["texts"]["uk"]["zts5e"] == "Sword"


def test_skill_bonus():
    from nostale_tools import calc
    eff = [[3, 1, 120, 0, 0], [3, 0, 30, 0, 0], [3, 3, 500, 0, 0], [7, 0, 50, 0, 0]]
    assert calc.skill_bonus(eff, "melee") == 150 and calc.skill_bonus(eff, "magic") == 530
    rows = calc.skill_table(1, 30, 50, 60, 150, [{"hp": 1000, "close_defence": 10}])
    assert rows[0][2] < rows[0][1]


def test_price_outliers():
    from nostale_tools import analysis
    items = {str(i): {"type": "Weapon", "level": 10, "price": 1000 + i} for i in range(6)}
    items["99"] = {"type": "Weapon", "level": 11, "price": 90000}
    items["98"] = {"type": "Weapon", "level": 12, "price": 50}
    got = analysis.price_outliers(items)
    assert [g[0] for g in got] == [99, 98] and got[0][4] == 1000


def test_gif_roundtrip():
    from nostale_tools import gif
    w, h = 5, 4
    f1 = bytes([255, 0, 0, 255] * 10 + [0, 0, 0, 0] * 10)
    f2 = bytes([0, 255, 0, 255] * 20)
    data = gif.encode(w, h, [f1, f2], 10)
    W, H, frames = gif.decode(data)
    assert (W, H, len(frames)) == (5, 4, 2)
    assert frames[0][:4] == bytes([255, 0, 0, 255]) and frames[0][-4:][3] == 0
    assert frames[1] == f2


def test_npctalk_graph():
    from nostale_tools import npctalk
    lines = ["% 6", "t zts1e", "s 0", "c zts2e", "b zts3e  . n_talk 1 0&@", "b zts4e  . shopping 7 0",
             "s 1", "c <img=5004>", "c zts5e", "b zts6e  . n_talk 100 0", "s 2", "c zts7e"]
    pages, edges = npctalk.graph(lines)
    assert pages[0]["texts"] == ["zts2e"] and pages[1]["tags"] == ["<img=5004>"]
    assert (0, "zts3e", "n_talk", 1) in edges and (0, "zts4e", "shopping", None) in edges
    assert npctalk.layers(pages, edges) == [[0], [1], [2]]


def test_modready():
    from nostale_tools import modready, datedit
    old = datedit.DatFile(ITEM_DAT)
    new = datedit.DatFile(ITEM_DAT)
    new.set(1, "VNUM", 3, 0)
    new.duplicate(2, 77)
    added, changed = modready.changed_records(old, new)
    assert added == ["77"] and changed == ["1"]
    uk = datedit.LangFile(b"zts3e\tStick\rzts5e\tClub\r")
    pl = datedit.LangFile(b"zts3e\tStick\r")
    rows = modready.check("item", new, ["1", "2"], {"uk": uk, "pl": pl}, icon_ids=set())
    groups = {(r["vnum"], r["group"]) for r in rows}
    assert ("1", "No price") in groups and ("1", "Not translated") in groups
    assert ("2", "Missing translation") in groups and any(r["fix"] for r in rows)
    assert modready.score(rows) in ("error", "warning")
    log = modready.changelog([("Items", [("77", "Iron Stick")], [("1", "Stick")])], "My mod 1.0")
    assert "- new: 77 Iron Stick" in log and "## Items" in log
    assert "Ready" in modready.page(rows, "t", {"a": 1}) or "Not ready" in modready.page(rows, "t", {})
    m = modready.check_maps([5, 6], {5: "Cave"}, {"portals": [{"to_map": 5}]}, {6: 0})
    assert {r["group"] for r in m} == {"No name", "No way in", "No walkable cells"}


def test_versions(tmp_path):
    from nostale_tools import versions, nos
    game = tmp_path / "NostaleData"
    game.mkdir()
    def write(text):
        nos.write_archive(str(game / "NSlangData_UK.NOS"), [nos.Entry(0, "_code_uk_Item.txt", True,
                                                                     nos.encode_dat(text))])
    write(b"zts1e\tSword\r")
    store = tmp_path / "v"
    a = versions.take(str(game), str(store), "first")
    assert a and versions.take(str(game), str(store)) is None          # same files: nothing new
    write(b"zts1e\tBig Sword\rzts2e\tShield\r")
    import time; time.sleep(1.1)
    b = versions.take(str(game), str(store), "update")
    assert b and [v["note"] for v in versions.listing(str(store))] == ["update", "first"]
    rows = versions.diff(a["path"], b["path"])
    assert {(r["key"], r["old"] is None) for r in rows} == {("zts1e", False), ("zts2e", True)}


def test_itemtools():
    from nostale_tools import itemtools as it, datedit
    base = {"type": "Weapon", "slot": "Main weapon", "classes": ["Mage"]}
    items = {str(n): dict(base, level=n * 10, damage_min=n * 100, damage_max=n * 120, price=n * n * 1000)
             for n in range(1, 9)}
    new = it.for_level(items, items["2"], 40)
    assert new["level"] == 40 and abs(new["damage_max"] - 480) <= 2 and 15900 <= new["price"] <= 16100
    assert it.levels(10, 90, 9) == list(range(10, 91, 10)) and it.levels(5, 5, 4) == [5]
    up = it.upgrade_rows({"damage_min": 100, "damage_max": 200})
    assert up[0]["damage_max"] == 200 and up[10]["damage_max"] == 600 and len(up) == 11
    page = it.card_page("A </script> B", "x", [("Level", "5")])
    assert "A </script> B" not in page.split("const D=")[1]
    dat = datedit.DatFile(b"\tVNUM\t1\r\tITEM\t" + b"\t".join([b"50\t10000\t1"] + [b"-1\t0\t0"] * 19) + b"\r"
                          b"\tSKILL\t" + b"\t".join([b"0"] * 15) + b"\r\tVNUM\t2\r\tITEM\t"
                          + b"\t".join([b"-1\t0\t0"] * 20) + b"\r")
    assert it.item_drop(dat, 50, "multiply", 2, dry=True) == [(1, 10.0, 20.0)] and not dat.changed
    assert it.item_drop(dat, 50, "multiply", 20) == [(1, 10.0, 100.0)]
    assert it.item_drop(dat, 50, "add", 5) == [(2, 0.0, 5)]
    assert [r[0] for r in it.item_drop(dat, 50, "remove")] == [1, 2] and not it.item_drop(dat, 50, "remove")
    it.set_monster_skills(dat, 1, it.parse_skills("200 50 2\n201 20"))
    assert it.monster_skills(dat, 1) == [(200, 50, 2), (201, 20, 0)]
    ms = {"24": {"level": 1, "hp": 10, "xp": 60, "respawn_seconds": 4.0,
                 "drops": [{"item": 50, "chance_percent": 50, "amount": 2}]}}
    w = {"monsters": [{"map": 1, "vnum": 24}] * 2 + [{"map": 2, "vnum": 24}]}
    f = it.farm(50, ms, w)
    assert [(r["map"], r["hour"]) for r in f] == [(1, 1800.0), (2, 900.0)]
    y = it.map_yield(ms, w, lambda i: 10)
    assert y[0]["map"] == 1 and y[0]["xp"] == 108000 and y[0]["gold"] == 18000
    r = it.fight(1, 10, {}, {"close_defence": 5}, {"hp": 100, "damage_min": 10, "damage_max": 20,
                                                   "attack_type": "Melee", "attack_cooldown_seconds": 1}, 1, 1)
    assert r["got_min"] == 5 and r["got_max"] == 15 and r["hits"] >= 1
    assert it.boss({"hp": 100, "damage_min": 10, "xp": 5}) == {"hp": 1000, "damage_min": 15, "xp": 40}


def test_boxes():
    import copy
    import pytest
    from nostale_tools import world
    prizes = world.box_from_text("30 : 2282 5\n0.5% : 1012 10 + 1030   # rare\n")
    assert prizes[1]["items"] == [{"item": 1012, "amount": 10}, {"item": 1030, "amount": 1}]
    assert world.box_from_text(world.box_to_text(prizes)) == prizes
    assert round(sum(world.box_chances(prizes)), 6) == 100
    for bad in ("2282 5", "0 : 5", "3 : x", "3 : 5 0"):
        with pytest.raises(ValueError):
            world.box_from_text(bad)
    w = copy.deepcopy(world.EMPTY)
    world.set_box(w, 185, prizes)
    sql = world.to_sql(w)
    assert sql.count('INTO "RollGeneratedItem"') == 3
    back, _ = world.from_sql(sql)
    assert [round(c, 4) for c in world.box_chances(back["boxes"][0]["prizes"])] == \
        [round(c, 4) for c in world.box_chances(prizes)]
    assert [p["items"] for p in back["boxes"][0]["prizes"]] == [p["items"] for p in prizes]
    old, _ = world.from_sql('INSERT INTO RollGeneratedItem (OriginalItemVNum, Probability, ItemGeneratedVNum, '
                            'ItemGeneratedAmount) VALUES (185, 10, 5, 1), (185, 30, 6, 2);')
    assert [p["chance"] for p in old["boxes"][0]["prizes"]] == [10, 30]
    big = world.box_rows({"prizes": [{"chance": 90000, "items": [{"item": 1, "amount": 1}]}]})
    assert big[0][0] <= 32767
    assert sum(world.open_boxes(prizes, 1000, 1)) == 1000
    assert world.merge(copy.deepcopy(world.EMPTY), w) == 1
    assert world.problems(w, item_ids={185, 2282, 1012})
    world.set_box(w, 185, [])
    assert w["boxes"] == []


QUESTS = "".join(f"#=======\t \rBEGIN\rVNUM\t{v}\t{t}\t0\t{line}\t{need}\t-1\rLEVEL\t{lv}\t99\rTITLE\tzts1e\rDESC\tzts2e\r"
                 f"TALK\t-1\t-1\t-1\t-1\rTARGET\t100\t47\t1\rDATA\t{d}\rPRIZE\t-1\t-1\t-1\t-1\rLINK\t{link}\rEND\r\r"
                 for v, t, line, need, lv, d, link in (
                     (10, 1, 10, -1, 1, "24\t5\t5\t-1", 11), (11, 4, 10, 10, 5, "2000\t305\t10\t15", 12),
                     (12, 12, 10, 11, 9, "302\t-1\t-1\t-1", -1), (20, 19, -1, -1, 9, "5\t107\t175\t-1", -1),
                     (30, 12, -1, -1, 9, "302\t-1\t-1\t-1", "9999\t31\t32\t31\t33"),
                     (31, 12, -1, -1, 9, "302\t-1\t-1\t-1", -1), (32, 12, -1, -1, 9, "302\t-1\t-1\t-1", -1),
                     (33, 12, -1, -1, 9, "302\t-1\t-1\t-1", -1))).encode()


def test_quest_lines():
    import pytest
    from nostale_tools import questtools as qt, datedit, gameedit
    dat = datedit.DatFile(QUESTS)
    assert qt.lines(dat) == [[10, 11, 12], [30, 31, 32, 33]] and qt.links(dat, 30) == [31, 32, 33]
    _, v = gameedit.values("quest", dat, 10)
    assert (v["target_map"], v["target_x"], v["target_y"], v["needs_quest"]) == (1, 100, 47, -1)
    qt.insert_after(dat, 20, 10)
    assert qt.line_of(dat, 10) == [10, 20, 11, 12]
    for q, place in ((20, 11), (10, 12), (99, 10), (10, 10)):
        with pytest.raises(ValueError):
            qt.insert_after(dat, q, place)
    assert qt.take_out(dat, 20) == [10, 20] and qt.line_of(dat, 10) == [10, 11, 12] and qt.links(dat, 20) == []
    qt.take_out(dat, 31)
    assert qt.links(dat, 30) == [32, 33]
    for a, b in ((10, 50), (11, 51), (12, 52)):
        dat.duplicate(a, b)
    qt.relink(dat, {10: 50, 11: 51, 12: 52})
    assert qt.line_of(dat, 50) == [50, 51, 52] and dat.get(51, "VNUM", 6) == "50" and dat.get(51, "VNUM", 5) == "50"
    assert dat.get(11, "VNUM", 6) == "10"
    nm = lambda n: f"n{n}"
    assert qt.goal_text(1, (24, 5, 5, -1), nm, nm, nm) == "5 × n24"
    assert qt.goal_text(4, (2000, 305, 10, 15), nm, nm, nm) == "10 × n2000 → n305"
    assert qt.goal_text(17, (36, 2006, 2, 1000), nm, nm, nm) == "2 × n2006 ← n36"
    assert qt.goal_text(19, (5, 107, 175, -1), nm, nm, nm) == "n5 (107, 175)"
    cover = qt.level_cover({1: (1, 5), 2: (5, 9)}, 9)
    assert cover[0] == (1, 1, 1) and cover[4] == (5, 1, 2) and cover[1] == (2, 0, 1)


def test_dialog_text():
    import pytest
    from nostale_tools import questtools as qt, npctalk
    src = "Traveller\n[0]\nHello!\n> Who = 1\n> Goods = shop 3\n> Go = run 14\n> Bye = end\n[1]\nMe = you\n> Back = 0\n"
    d = qt.parse_dialog(src)
    assert d["title"] == "Traveller" and d["pages"][0]["buttons"][0] == ("Who", ". n_talk 1 0")
    keys = {}
    rows = qt.dialog_lines(5, d, lambda t: keys.setdefault(t, f"zts{len(keys) + 1}e"))
    assert rows[0] == "% 5" and rows[2] == "s 0" and any(r.endswith("  . shopping 3 0") for r in rows)
    text = {v: k for k, v in keys.items()}.get
    assert qt.check_dialog(rows[1:], text) == []
    assert qt.parse_dialog(qt.dialog_text(rows[1:], "Traveller", text)) == d
    talk = npctalk.TalkFile(("\r".join(rows) + "\r~\r").encode())
    assert talk.dialogs()[0][0] == 5
    bad = qt.check_dialog(["s 0", "c zts1e", "b zts2e  . n_talk 7 0", "s 1", "c zts9e"], lambda k: "" if k == "zts9e" else "x")
    assert {p for _, p, _ in bad} == {"a button opens a page that does not exist", "a line has no text",
                                      "no button opens this page"}
    for wrong in ("T\nHello", "T\n[0]\nHi\n> A = 5", "T\n[1]\nHi", "T\n[0]\nHi\n> A", "T\n[0]\n[0]\n", "T\n[x]", "T\n[0]"):
        with pytest.raises(ValueError):
            qt.parse_dialog(wrong)


def test_map_groups():
    import math
    from nostale_tools import maps
    assert maps.cells_mirror((2, 2, b"\1\2\3\4"), "x")[2] == b"\2\1\4\3"
    assert maps.cells_mirror((2, 2, b"\1\2\3\4"), "y")[2] == b"\3\4\1\2"

    class Fake(maps.Scene):
        def __init__(self):
            self.changed = False

        def _refit(self, n, chain):
            pass

    def node(x, z):
        n = maps.Node(1)
        n.geom = list(maps.GEOM.unpack(bytes(maps.GEOM.size)))
        n.geom[15:19] = [0, 0, 0, 32767]
        Fake().set_pos(n, [], x, 0, z)
        return n
    sc = Fake()
    a, b, c = node(0, 0), node(10, 2), node(3, 1)
    objs = [(a, []), (b, []), (c, [])]
    maps.line_up(sc, objs, "even")
    assert [round(n.pos[0]) for n in (a, b, c)] == [0, 10, 5]
    maps.line_up(sc, objs, "row")
    assert len({round(n.pos[2], 4) for n in (a, b, c)}) == 1
    maps.turn_group(sc, objs, 90)
    assert len({round(n.pos[0], 3) for n in (a, b, c)}) == 1 and abs(maps.heading(a) - 90) < 0.1
    sc.rotate_y(b, [], -40)
    maps.line_up(sc, objs, "facing")
    assert abs(maps.heading(b) - 90) < 0.2
    m = maps.node_from(maps.node_bytes(b))
    assert all(math.isclose(p, q, abs_tol=1e-4) for p, q in zip(m.pos, b.pos))


def test_plain_letters():
    from nostale_tools import datedit
    assert datedit.plain("Podróżnik łąka", "cp1252") == "Podróznik laka"
    assert datedit.plain("Podróżnik", "cp1250") == "Podróżnik" and datedit.plain("日", "cp1252") == "?"


def test_safety(tmp_path):
    from nostale_tools import safety
    from tests import fakegame
    data = fakegame.make(str(tmp_path / "game"))
    gtd, stu = os.path.join(data, "NSgtdData.NOS"), os.path.join(data, "NStuData.NOS")
    es = list(nos.read_archive(gtd))
    safety.verify(gtd, 0, es)
    kind, zs = zlibnos.read_archive(stu)
    safety.verify(stu, kind, zs)
    zlibnos.set_data(zs[0], b"other")
    es[0].data += b"x"
    for args in ((stu, kind, zs), (gtd, 0, es)):
        try:
            safety.verify(*args)
        except OSError:
            continue
        raise AssertionError("a wrong file was not noticed")
    folder = safety.store(str(tmp_path / "cache"), data)
    write = lambda path, target: open(target, "wb").write(open(path, "rb").read() + b"!")
    safety.keep(folder, [(gtd, safety.signature(gtd), 2, ["a", "b"])], write)
    info = safety.load(folder)
    assert info["files"][0]["same"] and open(info["files"][0]["copy"], "rb").read().endswith(b"!")
    open(gtd, "ab").write(b"?")
    assert not safety.load(folder)["files"][0]["same"]
    safety.drop(folder)
    assert safety.load(folder) is None
    assert safety.game_running('"NostaleClientX.exe","12","Console","1","900 K"\n')
    assert not safety.game_running('"explorer.exe","12","Console","1","900 K"\n')


def test_map3d_turns_and_new_objects():
    """An object turned by the program must turn the way the page and the game draw it (it once turned backwards)."""
    import math
    from nostale_tools import map3d
    from tests import fakegame
    sc = maps.Scene(fakegame.scene(1))
    node, sib, chain = map3d.new_node(sc, 777, (-1, 0, -2, 1, 3, 2), 10, 0, 12, 2.0)
    assert sc.model_key(node) == 777 and [round(v, 3) for v in node.pos] == [10, 0, 12] and node.scale == 2.0
    sc.rotate_y(node, chain, 90)
    row = map3d.obj_row(5, sc, node)
    qx, qy, qz, qw = row[6:10]
    assert abs(qx) < .001 and abs(qz) < .001 and abs(2 * math.atan2(qy, qw) - math.pi / 2) < .01   # +90 around y
    from nostale_tools import models
    x, y, z = models.rotate(node.quat, (1, 0, 0))
    assert abs(x) < .01 and abs(z + 1) < .01                         # and the same in the model code
    assert abs(maps.heading(node) - 90) < .1
    again = maps.Scene(sc.to_bytes())                                # the file keeps it
    assert any(again.model_key(t[0]) == 777 for t in again.objects())
    assert len(again.objects()) == 31


def test_map3d_server_is_private():
    import http.client
    from nostale_tools import map3d
    seen = []

    def ask(name, data):
        seen.append((name, data))
        if name == "bad":
            raise ValueError("no")
        if name == "none":
            raise KeyError(name)
        return "text/plain", b"hello"
    srv = map3d.Server(ask)
    try:
        def get(path, method="GET", body=None, **head):
            c = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=10)
            c.request(method, path, body, {k.capitalize(): v for k, v in head.items()})
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        root = f"/{srv.token}/"
        status, body, head = get(root)
        assert status == 200 and body == b"hello" and "default-src 'self'" in head["Content-Security-Policy"]
        n = len(seen)
        assert get("/")[0] == 404 and get("/wrong/")[0] == 404
        assert get(root, host="evil.example")[0] == 404                       # another name for this computer
        assert get(root + "op", "POST", b"{}", origin="http://evil.example")[0] == 403
        assert len(seen) == n                                                 # none of these reached the program
        assert get(root + "op", "POST", b'{"a":1}', origin=f"http://127.0.0.1:{srv.port}")[0] == 200
        assert seen[-1] == ("op", {"a": 1})
        assert get(root + "bad")[:2] == (400, b"no") and get(root + "none")[0] == 404
        assert get(root + "op", "POST", b"{oops")[0] == 400
    finally:
        srv.stop()


def test_effect_sentences():
    """BCard.dat + its texts -> what a record does, with the numbers as the game shows them."""
    from nostale_tools import datedit, effects
    rec = ["\tVNUM\t25\r", "\tNAME\tz1e\r", "\tDESC\t4 1\r", "\tLIST1-1\tz2e\r", "\tLIST1-2\tz3e\r", "\tLIST2-1\tz4e\r",
           "\tLIST2-2\tz5e\r"]
    bcard = datedit.DatFile(("".join(rec) + "#====\r").encode())
    texts = {"z1e": "Buffs", "z2e": "Has a %s%% chance of [%s].", "z3e": "%s%% to lose %s.", "z4e": "Speed is up by %s.",
             "z5e": "Speed is down by %s."}
    nm = effects.Names(bcard, type("Lang", (), {"get": staticmethod(lambda k: texts.get(k, ""))})())
    name = lambda kind, v: f"{kind} name"
    assert nm.say(effects.SKILL, (25, 0, 400, 28, 3), name) == "Has a 100% chance of [buff name (#7)]."
    assert nm.say(effects.SKILL, (25, 0, -200, 28, 3)) == "50% to lose #7."
    assert nm.say(effects.SIX, (25, 1, 30, 0, 41, 0)) == "30 %: Speed is up by 10 × lv."
    assert nm.say(effects.SIX, (25, 1, 0, 0, -20, 0)) == "Speed is down by 5."
    assert nm.say(effects.FIVE, (0, 0, 0, 0, 0)) == "" and nm.say(effects.FIVE, (9, 4, 0, 1, 0)) == ""
    assert [effects.value_text(effects.raw_value(7, m, lv)) for m, lv in ((0, 0), (1, 0), (0, 1))] == ["7", "7", "7 × lv"]
    assert [t[:3] for t in nm.templates()] == [(25, 0, False), (25, 0, True), (25, 1, False), (25, 1, True)]


def test_skill_owners_and_giving():
    from nostale_tools import datedit, skilltools

    def sk(v, kind, slot, cls, look):
        return (f"\tVNUM\t{v}\r\tNAME\tz{v}e\r\tTYPE\t{kind}\t{slot}\t{cls}\t0\t0\t0\r\tDATA\t0\t{look}" + "\t0" * 13 + "\r")
    dat = datedit.DatFile(("#====\r" + "#====\r".join([sk(1, 1, 0, 1, 0), sk(2, 1, 3, 33, 2), sk(3, 1, 0, 33, 2),
                                                        sk(4, 4, 0, 31, 0)]) + "#====\r").encode())
    assert skilltools.owners(dat) == {1: [1], 31: [4], 33: [3, 2]}
    assert skilltools.free_slots(dat, 33) == [1, 2, 4, 5, 6, 7, 8, 9, 10]
    skilltools.give_to(dat, 1, 33, 1)
    assert skilltools.owners(dat)[33] == [3, 1, 2] and dat.get(1, "DATA", 3) == "2"


def test_picture_tools(tmp_path):
    from nostale_tools import pictools as p
    r, g, b, o = b"\xff\0\0\xff", b"\0\xff\0\xff", b"\0\0\xff\xff", b"\0\0\0\0"
    assert p.mirror(2, 1, r + g) == (2, 1, g + r) and p.mirror(1, 2, r + g, up=True) == (1, 2, g + r)
    assert p.turn(2, 1, r + g) == (1, 2, r + g) and p.turn(1, 2, r + g) == (2, 1, g + r)
    pic = (3, 3, o * 4 + r + o * 4)
    assert p.trim(*pic) == (1, 1, r) and p.trim(1, 1, o) == (0, 0, b"")
    w, h, px = p.outline(1, 1, r)
    assert (w, h) == (3, 3) and px[16:20] == r and px[3] == 0 and px[7] == 255
    base = bytearray(b * 4)
    p.put(base, 2, 2, (2, 2, r * 4), 1, 1)                          # hangs over the edge
    assert bytes(base) == b * 3 + r
    p.put(base, 2, 2, (1, 1, b"\xff\0\0\x80"), 0, 0)
    assert 120 < base[0] < 136 and base[3] == 255
    w, h, px = p.smooth(2, 2, (r + o) * 2, 8, 8)
    assert all(px[i] >= 250 and px[i + 1] == 0 for i in range(0, len(px), 4) if px[i + 3] > 8)     # no dark fringe
    assert p.smooth(8, 8, r * 64, 3, 3)[2] == r * 9
    s, _, px = p.make_icon((10, 5, r * 50), 36, 80, color=(1, 2, 3))
    assert s == 36 and px[:4] == bytes((1, 2, 3, 255)) and px[(18 * 36 + 18) * 4:(18 * 36 + 18) * 4 + 4] == r
    a, c = p.look_of(10, 5, r * 50), p.look_of(20, 10, g * 200)
    assert p.distance(a, a) == 0 and p.distance(a, c) > 40 and p.look_of(1, 1, o) is None
    path = str(tmp_path / "x.zip")
    assert p.write_pack(path, [(7, "Sword", (2, 1, r + g))], {"title": "T"}) == 1
    info, pics = p.read_pack(path)
    assert info["title"] == "T" and info["icons"][0]["name"] == "Sword" and pics == {7: (2, 1, r + g)}
    assert p.safe_name('A/B: "C"?^d.') == "A B C d"


def test_new_look_and_sheets(tmp_path):
    from nostale_tools import looktools, sprites, zlibnos
    from tests import fakegame
    data = fakegame.make(str(tmp_path))
    path = os.path.join(data, "NSmnData.NOS")
    with open(path, "rb") as f:
        raw = f.read()
    idx = sprites.read_index(path)
    assert looktools.write_index(raw, idx) == raw                              # nothing lost
    old = looktools.sprite_numbers(looktools.looks_of_skin(idx, 4))
    assert old == [4] and looktools.free_sprites(idx, {11, 12}, {0}, 2) == [13, 14]
    try:
        looktools.free_sprites(idx, set(), {5}, 1)                             # there is no such archive
        raise AssertionError("no error")
    except ValueError:
        pass
    new = looktools.copy_skin(idx, 4, 11, {4: 13})
    assert len(new) == 6 and {e["base"] for e in new} == {13} and all(e["id"] >> 16 == 11 for e in new)
    with open(path, "wb") as f:
        f.write(looktools.write_index(raw, idx + new))
    again = sprites.read_index(path)
    assert [e["id"] for e in again] == sorted(e["id"] for e in again) and len(again) == len(idx) + 6
    red = looktools.recolor_frames(fakegame.figure(255, 0, 0), 120, 1, 1)
    assert (0, 255, 0, 255) in {tuple(red_px) for w, h, x, y, px in zlibnos.frames(red) for red_px in zip(*[iter(px)] * 4)}
    a, b = b"\xff\0\0\xff", b"\0" * 4
    cells = looktools.split_sheet(4, 2, a * 4 + b * 4, 2, 2)
    assert len(cells) == 2 and cells[0] == (2, 1, a * 2)                       # empty cells at the end are left out
    d = zlibnos.encode_frames([(2, 1, 1, 5, a * 2), (2, 1, 0, 5, a * 2)])
    moved = zlibnos.frames(looktools.shift_frames(d, {-1: (1, 0), 1: (0, -2)}))
    assert [(f[2], f[3]) for f in moved] == [(0, 5), (-1, 7)]


def test_sound_map_and_changes(tmp_path):
    from nostale_tools import soundmap, sounds
    from tests import fakegame
    data = fakegame.make(str(tmp_path))
    with open(os.path.join(data, "wave", "sndinfo.lst"), "rb") as f:
        raw = f.read()
    m = soundmap.SoundMap(raw)
    assert m.to_bytes() == raw and m.sound((0, 1, 0)) == 1 and m.name((0, 1, 2)) == "beep.2.wav"
    assert m.copy(0, 1, 7) == 2 and m.moments(0, 7) == [(0, 1), (2, 2)] and m.users()[1] == [(0, 1, 0), (0, 7, 0)]
    m.set((0, 1, 0), -1)
    again = soundmap.SoundMap(m.to_bytes())
    assert again.sound((0, 1, 0)) == -1 and again.sound((9, 9, 9)) == -1 and len(again.rows) == 7
    assert soundmap.when_text(0, 2) == "dies" and soundmap.when_text(4, 3) == "3"
    path = os.path.join(data, "wave", "snd.pck")
    p = sounds.Pack(path)
    old = [p.data(i) for i in range(len(p))]
    p.add("new one", 9, fakegame.beep(900))
    p = sounds.Pack(path)
    assert [p.data(i) for i in range(4)] == old and p.entries[4][:2] == ("new one.9.wav", 9)
    assert p.data(4) == fakegame.beep(900)
    b = sounds.change(old[0], 0.0)
    assert len(b) == len(old[0]) and sounds.loudness(b) == 0
    b = sounds.change(old[0], 50.0, 0.05, 0.02)
    info = sounds.wav_info(b)
    vals = sounds.samples(b, info)
    assert info["seconds"] == 0.05 and max(vals) == 32767 and abs(vals[-1]) < 1000
    w = world.load("")
    w["music"] = {"1": 5}
    assert 'UPDATE "Map" SET "Music" = 5 WHERE "MapId" = 1;' in world.to_sql(w)


def test_server_tools():
    from nostale_tools import servertools as s
    from tests import fakegame
    cells = maps.Cells(fakegame.cells(30, 30))
    assert s.walkable_near(cells, 0, 0) == (1, 1) and s.walkable_near(cells, 10, 10, 3)[0] in range(7, 14)
    w = world.load("")
    w["portals"] = [world.portal(1, 5, 5, 2, 20, 20), world.portal(1, 9, 9, 1, 3, 3)]
    assert s.one_way(w) == [0]
    p = s.way_back(w, 0, lambda m: cells)
    assert p["map"] == 2 and p["to_map"] == 1 and (p["x"], p["y"]) != (20, 20) and (p["to_x"], p["to_y"]) != (5, 5)
    assert s.one_way(w) == [] and s.way_back(w, 0, lambda m: None) is None
    w["monsters"] = [world.monster(1, 2, 2, 9)]
    z = s.zone_make(w, cells, 1, (1, 1, 6, 6), 4, 10)
    assert len(w["monsters"]) == 11 and all(m["zone"] == z["id"] for m in w["monsters"][1:])
    z["count"], z["vnum"] = 3, 5
    assert s.zone_fill(w, z, cells) == 3 and [m["vnum"] for m in w["monsters"]] == [9, 5, 5, 5]
    s.zone_drop(w, z["id"])
    assert len(w["monsters"]) == 1 and w["zones"] == []
    items = {"1": {"slot": "Main weapon", "type": "Weapon", "price": 50, "level": 5, "classes": ["Archer"]},
             "2": {"slot": "Main weapon", "type": "Weapon", "price": 10, "level": 5, "classes": ["Mage"]},
             "3": {"slot": "Main weapon", "type": "Weapon", "price": 0, "level": 5}, "4": {"type": "Potion", "price": 7, "level": 0}}
    assert s.shop_items(items, "weapons", 1, 9) == [2, 1] and s.shop_items(items, "weapons", 1, 9, "Archer") == [1]
    assert s.shop_items(items, "potions", 0, 9) == [4]
    talk = npctalk.TalkFile(b"% 1\rt zts1e\rs 0\rc zts2e\rc <end>\rb zts3e  . n_talk 1 0\rb zts4e  . n_talk 100 0\rs 1\rc zts5e\r~\r")
    assert s.add_quest_button(talk, 1, 77, "zts9e") and not s.add_quest_button(talk, 1, 77, "zts9e")
    a, b = talk.span(1)
    rows = [x.strip() for x in talk.lines[a:b]]
    assert rows.index("b zts9e  . n_run 3006 77") == rows.index("b zts4e  . n_talk 100 0") - 1
    sv = s.saving({"1": {"slot": "Boots", "price": 300, "level": 10}}, [{"map": 1, "low": 8, "high": 12, "gold": 1000}], [10, 50], .1)
    assert sv[0]["hours"] == 3 and sv[1]["hours"] is None


def test_site_with_maps(tmp_path):
    from nostale_tools import site
    w = world.load("")
    w["npcs"] = [world.npc(1, 3, 4, 10)]
    world.set_shop(w["npcs"][0], [5, 6])
    w["monsters"] = [world.monster(1, 1, 1, 7), world.monster(1, 2, 1, 7)]
    w["portals"] = [world.portal(1, 9, 9, 2, 1, 1)]
    m = site.places(w, lambda v: f"Map {v}", lambda v: "Bob")
    assert [x["id"] for x in m] == [1, 2] and m[0]["monsters"] == [[7, 2]] and m[0]["to"] == [[2, 9, 9]]
    assert m[0]["npcs"] == [{"name": "Bob", "x": 3, "y": 4, "goods": [5, 6]}]
    site.build(str(tmp_path), "T", dict(site.collect({}), maps=m))
    assert '"maps"' in open(tmp_path / "data.js", encoding="utf-8").read()


def _changed_game(tmp_path, name, change):
    """A made-up client with its .bak files, changed by change(data folder)."""
    import shutil
    from tests import fakegame
    data = fakegame.make(str(tmp_path / name))
    for rel in ("NSgtdData.NOS", "NSipData.NOS", "NSmnData.NOS", "wave/snd.pck", "wave/sndinfo.lst"):
        shutil.copy2(os.path.join(data, rel), os.path.join(data, rel) + ".bak")
    change(data)
    return data


def test_mod_pack_new_kinds_versions_and_merge(tmp_path):
    import shutil
    from nostale_tools import looktools, soundmap, sounds, zlibnos
    from tests import fakegame

    def set_price(data, v, price):
        path = os.path.join(data, "NSgtdData.NOS")
        es = list(nos.read_archive(path))
        e = next(e for e in es if e.name == "Item.dat")
        d = datedit.DatFile(nos.decode(e))
        d.set(v, "VNUM", 3, price)
        e.data = nos.encode(True, d.to_bytes())
        tail = nos.trailer(path)
        nos.write_archive(path + ".t", es, tail)
        os.replace(path + ".t", path)

    def first(data):
        set_price(data, 1, 111)
        set_price(data, 2, 222)
        path = os.path.join(data, "NSmnData.NOS")
        idx = sprites.read_index(path)
        with open(path, "rb") as f:
            raw = f.read()
        with open(path, "wb") as f:
            f.write(looktools.write_index(raw, idx + looktools.copy_skin(idx, 4, 11, {4: 13})))
        p = sounds.Pack(os.path.join(data, "wave", "snd.pck"))
        p.replace({0: fakegame.beep(999)})
        p.add("mine", 50, fakegame.beep(700))
        path = os.path.join(data, "wave", "sndinfo.lst")
        with open(path, "rb") as f:
            m = soundmap.SoundMap(f.read())
        m.set((0, 1, 0), 50, "mine.50.wav")
        with open(path, "wb") as f:
            f.write(m.to_bytes())

    def second(data):
        set_price(data, 2, 999)
        set_price(data, 3, 333)
    a = _changed_game(tmp_path, "a", first)
    b = _changed_game(tmp_path, "b", second)
    pa, pb = str(tmp_path / "a.ntmod"), str(tmp_path / "b.ntmod")
    pic = str(tmp_path / "x.png")
    with open(pic, "wb") as f:
        f.write(zlibnos.png(1, 1, b"\xff\0\0\xff"))
    res = modpack.create(modpack.find_pairs(os.path.dirname(a)), pa, "First", "Ann", version="1.2", picture=pic, pictures=[pic, pic],
                         changes=[{"version": "1.2", "date": "2026-12-22", "text": "More <b>"}])
    assert len(res) == 4 and "skipped" not in str(res)
    modpack.create(modpack.find_pairs(os.path.dirname(b)), pb, "Second", "Bob", needs=[{"name": "First", "version": "1.10"},
                                                                                       {"name": "Third", "version": ""}])
    assert len(modpack.picture_list(pa)) == 3 and "More &lt;b&gt;" in modpack.page(pa)
    # joined: both packs, the clash (item 2) once for each side
    key = ("NostaleData/NSgtdData.NOS", ("record", "Item.dat", "2"))
    assert [(r, k) for _, _, r, k in modpack.conflicts([pa, pb])] == [key]
    for win, price in ((None, "999"), ({key: 0}, "222")):
        out = str(tmp_path / "both.ntmod")
        modpack.merge([pa, pb], out, "Both", winners=win)
        man = modpack.describe(out)
        assert man["author"] == "Ann, Bob" and [n["name"] for n in man["needs"]] == ["Third"]
        game = fakegame.make(str(tmp_path / "game"))
        for f in ("NSmnData.NOS", "NSgtdData.NOS"):
            if os.path.exists(os.path.join(game, f + ".bak")):
                os.remove(os.path.join(game, f + ".bak"))
        res = modpack.apply(out, os.path.dirname(game))
        assert all("applied" in v for v in res.values()) and len(res) == 4
        d = datedit.DatFile(nos.decode(next(e for e in nos.read_archive(os.path.join(game, "NSgtdData.NOS")) if e.name == "Item.dat")))
        assert [d.get(v, "VNUM", 3) for v in (1, 2, 3)] == ["111", price, "333"]
        assert any(e["id"] >> 16 == 11 for e in sprites.read_index(os.path.join(game, "NSmnData.NOS")))
        p = sounds.Pack(os.path.join(game, "wave", "snd.pck"))
        assert p.data(0) == fakegame.beep(999) and p.entries[-1][:2] == ("mine.50.wav", 50) and len(p) == 5
        with open(os.path.join(game, "wave", "sndinfo.lst"), "rb") as f:
            assert soundmap.SoundMap(f.read()).sound((0, 1, 0)) == 50
        modpack.apply(out, os.path.dirname(game))                        # a second time changes nothing
        assert len(sounds.Pack(os.path.join(game, "wave", "snd.pck"))) == 5
        shutil.rmtree(tmp_path / "game")
    assert modpack.make_update(pa, pa, str(tmp_path / "u.ntmod")) == {}
    files = modpack.gallery_site([pa, pb], str(tmp_path / "web"), "Mine")
    assert "packs/a.ntmod" in files and 'href="packs/a.ntmod"' in open(tmp_path / "web" / "index.html", encoding="utf-8").read()
    assert modpack.newer("1.10", "1.9") and not modpack.newer("1.0", "1") and modpack.next_version("1.9") == "1.10"
    assert modpack.missing_needs(modpack.describe(pb), [{"name": "first", "version": "1.2"}]) == ["First 1.10 (now 1.2)", "Third"]


def test_mod_pack_cannot_leave_the_game_folder(tmp_path):
    import json
    import zipfile
    from nostale_tools import modpack
    victim = tmp_path / "victim.txt"
    victim.write_text("safe")
    (tmp_path / "game" / "NostaleData").mkdir(parents=True)
    (tmp_path / "game" / "a.txt").write_text("safe")
    for rel, kind in (("../victim.txt", "file"), ("NostaleData/../../victim.txt", "file"), (str(victim), "file"), ("C:/x", "file"),
                      ("..\\victim.txt", "file"), ("a.txt", "file")):
        p = str(tmp_path / "bad.ntmod")
        with zipfile.ZipFile(p, "w") as z:
            z.writestr("manifest.json", json.dumps({"format": 1, "files": {rel: {"kind": kind}}}))
            z.writestr(f"file/{rel}", "gone")
        for fn in (modpack.apply, modpack.preview, modpack.uninstall):
            try:
                fn(p, str(tmp_path / "game"))
                raise AssertionError(rel)
            except ValueError:
                pass
    assert victim.read_text() == "safe" and (tmp_path / "game" / "a.txt").read_text() == "safe"
    assert modpack.programs({"files": {"NostaleClientX.exe": {}, "NostaleData/a.NOS": {}}}) == ["NostaleClientX.exe"]
