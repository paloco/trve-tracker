"""The Resistance: calendario hecho a mano por el webzine."""
import re
from datetime import date

from ..config import buscar_recinto
from ..texto import plano, sin_html

URL = "https://www.theresistance.cl/p/proximos-conciertos.html"


def leer(pagina):
    salida = []
    for li in re.findall(r"<li>(\s*\d\d/\d\d/20\d\d.*?)</li>", pagina, re.S):
        link = re.search(r'href=[\'"]([^\'"]+)', li)
        partes = [p.strip() for p in sin_html(li).replace("\n", " ").split("|")]
        if len(partes) < 4:
            continue
        cuando, nombre, lugar, ciudad, *resto = partes
        d, m, a = map(int, cuando[:10].split("/"))
        nota = link and re.sub(r"^/", "https://www.theresistance.cl/", link[1])
        publicado = nota and re.search(r"/(20\d\d)/(\d\d)/", nota)
        estado = plano(" ".join(resto))
        salida.append({
            "fuente": "The Resistance", "tipo": "agenda", "url": nota or URL,
            "nombre": nombre, "fecha": date(a, m, d).isoformat(),
            "recinto": buscar_recinto(lugar), "recinto_texto": lugar, "ciudad": ciudad,
            "publicado": f"{publicado[1]}-{publicado[2]}-01" if publicado else None,
            "estado": next((v for k, v in (("cancel", "cancelado"), ("agotad", "agotado"), ("reprogram", "reprogramado"),
                                          ("posterg", "por_confirmar"), ("suspend", "por_confirmar")) if k in estado), None),
        })
    return salida


def buscar(traer):
    return leer(traer(URL))
