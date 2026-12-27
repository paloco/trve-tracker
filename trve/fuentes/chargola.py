"""Chargola: productora. Cada show tiene una ficha schema.org/Event."""
import html
import json
import re

from ..config import buscar_recinto
from ..fechas import desde_iso

BASE = "https://chargola.cl"


def links(pagina):
    return sorted({BASE + x for x in re.findall(r'href="(/event/[a-z0-9-]+-\d+)"', pagina)})


def leer_ficha(pagina, url):
    for bloque in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", pagina, re.S):
        try:
            d = json.loads(bloque)
        except ValueError:
            continue
        if d.get("@type") != "Event":
            continue
        fecha, hora = desde_iso(d["startDate"])
        texto = html.unescape(d.get("description") or "")
        lugar = (d.get("location") or {}).get("name") or ""
        # El precio vigente viene como "Desde $32.000". "$0 CLP" es un dato vacío.
        m = re.search(r"\$\s?(\d[\d.]*)", texto)
        precio = int(m[1].replace(".", "")) if m else 0
        oferta = d.get("offers") or {}
        estado = {"EventCancelled": "cancelado", "EventPostponed": "por_confirmar", "EventRescheduled": "reprogramado"}
        return {
            "fuente": "Chargola", "tipo": "ficha", "url": url,
            "nombre": html.unescape(d["name"]).strip(), "fecha": fecha, "hora": hora,
            "recinto": buscar_recinto(lugar), "recinto_texto": lugar,
            "precio": precio or None,
            "entradas": oferta.get("url"),
            "estado": "agotado" if "SoldOut" in oferta.get("availability", "") else estado.get(d.get("eventStatus", "").split("/")[-1]),
            "edad": "Todo público" if re.search(r"todo público", texto, re.I) else None,
        }
    return None


def buscar(traer):
    urls = set(links(traer(BASE + "/")))
    if not urls:
        raise ValueError("la portada de Chargola no trae eventos")
    return [f for f in (leer_ficha(traer(u), u) for u in sorted(urls)) if f]
