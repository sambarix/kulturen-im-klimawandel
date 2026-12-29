"""Tests mit Beispielen, die sich von Hand nachrechnen lassen.  Aufruf: python -m unittest -v"""
import datetime as dt
import unittest

from kern import kultur as k
from kern import vorschau as v
from kern.verdunstung import et0_fao
from kern.wasserkonto import wasserkonto_tag
from kern.wetter import eichen


def tag(t=10.0, regen=0.0, et0=0.0):
    return {"t_mittel": t, "regen": regen, "et0": et0}


def jahr(j, **werte):
    return {d: tag(**werte) for d in v.tage(dt.date(j, 1, 1), dt.date(j, 12, 31))}


class Summen(unittest.TestCase):
    def test_temperatursumme(self):
        # Basis 10: 12, 8 und 15 Grad ergeben 2 + 0 + 5 = 7
        r = {dt.date(2026, 5, n): tag(t) for n, t in ((1, 12), (2, 8), (3, 15))}
        self.assertEqual(v.temperatursumme(r, 10, dt.date(2026, 5, 1), dt.date(2026, 5, 3)), (7, 0))

    def test_fehlender_tag_wird_gemeldet(self):
        r = {dt.date(2026, 5, 1): tag(12), dt.date(2026, 5, 3): tag(15)}
        self.assertEqual(v.temperatursumme(r, 10, dt.date(2026, 5, 1), dt.date(2026, 5, 3)), (7, 1))

    def test_wasserbilanz(self):
        # 10 - 4 und 0 - 5 ergeben 6 - 5 = 1. Fehlender Regen zählt nicht als 0.
        r = {dt.date(2026, 6, 1): tag(regen=10, et0=4), dt.date(2026, 6, 2): tag(regen=0, et0=5),
             dt.date(2026, 6, 3): tag(regen=None, et0=6)}
        self.assertEqual(v.wasserbilanz(r, dt.date(2026, 6, 1), dt.date(2026, 6, 3)), (1, 1))


class Vorschau(unittest.TestCase):
    def test_zieldatum(self):
        # Stand 270, Ziel 300, täglich 15 Grad bei Basis 10 = 5 pro Tag: nach 6 Tagen
        j = {(d.month, d.day): t for d, t in jahr(2000, t=15.0).items()}
        self.assertEqual(v.vorschau_zieldatum(270, 300, 10, dt.date(2026, 6, 1), [(1, j)]), [(1, 6)])

    def test_ziel_wird_nicht_erreicht(self):
        j = {(d.month, d.day): t for d, t in jahr(2000, t=5.0).items()}
        self.assertEqual(v.vorschau_zieldatum(0, 300, 10, dt.date(2026, 6, 1), [(1, j)]), [(1, None)])

    def test_wasserbilanz_bis(self):
        # Stand -50, zehn Tage je 1 mm Regen und 4 mm Verdunstung: -80
        j = {(d.month, d.day): t for d, t in jahr(2000, regen=1.0, et0=4.0).items()}
        self.assertEqual(v.vorschau_wasserbilanz(-50, dt.date(2026, 6, 1), dt.date(2026, 6, 11), [(1, j)]), [(1, -80)])

    def test_gewichtetes_quantil(self):
        self.assertEqual(v.quantil([(1, 10), (1, 20), (1, 30)], .5), 20)
        self.assertEqual(v.quantil([(1, 10), (1, 20), (8, 30)], .5), 30)


class Vergleichsjahre(unittest.TestCase):
    def test_halbwert(self):
        r = {**jahr(2015), **jahr(2025)}
        g = [g for g, _ in v.vergleichsjahre(r, 2026, trend=False, halbwert=10)]
        self.assertEqual(g, [0.5, 1.0])

    def test_trend_hebt_alte_jahre(self):
        # Jedes Jahr 0.1 Grad wärmer: Alle Vergleichsjahre müssen auf dem Wert von 2026 landen (15 Grad)
        r = {}
        for j in range(2006, 2026):
            r.update(jahr(j, t=15.0 - 0.1 * (2026 - j), et0=3.0))
        for _, tage in v.vergleichsjahre(r, 2026):
            self.assertAlmostEqual(tage[(7, 1)]["t_mittel"], 15.0)

    def test_zieljahr_und_spaeter_bleiben_draussen(self):
        r = {**jahr(2024, t=1.0), **jahr(2025, t=2.0), **jahr(2026, t=99.0)}
        werte = [t[(7, 1)]["t_mittel"] for _, t in v.vergleichsjahre(r, 2025, trend=False)]
        self.assertEqual(werte, [1.0])

    def test_mischen_trifft_anteil(self):
        m = v.mischen([(1, "a"), (3, "b")], ["x", "y"], 1 / 3)
        self.assertAlmostEqual(sum(g for g, _ in m[2:]) / sum(g for g, _ in m), 1 / 3)


