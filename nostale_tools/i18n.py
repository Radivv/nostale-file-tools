"""Interface language. English is the source text; other languages are dictionaries.

The choice is kept in ~/.nostale_file_tools/settings.json; the first start follows the system language.
Status-bar messages and error boxes are in English for now.
"""
from __future__ import annotations

import json
import locale
import os

SETTINGS = os.path.join(os.path.expanduser("~"), ".nostale_file_tools", "settings.json")
LANGUAGES = {"en": "English", "pl": "Polski"}

PL = {
    # navigation and page headers
    "Home": "Start", "Explorer": "Eksplorator", "Gallery": "Galeria", "Maps": "Mapy", "Database": "Baza danych",
    "Search": "Szukaj", "Client": "Klient", "About": "O programie",
    "Any .NOS archive - edit texts, replace pictures.": "Dowolne archiwum .NOS - edycja tekstów, podmiana obrazków.",
    "Item icons, textures and pictures - view, export, replace.":
        "Ikony przedmiotów, tekstury i obrazki - podgląd, eksport, podmiana.",
    "Map objects, light, fog, camera and walkable cells - view and edit.":
        "Obiekty na mapie, światło, mgła, kamera i pola do chodzenia - podgląd i edycja.",
    "Items, monsters, drops, quests, skills, buffs and maps - linked together.":
        "Przedmioty, potwory, dropy, questy, buffy i mapy.",
    "One box for items, monsters, quests, skills, buffs and maps.":
        "Jedno pole dla przedmiotów, potworów, questów, umiejętności, buffów i map.",
    "Start-up pictures (EWSF.EWS) and the GM name colour (NostaleClientX.exe).":
        "Obrazki ekranu startowego (EWSF.EWS) i kolor nicku GM (NostaleClientX.exe).",
    # home
    "Open, edit and export the data, icons and textures of your NosTale client.":
        "Otwieraj, edytuj i eksportuj dane, ikony i tekstury swojego klienta NosTale.",
    "Game folder": "Folder gry", "Browse…": "Wybierz…", "What is in your client": "Co jest w Twoim kliencie",
    "Quick actions": "Szybkie akcje", "Build the database": "Zbuduj bazę danych",
    "Open any .NOS file…": "Otwórz plik .NOS…", "Browse item icons": "Przeglądaj ikony",
    "Search everything": "Szukaj we wszystkim", "Export for server…": "Eksport dla serwera…",
    "Create mod pack…": "Utwórz paczkę modów…", "Apply mod pack…": "Nałóż paczkę modów…",
    "Compare two clients…": "Porównaj dwa klienty…", "Translations…": "Tłumaczenia…",
    "Tables for Client Studio": "Tabele dla Client Studio", "  NostaleData folder not found":
        "  Nie znaleziono folderu NostaleData",
    "Game data": "Dane gry", "Items, monsters, skills, quests": "Przedmioty, potwory, questy",
    "Languages": "Języki", "Names and texts in 8 languages": "Nazwy i teksty w 8 językach",
    "Item icons": "Ikony przedmiotów", "Every item, skill and buff icon": "Ikony przedmiotów i buffów",
    "Textures & UI": "Tekstury i interfejs", "Interface, textures, big pictures": "Interfejs, tekstury, duże obrazki",
    "Objects, light, fog, walkable cells": "Obiekty, światło, mgła, pola",
    "Sprites & animation": "Postacie i animacje", "Monster, NPC and player sprites": "Grafiki potworów, NPC i graczy",
    "Effects": "Efekty", "Skill and spell effects": "Efekty umiejętności i czarów",
    "Map overview": "Przegląd map", "View & play": "Podgląd i animacja", "Show the walk grid under objects": "Pokaż pola chodzenia pod obiektami", "Filter": "Filtr", "Overview": "Przegląd", "Play": "Odtwórz", "Stop": "Stop", "Next": "Następny",
    "Double-click a file to play it.": "Kliknij dwa razy plik, żeby go odtworzyć.", "File": "Plik",
    "Sounds & music": "Dźwięki i muzyka", "Listen to the game sounds": "Posłuchaj dźwięków gry", "Plain files": "Zwykłe pliki",
    "View & edit": "Podgląd i edycja", "View & replace": "Podgląd i podmiana", "Map editor": "Edytor map",
    "List & extract": "Lista i wypakowanie", "MIT · no game files included": "MIT · bez plików gry",
    # common buttons
    "Save": "Zapisz", "Save as…": "Zapisz jako…", "Discard": "Odrzuć", "Apply": "Zastosuj", "Cancel": "Anuluj",
    "Create": "Utwórz", "Undo": "Cofnij", "Delete": "Usuń", "Duplicate": "Powiel", "Copy": "Kopiuj",
    "Edit…": "Edytuj…", "Change…": "Zmień…", "Replace…": "Podmień…", "yes": "tak", "no": "nie",
    # explorer
    "Open .NOS…": "Otwórz .NOS…", "Extract selected…": "Wypakuj zaznaczone…", "Extract all…": "Wypakuj wszystko…",
    "No archive open": "Nie otwarto archiwum", "Preview": "Podgląd", "Save PNG…": "Zapisz PNG…",
    "Apply changes": "Zastosuj zmiany", "Import file…": "Wczytaj plik…", "text archive": "archiwum tekstowe",
    # gallery
    "Open file…": "Otwórz plik…", "Save page as PNG…": "Zapisz stronę jako PNG…", "Archive": "Archiwum",
    "id or item name": "numer lub nazwa przedmiotu", "Click a picture": "Kliknij obrazek",
    # maps
    "Load maps": "Wczytaj mapy", "Objects": "Obiekty", "Walkable cells": "Pola do chodzenia", "Fit": "Cały",
    "map": "mapa", "No map": "Brak mapy", "Load the maps, then pick one on the left.":
        "Wczytaj mapy, a potem wybierz jedną z listy po lewej.",
    "Apply scene": "Zastosuj scenę", "click an object on the map": "kliknij obiekt na mapie",
    "Paste (any map)": "Wklej (dowolna mapa)", "Brush": "Pędzel", "Size": "Rozmiar",
    "SCENE": "SCENA", "SELECTED OBJECT": "ZAZNACZONY OBIEKT", "size": "rozmiar", "colour": "kolor",
    "Left drag: paint · right drag: pan · wheel: zoom · Ctrl+Z: undo":
        "Lewy przycisk: maluj · prawy: przesuwaj widok · kółko: zoom · Ctrl+Z: cofnij",
    "Click: select · drag: move · right drag: pan · wheel: zoom · Ctrl+Z: undo":
        "Klik: zaznacz · przeciągnij: przesuń · prawy przycisk: widok · kółko: zoom · Ctrl+Z: cofnij",
    "Press  Load maps , then choose a map from the list.": "Kliknij  Wczytaj mapy , a potem wybierz mapę z listy.",
    "This map has no cell grid.": "Ta mapa nie ma siatki pól.",
    # database
    "Build": "Zbuduj", "Export tables…": "Eksportuj tabele…", "CATEGORIES": "KATEGORIE", "Details": "Szczegóły",
    "pick a row": "wybierz wiersz", "New from this…": "Nowy z tego…", "Items": "Przedmioty",
    "Costumes & gear": "Stroje", "Monsters": "Potwory", "Drops": "Dropy", "Quests": "Questy",
    "Skills": "Umiejętności", "Buffs": "Buffy", "Description": "Opis",
    "Drops - one per line: item number, chance in %, amount (up to 20)":
        "Dropy - jeden w linii: numer przedmiotu, szansa w %, ilość (maks. 20)",
    # search
    "type at least 2 letters or a number": "wpisz co najmniej 2 litery albo numer",
    "Search inside game files": "Szukaj w plikach gry",
    "build the database first (Database page)": "najpierw zbuduj bazę (zakładka Baza danych)",
    # client
    "Export all…": "Eksportuj wszystko…", "Open EWSF.EWS…": "Otwórz EWSF.EWS…", "GM name colour": "Kolor nicku GM",
    "Open NostaleClientX.exe to change it.": "Otwórz NostaleClientX.exe, żeby go zmienić.",
    "Open NostaleClientX.exe…": "Otwórz NostaleClientX.exe…",
    "Open EWSF.EWS from your NosTale folder to see its start-up pictures.":
        "Otwórz EWSF.EWS z folderu NosTale, żeby zobaczyć obrazki ekranu startowego.",
    "No pictures found in this file.": "W tym pliku nie znaleziono obrazków.",
    "JPEG - save it to view": "JPEG - zapisz, żeby zobaczyć",
    # tools
    "What your client has compared with the other one": "Czym Twój klient różni się od drugiego",
    "The two clients are the same.": "Oba klienty są takie same.",
    "Save the difference as a mod pack…": "Zapisz różnicę jako paczkę modów…", "Translations": "Tłumaczenia",
    "Only missing": "Tylko brakujące", "Double-click a row to edit it in every language.":
        "Kliknij dwukrotnie wiersz, żeby edytować go we wszystkich językach.",
    # about
    "One tool for the NosTale client files": "Jedno narzędzie do plików klienta NosTale",
    "Built on the work of": "Powstało dzięki projektom", "Releases": "Wydania", "Language": "Język",
    "Restart the program to change the language.": "Uruchom program ponownie, żeby zmienić język.",
    # field labels
    "Type": "Typ", "Slot": "Miejsce", "Class": "Klasa", "Made for": "Dla", "Level": "Poziom",
    "Job level": "Poziom pracy", "Gender": "Płeć", "Stats": "Statystyki", "Damage min": "Obrażenia min",
    "Damage max": "Obrażenia max", "Hit rate": "Celność", "Critical chance": "Szansa na krytyk",
    "Critical chance %": "Szansa na krytyk %", "Critical": "Krytyk", "Critical %": "Krytyk %",
    "Melee defence": "Obrona wręcz", "Ranged defence": "Obrona dystansowa", "Magic defence": "Obrona magiczna",
    "Dodge": "Unik", "Element": "Żywioł", "Element (0-4)": "Żywioł (0-4)", "Element rate": "Siła żywiołu",
    "Fire resist.": "Odp. na ogień", "Water resist.": "Odp. na wodę", "Light resist.": "Odp. na światło",
    "Dark resist.": "Odp. na mrok", "Fire resistance": "Odporność na ogień", "Water resistance": "Odporność na wodę",
    "Light resistance": "Odporność na światło", "Dark resistance": "Odporność na mrok", "Upgrade": "Ulepszenie",
    "Upgrade +": "Ulepszenie +", "Speed": "Szybkość", "Effect": "Efekt", "Effect id": "Numer efektu",
    "Effect value": "Wartość efektu", "Rules": "Zasady", "Tradable": "Można handlować", "Droppable": "Można wyrzucić",
    "Heroic": "Heroiczny", "Binds on use": "Przypisuje się", "Buff cards": "Karty buffów", "Race": "Rasa",
    "Boss": "Boss", "XP": "XP", "Job XP": "XP pracy", "Attack": "Atak", "Range": "Zasięg", "Defence": "Obrona",
    "Melee": "Wręcz", "Ranged": "Dystans", "Magic": "Magia", "Behaviour": "Zachowanie",
    "Attacks first": "Atakuje pierwszy", "Notices you at": "Zauważa z", "Notices you at (cells)": "Zauważa z (pól)",
    "Respawn": "Odrodzenie", "Respawn (seconds)": "Odrodzenie (sekundy)", "MP cost": "Koszt MP",
    "CP cost": "Koszt CP", "Price": "Cena", "Price (gold)": "Cena (złoto)", "Area": "Obszar",
    "Cast time": "Czas rzucania", "Cooldown": "Odnowienie", "Upgrades skill": "Ulepsza umiejętność",
    "Needs item": "Wymaga przedmiotu", "Kind": "Rodzaj", "Lasts": "Trwa", "Starts after": "Zaczyna po",
    "Then buff": "Potem buff", "… with chance": "… z szansą", "Effects (raw)": "Efekty (surowe)",
    "Icon number": "Numer ikony", "Class mask": "Maska klas", "Can be traded": "Można handlować",
    "Can be dropped": "Można wyrzucić", "Can be sold": "Można sprzedać", "Reputation": "Reputacja",
    "Miniland points": "Punkty minilandu", "Width": "Szerokość", "Height": "Wysokość",
    "Max cellon level": "Maks. poziom cellonu", "Max cellons": "Maks. cellonów", "SP type": "Typ SP",
}
TABLES = {"pl": PL}


def _system() -> str:
    try:
        code = (locale.getlocale()[0] or os.environ.get("LANG", "") or "").lower()
    except (ValueError, TypeError):
        code = ""
    return "pl" if code.startswith(("pl", "polish")) else "en"


def load() -> str:
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            lang = json.load(f).get("lang", "")
    except (OSError, ValueError):
        lang = ""
    return lang if lang in LANGUAGES else _system()


def save(lang: str) -> None:
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    with open(SETTINGS, "w", encoding="utf-8") as f:
        json.dump({"lang": lang}, f)


LANG = os.environ.get("NOSTALE_TOOLS_LANG") or load()
STRINGS = TABLES.get(LANG, {})


def T(text: str) -> str:
    return STRINGS.get(text, text)
