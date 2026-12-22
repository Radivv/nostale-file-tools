"""Team work, the phone page and QR codes."""
import os
import shutil
import urllib.error
import urllib.request

import pytest

from nostale_tools import modpack, nos, phone, qr, team




def _pack(tmp_path, name, edits):
    """A pack of a made-up text archive in which some records were changed."""
    base = {"1": "a", "2": "b", "3": "c"}
    plain = lambda d: "".join(f"#===\r\tVNUM\t{v}\t0\r\tNAME\t{n}\r\tEND\r" for v, n in d.items()).encode()   # noqa: E731
    folder = tmp_path / name
    os.makedirs(folder)
    for f, d in (("NSgtdData.NOS.bak", base), ("NSgtdData.NOS", {**base, **edits})):
        nos.write_archive(str(folder / f), [nos.Entry(1, "Item.dat", True, nos.encode(True, plain(d)))])
    out = str(tmp_path / f"{name}.ntpack")
    modpack.create([("NostaleData/NSgtdData.NOS", str(folder / "NSgtdData.NOS"), str(folder / "NSgtdData.NOS.bak"))], out, name)
    return out


def test_only_real_clashes(tmp_path):
    mine, ann = _pack(tmp_path, "me", {"1": "mine", "2": "both me"}), _pack(tmp_path, "ann", {"2": "both ann", "3": "ann"})
    a, b = team.values(mine), team.values(ann)
    assert {k for r, k in a} == set().union(*modpack.touched(mine).values())
    take, clash = team.news(a, b, {}, {})
    assert {k[2] for _, k in take} == {"3"} and {k[2] for _, k in clash} == {"2"}
    out = str(tmp_path / "part.ntpack")
    assert team.subset(ann, out, take) == 1
    assert team.values(out) == {k: b[k] for k in take}
    # later: I have what I took; she changes it again - no clash, because I did not touch it
    after = {**a, **{k: b[k] for k in take}}
    ann2 = team.values(_pack(tmp_path, "ann2", {"2": "both ann", "3": "ann again"}))
    take, clash = team.news(after, ann2, b, {k: b[k] for k in take})
    assert {k[2] for _, k in take} == {"3"} and not clash
    assert team.unpack_state(team.pack_state(b)) == b


def test_names(tmp_path):
    for f in ("Ania.ntpack", "me.ntpack", "x.txt"):
        (tmp_path / f).write_text("")
    ext = modpack.EXT
    if ext != ".ntpack":
        shutil.move(str(tmp_path / "Ania.ntpack"), str(tmp_path / ("Ania" + ext)))
    assert [n for n, _ in team.members(str(tmp_path), "me")] == ["Ania"]
    assert team.file_name("a/b:c") == "a_b_c" + ext


def test_phone(tmp_path):
    (tmp_path / "index.html").write_text("hello")
    (tmp_path / "deep").mkdir()
    s = phone.Show(str(tmp_path), "127.0.0.1")
    try:
        assert urllib.request.urlopen(s.url).read() == b"hello" and s.seen == 1
        root = s.url[:s.url.index("/", 8)]
        for bad in (root + "/", root + "/index.html", s.url + "deep/", s.url + "../x"):
            with pytest.raises(urllib.error.HTTPError):
                urllib.request.urlopen(bad)
    finally:
        s.stop()


def test_qr():
    m = qr.matrix("http://192.168.0.17:51234/a8Fk2/")
    assert len(m) == 25 and m[0][:7] == [1] * 7 and m[17][8] == 1
    with pytest.raises(ValueError):
        qr.matrix("x" * 200)
