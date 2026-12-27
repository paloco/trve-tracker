"""Escribe el sitio en sitio/. HTML a mano con la biblioteca estándar."""
import os
import shutil
from calendar import monthrange
from datetime import date
from html import escape
from itertools import groupby
from urllib.parse import quote, quote_plus

from . import calendario
from .config import RAIZ, bandas, leer_json, recintos, toml
from .fechas import DIAS_CORTOS, MESES, ahora, corto, dias_entre, humano, sumar
from .fuentes import webzines
from .setlists import bandas_del_show, link_busqueda
from .texto import plano
from .unir import DIAS_NUEVO, es_nuevo

SITIO = RAIZ / "sitio"
LEMA = "Cartelera metalera de Santiago. Agenda y anda."
SELLOS = {"agotado": "Agotado", "reprogramado": "Reprogramado", "cancelado": "Cancelado", "por_confirmar": "Por confirmar"}
MEDIOS = {
    "The Resistance": ("https://www.theresistance.cl/", "Webzine chileno. Mantiene a mano un calendario de conciertos que es la columna vertebral de esta cartelera. Vayan a leerlos."),
    "Chargola": ("https://chargola.cl/", "Productora detrás de buena parte de los shows de metal de la ciudad."),
    "Puntoticket": ("https://www.puntoticket.com/", "Ticketera. De su listado público tomamos lo que dice metal."),
}


def e(s):
    return escape(str(s or ""), quote=True)


def base():
    url = os.environ.get("TRVE_URL") or toml("sitio.toml").get("url") or "http://localhost:8666/"
    return url.rstrip("/") + "/"


def url_de(ev):
    return f"{base()}concierto/{ev['id']}/"


def plata(n):
    return "$" + f"{n:,}".replace(",", ".")


def pagina(titulo, cuerpo, raiz, descripcion=LEMA, ruta="", clase=""):
    abs_ = base()
    return f"""<!doctype html>
<html lang="es-CL">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{e(abs_ + ruta)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="trve-tracker">
<meta property="og:locale" content="es_CL">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(abs_ + ruta)}">
<meta property="og:image" content="{e(abs_)}estatico/compartir.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{raiz}estatico/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="text/calendar" title="Cartelera trve-tracker" href="{raiz}trve.ics">
<link rel="stylesheet" href="{raiz}estatico/estilo.css">
<script src="{raiz}estatico/modo.js"></script>
<script src="{raiz}estatico/maluli.js" defer></script>
<script src="{raiz}estatico/app.js" defer></script>
</head>
<body class="{clase}">
{cuerpo}
</body>
</html>
"""


def modos():
    return """<div class="modos" role="group" aria-label="Cómo se ve el sitio" hidden>
<button type="button" data-modo="normal" aria-pressed="true">Normal</button>
<button type="button" data-modo="trve" aria-pressed="false">Trve</button>
<button type="button" data-modo="maluli" aria-pressed="false">Maluli</button>
</div>"""


def suscribir():
    webcal = base().replace("https://", "webcal://").replace("http://", "webcal://") + "trve.ics"
    return f"""<details class="menu izq"><summary class="boton">Suscribir mi calendario</summary><div>
<a href="https://calendar.google.com/calendar/render?cid={quote_plus(webcal)}" target="_blank" rel="noopener">Google Calendar</a>
<a href="{e(webcal)}">Apple, Outlook y otros</a>
<button type="button" data-copiar="{e(base())}trve.ics" hidden>Copiar la dirección</button>
<p>Toda la cartelera en tu calendario. Los shows nuevos, los cambios y las cancelaciones llegan solos, cuando tu app refresque.</p>
</div></details>"""


def cabeza(raiz, portada=False):
    marca = f'<h1 class="marca">trve-tracker</h1>' if portada else f'<a class="marca" href="{raiz}">trve-tracker</a>'
    return f"""<header class="cabeza"><div class="ancho">
<a class="logo" href="{raiz or './'}"><img src="{raiz}estatico/logo.svg" width="240" height="250" alt="Inicio: bot de brazos cruzados con polera de TRVE"></a>
{marca}
<p class="lema">{LEMA}</p>
</div></header>
<div class="ancho barra">{suscribir()}{modos()}</div>"""


