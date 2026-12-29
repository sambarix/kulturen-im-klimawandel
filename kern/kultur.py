"""Eine Kultur von der Saat bis zur Ernte: Phasen, wachsende Wurzeln, Trockenstress, Ertragsverlust."""
from .wasserkonto import wasserkonto_tag

PHASEN = ("Anfang", "Wachstum", "voll entwickelt", "Reife")


def phasen_strecken(phasen, dauer):
    """Verteilt die Tage der vier Phasen im gleichen Verhältnis auf eine andere Gesamtdauer."""
    summe, lauf, grenzen = sum(phasen), 0, [0]
    for p in phasen:
        lauf += p
        grenzen.append(round(lauf * dauer / summe))
    return tuple(b - a for a, b in zip(grenzen, grenzen[1:]))


def phase_am_tag(n, phasen):
    """Phase (0 bis 3) am n-ten Tag der Kultur, gezählt ab 0."""
    for i, p in enumerate(phasen):
        if n < p:
            return i
        n -= p
    return 3


def kc_am_tag(n, phasen, anfang, mitte, ende):
    """Wasserbedarf nach FAO-56: konstant, steigend, konstant, zum Ende hin gerade auf den Endwert."""
    a, w, v, r = phasen
    if n < a:
        return anfang
    if n < a + w:
        return anfang + (mitte - anfang) * (n - a) / w
    if n < a + w + v:
        return mitte
    return mitte + (ende - mitte) * min(1.0, (n - a - w - v) / r)


def wurzel_am_tag(n, phasen, start, tiefe):
    """Wurzeltiefe in m: wächst gleichmässig, bis der Bestand voll entwickelt ist."""
    return start + (tiefe - start) * min(1.0, n / (phasen[0] + phasen[1]))


def saison(wetter, kultur, nfk, fehlbetrag_anteil=0.0, bewaessern=False):
    """Rechnet eine Kultur durch.

    wetter             Liste von (regen, et0), ein Eintrag pro Tag ab Saat oder Pflanzung
    kultur             phasen, kc_anfang, kc_mitte, kc_ende, trockenstress_p, wurzel_start, wurzel_max, ky (oder None)
    nfk                nutzbares Wasser in mm pro m Boden
    fehlbetrag_anteil  wie leer der Boden am Anfang ist, 0 = voll, 1 = leer
    bewaessern         füllt den Wurzelraum auf, sobald Stress droht

    Der Boden unter den Wurzeln wird mitgeführt: Wachsende Wurzeln nehmen den Vorrat mit, den sie dort antreffen.
    """
    ph, tief = kultur["phasen"], kultur["wurzel_max"]
    z = kultur["wurzel_start"]
    oben, unten = nfk * z * fehlbetrag_anteil, nfk * (tief - z) * fehlbetrag_anteil
    bedarf = verbrauch = gabe_total = tiefe_versickerung = 0.0
    stresstage = [0, 0, 0, 0]
    verlauf = []
    for n, (regen, et0) in enumerate(wetter):
        neu = wurzel_am_tag(n, ph, kultur["wurzel_start"], tief)
        if neu > z:
            anteil = (neu - z) / (tief - z)
            oben, unten, z = oben + unten * anteil, unten * (1 - anteil), neu
        kc = kc_am_tag(n, ph, kultur["kc_anfang"], kultur["kc_mitte"], kultur["kc_ende"])
        tag = dict(regen=regen, et0=et0, speicher=nfk * z, p_kultur=kultur["trockenstress_p"], kc=kc)
        t = wasserkonto_tag(oben, **tag)
        gabe = 0.0
        if bewaessern and t["stress"] < 1:
            gabe = max(0.0, oben - regen)
            t = wasserkonto_tag(oben, **tag, bewaesserung=gabe)
        oben = t["fehlbetrag"]
        tiefe_versickerung += max(0.0, t["versickerung"] - unten)
        unten = max(0.0, unten - t["versickerung"])
        bedarf += kc * et0
        verbrauch += t["verbrauch"]
        gabe_total += gabe
        stresstage[phase_am_tag(n, ph)] += t["stress"] < 1
        verlauf.append({"tag": n, "phase": PHASEN[phase_am_tag(n, ph)], "stress": t["stress"], "fehlbetrag": oben, "speicher": nfk * z})
    mangel = 1 - verbrauch / bedarf if bedarf else 0.0
    return {"bedarf": bedarf, "verbrauch": verbrauch, "mangel": mangel, "bewaesserung": gabe_total,
            "stresstage": stresstage, "ertragsverlust": ertragsverlust(mangel, kultur.get("ky")),
            "fehlbetrag_ende": oben + unten, "versickerung": tiefe_versickerung, "verlauf": verlauf}


def ertragsverlust(mangel, ky):
    """FAO-33: Ertragsverlust = Ky x Wassermangel, beides als Anteil. None, wenn es für die Kultur kein Ky gibt."""
    return None if ky is None else min(1.0, max(0.0, ky * mangel))
