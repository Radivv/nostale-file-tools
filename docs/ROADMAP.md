# NosTale File Tools - duży plan dalszej pracy (road mapa)

Stan na 21 grudnia 2026, wersja 3.86.1. Robię po kolei, etapami. Po każdym etapie: testy, tłumaczenia (PL, DE,
FR), nowa wersja na GitHubie i program skopiowany na komputer.

Oznaczenia: ✅ = zrobione · ⭐ = duża korzyść · 🟢 = łatwe · 🟡 = średnie · 🔴 = trudne lub niepewne (trzeba rozszyfrować pliki gry).

---

## Plan na noc 21/22 grudnia

Kolejność pracy na tę noc. Każdy etap kończy się testami, tłumaczeniami (PL, DE, FR) i nową wersją na GitHubie.
Numery w nawiasach to punkty z dużej listy niżej. Punkt, którego nie da się zrobić (np. gra nie trzyma tych danych
w plikach), dostaje tu krótki opis dlaczego.

1. ✅ **Bezpieczeństwo zmian**: szukanie innych miejsc, gdzie zmiana może przepaść przy zapisie; autozapis kopii roboczej (153),
   ostrzeżenie przy uruchomionej grze (159), automatyczny klikacz całego programu (6), testowe pliki gry zrobione od zera (7).
2. ✅ **Mapa w 3D z edycją** (92): cała mapa jako scena 3D z teksturami i kamerą (obrót, przesuwanie, zbliżanie, lot po mapie),
   klikanie obiektów w 3D, przesuwanie, obracanie, zmiana wysokości i wielkości, dodawanie i usuwanie, kopiowanie, cofanie,
   podgląd światła i mgły oraz pól do chodzenia na terenie. Zmiany idą do tego samego zapisu co edytor z góry.
3. ✅ **Umiejętności i buffy**: nowa umiejętność krok po kroku (73), porównanie dwóch klas i kart (69), nieużywane buffy (72),
   opisy efektów po polsku (53, 71), czasy i koszty wielu naraz (74), karty specjalisty (70).
4. ✅ **Grafika**: edytor obrazków z zaznaczaniem i lustrem (106), ikona z ramki i własnego obrazka (108), podobne ikony (109),
   ikony kategorii do folderu (110), stary / nowy suwakiem (112), paczki ikon (105), lepsze skalowanie (113).
5. ✅ **Postacie i animacje**: wszystkie animacje potwora do GIF i PNG (116), nowy wygląd z przefarbowania (114), arkusz klatek (122),
   punkt zaczepienia (121), zwierzaki i partnerzy (117), stroje obok siebie (119).
6. ✅ **Dźwięki**: gdzie jest używany (123), głośność i skracanie wielu naraz (124, 128), muzyka map (125), MP3 (126, 127).
7. ✅ **Serwer**: portale w obie strony (135), szablony NPC (136), strefy potworów (133), quest do NPC (86), strona z dropami i sklepami
   dla graczy (138), złoto na godzinę (139), pełny eksport jednym przyciskiem (129).
8. ✅ **Paczki modów**: wersje z listą zmian (147), autor (142), zrzuty w paczce (145), łączenie dwóch paczek (146), paczki zależne
   (141), galeria na stronę (140).
9. ✅ **Wygoda**: zakładki w bazie (148), ostatnio edytowane (149), skróty (150), większe czcionki (151), lista zadań moda (157),
   przełączanie klientów (158), kopiowanie rekordów między klientami (161).
10. ✅ **Nowa wersja gry i mapy**: nowości po aktualizacji (32), ostrzeżenie na starcie (34), porównanie krajów (35), minimapa (87),
   mapa między klientami (94).
11. ✅ **Pomoc**: podpowiedź przy polach edytora (162), słowniczek (168), częste pytania (166), przewodnik na żywo (167), instrukcja
    po niemiecku i francusku (164).
12. ✅ **Porządki**: przejrzenie całego kodu pod kątem błędów, szybkość, sprawdzanie kodu na GitHubie (171), poranne podsumowanie.

### Druga część nocy (nowe cele)

