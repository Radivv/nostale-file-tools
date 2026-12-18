# Dein eigenes Item: von null bis zum Server

Eine ganze Aufgabe Schritt für Schritt: ein neues Schwert mit eigenem Namen, Icon, Preis und Werten, das ein
Monster fallen lässt, das ein NPC verkauft, geprüft und verpackt. Jeder Schritt ist ein oder zwei Klicks.
Nichts wird in die Spieldateien geschrieben, bevor du **Speichern** drückst, und das erste Speichern behält
das Original als `.bak`-Datei.

Schließe das Spiel vor dem Speichern. Arbeite wenn möglich mit einer Sicherung
(Werkzeuge → *Sicherungen des Clients…*).

## 1. Dem Programm den Client zeigen

Starte das Programm. Findet es das Spiel nicht selbst, drücke auf der Startseite **Wählen…** und wähle den
Ordner `NostaleData`. Öffne dann **Datenbank** und drücke **Erstellen**.

## 2. Das Item aus einer Kopie anlegen

1. Datenbank → **Items**, tippe den Namen eines Schwerts, das deinem Wunsch nahekommt.
2. Wähle es aus und drücke **Neu aus diesem…**.
3. Gib eine freie Nummer und einen Namen ein. Die Kopie bekommt in jeder Sprachdatei einen eigenen Namen und
   eine eigene Beschreibung.

Das Formular des neuen Items öffnet sich sofort.

## 3. Die Zahlen setzen

Ändere, was du brauchst: Preis, Level, Schaden, Trefferrate, Klassenmaske, Handelbarkeit. Drücke
**Anwenden**. Der Knopf **Effekte…** öffnet die Zusatzeffekte des Items.

## 4. Ein eigenes Icon

1. Galerie → `NSipData.NOS` → **Neues Icon hinzufügen…** und wähle dein PNG. Das Programm nennt die Nummer.
2. Trage diese Nummer im Item-Formular bei **Icon-Nummer** ein.

## 5. Ein Monster lässt es fallen

Datenbank → **Monster**, Monster wählen, **Bearbeiten…**. In der Drop-Liste eine Zeile ergänzen:

```
13890  2.5  1
```

Das heißt: Item-Nummer, Chance in Prozent, Menge. Drücke **Anwenden**.

## 6. Die Arbeit prüfen

Datenbank → **Werkzeuge ▾ → Auf Fehler prüfen…**. Ein Drop eines Items, das es nicht gibt, ein fehlender
Name oder ein fehlendes Icon erscheinen hier. Doppelklick öffnet den Datensatz.

## 7. Speichern

Drücke **Speichern** in der Leiste unten. Die geänderten Archive werden geschrieben, die Originale bleiben
als `.bak`.

## 8. Dem Server Bescheid geben

Der Client kennt das Item jetzt; der Server muss es auch kennen.

- Start → **Export für Server…** schreibt die dekodierten Datendateien, die die Open-Source-Server-Parser
  lesen (`Item.dat`, `monster.dat`, Sprachdateien, Kartenraster). Importiere sie so, wie dein Server es will.
- Verkauf bei einem NPC: Karten → **Mehr ▾ → Serverwelt**, NPC wählen (oder einen neuen setzen), Item-Nummer
  in die Shop-Liste, **Anwenden**, dann **SQL exportieren…**. Prüfe Tabellen- und Spaltennamen gegen deine
  Datenbank, bevor du die Datei ausführst - sie folgen dem NosCore-Server.

## 9. Die Änderung an die Spieler geben

Start → **Mod-Paket erstellen…** macht eine kleine `.ntmod`-Datei nur mit dem, was du geändert hast. Auf
einem anderen Client: Start → **Mod-Paket anwenden…**. Teile Pakete nur dort, wo es erlaubt ist.

## Wenn etwas schiefging

- Datenbank → **Werkzeuge ▾ → Verlauf der Änderungen…** listet jede gespeicherte Änderung; wähle Zeilen und
  nimm sie zurück.
- **Werkzeuge ▾ → Sicherungen des Clients…** spielt alle Dateien auf einmal zurück.
- Oder schließe das Programm und benenne die `.bak`-Datei wieder in `.NOS` um.
