# Publicar trve-tracker, desde cero

Esta guía supone que nunca has hecho esto. Se hace una sola vez y toma entre 30 minutos y una hora. Puedes parar después de cualquier paso y seguir otro día.

## Primero, qué es cada cosa

- **Terminal:** una ventana donde escribes órdenes en vez de hacer clic.
- **git:** un programa que guarda versiones de tu carpeta. Cada versión guardada se llama *commit*.
- **GitHub:** el sitio web donde vas a subir la carpeta. Es gratis.
- **Repositorio:** tu carpeta, una vez que está en GitHub.
- **GitHub Pages:** la parte de GitHub que convierte tu repositorio en un sitio web.

**Lo que vas a hacer:** crear una cuenta, conectar tu PC, subir la carpeta y encender el sitio.

## Antes de partir

Espera la respuesta de The Resistance. Los pasos 1 al 6 los puedes hacer igual, porque no publican nada. **El paso 7 es el que hace todo público.**

## Cómo usar los comandos

1. Abre la terminal con **Ctrl + Alt + T**.
2. Copia el comando de esta guía, pégalo en la terminal con **Ctrl + Shift + V** y aprieta **Enter**. Ojo: Ctrl + V solo no funciona ahí.
3. Espera a que termine. Sabes que terminó cuando vuelve a aparecer una línea con el signo `$` al final.
4. Recién entonces pasa al siguiente. Siempre de a uno.

Muchos comandos no dicen nada cuando salen bien. Si aparece la palabra `error`, `fatal` o `rechazado`, detente y mira la tabla del final.

---

## Paso 1. Instala las herramientas

```bash
sudo apt update
```

Te va a pedir una contraseña: es la misma con la que entras a tu PC. **Mientras la escribes no se ve nada, ni siquiera puntitos.** Es normal. Escríbela y aprieta Enter.

```bash
sudo apt install git gh
```

Si pregunta `¿Desea continuar? [S/n]`, escribe `s` y aprieta Enter.

**Para saber si resultó:**

```bash
gh --version
```

Debe responder algo como `gh version 2.46.0`.

## Paso 2. Crea tu cuenta de GitHub

Si ya tienes una, entra con ella y pasa al paso 3.

