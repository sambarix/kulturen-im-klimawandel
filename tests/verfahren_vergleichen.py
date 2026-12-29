"""Wettbewerb der Vorhersageverfahren an vergangenen Jahren.

Jedes Jahr wird nur mit den Messungen der Jahre davor vorhergesagt, so wie es damals möglich gewesen wäre.
Ausnahme: Das Klimaszenario ist mit 1991-2020 geeicht und weiss deshalb etwas mehr.
Aufruf im Projektordner: python -m tests.verfahren_vergleichen
"""
import datetime as dt
import statistics as st
import sys

from kern import vorschau as v
from kern.verdunstung import et0_fao
from kern.wetter import eichen, lade_station, lade_szenario, stationsort


def crps(verteilung, wahr):
    """Güte der ganzen Verteilung, kleiner ist besser. Einheit wie der Wert."""
    s = sorted((w, g) for g, w in verteilung)
    total = sum(g for _, g in s)
    a = sum(g * abs(w - wahr) for w, g in s) / total
    lauf = paar = kum = 0.0
    for w, g in s:
        paar += g * (w * lauf - kum)
        lauf += g
        kum += g * w
    return a - paar / total ** 2


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    r = lade_station()
    ort = stationsort()
    paare = [(et0_fao(t["t_min"], t["t_max"], t["t_mittel"], t["strahlung"], t["feuchte"], t["wind"], d, ort["breite"], ort["hoehe"]), t["et0"])
             for d, t in r.items() if d.year >= 1991 and None not in (t["wind"], t["et0"], t["feuchte"])]
    print(f"ET0 eigene Rechnung / MeteoSchweiz: {st.mean(a for a, _ in paare):.2f} / {st.mean(b for _, b in paare):.2f}, "
          f"mittlere Abweichung {st.mean(abs(a - b) for a, b in paare):.2f} mm pro Tag")
    szen = {s: lade_szenario(s) for s in ("ref91-20", "gwl1.5", "gwl2.0", "gwl3.0")}
    ref = szen["ref91-20"]
    szen = {s: eichen(j, ref, r) for s, j in szen.items()}
    sz = szen["gwl1.5"]

    def zeile(jahre):
        def w(f):
            return st.mean(t[f] for j in jahre for (m, _), t in j.items() if 4 <= m <= 9 and t[f] is not None)
        return f"T {w('t_mittel'):.2f}  Regen {183 * w('regen'):.0f}  ET0 {183 * w('et0'):.0f}  Jahre {len(jahre)}"

    def nach(a, b):
        return [{(d.month, d.day): t for d, t in r.items() if d.year == j} for j in range(a, b + 1)]
    print("April bis September, Mittel:")
    for a, b in ((1991, 2020), (2007, 2016), (2017, 2026)):
        print(f"  gemessen {a}-{b}: {zeile(nach(a, b))}")
    for n, j in szen.items():
        print(f"  Szenario {n:9}: {zeile(j)}")

    def verfahren(y):
        trend = v.vergleichsjahre(r, y)
        return {
            "alle gleich": v.vergleichsjahre(r, y, trend=False),
            "Halbwert 15": v.vergleichsjahre(r, y, trend=False, halbwert=15),
            "Halbwert 8": v.vergleichsjahre(r, y, trend=False, halbwert=8),
            "Trend": trend,
            "Trend + Halbwert 15": v.vergleichsjahre(r, y, halbwert=15),
            "Szenario 1.5": [(1.0, t) for t in sz],
            "Trend + 1/3 Szenario": v.mischen(trend, sz, 1 / 3),
            "Halbwert 15 + 1/3 Sz.": v.mischen(v.vergleichsjahre(r, y, trend=False, halbwert=15), sz, 1 / 3),
            "Trend + HW 15 + 1/3 Sz.": v.mischen(v.vergleichsjahre(r, y, halbwert=15), sz, 1 / 3),
        }
    temp, wasser = {}, {}
    for y in range(2007, 2027):
        vs = verfahren(y)
        for ziel in (300, 600):
            s = 0.0
            for d in v.tage(dt.date(y, 1, 1), dt.date(y, 12, 27)):
                s += v.gradtage(r[d]["t_mittel"], 10)
                if s >= ziel:
                    break
            for vor in (20, 30, 45):
                heute = d - dt.timedelta(vor)
                stand, _ = v.temperatursumme(r, 10, dt.date(y, 1, 1), heute)
                for n, j in vs.items():
                    temp.setdefault(n, []).append((v.vorschau_zieldatum(stand, ziel, 10, heute, j), vor))
        for m in (4, 5, 6):
            heute, ende = dt.date(y, m, 1), dt.date(y, 8, 31)
            stand, _ = v.wasserbilanz(r, dt.date(y, 3, 1), heute)
            wahr, _ = v.wasserbilanz(r, dt.date(y, 3, 1), ende)
            for n, j in vs.items():
                wasser.setdefault(n, []).append((v.vorschau_wasserbilanz(stand, heute, ende, j), wahr))
    for titel, tab in (("Temperaturziel, Tage (2007-2026)", temp), ("Wasserbilanz am 31. August, mm (2007-2026)", wasser)):
        print(f"\n{titel}\n  {'Verfahren':24}{'Güte':>7}{'Fehler':>8}{'Schieflage':>12}{'in 80%-Spanne':>15}")
        for n, faelle in tab.items():
            faelle = [([(g, 250 if w is None else w) for g, w in p], x) for p, x in faelle]
            med = [v.quantil(p, .5) - x for p, x in faelle]
            tr = st.mean(v.quantil(p, .1) <= x <= v.quantil(p, .9) for p, x in faelle)
            print(f"  {n:24}{st.mean(crps(p, x) for p, x in faelle):7.2f}{st.mean(map(abs, med)):8.1f}{st.mean(med):+12.1f}{tr:15.0%}")


if __name__ == "__main__":
    main()
