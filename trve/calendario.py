"""Archivos .ics y links de Google Calendar."""
from datetime import timedelta
from urllib.parse import urlencode

from .config import recintos
from .fechas import a_utc, sumar

DURACION = timedelta(hours=4)  # Ninguna fuente confiable dice a qué hora termina.
HORA_TIPO = {"puertas": "Puertas", "empieza": "Empieza", "publicada": "Hora publicada"}
ESTADOS = {
    "agotado": "Entradas agotadas según la fuente.", "reprogramado": "Show reprogramado: esta es la fecha nueva.",
    "cancelado": "CANCELADO.", "por_confirmar": "Por confirmar.",
}


def nombre_completo(ev):
    return " + ".join([ev["titulo"], *ev["con"]])


def lugar(ev):
    r = recintos().get(ev["recinto"] or "", {})
    partes = [ev["recinto_texto"], r.get("direccion"), r.get("comuna")]
    return ", ".join(p for p in partes if p) + ", Santiago de Chile"


def detalle(ev, url):
    lineas = [ev["estilo"].capitalize()]
    if ev["aviso"] or ev["estado"] in ESTADOS:
        lineas.append(ev["aviso"] or ESTADOS[ev["estado"]])
    lineas.append(f"{HORA_TIPO[ev['hora_tipo']]}: {ev['hora']}. La hora de término es estimada." if ev["hora"] else "Hora por confirmar.")
    lineas += [f"{x['hora']} {x['banda']}" for x in ev["horarios"]]
    if ev["entradas"]:
        lineas.append(f"Entradas: {ev['entradas']}")
    lineas.append(f"Revisa que nada haya cambiado antes de salir: {url}")
    return "\n".join(lineas)


def _marcas(ev):
    if not ev["hora"]:
        return ev["fecha"].replace("-", ""), sumar(ev["fecha"], 1).replace("-", "")
    ini = a_utc(ev["fecha"], ev["hora"])
    return ini.strftime("%Y%m%dT%H%M%SZ"), (ini + DURACION).strftime("%Y%m%dT%H%M%SZ")


def google(ev, url):
    ini, fin = _marcas(ev)
    return "https://calendar.google.com/calendar/render?" + urlencode({
        "action": "TEMPLATE", "text": nombre_completo(ev), "dates": f"{ini}/{fin}", "ctz": "America/Santiago",
        "location": lugar(ev), "details": detalle(ev, url),
    })


def _esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _plegar(linea):
    """RFC 5545: máximo 75 bytes por línea, sin cortar una letra por la mitad."""
    trozos, actual, largo = [], "", 0
    for c in linea:
        n = len(c.encode())
        if largo + n > 73:
            trozos.append(actual)
            actual, largo = "", 0
        actual, largo = actual + c, largo + n
    return "\r\n ".join([*trozos, actual])


def _evento(ev, url, alarmas):
    ini, fin = _marcas(ev)
    dia = "" if ev["hora"] else ";VALUE=DATE"
    prefijo = "CANCELADO: " if ev["estado"] == "cancelado" else ""
    lineas = [
        "BEGIN:VEVENT", f"UID:{ev['id']}@trve-tracker", f"DTSTAMP:{ev['modificado']}", f"LAST-MODIFIED:{ev['modificado']}",
        f"SEQUENCE:{ev['secuencia']}", f"DTSTART{dia}:{ini}", f"DTEND{dia}:{fin}",
        f"SUMMARY:{_esc(prefijo + nombre_completo(ev))}", f"LOCATION:{_esc(lugar(ev))}",
        f"DESCRIPTION:{_esc(detalle(ev, url))}", f"URL:{url}",
        "STATUS:" + {"cancelado": "CANCELLED", "por_confirmar": "TENTATIVE"}.get(ev["estado"], "CONFIRMED"),
        *(["TRANSP:TRANSPARENT"] if not ev["hora"] else []),
    ]
    if alarmas and ev["estado"] != "cancelado":
        for cuando, texto in (("-P7D", "En una semana"), ("-PT6H" if ev["hora"] else "PT10H", "Hoy")):
            lineas += ["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:{cuando}", f"DESCRIPTION:{_esc(f'{texto}: {nombre_completo(ev)}')}", "END:VALARM"]
    return [*lineas, "END:VEVENT"]


def ics(eventos, url_de, nombre=None):
    """Un .ics. Con `nombre` es el calendario para suscribirse; sin él, un evento suelto con alarmas."""
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//trve-tracker//Cartelera//ES", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    if nombre:
        lineas += [f"X-WR-CALNAME:{_esc(nombre)}", "X-WR-TIMEZONE:America/Santiago", "REFRESH-INTERVAL;VALUE=DURATION:PT12H", "X-PUBLISHED-TTL:PT12H"]
    for ev in eventos:
        lineas += _evento(ev, url_de(ev), alarmas=not nombre)
    return "\r\n".join(_plegar(l) for l in [*lineas, "END:VCALENDAR"]) + "\r\n"