def pie(raiz, informe):
    formulario = toml("sitio.toml").get("formulario")
    falta = f'<p><a href="{e(formulario)}" target="_blank" rel="noopener">¿Falta una tocata? Avísanos</a>. No hay que crear cuenta ni ser trve.</p>' if formulario else ""
    dia = informe.get("actualizado")
    return f"""<footer class="pie"><div class="ancho">
{falta}
<p>Los datos salen de medios, productoras y ticketeras que hacen la pega de verdad: <a href="{raiz}fuentes/">conócelos aquí</a>.</p>
<p>Actualizado el {humano(dia) if dia else "día del juicio"}. Confirma siempre en la ticketera antes de comprar.</p>
</div></footer>
<button type="button" class="salir">No entiendo niuna wea</button>"""


def _hora(ev):
    if not ev["hora"]:
        return "hora por confirmar"
    return {"puertas": "puertas ", "empieza": "empieza ", "publicada": ""}[ev["hora_tipo"]] + ev["hora"]


def _precio(ev):
    if not ev["precio"]:
        return None
    return f"desde {plata(ev['precio'])}" + (" + cargo" if ev["cargo"] else "")


def _lugar(ev):
    r = recintos().get(ev["recinto"] or "", {})
    return ev["recinto_texto"] + (f", {r['comuna']}" if r.get("comuna") else "")


def sellos(ev, hoy):
    s = []
    if ev["estado"] in SELLOS:
        s.append(f'<span class="sello fuerte">{SELLOS[ev["estado"]]}</span>')
    if es_nuevo(ev, hoy):
        s.append(f'<span class="sello" data-nuevo-hasta="{sumar(ev["anunciado"], DIAS_NUEVO)}">Nuevo</span>')
    if ev["local"]:
        s.append('<span class="sello">Tocata local</span>')
    return f'<p class="sellos">{"".join(s)}</p>' if s else ""


def menu_agendar(ev, raiz):
    if ev["estado"] == "cancelado":
        return ""
    return f"""<details class="menu agendar"><summary class="boton" aria-label="Agendar {e(ev['titulo'])}">Agendar</summary><div>
<a href="{e(calendario.google(ev, url_de(ev)))}" target="_blank" rel="noopener">Google Calendar</a>
<a href="{raiz}cal/{ev['id']}.ics" download>Apple, Outlook y otros (.ics)</a>
<p>Es una copia: si el show cambia, no se actualiza sola. Para eso, suscribe tu calendario.</p>
</div></details>"""


def boton_entradas(ev):
    if not ev["entradas"] or ev["estado"] == "cancelado":
        return ""
    return f'<a class="boton" href="{e(ev["entradas"])}" target="_blank" rel="noopener" aria-label="Entradas para {e(ev["titulo"])}">Entradas</a>'


def link_escuchar(nombre):
    return bandas().get(nombre, {}).get("escuchar") or "https://www.youtube.com/results?search_query=" + quote_plus(nombre + " band")


def _escuchar(ev):
    nombres = ev["bandas"][:4] or [ev["titulo"]]
    return " · ".join(f'<a href="{e(link_escuchar(n))}" target="_blank" rel="noopener">{e(n)}</a>' for n in nombres)


def _fuentes(ev):
    vistos, partes = set(), []
    for f in ev["fuentes"]:
        if f["nombre"] not in vistos:
            vistos.add(f["nombre"])
            partes.append(f'<a href="{e(f["url"])}" target="_blank" rel="noopener">{e(f["nombre"])}</a>')
    return ", ".join(partes)


def ficha(ev, raiz, completa=False):
    r = recintos().get(ev["recinto"] or "", {})
    mapa = "https://www.google.com/maps/search/?api=1&query=" + quote(calendario.lugar(ev))
    donde = ", ".join(x for x in (r.get("direccion"), r.get("comuna")) if x)
    compartir = f"{calendario.nombre_completo(ev)}, {humano(ev['fecha'])}, {ev['recinto_texto']}. {url_de(ev)}"
    filas = [
        ("Escuchar", _escuchar(ev)),
        ("Dónde", f'{e(donde or ev["recinto_texto"])} (<a href="{e(mapa)}" target="_blank" rel="noopener">mapa</a>)'),
        ("Metro", e(r.get("metro"))),
        ("Edad", e(ev["edad"])),
        ("Horarios", "<ul>" + "".join(f"<li>{e(x['hora'])} {e(x['banda'])}</li>" for x in ev["horarios"]) + "</ul>" if ev["horarios"] else ""),
        ("Setlists", "" if completa else f'<a href="{raiz}concierto/{ev["id"]}/#setlists">Qué han tocado antes</a>'),
        ("Compartir", f'<a href="https://wa.me/?text={quote(compartir)}" target="_blank" rel="noopener">Mandar por WhatsApp</a>'),
        ("Lo vimos en", _fuentes(ev)),
    ]
    return '<dl class="ficha">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in filas if v) + "</dl>"


