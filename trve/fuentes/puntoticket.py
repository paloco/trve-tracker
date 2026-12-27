"""Puntoticket: listado público con género. De lo que es metal se lee además la ficha, con hora y precio."""
import html
import re
from datetime import date

from ..config import bandas_en, buscar_recinto
from ..fechas import MESES, _mismo_largo, buscar_fechas
from ..texto import plano, sin_html

URL = "https://www.puntoticket.com/todos"


def leer(pagina, hoy=None):
    hoy, salida, vistos = hoy or date.today(), [], set()
    for art in re.findall(r"<article\b.*?</article>", pagina, re.S):
        href = re.search(r'<a href="([^"]+)"', art)
        titulo = re.search(r'<h3 title="([^"]*)"', art)
        desc = re.search(r'<p class="descripcion">(.*?)</p>', art, re.S)
        fecha = re.search(r'<p class="fecha">(.*?)</p>', art, re.S)
        if not (href and titulo and desc and fecha):
            continue
        nombre = html.unescape(titulo[1]).strip()
        lugar, _, genero = sin_html(desc[1]).replace("\n", " ").rpartition("/")
        metal = "metal" in plano(genero)
        if not metal and not bandas_en(nombre):
            continue
        url = re.sub(r"^/", "https://www.puntoticket.com/", href[1])
        for f, *_ in buscar_fechas(sin_html(fecha[1]), hoy):
            if (url, f) in vistos:
                continue
            vistos.add((url, f))
            salida.append({
                "fuente": "Puntoticket", "tipo": "ficha", "url": url, "entradas": url,
                "nombre": nombre, "fecha": f, "metal": metal,
                "recinto": buscar_recinto(lugar), "recinto_texto": lugar.strip(),
            })
    return salida


def _hora(texto, fecha):
    """Solo la hora pegada a la fecha del show: la página también trae las de preventas."""
    anio, mes, dia = fecha.split("-")
    palabras = rf"{int(dia)} (?:de )?{MESES[int(mes) - 1]}(?: (?:de(?:l)? )?{anio})?"
    t = _mismo_largo(texto)
    for escrita in (rf"(?:lun|mar|mie|jue|vie|sab|dom)\. {palabras}", rf"{dia}-{mes}-{anio}", palabras):
        for m in re.finditer(rf"\b{escrita}[ /|,–-]{{1,4}}(?:a las )?(\d\d:\d\d)\b", t):
            antes = t[max(0, m.start() - 14):m.start()]
            if "15:00" <= m[1] < "23:30" and not re.search(r"\b(hasta|desde|al|inicia|comienza)( el)?( \w+)? $", antes):
                return m[1]
    return None


def _precio(texto):
    """El total más barato, con cargo incluido. Sin preventas ni ubicaciones con requisitos."""
    totales, n = [], r"\$ ?(\d[\d.]*\d)"
    monto = lambda s: int(s.replace(".", ""))  # noqa: E731
    # Con una tabla de preventa y otra de venta general, vale la segunda.
    if general := re.search(r"venta general (sectores? precio cargo total.*)", texto, re.I):
        texto = general[1]
    if re.search(r"precio cargo total", texto, re.I):
        for lugar, a, b, c in re.findall(rf"([^$]*){n} {n} {n}", texto):
            if monto(a) + monto(b) == monto(c) and "ruedas" not in lugar.lower():
                totales.append(monto(c))
    elif tabla := re.search(r"sector precio (.*?) precio total incluye cargo", texto, re.I):
        totales = [monto(p) for lugar, p in re.findall(rf"([^$]*){n}", tabla[1]) if "ruedas" not in lugar.lower()]
    return min((x for x in totales if x > 0), default=None)


def leer_ficha(pagina, fecha):
    texto = re.sub(r"\s+", " ", sin_html(re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", pagina)))
    precio = _precio(texto)
    # El precio ya es el total, así que no corresponde avisar "+ cargo".
    return {"hora": _hora(texto, fecha), "precio": precio, **({"cargo": False} if precio else {})}


def buscar(traer):
    pagina = traer(URL)
    if "<article" not in pagina:
        raise ValueError("el listado de Puntoticket cambió de formato")
    hallazgos, fichas = leer(pagina), {}
    for h in hallazgos:
        if h["url"] not in fichas:
            try:
                fichas[h["url"]] = traer(h["url"])
            except Exception:  # noqa: BLE001 - sin la ficha igual sirven fecha y lugar
                fichas[h["url"]] = ""
        h.update(leer_ficha(fichas[h["url"]], h["fecha"]))
    return hallazgos
