"""Lectores de fuentes. Las páginas son maquetas mínimas con la misma estructura que las reales."""
import json
import unittest
from datetime import date

from trve.fechas import buscar_fechas, desde_iso, dia_calza
from trve.fuentes import chargola, puntoticket, resistance, webzines


def ficha(nombre, inicio, lugar, desc="", url="https://www.passline.com/eventos/x", estado="EventScheduled"):
    d = {"@type": "Event", "name": nombre, "startDate": inicio, "eventStatus": "https://schema.org/" + estado,
         "location": {"@type": "Place", "name": lugar}, "description": desc,
         "offers": {"url": url, "availability": "https://schema.org/InStock"}}
    pagina = ('<script type="application/ld+json">{"@type": "Organization"}</script>'
              f'<script type="application/ld+json">{json.dumps(d)}</script>')
    return chargola.leer_ficha(pagina, "https://chargola.cl/event/x-1")


class Fechas(unittest.TestCase):
    def test_utc_a_santiago_cruza_de_dia(self):
        self.assertEqual(desde_iso("2027-04-18T00:00:00+00:00"), ("2027-04-17", "20:00"))

    def test_verano_e_invierno(self):
        self.assertEqual(desde_iso("2027-01-20T23:00:00+00:00"), ("2027-01-20", "20:00"))
        self.assertEqual(desde_iso("2027-06-12T00:00:00+00:00"), ("2027-06-11", "20:00"))

    def test_fecha_sin_anio_es_la_proxima(self):
        f = buscar_fechas("Este sábado 9 de enero en Sala RBX", date(2026, 12, 22))
        self.assertEqual([(x[0], x[2]) for x in f], [("2027-01-09", "sabado")])

    def test_fechas_pasadas_no_cuentan(self):
        self.assertEqual(buscar_fechas("formados el 3 de marzo de 2001", date(2026, 12, 1)), [])
        self.assertEqual([x[0] for x in buscar_fechas("el 10 de abril de 2026 salió; tocan el 26 de marzo de 2027", date(2026, 10, 26))], ["2027-03-26"])

    def test_dia_de_semana_errado(self):
        self.assertFalse(dia_calza("2027-01-20", "martes"))
        self.assertTrue(dia_calza("2027-01-20", "miercoles"))


class Chargola(unittest.TestCase):
    def test_lacuna_coil_es_el_17(self):
        f = ficha("Lacuna Coil", "2027-04-18T00:00:00+00:00", "Teatro Cariola")
        self.assertEqual((f["fecha"], f["hora"], f["recinto"]), ("2027-04-17", "20:00", "cariola"))

    def test_precio(self):
        self.assertEqual(ficha("X", "2027-01-20T20:00:00-03:00", "Sala RBX", "Entradas: Desde $32.000.- Comprar")["precio"], 32000)

    def test_cero_pesos_es_sin_dato(self):
        self.assertIsNone(ficha("Ill Nino", "2027-05-22T21:00:00-04:00", "Teatro Cariola", "Entradas: $0 CLP")["precio"])

    def test_cancelado(self):
        self.assertEqual(ficha("X", "2027-01-20T20:00:00-03:00", "Sala RBX", estado="EventCancelled")["estado"], "cancelado")


class Resistance(unittest.TestCase):
    PAGINA = """<ul id="agendaBase">
    <li>08/01/2027 | Necrosis | Teatro Cariola | Santiago</li>
    <li>12/03/2027 al 14/03/2027 | <a href="/2026/08/lolla.html">Lollapalooza Chile 2027</a> | Parque O'Higgins | Santiago</li>
    <li>22/05/2027 | <a href="/2026/11/ill-nino.html">Ill Niño</a> | Teatro Cariola | Santiago | Reprogramado</li>
    <li>Menú | cualquier | otra | cosa</li></ul>"""

    def test_lee_lineas(self):
        a, b, c = resistance.leer(self.PAGINA)
        self.assertEqual((a["nombre"], a["fecha"], a["recinto"], a["url"]), ("Necrosis", "2027-01-08", "cariola", resistance.URL))
        self.assertEqual(b["fecha"], "2027-03-12")
        self.assertEqual((c["estado"], c["publicado"]), ("reprogramado", "2026-11-01"))
        self.assertTrue(c["url"].startswith("https://www.theresistance.cl/2026/11/"))


