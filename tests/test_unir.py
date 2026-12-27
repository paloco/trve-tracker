"""Unión, filtros, historia y calendario de cambios."""
import unittest

from trve.unir import cartelera, es_nuevo, separar_nombre

HOY = "2026-12-27"
OK = {"estructuradas": {"Chargola", "The Resistance", "Puntoticket"}, "caidas": set(), "notas": {"iRock"}}


def h(nombre, fecha, recinto="cariola", fuente="Chargola", tipo="ficha", **k):
    return {"fuente": fuente, "tipo": tipo, "nombre": nombre, "fecha": fecha, "recinto": recinto, "recinto_texto": recinto,
            "url": f"https://{fuente.replace(' ', '')}/{nombre}".replace(" ", "-"), **k}


def agenda(nombre, fecha, recinto="cariola", **k):
    return h(nombre, fecha, recinto, "The Resistance", "agenda", ciudad=k.pop("ciudad", "Santiago"), **k)


def nota(titulo, fechas, recintos=("rbx",), **k):
    return {"fuente": "iRock", "titulo": titulo, "publicado": "2026-12-18", "metal": True, "fechas": list(fechas), "recintos": list(recintos), **k}


def correr(hs, notas=None, previos=(), hoy=HOY, ok=OK):
    return cartelera(hs, notas or {}, list(previos), hoy, ok, "20261227T120000Z")


class Union(unittest.TestCase):
    def test_un_solo_registro_y_varias_fuentes(self):
        ev, *_ , avisos = correr(
            [h("Hellripper", "2027-01-20", "rbx", hora="20:00", precio=32000), agenda("Hellripper", "2027-01-20", "rbx")],
            {"https://irock/h": nota("Hellripper debutará en Chile", ["2027-01-20"], dia_no_calza=["2027-01-20"], precio=28000)})
        self.assertEqual(len(ev), 1)
        self.assertEqual({f["nombre"] for f in ev[0]["fuentes"]}, {"Chargola", "The Resistance", "iRock"})
        self.assertEqual((ev[0]["precio"], ev[0]["hora"]), (32000, "20:00"))
        self.assertTrue(any("día de la semana" in a for a in avisos))

    def test_clouds_y_mar_de_grises(self):
        ev, *_ = correr([h("Clouds y Mar de Grises", "2027-01-30"), agenda("Clouds + Mar de Grises + Call ov the Void", "2027-01-30")])
        self.assertEqual(len(ev), 1)
        self.assertEqual((ev[0]["titulo"], ev[0]["con"]), ("Clouds", ["Mar de Grises", "Call ov the Void"]))

    def test_otras_ciudades_fuera(self):
        ev, dudosos, *_ = correr([
            h("Arch Enemy en Concepción", "2027-03-21", "havana-club"), h("Overkill en Valparaíso", "2027-03-11", "trotamundos"),
            agenda("Biohazard", "2027-02-12", None, ciudad="Valparaíso"), h("Arch Enemy", "2027-03-20")])
        self.assertEqual(([e["titulo"] for e in ev], dudosos), (["Arch Enemy"], []))

    def test_no_metal_no_entra_solo(self):
        ev, dudosos, *_ = correr([h("ROSSY WAR EN SANTIAGO", "2027-02-27"), agenda("Jack Johnson", "2027-02-10", "santander-arena"),
                                  agenda("Foo Fighters", "2027-02-28", "estadio-nacional"), agenda("Banda Rara", "2027-02-20", "rbx")])
        self.assertEqual(ev, [])
        self.assertEqual([g[0]["nombre"] for g in dudosos], ["Banda Rara"])

    def test_dos_noches_no_son_conflicto(self):
        ev, *_ = correr([agenda("Till Lindemann: día 1", "2027-04-20", "caupolican"), agenda("Till Lindemann: día 2", "2027-04-21", "caupolican")])
        self.assertEqual([e["estado"] for e in ev], ["confirmado", "confirmado"])

    def test_fechas_distintas_entre_fuentes(self):
        ev, *_, avisos = correr([h("Hellripper", "2027-01-20", "rbx"), agenda("Hellripper", "2027-01-21", "rbx")])
        self.assertEqual((len(ev), ev[0]["estado"]), (1, "por_confirmar"))
        self.assertIn("Fecha por confirmar", ev[0]["aviso"])
        self.assertEqual(len(avisos), 1)

    def test_separar_nombre(self):
        self.assertEqual(separar_nombre("Goldenfest: Hirax + Dorso"), ("Goldenfest", None, ["Hirax", "Dorso"]))
        self.assertEqual(separar_nombre("Saurom: XXX Aniversario"), ("Saurom", "XXX Aniversario", []))
        self.assertEqual(separar_nombre("King Diamond + Amon Amarth"), ("King Diamond", None, ["Amon Amarth"]))


