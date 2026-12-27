"""Completa país, identificador y link para escuchar con MusicBrainz (datos abiertos, CC0).

Ante la duda no elige: es peor mostrar la banda equivocada que no mostrar nada.
"""
import json
import re
import time
import urllib.error
from urllib.parse import urlencode

from . import config
from .red import _abrir
from .texto import pegado

METAL = re.compile(r"metal|hardcore|thrash|doom|stoner|sludge|grind|core\b|hard rock|crust|drone|grunge")
MB = "https://musicbrainz.org/ws/2/"


def consultar(ruta, intentos=6, **q):
    q["fmt"] = "json"
    for i in range(intentos):
        try:
            r = json.loads(_abrir(f"{MB}{ruta}?{urlencode(q)}", {"Accept": "application/json"}))
            time.sleep(1.2)
            return r
        except (urllib.error.URLError, TimeoutError):
            if i == intentos - 1:
                raise
            time.sleep(2 * (i + 1))


def elegir(nombre, artistas, pais=None):
    """El único artista que calza en nombre y suena a metal, o None."""
    iguales = [a for a in artistas if pegado(nombre) in {pegado(a["name"]), *(pegado(x["name"]) for x in a.get("aliases", []))}]
    if pais:
        iguales = [a for a in iguales if a.get("country") == pais]
    if len(iguales) == 1 and (pais or iguales[0].get("score", 0) >= 95):
        return iguales[0]
    duros = [a for a in iguales if METAL.search(" ".join([a.get("disambiguation", ""), *(t["name"] for t in a.get("tags", []))]).lower())]
    return duros[0] if len(duros) == 1 else None


def escuchar(relaciones):
    links = [r["url"]["resource"] for r in relaciones if not r.get("ended")]
    for patron in (r"\.bandcamp\.com", r"open\.spotify\.com/artist", r"youtube\.com/(channel|user|@)"):
        for link in links:
            if re.search(patron, link):
                return link
    return None


def completar():
    auto = config.leer_json("bandas-auto.json", {})
    for nombre, d in config.toml("bandas.toml")["bandas"].items():
        d = {} if isinstance(d, str) else d
        fijo = d.get("mbid")  # Escrito a mano: se busca justo ese artista.
        if (nombre in auto and fijo in (None, auto[nombre].get("mbid"))) or "fest" in nombre.lower():
            continue
        try:
            mbid = fijo or (elegir(nombre, consultar("artist", query=f'artist:"{nombre}"', limit=15).get("artists", []), d.get("pais")) or {}).get("id")
            datos = {}
            if mbid:
                a = consultar(f"artist/{mbid}", inc="url-rels")
                datos = {k: v for k, v in (("mbid", mbid), ("pais", a.get("country")), ("escuchar", escuchar(a.get("relations", [])))) if v}
        except Exception as e:  # noqa: BLE001 - se reintenta en la próxima corrida
            print("  después:", nombre, type(e).__name__)
            continue
        auto[nombre] = datos
        config.guardar_json("bandas-auto.json", dict(sorted(auto.items())))
        print(f"  {nombre}: {datos or 'sin certeza, queda vacío'}", flush=True)
    config.bandas.cache_clear()