def _titulo(ev):
    # Dos bandas grandes van juntas; los carteles largos muestran el resto abajo.
    if len(ev["con"]) == 1 and plano(ev["con"][0]) != "bandas nacionales":
        return f"{ev['titulo']} + {ev['con'][0]}", ev["bajada"]
    resto = "con " + ", ".join(ev["con"]) if ev["con"] else None
    return ev["titulo"], resto or ev["bajada"]


def _filtrable(ev):
    """Lo que app.js necesita para filtrar un show, en cualquiera de las vistas."""
    titulo, bajada = _titulo(ev)
    buscable = plano(" ".join([titulo, bajada or "", ev["estilo"], _lugar(ev), *ev["bandas"]]))
    return f'data-fecha="{ev["fecha"]}" data-local="{int(ev["local"])}" data-texto="{e(buscable)}"'


def fila(ev, hoy, raiz=""):
    anio, mes, dia = ev["fecha"].split("-")
    titulo, bajada = _titulo(ev)
    datos = [f'<span class="estilo">{e(ev["estilo"].capitalize())}</span>', e(_lugar(ev)), e(_hora(ev)), e(_precio(ev))]
    semana = DIAS_CORTOS[date.fromisoformat(ev["fecha"]).weekday()]
    return f"""<li class="show {ev['estado']}" {_filtrable(ev)}>
<time class="dia" datetime="{ev['fecha']}{'T' + ev['hora'] if ev['hora'] else ''}"><span>{semana}</span><b>{int(dia)}</b><span>{MESES[int(mes) - 1][:3].upper()}</span></time>
<div class="info">{sellos(ev, hoy)}<h3><a href="{raiz}concierto/{ev['id']}/">{e(titulo)}</a></h3>
{f'<p class="con">{e(bajada)}</p>' if bajada else ''}<p class="datos">{' · '.join(x for x in datos if x)}</p>
{f'<p class="datos"><strong>{e(ev["aviso"])}</strong></p>' if ev['aviso'] else ''}</div>
<div class="acciones">{menu_agendar(ev, raiz)}{boton_entradas(ev)}</div>
<details class="mas"><summary>Más info<span class="oculto"> de {e(ev['titulo'])}</span></summary>{ficha(ev, raiz)}</details>
</li>"""


def controles(vista, raiz=""):
    """Pestañas y filtros: los mismos en la lista y en el calendario."""
    pestanas = "".join(
        f'<a href="{ruta}" data-vista aria-current="{"page" if nombre == vista else "false"}">{nombre}</a>'
        for nombre, ruta in (("Lista", raiz or "./"), ("Calendario", f"{raiz}calendario/")))
    return f"""<nav class="ancho vistas" aria-label="Vistas de la cartelera">{pestanas}</nav>
<div class="filtros" hidden><div class="ancho" role="group" aria-label="Filtrar conciertos">
<button type="button" class="chip" data-filtro="todo" aria-pressed="true">Todo</button>
<button type="button" class="chip" data-filtro="finde" aria-pressed="false">Este finde</button>
<button type="button" class="chip" data-filtro="nuevo" aria-pressed="false">Recién anunciados</button>
<button type="button" class="chip" data-filtro="local" aria-pressed="false">Tocatas locales</button>
<label class="oculto" for="buscar">Buscar banda, estilo o recinto</label>
<input class="buscar" id="buscar" type="search" placeholder="Banda, estilo o recinto">
</div></div>"""


def aviso_viejo(informe):
    return f"""<p class="ancho viejo" data-actualizado="{informe.get('actualizado') or ''}" hidden>Ojo: esta cartelera lleva días sin actualizarse. Revisa la ticketera antes de salir.</p>"""


