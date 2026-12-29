"""Datenquellen: liefern Tageswerte in der gemeinsamen Tagestabelle (siehe BAUPLAN.md)."""
import csv
import datetime as dt
from pathlib import Path

from .verdunstung import et0_fao

DATEN = Path(__file__).resolve().parent.parent / "daten"


def stationsort(kuerzel="bus", ordner=DATEN):
    """Name, Breite und Höhe einer Station aus der Stationsliste von MeteoSchweiz."""
    datei = Path(ordner) / "wetter" / "ogd-smn_meta_stations.csv"
    for z in csv.DictReader(datei.read_bytes().decode("cp1252").splitlines(), delimiter=";"):
        if z["station_abbr"].lower() == kuerzel.lower():
            return {"name": z["station_name"], "breite": float(z["station_coordinates_wgs84_lat"]),
                    "hoehe": float(z["station_height_masl"])}
    raise ValueError(f"Station {kuerzel} nicht gefunden")


def _zahl(text):
    return float(text) if text not in ("", "-", None) else None


def lade_station(kuerzel="bus", ordner=DATEN):
    """Tagesreihe einer MeteoSchweiz-Station: {datum: {t_mittel, t_min, t_max, regen, et0, ...}}."""
    reihe = {}
    for teil in ("historical", "recent"):
        datei = Path(ordner) / "wetter" / f"ogd-smn_{kuerzel}_d_{teil}.csv"
        for z in csv.DictReader(datei.read_bytes().decode("cp1252").splitlines(), delimiter=";"):
            tag = dt.datetime.strptime(z["reference_timestamp"][:10], "%d.%m.%Y").date()
            strahlung, wind = _zahl(z["gre000d0"]), _zahl(z["fkl010d0"])
            reihe[tag] = {
                "t_mittel": _zahl(z["tre200d0"]), "t_min": _zahl(z["tre200dn"]), "t_max": _zahl(z["tre200dx"]),
                "regen": _zahl(z["rre150d0"]), "et0": _zahl(z["erefaod0"]),
                "strahlung": None if strahlung is None else strahlung * 0.0864,  # W/m2 -> MJ/m2
                "feuchte": _zahl(z["ure200d0"]),
                "wind": None if wind is None else wind * 0.748,  # 10 m -> 2 m
                "quelle": kuerzel, "art": "gemessen",
            }
    return reihe


def lade_szenario(stufe="gwl1.5", kuerzel="bus", ordner=DATEN):
    """Klimaszenario CH2025: Liste von Jahren, jedes {(monat, tag): Tageswerte}. Verdunstung wird berechnet."""
    felder = {"tas": "t_mittel", "tasmin": "t_min", "tasmax": "t_max", "pr": "regen",
              "rsds": "strahlung", "hurs": "feuchte", "sfcwind": "wind"}
    ort = stationsort(kuerzel, ordner)
    jahre = {}
    for kurz, feld in felder.items():
        datei = Path(ordner) / "klimaszenarien" / f"ogd-climate-scenarios-ch2025_{kuerzel}_{kurz}_{stufe}.csv"
        faktor = {"rsds": 0.0864, "sfcwind": 0.748}.get(kurz, 1.0)
        spalten = None
        for zeile in datei.read_text(encoding="utf-8-sig").splitlines():
            teile = zeile.split(";")
            if len(teile[0]) != 10 or teile[0][4] != "-" or not teile[0][:4].isdigit():
                spalten = teile  # die letzte Kopfzeile nennt die Modelle
                continue
            jahr, monat, tag = (int(x) for x in teile[0].split("-"))
            for modell, wert in zip(spalten[1:], teile[1:]):
                if wert not in ("", "NA", "NaN"):
                    jahre.setdefault((modell, jahr), {}).setdefault((monat, tag), {})[feld] = float(wert) * faktor
    ergebnis = []
    for schluessel in sorted(jahre):
        tage = jahre[schluessel]
        if len(tage) < 360 or any(len(t) < len(felder) for t in tage.values()):
            continue  # unvollständige Jahre weglassen
        for (monat, tag), t in tage.items():
            t["et0"] = et0_fao(t["t_min"], t["t_max"], t["t_mittel"], t["strahlung"], t["feuchte"], t["wind"],
                               dt.date(2000, monat, tag), ort["breite"], ort["hoehe"])
        ergebnis.append(tage)
    return ergebnis


def eichen(szenario, referenz, reihe, von=1991, bis=2020):
    """Passt Szenariojahre an die Station an: Die Referenz des Modells soll im Monatsmittel der Messung entsprechen.

    Temperatur wird verschoben, Regen und Verdunstung werden skaliert. Die Veränderung durch das Klima bleibt erhalten.
    """
    def mittel(paare, feld):
        summe, zahl = [0.0] * 13, [0] * 13
        for monat, t in paare:
            if t.get(feld) is not None:
                summe[monat] += t[feld]
                zahl[monat] += 1
        return [s / z if z else None for s, z in zip(summe, zahl)]

    gemessen = [(d.month, t) for d, t in reihe.items() if von <= d.year <= bis]
    modell = [(m, t) for jahr in referenz for (m, _), t in jahr.items()]
    plus = [None] + [a - b for a, b in list(zip(mittel(gemessen, "t_mittel"), mittel(modell, "t_mittel")))[1:]]
    mal = {f: [None] + [a / b for a, b in list(zip(mittel(gemessen, f), mittel(modell, f)))[1:]] for f in ("regen", "et0")}
    return [{(m, d): {**t, "t_mittel": t["t_mittel"] + plus[m], "regen": t["regen"] * mal["regen"][m],
                      "et0": t["et0"] * mal["et0"][m]} for (m, d), t in jahr.items()} for jahr in szenario]
