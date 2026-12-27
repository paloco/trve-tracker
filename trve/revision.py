"""data/por-revisar.toml: lo que el robot no se atreve a publicar solo."""
import json
from urllib.parse import urlsplit

from .config import DATA, en_santiago, recintos, toml
from .texto import parecidos, slug

CABECERA = """# Shows por revisar. Cambia estado a "aprobado" o "descartado"; el robot respeta tu decisión.
# Antes de aprobar puedes corregir nombre, fecha, recinto o estilo.
# También puedes revisarlos uno por uno con: python3 -m trve revisar

"""
CAMPOS = ("clave", "estado", "nombre", "fecha", "recinto", "estilo", "precio", "entradas", "motivo", "visto", "links")


def leer():
    return {c["clave"]: c for c in toml("por-revisar.toml").get("candidato", [])}


def _valor(v):
    # Los textos y listas de JSON son TOML válido.
    return json.dumps(v, ensure_ascii=False)


def guardar(candidatos):
    orden = {"pendiente": 0, "aprobado": 1, "descartado": 2}
    bloques = []
    for c in sorted(candidatos.values(), key=lambda c: (orden.get(c["estado"], 0), c["fecha"], c["clave"])):
        bloques.append("[[candidato]]\n" + "".join(f"{k} = {_valor(c[k])}\n" for k in CAMPOS if c.get(k) not in (None, "", [])))
    (DATA / "por-revisar.toml").write_text(CABECERA + "\n".join(bloques), encoding="utf-8")
    toml.cache_clear()


def _medio(url):
    """Nombre del webzine o fuente a la que pertenece un link."""
    sitios = {"The Resistance": "theresistance.cl", "Chargola": "chargola.cl", "Puntoticket": "puntoticket.com",
              **{n: urlsplit(z["sitio"]).netloc for n, z in toml("webzines.toml").items()}}
    dominio = urlsplit(url).netloc.removeprefix("www.")
    return next((n for n, s in sitios.items() if s.removeprefix("www.") == dominio), dominio)


def aprobados(candidatos):
    salida = []
    for c in candidatos.values():
        if c["estado"] == "aprobado":
            conocido = c.get("recinto") in recintos()
            salida.append({
                "fuente": "revisión", "tipo": "aprobado", "url": None, "nombre": c["nombre"], "fecha": str(c["fecha"]),
                "recinto": c["recinto"] if conocido else None, "recinto_texto": None if conocido else c.get("recinto"),
                "estilo": c.get("estilo"), "precio": c.get("precio"), "entradas": c.get("entradas"),
                "creditos": [(_medio(u), u) for u in c.get("links", [])],
            })
    return salida


def fecha_real_de_anuncio(eventos, candidatos, hoy):
    """Pasar de "por revisar" a publicado no convierte a un show en recién anunciado."""
    for e in eventos:
        if e["anunciado"] != hoy or any(f.get("publicado") for f in e["fuentes"]):
            continue
        for c in candidatos.values():
            if str(c["fecha"]) == e["fecha"] and parecidos(e["titulo"], c["nombre"]):
                e["anunciado"] = str(c["visto"]) if c.get("visto") else None


def actualizar(candidatos, dudosos, notas_sueltas, hoy, ya_publicados):
    """Suma candidatos nuevos sin tocar lo ya decidido, y bota los que pasaron."""
    from .fuentes.webzines import como_candidato

    def ya_salio(c):
        """Pendiente que se resolvió solo, por ejemplo al sumar la banda a bandas.toml."""
        return c["estado"] == "pendiente" and any(e["fecha"] == str(c["fecha"]) and parecidos(e["titulo"], c["nombre"]) for e in ya_publicados)

    vivos = {k: c for k, c in candidatos.items() if str(c["fecha"]) >= hoy and not ya_salio(c)}

    def proponer(nombre, h, motivo, links):
        if any(str(c["fecha"]) == h["fecha"] and (c.get("recinto") == (h.get("recinto") or h.get("recinto_texto")) or set(links) & set(c.get("links", [])))
               for c in vivos.values()):
            return
        clave = f"{slug(nombre)}-{h['fecha']}"
        vivos.setdefault(clave, {
            "clave": clave, "estado": "pendiente", "nombre": nombre, "fecha": h["fecha"],
            "recinto": h.get("recinto") or h.get("recinto_texto"), "estilo": h.get("estilo"), "precio": h.get("precio"),
            "entradas": h.get("entradas"), "motivo": motivo, "visto": hoy, "links": links,
        })

    for g in dudosos:
        h = {k: next((x[k] for x in g if x.get(k)), None) for k in ("fecha", "recinto", "recinto_texto", "precio", "entradas")}
        proponer(g[0]["nombre"], h, "No reconozco a la banda: ¿es metal o cercano?", [x["url"] for x in g if x.get("url")])
    for url, n in notas_sueltas.items():
        h = como_candidato(url, n, hoy)
        if h and en_santiago(h["recinto"]) and not any(e["fecha"] == h["fecha"] and e["recinto"] == h["recinto"] for e in ya_publicados):
            proponer(h["nombre"], h, f"Solo aparece en una nota de {n['fuente']}", [url])
    return vivos
