"""Interface language. English is the source text; other languages are dictionaries.

The choice is kept in ~/.nostale_file_tools/settings.json; the first start follows the system language.
Messages with changing parts (status bar, boxes) are matched by pattern, see MSG_PL.
"""
from __future__ import annotations

import json
import locale
import os

SETTINGS = os.path.join(os.path.expanduser("~"), ".nostale_file_tools", "settings.json")
LANGUAGES = {"en": "English", "pl": "Polski", "de": "Deutsch", "fr": "Français"}

PL = {
    # navigation and page headers
    "Home": "Start", "Explorer": "Eksplorator", "Gallery": "Galeria", "Maps": "Mapy", "Database": "Baza danych",
    "Search": "Szukaj", "Client": "Klient", "About": "O programie",
    "Any .NOS archive - edit texts, replace pictures.": "Dowolne archiwum .NOS - edycja tekstów, podmiana obrazków.",
    "Item icons, textures and pictures - view, export, replace.":
        "Ikony przedmiotów, tekstury i obrazki - podgląd, eksport, podmiana.",
    "Objects, light, fog and walkable cells.":
        "Obiekty, światło, mgła i pola do chodzenia.",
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
PL.update({
    # tools added in 2.6
    "More tools ▾": "Więcej narzędzi ▾", "Tools ▾": "Narzędzia ▾", "More ▾": "Więcej ▾",
    "Check for problems…": "Sprawdź błędy…", "Change many at once…": "Zmień wiele naraz…",
    "Export a table for Excel (CSV)…": "Eksport tabeli do Excela (CSV)…",
    "Import a table (CSV)…": "Import tabeli (CSV)…", "History of changes…": "Historia zmian…",
    "Server world: portals, monsters, shops…": "Świat serwera: portale, potwory, sklepy…",
    "New map from this one…": "Nowa mapa z tej…", "Title": "Tytuł", "Name": "Nazwa", "New map": "Nowa mapa",
    "changed": "zmienionych", "will change": "się zmieni", "Close": "Zamknij",
    "Take the picked changes back": "Cofnij zaznaczone zmiany", "Recipes": "Receptury", "Recipes…": "Receptury…",
    "Export SQL…": "Eksport SQL…", "Check": "Sprawdź", "Check for problems": "Sprawdzanie błędów",
    "Change many at once": "Zmiana wielu naraz",
    "Pick which records, which number and what to do with it. Preview shows the result before anything is changed.":
        "Wybierz które rekordy, którą liczbę i co z nią zrobić. Podgląd pokazuje wynik, zanim cokolwiek się zmieni.",
    "History of changes": "Historia zmian",
    "Every saved change to items, monsters, skills, quests and texts. Pick rows and take them back - also long "
    "after saving. Pictures and maps are not listed (use the .bak file).":
        "Każda zapisana zmiana przedmiotów, potworów, umiejętności, questów i tekstów. Zaznacz wiersze i cofnij je - "
        "także długo po zapisaniu. Obrazków i map tu nie ma (od tego jest plik .bak).",
    "Objects, light and walk grid are copied; the new map gets its own name in every language. Your server must "
    "know the new map too.":
        "Kopiowane są obiekty, światło i pola chodzenia; nowa mapa dostaje własną nazwę w każdym języku. "
        "Twój serwer też musi znać nową mapę.",
    "Server world": "Świat serwera",
    "Portals, monsters, NPCs, shops and recipes are not in the game files - the server keeps them. Set them up "
    "here and export them for your server.":
        "Portali, potworów, NPC, sklepów i receptur nie ma w plikach gry - trzyma je serwer. Ustaw je tutaj "
        "i wyeksportuj dla swojego serwera.",
    "Map": "Mapa", "number for new": "numer dla nowego", "On this map": "Na tej mapie", "Portal": "Portal",
    "shop": "sklep", "NPC": "NPC", "Monster": "Potwór", "double-click a row to open it":
        "kliknij dwa razy wiersz, żeby go otworzyć", "Nothing wrong found.": "Nie znaleziono błędów.",
    "records match": "rekordów pasuje", "Nothing saved yet - the list fills as you save changes.":
        "Nic jeszcze nie zapisano - lista wypełnia się, gdy zapisujesz zmiany.",
    "New map - a copy of": "Nowa mapa - kopia", "portals": "portali", "monsters": "potworów",
    "recipes": "receptur", "not saved": "niezapisane",
    "One recipe per line:   made item, amount  :  ingredient amount, ingredient amount   @ NPC number from the "
    "list (optional).   Example:  1012 1 : 2038 5, 2042 3 @ 1":
        "Jedna receptura w linii:   zrobiony przedmiot, ilość  :  składnik ilość, składnik ilość   @ numer NPC "
        "z listy (opcjonalnie).   Przykład:  1012 1 : 2038 5, 2042 3 @ 1",
    "Pick a tool above and click on the map to put something there.\n\nSelect / move: click a marker, drag it to "
    "another cell.": "Wybierz narzędzie u góry i kliknij na mapie, żeby coś postawić.\n\nZaznacz / przesuń: "
                     "kliknij znacznik i przeciągnij go na inne pole.",
    "Walks around": "Chodzi po mapie", "Shop: item numbers, in the order of the shop slots":
        "Sklep: numery przedmiotów, w kolejności miejsc w sklepie", "warnings": "ostrzeżeń", "errors": "błędów",
    "error": "błąd", "warning": "ostrzeżenie", "Select / move": "Zaznacz / przesuń", "+ Portal": "+ Portal",
    "+ Monster": "+ Potwór", "+ NPC": "+ NPC", "x": "x", "y": "y", "Goes to map": "Prowadzi na mapę",
    "at x": "na x", "at y": "na y", "Type (-1 normal)": "Typ (-1 zwykły)", "Monster number": "Numer potwora",
    "NPC number": "Numer NPC", "Looks (0-7)": "Kierunek (0-7)", "Dialog number": "Numer dialogu",
    "What": "Co", "Level from": "Poziom od", "to": "do", "Name has": "Nazwa zawiera", "Number from": "Numer od",
    "Field": "Pole", "Do": "Zrób", "Preview": "Podgląd", "Number": "Numer",
    "Items": "Przedmioty", "Monsters": "Potwory", "Skills": "Umiejętności", "Buffs": "Buffy", "Quests": "Questy",
    "Item": "Przedmiot", "Skill": "Umiejętność", "Buff": "Buff", "Quest": "Quest",
    "Set to": "Ustaw na", "Add": "Dodaj", "Change by %": "Zmień o %", "Multiply by": "Pomnóż przez",
    "in the file": "w pliku", "taken back": "cofnięta", "changed again": "zmieniona ponownie",
    "Same number twice": "Ten sam numer dwa razy", "No name": "Brak nazwy", "No description": "Brak opisu",
    "No icon": "Brak ikony", "Odd numbers": "Dziwne liczby", "Drop of nothing": "Drop nieistniejącego",
    "Broken quest chain": "Zerwany łańcuch questów", "Missing translation": "Brak tłumaczenia",
    "Damaged record": "Uszkodzony rekord",
    # skill, buff and quest fields
    "Level needed": "Wymagany poziom", "CP cost": "Koszt CP", "Price (gold)": "Cena (złoto)",
    "Class number": "Numer klasy", "MP cost": "Koszt MP", "Cast time (seconds)": "Czas rzucania (sekundy)",
    "Cooldown (seconds)": "Odnowienie (sekundy)", "Range (cells)": "Zasięg (pola)", "Area (cells)": "Obszar (pola)",
    "Target type": "Typ celu", "Hit type": "Typ trafienia", "Item needed (number)": "Wymagany przedmiot (numer)",
    "Upgrade of skill": "Ulepszenie umiejętności", "Group": "Grupa", "Lasts (seconds)": "Trwa (sekundy)",
    "Starts after (seconds)": "Zaczyna po (sekundy)", "Effect id": "Numer efektu",
    "Then gives buff": "Potem daje buff", "Chance of that %": "Szansa na to %", "Quest type": "Typ questa",
    "Level to": "Poziom do", "Next quest (-1 = none)": "Następny quest (-1 = brak)",
    "Goal: first number": "Cel: pierwsza liczba", "Goal: second number": "Cel: druga liczba",
    "Goal: third number": "Cel: trzecia liczba", "Goal: amount": "Cel: ilość", "Target map": "Mapa celu",
    "Target x": "Cel x", "Target y": "Cel y", "Prize 1 (-1 = none)": "Nagroda 1 (-1 = brak)",
    "Prize 2": "Nagroda 2", "Prize 3": "Nagroda 3", "Prize 4": "Nagroda 4",
    "number": "numer", "name": "nazwa", "now": "teraz", "after": "potem", "when": "kiedy", "file": "plik",
    "change": "zmiana", "state": "stan", "kind": "rodzaj", "group": "grupa", "problem": "problem", "what": "co",
    "where": "gdzie", "level": "poziom", "price": "cena", "monster": "potwór", "drops": "dropy", "size": "rozmiar",
    "type": "typ", "map": "mapa",
    "Play": "Odtwórz", "Stop": "Stop", "Shadow": "Cień", "Sun": "Słońce", "Fog": "Mgła", "Fog start": "Mgła od",
    "Fog end": "Mgła do", "Tilt °": "Pochylenie °", "Turn °": "Obrót °",
})

# Messages with changing parts: English template -> Polish template ({} = the changing part, same order).
MSG_PL = {
    "Reading {}…": "Wczytuję {}…",
    "Changed {} in {} - press Save to write it to the file.": "Zmieniono {} w {} - naciśnij Zapisz, żeby zapisać do pliku.",
    "Saved a copy as {} - the original file is unchanged": "Zapisano kopię jako {} - oryginalny plik bez zmian",
    "Changes discarded.": "Zmiany odrzucone.", "Opened {}": "Otwarto {}",
    "Extracting {} files…": "Wypakowuję {} plików…", "Extracted {} files to {}": "Wypakowano {} plików do {}",
    "{}: {} pictures": "{}: {} obrazków", "Saved {} pictures to {}": "Zapisano {} obrazków do {}",
    "Reading the maps…": "Wczytuję mapy…", "{} maps · pick one on the left": "{} map · wybierz jedną z listy po lewej",
    "Path test: {} steps between ({}, {}) and ({}, {}).": "Test drogi: {} kroków między ({}, {}) a ({}, {}).",
    "Copy placed next to the original - drag it where you want it.":
        "Kopia stoi obok oryginału - przeciągnij ją tam, gdzie chcesz.",
    "Copied model #{} - open any map and press Paste.": "Skopiowano model #{} - otwórz dowolną mapę i naciśnij Wklej.",
    "Pasted in the middle of the view - drag it into place.": "Wklejono na środku widoku - przeciągnij na miejsce.",
    "Unpacking archives and building the database…": "Rozpakowuję archiwa i buduję bazę danych…",
    "Database ready ({}): {}": "Baza gotowa ({}): {}",
    "Comparing the two clients…": "Porównuję dwa klienty…", "Compared with {}: {} differences": "Porównano z {}: {} różnic",
    "{} tables for NosTale Client Studio written to {}": "Zapisano {} tabel dla NosTale Client Studio do {}",
    "Searching the game files for “{}”…": "Szukam „{}” w plikach gry…", "Found {} lines.": "Znaleziono {} linii.",
    "Exporting data for the server…": "Eksportuję dane dla serwera…", "Server files in {}: {}": "Pliki dla serwera w {}: {}",
    "Building the mod pack…": "Buduję paczkę modów…", "Mod pack saved ({}): {}": "Paczka modów zapisana ({}): {}",
    "Applying the mod pack…": "Nakładam paczkę modów…", "Mod pack applied: {}": "Paczka modów nałożona: {}",
    "{} pictures in {}": "{} obrazków w {}",
    "Saved {} (the original is kept as .bak)": "Zapisano {} (oryginał zostaje jako .bak)",
    "Discard changes": "Odrzuć zmiany", "Forget all unsaved changes?": "Porzucić wszystkie niezapisane zmiany?",
    "Cannot open": "Nie można otworzyć",
    "This file could not be read as a NosTale archive.\n\n{}": "Tego pliku nie da się odczytać jako archiwum NosTale.\n\n{}",
    "Could not open the file.": "Nie udało się otworzyć pliku.", "Saved {}": "Zapisano {}",
    "Extract failed": "Wypakowanie nie powiodło się", "Extract": "Wypakuj",
    "Select one or more files first (Ctrl or Shift + click).": "Najpierw zaznacz jeden lub więcej plików (Ctrl lub Shift + klik).",
    "Not an image archive.\n\n{}": "To nie jest archiwum z obrazkami.\n\n{}", "No pictures": "Brak obrazków",
    "This archive has no pictures - open it in the Explorer.": "To archiwum nie ma obrazków - otwórz je w Eksploratorze.",
    "Replace": "Podmień", "Click a picture first.": "Najpierw kliknij obrazek.",
    "Sprites with many frames can be viewed and saved as PNG, but not replaced yet.":
        "Sprite'y z wieloma klatkami można oglądać i zapisywać do PNG, ale jeszcze nie podmieniać.",
    "Not found": "Nie znaleziono",
    "{} not found.\n\nChoose the NostaleData folder on the Home page.": "Nie znaleziono {}.\n\nWybierz folder NostaleData na stronie Start.",
    "Cannot read the maps": "Nie można wczytać map",
    "Path test: that cell is blocked - click a light (walkable) cell.": "Test drogi: to pole jest zablokowane - kliknij jasne pole.",
    "Path test: now click the end point.": "Test drogi: teraz kliknij punkt końcowy.",
    "Path test: there is no way between these two points.": "Test drogi: między tymi punktami nie ma przejścia.",
    "Nothing to undo.": "Nie ma czego cofać.", "Click an object first, then Copy.": "Najpierw kliknij obiekt, potem Kopiuj.",
    "Nothing copied yet - select an object and press Copy.": "Nic jeszcze nie skopiowano - zaznacz obiekt i naciśnij Kopiuj.",
    "Files not found": "Nie znaleziono plików",
    "Missing:\n{}\n\nChoose the NostaleData folder of your client on the Home page.":
        "Brakuje:\n{}\n\nWybierz folder NostaleData swojego klienta na stronie Start.",
    "Build failed": "Budowanie nie powiodło się", "Edit": "Edycja",
    "Pick an item, monster, skill, buff or quest in the list first.":
        "Najpierw wybierz z listy przedmiot, potwora, umiejętność, buff albo quest.",
    "Compare failed": "Porównanie nie powiodło się", "Translations": "Tłumaczenia",
    "No NSlangData_*.NOS files in the game folder.": "W folderze gry nie ma plików NSlangData_*.NOS.",
    "Build the database first (Database page).": "Najpierw zbuduj bazę danych (strona Baza danych).",
    "Load the maps first (Load maps).": "Najpierw wczytaj mapy (Wczytaj mapy).",
    "No sound files found next to the game data.": "Nie znaleziono plików dźwiękowych obok danych gry.",
    "Search failed": "Szukanie nie powiodło się", "Save first": "Najpierw zapisz",
    "You have unsaved changes - press Save (or Discard) first.": "Masz niezapisane zmiany - najpierw naciśnij Zapisz (albo Odrzuć).",
    "Export failed": "Eksport nie powiódł się", "Mod pack": "Paczka modów",
    "Nothing to pack yet.\n\nA pack holds the difference between your files and their .bak originals - change "
    "something and save it first.": "Nie ma jeszcze czego pakować.\n\nPaczka to różnica między Twoimi plikami a "
                                    "oryginałami .bak - najpierw coś zmień i zapisz.",
    "Mod pack failed": "Paczka modów nie powiodła się", "Mod pack: no differences found.": "Paczka modów: nie znaleziono różnic.",
    "Apply mod pack": "Nałóż paczkę modów",
    "{}\n\nIt changes:\n{}\n\nOriginals are kept as .bak. Close the game first. Apply it?":
        "{}\n\nZmienia:\n{}\n\nOryginały zostają jako .bak. Najpierw zamknij grę. Nałożyć?",
    "{}\n\nIf the game is running, close it and try again.": "{}\n\nJeśli gra jest włączona, zamknij ją i spróbuj ponownie.",
    "Export": "Eksport", "Build the database first.": "Najpierw zbuduj bazę danych.", "Tables copied to {}": "Tabele skopiowane do {}",
    "Cannot save": "Nie można zapisać", "Cannot read the picture": "Nie można odczytać obrazka", "Different size": "Inny rozmiar",
    "The picture in the game is {} x {} px, yours is {} x {} px.\n\nResize yours to fit?":
        "Obrazek w grze ma {} x {} px, Twój ma {} x {} px.\n\nZmienić rozmiar Twojego, żeby pasował?",
    "Cannot replace": "Nie można podmienić", "Character not allowed": "Niedozwolony znak",
    "The game file uses the {} code page and cannot store “{}”. Use another character.":
        "Plik gry używa strony kodowej {} i nie zapisze „{}”. Użyj innego znaku.",
    "Cannot read this map": "Nie można odczytać tej mapy", "Scene": "Scena", "Use whole numbers.": "Używaj liczb całkowitych.",
    "Object": "Obiekt", "Use numbers, for example 12.5": "Używaj liczb, na przykład 12.5",
    "Cannot edit": "Nie można edytować", "Cannot copy": "Nie można skopiować",
    "This is not a mod pack.\n\n{}": "To nie jest paczka modów.\n\n{}",
    "{} is in use or read-only.\n\nClose the game (and the launcher) and press Save again.":
        "Plik {} jest w użyciu albo tylko do odczytu.\n\nZamknij grę (i launcher) i naciśnij Zapisz jeszcze raz.",
    "Check the numbers": "Sprawdź liczby", "Use whole numbers.\n\n{}": "Używaj liczb całkowitych.\n\n{}",
    "The {} game files cannot store “{}”.": "Pliki gry {} nie zapiszą „{}”.", "Number": "Numer",
    "Use a whole number that is not taken yet.": "Podaj liczbę całkowitą, która nie jest jeszcze zajęta.",
    "{}: “{}” cannot be stored in this language's game file.": "{}: „{}” nie da się zapisać w pliku gry tego języka.",
    "Checking the game data…": "Sprawdzam dane gry…", "Check done: {} errors, {} warnings": "Sprawdzono: {} błędów, {} ostrzeżeń",
    "Table": "Tabela",
    "Open Items, Monsters, Skills, Buffs or Quests in the Database first.":
        "Najpierw otwórz w Bazie danych Przedmioty, Potwory, Umiejętności, Buffy albo Questy.",
    "Saved {} {}s to {}": "Zapisano {} rekordów ({}) do {}",
    "Map {} “{}” made from map {} - press Save to write it to the files.":
        "Mapa {} „{}” zrobiona z mapy {} - naciśnij Zapisz, żeby zapisać do plików.",
    "Database": "Baza danych", "Build the database first (Database → Build).": "Najpierw zbuduj bazę danych (Baza danych → Zbuduj).",
    "Check failed": "Sprawdzanie nie powiodło się", "Import": "Import",
    "The table is the same as the game data - nothing to change.": "Tabela jest taka sama jak dane gry - nie ma czego zmieniać.",
    "Took back {} change{} - press Save to write the file": "Cofnięto zmian: {}{} - naciśnij Zapisz, żeby zapisać plik",
    "These changes are already taken back.": "Te zmiany są już cofnięte.", "New map": "Nowa mapa",
    "Load the maps and open the map you want to copy first.": "Najpierw wczytaj mapy i otwórz mapę, którą chcesz skopiować.",
    "Reading the maps… open the server world again in a moment.": "Wczytuję mapy… za chwilę otwórz świat serwera jeszcze raz.",
    "Server world saved to {}": "Świat serwera zapisany w {}", "Check": "Sprawdź", "Nothing wrong found.": "Nie znaleziono błędów.",
    "{}\n\nApply?": "{}\n\nZastosować?", "History": "Historia", "Pick one or more rows first.": "Najpierw zaznacz jeden lub więcej wierszy.",
    "Map": "Mapa", "Map {} has no walk grid.": "Mapa {} nie ma pól chodzenia.",
    "Exported the server world to {} (and .json next to it)": "Świat serwera wyeksportowany do {} (i plik .json obok)",
    "Server world": "Świat serwera", "Save the changes?": "Zapisać zmiany?",
    "Use numbers in the level, number and amount boxes.": "W polach poziomu, numeru i ilości wpisz liczby.",
    "{} of these were changed again later. Taking them back also removes those later changes.\n\nGo on?":
        "{} z nich zmieniono później jeszcze raz. Cofnięcie usunie też te późniejsze zmiany.\n\nKontynuować?",
    "Recipes": "Receptury", "Undone - map {}{}": "Cofnięto - mapa {}{}", "Ready.": "Gotowe.",
    "✎  {} unsaved changes · {}": "✎  Niezapisane zmiany: {} · {}", "✎  {} unsaved change · {}": "✎  Niezapisana zmiana: {} · {}",
    "{} numbers in {} {}s will change.": "Zmieni się {} liczb w {} rekordach ({}).",
    "{} numbers in {} {}s will change, and {} names.": "Zmieni się {} liczb w {} rekordach ({}) i {} nazw.",
}
MSG_PL.update({
    "Animation #{}: {} steps": "Animacja #{}: {} kroków", ", loops": ", w pętli",
    "Play shows the frames in the order the game uses.": "Odtwórz pokazuje klatki w kolejności używanej przez grę.",
    "One entry holds the frames of one look. Replace… swaps the frame you see for your own PNG.":
        "Jeden wpis to klatki jednego wyglądu. Podmień… zamienia widoczną klatkę na Twój PNG.",
})
PL.update({
    "+ Button": "+ Przycisk", "+ Text line": "+ Linia tekstu", "Button does": "Przycisk robi", "Copy dialog": "Kopiuj dialog",
    ". n_talk N 0 = open page N of this dialog  ·  . n_run N 0 = run server action N  ·  . shopping N 0 = open the shop":
        ". n_talk N 0 = otwórz stronę N tego dialogu  ·  . n_run N 0 = akcja serwera N  ·  . shopping N 0 = otwórz sklep",
    "A quest names up to four of these by number. Double-click one to change it.":
        "Quest wskazuje do czterech z nich po numerze. Kliknij dwa razy, żeby zmienić.",
    "Bad": "Zły", "Good": "Dobry", "Neutral": "Neutralny", "Fire": "Ogień", "Water": "Woda", "Light": "Światło",
    "Dark": "Ciemność", "HP": "HP", "MP": "MP", "Delete line": "Usuń linię", "Import SQL…": "Import SQL…",
    "Gold: amount": "Złoto: ilość", "Gold: per monster killed": "Złoto: za każdego zabitego potwora",
    "Hero XP: % of a level (%, level)": "XP bohatera: % poziomu (%, poziom)",
    "Item that fits the class, 5th = amount": "Przedmiot pasujący do klasy, 5. liczba = ilość",
    "Items (up to 4 numbers), 5th = amount": "Przedmioty (do 4 numerów), 5. liczba = ilość",
    "NPC dialogs": "Dialogi NPC", "NPC dialogs…": "Dialogi NPC…", "Number 1": "Liczba 1", "Number 2": "Liczba 2",
    "Number 3": "Liczba 3", "Number 4": "Liczba 4", "Number 5": "Liczba 5", "One item out of these": "Jeden przedmiot z tych",
    "Prize of nothing": "Nagroda nieistniejąca", "Prizes…": "Nagrody…", "Quest prize": "Nagroda za quest",
    "Quest prizes": "Nagrody za questy", "Quest prizes…": "Nagrody za questy…", "Raise level to": "Podnieś poziom do",
    "Raise level, job level to": "Podnieś poziom i poziom klasy do", "Text": "Tekst",
    "What an NPC says and which buttons it shows. The dialog number is the one you give an NPC in the server world.":
        "Co mówi NPC i jakie pokazuje przyciski. Numer dialogu to ten, który wpisujesz NPC w świecie serwera.",
    "Which numbers are used depends on the kind: an amount, a percentage and a level, or item numbers. -1 = not used. "
    "The kinds are named after the notes in the game file itself.":
        "To, które liczby są używane, zależy od rodzaju: ilość, procent i poziom albo numery przedmiotów. "
        "-1 = nieużywane. Nazwy rodzajów pochodzą z notatek w samym pliku gry.",
    "XP: % of a level (%, level)": "XP: % poziomu (%, poziom)", "XP: per monster killed": "XP: za każdego zabitego potwora",
    "button": "przycisk", "does": "robi", "page": "strona", "tag": "znacznik", "text": "tekst", "title": "tytuł",
})
MSG_PL.update({
    "Added {} things from the file.{}": "Dodano {} rzeczy z pliku.{}",
    "The {} language file has no NPC texts.": "Plik językowy {} nie ma tekstów NPC.",
    "Pick a prize to copy first.": "Najpierw wybierz nagrodę do skopiowania.",
})
PL.update({'A backup is a copy of every file this tool can change (game data, languages, icons, maps, start-up pictures), kept in the RGBackup folder next to the game. Restore puts all of them back at once. Close the game first.': 'Kopia '
                                                                                                                                                                                                                             'to '
                                                                                                                                                                                                                             'wszystkie '
                                                                                                                                                                                                                             'pliki, '
                                                                                                                                                                                                                             'które '
                                                                                                                                                                                                                             'ten '
                                                                                                                                                                                                                             'program '
                                                                                                                                                                                                                             'może '
                                                                                                                                                                                                                             'zmienić '
                                                                                                                                                                                                                             '(dane '
                                                                                                                                                                                                                             'gry, '
                                                                                                                                                                                                                             'języki, '
                                                                                                                                                                                                                             'ikony, '
                                                                                                                                                                                                                             'mapy, '
                                                                                                                                                                                                                             'obrazki '
                                                                                                                                                                                                                             'startowe), '
                                                                                                                                                                                                                             'trzymane '
                                                                                                                                                                                                                             'w '
                                                                                                                                                                                                                             'folderze '
                                                                                                                                                                                                                             'RGBackup '
                                                                                                                                                                                                                             'obok '
                                                                                                                                                                                                                             'gry. '
                                                                                                                                                                                                                             'Przywracanie '
                                                                                                                                                                                                                             'wgrywa '
                                                                                                                                                                                                                             'je '
                                                                                                                                                                                                                             'wszystkie '
                                                                                                                                                                                                                             'naraz. '
                                                                                                                                                                                                                             'Najpierw '
                                                                                                                                                                                                                             'zamknij '
                                                                                                                                                                                                                             'grę.',
 'Add a new icon…': 'Dodaj nową ikonę…',
 'Backups of the client': 'Kopie zapasowe klienta',
 'Backups of the client…': 'Kopie zapasowe klienta…',
 'Buff number': 'Numer buffa',
 'Buttons that open another page of this dialog work here.': 'Przyciski otwierające inną stronę tego dialogu tutaj '
                                                             'działają.',
 'Category': 'Kategoria',
 'Delete…': 'Usuń…',
 'Each row is one effect: its type, a variant (0-4) and up to three numbers. Type 0 = empty. The name on the right is what the game calls that type and variant.': 'Każdy '
                                                                                                                                                                   'wiersz '
                                                                                                                                                                   'to '
                                                                                                                                                                   'jeden '
                                                                                                                                                                   'efekt: '
                                                                                                                                                                   'jego '
                                                                                                                                                                   'typ, '
                                                                                                                                                                   'wariant '
                                                                                                                                                                   '(0-4) '
                                                                                                                                                                   'i '
                                                                                                                                                                   'do '
                                                                                                                                                                   'trzech '
                                                                                                                                                                   'liczb. '
                                                                                                                                                                   'Typ '
                                                                                                                                                                   '0 '
                                                                                                                                                                   '= '
                                                                                                                                                                   'pusty. '
                                                                                                                                                                   'Nazwa '
                                                                                                                                                                   'po '
                                                                                                                                                                   'prawej '
                                                                                                                                                                   'to '
                                                                                                                                                                   'to, '
                                                                                                                                                                   'jak '
                                                                                                                                                                   'gra '
                                                                                                                                                                   'nazywa '
                                                                                                                                                                   'ten '
                                                                                                                                                                   'typ '
                                                                                                                                                                   'i '
                                                                                                                                                                   'wariant.',
 'Effect types': 'Typy efektów',
 'Effects…': 'Efekty…',
 'Everyone': 'Wszyscy',
 'Everywhere': 'Wszędzie',
 'Fishing spot': 'Łowisko',
 'Fishing spots': 'Łowiska',
 'For': 'Dla',
 'Item number': 'Numer przedmiotu',
 'List of effect types…': 'Lista typów efektów…',
 'Make a backup now': 'Zrób kopię teraz',
 'Map number': 'Numer mapy',
 'Member 1 (monster number)': 'Członek 1 (numer potwora)',
 'Member 2 (monster number)': 'Członek 2 (numer potwora)',
 'Member 3 (monster number)': 'Członek 3 (numer potwora)',
 'Member 4 (monster number)': 'Członek 4 (numer potwora)',
 'More lists': 'Więcej list',
 'New place': 'Nowe miejsce',
 'NosMall offer': 'Oferta NosMall',
 'NosMall offers': 'Oferty NosMall',
 'Nothing else in the game data uses it.': 'Nic innego w danych gry tego nie używa.',
 'Only in the Celestial Spire': 'Tylko w Niebiańskiej Wieży',
 'Pet and partner': 'Zwierzak i partner',
 'Price (first COST number)': 'Cena (pierwsza liczba COST)',
 'Put this map here': 'Przypisz tu tę mapę',
 'Restore…': 'Przywróć…',
 'Second item number': 'Drugi numer przedmiotu',
 'Sets of four pets or partners that give a buff when they are all owned.': 'Zestawy czterech zwierzaków lub '
                                                                            'partnerów, które dają buff, gdy masz je '
                                                                            'wszystkie.',
 'Sub-category': 'Podkategoria',
 'Take records from another client': 'Weź rekordy z innego klienta',
 'Take records from another client…': 'Weź rekordy z innego klienta…',
 'Take the picked records': 'Weź zaznaczone rekordy',
 'Team': 'Drużyna',
 'Teams': 'Drużyny',
 'Teams, fishing, NosMall…': 'Drużyny, łowienie, NosMall…',
 'The character': 'Postać',
 'The dots of the big world map. A map points at one of them (world map number and place number). Click on the picture to move the picked place, or add a new one.': 'Kropki '
                                                                                                                                                                     'na '
                                                                                                                                                                     'dużej '
                                                                                                                                                                     'mapie '
                                                                                                                                                                     'świata. '
                                                                                                                                                                     'Mapa '
                                                                                                                                                                     'wskazuje '
                                                                                                                                                                     'jedną '
                                                                                                                                                                     'z '
                                                                                                                                                                     'nich '
                                                                                                                                                                     '(numer '
                                                                                                                                                                     'mapy '
                                                                                                                                                                     'świata '
                                                                                                                                                                     'i '
                                                                                                                                                                     'numer '
                                                                                                                                                                     'miejsca). '
                                                                                                                                                                     'Kliknij '
                                                                                                                                                                     'na '
                                                                                                                                                                     'obrazku, '
                                                                                                                                                                     'żeby '
                                                                                                                                                                     'przesunąć '
                                                                                                                                                                     'zaznaczone '
                                                                                                                                                                     'miejsce, '
                                                                                                                                                                     'albo '
                                                                                                                                                                     'dodaj '
                                                                                                                                                                     'nowe.',
 'The offers of the item shop, for the language of the database.': 'Oferty sklepu przedmiotów, dla języka bazy '
                                                                   'danych.',
 'The partner': 'Partner',
 'The pet': 'Zwierzak',
 'This record has no effect slots.': 'Ten rekord nie ma miejsc na efekty.',
 'Where fish can be caught, from which level, and what comes out.': 'Gdzie można łowić ryby, od jakiego poziomu i co '
                                                                    'można złowić.',
 'Where used…': 'Gdzie używane…',
 'Works': 'Działa',
 'World map': 'Mapa świata',
 'World map places': 'Miejsca na mapie świata',
 'World map places…': 'Miejsca na mapie świata…',
 'always': 'zawsze',
 'chance': 'szansa',
 'different': 'inny',
 'effect': 'efekt',
 'extra': 'dodatkowy',
 'first value': 'pierwsza liczba',
 'in mode': 'w trybie',
 'main': 'główny',
 'new': 'nowy',
 'not in the other client': 'nie ma w drugim kliencie',
 'places use it': 'miejsc tego używa',
 'records the other client has new or different': 'rekordów, które drugi klient ma nowe lub inne',
 'second value': 'druga liczba',
 'third value': 'trzecia liczba',
 'triggered': 'wyzwalany',
 'variant': 'wariant',
 'Fish - one per line: item number, chance in %': 'Ryby - jedna na linię: numer przedmiotu, szansa w %',
 'Other catches - one per line: item number, chance in %': 'Inne zdobycze - jedna na linię: numer przedmiotu, szansa '
                                                           'w %',
 'Effects': 'Efekty',
 'Where used': 'Gdzie używane'})
MSG_PL.update({'New icon #{} - type this number as Icon number in an item.': 'Nowa ikona #{} - wpisz ten numer jako Numer ikony w '
                                                               'przedmiocie.',
 'New icon': 'Nowa ikona',
 'Open NSipData.NOS in the Gallery first - new icons go there.': 'Najpierw otwórz NSipData.NOS w Galerii - tam '
                                                                 'trafiają nowe ikony.',
 'Copying the client files…': 'Kopiuję pliki klienta…',
 'Backup made in {}': 'Kopia zrobiona w {}',
 'Restored {} files from the backup. Build the database again.': 'Przywrócono {} plików z kopii. Zbuduj bazę danych '
                                                                 'jeszcze raz.',
 'Pick a row to copy first.': 'Najpierw wybierz wiersz do skopiowania.',
 'Take records': 'Weź rekordy',
 'World map': 'Mapa świata',
 'Backup': 'Kopia zapasowa',
 'Pick a backup first.': 'Najpierw wybierz kopię.',
 'Restore': 'Przywróć',
 'Put every file of this backup back?\n\nWhat you changed after it is lost. Close the game first.': 'Wgrać z '
                                                                                                    'powrotem '
                                                                                                    'wszystkie pliki '
                                                                                                    'z tej kopii?\n'
                                                                                                    '\n'
                                                                                                    'To, co '
                                                                                                    'zmieniłeś po '
                                                                                                    'niej, '
                                                                                                    'przepadnie. '
                                                                                                    'Najpierw '
                                                                                                    'zamknij grę.',
 'Delete this backup?': 'Usunąć tę kopię?',
 'Backup failed': 'Kopia nie powiodła się',
 'A file is in use or read-only.\n\nClose the game (and the launcher) and try again.': 'Plik jest w użyciu albo '
                                                                                       'tylko do odczytu.\n'
                                                                                       '\n'
                                                                                       'Zamknij grę (i launcher) i '
                                                                                       'spróbuj ponownie.',
 'Delete {} {} {}?': 'Usunąć {} {} {}?'})
PL.update({'+ Step after this': '+ Krok po tym',
 "A rough estimate: base attack of the class at that level plus the weapon, minus the monster's defence. No upgrades, skills, buffs, elements or critical hits - use it to compare monsters, not as an exact number.": 'Zgrubny '
                                                                                                                                                                                                                       'szacunek: '
                                                                                                                                                                                                                       'bazowy '
                                                                                                                                                                                                                       'atak '
                                                                                                                                                                                                                       'klasy '
                                                                                                                                                                                                                       'na '
                                                                                                                                                                                                                       'danym '
                                                                                                                                                                                                                       'poziomie '
                                                                                                                                                                                                                       'plus '
                                                                                                                                                                                                                       'broń, '
                                                                                                                                                                                                                       'minus '
                                                                                                                                                                                                                       'obrona '
                                                                                                                                                                                                                       'potwora. '
                                                                                                                                                                                                                       'Bez '
                                                                                                                                                                                                                       'ulepszeń, '
                                                                                                                                                                                                                       'umiejętności, '
                                                                                                                                                                                                                       'buffów, '
                                                                                                                                                                                                                       'żywiołów '
                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                       'trafień '
                                                                                                                                                                                                                       'krytycznych '
                                                                                                                                                                                                                       '- '
                                                                                                                                                                                                                       'służy '
                                                                                                                                                                                                                       'do '
                                                                                                                                                                                                                       'porównywania '
                                                                                                                                                                                                                       'potworów, '
                                                                                                                                                                                                                       'nie '
                                                                                                                                                                                                                       'jako '
                                                                                                                                                                                                                       'dokładna '
                                                                                                                                                                                                                       'liczba.',
 'Acts': 'Akty',
 'Adventurer': 'Poszukiwacz przygód',
 'Also make a folder for players (pack + file to double-click + readme)': 'Zrób też folder dla graczy (paczka + plik '
                                                                          'do dwukliku + readme)',
 'Amount': 'Ilość',
 'Archer': 'Łucznik',
 'Calculate': 'Oblicz',
 'Charts': 'Wykresy',
 'Charts…': 'Wykresy…',
 'Create mod pack': 'Utwórz paczkę modów',
 'Damage calculator': 'Kalkulator obrażeń',
 'Damage calculator…': 'Kalkulator obrażeń…',
 'Drop table': 'Tabela dropów',
 'Drop table of the whole game': 'Tabela dropów całej gry',
 'Drop table of the whole game…': 'Tabela dropów całej gry…',
 'Empty folder for the website': 'Pusty folder na stronę',
 'Favourites and recent': 'Ulubione i ostatnie',
 'Favourites and recent…': 'Ulubione i ostatnie…',
 'Fill with the original text': 'Wypełnij oryginalnym tekstem',
 'Item price by level': 'Cena przedmiotów wg poziomu',
 'Logarithmic scale': 'Skala logarytmiczna',
 'Mage': 'Mag',
 'Martial artist': 'Mistrz sztuk walki',
 'Missing translations': 'Brakujące tłumaczenia',
 'Missing translations…': 'Brakujące tłumaczenia…',
 'Mod pack': 'Paczka modów',
 'Monster HP by level': 'HP potworów wg poziomu',
 'Monster XP by level': 'XP potworów wg poziomu',
 'NPC dialog': 'dialog NPC',
 'Name of the template': 'Nazwa szablonu',
 'Name of your server (shown at the top of the page)': 'Nazwa Twojego serwera (widoczna na górze strony)',
 'One hit': 'Jeden cios',
 'Patch notes': 'Lista zmian',
 'Patch notes from the history…': 'Lista zmian z historii…',
 'Picture': 'Obrazek',
 'Plugins folder': 'Folder wtyczek',
 'Save these values as a template…': 'Zapisz te wartości jako szablon…',
 'Save…': 'Zapisz…',
 'Since': 'Od',
 'Swordsman': 'Szermierz',
 'Template': 'Szablon',
 'Template ▾': 'Szablon ▾',
 'Texts the database language has and another language lacks. Fill them with the original text so nothing shows up empty, or save them as a table, have it translated, and read it back. Nothing is sent anywhere by this program.': 'Teksty, '
                                                                                                                                                                                                                                     'które '
                                                                                                                                                                                                                                     'ma '
                                                                                                                                                                                                                                     'język '
                                                                                                                                                                                                                                     'bazy '
                                                                                                                                                                                                                                     'danych, '
                                                                                                                                                                                                                                     'a '
                                                                                                                                                                                                                                     'których '
                                                                                                                                                                                                                                     'brakuje '
                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                     'innym '
                                                                                                                                                                                                                                     'języku. '
                                                                                                                                                                                                                                     'Wypełnij '
                                                                                                                                                                                                                                     'je '
                                                                                                                                                                                                                                     'oryginalnym '
                                                                                                                                                                                                                                     'tekstem, '
                                                                                                                                                                                                                                     'żeby '
                                                                                                                                                                                                                                     'nic '
                                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                                     'było '
                                                                                                                                                                                                                                     'puste, '
                                                                                                                                                                                                                                     'albo '
                                                                                                                                                                                                                                     'zapisz '
                                                                                                                                                                                                                                     'je '
                                                                                                                                                                                                                                     'jako '
                                                                                                                                                                                                                                     'tabelę, '
                                                                                                                                                                                                                                     'daj '
                                                                                                                                                                                                                                     'do '
                                                                                                                                                                                                                                     'przetłumaczenia '
                                                                                                                                                                                                                                     'i '
                                                                                                                                                                                                                                     'wczytaj '
                                                                                                                                                                                                                                     'z '
                                                                                                                                                                                                                                     'powrotem. '
                                                                                                                                                                                                                                     'Program '
                                                                                                                                                                                                                                     'nigdzie '
                                                                                                                                                                                                                                     'niczego '
                                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                                     'wysyła.',
 "The beginner's tutorial is a list of steps: talk to an NPC, give a quest, wait until it is done, pay the prize. On the right: the acts and how many parts each one has.": 'Samouczek '
                                                                                                                                                                            'dla '
                                                                                                                                                                            'początkujących '
                                                                                                                                                                            'to '
                                                                                                                                                                            'lista '
                                                                                                                                                                            'kroków: '
                                                                                                                                                                            'rozmowa '
                                                                                                                                                                            'z '
                                                                                                                                                                            'NPC, '
                                                                                                                                                                            'danie '
                                                                                                                                                                            'questa, '
                                                                                                                                                                            'czekanie '
                                                                                                                                                                            'na '
                                                                                                                                                                            'jego '
                                                                                                                                                                            'ukończenie, '
                                                                                                                                                                            'wypłata '
                                                                                                                                                                            'nagrody. '
                                                                                                                                                                            'Po '
                                                                                                                                                                            'prawej: '
                                                                                                                                                                            'akty '
                                                                                                                                                                            'i '
                                                                                                                                                                            'ile '
                                                                                                                                                                            'części '
                                                                                                                                                                            'ma '
                                                                                                                                                                            'każdy '
                                                                                                                                                                            'z '
                                                                                                                                                                            'nich.',
 'There is no monster with that number.': 'Nie ma potwora o tym numerze.',
 'Tutorial script and acts': 'Skrypt samouczka i akty',
 'Tutorial script and acts…': 'Skrypt samouczka i akty…',
 'Use': 'Użyj',
 'Use whole numbers.': 'Używaj liczb całkowitych.',
 'Website': 'Strona WWW',
 'Website with your database…': 'Strona WWW z Twoją bazą…',
 'What changed since the day you pick, written out for your players. Made from the history of saved changes.': 'Co '
                                                                                                               'zmieniło '
                                                                                                               'się '
                                                                                                               'od '
                                                                                                               'wybranego '
                                                                                                               'dnia, '
                                                                                                               'spisane '
                                                                                                               'dla '
                                                                                                               'graczy. '
                                                                                                               'Tworzone '
                                                                                                               'z '
                                                                                                               'historii '
                                                                                                               'zapisanych '
                                                                                                               'zmian.',
 'about': 'około',
 'act': 'akt',
 'amount': 'ilość',
 'far from the others of their level (red)': 'daleko od reszty na swoim poziomie (czerwone)',
 'first': 'pierwsze',
 'give quest': 'daj quest',
 'hide the target arrow': 'ukryj strzałkę celu',
 'hits': 'ciosów',
 'item': 'przedmiot',
 'key': 'klucz',
 'list': 'lista',
 'meaning': 'znaczenie',
 'move the mouse over a dot, click to open it': 'najedź myszką na kropkę, kliknij, żeby otworzyć',
 'open a window': 'otwórz okno',
 'part': 'część',
 'pay out quest prize': 'wypłać nagrodę za quest',
 'recent': 'ostatnie',
 'records': 'rekordów',
 'run action': 'uruchom akcję',
 'show help page': 'pokaż stronę pomocy',
 'show the target arrow': 'pokaż strzałkę celu',
 'step': 'krok',
 'table': 'tabela',
 'texts are missing': 'tekstów brakuje',
 'wait (seconds)': 'czekaj (sekundy)',
 'wait until quest is done': 'czekaj na ukończenie questa',
 'with': 'z',
 '★ in the database adds a record here. Double-click a row to open it.': '★ w bazie danych dodaje tu rekord. Dwuklik '
                                                                         'na wierszu otwiera go.'})
MSG_PL.update({'Copied.': 'Skopiowano.',
 'Redone: {} {}': 'Ponowiono: {} {}',
 'Saved {} drops to {}': 'Zapisano {} dropów do {}',
 'Saved {} texts to {}': 'Zapisano {} tekstów do {}',
 'Template “{}” put into the form - press Apply to keep it.': 'Szablon „{}” wstawiony do formularza - naciśnij '
                                                              'Zastosuj, żeby go zachować.',
 'Template “{}” saved.': 'Szablon „{}” zapisany.',
 'Tutorial': 'Samouczek',
 'Undone: {} {}  (Ctrl+Y puts it back)': 'Cofnięto: {} {}  (Ctrl+Y przywraca)',
 'Website written to {}: {} items, {} monsters, {} icons. Open index.html to see it.': 'Strona zapisana w {}: {} '
                                                                                       'przedmiotów, {} potworów, {} '
                                                                                       'ikon. Otwórz index.html, '
                                                                                       'żeby ją zobaczyć.',
 'Writing the website…': 'Zapisuję stronę…',
 'Choose your game folder (the one with NostaleData inside)': 'Wybierz folder gry (ten, w którym jest NostaleData)',
 'The NostaleData folder was not found there.': 'Nie znaleziono tam folderu NostaleData.',
 '{}\n\nGame folder: {}\n\nOriginals are kept as .bak. Close the game first. Apply it?': '{}\n'
                                                                                         '\n'
                                                                                         'Folder gry: {}\n'
                                                                                         '\n'
                                                                                         'Oryginały zostają jako '
                                                                                         '.bak. Najpierw zamknij '
                                                                                         'grę. Nałożyć?',
 'Done.\n\n{}': 'Gotowe.\n\n{}',
 'Filled {} texts with the original': 'Wypełniono {} tekstów oryginałem',
 'Plugin problem - {}': 'Problem z wtyczką - {}'})
PL["Weapon (item number)"] = "Broń (numer przedmiotu)"
from . import i18n_de, i18n_fr  # noqa: E402

PL.update({'Class mask: 0 = everyone, 1 adventurer, 2 swordsman, 4 archer, 8 mage, 16 martial artist - add the numbers up.': 'Maska '
                                                                                                                   'klas: '
                                                                                                                   '0 '
                                                                                                                   '= '
                                                                                                                   'wszyscy, '
                                                                                                                   '1 '
                                                                                                                   'poszukiwacz, '
                                                                                                                   '2 '
                                                                                                                   'szermierz, '
                                                                                                                   '4 '
                                                                                                                   'łucznik, '
                                                                                                                   '8 '
                                                                                                                   'mag, '
                                                                                                                   '16 '
                                                                                                                   'mistrz '
                                                                                                                   'sztuk '
                                                                                                                   'walki '
                                                                                                                   '- '
                                                                                                                   'dodaj '
                                                                                                                   'liczby.',
 'Export sounds…': 'Wypakuj dźwięki…',
 'Folder for the sound files': 'Folder na pliki dźwiękowe',
 'HP, XP, damage and defence: type the final number you want - the tool works out the rest.': 'HP, XP, '
                                                                                              'obrażenia i '
                                                                                              'obrona: wpisz '
                                                                                              'końcową '
                                                                                              'liczbę, którą '
                                                                                              'chcesz mieć - '
                                                                                              'program sam '
                                                                                              'policzy '
                                                                                              'resztę.',
 'not found': 'nie znaleziono'})
MSG_PL.update({'  {} archives · {}': '  Archiwa: {} · {}',
 'Edit {} #{}': 'Edycja: {} #{}',
 'New {} from #{}': 'Nowy {} na podstawie #{}',
 'No sound pack (snd.pck) found next to the game data.': 'Nie znaleziono paczki dźwięków (snd.pck) obok '
                                                         'danych gry.',
 '{} files': 'Pliki: {}',
 '{} files · {}': 'Pliki: {} · {}'})

PL.update({'Layer 1': 'Warstwa 1',
 'Layer 2': 'Warstwa 2',
 'Layer 3': 'Warstwa 3',
 'Layer 4': 'Warstwa 4',
 'Layer 5': 'Warstwa 5',
 'Layer 6': 'Warstwa 6',
 'Layer 7': 'Warstwa 7',
 'Look': 'Wygląd',
 'No look with this number.': 'Nie ma wyglądu o tym numerze.',
 'The game draws a character from a base sprite and up to 7 layers (clothes, hair, hat, mask, weapon ...). Pick a look and the variant of every layer; Play runs the animation of that look.': 'Gra '
                                                                                                                                                                                               'rysuje '
                                                                                                                                                                                               'postać '
                                                                                                                                                                                               'z '
                                                                                                                                                                                               'grafiki '
                                                                                                                                                                                               'bazowej '
                                                                                                                                                                                               'i '
                                                                                                                                                                                               'maksymalnie '
                                                                                                                                                                                               '7 '
                                                                                                                                                                                               'warstw '
                                                                                                                                                                                               '(ubranie, '
                                                                                                                                                                                               'włosy, '
                                                                                                                                                                                               'czapka, '
                                                                                                                                                                                               'maska, '
                                                                                                                                                                                               'broń...). '
                                                                                                                                                                                               'Wybierz '
                                                                                                                                                                                               'wygląd '
                                                                                                                                                                                               'i '
                                                                                                                                                                                               'wariant '
                                                                                                                                                                                               'każdej '
                                                                                                                                                                                               'warstwy; '
                                                                                                                                                                                               'Odtwórz '
                                                                                                                                                                                               'puszcza '
                                                                                                                                                                                               'animację '
                                                                                                                                                                                               'tego '
                                                                                                                                                                                               'wyglądu.',
 'Whole character from layers': 'Cała postać z warstw',
 'Whole character from layers…': 'Cała postać z warstw…',
 'frames': 'klatek',
 'none': 'brak',
 'sprites': 'grafiki'})
MSG_PL.update({'The sprite index (NSpnData.NOS) and the NSppData files are needed for this.': 'Do tego potrzebny jest '
                                                                                'indeks grafik '
                                                                                '(NSpnData.NOS) i pliki '
                                                                                'NSppData.'})

PL.update({"A game update or the launcher's file check writes fresh files over the ones you changed. Here you see which files that happened to, what the update changed in them, and you can put your own changes in again.": 'Aktualizacja '
                                                                                                                                                                                                                    'gry '
                                                                                                                                                                                                                    'albo '
                                                                                                                                                                                                                    'sprawdzanie '
                                                                                                                                                                                                                    'plików '
                                                                                                                                                                                                                    'przez '
                                                                                                                                                                                                                    'launcher '
                                                                                                                                                                                                                    'nadpisuje '
                                                                                                                                                                                                                    'świeżymi '
                                                                                                                                                                                                                    'plikami '
                                                                                                                                                                                                                    'te, '
                                                                                                                                                                                                                    'które '
                                                                                                                                                                                                                    'zmieniłeś. '
                                                                                                                                                                                                                    'Tu '
                                                                                                                                                                                                                    'widzisz, '
                                                                                                                                                                                                                    'których '
                                                                                                                                                                                                                    'plików '
                                                                                                                                                                                                                    'to '
                                                                                                                                                                                                                    'dotyczy, '
                                                                                                                                                                                                                    'co '
                                                                                                                                                                                                                    'aktualizacja '
                                                                                                                                                                                                                    'w '
                                                                                                                                                                                                                    'nich '
                                                                                                                                                                                                                    'zmieniła, '
                                                                                                                                                                                                                    'i '
                                                                                                                                                                                                                    'możesz '
                                                                                                                                                                                                                    'wgrać '
                                                                                                                                                                                                                    'swoje '
                                                                                                                                                                                                                    'zmiany '
                                                                                                                                                                                                                    'jeszcze '
                                                                                                                                                                                                                    'raz.',
 'After a game update': 'Po aktualizacji gry',
 'After a game update…': 'Po aktualizacji gry…',
 'Clothes': 'Ubranie',
 'Direction': 'Kierunek',
 'Drawn from the 3D models and textures of the map, seen straight from above. Parts whose texture file is missing are shown in a flat colour.': 'Narysowane '
                                                                                                                                                'z '
                                                                                                                                                'modeli '
                                                                                                                                                '3D '
                                                                                                                                                'i '
                                                                                                                                                'tekstur '
                                                                                                                                                'mapy, '
                                                                                                                                                'widok '
                                                                                                                                                'prosto '
                                                                                                                                                'z '
                                                                                                                                                'góry. '
                                                                                                                                                'Części, '
                                                                                                                                                'do '
                                                                                                                                                'których '
                                                                                                                                                'brakuje '
                                                                                                                                                'pliku '
                                                                                                                                                'z '
                                                                                                                                                'teksturą, '
                                                                                                                                                'mają '
                                                                                                                                                'jednolity '
                                                                                                                                                'kolor.',
 'Extra layer': 'Dodatkowa warstwa',
 'Extra layer 2': 'Dodatkowa warstwa 2',
 'Hair': 'Włosy',
 'Hat': 'Czapka',
 'Launcher': 'Launcher',
 'Load the maps and open a map first.': 'Najpierw wczytaj mapy i otwórz jedną.',
 'Map picture': 'Obraz mapy',
 'Mask, glasses': 'Maska, okulary',
 'Model': 'Model',
 'Monsters and NPCs': 'Potwory i NPC',
 'Nothing was replaced: the files you saved are still the way you saved them.': 'Nic nie zostało '
                                                                                'podmienione: zapisane pliki '
                                                                                'są takie, jak je zapisałeś.',
 'Pick a file first.': 'Najpierw wybierz plik.',
 'Picture of the map from above': 'Obraz mapy z góry',
 'Picture of the map from above…': 'Obraz mapy z góry…',
 'Players': 'Gracze',
 'Pose': 'Poza',
 'Put my changes in again': 'Wgraj moje zmiany ponownie',
 'Remove old backups, start from the new files': 'Usuń stare kopie, zacznij od nowych plików',
 'Replace in the Gallery…': 'Podmień w Galerii…',
 'Save GIF…': 'Zapisz GIF…',
 'Save all frames…': 'Zapisz wszystkie klatki…',
 'Sound': 'Dźwięk',
 'Take the files as they are now as the new starting point?\n\nThe old .bak files of the replaced files are deleted (they are from the previous game version) and the list is emptied. Your changes that are not put in again stay in the History.': 'Przyjąć '
                                                                                                                                                                                                                                                     'pliki '
                                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                                     'obecnym '
                                                                                                                                                                                                                                                     'stanie '
                                                                                                                                                                                                                                                     'jako '
                                                                                                                                                                                                                                                     'nowy '
                                                                                                                                                                                                                                                     'punkt '
                                                                                                                                                                                                                                                     'wyjścia?\n'
                                                                                                                                                                                                                                                     '\n'
                                                                                                                                                                                                                                                     'Stare '
                                                                                                                                                                                                                                                     'pliki '
                                                                                                                                                                                                                                                     '.bak '
                                                                                                                                                                                                                                                     'podmienionych '
                                                                                                                                                                                                                                                     'plików '
                                                                                                                                                                                                                                                     'zostaną '
                                                                                                                                                                                                                                                     'usunięte '
                                                                                                                                                                                                                                                     '(są '
                                                                                                                                                                                                                                                     'z '
                                                                                                                                                                                                                                                     'poprzedniej '
                                                                                                                                                                                                                                                     'wersji '
                                                                                                                                                                                                                                                     'gry), '
                                                                                                                                                                                                                                                     'a '
                                                                                                                                                                                                                                                     'lista '
                                                                                                                                                                                                                                                     'się '
                                                                                                                                                                                                                                                     'wyczyści. '
                                                                                                                                                                                                                                                     'Twoje '
                                                                                                                                                                                                                                                     'zmiany, '
                                                                                                                                                                                                                                                     'których '
                                                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                                                     'wgrasz '
                                                                                                                                                                                                                                                     'ponownie, '
                                                                                                                                                                                                                                                     'zostają '
                                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                                     'Historii.',
 'Weapon': 'Broń',
 'Your sound file': 'Twój plik dźwiękowy',
 'game update': 'aktualizacja gry',
 'pictures or maps: look at them in the Gallery or the map editor': 'grafiki albo mapy: obejrzyj je w '
                                                                    'Galerii lub edytorze map',
 'replaced': 'podmieniony',
 'your change - can go back in': 'Twoja zmiana - można wgrać ponownie',
 'your change - the update changed this too': 'Twoja zmiana - aktualizacja też to zmieniła'})
MSG_PL.update({'Drawing map {} from above - this takes a while…': 'Rysuję mapę {} z góry - to chwilę potrwa…',
 'Map {}: {} × {} px': 'Mapa {}: {} × {} px',
 'Put {} of your changes in again ({} left out: the update changed them too) - press Save to write the files': 'Wgrano '
                                                                                                               'ponownie '
                                                                                                               '{} '
                                                                                                               'Twoich '
                                                                                                               'zmian '
                                                                                                               '(pominięto '
                                                                                                               '{}: '
                                                                                                               'aktualizacja '
                                                                                                               'też '
                                                                                                               'je '
                                                                                                               'zmieniła) '
                                                                                                               '- '
                                                                                                               'naciśnij '
                                                                                                               'Zapisz, '
                                                                                                               'żeby '
                                                                                                               'zapisać '
                                                                                                               'pliki',
 'Removed {} old backup files; the current files are the starting point now.': 'Usunięto stare kopie: {}; '
                                                                               'obecne pliki są teraz '
                                                                               'punktem wyjścia.',
 'Replaced files: {}': 'Podmienione pliki: {}',
 'Replaced the sound with {} (the original is kept as .bak)': 'Podmieniono dźwięk na {} (oryginał został '
                                                              'jako .bak)',
 'The game was updated after this backup ({} game files are different now).\n\nPutting it back would mix two game versions and the game may not start. Use Tools - After a game update instead.\n\nPut it back anyway?': 'Gra '
                                                                                                                                                                                                                         'została '
                                                                                                                                                                                                                         'zaktualizowana '
                                                                                                                                                                                                                         'po '
                                                                                                                                                                                                                         'zrobieniu '
                                                                                                                                                                                                                         'tej '
                                                                                                                                                                                                                         'kopii '
                                                                                                                                                                                                                         '(różni '
                                                                                                                                                                                                                         'się '
                                                                                                                                                                                                                         'teraz '
                                                                                                                                                                                                                         '{} '
                                                                                                                                                                                                                         'plików '
                                                                                                                                                                                                                         'gry).\n'
                                                                                                                                                                                                                         '\n'
                                                                                                                                                                                                                         'Przywrócenie '
                                                                                                                                                                                                                         'jej '
                                                                                                                                                                                                                         'pomieszałoby '
                                                                                                                                                                                                                         'dwie '
                                                                                                                                                                                                                         'wersje '
                                                                                                                                                                                                                         'gry '
                                                                                                                                                                                                                         'i '
                                                                                                                                                                                                                         'gra '
                                                                                                                                                                                                                         'mogłaby '
                                                                                                                                                                                                                         'się '
                                                                                                                                                                                                                         'nie '
                                                                                                                                                                                                                         'uruchomić. '
                                                                                                                                                                                                                         'Użyj '
                                                                                                                                                                                                                         'zamiast '
                                                                                                                                                                                                                         'tego '
                                                                                                                                                                                                                         'Narzędzia '
                                                                                                                                                                                                                         '- '
                                                                                                                                                                                                                         'Po '
                                                                                                                                                                                                                         'aktualizacji '
                                                                                                                                                                                                                         'gry.\n'
                                                                                                                                                                                                                         '\n'
                                                                                                                                                                                                                         'Przywrócić '
                                                                                                                                                                                                                         'mimo '
                                                                                                                                                                                                                         'to?',
 'The sprite index (NSmnData.NOS) and the NSmpData files are needed for this.': 'Do tego potrzebny jest '
                                                                                'indeks grafik '
                                                                                '(NSmnData.NOS) i pliki '
                                                                                'NSmpData.',
 'There is nothing to put in again.': 'Nie ma nic do ponownego wgrania.',
 'This client has the Gameforge launcher files ({}).\n\nIf you start the game through that launcher, it checks the files at start and puts the originals back - your changes would be gone. Changes stay when the client is started without that check (for example a private server client).\n\nThe tool notices when that happens and can put your changes in again (Tools - After a game update).\n\nSave now?': 'Ten '
                                                                                                                                                                                                                                                                                                                                                                                                                    'klient '
                                                                                                                                                                                                                                                                                                                                                                                                                    'ma '
                                                                                                                                                                                                                                                                                                                                                                                                                    'pliki '
                                                                                                                                                                                                                                                                                                                                                                                                                    'launchera '
                                                                                                                                                                                                                                                                                                                                                                                                                    'Gameforge '
                                                                                                                                                                                                                                                                                                                                                                                                                    '({}).\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    '\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    'Jeśli '
                                                                                                                                                                                                                                                                                                                                                                                                                    'uruchamiasz '
                                                                                                                                                                                                                                                                                                                                                                                                                    'grę '
                                                                                                                                                                                                                                                                                                                                                                                                                    'przez '
                                                                                                                                                                                                                                                                                                                                                                                                                    'ten '
                                                                                                                                                                                                                                                                                                                                                                                                                    'launcher, '
                                                                                                                                                                                                                                                                                                                                                                                                                    'sprawdza '
                                                                                                                                                                                                                                                                                                                                                                                                                    'on '
                                                                                                                                                                                                                                                                                                                                                                                                                    'pliki '
                                                                                                                                                                                                                                                                                                                                                                                                                    'przy '
                                                                                                                                                                                                                                                                                                                                                                                                                    'starcie '
                                                                                                                                                                                                                                                                                                                                                                                                                    'i '
                                                                                                                                                                                                                                                                                                                                                                                                                    'przywraca '
                                                                                                                                                                                                                                                                                                                                                                                                                    'oryginały '
                                                                                                                                                                                                                                                                                                                                                                                                                    '- '
                                                                                                                                                                                                                                                                                                                                                                                                                    'Twoje '
                                                                                                                                                                                                                                                                                                                                                                                                                    'zmiany '
                                                                                                                                                                                                                                                                                                                                                                                                                    'znikną. '
                                                                                                                                                                                                                                                                                                                                                                                                                    'Zmiany '
                                                                                                                                                                                                                                                                                                                                                                                                                    'zostają, '
                                                                                                                                                                                                                                                                                                                                                                                                                    'gdy '
                                                                                                                                                                                                                                                                                                                                                                                                                    'klient '
                                                                                                                                                                                                                                                                                                                                                                                                                    'startuje '
                                                                                                                                                                                                                                                                                                                                                                                                                    'bez '
                                                                                                                                                                                                                                                                                                                                                                                                                    'tego '
                                                                                                                                                                                                                                                                                                                                                                                                                    'sprawdzania '
                                                                                                                                                                                                                                                                                                                                                                                                                    '(np. '
                                                                                                                                                                                                                                                                                                                                                                                                                    'klient '
                                                                                                                                                                                                                                                                                                                                                                                                                    'prywatnego '
                                                                                                                                                                                                                                                                                                                                                                                                                    'serwera).\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    '\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    'Program '
                                                                                                                                                                                                                                                                                                                                                                                                                    'zauważy '
                                                                                                                                                                                                                                                                                                                                                                                                                    'taką '
                                                                                                                                                                                                                                                                                                                                                                                                                    'podmianę '
                                                                                                                                                                                                                                                                                                                                                                                                                    'i '
                                                                                                                                                                                                                                                                                                                                                                                                                    'pozwoli '
                                                                                                                                                                                                                                                                                                                                                                                                                    'wgrać '
                                                                                                                                                                                                                                                                                                                                                                                                                    'zmiany '
                                                                                                                                                                                                                                                                                                                                                                                                                    'ponownie '
                                                                                                                                                                                                                                                                                                                                                                                                                    '(Narzędzia '
                                                                                                                                                                                                                                                                                                                                                                                                                    '- '
                                                                                                                                                                                                                                                                                                                                                                                                                    'Po '
                                                                                                                                                                                                                                                                                                                                                                                                                    'aktualizacji '
                                                                                                                                                                                                                                                                                                                                                                                                                    'gry).\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    '\n'
                                                                                                                                                                                                                                                                                                                                                                                                                    'Zapisać '
                                                                                                                                                                                                                                                                                                                                                                                                                    'teraz?',
 'This sound needs a .{} file.': 'Ten dźwięk wymaga pliku .{}.',
 'This sprite is not in the game files.': 'Tej grafiki nie ma w plikach gry.',
 'the update added {} and changed {} records or texts': 'aktualizacja dodała {} i zmieniła {} rekordów lub '
                                                        'tekstów',
 'your changes missing now: {} ({} can go back in)': 'brakujące Twoje zmiany: {} ({} można wgrać ponownie)',
 '{} files you changed were replaced by a game update or the launcher - see Tools, After a game update.': 'Pliki, '
                                                                                                          'które '
                                                                                                          'zmieniłeś '
                                                                                                          '({}), '
                                                                                                          'zostały '
                                                                                                          'podmienione '
                                                                                                          'przez '
                                                                                                          'aktualizację '
                                                                                                          'gry '
                                                                                                          'albo '
                                                                                                          'launcher '
                                                                                                          '- '
                                                                                                          'zobacz '
                                                                                                          'Narzędzia, '
                                                                                                          'Po '
                                                                                                          'aktualizacji '
                                                                                                          'gry.'})

PL.update({'3D model': 'Model 3D',
 '3D models': 'Modele 3D',
 '3D models…': 'Modele 3D…',
 '3D view…': 'Podgląd 3D…',
 'Click the object to scatter first.': 'Najpierw kliknij obiekt do rozsiania.',
 'Compare map': 'Porównanie mapy',
 'Compare with another version…': 'Porównaj z inną wersją…',
 'Ctrl + click: several objects.\nShift + drag: measure.': 'Ctrl + klik: kilka obiektów.\n'
                                                           'Shift + przeciągnij: pomiar.',
 'Drag with the mouse to turn the model. When you let go it is drawn with its textures.': 'Przeciągnij '
                                                                                          'myszką, żeby '
                                                                                          'obrócić model. Po '
                                                                                          'puszczeniu rysuje '
                                                                                          'się z teksturami.',
 'Every 3D model of the maps. Filter by number or by shape; click a picture to turn the model, export it or put it on the open map.': 'Wszystkie '
                                                                                                                                      'modele '
                                                                                                                                      '3D '
                                                                                                                                      'map. '
                                                                                                                                      'Filtruj '
                                                                                                                                      'po '
                                                                                                                                      'numerze '
                                                                                                                                      'albo '
                                                                                                                                      'kształcie; '
                                                                                                                                      'kliknij '
                                                                                                                                      'obrazek, '
                                                                                                                                      'żeby '
                                                                                                                                      'obrócić '
                                                                                                                                      'model, '
                                                                                                                                      'wyeksportować '
                                                                                                                                      'go '
                                                                                                                                      'albo '
                                                                                                                                      'wstawić '
                                                                                                                                      'na '
                                                                                                                                      'otwartą '
                                                                                                                                      'mapę.',
 'Every 3D model this map uses and how often. Select picks all objects of a model; Swap shows another model in their place.': 'Każdy '
                                                                                                                              'model '
                                                                                                                              '3D '
                                                                                                                              'użyty '
                                                                                                                              'na '
                                                                                                                              'tej '
                                                                                                                              'mapie '
                                                                                                                              'i '
                                                                                                                              'ile '
                                                                                                                              'razy. '
                                                                                                                              'Zaznacz '
                                                                                                                              'wybiera '
                                                                                                                              'wszystkie '
                                                                                                                              'obiekty '
                                                                                                                              'z '
                                                                                                                              'modelem; '
                                                                                                                              'Zamień '
                                                                                                                              'pokazuje '
                                                                                                                              'w '
                                                                                                                              'ich '
                                                                                                                              'miejscu '
                                                                                                                              'inny '
                                                                                                                              'model.',
 'Export OBJ…': 'Eksport OBJ…',
 'Export map': 'Eksport mapy',
 'Export the map as 3D file (OBJ)…': 'Eksportuj mapę jako plik 3D (OBJ)…',
 'Folder for the map pictures': 'Folder na obrazy map',
 'How many copies?': 'Ile kopii?',
 'Map atlas': 'Atlas map',
 'NStuData.NOS of the other version (or its .bak)': 'NStuData.NOS innej wersji (albo jej .bak)',
 'Number of the model to show instead:': 'Numer modelu, który ma być pokazany zamiast:',
 'Objects of the map': 'Obiekty mapy',
 'Objects of the map…': 'Obiekty mapy…',
 'On which maps?': 'Na których mapach?',
 'Only models of the open map': 'Tylko modele otwartej mapy',
 'Picture of the map under objects': 'Obraz mapy pod obiektami',
 'Pictures of all maps (atlas)…': 'Obrazy wszystkich map (atlas)…',
 'Portals, monsters and NPCs of the server': 'Portale, potwory i NPC serwera',
 'Press Load maps first.': 'Najpierw naciśnij Wczytaj mapy.',
 'Press Load maps on the Maps page first.': 'Najpierw naciśnij Wczytaj mapy na stronie Mapy.',
 'Put on the open map': 'Wstaw na otwartą mapę',
 'Replace texture in the Gallery…': 'Podmień teksturę w Galerii…',
 'Scatter': 'Rozsiewanie',
 'Scatter copies of the object…': 'Rozsiej kopie obiektu…',
 'Select these objects': 'Zaznacz te obiekty',
 'Show': 'Pokaż',
 'Snap moved objects to cells': 'Przyciągaj przesuwane obiekty do pól',
 'Swap model': 'Zamiana modelu',
 'Swap model…': 'Zamień model…',
 'Turn and export…': 'Obróć i eksportuj…',
 'Within how many cells around the object?': 'W promieniu ilu pól od obiektu?',
 'all': 'wszystkie',
 'flat': 'płaskie',
 'large': 'duże',
 'model': 'model',
 'no map uses this model': 'żadna mapa nie używa tego modelu',
 'objects': 'obiekty',
 'small': 'małe',
 'tall': 'wysokie',
 'textures': 'tekstury'})
MSG_PL.update({'Compared with the other file: {} objects only here, {} only there, {} the same - marked on the map.': 'Porównano '
                                                                                                        'z '
                                                                                                        'drugim '
                                                                                                        'plikiem: '
                                                                                                        '{} '
                                                                                                        'obiektów '
                                                                                                        'tylko '
                                                                                                        'tutaj, '
                                                                                                        '{} '
                                                                                                        'tylko '
                                                                                                        'tam, '
                                                                                                        '{} '
                                                                                                        'takich '
                                                                                                        'samych '
                                                                                                        '- '
                                                                                                        'zaznaczone '
                                                                                                        'na '
                                                                                                        'mapie.',
 'Copied {} objects - open any map and press Paste.': 'Skopiowano obiekty: {} - otwórz dowolną mapę i '
                                                      'naciśnij Wklej.',
 'Distance: {} cells ({} world units)': 'Odległość: {} pól ({} jednostek świata)',
 'Drawing {} maps - this takes long; the pictures appear in the folder one by one…': 'Rysuję mapy ({}) - to '
                                                                                     'długo trwa; obrazy '
                                                                                     'pojawiają się w '
                                                                                     'folderze po kolei…',
 'Map atlas: {} of {} pictures in {}': 'Atlas map: {} z {} obrazów w {}',
 'Map {} is not in that file.': 'Mapy {} nie ma w tym pliku.',
 'Model {} is not in the game files or cannot be read.': 'Modelu {} nie ma w plikach gry albo nie da się go '
                                                         'odczytać.',
 'Model {} is on {} maps:': 'Model {} jest na mapach ({}):',
 'Model {} picked.': 'Wybrano model {}.',
 'Model {} put in the middle of the view - drag it into place.': 'Model {} wstawiony na środku widoku - '
                                                                 'przeciągnij go na miejsce.',
 'Model {} swapped for {} ({} objects) - press Save to write the file.': 'Model {} zamieniony na {} '
                                                                         '(obiektów: {}) - naciśnij Zapisz, '
                                                                         'żeby zapisać plik.',
 'Placed {} copies - they are selected, so you can drag or delete them together.': 'Wstawiono kopie: {} - są '
                                                                                   'zaznaczone, więc możesz '
                                                                                   'je razem przesunąć albo '
                                                                                   'usunąć.',
 'Saved {}: {} triangles, {} textures': 'Zapisano {}: trójkątów {}, tekstur {}',
 'The model archives (NStgData) are not in the game folder.': 'W folderze gry nie ma archiwów modeli '
                                                              '(NStgData).',
 'The texture file of this model is not in the game folder.': 'Pliku z teksturą tego modelu nie ma w '
                                                              'folderze gry.',
 'This map has no plain object to use as a pattern.': 'Ta mapa nie ma zwykłego obiektu, który mógłby '
                                                      'posłużyć za wzór.',
 'Writing map {} as OBJ - this takes a while…': 'Zapisuję mapę {} jako OBJ - to chwilę potrwa…',
 '{} cells': '{} pól',
 '{} models': 'modeli: {}',
 '{} objects selected - drag one to move them all.': 'Zaznaczone obiekty: {} - przeciągnij jeden, żeby '
                                                     'przesunąć wszystkie.',
 '{} triangles': 'trójkątów: {}'})

PL.update({'All poses and directions in one picture…': 'Wszystkie pozy i kierunki na jednym obrazie…',
 'Animation': 'Animacja',
 'Apply the order': 'Zastosuj kolejność',
 'Change the colour…': 'Zmień kolor…',
 'Click a picture first.': 'Najpierw kliknij obrazek.',
 'Colour': 'Kolor',
 'Colour, own frames ▾': 'Kolor, własne klatki ▾',
 'Export every look as GIF…': 'Eksportuj wszystkie wyglądy jako GIF…',
 'Folder for the pictures': 'Folder na obrazy',
 'Frame order': 'Kolejność klatek',
 'Frames': 'Klatki',
 'Frames from my PNG files…': 'Klatki z moich plików PNG…',
 'How it looks in the game…': 'Jak to wygląda w grze…',
 'Look (skin number)': 'Wygląd (numer skina)',
 'Loops': 'Zapętlona',
 'Name the model…': 'Nazwij model…',
 'Name the pose…': 'Nazwij pozę…',
 'Open a sprite archive (NSmpData, NSppData) and click a sprite first.': 'Najpierw otwórz archiwum grafik '
                                                                         '(NSmpData, NSppData) i kliknij '
                                                                         'grafikę.',
 'PNG files of the frames, in order': 'Pliki PNG klatek, po kolei',
 'Pick a monster or an item that can be worn.': 'Wybierz potwora albo przedmiot, który można założyć.',
 'Save twice as large, smoothed': 'Zapisuj 2× większe, wygładzone',
 'Second weapon': 'Druga broń',
 'The picture of this monster is not in the game files.': 'Grafiki tego potwora nie ma w plikach gry.',
 'This item does not change how a character looks.': 'Ten przedmiot nie zmienia wyglądu postaci.',
 'This look has no animation of its own.': 'Ten wygląd nie ma własnej animacji.',
 'Turn the colours by how many degrees? (0-360; 120 turns red into green, 240 into blue)': 'O ile stopni '
                                                                                           'obrócić kolory? '
                                                                                           '(0-360; 120 '
                                                                                           'zmienia czerwony '
                                                                                           'w zielony, 240 w '
                                                                                           'niebieski)',
 'class': 'klasa',
 'morph': 'przemiana',
 'pose': 'poza',
 'sitting': 'siedzi',
 'standing': 'stoi'})
MSG_PL.update({'Colour of #{} changed - press Save to write the file.': 'Zmieniono kolor #{} - naciśnij Zapisz, żeby '
                                                          'zapisać plik.',
 'Frame order of animation {} changed - press Save to write the file.': 'Zmieniono kolejność klatek animacji '
                                                                        '{} - naciśnij Zapisz, żeby zapisać '
                                                                        'plik.',
 'Looks: {} of {} files in {}': 'Wyglądy: {} z {} plików w {}',
 'Sprite #{} now has {} frames (it had {}) - check the frame order in Tools, Whole character, then press Save.': 'Grafika '
                                                                                                                 '#{} '
                                                                                                                 'ma '
                                                                                                                 'teraz '
                                                                                                                 '{} '
                                                                                                                 'klatek '
                                                                                                                 '(miała '
                                                                                                                 '{}) '
                                                                                                                 '- '
                                                                                                                 'sprawdź '
                                                                                                                 'kolejność '
                                                                                                                 'klatek '
                                                                                                                 'w '
                                                                                                                 'Narzędzia, '
                                                                                                                 'Cała '
                                                                                                                 'postać, '
                                                                                                                 'potem '
                                                                                                                 'naciśnij '
                                                                                                                 'Zapisz.',
 'The picture of this item is not in the game files.': 'Grafiki tego przedmiotu nie ma w plikach gry.',
 'Type frame numbers that exist, separated by spaces - this look has frames 0 to {}.': 'Wpisz istniejące '
                                                                                       'numery klatek '
                                                                                       'oddzielone spacjami '
                                                                                       '- ten wygląd ma '
                                                                                       'klatki od 0 do {}.',
 'Writing {} looks - this takes long; the files appear in the folder one by one…': 'Zapisuję wyglądy ({}) - '
                                                                                   'to długo trwa; pliki '
                                                                                   'pojawiają się w folderze '
                                                                                   'po kolei…',
 'Your name for {} {} (empty = none):': 'Twoja nazwa dla: {} {} (puste = brak):'})

PL.update({'Cut': 'Przycinanie',
 'Cut my file…': 'Przytnij mój plik…',
 'End at second:': 'Koniec w sekundzie:',
 'Note': 'Notatka',
 'Note…': 'Notatka…',
 'Only favourites': 'Tylko ulubione',
 'Play all': 'Odtwarzaj po kolei',
 'Same loudness as the original': 'Głośność jak w oryginale',
 'Stop the run': 'Zatrzymaj odsłuch',
 'What is this sound? (your own note)': 'Co to za dźwięk? (Twoja notatka)'})
MSG_PL.update({'The file is {} s long. Start at second:': 'Plik trwa {} s. Początek w sekundzie:'})

PL.update({'1. Choose what you want to make.   2. Find something similar that is already in the game - the new one starts as its copy.   3. Press Next: give it a number and a name, then change what should be different.': '1. '
                                                                                                                                                                                                                   'Wybierz, '
                                                                                                                                                                                                                   'co '
                                                                                                                                                                                                                   'chcesz '
                                                                                                                                                                                                                   'zrobić.   '
                                                                                                                                                                                                                   '2. '
                                                                                                                                                                                                                   'Znajdź '
                                                                                                                                                                                                                   'coś '
                                                                                                                                                                                                                   'podobnego, '
                                                                                                                                                                                                                   'co '
                                                                                                                                                                                                                   'już '
                                                                                                                                                                                                                   'jest '
                                                                                                                                                                                                                   'w '
                                                                                                                                                                                                                   'grze '
                                                                                                                                                                                                                   '- '
                                                                                                                                                                                                                   'nowy '
                                                                                                                                                                                                                   'rekord '
                                                                                                                                                                                                                   'zaczyna '
                                                                                                                                                                                                                   'jako '
                                                                                                                                                                                                                   'jego '
                                                                                                                                                                                                                   'kopia.   '
                                                                                                                                                                                                                   '3. '
                                                                                                                                                                                                                   'Naciśnij '
                                                                                                                                                                                                                   'Dalej: '
                                                                                                                                                                                                                   'nadaj '
                                                                                                                                                                                                                   'numer '
                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                   'nazwę, '
                                                                                                                                                                                                                   'potem '
                                                                                                                                                                                                                   'zmień '
                                                                                                                                                                                                                   'to, '
                                                                                                                                                                                                                   'co '
                                                                                                                                                                                                                   'ma '
                                                                                                                                                                                                                   'być '
                                                                                                                                                                                                                   'inne.',
 'Also list names longer than how many letters? (0 = do not check the length)': 'Wypisać też nazwy dłuższe '
                                                                                'niż ile liter? (0 = nie '
                                                                                'sprawdzaj długości)',
 'Changes every monster at once. 100 leaves a value as it is, 200 doubles it, 50 halves it. A drop chance never goes above 100 %. Private servers often multiply XP and drops on the server instead - then leave this alone.': 'Zmienia '
                                                                                                                                                                                                                               'wszystkie '
                                                                                                                                                                                                                               'potwory '
                                                                                                                                                                                                                               'naraz. '
                                                                                                                                                                                                                               '100 '
                                                                                                                                                                                                                               'zostawia '
                                                                                                                                                                                                                               'wartość '
                                                                                                                                                                                                                               'bez '
                                                                                                                                                                                                                               'zmian, '
                                                                                                                                                                                                                               '200 '
                                                                                                                                                                                                                               'podwaja, '
                                                                                                                                                                                                                               '50 '
                                                                                                                                                                                                                               'zmniejsza '
                                                                                                                                                                                                                               'o '
                                                                                                                                                                                                                               'połowę. '
                                                                                                                                                                                                                               'Szansa '
                                                                                                                                                                                                                               'na '
                                                                                                                                                                                                                               'drop '
                                                                                                                                                                                                                               'nigdy '
                                                                                                                                                                                                                               'nie '
                                                                                                                                                                                                                               'przekroczy '
                                                                                                                                                                                                                               '100 '
                                                                                                                                                                                                                               '%. '
                                                                                                                                                                                                                               'Prywatne '
                                                                                                                                                                                                                               'serwery '
                                                                                                                                                                                                                               'często '
                                                                                                                                                                                                                               'mnożą '
                                                                                                                                                                                                                               'XP '
                                                                                                                                                                                                                               'i '
                                                                                                                                                                                                                               'drop '
                                                                                                                                                                                                                               'po '
                                                                                                                                                                                                                               'stronie '
                                                                                                                                                                                                                               'serwera '
                                                                                                                                                                                                                               '- '
                                                                                                                                                                                                                               'wtedy '
                                                                                                                                                                                                                               'tego '
                                                                                                                                                                                                                               'nie '
                                                                                                                                                                                                                               'ruszaj.',
 'Check the texts': 'Sprawdzanie tekstów',
 'Check the texts…': 'Sprawdź teksty…',
 'Compare': 'Porównanie',
 'Compare two records': 'Porównanie dwóch rekordów',
 'Compare two records…': 'Porównaj dwa rekordy…',
 'Count first': 'Najpierw policz',
 'Drop chance in %': 'Szansa na drop w %',
 'Filter by fields': 'Filtr po polach',
 'Filter by fields…': 'Filtr po polach…',
 'Find': 'Szukaj',
 'Job XP in %': 'XP profesji w %',
 'Match upper and lower case': 'Rozróżniaj wielkie i małe litery',
 'Name for this filter:': 'Nazwa tego filtra:',
 'New': 'Nowy',
 'New item, monster or quest': 'Nowy przedmiot, potwór lub quest',
 'New item, monster or quest (guided)…': 'Nowy przedmiot, potwór lub quest (krok po kroku)…',
 'One of the two numbers does not exist.': 'Jeden z dwóch numerów nie istnieje.',
 'Pick the record the new one should start from.': 'Wybierz rekord, od którego ma zacząć nowy.',
 'Put them in again': 'Wgraj je ponownie',
 'Rates of the whole game': 'Mnożniki całej gry',
 'Rates of the whole game…': 'Mnożniki całej gry…',
 'Replace': 'Zamień',
 'Replace with': 'Zamień na',
 'Replaces a word or phrase in every text of every language file of the client - for example the name of your server. Count first shows how many texts it would touch.': 'Zamienia '
                                                                                                                                                                         'słowo '
                                                                                                                                                                         'lub '
                                                                                                                                                                         'frazę '
                                                                                                                                                                         'w '
                                                                                                                                                                         'każdym '
                                                                                                                                                                         'tekście '
                                                                                                                                                                         'każdego '
                                                                                                                                                                         'pliku '
                                                                                                                                                                         'językowego '
                                                                                                                                                                         'klienta '
                                                                                                                                                                         '- '
                                                                                                                                                                         'na '
                                                                                                                                                                         'przykład '
                                                                                                                                                                         'nazwę '
                                                                                                                                                                         'Twojego '
                                                                                                                                                                         'serwera. '
                                                                                                                                                                         '„Najpierw '
                                                                                                                                                                         'policz” '
                                                                                                                                                                         'pokazuje, '
                                                                                                                                                                         'ilu '
                                                                                                                                                                         'tekstów '
                                                                                                                                                                         'to '
                                                                                                                                                                         'dotyczy.',
 'Report of the update…': 'Raport z aktualizacji…',
 'Save this filter…': 'Zapisz ten filtr…',
 'Search and replace in all languages': 'Znajdź i zamień we wszystkich językach',
 'Search and replace in all languages…': 'Znajdź i zamień we wszystkich językach…',
 'Show in the database': 'Pokaż w bazie',
 'Slips a player would see: double spaces, spaces at the ends, a missing space after a comma, brackets that are not closed, texts that are too long. Spelling is not checked - the tool has no dictionary.': 'Wpadki, '
                                                                                                                                                                                                             'które '
                                                                                                                                                                                                             'zobaczy '
                                                                                                                                                                                                             'gracz: '
                                                                                                                                                                                                             'podwójne '
                                                                                                                                                                                                             'spacje, '
                                                                                                                                                                                                             'spacje '
                                                                                                                                                                                                             'na '
                                                                                                                                                                                                             'końcach, '
                                                                                                                                                                                                             'brak '
                                                                                                                                                                                                             'spacji '
                                                                                                                                                                                                             'po '
                                                                                                                                                                                                             'przecinku, '
                                                                                                                                                                                                             'niezamknięte '
                                                                                                                                                                                                             'nawiasy, '
                                                                                                                                                                                                             'za '
                                                                                                                                                                                                             'długie '
                                                                                                                                                                                                             'teksty. '
                                                                                                                                                                                                             'Pisowni '
                                                                                                                                                                                                             'program '
                                                                                                                                                                                                             'nie '
                                                                                                                                                                                                             'sprawdza '
                                                                                                                                                                                                             '- '
                                                                                                                                                                                                             'nie '
                                                                                                                                                                                                             'ma '
                                                                                                                                                                                                             'słownika.',
 'There is no old copy to compare with - a report needs the .bak file of a file the update replaced.': 'Nie '
                                                                                                       'ma '
                                                                                                       'starej '
                                                                                                       'kopii '
                                                                                                       'do '
                                                                                                       'porównania '
                                                                                                       '- '
                                                                                                       'raport '
                                                                                                       'potrzebuje '
                                                                                                       'pliku '
                                                                                                       '.bak '
                                                                                                       'pliku, '
                                                                                                       'który '
                                                                                                       'podmieniła '
                                                                                                       'aktualizacja.',
 'Type at least two letters to look for.': 'Wpisz co najmniej dwie litery do wyszukania.',
 'Type numbers, for example 150.': 'Wpisz liczby, na przykład 150.',
 'Value of the drops': 'Wartość dropu',
 'Value of the drops…': 'Wartość dropu…',
 'What one kill is worth on average: chance × amount × shop price of every drop. Gold that monsters drop directly comes from the server and is not counted.': 'Ile '
                                                                                                                                                              'średnio '
                                                                                                                                                              'wart '
                                                                                                                                                              'jest '
                                                                                                                                                              'jeden '
                                                                                                                                                              'zabity '
                                                                                                                                                              'potwór: '
                                                                                                                                                              'szansa '
                                                                                                                                                              '× '
                                                                                                                                                              'ilość '
                                                                                                                                                              '× '
                                                                                                                                                              'cena '
                                                                                                                                                              'sklepowa '
                                                                                                                                                              'każdego '
                                                                                                                                                              'dropu. '
                                                                                                                                                              'Złoto, '
                                                                                                                                                              'które '
                                                                                                                                                              'potwory '
                                                                                                                                                              'zostawiają '
                                                                                                                                                              'bezpośrednio, '
                                                                                                                                                              'pochodzi '
                                                                                                                                                              'z '
                                                                                                                                                              'serwera '
                                                                                                                                                              'i '
                                                                                                                                                              'nie '
                                                                                                                                                              'jest '
                                                                                                                                                              'liczone.',
 'Whole save: off': 'Cały zapis: wyłącz',
 'Whole save: on': 'Cały zapis: włącz',
 'Write conditions separated by commas, for example:  level>=50, damage_max>500, name~sword   ( ~ means "contains" ). The field names are listed on the right.': 'Wpisz '
                                                                                                                                                                 'warunki '
                                                                                                                                                                 'oddzielone '
                                                                                                                                                                 'przecinkami, '
                                                                                                                                                                 'na '
                                                                                                                                                                 'przykład:  '
                                                                                                                                                                 'level>=50, '
                                                                                                                                                                 'damage_max>500, '
                                                                                                                                                                 'name~sword   '
                                                                                                                                                                 '( '
                                                                                                                                                                 '~ '
                                                                                                                                                                 'znaczy '
                                                                                                                                                                 '„zawiera" '
                                                                                                                                                                 '). '
                                                                                                                                                                 'Nazwy '
                                                                                                                                                                 'pól '
                                                                                                                                                                 'są '
                                                                                                                                                                 'wypisane '
                                                                                                                                                                 'po '
                                                                                                                                                                 'prawej.',
 'XP in %': 'XP w %',
 'Your note for this record (only you see it; empty = none):': 'Twoja notatka do tego rekordu (widzisz ją '
                                                               'tylko Ty; puste = brak):',
 'a [ ] bracket is not closed': 'niezamknięty nawias [ ]',
 'a single % sign': 'pojedynczy znak %',
 'field': 'pole',
 'gold per kill': 'złoto za zabicie',
 'no space after a comma or mark': 'brak spacji po przecinku lub znaku',
 'space at the start or the end': 'spacja na początku lub końcu',
 'two spaces in a row': 'dwie spacje pod rząd',
 'values': 'wartości'})
MSG_PL.update({'A game update or the launcher replaced files you had changed.\n\n{} of your changes can be put in again safely. Do that now?\n\n(You still have to press Save; Tools - After a game update shows the details.)': 'Aktualizacja '
                                                                                                                                                                                                                   'gry '
                                                                                                                                                                                                                   'albo '
                                                                                                                                                                                                                   'launcher '
                                                                                                                                                                                                                   'podmieniły '
                                                                                                                                                                                                                   'pliki, '
                                                                                                                                                                                                                   'które '
                                                                                                                                                                                                                   'zmieniłeś.\n'
                                                                                                                                                                                                                   '\n'
                                                                                                                                                                                                                   '{} '
                                                                                                                                                                                                                   'Twoich '
                                                                                                                                                                                                                   'zmian '
                                                                                                                                                                                                                   'da '
                                                                                                                                                                                                                   'się '
                                                                                                                                                                                                                   'bezpiecznie '
                                                                                                                                                                                                                   'wgrać '
                                                                                                                                                                                                                   'ponownie. '
                                                                                                                                                                                                                   'Zrobić '
                                                                                                                                                                                                                   'to '
                                                                                                                                                                                                                   'teraz?\n'
                                                                                                                                                                                                                   '\n'
                                                                                                                                                                                                                   '(Potem '
                                                                                                                                                                                                                   'trzeba '
                                                                                                                                                                                                                   'jeszcze '
                                                                                                                                                                                                                   'nacisnąć '
                                                                                                                                                                                                                   'Zapisz; '
                                                                                                                                                                                                                   'szczegóły '
                                                                                                                                                                                                                   'są '
                                                                                                                                                                                                                   'w '
                                                                                                                                                                                                                   'Narzędzia '
                                                                                                                                                                                                                   '- '
                                                                                                                                                                                                                   'Po '
                                                                                                                                                                                                                   'aktualizacji '
                                                                                                                                                                                                                   'gry.)',
 'Number of the other {} to put next to #{}:': 'Numer drugiego rekordu ({}) do porównania z #{}:',
 'Put {} changes in again - press Save to write the file': 'Wgrano ponownie zmian: {} - naciśnij Zapisz, '
                                                           'żeby zapisać plik',
 'These changes are in the file already.': 'Te zmiany już są w pliku.',
 'XP of {} monsters, job XP of {} monsters and {} drop chances changed - press Save to write the file.': 'Zmieniono: '
                                                                                                         'XP '
                                                                                                         'u '
                                                                                                         '{} '
                                                                                                         'potworów, '
                                                                                                         'XP '
                                                                                                         'profesji '
                                                                                                         'u '
                                                                                                         '{} '
                                                                                                         'potworów '
                                                                                                         'i '
                                                                                                         '{} '
                                                                                                         'szans '
                                                                                                         'na '
                                                                                                         'drop '
                                                                                                         '- '
                                                                                                         'naciśnij '
                                                                                                         'Zapisz.',
 'XP of {} monsters, job XP of {} monsters and {} drop chances would change.': 'Zmieniłoby się: XP u {} '
                                                                               'potworów, XP profesji u {} '
                                                                               'potworów i {} szans na drop.',
 'cannot read the condition “{}” - write it like level>=50 or name~sword': 'nie rozumiem warunku „{}” - pisz '
                                                                           'np. level>=50 albo name~sword',
 'longer than {} letters ({})': 'dłuższy niż {} liter ({})',
 '{} found': 'znaleziono: {}',
 '{} records fit': 'pasujących rekordów: {}',
 '{} texts changed - press Save to write the files': 'zmieniono tekstów: {} - naciśnij Zapisz, żeby zapisać '
                                                     'pliki',
 '{} texts would change': 'zmieniłoby się tekstów: {}'})

PL.update({'Apply several packs…': 'Nałóż kilka paczek…',
 'Build the database again': 'Zbuduj bazę od nowa',
 'Check for a new version now': 'Sprawdź teraz nową wersję',
 'Could not reach GitHub to check for a new version.': 'Nie udało się połączyć z GitHubem, żeby sprawdzić '
                                                       'nową wersję.',
 'Download': 'Pobierz',
 'How many monsters of the server world stand on each map and at which levels. Build the database to see the levels.': 'Ile '
                                                                                                                       'potworów '
                                                                                                                       'świata '
                                                                                                                       'serwera '
                                                                                                                       'stoi '
                                                                                                                       'na '
                                                                                                                       'każdej '
                                                                                                                       'mapie '
                                                                                                                       'i '
                                                                                                                       'na '
                                                                                                                       'jakich '
                                                                                                                       'poziomach. '
                                                                                                                       'Zbuduj '
                                                                                                                       'bazę, '
                                                                                                                       'żeby '
                                                                                                                       'widzieć '
                                                                                                                       'poziomy.',
 'Jump to the filter box of the page': 'Przejdź do pola filtra na stronie',
 'Keyboard shortcuts': 'Skróty klawiszowe',
 'Keyboard shortcuts…': 'Skróty klawiszowe…',
 'Look for a new version at start (asks GitHub once)': 'Szukaj nowej wersji przy starcie (jedno pytanie do '
                                                       'GitHuba)',
 'Make a working copy of the client…': 'Zrób kopię roboczą klienta…',
 'Measure a distance': 'Zmierz odległość',
 'Mod packs to apply, in order': 'Paczki modów do nałożenia, po kolei',
 'Monsters per map': 'Potwory na mapach',
 'Monsters per map (server)…': 'Potwory na mapach (serwer)…',
 'Move the view': 'Przesuń widok',
 'No NPC of the server world has a shop yet (Tools - Server world).': 'Żaden NPC świata serwera nie ma '
                                                                      'jeszcze sklepu (Narzędzia - Świat '
                                                                      'serwera).',
 'Packs ▾': 'Paczki ▾',
 'Read-only': 'Tylko do odczytu',
 'Read-only mode (never write to the game files)': 'Tryb tylko do odczytu (nigdy nie zapisuj plików gry)',
 'Read-only mode is off - Save writes to the game files again.': 'Tryb tylko do odczytu wyłączony - Zapisz '
                                                                 'znowu zapisuje pliki gry.',
 'Read-only mode is on, so nothing is written to the game files.\n\nSwitch it off on the About page to save.': 'Włączony '
                                                                                                               'jest '
                                                                                                               'tryb '
                                                                                                               'tylko '
                                                                                                               'do '
                                                                                                               'odczytu, '
                                                                                                               'więc '
                                                                                                               'nic '
                                                                                                               'nie '
                                                                                                               'jest '
                                                                                                               'zapisywane '
                                                                                                               'w '
                                                                                                               'plikach '
                                                                                                               'gry.\n'
                                                                                                               '\n'
                                                                                                               'Wyłącz '
                                                                                                               'go '
                                                                                                               'na '
                                                                                                               'stronie '
                                                                                                               'O '
                                                                                                               'programie, '
                                                                                                               'żeby '
                                                                                                               'zapisać.',
 'Read-only mode: the tool will not write to the game files.': 'Tryb tylko do odczytu: program nie będzie '
                                                               'zapisywał plików gry.',
 'Recent ▾': 'Ostatnie ▾',
 'Save all changes': 'Zapisz wszystkie zmiany',
 'Select several objects': 'Zaznacz kilka obiektów',
 'Shop': 'Sklep',
 'Shop preview': 'Podgląd sklepu',
 'Shop preview (server)…': 'Podgląd sklepu (serwer)…',
 'Switch between the pages': 'Przełączanie stron',
 'Take a pack off again…': 'Zdejmij paczkę…',
 'The mod pack to take off again': 'Paczka modów do zdjęcia',
 'The server world has no monsters yet (Tools - Server world).': 'Świat serwera nie ma jeszcze potworów '
                                                                 '(Narzędzia - Świat serwera).',
 'This folder already has files in it - choose another place.': 'W tym folderze są już pliki - wybierz inne '
                                                                'miejsce.',
 'This folder is not there any more.': 'Tego folderu już nie ma.',
 'This list': 'Ta lista',
 'Undo / redo (map editor, database records)': 'Cofnij / ponów (edytor map, rekordy bazy)',
 'Web page and check code of a pack…': 'Strona i kod kontrolny paczki…',
 'Where should the copy of the client go? (a new folder is made inside)': 'Gdzie ma trafić kopia klienta? (w '
                                                                          'środku powstanie nowy folder)',
 'Working copy': 'Kopia robocza',
 'You have the newest version.': 'Masz najnowszą wersję.',
 'Zoom': 'Powiększenie',
 'average': 'średnio',
 'level from': 'poziom od',
 'level to': 'poziom do'})
MSG_PL.update({'A newer version is out: {} (you have {}) - see the About page.': 'Jest nowsza wersja: {} (masz {}) - '
                                                                   'zobacz stronę O programie.',
 'Applied {} mod packs. Build the database again.': 'Nałożono paczki modów: {}. Zbuduj bazę od nowa.',
 'Copy the whole client ({} GB) to\n{}\n\nand work on the copy from now on? The original stays untouched.': 'Skopiować '
                                                                                                            'całego '
                                                                                                            'klienta '
                                                                                                            '({} '
                                                                                                            'GB) '
                                                                                                            'do\n'
                                                                                                            '{}\n'
                                                                                                            '\n'
                                                                                                            'i '
                                                                                                            'od '
                                                                                                            'teraz '
                                                                                                            'pracować '
                                                                                                            'na '
                                                                                                            'kopii? '
                                                                                                            'Oryginał '
                                                                                                            'zostaje '
                                                                                                            'nietknięty.',
 'Copying the client ({} GB) - this takes a few minutes…': 'Kopiuję klienta ({} GB) - to potrwa kilka minut…',
 'Download {}': 'Pobierz {}',
 'Game folder: {}': 'Folder gry: {}',
 'Mod pack taken off: {} of {} files put back. Build the database again.': 'Paczka zdjęta: przywrócono {} z '
                                                                           '{} plików. Zbuduj bazę od nowa.',
 'Not enough room: the client needs {} GB, the disk has {} GB free.': 'Za mało miejsca: klient potrzebuje {} '
                                                                      'GB, na dysku jest wolne {} GB.',
 'Working copy ready ({} files) - you now work in {}': 'Kopia robocza gotowa (plików: {}) - teraz pracujesz '
                                                       'w {}'})

PL.update({'Armor': 'Zbroja',
 'Boots': 'Buty',
 'Bracelet': 'Bransoleta',
 'Client against a server database': 'Klient a baza serwera',
 'Client against a server database…': 'Klient a baza serwera…',
 'Equipment set': 'Zestaw ekwipunku',
 'Equipment set for a class and level…': 'Zestaw ekwipunku dla klasy i poziomu…',
 'Experience: kills per level': 'Doświadczenie: zabicia na poziom',
 'Experience: kills per level…': 'Doświadczenie: zabicia na poziom…',
 'Gloves': 'Rękawice',
 'Heroic items too': 'Także przedmioty heroiczne',
 'Light colours (from the next start)': 'Jasne kolory (od następnego uruchomienia)',
 'Main weapon': 'Główna broń',
 'Mask': 'Maska',
 'Necklace': 'Naszyjnik',
 'No INSERT statements for items, monsters, maps or skills were found in this file.': 'W tym pliku nie ma '
                                                                                      'poleceń INSERT dla '
                                                                                      'przedmiotów, '
                                                                                      'potworów, map ani '
                                                                                      'umiejętności.',
 'Only the numbers are compared. “Only in the client”: the game knows it, the server does not (players never see it). “Only on the server”: the server sends it, the client has no name or picture for it.': 'Porównywane '
                                                                                                                                                                                                             'są '
                                                                                                                                                                                                             'tylko '
                                                                                                                                                                                                             'numery. '
                                                                                                                                                                                                             '„Tylko '
                                                                                                                                                                                                             'w '
                                                                                                                                                                                                             'kliencie”: '
                                                                                                                                                                                                             'gra '
                                                                                                                                                                                                             'to '
                                                                                                                                                                                                             'zna, '
                                                                                                                                                                                                             'serwer '
                                                                                                                                                                                                             'nie '
                                                                                                                                                                                                             '(gracze '
                                                                                                                                                                                                             'nigdy '
                                                                                                                                                                                                             'tego '
                                                                                                                                                                                                             'nie '
                                                                                                                                                                                                             'zobaczą). '
                                                                                                                                                                                                             '„Tylko '
                                                                                                                                                                                                             'na '
                                                                                                                                                                                                             'serwerze”: '
                                                                                                                                                                                                             'serwer '
                                                                                                                                                                                                             'to '
                                                                                                                                                                                                             'wysyła, '
                                                                                                                                                                                                             'a '
                                                                                                                                                                                                             'klient '
                                                                                                                                                                                                             'nie '
                                                                                                                                                                                                             'ma '
                                                                                                                                                                                                             'dla '
                                                                                                                                                                                                             'tego '
                                                                                                                                                                                                             'nazwy '
                                                                                                                                                                                                             'ani '
                                                                                                                                                                                                             'grafiki.',
 'Recipes with icons': 'Przepisy z ikonami',
 'Recipes with icons (server)…': 'Przepisy z ikonami (serwer)…',
 'Ring': 'Pierścień',
 'Secondary weapon': 'Druga broń',
 'Server database': 'Baza serwera',
 'Server database dump (.sql)': 'Zrzut bazy serwera (.sql)',
 'The NEW version of the pack': 'NOWA wersja paczki',
 'The OLD version of the pack (what players have)': 'STARA wersja paczki (ta, którą mają gracze)',
 'The best item of every slot that a class can wear at a level - handy to check that each level range has gear, or to plan a starter set for your server.': 'Najlepszy '
                                                                                                                                                            'przedmiot '
                                                                                                                                                            'każdego '
                                                                                                                                                            'miejsca, '
                                                                                                                                                            'który '
                                                                                                                                                            'klasa '
                                                                                                                                                            'może '
                                                                                                                                                            'założyć '
                                                                                                                                                            'na '
                                                                                                                                                            'danym '
                                                                                                                                                            'poziomie '
                                                                                                                                                            '- '
                                                                                                                                                            'żeby '
                                                                                                                                                            'sprawdzić, '
                                                                                                                                                            'czy '
                                                                                                                                                            'każdy '
                                                                                                                                                            'przedział '
                                                                                                                                                            'poziomów '
                                                                                                                                                            'ma '
                                                                                                                                                            'ekwipunek, '
                                                                                                                                                            'albo '
                                                                                                                                                            'zaplanować '
                                                                                                                                                            'zestaw '
                                                                                                                                                            'startowy '
                                                                                                                                                            'na '
                                                                                                                                                            'serwer.',
 'The new colours are used from the next start of the program.': 'Nowe kolory będą od następnego '
                                                                 'uruchomienia programu.',
 'The server world has no recipes yet (Tools - Server world).': 'Świat serwera nie ma jeszcze przepisów '
                                                                '(Narzędzia - Świat serwera).',
 'Update pack (only what changed since an old version)…': 'Paczka aktualizacji (tylko zmiany od starej '
                                                          'wersji)…',
 'XP a character needs for the next level (the table of NosCore) and how many kills of the chosen monster that is - with the usual cut when the monster is far below the player. Server rates, group bonus and items are not counted.': 'Ile '
                                                                                                                                                                                                                                        'XP '
                                                                                                                                                                                                                                        'postać '
                                                                                                                                                                                                                                        'potrzebuje '
                                                                                                                                                                                                                                        'na '
                                                                                                                                                                                                                                        'następny '
                                                                                                                                                                                                                                        'poziom '
                                                                                                                                                                                                                                        '(tabela '
                                                                                                                                                                                                                                        'z '
                                                                                                                                                                                                                                        'NosCore) '
                                                                                                                                                                                                                                        'i '
                                                                                                                                                                                                                                        'ile '
                                                                                                                                                                                                                                        'to '
                                                                                                                                                                                                                                        'zabić '
                                                                                                                                                                                                                                        'wybranego '
                                                                                                                                                                                                                                        'potwora '
                                                                                                                                                                                                                                        '- '
                                                                                                                                                                                                                                        'z '
                                                                                                                                                                                                                                        'obcięciem '
                                                                                                                                                                                                                                        'XP, '
                                                                                                                                                                                                                                        'gdy '
                                                                                                                                                                                                                                        'potwór '
                                                                                                                                                                                                                                        'jest '
                                                                                                                                                                                                                                        'dużo '
                                                                                                                                                                                                                                        'niżej '
                                                                                                                                                                                                                                        'od '
                                                                                                                                                                                                                                        'gracza. '
                                                                                                                                                                                                                                        'Mnożniki '
                                                                                                                                                                                                                                        'serwera, '
                                                                                                                                                                                                                                        'bonus '
                                                                                                                                                                                                                                        'grupy '
                                                                                                                                                                                                                                        'i '
                                                                                                                                                                                                                                        'przedmioty '
                                                                                                                                                                                                                                        'nie '
                                                                                                                                                                                                                                        'są '
                                                                                                                                                                                                                                        'liczone.',
 'XP to next level': 'XP do następnego poziomu',
 'count': 'ile',
 'kills': 'zabicia',
 'no monster with XP under this number': 'pod tym numerem nie ma potwora z XP',
 'nothing fits': 'nic nie pasuje',
 'numbers': 'numery',
 'on both': 'po obu stronach',
 'only in the client': 'tylko w kliencie',
 'only on the server': 'tylko na serwerze',
 'slot': 'miejsce',
 'stats': 'statystyki'})
MSG_PL.update({'NPC {}': 'NPC {}',
 'Update pack written: {} changes in {} files ({} kB instead of {} kB)': 'Zapisano paczkę aktualizacji: {} '
                                                                         'zmian w {} plikach ({} kB zamiast '
                                                                         '{} kB)',
 'level {}, {} XP per kill': 'poziom {}, {} XP za zabicie'})

PL.update({'Changes from Excel…': 'Zmiany z Excela…',
 'Complete soul gem': 'Pełny kamień duszy',
 'Dimensional force': 'Siła wymiarów',
 'Excel': 'Excel',
 'Glossary': 'Słowniczek',
 'Glossary check': 'Sprawdzenie słowniczkiem',
 'Glossary check of a translation…': 'Sprawdzenie tłumaczenia słowniczkiem…',
 'Glossary: a text file with lines like  Act 4 = Akt 4': 'Słowniczek: plik tekstowy z liniami typu  Act 4 = '
                                                         'Akt 4',
 'Items nobody can get': 'Przedmioty nie do zdobycia',
 'Items nobody can get…': 'Przedmioty nie do zdobycia…',
 'Language to check (for example pl, de, fr):': 'Język do sprawdzenia (np. pl, de, fr):',
 'Map network (portals)': 'Sieć map (portale)',
 'Map network (portals)…': 'Sieć map (portale)…',
 'Monsters and NPCs of the client that no map of the server world uses. Bosses that appear in events or raids are placed by the server.': 'Potwory '
                                                                                                                                          'i '
                                                                                                                                          'NPC '
                                                                                                                                          'klienta, '
                                                                                                                                          'których '
                                                                                                                                          'nie '
                                                                                                                                          'używa '
                                                                                                                                          'żadna '
                                                                                                                                          'mapa '
                                                                                                                                          'świata '
                                                                                                                                          'serwera. '
                                                                                                                                          'Bossów '
                                                                                                                                          'z '
                                                                                                                                          'wydarzeń '
                                                                                                                                          'i '
                                                                                                                                          'rajdów '
                                                                                                                                          'ustawia '
                                                                                                                                          'serwer.',
 'Monsters that stand nowhere': 'Potwory, których nigdzie nie ma',
 'Monsters that stand nowhere…': 'Potwory, których nigdzie nie ma…',
 'No sheet named item, monster, skill, buff or quest was found.': 'Nie znaleziono arkusza o nazwie item, '
                                                                  'monster, skill, buff ani quest.',
 'Only texts left as in English': 'Tylko teksty zostawione po angielsku',
 'Quest chains': 'Łańcuchy questów',
 'Quest chains…': 'Łańcuchy questów…',
 'Quests that lead into each other (the field “Next quest”), longest first. Rows with ! point to a quest that does not exist.': 'Questy, '
                                                                                                                                'które '
                                                                                                                                'prowadzą '
                                                                                                                                'jeden '
                                                                                                                                'do '
                                                                                                                                'drugiego '
                                                                                                                                '(pole '
                                                                                                                                '„Następny '
                                                                                                                                'quest”), '
                                                                                                                                'najdłuższe '
                                                                                                                                'na '
                                                                                                                                'górze. '
                                                                                                                                'Wiersze '
                                                                                                                                'z '
                                                                                                                                '! '
                                                                                                                                'wskazują '
                                                                                                                                'quest, '
                                                                                                                                'którego '
                                                                                                                                'nie '
                                                                                                                                'ma.',
 'Red: cannot be reached. Dashed: one way.': 'Czerwone: nie da się dojść. Przerywane: w jedną stronę.',
 'Save as table…': 'Zapisz jako tabelę…',
 'Soul gem': 'Kamień duszy',
 'Texts': 'Teksty',
 'Texts in two languages side by side': 'Teksty w dwóch językach obok siebie',
 'Texts in two languages side by side…': 'Teksty w dwóch językach obok siebie…',
 'Texts whose English version has a term of your glossary, but the translation does not have the agreed word.': 'Teksty, '
                                                                                                                'których '
                                                                                                                'angielska '
                                                                                                                'wersja '
                                                                                                                'ma '
                                                                                                                'termin '
                                                                                                                'z '
                                                                                                                'Twojego '
                                                                                                                'słowniczka, '
                                                                                                                'a '
                                                                                                                'tłumaczenie '
                                                                                                                'nie '
                                                                                                                'ma '
                                                                                                                'uzgodnionego '
                                                                                                                'słowa.',
 'The client has only one language.': 'Klient ma tylko jeden język.',
 'The server world has no portals yet (Tools - Server world).': 'Świat serwera nie ma jeszcze portali '
                                                                '(Narzędzia - Świat serwera).',
 'Upgrading: chances and costs': 'Ulepszanie: szanse i koszty',
 'Upgrading: chances and costs…': 'Ulepszanie: szanse i koszty…',
 'Values of the NosCore server (they can differ on your server). A failed try keeps the level, “fixed” ends upgrading. Tries = average tries for this step; Reach = chance to get there from +0 at all.': 'Wartości '
                                                                                                                                                                                                          'serwera '
                                                                                                                                                                                                          'NosCore '
                                                                                                                                                                                                          '(na '
                                                                                                                                                                                                          'Twoim '
                                                                                                                                                                                                          'serwerze '
                                                                                                                                                                                                          'mogą '
                                                                                                                                                                                                          'być '
                                                                                                                                                                                                          'inne). '
                                                                                                                                                                                                          'Nieudana '
                                                                                                                                                                                                          'próba '
                                                                                                                                                                                                          'zostawia '
                                                                                                                                                                                                          'poziom, '
                                                                                                                                                                                                          '„utrwalony” '
                                                                                                                                                                                                          'kończy '
                                                                                                                                                                                                          'ulepszanie. '
                                                                                                                                                                                                          'Próby '
                                                                                                                                                                                                          '= '
                                                                                                                                                                                                          'średnia '
                                                                                                                                                                                                          'liczba '
                                                                                                                                                                                                          'prób '
                                                                                                                                                                                                          'na '
                                                                                                                                                                                                          'tym '
                                                                                                                                                                                                          'kroku; '
                                                                                                                                                                                                          'Szansa '
                                                                                                                                                                                                          'dojścia '
                                                                                                                                                                                                          '= '
                                                                                                                                                                                                          'szansa, '
                                                                                                                                                                                                          'że '
                                                                                                                                                                                                          'od '
                                                                                                                                                                                                          '+0 '
                                                                                                                                                                                                          'w '
                                                                                                                                                                                                          'ogóle '
                                                                                                                                                                                                          'tam '
                                                                                                                                                                                                          'dojdziesz.',
 'Weapons, armour, costumes, jewellery and specialist cards that no monster drops and no shop or recipe of the server world gives. Quest prizes, boxes and the item mall come from the server and are not seen here - so this is a list to look through, not a list of mistakes.': 'Bronie, '
                                                                                                                                                                                                                                                                                   'zbroje, '
                                                                                                                                                                                                                                                                                   'stroje, '
                                                                                                                                                                                                                                                                                   'biżuteria '
                                                                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                                                                   'karty '
                                                                                                                                                                                                                                                                                   'specjalisty, '
                                                                                                                                                                                                                                                                                   'których '
                                                                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                                                                   'dropi '
                                                                                                                                                                                                                                                                                   'żaden '
                                                                                                                                                                                                                                                                                   'potwór '
                                                                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                                                                   'daje '
                                                                                                                                                                                                                                                                                   'żaden '
                                                                                                                                                                                                                                                                                   'sklep '
                                                                                                                                                                                                                                                                                   'ani '
                                                                                                                                                                                                                                                                                   'przepis '
                                                                                                                                                                                                                                                                                   'świata '
                                                                                                                                                                                                                                                                                   'serwera. '
                                                                                                                                                                                                                                                                                   'Nagrody '
                                                                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                                                                   'questów, '
                                                                                                                                                                                                                                                                                   'skrzynki '
                                                                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                                                                   'sklep '
                                                                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                                                                   'przedmiotami '
                                                                                                                                                                                                                                                                                   'pochodzą '
                                                                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                                                                   'serwera '
                                                                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                                                                   'są '
                                                                                                                                                                                                                                                                                   'tu '
                                                                                                                                                                                                                                                                                   'widoczne '
                                                                                                                                                                                                                                                                                   '- '
                                                                                                                                                                                                                                                                                   'to '
                                                                                                                                                                                                                                                                                   'lista '
                                                                                                                                                                                                                                                                                   'do '
                                                                                                                                                                                                                                                                                   'przejrzenia, '
                                                                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                                                                   'lista '
                                                                                                                                                                                                                                                                                   'błędów.',
 'Weapons, armour, costumes, jewellery and specialist cards that no monster drops. Quest prizes, boxes and the item mall come from the server and are not seen here - so this is a list to look through, not a list of mistakes.': 'Bronie, '
                                                                                                                                                                                                                                   'zbroje, '
                                                                                                                                                                                                                                   'stroje, '
                                                                                                                                                                                                                                   'biżuteria '
                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                   'karty '
                                                                                                                                                                                                                                   'specjalisty, '
                                                                                                                                                                                                                                   'których '
                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                   'dropi '
                                                                                                                                                                                                                                   'żaden '
                                                                                                                                                                                                                                   'potwór. '
                                                                                                                                                                                                                                   'Nagrody '
                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                   'questów, '
                                                                                                                                                                                                                                   'skrzynki '
                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                   'sklep '
                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                   'przedmiotami '
                                                                                                                                                                                                                                   'pochodzą '
                                                                                                                                                                                                                                   'z '
                                                                                                                                                                                                                                   'serwera '
                                                                                                                                                                                                                                   'i '
                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                   'są '
                                                                                                                                                                                                                                   'tu '
                                                                                                                                                                                                                                   'widoczne '
                                                                                                                                                                                                                                   '- '
                                                                                                                                                                                                                                   'to '
                                                                                                                                                                                                                                   'lista '
                                                                                                                                                                                                                                   'do '
                                                                                                                                                                                                                                   'przejrzenia, '
                                                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                                                   'lista '
                                                                                                                                                                                                                                   'błędów.',
 'Whole database to Excel…': 'Cała baza do Excela…',
 'cella': 'cella',
 'chain': 'łańcuch',
 'fail': 'porażka',
 'first quest': 'pierwszy quest',
 'fixed': 'utrwalony',
 'gems': 'kamienie',
 'gold': 'złoto',
 'gold on average': 'złoto średnio',
 'reach': 'szansa dojścia',
 'second': 'drugi',
 'shard': 'odłamek',
 'should be': 'powinno być',
 'steps': 'kroki',
 'success': 'sukces',
 'term': 'termin',
 'tries': 'próby'})
MSG_PL.update({'Saved {}: {} sheets': 'Zapisano {}: arkuszy {}',
 'This file cannot be read.\n\n{}': 'Nie da się odczytać tego pliku.\n\n{}',
 'points to quest {}, which is not in the file': 'wskazuje quest {}, którego nie ma w pliku',
 '{} maps, {} portals. From map {} you cannot reach {} maps; {} portals have no way back.': '{} map, {} '
                                                                                            'portali. Z mapy '
                                                                                            '{} nie da się '
                                                                                            'dojść do {} '
                                                                                            'map; {} portali '
                                                                                            'nie ma drogi '
                                                                                            'powrotnej.',
 '{} texts': 'tekstów: {}'})

PL.update({'3D models in the client that no map places. Some are used by the server or by events; the rest can be reused for your own maps.': 'Modele '
                                                                                                                                    '3D '
                                                                                                                                    'z '
                                                                                                                                    'klienta, '
                                                                                                                                    'których '
                                                                                                                                    'nie '
                                                                                                                                    'stawia '
                                                                                                                                    'żadna '
                                                                                                                                    'mapa. '
                                                                                                                                    'Część '
                                                                                                                                    'używa '
                                                                                                                                    'serwer '
                                                                                                                                    'albo '
                                                                                                                                    'eventy; '
                                                                                                                                    'resztę '
                                                                                                                                    'możesz '
                                                                                                                                    'wykorzystać '
                                                                                                                                    'na '
                                                                                                                                    'własnych '
                                                                                                                                    'mapach.',
 'Big picture with grid and labels…': 'Duży obraz z siatką i oznaczeniami…',
 'Block the cells under objects…': 'Zablokuj pola pod obiektami…',
 'Cells': 'Pola',
 'First model number:': 'Numer pierwszego modelu:',
 'Models no map uses': 'Modele nieużyte na żadnej mapie',
 'Models no map uses…': 'Modele nieużyte na żadnej mapie…',
 'Monster heat map…': 'Mapa skupisk potworów…',
 'Second model number:': 'Numer drugiego modelu:',
 'Two models side by side': 'Dwa modele obok siebie',
 'Two models side by side…': 'Dwa modele obok siebie…',
 'shape': 'kształt'})
MSG_PL.update({'All cells under objects are blocked already.': 'Wszystkie pola pod obiektami są już zablokowane.',
 'Blocked {} cells under objects - press Save to write the file.': 'Zablokowano {} pól pod obiektami - '
                                                                   'naciśnij Zapisz, aby zapisać plik.',
 'Draw the picture of the map first (tick “Picture of the map under objects”).': 'Najpierw narysuj obraz '
                                                                                 'mapy (zaznacz „Obraz mapy '
                                                                                 'pod obiektami”).',
 'Load the maps and open a map first.': 'Najpierw wczytaj mapy i otwórz mapę.',
 'No monsters of the server world stand on this map.': 'Na tej mapie nie stoją żadne potwory świata serwera.',
 'One of the two models is not in the game files.': 'Jednego z dwóch modeli nie ma w plikach gry.',
 'Press Load maps on the Maps page first.': 'Najpierw naciśnij Wczytaj mapy na stronie Mapy.',
 'Saved {}: {} monsters, at most {} in one place': 'Zapisano {}: potworów {}, najwięcej {} w jednym miejscu',
 'Saved {}: {} × {} px, a line every 10 cells (bright every 50)': 'Zapisano {}: {} × {} px, linia co 10 pól '
                                                                  '(jasna co 50)',
 '{} walkable cells lie under trees, houses, rocks and other objects. Block them?\n\nCheck the result on the map - an object players should walk through (a bridge, a gate) has to be painted walkable again by hand. Ctrl + Z takes it back.': '{} '
                                                                                                                                                                                                                                                'pól '
                                                                                                                                                                                                                                                'do '
                                                                                                                                                                                                                                                'chodzenia '
                                                                                                                                                                                                                                                'leży '
                                                                                                                                                                                                                                                'pod '
                                                                                                                                                                                                                                                'drzewami, '
                                                                                                                                                                                                                                                'domami, '
                                                                                                                                                                                                                                                'skałami '
                                                                                                                                                                                                                                                'i '
                                                                                                                                                                                                                                                'innymi '
                                                                                                                                                                                                                                                'obiektami. '
                                                                                                                                                                                                                                                'Zablokować '
                                                                                                                                                                                                                                                'je?\n'
                                                                                                                                                                                                                                                '\n'
                                                                                                                                                                                                                                                'Sprawdź '
                                                                                                                                                                                                                                                'wynik '
                                                                                                                                                                                                                                                'na '
                                                                                                                                                                                                                                                'mapie '
                                                                                                                                                                                                                                                '- '
                                                                                                                                                                                                                                                'obiekt, '
                                                                                                                                                                                                                                                'przez '
                                                                                                                                                                                                                                                'który '
                                                                                                                                                                                                                                                'gracze '
                                                                                                                                                                                                                                                'mają '
                                                                                                                                                                                                                                                'przechodzić '
                                                                                                                                                                                                                                                '(most, '
                                                                                                                                                                                                                                                'brama), '
                                                                                                                                                                                                                                                'trzeba '
                                                                                                                                                                                                                                                'ręcznie '
                                                                                                                                                                                                                                                'z '
                                                                                                                                                                                                                                                'powrotem '
                                                                                                                                                                                                                                                'pomalować '
                                                                                                                                                                                                                                                'jako '
                                                                                                                                                                                                                                                'chodzony. '
                                                                                                                                                                                                                                                'Ctrl '
                                                                                                                                                                                                                                                '+ '
                                                                                                                                                                                                                                                'Z '
                                                                                                                                                                                                                                                'cofa.'})

PL.update({'3D models: models no map uses, two models side by side.': 'Modele 3D: modele nieużyte na żadnej mapie, dwa '
                                                            'modele obok siebie.',
 'A short guide on the first start, this window after an update, an error report you can send, and the window keeps its size and page.': 'Krótki '
                                                                                                                                         'przewodnik '
                                                                                                                                         'przy '
                                                                                                                                         'pierwszym '
                                                                                                                                         'starcie, '
                                                                                                                                         'to '
                                                                                                                                         'okno '
                                                                                                                                         'po '
                                                                                                                                         'aktualizacji, '
                                                                                                                                         'raport '
                                                                                                                                         'błędu '
                                                                                                                                         'do '
                                                                                                                                         'wysłania, '
                                                                                                                                         'a '
                                                                                                                                         'okno '
                                                                                                                                         'pamięta '
                                                                                                                                         'swój '
                                                                                                                                         'rozmiar '
                                                                                                                                         'i '
                                                                                                                                         'stronę.',
 'Average normal monster (no bosses) of each level. Kills = how many such monsters a player kills for one level, with the XP of NosCore and no level penalty. Jumps in the lines show levels where the game suddenly gets harder.': 'Przeciętny '
                                                                                                                                                                                                                                    'zwykły '
                                                                                                                                                                                                                                    'potwór '
                                                                                                                                                                                                                                    '(bez '
                                                                                                                                                                                                                                    'bossów) '
                                                                                                                                                                                                                                    'każdego '
                                                                                                                                                                                                                                    'poziomu '
                                                                                                                                                                                                                                    '(wartość '
                                                                                                                                                                                                                                    'środkowa). '
                                                                                                                                                                                                                                    'Zabicia '
                                                                                                                                                                                                                                    '= '
                                                                                                                                                                                                                                    'ile '
                                                                                                                                                                                                                                    'takich '
                                                                                                                                                                                                                                    'potworów '
                                                                                                                                                                                                                                    'gracz '
                                                                                                                                                                                                                                    'zabija '
                                                                                                                                                                                                                                    'na '
                                                                                                                                                                                                                                    'jeden '
                                                                                                                                                                                                                                    'poziom, '
                                                                                                                                                                                                                                    'przy '
                                                                                                                                                                                                                                    'XP '
                                                                                                                                                                                                                                    'z '
                                                                                                                                                                                                                                    'NosCore '
                                                                                                                                                                                                                                    'i '
                                                                                                                                                                                                                                    'bez '
                                                                                                                                                                                                                                    'kary '
                                                                                                                                                                                                                                    'za '
                                                                                                                                                                                                                                    'poziom. '
                                                                                                                                                                                                                                    'Skoki '
                                                                                                                                                                                                                                    'na '
                                                                                                                                                                                                                                    'liniach '
                                                                                                                                                                                                                                    'pokazują '
                                                                                                                                                                                                                                    'poziomy, '
                                                                                                                                                                                                                                    'na '
                                                                                                                                                                                                                                    'których '
                                                                                                                                                                                                                                    'gra '
                                                                                                                                                                                                                                    'nagle '
                                                                                                                                                                                                                                    'robi '
                                                                                                                                                                                                                                    'się '
                                                                                                                                                                                                                                    'trudniejsza.',
 'Bestiary': 'Bestiariusz',
 'Bestiary page (HTML)…': 'Strona bestiariusza (HTML)…',
 'Change something': 'Zmień coś',
 'Check the shops': 'Sprawdzenie sklepów',
 'Check the shops…': 'Sprawdź sklepy…',
 'Database page - Build. Names, icons and numbers of everything in the game.': 'Strona Baza danych - Zbuduj. '
                                                                               'Nazwy, ikony i liczby '
                                                                               'wszystkiego w grze.',
 'Difficulty by level': 'Trudność według poziomu',
 'Difficulty by level…': 'Trudność według poziomu…',
 'Edit an item, a text or a map. Nothing is written until you press Save; the old file is kept as .bak next to it.': 'Edytuj '
                                                                                                                     'przedmiot, '
                                                                                                                     'tekst '
                                                                                                                     'albo '
                                                                                                                     'mapę. '
                                                                                                                     'Nic '
                                                                                                                     'nie '
                                                                                                                     'jest '
                                                                                                                     'zapisywane, '
                                                                                                                     'dopóki '
                                                                                                                     'nie '
                                                                                                                     'naciśniesz '
                                                                                                                     'Zapisz; '
                                                                                                                     'stary '
                                                                                                                     'plik '
                                                                                                                     'zostaje '
                                                                                                                     'obok '
                                                                                                                     'jako '
                                                                                                                     '.bak.',
 'Error': 'Błąd',
 'Four steps to start': 'Cztery kroki na start',
 'Four steps to start…': 'Cztery kroki na start…',
 'Home page - Browse… - the NostaleData folder of your client.': 'Strona Start - Przeglądaj… - folder '
                                                                 'NostaleData Twojego klienta.',
 'Hunting quests whose monster and bringing quests whose item is not in the game files - players could never finish them. Other quest types are not checked.': 'Questy '
                                                                                                                                                               'polowania, '
                                                                                                                                                               'których '
                                                                                                                                                               'potwora, '
                                                                                                                                                               'i '
                                                                                                                                                               'questy '
                                                                                                                                                               'przyniesienia, '
                                                                                                                                                               'których '
                                                                                                                                                               'przedmiotu '
                                                                                                                                                               'nie '
                                                                                                                                                               'ma '
                                                                                                                                                               'w '
                                                                                                                                                               'plikach '
                                                                                                                                                               'gry '
                                                                                                                                                               '- '
                                                                                                                                                               'gracze '
                                                                                                                                                               'nigdy '
                                                                                                                                                               'by '
                                                                                                                                                               'ich '
                                                                                                                                                               'nie '
                                                                                                                                                               'skończyli. '
                                                                                                                                                               'Inne '
                                                                                                                                                               'rodzaje '
                                                                                                                                                               'questów '
                                                                                                                                                               'nie '
                                                                                                                                                               'są '
                                                                                                                                                               'sprawdzane.',
 'Loot by level': 'Łup według poziomu',
 'Loot by level…': 'Łup według poziomu…',
 'Maps: block the walkable cells under trees and houses in one go, monster heat map, big picture with a grid for printing.': 'Mapy: '
                                                                                                                             'zablokowanie '
                                                                                                                             'pól '
                                                                                                                             'pod '
                                                                                                                             'drzewami '
                                                                                                                             'i '
                                                                                                                             'domami '
                                                                                                                             'jednym '
                                                                                                                             'ruchem, '
                                                                                                                             'mapa '
                                                                                                                             'skupisk '
                                                                                                                             'potworów, '
                                                                                                                             'duży '
                                                                                                                             'obraz '
                                                                                                                             'z '
                                                                                                                             'siatką '
                                                                                                                             'do '
                                                                                                                             'druku.',
 'Pick the game folder': 'Wybierz folder gry',
 'Quests with a wrong goal': 'Questy z błędnym celem',
 'Quests with a wrong goal…': 'Questy z błędnym celem…',
 'Reports: difficulty by level (with a chart), quests with a wrong goal, loot by level, shop check, a bestiary web page.': 'Raporty: '
                                                                                                                           'trudność '
                                                                                                                           'według '
                                                                                                                           'poziomu '
                                                                                                                           '(z '
                                                                                                                           'wykresem), '
                                                                                                                           'questy '
                                                                                                                           'z '
                                                                                                                           'błędnym '
                                                                                                                           'celem, '
                                                                                                                           'łup '
                                                                                                                           'według '
                                                                                                                           'poziomu, '
                                                                                                                           'sprawdzenie '
                                                                                                                           'sklepów, '
                                                                                                                           'strona '
                                                                                                                           'bestiariusza.',
 'Shops of the server world: items that do not exist, items that cost nothing and items listed twice in one shop.': 'Sklepy '
                                                                                                                    'świata '
                                                                                                                    'serwera: '
                                                                                                                    'przedmioty, '
                                                                                                                    'których '
                                                                                                                    'nie '
                                                                                                                    'ma, '
                                                                                                                    'przedmioty '
                                                                                                                    'za '
                                                                                                                    'darmo '
                                                                                                                    'i '
                                                                                                                    'przedmioty '
                                                                                                                    'wpisane '
                                                                                                                    'dwa '
                                                                                                                    'razy '
                                                                                                                    'w '
                                                                                                                    'jednym '
                                                                                                                    'sklepie.',
 'Start': 'Start',
 'The Gameforge launcher puts its own files back. The tool notices it and can put your changes in again (Tools - After a game update).': 'Launcher '
                                                                                                                                         'Gameforge '
                                                                                                                                         'przywraca '
                                                                                                                                         'swoje '
                                                                                                                                         'pliki. '
                                                                                                                                         'Program '
                                                                                                                                         'to '
                                                                                                                                         'zauważa '
                                                                                                                                         'i '
                                                                                                                                         'może '
                                                                                                                                         'z '
                                                                                                                                         'powrotem '
                                                                                                                                         'wstawić '
                                                                                                                                         'Twoje '
                                                                                                                                         'zmiany '
                                                                                                                                         '(Narzędzia '
                                                                                                                                         '- '
                                                                                                                                         'Po '
                                                                                                                                         'aktualizacji '
                                                                                                                                         'gry).',
 'The server world has no shops yet (Tools - Server world).': 'Świat serwera nie ma jeszcze sklepów '
                                                              '(Narzędzia - Świat serwera).',
 'These numbers come from gamedata.json - build the database again (Database → Build) to make it.': 'Te '
                                                                                                    'liczby '
                                                                                                    'pochodzą '
                                                                                                    'z '
                                                                                                    'gamedata.json '
                                                                                                    '- '
                                                                                                    'zbuduj '
                                                                                                    'bazę '
                                                                                                    'jeszcze '
                                                                                                    'raz '
                                                                                                    '(Baza '
                                                                                                    'danych '
                                                                                                    '→ '
                                                                                                    'Zbuduj), '
                                                                                                    'aby go '
                                                                                                    'utworzyć.',
 'Watch the launcher': 'Uważaj na launcher',
 'What is new': 'Co nowego',
 'What is new…': 'Co nowego…',
 'What the items one kill of a normal monster drops are worth on average, at shop price (a shop buys them back for less). The gold on the ground is given by the server, not by the game files. Compare it with the prices in your shops.': 'Ile '
                                                                                                                                                                                                                                            'średnio '
                                                                                                                                                                                                                                            'są '
                                                                                                                                                                                                                                            'warte '
                                                                                                                                                                                                                                            'przedmioty '
                                                                                                                                                                                                                                            'z '
                                                                                                                                                                                                                                            'jednego '
                                                                                                                                                                                                                                            'zabicia '
                                                                                                                                                                                                                                            'zwykłego '
                                                                                                                                                                                                                                            'potwora, '
                                                                                                                                                                                                                                            'po '
                                                                                                                                                                                                                                            'cenie '
                                                                                                                                                                                                                                            'sklepowej '
                                                                                                                                                                                                                                            '(sklep '
                                                                                                                                                                                                                                            'odkupuje '
                                                                                                                                                                                                                                            'taniej). '
                                                                                                                                                                                                                                            'Złoto '
                                                                                                                                                                                                                                            'na '
                                                                                                                                                                                                                                            'ziemi '
                                                                                                                                                                                                                                            'daje '
                                                                                                                                                                                                                                            'serwer, '
                                                                                                                                                                                                                                            'nie '
                                                                                                                                                                                                                                            'pliki '
                                                                                                                                                                                                                                            'gry. '
                                                                                                                                                                                                                                            'Porównaj '
                                                                                                                                                                                                                                            'z '
                                                                                                                                                                                                                                            'cenami '
                                                                                                                                                                                                                                            'w '
                                                                                                                                                                                                                                            'swoich '
                                                                                                                                                                                                                                            'sklepach.',
 'bring': 'przynieś',
 'damage': 'obrażenia',
 'defence': 'obrona',
 'goal': 'cel',
 'hunt': 'polowanie',
 'item does not exist': 'przedmiot nie istnieje',
 'items worth': 'wartość przedmiotów',
 'levels': 'poziomy',
 'price is 0': 'cena wynosi 0',
 'sold twice in one shop': 'sprzedawany dwa razy w jednym sklepie'})
MSG_PL.update({'Saved {}: {} monsters': 'Zapisano {}: potworów {}',
 'Saved {}: {} monsters of the server world': 'Zapisano {}: potworów świata serwera: {}',
 'Something went wrong:\n\n{}\n\nThe details are saved in {}.\n\nOpen a page to report it on GitHub? You see the whole report there before anything is sent - your user name is taken out of it.': 'Coś '
                                                                                                                                                                                                   'poszło '
                                                                                                                                                                                                   'nie '
                                                                                                                                                                                                   'tak:\n'
                                                                                                                                                                                                   '\n'
                                                                                                                                                                                                   '{}\n'
                                                                                                                                                                                                   '\n'
                                                                                                                                                                                                   'Szczegóły '
                                                                                                                                                                                                   'zapisano '
                                                                                                                                                                                                   'w '
                                                                                                                                                                                                   '{}.\n'
                                                                                                                                                                                                   '\n'
                                                                                                                                                                                                   'Otworzyć '
                                                                                                                                                                                                   'stronę '
                                                                                                                                                                                                   'zgłoszenia '
                                                                                                                                                                                                   'na '
                                                                                                                                                                                                   'GitHubie? '
                                                                                                                                                                                                   'Zobaczysz '
                                                                                                                                                                                                   'tam '
                                                                                                                                                                                                   'cały '
                                                                                                                                                                                                   'raport, '
                                                                                                                                                                                                   'zanim '
                                                                                                                                                                                                   'cokolwiek '
                                                                                                                                                                                                   'zostanie '
                                                                                                                                                                                                   'wysłane '
                                                                                                                                                                                                   '- '
                                                                                                                                                                                                   'Twoja '
                                                                                                                                                                                                   'nazwa '
                                                                                                                                                                                                   'użytkownika '
                                                                                                                                                                                                   'jest '
                                                                                                                                                                                                   'z '
                                                                                                                                                                                                   'niego '
                                                                                                                                                                                                   'usunięta.',
 'Something went wrong: {}': 'Coś poszło nie tak: {}',
 'no item {}': 'brak przedmiotu {}',
 'no monster {}': 'brak potwora {}',
 '{} files have changes that are not saved. Close anyway?': 'Plików z niezapisanymi zmianami: {}. Zamknąć '
                                                            'mimo to?'})

PL.update({'Look at a pack before applying it': 'Paczka przed nałożeniem',
 'Look at a pack before applying it…': 'Obejrzyj paczkę przed nałożeniem…',
 'Open a mod pack': 'Otwórz paczkę modów',
 'Smaller pack: only game data…': 'Mniejsza paczka: tylko dane gry…',
 'Smaller pack: only pictures, maps and models…': 'Mniejsza paczka: tylko obrazy, mapy i modele…',
 'Smaller pack: only texts…': 'Mniejsza paczka: tylko teksty…',
 'This pack has nothing of that kind.': 'Ta paczka nie ma nic takiego.',
 'missing in this client': 'brak w tym kliencie',
 'new file': 'nowy plik',
 'new record': 'nowy rekord',
 'number / key': 'numer / klucz',
 'picture / map / model': 'obraz / mapa / model',
 'record': 'rekord',
 'same already': 'już takie samo',
 'skipped': 'pominięty',
 'sound': 'dźwięk',
 'whole file': 'cały plik'})
MSG_PL.update({'Saved {}: {} files': 'Zapisano {}: plików {}',
 'changed lines: {}': 'zmienione linie: {}',
 '{}\n\nOriginals are kept as .bak. Close the game first. Apply it?': '{}\n'
                                                                      '\n'
                                                                      'Oryginały zostają jako .bak. Najpierw '
                                                                      'zamknij grę. Nałożyć?',
 '{}: what it changes on this client. Nothing is written yet.': '{}: co zmienia w tym kliencie. Nic jeszcze '
                                                                'nie jest zapisane.'})

PL.update({'Folder for the Unity export': 'Folder na eksport do Unity',
 'Map for Unity (models + scene)…': 'Mapa do Unity (modele + scena)…',
 'No portal of the server world leads to this map.': 'Żaden portal świata serwera nie prowadzi na tę mapę.',
 'Save picture…': 'Zapisz obraz…',
 'Where players cannot get': 'Gdzie gracze nie dojdą',
 'Where players cannot get…': 'Gdzie gracze nie dojdą…',
 'blocked': 'zablokowane',
 'cut off': 'odcięte',
 'portal': 'portal'})
MSG_PL.update({'Map {}: {} walkable cells cannot be reached from its portals (red on the picture); things below stand on a blocked or a cut-off cell (yellow).': 'Mapa '
                                                                                                                                                   '{}: '
                                                                                                                                                   'do '
                                                                                                                                                   '{} '
                                                                                                                                                   'pól '
                                                                                                                                                   'do '
                                                                                                                                                   'chodzenia '
                                                                                                                                                   'nie '
                                                                                                                                                   'da '
                                                                                                                                                   'się '
                                                                                                                                                   'dojść '
                                                                                                                                                   'z '
                                                                                                                                                   'jej '
                                                                                                                                                   'portali '
                                                                                                                                                   '(czerwone '
                                                                                                                                                   'na '
                                                                                                                                                   'obrazie); '
                                                                                                                                                   'rzeczy '
                                                                                                                                                   'poniżej '
                                                                                                                                                   'stoją '
                                                                                                                                                   'na '
                                                                                                                                                   'zablokowanym '
                                                                                                                                                   'albo '
                                                                                                                                                   'odciętym '
                                                                                                                                                   'polu '
                                                                                                                                                   '(żółte).',
 'Saved {}: {} objects, {} models - copy the folder into Assets and use the menu NosTale, Import map scene': 'Zapisano '
                                                                                                             '{}: '
                                                                                                             'obiektów '
                                                                                                             '{}, '
                                                                                                             'modeli '
                                                                                                             '{} '
                                                                                                             '- '
                                                                                                             'skopiuj '
                                                                                                             'folder '
                                                                                                             'do '
                                                                                                             'Assets '
                                                                                                             'i '
                                                                                                             'użyj '
                                                                                                             'menu '
                                                                                                             'NosTale, '
                                                                                                             'Import '
                                                                                                             'map '
                                                                                                             'scene',
 'Writing map {} for Unity…': 'Zapisuję mapę {} do Unity…'})

PL.update({'Characters: specialist card names next to the morph looks.': 'Postacie: nazwy kart specjalisty przy '
                                                               'wyglądach przemian.',
 'Command line: sounds and report.': 'Wiersz poleceń: sounds i report.',
 'Maps: where players cannot get from the portals (cut-off cells, monsters and NPCs on blocked cells), and a map for Unity: every model, the scene and an import script.': 'Mapy: '
                                                                                                                                                                           'gdzie '
                                                                                                                                                                           'gracze '
                                                                                                                                                                           'nie '
                                                                                                                                                                           'dojdą '
                                                                                                                                                                           'od '
                                                                                                                                                                           'portali '
                                                                                                                                                                           '(odcięte '
                                                                                                                                                                           'pola, '
                                                                                                                                                                           'potwory '
                                                                                                                                                                           'i '
                                                                                                                                                                           'NPC '
                                                                                                                                                                           'na '
                                                                                                                                                                           'zablokowanych '
                                                                                                                                                                           'polach) '
                                                                                                                                                                           'oraz '
                                                                                                                                                                           'mapa '
                                                                                                                                                                           'do '
                                                                                                                                                                           'Unity: '
                                                                                                                                                                           'każdy '
                                                                                                                                                                           'model, '
                                                                                                                                                                           'scena '
                                                                                                                                                                           'i '
                                                                                                                                                                           'skrypt '
                                                                                                                                                                           'importu.',
 'Mod packs: look at every change of a pack before applying it, and make smaller packs (only texts, only game data, only pictures and maps).': 'Paczki '
                                                                                                                                               'modów: '
                                                                                                                                               'obejrzyj '
                                                                                                                                               'każdą '
                                                                                                                                               'zmianę '
                                                                                                                                               'paczki '
                                                                                                                                               'przed '
                                                                                                                                               'nałożeniem '
                                                                                                                                               'i '
                                                                                                                                               'rób '
                                                                                                                                               'mniejsze '
                                                                                                                                               'paczki '
                                                                                                                                               '(tylko '
                                                                                                                                               'teksty, '
                                                                                                                                               'tylko '
                                                                                                                                               'dane '
                                                                                                                                               'gry, '
                                                                                                                                               'tylko '
                                                                                                                                               'obrazy '
                                                                                                                                               'i '
                                                                                                                                               'mapy).'})
MSG_PL.update({})

PL.update({'+ Zone of monsters': '+ Strefa potworów',
 'Bosses': 'Bossowie',
 'Bosses…': 'Bossowie…',
 'Every monster the game files mark as a boss, and the maps where your server world places it (- = nowhere yet; raids and events place bosses on their own).': 'Każdy '
                                                                                                                                                               'potwór '
                                                                                                                                                               'oznaczony '
                                                                                                                                                               'w '
                                                                                                                                                               'plikach '
                                                                                                                                                               'gry '
                                                                                                                                                               'jako '
                                                                                                                                                               'boss '
                                                                                                                                                               'i '
                                                                                                                                                               'mapy, '
                                                                                                                                                               'na '
                                                                                                                                                               'których '
                                                                                                                                                               'stawia '
                                                                                                                                                               'go '
                                                                                                                                                               'Twój '
                                                                                                                                                               'świat '
                                                                                                                                                               'serwera '
                                                                                                                                                               '(- '
                                                                                                                                                               '= '
                                                                                                                                                               'jeszcze '
                                                                                                                                                               'nigdzie; '
                                                                                                                                                               'rajdy '
                                                                                                                                                               'i '
                                                                                                                                                               'eventy '
                                                                                                                                                               'stawiają '
                                                                                                                                                               'bossów '
                                                                                                                                                               'same).',
 'Server: fill a box with monsters in one go (only on walkable cells), and a list of all bosses with the maps where they stand.': 'Serwer: '
                                                                                                                                  'wypełnij '
                                                                                                                                  'prostokąt '
                                                                                                                                  'potworami '
                                                                                                                                  'jednym '
                                                                                                                                  'ruchem '
                                                                                                                                  '(tylko '
                                                                                                                                  'na '
                                                                                                                                  'polach '
                                                                                                                                  'do '
                                                                                                                                  'chodzenia) '
                                                                                                                                  'oraz '
                                                                                                                                  'lista '
                                                                                                                                  'wszystkich '
                                                                                                                                  'bossów '
                                                                                                                                  'z '
                                                                                                                                  'mapami, '
                                                                                                                                  'na '
                                                                                                                                  'których '
                                                                                                                                  'stoją.',
 'Zone of monsters': 'Strefa potworów',
 'maps': 'mapy'})
MSG_PL.update({'How many monsters {} in this box?': 'Ile potworów {} w tym prostokącie?',
 '{} monsters placed on walkable cells of the box': 'Postawiono {} potworów na polach do chodzenia w '
                                                    'prostokącie'})

PL.update({'Gallery page of several packs…': 'Strona-galeria kilku paczek…', 'Mod packs': 'Paczki modów'})
MSG_PL.update({'Saved {}: {} packs': 'Zapisano {}: paczek {}'})

PL.update({'Explorer: files you changed are marked with ✎ (compared with the .bak), and a gallery page for several mod packs.': 'Eksplorator: '
                                                                                                                      'pliki '
                                                                                                                      'zmienione '
                                                                                                                      'przez '
                                                                                                                      'Ciebie '
                                                                                                                      'są '
                                                                                                                      'oznaczone '
                                                                                                                      '✎ '
                                                                                                                      '(w '
                                                                                                                      'porównaniu '
                                                                                                                      'z '
                                                                                                                      '.bak), '
                                                                                                                      'oraz '
                                                                                                                      'strona-galeria '
                                                                                                                      'kilku '
                                                                                                                      'paczek '
                                                                                                                      'modów.',
 'Map for Unity now also brings the walk grid (a flat picture you can switch on) and empty objects where portals, monsters and NPCs of your server world stand.': 'Mapa '
                                                                                                                                                                  'do '
                                                                                                                                                                  'Unity '
                                                                                                                                                                  'ma '
                                                                                                                                                                  'teraz '
                                                                                                                                                                  'też '
                                                                                                                                                                  'siatkę '
                                                                                                                                                                  'pól '
                                                                                                                                                                  'do '
                                                                                                                                                                  'chodzenia '
                                                                                                                                                                  '(płaski '
                                                                                                                                                                  'obraz '
                                                                                                                                                                  'do '
                                                                                                                                                                  'włączenia) '
                                                                                                                                                                  'i '
                                                                                                                                                                  'puste '
                                                                                                                                                                  'obiekty '
                                                                                                                                                                  'tam, '
                                                                                                                                                                  'gdzie '
                                                                                                                                                                  'stoją '
                                                                                                                                                                  'portale, '
                                                                                                                                                                  'potwory '
                                                                                                                                                                  'i '
                                                                                                                                                                  'NPC '
                                                                                                                                                                  'Twojego '
                                                                                                                                                                  'świata '
                                                                                                                                                                  'serwera.'})
MSG_PL.update({'{} changed by you': 'zmienionych przez Ciebie: {}'})

PL.update({'Everything the client itself writes on buttons, in menus, windows and messages. Pick a text, change it below and press Apply; Save writes the file (the old one is kept as .bak). Keep the same {0}, %d and %s marks the original has - the game fills numbers and names in there.': 'Wszystko, '
                                                                                                                                                                                                                                                                                       'co '
                                                                                                                                                                                                                                                                                       'sam '
                                                                                                                                                                                                                                                                                       'klient '
                                                                                                                                                                                                                                                                                       'pisze '
                                                                                                                                                                                                                                                                                       'na '
                                                                                                                                                                                                                                                                                       'przyciskach, '
                                                                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                                                                       'menu, '
                                                                                                                                                                                                                                                                                       'oknach '
                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                       'komunikatach. '
                                                                                                                                                                                                                                                                                       'Wybierz '
                                                                                                                                                                                                                                                                                       'tekst, '
                                                                                                                                                                                                                                                                                       'zmień '
                                                                                                                                                                                                                                                                                       'go '
                                                                                                                                                                                                                                                                                       'na '
                                                                                                                                                                                                                                                                                       'dole '
                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                       'naciśnij '
                                                                                                                                                                                                                                                                                       'Zastosuj; '
                                                                                                                                                                                                                                                                                       'Zapisz '
                                                                                                                                                                                                                                                                                       'zapisuje '
                                                                                                                                                                                                                                                                                       'plik '
                                                                                                                                                                                                                                                                                       '(stary '
                                                                                                                                                                                                                                                                                       'zostaje '
                                                                                                                                                                                                                                                                                       'jako '
                                                                                                                                                                                                                                                                                       '.bak). '
                                                                                                                                                                                                                                                                                       'Zostaw '
                                                                                                                                                                                                                                                                                       'te '
                                                                                                                                                                                                                                                                                       'same '
                                                                                                                                                                                                                                                                                       'znaczniki '
                                                                                                                                                                                                                                                                                       '{0}, '
                                                                                                                                                                                                                                                                                       '%d '
                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                       '%s '
                                                                                                                                                                                                                                                                                       'co '
                                                                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                                                                       'oryginale '
                                                                                                                                                                                                                                                                                       '- '
                                                                                                                                                                                                                                                                                       'gra '
                                                                                                                                                                                                                                                                                       'wstawia '
                                                                                                                                                                                                                                                                                       'tam '
                                                                                                                                                                                                                                                                                       'liczby '
                                                                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                                                                       'nazwy.',
 'Find and replace': 'Znajdź i zamień',
 'Find and replace…': 'Znajdź i zamień…',
 'Find:': 'Znajdź:',
 'Fonts of the game': 'Czcionki gry',
 "Fonts of the game: put your own font in place of the game's (and back).": 'Czcionki gry: wstaw własną '
                                                                            'czcionkę w miejsce tej z gry (i '
                                                                            'z powrotem).',
 'Fonts of the game…': 'Czcionki gry…',
 'Maps: where players cannot get from the portals (cut-off cells, monsters and NPCs on blocked cells).': 'Mapy: '
                                                                                                         'gdzie '
                                                                                                         'gracze '
                                                                                                         'nie '
                                                                                                         'dojdą '
                                                                                                         'od '
                                                                                                         'portali '
                                                                                                         '(odcięte '
                                                                                                         'pola, '
                                                                                                         'potwory '
                                                                                                         'i '
                                                                                                         'NPC '
                                                                                                         'na '
                                                                                                         'zablokowanych '
                                                                                                         'polach).',
 'No NScliData file was found in the game folder.': 'W folderze gry nie ma pliku NScliData.',
 'Only texts still as in the other language': 'Tylko teksty takie same jak w drugim języku',
 'Original back': 'Przywróć oryginał',
 'Texts of the game window': 'Teksty okna gry',
 'Texts of the game window (buttons, menus, messages)…': 'Teksty okna gry (przyciski, menu, komunikaty)…',
 'Texts of the game window: every button, menu and message of the client, with a second language beside it, search, find and replace, and a check of the %d / %s marks.': 'Teksty '
                                                                                                                                                                          'okna '
                                                                                                                                                                          'gry: '
                                                                                                                                                                          'każdy '
                                                                                                                                                                          'przycisk, '
                                                                                                                                                                          'menu '
                                                                                                                                                                          'i '
                                                                                                                                                                          'komunikat '
                                                                                                                                                                          'klienta, '
                                                                                                                                                                          'z '
                                                                                                                                                                          'drugim '
                                                                                                                                                                          'językiem '
                                                                                                                                                                          'obok, '
                                                                                                                                                                          'wyszukiwaniem, '
                                                                                                                                                                          'znajdź '
                                                                                                                                                                          'i '
                                                                                                                                                                          'zamień '
                                                                                                                                                                          'oraz '
                                                                                                                                                                          'sprawdzeniem '
                                                                                                                                                                          'znaczników '
                                                                                                                                                                          '%d '
                                                                                                                                                                          '/ '
                                                                                                                                                                          '%s.',
 'The client writes its texts with these font files. Replace one with your own .ttf (it gets the same file name, the old one is kept as .bak). Pick a font that has every letter of your language. Close the game first.': 'Klient '
                                                                                                                                                                                                                           'pisze '
                                                                                                                                                                                                                           'teksty '
                                                                                                                                                                                                                           'tymi '
                                                                                                                                                                                                                           'plikami '
                                                                                                                                                                                                                           'czcionek. '
                                                                                                                                                                                                                           'Zastąp '
                                                                                                                                                                                                                           'któryś '
                                                                                                                                                                                                                           'własnym '
                                                                                                                                                                                                                           '.ttf '
                                                                                                                                                                                                                           '(dostanie '
                                                                                                                                                                                                                           'tę '
                                                                                                                                                                                                                           'samą '
                                                                                                                                                                                                                           'nazwę '
                                                                                                                                                                                                                           'pliku, '
                                                                                                                                                                                                                           'stary '
                                                                                                                                                                                                                           'zostaje '
                                                                                                                                                                                                                           'jako '
                                                                                                                                                                                                                           '.bak). '
                                                                                                                                                                                                                           'Wybierz '
                                                                                                                                                                                                                           'czcionkę, '
                                                                                                                                                                                                                           'która '
                                                                                                                                                                                                                           'ma '
                                                                                                                                                                                                                           'wszystkie '
                                                                                                                                                                                                                           'litery '
                                                                                                                                                                                                                           'Twojego '
                                                                                                                                                                                                                           'języka. '
                                                                                                                                                                                                                           'Najpierw '
                                                                                                                                                                                                                           'zamknij '
                                                                                                                                                                                                                           'grę.',
 'The game folder has no Fonts folder.': 'Folder gry nie ma folderu Fonts.',
 'Your font': 'Twoja czcionka',
 'beside it': 'obok'})
MSG_PL.update({'Replace “{}” with:': 'Zamień „{}” na:',
 'Replaced in {} texts - press Save to write the file.': 'Zamieniono w {} tekstach - naciśnij Zapisz, aby '
                                                         'zapisać plik.',
 'Some letters cannot be written in the {} file (it has its own code page). Use other letters.': 'Niektórych '
                                                                                                 'liter nie '
                                                                                                 'da się '
                                                                                                 'zapisać w '
                                                                                                 'pliku {} '
                                                                                                 '(ma własną '
                                                                                                 'stronę '
                                                                                                 'kodową). '
                                                                                                 'Użyj '
                                                                                                 'innych '
                                                                                                 'liter.',
 'Text {} in {}': 'Tekst {} w {}',
 'The new text does not have the same {0} / %d / %s marks as the old one. The game may show nonsense or crash there. Keep it anyway?': 'Nowy '
                                                                                                                                       'tekst '
                                                                                                                                       'nie '
                                                                                                                                       'ma '
                                                                                                                                       'tych '
                                                                                                                                       'samych '
                                                                                                                                       'znaczników '
                                                                                                                                       '{0} '
                                                                                                                                       '/ '
                                                                                                                                       '%d '
                                                                                                                                       '/ '
                                                                                                                                       '%s '
                                                                                                                                       'co '
                                                                                                                                       'stary. '
                                                                                                                                       'Gra '
                                                                                                                                       'może '
                                                                                                                                       'pokazać '
                                                                                                                                       'bzdury '
                                                                                                                                       'albo '
                                                                                                                                       'się '
                                                                                                                                       'wyłączyć. '
                                                                                                                                       'Zostawić '
                                                                                                                                       'mimo '
                                                                                                                                       'to?',
 '{} is the original again': '{} jest znowu oryginalna',
 '{} of {} texts': '{} z {} tekstów',
 '{} replaced - start the game to see it': 'Zastąpiono {} - uruchom grę, żeby zobaczyć'})

PL.update({'A short note (what you are about to change):': 'Krótka notatka (co zamierzasz zmienić):',
 'Are the files named by ITEM number (1234.png = the icon of item 1234)?\n\nNo = they are named by picture number, as in the Gallery.': 'Czy '
                                                                                                                                        'pliki '
                                                                                                                                        'są '
                                                                                                                                        'nazwane '
                                                                                                                                        'numerem '
                                                                                                                                        'PRZEDMIOTU '
                                                                                                                                        '(1234.png '
                                                                                                                                        '= '
                                                                                                                                        'ikona '
                                                                                                                                        'przedmiotu '
                                                                                                                                        '1234)?\n'
                                                                                                                                        '\n'
                                                                                                                                        'Nie '
                                                                                                                                        '= '
                                                                                                                                        'są '
                                                                                                                                        'nazwane '
                                                                                                                                        'numerem '
                                                                                                                                        'obrazka, '
                                                                                                                                        'jak '
                                                                                                                                        'w '
                                                                                                                                        'Galerii.',
 'At most how many texts now': 'Ile tekstów najwyżej teraz',
 'Change the colour of all pictures in the list…': 'Zmień kolor wszystkich obrazków z listy…',
 'Click a picture in the Gallery first (icons, textures - not sprites).': 'Najpierw kliknij obrazek w '
                                                                          'Galerii (ikony, tekstury - nie '
                                                                          "sprite'y).",
 'Colours': 'Kolory',
 'Colour…': 'Kolor…',
 'Columns': 'Kolumny',
 'Copies': 'Kopie',
 'Copies of the game files': 'Kopie plików gry',
 'Copies of the game files (before big changes)…': 'Kopie plików gry (przed dużymi zmianami)…',
 'Copy a box of the walk grid first.': 'Najpierw skopiuj prostokąt pól do chodzenia.',
 'Copy a whole set of records': 'Kopiuj cały zestaw rekordów',
 'Copy a whole set of records…': 'Kopiuj cały zestaw rekordów…',
 'Copy the walk grid of a box': 'Kopiuj pola do chodzenia z prostokąta',
 'Copy the walk grid of a box…': 'Kopiuj pola do chodzenia z prostokąta…',
 'Corners of the box in cells: x1 y1 x2 y2 (see the cell under the mouse on the map):': 'Rogi prostokąta w '
                                                                                        'polach: x1 y1 x2 y2 '
                                                                                        '(pole pod myszką '
                                                                                        'widać na mapie):',
 'Delete the copy': 'Usuń kopię',
 'Delete this copy?': 'Usunąć tę kopię?',
 'Draw': 'Rysuj',
 'Draw on the picture': 'Rysuj po obrazku',
 'Draw on the picture…': 'Rysuj po obrazku…',
 'Edit many records in a table': 'Edytuj wiele rekordów w tabeli',
 'Edit many records in a table…': 'Edytuj wiele rekordów w tabeli…',
 'Eraser': 'Gumka',
 'Every value keeps its distance from the usual monster of its level - a monster twice as tough as usual stays twice as tough at the new level.': 'Każda '
                                                                                                                                                  'wartość '
                                                                                                                                                  'zachowuje '
                                                                                                                                                  'odległość '
                                                                                                                                                  'od '
                                                                                                                                                  'zwykłego '
                                                                                                                                                  'potwora '
                                                                                                                                                  'swojego '
                                                                                                                                                  'poziomu '
                                                                                                                                                  '- '
                                                                                                                                                  'potwór '
                                                                                                                                                  'dwa '
                                                                                                                                                  'razy '
                                                                                                                                                  'mocniejszy '
                                                                                                                                                  'niż '
                                                                                                                                                  'zwykle '
                                                                                                                                                  'zostaje '
                                                                                                                                                  'dwa '
                                                                                                                                                  'razy '
                                                                                                                                                  'mocniejszy '
                                                                                                                                                  'na '
                                                                                                                                                  'nowym '
                                                                                                                                                  'poziomie.',
 'Fill': 'Wypełnij',
 'Find a tool': 'Znajdź narzędzie',
 'Find a tool…': 'Znajdź narzędzie…',
 'Find a tool…  (Ctrl + K)': 'Znajdź narzędzie…  (Ctrl + K)',
 'First new number': 'Pierwszy nowy numer',
 'Folder with your pictures (named by number)': 'Folder z Twoimi obrazkami (nazwanymi numerami)',
 'Fonts': 'Czcionki',
 'For example a new armour set: copy helmet, armour, gloves and boots at once. Every copy gets its own number and its own name in every language (the old name with a word swapped or something added). Your server must know the new numbers too.': 'Na '
                                                                                                                                                                                                                                                     'przykład '
                                                                                                                                                                                                                                                     'nowy '
                                                                                                                                                                                                                                                     'zestaw '
                                                                                                                                                                                                                                                     'zbroi: '
                                                                                                                                                                                                                                                     'kopiujesz '
                                                                                                                                                                                                                                                     'hełm, '
                                                                                                                                                                                                                                                     'zbroję, '
                                                                                                                                                                                                                                                     'rękawice '
                                                                                                                                                                                                                                                     'i '
                                                                                                                                                                                                                                                     'buty '
                                                                                                                                                                                                                                                     'naraz. '
                                                                                                                                                                                                                                                     'Każda '
                                                                                                                                                                                                                                                     'kopia '
                                                                                                                                                                                                                                                     'dostaje '
                                                                                                                                                                                                                                                     'własny '
                                                                                                                                                                                                                                                     'numer '
                                                                                                                                                                                                                                                     'i '
                                                                                                                                                                                                                                                     'własną '
                                                                                                                                                                                                                                                     'nazwę '
                                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                                     'każdym '
                                                                                                                                                                                                                                                     'języku '
                                                                                                                                                                                                                                                     '(stara '
                                                                                                                                                                                                                                                     'nazwa '
                                                                                                                                                                                                                                                     'z '
                                                                                                                                                                                                                                                     'zamienionym '
                                                                                                                                                                                                                                                     'słowem '
                                                                                                                                                                                                                                                     'albo '
                                                                                                                                                                                                                                                     'dopiskiem). '
                                                                                                                                                                                                                                                     'Twój '
                                                                                                                                                                                                                                                     'serwer '
                                                                                                                                                                                                                                                     'też '
                                                                                                                                                                                                                                                     'musi '
                                                                                                                                                                                                                                                     'znać '
                                                                                                                                                                                                                                                     'nowe '
                                                                                                                                                                                                                                                     'numery.',
 'History of the picked record…': 'Historia wybranego rekordu…',
 'In the names, swap the word': 'W nazwach zamień słowo',
 'Key': 'Klucz',
 'Left button draws, right button takes the colour under the mouse. Apply puts the picture back; Save writes the file.': 'Lewy '
                                                                                                                         'przycisk '
                                                                                                                         'rysuje, '
                                                                                                                         'prawy '
                                                                                                                         'pobiera '
                                                                                                                         'kolor '
                                                                                                                         'spod '
                                                                                                                         'myszki. '
                                                                                                                         'Zastosuj '
                                                                                                                         'wstawia '
                                                                                                                         'obrazek '
                                                                                                                         'z '
                                                                                                                         'powrotem; '
                                                                                                                         'Zapisz '
                                                                                                                         'zapisuje '
                                                                                                                         'plik.',
 'LibreTranslate address': 'Adres LibreTranslate',
 'Light colours': 'Jasne kolory',
 'Load the maps and open a map first (its light and fog are taken over).': 'Najpierw wczytaj mapy i otwórz '
                                                                           'mapę (jej światło i mgła zostaną '
                                                                           'przejęte).',
 'Make the copies': 'Zrób kopie',
 'Monster number:': 'Numer potwora:',
 'Mouse wheel (map)': 'Kółko myszy (mapa)',
 'Move a monster to another level': 'Przenieś potwora na inny poziom',
 'Move a monster to another level…': 'Przenieś potwora na inny poziom…',
 'My tools': 'Moje narzędzia',
 'Name:': 'Nazwa:',
 'New empty map': 'Nowa pusta mapa',
 'New empty map…': 'Nowa pusta mapa…',
 'New level:': 'Nowy poziom:',
 'No language file was found in the game folder.': 'W folderze gry nie ma pliku językowego.',
 'Not a mistake': 'To nie błąd',
 'Number of the new map:': 'Numer nowej mapy:',
 'Numbers to copy (4, 5, 10-12)': 'Numery do skopiowania (4, 5, 10-12)',
 'Open': 'Otwórz',
 'Open an archive in the Gallery and filter the pictures you want first.': 'Najpierw otwórz archiwum w '
                                                                           'Galerii i odfiltruj obrazki, '
                                                                           'które chcesz.',
 'Open an archive with pictures in the Gallery first (not sprites).': 'Najpierw otwórz w Galerii archiwum z '
                                                                      "obrazkami (nie sprite'y).",
 'Paste the walk grid': 'Wklej pola do chodzenia',
 'Paste the walk grid…': 'Wklej pola do chodzenia…',
 'Pencil': 'Ołówek',
 'Pick the game folder first.': 'Najpierw wybierz folder gry.',
 'Pick what to show, then double-click a number in the table and type the new value (Enter keeps it, Esc cancels). Nothing is written until you press Save.': 'Wybierz, '
                                                                                                                                                              'co '
                                                                                                                                                              'pokazać, '
                                                                                                                                                              'potem '
                                                                                                                                                              'kliknij '
                                                                                                                                                              'dwa '
                                                                                                                                                              'razy '
                                                                                                                                                              'liczbę '
                                                                                                                                                              'w '
                                                                                                                                                              'tabeli '
                                                                                                                                                              'i '
                                                                                                                                                              'wpisz '
                                                                                                                                                              'nową '
                                                                                                                                                              'wartość '
                                                                                                                                                              '(Enter '
                                                                                                                                                              'zatwierdza, '
                                                                                                                                                              'Esc '
                                                                                                                                                              'anuluje). '
                                                                                                                                                              'Nic '
                                                                                                                                                              'nie '
                                                                                                                                                              'jest '
                                                                                                                                                              'zapisane, '
                                                                                                                                                              'dopóki '
                                                                                                                                                              'nie '
                                                                                                                                                              'naciśniesz '
                                                                                                                                                              'Zapisz.',
 'Pictures': 'Obrazki',
 'Possible typos in the texts': 'Możliwe literówki w tekstach',
 'Possible typos in the texts…': 'Możliwe literówki w tekstach…',
 'Put the picked copy back': 'Przywróć wybraną kopię',
 'Replace many pictures from a folder…': 'Podmień wiele obrazków z folderu…',
 'Restart the program now to switch the colours? (Your window size and page stay.)': 'Uruchomić program od '
                                                                                     'nowa, żeby zmienić '
                                                                                     'kolory? (Rozmiar okna '
                                                                                     'i strona zostaną.)',
 'Service (deepl or libre)': 'Usługa (deepl albo libre)',
 'Size of the walk grid in cells (width x height):': 'Rozmiar siatki pól (szerokość x wysokość):',
 'Take a copy before a big change; put it back with one click if something goes wrong. Copied are the data and text files and every file you changed (the big picture and sprite files only when you changed them).': 'Zrób '
                                                                                                                                                                                                                      'kopię '
                                                                                                                                                                                                                      'przed '
                                                                                                                                                                                                                      'dużą '
                                                                                                                                                                                                                      'zmianą; '
                                                                                                                                                                                                                      'jeśli '
                                                                                                                                                                                                                      'coś '
                                                                                                                                                                                                                      'pójdzie '
                                                                                                                                                                                                                      'źle, '
                                                                                                                                                                                                                      'przywróć '
                                                                                                                                                                                                                      'ją '
                                                                                                                                                                                                                      'jednym '
                                                                                                                                                                                                                      'kliknięciem. '
                                                                                                                                                                                                                      'Kopiowane '
                                                                                                                                                                                                                      'są '
                                                                                                                                                                                                                      'pliki '
                                                                                                                                                                                                                      'danych '
                                                                                                                                                                                                                      'i '
                                                                                                                                                                                                                      'tekstów '
                                                                                                                                                                                                                      'oraz '
                                                                                                                                                                                                                      'każdy '
                                                                                                                                                                                                                      'plik, '
                                                                                                                                                                                                                      'który '
                                                                                                                                                                                                                      'zmieniłeś '
                                                                                                                                                                                                                      '(duże '
                                                                                                                                                                                                                      'pliki '
                                                                                                                                                                                                                      'obrazków '
                                                                                                                                                                                                                      'i '
                                                                                                                                                                                                                      "sprite'ów "
                                                                                                                                                                                                                      'tylko '
                                                                                                                                                                                                                      'wtedy, '
                                                                                                                                                                                                                      'gdy '
                                                                                                                                                                                                                      'je '
                                                                                                                                                                                                                      'zmieniłeś).',
 'Take a copy now…': 'Zrób kopię teraz…',
 'Test a pack on a copy of this client…': 'Przetestuj paczkę na kopii tego klienta…',
 'Test of the pack': 'Test paczki',
 'Texts that are still in English in another language get a machine translation. You need your own DeepL key (free plan: deepl.com/pro-api) or the address of a LibreTranslate server. The texts are sent to that service - nothing else. Marks like [n], %s and <pname> are kept. Check the result before you publish it.': 'Teksty, '
                                                                                                                                                                                                                                                                                                                             'które '
                                                                                                                                                                                                                                                                                                                             'w '
                                                                                                                                                                                                                                                                                                                             'innym '
                                                                                                                                                                                                                                                                                                                             'języku '
                                                                                                                                                                                                                                                                                                                             'są '
                                                                                                                                                                                                                                                                                                                             'wciąż '
                                                                                                                                                                                                                                                                                                                             'po '
                                                                                                                                                                                                                                                                                                                             'angielsku, '
                                                                                                                                                                                                                                                                                                                             'dostają '
                                                                                                                                                                                                                                                                                                                             'tłumaczenie '
                                                                                                                                                                                                                                                                                                                             'maszynowe. '
                                                                                                                                                                                                                                                                                                                             'Potrzebujesz '
                                                                                                                                                                                                                                                                                                                             'własnego '
                                                                                                                                                                                                                                                                                                                             'klucza '
                                                                                                                                                                                                                                                                                                                             'DeepL '
                                                                                                                                                                                                                                                                                                                             '(darmowy '
                                                                                                                                                                                                                                                                                                                             'plan: '
                                                                                                                                                                                                                                                                                                                             'deepl.com/pro-api) '
                                                                                                                                                                                                                                                                                                                             'albo '
                                                                                                                                                                                                                                                                                                                             'adresu '
                                                                                                                                                                                                                                                                                                                             'serwera '
                                                                                                                                                                                                                                                                                                                             'LibreTranslate. '
                                                                                                                                                                                                                                                                                                                             'Do '
                                                                                                                                                                                                                                                                                                                             'tej '
                                                                                                                                                                                                                                                                                                                             'usługi '
                                                                                                                                                                                                                                                                                                                             'wysyłane '
                                                                                                                                                                                                                                                                                                                             'są '
                                                                                                                                                                                                                                                                                                                             'same '
                                                                                                                                                                                                                                                                                                                             'teksty '
                                                                                                                                                                                                                                                                                                                             '- '
                                                                                                                                                                                                                                                                                                                             'nic '
                                                                                                                                                                                                                                                                                                                             'więcej. '
                                                                                                                                                                                                                                                                                                                             'Znaczniki '
                                                                                                                                                                                                                                                                                                                             'takie '
                                                                                                                                                                                                                                                                                                                             'jak '
                                                                                                                                                                                                                                                                                                                             '[n], '
                                                                                                                                                                                                                                                                                                                             '%s '
                                                                                                                                                                                                                                                                                                                             'i '
                                                                                                                                                                                                                                                                                                                             '<pname> '
                                                                                                                                                                                                                                                                                                                             'zostają. '
                                                                                                                                                                                                                                                                                                                             'Sprawdź '
                                                                                                                                                                                                                                                                                                                             'wynik, '
                                                                                                                                                                                                                                                                                                                             'zanim '
                                                                                                                                                                                                                                                                                                                             'go '
                                                                                                                                                                                                                                                                                                                             'opublikujesz.',
 'This monster number does not exist.': 'Nie ma potwora o tym numerze.',
 'Top left corner on this map: x y': 'Lewy górny róg na tej mapie: x y',
 'Translate': 'Tłumacz',
 'Translate automatically': 'Tłumacz automatycznie',
 'Translate automatically (DeepL / LibreTranslate)…': 'Tłumacz automatycznie (DeepL / LibreTranslate)…',
 'Turn clockwise by how many degrees? (90, 180 or 270) - objects, walk grid and all; a mirror image is not possible, the 3D models would be back to front.': 'O '
                                                                                                                                                             'ile '
                                                                                                                                                             'stopni '
                                                                                                                                                             'obrócić '
                                                                                                                                                             'w '
                                                                                                                                                             'prawo? '
                                                                                                                                                             '(90, '
                                                                                                                                                             '180 '
                                                                                                                                                             'albo '
                                                                                                                                                             '270) '
                                                                                                                                                             '- '
                                                                                                                                                             'obiekty, '
                                                                                                                                                             'pola '
                                                                                                                                                             'do '
                                                                                                                                                             'chodzenia, '
                                                                                                                                                             'wszystko; '
                                                                                                                                                             'lustrzane '
                                                                                                                                                             'odbicie '
                                                                                                                                                             'nie '
                                                                                                                                                             'jest '
                                                                                                                                                             'możliwe, '
                                                                                                                                                             'modele '
                                                                                                                                                             '3D '
                                                                                                                                                             'byłyby '
                                                                                                                                                             'odwrócone.',
 'Turn the whole map': 'Obróć całą mapę',
 'Turn the whole map…': 'Obróć całą mapę…',
 'Type a number.': 'Wpisz liczbę.',
 'Type a word (icon, map, text, monster…). Enter or a double click opens the tool; ★ pins it to the Start page.': 'Wpisz '
                                                                                                                  'słowo '
                                                                                                                  '(ikona, '
                                                                                                                  'mapa, '
                                                                                                                  'tekst, '
                                                                                                                  'potwór…). '
                                                                                                                  'Enter '
                                                                                                                  'albo '
                                                                                                                  'podwójne '
                                                                                                                  'kliknięcie '
                                                                                                                  'otwiera '
                                                                                                                  'narzędzie; '
                                                                                                                  '★ '
                                                                                                                  'przypina '
                                                                                                                  'je '
                                                                                                                  'do '
                                                                                                                  'strony '
                                                                                                                  'Start.',
 'Type the numbers to copy, for example 4, 5, 10-12.': 'Wpisz numery do skopiowania, np. 4, 5, 10-12.',
 'Use a free map number and a size from 4 to 2000 cells.': 'Użyj wolnego numeru mapy i rozmiaru od 4 do 2000 '
                                                           'pól.',
 'You have unsaved changes - they are lost when the copy is put back. Go on?': 'Masz niezapisane zmiany - '
                                                                               'przepadną po przywróceniu '
                                                                               'kopii. Kontynuować?',
 'and add at the end': 'i dopisz na końcu',
 'files': 'pliki',
 'for': 'na',
 'how often that one is': 'ile razy to drugie',
 'maybe meant': 'może chodziło o',
 'note': 'notatka',
 'only the first 3000': 'tylko pierwsze 3000',
 'record not taken over': 'rekord nie wszedł',
 'text not taken over': 'tekst nie wszedł',
 'value': 'wartość',
 'word': 'słowo',
 '★ Pin to Start / unpin': '★ Przypnij do Start / odepnij'})
MSG_PL.update({'All {} changes of the pack got into a copy of this client ({} files). Your own files were not touched.': 'Wszystkie '
                                                                                                           'zmiany '
                                                                                                           'paczki '
                                                                                                           '({}) '
                                                                                                           'weszły '
                                                                                                           'do '
                                                                                                           'kopii '
                                                                                                           'tego '
                                                                                                           'klienta '
                                                                                                           '(plików: '
                                                                                                           '{}). '
                                                                                                           'Twoje '
                                                                                                           'pliki '
                                                                                                           'nie '
                                                                                                           'zostały '
                                                                                                           'ruszone.',
 'Change the colour of all {} pictures now in the list? (Narrow the list with the filter box first.)': 'Zmienić '
                                                                                                       'kolor '
                                                                                                       'wszystkich '
                                                                                                       '{} '
                                                                                                       'obrazków '
                                                                                                       'z '
                                                                                                       'listy? '
                                                                                                       '(Najpierw '
                                                                                                       'zawęź '
                                                                                                       'listę '
                                                                                                       'filtrem.)',
 'Colour of {} pictures changed - press Save to write the file.': 'Zmieniono kolor {} obrazków - naciśnij '
                                                                  'Zapisz, aby zapisać plik.',
 'Copied {} x {} cells - open any map and paste them (objects: Copy / Paste)': 'Skopiowano {} x {} pól - '
                                                                               'otwórz dowolną mapę i wklej '
                                                                               '(obiekty: Kopiuj / Wklej)',
 'Copy taken: {} files': 'Kopia zrobiona: plików {}',
 'Empty map {} made ({} x {} cells, every cell walkable) - paste ground and objects from other maps, then Save': 'Zrobiono '
                                                                                                                 'pustą '
                                                                                                                 'mapę '
                                                                                                                 '{} '
                                                                                                                 '({} '
                                                                                                                 'x '
                                                                                                                 '{} '
                                                                                                                 'pól, '
                                                                                                                 'wszystkie '
                                                                                                                 'do '
                                                                                                                 'chodzenia) '
                                                                                                                 '- '
                                                                                                                 'wklej '
                                                                                                                 'teren '
                                                                                                                 'i '
                                                                                                                 'obiekty '
                                                                                                                 'z '
                                                                                                                 'innych '
                                                                                                                 'map, '
                                                                                                                 'potem '
                                                                                                                 'Zapisz',
 'Language {}: words that appear only once while a word one letter away appears many times. Many are real words (look through the list); “Not a mistake” hides a word for good.': 'Język '
                                                                                                                                                                                  '{}: '
                                                                                                                                                                                  'słowa, '
                                                                                                                                                                                  'które '
                                                                                                                                                                                  'występują '
                                                                                                                                                                                  'tylko '
                                                                                                                                                                                  'raz, '
                                                                                                                                                                                  'gdy '
                                                                                                                                                                                  'słowo '
                                                                                                                                                                                  'różniące '
                                                                                                                                                                                  'się '
                                                                                                                                                                                  'jedną '
                                                                                                                                                                                  'literą '
                                                                                                                                                                                  'występuje '
                                                                                                                                                                                  'wiele '
                                                                                                                                                                                  'razy. '
                                                                                                                                                                                  'Wiele '
                                                                                                                                                                                  'to '
                                                                                                                                                                                  'prawdziwe '
                                                                                                                                                                                  'słowa '
                                                                                                                                                                                  '(przejrzyj '
                                                                                                                                                                                  'listę); '
                                                                                                                                                                                  '„To '
                                                                                                                                                                                  'nie '
                                                                                                                                                                                  'błąd” '
                                                                                                                                                                                  'ukrywa '
                                                                                                                                                                                  'słowo '
                                                                                                                                                                                  'na '
                                                                                                                                                                                  'stałe.',
 'Map turned by {}°: {} objects and the walk grid - portals and monsters of your server must move too': 'Mapa '
                                                                                                        'obrócona '
                                                                                                        'o '
                                                                                                        '{}°: '
                                                                                                        'obiektów '
                                                                                                        '{} '
                                                                                                        'i '
                                                                                                        'pola '
                                                                                                        'do '
                                                                                                        'chodzenia '
                                                                                                        '- '
                                                                                                        'portale '
                                                                                                        'i '
                                                                                                        'potwory '
                                                                                                        'Twojego '
                                                                                                        'serwera '
                                                                                                        'też '
                                                                                                        'muszą '
                                                                                                        'się '
                                                                                                        'przesunąć',
 'Map {} moved': 'Mapa {} przesunięta',
 'Put back {} files - build the database again if you use it': 'Przywrócono plików: {} - zbuduj bazę jeszcze '
                                                               'raz, jeśli jej używasz',
 'Put back {} files from {}? Close the game first.': 'Przywrócić {} plików z {}? Najpierw zamknij grę.',
 'The service answered with an error.\n\n{}': 'Usługa odpowiedziała błędem.\n\n{}',
 'The test failed.\n\n{}': 'Test się nie udał.\n\n{}',
 'These numbers do not exist: {}': 'Te numery nie istnieją: {}',
 'only record {} of {}': 'tylko rekord {} z {}',
 '{} cells pasted - Ctrl + Z takes it back': 'Wklejono pól: {} - Ctrl + Z cofa',
 '{} copies made: ': 'Zrobiono kopii: {}: ',
 '{} of {} changes did not get into a copy of this client.': '{} z {} zmian nie weszło do kopii tego '
                                                             'klienta.',
 '{} of {} records shown': 'Pokazano {} z {} rekordów',
 '{} pictures replaced, {} files skipped': 'Podmieniono obrazków: {}, pominięto plików: {}',
 '{} texts translated - check them, then Save': 'Przetłumaczono tekstów: {} - sprawdź je, potem Zapisz'})

PL.update({'Copies of the game files before big changes, test a mod pack on a copy of your client, find a tool (Ctrl + K) and pin your tools to the Start page, light colours without closing the program yourself.': 'Kopie '
                                                                                                                                                                                                            'plików '
                                                                                                                                                                                                            'gry '
                                                                                                                                                                                                            'przed '
                                                                                                                                                                                                            'dużymi '
                                                                                                                                                                                                            'zmianami, '
                                                                                                                                                                                                            'test '
                                                                                                                                                                                                            'paczki '
                                                                                                                                                                                                            'modów '
                                                                                                                                                                                                            'na '
                                                                                                                                                                                                            'kopii '
                                                                                                                                                                                                            'klienta, '
                                                                                                                                                                                                            'wyszukiwarka '
                                                                                                                                                                                                            'narzędzi '
                                                                                                                                                                                                            '(Ctrl '
                                                                                                                                                                                                            '+ '
                                                                                                                                                                                                            'K) '
                                                                                                                                                                                                            'i '
                                                                                                                                                                                                            'przypinanie '
                                                                                                                                                                                                            'narzędzi '
                                                                                                                                                                                                            'do '
                                                                                                                                                                                                            'strony '
                                                                                                                                                                                                            'Start, '
                                                                                                                                                                                                            'jasne '
                                                                                                                                                                                                            'kolory '
                                                                                                                                                                                                            'bez '
                                                                                                                                                                                                            'ręcznego '
                                                                                                                                                                                                            'zamykania '
                                                                                                                                                                                                            'programu.',
 'Edit many records in a table, copy a whole set of records at once (new numbers and names in every language), move a monster to another level, history of one record.': 'Edycja '
                                                                                                                                                                         'wielu '
                                                                                                                                                                         'rekordów '
                                                                                                                                                                         'w '
                                                                                                                                                                         'tabeli, '
                                                                                                                                                                         'kopiowanie '
                                                                                                                                                                         'całego '
                                                                                                                                                                         'zestawu '
                                                                                                                                                                         'rekordów '
                                                                                                                                                                         'naraz '
                                                                                                                                                                         '(nowe '
                                                                                                                                                                         'numery '
                                                                                                                                                                         'i '
                                                                                                                                                                         'nazwy '
                                                                                                                                                                         'w '
                                                                                                                                                                         'każdym '
                                                                                                                                                                         'języku), '
                                                                                                                                                                         'przeniesienie '
                                                                                                                                                                         'potwora '
                                                                                                                                                                         'na '
                                                                                                                                                                         'inny '
                                                                                                                                                                         'poziom, '
                                                                                                                                                                         'historia '
                                                                                                                                                                         'jednego '
                                                                                                                                                                         'rekordu.',
 'Maps: turn a whole map, a new empty map, copy the walk grid between maps.': 'Mapy: obrót całej mapy, nowa '
                                                                              'pusta mapa, kopiowanie pól do '
                                                                              'chodzenia między mapami.',
 'Pictures: draw on a picture, replace many pictures from a folder, change the colour of many pictures at once.': 'Obrazki: '
                                                                                                                  'rysowanie '
                                                                                                                  'po '
                                                                                                                  'obrazku, '
                                                                                                                  'podmiana '
                                                                                                                  'wielu '
                                                                                                                  'obrazków '
                                                                                                                  'z '
                                                                                                                  'folderu, '
                                                                                                                  'zmiana '
                                                                                                                  'koloru '
                                                                                                                  'wielu '
                                                                                                                  'obrazków '
                                                                                                                  'naraz.',
 'Possible typos in the texts, automatic translation with DeepL or LibreTranslate (your own key), texts of the game window in the glossary checks.': 'Możliwe '
                                                                                                                                                     'literówki '
                                                                                                                                                     'w '
                                                                                                                                                     'tekstach, '
                                                                                                                                                     'automatyczne '
                                                                                                                                                     'tłumaczenie '
                                                                                                                                                     'przez '
                                                                                                                                                     'DeepL '
                                                                                                                                                     'albo '
                                                                                                                                                     'LibreTranslate '
                                                                                                                                                     '(własny '
                                                                                                                                                     'klucz), '
                                                                                                                                                     'teksty '
                                                                                                                                                     'okna '
                                                                                                                                                     'gry '
                                                                                                                                                     'w '
                                                                                                                                                     'sprawdzaniu '
                                                                                                                                                     'słowniczkiem.'})
MSG_PL.update({'The page is written.\n\nCheck code of this pack:\n{}\n\nPublish the code next to the download so players can compare it.': 'Strona '
                                                                                                                             'zapisana.\n'
                                                                                                                             '\n'
                                                                                                                             'Kod '
                                                                                                                             'sprawdzający '
                                                                                                                             'tej '
                                                                                                                             'paczki:\n'
                                                                                                                             '{}\n'
                                                                                                                             '\n'
                                                                                                                             'Opublikuj '
                                                                                                                             'go '
                                                                                                                             'obok '
                                                                                                                             'pliku '
                                                                                                                             'do '
                                                                                                                             'pobrania, '
                                                                                                                             'żeby '
                                                                                                                             'gracze '
                                                                                                                             'mogli '
                                                                                                                             'porównać.'})

PL.update({'A skill against monsters': 'Umiejętność przeciw potworom',
 'A skill against monsters…': 'Umiejętność przeciw potworom…',
 'Bringing': 'Przyniesienie',
 'Bringing: monster that drops the item': 'Przyniesienie: potwór, który dropi przedmiot',
 'Circle': 'Koło',
 'Dialog number:': 'Numer dialogu:',
 'Download the new version and put it in place now? The program closes and starts again by itself (unsaved changes: save them first).': 'Pobrać '
                                                                                                                                        'nową '
                                                                                                                                        'wersję '
                                                                                                                                        'i '
                                                                                                                                        'wstawić '
                                                                                                                                        'ją '
                                                                                                                                        'teraz? '
                                                                                                                                        'Program '
                                                                                                                                        'sam '
                                                                                                                                        'się '
                                                                                                                                        'zamknie '
                                                                                                                                        'i '
                                                                                                                                        'uruchomi '
                                                                                                                                        'od '
                                                                                                                                        'nowa '
                                                                                                                                        '(niezapisane '
                                                                                                                                        'zmiany: '
                                                                                                                                        'najpierw '
                                                                                                                                        'je '
                                                                                                                                        'zapisz).',
 'Every box is a page of the dialog; arrows are buttons that open another page. Other buttons (shop, server action) are listed in the box. Scroll with the wheel, drag with the right button.': 'Każde '
                                                                                                                                                                                                'pole '
                                                                                                                                                                                                'to '
                                                                                                                                                                                                'strona '
                                                                                                                                                                                                'dialogu; '
                                                                                                                                                                                                'strzałki '
                                                                                                                                                                                                'to '
                                                                                                                                                                                                'przyciski '
                                                                                                                                                                                                'otwierające '
                                                                                                                                                                                                'inną '
                                                                                                                                                                                                'stronę. '
                                                                                                                                                                                                'Inne '
                                                                                                                                                                                                'przyciski '
                                                                                                                                                                                                '(sklep, '
                                                                                                                                                                                                'akcja '
                                                                                                                                                                                                'serwera) '
                                                                                                                                                                                                'są '
                                                                                                                                                                                                'wypisane '
                                                                                                                                                                                                'w '
                                                                                                                                                                                                'polu. '
                                                                                                                                                                                                'Przewijaj '
                                                                                                                                                                                                'kółkiem, '
                                                                                                                                                                                                'przesuwaj '
                                                                                                                                                                                                'prawym '
                                                                                                                                                                                                'przyciskiem.',
 'Frames from a GIF animation…': 'Klatki z animacji GIF…',
 'Free': 'Dowolnie',
 'How many': 'Ile',
 'How many hits a character needs with a normal attack and with the skill, for the monsters around its level. The skill counts with its extra attack (effect “Changes attack power”); upgrades, buffs, elements and critical hits are left out - a rough comparison, not the exact number of your server.': 'Ile '
                                                                                                                                                                                                                                                                                                            'uderzeń '
                                                                                                                                                                                                                                                                                                            'potrzebuje '
                                                                                                                                                                                                                                                                                                            'postać '
                                                                                                                                                                                                                                                                                                            'zwykłym '
                                                                                                                                                                                                                                                                                                            'atakiem '
                                                                                                                                                                                                                                                                                                            'i '
                                                                                                                                                                                                                                                                                                            'umiejętnością '
                                                                                                                                                                                                                                                                                                            'na '
                                                                                                                                                                                                                                                                                                            'potwory '
                                                                                                                                                                                                                                                                                                            'w '
                                                                                                                                                                                                                                                                                                            'okolicy '
                                                                                                                                                                                                                                                                                                            'swojego '
                                                                                                                                                                                                                                                                                                            'poziomu. '
                                                                                                                                                                                                                                                                                                            'Umiejętność '
                                                                                                                                                                                                                                                                                                            'liczy '
                                                                                                                                                                                                                                                                                                            'się '
                                                                                                                                                                                                                                                                                                            'z '
                                                                                                                                                                                                                                                                                                            'dodatkowym '
                                                                                                                                                                                                                                                                                                            'atakiem '
                                                                                                                                                                                                                                                                                                            '(efekt '
                                                                                                                                                                                                                                                                                                            '„Zmienia '
                                                                                                                                                                                                                                                                                                            'siłę '
                                                                                                                                                                                                                                                                                                            'ataku”); '
                                                                                                                                                                                                                                                                                                            'ulepszenia, '
                                                                                                                                                                                                                                                                                                            'buffy, '
                                                                                                                                                                                                                                                                                                            'żywioły '
                                                                                                                                                                                                                                                                                                            'i '
                                                                                                                                                                                                                                                                                                            'trafienia '
                                                                                                                                                                                                                                                                                                            'krytyczne '
                                                                                                                                                                                                                                                                                                            'są '
                                                                                                                                                                                                                                                                                                            'pominięte '
                                                                                                                                                                                                                                                                                                            '- '
                                                                                                                                                                                                                                                                                                            'to '
                                                                                                                                                                                                                                                                                                            'przybliżone '
                                                                                                                                                                                                                                                                                                            'porównanie, '
                                                                                                                                                                                                                                                                                                            'nie '
                                                                                                                                                                                                                                                                                                            'dokładna '
                                                                                                                                                                                                                                                                                                            'liczba '
                                                                                                                                                                                                                                                                                                            'z '
                                                                                                                                                                                                                                                                                                            'Twojego '
                                                                                                                                                                                                                                                                                                            'serwera.',
 'Hunting': 'Polowanie',
 'Hunting: kill a number of one monster. Bringing: bring a number of an item (that a monster drops). The quest is copied from one of the same kind in the game, so the client shows it right. Your server must know the new quest too.': 'Polowanie: '
                                                                                                                                                                                                                                         'zabij '
                                                                                                                                                                                                                                         'określoną '
                                                                                                                                                                                                                                         'liczbę '
                                                                                                                                                                                                                                         'jednego '
                                                                                                                                                                                                                                         'potwora. '
                                                                                                                                                                                                                                         'Przyniesienie: '
                                                                                                                                                                                                                                         'przynieś '
                                                                                                                                                                                                                                         'określoną '
                                                                                                                                                                                                                                         'liczbę '
                                                                                                                                                                                                                                         'przedmiotu '
                                                                                                                                                                                                                                         '(który '
                                                                                                                                                                                                                                         'dropi '
                                                                                                                                                                                                                                         'potwór). '
                                                                                                                                                                                                                                         'Quest '
                                                                                                                                                                                                                                         'jest '
                                                                                                                                                                                                                                         'kopią '
                                                                                                                                                                                                                                         'questa '
                                                                                                                                                                                                                                         'tego '
                                                                                                                                                                                                                                         'samego '
                                                                                                                                                                                                                                         'rodzaju '
                                                                                                                                                                                                                                         'z '
                                                                                                                                                                                                                                         'gry, '
                                                                                                                                                                                                                                         'więc '
                                                                                                                                                                                                                                         'klient '
                                                                                                                                                                                                                                         'pokaże '
                                                                                                                                                                                                                                         'go '
                                                                                                                                                                                                                                         'poprawnie. '
                                                                                                                                                                                                                                         'Twój '
                                                                                                                                                                                                                                         'serwer '
                                                                                                                                                                                                                                         'też '
                                                                                                                                                                                                                                         'musi '
                                                                                                                                                                                                                                         'znać '
                                                                                                                                                                                                                                         'nowy '
                                                                                                                                                                                                                                         'quest.',
 'Items whose shop price is more than 5 times above or below the usual price of the same kind and level. Pick the rows you agree with and press “Use the suggested price”.': 'Przedmioty, '
                                                                                                                                                                             'których '
                                                                                                                                                                             'cena '
                                                                                                                                                                             'w '
                                                                                                                                                                             'sklepie '
                                                                                                                                                                             'jest '
                                                                                                                                                                             'ponad '
                                                                                                                                                                             '5 '
                                                                                                                                                                             'razy '
                                                                                                                                                                             'wyższa '
                                                                                                                                                                             'albo '
                                                                                                                                                                             'niższa '
                                                                                                                                                                             'niż '
                                                                                                                                                                             'zwykła '
                                                                                                                                                                             'cena '
                                                                                                                                                                             'tego '
                                                                                                                                                                             'samego '
                                                                                                                                                                             'rodzaju '
                                                                                                                                                                             'i '
                                                                                                                                                                             'poziomu. '
                                                                                                                                                                             'Zaznacz '
                                                                                                                                                                             'wiersze, '
                                                                                                                                                                             'z '
                                                                                                                                                                             'którymi '
                                                                                                                                                                             'się '
                                                                                                                                                                             'zgadzasz, '
                                                                                                                                                                             'i '
                                                                                                                                                                             'naciśnij '
                                                                                                                                                                             '„Użyj '
                                                                                                                                                                             'proponowanej '
                                                                                                                                                                             'ceny”.',
 'Line': 'Linia',
 'Looks like monster number': 'Wygląda jak potwór numer',
 'Make the monster': 'Zrób potwora',
 'Make the quest': 'Zrób questa',
 'Monster number (empty = next free)': 'Numer potwora (puste = następny wolny)',
 'Monster number (hunting) or item number (bringing)': 'Numer potwora (polowanie) albo przedmiotu '
                                                       '(przyniesienie)',
 'NPC dialog as a tree': 'Dialog NPC jako drzewko',
 'NPC dialog as a tree…': 'Dialog NPC jako drzewko…',
 'New monster': 'Nowy potwór',
 'New monster step by step': 'Nowy potwór krok po kroku',
 'New monster step by step…': 'Nowy potwór krok po kroku…',
 'New quest': 'Nowy quest',
 'New quest step by step': 'Nowy quest krok po kroku',
 'New quest step by step…': 'Nowy quest krok po kroku…',
 'Pick one or more items, monsters, skills, buffs or quests in the Database list first.': 'Najpierw zaznacz '
                                                                                          'w Bazie danych '
                                                                                          'jeden lub więcej '
                                                                                          'przedmiotów, '
                                                                                          'potworów, '
                                                                                          'umiejętności, '
                                                                                          'buffów albo '
                                                                                          'questów.',
 'Prices': 'Ceny',
 'Prices that stand out': 'Ceny, które odstają',
 'Prices that stand out (with suggestions)…': 'Ceny, które odstają (z propozycjami)…',
 'Prize numbers (empty = as the model quest)': 'Numery nagród (puste = jak w queście wzorze)',
 'Quest number (empty = next free)': 'Numer questa (puste = następny wolny)',
 'Record file': 'Plik z rekordami',
 'Rectangle': 'Prostokąt',
 'Save the picked records to a file (to give away)…': 'Zapisz wybrane rekordy do pliku (do oddania)…',
 'Shape': 'Kształt',
 'Simple mode on / off…': 'Tryb prosty (włącz / wyłącz)…',
 'Skill number': 'Numer umiejętności',
 'Take records in from a file…': 'Wczytaj rekordy z pliku…',
 'Task (what the player reads, e.g. Hunt 12 foxes!)': 'Zadanie (co czyta gracz, np. Upoluj 12 lisów!)',
 'The new monster looks and moves like the one you pick, gets its strength for the level you give (like the usual monster of that level) and its own name in every language. Drops: one per line - item number, chance in %, amount.': 'Nowy '
                                                                                                                                                                                                                                       'potwór '
                                                                                                                                                                                                                                       'wygląda '
                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                       'rusza '
                                                                                                                                                                                                                                       'się '
                                                                                                                                                                                                                                       'jak '
                                                                                                                                                                                                                                       'ten, '
                                                                                                                                                                                                                                       'którego '
                                                                                                                                                                                                                                       'wybierzesz, '
                                                                                                                                                                                                                                       'dostaje '
                                                                                                                                                                                                                                       'siłę '
                                                                                                                                                                                                                                       'na '
                                                                                                                                                                                                                                       'podany '
                                                                                                                                                                                                                                       'poziom '
                                                                                                                                                                                                                                       '(jak '
                                                                                                                                                                                                                                       'zwykły '
                                                                                                                                                                                                                                       'potwór '
                                                                                                                                                                                                                                       'tego '
                                                                                                                                                                                                                                       'poziomu) '
                                                                                                                                                                                                                                       'i '
                                                                                                                                                                                                                                       'własną '
                                                                                                                                                                                                                                       'nazwę '
                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                       'każdym '
                                                                                                                                                                                                                                       'języku. '
                                                                                                                                                                                                                                       'Dropy: '
                                                                                                                                                                                                                                       'jeden '
                                                                                                                                                                                                                                       'na '
                                                                                                                                                                                                                                       'linię '
                                                                                                                                                                                                                                       '- '
                                                                                                                                                                                                                                       'numer '
                                                                                                                                                                                                                                       'przedmiotu, '
                                                                                                                                                                                                                                       'szansa '
                                                                                                                                                                                                                                       'w '
                                                                                                                                                                                                                                       '%, '
                                                                                                                                                                                                                                       'ilość.',
 'Title (the quest line, above the task)': 'Tytuł (linia questów, nad zadaniem)',
 'Type a skill number (or pick a skill in the Database first).': 'Wpisz numer umiejętności (albo najpierw '
                                                                 'zaznacz ją w Bazie danych).',
 'Update': 'Aktualizacja',
 'Use the suggested price': 'Użyj proponowanej ceny',
 'What to do': 'Co zrobić',
 'You have unsaved changes - they are lost. Go on?': 'Masz niezapisane zmiany - przepadną. Kontynuować?',
 'Your animation (GIF)': 'Twoja animacja (GIF)',
 'hits with the skill': 'uderzenia umiejętnością',
 'normal hits': 'zwykłe uderzenia',
 'server action': 'akcja serwera',
 'suggested': 'proponowana'})
MSG_PL.update({'Check the numbers.\n\n{}': 'Sprawdź liczby.\n\n{}',
 'Dialog {} does not exist.': 'Dialog {} nie istnieje.',
 'Saved {}: {} records with their texts': 'Zapisano {}: rekordów z tekstami: {}',
 'Simple mode is off: every page and tool is back.': 'Tryb prosty wyłączony: wszystkie strony i narzędzia '
                                                     'wróciły.',
 'Simple mode is on: fewer pages and a short Tools menu (Find a tool still finds everything).': 'Tryb prosty '
                                                                                                'włączony: '
                                                                                                'mniej stron '
                                                                                                'i krótkie '
                                                                                                'menu '
                                                                                                'narzędzi '
                                                                                                '(„Znajdź '
                                                                                                'narzędzie” '
                                                                                                'dalej '
                                                                                                'znajduje '
                                                                                                'wszystko).',
 'The new version could not be downloaded.\n\n{}': 'Nie udało się pobrać nowej wersji.\n\n{}',
 'cell {}, {}': 'pole {}, {}',
 'page {}': 'strona {}',
 '{} has number {}, which is taken in this client. Give it the free number {}? (No = replace yours)': '{} ma '
                                                                                                      'numer '
                                                                                                      '{}, '
                                                                                                      'który '
                                                                                                      'jest '
                                                                                                      'zajęty '
                                                                                                      'w tym '
                                                                                                      'kliencie. '
                                                                                                      'Dać '
                                                                                                      'mu '
                                                                                                      'wolny '
                                                                                                      'numer '
                                                                                                      '{}? '
                                                                                                      '(Nie '
                                                                                                      '= '
                                                                                                      'zastąp '
                                                                                                      'Twój)',
 '{} prices changed - press Save to write the file': 'Zmieniono cen: {} - naciśnij Zapisz, aby zapisać plik',
 '{} records taken in - press Save to write the files': 'Wczytano rekordów: {} - naciśnij Zapisz, aby '
                                                        'zapisać pliki',
 '{}: extra attack {}, MP {}, cooldown {} s': '{}: dodatkowy atak {}, MP {}, odnowienie {} s'})

PL.update({'A skill against monsters, prices that stand out with a suggested price, NPC dialogs as a tree.': 'Umiejętność '
                                                                                                   'przeciw '
                                                                                                   'potworom, '
                                                                                                   'odstające '
                                                                                                   'ceny z '
                                                                                                   'proponowaną '
                                                                                                   'ceną, '
                                                                                                   'dialogi '
                                                                                                   'NPC jako '
                                                                                                   'drzewko.',
 'Animation from a GIF, a Windows installer, update with one click, the database builds twice as fast, the map picture three times.': 'Animacja '
                                                                                                                                      'z '
                                                                                                                                      'GIF-a, '
                                                                                                                                      'instalator '
                                                                                                                                      'Windows, '
                                                                                                                                      'aktualizacja '
                                                                                                                                      'jednym '
                                                                                                                                      'kliknięciem, '
                                                                                                                                      'baza '
                                                                                                                                      'buduje '
                                                                                                                                      'się '
                                                                                                                                      'dwa '
                                                                                                                                      'razy '
                                                                                                                                      'szybciej, '
                                                                                                                                      'obraz '
                                                                                                                                      'mapy '
                                                                                                                                      'trzy '
                                                                                                                                      'razy.',
 'Maps: brush up to 30 cells, rectangle, circle and line, and the cell under the mouse always shown.': 'Mapy: '
                                                                                                       'pędzel '
                                                                                                       'do '
                                                                                                       '30 '
                                                                                                       'pól, '
                                                                                                       'prostokąt, '
                                                                                                       'koło '
                                                                                                       'i '
                                                                                                       'linia, '
                                                                                                       'a '
                                                                                                       'numer '
                                                                                                       'pola '
                                                                                                       'pod '
                                                                                                       'myszką '
                                                                                                       'zawsze '
                                                                                                       'widać.',
 'New quest and new monster step by step, records saved to a file to give to somebody (text numbers fit themselves in).': 'Nowy '
                                                                                                                          'quest '
                                                                                                                          'i '
                                                                                                                          'nowy '
                                                                                                                          'potwór '
                                                                                                                          'krok '
                                                                                                                          'po '
                                                                                                                          'kroku, '
                                                                                                                          'rekordy '
                                                                                                                          'zapisane '
                                                                                                                          'do '
                                                                                                                          'pliku '
                                                                                                                          'do '
                                                                                                                          'oddania '
                                                                                                                          'komuś '
                                                                                                                          '(numery '
                                                                                                                          'tekstów '
                                                                                                                          'dopasowują '
                                                                                                                          'się '
                                                                                                                          'same).',
 'Simple mode with fewer buttons, and a guide in Polish on the project page.': 'Tryb prosty z mniejszą '
                                                                               'liczbą przycisków i '
                                                                               'instrukcja po polsku na '
                                                                               'stronie projektu.'})
MSG_PL.update({})

PL.update({'Changes': 'Zmiany',
 'Check the whole game…': 'Sprawdź całą grę…',
 'Everything you changed or added (compared with the .bak files) is checked like a player meets it: names and descriptions in every language, icons, prices, drops, prizes, where monsters stand, new maps. Double-click a row to open it.': 'Wszystko, '
                                                                                                                                                                                                                                             'co '
                                                                                                                                                                                                                                             'zmieniłeś '
                                                                                                                                                                                                                                             'albo '
                                                                                                                                                                                                                                             'dodałeś '
                                                                                                                                                                                                                                             '(w '
                                                                                                                                                                                                                                             'porównaniu '
                                                                                                                                                                                                                                             'z '
                                                                                                                                                                                                                                             'plikami '
                                                                                                                                                                                                                                             '.bak), '
                                                                                                                                                                                                                                             'jest '
                                                                                                                                                                                                                                             'sprawdzane '
                                                                                                                                                                                                                                             'tak, '
                                                                                                                                                                                                                                             'jak '
                                                                                                                                                                                                                                             'spotka '
                                                                                                                                                                                                                                             'to '
                                                                                                                                                                                                                                             'gracz: '
                                                                                                                                                                                                                                             'nazwy '
                                                                                                                                                                                                                                             'i '
                                                                                                                                                                                                                                             'opisy '
                                                                                                                                                                                                                                             'w '
                                                                                                                                                                                                                                             'każdym '
                                                                                                                                                                                                                                             'języku, '
                                                                                                                                                                                                                                             'ikony, '
                                                                                                                                                                                                                                             'ceny, '
                                                                                                                                                                                                                                             'dropy, '
                                                                                                                                                                                                                                             'nagrody, '
                                                                                                                                                                                                                                             'gdzie '
                                                                                                                                                                                                                                             'stoją '
                                                                                                                                                                                                                                             'potwory, '
                                                                                                                                                                                                                                             'nowe '
                                                                                                                                                                                                                                             'mapy. '
                                                                                                                                                                                                                                             'Kliknij '
                                                                                                                                                                                                                                             'dwa '
                                                                                                                                                                                                                                             'razy '
                                                                                                                                                                                                                                             'wiersz, '
                                                                                                                                                                                                                                             'żeby '
                                                                                                                                                                                                                                             'go '
                                                                                                                                                                                                                                             'otworzyć.',
 'Fix what can be fixed': 'Napraw, co się da',
 'Game versions': 'Wersje gry',
 'Game versions (what an update changed)…': 'Wersje gry (co zmieniła aktualizacja)…',
 'Is my mod ready?': 'Czy mój mod jest gotowy?',
 'Is my mod ready?…': 'Czy mój mod jest gotowy?…',
 'Keep a version first, then compare.': 'Najpierw zachowaj wersję, potem porównaj.',
 'Keep this game version now': 'Zachowaj teraz tę wersję gry',
 'List of my changes (for players)…': 'Lista moich zmian (dla graczy)…',
 'List of my changes…': 'Lista moich zmian…',
 'No drops': 'Brak dropów',
 'No price': 'Brak ceny',
 'No prize': 'Brak nagrody',
 'No walkable cells': 'Brak pól do chodzenia',
 'No way in': 'Brak wejścia',
 'Not ready: fix the red rows first.': 'Nie gotowy: najpierw popraw czerwone wiersze.',
 'Not translated': 'Nieprzetłumaczone',
 'Nothing changed yet (no .bak files, or they are the same as the game files).': 'Jeszcze nic nie zmieniono '
                                                                                 '(brak plików .bak albo są '
                                                                                 'takie same jak pliki gry).',
 'Page for the team (HTML)…': 'Strona dla ekipy (HTML)…',
 'Ready, with warnings to look at.': 'Gotowy, z ostrzeżeniami do przejrzenia.',
 'Ready.': 'Gotowy.',
 'Stands nowhere': 'Nigdzie nie stoi',
 'Text too long': 'Za długi tekst',
 'The data and text files of the game are kept after every update (and when you press Keep). Compare any two: what the update added, changed or took away, and where it touched something you changed yourself.': 'Pliki '
                                                                                                                                                                                                                  'danych '
                                                                                                                                                                                                                  'i '
                                                                                                                                                                                                                  'tekstów '
                                                                                                                                                                                                                  'gry '
                                                                                                                                                                                                                  'są '
                                                                                                                                                                                                                  'zachowywane '
                                                                                                                                                                                                                  'po '
                                                                                                                                                                                                                  'każdej '
                                                                                                                                                                                                                  'aktualizacji '
                                                                                                                                                                                                                  '(i '
                                                                                                                                                                                                                  'gdy '
                                                                                                                                                                                                                  'naciśniesz '
                                                                                                                                                                                                                  'Zachowaj). '
                                                                                                                                                                                                                  'Porównaj '
                                                                                                                                                                                                                  'dowolne '
                                                                                                                                                                                                                  'dwie: '
                                                                                                                                                                                                                  'co '
                                                                                                                                                                                                                  'aktualizacja '
                                                                                                                                                                                                                  'dodała, '
                                                                                                                                                                                                                  'zmieniła '
                                                                                                                                                                                                                  'albo '
                                                                                                                                                                                                                  'zabrała '
                                                                                                                                                                                                                  'i '
                                                                                                                                                                                                                  'gdzie '
                                                                                                                                                                                                                  'dotknęła '
                                                                                                                                                                                                                  'czegoś, '
                                                                                                                                                                                                                  'co '
                                                                                                                                                                                                                  'sam '
                                                                                                                                                                                                                  'zmieniłeś.',
 'This version is kept already.': 'Ta wersja jest już zachowana.',
 'Wrong goal': 'Zły cel',
 'added': 'dodane',
 'can be fixed': 'da się naprawić',
 'drops nothing': 'nic nie dropi',
 'every cell is blocked': 'każde pole jest zablokowane',
 'first start': 'pierwsze uruchomienie',
 'gives no prize': 'nie daje nagrody',
 'kept by hand': 'zachowana ręcznie',
 'modified': 'zmienione',
 'newer': 'nowsza',
 'no map of the server world uses it': 'żadna mapa świata serwera go nie używa',
 'no name': 'brak nazwy',
 'no portal of the server world leads here': 'żaden portal świata serwera tu nie prowadzi',
 'older': 'starsza',
 'taken away': 'usunięte',
 'the INDEX or VNUM line is damaged': 'linia INDEX albo VNUM jest uszkodzona',
 'the game files now': 'pliki gry teraz',
 'you changed it too': 'Ty też to zmieniłeś'})
MSG_PL.update({'Game version kept ({})': 'Zachowano wersję gry ({})',
 'Game version kept for later comparisons ({})': 'Zachowano wersję gry do późniejszych porównań ({})',
 'drop chance {} %': 'szansa dropu {} %',
 'drops item {}, which does not exist': 'dropi przedmiot {}, którego nie ma',
 'hunts monster {}, which does not exist': 'poluje na potwora {}, którego nie ma',
 'icon {} is not in NSipData': 'ikony {} nie ma w NSipData',
 'level {} to {}': 'poziom od {} do {}',
 'next quest {} does not exist': 'następny quest {} nie istnieje',
 'no description in {}': 'brak opisu w {}',
 'no name in {}': 'brak nazwy w {}',
 'price {} - shops give it away or cannot sell it': 'cena {} - sklepy dadzą go za darmo albo nie sprzedadzą',
 'the name has {} letters (more than {} may not fit)': 'nazwa ma {} liter (więcej niż {} może się nie '
                                                       'zmieścić)',
 'the {} description has {} letters': 'opis {} ma {} liter',
 'the {} name is still “{}”': 'nazwa {} to wciąż „{}”',
 'wants item {}, which does not exist': 'chce przedmiotu {}, którego nie ma',
 '{} new, {} changed, {} taken away': 'nowych: {}, zmienionych: {}, usuniętych: {}',
 '{} problems fixed - press Save to write the files': 'Naprawiono problemów: {} - naciśnij Zapisz, aby '
                                                      'zapisać pliki',
 '{}: {} new, {} changed': '{}: nowe {}, zmienione {}'})

PL.update({'Game versions: the game files are kept after every update; compare any two and see where an update touched your own changes.': 'Wersje '
                                                                                                                                 'gry: '
                                                                                                                                 'pliki '
                                                                                                                                 'gry '
                                                                                                                                 'są '
                                                                                                                                 'zachowywane '
                                                                                                                                 'po '
                                                                                                                                 'każdej '
                                                                                                                                 'aktualizacji; '
                                                                                                                                 'porównaj '
                                                                                                                                 'dowolne '
                                                                                                                                 'dwie '
                                                                                                                                 'i '
                                                                                                                                 'zobacz, '
                                                                                                                                 'gdzie '
                                                                                                                                 'aktualizacja '
                                                                                                                                 'dotknęła '
                                                                                                                                 'Twoich '
                                                                                                                                 'zmian.',
 'Is my mod ready?: everything you changed is checked like a player meets it (names in every language, icons, prices, drops, prizes, monsters, maps), with fixes and a page for the team.': 'Czy '
                                                                                                                                                                                            'mój '
                                                                                                                                                                                            'mod '
                                                                                                                                                                                            'jest '
                                                                                                                                                                                            'gotowy?: '
                                                                                                                                                                                            'wszystko, '
                                                                                                                                                                                            'co '
                                                                                                                                                                                            'zmieniłeś, '
                                                                                                                                                                                            'jest '
                                                                                                                                                                                            'sprawdzane '
                                                                                                                                                                                            'tak, '
                                                                                                                                                                                            'jak '
                                                                                                                                                                                            'spotka '
                                                                                                                                                                                            'to '
                                                                                                                                                                                            'gracz '
                                                                                                                                                                                            '(nazwy '
                                                                                                                                                                                            'w '
                                                                                                                                                                                            'każdym '
                                                                                                                                                                                            'języku, '
                                                                                                                                                                                            'ikony, '
                                                                                                                                                                                            'ceny, '
                                                                                                                                                                                            'dropy, '
                                                                                                                                                                                            'nagrody, '
                                                                                                                                                                                            'potwory, '
                                                                                                                                                                                            'mapy), '
                                                                                                                                                                                            'z '
                                                                                                                                                                                            'naprawą '
                                                                                                                                                                                            'i '
                                                                                                                                                                                            'stroną '
                                                                                                                                                                                            'dla '
                                                                                                                                                                                            'ekipy.',
 'List of your changes for players, made by itself.': 'Lista Twoich zmian dla graczy, robiona sama.'})
MSG_PL.update({})

PL.update({'1 day': '1 dzień',
 '3 days': '3 dni',
 '30 days': '30 dni',
 '7 days': '7 dni',
 'A fight against a monster': 'Walka z potworem',
 'A fight against a monster…': 'Walka z potworem…',
 "A rough estimate of both sides: base attack of the class plus the weapon against the monster's defence, and the monster's damage against the armour. No upgrades, skills, elements, dodging or critical hits - use it to compare.": 'Przybliżenie '
                                                                                                                                                                                                                                      'dla '
                                                                                                                                                                                                                                      'obu '
                                                                                                                                                                                                                                      'stron: '
                                                                                                                                                                                                                                      'atak '
                                                                                                                                                                                                                                      'podstawowy '
                                                                                                                                                                                                                                      'klasy '
                                                                                                                                                                                                                                      'plus '
                                                                                                                                                                                                                                      'broń '
                                                                                                                                                                                                                                      'przeciw '
                                                                                                                                                                                                                                      'obronie '
                                                                                                                                                                                                                                      'potwora '
                                                                                                                                                                                                                                      'i '
                                                                                                                                                                                                                                      'obrażenia '
                                                                                                                                                                                                                                      'potwora '
                                                                                                                                                                                                                                      'przeciw '
                                                                                                                                                                                                                                      'zbroi. '
                                                                                                                                                                                                                                      'Bez '
                                                                                                                                                                                                                                      'ulepszeń, '
                                                                                                                                                                                                                                      'umiejętności, '
                                                                                                                                                                                                                                      'żywiołów, '
                                                                                                                                                                                                                                      'uników '
                                                                                                                                                                                                                                      'i '
                                                                                                                                                                                                                                      'trafień '
                                                                                                                                                                                                                                      'krytycznych '
                                                                                                                                                                                                                                      '- '
                                                                                                                                                                                                                                      'używaj '
                                                                                                                                                                                                                                      'do '
                                                                                                                                                                                                                                      'porównań.',
 'A stronger copy with its own number and name. The numbers say how many times more it has than the monster it comes from. Drops: one per line - item number, chance in %, amount.': 'Mocniejsza '
                                                                                                                                                                                     'kopia '
                                                                                                                                                                                     'z '
                                                                                                                                                                                     'własnym '
                                                                                                                                                                                     'numerem '
                                                                                                                                                                                     'i '
                                                                                                                                                                                     'nazwą. '
                                                                                                                                                                                     'Liczby '
                                                                                                                                                                                     'mówią, '
                                                                                                                                                                                     'ile '
                                                                                                                                                                                     'razy '
                                                                                                                                                                                     'więcej '
                                                                                                                                                                                     'ma '
                                                                                                                                                                                     'niż '
                                                                                                                                                                                     'potwór, '
                                                                                                                                                                                     'z '
                                                                                                                                                                                     'którego '
                                                                                                                                                                                     'powstaje. '
                                                                                                                                                                                     'Dropy: '
                                                                                                                                                                                     'jeden '
                                                                                                                                                                                     'w '
                                                                                                                                                                                     'linii '
                                                                                                                                                                                     '- '
                                                                                                                                                                                     'numer '
                                                                                                                                                                                     'przedmiotu, '
                                                                                                                                                                                     'szansa '
                                                                                                                                                                                     'w '
                                                                                                                                                                                     '%, '
                                                                                                                                                                                     'ilość.',
 'An item at +0 to +10': 'Przedmiot od +0 do +10',
 'An item at +0 to +10…': 'Przedmiot od +0 do +10…',
 'Armour (item number)': 'Zbroja (numer przedmiotu)',
 'Attack or defence of a weapon or armour at every upgrade, with the percentages open servers commonly use (+10 = 200 % more). Your server may use others.': 'Atak '
                                                                                                                                                             'albo '
                                                                                                                                                             'obrona '
                                                                                                                                                             'broni '
                                                                                                                                                             'lub '
                                                                                                                                                             'zbroi '
                                                                                                                                                             'na '
                                                                                                                                                             'każdym '
                                                                                                                                                             'ulepszeniu, '
                                                                                                                                                             'z '
                                                                                                                                                             'procentami '
                                                                                                                                                             'używanymi '
                                                                                                                                                             'zwykle '
                                                                                                                                                             'przez '
                                                                                                                                                             'otwarte '
                                                                                                                                                             'serwery '
                                                                                                                                                             '(+10 '
                                                                                                                                                             '= '
                                                                                                                                                             'o '
                                                                                                                                                             '200 '
                                                                                                                                                             '% '
                                                                                                                                                             'więcej). '
                                                                                                                                                             'Twój '
                                                                                                                                                             'serwer '
                                                                                                                                                             'może '
                                                                                                                                                             'mieć '
                                                                                                                                                             'inne.',
 'Boss from a monster': 'Boss z potwora',
 'Boss from a monster…': 'Boss z potwora…',
 'Box': 'Skrzynka',
 'Box (item number)': 'Skrzynka (numer przedmiotu)',
 'Chance of one drop everywhere': 'Szansa jednego dropu u wszystkich',
 'Chance of one drop everywhere…': 'Szansa jednego dropu u wszystkich…',
 'Change one item in the drops of all monsters at once. The levels limit which monsters are touched (empty = all).': 'Zmień '
                                                                                                                     'jeden '
                                                                                                                     'przedmiot '
                                                                                                                     'w '
                                                                                                                     'dropach '
                                                                                                                     'wszystkich '
                                                                                                                     'potworów '
                                                                                                                     'naraz. '
                                                                                                                     'Poziomy '
                                                                                                                     'ograniczają, '
                                                                                                                     'które '
                                                                                                                     'potwory '
                                                                                                                     'się '
                                                                                                                     'zmienią '
                                                                                                                     '(puste '
                                                                                                                     '= '
                                                                                                                     'wszystkie).',
 'Change the drops': 'Zmień dropy',
 'Check my mod and the game': 'Sprawdź mój mod i grę',
 'Check the numbers in the form.': 'Sprawdź liczby w formularzu.',
 'Compared with the usual (middle) monster of the same level: 1 × = usual, 3 × = three times as strong. Bosses are left out; guards, pets and event monsters are often odd on purpose.': 'W '
                                                                                                                                                                                         'porównaniu '
                                                                                                                                                                                         'ze '
                                                                                                                                                                                         'zwykłym '
                                                                                                                                                                                         '(środkowym) '
                                                                                                                                                                                         'potworem '
                                                                                                                                                                                         'tego '
                                                                                                                                                                                         'samego '
                                                                                                                                                                                         'poziomu: '
                                                                                                                                                                                         '1 '
                                                                                                                                                                                         '× '
                                                                                                                                                                                         '= '
                                                                                                                                                                                         'zwykły, '
                                                                                                                                                                                         '3 '
                                                                                                                                                                                         '× '
                                                                                                                                                                                         '= '
                                                                                                                                                                                         'trzy '
                                                                                                                                                                                         'razy '
                                                                                                                                                                                         'mocniejszy. '
                                                                                                                                                                                         'Bossy '
                                                                                                                                                                                         'są '
                                                                                                                                                                                         'pominięte; '
                                                                                                                                                                                         'strażnicy, '
                                                                                                                                                                                         'zwierzaki '
                                                                                                                                                                                         'i '
                                                                                                                                                                                         'potwory '
                                                                                                                                                                                         'z '
                                                                                                                                                                                         'eventów '
                                                                                                                                                                                         'często '
                                                                                                                                                                                         'są '
                                                                                                                                                                                         'dziwne '
                                                                                                                                                                                         'celowo.',
 'Copy item number': 'Kopiuj przedmiot numer',
 'Copy monster number': 'Kopiuj potwora numer',
 'Copy the values': 'Kopiuj wartości',
 'Copy values from one item to many': 'Kopiuj wartości z jednego przedmiotu na wiele',
 'Copy values from one item to many…': 'Kopiuj wartości z jednego przedmiotu na wiele…',
 'Costume for 1, 7, 30 days and for ever': 'Kostium na 1, 7, 30 dni i na stałe',
 'Costume for 1, 7, 30 days and for ever…': 'Kostium na 1, 7, 30 dni i na stałe…',
 'Costume hat': 'Czapka do kostiumu',
 'Costume suit': 'Kostium',
 'Damage': 'Obrażenia',
 'Damage ×': 'Obrażenia ×',
 'Defence ×': 'Obrona ×',
 'First level': 'Pierwszy poziom',
 'From item number': 'Z przedmiotu numer',
 'Give it to monsters of these levels (%)': 'Daj potworom z tych poziomów (%)',
 'Give the marked ones usual values': 'Daj zaznaczonym zwykłe wartości',
 'Gives back SP points': 'Oddaje punkty SP',
 'HP ×': 'HP ×',
 'Highest level': 'Najwyższy poziom',
 'Item card': 'Karta przedmiotu',
 'Item card (picture to show)': 'Karta przedmiotu (obrazek do pokazania)',
 'Item card (picture to show)…': 'Karta przedmiotu (obrazek do pokazania)…',
 'Items that lack something': 'Przedmioty, którym czegoś brakuje',
 'Items that lack something…': 'Przedmioty, którym czegoś brakuje…',
 'Items without a name, description, icon or price (only items that can be sold need a price). The game itself has many unused ones. Click a column title to sort.': 'Przedmioty '
                                                                                                                                                                     'bez '
                                                                                                                                                                     'nazwy, '
                                                                                                                                                                     'opisu, '
                                                                                                                                                                     'ikony '
                                                                                                                                                                     'albo '
                                                                                                                                                                     'ceny '
                                                                                                                                                                     '(ceny '
                                                                                                                                                                     'potrzebują '
                                                                                                                                                                     'tylko '
                                                                                                                                                                     'te, '
                                                                                                                                                                     'które '
                                                                                                                                                                     'można '
                                                                                                                                                                     'sprzedać). '
                                                                                                                                                                     'Sama '
                                                                                                                                                                     'gra '
                                                                                                                                                                     'ma '
                                                                                                                                                                     'dużo '
                                                                                                                                                                     'nieużywanych. '
                                                                                                                                                                     'Kliknij '
                                                                                                                                                                     'tytuł '
                                                                                                                                                                     'kolumny, '
                                                                                                                                                                     'żeby '
                                                                                                                                                                     'posortować.',
 'Items: a series for many levels, costumes for 1 / 7 / 30 days, copying values, +0 to +10, what is missing, and a card as a picture to show.': 'Przedmioty: '
                                                                                                                                                'seria '
                                                                                                                                                'na '
                                                                                                                                                'wiele '
                                                                                                                                                'poziomów, '
                                                                                                                                                'kostiumy '
                                                                                                                                                'na '
                                                                                                                                                '1 '
                                                                                                                                                '/ '
                                                                                                                                                '7 '
                                                                                                                                                '/ '
                                                                                                                                                '30 '
                                                                                                                                                'dni, '
                                                                                                                                                'kopiowanie '
                                                                                                                                                'wartości, '
                                                                                                                                                '+0 '
                                                                                                                                                'do '
                                                                                                                                                '+10, '
                                                                                                                                                'czego '
                                                                                                                                                'brakuje '
                                                                                                                                                'i '
                                                                                                                                                'karta '
                                                                                                                                                'jako '
                                                                                                                                                'obrazek '
                                                                                                                                                'do '
                                                                                                                                                'pokazania.',
 'Last level': 'Ostatni poziom',
 'Levels go from 1 to 255, and at most 100 items at once.': 'Poziomy są od 1 do 255, najwyżej 100 '
                                                            'przedmiotów naraz.',
 'Lowest level': 'Najniższy poziom',
 'Make and change': 'Tworzenie i zmiany',
 'Make the boss': 'Zrób bossa',
 'Make the costumes': 'Zrób kostiumy',
 'Make the items': 'Zrób przedmioty',
 'Monster level from': 'Poziom potwora od',
 'Monster level to': 'Poziom potwora do',
 'Monsters and maps': 'Potwory i mapy',
 'Monsters that drop it and the maps they stand on. Per hour = the most you can get if every monster dies the moment it comes back; it needs the server world.': 'Potwory, '
                                                                                                                                                                 'które '
                                                                                                                                                                 'to '
                                                                                                                                                                 'dropią, '
                                                                                                                                                                 'i '
                                                                                                                                                                 'mapy, '
                                                                                                                                                                 'na '
                                                                                                                                                                 'których '
                                                                                                                                                                 'stoją. '
                                                                                                                                                                 'Na '
                                                                                                                                                                 'godzinę '
                                                                                                                                                                 '= '
                                                                                                                                                                 'najwięcej, '
                                                                                                                                                                 'ile '
                                                                                                                                                                 'można '
                                                                                                                                                                 'zdobyć, '
                                                                                                                                                                 'gdy '
                                                                                                                                                                 'każdy '
                                                                                                                                                                 'potwór '
                                                                                                                                                                 'ginie '
                                                                                                                                                                 'zaraz '
                                                                                                                                                                 'po '
                                                                                                                                                                 'odrodzeniu; '
                                                                                                                                                                 'potrzebny '
                                                                                                                                                                 'jest '
                                                                                                                                                                 'świat '
                                                                                                                                                                 'serwera.',
 'Monsters too strong or too weak': 'Potwory za mocne albo za słabe',
 'Monsters too strong or too weak…': 'Potwory za mocne albo za słabe…',
 'Monsters: bosses, a whole map moved to a level, a fight, too strong or too weak ones, their skills, one drop everywhere, where to farm and XP per hour.': 'Potwory: '
                                                                                                                                                            'bossy, '
                                                                                                                                                            'cała '
                                                                                                                                                            'mapa '
                                                                                                                                                            'na '
                                                                                                                                                            'wybrany '
                                                                                                                                                            'poziom, '
                                                                                                                                                            'walka, '
                                                                                                                                                            'za '
                                                                                                                                                            'mocne '
                                                                                                                                                            'i '
                                                                                                                                                            'za '
                                                                                                                                                            'słabe, '
                                                                                                                                                            'umiejętności, '
                                                                                                                                                            'jeden '
                                                                                                                                                            'drop '
                                                                                                                                                            'u '
                                                                                                                                                            'wszystkich, '
                                                                                                                                                            'gdzie '
                                                                                                                                                            'zdobyć '
                                                                                                                                                            'przedmiot '
                                                                                                                                                            'i '
                                                                                                                                                            'XP '
                                                                                                                                                            'na '
                                                                                                                                                            'godzinę.',
 'Move all monsters of a map to a level': 'Wszystkie potwory z mapy na wybrany poziom',
 'Move all monsters of a map to a level…': 'Wszystkie potwory z mapy na wybrany poziom…',
 'Move the monsters': 'Przenieś potwory',
 'Multiply the chance by': 'Pomnóż szansę przez',
 'Name of the boss': 'Nazwa bossa',
 'New name (empty = the old one)': 'Nowa nazwa (puste = stara)',
 'Numbers': 'Liczby',
 "One skill per line: skill number, chance in %. A third number of the game's file is kept as it is. At most five.": 'Jedna '
                                                                                                                     'umiejętność '
                                                                                                                     'w '
                                                                                                                     'linii: '
                                                                                                                     'numer '
                                                                                                                     'umiejętności, '
                                                                                                                     'szansa '
                                                                                                                     'w '
                                                                                                                     '%. '
                                                                                                                     'Trzecia '
                                                                                                                     'liczba '
                                                                                                                     'z '
                                                                                                                     'pliku '
                                                                                                                     'gry '
                                                                                                                     'zostaje '
                                                                                                                     'bez '
                                                                                                                     'zmian. '
                                                                                                                     'Najwyżej '
                                                                                                                     'pięć.',
 'Open 1000 for a test': 'Otwórz 1000 na próbę',
 'Overviews and pages': 'Zestawienia i strony',
 'Own copies for monsters that also stand on other maps': 'Osobne kopie potworów, które stoją też na innych '
                                                          'mapach',
 'Pick a costume, hat, weapon skin or wings: you get one copy for each time you tick, with the time in the name in every language. The time runs from the moment the player puts it on.': 'Wybierz '
                                                                                                                                                                                          'kostium, '
                                                                                                                                                                                          'czapkę, '
                                                                                                                                                                                          'skórkę '
                                                                                                                                                                                          'broni '
                                                                                                                                                                                          'albo '
                                                                                                                                                                                          'skrzydła: '
                                                                                                                                                                                          'dostaniesz '
                                                                                                                                                                                          'po '
                                                                                                                                                                                          'jednej '
                                                                                                                                                                                          'kopii '
                                                                                                                                                                                          'na '
                                                                                                                                                                                          'każdy '
                                                                                                                                                                                          'zaznaczony '
                                                                                                                                                                                          'czas, '
                                                                                                                                                                                          'z '
                                                                                                                                                                                          'czasem '
                                                                                                                                                                                          'w '
                                                                                                                                                                                          'nazwie '
                                                                                                                                                                                          'w '
                                                                                                                                                                                          'każdym '
                                                                                                                                                                                          'języku. '
                                                                                                                                                                                          'Czas '
                                                                                                                                                                                          'biegnie '
                                                                                                                                                                                          'od '
                                                                                                                                                                                          'chwili, '
                                                                                                                                                                                          'gdy '
                                                                                                                                                                                          'gracz '
                                                                                                                                                                                          'to '
                                                                                                                                                                                          'założy.',
 'Pick an item in the database first.': 'Najpierw wybierz przedmiot w bazie danych.',
 'Pick one weapon, armour or accessory: you get copies for other levels. Their values grow with the level like the other items of the same slot and class. In the name, {name} is the old name, {level} the level and {n} the position.': 'Wybierz '
                                                                                                                                                                                                                                          'jedną '
                                                                                                                                                                                                                                          'broń, '
                                                                                                                                                                                                                                          'zbroję '
                                                                                                                                                                                                                                          'albo '
                                                                                                                                                                                                                                          'dodatek: '
                                                                                                                                                                                                                                          'dostaniesz '
                                                                                                                                                                                                                                          'kopie '
                                                                                                                                                                                                                                          'na '
                                                                                                                                                                                                                                          'inne '
                                                                                                                                                                                                                                          'poziomy. '
                                                                                                                                                                                                                                          'Ich '
                                                                                                                                                                                                                                          'wartości '
                                                                                                                                                                                                                                          'rosną '
                                                                                                                                                                                                                                          'z '
                                                                                                                                                                                                                                          'poziomem '
                                                                                                                                                                                                                                          'tak '
                                                                                                                                                                                                                                          'jak '
                                                                                                                                                                                                                                          'u '
                                                                                                                                                                                                                                          'innych '
                                                                                                                                                                                                                                          'przedmiotów '
                                                                                                                                                                                                                                          'tego '
                                                                                                                                                                                                                                          'samego '
                                                                                                                                                                                                                                          'miejsca '
                                                                                                                                                                                                                                          'i '
                                                                                                                                                                                                                                          'klasy. '
                                                                                                                                                                                                                                          'W '
                                                                                                                                                                                                                                          'nazwie '
                                                                                                                                                                                                                                          '{name} '
                                                                                                                                                                                                                                          'to '
                                                                                                                                                                                                                                          'stara '
                                                                                                                                                                                                                                          'nazwa, '
                                                                                                                                                                                                                                          '{level} '
                                                                                                                                                                                                                                          'poziom, '
                                                                                                                                                                                                                                          'a '
                                                                                                                                                                                                                                          '{n} '
                                                                                                                                                                                                                                          'numer '
                                                                                                                                                                                                                                          'kolejny.',
 'Save as PNG': 'Zapisz jako PNG',
 'Save the box': 'Zapisz skrzynkę',
 'Series of items for many levels': 'Seria przedmiotów na wiele poziomów',
 'Series of items for many levels…': 'Seria przedmiotów na wiele poziomów…',
 'Set the chance to (%)': 'Ustaw szansę na (%)',
 'Show first': 'Najpierw pokaż',
 'Show the values': 'Pokaż wartości',
 'Skills of a monster': 'Umiejętności potwora',
 'Skills of a monster…': 'Umiejętności potwora…',
 'Take it out of all drops': 'Usuń ze wszystkich dropów',
 'Texts and fonts of the game window': 'Teksty i czcionki okna gry',
 'The Tools menu is sorted into groups, with a search at the top.': 'Menu Narzędzia jest podzielone na '
                                                                    'grupy, z wyszukiwarką na górze.',
 'The card opens in your browser - press the button under it to save the picture.': 'Karta otwiera się w '
                                                                                    'przeglądarce - naciśnij '
                                                                                    'przycisk pod nią, żeby '
                                                                                    'zapisać obrazek.',
 "The game files do not say where monsters stand. Import your server's SQL file first or place monsters: Tools → Server world.": 'Pliki '
                                                                                                                                 'gry '
                                                                                                                                 'nie '
                                                                                                                                 'mówią, '
                                                                                                                                 'gdzie '
                                                                                                                                 'stoją '
                                                                                                                                 'potwory. '
                                                                                                                                 'Najpierw '
                                                                                                                                 'wczytaj '
                                                                                                                                 'plik '
                                                                                                                                 'SQL '
                                                                                                                                 'swojego '
                                                                                                                                 'serwera '
                                                                                                                                 'albo '
                                                                                                                                 'ustaw '
                                                                                                                                 'potwory: '
                                                                                                                                 'Narzędzia '
                                                                                                                                 '→ '
                                                                                                                                 'Świat '
                                                                                                                                 'serwera.',
 'The game files hold no box contents - the server decides. Write one prize per line:  chance : item number amount.  Join items that are given together with + .  Opening gives exactly one line; the chances need not add up to 100. It is kept in the server world and goes into its SQL export.': 'W '
                                                                                                                                                                                                                                                                                                     'plikach '
                                                                                                                                                                                                                                                                                                     'gry '
                                                                                                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                                                                                                     'ma '
                                                                                                                                                                                                                                                                                                     'zawartości '
                                                                                                                                                                                                                                                                                                     'skrzynek '
                                                                                                                                                                                                                                                                                                     '- '
                                                                                                                                                                                                                                                                                                     'decyduje '
                                                                                                                                                                                                                                                                                                     'serwer. '
                                                                                                                                                                                                                                                                                                     'Pisz '
                                                                                                                                                                                                                                                                                                     'jedną '
                                                                                                                                                                                                                                                                                                     'nagrodę '
                                                                                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                                                                                     'linii:  '
                                                                                                                                                                                                                                                                                                     'szansa '
                                                                                                                                                                                                                                                                                                     ': '
                                                                                                                                                                                                                                                                                                     'numer '
                                                                                                                                                                                                                                                                                                     'przedmiotu '
                                                                                                                                                                                                                                                                                                     'ilość.  '
                                                                                                                                                                                                                                                                                                     'Przedmioty '
                                                                                                                                                                                                                                                                                                     'dawane '
                                                                                                                                                                                                                                                                                                     'razem '
                                                                                                                                                                                                                                                                                                     'połącz '
                                                                                                                                                                                                                                                                                                     'znakiem '
                                                                                                                                                                                                                                                                                                     '+ '
                                                                                                                                                                                                                                                                                                     '.  '
                                                                                                                                                                                                                                                                                                     'Otwarcie '
                                                                                                                                                                                                                                                                                                     'daje '
                                                                                                                                                                                                                                                                                                     'dokładnie '
                                                                                                                                                                                                                                                                                                     'jedną '
                                                                                                                                                                                                                                                                                                     'linię; '
                                                                                                                                                                                                                                                                                                     'szanse '
                                                                                                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                                                                                                     'muszą '
                                                                                                                                                                                                                                                                                                     'dawać '
                                                                                                                                                                                                                                                                                                     'razem '
                                                                                                                                                                                                                                                                                                     '100. '
                                                                                                                                                                                                                                                                                                     'Zapisuje '
                                                                                                                                                                                                                                                                                                     'się '
                                                                                                                                                                                                                                                                                                     'to '
                                                                                                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                                                                                                     'świecie '
                                                                                                                                                                                                                                                                                                     'serwera '
                                                                                                                                                                                                                                                                                                     'i '
                                                                                                                                                                                                                                                                                                     'trafia '
                                                                                                                                                                                                                                                                                                     'do '
                                                                                                                                                                                                                                                                                                     'jego '
                                                                                                                                                                                                                                                                                                     'eksportu '
                                                                                                                                                                                                                                                                                                     'SQL.',
 'The lowest level must be at least 1 and not above the highest.': 'Najniższy poziom musi być co najmniej 1 '
                                                                   'i nie wyższy niż najwyższy.',
 'The most an hour can give when every monster dies the moment it comes back - real players get a part of it, but the maps can be compared. Loot = shop price of the drops; server rates are not counted.': 'Najwięcej, '
                                                                                                                                                                                                            'ile '
                                                                                                                                                                                                            'może '
                                                                                                                                                                                                            'dać '
                                                                                                                                                                                                            'godzina, '
                                                                                                                                                                                                            'gdy '
                                                                                                                                                                                                            'każdy '
                                                                                                                                                                                                            'potwór '
                                                                                                                                                                                                            'ginie '
                                                                                                                                                                                                            'zaraz '
                                                                                                                                                                                                            'po '
                                                                                                                                                                                                            'odrodzeniu '
                                                                                                                                                                                                            '- '
                                                                                                                                                                                                            'gracze '
                                                                                                                                                                                                            'dostaną '
                                                                                                                                                                                                            'z '
                                                                                                                                                                                                            'tego '
                                                                                                                                                                                                            'część, '
                                                                                                                                                                                                            'ale '
                                                                                                                                                                                                            'mapy '
                                                                                                                                                                                                            'da '
                                                                                                                                                                                                            'się '
                                                                                                                                                                                                            'porównać. '
                                                                                                                                                                                                            'Łup '
                                                                                                                                                                                                            '= '
                                                                                                                                                                                                            'cena '
                                                                                                                                                                                                            'dropów '
                                                                                                                                                                                                            'w '
                                                                                                                                                                                                            'sklepie; '
                                                                                                                                                                                                            'mnożniki '
                                                                                                                                                                                                            'serwera '
                                                                                                                                                                                                            'nie '
                                                                                                                                                                                                            'są '
                                                                                                                                                                                                            'liczone.',
 'The number must be above 0.': 'Liczba musi być większa od 0.',
 'The weakest monster of the map gets the first level, the strongest the last, the others fall in between. Every monster stays as tough for its level as it was.': 'Najsłabszy '
                                                                                                                                                                   'potwór '
                                                                                                                                                                   'mapy '
                                                                                                                                                                   'dostaje '
                                                                                                                                                                   'najniższy '
                                                                                                                                                                   'poziom, '
                                                                                                                                                                   'najmocniejszy '
                                                                                                                                                                   'najwyższy, '
                                                                                                                                                                   'reszta '
                                                                                                                                                                   'wypada '
                                                                                                                                                                   'pomiędzy. '
                                                                                                                                                                   'Każdy '
                                                                                                                                                                   'potwór '
                                                                                                                                                                   'zostaje '
                                                                                                                                                                   'tak '
                                                                                                                                                                   'samo '
                                                                                                                                                                   'mocny '
                                                                                                                                                                   'jak '
                                                                                                                                                                   'na '
                                                                                                                                                                   'swój '
                                                                                                                                                                   'poziom.',
 'This item has no level or no attack and defence values, so there is nothing to grow.': 'Ten przedmiot nie '
                                                                                         'ma poziomu albo '
                                                                                         'ataku i obrony, '
                                                                                         'więc nie ma co '
                                                                                         'rosnąć.',
 'This item is not a costume, costume hat, weapon skin or wings.': 'Ten przedmiot nie jest kostiumem, '
                                                                   'czapką, skórką broni ani skrzydłami.',
 'Tick the values to copy. Items that do not have a value (a potion has no attack) keep theirs.': 'Zaznacz '
                                                                                                  'wartości '
                                                                                                  'do '
                                                                                                  'skopiowania. '
                                                                                                  'Przedmioty, '
                                                                                                  'które '
                                                                                                  'danej '
                                                                                                  'wartości '
                                                                                                  'nie mają '
                                                                                                  '(mikstura '
                                                                                                  'nie ma '
                                                                                                  'ataku), '
                                                                                                  'zostają '
                                                                                                  'bez '
                                                                                                  'zmian.',
 'To items (4, 5, 10-12)': 'Na przedmioty (4, 5, 10-12)',
 'Type the number of a weapon or armour.': 'Wpisz numer broni albo zbroi.',
 'Weapon skin': 'Skórka broni',
 'What boxes give (random prizes) can be written, tested and exported for the server.': 'Można pisać, '
                                                                                        'próbować i '
                                                                                        'eksportować na '
                                                                                        'serwer zawartość '
                                                                                        'skrzynek z losowymi '
                                                                                        'nagrodami.',
 'What is inside a box (server)': 'Co jest w skrzynce (serwer)',
 'What is inside a box (server)…': 'Co jest w skrzynce (serwer)…',
 'Where to farm an item': 'Gdzie zdobyć przedmiot',
 'Where to farm an item…': 'Gdzie zdobyć przedmiot…',
 'Wings': 'Skrzydła',
 'Works for': 'Działa przez',
 'Works for (hours, 0 = for ever)': 'Działa przez (godziny, 0 = na stałe)',
 'Write both levels - otherwise every monster would drop it.': 'Wpisz oba poziomy - inaczej dropiłby to '
                                                               'każdy potwór.',
 'XP and loot per hour on the maps': 'XP i łup na godzinę na mapach',
 'XP and loot per hour on the maps…': 'XP i łup na godzinę na mapach…',
 'XP per hour': 'XP na godzinę',
 'XP ×': 'XP ×',
 'You lose without potions.': 'Bez mikstur przegrywasz.',
 'You win.': 'Wygrywasz.',
 'Your HP (empty = not known)': 'Twoje HP (puste = nie wiem)',
 'Your hits per second': 'Twoje ciosy na sekundę',
 'a monster can have at most 5 skills': 'potwór może mieć najwyżej 5 umiejętności',
 'bonus': 'bonus',
 'for ever': 'na stałe',
 'hit rate': 'celność',
 'loot per hour': 'łup na godzinę',
 'monsters there': 'ile tam stoi',
 'no description': 'bez opisu',
 'no icon': 'bez ikony',
 'no price': 'bez ceny',
 'not placed': 'nigdzie nie stoi',
 'other maps': 'inne mapy',
 'per hour': 'na godzinę',
 'per kill': 'za zabicie',
 'prize': 'nagroda',
 'skill': 'umiejętność',
 'strength': 'siła',
 'test': 'próba',
 'upgrade': 'ulepszenie'})
MSG_PL.update({"'{}': write the skill number and the chance in %": '„{}”: napisz numer umiejętności i szansę w %',
 'Box {} saved in the server world ({} prizes)': 'Skrzynka {} zapisana w świecie serwera (nagród: {})',
 'It hits you for {} - {}, about {} times: {} HP lost.': 'Potwór bije Cię za {} - {}, około {} razy: tracisz '
                                                         '{} HP.',
 'These items do not exist: {}': 'Tych przedmiotów nie ma: {}',
 'You hit for {} - {}: {} hits, about {} seconds.': 'Bijesz za {} - {}: ciosów {}, około {} sekund.',
 'line {}: write  chance : item number amount': 'linia {}: napisz  szansa : numer przedmiotu ilość',
 'line {}: write numbers above 0': 'linia {}: wpisz liczby większe od 0',
 '{} boxes so far': 'na razie skrzynek: {}',
 '{} items made: {} to {}. Your server must know the new numbers too.': 'Zrobiono przedmiotów: {} (numery od '
                                                                        '{} do {}). Twój serwer też musi '
                                                                        'znać nowe numery.',
 '{} items will be made': 'Powstanie przedmiotów: {}',
 '{} kinds of monsters on this map': 'Rodzajów potworów na tej mapie: {}',
 '{} monsters changed': 'Zmieniono potworów: {}',
 '{} monsters drop it': 'Dropi to potworów: {}',
 '{} monsters moved, {} of them as own copies': 'Przeniesiono potworów: {}, w tym jako osobne kopie: {}',
 '{} monsters now have the usual values of their level': 'Zwykłe wartości swojego poziomu dostało potworów: '
                                                         '{}',
 '{} monsters would change': 'Zmieniłoby się potworów: {}',
 '{} of {} items changed': 'Zmieniono {} z {} przedmiotów',
 '{} prizes': 'Nagród: {}',
 '{} {} does not exist.': '{} {} nie istnieje.'})

PL.update({'How much': 'Ile'})
MSG_PL.update({})

PL.update({'Add the marked object…': 'Dodaj zaznaczony obiekt…',
 'All as big as the first': 'Wszystkie tak duże jak pierwszy',
 'All facing the same way as the first': 'Wszystkie zwrócone jak pierwszy',
 'Animated objects': 'Obiekty animowane',
 'Back': 'Wróć',
 'Bring items': 'Przynieś przedmioty',
 'Buttons that lead nowhere, missing texts, empty pages and pages no button opens (some of those are opened by the server). Double-click shows the dialog as a tree.': 'Przyciski '
                                                                                                                                                                       'prowadzące '
                                                                                                                                                                       'donikąd, '
                                                                                                                                                                       'brakujące '
                                                                                                                                                                       'teksty, '
                                                                                                                                                                       'puste '
                                                                                                                                                                       'strony '
                                                                                                                                                                       'i '
                                                                                                                                                                       'strony, '
                                                                                                                                                                       'których '
                                                                                                                                                                       'nie '
                                                                                                                                                                       'otwiera '
                                                                                                                                                                       'żaden '
                                                                                                                                                                       'przycisk '
                                                                                                                                                                       '(część '
                                                                                                                                                                       'z '
                                                                                                                                                                       'nich '
                                                                                                                                                                       'otwiera '
                                                                                                                                                                       'serwer). '
                                                                                                                                                                       'Podwójne '
                                                                                                                                                                       'kliknięcie '
                                                                                                                                                                       'pokazuje '
                                                                                                                                                                       'dialog '
                                                                                                                                                                       'jako '
                                                                                                                                                                       'drzewko.',
 'By how many degrees?': 'O ile stopni?',
 'Catch a monster': 'Złap potwora',
 'Cave': 'Jaskinia',
 'Check all NPC dialogs': 'Sprawdź wszystkie dialogi NPC',
 'Check all NPC dialogs…': 'Sprawdź wszystkie dialogi NPC…',
 'Choose what the player has to do and fill in the rest. The quest is copied from one of the same kind in the game, so the client shows it right. Your server must know the new quest too.': 'Wybierz, '
                                                                                                                                                                                             'co '
                                                                                                                                                                                             'gracz '
                                                                                                                                                                                             'ma '
                                                                                                                                                                                             'zrobić, '
                                                                                                                                                                                             'i '
                                                                                                                                                                                             'wypełnij '
                                                                                                                                                                                             'resztę. '
                                                                                                                                                                                             'Quest '
                                                                                                                                                                                             'powstaje '
                                                                                                                                                                                             'z '
                                                                                                                                                                                             'kopii '
                                                                                                                                                                                             'questa '
                                                                                                                                                                                             'tego '
                                                                                                                                                                                             'samego '
                                                                                                                                                                                             'rodzaju '
                                                                                                                                                                                             'z '
                                                                                                                                                                                             'gry, '
                                                                                                                                                                                             'więc '
                                                                                                                                                                                             'klient '
                                                                                                                                                                                             'pokaże '
                                                                                                                                                                                             'go '
                                                                                                                                                                                             'dobrze. '
                                                                                                                                                                                             'Twój '
                                                                                                                                                                                             'serwer '
                                                                                                                                                                                             'też '
                                                                                                                                                                                             'musi '
                                                                                                                                                                                             'znać '
                                                                                                                                                                                             'nowy '
                                                                                                                                                                                             'quest.',
 'Click an object on the map first.': 'Najpierw kliknij obiekt na mapie.',
 'Collect from a monster': 'Zbierz z potwora',
 'Collect from any monster': 'Zbieranie z dowolnych potworów',
 'Collect in a raid': 'Zbieranie w rajdzie',
 'Collect in a time-space': 'Zbieranie w czasoprzestrzeni',
 'Collect on the map': 'Zbierz na mapie',
 'Collecting from a monster': 'Zbieranie z potwora',
 'Copy the line': 'Kopiuj linię',
 'Copy the line…': 'Kopiuj linię…',
 'Day (the usual light of the game)': 'Dzień (zwykłe światło gry)',
 'Defeat enemies': 'Pokonaj wrogów',
 'Dialog as a tree…': 'Dialog jako drzewko…',
 'Dialog at the end (-1 = none)': 'Dialog na końcu (-1 = brak)',
 'Dialog at the start (-1 = none)': 'Dialog na początku (-1 = brak)',
 'Dialog number (empty = next free)': 'Numer dialogu (puste = następny wolny)',
 'Different models': 'Różne modele',
 'Drag on an empty place: select with a box.\nCtrl + click: several objects.\nShift + drag: measure.': 'Przeciągnij '
                                                                                                       'po '
                                                                                                       'pustym '
                                                                                                       'miejscu: '
                                                                                                       'zaznacz '
                                                                                                       'ramką.\n'
                                                                                                       'Ctrl '
                                                                                                       '+ '
                                                                                                       'klik: '
                                                                                                       'kilka '
                                                                                                       'obiektów.\n'
                                                                                                       'Shift '
                                                                                                       '+ '
                                                                                                       'przeciągnij: '
                                                                                                       'miarka.',
 'End of a line': 'Koniec linii',
 'Even gaps between them': 'Równe odstępy',
 'Evening': 'Wieczór',
 'Everything': 'Wszystko',
 'Examine something': 'Zbadaj coś',
 'Favourite objects': 'Ulubione obiekty',
 'Favourite objects…': 'Ulubione obiekty…',
 'Finish a time-space': 'Ukończ czasoprzestrzeń',
 'First new number:': 'Pierwszy nowy numer:',
 'Fixed: the place a quest points at was read as map, x, y - the game keeps x, y, map. If you changed a quest target with an older version, check it again.': 'Naprawione: '
                                                                                                                                                              'miejsce, '
                                                                                                                                                              'na '
                                                                                                                                                              'które '
                                                                                                                                                              'wskazuje '
                                                                                                                                                              'quest, '
                                                                                                                                                              'było '
                                                                                                                                                              'czytane '
                                                                                                                                                              'jako '
                                                                                                                                                              'mapa, '
                                                                                                                                                              'x, '
                                                                                                                                                              'y '
                                                                                                                                                              '- '
                                                                                                                                                              'gra '
                                                                                                                                                              'trzyma '
                                                                                                                                                              'x, '
                                                                                                                                                              'y, '
                                                                                                                                                              'mapa. '
                                                                                                                                                              'Jeśli '
                                                                                                                                                              'zmieniałeś '
                                                                                                                                                              'cel '
                                                                                                                                                              'questa '
                                                                                                                                                              'w '
                                                                                                                                                              'starszej '
                                                                                                                                                              'wersji, '
                                                                                                                                                              'sprawdź '
                                                                                                                                                              'go '
                                                                                                                                                              'jeszcze '
                                                                                                                                                              'raz.',
 'Go to a place': 'Idź w miejsce',
 'Going to a place': 'Dojście w miejsce',
 'Goodbye': 'Do widzenia',
 'Ground, water and paths': 'Grunt, woda i ścieżki',
 'Hand over items': 'Oddaj przedmioty',
 'Hello! What brings you here?': 'Witaj! Co cię tu sprowadza?',
 'Houses and rocks': 'Domy i skały',
 'Hunt monsters': 'Polowanie na potwory',
 'It is a quiet village.': 'To spokojna wioska.',
 'Left and right swapped': 'Lewa z prawą',
 'Light and fog changed - Ctrl + Z takes it back. The picture of the map here does not show light; look at it in the game.': 'Światło '
                                                                                                                             'i '
                                                                                                                             'mgła '
                                                                                                                             'zmienione '
                                                                                                                             '- '
                                                                                                                             'Ctrl '
                                                                                                                             '+ '
                                                                                                                             'Z '
                                                                                                                             'cofa. '
                                                                                                                             'Obraz '
                                                                                                                             'mapy '
                                                                                                                             'tutaj '
                                                                                                                             'nie '
                                                                                                                             'pokazuje '
                                                                                                                             'światła; '
                                                                                                                             'obejrzyj '
                                                                                                                             'to '
                                                                                                                             'w '
                                                                                                                             'grze.',
 'Light and fog…': 'Światło i mgła…',
 'Light of another map': 'Światło z innej mapy',
 'Like the player sees it': 'Tak, jak widzi gracz',
 'Line up…': 'Wyrównaj…',
 'Make an item': 'Wytwórz przedmiot',
 'Make the dialog': 'Zrób dialog',
 'Map number:': 'Numer mapy:',
 'Maps: select with a box, turn and line up a group, favourite objects, light and fog moods, show only trees or houses, numbers of a map, mirrored walk grid.': 'Mapy: '
                                                                                                                                                                'zaznaczanie '
                                                                                                                                                                'ramką, '
                                                                                                                                                                'obracanie '
                                                                                                                                                                'i '
                                                                                                                                                                'wyrównywanie '
                                                                                                                                                                'grupy, '
                                                                                                                                                                'ulubione '
                                                                                                                                                                'obiekty, '
                                                                                                                                                                'nastroje '
                                                                                                                                                                'światła '
                                                                                                                                                                'i '
                                                                                                                                                                'mgły, '
                                                                                                                                                                'pokazywanie '
                                                                                                                                                                'samych '
                                                                                                                                                                'drzew '
                                                                                                                                                                'lub '
                                                                                                                                                                'domów, '
                                                                                                                                                                'liczby '
                                                                                                                                                                'o '
                                                                                                                                                                'mapie, '
                                                                                                                                                                'lustrzane '
                                                                                                                                                                'pola.',
 'Mirror the copied walk grid…': 'Odbij skopiowane pola…',
 'Monster that has it (number)': 'Potwór, który to ma (numer)',
 'Monsters (server world)': 'Potwory (świat serwera)',
 'Morning': 'Poranek',
 'NPC dialogs can be written as simple text, and all of them can be checked at once.': 'Dialogi NPC można '
                                                                                       'pisać jako zwykły '
                                                                                       'tekst i sprawdzić '
                                                                                       'wszystkie naraz.',
 'NPC to talk to (number)': 'NPC do rozmowy (numer)',
 'NPC who wants it (number)': 'NPC, który tego chce (numer)',
 'NPCs (server world)': 'NPC (świat serwera)',
 'Name for this object:': 'Nazwa dla tego obiektu:',
 'Needs this quest first (-1 = none)': 'Najpierw ten quest (-1 = żaden)',
 'New NPC dialog as text': 'Nowy dialog NPC jako tekst',
 'New NPC dialog as text…': 'Nowy dialog NPC jako tekst…',
 'Night': 'Noc',
 'Number of the quest to put behind the marked one:': 'Numer questa, który ma być za zaznaczonym:',
 'Numbers of the map': 'Liczby o mapie',
 'Numbers of the map…': 'Liczby o mapie…',
 'Objects you use often, for every map. Click one on the map and add it; double-click here puts it into the middle of the view.': 'Obiekty, '
                                                                                                                                  'których '
                                                                                                                                  'często '
                                                                                                                                  'używasz, '
                                                                                                                                  'na '
                                                                                                                                  'każdą '
                                                                                                                                  'mapę. '
                                                                                                                                  'Kliknij '
                                                                                                                                  'obiekt '
                                                                                                                                  'na '
                                                                                                                                  'mapie '
                                                                                                                                  'i '
                                                                                                                                  'dodaj '
                                                                                                                                  'go; '
                                                                                                                                  'podwójne '
                                                                                                                                  'kliknięcie '
                                                                                                                                  'tutaj '
                                                                                                                                  'wstawia '
                                                                                                                                  'go '
                                                                                                                                  'na '
                                                                                                                                  'środek '
                                                                                                                                  'widoku.',
 'One column, top to bottom': 'Jedna kolumna, z góry na dół',
 'One row, left to right': 'Jeden rząd, od lewej do prawej',
 'Only this is shown now:': 'Teraz widać tylko:',
 'Onto the walk grid': 'Do kratek pól',
 'Pay gold': 'Zapłać złotem',
 'Pick a line on the left first.': 'Najpierw wybierz linię po lewej.',
 'Pick a quest of the line first.': 'Najpierw wybierz quest z linii.',
 'Placed in the middle of the view - drag it into place.': 'Wstawiono na środku widoku - przeciągnij na '
                                                           'miejsce.',
 'Portals (server world)': 'Portale (świat serwera)',
 'Prizes': 'Nagrody',
 'Put a quest behind this one…': 'Wstaw quest za tym…',
 'Put on the map': 'Wstaw na mapę',
 'Quest like the player sees it': 'Quest tak, jak widzi go gracz',
 'Quest like the player sees it…': 'Quest tak, jak widzi go gracz…',
 'Quest lines': 'Linie questów',
 'Quest lines…': 'Linie questów…',
 'Quest number:': 'Numer questa:',
 'Quests and dialogs': 'Questy i dialogi',
 'Quests by level': 'Questy według poziomu',
 'Quests by level (gaps)': 'Questy według poziomu (luki)',
 'Quests by level (gaps)…': 'Questy według poziomu (luki)…',
 'Quests that follow each other. Pick a line on the left; on the right are its quests in order. Double-click opens a quest. Quests that split by class are listed one after the other.': 'Questy, '
                                                                                                                                                                                         'które '
                                                                                                                                                                                         'idą '
                                                                                                                                                                                         'po '
                                                                                                                                                                                         'sobie. '
                                                                                                                                                                                         'Wybierz '
                                                                                                                                                                                         'linię '
                                                                                                                                                                                         'po '
                                                                                                                                                                                         'lewej; '
                                                                                                                                                                                         'po '
                                                                                                                                                                                         'prawej '
                                                                                                                                                                                         'są '
                                                                                                                                                                                         'jej '
                                                                                                                                                                                         'questy '
                                                                                                                                                                                         'po '
                                                                                                                                                                                         'kolei. '
                                                                                                                                                                                         'Podwójne '
                                                                                                                                                                                         'kliknięcie '
                                                                                                                                                                                         'otwiera '
                                                                                                                                                                                         'quest. '
                                                                                                                                                                                         'Questy '
                                                                                                                                                                                         'rozdzielone '
                                                                                                                                                                                         'na '
                                                                                                                                                                                         'klasy '
                                                                                                                                                                                         'są '
                                                                                                                                                                                         'wypisane '
                                                                                                                                                                                         'jeden '
                                                                                                                                                                                         'za '
                                                                                                                                                                                         'drugim.',
 'Quests: lines in order (put in, take out, copy a whole line), a quest like the player sees it, levels without quests, and new quests to talk, collect or go somewhere.': 'Questy: '
                                                                                                                                                                           'linie '
                                                                                                                                                                           'po '
                                                                                                                                                                           'kolei '
                                                                                                                                                                           '(wstaw, '
                                                                                                                                                                           'wyjmij, '
                                                                                                                                                                           'skopiuj '
                                                                                                                                                                           'całą '
                                                                                                                                                                           'linię), '
                                                                                                                                                                           'quest '
                                                                                                                                                                           'tak, '
                                                                                                                                                                           'jak '
                                                                                                                                                                           'widzi '
                                                                                                                                                                           'go '
                                                                                                                                                                           'gracz, '
                                                                                                                                                                           'poziomy '
                                                                                                                                                                           'bez '
                                                                                                                                                                           'questów '
                                                                                                                                                                           'oraz '
                                                                                                                                                                           'nowe '
                                                                                                                                                                           'questy: '
                                                                                                                                                                           'rozmowa, '
                                                                                                                                                                           'zbieranie '
                                                                                                                                                                           'i '
                                                                                                                                                                           'dojście '
                                                                                                                                                                           'w '
                                                                                                                                                                           'miejsce.',
 'Remove': 'Usuń',
 'Safe zone cells': 'Pola bezpiecznej strefy',
 'Select at least two objects first (drag a box, or Ctrl + click).': 'Najpierw zaznacz co najmniej dwa '
                                                                     'obiekty (przeciągnij ramkę albo Ctrl + '
                                                                     'klik).',
 'Select objects first (drag a box, or Ctrl + click).': 'Najpierw zaznacz obiekty (przeciągnij ramkę albo '
                                                        'Ctrl + klik).',
 'Selected objects': 'Zaznaczone obiekty',
 'Show an item': 'Pokaż przedmiot',
 'Show only a part…': 'Pokaż tylko część…',
 'Size in cells': 'Rozmiar w polach',
 'Small things': 'Drobne rzeczy',
 'Start from dialog number (may stay empty)': 'Zacznij od dialogu numer (może być puste)',
 'Storm': 'Burza',
 'Take out of the line': 'Wyjmij z linii',
 'Take the light of another map…': 'Weź światło z innej mapy…',
 'Talk to someone': 'Porozmawiaj z kimś',
 'Talk to someone (report)': 'Porozmawiaj z kimś (raport)',
 'Talking to an NPC': 'Rozmowa z NPC',
 'Tell me about this place': 'Opowiedz mi o tym miejscu',
 'The NPC says at the end': 'NPC mówi na końcu',
 'The NPC says at the start': 'NPC mówi na początku',
 'The copied piece is mirrored - paste it now.': 'Skopiowany kawałek jest odbity - teraz go wklej.',
 'The first line is the title of the window. [0] starts the first page, [1] the next one. Lines that begin with > are buttons:  > text = 1  opens page 1,  = end  closes,  = shop 3  opens a shop,  = run 14  runs a server action. All languages get this text; translate it on the NPC dialogs page.': 'Pierwsza '
                                                                                                                                                                                                                                                                                                         'linia '
                                                                                                                                                                                                                                                                                                         'to '
                                                                                                                                                                                                                                                                                                         'tytuł '
                                                                                                                                                                                                                                                                                                         'okna. '
                                                                                                                                                                                                                                                                                                         '[0] '
                                                                                                                                                                                                                                                                                                         'zaczyna '
                                                                                                                                                                                                                                                                                                         'pierwszą '
                                                                                                                                                                                                                                                                                                         'stronę, '
                                                                                                                                                                                                                                                                                                         '[1] '
                                                                                                                                                                                                                                                                                                         'następną. '
                                                                                                                                                                                                                                                                                                         'Linie '
                                                                                                                                                                                                                                                                                                         'od '
                                                                                                                                                                                                                                                                                                         'znaku '
                                                                                                                                                                                                                                                                                                         '> '
                                                                                                                                                                                                                                                                                                         'to '
                                                                                                                                                                                                                                                                                                         'przyciski:  '
                                                                                                                                                                                                                                                                                                         '> '
                                                                                                                                                                                                                                                                                                         'tekst '
                                                                                                                                                                                                                                                                                                         '= '
                                                                                                                                                                                                                                                                                                         '1  '
                                                                                                                                                                                                                                                                                                         'otwiera '
                                                                                                                                                                                                                                                                                                         'stronę '
                                                                                                                                                                                                                                                                                                         '1,  '
                                                                                                                                                                                                                                                                                                         '= '
                                                                                                                                                                                                                                                                                                         'end  '
                                                                                                                                                                                                                                                                                                         'zamyka,  '
                                                                                                                                                                                                                                                                                                         '= '
                                                                                                                                                                                                                                                                                                         'shop '
                                                                                                                                                                                                                                                                                                         '3  '
                                                                                                                                                                                                                                                                                                         'otwiera '
                                                                                                                                                                                                                                                                                                         'sklep,  '
                                                                                                                                                                                                                                                                                                         '= '
                                                                                                                                                                                                                                                                                                         'run '
                                                                                                                                                                                                                                                                                                         '14  '
                                                                                                                                                                                                                                                                                                         'uruchamia '
                                                                                                                                                                                                                                                                                                         'akcję '
                                                                                                                                                                                                                                                                                                         'serwera. '
                                                                                                                                                                                                                                                                                                         'Wszystkie '
                                                                                                                                                                                                                                                                                                         'języki '
                                                                                                                                                                                                                                                                                                         'dostają '
                                                                                                                                                                                                                                                                                                         'ten '
                                                                                                                                                                                                                                                                                                         'tekst; '
                                                                                                                                                                                                                                                                                                         'przetłumacz '
                                                                                                                                                                                                                                                                                                         'go '
                                                                                                                                                                                                                                                                                                         'w '
                                                                                                                                                                                                                                                                                                         'oknie '
                                                                                                                                                                                                                                                                                                         'Dialogi '
                                                                                                                                                                                                                                                                                                         'NPC.',
 'Time-space with points': 'Czasoprzestrzeń na punkty',
 'Title of the new line:': 'Tytuł nowej linii:',
 'Top and bottom swapped': 'Góra z dołem',
 'Traveller': 'Podróżnik',
 'Trees, poles and walls': 'Drzewa, słupy i ściany',
 'Turn the selected objects': 'Obróć zaznaczone obiekty',
 'Turn together…': 'Obróć razem…',
 'Use an item': 'Użyj przedmiotu',
 'Walkable cells for each monster': 'Pól do chodzenia na jednego potwora',
 'Weaken a monster': 'Osłab potwora',
 'Wear an item and talk': 'Załóż przedmiot i porozmawiaj',
 'Where (map x y, may stay empty)': 'Gdzie (mapa x y, może być puste)',
 'Where to go (map x y)': 'Dokąd iść (mapa x y)',
 'Win a raid': 'Wygraj rajd',
 'Winter': 'Zima',
 'a button does nothing': 'przycisk nic nie robi',
 'a button has no text': 'przycisk nie ma tekstu',
 'a button opens a page that does not exist': 'przycisk otwiera stronę, której nie ma',
 'a line has no text': 'linia nie ma tekstu',
 'a quest cannot follow itself': 'quest nie może iść za samym sobą',
 'after this quest every class goes its own way - add the new one to one of the branches': 'za tym questem '
                                                                                           'każda klasa '
                                                                                           'idzie swoją '
                                                                                           'drogą - dodaj '
                                                                                           'nowy do jednej z '
                                                                                           'gałęzi',
 'after this quest every class goes its own way - it cannot be taken out': 'za tym questem każda klasa idzie '
                                                                           'swoją drogą - nie da się go '
                                                                           'wyjąć',
 'an empty page': 'pusta strona',
 'begin here': 'zaczyna się',
 'can be taken': 'można wziąć',
 'detail': 'szczegół',
 'dialog': 'dialog',
 'for example': 'na przykład',
 'how many': 'ile',
 'no button opens this page': 'żaden przycisk nie otwiera tej strony',
 'quest': 'quest',
 'task': 'zadanie',
 'the dialog has no page': 'dialog nie ma żadnej strony',
 'the dialog has no page - start one with [0]': 'dialog nie ma strony - zacznij ją od [0]',
 'the first page must be [0]': 'pierwsza strona musi być [0]',
 'the quest is in this line already - take it out first': 'quest jest już w tej linii - najpierw go wyjmij',
 'the quest leads to another one already - take it out of its line first': 'ten quest prowadzi już do innego '
                                                                           '- najpierw wyjmij go z jego '
                                                                           'linii'})
MSG_PL.update({'Dialog {} made. Give this number to an NPC in the server world.': 'Dialog {} gotowy. Podaj ten numer NPC w '
                                                                    'świecie serwera.',
 'How many quests begin at each level and how many a player of that level can take. Nothing new begins at: {}': 'Ile '
                                                                                                                'questów '
                                                                                                                'zaczyna '
                                                                                                                'się '
                                                                                                                'na '
                                                                                                                'każdym '
                                                                                                                'poziomie '
                                                                                                                'i '
                                                                                                                'ile '
                                                                                                                'może '
                                                                                                                'wziąć '
                                                                                                                'gracz '
                                                                                                                'z '
                                                                                                                'tego '
                                                                                                                'poziomu. '
                                                                                                                'Nic '
                                                                                                                'nowego '
                                                                                                                'nie '
                                                                                                                'zaczyna '
                                                                                                                'się '
                                                                                                                'na: '
                                                                                                                '{}',
 'Map {} is not in the game files.': 'Mapy {} nie ma w plikach gry.',
 'Quest {}': 'Quest {}',
 'arrow on the map: {} ({}, {})': 'strzałka na mapie: {} ({}, {})',
 'dialog {} already exists': 'dialog {} już istnieje',
 'dialog {} does not exist': 'dialog {} nie istnieje',
 'line {}: page {} is there twice': 'linia {}: strona {} jest dwa razy',
 'line {}: start the first page with [0]': 'linia {}: zacznij pierwszą stronę od [0]',
 'line {}: use a page number from 0 to 99': 'linia {}: użyj numeru strony od 0 do 99',
 'line {}: write a button as  > text = page': 'linia {}: zapisz przycisk tak:  > tekst = strona',
 'line {}: write the page number in brackets, for example [1]': 'linia {}: napisz numer strony w nawiasie, '
                                                                'np. [1]',
 'next: {}': 'następny: {}',
 'page {} is empty': 'strona {} jest pusta',
 'prize {} does not exist': 'nagroda {} nie istnieje',
 'quest {} does not exist': 'quest {} nie istnieje',
 'the button “{}” opens page {}, which is not there': 'przycisk „{}” otwiera stronę {}, której nie ma',
 '{} objects lined up - Ctrl + Z takes it back': 'Wyrównano obiektów: {} - Ctrl + Z cofa',
 '{} quests copied - your server must know them too': 'Skopiowano questów: {} - Twój serwer też musi je znać'})

PL.update({'Fixed: map changes could be lost on saving when something else read the same file at that moment, or after changes were discarded or a mod pack was put on.': 'Naprawione: '
                                                                                                                                                                'zmiany '
                                                                                                                                                                'na '
                                                                                                                                                                'mapie '
                                                                                                                                                                'mogły '
                                                                                                                                                                'przepaść '
                                                                                                                                                                'przy '
                                                                                                                                                                'zapisie, '
                                                                                                                                                                'gdy '
                                                                                                                                                                'coś '
                                                                                                                                                                'innego '
                                                                                                                                                                'czytało '
                                                                                                                                                                'wtedy '
                                                                                                                                                                'ten '
                                                                                                                                                                'sam '
                                                                                                                                                                'plik, '
                                                                                                                                                                'albo '
                                                                                                                                                                'po '
                                                                                                                                                                'odrzuceniu '
                                                                                                                                                                'zmian '
                                                                                                                                                                'lub '
                                                                                                                                                                'nałożeniu '
                                                                                                                                                                'paczki.'})
MSG_PL.update({})

PL.update({'Changed by something else': 'Zmienione przez coś innego',
 'File changed': 'Plik zmieniony',
 'Fixed: a text edited in the Explorer could be overwritten by a later change in the database, and the other way round.': 'Naprawione: '
                                                                                                                          'tekst '
                                                                                                                          'zmieniony '
                                                                                                                          'w '
                                                                                                                          'Eksploratorze '
                                                                                                                          'mógł '
                                                                                                                          'zostać '
                                                                                                                          'nadpisany '
                                                                                                                          'późniejszą '
                                                                                                                          'zmianą '
                                                                                                                          'w '
                                                                                                                          'bazie '
                                                                                                                          'danych '
                                                                                                                          'i '
                                                                                                                          'odwrotnie.',
 'Open windows were closed, because the file they show was replaced.': 'Zamknięto otwarte okna, bo plik, '
                                                                       'który pokazują, został zastąpiony.',
 'Safer saving: the program asks before closing with unsaved changes, keeps a copy of them every three minutes (offered after a crash), checks every written file, and warns when something else wrote the file meanwhile.': 'Bezpieczniejszy '
                                                                                                                                                                                                                             'zapis: '
                                                                                                                                                                                                                             'program '
                                                                                                                                                                                                                             'pyta '
                                                                                                                                                                                                                             'przed '
                                                                                                                                                                                                                             'zamknięciem '
                                                                                                                                                                                                                             'z '
                                                                                                                                                                                                                             'niezapisanymi '
                                                                                                                                                                                                                             'zmianami, '
                                                                                                                                                                                                                             'co '
                                                                                                                                                                                                                             'trzy '
                                                                                                                                                                                                                             'minuty '
                                                                                                                                                                                                                             'robi '
                                                                                                                                                                                                                             'ich '
                                                                                                                                                                                                                             'kopię '
                                                                                                                                                                                                                             '(proponuje '
                                                                                                                                                                                                                             'ją '
                                                                                                                                                                                                                             'po '
                                                                                                                                                                                                                             'awarii), '
                                                                                                                                                                                                                             'sprawdza '
                                                                                                                                                                                                                             'każdy '
                                                                                                                                                                                                                             'zapisany '
                                                                                                                                                                                                                             'plik '
                                                                                                                                                                                                                             'i '
                                                                                                                                                                                                                             'ostrzega, '
                                                                                                                                                                                                                             'gdy '
                                                                                                                                                                                                                             'w '
                                                                                                                                                                                                                             'międzyczasie '
                                                                                                                                                                                                                             'zapisało '
                                                                                                                                                                                                                             'go '
                                                                                                                                                                                                                             'coś '
                                                                                                                                                                                                                             'innego.',
 'Saved. The game is running now - it shows the changes after you start it again.': 'Zapisane. Gra jest '
                                                                                    'teraz włączona - pokaże '
                                                                                    'zmiany po ponownym '
                                                                                    'uruchomieniu.',
 'This file was changed in another part of the program after you opened it here. Your text here does not have those changes. Replace them?': 'Ten '
                                                                                                                                             'plik '
                                                                                                                                             'zmienił '
                                                                                                                                             'się '
                                                                                                                                             'w '
                                                                                                                                             'innej '
                                                                                                                                             'części '
                                                                                                                                             'programu, '
                                                                                                                                             'odkąd '
                                                                                                                                             'go '
                                                                                                                                             'tu '
                                                                                                                                             'otworzyłeś. '
                                                                                                                                             'Twój '
                                                                                                                                             'tekst '
                                                                                                                                             'nie '
                                                                                                                                             'ma '
                                                                                                                                             'tych '
                                                                                                                                             'zmian. '
                                                                                                                                             'Zastąpić '
                                                                                                                                             'je?',
 'Unsaved changes': 'Niezapisane zmiany'})
MSG_PL.update({'Last time the program closed without saving. These changes from {} were kept:\n\n{}\n\nTake them back? (Nothing is written to the game until you press Save.)': 'Ostatnio '
                                                                                                                                                                  'program '
                                                                                                                                                                  'zamknął '
                                                                                                                                                                  'się '
                                                                                                                                                                  'bez '
                                                                                                                                                                  'zapisu. '
                                                                                                                                                                  'Zachowały '
                                                                                                                                                                  'się '
                                                                                                                                                                  'zmiany '
                                                                                                                                                                  'z '
                                                                                                                                                                  '{}:\n'
                                                                                                                                                                  '\n'
                                                                                                                                                                  '{}\n'
                                                                                                                                                                  '\n'
                                                                                                                                                                  'Przywrócić '
                                                                                                                                                                  'je? '
                                                                                                                                                                  '(Nic '
                                                                                                                                                                  'nie '
                                                                                                                                                                  'trafi '
                                                                                                                                                                  'do '
                                                                                                                                                                  'gry, '
                                                                                                                                                                  'dopóki '
                                                                                                                                                                  'nie '
                                                                                                                                                                  'naciśniesz '
                                                                                                                                                                  'Zapisz.)',
 'Since it was read here, something else (a game update, the launcher, another program) has written:\n\n{}\n\nSaving replaces that with your version. Save anyway?': 'Odkąd '
                                                                                                                                                                     'program '
                                                                                                                                                                     'to '
                                                                                                                                                                     'wczytał, '
                                                                                                                                                                     'coś '
                                                                                                                                                                     'innego '
                                                                                                                                                                     '(aktualizacja '
                                                                                                                                                                     'gry, '
                                                                                                                                                                     'launcher, '
                                                                                                                                                                     'inny '
                                                                                                                                                                     'program) '
                                                                                                                                                                     'zapisało:\n'
                                                                                                                                                                     '\n'
                                                                                                                                                                     '{}\n'
                                                                                                                                                                     '\n'
                                                                                                                                                                     'Zapis '
                                                                                                                                                                     'zastąpi '
                                                                                                                                                                     'to '
                                                                                                                                                                     'Twoją '
                                                                                                                                                                     'wersją. '
                                                                                                                                                                     'Zapisać '
                                                                                                                                                                     'mimo '
                                                                                                                                                                     'to?',
 'There are unsaved changes from {}, but the game files were changed since then, so they do not fit any more:\n\n{}\n\nThe copy stays here until you make new changes:\n{}': 'Są '
                                                                                                                                                                             'niezapisane '
                                                                                                                                                                             'zmiany '
                                                                                                                                                                             'z '
                                                                                                                                                                             '{}, '
                                                                                                                                                                             'ale '
                                                                                                                                                                             'pliki '
                                                                                                                                                                             'gry '
                                                                                                                                                                             'zmieniły '
                                                                                                                                                                             'się '
                                                                                                                                                                             'od '
                                                                                                                                                                             'tego '
                                                                                                                                                                             'czasu, '
                                                                                                                                                                             'więc '
                                                                                                                                                                             'już '
                                                                                                                                                                             'nie '
                                                                                                                                                                             'pasują:\n'
                                                                                                                                                                             '\n'
                                                                                                                                                                             '{}\n'
                                                                                                                                                                             '\n'
                                                                                                                                                                             'Kopia '
                                                                                                                                                                             'zostaje '
                                                                                                                                                                             'tutaj, '
                                                                                                                                                                             'dopóki '
                                                                                                                                                                             'nie '
                                                                                                                                                                             'zrobisz '
                                                                                                                                                                             'nowych '
                                                                                                                                                                             'zmian:\n'
                                                                                                                                                                             '{}',
 'You have unsaved changes in:\n\n{}\n\nSave them before closing?': 'Masz niezapisane zmiany w:\n'
                                                                    '\n'
                                                                    '{}\n'
                                                                    '\n'
                                                                    'Zapisać je przed zamknięciem?',
 '{} files with unsaved changes are back - look them over and press Save': 'Wróciły pliki z niezapisanymi '
                                                                           'zmianami: {} - przejrzyj je i '
                                                                           'naciśnij Zapisz'})

PL.update({'3D map': 'Mapa 3D',
 '3D map…': 'Mapa 3D…',
 'Add objects': 'Dodaj obiekty',
 'Click an object on the map.': 'Kliknij obiekt na mapie.',
 'Click where it should stand. Esc stops.': 'Kliknij tam, gdzie ma stanąć. Esc kończy.',
 'Delete, Ctrl + D (copy), Ctrl + Z (undo), Ctrl + S (save), G (go there), Esc.': 'Delete (usuń), Ctrl + D '
                                                                                  '(kopiuj), Ctrl + Z '
                                                                                  '(cofnij), Ctrl + S '
                                                                                  '(zapisz), G (pokaż), Esc.',
 'Drag an object: move it. Shift + drag: up and down.': 'Przeciągnij obiekt: przesuń go. Shift + '
                                                        'przeciągnij: góra i dół.',
 'Drag the ground: move the view. Right drag: turn the view. Wheel: closer.': 'Przeciągnij grunt: przesuń '
                                                                              'widok. Prawy przycisk: obróć '
                                                                              'widok. Kółko: bliżej, dalej.',
 'Favourites': 'Ulubione',
 'From above': 'Z góry',
 'Go there': 'Pokaż na mapie',
 'Ground can be selected too': 'Można zaznaczać też grunt',
 'Help': 'Pomoc',
 'Left click: select. Ctrl + click: several. Ctrl + drag: select with a box.': 'Lewy przycisk: zaznacz. Ctrl '
                                                                               '+ klik: kilka naraz. Ctrl + '
                                                                               'przeciągnij: zaznacz ramką.',
 'Light of the map': 'Światło mapy',
 'Like in the game': 'Jak w grze',
 'Loading the map…': 'Wczytuję mapę…',
 'Model number': 'Numer modelu',
 'Models of this map': 'Modele z tej mapy',
 'Mood': 'Nastrój',
 'Not saved yet': 'Jeszcze nie zapisane',
 'Portals, monsters, NPCs': 'Portale, potwory, NPC',
 'Put it on the map': 'Postaw na mapie',
 'Saved.': 'Zapisane.',
 'Select all of this model': 'Zaznacz wszystkie takie same',
 'Selected': 'Zaznaczone',
 'Snap to cells': 'Przyciągaj do pól',
 'The 3D map opens in its own window. Changes there and here are the same map.': 'Mapa 3D otwiera się w '
                                                                                 'osobnym oknie. Zmiany tam '
                                                                                 'i tutaj to ta sama mapa.',
 'The program was closed.': 'Program został zamknięty.',
 'This browser cannot draw 3D (WebGL 2 is missing). Try Edge or Chrome.': 'Ta przeglądarka nie umie rysować '
                                                                          '3D (brak WebGL 2). Spróbuj w Edge '
                                                                          'lub Chrome.',
 'View': 'Widok',
 'W A S D: fly. Q E: turn the object. R F: up, down. + -: larger, smaller.': 'W A S D: lot. Q E: obróć '
                                                                             'obiekt. R F: góra, dół. + -: '
                                                                             'większy, mniejszy.',
 'Whole map': 'Cała mapa',
 'height': 'wysokość',
 'turn °': 'obrót °'})
MSG_PL.update({})

PL.update({'(as in the copied skill)': '(jak w kopiowanej umiejętności)',
 '3D map: the open map in its own window with textures, light and fog - fly over it, click, drag, turn, lift, resize, copy, delete and add objects. Same map, same undo and same Save as the flat editor.': 'Mapa '
                                                                                                                                                                                                            '3D: '
                                                                                                                                                                                                            'otwarta '
                                                                                                                                                                                                            'mapa '
                                                                                                                                                                                                            'w '
                                                                                                                                                                                                            'osobnym '
                                                                                                                                                                                                            'oknie '
                                                                                                                                                                                                            'z '
                                                                                                                                                                                                            'teksturami, '
                                                                                                                                                                                                            'światłem '
                                                                                                                                                                                                            'i '
                                                                                                                                                                                                            'mgłą '
                                                                                                                                                                                                            '- '
                                                                                                                                                                                                            'lot '
                                                                                                                                                                                                            'nad '
                                                                                                                                                                                                            'mapą, '
                                                                                                                                                                                                            'klikanie, '
                                                                                                                                                                                                            'przesuwanie, '
                                                                                                                                                                                                            'obracanie, '
                                                                                                                                                                                                            'podnoszenie, '
                                                                                                                                                                                                            'zmiana '
                                                                                                                                                                                                            'wielkości, '
                                                                                                                                                                                                            'kopiowanie, '
                                                                                                                                                                                                            'usuwanie '
                                                                                                                                                                                                            'i '
                                                                                                                                                                                                            'dodawanie '
                                                                                                                                                                                                            'obiektów. '
                                                                                                                                                                                                            'Ta '
                                                                                                                                                                                                            'sama '
                                                                                                                                                                                                            'mapa, '
                                                                                                                                                                                                            'to '
                                                                                                                                                                                                            'samo '
                                                                                                                                                                                                            'cofanie '
                                                                                                                                                                                                            'i '
                                                                                                                                                                                                            'ten '
                                                                                                                                                                                                            'sam '
                                                                                                                                                                                                            'Zapis '
                                                                                                                                                                                                            'co '
                                                                                                                                                                                                            'w '
                                                                                                                                                                                                            'płaskim '
                                                                                                                                                                                                            'edytorze.',
 'Add an effect in words…': 'Dodaj efekt słowami…',
 'Adventurer and general': 'Poszukiwacz przygód i ogólne',
 'All slots of this record are used. Set the type of one to 0 first.': 'Wszystkie miejsca w tym rekordzie są '
                                                                       'zajęte. Ustaw najpierw typ jednego '
                                                                       'na 0.',
 'Belongs to': 'Należy do',
 'Buffs nobody gives': 'Buffy, których nic nie daje',
 'Buffs nobody gives…': 'Buffy, których nic nie daje…',
 'Chance of the buff %': 'Szansa na buff %',
 'Copy skill number': 'Skopiuj umiejętność numer',
 'Each row is one effect: its type, a variant (0-4) and up to three numbers. Type 0 = empty. The sentence on the right is what the game says about it. The files keep four times the number: 40 means 10.': 'Każdy '
                                                                                                                                                                                                            'wiersz '
                                                                                                                                                                                                            'to '
                                                                                                                                                                                                            'jeden '
                                                                                                                                                                                                            'efekt: '
                                                                                                                                                                                                            'typ, '
                                                                                                                                                                                                            'wariant '
                                                                                                                                                                                                            '(0-4) '
                                                                                                                                                                                                            'i '
                                                                                                                                                                                                            'do '
                                                                                                                                                                                                            'trzech '
                                                                                                                                                                                                            'liczb. '
                                                                                                                                                                                                            'Typ '
                                                                                                                                                                                                            '0 '
                                                                                                                                                                                                            '= '
                                                                                                                                                                                                            'puste. '
                                                                                                                                                                                                            'Zdanie '
                                                                                                                                                                                                            'po '
                                                                                                                                                                                                            'prawej '
                                                                                                                                                                                                            'to '
                                                                                                                                                                                                            'opis '
                                                                                                                                                                                                            'z '
                                                                                                                                                                                                            'gry. '
                                                                                                                                                                                                            'Pliki '
                                                                                                                                                                                                            'trzymają '
                                                                                                                                                                                                            'liczbę '
                                                                                                                                                                                                            'razy '
                                                                                                                                                                                                            'cztery: '
                                                                                                                                                                                                            '40 '
                                                                                                                                                                                                            'znaczy '
                                                                                                                                                                                                            '10.',
 'Edit the card…': 'Edytuj kartę…',
 'Effect in words': 'Efekt słowami',
 'First number': 'Pierwsza liczba',
 'Fixed: "turn" on the map page turned objects the wrong way round in the game, and models saved as OBJ were mirrored.': 'Naprawione: '
                                                                                                                         '„obróć” '
                                                                                                                         'na '
                                                                                                                         'stronie '
                                                                                                                         'Mapy '
                                                                                                                         'obracało '
                                                                                                                         'obiekty '
                                                                                                                         'w '
                                                                                                                         'grze '
                                                                                                                         'w '
                                                                                                                         'złą '
                                                                                                                         'stronę, '
                                                                                                                         'a '
                                                                                                                         'modele '
                                                                                                                         'zapisane '
                                                                                                                         'jako '
                                                                                                                         'OBJ '
                                                                                                                         'były '
                                                                                                                         'odbite '
                                                                                                                         'lustrzanie.',
 'Gives buff number': 'Daje buff numer',
 'Left': 'Lewa',
 'Look for': 'Szukaj',
 'Look for an effect, type its numbers as you read them in the sentence, and it is put into the first empty slot. For a buff, monster or skill type its number.': 'Znajdź '
                                                                                                                                                                  'efekt, '
                                                                                                                                                                  'wpisz '
                                                                                                                                                                  'liczby '
                                                                                                                                                                  'tak, '
                                                                                                                                                                  'jak '
                                                                                                                                                                  'czytasz '
                                                                                                                                                                  'je '
                                                                                                                                                                  'w '
                                                                                                                                                                  'zdaniu, '
                                                                                                                                                                  'a '
                                                                                                                                                                  'trafi '
                                                                                                                                                                  'on '
                                                                                                                                                                  'w '
                                                                                                                                                                  'pierwsze '
                                                                                                                                                                  'puste '
                                                                                                                                                                  'miejsce. '
                                                                                                                                                                  'Dla '
                                                                                                                                                                  'buffa, '
                                                                                                                                                                  'potwora '
                                                                                                                                                                  'lub '
                                                                                                                                                                  'umiejętności '
                                                                                                                                                                  'wpisz '
                                                                                                                                                                  'numer.',
 'Make the skill': 'Zrób umiejętność',
 'New number': 'Nowy numer',
 'New skill for this card…': 'Nowa umiejętność dla tej karty…',
 'New skill step by step': 'Nowa umiejętność krok po kroku',
 'New skill step by step…': 'Nowa umiejętność krok po kroku…',
 'No skill, item, monster, team or other buff in the game files gives these buffs. Some of them are given by the server itself (events, raids), the rest are left over - good numbers to reuse for your own buffs.': 'Żadna '
                                                                                                                                                                                                                     'umiejętność, '
                                                                                                                                                                                                                     'przedmiot, '
                                                                                                                                                                                                                     'potwór, '
                                                                                                                                                                                                                     'drużyna '
                                                                                                                                                                                                                     'ani '
                                                                                                                                                                                                                     'inny '
                                                                                                                                                                                                                     'buff '
                                                                                                                                                                                                                     'w '
                                                                                                                                                                                                                     'plikach '
                                                                                                                                                                                                                     'gry '
                                                                                                                                                                                                                     'nie '
                                                                                                                                                                                                                     'daje '
                                                                                                                                                                                                                     'tych '
                                                                                                                                                                                                                     'buffów. '
                                                                                                                                                                                                                     'Część '
                                                                                                                                                                                                                     'daje '
                                                                                                                                                                                                                     'sam '
                                                                                                                                                                                                                     'serwer '
                                                                                                                                                                                                                     '(eventy, '
                                                                                                                                                                                                                     'rajdy), '
                                                                                                                                                                                                                     'reszta '
                                                                                                                                                                                                                     'to '
                                                                                                                                                                                                                     'pozostałości '
                                                                                                                                                                                                                     '- '
                                                                                                                                                                                                                     'dobre '
                                                                                                                                                                                                                     'numery '
                                                                                                                                                                                                                     'na '
                                                                                                                                                                                                                     'własne '
                                                                                                                                                                                                                     'buffy.',
 'Partners: close combat': 'Partnerzy: walka wręcz',
 'Partners: magic': 'Partnerzy: magia',
 'Partners: ranged': 'Partnerzy: walka na dystans',
 'Pets': 'Zwierzaki',
 'Pick a card on the left. The game files hold its skills, looks and resistances; the points (attack, defence, element, HP/MP) and the upgrade bonus are counted by the server.': 'Wybierz '
                                                                                                                                                                                  'kartę '
                                                                                                                                                                                  'po '
                                                                                                                                                                                  'lewej. '
                                                                                                                                                                                  'Pliki '
                                                                                                                                                                                  'gry '
                                                                                                                                                                                  'trzymają '
                                                                                                                                                                                  'jej '
                                                                                                                                                                                  'umiejętności, '
                                                                                                                                                                                  'wygląd '
                                                                                                                                                                                  'i '
                                                                                                                                                                                  'odporności; '
                                                                                                                                                                                  'punkty '
                                                                                                                                                                                  '(atak, '
                                                                                                                                                                                  'obrona, '
                                                                                                                                                                                  'żywioł, '
                                                                                                                                                                                  'PŻ/PM) '
                                                                                                                                                                                  'i '
                                                                                                                                                                                  'premię '
                                                                                                                                                                                  'za '
                                                                                                                                                                                  'ulepszenie '
                                                                                                                                                                                  'liczy '
                                                                                                                                                                                  'serwer.',
 'Pick a skill that already looks the way you want: the new one gets its animation, effect and icon. Then change what it does. Empty fields stay as they are.': 'Wybierz '
                                                                                                                                                                'umiejętność, '
                                                                                                                                                                'która '
                                                                                                                                                                'już '
                                                                                                                                                                'wygląda '
                                                                                                                                                                'tak, '
                                                                                                                                                                'jak '
                                                                                                                                                                'chcesz: '
                                                                                                                                                                'nowa '
                                                                                                                                                                'dostanie '
                                                                                                                                                                'jej '
                                                                                                                                                                'animację, '
                                                                                                                                                                'efekt '
                                                                                                                                                                'i '
                                                                                                                                                                'ikonę. '
                                                                                                                                                                'Potem '
                                                                                                                                                                'zmień, '
                                                                                                                                                                'co '
                                                                                                                                                                'robi. '
                                                                                                                                                                'Puste '
                                                                                                                                                                'pola '
                                                                                                                                                                'zostają '
                                                                                                                                                                'bez '
                                                                                                                                                                'zmian.',
 'Pick an effect in the list and check the numbers.': 'Wybierz efekt z listy i sprawdź liczby.',
 'Place on the skill bar': 'Miejsce na pasku umiejętności',
 'Put it in': 'Wstaw',
 'Right': 'Prawa',
 'Second number': 'Druga liczba',
 'Skills and buffs': 'Umiejętności i buffy',
 'Skills in the order of the skill bar, with the average of all active skills at the top. Double-click opens a skill.': 'Umiejętności '
                                                                                                                        'w '
                                                                                                                        'kolejności '
                                                                                                                        'z '
                                                                                                                        'paska, '
                                                                                                                        'a '
                                                                                                                        'na '
                                                                                                                        'górze '
                                                                                                                        'średnia '
                                                                                                                        'wszystkich '
                                                                                                                        'aktywnych. '
                                                                                                                        'Podwójne '
                                                                                                                        'kliknięcie '
                                                                                                                        'otwiera '
                                                                                                                        'umiejętność.',
 'Specialist cards and their skills': 'Karty specjalisty i ich umiejętności',
 'Specialist cards and their skills…': 'Karty specjalisty i ich umiejętności…',
 'The first number grows with the level': 'Pierwsza liczba rośnie z poziomem',
 'This number is taken or out of range (1 to 32767).': 'Ten numer jest zajęty albo poza zakresem (1 do '
                                                       '32767).',
 'Times and costs of many skills…': 'Czasy i koszty wielu umiejętności naraz…',
 'Two classes or cards side by side': 'Dwie klasy albo karty obok siebie',
 'Two classes or cards side by side…': 'Dwie klasy albo karty obok siebie…',
 'Type words from the sentence, for example: movement speed, summons, or the name of a buff. Double-click opens the record.': 'Wpisz '
                                                                                                                              'słowa '
                                                                                                                              'ze '
                                                                                                                              'zdania, '
                                                                                                                              'na '
                                                                                                                              'przykład: '
                                                                                                                              'szybkość '
                                                                                                                              'poruszania, '
                                                                                                                              'przywołuje, '
                                                                                                                              'albo '
                                                                                                                              'nazwę '
                                                                                                                              'buffa. '
                                                                                                                              'Podwójne '
                                                                                                                              'kliknięcie '
                                                                                                                              'otwiera '
                                                                                                                              'rekord.',
 'What it does': 'Co robi',
 'Who has this effect?': 'Kto ma ten efekt?',
 'Who has this effect?…': 'Kto ma ten efekt?…',
 'Your server must know the new skill too.': 'Twój serwer też musi znać nową umiejętność.',
 'action': 'czynność',
 'active': 'aktywna',
 'card': 'karta',
 'cooldown': 'odnowienie',
 'effect name': 'nazwa efektu',
 'free': 'wolne',
 'job level': 'poziom zawodu',
 'monster skill': 'potwora',
 'no free place': 'brak wolnego miejsca',
 'partner skill': 'partnera',
 'passive': 'pasywna',
 'sentence': 'zdanie',
 'what it does': 'co robi'})
MSG_PL.update({'Skill {} is ready:': 'Umiejętność {} jest gotowa:',
 '{} active skills  ·  cooldown {} s  ·  MP {}  ·  cast {} s\nrange {}  ·  {} hit an area  ·  {} help yourself or allies': '{} '
                                                                                                                           'aktywnych  '
                                                                                                                           '·  '
                                                                                                                           'odnowienie '
                                                                                                                           '{} '
                                                                                                                           's  '
                                                                                                                           '·  '
                                                                                                                           'PM '
                                                                                                                           '{}  '
                                                                                                                           '·  '
                                                                                                                           'rzucanie '
                                                                                                                           '{} '
                                                                                                                           's\n'
                                                                                                                           'zasięg '
                                                                                                                           '{}  '
                                                                                                                           '·  '
                                                                                                                           '{} '
                                                                                                                           'trafia '
                                                                                                                           'obszar  '
                                                                                                                           '·  '
                                                                                                                           '{} '
                                                                                                                           'pomaga '
                                                                                                                           'tobie '
                                                                                                                           'lub '
                                                                                                                           'sojusznikom',
 '{} effects in the game. Type what you look for.': '{} efektów w grze. Wpisz, czego szukasz.'})

PL.update({'Effects in words: every item, monster, skill and buff shows what it does in the sentences of the game with the real numbers. Effects can be looked up ("Who has this effect?") and put in by words.': 'Efekty '
                                                                                                                                                                                                        'słowami: '
                                                                                                                                                                                                        'każdy '
                                                                                                                                                                                                        'przedmiot, '
                                                                                                                                                                                                        'potwór, '
                                                                                                                                                                                                        'umiejętność '
                                                                                                                                                                                                        'i '
                                                                                                                                                                                                        'buff '
                                                                                                                                                                                                        'pokazuje, '
                                                                                                                                                                                                        'co '
                                                                                                                                                                                                        'robi, '
                                                                                                                                                                                                        'zdaniami '
                                                                                                                                                                                                        'z '
                                                                                                                                                                                                        'gry '
                                                                                                                                                                                                        'z '
                                                                                                                                                                                                        'prawdziwymi '
                                                                                                                                                                                                        'liczbami. '
                                                                                                                                                                                                        'Efektów '
                                                                                                                                                                                                        'można '
                                                                                                                                                                                                        'szukać '
                                                                                                                                                                                                        '(„Kto '
                                                                                                                                                                                                        'ma '
                                                                                                                                                                                                        'ten '
                                                                                                                                                                                                        'efekt?”) '
                                                                                                                                                                                                        'i '
                                                                                                                                                                                                        'wstawiać '
                                                                                                                                                                                                        'je '
                                                                                                                                                                                                        'słowami.',
 'New skill step by step, two classes or specialist cards side by side, all specialist cards with their skills, and buffs nobody gives (Tools - Skills and buffs).': 'Nowa '
                                                                                                                                                                     'umiejętność '
                                                                                                                                                                     'krok '
                                                                                                                                                                     'po '
                                                                                                                                                                     'kroku, '
                                                                                                                                                                     'dwie '
                                                                                                                                                                     'klasy '
                                                                                                                                                                     'albo '
                                                                                                                                                                     'karty '
                                                                                                                                                                     'specjalisty '
                                                                                                                                                                     'obok '
                                                                                                                                                                     'siebie, '
                                                                                                                                                                     'wszystkie '
                                                                                                                                                                     'karty '
                                                                                                                                                                     'z '
                                                                                                                                                                     'umiejętnościami '
                                                                                                                                                                     'i '
                                                                                                                                                                     'buffy, '
                                                                                                                                                                     'których '
                                                                                                                                                                     'nic '
                                                                                                                                                                     'nie '
                                                                                                                                                                     'daje '
                                                                                                                                                                     '(Narzędzia '
                                                                                                                                                                     '- '
                                                                                                                                                                     'Umiejętności '
                                                                                                                                                                     'i '
                                                                                                                                                                     'buffy).'})
MSG_PL.update({'used by monster {}': 'używa jej potwór {}'})

PL.update({'Add the icon to the game': 'Dodaj ikonę do gry',
 'Background: icon number (empty = none)': 'Tło: numer ikony (puste = brak)',
 'Both pictures are the same.': 'Oba obrazki są takie same.',
 'Click a picture in the Gallery first.': 'Najpierw kliknij obrazek w Galerii.',
 'Click an icon in the Gallery (NSipData) or pick an item in the Database first.': 'Najpierw kliknij ikonę w '
                                                                                   'Galerii (NSipData) albo '
                                                                                   'wybierz przedmiot w '
                                                                                   'Bazie danych.',
 'Click where the middle of the pasted part should be.': 'Kliknij tam, gdzie ma być środek wklejanego '
                                                         'fragmentu.',
 'Colour under it…': 'Kolor pod spodem…',
 'Compared by shape and colours, the closest first. Click one to open it in the Gallery.': 'Porównane '
                                                                                           'kształtem i '
                                                                                           'kolorami, '
                                                                                           'najbliższe na '
                                                                                           'początku. '
                                                                                           'Kliknij jedną, '
                                                                                           'żeby otworzyć ją '
                                                                                           'w Galerii.',
 'Comparing…': 'Porównuję…',
 'Cut out': 'Wytnij',
 'Drawing on a picture: select a part, copy, cut, paste, mirror and turn. Your pictures are resized in much better quality.': 'Rysowanie '
                                                                                                                              'po '
                                                                                                                              'obrazku: '
                                                                                                                              'zaznaczanie '
                                                                                                                              'fragmentu, '
                                                                                                                              'kopiowanie, '
                                                                                                                              'wycinanie, '
                                                                                                                              'wklejanie, '
                                                                                                                              'lustro '
                                                                                                                              'i '
                                                                                                                              'obrót. '
                                                                                                                              'Twoje '
                                                                                                                              'obrazki '
                                                                                                                              'zmieniają '
                                                                                                                              'rozmiar '
                                                                                                                              'w '
                                                                                                                              'dużo '
                                                                                                                              'lepszej '
                                                                                                                              'jakości.',
 'Edge of the background kept on top (pixels)': 'Brzeg tła zostawiony na wierzchu (piksele)',
 'Folder for the icons': 'Folder na ikony',
 'Four times larger': 'Cztery razy większe',
 'Give it to item number (empty = nobody)': 'Daj ją przedmiotowi numer (puste = nikomu)',
 'How much of the icon it fills %': 'Ile ikony wypełnia %',
 'Icon from your own picture': 'Ikona z własnego obrazka',
 'Icon from your own picture…': 'Ikona z własnego obrazka…',
 'Icon pack': 'Paczka ikon',
 'Icons of items into a folder': 'Ikony przedmiotów do folderu',
 'Icons of items into a folder (by name)…': 'Ikony przedmiotów do folderu (z nazwami)…',
 'Icons that look like this one': 'Ikony podobne do tej',
 'Icons that look like this one…': 'Ikony podobne do tej…',
 'Left button draws, right button takes the colour under the mouse. Select marks a part to copy, mirror or turn. Apply puts the picture back; Save writes the file.': 'Lewy '
                                                                                                                                                                      'przycisk '
                                                                                                                                                                      'rysuje, '
                                                                                                                                                                      'prawy '
                                                                                                                                                                      'pobiera '
                                                                                                                                                                      'kolor '
                                                                                                                                                                      'spod '
                                                                                                                                                                      'myszy. '
                                                                                                                                                                      '„Zaznacz” '
                                                                                                                                                                      'wybiera '
                                                                                                                                                                      'fragment '
                                                                                                                                                                      'do '
                                                                                                                                                                      'skopiowania, '
                                                                                                                                                                      'odbicia '
                                                                                                                                                                      'lub '
                                                                                                                                                                      'obrócenia. '
                                                                                                                                                                      'Zastosuj '
                                                                                                                                                                      'wstawia '
                                                                                                                                                                      'obrazek '
                                                                                                                                                                      'z '
                                                                                                                                                                      'powrotem; '
                                                                                                                                                                      'Zapisz '
                                                                                                                                                                      'zapisuje '
                                                                                                                                                                      'plik.',
 'Left your picture, then the icon enlarged and in its real size.': 'Po lewej Twój obrazek, dalej ikona '
                                                                    'powiększona i w prawdziwej wielkości.',
 'Mirror ↔': 'Lustro ↔',
 'Mirror ↕': 'Lustro ↕',
 'Move the mouse over the picture: left of the line is the old one, right of it the new one.': 'Przesuwaj '
                                                                                               'mysz po '
                                                                                               'obrazku: po '
                                                                                               'lewej od '
                                                                                               'linii jest '
                                                                                               'stary, po '
                                                                                               'prawej nowy.',
 'NSipData.NOS was not found in the game folder.': 'Nie znaleziono NSipData.NOS w folderze gry.',
 'Old and new picture': 'Stary i nowy obrazek',
 'Old and new picture with a slider…': 'Stary i nowy obrazek z suwakiem…',
 'Open an archive in the Gallery and narrow the list with the filter box first (up to 2000 pictures).': 'Najpierw '
                                                                                                        'otwórz '
                                                                                                        'archiwum '
                                                                                                        'w '
                                                                                                        'Galerii '
                                                                                                        'i '
                                                                                                        'zawęź '
                                                                                                        'listę '
                                                                                                        'filtrem '
                                                                                                        '(do '
                                                                                                        '2000 '
                                                                                                        'obrazków).',
 'Paste': 'Wklej',
 'Pick a PNG (best with a transparent background) or the number of an icon. It is cut to its edges, resized in good quality, and gets an outline and a shadow like the icons of the game.': 'Wybierz '
                                                                                                                                                                                            'PNG '
                                                                                                                                                                                            '(najlepiej '
                                                                                                                                                                                            'z '
                                                                                                                                                                                            'przezroczystym '
                                                                                                                                                                                            'tłem) '
                                                                                                                                                                                            'albo '
                                                                                                                                                                                            'numer '
                                                                                                                                                                                            'ikony. '
                                                                                                                                                                                            'Obrazek '
                                                                                                                                                                                            'zostanie '
                                                                                                                                                                                            'przycięty '
                                                                                                                                                                                            'do '
                                                                                                                                                                                            'brzegów, '
                                                                                                                                                                                            'zmniejszony '
                                                                                                                                                                                            'w '
                                                                                                                                                                                            'dobrej '
                                                                                                                                                                                            'jakości '
                                                                                                                                                                                            'i '
                                                                                                                                                                                            'dostanie '
                                                                                                                                                                                            'obrys '
                                                                                                                                                                                            'i '
                                                                                                                                                                                            'cień '
                                                                                                                                                                                            'jak '
                                                                                                                                                                                            'ikony '
                                                                                                                                                                                            'z '
                                                                                                                                                                                            'gry.',
 'Pick a kind of items in the list first.': 'Najpierw wybierz rodzaj przedmiotów z listy.',
 'Pick a picture first.': 'Najpierw wybierz obrazek.',
 'Pick one or more kinds of items (Ctrl + click). Every icon becomes a PNG named after its item.': 'Wybierz '
                                                                                                   'jeden '
                                                                                                   'lub '
                                                                                                   'więcej '
                                                                                                   'rodzajów '
                                                                                                   'przedmiotów '
                                                                                                   '(Ctrl + '
                                                                                                   'klik). '
                                                                                                   'Każda '
                                                                                                   'ikona '
                                                                                                   'zapisze '
                                                                                                   'się jako '
                                                                                                   'PNG z '
                                                                                                   'nazwą '
                                                                                                   'przedmiotu.',
 'Picture for the icon': 'Obrazek na ikonę',
 'Picture: icon number': 'Obrazek: numer ikony',
 'Pictures and icons': 'Obrazki i ikony',
 'Pictures: an icon from your own PNG (outline, shadow, background), icons that look alike, icon packs, icons of a category into a folder, and the old and new picture under one slider.': 'Obrazki: '
                                                                                                                                                                                           'ikona '
                                                                                                                                                                                           'z '
                                                                                                                                                                                           'własnego '
                                                                                                                                                                                           'PNG '
                                                                                                                                                                                           '(obrys, '
                                                                                                                                                                                           'cień, '
                                                                                                                                                                                           'tło), '
                                                                                                                                                                                           'podobne '
                                                                                                                                                                                           'ikony, '
                                                                                                                                                                                           'paczki '
                                                                                                                                                                                           'ikon, '
                                                                                                                                                                                           'ikony '
                                                                                                                                                                                           'kategorii '
                                                                                                                                                                                           'do '
                                                                                                                                                                                           'folderu '
                                                                                                                                                                                           'oraz '
                                                                                                                                                                                           'stary '
                                                                                                                                                                                           'i '
                                                                                                                                                                                           'nowy '
                                                                                                                                                                                           'obrazek '
                                                                                                                                                                                           'pod '
                                                                                                                                                                                           'jednym '
                                                                                                                                                                                           'suwakiem.',
 'Put an icon pack in…': 'Wczytaj paczkę ikon…',
 'Save the icons…': 'Zapisz ikony…',
 'Save the pictures in the list as an icon pack…': 'Zapisz obrazki z listy jako paczkę ikon…',
 'Select': 'Zaznacz',
 'Selected part (or all of it)': 'Zaznaczony fragment (albo całość)',
 'Size of the icon in pixels': 'Wielkość ikony w pikselach',
 'There are no pictures named by number in this file.': 'W tym pliku nie ma obrazków nazwanych numerem.',
 'Thin outline': 'Cienki obrys',
 'This archive holds no pictures.': 'To archiwum nie zawiera obrazków.',
 'This icon is empty or missing.': 'Ta ikona jest pusta albo jej nie ma.',
 'This picture is new - there is no older one to compare with.': 'Ten obrazek jest nowy - nie ma starszego '
                                                                 'do porównania.',
 'Turn ⟳': 'Obróć ⟳',
 'Your picture (PNG)…': 'Twój obrazek (PNG)…',
 'number here': 'numer tutaj',
 'number in the pack': 'numer w paczce',
 'old': 'stary'})
MSG_PL.update({'New icon #{}': 'Nowa ikona #{}',
 '{}  {}: {} pictures are in. Press Save to write the file. To use a new icon, type its new number as Icon number in an item.': '{}  '
                                                                                                                                '{}: '
                                                                                                                                'wczytano '
                                                                                                                                'obrazków: '
                                                                                                                                '{}. '
                                                                                                                                'Naciśnij '
                                                                                                                                'Zapisz, '
                                                                                                                                'żeby '
                                                                                                                                'zapisać '
                                                                                                                                'plik. '
                                                                                                                                'Żeby '
                                                                                                                                'użyć '
                                                                                                                                'nowej '
                                                                                                                                'ikony, '
                                                                                                                                'wpisz '
                                                                                                                                'jej '
                                                                                                                                'nowy '
                                                                                                                                'numer '
                                                                                                                                'jako '
                                                                                                                                'Numer '
                                                                                                                                'ikony '
                                                                                                                                'w '
                                                                                                                                'przedmiocie.',
 '{} icons saved in {}': 'Zapisano ikony ({}) w {}',
 '{} pictures saved in {}': 'Zapisano obrazki ({}) w {}',
 '{} pictures, {} of their numbers are already used here.\n\nYes = replace the pictures under these numbers\nNo = add all of them under new numbers': 'Obrazków: '
                                                                                                                                                      '{}, '
                                                                                                                                                      'z '
                                                                                                                                                      'tego '
                                                                                                                                                      'numerów '
                                                                                                                                                      'już '
                                                                                                                                                      'tu '
                                                                                                                                                      'zajętych: '
                                                                                                                                                      '{}.\n'
                                                                                                                                                      '\n'
                                                                                                                                                      'Tak '
                                                                                                                                                      '= '
                                                                                                                                                      'podmień '
                                                                                                                                                      'obrazki '
                                                                                                                                                      'pod '
                                                                                                                                                      'tymi '
                                                                                                                                                      'numerami\n'
                                                                                                                                                      'Nie '
                                                                                                                                                      '= '
                                                                                                                                                      'dodaj '
                                                                                                                                                      'wszystkie '
                                                                                                                                                      'pod '
                                                                                                                                                      'nowymi '
                                                                                                                                                      'numerami'})

PL.update({'All animations into a folder…': 'Wszystkie animacje do folderu…',
 'All animations of a monster into a folder': 'Wszystkie animacje potwora do folderu',
 'All animations of a monster into a folder…': 'Wszystkie animacje potwora do folderu…',
 'Animations: frames from one big sheet, and moving frames that jump.': 'Animacje: klatki z jednego dużego '
                                                                        'arkusza i przesuwanie klatek, które '
                                                                        'skaczą.',
 'Arrows move all frames': 'Strzałki przesuwają wszystkie klatki',
 'Brightness %': 'Jasność %',
 'Character': 'Postać',
 'Characters and animations': 'Postacie i animacje',
 'Characters: a new look of a monster in other colours (its own number), all animations of a monster into a folder, clothes side by side, pets and partners.': 'Postacie: '
                                                                                                                                                               'nowy '
                                                                                                                                                               'wygląd '
                                                                                                                                                               'potwora '
                                                                                                                                                               'w '
                                                                                                                                                               'innych '
                                                                                                                                                               'kolorach '
                                                                                                                                                               '(z '
                                                                                                                                                               'własnym '
                                                                                                                                                               'numerem), '
                                                                                                                                                               'wszystkie '
                                                                                                                                                               'animacje '
                                                                                                                                                               'potwora '
                                                                                                                                                               'do '
                                                                                                                                                               'folderu, '
                                                                                                                                                               'stroje '
                                                                                                                                                               'obok '
                                                                                                                                                               'siebie, '
                                                                                                                                                               'zwierzaki '
                                                                                                                                                               'i '
                                                                                                                                                               'partnerzy.',
 'Clothes side by side': 'Stroje obok siebie',
 'Clothes side by side…': 'Stroje obok siebie…',
 'Colour (turn)': 'Kolor (obrót)',
 'Frames from one sheet (PNG)…': 'Klatki z jednego arkusza (PNG)…',
 'Give the new look to monster number': 'Daj nowy wygląd potworowi numer',
 'How many frames in one row?': 'Ile klatek w jednym rzędzie?',
 'How many rows?': 'Ile rzędów?',
 'Look of monster number': 'Wygląd potwora numer',
 'Make a new monster for it (number above = free number)': 'Zrób dla niego nowego potwora (numer wyżej = '
                                                           'wolny numer)',
 'Make the new look': 'Zrób nowy wygląd',
 'Making the new look…': 'Robię nowy wygląd…',
 'Move the sliders until the monster looks right. The game gets a copy of all its pictures in these colours under a new look number, and the monster you name here wears it. The old look stays for everybody else. Try the new look in the game before you share it.': 'Przesuwaj '
                                                                                                                                                                                                                                                                        'suwaki, '
                                                                                                                                                                                                                                                                        'aż '
                                                                                                                                                                                                                                                                        'potwór '
                                                                                                                                                                                                                                                                        'wygląda '
                                                                                                                                                                                                                                                                        'dobrze. '
                                                                                                                                                                                                                                                                        'Gra '
                                                                                                                                                                                                                                                                        'dostanie '
                                                                                                                                                                                                                                                                        'kopię '
                                                                                                                                                                                                                                                                        'wszystkich '
                                                                                                                                                                                                                                                                        'jego '
                                                                                                                                                                                                                                                                        'obrazków '
                                                                                                                                                                                                                                                                        'w '
                                                                                                                                                                                                                                                                        'tych '
                                                                                                                                                                                                                                                                        'kolorach '
                                                                                                                                                                                                                                                                        'pod '
                                                                                                                                                                                                                                                                        'nowym '
                                                                                                                                                                                                                                                                        'numerem '
                                                                                                                                                                                                                                                                        'wyglądu, '
                                                                                                                                                                                                                                                                        'a '
                                                                                                                                                                                                                                                                        'potwór '
                                                                                                                                                                                                                                                                        'podany '
                                                                                                                                                                                                                                                                        'tutaj '
                                                                                                                                                                                                                                                                        'go '
                                                                                                                                                                                                                                                                        'założy. '
                                                                                                                                                                                                                                                                        'Stary '
                                                                                                                                                                                                                                                                        'wygląd '
                                                                                                                                                                                                                                                                        'zostaje '
                                                                                                                                                                                                                                                                        'dla '
                                                                                                                                                                                                                                                                        'reszty. '
                                                                                                                                                                                                                                                                        'Sprawdź '
                                                                                                                                                                                                                                                                        'nowy '
                                                                                                                                                                                                                                                                        'wygląd '
                                                                                                                                                                                                                                                                        'w '
                                                                                                                                                                                                                                                                        'grze, '
                                                                                                                                                                                                                                                                        'zanim '
                                                                                                                                                                                                                                                                        'go '
                                                                                                                                                                                                                                                                        'udostępnisz.',
 'Name of the new monster': 'Nazwa nowego potwora',
 'New look (other colours)…': 'Nowy wygląd (inne kolory)…',
 'New look of a monster (other colours)': 'Nowy wygląd potwora (inne kolory)',
 'New look of a monster (other colours)…': 'Nowy wygląd potwora (inne kolory)…',
 'One character in every variant of a layer, with the names of the items. Click a picture to open that item.': 'Jedna '
                                                                                                               'postać '
                                                                                                               'we '
                                                                                                               'wszystkich '
                                                                                                               'wariantach '
                                                                                                               'warstwy, '
                                                                                                               'z '
                                                                                                               'nazwami '
                                                                                                               'przedmiotów. '
                                                                                                               'Kliknij '
                                                                                                               'obrazek, '
                                                                                                               'żeby '
                                                                                                               'otworzyć '
                                                                                                               'przedmiot.',
 'Pets and partners': 'Zwierzaki i partnerzy',
 'Pets and partners…': 'Zwierzaki i partnerzy…',
 'Pets have stars in the game files. Partners are found by their growth numbers, so a few other helpers are in the list too. Double-click opens the record.': 'Zwierzaki '
                                                                                                                                                              'mają '
                                                                                                                                                              'w '
                                                                                                                                                              'plikach '
                                                                                                                                                              'gry '
                                                                                                                                                              'gwiazdki. '
                                                                                                                                                              'Partnerów '
                                                                                                                                                              'rozpoznaję '
                                                                                                                                                              'po '
                                                                                                                                                              'liczbach '
                                                                                                                                                              'rozwoju, '
                                                                                                                                                              'więc '
                                                                                                                                                              'na '
                                                                                                                                                              'liście '
                                                                                                                                                              'jest '
                                                                                                                                                              'też '
                                                                                                                                                              'kilku '
                                                                                                                                                              'innych '
                                                                                                                                                              'pomocników. '
                                                                                                                                                              'Podwójne '
                                                                                                                                                              'kliknięcie '
                                                                                                                                                              'otwiera '
                                                                                                                                                              'rekord.',
 'Picture with all frames': 'Obrazek ze wszystkimi klatkami',
 'Strength of the colours %': 'Siła kolorów %',
 'The cross is the point the game puts on the ground. When a figure jumps while it is animated, move that frame with the arrow keys until it stands like the one before (shown faintly).': 'Krzyżyk '
                                                                                                                                                                                           'to '
                                                                                                                                                                                           'punkt, '
                                                                                                                                                                                           'który '
                                                                                                                                                                                           'gra '
                                                                                                                                                                                           'stawia '
                                                                                                                                                                                           'na '
                                                                                                                                                                                           'ziemi. '
                                                                                                                                                                                           'Gdy '
                                                                                                                                                                                           'postać '
                                                                                                                                                                                           'skacze '
                                                                                                                                                                                           'w '
                                                                                                                                                                                           'animacji, '
                                                                                                                                                                                           'przesuń '
                                                                                                                                                                                           'tę '
                                                                                                                                                                                           'klatkę '
                                                                                                                                                                                           'strzałkami, '
                                                                                                                                                                                           'aż '
                                                                                                                                                                                           'stanie '
                                                                                                                                                                                           'jak '
                                                                                                                                                                                           'poprzednia '
                                                                                                                                                                                           '(widoczna '
                                                                                                                                                                                           'blado).',
 'The sprite files (NSpnData and NSppData, for monsters NSmnData and NSmpData) are not in the game folder.': 'W '
                                                                                                             'folderze '
                                                                                                             'gry '
                                                                                                             'nie '
                                                                                                             'ma '
                                                                                                             'plików '
                                                                                                             'postaci '
                                                                                                             '(NSpnData '
                                                                                                             'i '
                                                                                                             'NSppData, '
                                                                                                             'a '
                                                                                                             'dla '
                                                                                                             'potworów '
                                                                                                             'NSmnData '
                                                                                                             'i '
                                                                                                             'NSmpData).',
 'This number is taken.': 'Ten numer jest zajęty.',
 'What changes': 'Co się zmienia',
 'Where the frames stand (move them)': 'Gdzie stoją klatki (przesuwanie)',
 'Where the frames stand (move them)…': 'Gdzie stoją klatki (przesuwanie)…',
 'frame': 'klatka',
 'free number': 'wolny numer',
 'partner': 'partner',
 'pet': 'zwierzak',
 'stars': 'gwiazdki'})
MSG_PL.update({'New look {} is ready and monster {} wears it. Press Save to write the files.': 'Nowy wygląd {} jest gotowy '
                                                                                 'i nosi go potwór {}. '
                                                                                 'Naciśnij Zapisz, żeby '
                                                                                 'zapisać pliki.',
 'Sprite #{} now has {} frames (it had {}). Press Save to write the file.': 'Sprite #{} ma teraz {} klatek '
                                                                            '(miał {}). Naciśnij Zapisz, '
                                                                            'żeby zapisać plik.',
 'Writing {} animations…': 'Zapisuję animacje: {}…',
 '{} animations (GIF and PNG) saved in {}': 'Zapisano animacje ({}, GIF i PNG) w {}',
 '{} variants': 'wariantów: {}'})

PL.update({'All sounds and music…': 'Wszystkie dźwięki i muzyka…',
 'Another sound': 'Inny dźwięk',
 'Another sound…': 'Inny dźwięk…',
 'At most seconds (empty = all)': 'Najwyżej sekund (puste = całość)',
 'Change them': 'Zmień je',
 'Fade out over seconds': 'Wyciszanie przez sekund',
 'Give this music to the picked maps': 'Daj tę muzykę wybranym mapom',
 'It should sound like number:': 'Ma brzmieć jak numer:',
 'Louder, quieter, shorter': 'Głośniej, ciszej, krócej',
 'Louder, quieter, shorter…': 'Głośniej, ciszej, krócej…',
 'Loudness %': 'Głośność %',
 'Many sounds louder, quieter or shorter at once, MP3 files straight into the sound pack, new sounds, and the music of the maps for your server.': 'Wiele '
                                                                                                                                                   'dźwięków '
                                                                                                                                                   'naraz '
                                                                                                                                                   'głośniej, '
                                                                                                                                                   'ciszej '
                                                                                                                                                   'lub '
                                                                                                                                                   'krócej, '
                                                                                                                                                   'pliki '
                                                                                                                                                   'MP3 '
                                                                                                                                                   'prosto '
                                                                                                                                                   'do '
                                                                                                                                                   'paczki '
                                                                                                                                                   'dźwięków, '
                                                                                                                                                   'nowe '
                                                                                                                                                   'dźwięki '
                                                                                                                                                   'i '
                                                                                                                                                   'muzyka '
                                                                                                                                                   'map '
                                                                                                                                                   'dla '
                                                                                                                                                   'Twojego '
                                                                                                                                                   'serwera.',
 'Map name or number': 'Nazwa lub numer mapy',
 'Music': 'Muzyka',
 'Music of the maps (server)': 'Muzyka map (serwer)',
 'Music of the maps (server)…': 'Muzyka map (serwer)…',
 'Name or number': 'Nazwa lub numer',
 'New sound in the pack…': 'Nowy dźwięk w paczce…',
 'No music number': 'Bez numeru muzyki',
 'Number of the sound (see the list of all sounds), -1 = silence:': 'Numer dźwięku (zobacz listę wszystkich '
                                                                    'dźwięków), -1 = cisza:',
 'Number that gets new sounds:': 'Numer, który dostanie nowe dźwięki:',
 'Partners': 'Partnerzy',
 'Pick a row first.': 'Najpierw wybierz wiersz.',
 'Pick maps on the left and one music number on the right.': 'Wybierz mapy po lewej i jeden numer muzyki po '
                                                             'prawej.',
 'Pick the sounds first (Ctrl or Shift for several).': 'Najpierw zaznacz dźwięki (Ctrl lub Shift dla kilku).',
 'Pick the sounds first (Ctrl or Shift for several, Ctrl + A for all in the list).': 'Najpierw zaznacz '
                                                                                     'dźwięki (Ctrl lub '
                                                                                     'Shift dla kilku).',
 'Silence': 'Cisza',
 'Sound like another one': 'Brzmieć jak inny',
 'Sound like another one…': 'Brzmieć jak inny…',
 'Sounds': 'Dźwięki',
 'Sounds of places': 'Dźwięki miejsc',
 'Sounds: the list shows who plays every sound, and "Who sounds how" gives monsters and skills other sounds. Copied monsters and skills now sound like the original.': 'Dźwięki: '
                                                                                                                                                                       'lista '
                                                                                                                                                                       'pokazuje, '
                                                                                                                                                                       'kto '
                                                                                                                                                                       'gra '
                                                                                                                                                                       'każdy '
                                                                                                                                                                       'dźwięk, '
                                                                                                                                                                       'a '
                                                                                                                                                                       '„Kto '
                                                                                                                                                                       'jak '
                                                                                                                                                                       'brzmi” '
                                                                                                                                                                       'daje '
                                                                                                                                                                       'potworom '
                                                                                                                                                                       'i '
                                                                                                                                                                       'umiejętnościom '
                                                                                                                                                                       'inne '
                                                                                                                                                                       'dźwięki. '
                                                                                                                                                                       'Skopiowane '
                                                                                                                                                                       'potwory '
                                                                                                                                                                       'i '
                                                                                                                                                                       'umiejętności '
                                                                                                                                                                       'brzmią '
                                                                                                                                                                       'teraz '
                                                                                                                                                                       'jak '
                                                                                                                                                                       'oryginał.',
 'That one has no sounds.': 'Ten nie ma dźwięków.',
 'The files snd.pck and sndinfo.lst (folder wave) are needed for this.': 'Potrzebne są pliki snd.pck i '
                                                                         'sndinfo.lst (folder wave).',
 'The server tells the game which music number a map has; the number also picks the sounds of the place (wind, birds, steps). Pick maps on the left and a number on the right: it is kept in your server world and written to its SQL export (Map.Music).': 'Serwer '
                                                                                                                                                                                                                                                            'mówi '
                                                                                                                                                                                                                                                            'grze, '
                                                                                                                                                                                                                                                            'jaki '
                                                                                                                                                                                                                                                            'numer '
                                                                                                                                                                                                                                                            'muzyki '
                                                                                                                                                                                                                                                            'ma '
                                                                                                                                                                                                                                                            'mapa; '
                                                                                                                                                                                                                                                            'numer '
                                                                                                                                                                                                                                                            'wybiera '
                                                                                                                                                                                                                                                            'też '
                                                                                                                                                                                                                                                            'dźwięki '
                                                                                                                                                                                                                                                            'miejsca '
                                                                                                                                                                                                                                                            '(wiatr, '
                                                                                                                                                                                                                                                            'ptaki, '
                                                                                                                                                                                                                                                            'kroki). '
                                                                                                                                                                                                                                                            'Zaznacz '
                                                                                                                                                                                                                                                            'mapy '
                                                                                                                                                                                                                                                            'po '
                                                                                                                                                                                                                                                            'lewej '
                                                                                                                                                                                                                                                            'i '
                                                                                                                                                                                                                                                            'numer '
                                                                                                                                                                                                                                                            'po '
                                                                                                                                                                                                                                                            'prawej: '
                                                                                                                                                                                                                                                            'zapisze '
                                                                                                                                                                                                                                                            'się '
                                                                                                                                                                                                                                                            'w '
                                                                                                                                                                                                                                                            'świecie '
                                                                                                                                                                                                                                                            'serwera '
                                                                                                                                                                                                                                                            'i '
                                                                                                                                                                                                                                                            'trafi '
                                                                                                                                                                                                                                                            'do '
                                                                                                                                                                                                                                                            'eksportu '
                                                                                                                                                                                                                                                            'SQL '
                                                                                                                                                                                                                                                            '(Map.Music).',
 'The sound pack is in use or read-only.\n\nClose the game (and the launcher) and try again.': 'Paczka '
                                                                                               'dźwięków '
                                                                                               'jest używana '
                                                                                               'albo tylko '
                                                                                               'do odczytu.\n'
                                                                                               '\n'
                                                                                               'Zamknij grę '
                                                                                               '(i launcher) '
                                                                                               'i spróbuj '
                                                                                               'ponownie.',
 'This works for monsters and skills.': 'To działa dla potworów i umiejętności.',
 'Voices and the program': 'Głosy i program',
 'When it plays': 'Kiedy gra',
 'Which sound the game plays when. Double-click plays it. You can give another sound, silence it, or make one monster or skill sound like another. Copies of monsters and skills made in this program get the sounds of the original by themselves.': 'Jaki '
                                                                                                                                                                                                                                                      'dźwięk '
                                                                                                                                                                                                                                                      'gra '
                                                                                                                                                                                                                                                      'kiedy. '
                                                                                                                                                                                                                                                      'Podwójne '
                                                                                                                                                                                                                                                      'kliknięcie '
                                                                                                                                                                                                                                                      'odtwarza. '
                                                                                                                                                                                                                                                      'Możesz '
                                                                                                                                                                                                                                                      'dać '
                                                                                                                                                                                                                                                      'inny '
                                                                                                                                                                                                                                                      'dźwięk, '
                                                                                                                                                                                                                                                      'wyciszyć '
                                                                                                                                                                                                                                                      'albo '
                                                                                                                                                                                                                                                      'sprawić, '
                                                                                                                                                                                                                                                      'żeby '
                                                                                                                                                                                                                                                      'potwór '
                                                                                                                                                                                                                                                      'lub '
                                                                                                                                                                                                                                                      'umiejętność '
                                                                                                                                                                                                                                                      'brzmiały '
                                                                                                                                                                                                                                                      'jak '
                                                                                                                                                                                                                                                      'inne. '
                                                                                                                                                                                                                                                      'Kopie '
                                                                                                                                                                                                                                                      'potworów '
                                                                                                                                                                                                                                                      'i '
                                                                                                                                                                                                                                                      'umiejętności '
                                                                                                                                                                                                                                                      'zrobione '
                                                                                                                                                                                                                                                      'w '
                                                                                                                                                                                                                                                      'programie '
                                                                                                                                                                                                                                                      'same '
                                                                                                                                                                                                                                                      'dostają '
                                                                                                                                                                                                                                                      'dźwięki '
                                                                                                                                                                                                                                                      'oryginału.',
 'Who sounds how': 'Kto jak brzmi',
 'Who sounds how (monsters, skills, places)…': 'Kto jak brzmi (potwory, umiejętności, miejsca)…',
 'Who sounds how…': 'Kto jak brzmi…',
 'appears': 'pojawia się',
 'attacks': 'atakuje',
 'critical hit': 'cios krytyczny',
 'dies': 'umiera',
 'goes off': 'działanie',
 'hits the target': 'trafia w cel',
 'is cast': 'rzucanie',
 'is hurt': 'obrywa',
 'music': 'muzyka',
 'plays': 'gra',
 'sounds of the place': 'dźwięki miejsca',
 'strikes': 'uderza',
 'walks': 'chodzi'})
MSG_PL.update({'Music set for {} maps': 'Ustawiono muzykę map: {}',
 'New sound {} is in the pack. Give it to a monster or skill in “Who sounds how”.': 'Nowy dźwięk {} jest w '
                                                                                    'paczce. Daj go '
                                                                                    'potworowi lub '
                                                                                    'umiejętności w „Kto jak '
                                                                                    'brzmi”.',
 'There is no sound {}.': 'Nie ma dźwięku {}.',
 'music {}': 'muzyka {}',
 'place {}': 'miejsce {}',
 '{} sounds': 'dźwięków: {}',
 '{} sounds changed, {} left out (music files and special formats)': 'Zmieniono dźwięków: {}, pominięto: {} '
                                                                     '(pliki muzyki i nietypowe formaty)',
 '{} sounds. 100 % = as loud as now, 0 = silent. The first original of the sound pack stays next to it as .bak. Close the game first.': 'Dźwięków: '
                                                                                                                                        '{}. '
                                                                                                                                        '100 '
                                                                                                                                        '% '
                                                                                                                                        '= '
                                                                                                                                        'tak '
                                                                                                                                        'głośno '
                                                                                                                                        'jak '
                                                                                                                                        'teraz, '
                                                                                                                                        '0 '
                                                                                                                                        '= '
                                                                                                                                        'cisza. '
                                                                                                                                        'Pierwszy '
                                                                                                                                        'oryginał '
                                                                                                                                        'paczki '
                                                                                                                                        'zostaje '
                                                                                                                                        'obok '
                                                                                                                                        'jako '
                                                                                                                                        '.bak. '
                                                                                                                                        'Najpierw '
                                                                                                                                        'zamknij '
                                                                                                                                        'grę.'})

MSG_TABLES = {"pl": MSG_PL, "de": i18n_de.MSG, "fr": i18n_fr.MSG}
TABLES = {"pl": PL, "de": i18n_de.UI, "fr": i18n_fr.UI}


def _system() -> str:
    try:
        code = (locale.getlocale()[0] or os.environ.get("LANG", "") or "").lower()
    except (ValueError, TypeError):
        code = ""
    for lang, starts in (("pl", ("pl", "polish")), ("de", ("de", "german")), ("fr", ("fr", "french"))):
        if code.startswith(starts):
            return lang
    return "en"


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


def _compile(table: dict):
    import re
    out = []
    for en, loc in table.items():
        if "{}" not in en:
            continue
        pat = "(.*?)".join(re.escape(x) for x in en.split("{}"))
        out.append((len(en), re.compile(pat, re.S), loc))
    out.sort(key=lambda t: -t[0])
    return out


_MSG = MSG_TABLES.get(LANG, {})
_PATTERNS = _compile(_MSG)


def M(text):
    """Translate a finished message (status bar, message box) - also when it has changing parts in it."""
    if not _MSG or not isinstance(text, str) or not text:
        return text
    if text in _MSG:
        return _MSG[text]
    if text in STRINGS:
        return STRINGS[text]
    for _, rx, loc in _PATTERNS:
        m = rx.fullmatch(text)
        if m:
            try:
                return loc.format(*m.groups())
            except (IndexError, KeyError):
                return text
    return text


class Boxes:
    """tkinter.messagebox with translated titles and texts."""
    def __init__(self, real) -> None:
        self._real = real

    def _call(self, name, title=None, message=None, **kw):
        return getattr(self._real, name)(M(title), M(message), **kw)

    def showerror(self, title=None, message=None, **kw):
        return self._call("showerror", title, message, **kw)

    def showinfo(self, title=None, message=None, **kw):
        return self._call("showinfo", title, message, **kw)

    def showwarning(self, title=None, message=None, **kw):
        return self._call("showwarning", title, message, **kw)

    def askyesno(self, title=None, message=None, **kw):
        return self._call("askyesno", title, message, **kw)

    def askokcancel(self, title=None, message=None, **kw):
        return self._call("askokcancel", title, message, **kw)

    def askyesnocancel(self, title=None, message=None, **kw):
        return self._call("askyesnocancel", title, message, **kw)