class Historia(unittest.TestCase):
    def setUp(self):
        self.base = correr([h("Ill Nino", "2027-05-22", precio=30000), h("Vomitory", "2027-03-26", "rbx")])[0]

    def test_primera_carga_no_marca_todo_como_nuevo(self):
        self.assertFalse(any(es_nuevo(e, HOY) for e in self.base))

    def test_lo_que_llega_despues_si_es_nuevo(self):
        ev = correr([h("Ill Nino", "2027-05-22"), h("Vomitory", "2027-03-26", "rbx"), h("Saor", "2027-02-24", "rbx")], previos=self.base, hoy="2026-12-30")[0]
        self.assertEqual([e["titulo"] for e in ev if es_nuevo(e, "2026-12-30")], ["Saor"])

    def test_cambio_de_fecha_conserva_id(self):
        ev = correr([h("Ill Nino", "2027-08-10"), h("Vomitory", "2027-03-26", "rbx")], previos=self.base, hoy="2027-01-05")[0]
        movido = next(e for e in ev if "Ill" in e["titulo"])
        self.assertEqual(movido["id"], next(e["id"] for e in self.base if "Ill" in e["titulo"]))
        self.assertEqual((movido["fecha"], movido["estado"], movido["secuencia"]), ("2027-08-10", "reprogramado", 1))
        self.assertEqual(movido["cambios"][0]["antes"], "2027-05-22")
        self.assertEqual(movido["precio"], 30000)
        self.assertEqual(len(ev), 2)

    def test_cancelado(self):
        ev = correr([h("Ill Nino", "2027-05-22", estado="cancelado"), h("Vomitory", "2027-03-26", "rbx")], previos=self.base)[0]
        c = next(e for e in ev if "Ill" in e["titulo"])
        self.assertEqual((c["estado"], c["secuencia"], c["cambios"][0]["campo"]), ("cancelado", 1, "estado"))

    def test_fuente_caida_no_toca_nada(self):
        caida = {**OK, "estructuradas": {"The Resistance", "Puntoticket"}, "caidas": {"Chargola"}}
        ev = correr([], previos=self.base, hoy="2027-01-05", ok=caida)[0]
        self.assertEqual([(e["id"], e["estado"], e["falta_desde"]) for e in ev], [(e["id"], "confirmado", None) for e in self.base])

    def test_desaparecido_queda_por_confirmar_al_segundo_dia(self):
        uno = correr([h("Vomitory", "2027-03-26", "rbx")], previos=self.base, hoy="2027-01-05")[0]
        self.assertEqual({e["estado"] for e in uno}, {"confirmado"})
        dos = correr([h("Vomitory", "2027-03-26", "rbx")], previos=uno, hoy="2027-01-07")[0]
        self.assertEqual(sorted(e["estado"] for e in dos), ["confirmado", "por_confirmar"])

    def test_sin_cambios_no_sube_version(self):
        ev = correr([h("Ill Nino", "2027-05-22"), h("Vomitory", "2027-03-26", "rbx")], previos=self.base, hoy="2027-01-05")[0]
        self.assertEqual([(e["secuencia"], e["modificado"], e["cambios"]) for e in ev], [(0, "20261227T120000Z", [])] * 2)


if __name__ == "__main__":
    unittest.main()
