"""Identificación de bandas en MusicBrainz."""
import unittest
from unittest.mock import patch

from trve import bandas, setlists


class Identificadores(unittest.TestCase):
    def correr(self, a_mano, auto):
        rutas = []

        def consultar(ruta, **q):
            rutas.append(ruta)
            return {"id": "nuevo", "country": "IT", "relations": []}

        with patch.object(bandas.config, "toml", return_value={"bandas": a_mano}), \
                patch.object(bandas.config, "leer_json", return_value=auto), \
                patch.object(bandas.config, "guardar_json"), \
                patch.object(bandas, "consultar", consultar), patch("builtins.print"):
            bandas.completar()
        return rutas, auto

    def test_el_mbid_a_mano_reemplaza_al_automatico(self):
        rutas, auto = self.correr({"Rhapsody": {"estilo": "power metal", "mbid": "nuevo"}},
                                  {"Rhapsody": {"mbid": "viejo", "pais": "IT", "escuchar": "https://de-la-otra"}})
        self.assertEqual(rutas, ["artist/nuevo"])
        self.assertEqual(auto["Rhapsody"], {"mbid": "nuevo", "pais": "IT"})

    def test_lo_ya_identificado_no_se_repite(self):
        rutas, _ = self.correr({"Epica": {"mbid": "x"}, "Clouds": "doom metal"}, {"Epica": {"mbid": "x"}, "Clouds": {}})
        self.assertEqual(rutas, [])

    def test_no_se_mezclan_setlists_de_otra_banda(self):
        lista = {"Rhapsody": {"mbid": "a"}, "Rhapsody of Fire": {"mbid": "b"}}
        propio, ajeno = {"artist": {"mbid": "a"}}, {"artist": {"mbid": "b"}}
        with patch.object(setlists, "bandas", return_value=lista):
            self.assertEqual(setlists.sin_ajenos([propio, ajeno], "Rhapsody"), [propio])


if __name__ == "__main__":
    unittest.main()