def texto_cambio(c):
    if c["campo"] == "estado":
        return SELLOS.get(c["despues"], "confirmado de nuevo").lower()
    antes, despues = (corto(c["antes"]), corto(c["despues"])) if c["campo"] == "fecha" else (c["antes"], c["despues"])
    return f"cambió de {antes} a {despues}"


def franja_cambios(eventos, hoy):
    filas = []
    for ev in eventos:
        recientes = [c for c in ev["cambios"] if dias_entre(c["dia"], hoy) <= 14]
        if recientes:
            filas.append(f'<li><a href="concierto/{ev["id"]}/">{e(calendario.nombre_completo(ev))}</a>: {e("; ".join(map(texto_cambio, recientes)))}.</li>')
    return f'<section class="ancho"><div class="ojo"><h2>Ojo, cambió</h2><ul>{"".join(filas)}</ul></div></section>' if filas else ""


def portada(eventos, informe, hoy):
    bloques = []
    for (anio, mes), grupo in groupby(eventos, key=lambda x: x["fecha"].split("-")[:2]) if eventos else []:
        bloques.append(f'<section class="bloque"><h2 class="mes">{MESES[int(mes) - 1]} {anio}</h2><ol class="shows">{"".join(fila(x, hoy) for x in grupo)}</ol></section>')
    return pagina("trve-tracker: conciertos de metal en Santiago", f"""{cabeza("", True)}
{controles("Lista")}
{franja_cambios(eventos, hoy)}
{aviso_viejo(informe)}
<main class="ancho">{"".join(bloques)}
<p class="vacio" role="status" {'hidden' if eventos else ''}>No hay nada en cartelera. Raro. Vuelve mañana.</p></main>
{pie("", informe)}""", "", f"{len(eventos)} conciertos de metal por venir en Santiago, con entradas y botón para agendar.")


def casilla(fecha, shows, hoy, raiz):
    """Un día del calendario. En el celular solo se ve el número: al tocarlo aparecen sus shows."""
    dia = date.fromisoformat(fecha)
    columna = f' style="grid-column-start: {dia.weekday() + 1}"' if dia.day == 1 else ""
    numero = f'<time datetime="{fecha}">{dia.day}</time>'
    if not shows:
        return f'<li class="casilla" data-dia="{fecha}"{columna}>{numero}</li>'
    toques = []
    for ev in shows:
        marcas = [f"<b>{SELLOS[ev['estado']]}</b>"] if ev["estado"] in SELLOS else []
        if es_nuevo(ev, hoy):
            marcas.append(f'<b data-nuevo-hasta="{sumar(ev["anunciado"], DIAS_NUEVO)}">Nuevo</b>')
        toques.append(f"""<li class="toque {ev['estado']}" {_filtrable(ev)}><a href="{raiz}concierto/{ev['id']}/">{e(_titulo(ev)[0])}</a>
<span>{e(ev['recinto_texto'])}{', ' + ev['hora'] if ev['hora'] else ''}</span>{''.join(marcas)}</li>""")
    return f"""<li class="casilla con-shows" data-dia="{fecha}"{columna}>{numero}
<button type="button" class="abrir" aria-expanded="false" aria-label="Ver los shows del {corto(fecha)}">{dia.day}</button>
<div class="toques"><p>{humano(fecha).capitalize()}</p><ul>{''.join(toques)}</ul></div></li>"""


def pagina_calendario(eventos, informe, hoy):
    raiz, bloques = "../", []
    semana = "".join(f"<span>{d.capitalize()}</span>" for d in DIAS_CORTOS)
    por_dia = {f: list(g) for f, g in groupby(eventos, key=lambda x: x["fecha"])}
    for anio_mes in sorted({f[:7] for f in por_dia}):
        anio, mes = map(int, anio_mes.split("-"))
        fechas = [f"{anio_mes}-{d:02d}" for d in range(1, monthrange(anio, mes)[1] + 1)]
        bloques.append(f"""<section class="bloque"><h2 class="mes">{MESES[mes - 1]} {anio}</h2>
<div class="semana" aria-hidden="true">{semana}</div><ol class="grilla">{"".join(casilla(f, por_dia.get(f), hoy, raiz) for f in fechas)}</ol></section>""")
    return pagina("Calendario de conciertos de metal en Santiago | trve-tracker", f"""{cabeza(raiz)}
{controles("Calendario", raiz)}
{aviso_viejo(informe)}
<main class="ancho calendario"><h1 class="oculto">Calendario de conciertos</h1>{"".join(bloques)}
<p class="vacio" role="status" {'hidden' if eventos else ''}>No hay nada en cartelera. Raro. Vuelve mañana.</p></main>
{pie(raiz, informe)}""", raiz, "Todos los conciertos de metal por venir en Santiago, mes a mes.", "calendario/")


