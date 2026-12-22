"""Help texts in simple words: what every field of the editors does, a glossary and common questions.
Written for this project; the translations are in the language tables like every other text.
"""
from __future__ import annotations

# field id (or "kind.field" when the same id means something else there) -> what it does
FIELDS = {
    "price": "What an NPC shop asks for it in gold. Players sell it for much less.",
    "icon": "Number of the picture in NSipData. Gallery shows all icons with their numbers.",
    "level": "The level it has or needs: for gear the level of the wearer, for a monster its own level.",
    "damage_min": "The weakest hit. Every hit lands somewhere between min and max.",
    "damage_max": "The strongest hit before critical hits and skills are added.",
    "hit_rate": "How often attacks hit. It works against the dodge of the other side.",
    "critical_luck": "Chance in % that a hit is critical.",
    "critical_rate": "How much stronger a critical hit is, in %.",
    "basic_upgrade": "The + it has from the start. 0 is normal.",
    "close_defence": "Takes away damage from swords and other close attacks.",
    "distance_defence": "Takes away damage from bows and other far attacks.",
    "magic_defence": "Takes away damage from magic.",
    "dodge": "How often attacks miss. Magic always hits.",
    "element": "Fire and water hurt each other more, and so do light and dark.",
    "element_rate": "How strong the element is, in %. Without it the element does nothing.",
    "fire_resistance": "Takes away this many % of fire damage.",
    "water_resistance": "Takes away this many % of water damage.",
    "light_resistance": "Takes away this many % of light damage.",
    "dark_resistance": "Takes away this many % of dark damage.",
    "speed": "Walking speed. A player without a mount has about 11.",
    "sp_type": "Which group the specialist card belongs to. Leave it as in the card you copied.",
    "job_level": "Job level a player needs.",
    "reputation": "Reputation a player needs.",
    "effect": "Number that tells the server what happens when it is used. Copy it from an item that already "
              "does that.",
    "effect_value": "The number that goes with the effect: an amount, a buff, a map… It depends on the "
                    "effect.",
    "hp": "Life points. For a monster type the final number, the tool works out the rest.",
    "mp": "Points used up by skills.",
    "miniland_points": "Points it gives or costs in the Miniland.",
    "width": "How many cells it takes up in the Miniland, left to right.",
    "height": "How many cells it takes up in the Miniland, top to bottom.",
    "max_cellon_level": "Best cellon stone that can go into this jewellery.",
    "max_cellons": "How many cellon stones fit in.",
    "valid_hours": "After this many hours the item is gone. 0 = it stays.",
    "sp_points": "Specialist points the player gets back.",
    "class_mask": "Who may use it: 0 everyone, 1 adventurer, 2 swordsman, 4 archer, 8 mage, 16 martial "
                  "artist. Add the numbers up, for example 6 = swordsman and archer.",
    "tradable": "Players can give it to each other and sell it in the bazaar.",
    "droppable": "Players can throw it on the ground.",
    "soldable": "NPC shops buy it.",
    "heroic": "Its level is a hero level, so only heroes can use it.",
    "skin": "Which look of the game's monsters it uses. Two monsters can share one.",
    "xp": "Experience a player gets for the kill, before server rates.",
    "job_xp": "Job experience a player gets for the kill.",
    "aggressive": "It attacks on its own when a player comes near.",
    "notice_range": "From how many cells away it sees a player.",
    "respawn_seconds": "Time after which it comes back. The server can have its own number.",
    "group": "Buffs of one group replace each other, so only the strongest works.",
    "buff_type": "Good, neutral or bad. Potions and skills that take away bad effects look at this.",
    "duration_seconds": "How long it works. 0 usually means until it is taken off.",
    "delay_seconds": "Time before the effect begins.",
    "buff.effect": "Number of the animation shown around the character.",
    "then_buff": "When this buff ends, it gives this next one.",
    "then_buff_chance": "Chance in % for that next buff.",
    "cp_cost": "Points taken from the skill bar limit when the skill is learned.",
    "class": "Who learns it. Numbers from 32 up belong to specialist cards.",
    "mp_cost": "Mana taken each time it is used.",
    "cast_time_seconds": "How long the character stands still before it works.",
    "cooldown_seconds": "Time until it can be used again.",
    "range": "How far away the target may be.",
    "area": "How many cells around the target are hit too. 0 = only the target.",
    "target_type": "Whether it is aimed at an enemy, at yourself or at everyone around. Copy it from a skill "
                   "that works the way you want.",
    "hit_type": "Who is hit: enemies, your group, everyone. Copy it from a skill that works the way you want.",
    "item_needed": "Item that is used up each time (0 = none).",
    "upgrade_of": "This skill is a better version of that one and takes its place.",
    "quest_type": "What the player has to do: kill, collect, talk, go somewhere. It decides what the goal "
                  "numbers mean.",
    "level_min": "Below this level it is not offered.",
    "level_max": "Above this level it is not offered.",
    "next_quest": "The quest that starts by itself after this one.",
    "goal_1": "Usually the monster, item or NPC the quest is about.",
    "goal_2": "Second number of the goal, for example the monster that drops the item.",
    "goal_3": "Third number of the goal. Many quests do not use it.",
    "goal_4": "How many the player has to kill, collect or bring.",
    "target_map": "Map with the place the quest arrow points at.",
    "target_x": "Cell of that place, left to right.",
    "target_y": "Cell of that place, top to bottom.",
    "start_dialog": "Conversation shown when the quest is taken.",
    "end_dialog": "Conversation shown when it is finished.",
    "needs_quest": "The player must have finished that quest.",
    "prize_1": "Number from the list of prizes. The Prizes button opens that list.",
    "where": "Where the team bonus works.",
    "who": "Who gets the bonus.",
    "buff": "The buff given when all members are out together.",
    "member_1": "Number of the pet or partner that must be in the team.",
    "prize_type": "What the numbers below give: gold, items, experience…",
    "category": "Tab of the item shop it is shown in.",
    "cost": "What it costs in the item shop.",
}
SAME = {"prize_2": "prize_1", "prize_3": "prize_1", "prize_4": "prize_1", "member_2": "member_1", "member_3": "member_1",
        "member_4": "member_1"}

