"""De punta a punta: actualizar con fuentes falsas, setlists y páginas generadas."""
import os
import re
import shutil
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

from trve import actualizar, config, generar, setlists

HOY = "2026-12-27"
AGENDA = """<ul><li>20/01/2027 | Hellripper | Sala RBX | Santiago</li>
<li>28/02/2027 | Foo Fighters | Parque Estadio Nacional | Santiago</li>
<li>26/12/2026 | Emperor | Sala RBX | Santiago</li>
<li>24/02/2027 | Saor &lt;b&gt; | Sala RBX | Santiago</li></ul>"""


def cancion(fecha, codigo="GB", temas=("Uno", "Dos & Tres"), url="https://www.setlist.fm/setlist/x.html"):
    return {"eventDate": fecha, "url": url, "user": {"userId": "no-guardar"}, "tour": {"name": "Gira"},
            "venue": {"name": "Sala", "city": {"name": "Ciudad", "country": {"code": codigo, "name": "País"}}},
            "sets": {"set": [{"song": [{"name": "Intro", "tape": True}, *({"name": t} for t in temas)]}]}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for f in config.DATA.glob("*.toml"):
            if f.name != "por-revisar.toml":
                shutil.copy(f, self.tmp)
        (self.tmp / "bandas-auto.json").write_text('{"Hellripper": {"mbid": "abc", "escuchar": "https://hellripper.bandcamp.com/"}}')
        for objeto, nombre, valor in ((config, "DATA", self.tmp), (actualizar.revision, "DATA", self.tmp), (generar, "SITIO", self.tmp / "sitio")):
            p = mock.patch.object(objeto, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"TRVE_URL": "https://ejemplo.test/trve"})
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("SETLISTFM_API_KEY", None)
        self.limpiar()
        self.addCleanup(self.limpiar)

    def limpiar(self):
        config.toml.cache_clear()
        config.bandas.cache_clear()

    def traer(self, url, cabeceras=None):
        if "theresistance" in url:
            return AGENDA
        raise OSError("caída")

    def correr(self, traer=None, hoy=HOY):
        return actualizar.ejecutar(traer or self.traer, hoy)


class PuntaAPunta(Base):
    def test_con_casi_todo_caido_igual_hay_cartelera(self):
        r = self.correr()
        self.assertEqual([e["titulo"] for e in r["eventos"]], ["Hellripper", "Saor <b>"])
        self.assertIn("caída", r["estado"]["Chargola"]["error"])

    def test_todo_caido_conserva_lo_anterior(self):
        antes = self.correr()["eventos"]

        def nada(url, cabeceras=None):
            raise OSError("sin internet")

        despues = self.correr(nada, "2027-01-05")
        self.assertEqual([(e["id"], e["estado"]) for e in despues["eventos"]], [(e["id"], e["estado"]) for e in antes])
        self.assertEqual(config.leer_json("informe.json", {})["actualizado"], HOY)

    def test_fuente_que_trae_muy_poco_se_ignora(self):
        self.correr()
        r = self.correr(lambda u, c=None: "<li>20/01/2027 | Hellripper | Sala RBX | Santiago</li>" if "resistance" in u else self.traer(u), "2027-01-05")
        self.assertIn("lo habitual", r["estado"]["The Resistance"]["error"])
        self.assertEqual(len(r["eventos"]), 2)

    def test_decision_de_revision_se_respeta(self):
        rara = AGENDA.replace("</ul>", "<li>02/02/2027 | Banda Rara | Sala RBX | Santiago</li></ul>")
        traer = lambda u, c=None: rara if "resistance" in u else self.traer(u)  # noqa: E731
        self.assertEqual([c["estado"] for c in self.correr(traer)["candidatos"].values()], ["pendiente"])
        ruta = self.tmp / "por-revisar.toml"
        ruta.write_text(re.sub(r'^estado = "pendiente"', 'estado = "aprobado"\nestilo = "doom"', ruta.read_text(), flags=re.M))
        self.limpiar()
        r = self.correr(traer)
        raro = next(e for e in r["eventos"] if e["titulo"] == "Banda Rara")
        self.assertEqual((raro["estilo"], [f["nombre"] for f in raro["fuentes"]]), ("doom", ["The Resistance"]))
        ruta.write_text(ruta.read_text().replace('estado = "aprobado"', 'estado = "descartado"'))
        self.limpiar()
        self.assertEqual([c["estado"] for c in self.correr(traer)["candidatos"].values()], ["descartado"])

    def test_sumar_la_banda_publica_y_quita_el_pendiente(self):
        rara = AGENDA.replace("</ul>", "<li>02/02/2027 | Banda Rara | Sala RBX | Santiago</li></ul>")
        traer = lambda u, c=None: rara if "resistance" in u else self.traer(u)  # noqa: E731
        self.assertEqual(len(self.correr(traer)["candidatos"]), 1)
        ruta = self.tmp / "bandas.toml"
        ruta.write_text(ruta.read_text() + '\n"Banda Rara" = "hard rock"\n')
        self.limpiar()
        r = self.correr(traer, "2027-01-15")
        self.assertEqual(next(e["anunciado"] for e in r["eventos"] if e["titulo"] == "Banda Rara"), HOY)
        self.assertEqual(r["candidatos"], {})
        self.assertIn(("Banda Rara", "hard rock"), [(e["titulo"], e["estilo"]) for e in r["eventos"]])

    def test_agregar_a_mano(self):
        (self.tmp / "manual.toml").write_text('[[tocata]]\nnombre = "Kollosal Remains + Blasart"\nfecha = 2027-01-30\nhora = "20:00"\nhora_tipo = "puertas"\nrecinto = "Un galpón"\nprecio = 8500\nlocal = true\n')
        self.limpiar()
        e = next(e for e in self.correr()["eventos"] if e["fecha"] == "2027-01-30")
        self.assertEqual((e["titulo"], e["con"], e["recinto_texto"], e["hora_tipo"], e["local"], e["estilo"]),
                         ("Kollosal Remains", ["Blasart"], "Un galpón", "puertas", True, "death metal"))


