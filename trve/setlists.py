"""Setlists anteriores desde la API de setlist.fm (gratis para uso no comercial).

La clave va en la variable SETLISTFM_API_KEY. Sin ella el sitio se genera igual.
"""
import json
import os
import time
import urllib.error
from datetime import datetime
from urllib.parse import quote, urlencode

from .config import bandas, guardar_json, leer_json
from .fechas import ahora, dias_entre
from .red import _abrir

API = "https://api.setlist.fm/rest/1.0/"
MAXIMO = 150  # consultas por corrida


def limpiar(s):
    """Deja solo hechos del show. No se guarda quién subió el setlist."""
    canciones = [c["name"] for parte in (s.get("sets") or {}).get("set", []) for c in parte.get("song", []) if c.get("name") and not c.get("tape")]
    ciudad = (s.get("venue") or {}).get("city") or {}
    return {
        "fecha": datetime.strptime(s["eventDate"], "%d-%m-%Y").date().isoformat(),
        "recinto": (s.get("venue") or {}).get("name"), "ciudad": ciudad.get("name"),
        "pais": (ciudad.get("country") or {}).get("name"), "codigo": (ciudad.get("country") or {}).get("code"),
        "gira": (s.get("tour") or {}).get("name"), "url": s["url"], "canciones": canciones,
    }


def resumir(recientes, en_chile, hoy):
    """Los 3 últimos con canciones y el de la última visita a Chile."""
    utiles = sorted((x for x in map(limpiar, recientes) if x["canciones"] and x["fecha"] <= hoy), key=lambda x: x["fecha"], reverse=True)
    chile = sorted((x for x in map(limpiar, en_chile) if x["canciones"] and x["fecha"] <= hoy), key=lambda x: x["fecha"], reverse=True)
    return {"recientes": utiles[:3], "chile": chile[0] if chile else None}


def sin_ajenos(setlists, banda):
    """Descarta los que setlist.fm atribuye a otra banda de la lista (Rhapsody / Rhapsody of Fire)."""
    propio = bandas()[banda]["mbid"]
    ajenos = {d["mbid"] for d in bandas().values() if d.get("mbid")} - {propio}
    return [s for s in setlists if (s.get("artist") or {}).get("mbid") not in ajenos]


def link_busqueda(banda):
    return "https://www.setlist.fm/search?query=" + quote(banda)


def bandas_del_show(ev):
    """La principal y hasta dos más, solo si sabemos con certeza cuáles son."""
    return [b for b in ev["bandas"][:3] if bandas().get(b, {}).get("mbid")]


def ejecutar(pedir=None, hoy=None):
    clave, hoy = os.environ.get("SETLISTFM_API_KEY"), hoy or ahora().date().isoformat()
    if pedir is None:
        if not clave:
            return "Setlists: sin SETLISTFM_API_KEY, se usan los guardados."

        def pedir(ruta, **q):
            time.sleep(.6)
            try:
                return json.loads(_abrir(API + ruta + "?" + urlencode(q), {"x-api-key": clave, "Accept": "application/json", "Accept-Language": "es"}))
            except urllib.error.HTTPError as e:
                if e.code == 404:  # Así responde cuando no hay setlists.
                    return {"setlist": []}
                raise

    guardados, consultas, fallas = leer_json("setlists.json", {}), 0, 0
    for ev in leer_json("eventos.json", []):
        falta = dias_entre(hoy, ev["fecha"])
        if falta < -14:
            continue
        for b in bandas_del_show(ev):
            edad = dias_entre(guardados[b]["consultado"], hoy) if b in guardados else 999
            if edad < (1 if abs(falta) <= 10 else 7) or consultas >= MAXIMO or fallas >= 3:
                continue
            mbid = bandas()[b]["mbid"]
            try:
                recientes = pedir(f"artist/{mbid}/setlists", p=1).get("setlist", [])
                chile = pedir("search/setlists", artistMbid=mbid, countryCode="CL", p=1).get("setlist", [])
                consultas += 2
                guardados[b] = {**resumir(sin_ajenos(recientes, b), sin_ajenos(chile, b), hoy), "consultado": hoy}
            except Exception as e:  # noqa: BLE001 - sin setlists el resto del sitio funciona igual
                fallas += 1
                print(f"  setlists de {b}: {type(e).__name__}")
    guardar_json("setlists.json", guardados)
    return f"Setlists: {consultas} consultas, {len(guardados)} bandas guardadas."
