"""Every field of every editor is explained, and every help text is translated."""
from nostale_tools import gamedata, gameedit, helptexts, i18n, i18n_de, i18n_fr

FORMS = {"monster": gameedit.MONSTER_FIELDS, "skill": gameedit.SKILL_FIELDS, "buff": gameedit.CARD_FIELDS,
         "quest": gameedit.QUEST_FIELDS, "team": gameedit.TEAM_FIELDS, "fish": gameedit.FISH_FIELDS}


def test_every_field_has_a_sentence():
    for kind, fields in FORMS.items():
        assert [f[0] for f in fields if not helptexts.field(kind, f[0])] == [], kind
    assert [x for layout in gamedata.LAYOUT.values() for x in layout if not helptexts.field("item", x)] == []


def test_help_is_translated():
    texts = list(helptexts.FIELDS.values()) + [t for row in helptexts.GLOSSARY + helptexts.FAQ for t in row]
    for table in (i18n.PL, i18n_de.UI, i18n_fr.UI):
        assert [t for t in texts if t not in table] == []


def test_dialogs_stay_right_after_changes():
    from nostale_tools import npctalk
    f = npctalk.TalkFile("\r".join(["% 1", "t zts1e", "% 2", "t zts2e", "~", ""]).encode())
    assert f.title_key(2) == "zts2e" and f.span(1) == (0, 2)
    f.duplicate(1, 9)
    assert f.title_key(9) == "zts1e" and [n for n, _, _ in f.dialogs()] == [1, 2, 9]
    f.put_in(1, ["t zts7e"])
    assert f.title_key(1) == "zts7e" and f.title_key(2) == "zts2e"
    f.remove(1)
    assert [n for n, _, _ in f.dialogs()] == [2, 9]


def test_a_cut_file_is_named(tmp_path):
    import pytest

    from nostale_tools import nos, zlibnos

    from . import fakegame
    data = fakegame.make(str(tmp_path))
    for name, read in (("NSgtdData.NOS", lambda p: list(nos.read_archive(p))), ("NSipData.NOS", zlibnos.read_archive)):
        whole = open(f"{data}/{name}", "rb").read()
        for size in (30, len(whole) // 2, len(whole) - 3):
            with open(f"{data}/{name}", "wb") as f:
                f.write(whole[:size])
            with pytest.raises(nos.Damaged, match=name):
                read(f"{data}/{name}")


def test_the_live_demo_is_up_to_date():
    """docs/demo/map3d.html is made from the page of the 3D map: run tools/demo3d.py after a change there."""
    import os

    from nostale_tools.map3d_page import PAGE
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "docs", "demo", "map3d.html"), encoding="utf-8") as f:
        assert PAGE[PAGE.index("document.title=W.title"):] in f.read()