def bloque_setlists(ev, guardados, hoy):
    nombres = bandas_del_show(ev)
    pasado, partes = ev["fecha"] < hoy, []

    def uno(s, etiqueta=""):
        lugar = ", ".join(x for x in (s["recinto"], s["ciudad"], s["pais"]) if x)
        canciones = "".join(f"<li>{e(c)}</li>" for c in s["canciones"])
        return f"""<div class="setlist"><p><strong>{etiqueta}{humano(s['fecha'])}</strong>, {e(lugar)}</p>
<details><summary>Ver setlist (spoiler): {len(s['canciones'])} temas</summary><ol>{canciones}</ol></details>
<p>Fuente: <a href="{e(s['url'])}" target="_blank">este setlist en setlist.fm</a></p></div>"""

    for b in nombres:
        g = guardados.get(b)
        if not g or not (g["recientes"] or g["chile"]):
            continue
        titulo = f"<h3>{e(b)}</h3>" if len(nombres) > 1 else ""
        esta_noche = [s for s in [*g["recientes"], g["chile"]] if s and s["fecha"] == ev["fecha"] and s["codigo"] == "CL"]
        if pasado and esta_noche:
            partes.append(titulo + uno(esta_noche[0], "Esta noche: "))
            continue
        urls = {s["url"] for s in g["recientes"]}
        chile = uno(g["chile"], "Su última vez en Chile: ") if g["chile"] and g["chile"]["url"] not in urls else ""
        partes.append(titulo + "".join(map(uno, g["recientes"])) + chile)
    if not partes:
        quien = nombres[0] if nombres else (ev["bandas"] or [ev["titulo"]])[0]
        frase = "Nadie ha subido un setlist todavía. Anota tú el próximo:" if nombres and nombres[0] in guardados else "Mira qué han tocado antes:"
        partes = [f'<p>{frase} <a href="{e(link_busqueda(quien))}" target="_blank">{e(quien)} en setlist.fm</a>.</p>']
    return f'<h2 class="seccion" id="setlists">{"Qué tocaron" if pasado else "Setlists anteriores"}</h2>{"".join(partes)}'


def pagina_concierto(ev, guardados, informe, hoy):
    raiz = "../../"
    titulo, bajada = _titulo(ev)
    datos = " · ".join(x for x in (e(ev["estilo"].capitalize()), e(_precio(ev)) if ev["fecha"] >= hoy else "") if x)
    botones = f'<div class="acciones">{menu_agendar(ev, raiz)}{boton_entradas(ev)}</div>' if ev["fecha"] >= hoy else ""
    cuerpo = f"""{cabeza(raiz)}
<main class="ancho"><a class="volver" href="{raiz}">Volver a la cartelera</a>
<article class="grande show-unico {ev['estado']}" data-fecha="{ev['fecha']}">{sellos(ev, hoy)}
<h1>{e(titulo)}</h1>{f'<p class="con">{e(bajada)}</p>' if bajada else ''}
<p class="cuando">{humano(ev['fecha']).capitalize()}, {e(_hora(ev))}<br>{e(_lugar(ev))}</p>
<p class="datos">{datos}</p>
{f'<p class="aviso">{e(ev["aviso"])}</p>' if ev['aviso'] else ''}{botones}
{ficha(ev, raiz, completa=True)}
{bloque_setlists(ev, guardados, hoy)}</article></main>
{pie(raiz, informe)}"""
    desc = f"{humano(ev['fecha']).capitalize()}, {_hora(ev)}. {_lugar(ev)}. {ev['estilo'].capitalize()}."
    return pagina(f"{titulo} en {ev['recinto_texto']}, {corto(ev['fecha'])} | trve-tracker", cuerpo, raiz, desc, f"concierto/{ev['id']}/")


