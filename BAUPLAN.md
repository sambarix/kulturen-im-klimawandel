# Kulturen im Klimawandel - Bauplan

Entwurf 0.4, 28. Dezember 2026

Das Werkzeug begleitet Landwirtinnen und Landwirte durch das Jahr: vorausschauen, planen, warnen und, wo möglich, einen Ausweg zeigen. Dieser Plan beschreibt den Rechenkern und die Bausteine darum herum. Die Darstellung bleibt bewusst offen, die baut das Team.

Werte mit **(?)** sind Platzhalter und müssen aus der Praxis kommen.

## 1. Grundregeln

1. Der Kern rechnet nur. Er weiss nicht, woher das Wetter kommt und wie das Ergebnis aussieht.
2. Kulturen, Böden und Praxisregeln sind ausfüllbare Textdateien, kein Code.
3. Alles läuft lokal. Betriebsdaten verlassen den Hof nur, wenn der Betrieb das einschaltet.
4. Jede Zahl trägt ihre Herkunft: gemessen, vom Nachbarn, amtlich, berechnet oder Prognose.
5. Wir zeigen Wahrscheinlichkeiten, keine falschen Gewissheiten.

## 2. Übersicht

```
 Eigene Station   Nachbarn   MeteoSchweiz   Prognose   Klimaszenario
        \            |            |            |            /
         +-----------+---- STANDORTWETTER -----+-----------+
                     (prüfen, auswählen, Lücken füllen)
                                  |
  Boden + Bewirtschaftung ---> RECHENKERN <--- Kultur
                                  |
                           Ergebnistabelle <--- Praxisregeln
                                  |
                     Darstellung (Sache des Teams)
```

## 3. Bausteine

| Baustein | Aufgabe | Form |
|---|---|---|
| Datenquelle | liefert Tageswerte und meldet, welche Grössen sie kennt | Code, eine Datei pro Quelle |
| Standortwetter | macht aus mehreren Quellen eine Tagesreihe für den Hof | Code |
| Verdunstung | berechnet sie, wenn keine Quelle sie liefert | Code |
| Boden | Wasserspeicher, Bodenbedeckung | Textdatei |
| Kultur | Phasen, Wurzeltiefe, Wasserbedarf | Textdatei |
| Praxisregel | wenn - dann - bis wann | Textdatei |
| Rechenkern | Wasserkonto, Phasen, Hitze, Saisonvorschau | Code |

## 4. Wetterdaten

### Tagestabelle

Jede Datenquelle liefert dieselbe Tabelle. Nur Datum und mindestens eine Messgrösse sind Pflicht.

| Feld | Einheit | Bedeutung |
|---|---|---|
| datum | JJJJ-MM-TT | Kalendertag |
| t_min, t_max, t_mittel | °C | Lufttemperatur in 2 m Höhe |
| regen | mm | Tagessumme |
| et0 | mm | Referenzverdunstung |
| strahlung | MJ/m² | Tagessumme der Globalstrahlung |
| feuchte | % | mittlere relative Luftfeuchte |
| wind | m/s | Tagesmittel, umgerechnet auf 2 m Höhe |
| t_boden | °C | Bodentemperatur in 5 cm Tiefe |
| bodenfeuchte | % des nutzbaren Speichers | falls ein Sensor vorhanden ist |
| quelle | Kürzel | zum Beispiel `eigen`, `bus`, `nachbar_01` |
| art | Wort | gemessen, berechnet, prognose oder szenario |

Zu jeder Station gehören Lage, Höhe über Meer und Messhöhe des Windes. Eine fehlende Messung bleibt leer und wird nie als 0 eingetragen. Sonst würde ein Ausfall des Regenmessers wie Trockenheit aussehen.

### Eigene und vernetzte Stationen

Für jeden Stationshersteller gibt es einen kleinen Adapter, der dessen Daten in die Tagestabelle übersetzt. Eine einfache CSV-Datei geht immer, auch ein von Hand abgelesener Regenmesser.

Das Standortwetter wählt **pro Messgrösse** die beste Quelle:

1. eigene Station
2. vernetzte Nachbarstationen, nach Entfernung und Höhenunterschied
3. nächste amtliche Station
4. berechneter Wert

Regen ist sehr lokal, da zählt die eigene Messung am meisten. Temperatur und Strahlung lassen sich gut von weiter her übernehmen.

**Prüfung:** Meldet die eigene Station 0 mm und drei Nachbarn 15 mm, ist wohl der Regenmesser verstopft. Das Werkzeug weist darauf hin, überschreibt aber nichts still.

