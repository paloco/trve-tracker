"""python3 -m trve [actualizar | revisar | setlists | bandas | generar | servir | todo]"""
import argparse
import sys


def actualizar(args):
    from .actualizar import ejecutar
    r = ejecutar(sin=args.sin, paginas=args.paginas)
    vienen = [e for e in r["eventos"] if e["fecha"] >= r["hoy"]]
    pendientes = sum(c["estado"] == "pendiente" for c in r["candidatos"].values())
    print(f"{len(vienen)} conciertos por venir, {pendientes} por revisar")
    for n, e in r["estado"].items():
        print(f"  {'FALLA' if e['error'] else 'ok   '} {n}: {e['error'] or e['cantidad']}")
    for a in r["avisos"]:
        print("  ojo:", a)
    if all(e["error"] for e in r["estado"].values()):
        sys.exit("Ninguna fuente respondió: se conservan los datos anteriores.")


def revisar(args):
    from . import revision
    candidatos = revision.leer()
    pendientes = [c for c in candidatos.values() if c["estado"] == "pendiente"]
    print(f"{len(pendientes)} por revisar.  [s] sí, va   [n] no va   [Enter] después   [q] salir\n")
    for c in pendientes:
        print(f"{c['fecha']}  {c['nombre']}  @ {c.get('recinto') or '?'}\n  {c['motivo']}")
        for link in c.get("links", []):
            print("  ", link)
        r = input("  ¿Va? ").strip().lower()
        if r == "q":
            break
        if r == "s":
            c["estado"] = "aprobado"
            c["estilo"] = input("  Estilo (Enter = metal): ").strip() or c.get("estilo") or "metal"
        elif r == "n":
            c["estado"] = "descartado"
    revision.guardar(candidatos)
    print("Guardado. Ahora corre: python3 -m trve actualizar && python3 -m trve generar")


def setlists(args):
    from .setlists import ejecutar
    print(ejecutar())


def bandas(args):
    from .bandas import completar
    completar()


def generar(args):
    from .generar import ejecutar
    print(ejecutar())


def servir(args):
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from .config import RAIZ
    print(f"http://localhost:{args.puerto}  (Ctrl+C para parar)")
    ThreadingHTTPServer(("127.0.0.1", args.puerto), partial(SimpleHTTPRequestHandler, directory=RAIZ / "sitio")).serve_forever()


def todo(args):
    for paso in (actualizar, setlists, generar):
        paso(args)


ORDENES = {f.__name__: f for f in (actualizar, revisar, setlists, bandas, generar, servir, todo)}
p = argparse.ArgumentParser(prog="python3 -m trve", description="Cartelera metalera de Santiago.")
p.add_argument("orden", choices=ORDENES)
p.add_argument("--sin", action="append", default=[], metavar="FUENTE", help="apaga una fuente por esta vez")
p.add_argument("--paginas", type=int, default=1, help="cuántas páginas de cada RSS leer (más de 1: carga histórica)")
p.add_argument("--puerto", type=int, default=8666)
args = p.parse_args()
ORDENES[args.orden](args)
