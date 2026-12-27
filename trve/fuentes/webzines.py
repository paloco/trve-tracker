"""Webzines: del RSS y sus notas se guardan hechos (fecha, lugar, precio) y el link.

El texto de las notas nunca se guarda ni se publica.
"""
import re
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime

from ..config import bandas_en, buscar_recinto, en_santiago, toml
from ..fechas import SANTIAGO, buscar_fechas, dia_calza
from ..texto import plano, sin_html

CONTENIDO = "{http://purl.org/rss/1.0/modules/content/}encoded"
DE_SHOW = re.compile(
    r"\b(chile|santiago|concierto|conciertos|tocata|show|gira|debut\w*|regresa\w*|vuelve\w*|vuelva|llega\w*|fecha|fechas"
    r"|fest|festival|cartel|cartelera|entradas|sala|teatro|club|arena|cancela\w*|reprograma\w*|posterga\w*|eventos)\b"
)
NO_ES_ANUNCIO = re.compile(r"\b(review|resena|cronica|galeria|photo|live review|entrevista|obituario|fallece|muere)\b")


def leer_rss(xml):
    salida = []
    for i in ET.fromstring(xml.strip()).iter("item"):
        titulo, url = (i.findtext("title") or "").strip(), (i.findtext("link") or "").strip()
        if not titulo or not url:
            continue
        try:
            publicado = parsedate_to_datetime(i.findtext("pubDate")).astimezone(SANTIAGO).date().isoformat()
        except (TypeError, ValueError):
            continue
        salida.append({
            "titulo": sin_html(titulo).replace("\n", " "), "url": url, "publicado": publicado,
            "categorias": [plano(c.text) for c in i.findall("category") if c.text],
            "contenido": i.findtext(CONTENIDO),
        })
    return salida


def interesa(item, zine):
    t = plano(item["titulo"])
    todo = " ".join([t, *item["categorias"]])
    if NO_ES_ANUNCIO.search(todo) or not DE_SHOW.search(todo):
        return False
    return not zine.get("generalista") or bool(re.search(r"\w*(metal|hardcore|thrash|doom|grindcore|stoner)\w*", todo)) \
        or bool(bandas_en(item["titulo"]))


def cuerpo(pagina):
    """Texto de la nota, sin menús ni notas relacionadas."""
    articulos = re.findall(r"<article\b.*?</article>", pagina, re.S)
    con_titulo = [a for a in articulos if re.search(r"<h1\b", a)]
    m = re.search(r"<h1\b.*", pagina, re.S)
    texto = sin_html(con_titulo[0] if con_titulo else m[0] if m else max(articulos, key=len, default=pagina))
    # Lo que sigue a estos títulos son comentarios u otras notas. Al principio puede haber
    # botones con el mismo texto, por eso se exige que ya haya pasado algo de cuerpo.
    fin = re.compile(r"\n(?:Tags:|Relacionad|Related|Deja un comentario|\d+ Comentarios|Comentarios|Te puede interesar)").search(texto, 500)
    return texto[: fin.start() if fin else 9000][:9000]