13. ✅ **Własne modele 3D**: import OBJ i STL do gry (180), obrazki na modelu z podglądem (111), prawdziwe rozmiary tekstur.
14. ✅ **Pewność na różnych komputerach**: polskie litery i spacje w folderze (11), folder tylko do odczytu (12), wieloletnie pliki.
15. ✅ **Paczka dla graczy**: jeden plik, który sam nakłada moda (144); przeciąganie plików na okno programu (154).
16. ✅ **Świat serwera na jednej mapie** (137): wszystkie mapy z portalami, ścieżki NPC (131).
17. ✅ **Duże sprawdzanie losowymi testami**: paczki modów, edycja map i rekordów na prawdziwych plikach, wszystko co wyjdzie naprawione.
18. ✅ **Malowanie i świat serwera w mapie 3D**: pędzel pól do chodzenia, przeciąganie portali, potworów i NPC.
19. ✅ **Potwory w mapie 3D**: potwory i NPC świata serwera stoją na mapie ze swoimi ruchomymi obrazkami.
20. ✅ **Przykładowy mod do nauki** (165): osiem kroków od miecza do paczki, z Twojej własnej gry, z cofaniem jednym przyciskiem.
21. ✅ **Chodzenie po mapie 3D i stawianie potworów w mapie 3D**: klik = postać idzie, ściany zatrzymują, portale przenoszą; potwory i NPC po nazwie, ile sztuk, kopiowanie, usuwanie.
22. ✅ **Portale w mapie 3D**: jeden koniec, wybór mapy po nazwie, drugi koniec; przechodzenie na inną mapę z tej samej strony.
23. ✅ **Mała mapa w rogu mapy 3D**, zapis widoku jako obrazek, wybór klasy, która chodzi.
24. ✅ **Mapa 3D na żywo w przeglądarce** (strona demo): mały świat zrobiony specjalnie do niej, bez plików gry.
25. ✅ Ruchomy obraz mapy 3D na stronie projektu (z małego świata demo, bez plików gry).
26. ✅ **Las jednym kliknięciem w mapie 3D**: kilka obiektów naraz, losowy obrót i rozmiar; blokowanie pól pod obiektami; edytor potwora i przejście przez portal wprost z mapy.
27. ✅ **Własny teren mapy** (102): wzgórza, stawy, drogi i 7 rodzajów podłoża z kilku liczb, pola do chodzenia i światło same się dopasują.
28. ✅ **Kształtowanie terenu pędzlem w mapie 3D**: podnieś, obniż, wygładź, wyrównaj; drzewa i domy ruszają się razem z ziemią.
29. ✅ **Udekoruj jak inna mapa**: całe drzewa (pień z koroną), krzaki i drobiazgi z wybranej mapy rozrzucone po własnym terenie, obok dróg i nie w wodzie.
30. ✅ **Całe drzewa w mapie 3D**: podwójne kliknięcie zaznacza pień razem z liśćmi, „Posadź więcej takich” sadzi kolejne.
31. ✅ **Kształtowanie terenu na każdej mapie gry**: pędzel działa też na oryginalnych mapach; ścieżki leżące na ziemi idą za nią, inne mapy zostają bez zmian.
32. ✅ **Sklep i dialog NPC wprost z mapy 3D**, teren z obrazka wysokości, naprawione przepisy NPC i otwarte okno świata serwera.
33. ✅ **Efekty umiejętności** (66, 67): podgląd wszystkich efektów w 3D, własne kolory, rozmiar, tempo i obrazki, przypisanie do umiejętności.
34. ✅ **Oś czasu animacji** (115): przeciąganie klatek i czasów myszą, podgląd obok.
35. ✅ **Zgłoszenie błędu ze zrzutem ekranu** (176), za zgodą i bez danych prywatnych.
36. ✅ **Kolory bez restartu** (156): jasny i ciemny wygląd zmienia się od razu.
37. ✅ **Drugie duże sprawdzanie**: wszystkie nowe okna i mapa 3D na wielu mapach, losowe zmiany i cofanie.
38. ✅ **Efekty na mapie 3D**: postać idąca po mapie rzuca umiejętność i widać jej efekt.
39. ✅ **Dźwięki i muzyka na mapie 3D**: przy chodzeniu gra muzyka mapy.
40. ✅ **Wierzchowce i fryzury** w oknie wyglądu postaci (118, 120).
41. ✅ **Kalendarz wydarzeń** na własny serwer (132).

Czeka na Ciebie: test programu na Twoim Windowsie (1-3), test w prawdziwej grze (5), podpis pliku exe (172), etap 18.

---

## Etap 1 - pewność, że wszystko działa

1. ⭐🟢 Test .exe na Twoim Windowsie, kiedy nie siedzisz przy komputerze: wszystkie strony, zapis, `.bak`, zrzuty ekranu (*potrzebna Twoja zgoda*).
2. ✅ ⭐🟢 Test instalatora, odinstalowania i skrótów w menu Start.
3. ✅ ⭐🟢 Test aktualizacji jednym kliknięciem (przy następnej wersji).
4. 🟢 Test przełączania jasnych / ciemnych kolorów z ponownym uruchomieniem.
5. ⭐🟡 Test zmian w samej grze na kliencie bez launchera Gameforge (prywatny serwer).
6. ✅ 🟢 Automatyczny „klikacz” całego programu na serwerze GitHuba po każdej wersji.
7. ✅ 🟢 Własne testowe pliki gry zrobione od zera (bez plików Gameforge), żeby testy mogły działać publicznie.
8. 🟡 Test na pełnym kliencie: wszystkie 32 pliki sprite'ów, wszystkie mapy, wszystkie tekstury - czas i pamięć.
9. 🟢 Test na starszym komputerze (słaby procesor, mało pamięci) - co trzeba przyspieszyć.
10. 🟢 Test na Windows 10 i Windows 11, różne skalowania ekranu (100 %, 125 %, 150 %).
11. ✅ 🟢 Test z polskimi literami w ścieżce folderu gry (np. „Pulpit\Gry\NosTale ś”).
12. ✅ 🟢 Test z folderem gry tylko do odczytu (Program Files) - jasny komunikat, co zrobić.
13. 🟢 Sprawdzenie wszystkich tłumaczeń (PL, DE, FR) - brakujące napisy w oknach.
14. 🟡 Test wersji na Linuxa na kilku systemach (Ubuntu, Mint, Fedora).
15. 🟢 Lista znanych problemów na stronie projektu.

---

## Etap 2 - sprawdzanie moda przed wydaniem

16. ✅ ⭐🟢 Jeden raport „Czy mój mod jest gotowy”: brakujące nazwy, złe numery, questy bez nagród, dropy nieistniejących przedmiotów, sklepy z błędami, mapy bez portali.
17. ✅ 🟢 Ocena czerwony / żółty / zielony przy każdym problemie.
18. ✅ 🟢 Przycisk „Pokaż” przy każdym problemie - skok do rekordu, mapy albo tekstu.
19. ✅ 🟢 Naprawa jednym kliknięciem tam, gdzie się da (np. brakująca nazwa = kopia z angielskiego).
20. ✅ 🟢 Sprawdzanie tylko tego, co zmieniłeś (szybko), albo całej gry (dokładnie).
21. 🟡 Zgodność z serwerem: porównanie z bazą serwera (SQL) przed wydaniem.
22. ✅ 🟢 Raport do pliku HTML - do pokazania komuś z ekipy.
23. ✅ 🟢 Sprawdzenie, czy każdy nowy przedmiot ma ikonę, nazwę i opis we wszystkich językach.
24. ✅ 🟢 Sprawdzenie, czy każdy nowy potwór gdzieś stoi i coś dropi.
25. ✅ 🟢 Sprawdzenie, czy każda nowa mapa ma nazwę, portale i pola do chodzenia.
26. ✅ 🟡 Sprawdzenie długości tekstów - czy zmieszczą się w oknie gry.
27. ✅ 🟢 Lista zmian moda (changelog) wygenerowana sama z historii zmian.

