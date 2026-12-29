# Rechenkern: Was er kann

Stand 29. Dezember 2026. Laufende Summen, Vorschau, Wasserkonto und Kulturen von der Saat bis zur Ernte.

## Ausprobieren

Im Projektordner:

- `python hole_daten.py` holt die neuesten Messwerte.
- `python zeige_heute.py` zeigt den aktuellen Stand.
- `python zeige_heute.py 2026-05-01` zeigt, was das Werkzeug an diesem Tag gesagt hätte.
- `python -m unittest` rechnet alle Beispiele nach.
- `python -m tests.verfahren_vergleichen` wiederholt den Wettbewerb der Verfahren.

Eigene Temperaturziele kommen in `ziele.toml`.

## Laufende Summen

**`temperatursumme(reihe, basis, start, ende)`** zählt Gradtage: Tagesmittel minus Basis, nie unter 0.
Beispiel mit Basis 10: 12, 8 und 15 Grad ergeben 2 + 0 + 5 = 7 Gradtage.

**`wasserbilanz(reihe, start, ende)`** zählt Regen minus Verdunstung in mm.
Beispiel: 10 mm Regen bei 4 mm Verdunstung, dann 0 mm bei 5 mm, ergibt 6 - 5 = 1 mm.

Beide melden zusätzlich, wie viele Tage ohne Messung sind. Fehlende Werte zählen nie als 0 mm Regen.

## Vorschau

**`vorschau_zieldatum`** und **`vorschau_wasserbilanz`** gehen vom heutigen Stand aus und hängen viele mögliche Fortsetzungen an. Jede hat ein Gewicht. **`quantil`** liest daraus den mittleren Wert und die Spanne ab.

### Woher die Fortsetzungen kommen

**`standardjahre`** verbindet drei Dinge:

1. **Trend:** Frühere Jahre werden auf das heutige Klima gehoben. Ein Juli von 1995 wird so viel wärmer gerechnet, wie die Juli seither im Trend wärmer geworden sind. Das gilt für Temperatur und Verdunstung. Beim Regen ist der Trend zu unsicher, er bleibt wie gemessen.
2. **Gewicht:** Ein 15 Jahre älteres Jahr zählt nur halb so viel.
3. **Klimamodelle:** Ein Drittel des Gewichts kommt aus dem Szenario CH2025 für 1.5 Grad globale Erwärmung, 630 Modelljahre aus 21 Modellen. **`eichen`** gleicht vorher die Abweichung der Modelle von der Station aus.

Mit den Stufen 2, 2.5 und 3 Grad lässt sich dieselbe Vorschau für die Zukunft rechnen.

### Wettbewerb der Verfahren

Geprüft an den Jahren 2007 bis 2026. Jedes Jahr wurde nur mit Messungen aus den Jahren davor vorhergesagt, ohne Wetterprognose. Die Güte bewertet die ganze Vorhersage samt Spanne, kleiner ist besser. Schieflage heisst: Im Mittel zu spät (+) beziehungsweise zu nass (+).

| Verfahren | Temperaturziel: Güte | Schieflage | Wasserbilanz: Güte | Schieflage |
|---|---|---|---|---|
| alle Jahre gleich | 3.38 Tage | +3.4 | 89 mm | +44 mm |
| neuere Jahre stärker (Halbwert 15) | 3.19 | +3.2 | 88 | +36 |
| nur Trend | 2.80 | +0.8 | 84 | +14 |
| nur Szenario 1.5 Grad | 2.65 | -0.1 | 81 | +13 |
| **Standard: alle drei** | **2.69** | **+0.7** | **83** | **+12** |

Das Szenario allein schneidet minim besser ab, ist aber mit Messungen bis 2020 geeicht und hatte dadurch einen kleinen Vorteil. Die Mischung stützt sich auf zwei unabhängige Beine.

### Grenzen

- Temperaturziele: im Mittel 4 Tage daneben, bei 20 bis 45 Tagen Vorlauf.
- Wasserbilanz bis Ende August: im Mittel rund 115 mm daneben. Regen lässt sich über Monate nicht vorhersagen. Verlässlich ist der heutige Stand, die Vorschau ist eine Risikoangabe.
- 2026 lag ausserhalb der 80%-Spanne. Extremjahre bleiben Überraschungen.
- Die gemessene Verdunstung war 2017 bis 2026 höher (619 mm von April bis September), als die Modelle für 1.5 Grad erwarten (581 mm). Auch deshalb gehört der gemessene Trend dazu.
- Die Tagesprognose für die nächsten Tage fehlt noch.