class Klima(unittest.TestCase):
    def test_verdunstung_fao_beispiel(self):
        # FAO-56, Beispiel 18: Uccle, 6. Juli, ergibt 3.9 mm (dort mit max/min Feuchte gerechnet)
        e = et0_fao(12.3, 21.5, 16.9, 22.07, 73.5, 2.078, dt.date(2001, 7, 6), 50.8, 100)
        self.assertAlmostEqual(e, 3.9, delta=0.15)

    def test_eichen(self):
        # Referenz 1 Grad zu kalt, halb so viel Regen: Szenario wird um 1 Grad gehoben, Regen verdoppelt
        messung = jahr(2000, t=10.0, regen=4.0, et0=2.0)
        ref = [{(d.month, d.day): t for d, t in jahr(2000, t=9.0, regen=2.0, et0=2.0).items()}]
        szen = [{(d.month, d.day): t for d, t in jahr(2000, t=11.0, regen=1.0, et0=3.0).items()}]
        t = eichen(szen, ref, messung)[0][(7, 1)]
        self.assertEqual((t["t_mittel"], t["regen"], t["et0"]), (12.0, 2.0, 3.0))


class Wasserkonto(unittest.TestCase):
    def test_beispiel_salat_aus_dem_bauplan(self):
        # Speicher 48 mm, p 0.30, Start 10 mm Fehlbetrag
        f, abende = 10.0, []
        for regen, et0 in ((0, 6), (0, 6), (20, 3)):
            f = wasserkonto_tag(f, regen, et0, 48, p_kultur=0.30)["fehlbetrag"]
            abende.append(round(f, 1))
        self.assertEqual(abende, [16.0, 21.4, 4.4])

    def test_ueberschuss_versickert(self):
        # Fehlbetrag 10, Regen 25: 15 mm versickern, danach 2 mm Verbrauch
        e = wasserkonto_tag(10, 25, 2, 100)
        self.assertEqual((e["versickerung"], e["fehlbetrag"]), (15, 2))

    def test_konto_geht_auf(self):
        # Eingang = Versickerung + Verbrauch - Zunahme des Fehlbetrags
        e = wasserkonto_tag(30, 12, 5, 100)
        self.assertAlmostEqual(12, e["versickerung"] + e["verbrauch"] - (e["fehlbetrag"] - 30))


class Kultur(unittest.TestCase):
    PH = (20, 30, 40, 10)

    def test_phasen_strecken(self):
        # 20/30/40/10 sind 100 Tage, auf 50 Tage gestreckt also genau die Hälfte
        self.assertEqual(k.phasen_strecken(self.PH, 50), (10, 15, 20, 5))
        self.assertEqual(sum(k.phasen_strecken((160, 75, 75, 25), 273)), 273)

    def test_kc_kurve(self):
        # Anfang 0.4, Mitte 1.2, Ende 0.6. Tag 35 liegt in der Mitte des Wachstums: 0.8. Tag 95 halb in der Reife: 0.9
        werte = [round(k.kc_am_tag(n, self.PH, 0.4, 1.2, 0.6), 3) for n in (0, 19, 35, 50, 89, 95)]
        self.assertEqual(werte, [0.4, 0.4, 0.8, 1.2, 1.2, 0.9])

    def test_wurzel(self):
        # von 0.2 auf 1.0 m in 50 Tagen: nach 25 Tagen 0.6 m, danach nicht tiefer als 1.0
        self.assertAlmostEqual(k.wurzel_am_tag(25, self.PH, 0.2, 1.0), 0.6)
        self.assertAlmostEqual(k.wurzel_am_tag(80, self.PH, 0.2, 1.0), 1.0)

    def test_ertragsverlust(self):
        # Mais mit Ky 1.25 bekommt 20 % zu wenig Wasser: 25 % weniger Ertrag
        self.assertAlmostEqual(k.ertragsverlust(0.20, 1.25), 0.25)
        self.assertIsNone(k.ertragsverlust(0.20, None))

    KULTUR = dict(phasen=PH, kc_anfang=0.4, kc_mitte=1.2, kc_ende=0.6, trockenstress_p=0.5, wurzel_start=0.2, wurzel_max=1.0, ky=1.0)

    def test_genug_regen_kein_stress(self):
        e = k.saison([(8, 4)] * 100, self.KULTUR, 160)
        self.assertEqual((sum(e["stresstage"]), round(e["ertragsverlust"], 6)), (0, 0))

    def test_wasser_geht_nicht_verloren(self):
        # Regen + Bewässerung = Verbrauch + Versickerung - Zunahme des Fehlbetrags, auch bei wachsenden Wurzeln
        for giessen in (False, True):
            wetter = [(25 if n % 9 == 0 else 0, 5) for n in range(100)]
            e = k.saison(wetter, self.KULTUR, 160, fehlbetrag_anteil=0.3, bewaessern=giessen)
            anfang = 160 * 1.0 * 0.3
            self.assertAlmostEqual(sum(r for r, _ in wetter) + e["bewaesserung"],
                                   e["verbrauch"] + e["versickerung"] - (e["fehlbetrag_ende"] - anfang))

    def test_bewaesserung_verhindert_stress(self):
        e = k.saison([(0, 5)] * 100, self.KULTUR, 160, bewaessern=True)
        self.assertEqual(sum(e["stresstage"]), 0)


if __name__ == "__main__":
    unittest.main()
