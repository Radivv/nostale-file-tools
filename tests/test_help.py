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