1. Abre [github.com/signup](https://github.com/signup) en el navegador.
2. Pon tu correo, inventa una contraseña y elige un nombre de usuario.
3. GitHub te manda un código al correo. Escríbelo donde lo pide.
4. Si te ofrece planes, quédate con el gratis (**Free**).

**Piensa bien el nombre de usuario:** es público y será parte de la dirección del sitio. Si eliges `metalero`, el sitio quedará en `https://metalero.github.io/trve-tracker/`. Si no quieres que aparezca tu nombre real, no lo uses.

## Paso 3. Esconde tu correo

Cada versión que guardas con git lleva un nombre y un correo, y eso queda a la vista de cualquiera. Para no mostrar el tuyo, GitHub te regala un correo falso, que solo sirve para firmar. Aquí le dices que lo use:

1. Con tu cuenta abierta, entra a [github.com/settings/emails](https://github.com/settings/emails).
2. Busca la opción **Keep my email addresses private** ("mantener mis correos privados").
3. Si está apagada, enciéndela. Si ya está encendida, no toques nada.

No tienes que anotar el correo falso. En el paso 6 un comando lo busca y lo configura solo.

## Paso 4. Conecta tu PC con tu cuenta

```bash
gh auth login --hostname github.com --git-protocol https --web --scopes workflow
```

Esto le da permiso a tu PC para subir cosas a tu cuenta. Va a pasar lo siguiente:

1. Puede preguntar `Authenticate Git with your GitHub credentials? (Y/n)`. Escribe `y` y aprieta Enter.
2. Aparece un código de 8 letras y números, como `AB12-CD34`. Selecciónalo con el mouse y cópialo con **Ctrl + Shift + C**.
3. Aprieta Enter. Se abre el navegador. Si no se abre, entra tú a [github.com/login/device](https://github.com/login/device).
4. Inicia sesión si te lo pide, pega el código y aprieta **Continue**.
5. Te muestra los permisos. Aprieta el botón verde **Authorize**. Puede pedirte la contraseña de GitHub otra vez.
6. Vuelve a la terminal.

Ese código es solo para ti: no se lo mandes a nadie.

**Para saber si resultó:**

```bash
gh auth status
```

Debe decir `Logged in to github.com` y tu nombre de usuario.

## Paso 5. Entra a la carpeta del proyecto

La terminal siempre está "parada" en una carpeta. Con esto la llevas a la del proyecto:

```bash
cd ~/Proyectos/trve-tracker
```

**Si cierras la terminal y sigues después, repite este comando antes de continuar.**

Ahora le dices a git que empiece a cuidar esta carpeta:

```bash
git init -b main
```

Responde `Inicializado repositorio Git vacío en…`. No borra ni cambia tus archivos.

## Paso 6. Firma y guarda la primera versión

Estos dos comandos ponen tu usuario de GitHub y el correo falso del paso 3. **Pégalos tal cual, sin cambiar nada:** los datos los buscan solos. No muestran nada al terminar.

```bash
git config user.name "$(gh api user --jq .login)"
```

```bash
git config user.email "$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"')"
```

Ahora revisa cómo quedó:

```bash
git config user.email
```

Debe mostrar unos números, tu usuario y `@users.noreply.github.com`. Por ejemplo: `12345678+metalero@users.noreply.github.com`.

**Si aparece tu correo real, o no aparece nada, detente aquí.** Pídeme ayuda antes de seguir.

Elige todos los archivos para guardarlos:

```bash
git add -A
```

Y guarda la versión:

```bash
git commit -m "Primera versión de trve-tracker"
```

Verás una lista larga de archivos. Todo sigue solo en tu PC.

## Paso 7. Súbelo a GitHub

**Desde aquí cualquiera puede verlo.** Sigue solo si The Resistance ya respondió.

```bash
gh repo create trve-tracker --public --source=. --remote=origin --push
```

Esto crea el repositorio en tu cuenta y sube la carpeta.

**Puede llegarte un correo de GitHub diciendo que algo falló** (`Run failed`). No te asustes: intentó armar el sitio, pero todavía no está encendido. Eso es el paso 8.

## Paso 8. Enciende el sitio

1. Abre tu repositorio en el navegador con este comando:

   ```bash
   gh repo view --web
   ```

2. Arriba, en la fila de pestañas del repositorio, entra a **Settings**. Es la del engranaje. No es la configuración de tu cuenta, que está en tu foto.
3. En el menú de la izquierda, entra a **Pages**.
4. Busca **Build and deployment**. Debajo, en **Source**, hay un menú que dice *Deploy from a branch*. Ábrelo y elige **GitHub Actions**.
5. Se guarda solo. Si te sugiere plantillas, ignóralas.

## Paso 9. Publica

De vuelta en la terminal:

```bash
gh workflow run publicar.yml
```

Eso le pide a GitHub que busque los conciertos y arme el sitio. Para ver cómo va:

1. En la página de tu repositorio, entra a la pestaña **Actions**.
2. La primera línea de la lista es la tuya. Con un círculo amarillo, está trabajando. Con un **visto verde**, terminó bien. Con una **equis roja**, falló.

Suele tomar algunos minutos. Cuando salga el visto verde, abre tu sitio, cambiando `TU-USUARIO` por tu nombre de usuario:

`https://TU-USUARIO.github.io/trve-tracker/`

**Listo, está publicado.** Desde ahora se actualiza solo cada mañana, aunque tengas el PC apagado.

## Paso 10. Revisa que quedó bien

- Ábrelo en el celular.
- Agenda un concierto y mira que la hora sea la correcta.
- Prueba **Suscribir mi calendario**.
- Vuelve mañana y mira que haya cambiado la fecha de "Actualizado el…", al final de la página.

---

## Opcional: los setlists

El sitio funciona sin esto. Si lo haces, cada concierto muestra qué ha tocado la banda últimamente.

setlist.fm entrega esos datos a quien tenga una **clave**, que es como una contraseña para programas.

1. Crea una cuenta en [setlist.fm](https://www.setlist.fm/) y ábrela.
2. Entra a [setlist.fm/settings/api](https://www.setlist.fm/settings/api) y pide una clave. Si te pregunta para qué es, puedes poner: *Free, non-commercial concert calendar for Santiago, Chile*. Si te pide la dirección del sitio, pon la del paso 9.
3. Cuando tengas la clave, cópiala.
4. En la terminal, dentro de la carpeta del proyecto (paso 5):

   ```bash
   gh secret set SETLISTFM_API_KEY
   ```

5. Cuando la pida, pégala con **Ctrl + Shift + V** y aprieta Enter. No se verá tal cual en la pantalla; es normal.
6. Repite el paso 9.

GitHub la guarda en secreto. No la escribas en ningún archivo ni la mandes por chat.

## Para cambiar algo después

Por ejemplo, agregar una tocata que falta.

**1. Abre la terminal y entra a la carpeta:**

```bash
cd ~/Proyectos/trve-tracker
```

**2. Trae lo nuevo.** El robot guarda conciertos todos los días, y tu PC no los tiene hasta que los pides:

```bash
git pull --rebase
```

**3. Abre el archivo de las tocatas:**

```bash
xed data/manual.toml
```

Se abre en un editor de texto. Las líneas que parten con `#` son explicaciones y el robot no las lee. Baja hasta el final y pega algo así, con tus datos y **sin** `#`:

```toml
[[tocata]]
nombre = "Banda A + Banda B"
fecha = 2027-01-30
hora = "20:00"
recinto = "Sala RBX"
estilo = "death metal"
precio = 8500
local = true
```

La fecha va como año-mes-día y el precio sin punto ni signo peso. Si no sabes la hora o el precio, borra esa línea. Guarda con **Ctrl + S** y cierra.

**4. Guarda la versión y súbela.** Lo que va entre comillas es una nota para ti; escribe lo que quieras:

```bash
git add -A
```

```bash
git commit -m "Agrego una tocata"
```

```bash
git push
```

**5. Repite el paso 9** para que aparezca al tiro. Si no, aparece sola a la mañana siguiente.

---

## Si algo falla

Busca en la terminal alguna de estas frases. Git te habla en español y `gh` en inglés:

| Qué dice | Qué significa y qué hacer |
|---|---|
| `orden no encontrada` o `command not found` | Falta instalar algo, o el comando se copió a medias. Revisa el paso 1 |
| `no es un repositorio git` | Estás en otra carpeta. Corre `cd ~/Proyectos/trve-tracker` y repite |
| `nada para hacer commit` | No hay cambios que guardar. No es un error |
| `Identidad del autor desconocido` | Falta la firma. Haz el paso 6 |
| `refusing to allow an OAuth App to create or update workflow` | Falta un permiso. Corre `gh auth refresh --hostname github.com --scopes workflow` y después `git push` |
| Te pide `Username` o `Password` | Tu PC no está conectado a GitHub. Corta con Ctrl + C, corre `gh auth setup-git` y repite |
| `email privacy restrictions` | GitHub frenó la subida porque iba con tu correo real. Repite los dos primeros comandos del paso 6, corre `git commit --amend --reset-author --no-edit` y después `git push` |
| `rechazado`, `rejected` o `fetch first` | El robot subió algo antes que tú. Corre `git pull --rebase` y después `git push` |
| `Tienes cambios sin marcar` | Tienes cambios sin guardar. Corre `git add -A`, luego `git commit -m "Mis cambios"`, y repite |
| `CONFLICTO` | Tú y el robot cambiaron lo mismo. Corre `git rebase --abort`, que lo deja como estaba, y pide ayuda |
| Equis roja en **Actions** | Si no has hecho el paso 8, hazlo y repite el 9. Si ya lo hiciste, pide ayuda |

**Para pedir ayuda:** vuelve a esta conversación y cuéntame en qué paso ibas, qué comando corriste y qué respondió. No pegues contraseñas, claves ni el código del paso 4.
