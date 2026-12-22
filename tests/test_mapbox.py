"""Pictures of a map, a whole map in a file, what is new after an update."""
import struct

from nostale_tools import mapbox, mappics, maps, news, versions, zlibnos

from . import fakegame


def model(tex: int) -> bytes:
    """One triangle with one texture, laid out like the models of the game."""
    out = struct.pack("<6f", 0, 0, 0, 1, 1, 1).ljust(0x34, b"\0") + struct.pack("<H", 3)
    out += struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 0, 1) + b"\0" * 12 + b"\0" * 9
    out += struct.pack("<H", 1) + struct.pack("<H3H", 3, 0, 1, 2)
    out += struct.pack("<H", 1) + struct.pack("<3f4h3f", 0, 0, 0, 0, 0, 0, 32767, 1, 1, 1).ljust(38, b"\0")
    return out + struct.pack("<H", 1) + struct.pack("<iBH", tex, 0, 0) + b"\0\0"


def test_smaller_copies_are_written_again():
    w, h, px = 16, 8, bytes(range(256)) * 2
    for fmt in (0, 1, 2, 3, 4):
        data = zlibnos.texture(w, h, px, fmt, 4)
        per = {0: 2, 1: 2, 2: 4, 3: 1, 4: 1}[fmt]
        assert len(data) == 8 + per * (16 * 8 + 8 * 4 + 4 * 2 + 2 * 1)
        got = zlibnos.image(7, data)
        assert got[:2] == (16, 8) and len(zlibnos.encode_image(7, data, *got)) == len(data)


def test_map_to_another_client():
    scene = fakegame.scene(1)
    keys = maps.Scene(scene)
    used = {keys.model_key(n) for n, _, _ in keys.objects()}
    here = {k: model(40 + i) for i, k in enumerate(sorted(used))}
    tex = {40 + i: zlibnos.texture(4, 4, bytes((i, 9, 9, 255)) * 16) for i in range(len(used))}
    data, info = mapbox.pack(1, {"uk": "Town"}, scene, None, here.get, tex.get)
    box = mapbox.read(data)
    assert info["missing"] == [] and box["models"] == here and box["textures"] == tex
    same = mapbox.fit(box, here.get, tex.get, here, tex)                       # the same client: nothing to add
    assert not same["models"] and not same["textures"] and same["scene"] == scene
    other_tex, other = {40: b"something else"}, {min(used): b"another model"}
    plan = mapbox.fit(box, other.get, other_tex.get, other, other_tex)
    assert 72 in plan["textures"] and min(used) + 4 in plan["models"]          # same archive file, new numbers
    moved = maps.Scene(plan["scene"])
    assert min(used) not in moved.keys and min(used) + 4 in moved.keys
    assert mapbox.part_offsets(plan["models"][min(used) + 4])[0][1] == 72


def test_minimap_from_the_walk_grid():
    cells = maps.Cells(fakegame.cells(40, 20))
    cells.cells[:400] = b"\1" * 400
    px = mappics.from_cells(cells)
    top, bottom = px[4 * (128 * 20 + 64)], px[4 * (128 * 100 + 64)]
    assert len(px) == 128 * 128 * 4 and top < 60 < bottom


def test_news(tmp_path):
    data = fakegame.make(str(tmp_path / "game"))
    old = news.contents(data)
    first = versions.take(data, str(tmp_path / "store"), "first start", contents=old)
    path = data + "/NStuData.NOS"
    head, (_, entries) = zlibnos.header_of(path), zlibnos.read_archive(path)
    entries.append(zlibnos.ZEntry(9, 0, 0, 0, True, b""))
    zlibnos.set_data(entries[-1], entries[0].data() + b"\0")
    zlibnos.write_archive(path, head, entries)
    assert news.diff(news.kept(first["path"]), news.contents(data)) == [("map", "new", 9, "NStuData.NOS")]
