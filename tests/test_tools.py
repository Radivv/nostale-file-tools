import os
import struct
import tempfile
import unittest

import zlib

from nostale_tools import names, nos, splash, zlibnos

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


if __name__ == "__main__":
    unittest.main()
