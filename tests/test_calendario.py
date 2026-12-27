import unittest
from urllib.parse import parse_qs, urlsplit

from trve.calendario import google, ics
from trve.unir import cartelera

OK = {"estructuradas": set(), "caidas": set(), "notas": set()}


def url(e):
    return f"https://ejemplo.test/concierto/{e['id']}/"


def evento(fecha, hora=None, **k):
    h = {"fuente": "x", "tipo": "manual", "nombre": "Mar de Grises, la banda; y ñandú + " + "Banda muy larga " * 6, "fecha": fecha,
         "hora": hora, "recinto": "rbx", "recinto_texto": "x", "url": "https://x", **k}
    return cartelera([h], {}, [], "2026-12-27", OK, "20261227T120000Z")[0][0]


def desplegar(t):
    return t.replace("\r\n ", "")


class Ics(unittest.TestCase):
    def test_hora_de_verano_e_invierno(self):
        self.assertIn("DTSTART:20270120T230000Z", ics([evento("2027-01-20", "20:00")], url))
        self.assertIn("DTSTART:20270530T000000Z", ics([evento("2027-05-29", "20:00")], url))

    def test_sin_hora_es_dia_completo(self):
        t = ics([evento("2027-01-20")], url)
        self.assertIn("DTSTART;VALUE=DATE:20270120\r\nDTEND;VALUE=DATE:20270121", t)
        self.assertIn("Hora por confirmar", desplegar(t))

    def test_formato(self):
        t = ics([evento("2027-01-20", "20:00")], url)
        self.assertTrue(all(len(l.encode()) <= 75 for l in t.split("\r\n")))
        self.assertNotIn("\n", t.replace("\r\n", ""))
        self.assertIn("SUMMARY:Mar de Grises\\, la banda\\; y ñandú", desplegar(t))
        self.assertEqual(t.count("BEGIN:VALARM"), 2)

    def test_suscripcion_sin_alarmas_y_con_cancelados(self):
        t = ics([evento("2027-01-20", "20:00", estado="cancelado")], url, "trve-tracker")
        self.assertIn("STATUS:CANCELLED", t)
        self.assertIn("SUMMARY:CANCELADO: ", t)
        self.assertNotIn("VALARM", t)

    def test_google(self):
        q = parse_qs(urlsplit(google(evento("2027-05-29", "20:00"), "https://ejemplo.test/a/")).query)
        self.assertEqual(q["dates"], ["20270530T000000Z/20270530T040000Z"])
        self.assertIn("https://ejemplo.test/a/", q["details"][0])
        self.assertIn("Vicuña Mackenna 1220", q["location"][0])
        q = parse_qs(urlsplit(google(evento("2027-05-29"), "u")).query)
        self.assertEqual(q["dates"], ["20270529/20270530"])


if __name__ == "__main__":
    unittest.main()