class Paginas(Base):
    def generar(self, hoy=HOY):
        generar.ejecutar(hoy)
        return lambda ruta: (self.tmp / "sitio" / ruta).read_text(encoding="utf-8")

    def test_links_internos_existen_y_html_escapado(self):
        self.correr()
        leer, sitio = self.generar(), self.tmp / "sitio"
        self.assertIn("Saor &lt;b&gt;", leer("index.html"))
        self.assertNotIn("Saor <b>", leer("index.html"))
        for pagina in sitio.rglob("index.html"):
            links = []
            p = HTMLParser()
            p.handle_starttag = lambda tag, at: links.extend(v for k, v in at if k in ("href", "src") and v)
            p.feed(pagina.read_text(encoding="utf-8"))
            for link in links:
                if re.match(r"[a-z]+:", link) or link.startswith("#"):
                    continue
                destino = (pagina.parent / link.split("#")[0]).resolve()
                self.assertTrue(destino.is_file() or (destino / "index.html").is_file(), f"{pagina}: {link}")

    def test_calendario_trae_lo_mismo_que_la_lista(self):
        self.correr()
        leer = self.generar()
        calendario, sacar = leer("calendario/index.html"), lambda t: re.findall(r'data-fecha="[^>]*data-texto="[^"]*"', t)
        self.assertEqual(len(sacar(calendario)), 2)
        self.assertEqual(sacar(calendario), sacar(leer("index.html")))
        self.assertIn("Saor &lt;b&gt;", calendario)
        self.assertEqual(calendario.count('class="mes"'), 2)
        self.assertEqual(calendario.count('class="casilla'), 31 + 28)
        # El 1 de enero de 2027 cae viernes: quinta columna.
        self.assertIn('data-dia="2027-01-01" style="grid-column-start: 5"', calendario)

    def test_nuevo_dura_dos_semanas_aunque_no_haya_javascript(self):
        self.correr()
        self.correr(lambda u, c=None: AGENDA.replace("</ul>", "<li>10/02/2027 | Vomitory | Sala RBX | Santiago</li></ul>") if "resistance" in u else self.traer(u), "2027-01-02")
        self.assertEqual(self.generar("2027-01-10")("index.html").count(">Nuevo<"), 1)
        self.assertNotIn(">Nuevo<", self.generar("2027-01-18")("index.html"))

    def test_nota_aprobada_da_credito_a_su_medio(self):
        c = {"x": {"estado": "aprobado", "nombre": "Tocata", "fecha": "2027-03-13", "recinto": "rbx", "links": ["https://www.rocklegacy.cl/nota/"]}}
        self.assertEqual(actualizar.revision.aprobados(c)[0]["creditos"], [("Rock Legacy", "https://www.rocklegacy.cl/nota/")])

    def test_sin_clave_no_hay_canciones_pero_si_link(self):
        self.correr()
        self.assertIn("sin SETLISTFM_API_KEY", setlists.ejecutar())
        pagina = self.generar()("concierto/hellripper-2027-01-20/index.html")
        self.assertIn("setlist.fm/search?query=Hellripper", pagina)
        self.assertNotIn("Ver setlist", pagina)

    def test_setlists(self):
        self.correr()
        pedidos = []

        def pedir(ruta, **q):
            pedidos.append(ruta)
            if ruta.startswith("artist"):
                return {"setlist": [cancion(f"{d:02d}-12-2026", url=f"https://www.setlist.fm/setlist/{d}.html") for d in (1, 5, 9, 12)] + [cancion("20-12-2026", temas=())]}
            return {"setlist": [cancion("03-05-2024", "CL", url="https://www.setlist.fm/setlist/chile.html")]}

        setlists.ejecutar(pedir, HOY)
        self.assertEqual(pedidos, ["artist/abc/setlists", "search/setlists"])  # Saor no tiene identificador en esta prueba.
        g = config.leer_json("setlists.json", {})["Hellripper"]
        self.assertEqual([s["fecha"] for s in g["recientes"]], ["2026-12-12", "2026-12-09", "2026-12-05"])
        self.assertNotIn("no-guardar", str(g))
        self.assertEqual(g["recientes"][0]["canciones"], ["Uno", "Dos & Tres"])
        pagina = self.generar()("concierto/hellripper-2027-01-20/index.html")
        self.assertEqual(pagina.count("este setlist en setlist.fm"), 4)
        self.assertIn("Su última vez en Chile", pagina)
        self.assertIn("Dos &amp; Tres", pagina)
        self.assertNotIn("nofollow", pagina)
        self.assertNotIn("Ver setlist", self.generar()("concierto/saor-b-2027-02-24/index.html"))

    def test_despues_del_show_queda_su_setlist(self):
        self.correr()
        setlists.ejecutar(lambda r, **q: {"setlist": [cancion("20-01-2027", "CL")]}, "2027-01-22")
        leer = self.generar("2027-01-22")
        pagina = leer("concierto/hellripper-2027-01-20/index.html")
        self.assertIn("Qué tocaron", pagina)
        self.assertIn("Esta noche", pagina)
        self.assertNotIn("hellripper", leer("index.html").lower())

    def test_cambio_aparece_en_portada_y_calendario(self):
        self.correr()
        movida = AGENDA.replace("20/01/2027 | Hellripper", "27/03/2027 | Hellripper")
        self.correr(lambda u, c=None: movida if "resistance" in u else self.traer(u), "2027-01-02")
        leer = self.generar("2027-01-02")
        self.assertIn("Ojo, cambió", leer("index.html"))
        self.assertIn("cambió de 20 de enero a 27 de marzo", leer("index.html"))
        self.assertIn("SEQUENCE:1", leer("cal/hellripper-2027-01-20.ics"))
        self.assertIn("20270327", leer("cal/hellripper-2027-01-20.ics"))

    def test_cada_show_se_agenda_solo_y_no_hay_suscripcion(self):
        self.correr()
        portada = self.generar()("index.html")
        self.assertIn("calendar.google.com/calendar/render?action=TEMPLATE", portada)
        self.assertIn('href="cal/hellripper-2027-01-20.ics" download', portada)
        self.assertNotIn("Suscribir", portada)
        self.assertNotIn("webcal:", portada)
        self.assertFalse((self.tmp / "sitio" / "trve.ics").exists())

    def test_escuchar(self):
        self.correr()
        portada = self.generar()("index.html")
        self.assertIn("https://hellripper.bandcamp.com/", portada)
        self.assertIn("youtube.com/results?search_query=Saor", portada)

    def test_contacto(self):
        self.correr()
        for correo, veces in (("", 0), ("hola@ejemplo.test", 2)):
            (self.tmp / "sitio.toml").write_text(f'correo = "{correo}"')
            self.limpiar()
            fuentes = self.generar()("fuentes/index.html")
            self.assertEqual(fuentes.count('href="mailto:hola@ejemplo.test"'), veces)
            self.assertEqual(fuentes.count("Mándame un mail a"), veces)
            self.assertEqual("quieres corregir algo" in fuentes, bool(veces))
            self.assertNotIn("Avísanos", fuentes)

    def test_visitas(self):
        self.correr()
        ruta = "concierto/hellripper-2027-01-20/index.html"
        (self.tmp / "sitio.toml").write_text('goatcounter = ""')
        self.limpiar()
        leer = self.generar()
        for pagina in ("index.html", ruta, "fuentes/index.html", "404.html"):
            self.assertNotIn("goatcounter", leer(pagina).lower())
        (self.tmp / "sitio.toml").write_text('goatcounter = "metalero"')
        self.limpiar()
        leer = self.generar()
        # La ruta no lleva la carpeta del sitio (/trve): así sobrevive a un cambio de dominio.
        for pagina, medida in (("index.html", "/"), ("calendario/index.html", "/calendario/"),
                               (ruta, "/concierto/hellripper-2027-01-20/"), ("404.html", "/404")):
            self.assertEqual(leer(pagina).count('data-goatcounter="https://metalero.goatcounter.com/count"'), 1)
            self.assertIn(f'data-goatcounter-settings="{{&quot;path&quot;: &quot;{medida}&quot;}}"', leer(pagina))
        self.assertEqual(leer(ruta).count('data-goatcounter-click="agendar/hellripper-2027-01-20"'), 2)
        self.assertIn('data-goatcounter-click="whatsapp/hellripper-2027-01-20"', leer(ruta))
        self.assertIn("sin cookies", leer("fuentes/index.html"))


if __name__ == "__main__":
    unittest.main()
