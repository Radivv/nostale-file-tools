"""The effect format: what is read is written back the same, and changes land where they should."""
import struct

from nostale_tools import fxfile, i18n, i18n_de, i18n_fr
from nostale_tools.effects_page import WORDS


def sample() -> bytes:
    head = struct.pack("<IIIH10x", 77, 1, 2, 2)
    layers, keys = b"", b""
    for n in range(2):
        raw = bytearray(192)
        raw[5], raw[0x18] = 1, n
        struct.pack_into("<II", raw, 8, 0x302, 1)
        struct.pack_into("<I", raw, 0x10, 0x4F000001)
        struct.pack_into("<HHHii", raw, 0x4A, 40, 30, 160, 100 * n, 1366)
        counts = (1, 2, 0, 3, 1, 0, 0, n)
        for t, c in enumerate(counts):
            struct.pack_into("<III", raw, 0x60 + 12 * t, c, 111, 222)
            keys += struct.pack(f"<{c}H", *(k * 800 for k in range(c)))
            for k in range(c):
                v = {"4f": (0, 0, 0, 1), "3f": (1 + k, 2, 3), "4B": (10, 20, 30 + k, 255), "I": (0x4F000005,)}[fxfile.VALUES[t]]
                keys += struct.pack("<" + fxfile.VALUES[t], *v)
        layers += bytes(raw)
    return head + layers + keys


def test_effect_there_and_back():
    fx = fxfile.Effect(sample())
    assert fx.to_bytes() == sample() and fx.number == 77 and fx.length() == 1466
    a = fx.layers[0]
    assert (a.blend, a.shape, a.stands, a.frames, a.rate) == ((0x302, 1), 0x4F000001, 1, 40, 30)
    assert a.tracks[1] == [(0, (1.0, 2.0, 3.0)), (800, (2.0, 2.0, 3.0))] and a.tracks[3][2] == (1600, (10, 20, 32, 255))
    assert fx.pictures() == [0x4F000005] and [x.part for x in fx.layers] == [0, 1]


def test_changes_are_written():
    fx = fxfile.Effect(sample())
    fx.number, fx.layers[1].start = 9000, 250
    fx.layers[0].tracks[4] = [(0, (1,)), (160, (2,))]
    fx.layers[0].tracks[5] = []
    again = fxfile.Effect(fx.to_bytes())
    assert again.number == 9000 and again.layers[1].start == 250 and again.layers[0].tracks[4] == [(0, (1,)), (160, (2,))]
    assert again.layers[1].tracks == fx.layers[1].tracks


def test_words_are_translated():
    for table in (i18n.PL, i18n_de.UI, i18n_fr.UI):
        assert [w for w in WORDS.values() if w not in table] == []