## Wasserkonto

**`wasserkonto_tag`** bucht einen Tag und gibt Fehlbetrag, Versickerung, Stress und Verbrauch zurück. Formeln und Beispiel stehen in `BAUPLAN.md`, Abschnitt 5.

### Startwert

Gerechnet mit Grasbestand (Kc 1.0) und Wetter Buchs/Aarau seit 1991, **unter idealen Bedingungen**: Jeder Regen dringt vollständig ein und verteilt sich gleichmässig. Die Auffülltage sind deshalb frühestmögliche Termine.

- Bei 80, 160 und 240 mm Speicher war das Konto nach jedem Sommer spätestens Ende Februar wieder voll.
- Mit 160 mm Speicher war der früheste Auffülltag Anfang September, der späteste am 31. Januar.
- Am 31. Dezember stimmt "voll" nicht immer: Ende 2015 fehlten noch 71 mm.
- Am 1. März fehlten in 35 Jahren nie mehr als 15 mm.
- 2026: voll am 23. November bei 160 mm Speicher, am 19. Dezember bei 240 mm. Bei 320 mm fehlten am 27. Dezember noch 53 mm.

### Kontrolle der Auffüllung, Stand 28. Dezember 2026

Fehlbetrag am 27. Dezember 2026, wenn nicht aller Regen ankommt:

| Annahme | Speicher 160 mm | Speicher 240 mm |
|---|---|---|
| ideal | 0 mm | 0 mm |
| 10 % fliessen ab | 0 | 19 |
| 20 % fliessen ab | 0 | 46 |
| 30 % fliessen ab | 5 | 72 |
| bei trockenem Boden läuft bis zur Hälfte durch Risse vorbei | 0 | 83 |
| streng: 20 % Abfluss, 1 mm Benetzung pro Tag und Risse | 68 | 146 |

Messungen des Bodenmessnetzes (bodenmessnetz.ch), Saugspannung in 20 und 35 cm Tiefe:

- Alle Wiesenstationen im Aargau waren am 28. Dezember nass (unter 4 cbar).
- Zwei Stationen liefen im Herbst durch: In 35 cm wurde Stüsslingen am 11. November und Dulliken am 20. November nass. Unser Konto mit 80 mm Speicher war am 12. November voll.
- Die Waldstation Vordemwald war mit 22 bis 27 cbar noch nicht nass, Anfang Dezember waren es über 400 cbar.
- Tiefer als 35 cm misst im Aargau keine Station.

Belegt ist die Auffüllung also nur für die obersten 35 cm unter Wiese, rund 55 mm Speicher. Für tiefe Böden, Bäume und Wald darf das Werkzeug nicht "voll" melden, sondern eine Spanne. Offen: Abfluss und Risse als einstellbare Werte in den Kern aufnehmen.

### Vergleich mit dem Bund

Unser Konto (160 mm Speicher) gegen die Bodenfeuchte der Trockenheitsplattform, Wochenwerte seit 1991: Korrelation 0.77 bis 0.85, je nach Region (geprüft: 31, 37, 39 und 42). Welche Region für Buchs/Aarau gilt, ist noch zu klären. Unser Konto füllt sich im Herbst langsamer: Mitte November 2026 zeigte es 64 %, der Bund 96 bis 99 %.

## Verdunstung

**`et0_fao`** rechnet nach FAO-56 (Penman-Monteith) und wird für Quellen ohne eigene Verdunstung gebraucht, etwa die Klimaszenarien. Kontrolle gegen MeteoSchweiz in Buchs/Aarau seit 1991: mittlere Abweichung 0.06 mm pro Tag.

## Kulturen aus der PDB

- `fao_in_pdb.py <plants.db>` ordnet die FAO-Werte den Pflanzen der PDB zu und schreibt eine Prüfliste nach `daten/fao56/vorschlaege.csv`. Erst mit `--schreiben` landen sie in der Datenbank, alle als "vorschlag". Gemischte Arten (Rande und Mangold, Zucchetti und Kürbis) werden über den deutschen Namen der Sorte zugeordnet.
- `kulturen_vergleichen.py <plants.db> [station]` holt die Werte aus der PDB und rechnet ganze Saisons durch. Welche Kulturen, wann gesät und geerntet wird, steht in `kulturen.toml`. Die Termine dort sind Startwerte und dürfen angepasst werden.