**Vergangenheit:** Eigene Stationen haben selten Daten seit 1991. Die früheren Sommer kommen deshalb von der amtlichen Station, die eigene liefert die Gegenwart.

**Bodenfeuchtesensor:** Er ist die beste Kontrolle. Weicht das berechnete Wasserkonto ab, wird es auf den Messwert gestellt.

### Daten teilen

- Teilen ist ausgeschaltet, bis der Betrieb es einschaltet, und zwar pro Messgrösse.
- Geteilt wird nur Wetter und auf Wunsch Bodenfeuchte. Kulturen, Erträge und Flächen nie.
- Der Standort kann vergröbert werden, zum Beispiel auf 1 km.
- Es braucht keinen zentralen Server. Version 1 tauscht Dateien über einen gemeinsamen Ordner aus, eine direkte Verbindung kann später als weiterer Adapter dazukommen.
- Fällt das Netz aus, rechnet jeder Hof mit seinen eigenen Daten weiter.

## 5. Rechenkern

### Das Wasserkonto

Der Boden ist ein Konto. Regen und Bewässerung zahlen ein, die Pflanze und die Verdunstung heben ab. Geführt wird der **Fehlbetrag** in mm: 0 heisst voller Speicher.

| Schritt | Formel | in Worten |
|---|---|---|
| Speicher | `TAW = nFK x Wurzeltiefe` | wie viel Wasser die Wurzeln erreichen |
| Bedarf | `ETc = Kc x Bedeckung x ET0` | was die Kultur heute gern hätte |
| Schwelle | `p = p_Kultur + 0.04 x (5 - ETc)`, begrenzt auf 0.1 bis 0.8 | Anteil, der ohne Stress nutzbar ist |
| Stress | `Ks = (TAW - Fehlbetrag) / ((1 - p) x TAW)`, begrenzt auf 0 bis 1 | 1 = kein Stress, 0 = Pflanze kommt an nichts mehr |
| Verbrauch | `ETa = Ks x ETc` | was sie wirklich bekommt |

Reihenfolge pro Tag: Zuerst kommen Regen und Bewässerung dazu, ein Überschuss versickert. Dann wird der Stress bestimmt, zuletzt der Verbrauch abgebucht.

**Beispiel zum Nachrechnen:** Salat auf Lehm, 160 mm nutzbares Wasser pro Meter Boden, 0.3 m Wurzeltiefe. Der Speicher fasst also 48 mm. `p_Kultur` = 0.30, `Kc` = 1.0, Boden offen, Fehlbetrag am Start 10 mm.

| Tag | Regen | ET0 | Fehlbetrag nach Regen | p | Ks | Verbrauch | Fehlbetrag am Abend |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 6 | 10.0 | 0.26 | 1.00 | 6.0 | 16.0 |
| 2 | 0 | 6 | 16.0 | 0.26 | 0.90 | 5.4 | 21.4 |
| 3 | 20 | 3 | 1.4 | 0.38 | 1.00 | 3.0 | 4.4 |

Schon am zweiten Hitzetag leidet der Salat, obwohl der Speicher noch zu zwei Dritteln voll ist. Dieses Beispiel wird unser erster automatischer Test.

### Startwert: der Auffülltag

Das Konto braucht einen Anfangsstand, wie eine Buchhaltung. Statt des 31. Dezembers nehmen wir den **Auffülltag**: den Tag, an dem der Boden nach der Trockenzeit wieder ganz voll ist. Was danach kommt, versickert, der Fehlbetrag steht auf 0 und frühere Fehler sind gelöscht.

Der Tag muss nicht festgelegt werden. Das Konto läuft einfach durch, auch im Winter, und stellt sich selbst auf 0. Beim ersten Start rechnet das Werkzeug aus den Wetterdaten mindestens ein Jahr zurück.

Zwei Konten:

- **Bodenkonto** (Wurzelraum): füllt sich in Buchs/Aarau fast jeden Winter. Das Vorjahr ist dann vergessen.
- **Reservekonto** (Tiefe, Grundwasser, Quellen): sammelt, was unten versickert. Es wird nicht auf 0 gestellt, das Vorjahr wirkt nach. Wichtig für Bäume, Quellen und Bewässerung aus dem Grundwasser. Version 1 zeigt nur die Versickerung seit 1. Oktober im Vergleich zu früheren Wintern.

### Phasen und Hitze

Jede Kultur durchläuft Phasen mit eigener Dauer und eigenem Wasserbedarf. Version 1 zählt Tage, später können es Wärmesummen sein, weil warmes Wetter das Wachstum beschleunigt. Parallel zählt der Kern heisse Tage und Tage mit Wasserstress, getrennt nach Phase.

