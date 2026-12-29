# Kulturen im Klimawandel

Eine Vorschau und Planungshilfe für alle, die Pflanzen anbauen: Ackerbau, Gemüse, Obst und Futterbau.

Sommer werden heisser, Böden trocknen schneller aus. Dieses Projekt rechnet jeden Tag nach, was das für die eigenen Kulturen heisst:

- **Anfang Jahr:** Wie viel Wasser ist im Boden, und was bedeutet das für die geplanten Kulturen?
- **Vor der Saat:** Wie viel Wasser wird die Kultur voraussichtlich brauchen? Wäre eine andere besser?
- **Während der Kultur:** Wo wird es kritisch, und was lässt sich noch tun?

Eingereicht als Challenge für die [Open Farming Hackdays](https://www.farming-hackdays.ch) 2027.

## Was schon da ist

Ein Rechenkern in Python, ohne Zusatzpakete. Er kann:

- Temperatursummen und Regen minus Verdunstung laufend mitzählen
- vorausschauen, mit früheren Jahren und den Schweizer Klimaszenarien CH2025
- das Wasser im Boden Tag für Tag nachführen
- eine Kultur von der Saat bis zur Ernte rechnen, mit wachsenden Wurzeln und Trockenstress

Er arbeitet mit offenen Daten von MeteoSchweiz und Kulturwerten der FAO. Geprüft ist er bisher an wenigen Stationen im Mittelland und in Chur.

## Was noch fehlt

Eine Darstellung, die auf dem Feld etwas taugt. Dazu Erfahrungswerte aus der Praxis, weitere Kulturen, die Wetterprognose und die Anbindung eigener Wetterstationen.

Der Kern hat auch bekannte Schwächen: Er übertreibt Ertragsverluste durch Trockenheit etwa ums Doppelte, und Schäden durch Nässe kennt er nicht. Wie wir das geprüft haben, steht in [KERN.md](KERN.md).

## Wer kann mitmachen?

Alle, die gerne mitdenken. Den Code schreibt die KI Claude zusammen mit Peter Müller, Programmieren muss also niemand können. Im Team geht es darum, wie die App aussieht, was sie wann zeigt und was in der Praxis wirklich hilft. Wer gerne programmiert, ist trotzdem willkommen.

## Ausprobieren

Braucht Python 3.11 oder neuer.

```
python hole_daten.py          # Wetterdaten für Buchs/Aarau holen
python zeige_heute.py         # aktueller Stand und Vorschau
python -m unittest            # alle Rechenbeispiele nachprüfen
```

Für eine andere Region das Kürzel der Wetterstation anhängen, zum Beispiel Chur: `python hole_daten.py chu`

## Mehr dazu

- [BAUPLAN.md](BAUPLAN.md): wie die Teile zusammenspielen und was noch offen ist
- [KERN.md](KERN.md): was der Rechenkern kann und wie gut er ist

## Quellen

MeteoSchweiz (Messwerte und Klimaszenarien CH2025), BAFU (Trockenheitsdaten), FAO Irrigation and Drainage Paper 56, swisspatat (Kartoffelerträge).

## Lizenz

[AGPL-3.0](LICENSE): frei nutzen und verändern. Wer es weitergibt oder als Webdienst anbietet, legt auch seinen Code offen.
