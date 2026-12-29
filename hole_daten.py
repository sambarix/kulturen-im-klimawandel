"""Holt offene Daten fuer 'Kulturen im Klimawandel'.
python hole_daten.py        -> Buchs/Aarau: Wetter und Trockenheit aktuell, fehlende Dateien ergaenzen
python hole_daten.py chu    -> dasselbe fuer eine andere Station, hier Chur (Kuerzel: daten/wetter/ogd-smn_meta_stations.csv)
Quellen: MeteoSchweiz, BAFU (Open Data, Quellenangabe noetig)
"""
import json, sys, urllib.request, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

STATION = sys.argv[1].lower() if len(sys.argv) > 1 else "bus"  # Buchs / Aarau
STAC = "https://data.geo.admin.ch/api/stac/v1/collections/"
ZIEL = Path(__file__).resolve().parent / "daten"
IMMER_NEU = ("_recent", "_current")

def stac(pfad):
    with urllib.request.urlopen(STAC + pfad, timeout=30) as r:
        return json.load(r)

def links(obj):
    return [a["href"] for a in obj.get("assets", {}).values()]

def hole(auftrag):
    url, ordner = auftrag
    datei = ZIEL / ordner / url.rsplit("/", 1)[1]
    datei.parent.mkdir(parents=True, exist_ok=True)
    if datei.exists() and not any(k in datei.name for k in IMMER_NEU):
        return f"vorhanden {datei.name}"
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            inhalt = r.read()
        tmp = datei.with_name(datei.name + ".teil")
        tmp.write_bytes(inhalt)
        tmp.replace(datei)
        if datei.suffix == ".zip":
            with zipfile.ZipFile(datei) as z:
                z.extractall(datei.parent / datei.name.split(".")[0])
        return f"ok {len(inhalt)/1e6:.2f} MB {datei.name}"
    except Exception as e:
        return f"FEHLER {datei.name}: {e}"

def main():
    smn, szen, tr = "ch.meteoschweiz.ogd-smn", "ch.meteoschweiz.ogd-climate-scenarios-ch2025", "ch.bafu.trockenheitsdaten-numerisch"
    a = [(u, "wetter") for u in links(stac(f"{smn}/items/{STATION}")) if "_d_" in u]
    a += [(u, "wetter") for u in links(stac(smn))]
    a += [(u, "klimaszenarien") for u in links(stac(f"{szen}/items/{STATION}")) if u.endswith(".csv")]
    a += [(u, "klimaszenarien") for u in links(stac(szen))]
    for item in stac(f"{tr}/items?limit=20")["features"]:
        a += [(u, "trockenheit") for u in links(item)]
    with ThreadPoolExecutor(4) as pool:
        erg = list(pool.map(hole, a))
    print("\n".join(erg))
    fehler = sum(e.startswith("FEHLER") for e in erg)
    print(f"FERTIG: {len(erg)} Dateien, {fehler} Fehler")
    sys.exit(bool(fehler))

if __name__ == "__main__":
    main()