"""Laufende Summen und Vorschau: Temperatursumme, Wasserbilanz, Zieldatum."""
import datetime as dt

EIN_TAG = dt.timedelta(days=1)
MIN_JAHRE_TREND = 10  # mit weniger Vergleichsjahren wird kein Trend geschätzt


# ---------- laufende Summen ----------

def gradtage(t_mittel, basis):
    return max(0.0, t_mittel - basis)


def tage(start, ende):
    while start <= ende:
        yield start
        start += EIN_TAG


def temperatursumme(reihe, basis, start, ende):
    """Gradtage von start bis und mit ende. Rückgabe: (summe, anzahl fehlender Tage)."""
    werte = [reihe.get(d, {}).get("t_mittel") for d in tage(start, ende)]
    return sum(gradtage(w, basis) for w in werte if w is not None), sum(w is None for w in werte)


def wasserbilanz(reihe, start, ende):
    """Regen minus ET0 in mm von start bis und mit ende. Rückgabe: (summe, anzahl fehlender Tage)."""
    paare = [(reihe.get(d, {}).get("regen"), reihe.get(d, {}).get("et0")) for d in tage(start, ende)]
    gut = [(r, e) for r, e in paare if r is not None and e is not None]
    return sum(r - e for r, e in gut), len(paare) - len(gut)


# ---------- Vergleichsjahre ----------

def _steigung(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def _mittel(jahr, feld, monat):
    """Mittel über den Monat und seine beiden Nachbarn, damit der Trend nicht zappelt."""
    monate = {(monat - 2) % 12 + 1, monat, monat % 12 + 1}
    w = [t[feld] for (m, _), t in jahr.items() if m in monate and t[feld] is not None]
    return sum(w) / len(w)


def vergleichsjahre(reihe, zieljahr, ab=1991, trend=True, halbwert=None):
    """Frühere Jahre als mögliche Fortsetzungen: Liste von (gewicht, {(monat, tag): Tageswerte}).

    trend=True    hebt frühere Jahre auf das Klima des Zieljahrs (Temperatur und Verdunstung, Regen bleibt).
    halbwert=10   ein zehn Jahre älteres Jahr zählt halb so viel. None: alle zählen gleich.
    Es werden nur Jahre vor dem Zieljahr verwendet.
    """
    jahre = {}
    for d, t in reihe.items():
        if ab <= d.year < zieljahr:
            jahre.setdefault(d.year, {})[(d.month, d.day)] = t
    jahre = {j: t for j, t in jahre.items() if len(t) >= 365}
    if not jahre:
        raise ValueError("keine vollständigen Vergleichsjahre")
    liste = sorted(jahre)
    schub, faktor = {}, {}
    if trend and len(liste) >= MIN_JAHRE_TREND:
        for m in range(1, 13):
            schub[m] = _steigung(liste, [_mittel(jahre[j], "t_mittel", m) for j in liste])
            et = [_mittel(jahre[j], "et0", m) for j in liste]
            faktor[m] = _steigung(liste, et) / (sum(et) / len(et))
    ergebnis = []
    for j in liste:
        alter = zieljahr - j
        neu = {}
        for (m, d), t in jahre[j].items():
            n = dict(t)
            if schub and t["t_mittel"] is not None:
                n["t_mittel"] = t["t_mittel"] + schub[m] * alter
            if faktor and t["et0"] is not None:
                n["et0"] = max(0.0, t["et0"] * (1 + faktor[m] * alter))
            neu[(m, d)] = n
        ergebnis.append((0.5 ** ((alter - 1) / halbwert) if halbwert else 1.0, neu))
    return ergebnis


def mischen(gemessen, szenario, anteil_szenario):
    """Fügt Szenariojahre hinzu, die zusammen den gewünschten Anteil am Gesamtgewicht haben."""
    if not 0 < anteil_szenario < 1:
        raise ValueError("Anteil muss zwischen 0 und 1 liegen")
    summe = sum(g for g, _ in gemessen)
    je = summe * anteil_szenario / (1 - anteil_szenario) / len(szenario)
    return list(gemessen) + [(je, jahr) for jahr in szenario]


def standardjahre(reihe, zieljahr, szenario=None):
    """Unser Standard: Trend, Halbwert 15 Jahre, dazu ein Drittel Klimaszenario (siehe KERN.md)."""
    jahre = vergleichsjahre(reihe, zieljahr, trend=True, halbwert=15)
    return mischen(jahre, szenario, 1 / 3) if szenario else jahre


# ---------- Vorschau ----------

def _wert(jahr, datum, feld):
    # Fehlt der 29. Februar oder ein 31. (Modelle mit 360 Tagen), gilt der Vortag.
    t = jahr.get((datum.month, datum.day)) or jahr.get((datum.month, datum.day - 1), {})
    return t.get(feld)


def vorschau_zieldatum(stand, ziel, basis, heute, jahre):
    """Tage ab heute, bis das Temperaturziel erreicht ist: Liste von (gewicht, tage).

    stand ist die Temperatursumme bis und mit heute. Wird das Ziel bis Jahresende nicht erreicht, steht None.
    """
    ergebnis = []
    for gewicht, jahr in jahre:
        s, d, n = stand, heute, 0
        while s < ziel and (d.month, d.day) != (12, 31):
            d += EIN_TAG
            n += 1
            t = _wert(jahr, d, "t_mittel")
            s += gradtage(t, basis) if t is not None else 0.0
        ergebnis.append((gewicht, n if s >= ziel else None))
    return ergebnis


def vorschau_wasserbilanz(stand, heute, ende, jahre):
    """Wasserbilanz am Enddatum: Liste von (gewicht, mm)."""
    ergebnis = []
    for gewicht, jahr in jahre:
        s = stand
        for d in tage(heute + EIN_TAG, ende):
            r, e = _wert(jahr, d, "regen"), _wert(jahr, d, "et0")
            if r is not None and e is not None:
                s += r - e
        ergebnis.append((gewicht, s))
    return ergebnis


def quantil(verteilung, q):
    """Gewichtetes Quantil. None zählt als 'nie' und steht am oberen Ende."""
    sortiert = sorted(verteilung, key=lambda x: (x[1] is None, x[1] if x[1] is not None else 0))
    grenze, lauf = q * sum(g for g, _ in sortiert), 0.0
    for g, w in sortiert:
        lauf += g
        if lauf >= grenze - 1e-12:
            return w
    return sortiert[-1][1]