def pagina_fuentes(eventos, informe):
    def cuantos(nombre):
        n = sum(any(f["nombre"] == nombre for f in ev["fuentes"]) for ev in eventos)
        return f" Sale en {n} de los shows publicados." if n > 1 else ""

    def item(n, url, texto):
        return f'<li><a href="{e(url)}" target="_blank" rel="noopener"><strong>{e(n)}</strong></a>. {e(texto)}{cuantos(n)}</li>'

    medios = "".join(item(n, z["sitio"], z["tocata"]) for n, z in webzines.zines().items())
    propios = "".join(item(n, u, t) for n, (u, t) in MEDIOS.items())
    formulario = toml("sitio.toml").get("formulario")
    contacto = f' <a href="{e(formulario)}" target="_blank" rel="noopener">Escríbenos por aquí</a> y lo vemos.' if formulario else ""
    return pagina("Fuentes | trve-tracker", f"""{cabeza("../")}
<main class="ancho prosa"><a class="volver" href="../">Volver a la cartelera</a>
<h1>Los que hacen la pega</h1>
<p>Aquí no descubrimos ningún concierto. Lo hacen estos medios, productoras y ticketeras; nosotros juntamos fecha, lugar y precio, y enlazamos a cada uno. No copiamos sus textos, fotos ni flyers. Si algo te sirvió, anda a leerlos a ellos.</p>
<h2>De dónde sale la cartelera</h2><ul>{propios}</ul>
<h2>Webzines y radios</h2><ul>{medios}</ul>
<h2>Datos abiertos</h2><ul>
<li><a href="https://www.setlist.fm/" target="_blank">setlist.fm</a>. Los setlists, subidos por gente que anota en vez de grabar.</li>
<li><a href="https://musicbrainz.org/" target="_blank" rel="noopener">MusicBrainz</a>. Para no confundir a una banda con otra que se llama igual.</li>
<li><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>. Direcciones y metro, © sus colaboradores.</li></ul>
<h2>Cómo funciona</h2>
<p>Un robot pasa una vez al día. Cuando dos fuentes dan fechas distintas, el show queda "Por confirmar" y te decimos quién dice qué. Lo que no sabemos, no lo inventamos.</p>
<p>¿Eres de uno de estos medios y quieres corregir algo o salir de la lista?{contacto or " Avísanos y lo hacemos."}</p>
<p>Tipografías: Anton y UnifrakturMaguntia, con licencia SIL Open Font.</p></main>
{pie("../", informe)}""", "../", "Los medios, productoras y ticketeras de donde salen los datos de trve-tracker.", "fuentes/")


def ejecutar(hoy=None):
    hoy = hoy or ahora().date().isoformat()
    todos, informe, guardados = leer_json("eventos.json", []), leer_json("informe.json", {}), leer_json("setlists.json", {})
    vienen = [x for x in todos if x["fecha"] >= hoy]
    if SITIO.exists():
        shutil.rmtree(SITIO)
    (SITIO / "cal").mkdir(parents=True)
    shutil.copytree(RAIZ / "estatico", SITIO / "estatico")

    def escribir(ruta, texto):
        destino = SITIO / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="")

    escribir("index.html", portada(vienen, informe, hoy))
    escribir("calendario/index.html", pagina_calendario(vienen, informe, hoy))
    escribir("fuentes/index.html", pagina_fuentes(vienen, informe))
    for ev in todos:
        escribir(f"concierto/{ev['id']}/index.html", pagina_concierto(ev, guardados, informe, hoy))
        escribir(f"cal/{ev['id']}.ics", calendario.ics([ev], url_de))
    # Lo pasado sigue un mes en la suscripción, para que no se borre recién vivido.
    escribir("trve.ics", calendario.ics([x for x in todos if x["fecha"] >= sumar(hoy, -30)], url_de, "trve-tracker: metal en Santiago"))
    escribir("404.html", pagina("404 | trve-tracker", f"""{cabeza(base())}<main class="ancho prosa"><h1>Esta página se disolvió por diferencias musicales</h1>
<p><a href="{e(base())}">Volver a la cartelera</a></p></main>{pie(base(), informe)}""", base()))
    escribir(".nojekyll", "")
    return f"{len(vienen)} conciertos en sitio/index.html"
