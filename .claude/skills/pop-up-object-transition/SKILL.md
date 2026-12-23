---
name: pop-up-object-transition
description: "Pop-Up Object Transition für Videos: einzelne Objekte oder Elemente erscheinen nacheinander mit einer federnden Pop-Up-Bewegung (Rebound) und Pop-Sound in einer Szene, danach läuft das Video normal weiter. Immer verwenden, wenn der Nutzer pop-up-object-transition nennt oder Pop-Up-Transition, Pop-Up-Effekt, Objekte aufploppen lassen, Elemente nacheinander erscheinen lassen, pop-up object transition oder pop-up transition edit sagt, auch bei CapCut-Anleitungen dafür. Nicht für Pop-up-Fenster auf Webseiten und nicht für Clone- oder Grid-Effekte."
---

# Pop-Up Object Transition

Elemente einer Szene erscheinen **nacheinander**: Jedes schießt kurz von unten ins Bild, geht minimal über seine Endposition hinaus und federt zurück. Am Ende steht die vollständige Szene und das Video läuft normal weiter. Jede Landung bekommt einen kurzen Pop-Sound.

Referenz: Transition Effects Series EP.3, POP-UP Effect von @yok.lagun, https://www.instagram.com/p/DgoqS3ekxRX/ (CapCut PC). Der Clone- und der Grid-Effekt aus demselben Post gehören nicht dazu.

## Eingaben

Nur nachfragen, wenn etwas wirklich fehlt und nicht aus den Clips hervorgeht.

| Angabe | Bedeutung | Standard |
|---|---|---|
| Basisclip | Szene noch ohne die Elemente (leerer Korb, Tisch, Hintergrund) | nötig |
| Elemente | Objekte in der gewünschten Reihenfolge, als Clips, Standbild oder PNG | nötig |
| Zeitpunkt / Beat | Start des ersten Pops oder Beat, auf dem die Pops landen | nachfragen, wenn offen |
| Format | z. B. 9:16, 1080 × 1920 | Format des Videos |
| Sound | Pop, optional Whoosh | Pop an, dezent; Whoosh aus |

Ohne andere Ansage: Abstand 4–6 Frames (Standard 5), Gesamtdauer ca. 1–2 s. Bei mehr als etwa 9 Elementen den Abstand auf 4 senken oder sagen, dass der Effekt länger wird.

Gibt es nur einen Clip mit bereits vollständiger Szene, fehlt das leere Bild. Dann nach einem leeren Clip fragen oder, bei ruhigem Hintergrund, ein leeres Standbild durch Retusche bauen und das dem Nutzer sagen.

## Welcher Weg

- **Nutzer schneidet selbst in CapCut:** Weg A als Anleitung ausgeben, mit seinen Elementen, seiner Reihenfolge und ausgerechneten Zeiten.
- **Clips liegen vor und er will das fertige Video:** Weg B, selbst rendern.

## Bewegung (gilt für beide Wege, bei 30 fps)

| Frame ab Start | Position | Größe |
|---|---|---|
| 0 | 10–15 % der Bildhöhe unter der Endposition (Standard 12 %), ggf. verdeckt | 90 % |
| 10 | ca. 2 % **über** der Endposition | 103–105 % |
| 15 | Endposition = **Landeframe**, hier sitzt der Pop-Sound | 100 % |
| 20 | endgültig in Ruhe | 100 % |

Easing: „Rebound Out“ bzw. eine Kurve mit leichtem Überschwingen, nie linear. Andere Framerate: Frames × fps / 30 (10 Frames ≈ 0,33 s). Das nächste Element startet 4–6 Frames später.

## Weg A: CapCut (PC)

Menünamen können je nach Version und Sprache leicht abweichen.

