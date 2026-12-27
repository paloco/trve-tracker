"""Limpieza y comparación de nombres."""
import html
import re
import unicodedata

# Palabras que aparecen en los títulos pero no identifican a la banda.
RUIDO = set(
    """a al de del la las el los en y e and the con por para su sus un una junto
    chile santiago concepcion valparaiso rancagua teatro sala club arena bar
    cariola caupolican coliseo rbx santander ambar metronomo blondie
    vuelve vuelva regresa regreso debut debuta debutara llega llegan llegara
    confirma confirman anuncia anuncian presenta presentara tour gira show
    concierto fecha fechas latin latam america world dia mas bandas nacionales
    nuestro pais entradas cartelera eventos evento nacional nuevo nueva""".split()
)


def plano(s):
    """Minúsculas, sin tildes ni signos."""
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("ß", "ss").replace("$", "s"))
    s = s.encode("ascii", "ignore").decode()
    s = re.sub(r"['`´]", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def pegado(s):
    return plano(s).replace(" ", "")


def claves(s):
    """Palabras que sí identifican a la banda."""
    return {p for p in plano(s).split() if p not in RUIDO and not re.fullmatch(r"20\d\d|.", p)}


def contiene(texto, nombre):
    """¿Aparece el nombre completo, como palabras enteras, dentro del texto?"""
    n = plano(nombre)
    return bool(n) and f" {n} " in f" {plano(texto)} "


def parecidos(a, b):
    """¿Dos títulos hablan del mismo show?"""
    ca, cb = claves(a), claves(b)
    if not ca or not cb:
        return pegado(a) == pegado(b)
    return len(ca & cb) / min(len(ca), len(cb)) >= 0.6


def slug(s):
    return re.sub(r"-+", "-", plano(s).replace(" ", "-"))[:60].strip("-") or "show"


def sin_html(s):
    """HTML a texto, con un salto de línea por etiqueta de bloque."""
    s = re.sub(r"<!--.*?-->", " ", s or "", flags=re.S)
    s = re.sub(r"<(script|style|noscript|svg|nav|footer|form)\b.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"</?(p|div|br|li|ul|ol|h\d|tr|td|table|article|section|blockquote)\b[^>]*>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").replace("\u200b", "")
    lineas = (re.sub(r"[ \t\r\f\v]+", " ", l).strip() for l in s.split("\n"))
    return "\n".join(l for l in lineas if l)
