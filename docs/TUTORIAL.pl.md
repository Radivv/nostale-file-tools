# Własny przedmiot: od zera do serwera

Jedno całe zadanie krok po kroku: nowy miecz z własną nazwą, ikoną, ceną i statystykami, wypadający
z potwora, sprzedawany przez NPC, sprawdzony i spakowany. Każdy krok to jedno lub dwa kliknięcia. Nic nie
trafia do plików gry, dopóki nie naciśniesz **Zapisz**, a pierwszy zapis zostawia oryginał jako plik `.bak`.

Przed zapisem zamknij grę. Jeśli możesz, pracuj na kopii klienta (Narzędzia → *Kopie zapasowe klienta…*).

## 1. Wskaż programowi klienta

Uruchom program. Jeśli sam nie znajdzie gry, naciśnij **Wybierz…** na stronie Start i wskaż folder
`NostaleData`. Potem otwórz **Baza danych** i naciśnij **Zbuduj**.

## 2. Zrób przedmiot z kopii

1. Baza danych → **Przedmioty**, wpisz nazwę miecza podobnego do tego, który chcesz.
2. Zaznacz go i naciśnij **Nowy z tego…**.
3. Podaj wolny numer i nazwę. Kopia dostaje własną nazwę i opis w każdym pliku językowym klienta.

Formularz nowego przedmiotu otwiera się od razu.

## 3. Ustaw liczby

Zmień, co trzeba: cenę, poziom, obrażenia, celność, maskę klas, możliwość handlu. Naciśnij **Zastosuj**.
Przycisk **Efekty…** otwiera dodatkowe efekty przedmiotu (np. zmiana ataku).

## 4. Daj mu własną ikonę

1. Galeria → `NSipData.NOS` → **Dodaj nową ikonę…** i wybierz swój PNG. Program poda numer nowej ikony.
2. W formularzu przedmiotu wpisz ten numer w polu **Numer ikony**.

## 5. Niech wypada z potwora

Baza danych → **Potwory**, zaznacz potwora, **Edytuj…**. Na liście dropów dopisz linię:

```
13890  2.5  1
```

Czyli: numer przedmiotu, szansa w procentach, ilość. Naciśnij **Zastosuj**.

## 6. Sprawdź swoją pracę

Baza danych → **Narzędzia ▾ → Sprawdź błędy…**. Drop nieistniejącego przedmiotu, brak nazwy albo ikony
pokażą się tutaj. Dwuklik na wierszu otwiera rekord.

## 7. Zapisz

Naciśnij **Zapisz** na pasku na dole. Zmienione archiwa zostają zapisane, oryginały zostają jako `.bak`.

## 8. Powiedz o tym serwerowi

Klient zna już przedmiot; serwer też musi go znać.

- Start → **Eksport dla serwera…** zapisuje odkodowane pliki danych, które czytają otwarte parsery serwerów
  (`Item.dat`, `monster.dat`, pliki językowe, siatki map). Wczytaj je tak, jak wymaga Twój serwer.
- Sprzedaż u NPC: Mapy → **Więcej ▾ → Świat serwera**, zaznacz NPC (albo postaw nowego na mapie), dopisz numer
  przedmiotu do listy sklepu, **Zastosuj**, potem **Eksport SQL…**. Przed uruchomieniem pliku sprawdź nazwy
  tabel i kolumn w swojej bazie - są zgodne z serwerem NosCore.

## 9. Daj zmianę graczom

Start → **Utwórz paczkę modów…** robi jeden mały plik `.ntmod` tylko z tym, co zmieniłeś. Na innym kliencie:
Start → **Nałóż paczkę modów…**. Paczki udostępniaj tylko tam, gdzie wolno.

## Gdy coś poszło źle

- Baza danych → **Narzędzia ▾ → Historia zmian…** pokazuje każdą zapisaną zmianę; zaznacz wiersze i cofnij je.
- **Narzędzia ▾ → Kopie zapasowe klienta…** przywraca wszystkie pliki naraz.
- Albo zamknij program i zmień nazwę pliku `.bak` z powrotem na `.NOS`.