def extraer(texto, publicado):
    """Hechos de una nota. Lo que no se menciona, no aparece."""
    p, pub = plano(texto), date.fromisoformat(publicado)
    fechas = buscar_fechas(texto, pub)
    hechos = {"fechas": sorted({f for f, *_ in fechas}), "recintos": []}
    malos = sorted({f for f, _, d in fechas if not dia_calza(f, d)})
    if malos:
        hechos["dia_no_calza"] = malos
    for linea in re.split(r"[\n.;]", texto):
        r = buscar_recinto(linea)
        if r and r not in hechos["recintos"]:
            hechos["recintos"].append(r)
    precios = [int(x.replace(".", "")) for x in re.findall(r"\$\s?(\d{1,3}(?:\.\d{3})+)", texto)]
    if [x for x in precios if x >= 2000]:
        hechos["precio"] = min(x for x in precios if x >= 2000)
    if re.search(r"sin (cargos?|costo) (por|de) servicio", p):
        hechos["cargo"] = False
    elif re.search(r"(mas|\+|no incluyen?) (el )?cargos? (por|de) servicio", p):
        hechos["cargo"] = True
    if re.search(r"(mayores de 18|solo mayores|\b18 anos\b)", p) and not re.search(r"todo publico", p):
        hechos["edad"] = "+18"
    elif "todo publico" in p:
        hechos["edad"] = "Todo público"
    puertas = re.search(r"(?:puertas|apertura|convocatoria|acceso)[^\n]{0,40}?\b([012]?\d)[:.]([0-5]\d)", texto, re.I)
    if puertas:
        hechos["puertas"] = f"{int(puertas[1]):02d}:{puertas[2]}"
    else:
        horas = {f"{int(h):02d}:{m}" for h, m in re.findall(r"\b([012]?\d):([0-5]\d)\s*(?:horas|hrs|h\b)", texto, re.I) if 15 <= int(h) < 24}  # más temprano suele ser la apertura de la preventa
        if len(horas) == 1:
            hechos["hora"] = horas.pop()
    bloques = re.findall(r"^\W*([^\n:()]{2,40}?)\s*\(\s*([012]?\d):([0-5]\d)\s*(?:hrs?\.?|horas)?\s*\)", texto, re.M)
    if len(bloques) >= 2:
        hechos["horarios"] = [{"banda": b.strip(), "hora": f"{int(h):02d}:{m}"} for b, h, m in bloques]
    link = re.search(r"https?://(?:www\.)?(?:passline\.com/eventos/|puntoticket\.com/|ticketplus\.cl/events/|ticketmaster\.cl/event/)[\w/-]+", texto)
    if link:
        hechos["entradas"] = link[0]
    if re.search(r"\b(cancel(a|ado|ada|acion)|suspend(e|ido|ida))\b", p[:600]):
        hechos["cancelado"] = True
    return hechos


def _limpiar_titulo(t):
    return re.sub(r"^(cartelera|eventos?|nacional|noticias?|internacional)\s*[|:]\s*", "", t, flags=re.I).strip()


def buscar_zine(nombre, zine, traer, notas, paginas=1):
    """Actualiza `notas` (url -> hechos). Cada nota se visita una sola vez."""
    items, tope = [], 12 * paginas
    for rss in zine["rss"]:
        items += leer_rss(traer(rss))
        for n in range(2, min(paginas, zine.get("paginas", 99)) + 1):
            try:
                items += leer_rss(traer(f"{rss}?paged={n}"))
            except (OSError, ET.ParseError):
                break
    if not items:
        raise ValueError("RSS vacío")
    for i in [i for i in items if i["url"] not in notas and interesa(i, zine)][:tope]:
        contenido = i["contenido"]
        links = " ".join(re.findall(r'href="([^"]+)"', contenido or ""))
        if not contenido or len(contenido) < 600:
            pagina = traer(i["url"])
            contenido, links = None, " ".join(re.findall(r'href="(https?://[^"]*(?:passline\.com/eventos/|puntoticket\.com/evento)[^"]*)"', pagina))
        texto = sin_html(contenido) if contenido else cuerpo(pagina)
        notas[i["url"]] = {
            "fuente": nombre, "titulo": _limpiar_titulo(i["titulo"]), "publicado": i["publicado"],
            "metal": any(re.search(r"metal|hardcore|thrash|hxc", c) for c in i["categorias"]) or zine.get("solo_metal", False),
            **extraer(texto + "\n" + links, i["publicado"]),
        }
    return len(items)


def como_candidato(url, n, hoy):
    """Una nota sobre un show que nadie más tiene, si es inequívoca."""
    futuras = [f for f in n["fechas"] if f >= hoy]
    aqui = [r for r in n["recintos"] if en_santiago(r)]
    if len(futuras) != 1 or len(aqui) != 1 or len(n["recintos"]) != 1:
        return None
    return {
        "fuente": n["fuente"], "tipo": "nota", "url": url, "nombre": n["titulo"], "fecha": futuras[0],
        "recinto": aqui[0], "publicado": n["publicado"], "metal": n["metal"],
        "precio": n.get("precio"), "entradas": n.get("entradas"),
    }


def zines():
    return toml("webzines.toml")
