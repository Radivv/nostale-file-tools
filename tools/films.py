"""Short films for docs/films.html, made from the program itself with a made-up game (no file of the real game is used).
Needs a screen (xvfb-run), ImageMagick's import and Pillow:  xvfb-run -s "-screen 0 1280x780x24" python -m tools.films en"""
import os
import subprocess
import sys

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
sys.argv = ["films", LANG]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
SRC = open(os.path.join(HERE, "tests", "gui_tour.py"), encoding="utf-8").read().split("def tour():")[0]
exec(compile(SRC, "tour", "exec"))                           # the program with the made-up game, and spin()
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from nostale_tools import i18n, world  # noqa: E402

faulthandler.cancel_dump_traceback_later()                   # noqa: F821
OUT = os.path.join(HERE, "docs", "films")
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
PL = LANG == "pl"


class Film:
    def __init__(self, name, box=None):
        self.name, self.box, self.frames, self.times = name, box, [], []

    def shot(self, en, pl, seconds=2.2):
        spin(seconds=.4)                                     # noqa: F821
        subprocess.run(["import", "-window", "root", "/tmp/film.png"], check=True)
        im = Image.open("/tmp/film.png").convert("RGB")
        im = im.crop(self.box) if self.box else im
        im.thumbnail((960, 640), Image.LANCZOS)
        full = Image.new("RGB", (im.width, im.height + 40), "#14161b")
        full.paste(im, (0, 0))
        ImageDraw.Draw(full).text((14, im.height + 8), pl if PL else en, font=FONT, fill="#e0ac48")
        self.frames.append(full)
        self.times.append(int(seconds * 1000))

    def save(self):
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, f"{self.name}{'_pl' if PL else ''}.gif")
        pics = [f.quantize(64, dither=Image.Dither.NONE) for f in self.frames]
        pics[0].save(path, save_all=True, append_images=pics[1:], duration=self.times, loop=0, optimize=False)
        print(path, os.path.getsize(path) // 1024, "KB")


def database():
    spin(seconds=1)                                          # noqa: F821
    app.show("database")                                     # noqa: F821
    app.build_db()                                           # noqa: F821
    spin(lambda: bool(app.db) and bool(app.gd.get("monsters")))      # noqa: F821


def item():
    f = Film("item")
    f.shot("The database: pick an item.", "Baza danych: wybierz przedmiot.")
    app.db_tree.selection_set(app.db_tree.get_children()[1])  # noqa: F821
    f.shot("Its values stand on the right. Press Edit.", "Wartości są po prawej. Naciśnij Edytuj.")
    app.open_editor("item", "2")                             # noqa: F821
    ed = app._editor                                         # noqa: F821
    ed.geometry("+200+40")
    f.shot("Change what you like - price, damage, level…", "Zmień, co chcesz - cenę, obrażenia, poziom…", 3)
    ed.destroy()
    snap = app.snap_record("item", 2)                        # noqa: F821
    app._set_values("item", 2, {"price": 12345})             # noqa: F821
    app.push_undo(snap)                                      # noqa: F821
    app.refresh_records("item", [2])                         # noqa: F821
    f.shot("The change is in the program. Save writes the game file and keeps the old one.", "Zmiana jest w programie. Zapisz zapisuje plik gry i zostawia stary.", 3)
    f.save()


def rooms():
    win = app.open_time_space()                              # noqa: F821
    win.geometry("+0+0")
    f = Film("timespace", (0, 0, 1180, 780))
    f.shot("A time-space of your own: an empty grid.", "Własna czasoprzestrzeń: pusta siatka.")
    win.click(3.5, 5.5)
    for r in win.st["ts"]["rooms"]:
        r["map"] = 1
    f.shot("Click a square: the first room.", "Kliknij pole: pierwszy pokój.")
    for x, y in ((4, 5), (5, 5), (5, 6), (6, 5)):
        win.click(x + .5, y + .5)
    for r in win.st["ts"]["rooms"]:
        r["map"] = 1
    win.click(4.5, 5.5)
    f.shot("More rooms; the green marks are the ways between them.", "Kolejne pokoje; zielone znaki to przejścia.")
    win.rv["map"].set("1")
    win.texts["monsters"].insert("1.0", "1 4")
    win.rv["opens"].set(i18n.T("when its monsters are dead"))
    win.take()
    f.shot("Four monsters. The doors open when they are dead.", "Cztery potwory. Drzwi otworzą się, gdy zginą.", 3)
    win.click(6.5, 5.5)
    win.rv["map"].set("1")
    win.last()
    win.v["title"].set("Czarny las" if PL else "The black forest")
    win.v["rewards"].set("2 1")
    win.take()
    f.shot("The way out, a name and a prize. Then save the script for the server.", "Wyjście, nazwa i nagroda. Potem zapisz skrypt dla serwera.", 3.5)
    win.destroy()
    f.save()


def coins():
    w = world.load(app.world_path())                         # noqa: F821
    w["npcs"].append(world.npc(1, 2, 2, 1))
    world.save(app.world_path(), w)                          # noqa: F821
    win = app.open_coin_shop()                               # noqa: F821
    win.geometry("+0+0")
    f = Film("coins", (0, 0, 900, 660))
    f.shot("Things for coins: pick the NPC.", "Rzeczy za monety: wybierz NPC.")
    win.v["npc"].set(next(x for x in win.hint["npc"].master.grid_slaves(row=0, column=1)[0]["values"] if x.startswith(f"{len(w['npcs'])}.")))
    f.shot("One who does not craft anything yet.", "Taki, który jeszcze niczego nie wytwarza.")
    win.v["coin"].set("2")
    f.shot("What players pay with.", "Czym płacą gracze.")
    text = ""
    for line in ("1 5 = 20\n", "3 1 = 50\n"):
        text += line
        win.text.delete("1.0", "end")
        win.text.insert("1.0", text)
        win.look()
        f.shot("One line for each thing: item, amount = price.", "Jedna linia na rzecz: przedmiot, ilość = cena.")
    win.go()
    f.shot("Kept. It goes into the database of the server.", "Zapisane. Trafi do bazy serwera.", 3)
    win.destroy()
    f.save()


if __name__ == "__main__":
    database()
    for film in (item, rooms, coins):
        film()
    sys.stdout.flush()
    os._exit(0)
