# NosTale File Tools - plan dalszej pracy (road mapa)

Stan na 20 grudnia 2026, wersja 3.16.0. Plan jest długi - robię go po kolei, etapami. Po każdym etapie:
testy, tłumaczenia (PL, DE, FR), nowa wersja na GitHubie i program skopiowany na komputer.

Oznaczenia: ⭐ = duża korzyść, 🟢 = łatwe, 🟡 = średnie, 🔴 = trudne lub niepewne (trzeba rozszyfrować pliki gry).

---

## Etap 1 - pewność, że wszystko działa (najpierw)

1. ⭐🟢 Test .exe na Twoim Windowsie (kiedy nie siedzisz przy komputerze): wszystkie strony, zapis, `.bak`,
   zrzuty ekranu. *Potrzebna Twoja zgoda.*
2. ⭐🟢 Test instalatora, aktualizacji jednym kliknięciem i przełączania kolorów na Windowsie.
3. ⭐🟡 Test zmian w samej grze na kliencie bez launchera Gameforge (prywatny serwer).
4. 🟢 Automatyczny test „klikacz” całego programu po każdej wersji (na serwerze GitHuba, bez Twojego komputera).
5. 🟢 Zestaw testowych plików gry zrobionych od zera (bez plików Gameforge), żeby testy mogły działać publicznie.
6. 🟡 Sprawdzenie programu na dużych klientach (wszystkie 32 pliki sprite'ów, wszystkie mapy) - czas i pamięć.
7. 🟢 Raport „co się zmieniło między wersjami programu” w samym programie (już jest „Co nowego”, dopracować).

## Etap 2 - sprawdzanie moda przed wydaniem

8. ⭐🟢 Jeden raport „Czy mój mod jest gotowy”: brakujące nazwy, złe numery, questy bez nagród, dropy
   nieistniejących przedmiotów, sklepy z błędami, mapy bez portali - wszystko w jednym oknie z „Pokaż”.
9. 🟢 Ocena czerwony / żółty / zielony przy każdym problemie (błąd, ostrzeżenie, w porządku).
10. 🟢 Naprawa jednym kliknięciem tam, gdzie się da (np. brakująca nazwa = skopiuj z angielskiego).
11. 🟡 Sprawdzenie zgodności z serwerem: porównanie z bazą serwera (SQL) przed wydaniem.
12. 🟢 Raport do pliku HTML - do pokazania komuś z ekipy.

## Etap 3 - porównanie z nową wersją gry

13. ⭐🟡 Po aktualizacji Gameforge: co zmienili w przedmiotach, potworach, umiejętnościach, questach, tekstach
    (lista „było → jest”).
14. 🟡 Które Twoje zmiany zderzają się z ich zmianami (ten sam przedmiot zmieniony przez Ciebie i przez nich).
15. 🟡 Przeniesienie Twoich zmian na nową wersję jednym przyciskiem (tam, gdzie nie ma zderzeń).
16. 🟢 Archiwum wersji klienta: zapis „zdjęcia” danych po każdej aktualizacji, do porównań później.

## Etap 4 - przedmioty i ekwipunek

17. ⭐🟡 Edytor skrzynek z losowymi nagrodami (co wypada, z jaką szansą, ile sztuk).
18. 🟡 Edytor zestawów (bonus za cały set, jeśli dane są w plikach klienta).
19. 🟢 Podgląd przedmiotu w wielu wersjach ulepszenia (+0 do +10) obok siebie.
20. 🟢 Generator serii przedmiotów: np. 10 broni na poziomy 10-100 z rosnącymi statystykami.
21. 🟡 Podgląd wyglądu przedmiotu na postaci (broń, zbroja, kapelusz) przy edycji.
22. 🟢 Kopiowanie statystyk z jednego przedmiotu na wiele (już są szablony - dodać „na zaznaczone”).
23. 🟢 Wyszukiwarka przedmiotów po statystykach („broń, poziom 40-50, obrażenia powyżej 300”).

## Etap 5 - potwory i walka

24. ⭐🟡 Edytor efektów potwora (BCard) z opisem po polsku, co robi każdy efekt.
25. 🟢 Szybki balans całej mapy: wszystkie potwory z mapy na poziom X jednym ruchem.
26. 🟡 Symulacja walki: gracz klasy X z bronią Y przeciw potworowi - ile trwa walka, ile obrażeń dostaje gracz.
27. 🟢 Lista „potwory za mocne / za słabe jak na swój poziom”.
28. 🟡 Edytor umiejętności potworów (które używa, jak często).
29. 🟢 Wykres XP i złota na godzinę na każdej mapie.

## Etap 6 - umiejętności i efekty

30. 🔴 Podgląd efektów umiejętności (animacje z NSeffData) - wymaga rozszyfrowania formatu.
31. 🔴 Podmiana efektu umiejętności na inny / własny.
32. 🟡 Edytor drzewka umiejętności klasy (co odblokowuje co).
33. 🟢 Porównanie umiejętności dwóch klas / kart specjalisty obok siebie.
34. 🟡 Edytor kart specjalisty (SP): umiejętności, przemiana, punkty.

## Etap 7 - questy i fabuła

35. ⭐🟡 Edytor linii questów jako drzewko (kolejność questów, rozgałęzienia) - jak dialogi.
36. 🟡 Kreator questów rozmowy i „idź do miejsca” (obecnie: polowanie i przyniesienie).
37. 🟢 Edytor nagród questów (qstprize) z nazwami przedmiotów.
38. 🟡 Kreator dialogu NPC od zera (strony, przyciski) prosto z drzewka.
39. 🟢 Sprawdzenie dialogów: przyciski prowadzące donikąd, puste strony.
40. 🟡 Edytor aktów i scenariusza (tutorial) z podglądem.

## Etap 8 - mapy

41. ⭐🟡 Minimapa: generowanie obrazka minimapy z mapy i wstawienie do klienta (jeśli format pozwoli).
42. 🟡 Zaznaczanie wielu obiektów prostokątem i przesuwanie / obracanie grupy.
43. 🟢 Lista obiektów mapy z wyszukiwarką (po numerze modelu, po nazwie).
44. 🟡 Malowanie obiektami: pędzel, który rozsiewa drzewa / kamienie losowo w obszarze.
45. 🟡 Warstwy: pokaż tylko drzewa / tylko budynki / tylko teren.
46. 🔴 Podgląd mapy w 3D (obracanie kamerą) w programie.
47. 🟢 Eksport mapy do dużego PNG z opisami portali i NPC (do instrukcji dla graczy).
48. 🟡 Kopiowanie całej mapy z obiektami pod nowym numerem między klientami.
49. 🟡 Mapa świata: edycja punktów na mapie świata i połączeń.

## Etap 9 - grafika, ikony, interfejs

50. 🟡 Podgląd okien interfejsu gry (z tekstur NStpuData) z tekstami z „Teksty okna gry”.
51. 🟡 Podmiana ekranu ładowania i ekranu logowania w kilku krokach.
52. 🟢 Paczki ikon: eksport / import całej grupy ikon z opisem.
53. 🟢 Edytor obrazków: zaznaczanie, kopiuj / wklej fragment, lustro, powiększenie.
54. 🟡 Kursor myszy gry - podgląd i podmiana (jeśli w plikach klienta).
55. 🟢 Ikona dla nowego przedmiotu „z niczego”: szablon ramki + Twój obrazek.

## Etap 10 - postacie i sprite'y

56. 🟡 Kreator nowego wyglądu potwora: przefarbowanie + nowy numer wyglądu w plikach klienta.
57. 🟡 Edytor kolejności klatek animacji na osi czasu (przeciąganie klatek).
58. 🟢 Eksport wszystkich animacji potwora jako GIF / arkusz PNG jednym kliknięciem.
59. 🟡 Zwierzaki i partnerzy: osobna lista z podglądem.
60. 🟡 Wierzchowce: lista z podglądem przemiany.

## Etap 11 - dźwięki i muzyka

61. 🟢 Lista „gdzie używany jest ten dźwięk” (umiejętności, potwory).
62. 🟢 Zmiana głośności wielu dźwięków naraz.
63. 🟡 Podmiana muzyki mapy (który utwór gra na której mapie).
64. 🟢 Odtwarzanie muzyki MP3 w programie.

## Etap 12 - serwer

65. ⭐🟡 Pełny eksport do serwera NosCore jednym przyciskiem (dane + świat + sklepy + dialogi) w formacie,
    który serwer czyta od razu.
66. 🟡 Eksport do innych serwerów open source (jeśli formaty są publiczne i licencje pozwalają).
67. 🟡 Trasy NPC: rysowanie ścieżki, po której chodzi NPC.
68. 🟡 Planer eventów: kalendarz wydarzeń serwera (bossy, mnożniki) z eksportem.
69. 🟢 Strefy potworów zapisane jako strefy (do edycji później), nie tylko pojedyncze potwory.
70. 🟡 Import świata z bazy serwera (SQL) z powrotem do programu - już częściowo jest, dopracować.

## Etap 13 - paczki modów i dzielenie się

71. 🟢 Strona-galeria paczek gotowa do wrzucenia na GitHub Pages jednym kliknięciem.
72. 🟡 Paczki zależne: paczka B wymaga paczki A (kolejność nakładania).
73. 🟢 Podpis autora w paczce (kto zrobił, wersja, data) widoczny przed nałożeniem.
74. 🟡 Aktualizacja paczki u graczy: gracz nakłada tylko różnicę.
75. 🟢 Instalator paczki dla graczy z polskim i angielskim opisem.

## Etap 14 - wygoda pracy

76. ⭐🟢 Zakładki w Bazie danych (kilka list otwartych naraz).
77. 🟢 Ostatnio edytowane rekordy na stronie Start.
78. 🟢 Własne skróty klawiszowe.
79. 🟢 Większe czcionki / tryb dla słabszego wzroku.
80. 🟡 Cofanie zmian w całym programie jedną historią (Ctrl + Z wszędzie, nie tylko w mapach i rekordach).
81. 🟢 Autozapis kopii roboczej co kilka minut (bez zapisu do plików gry).
82. 🟢 Przeciągnij i upuść pliki PNG / paczki na okno programu.
83. 🟡 Szybsze rysowanie obrazu mapy (jeszcze kilka razy).
84. 🟢 Ciemny / jasny wygląd przełączany bez restartu.

## Etap 15 - pomoc i nauka

85. 🟢 Podpowiedzi po najechaniu myszką na każde pole edytora (co to pole robi w grze).
86. 🟢 Filmy krótkie (GIF) w instrukcji przy każdym zadaniu.
87. 🟢 Instrukcja po niemiecku i francusku (jest polska).
88. 🟢 Przykładowy mod „od zera do serwera” jako gotowa paczka do nauki (bez plików gry).
89. 🟢 Strona z najczęstszymi pytaniami (FAQ).

## Etap 16 - jakość kodu i projektu

90. 🟢 Więcej testów automatycznych (każde nowe narzędzie z testem).
91. 🟡 Podział dużych plików programu na mniejsze (łatwiejsze dalsze dodawanie).
92. 🟢 Sprawdzanie stylu i błędów kodu na GitHubie przy każdej zmianie.
93. 🟢 Podpisany cyfrowo .exe (mniej ostrzeżeń Windowsa) - *płatne, Twoja decyzja*.
94. 🟢 Strona projektu: zrzuty ekranu nowych narzędzi, krótki film.

## Etap 17 - pomysły na później (do decyzji)

95. 🔴 Własny model 3D do gry (import OBJ do NStgData) - trudne, format modeli trzeba dopracować.
96. 🔴 Nowa mapa z własnym terenem (nie tylko obiekty) - zależy od formatu.
97. 🔴 Edytor plików wideo NAM.
98. 🟡 Wtyczki od innych ludzi: katalog wtyczek w programie.
99. 🟡 Tryb dla serwera: program jako narzędzie online (przeglądarka) dla ekipy serwera.
100. 🟡 Integracja z Twoim projektem bota / Client Studio (wspólne tabele i nazwy).

---

## Kolejność, którą proponuję

1. Etap 1 (testy) - bo bez tego reszta może mieć ukryte błędy.
2. Etap 2 (raport „czy mod gotowy”) i Etap 3 (porównanie z nową wersją gry) - największa korzyść na co dzień.
3. Etapy 4, 5, 7 i 8 (edycja) - po trochu z każdego, najpierw rzeczy ⭐ i 🟢.
4. Etapy 9-16 w miarę czasu, Etap 17 tylko jeśli zdecydujesz.

Wersja na Maca: **nie robię** (Twoja decyzja).
