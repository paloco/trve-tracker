"""Consulta las fuentes y deja data/eventos.json al día."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import revision
from .config import buscar_recinto, guardar_json, leer_json, recintos, toml
from .fechas import ahora, sumar
from .fuentes import chargola, puntoticket, resistance, webzines
from .red import traer
from .unir import cartelera

ESTRUCTURADAS = {"Chargola": chargola.buscar, "The Resistance": resistance.buscar, "Puntoticket": puntoticket.buscar}


def desde_manual():
    salida = []
    for t in toml("manual.toml").get("tocata", []):
        t = dict(t)
        lugar = t.pop("recinto", None)
        clave = lugar if lugar in recintos() else buscar_recinto(lugar or "")
        salida.append({**t, "tipo": "manual", "fuente": t.get("fuente", "trve-tracker"), "fecha": str(t["fecha"]),
                       "recinto": clave, "recinto_texto": lugar, "metal": True})
    return salida


def corregir(eventos):
    por_id = {c["id"]: c for c in toml("manual.toml").get("correccion", [])}
    for e in eventos:
        for k, v in por_id.get(e["id"], {}).items():
            if k == "recinto":
                e["recinto"], e["recinto_texto"] = (v, recintos()[v]["nombre"]) if v in recintos() else (None, v)
            elif k != "id":
                e[k] = str(v) if k == "fecha" else v
    return eventos


def ejecutar(traer=traer, hoy=None, sin=(), paginas=1):
    """`sin` permite apagar fuentes por nombre. Una fuente caída nunca vacía la cartelera."""
    hoy = hoy or ahora().date().isoformat()
    informe = leer_json("informe.json", {"fuentes": {}})
    notas = {u: n for u, n in leer_json("notas.json", {}).items() if not n["fechas"] or max(n["fechas"]) >= sumar(hoy, -30)}
    estado, hallazgos, caidas = {}, [], set()

    def probar(nombre, tarea):
        try:
            return nombre, tarea(), None
        except Exception as e:  # noqa: BLE001 - cualquier falla de una fuente se informa y se sigue
            return nombre, None, f"{type(e).__name__}: {e}"

    tareas = {n: (lambda f=f: f(traer)) for n, f in ESTRUCTURADAS.items() if n not in sin}
    tareas |= {n: (lambda n=n, z=z: webzines.buscar_zine(n, z, traer, notas, paginas)) for n, z in webzines.zines().items() if n not in sin}
    with ThreadPoolExecutor(6) as ex:
        resultados = list(ex.map(lambda t: probar(*t), tareas.items()))

    for nombre, dato, error in resultados:
        antes = informe["fuentes"].get(nombre, {})
        cuantos = len(dato) if isinstance(dato, list) else dato
        if error is None and nombre in ESTRUCTURADAS and cuantos < antes.get("habitual", 0) / 2:
            error = f"trajo {cuantos} shows y lo habitual son {antes['habitual']}"
        if error:
            caidas.add(nombre)
            estado[nombre] = {**antes, "error": error}
            continue
        estado[nombre] = {"cantidad": cuantos, "habitual": cuantos, "ultima_vez": hoy, "error": None}
        if nombre in ESTRUCTURADAS:
            hallazgos += dato

    candidatos = revision.leer()
    hallazgos += desde_manual() + revision.aprobados(candidatos)
    ok = {
        "estructuradas": set(ESTRUCTURADAS) - caidas - set(sin), "caidas": caidas & set(ESTRUCTURADAS),
        "notas": set(webzines.zines()) - set(sin),
    }
    previos = leer_json("eventos.json", [])
    ahora_iso = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    eventos, dudosos, sueltas, avisos = cartelera(hallazgos, notas, previos, hoy, ok, ahora_iso)
    revision.fecha_real_de_anuncio(eventos, candidatos, hoy)
    corregir(eventos)
    candidatos = revision.actualizar(candidatos, dudosos, sueltas, hoy, eventos)

    guardar_json("eventos.json", eventos)
    guardar_json("notas.json", dict(sorted(notas.items())))
    guardar_json("informe.json", {
        "actualizado": hoy if len(caidas) < len(tareas) else informe.get("actualizado"),
        "fuentes": estado, "avisos": avisos,
    })
    revision.guardar(candidatos)
    return {"eventos": eventos, "candidatos": candidatos, "estado": estado, "avisos": avisos, "hoy": hoy}
