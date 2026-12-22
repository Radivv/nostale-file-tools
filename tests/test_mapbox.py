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


def test_new_entries_go_where_the_game_looks():
    def e(i):
        return zlibnos.ZEntry(i, 0, 0, 0, False, b"")
    rows = [e(i) for i in (0, 32, 64, 0, 96, 0, 128)]
    for new, want in ((80, [0, 32, 64, 0, 80, 96, 0, 128]), (200, [0, 32, 64, 0, 80, 96, 0, 128, 200]),
                      (10, [0, 10, 32, 64, 0, 80, 96, 0, 128, 200])):
        zlibnos.place(rows, e(new))
        assert [x.id for x in rows] == want


def test_the_mark_for_plain_numbering(tmp_path):
    p = str(tmp_path / "a.NOS")
    for ids, mark in (((0, 1, 2), 1), ((0, 1, 3), 0)):
        zlibnos.write_archive(p, b"NT Data 16", [zlibnos.ZEntry(i, 0, 1, 1, False, b"x") for i in ids])
        assert open(p, "rb").read()[20] == mark and [x.id for x in zlibnos.read_archive(p)[1]] == list(ids)


def test_moving_models_and_children_are_read():
    from nostale_tools import map3d, models
    node = lambda x, keys=b"", kids=0: struct.pack("<3f4h3f", x, 0, 0, 0, 0, 0, 32767, 1, 1, 1) + struct.pack("<H", 0) + \
        struct.pack("<H", len(keys) // 10) + keys + struct.pack("<H", 0) + struct.pack("<H", 1) + \
        struct.pack("<iBH", 7, 0, 0) + struct.pack("<H", kids)
    head = model(7)[:model(7).rindex(struct.pack("<H", 1) + struct.pack("<3f", 0, 0, 0))]
    turn = b"".join(struct.pack("<H4h", t, 0, q, 0, w) for t, q, w in ((0, 0, 32767), (2400, 32767, 0)))
    data = head + struct.pack("<H", 2) + node(5, turn, 1) + node(2) + node(9)
    m = models.Model(data)
    assert [o["pos"][0] for o in m.objects] == [5, 7, 9] and [o["parent"] for o in m.objects] == [None, 0, None]
    assert m.objects[0]["moves"]["quat"][1][0] == 2400 and len(mapbox.part_offsets(data)) == 3
    meta, body = map3d.build_models([1], lambda _k: m)
    assert meta["1"]["time"] == 0.5 and [p[3] for p in meta["1"]["parts"]] == [0, 1, 2] and len(body) == 3 * 3 * 32


def test_own_model_from_a_file(tmp_path):
    from nostale_tools import modelmake, models
    # a cube with one picture and one plain side, corners shared
    (tmp_path / "skin one.png").write_bytes(zlibnos.png(20, 9, bytes((10, 20, 30, 255)) * 180))
    (tmp_path / "a.mtl").write_text("newmtl skin\nKd 1 1 1\nmap_Kd -s 1 1 1 skin one.png\nnewmtl red\nKd 1 0 0\n")
    v = [(x, y, z) for x in (0, 2) for y in (0, 4) for z in (0, 2)]
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    obj = "mtllib a.mtl\n" + "".join("v %g %g %g\n" % p for p in v) + "vt 0 0\nvt 3 0\nvt 3 1\nvt 0 1\nusemtl skin\n"
    for i, q in enumerate(quads):
        obj += "usemtl red\n" if i == 5 else ""
        obj += "f " + " ".join(f"{k + 1}/{j + 1}" for j, k in enumerate(q)) + "\n"
    (tmp_path / "a.obj").write_text(obj)
    mesh = modelmake.read(str(tmp_path / "a.obj"))
    assert len(mesh.tris) == 12 and mesh.materials["skin"]["picture"].endswith("skin one.png")
    modelmake.place(mesh, 8)
    m = models.Model(modelmake.build(mesh, {"skin": 33, "red": 34}))
    assert [round(x, 3) for x in m.box] == [-2, 0, -2, 2, 8, 2] and m.textures() == {33, 34}
    assert max(u for u, _ in m.uv) > 2.99 and sum(len(g) for g in m.groups) == 36
    assert modelmake.picture(mesh.materials["skin"])[:2] == (16, 8)
    assert modelmake.picture(mesh.materials["red"]) == (4, 4, bytes((255, 0, 0, 255)) * 16)


def test_a_detailed_print_file_is_made_simpler(tmp_path):
    from nostale_tools import modelmake, models
    n, tris = 60, []
    for i in range(n):
        for j in range(n):
            a, b, c, d = [(x, y, (x * y) % 7 / 10) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            tris += [(a, b, c), (a, c, d)]
    p = tmp_path / "x.stl"
    p.write_bytes(b"\0" * 80 + struct.pack("<I", len(tris)) + b"".join(
        struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0) for a, b, c in tris))
    mesh = modelmake.read(str(p))
    assert modelmake.simpler(mesh, 1000) <= 1000 and mesh.tris
    modelmake.place(mesh, 2, z_up=True)
    m = models.Model(modelmake.build(modelmake.unwrap(mesh), {"": 5}))
    assert abs(m.box[4] - 2) < 0.01 and len(m.pos) < 4000


def test_pictures_turn_like_the_walk_grid():
    cells = maps.Cells(struct.pack("<hh", 6, 4) + bytes(range(24)))
    px = b"".join(bytes((c, 0, 0, 255)) for c in cells.cells)
    for q in (1, 2, 3):
        t = maps.rotate_cells(cells, q)
        assert mappics.turn(6, 4, px, q) == (t.w, t.h, b"".join(bytes((c, 0, 0, 255)) for c in t.cells))


def test_the_light_stays_where_it_is():
    sc = maps.Scene(fakegame.scene(1))
    box, (n, _sib, chain) = sc.scene_bounds, sc.objects()[0]
    sc.move(n, chain, 500, 0, 0)
    assert sc.scene_bounds == box and sc.whole_bounds[3] >= 500
    again = maps.Scene(sc.to_bytes())
    again._set("<6f", 0x1F, -9, -9, -9, 900, 9, 9)
    if again.ground_box():
        assert not again.light_fits() and again.fit_light() and again.light_fits()