### Summen: Tageswerte für die App

Zwei laufende Summen sind schon ohne Kultur nützlich und stehen jeden Tag bereit:

- **Temperatursumme:** `Summe von max(0, t_mittel - Basis)` ab einem Startdatum. Basis und Start sind wählbar, denn jede Pflanze und jeder Schädling hat eigene Werte.
- **Wasserbilanz:** `Summe von Regen - ET0` ab einem Startdatum, verglichen mit den Jahren 1991 bis 2020.

Einsatz der Temperatursumme: Keimung, Pflanzenentwicklung, Erntetermin, Auftreten von Schädlingen. Ein Zielwert ist eine Zeile in einer Textdatei:

```toml
[[temperaturziel]]
name = "Beispiel Schädling"
basis = 10                  # °C (?)
start = "01-01"             # (?)
ziel = 300                  # Gradtage (?)
hinweis = "Fallen kontrollieren"
```

**Vorhersage:** Vom heutigen Stand aus werden viele mögliche Fortsetzungen angehängt. Das ergibt ein wahrscheinliches Datum mit Spannweite. Der Klimawandel ist eingerechnet: Frühere Jahre werden auf das heutige Klima gehoben, neuere zählen mehr, und ein Drittel des Gewichts kommt aus den Klimamodellen. Verfahren und Prüfung stehen in `KERN.md`.

**Grenzen:** Das Tagesmittel ist eine einfache Methode, manche Schädlingsmodelle rechnen mit Stundenwerten und einer Obergrenze. Für Keimung zählt die Bodentemperatur, sie braucht ein eigenes Feld. Für Obstschädlinge gibt es bereits SOPRA von Agroscope, dort verweisen wir oder binden an, statt es nachzubauen.

### Saisonvorschau

1. Vom heutigen Stand ausgehen: Bodenwasser und Phase der Kultur.
2. Die nächsten Tage mit der Wetterprognose rechnen.
3. Danach die Vergleichsjahre anhängen (frühere Sommer, auf das heutige Klima gehoben, dazu Modelljahre) und bis zur Ernte durchrechnen.
4. Zählen: In wie vielen Fällen geht es gut, in wie vielen wird es kritisch?

Das Klimaszenario läuft genauso, nur mit den Sommern einer wärmeren Welt. So wird aus "1.5, 2 oder 3 Grad" eine Aussage zur einzelnen Kultur.

### Funktionen

| Funktion | hinein | heraus |
|---|---|---|
| `standortwetter` | Tagestabellen, Standort | eine Tagesreihe, Hinweise auf Unstimmigkeiten |
| `verdunstung` | Temperatur, Strahlung, Feuchte, Wind | ET0 in mm |
| `phase` | Kultur, Pflanzdatum, Tag | aktuelle Phase, Kc, Wurzeltiefe |
| `wasserkonto_tag` | Fehlbetrag, Regen, Bewässerung, ET0, Kultur, Boden | neuer Fehlbetrag, Stress, Verbrauch, Versickerung |
| `temperatursumme` | Tagesreihe, Basis, Startdatum | Gradtage pro Tag |
| `wasserbilanz` | Tagesreihe, Startdatum | Regen minus ET0, Vergleich mit 1991-2020 |
| `zieldatum` | heutiger Stand, Zielwert, frühere Jahre | wahrscheinliches Datum mit Spannweite |
| `saison` | Start, Tagesreihe, Kultur, Boden | Ergebnistabelle |
| `vorschau` | heutiger Stand, Prognose, frühere Sommer | Wahrscheinlichkeiten, Wasserbedarf |
| `regeln_pruefen` | Ergebnis, Vorschau, Praxisregeln | Hinweise mit Frist |

Zu jeder Funktion gehört eine halbe Seite Beschreibung in Alltagssprache mit einem Beispiel zum Nachrechnen.

### Ergebnistabelle

Das ist die einzige Schnittstelle zur Darstellung. Pro Tag: Datum, Phase, Bodenwasser in mm und %, Stress, Wasserbedarf in mm und m³, Risiko in %, Hinweise mit Frist, Temperatursummen, Wasserbilanz, verwendete Quellen. 1 mm auf 1 Hektare sind 10 m³.

## 6. Beispiel einer Kulturdatei: Salat