---

## Etap 3 - nowa wersja gry od Gameforge

28. ✅ ⭐🟡 Po aktualizacji: co zmienili w przedmiotach, potworach, umiejętnościach, questach, tekstach - lista „było → jest”.
29. ✅ 🟡 Które Twoje zmiany zderzają się z ich zmianami.
30. ✅ 🟡 Przeniesienie Twoich zmian na nową wersję jednym przyciskiem (tam, gdzie nie ma zderzeń).
31. ✅ 🟢 Archiwum wersji klienta: zapis danych po każdej aktualizacji.
32. ✅ 🟢 Nowe ikony, mapy i potwory z aktualizacji w osobnej liście „nowości w grze”.
33. ✅ 🟡 Porównanie dwóch dowolnych wersji z archiwum.
34. ✅ 🟢 Ostrzeżenie na starcie: „gra została zaktualizowana - sprawdź mod”.
35. ✅ 🟡 Porównanie klientów różnych krajów (np. PL i DE): co jest tylko w jednym.

---

## Etap 4 - przedmioty i ekwipunek

36. ✅ ⭐🟡 Edytor skrzynek z losowymi nagrodami (co wypada, z jaką szansą, ile sztuk).
37. (nie ma sensu: bonus zestawu liczy serwer, w plikach klienta jest tylko opis) 🟡 Edytor zestawów (bonus za cały set, jeśli dane są w plikach klienta).
38. ✅ 🟢 Podgląd przedmiotu w wersjach ulepszenia +0 do +10 obok siebie.
39. ✅ 🟢 Generator serii: np. 10 broni na poziomy 10-100 z rosnącymi statystykami.
40. ✅ 🟡 Podgląd wyglądu przedmiotu na postaci przy edycji.
41. ✅ 🟢 Kopiowanie statystyk z jednego przedmiotu na wiele zaznaczonych.
42. ✅ 🟢 Wyszukiwarka po statystykach („broń, poziom 40-50, obrażenia powyżej 300”).
43. ✅ 🟢 Edytor kostiumów i ich czasu ważności (7 dni, 30 dni, na stałe).
44. (nie ma sensu: szanse liczy serwer; w kliencie ich nie ma) 🟡 Edytor run i kamieni ulepszeń (szanse, koszty) - jeśli dane są w kliencie.
45. ✅ 🟢 Edytor jedzenia i mikstur: ile leczy, jak szybko, ograniczenia.
46. ✅ 🟢 Lista przedmiotów bez ikony, bez opisu, bez ceny.
47. (nie ma sensu: ceny w pliku to 0 albo 999999, sklep działa przez stronę WWW; sam plik da się edytować) 🟡 Edytor przedmiotów sklepu za monety (item mall) z podglądem kategorii.
48. ✅ 🟢 Edytor wędek, ryb i nagród z łowienia (jest częściowo - dopracować).
49. ✅ 🟢 Grupowa zmiana poziomu wymaganego dla przedmiotów.
50. ✅ 🟡 Kreator nowej broni krok po kroku (wygląd, statystyki, ikona, nazwa, cena).
51. ✅ 🟡 Kreator nowego kostiumu krok po kroku.
52. ✅ 🟢 Eksport karty przedmiotu jako obrazek PNG (do pokazania na Discordzie / Facebooku).

---

## Etap 5 - potwory i walka

53. ✅ ⭐🟡 Edytor efektów potwora z opisem po polsku, co robi każdy efekt.
54. ✅ 🟢 Balans całej mapy: wszystkie potwory z mapy na poziom X jednym ruchem.
55. ✅ 🟡 Symulacja walki: gracz klasy X z bronią Y przeciw potworowi - czas walki, obrażenia gracza.
56. ✅ 🟢 Lista „potwory za mocne / za słabe jak na swój poziom”.
57. ✅ 🟡 Edytor umiejętności potworów (które używa, jak często).
58. ✅ 🟢 Wykres XP i złota na godzinę na każdej mapie.
59. ✅ 🟡 Kreator bossa: mocniejsza wersja potwora z większym HP, dropem i nazwą.
60. ✅ 🟢 Grupowa zmiana szans dropu jednego przedmiotu u wszystkich potworów.
61. ✅ 🟢 Lista „co dropi ten potwór i ile to warte” z sortowaniem.
62. ✅ 🟡 Edytor zachowania: zasięg wykrywania, agresja, szybkość, odradzanie.
63. ✅ 🟢 Porównanie potworów jednej rodziny (np. wszystkie lisy) w tabeli.
64. ✅ 🟡 Odporności na żywioły dla całej grupy potworów naraz.
65. ✅ 🟢 Mapa „gdzie farmić przedmiot X” (który potwór, na której mapie).

---

## Etap 6 - umiejętności, efekty, buffy

66. ✅ 🔴 Podgląd efektów umiejętności (animacje z NSeffData).
67. ✅ 🔴 Podmiana efektu umiejętności na inny lub własny.
68. ✅ 🟡 Edytor drzewka umiejętności klasy (co odblokowuje co).
69. ✅ 🟢 Porównanie umiejętności dwóch klas / kart specjalisty obok siebie.
70. ✅ 🟡 Edytor kart specjalisty: umiejętności, przemiana, punkty.
71. ✅ 🟢 Edytor buffów z opisem efektów po polsku.
72. ✅ 🟢 Lista buffów nieużywanych przez żadną umiejętność ani przedmiot.
73. ✅ 🟡 Kreator nowej umiejętności krok po kroku (z istniejącej).
74. ✅ 🟢 Zmiana czasu odnowienia / kosztu MP wielu umiejętności naraz.
75. ✅ 🟡 Podgląd ikony umiejętności w pasku gry.

