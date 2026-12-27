"""Consultas a la web: lentas, identificadas y respetando robots.txt."""
import os
import time
import urllib.error
import urllib.request
import urllib.robotparser
from hashlib import sha1
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

AGENTE = "trve-tracker/1.0 (cartelera de conciertos sin fines de lucro; una visita al dia)"
PAUSA = 1.5  # segundos entre consultas a un mismo sitio
_ultimo, _robots, _candados, _candado = {}, {}, {}, Lock()


class NoPermitido(Exception):
    pass


def _abrir(url, cabeceras=None, tope=4_000_000):
    pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE, **(cabeceras or {})})
    with urllib.request.urlopen(pedido, timeout=20) as r:
        return r.read(tope).decode(r.headers.get_content_charset() or "utf-8", "replace")


def _reglas(url):
    p = urlsplit(url)
    sitio = f"{p.scheme}://{p.netloc}"
    if sitio not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(_abrir(sitio + "/robots.txt").splitlines())
        except urllib.error.HTTPError as e:
            # Sin robots.txt (404) todo está permitido; 401/403 es un no.
            rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        _robots[sitio] = rp
    return _robots[sitio]


def traer(url, cabeceras=None):
    """Descarga una página. Con TRVE_CACHE=carpeta reutiliza lo ya bajado (desarrollo)."""
    cache = os.environ.get("TRVE_CACHE")
    archivo = Path(cache) / sha1(url.encode()).hexdigest() if cache else None
    if archivo and archivo.exists():
        return archivo.read_text(encoding="utf-8")
    host = urlsplit(url).netloc
    with _candado:
        candado = _candados.setdefault(host, Lock())
    with candado:
        reglas = _reglas(url)
        if not reglas.can_fetch(AGENTE, url):
            raise NoPermitido(url)
        pausa = max(PAUSA, float(reglas.crawl_delay(AGENTE) or 0))
        espera = _ultimo.get(host, 0) + pausa - time.monotonic()
        if espera > 0:
            time.sleep(espera)
        try:
            texto = _abrir(url, cabeceras)
        finally:
            _ultimo[host] = time.monotonic()
    if archivo:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(texto, encoding="utf-8")
    return texto