```toml
name = "Kopfsalat, Sommer"
stand = "Entwurf, Praxiswerte fehlen noch"

[wasser]
schwelle_p = 0.30           # FAO
wurzeltiefe_start = 0.10    # m (?)
wurzeltiefe_max = 0.30      # m, FAO nennt 0.3 bis 0.5

[[phase]]
name = "Anwachsen"
tage = 10                   # (?)
kc = 0.7                    # FAO, Gruppenwert Kleingemüse

[[phase]]
name = "Wachstum"
tage = 15                   # (?)
kc = 0.85                   # Mittelwert zwischen Anwachsen und Kopfbildung

[[phase]]
name = "Kopfbildung"
tage = 15                   # (?)
kc = 1.0                    # FAO

[[phase]]
name = "Erntereife"
tage = 5                    # (?)
kc = 0.95                   # FAO

[[regel]]
titel = "Salat droht zu schiessen"
fenster_tage_vor_ernte = 21
wenn = "t_max >= 30"        # Temperatur (?)
an_tagen = 5                # Anzahl (?)
hinweis = "Als Babysalat ernten, Absatz jetzt klären"
moeglich_ab_tag = 25        # nach dem Pflanzen (?)
frist = "vor dem Schossen"
```

## 7. Beispiel einer Bodendatei

```toml
name = "Lehm, gemulcht"
nfk_mm_pro_m = 160          # (?) je nach Bodenart
gruendigkeit = 0.8          # m (?)
bedeckung = "mulch"
faktor_bedeckung = 0.85     # (?) 1.0 = offener Boden
```

Der Bedeckungsfaktor ist eine Vereinfachung. Mulch bremst vor allem die Verdunstung aus dem Boden und wirkt deshalb bei jungen Pflanzen stärker als bei geschlossenem Bestand.

## 8. Reihenfolge

1. Praxiswerte für Salat eintragen.
2. Erledigt: `wasserkonto_tag`, am Beispiel oben geprüft.
3. Erledigt: `temperatursumme`, `wasserbilanz` und Vorschau, siehe `KERN.md`.
4. Erledigt: `saison` mit Phasen, wachsenden Wurzeln und Ertragsverlust, acht Kulturen.
5. Erledigt: Apfel, ohne Änderung am Kern.
6. Erledigt: Klimaszenario, ohne Änderung am Kern.
7. Zweite Station als "eigene" dazu, mit Lücken und einem Fehler, und prüfen, ob das Standortwetter sie richtig behandelt.
8. `vorschau` und Praxisregeln.

Für das Team bleiben: Darstellung, weitere Kulturen und Praxisregeln, Adapter für Wetterstationen, Datenaustausch.

## 9. Offene Punkte

- **Ertragsverlust:** eingebaut für Kulturen mit FAO-Wert. Die Ausschläge sind gegenüber echten Kartoffelerträgen etwa doppelt so gross, siehe `KERN.md`. Der Grund ist noch zu suchen. Bei Salat zählt eher die Qualität als die Menge.
- **Nasse Jahre:** Krautfäule und Staunässe fehlen. 2021 war deshalb ein schlechtes Jahr, das der Kern für gut hielt.
- **Wie viel Regen wirklich ankommt:** Ein Teil fliesst ab, bleibt an Pflanzen hängen oder läuft durch Trockenrisse in die Tiefe. Der Kern zählt bisher jeden Regen voll. Bei tiefen Böden macht das viel aus, siehe `KERN.md`.
- **Hangwasser und Grundwasser:** fehlen in Version 1.
- **Tagesprognose:** Die Quelle ist noch zu wählen.
- **Lizenz:** noch festzulegen.

### Parkplatz: später, damit wir uns nicht verzetteln

- Weitere Regionen prüfen: Berner Oberland, Mittelland, Ostschweiz, Jura, Baselland. Der Kern braucht dafür nur ein anderes Stationskürzel.
- Berggebiet: Höhenunterschied zur Station, Schnee als Wasserspeicher, Süd- und Schattenhang.
- Abfluss und Trockenrisse als einstellbare Werte.
- Bodenmessnetz als laufende Kontrolle, vorher bei den Betreibern nachfragen.

## 10. Quellen

- FAO Irrigation and Drainage Paper 56, Kapitel 6 und 8: https://www.fao.org/4/X0490e/x0490e0b.htm und https://www.fao.org/4/X0490e/x0490e0e.htm
- MeteoSchweiz, Station Buchs/Aarau (BUS) und Klimaszenarien Klima CH2025, Open Data
- Agroscope, SOPRA: https://www.agroscope.admin.ch/en/sopra-pest-forecasting
- BAFU, numerische Daten der Trockenheitsplattform, Open Data