class Puntoticket(unittest.TestCase):
    def articulo(self, nombre, genero, fecha):
        return (f'<article id="e"><a href="/evento/x"><p class="descripcion"><strong>Teatro Caupolicán - Santiago Centro</strong> / {genero}</p>'
                f'<h3 title="{nombre}">{nombre}</h3><p class="fecha">{fecha}</p></a></article>')

    def test_solo_metal(self):
        pagina = self.articulo("Till Lindemann - World Tour", "Rock/Metal", "20 de abril 2027 - 21 de abril 2027") + self.articulo("Melendi", "Rom&#225;ntico", "21 de abril 2027")
        r = puntoticket.leer(pagina, date(2026, 12, 27))
        self.assertEqual([(x["fecha"], x["recinto"], x["metal"]) for x in r], [("2027-04-20", "caupolican", True), ("2027-04-21", "caupolican", True)])

    def test_ficha_hora_y_precio(self):
        f = puntoticket.leer_ficha("""<p>* Preventa hasta el 3 de marzo 2027 | 23:59 hrs. Venta desde el 6 de marzo 2027 - 18:00 hrs.</p>
            <p>Epica en Chile | 6 Marzo 2027 / 20:00 Hrs. – Santander Arena</p><table>SECTORES PRECIO CARGO TOTAL PREVENTA
            TRIBUNA $29.000 $4.350 $33.350 $27.550 CANCHA $52.000 $7.800 $59.800 $49.400 SILLA DE RUEDAS $20.000 $3.000 $23.000</table>""", "2027-03-06")
        self.assertEqual(f, {"hora": "20:00", "precio": 33350, "cargo": False})

    def test_ficha_con_dos_funciones(self):
        pagina = """Teatro 19-03-2027 al 20-03-2027 19:30 Hrs. Sector Precio TRIBUNA $ 40.250 CANCHA DE PIE $ 45.000 SILLA DE RUEDAS $ 30.000
            Precio total incluye cargo por servicio. vie. 19 marzo 19:30 COMPRA sáb. 20 marzo 20:00 COMPRA"""
        self.assertEqual([puntoticket.leer_ficha(pagina, d)["hora"] for d in ("2027-03-19", "2027-03-20")], ["19:30", "20:00"])
        self.assertEqual(puntoticket.leer_ficha(pagina, "2027-03-19")["precio"], 40250)

    def test_ficha_ignora_la_tabla_de_preventa(self):
        pagina = "PREVENTA SECTORES PRECIO CARGO TOTAL CANCHA $46.957 $7.043 $54.000 VENTA GENERAL SECTORES PRECIO CARGO TOTAL CANCHA $51.304 $7.696 $59.000"
        self.assertEqual(puntoticket.leer_ficha(pagina, "2027-04-02")["precio"], 59000)

    def test_ficha_sin_datos_no_inventa(self):
        self.assertEqual(puntoticket.leer_ficha("<p>Apertura de venta el 25 de noviembre de 2026 a las 13:00 horas</p>", "2027-11-04"), {"hora": None, "precio": None})


class Notas(unittest.TestCase):
    LOCAL = """Este sábado 26 de diciembre, la Sala RBX (Av. Vicuña Mackenna 1220, Ñuñoa) despide el año.
    La velada abrirá sus puertas a las 20:00 horas.
    Kollosal Remains (21:30 hrs.): material nuevo.
    Born In Saturn (22:20 hrs.): himnos.
    Blasart (00:00 hrs.): lanzamiento.
    Entrada general: $8.500
    Venta a través de Passline"""

    def test_tocata_local(self):
        h = webzines.extraer(self.LOCAL, "2026-12-22")
        self.assertEqual((h["fechas"], h["recintos"], h["puertas"], h["precio"]), (["2026-12-26"], ["rbx"], "20:00", 8500))
        self.assertEqual([x["banda"] for x in h["horarios"]], ["Kollosal Remains", "Born In Saturn", "Blasart"])

    def test_letra_chica_solo_si_se_menciona(self):
        con = webzines.extraer("29 de mayo de 2027 en Club Ámbar. Valores (más cargo por servicio): $35.000. Evento exclusivo para mayores de 18 años.", "2026-12-16")
        self.assertEqual((con["cargo"], con["edad"], con["recintos"]), (True, "+18", ["ambar"]))
        self.assertIs(webzines.extraer("sin cargo por servicio: $35.000", "2026-10-22")["cargo"], False)
        nada = webzines.extraer("29 de mayo de 2027 en Club Ámbar", "2026-12-16")
        self.assertFalse({"cargo", "edad", "hora", "puertas", "precio"} & set(nada))

    def test_bar_y_sala_no_se_confunden(self):
        self.assertEqual(webzines.extraer("10 de enero de 2027 en Bar RBX", "2026-12-17")["recintos"], ["bar-rbx"])

    def test_detecta_dia_errado(self):
        self.assertEqual(webzines.extraer("el martes 20 de enero de 2027 en el club RBX", "2026-06-11")["dia_no_calza"], ["2027-01-20"])

    def test_cuerpo_ignora_botones_y_notas_relacionadas(self):
        relleno = "<p>" + "Riffs veloces y brutales. " * 30 + "</p>"
        pagina = ("<h1>VOMITORY vuelve</h1><span>Compartir</span><p>El 26 de marzo de 2027 en Sala RBX.</p>" + relleno +
                  "<p>Preventa 1: $35.000</p><p>Tags: x</p><article><h2>Otra</h2>el 1 de mayo de 2027 a $9.000</article>")
        h = webzines.extraer(webzines.cuerpo(pagina), "2026-10-22")
        self.assertEqual((h["fechas"], h["recintos"], h["precio"]), (["2027-03-26"], ["rbx"], 35000))

    def test_apertura_de_preventa_no_es_el_show(self):
        h = webzines.extraer("29 de abril de 2027. Preventa desde el 18 de diciembre a las 12:00 horas.", "2026-12-19")
        self.assertEqual(h["fechas"], ["2027-04-29"])
        self.assertNotIn("hora", h)

    def test_generalista_solo_metal(self):
        z = {"generalista": True}
        self.assertFalse(webzines.interesa({"titulo": "SFDK confirma concierto en Chile", "categorias": ["hip hop rap"]}, z))
        self.assertTrue(webzines.interesa({"titulo": "Angel Du$t llega a Chile", "categorias": ["punk"]}, z))
        self.assertFalse(webzines.interesa({"titulo": "Review: Slipknot en Chile", "categorias": ["metal"]}, z))


if __name__ == "__main__":
    unittest.main()