---

## Etap 7 - questy, dialogi, fabuła

76. ✅ ⭐🟡 Linie questów jako drzewko (kolejność, rozgałęzienia).
77. ✅ 🟡 Kreator questów rozmowy i „idź do miejsca” (są: polowanie i przyniesienie).
78. ✅ 🟢 Edytor nagród questów z nazwami przedmiotów.
79. ✅ 🟡 Kreator dialogu NPC od zera prosto z drzewka.
80. ✅ 🟢 Sprawdzenie dialogów: przyciski prowadzące donikąd, puste strony.
81. ✅ 🟡 Edytor aktów i scenariusza (tutorial) z podglądem.
82. ✅ 🟢 Kopiowanie całej linii questów pod nowe numery.
83. ✅ 🟢 Lista questów według poziomu - czy każdy poziom ma questy.
84. 🟡 Edytor questów dziennych i tygodniowych.
85. ✅ 🟢 Podgląd okna questa tak, jak w grze (tytuł, zadanie, nagroda).
86. ✅ 🟡 Podpinanie questa do NPC w świecie serwera jednym kliknięciem.

---

## Etap 8 - mapy

87. ✅ ⭐🟡 Minimapa: obrazek minimapy z mapy i wstawienie do klienta (jeśli format pozwoli).
88. ✅ 🟡 Zaznaczanie wielu obiektów prostokątem, przesuwanie i obracanie grupy.
89. ✅ 🟢 Lista obiektów mapy z wyszukiwarką.
90. ✅ 🟡 Pędzel obiektów: rozsiewa drzewa / kamienie losowo w obszarze.
91. ✅ 🟡 Warstwy: tylko drzewa / tylko budynki / tylko teren.
92. ✅ 🔴 Podgląd mapy w 3D z kamerą.
93. ✅ 🟢 Duży PNG mapy z opisami portali i NPC (do instrukcji dla graczy).
94. ✅ 🟡 Kopiowanie całej mapy z obiektami między klientami.
95. ✅ 🟡 Mapa świata: punkty i połączenia.
96. ✅ 🟢 Lustrzane kopie fragmentów pól do chodzenia (bez obiektów).
97. ✅ 🟡 Wyrównanie obiektów do siatki i do siebie (równe rzędy płotów, drzew).
98. ✅ 🟢 Ulubione obiekty: własna paleta najczęściej wstawianych modeli.
99. ✅ 🟡 Światło i mgła: gotowe ustawienia (dzień, noc, zima, burza).
100. ✅ 🟢 Statystyki mapy: ile obiektów, ile modeli, ile pól do chodzenia.
101. ✅ 🟡 Automatyczne pola do chodzenia z obiektów (dla nowej mapy od zera).
102. ✅ 🔴 Własny teren mapy (nie tylko obiekty) - zależy od formatu.

---

## Etap 9 - grafika, ikony, interfejs

103. 🟡 Podgląd okien interfejsu gry z tekstami.
104. ✅ 🟡 Podmiana ekranu ładowania i logowania w kilku krokach.
105. ✅ 🟢 Paczki ikon: eksport / import grupy ikon z opisem.
106. ✅ 🟢 Edytor obrazków: zaznaczanie, kopiuj / wklej fragment, lustro, powiększenie.
107. ✅ 🟡 Kursor myszy gry - podgląd i podmiana (jeśli w plikach klienta).
108. ✅ 🟢 Ikona nowego przedmiotu z szablonu ramki + Twój obrazek.
109. ✅ 🟢 Wyszukiwanie podobnych ikon (te same kolory / kształt).
110. ✅ 🟢 Eksport wszystkich ikon jednej kategorii do folderu z nazwami przedmiotów.
111. ✅ 🟡 Tekstury modeli: podgląd na modelu 3D po podmianie.
112. ✅ 🟢 Porównanie dwóch obrazków (stary / nowy) suwakiem.
113. ✅ 🟡 Skalowanie obrazków w lepszej jakości (wygładzanie).

---

## Etap 10 - postacie i sprite'y

114. ✅ 🟡 Kreator nowego wyglądu potwora: przefarbowanie + nowy numer wyglądu w kliencie.
115. ✅ 🟡 Oś czasu animacji: przeciąganie klatek.
116. ✅ 🟢 Eksport wszystkich animacji potwora jako GIF / arkusz PNG jednym kliknięciem.
117. ✅ 🟡 Zwierzaki i partnerzy: osobna lista z podglądem.
118. ✅ 🟡 Wierzchowce: lista z podglądem przemiany.
119. ✅ 🟢 Podgląd postaci w różnych strojach obok siebie (moda).
120. ✅ 🟡 Fryzury i kolory włosów: podgląd i edycja listy.
121. ✅ 🟢 Przesunięcie punktu zaczepienia klatek (gdy postać „skacze” w animacji).
122. ✅ 🟡 Import arkusza klatek (jeden duży PNG) jako animacji.

---

## Etap 11 - dźwięki i muzyka

123. ✅ 🟢 Gdzie używany jest dźwięk (umiejętności, potwory).
124. ✅ 🟢 Zmiana głośności wielu dźwięków naraz.
125. ✅ 🟡 Muzyka map: który utwór gra na której mapie.
126. ✅ 🟢 Odtwarzanie MP3 w programie.
127. ✅ 🟢 Podmiana dźwięku z pliku MP3 (przeliczenie na WAV samo).
128. ✅ 🟢 Wyciszenie / skrócenie wielu dźwięków naraz.

---

## Etap 12 - serwer

