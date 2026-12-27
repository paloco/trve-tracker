"""Junta lo que dicen las fuentes en una sola cartelera, sin perder la historia."""
import re

from .config import bandas_en, en_santiago, excluida, recintos
from .fechas import dias_entre, humano, sumar
from .texto import claves, contiene, parecidos, plano, slug

# Quién manda cuando dos fuentes dicen cosas distintas.
PRIORIDAD = {"manual": 0, "aprobado": 1, "ficha": 2, "agenda": 3, "nota": 4}
DIAS_NUEVO = 14


def separar_nombre(nombre):
    """'Fest: A + B' -> (Fest, None, [A, B]); 'Banda: Gira X' -> (Banda, 'Gira X', [])."""
    nombre = re.sub(r"\s+", " ", nombre).strip()
    cabeza, _, cola = nombre.partition(": ")
    if cola and "+" in cola:
        return cabeza, None, [x.strip() for x in cola.split("+")]
    if cola:
        return cabeza, cola, []
    partes = [x.strip() for x in re.split(r"\s+\+\s+", nombre)]
    return partes[0], None, partes[1:]


def _nombre_bonito(grupo):
    """El mejor nombre disponible. La agenda y lo manual ya vienen limpios."""
    for tipo in ("manual", "aprobado", "agenda"):
        for h in grupo:
            if h["tipo"] == tipo:
                return h["nombre"]
    crudo = min((h["nombre"] for h in grupo), key=len)
    conocidas = bandas_en(crudo)
    if conocidas and not re.search(r"\bfest", plano(crudo)):
        return " + ".join(b["nombre"] for b in conocidas)
    crudo = re.sub(r"\s+(en|vuelve a|llega a|regresa a)\s+(chile|santiago|teatro|sala|santander|club)\b.*$", "", crudo, flags=re.I)
    return crudo.title() if crudo.isupper() else crudo


def mismo_show(a, b):
    if a["fecha"] != b["fecha"]:
        return False
    if a.get("recinto") and a.get("recinto") == b.get("recinto"):
        return True
    return parecidos(a["nombre"], b["nombre"])


def agrupar(hallazgos):
    grupos = []
    for h in sorted(hallazgos, key=lambda h: PRIORIDAD[h["tipo"]]):
        for g in grupos:
            if any(mismo_show(h, x) for x in g):
                g.append(h)
                break
        else:
            grupos.append([h])
    return grupos


def _primero(grupo, campo):
    return next((h[campo] for h in grupo if h.get(campo) not in (None, "")), None)


def es_metal(grupo):
    """Entra sola si la banda es conocida, o si una fuente la clasifica como metal."""
    if any(h["tipo"] in ("manual", "aprobado") for h in grupo):
        return True
    if any(bandas_en(h["nombre"]) for h in grupo):
        return True
    # Una nota sola no basta: eso va a revisión.
    return any(h.get("metal") and h["tipo"] == "ficha" for h in grupo)


def armar(grupo):
    """Grupo de hallazgos -> evento."""
    nombre = _nombre_bonito(grupo)
    titulo, bajada, con = separar_nombre(nombre)
    conocidas = bandas_en(" + ".join([nombre, *(h["nombre"] for h in grupo if h["tipo"] != "nota")]))
    cabeza = bandas_en(titulo) or conocidas
    clave = _primero(grupo, "recinto")
    ev = {
        "titulo": titulo, "bajada": bajada, "con": con,
        "bandas": [b["nombre"] for b in conocidas],
        "fecha": grupo[0]["fecha"], "hora": _primero(grupo, "hora"), "hora_tipo": _primero(grupo, "hora_tipo") or "publicada",
        "recinto": clave, "recinto_texto": recintos()[clave]["nombre"] if clave else _primero(grupo, "recinto_texto") or "Recinto por confirmar",
        "estilo": _primero(grupo, "estilo") or (cabeza[0].get("estilo") if cabeza else None) or "metal",
        "local": bool(_primero(grupo, "local") or (cabeza and cabeza[0].get("pais") == "CL")),
        "precio": _primero(grupo, "precio"), "cargo": _primero(grupo, "cargo"), "edad": _primero(grupo, "edad"),
        "entradas": _primero(grupo, "entradas"), "horarios": _primero(grupo, "horarios") or [],
        "estado": _primero(grupo, "estado") or "confirmado", "aviso": None, "fuentes": [],
    }
    for h in grupo:
        _credito(ev, h["fuente"], h.get("url"), h.get("publicado"))
    # Quien vende sabe el precio de hoy; las demás fuentes suelen quedarse en la preventa.
    vende = next((h for h in grupo if h["fuente"] == "Puntoticket" and h.get("precio")), None)
    if vende and not any(h["tipo"] in ("manual", "aprobado") and h.get("precio") for h in grupo):
        ev["precio"], ev["cargo"] = vende["precio"], vende.get("cargo")
    for nombre, url in _primero(grupo, "creditos") or []:
        _credito(ev, nombre, url)
    return ev


