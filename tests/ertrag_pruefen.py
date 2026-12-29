"""Prüft den gerechneten Ertragsverlust der Kartoffel an den echten Schweizer Erträgen.

python tests/ertrag_pruefen.py <plants.db> [stationen ...]
"""
import datetime as dt
import sqlite3
import statistics as st
import sys
from pathlib import Path

BASIS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASIS))
from kern.kultur import saison  # noqa: E402
from kern.vorschau import tage  # noqa: E402
from kern.wetter import lade_station  # noqa: E402
from kulturen_vergleichen import anfangszustand, datum, lade_kultur, tomllib  # noqa: E402


def korrelation(a, b):
    ma, mb = st.mean(a), st.mean(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** 0.5


sys.stdout.reconfigure(encoding="utf-8")
stationen = sys.argv[2:] or ["bus"]
db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
plan = tomllib.loads((BASIS / "kulturen.toml").read_text(encoding="utf-8"))
k = next(x for x in plan["kultur"] if x["name"] == "Kartoffel")
kultur, nfk = lade_kultur(db, k), plan["boden"]["nfk"]
zeilen = (BASIS / "daten/ertrag/kartoffel_schweiz.csv").read_text(encoding="utf-8").splitlines()[2:]
echt = {int(j): float(e) for j, e in (z.split(";") for z in zeilen)}
reihen = {s: lade_station(s) for s in stationen}
modell, regen = {}, {}
for j in echt:
    v, r = [], []
    for s in stationen:
        reihe = reihen[s]
        start = datum(k["start"], j)
        w = [(reihe[d].get("regen") or 0, reihe[d].get("et0") or 0) for d in tage(start, start + dt.timedelta(sum(kultur["phasen"]) - 1))]
        v.append(saison(w, kultur, nfk, anfangszustand(reihe, start, kultur["wurzel_max"], nfk))["ertragsverlust"])
        r.append(sum(x for x, _ in w))
    modell[j], regen[j] = 1 - st.mean(v), st.mean(r)
me, mm = st.mean(echt.values()), st.mean(modell.values())
print(f"Stationen: {', '.join(stationen)}. Abweichung vom Mittel aller Jahre in %")
print("Jahr   echt  Modell  Regen mm")
for j in echt:
    print(f"{j}  {100 * (echt[j] / me - 1):+5.0f}  {100 * (modell[j] / mm - 1):+6.0f}  {regen[j]:7.0f}")
mitte = st.median(regen.values())
for name, jahre in (("alle Jahre", list(echt)), ("trockene Hälfte", [j for j in echt if regen[j] <= mitte]), ("nasse Hälfte", [j for j in echt if regen[j] > mitte])):
    print(f"Zusammenhang {name}: {korrelation([echt[j] for j in jahre], [modell[j] for j in jahre]):+.2f}")