### Von der Saat bis zur Ernte: `kern/kultur.py`

- **Phasen:** Anfang, Wachstum, voll entwickelt, Reife. Die Dauer kommt aus FAO-56, Tabelle 11, und wird im gleichen Verhältnis auf die eigenen Termine gestreckt.
- **Wasserbedarf (Kc):** bleibt am Anfang gleich, steigt im Wachstum, bleibt oben und ändert sich in der Reife bis zum Endwert.
- **Wurzeln:** wachsen gleichmässig, bis der Bestand voll entwickelt ist. Der Boden darunter hat ein eigenes Konto. Die Wurzeln nehmen das Wasser mit, das sie dort antreffen.
- **Ertragsverlust:** `Ky x fehlender Anteil Wasser`. Beispiel: Mais (Ky 1.25) bekommt 20 % zu wenig, also 25 % weniger Ertrag. Für Salat und Apfel gibt die FAO kein Ky an, dort bleibt das Feld leer.

Ergebnis für Buchs/Aarau, Lehm. Bewässerung in mm, damit kein Trockenstress entsteht. Ernte ohne Bewässerung, verglichen mit einem normalen Jahr, Rohwert der Formel:

| Kultur | mm normal | mm 2018 | mm 2026 | mm bei 3 Grad | Ernte 2018 | Ernte 2026 | Ernte bei 3 Grad |
|---|---|---|---|---|---|---|---|
| Kopfsalat, ein Satz | 61 | 105 | 145 | 81 | - | - | - |
| Kartoffel | 159 | 315 | 370 | 244 | -26 % | -49 % | -14 % |
| Zuckermais | 79 | 154 | 225 | 87 | -23 % | -48 % | -10 % |
| Körnermais | 0 | 106 | 361 | 119 | -20 % | -40 % | -8 % |
| Zwiebel | 179 | 345 | 388 | 257 | -25 % | -52 % | -12 % |
| Tomate, Freiland | 73 | 200 | 365 | 152 | -21 % | -39 % | -10 % |
| Soja | 80 | 224 | 286 | 159 | -20 % | -35 % | -10 % |
| Apfel mit Gras | 114 | 364 | 449 | 224 | - | - | - |

"Bei 3 Grad" ist das mittlere Jahr einer 3 Grad wärmeren Welt, nicht das schlimmste.

### Stimmt das? Vergleich mit echten Kartoffelerträgen

`python tests/ertrag_pruefen.py <plants.db> bus pay reh` vergleicht den Kern mit den Schweizer Kartoffelerträgen 2005 bis 2026 (swisspatat), hier mit dem Wetter von Buchs/Aarau, Payerne und Zürich-Reckenholz.

| | Zusammenhang (1 = perfekt, 0 = keiner) |
|---|---|
| trockene Hälfte der Jahre | 0.84 |
| nasse Hälfte der Jahre | 0.08 |
| alle Jahre | 0.47 |

- **In trockenen Jahren** erkennt der Kern gut, welches Jahr schlechter wird. Es sind nur 11 Jahre, also ein guter Hinweis und kein Beweis.
- **Die Ausschläge sind etwa doppelt so gross wie in Wirklichkeit.** 2026: Kern -40 %, echt -23 % gegenüber dem Mittel. 2018: Kern -18 %, echt +5 %. Mögliche Gründe: Ein Teil der echten Felder wird bewässert, die Wurzeln reichen tiefer, Wasser steigt von unten nach. Das ist noch nicht untersucht.
- **In nassen Jahren** ist der Kern blind. 2021 hielt er für hervorragend, echt waren es -17 %. Krautfäule, Staunässe und Hagel kennt er nicht.

Darum gilt vorerst: Die Reihenfolge der Jahre zeigen, keine Prozente als Versprechen. Bewusst nicht gemacht: den Kern so lange verstellen, bis die Zahlen passen.

### Vereinfacht

Regen zählt voll. Bei Werten mit Spannweite gilt die Mitte. Für den Boden vor der Saat nimmt das Programm eine einfache Bedeckung an. Hitze schadet hier nur über den Wasserverbrauch, nicht direkt an Blüte oder Knolle.