129. ✅ ⭐🟡 Pełny eksport do NosCore jednym przyciskiem (dane, świat, sklepy, dialogi).
130. 🟡 Eksport do innych serwerów open source (gdy formaty publiczne, licencje pozwalają).
131. ✅ 🟡 Trasy NPC: rysowanie ścieżki chodzenia.
132. ✅ 🟡 Planer eventów: kalendarz bossów i mnożników z eksportem.
133. ✅ 🟢 Strefy potworów zapisane jako strefy (do edycji później).
134. 🟡 Import świata z bazy serwera z powrotem do programu (dopracować).
135. ✅ 🟢 Portale w obie strony jednym kliknięciem.
136. ✅ 🟢 Szablony NPC (sklepikarz, nauczyciel, strażnik) do wstawiania na mapę.
137. ✅ 🟡 Podgląd świata serwera na mapie świata (wszystkie mapy z portalami).
138. ✅ 🟢 Eksport listy dropów i sklepów jako strona dla graczy (wiki).
139. ✅ 🟡 Tabela ekonomii serwera: ile złota wchodzi i wychodzi na godzinę gry.

---

## Etap 13 - paczki modów i dzielenie się

140. ✅ 🟢 Galeria paczek gotowa na GitHub Pages jednym kliknięciem.
141. ✅ 🟡 Paczki zależne: paczka B wymaga A.
142. ✅ 🟢 Podpis autora w paczce widoczny przed nałożeniem.
143. ✅ 🟡 Aktualizacja paczki u graczy: tylko różnica.
144. ✅ 🟢 Instalator paczki dla graczy z opisem PL / EN.
145. ✅ 🟢 Podgląd zrzutów ekranu w paczce (galeria obrazków moda).
146. ✅ 🟡 Łączenie dwóch paczek w jedną (z rozwiązaniem zderzeń).
147. ✅ 🟢 Wersjonowanie paczek (1.0, 1.1 ...) z listą zmian.

---

## Etap 14 - wygoda pracy

148. ✅ ⭐🟢 Zakładki w Bazie danych (kilka list naraz).
149. ✅ 🟢 Ostatnio edytowane rekordy na stronie Start.
150. ✅ 🟢 Własne skróty klawiszowe.
151. ✅ 🟢 Większe czcionki / tryb dla słabszego wzroku.
152. ✅ 🟡 Cofanie zmian w całym programie jedną historią.
153. ✅ 🟢 Autozapis kopii roboczej co kilka minut.
154. ✅ 🟢 Przeciągnij i upuść pliki na okno programu.
155. ✅ 🟡 Jeszcze szybszy obraz mapy.
156. ✅ 🟢 Kolory bez restartu.
157. ✅ 🟢 Notatki do projektu (lista zadań moda) w programie.
158. ✅ 🟢 Kilka folderów gry (klienci) i szybkie przełączanie.
159. ✅ 🟢 Ostrzeżenie przed zamknięciem gry, gdy ma otwarte pliki.
160. ✅ 🟡 Praca na dwóch monitorach: okna edytorów w osobnych oknach systemu.
161. ✅ 🟢 Kopiuj / wklej rekordy między dwoma klientami.

---

## Etap 15 - pomoc i nauka

162. ✅ 🟢 Podpowiedź przy każdym polu edytora: co to robi w grze.
163. ✅ 🟢 Krótkie GIF-y w instrukcji przy każdym zadaniu.
164. ✅ 🟢 Instrukcja po niemiecku i francusku.
165. ✅ 🟢 Przykładowy mod „od zera do serwera” jako paczka do nauki (bez plików gry).
166. ✅ 🟢 FAQ - najczęstsze pytania.
167. ✅ 🟢 Przewodnik w programie: „pokaż mi, jak zrobić nowy przedmiot” krok po kroku na żywo.
168. ✅ 🟢 Słownik pojęć (vnum, BCard, sprite, NStu ...) prostymi słowami.

---

## Etap 16 - jakość kodu i projektu

169. ✅ 🟢 Test przy każdym nowym narzędziu.
170. 🟡 Podział dużych plików programu na mniejsze.
171. ✅ 🟢 Sprawdzanie stylu i błędów kodu na GitHubie.
172. 🟢 Podpisany .exe (mniej ostrzeżeń Windowsa) - *płatne, Twoja decyzja*.
173. ✅ 🟢 Strona projektu ze zrzutami i filmem.
174. 🟢 Lista licencji wszystkich użytych fragmentów (jest - pilnować przy nowych).
175. 🟡 Wersja programu w jednym pliku dla Linuxa (AppImage).
176. ✅ 🟢 Zgłaszanie błędów z programu z dołączonym zrzutem ekranu (za zgodą).

---

## Etap 17 - Client Studio i bot (Twoje inne projekty)

177. 🟡 Wspólne tabele nazw i numerów z NosTale Client Studio (jeden eksport dla obu).
178. 🟢 Przycisk „otwórz ten przedmiot w Client Studio”.
179. 🟡 Eksport danych map (pola do chodzenia, portale) w formacie dla bota (prywatnie, bez publikacji).

---

## Etap 18 - pomysły na później (do Twojej decyzji)

180. ✅ 🔴 Własny model 3D do gry (import OBJ do NStgData).
181. 🔴 Edytor plików wideo NAM.
182. 🟡 Katalog wtyczek od innych ludzi w programie.
183. 🟡 Wersja online (przeglądarka) dla ekipy serwera.
184. 🟡 Wspólna praca kilku osób nad jednym modem (synchronizacja zmian).
185. 🔴 Podgląd gry na żywo: zmiana w programie → od razu widać w uruchomionej grze (prywatny serwer).
186. 🟡 Asystent AI w programie: „zrób mi zestaw broni na poziom 50” (z Twoim kluczem).

---

## Etap 19 - mapa 3D: budowanie