def _credito(ev, nombre, url, publicado=None):
    if url and not any(f["nombre"] == nombre and f["url"] == url for f in ev["fuentes"]):
        ev["fuentes"].append({"nombre": nombre, "url": url, "publicado": publicado})


def _nota_habla_de(ev, nota):
    """La nota menciona a la banda en el título y la fecha del show, o fecha y recinto exactos."""
    if ev["fecha"] not in nota["fechas"]:
        return False
    nombres = [ev["titulo"], *ev["bandas"]]
    if any(contiene(nota["titulo"], n) for n in nombres if claves(n)):
        return True
    return len(nota["fechas"]) == 1 and ev["recinto"] in nota["recintos"] and bool(claves(nota["titulo"]) & claves(" ".join([ev["titulo"], *ev["con"]])))


def sumar_notas(eventos, notas, avisos):
    """Las notas dan crédito y completan lo que falta. Devuelve las que quedaron sueltas."""
    sueltas = {}
    for url, n in sorted(notas.items(), key=lambda x: x[1]["publicado"]):
        calzan = [e for e in eventos if _nota_habla_de(e, n)]
        for e in calzan:
            _credito(e, n["fuente"], url, n["publicado"])
            solo_este = len(calzan) == 1 and len(n["fechas"]) == 1
            if n.get("cancelado") and contiene(n["titulo"], e["titulo"]) and re.search(r"cancel|suspend", plano(n["titulo"])):
                e["aviso"] = f"{n['fuente']} informa que se cancela o suspende. Revísalo antes de ir."
                e["estado"] = "por_confirmar"
            if solo_este:
                if n.get("puertas") and e["hora_tipo"] == "publicada" and e["hora"] in (None, n["puertas"]):
                    e["hora"], e["hora_tipo"] = n["puertas"], "puertas"
                e["hora"] = e["hora"] or n.get("hora")
                for campo in ("precio", "edad", "entradas"):
                    e[campo] = e[campo] or n.get(campo)
                e["cargo"] = n["cargo"] if e["cargo"] is None and "cargo" in n else e["cargo"]
                e["horarios"] = e["horarios"] or n.get("horarios", [])
            for f in n.get("dia_no_calza", []):
                if f == e["fecha"]:
                    avisos.append(f"{n['fuente']} escribió mal el día de la semana de {e['titulo']} ({humano(f)}): {url}")
        if not calzan:
            sueltas[url] = n
    return sueltas


def detectar_conflictos(eventos, avisos):
    """Misma banda, fuentes distintas y fechas pegadas: alguien se equivocó."""
    fuera = set()
    for i, a in enumerate(eventos):
        for j, b in enumerate(eventos[i + 1:], i + 1):
            if not 0 < abs(dias_entre(a["fecha"], b["fecha"])) <= 3 or not parecidos(a["titulo"], b["titulo"]):
                continue
            fa, fb = ({f["nombre"] for f in x["fuentes"]} for x in (a, b))
            if fa & fb:
                continue  # Una misma fuente tiene ambas: son dos noches.
            gana, pierde, k = (a, b, j) if len(fa) >= len(fb) else (b, a, i)
            gana["estado"] = "por_confirmar"
            gana["aviso"] = f"Fecha por confirmar: {', '.join(sorted({f['nombre'] for f in pierde['fuentes']}))} dice {humano(pierde['fecha'])}."
            gana["fuentes"] += pierde["fuentes"]
            avisos.append(f"Fechas distintas para {gana['titulo']}: {gana['fecha']} y {pierde['fecha']}")
            fuera.add(k)
    return [e for i, e in enumerate(eventos) if i not in fuera]


VIGILADOS = {"fecha": "fecha", "recinto_texto": "recinto", "estado": "estado"}


def _es_el_mismo_de_antes(prev, ev):
    return prev["fecha"] == ev["fecha"] and (
        (prev["recinto"] and prev["recinto"] == ev["recinto"]) or parecidos(prev["titulo"], ev["titulo"]))