1. **Zwei Clips einfügen:** Basisclip auf die Hauptspur, darüber das Material mit den Elementen.
2. **Freeze Frame:** dort erzeugen, wo das Element vollständig und gut sichtbar ist.
3. **Teilen:** Freeze Frame mit **Strg+B** splitten.
4. **Element isolieren:** ersten Teil wählen, **Remove BG → Custom removal**, nur das eine Objekt stehen lassen. Kanten nacharbeiten: keine Hintergrundreste, kein heller Saum.
5. **Positionieren:** als Overlay exakt an die Endposition, in Originalgröße.
6. **Positions-Keyframes:** Start unterhalb der Endposition; **10 Frames** weiter leicht darüber; **5 Frames** weiter zurück Richtung Endposition; **weitere 5 Frames** in Ruhe. Auf die Keyframes **„Rebound Out“** anwenden, bei Bedarf unter **Curves** feinjustieren. Den Ruhe-Keyframe zuerst setzen, dann stimmt die Endposition sicher.
7. **Keyframes kopieren** und auf jedes weitere Element einfügen. Danach die Endposition jedes Elements prüfen, weil kopierte Positionswerte die des ersten Elements sein können.
8. **Wiederholen** für jedes Element (Freeze Frame, Strg+B, Custom removal, eigene Spur, Keyframes), Start um je 4–6 Frames versetzt.
9. **Ebenen ordnen:** hintere Elemente auf tiefere Spuren, vordere darüber. Kommen die Elemente aus einem Behälter, dessen Vorderkante als oberste Ebene ausschneiden.
10. **Frame-genau trimmen:** Übergänge und Standbilder bis auf wenige Frames (z. T. 2) kürzen, damit nichts doppelt steht, aufblitzt oder springt.
11. **Sound:** Pop auf jeden Landeframe, optional leiser Whoosh ab Start. Musik nicht übertönen.
12. **Ende:** Nach dem letzten Pop läuft das vollständige Video weiter. Position, Größe und Farbe müssen mit der echten Szene übereinstimmen.

## Weg B: selbst rendern

Braucht ffmpeg und Python mit `opencv-python-headless` und `numpy` (einmalig `python3 -m pip install opencv-python-headless numpy`, meldet pip `externally-managed-environment`, `--break-system-packages` anhängen). Auf dem Mac `ffmpeg-full` nehmen (`brew install ffmpeg-full`), nur das wandelt HDR-Clips vom iPhone; das Skript findet es selbst. Andere Pfade über die Variablen `FF` und `FP` setzen. Das getestete Skript liegt neben dieser Datei unter `scripts/popup.py`; unten steht nur `popup.py`, also den vollen Pfad einsetzen. `config.json` und Clips in einen eigenen Arbeitsordner legen, Pfade in der Config gelten relativ zu ihr.

1. **Frames ansehen:** `python3 popup.py frame voll.mp4 0.5 voll.png 1080 1920`, ebenso vom Basisclip. Einen Zeitpunkt wählen, an dem alle Elemente fertig stehen und keine Hand mehr im Bild ist: das ist `freeze`.
2. **Koordinaten ablesen** (Pixel im Ausgabeformat) und `config.json` schreiben.
3. **Masken prüfen:** `python3 popup.py masken config.json`, dann `*_masken.png` ansehen. Magenta zeigt Hintergrundreste, Schwarz zeigt helle Säume.
4. **Rendern:** `python3 popup.py render config.json`.
5. **Prüfen** (siehe unten), erst dann ausliefern.

```json
{
  "basis": "leer.mp4", "szene": "voll.mp4", "freeze": 0.5,
  "start": 1.0, "format": [1080, 1920], "abstand": 5,
  "elemente": [
    {"name": "Flasche", "quelle": "flasche.mp4", "zeit": 0.2, "box": [290, 540, 220, 620], "ebene": 1},
    {"name": "Apfel", "polygon": [[385,1040],[450,915],[610,960],[610,1110],[450,1170]], "ebene": 3}
  ],
  "vordergrund": [[160,1130],[540,1191],[920,1130],[960,1540],[120,1540]],
  "ausgabe": "fertig.mp4"
}
```