187. ✅ ⭐ Zestawy (dom z ogrodem, targ, obóz) do postawienia jednym kliknięciem.
188. ✅ ⭐ Zapisanie fragmentu mapy i wklejenie go na innej.
189. ✅ Płot, mur i droga rysowane linią.
190. ✅ Malowanie podłoża na mapach gry.
191. ✅ Cienie liczone same po przestawieniu domów.
192. ✅ Zmiana pory roku całej mapy.
193. ✅ Widok przed i po z suwakiem.
194. ✅ Historia zmian mapy z powrotem do dowolnego kroku.
195. ✅ Kilka map obok siebie (przejścia).
196. ✅ 🔴 Woda i wodospady.
197. ✅ Film z przelotu kamery.
198. ✅ Wnętrza domów z mebli gry.
199. ✅ Sprawdzanie mapy: dziury, wiszące obiekty, miejsca bez wyjścia.

---

## Etap 20 - życie na mapie

200. ✅ ⭐ Umiejętności z efektami na mapie 3D.
201. ✅ Muzyka i dźwięki przy chodzeniu.
202. ✅ Potwory chodzą, gonią i atakują na próbę.
203. ✅ Próbna walka.
204. ✅ Rozmowa z NPC i sklep po kliknięciu.
205. ✅ Quest na próbę bez gry.
206. ✅ Jazda na wierzchowcu.
207. ✅ Pogoda.

---

## Etap 21 - przedmioty

208. ✅ ⭐ Przymierzalnia podczas edycji.
209. ✅ Kreator zestawu na poziom.
210. ✅ Wykres siły na tle innych.
211. ✅ Wędkowanie, gotowanie, rzemiosło.
212. ✅ Sklep za monety.
213. (nie da się w plikach gry: w plikach są tylko opisy zestawów, a bonusy i runy liczy serwer) Bonusy zestawów i runy.
214. ✅ Drzewko: z czego i do czego.

---

## Etap 22 - potwory i walka

215. ✅ ⭐ Kreator rajdu.
216. ✅ Kreator czasoprzestrzeni.
217. ✅ Wyrównanie siły potworów na wszystkich poziomach.
218. ✅ Drużyna przeciw bossowi.
219. ✅ Tempo gry: godziny od 1 do 99.
220. ✅ Drzewko umiejętności klasy.
221. ✅ Kreator zwierzaka i partnera.

---

## Etap 23 - questy i fabuła

222. ✅ ⭐ Tablica fabuły.
223. (nie da się w plikach gry: to, że quest jest dzienny, wie tylko serwer) Questy dzienne i tygodniowe.
224. ✅ Edytor samouczka.
225. ✅ Osiągnięcia i tytuły.
226. ✅ Czy historię da się przejść do końca.
227. ✅ Fabuła jako dokument.

---

## Etap 24 - grafika

228. ✅ ⭐ Zmiana na jednej klatce przechodzi na pozostałe.
229. ✅ Ubrania, kapelusze i broń w swoim kolorze (kolory farb do włosów są w programie gry, nie w plikach; wierzchowce: wygląd nadaje serwer).
230. ✅ Własne karty specjalisty z wyglądem i efektami.
231. ✅ Okna gry z własnymi grafikami.
232. ✅ Ekran logowania, ładowania, kursor.
233. ✅ Motyw interfejsu jednym kliknięciem.
234. ✅ Efekty z gotowych kawałków.
235. ✅ 🔴 Lepsza jakość tekstur.
236. ✅ Edycja modelu 3D w programie.

---

## Etap 25 - asystent AI (własny klucz)

237. ✅ ⭐ Polecenia po polsku.
238. ✅ Questy i dialogi.
239. ✅ Tłumaczenie moda.
240. ✅ Ikony z opisu.
241. ✅ Dekorowanie mapy z opisu.
242. ✅ Wyjaśnianie przedmiotów i efektów.

---

## Etap 26 - własny serwer

243. ✅ ⭐ Kreator serwera od zera.
244. ✅ Kalendarz wydarzeń.
245. ✅ Doświadczenie, złoto i dropy (jest: Mnożniki całej gry).
246. (nie da się bez zmian w samym serwerze: NosCore czyta dane tylko przy starcie) Zmiana danych na działającym serwerze.
247. ✅ Panel gracza i ranking.
248. ✅ Mapa online.
249. ✅ Paczki wydarzeń.
250. ✅ Kopie bazy serwera.

---

## Etap 27 - paczki i gracze

251. ✅ ⭐ Launcher dla graczy.
252. ✅ Katalog modów w programie.
253. ✅ Mody przełącznikami.
254. ✅ Strona moda.
255. ✅ Praca kilku osób.

---

## Etap 28 - wygoda

256. ✅ ⭐ Jedna historia cofania.
257. ✅ ⭐ Test w prawdziwej grze jednym przyciskiem.
258. ✅ Tryb dla początkujących.
259. ✅ Okna na drugi monitor.
260. ✅ Szybsze duże mapy i galerie.
261. ✅ Podgląd na telefonie.
262. ✅ Nagrywanie czynności.
263. ✅ Filmiki w instrukcji.

---

## Etap 29 - reszta plików gry

