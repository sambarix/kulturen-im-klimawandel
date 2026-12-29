"""Traegt Wasserwerte aus FAO-56 (Tabellen 12 und 22) als Vorschlaege in eine Kopie der PDB ein.

python fao_in_pdb.py <plants.db>            zeigt nur, was geschehen wuerde
python fao_in_pdb.py <plants.db> --schreiben

Es werden nur Eintraege in plant_traits ersetzt, deren Quelle mit "FAO-56" beginnt. Alles bleibt "vorschlag",
bis jemand es prueft. Vorher eine Sicherung der Datenbank machen.
"""
import csv
import html
import re
import sqlite3
import sys
from pathlib import Path

ORDNER = Path(__file__).resolve().parent / "daten" / "fao56"


def tabelle(datei, nr):
    text = (ORDNER / datei).read_bytes().decode("latin-1")
    block = re.findall(r"<table.*?</table>", text, re.S | re.I)[nr]
    block = re.sub(r"<sup>.*?</sup>", "", block, flags=re.S | re.I)
    for zeile in re.findall(r"<tr[^>]*>(.*?)</tr>", block, re.S | re.I):
        zellen = re.findall(r"<t[dh][^>]*>(.*?)(?=</t[dh]>|<t[dh]|$)", zeile, re.S | re.I)
        yield [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", z))).strip() for z in zellen]


def ohne_fussnote(text):
    """0.6518 ist 0.65 mit angeklebter Fussnote 18: FAO nennt hoechstens zwei Nachkommastellen."""
    return re.sub(r"(\d\.\d{2})\d+", r"\1", text)


def lese(datei, nr):
    """{Kultur oder 'Kultur | Variante': Zellen ab Spalte 2}; bei Tabelle 12 wird Kc am Anfang aus der Gruppe ergaenzt."""
    werte, gruppe, kultur = {}, "", ""
    for z in tabelle(datei, nr):
        z += [""] * (5 - len(z))
        if re.match(r"[a-p]\. ", z[0]):
            gruppe = z[1]
        elif z[0] == "" and z[1].startswith("- "):
            werte[f"{kultur} | {z[1][2:]}"] = [z[2] or gruppe, *z[3:], "" if z[2] else "Gruppenwert"]
        elif z[0]:
            kultur = z[0]
            werte[kultur] = [z[1] or gruppe, *z[2:], "" if z[1] else "Gruppenwert"]
    return werte


KC, WURZEL = lese("x0490e0b.htm", 1), lese("x0490e0e.htm", 0)

# (Gattung, Art), FAO-Kultur, FAO-Kultur in Tabelle 22 (None: gleich), Klartext. Gilt fuer die Art, Sorten erben.
G = "Apples, Cherries, Pears"
S = "Apricots, Peaches, Stone Fruit"
GRAS, OFFEN = " | active ground cover, killing frost", " | no ground cover, killing frost"
ARTEN = [
    ("Lactuca", "sativa", "Lettuce", None, "Salat"),
    ("Spinacia", "oleracea", "Spinach", None, "Spinat"),
    ("Brassica", "oleracea convar. capitata", "Cabbage", None, "Kopfkohl"),
    ("Brassica", "oleracea var. gemmifera", "Brussel Sprouts", None, "Rosenkohl"),
    ("Brassica", "oleracea var. italica", "Broccoli", None, "Brokkoli"),
    ("Brassica", "oleracea var. botrytis", "Cauliflower", None, "Blumenkohl"),
    ("Apium", "graveolens var. dulce", "Celery", None, "Stangensellerie"),
    ("Allium", "sativum", "Garlic", None, "Knoblauch"),
    ("Allium", "ascalonicum", "Onions | dry", None, "Zwiebeln, trocken"),
    ("Solanum", "lycopersicum", "Tomato", None, "Tomate"),
    ("Solanum", "melongena", "Egg Plant", None, "Aubergine"),
    ("Solanum", "tuberosum", "Potato", None, "Kartoffel"),
    ("Cucumis", "sativus", "Cucumber | Fresh Market", None, "Gurke, Frischmarkt"),
    ("Cucumis", "melo", "Sweet Melons", None, "Melone"),
    ("Citrullus", "lanatus", "Watermelon", None, "Wassermelone"),
    ("Cucurbita", "maxima", "Pumpkin, Winter Squash", None, "Kürbis"),
    ("Cucurbita", "moschata", "Pumpkin, Winter Squash", None, "Kürbis"),
    ("Glycine", "max", "Soybeans", None, "Sojabohne"),
    ("Vicia", "faba", "Fababean (broad bean) | Dry/Seed", None, "Ackerbohne, trocken"),
    ("Vicia", "faba var. major", "Fababean (broad bean) | Fresh", None, "Dicke Bohne, frisch"),
    ("Lens", "culinaris", "Lentil", None, "Linse"),
    ("Cicer", "arietinum", "Chick pea", None, "Kichererbse"),
    ("Arachis", "hypogaea", "Groundnut (Peanut)", None, "Erdnuss"),
    ("Linum", "usitatissimum", "Flax", None, "Lein"),
    ("Avena", "sativa", "Oats", None, "Hafer"),
    ("Hordeum", "vulgare", "Barley", None, "Gerste"),
    ("Lolium", "multiflorum", "Rye Grass hay | averaged cutting effects", "Rye Grass hay", "Raigras, Mittel über die Schnitte"),
    ("Trifolium", "alexandrinum", "Clover hay, Berseem | averaged cutting effects", "Clover hay, Berseem", "Alexandrinerklee, Mittel über die Schnitte"),
    ("Medicago", "sativa", "Alfalfa Hay | averaged cutting effects", "Alfalfa | for hay", "Luzerne, Mittel über die Schnitte"),
    ("Fragaria", "x ananassa", "Strawberries", None, "Erdbeere"),
    ("Asparagus", "officinalis", "Asparagus", None, "Spargel"),
    ("Ribes", "rubrum", "Berries (bushes)", None, "Beerensträucher"),
    ("Ribes", "nigrum", "Berries (bushes)", None, "Beerensträucher"),
    ("Ribes", "uva-crispa", "Berries (bushes)", None, "Beerensträucher"),
    ("Rubus", "idaeus", "Berries (bushes)", None, "Beerensträucher"),
    ("Rubus", "fruticosus", "Berries (bushes)", None, "Beerensträucher"),
    ("Malus", "domestica", G + GRAS, G, "Kernobst mit Grasunterwuchs"),
    ("Pyrus", "communis", G + GRAS, G, "Kernobst mit Grasunterwuchs"),
    ("Prunus", "avium", G + GRAS, G, "Kirsche mit Grasunterwuchs"),
    ("Prunus", "cerasus", G + GRAS, G, "Kirsche mit Grasunterwuchs"),
    ("Prunus", "domestica", S + GRAS, S, "Steinobst mit Grasunterwuchs"),
    ("Prunus", "armeniaca", S + GRAS, S, "Steinobst mit Grasunterwuchs"),
    ("Prunus", "persica", S + GRAS, S, "Steinobst mit Grasunterwuchs"),
    ("Prunus", "dulcis", "Almonds, no ground cover", "Almonds", "Mandel, offener Boden"),
    ("Juglans", "regia", "Walnut Orchard", None, "Walnuss"),
    ("Actinidia", "deliciosa", "Kiwi", None, "Kiwi"),
]

# Gemischte Arten: Zuordnung nur ueber den deutschen Namen der einzelnen Sorte (Muster) und die Kategorie, kein Erben.
# Der Eintrag der Art selbst bleibt leer, sonst wuerde zum Beispiel Mangold die Werte der Rande uebernehmen.
NAMEN = [
    ("Beta", "vulgaris%", r"^Rande|^Rote (Bete|Rande)|Rande ", "Gemüse", "Beets, table", None, "Rande"),
    ("Cucurbita", "pepo", r"Zucchetti|Zucchini|P[âa]tisson", "Gemüse", "Squash, Zucchini", None, "Zucchetti"),
    ("Cucurbita", "pepo", r"kürbis", "Gemüse", "Pumpkin, Winter Squash", None, "Kürbis"),
    ("Cucurbita", "maxima", r"Zucchetti", "Gemüse", "Squash, Zucchini", None, "Zucchetti"),
    ("Zea", "mays", r"Zuckermais", "", "Maize, Sweet (sweet corn)", None, "Zuckermais"),
    ("Zea", "mays", r"^(?!Zuckermais).*mais", "", "Maize, Field (grain) (field corn)", None, "Körnermais"),
    ("Phaseolus", "vulgaris", r"bohne|bohnen", "Gemüse", "Beans, green", None, "Bohne, grün"),
    ("Pisum", "sativum", r"erbse|kefe", "Gemüse", "Peas | Fresh", None, "Erbse, frisch"),
    ("Pisum", "sativum", r"erbse", "Ackerpflanzen", "Peas | Dry/Seed", None, "Erbse, trocken"),
    ("Brassica", "napus", r"raps", "", "Rapeseed, Canola", None, "Raps"),
    ("Brassica", "napus", r"kohlrabi|kohlrübe|steckrübe", "", "Turnip (and Rutabaga)", None, "Kohlrübe"),
    ("Brassica", "rapa%", r"rübe|räbe", "Gemüse", "Turnip (and Rutabaga)", None, "Herbstrübe"),
    ("Raphanus", "sativus", r"radies", "Gemüse", "Radish", "Radishes", "Radieschen"),
    ("Allium", "cepa", r"^(?!.*(Lauch|Frühlings|Bund)).*zwiebel", "Gemüse", "Onions | dry", None, "Zwiebel, trocken"),
    ("Allium", "fistulosum", r"zwiebel", "Gemüse", "Onions | green", None, "Zwiebel, grün"),
    ("Daucus", "carota", r"karotte|rüebli|möhre", "Gemüse", "Carrots", None, "Karotte"),
    ("Capsicum", "annuum", r"paprika|peperoni", "Gemüse", "Sweet Peppers (bell)", None, "Peperoni"),
    ("Pastinaca", "sativa", r"pastinake", "Gemüse", "Parsnip", None, "Pastinake"),
    ("Ipomoea", "batatas", r"süsskartoffel", "Gemüse", "Sweet Potato", None, "Süsskartoffel"),
    ("Panicum", "miliaceum", r"hirse", "", "Millet", None, "Hirse"),
    ("Triticum", "aestivum", r"sommerweizen", "", "Spring Wheat", None, "Sommerweizen"),
    ("Cynara", "%", r"artischocke", "", "Artichokes", None, "Artischocke"),
]


# Phasendauer aus Tabelle 11 (Anfang, Wachstum, voll, Reife, Monat, Region) und Ertragsfaktor Ky aus Tabelle 24
PHASEN = {
    "Salat": (20, 30, 15, 10, "April", "Mediterranean"),
    "Spinat": ("20", "20", "15/25", "5", "Apr; Sep/Oct", "Mediterranean"),
    "Kartoffel": (30, 35, 50, 30, "April", "Europe"),
    "Tomate": (30, 40, 45, 30, "April/May", "Mediterranean"),
    "Körnermais": (30, 40, 50, 30, "April", "Spain (spr, sum.); Calif."),
    "Zuckermais": (20, 25, 25, 10, "May/June", "Mediterranean"),
    "Sojabohne": ("20", "30/35", "60", "25", "May", "Central USA"),
    "Erbse, frisch": (15, 25, 35, 15, "May", "Europe"),
    "Bohne, grün": (20, 30, 30, 10, "Feb/Mar", "Calif., Mediterranean"),
    "Linse": (20, 30, 60, 40, "April", "Europe"),
    "Lein": (25, 35, 50, 40, "April", "Europe"),
    "Zwiebel, trocken": (15, 25, 70, 40, "April", "Mediterranean"),
    "Rande": (15, 25, 20, 10, "Apr/May", "Mediterranean"),
    "Radieschen": (5, 10, 15, 5, "Mar/Apr", "Medit.; Europe"),
    "Kürbis": (25, 35, 35, 25, "June", "Europe"),
    "Zucchetti": (20, 30, 25, 15, "May/June", "Medit.; Europe"),
    "Melone": (25, 35, 40, 20, "May", "Mediterranean"),
    "Süsskartoffel": (20, 30, 60, 40, "April", "Mediterranean"),
    "Kernobst mit Grasunterwuchs": (20, 70, 90, 30, "March", "High Latitudes"),
    "Kirsche mit Grasunterwuchs": (20, 70, 90, 30, "March", "High Latitudes"),
    "Steinobst mit Grasunterwuchs": (20, 70, 90, 30, "March", "High Latitudes"),
}
KY = {"Kartoffel": 1.1, "Tomate": 1.05, "Körnermais": 1.25, "Zuckermais": 1.25, "Sojabohne": 0.85, "Erbse, frisch": 1.15,
      "Bohne, grün": 1.15, "Zwiebel, trocken": 1.1, "Peperoni": 1.1, "Kopfkohl": 0.95, "Wassermelone": 1.1, "Erdnuss": 0.7}
_T11 = list(tabelle("x0490e0b.htm", 0))
for _name, _p in PHASEN.items():  # Schutz gegen Tippfehler: Jede Zeile muss so in der FAO-Tabelle stehen
    _z = [str(x) for x in _p]
    assert any(all(x in z for x in _z[4:]) and _z[:4] in (z[:4], z[1:5]) for z in _T11), _name


def zahl(text):
    return float(text) if re.fullmatch(r"\d+(\.\d+)?", text) else None


def werte(kc_name, w_name, klartext):
    kc, wurzel = [ohne_fussnote(x) for x in KC[kc_name]], WURZEL[w_name or kc_name]
    q12, q22 = f"FAO-56, Tabelle 12: {klartext}", f"FAO-56, Tabelle 22: {klartext}"
    zeilen = [("kc_anfang", kc[0], None, q12 + (", Gruppenwert" if kc[-1] else "")),
              ("kc_mitte", kc[1], None, q12), ("kc_ende", kc[2], None, q12)]
    if kc_name.endswith(GRAS):
        offen = KC[kc_name.replace(GRAS, OFFEN)]
        zeilen.append(("kc_mitte_offen", offen[1], None, q12.replace("mit Grasunterwuchs", "ohne Unterwuchs")))
    zeilen += [("trockenstress_p", wurzel[1], None, q22), ("wurzeltiefe", wurzel[0], "m", q22)]
    if klartext in PHASEN:
        *tage, monat, region = PHASEN[klartext]
        zeilen.append(("phasen_tage", " / ".join(str(x).replace("/", " bis ") for x in tage), "Tage", f"FAO-56, Tabelle 11: {klartext}, {monat}, {region}"))
    if klartext in KY:
        zeilen.append(("ertrag_ky", str(KY[klartext]), None, f"FAO-56, Tabelle 24: {klartext}"))
    fertig = []
    for name, text, einheit, quelle in zeilen:
        n = zahl(text)
        if not text:
            raise ValueError(f"{kc_name}: {name} fehlt")
        fertig.append((name, None if n is not None else re.sub(r"(?<=\d)-(?=\d)", " bis ", text), n, einheit, quelle))
    return fertig


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    db = sqlite3.connect(sys.argv[1])
    schreiben = "--schreiben" in sys.argv
    ziele, fehlt = {}, []
    for gattung, art, kc, w, klar in ARTEN:
        r = db.execute("""SELECT id, botanical_name FROM plants WHERE genus=? AND species=? AND COALESCE(cultivar,'')=''
                          AND COALESCE(subspecies,'')='' ORDER BY id LIMIT 1""", (gattung, art)).fetchone()
        if r:
            sorten = db.execute("SELECT COUNT(*) FROM plants WHERE genus=? AND (species=? OR species LIKE ?) AND COALESCE(cultivar,'')<>''",
                                (gattung, art, art + " %")).fetchone()[0]
            ziele[r[0]] = (r[1], werte(kc, w, klar), f"erben: {sorten}")
        else:
            fehlt.append(f"{gattung} {art}")
    for gattung, art, muster, kategorie, kc, w, klar in NAMEN:
        n = 0
        for pid, bot, de in db.execute("""SELECT p.id, p.botanical_name, n.name_de FROM plants p JOIN plant_names n ON n.plant_id=p.id
                WHERE p.genus=? AND p.species LIKE ? AND COALESCE(p.cultivar,'')<>'' AND EXISTS (SELECT 1 FROM plant_categories c WHERE c.plant_id=p.id
                AND c.category_path LIKE 'Nutzpflanzen/' || ? || '%')""", (gattung, art, kategorie)).fetchall():
            if de and pid not in ziele and re.search(muster, de, re.I):
                ziele[pid] = (f"{bot} [{de}]", werte(kc, w, klar), "direkt")
                n += 1
        print(f"  {gattung} {art} als {klar}: {n} Sorten")
    print(f"Arten: {sum('erben' in z[2] for z in ziele.values())}, Sorten direkt: {sum(z[2] == 'direkt' for z in ziele.values())}")
    print("Keine Artzeile in der PDB:", ", ".join(fehlt) or "-")
    with open(ORDNER / "vorschlaege.csv", "w", newline="", encoding="utf-8-sig") as f:
        s = csv.writer(f, delimiter=";")
        s.writerow(["plant_id", "pflanze", "wert", "text", "zahl", "einheit", "quelle"])
        for pid, (name, zeilen, _) in ziele.items():
            s.writerows([pid, name, *z] for z in zeilen)
    if schreiben:
        with db:
            db.execute("DELETE FROM plant_traits WHERE data_source LIKE 'FAO-56%'")
            db.executemany("""INSERT INTO plant_traits(plant_id,trait_name,value_text,value_numeric,value_unit,data_source,visibility)
                              VALUES(?,?,?,?,?,?,'vorschlag')""", [(pid, *z) for pid, (_, zs, _) in ziele.items() for z in zs])
        print("geschrieben:", db.execute("SELECT COUNT(*) FROM plant_traits WHERE data_source LIKE 'FAO-56%'").fetchone()[0], "Werte")
    db.close()


if __name__ == "__main__":
    main()
