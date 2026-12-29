"""Tageswerte und Vorschau für eine Wetterstation, ohne Angabe Buchs/Aarau.

python zeige_heute.py              letzter Tag mit Messwerten
python zeige_heute.py 2026-05-01   Stand an diesem Tag, spätere Messungen bleiben unberücksichtigt
python zeige_heute.py 2026-05-01 chu   dasselbe für Chur, vorher einmal: python hole_daten.py chu
"""
import datetime as dt
import statistics
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from kern import vorschau as v
from kern.wetter import eichen, lade_station, lade_szenario, stationsort

ZIELE = Path(__file__).resolve().parent / "ziele.toml"


def bericht(reihe, heute, szenario, ziele, name):
    jahr = heute.year
    jahre = v.standardjahre(reihe, jahr, szenario)
    aus = [f"Stand {heute:%d.%m.%Y}, Station {name}", ""]

    aus.append("Temperatursumme")
    for z in ziele:
        monat, tag = map(int, z["start"].split("-"))
        start = dt.date(jahr, monat, tag)
        if heute < start:
            aus.append(f"  {z['name']}: beginnt am {start:%d.%m.}")
            continue
        summe, fehlt = v.temperatursumme(reihe, z["basis"], start, heute)
        text = f"  {z['name']}: {summe:.0f} von {z['ziel']} Gradtagen"
        if summe >= z["ziel"]:
            am = next(d for d in v.tage(start, heute) if v.temperatursumme(reihe, z["basis"], start, d)[0] >= z["ziel"])
            text = f"  {z['name']}: am {am:%d.%m.} erreicht, heute {summe:.0f} Gradtage. {z['hinweis']}"
        else:
            p = v.vorschau_zieldatum(summe, z["ziel"], z["basis"], heute, jahre)
            tage = [v.quantil(p, q) for q in (.1, .5, .9)]
            daten = ["nicht mehr dieses Jahr" if n is None else f"{heute + dt.timedelta(n):%d.%m.}" for n in tage]
            text += f", erreicht etwa am {daten[1]} (Spanne {daten[0]} bis {daten[2]})"
        aus.append(text + (f"  [{fehlt} Tage ohne Messung]" if fehlt else ""))

    start = dt.date(jahr, 3, 1) if heute >= dt.date(jahr, 3, 1) else dt.date(jahr - 1, 10, 1)
    bilanz, fehlt = v.wasserbilanz(reihe, start, heute)
    normal = sorted(v.wasserbilanz(reihe, start.replace(year=start.year - k), v_datum(heute, k))[0]
                    for k in range(jahr - 2020, jahr - 1990) if start.year - k >= 1991)
    aus += ["", f"Wasserbilanz (Regen minus Verdunstung) seit {start:%d.%m.}",
            f"  heute {bilanz:+.0f} mm, üblich {statistics.median(normal):+.0f} mm, trockenstes Jahr bis 2020 {normal[0]:+.0f} mm"
            + (f"  [{fehlt} Tage ohne Messung]" if fehlt else "")]
    ende = dt.date(jahr, 8, 31)
    if start.year == jahr and heute < ende:
        p = v.vorschau_wasserbilanz(bilanz, heute, ende, jahre)
        a, b, c = (v.quantil(p, q) for q in (.1, .5, .9))
        aus.append(f"  bis {ende:%d.%m.} voraussichtlich {b:+.0f} mm (Spanne {a:+.0f} bis {c:+.0f} mm)")
        schlecht = sum(g for g, w in p if w <= -200) / sum(g for g, _ in p)
        aus.append(f"  Wahrscheinlichkeit für ein Defizit von 200 mm oder mehr: {schlecht:.0%}")
    return "\n".join(aus)


def v_datum(tag, k):
    """Derselbe Kalendertag k Jahre früher, der 29. Februar wird zum 28."""
    try:
        return tag.replace(year=tag.year - k)
    except ValueError:
        return tag.replace(year=tag.year - k, day=28)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    angaben = sys.argv[1:]
    kuerzel = next((a.lower() for a in angaben if not a[0].isdigit()), "bus")
    datum = next((a for a in angaben if a[0].isdigit()), None)
    reihe = lade_station(kuerzel)
    heute = dt.date.fromisoformat(datum) if datum else max(reihe)
    if heute not in reihe:
        sys.exit(f"Für den {heute:%d.%m.%Y} gibt es keine Messung. Letzter Tag: {max(reihe):%d.%m.%Y}")
    szenario = eichen(lade_szenario("gwl1.5", kuerzel), lade_szenario("ref91-20", kuerzel), reihe)
    ziele = tomllib.loads(ZIELE.read_text(encoding="utf-8"))["temperaturziel"]
    print(bericht(reihe, heute, szenario, ziele, stationsort(kuerzel)["name"]))


if __name__ == "__main__":
    main()