264. ✅ ⭐ Ożywianie map: pliki NSedData, NSemData i NSesData rozszyfrowane (kolory, płynięcie, obrazek po obrazku), własne animacje.
265. ✅ Mapa 3D rusza tym, czym rusza gra.
266. ✅ Małe tabele: kto daje questy, zakładki sklepów, mapa świata, słowa.
268. ✅ Kursory myszy z gry: podgląd, własny obrazek, inne kolory (także animowane).
269. ✅ ⭐ Śnieg, iskierki i bąbelki na dowolnej mapie (albo ich zdjęcie), skopiowane z map gry.
270. ✅ Ogniska, niebieski ogień, dym i światła w dowolnym miejscu.
271. ✅ ⭐ Szyld albo ekran z własnym obrazkiem; GIF rusza się w grze.
272. ✅ Mapa 3D obraca ogień i poświaty do kamery, jak gra.
273. ✅ Plik NSpmData rozszyfrowany: postacie graczy składane jak w grze (co leży na czym), z możliwością zmiany.
274. ✅ Ikona programu gry: własne logo we wszystkich rozmiarach.
281. ✅ Pędzel obiektów w mapie 3D: „Posadź więcej takich" maluje zaznaczone obiekty wzdłuż linii przy wciśniętym przycisku (jeden krok Cofnij).
280. ✅ Szyld z własnym obrazkiem (PNG, GIF, BMP) stawiany kliknięciem w mapie 3D.
279. ✅ Spadające liście, świetliki i mgła nad całą mapą jednym kliknięciem (wzięte z map gry, tak jak śnieg). Deszczu w plikach gry nie ma.
278. ✅ Po teście w grze: szyld na dwóch nogach, staw z gęstszym wzorem i przyciemniony do światła mapy, mapa 3D od razu pokazuje światło mapy.
277. ✅ Pierwszy test w prawdziwej grze (Łąki NosVille): zmiany widać; poprawione czarne plamy na ziemi po zmianie pory roku (obrazki ziemi zachowują nagłówek gry).
276. ✅ Śnieg, iskierki i bąbelki nad całą mapą jednym kliknięciem w mapie 3D; kolejne kliknięcie dosypuje w innych miejscach.
275. ✅ Ogień, dym i światła stawiane kliknięciem w mapie 3D; plik gficon.ico też dostaje logo.
267. ✅ Sprawdzenie zapisu: porównanie wszystkich zapisanych archiwów z oryginałami.

---

## Kolejność, którą proponuję

1. Etap 1 (testy) - bez tego reszta może mieć ukryte błędy.
2. Etap 2 (raport „czy mod gotowy”) i Etap 3 (nowa wersja gry) - największa korzyść na co dzień.
3. Etapy 4, 5, 7 i 8 (edycja) - po trochu z każdego, najpierw ⭐ i 🟢.
4. Etapy 9-17 w miarę czasu, Etap 18 tylko po Twojej decyzji.

Wersja na Maca: **nie robię** (Twoja decyzja).

## Przegląd listy z 23.12 (47 pomysłów) – co już jest, czego brakuje

Zrobione 23.12: liście, świetliki i mgła kliknięciem; szyld kliknięciem w mapie 3D; pędzel obiektów; ogień, światła i śnieg kliknięciem.

