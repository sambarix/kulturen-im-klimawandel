"""Das Wasserkonto des Bodens. Geführt wird der Fehlbetrag in mm: 0 heisst, der Speicher ist voll."""


def wasserkonto_tag(fehlbetrag, regen, et0, speicher, p_kultur=0.5, kc=1.0, bedeckung=1.0, bewaesserung=0.0):
    """Bucht einen Tag. Reihenfolge: Regen und Bewässerung, Versickerung, Stress, Verbrauch.

    speicher   nutzbares Wasser im Wurzelraum in mm (TAW)
    p_kultur   Anteil des Speichers, den die Kultur ohne Stress nutzen kann (FAO-56)
    Rückgabe:  dict mit fehlbetrag (abends), versickerung, stress (1 = keiner), verbrauch
    """
    rest = fehlbetrag - regen - bewaesserung
    versickerung = max(0.0, -rest)
    rest = max(0.0, rest)
    bedarf = kc * bedeckung * et0
    p = min(0.8, max(0.1, p_kultur + 0.04 * (5 - bedarf)))
    stress = min(1.0, max(0.0, (speicher - rest) / ((1 - p) * speicher)))
    verbrauch = min(stress * bedarf, speicher - rest)
    return {"fehlbetrag": rest + verbrauch, "versickerung": versickerung, "stress": stress, "verbrauch": verbrauch}
