"""Verbindet PDB und Rechenkern: Trockenstress, Bewässerung und Ertragsverlust in verschiedenen Jahren.

python kulturen_vergleichen.py <plants.db> [station]

Welche Kulturen gerechnet werden, steht in kulturen.toml. Regen zählt voll. Ohne Bewässerung gerechnet, ausser in der Spalte Bewässerung.
"""
import datetime as dt
import re
import sqlite3
import statistics as st
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib

from kern.kultur import phasen_strecken, saison
from kern.vorschau import tage
from kern.wasserkonto import wasserkonto_tag
from kern.wetter import eichen, lade_station, lade_szenario, stationsort

JETZT = 2026


def mitte(text, zahl):
    """Aus '0.5 bis 1.0' wird 0.75, aus einer Zahl die Zahl selbst."""
    return zahl if zahl is not None else st.mean(float(x) for x in re.findall(r"\d+(?:\.\d+)?", text))


def lade_kultur(db, k):
    r = {n: (t, z) for n, t, z in db.execute(
        """SELECT trait_name, value_text, value_numeric FROM plant_traits t JOIN plants p ON p.id=t.plant_id
           WHERE p.web_name=? AND t.data_source LIKE 'FAO-56%'""", (k["pflanze"],))}
    if "phasen_tage" not in r:
        raise SystemExit(f"{k['pflanze']}: in der PDB fehlen Phasen oder Werte")
    dauer = (datum(k["ernte"], 2001) - datum(k["start"], 2001)).days + 1
    phasen = phasen_strecken([mitte(p, None) for p in r["phasen_tage"][0].split("/")], dauer)
    werte = {n: mitte(*r[n]) for n in ("kc_anfang", "kc_mitte", "kc_ende", "trockenstress_p")}
    tiefe = mitte(*r["wurzeltiefe"])
    start = tiefe if k.get("mehrjaehrig") else k["wurzel_start"]
    return {**werte, "phasen": phasen, "wurzel_max": tiefe, "wurzel_start": min(start, tiefe),
            "ky": mitte(*r["ertrag_ky"]) if "ertrag_ky" in r else None}


def datum(text, jahr):
    m, t = map(int, text.split("-"))
    return dt.date(jahr, m, t)


def anfangszustand(reihe, start, tiefe, nfk):
    """Wie leer ist der Boden bei der Saat? Bis März bewachsen, danach meist offener Boden (Annahme Kc 0.8 und 0.4)."""
    speicher, f = nfk * tiefe, 0.0
    for d in tage(start - dt.timedelta(365), start - dt.timedelta(1)):
        t = reihe.get(d, {})
        f = wasserkonto_tag(f, t.get("regen") or 0, t.get("et0") or 0, speicher, 0.5, 0.4 if 3 <= d.month <= 5 else 0.8)["fehlbetrag"]
    return f / speicher


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    station = sys.argv[2].lower() if len(sys.argv) > 2 else "bus"
    db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
    plan = tomllib.loads((Path(__file__).parent / "kulturen.toml").read_text(encoding="utf-8"))
    nfk = plan["boden"]["nfk"]
    reihe = lade_station(station)
    referenz = lade_szenario("ref91-20", station)
    modell, frueher = eichen(lade_szenario("gwl3.0", station), referenz, reihe), eichen(referenz, referenz, reihe)
    print(f"Station {stationsort(station)['name']}, {nfk} mm nutzbares Wasser pro m Boden")
    print("Spalten: Median 1991-2020 | 2018 | 2026 | Median in einer 3 Grad wärmeren Welt")
    print("Ernte: Abweichung vom Normaljahr ohne Bewässerung, 2018 | 2026 | 3 Grad. Rohwert der FAO-Formel, siehe KERN.md\n")
    print(f"{'':18}{'Tage mit Trockenstress':^28}{'Bewässerung mm':^28}{'Ernte %':^21}{'kritischste Phase 2026':>24}")
    for k in plan["kultur"]:
        kultur = lade_kultur(db, k)
        dauer = sum(kultur["phasen"])

        def jahr(j, giessen):
            s = datum(k["start"], j)
            w = [(reihe[d].get("regen") or 0, reihe[d].get("et0") or 0) for d in tage(s, s + dt.timedelta(dauer - 1))]
            return saison(w, kultur, nfk, anfangszustand(reihe, s, kultur["wurzel_max"], nfk), giessen)

        def szenario(m, giessen):
            s = datum(k["start"], 2001)
            w = []
            for d in tage(s, s + dt.timedelta(dauer - 1)):
                while (d.month, d.day) not in m:  # einige Modelle rechnen mit 360 Tagen, dann gilt der Vortag
                    d -= dt.timedelta(1)
                t = m[(d.month, d.day)]
                w.append((t["regen"], t["et0"]))
            return saison(w, kultur, nfk, 0.0, giessen)

        ohne = {j: jahr(j, False) for j in range(1991, JETZT + 1)}
        mit = {j: jahr(j, True)["bewaesserung"] for j in range(1991, JETZT + 1)}
        z_ohne = [szenario(m, False) for m in modell]
        z_mit = [szenario(m, True)["bewaesserung"] for m in modell]
        normal = range(1991, 2021)
        zeile = f"{k['name']:18}"
        stress = {j: sum(ohne[j]["stresstage"]) for j in ohne}
        for w in ([st.median(stress[j] for j in normal), stress[2018], stress[2026], st.median(sum(e["stresstage"]) for e in z_ohne)],
                  [st.median(mit[j] for j in normal), mit[2018], mit[2026], st.median(z_mit)]):
            zeile += "".join(f"{x:7.0f}" for x in w)
        if kultur["ky"]:
            basis = 1 - st.median(ohne[j]["ertragsverlust"] for j in normal)
            basis_modell = 1 - st.median(szenario(m, False)["ertragsverlust"] for m in frueher)
            w = [(1 - ohne[2018]["ertragsverlust"]) / basis, (1 - ohne[2026]["ertragsverlust"]) / basis,
                 (1 - st.median(e["ertragsverlust"] for e in z_ohne)) / basis_modell]
            zeile += "".join(f"{100 * (x - 1):+7.0f}" for x in w)
        else:
            zeile += f"{'-':>7}" * 3
        s = ohne[2026]["stresstage"]
        anteile = [a / p if p else 0 for a, p in zip(s, kultur["phasen"])]
        i = max(range(4), key=lambda x: anteile[x])
        print(zeile + f"{('Anfang', 'Wachstum', 'voll', 'Reife')[i] + f' {s[i]}/' + str(kultur['phasen'][i]):>24}")


if __name__ == "__main__":
    main()