Program miał to już wcześniej (pod innymi nazwami):
- mapy: zestawy („Zachowaj jako zestaw", zestawy z domów), sadzenie z innej mapy, „Udekoruj jak inna mapa", nowa pusta mapa, obrót całej mapy, malowanie ziemi i kształtu terenu, rząd wzdłuż linii (płoty, drogi), błędy na mapie, „Jak było przedtem", kopiowanie siatki chodzenia;
- postacie i potwory: cała postać z warstw, stroje w swoim kolorze, nowy wygląd potwora, nowy potwór krok po kroku, boss z potwora, oś czasu animacji, zwierzaki i partnerzy, przeniesienie potworów mapy na inny poziom;
- przedmioty, umiejętności, questy: zestaw ekwipunku, ikona z własnego obrazka i rysowanie po niej, efekty i nowy efekt z kawałków, nowa umiejętność krok po kroku, łańcuchy questów, sklepy, tabela dropu, przepisy;
- teksty: brakujące tłumaczenia, szukaj i zamień we wszystkich językach, sprawdzanie tekstów, eksport i import CSV/Excel;
- dźwięk i okna: dźwięki i muzyka, muzyka map, kolor interfejsu, obrazy logowania i ładowania, czcionki;
- paczki i bezpieczeństwo: paczki z obrazkiem, zdejmowanie paczki, kolizje paczek, „Po aktualizacji gry", kopie plików gry, historia zmian;
- wygoda: ekran startowy, „Znajdź narzędzie", krótkie filmy, pomoc w programie.

Świadomie nie robione:
- lustrzane odbicie mapy – modele 3D wyszłyby tyłem na przód;
- deszcz – żadna mapa gry nie ma takich obiektów, nie ma czego skopiować.

Naprawdę otwarte:
- zgodność z grą: wszystko, co program zapisuje (obrazki, modele, ikony, dźwięki), powinno mieć nagłówki takie jak podobne pliki gry – po teście 23.12 poprawiona ziemia i pora roku; przegląd obrazków zrobiony w 3.82.2 (policzone na mapach gry: nowe obrazki 32-bit dostają nagłówek większości, kolorowa woda zachowuje nagłówek morza), pilnuje tego test; 3.82.3: części modeli wody, stawów i przezroczystych szyldów mają oznaczenie „1" jak wodospad, dym, śnieg i liście gry (8 na 10 półprzezroczystych efektów gry je ma);
- test w grze pozostałych narzędzi (wymaga klienta i logowania właściciela).

## Cele po teście w grze (23.12)

1. ✅ Obrazki ziemi i pory roku z nagłówkiem gry (3.78.1, 3.82.1).
2. ✅ Nowe obrazki i części modeli jak większość w grze; testy nagłówków (3.82.2, 3.82.3).
3. ✅ Każda podmiana obrazka gry (dowolnym narzędziem) zachowuje nagłówek oryginału (3.83.0).
4. ✅ (3.84.0) „Czy mój mod jest zapisany tak jak gra" – lista zmienionych wpisów, których nagłówek różni się od oryginału z kopii zapasowej, z naprawą jednym przyciskiem (dla modów zrobionych starszą wersją).
5. ✅ (3.84.1) Ikony, postacie i potwory: każdy zapis bierze nagłówek z istniejącego wpisu gry (sprawdzone w kodzie – 8 miejsc). Dźwięki: nietypowe .wav zamieniane na zwykłe 16-bit.
6. ✅ (3.79.0) Podgląd 3D sam włącza światło mapy; światło porównane ze zrzutem z gry i zgodne.
7. ✅ Zapis i odczyt na prawdziwych plikach: 84 z 84 archiwów wraca bajt w bajt (72 skompresowane, 12 tekstowych; 2 listy pozycji program celowo zostawia); 2593 z 2681 sprawdzonych obrazków wraca identycznie, pozostałe 88 różni się tylko pomniejszonymi kopiami, które program liczy sam (pierwszy poziom identyczny). Skrypt: tools/roundtrip_real.py.
8. ✅ Szybkość zmierzona na prawdziwych plikach: baza 3,3 s, mapa 2D do 0,3 s, dane mapy 3D do 0,2 s i modele do 0,6 s nawet dla map z 23 tys. obiektów, zapis 0,7 s – nic do przyspieszania.
9. ✅ (3.84.2) Pomniejszone kopie obrazków: porównane z kopiami gry obok siebie – gra trzyma kolor (trawę) także pod całkiem przezroczystymi miejscami warstw ziemi, program wpisywał tam czerń. Poprawione; reszta różnicy to inny filtr gry (dla obrazków 16-bit zgodny z dwuliniowym).
10. ✅ (3.84.3) Kierunek ścian modeli: w grze 365 482 z 365 867 ścian ma narożniki ułożone zgodnie z kierunkiem, w który ściana patrzy; tył szyldu i połowa ścian nóg były ułożone odwrotnie – poprawione, pilnuje test.

## Roadmapa z 23.12 wieczór (po teście w grze)

1. Zgodność z grą: modele (zrobione: kierunek ścian; otwarte: czy wczytany model OBJ nie wychodzi w lustrze), światło ziemi i minimapa po zmianie pory roku, wszystkie pola obiektów stawianych na mapie, animacje map, nowe potwory i przedmioty, filtr pomniejszonych kopii, dwa nieznane oznaczenia.
2. Test w grze bez ryzyka: klient testowy (osobna kopia folderu gry z paczką), cofnięcie jednym przyciskiem, lista „na co spojrzeć w grze", porównanie zrzutu z gry z podglądem, wykrywanie cofnięcia plików przez launcher.
3. Strona serwera: zgodność numerów klient–serwer, gotowe dane dla serwera do wszystkiego, co edytor dodaje, lista „zadziała dopiero po zmianie na serwerze".
4. Podgląd bliżej gry: kamera jak w grze domyślnie, mgła i kolory wg zrzutów, potwory i NPC na mapie 3D, przełącznik dzień/noc, ostrzeżenia.
5. Pliki jeszcze nierozumiane: trzy małe pliki danych, ziemia jednej specjalnej mapy, obrazki okien w wersjach językowych, nazwa okna gry.
6. Pewność na PC właściciela: uruchomienie exe i przejście okien (za zgodą), zapis odporny na przerwanie, dziennik błędów, sprawdzanie nowej wersji.
7. Dla innych: poradnik „od zera do zmiany widocznej w grze", film, galeria paczek-przykładów.

### Ustalenia z porównań (23.12 wieczór)
- Układ osi: zrzut z gry i podgląd pokazują to samo (x w prawo, z do kamery) – podgląd nie jest lustrem gry, więc model wczytany z OBJ/STL nie wychodzi w lustrze.
- Gra prawie nigdy nie ma ścian zdublowanych na drugą stronę (507 z 505 806), a kamera w grze się nie obraca: tył szyldu nie jest w grze oglądany; ważne było tylko, żeby nie leżał dokładnie na przodzie (poprawione w 3.84.4).
- Staw i wodospad: wszystkie ściany ułożone jak w grze (28/28, 4/4, 32/32).
- Obiekty stawiane przez program: pola węzła zgodne z większością węzłów gry tego rodzaju.
- Otwarte z grupy 1: światło ziemi i minimapa po zmianie pory roku, animacje map, nowe potwory i przedmioty, filtr pomniejszonych kopii, dwa nieznane oznaczenia.
- (3.85.0) Grupa 2: podgląd paczki mówi, gdzie spojrzeć w grze (mapy z nazwami, numery potworów/przedmiotów, co zależy od serwera) i ostrzega, gdy launcher przywrócił oryginalne pliki. Zdejmowanie paczki i kopie plików gry były już wcześniej.
- Grupa 1, reszta: światło ziemi 32-bit zostaje (119 map gry ma dokładnie taki nagłówek); nowy potwór/przedmiot powstaje jako kopia istniejącego wpisu, więc ma wszystkie linie; animacje map – zapis sprawdzony na wszystkich 95 oryginalnych.
- (3.86.0) Grupa 3: okno paczki ma przycisk „Dla serwera…" – wypisuje do folderu zmienione rekordy danych (np. monster.changed.dat), siatki chodzenia zmienionych map i listę FOR_THE_SERVER.txt. Pełny eksport danych dla serwera był już wcześniej.
- Grupa 4: mapa 3D otwiera się już w widoku „Jak w grze", potwory i NPC na mapie 3D i światło mapy są; przełącznik dzień/noc tylko w podglądzie – jeszcze nie.
- (3.86.1) Grupa 5: NStkData i NStsData to listy map (409 i 687 z 779 map gry, każdy wpis ten sam); nowa mapa robiona programem nie trafiała na nie – teraz trafia, jeśli jest na nich mapa źródłowa. NS4BbData (duże obrazki) program obsługiwał już wcześniej.
- Grupa 6 i 7 były już zrobione wcześniej: zapis przez plik tymczasowy ze sprawdzeniem, obsługa błędów, aktualizacja programu, samouczki w czterech językach. Przełącznik dzień/noc w podglądzie pominięty: wybór światła w mapie 3D cofa się jednym „Cofnij".