def con_historia(eventos, previos, hoy, fuentes_ok, ahora_iso):
    """Conserva identificadores, anota cambios y no borra lo que desaparece."""
    primera_carga = not previos
    libres = {p["id"]: p for p in previos}
    parejas = []
    for ev in eventos:
        prev = next((p for p in libres.values() if _es_el_mismo_de_antes(p, ev)), None)
        parejas.append([ev, libres.pop(prev["id"]) if prev else None])
    # Los que siguen sin pareja pueden ser shows que cambiaron de fecha.
    for par in parejas:
        if par[1] is None:
            prev = next((p for p in libres.values() if p["fecha"] >= hoy and parecidos(p["titulo"], par[0]["titulo"])
                         and abs(dias_entre(p["fecha"], par[0]["fecha"])) <= 400), None)
            if prev:
                par[1] = libres.pop(prev["id"])

    usados = {p["id"] for p in previos}
    salida = []
    for ev, prev in parejas:
        if prev is None:
            base = f"{slug(ev['titulo'])}-{ev['fecha']}"
            ev["id"], n = base, 2
            while ev["id"] in usados:
                ev["id"], n = f"{base}-{n}", n + 1
            usados.add(ev["id"])
            notas = [f["publicado"] for f in ev["fuentes"] if f.get("publicado")]
            ev["anunciado"] = min(notas) if notas else (None if primera_carga else hoy)
            ev.update(secuencia=0, modificado=ahora_iso, cambios=[], falta_desde=None)
        else:
            ev["id"], ev["cambios"], ev["falta_desde"] = prev["id"], list(prev["cambios"]), None
            notas = [f["publicado"] for f in ev["fuentes"] if f.get("publicado")]
            ev["anunciado"] = min([x for x in [prev.get("anunciado"), *notas] if x], default=None)
            # Los créditos y los datos ganados antes no se pierden si la nota sale del RSS.
            for f in prev["fuentes"]:
                if not f["url"] or f["nombre"] in fuentes_ok["notas"]:
                    _credito(ev, f["nombre"], f["url"], f.get("publicado"))
            for c in ("hora", "precio", "edad", "entradas", "horarios"):
                ev[c] = ev[c] or prev.get(c)
            ev["cargo"] = prev.get("cargo") if ev["cargo"] is None else ev["cargo"]
            nuevos = [{"dia": hoy, "campo": n, "antes": prev[c], "despues": ev[c]} for c, n in VIGILADOS.items()
                      if prev[c] != ev[c] and not (c == "estado" and "por_confirmar" in (prev[c], ev[c]))]
            if any(c["campo"] == "fecha" for c in nuevos) and ev["estado"] == "confirmado":
                ev["estado"] = "reprogramado"
            ev["cambios"] += nuevos
            igual = all(prev.get(c) == ev.get(c) for c in ("fecha", "hora", "recinto_texto", "estado", "titulo", "con", "entradas"))
            ev["secuencia"] = prev["secuencia"] + (0 if igual else 1)
            ev["modificado"] = prev["modificado"] if igual else ahora_iso
        salida.append(ev)

    for p in libres.values():
        p = dict(p)
        if p["fecha"] >= hoy and p["estado"] != "cancelado":
            estructuradas = {f["nombre"] for f in p["fuentes"]} & (fuentes_ok["estructuradas"] | fuentes_ok["caidas"])
            if not estructuradas & fuentes_ok["caidas"]:
                p["falta_desde"] = p.get("falta_desde") or hoy
                if dias_entre(p["falta_desde"], hoy) >= 2 and p["estado"] != "por_confirmar":
                    p.update(estado="por_confirmar", aviso="Ya no aparece en las fuentes donde lo vimos. Confírmalo antes de ir.",
                             secuencia=p["secuencia"] + 1, modificado=ahora_iso)
        salida.append(p)
    return sorted(salida, key=lambda e: (e["fecha"], e["hora"] or "99", e["titulo"]))


def es_nuevo(ev, hoy):
    return bool(ev.get("anunciado")) and sumar(ev["anunciado"], DIAS_NUEVO) >= hoy


def fuera_de_santiago(h):
    if h.get("recinto"):
        return not en_santiago(h["recinto"])
    if h.get("ciudad") and plano(h["ciudad"]) != "santiago":
        return True
    return bool(re.search(r"\ben (concepcion|valparaiso|vina|rancagua|la serena|temuco|antofagasta)\b", plano(h["nombre"])))


def cartelera(hallazgos, notas, previos, hoy, fuentes_ok, ahora_iso):
    """Todo junto. Devuelve (eventos, grupos por revisar, notas sueltas, avisos)."""
    avisos = []
    utiles = [h for h in hallazgos if h["fecha"] >= hoy and not fuera_de_santiago(h) and
              (h["tipo"] in ("manual", "aprobado") or not excluida(h["nombre"]))]
    grupos = agrupar(utiles)
    aceptados = [g for g in grupos if es_metal(g)]
    dudosos = [g for g in grupos if not es_metal(g)]
    # Una nota de un medio metalero que calza con un dudoso lo confirma.
    for g in list(dudosos):
        ev = armar(g)
        if any(n["metal"] and contiene(n["titulo"], ev["titulo"]) and ev["fecha"] in n["fechas"] for n in notas.values()):
            dudosos.remove(g)
            aceptados.append(g)
    eventos = detectar_conflictos([armar(g) for g in aceptados], avisos)
    sueltas = sumar_notas(eventos, notas, avisos)
    return con_historia(eventos, previos, hoy, fuentes_ok, ahora_iso), dudosos, sueltas, avisos


def hoy_iso():
    from .fechas import ahora
    return ahora().date().isoformat()

