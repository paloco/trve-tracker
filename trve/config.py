"""Lectura de los archivos que se editan a mano en data/."""
import json
import tomllib
from functools import lru_cache
from pathlib import Path

from .texto import contiene, pegado, plano

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"


@lru_cache
def toml(nombre):
    ruta = DATA / nombre
    return tomllib.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def leer_json(nombre, defecto):
    ruta = DATA / nombre
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def guardar_json(nombre, datos):
    ruta = DATA / nombre
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(ruta)


def recintos():
    return toml("recintos.toml")


def buscar_recinto(texto):
    """Primer recinto conocido que se menciona: (clave, posición) o None.

    Gana el alias más largo, para que 'Bar RBX' no se lea como 'RBX'.
    """
    t = f" {plano(texto)} "
    mejor = None
    for clave, r in recintos().items():
        for alias in [r["nombre"], *r.get("alias", [])]:
            p = t.find(f" {plano(alias)} ")
            if p >= 0 and (mejor is None or len(plano(alias)) > mejor[2]):
                mejor = (clave, p, len(plano(alias)))
    return mejor and mejor[0]


def en_santiago(clave):
    return bool(clave) and recintos()[clave].get("santiago", True)


@lru_cache
def bandas():
    """Banda -> datos. Lo escrito a mano manda sobre lo automático."""
    auto = leer_json("bandas-auto.json", {})
    salida = {}
    for nombre, d in toml("bandas.toml").get("bandas", {}).items():
        datos = {"estilo": d} if isinstance(d, str) else dict(d)
        salida[nombre] = {"nombre": nombre, **auto.get(nombre, {}), **datos}
    return salida


def bandas_en(texto):
    """Bandas conocidas mencionadas en un título, en orden de aparición."""
    t = plano(texto)
    halladas = []
    for nombre, d in bandas().items():
        for alias in [nombre, *d.get("alias", [])]:
            if contiene(t, alias):
                halladas.append((f" {t} ".find(f" {plano(alias)} "), -len(alias), d))
                break
    halladas.sort(key=lambda x: x[:2])
    # Descarta nombres incluidos en otro más largo (Rhapsody / Rhapsody of Fire).
    nombres = [plano(d["nombre"]) for *_, d in halladas]
    return [d for *_, d in halladas if not any(plano(d["nombre"]) != n and contiene(n, d["nombre"]) for n in nombres)]


def excluida(nombre):
    p = pegado(nombre)
    return any(pegado(x) in p for x in toml("bandas.toml").get("excluir", []))
