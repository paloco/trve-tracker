# trve-tracker

Cartelera de conciertos de metal en Santiago: ver, agendar y andar. Se actualiza sola una vez al día y da crédito a cada fuente.

Usa solo Python 3.11 o más nuevo, sin instalar nada más.

## Uso diario

| Quiero… | Comando |
|---|---|
| Ver el sitio en mi PC | `python3 -m trve generar` y luego `python3 -m trve servir` (http://localhost:8666) |
| Buscar conciertos nuevos | `python3 -m trve actualizar` |
| Decidir los dudosos, uno por uno | `python3 -m trve revisar` |
| Hacer todo junto | `python3 -m trve todo` |
| Correr las pruebas | `python3 -m unittest` |

## Qué archivo toco

- `data/manual.toml`: agregar una tocata o corregir un dato. Manda sobre todo lo demás.
- `data/por-revisar.toml`: shows que el robot no se atrevió a publicar solo.
- `data/bandas.toml`: bandas que entran solas, su estilo, y las excluidas.
- `data/recintos.toml`: dirección, comuna y metro.
- `data/webzines.toml`: medios con RSS. Sumar uno es agregar un bloque.
- `data/sitio.toml`: correo de contacto que muestra el sitio, dominio propio y cuenta de GoatCounter para contar visitas.

El resto de `data/` lo escribe el robot.

La lista (`index.html`) y el calendario (`calendario/`) salen de los mismos datos: no hay nada que mantener aparte.

## Visitas

Se cuentan con [GoatCounter](https://www.goatcounter.com/), gratis y sin cookies. Se enciende poniendo el nombre de la cuenta en `goatcounter`, en `data/sitio.toml`.

- `/`, `/calendario/`, `/concierto/…`: páginas vistas. Van sin el dominio, así que la historia sigue si el sitio se cambia de dirección.
- `entradas/…`, `agendar/…`, `whatsapp/…`: clics en esos botones, por show. Escribe `entradas/` en el buscador del panel para ver solo esos.
- `/404`: alguien llegó a una página que no existe.

Para no contarte a ti, abre una vez el sitio con `#toggle-goatcounter` al final de la dirección, en cada navegador que uses.

## Publicar

El paso a paso está en [PUBLICAR.md](PUBLICAR.md). Una vez publicado, el sitio se actualiza solo cada mañana.

## Reglas de la casa

- Se publican hechos (fecha, lugar, precio) con link a la fuente. No se copian textos, fotos ni flyers.
- Una visita diaria por fuente, con pausas y respetando `robots.txt`.
- Passline solo se enlaza: sus términos prohíben descargar contenidos.
- Si un medio pide salir, se quita de `data/webzines.toml`. Para The Resistance: `python3 -m trve actualizar --sin "The Resistance"`, y el mismo cambio en `.github/workflows/publicar.yml`.
- setlist.fm es gratis solo para uso no comercial. Si el sitio llega a ganar plata, hay que pedirles permiso.

## Créditos

Sitio mantenido por Pablo Ibacache. Lo hice con [Claude](https://claude.com/), porque tan trve no soy.

Datos de bandas: [MusicBrainz](https://musicbrainz.org/) (CC0). Direcciones y metro: © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL). Setlists: [setlist.fm](https://www.setlist.fm/). Tipografías Anton y UnifrakturMaguntia, SIL Open Font License (`estatico/fuentes/`).
