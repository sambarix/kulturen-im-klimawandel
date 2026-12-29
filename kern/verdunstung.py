"""Referenzverdunstung nach FAO-56 (Penman-Monteith), wenn keine Quelle sie liefert."""
import math


def _dampfdruck(t):
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def et0_fao(t_min, t_max, t_mittel, strahlung, feuchte, wind, datum, breite, hoehe):
    """ET0 in mm pro Tag. Strahlung in MJ/m2, Feuchte in %, Wind in m/s auf 2 m, Höhe in m."""
    nr = datum.timetuple().tm_yday
    phi = math.radians(breite)
    dr = 1 + 0.033 * math.cos(2 * math.pi * nr / 365)
    delta = 0.409 * math.sin(2 * math.pi * nr / 365 - 1.39)
    ws = math.acos(-math.tan(phi) * math.tan(delta))
    ra = 24 * 60 / math.pi * 0.0820 * dr * (ws * math.sin(phi) * math.sin(delta)
                                            + math.cos(phi) * math.cos(delta) * math.sin(ws))
    klar = (0.75 + 2e-5 * hoehe) * ra
    es = (_dampfdruck(t_max) + _dampfdruck(t_min)) / 2
    ea = min(es, _dampfdruck(t_mittel) * feuchte / 100)
    anteil = min(1.0, max(0.3, strahlung / klar))
    lang = (4.903e-9 * ((t_max + 273.16) ** 4 + (t_min + 273.16) ** 4) / 2
            * (0.34 - 0.14 * math.sqrt(ea)) * (1.35 * anteil - 0.35))
    netto = 0.77 * strahlung - lang
    steigung = 4098 * _dampfdruck(t_mittel) / (t_mittel + 237.3) ** 2
    gamma = 0.000665 * 101.3 * ((293 - 0.0065 * hoehe) / 293) ** 5.26
    et0 = ((0.408 * steigung * netto + gamma * 900 / (t_mittel + 273) * wind * (es - ea))
           / (steigung + gamma * (1 + 0.34 * wind)))
    return max(0.0, et0)
