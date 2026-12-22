# NosTale File Tools - instrukcja po polsku

[English](MANUAL.md) · [Deutsch](MANUAL.de.md) · [Français](MANUAL.fr.md)

Krótko i po kolei: jak zainstalować program i jak zrobić w nim najczęstsze rzeczy.
Wszystkie zmiany najpierw czekają w programie - do plików gry trafiają dopiero po kliknięciu **Zapisz**,
a stary plik zostaje obok jako `.bak`.

![Strona startowa](home.png)

## 1. Instalacja

1. Wejdź na stronę [Releases](https://github.com/Radivv/nostale-file-tools/releases/latest).
2. Pobierz **NosTaleFileTools-Setup.exe** (instalator: skrót w menu Start i na pulpicie, odinstalowanie
   w Panelu sterowania) albo samo **NosTaleFileTools.exe** (bez instalacji - po prostu uruchamiasz).
3. Przy pierwszym starcie program pokaże cztery kroki na start. Potem **Pokaż mi, jak…** prowadzi przez całe zadanie: złota
   ramka pokazuje, który przycisk nacisnąć.
   **Zrób przykładowy mod…** (menu Narzędzia) robi z Twojej gry mały mod w ośmiu krokach: miecz, ikona, boss, drop, mapa, paczka. Wszystko cofa jeden przycisk.

Nowa wersja: na stronie **O programie** pojawi się przycisk z numerem wersji. Jedno kliknięcie pobiera ją
i podmienia program sam (przed tym zapisz zmiany).

## 2. Pierwsze kroki

1. **Start → Wybierz…** - wskaż folder `NostaleData` swojego klienta.
2. **Baza danych → Zbuduj** - program czyta przedmioty, potwory, umiejętności, questy i nazwy (kilka sekund).
3. Szukasz narzędzia? **Ctrl + K** (albo „Znajdź narzędzie” na stronie Start) i wpisz słowo, np. *ikona*,
   *mapa*, *potwór*. Gwiazdka przypina narzędzie do strony Start.
4. Za dużo przycisków? **Więcej narzędzi → Tryb prosty (włącz / wyłącz)** zostawia tylko najważniejsze.

> Przed dużą zmianą: **Kopie plików gry → Zrób kopię teraz**. Jeśli coś pójdzie źle, przywracasz ją
> jednym kliknięciem.

## 3. Zmiana przedmiotu, potwora, umiejętności

![Baza danych](db_monster.png)

1. **Baza danych**, wybierz kategorię po lewej i kliknij rekord.
2. **Edytuj…** - zmieniasz liczby i nazwę (najedź myszką na pole, żeby przeczytać, co robi), **Zastosuj**, potem **Zapisz** na dole.
3. Wiele rekordów naraz: **Edytuj wiele rekordów w tabeli** - kliknij dwa razy liczbę i wpisz nową.
4. Potwór na inny poziom: **Przenieś potwora na inny poziom** - reszta przelicza się sama.

**Co robi umiejętność albo buff?** Kliknij rekord - po prawej, pod „Co robi”, są zdania z gry z prawdziwymi liczbami.
**Edytuj… → Efekty… → Dodaj efekt słowami** wstawia nowy efekt: szukasz zdania (np. *szybkość poruszania*) i wpisujesz liczbę.
W **Narzędzia → Umiejętności i buffy** jest też wyszukiwarka „Kto ma ten efekt?”, karty specjalisty i porównanie dwóch klas.

## 4. Nowe rzeczy

- **Nowy przedmiot / potwór z istniejącego:** zaznacz go i **Nowy z tego…**.
- **Cały zestaw naraz** (np. hełm, zbroja, rękawice, buty): **Kopiuj cały zestaw rekordów**, wpisz numery
  `4, 5, 10-12`, słowo do zamiany w nazwach i gotowe - nowe numery i nazwy we wszystkich językach.
- **Nowy quest krok po kroku:** polowanie (zabij X potworów) albo przyniesienie (przynieś X przedmiotów).
- **Nowy potwór krok po kroku:** wygląd od innego potwora, poziom, nazwa i dropy.
- **Daj komuś jeden przedmiot:** zaznacz go i **Zapisz wybrane rekordy do pliku**. Druga osoba robi
  **Wczytaj rekordy z pliku** - numery tekstów dopasują się same.

Pamiętaj: nowe numery musi znać też Twój serwer.

## 5. Teksty i tłumaczenia

![Edycja tekstu](edit_text.png)

- **Teksty okna gry** - przyciski, menu i komunikaty samego klienta, z drugim językiem obok.
- **Znajdź i zamień** w tekstach, **Możliwe literówki**, **sprawdzenie słowniczkiem**.
- **Tłumacz automatycznie** - DeepL albo LibreTranslate, potrzebny własny klucz. Znaczniki `[n]`, `%s`,
  `<pname>` zostają na miejscu. Sprawdź wynik przed publikacją.
- **Czcionki gry** - możesz wstawić własną czcionkę `.ttf` (i wrócić do oryginału).

## 6. Ikony i obrazki

![Galeria](gallery_maps.png)

- **Galeria** - kliknij obrazek, **Podmień…** i wybierz swój PNG (rozmiar dopasuje się sam).
- **Kolor, własne klatki ▾**: rysowanie po obrazku, podmiana wielu ikon z folderu (pliki nazwane numerem),
  zmiana koloru wielu obrazków naraz, animacja z plików PNG albo z jednego GIF-a.

**Własna ikona**: Narzędzia → **Obrazki i ikony → Ikona z własnego obrazka**. Wybierasz PNG, program sam go przycina,
zmniejsza, dodaje obrys i cień, a na końcu daje ikonę wskazanemu przedmiotowi.

**Nowy wygląd potwora**: Narzędzia → **Postacie i animacje → Nowy wygląd potwora**. Suwakami zmieniasz kolory, a program robi
kopię wszystkich obrazków pod nowym numerem - stary potwór zostaje bez zmian.

**Dźwięki**: Narzędzia → **Dźwięki → Kto jak brzmi**. Wybierasz potwora, słuchasz (podwójne kliknięcie) i dajesz mu inny dźwięk
albo „Brzmieć jak inny”. Własny MP3 wczytujesz przez „Nowy dźwięk w paczce”.

## 7. Mapy

![Edytor map](maps_edit.png)

- **Mapy → Wczytaj mapy**, wybierz mapę z listy.
- **Obiekty**: kliknij i przeciągnij, Kopiuj / Wklej (także na inną mapę), obrót, rozmiar.
- **Pola do chodzenia**: pędzel (do 30 pól), kształty: prostokąt, koło, linia. Na dole widać numer pola pod
  myszką.
- **Więcej ▾**: zablokuj pola pod obiektami, gdzie gracze nie dojdą, obróć całą mapę, nowa pusta mapa,
  kopiowanie pól między mapami, duży obraz z siatką do druku.

![Test ścieżki](maps_path.png)

**Mapa 3D**: przycisk **Mapa 3D** na stronie Mapy otwiera tę samą mapę w osobnym oknie. Lewy przycisk zaznacza
i przeciąga obiekty, prawy obraca widok, kółko przybliża, **W A S D** to lot. **Q / E** obraca obiekt, **R / F** podnosi
i opuszcza, **+ / -** zmienia wielkość, **Ctrl + D** kopiuje, **Delete** usuwa, **Ctrl + Z** cofa, **Ctrl + S** zapisuje.
Wiatraki, śnieg i lampy ruszają się jak w grze, a ziemia ma prawdziwe światło (wyłączysz to w „Pokaż”). Nowy obiekt: rozwiń „Modele z tej mapy”, kliknij obrazek i kliknij miejsce na mapie.

**Malowanie w 3D**: w mapie 3D wybierz „Zablokuj”, „Do chodzenia”, „Bezpieczne od potworów” albo „Niebezpieczne” i maluj lewym
przyciskiem (Esc kończy). Potwory i NPC świata serwera stoją na mapie ze swoimi obrazkami; razem z portalami przeciągasz je za nazwy. **Potwory i NPC** w panelu: wpisz nazwę, ile sztuk, kliknij na mapie.
   Mała mapa w rogu pokazuje, gdzie jesteś - kliknięcie przenosi. **Zapisz jako obrazek** robi zdjęcie widoku.
   **Kilka naraz** przy dodawaniu obiektów stawia np. mały las: ile sztuk, jak szeroko, losowy obrót i rozmiar. **Zablokuj pola pod spodem** dba o to, żeby nikt nie wchodził w drzewa.
   **Cała własna mapa od zera**: Mapy → Więcej → **Nowa pusta mapa**, potem **Własny teren tej mapy** (wzgórza, stawy, drogi) i **Udekoruj jak inna mapa** (drzewa i drobiazgi z mapy, która Ci się podoba), a w mapie 3D **Kształtuj teren** pędzlem, stawiaj drzewa, domy, potwory i portale.
   Podwójne kliknięcie zaznacza **całe drzewo** (pień i liście), a **Posadź więcej takich** stawia kolejne tam, gdzie klikniesz.
   **Kształtuj teren** działa na każdej mapie gry: mapa dostaje własne kopie ziemi, więc inne mapy się nie zmieniają. Pola do chodzenia popraw potem pędzlem.
   **Nowy portal**: kliknij, gdzie ma stać, wybierz mapę po nazwie, kliknij drugi koniec. **Przejdź na inną mapę** otwiera dowolną mapę w tym samym oknie.
   **Chodź po mapie**: postać idzie tam, gdzie klikniesz (albo W A S D), ściany zatrzymują, portale przenoszą na następną mapę.

**Własny model 3D**: Mapy → Więcej → „Własny model 3D z pliku (OBJ, STL)…”. Wybierz plik (może być STL z CAD-a albo do druku 3D),
wpisz wysokość na mapie, nadaj kolor albo obrazek i naciśnij „Wstaw do gry”. Model stanie na otwartej mapie i można go
przesuwać, obracać i powiększać jak każdy inny.

**Obrazki mapy** (Mapy → Więcej): minimapa, światło i cienie na ziemi, światło na postaciach. Program narysuje nową minimapę
z modeli 3D albo z pól do chodzenia, możesz też wstawić własny obrazek.

**Mapa do innego klienta**: „Zapisz całą mapę do pliku…” zapisuje mapę razem z modelami i teksturami, a w drugim kliencie wybierz
„Wstaw mapę z pliku…”. Numery, które są tam zajęte przez coś innego, program zmieni sam.

**Serwer**: w **Narzędzia → Serwer** ustawisz portale w obie strony, sprzedawców z szablonów, strefy potworów i questa od NPC.
„Wszystko dla serwera w jednym folderze” zapisuje komplet plików, a „Strona internetowa z Twoją bazą” robi stronę dla graczy
z dropami, mapami i sklepami. „Wszystkie mapy na jednej planszy” pokazuje cały świat serwera połączony portalami.

## 8. Paczki modów

- **Utwórz paczkę modów…** - wszystkie Twoje zmiany w jednym małym pliku `.ntmod`.
- **Paczki ▾**: obejrzyj paczkę przed nałożeniem, przetestuj ją na kopii klienta, zrób mniejszą paczkę
  (tylko teksty, tylko dane, tylko obrazki), stronę-galerię paczek albo zdejmij paczkę z powrotem.
- **Dla graczy**: zainstalowany program otwiera paczkę `.ntmod` podwójnym kliknięciem: małe okno, jeden przycisk „Zainstaluj”, drugi „Zdejmij”.
- **Przeciągnij i upuść**: paczkę, plik `.NOS`, mapę, model OBJ / STL albo obrazek możesz po prostu upuścić na okno programu.
- **Nałóż paczkę modów…** - przed nałożeniem widzisz każdą zmianę; oryginały zostają jako `.bak`.

## 9. Wygoda pracy

- **Zakładki w bazie danych**: znak **+** nad listą (albo **Ctrl + T**) otwiera drugą listę obok, **Ctrl + W** zamyka zakładkę.
- **Lista zadań moda**: Narzędzia → „Lista zadań moda…”. Podwójne kliknięcie odhacza zadanie. Zadanie można przypiąć do rekordu.
- **Własne skróty**: Narzędzia → „Własne skróty klawiszowe…”: wybierz narzędzie i naciśnij klawisze.
- **Większe litery**: Narzędzia → „Wielkość liter…” (do 150%).
- **Kilka klientów**: na stronie Start **Ostatnie ▾ → Moi klienci…**. Nadaj im nazwy i przełączaj podwójnym kliknięciem. Każdy ma
  własną bazę danych. Rekordy przeniesiesz tak: zaznacz, „Kopiuj zaznaczone rekordy”, przełącz klienta, „Wklej skopiowane rekordy”.

## 10. Gdy coś nie działa

- **Launcher Gameforge przywrócił pliki?** Program to zauważy przy starcie: **Po aktualizacji gry** wstawi
  Twoje zmiany jeszcze raz.
- **Co doszło w aktualizacji?** Na stronie Start pojawi się przycisk **Gra zaktualizowana: co nowego…** z listą nowych
  przedmiotów, potworów, ikon, map i modeli.
- **Błąd programu?** Okno z błędem zapisze raport do pliku i może otworzyć zgłoszenie na GitHubie (Twoja nazwa
  użytkownika jest z niego usuwana).
- **Cofnięcie zmian:** Ctrl + Z w mapach i rekordach, **Historia zmian** (także jednego rekordu), kopie plików
  gry albo pliki `.bak`.

- **Słowniczek i pytania** (Narzędzia) - co znaczą słowa takie jak *vnum* albo *BCard* i odpowiedzi na częste pytania.

Program nie zawiera żadnych plików gry. Używaj go do swoich modów i serwerów tam, gdzie to dozwolone.

## Efekty umiejętności

Narzędzia → Umiejętności i buffy → **Efekty: odtwarzanie i zmiana…** (najlepiej z zaznaczoną umiejętnością). Szukasz po nazwie
umiejętności albo numerze, obracasz myszą, zwalniasz suwakiem. **Nowe kolory**: ustaw kolor, rozmiar i tempo, naciśnij **Zrób z tego
nowy efekt**, wpisz numer umiejętności i **Daj umiejętności**. Na koniec **Zapisz** w głównym oknie.
