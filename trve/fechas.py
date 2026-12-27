"""Fechas y horas. Todo termina en hora de Santiago."""
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .texto import plano

SANTIAGO = ZoneInfo("America/Santiago")
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
MESES_CORTOS = "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()
DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()
DIAS_CORTOS = "LUN MAR MIÉ JUE VIE SÁB DOM".split()


def ahora():
    return datetime.now(SANTIAGO)


def desde_iso(s):
    """ISO con zona -> (fecha, hora) de Santiago.

    Chargola mezcla horas en UTC con horas locales. Sin esta conversión,
    Lacuna Coil (17 de abril, 20:00) queda el 18 a las 00:00.
    """
    d = datetime.fromisoformat(s)
    if d.tzinfo:
        d = d.astimezone(SANTIAGO)
    return d.date().isoformat(), d.strftime("%H:%M")


def a_utc(fecha, hora):
    d = datetime.fromisoformat(f"{fecha}T{hora}").replace(tzinfo=SANTIAGO)
    return d.astimezone(timezone.utc)


def buscar_fechas(texto, publicado):
    """Fechas escritas en español dentro de un texto, sin las ya pasadas.

    Si falta el año se usa la próxima vez que ocurre ese día desde la
    publicación. Devuelve [(iso, posición, día de la semana escrito o None)].
    """
    t = _mismo_largo(texto)
    patron = (
        r"(?:\b(lunes|martes|miercoles|jueves|viernes|sabado|domingo)\s+)?"
        r"\b(\d{1,2})\s+de\s+(" + "|".join(MESES + ["setiembre"]) + r")\b(?:,?\s+(?:de\s+|del\s+)?(20\d\d))?"
    )
    salida = []
    for m in re.finditer(patron, t):
        mes = 9 if m[3] == "setiembre" else MESES.index(m[3]) + 1
        anio = int(m[4]) if m[4] else publicado.year
        try:
            d = date(anio, mes, int(m[2]))
            if not m[4] and d < publicado:
                d = date(anio + 1, mes, int(m[2]))
                if (d - publicado).days > 300:
                    continue  # "desde el 18 de diciembre", publicado el 19: ya pasó.
        except ValueError:
            continue
        if d >= publicado:
            salida.append((d.isoformat(), m.start(), m[1]))
    return salida


def dia_calza(iso, dia_escrito):
    """False si la nota dice 'martes' y la fecha cae miércoles."""
    return not dia_escrito or plano(DIAS[date.fromisoformat(iso).weekday()]) == dia_escrito


def _mismo_largo(s):
    """Minúsculas y sin tildes, conservando las posiciones del original."""
    return s.lower().translate(str.maketrans("áéíóúüñ\xa0", "aeiouun "))


def humano(iso):
    d = date.fromisoformat(iso)
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def corto(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]}"


def dias_entre(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def sumar(iso, dias):
    return (date.fromisoformat(iso) + timedelta(days=dias)).isoformat()