GLOSSARY = [
    ("Number (vnum)",
     "Every item, monster, skill, buff and quest has its own number. The game and the server only talk about "
     "numbers; the name is just a text next to it."),
    ("Archive (.NOS)",
     "One large file with many small ones inside, like a zip. The game keeps nearly everything in these."),
    ("NSgtdData",
     "The numbers of the game: items, monsters, skills, quests."),
    ("NSlangData",
     "All names and descriptions, one file per language."),
    ("NSipData",
     "Icons of items, skills and buffs."),
    ("NStuData and NStcData",
     "The maps: where the objects stand, and where you can walk."),
    ("NStgData and NStpData",
     "3D models of the maps and the textures on them. Minimaps are here too."),
    ("Sprite",
     "A flat picture of a character or monster, with many frames for walking and fighting."),
    ("Buff",
     "An effect that stays on a character for some time: stronger, slower, poisoned. The files call it a "
     "card."),
    ("Effect line (BCard)",
     "One sentence of what an item, skill or buff does, kept as a type and a few numbers. The program shows "
     "it in words."),
    ("Specialist card (SP)",
     "A card that changes the look and gives new skills. It is an item with its own set of skills."),
    ("Drop",
     "An item a monster leaves behind, with a chance in %. The server decides, the client files only list it."),
    ("Portal",
     "A spot on a map that takes the player to another map. Portals belong to the server."),
    ("Walk grid (cells)",
     "Every map is divided into small squares. Each one says: you can walk here, or not."),
    ("Client and server",
     "The client is the game on your computer: pictures, names, maps. The server counts everything: damage, "
     "drops, money. A change in one often needs the same change in the other."),
    ("Mod pack (.ntmod)",
     "A small file with only what you changed. Someone else can put it on their client."),
    ("Original (.bak)",
     "Before the first save the program puts the untouched file next to the new one, with .bak at the end."),
    ("Class mask",
     "One number that says which classes may use an item. The numbers of the classes are added up."),
]

FAQ = [
    ("Is this safe for my game?",
     "Before the first save the original file is kept as .bak, and Backups can put everything back. Try your "
     "changes on a copy of the client first: Tools - Make a working copy."),
    ("I changed a price, but nothing is different in the game. Why?",
     "Prices, damage, drops and chances are counted by the server. The client only shows them. On your own "
     "server make the same change there: Export for server."),
    ("My changes are gone after I started the launcher.",
     "The launcher checks the files and puts the originals back. Tools - After a game update puts your "
     "changes in again."),
    ("The program says a file is in use.",
     "Close the game before you save."),
    ("How do I take one change back?",
     "Tools - History of changes: pick the line and take it back. In the database, right after an edit, Ctrl "
     "+ Z works too."),
    ("How do I add something completely new?",
     "Start from a copy: pick something similar and press New from this. It gets its own number and name, "
     "then you change the rest."),
    ("Which numbers are safe for new things?",
     "The program proposes the next free one. A later game update could use the same number, so some people "
     "start much higher, for example at 20000."),
    ("Letters like ą or ż turn into plain ones.",
     "Every language file has its own set of letters. The English file does not know Polish letters, so the "
     "program writes plain ones there."),
    ("How do I give my changes to friends?",
     "Home - Create mod pack makes one small file. They open it with Apply mod pack and see every change "
     "before it goes in."),
    ("Can I use this on the official server?",
     "The official game does not allow changed files and can block the account. The tool is meant for your "
     "own server, for looking things up and for learning."),
    ("The 3D map does not open.",
     "It opens in Edge, Chrome or your usual browser and needs a graphics card with WebGL. Try another "
     "browser."),
    ("Windows warns about the program.",
     "The program is not signed (a certificate costs money every year). It is open source: anyone can read "
     "the code and build the program themselves."),
]


def field(kind: str, fid: str) -> str:
    """The sentence for a field, or an empty text."""
    return FIELDS.get(f"{kind}.{fid}") or FIELDS.get(SAME.get(fid, fid), "")