- `basis`: leere Szene, Clip oder Standbild (ein Standbild bleibt nach dem Effekt noch `nachlauf` Sekunden stehen, Standard 2). `szene`: Clip der vollständigen Szene, der danach ab `freeze` weiterläuft. Ohne `szene` bleiben die Elemente bis zum Ende des Basisclips liegen.
- Timing, eins davon: `start` (Sekunde des ersten Pop-Starts), `beat` (Sekunde, auf der das erste Element **landet**) oder `beats` (eine Landezeit pro Element). `abstand` in Frames bei 30 fps.
- `elemente`: Reihenfolge = Reihenfolge der Pops. `ebene` = hinten (klein) nach vorne (groß). `box` [x, y, Breite, Höhe] reicht für freistehende Objekte; bei Überlappung ein `polygon` knapp außerhalb des Umrisses, das dünne Teile wie Stiele einschließt.
- Verdeckt ein vorderes Objekt ein hinteres, hat dessen Ausschnitt sonst ein Loch: per `quelle` (Clip oder Standbild) und `zeit` einen Moment nehmen, in dem es ganz sichtbar ist. Es muss dort schon an der Endposition stehen.
- `png`: fertig freigestelltes Bild mit Alpha, entweder in voller Bildgröße oder mit `box` für Lage und Größe. Der beste Weg, wenn die automatische Maske bei Haaren, Glas oder unruhigem Hintergrund nicht sauber wird.
- `vordergrund`: Vieleck der Fläche, hinter der die Elemente hochkommen (Korbkante, Tischkante). Ausschnitte werden dahinter automatisch verlängert; dieser Teil sieht im Kontrollbild seltsam aus, bleibt im Video aber verdeckt.
- Optional: `fps`, `sound` (true/false), `whoosh` (false), `pop_db` (-14), `musik` (Datei) mit `musik_db`, `feather` (1.5), `angleichen` (4 Frames, blendet Schatten und Kanten unsichtbar in die echte Szene), `schwelle` (20, auch pro Element; kleiner bei Objekten, die dem Hintergrund ähneln), `unten` (0.12).

Der Übergang ist nur unsichtbar, wenn Basis und Szene mit fester Kamera und gleichem Licht gedreht sind. Meldet das Skript „ACHTUNG“, dem Nutzer das sagen. Abhilfe: den Basisclip vorher auf die Szene stabilisieren bzw. farblich anpassen. Für künftige Drehs Stativ, feste Belichtung und festen Fokus empfehlen.

HDR-Clips (z. B. iPhone) wandelt das Skript nach SDR; Farben dann kurz gegen das Original prüfen.

In Remotion, After Effects oder anderen Programmen dieselben Werte aus der Bewegungstabelle nehmen, Kante 1–2 px weich.

## Qualitätsregeln

- Elemente erscheinen nacheinander, nie alle gleichzeitig.
- Jedes Element federt sichtbar, bewegt sich aber nicht unruhig oder zu weit.
- Keine Hintergrundreste, keine hellen Kanten.
- Endposition, Größe und Farbe entsprechen der echten Szene, damit der Übergang nicht auffällt.
- Kein Element verdeckt eines, das davor liegen müsste.
- Pop-Sounds sitzen exakt auf den Landeframes und sind nicht zu laut.
- Kein zusätzlicher Zoom, Blur oder Effekt, den der Nutzer nicht verlangt hat.

## Prüfung vor dem Ausliefern

Drei Standbilder ansehen, die das Skript mitschreibt: `*_1_vorher.png` (kein Element sichtbar), `*_2_mitte.png` (Kanten, Ebenen, Staffelung), `*_3_ende.png` (deckt sich mit der echten Szene). Zusätzlich ein paar Frames rund um den Wechsel zur echten Szene. Masken, Timing oder Easing korrigieren, bis alles sauber ist, dann das Video schicken und Startzeit, Reihenfolge und Landezeiten in einem Satz nennen.
