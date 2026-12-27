(() => {
  const raiz = document.documentElement;
  const $$ = (s, en = document) => [...en.querySelectorAll(s)];
  const hoy = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago" }).format(new Date());
  const sumar = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const plano = s => s.normalize("NFKD").replace(/[\u0300-\u036f'’`´]/g, "").toLowerCase().replace(/\$/g, "s").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, " ").trim();

  // Lo que solo sirve con JavaScript aparece recién aquí.
  $$(".modos, .filtros, [data-copiar]").forEach(x => { x.hidden = false; });

  // --- Shows, en la lista o en el calendario ---
  const shows = $$("[data-texto]");
  $$("[data-nuevo-hasta]").forEach(s => {
    if (s.dataset.nuevoHasta < hoy) s.remove();
    else s.closest("[data-texto]")?.setAttribute("data-nuevo", "");
  });
  $$(".sellos").forEach(s => { if (!s.children.length) s.remove(); });
  $$(".show").forEach(s => {
    if (s.dataset.fecha !== hoy) return;
    s.classList.add("hoy");
    s.querySelector(".dia span").textContent = "HOY";
  });
  const casillas = $$(".casilla");
  casillas.forEach(c => {
    c.classList.toggle("hoy", c.dataset.dia === hoy);
    c.classList.toggle("paso", c.dataset.dia < hoy);
  });
  const aviso = document.querySelector("[data-actualizado]");
  if (aviso?.dataset.actualizado && sumar(aviso.dataset.actualizado, 3) < hoy) aviso.hidden = false;

  const semana = (new Date(hoy + "T12:00:00Z").getUTCDay() + 6) % 7; // lunes = 0
  const viernes = sumar(hoy, 4 - semana), domingo = sumar(hoy, 6 - semana);
  const FILTROS = {
    todo: () => true,
    finde: s => s.dataset.fecha >= viernes && s.dataset.fecha <= domingo,
    nuevo: s => s.hasAttribute("data-nuevo"),
    local: s => s.dataset.local === "1",
  };
  const VACIO = {
    todo: "No hay nada en cartelera. Raro. Vuelve mañana.",
    finde: "Nada este finde. Ordena tus vinilos.",
    nuevo: "Nada nuevo en dos semanas. Hasta los promotores duermen.",
    local: "Ninguna tocata local a la vista. ¿Sabes de una? Avísanos.",
  };
  const vacio = document.querySelector(".vacio"), buscar = document.querySelector("#buscar");
  // El filtro viaja en la dirección: se mantiene al cambiar de vista y se puede compartir.
  const pedido = new URLSearchParams(location.search);
  let filtro = Object.hasOwn(FILTROS, pedido.get("ver")) ? pedido.get("ver") : "todo";
  if (buscar && pedido.has("buscar")) buscar.value = pedido.get("buscar");
  function recordar() {
    const q = new URLSearchParams();
    if (filtro !== "todo") q.set("ver", filtro);
    if (buscar.value.trim()) q.set("buscar", buscar.value.trim());
    const cola = q.size ? "?" + q : "";
    history.replaceState(null, "", location.pathname + cola + location.hash);
    $$("[data-vista]").forEach(a => { a.search = cola; });
  }
  // En pantallas chicas, tocar un día muestra sus shows. Uno abierto a la vez.
  const abrirDia = casilla => casillas.forEach(c => {
    c.classList.toggle("abierta", c === casilla);
    c.querySelector(".abrir")?.setAttribute("aria-expanded", c === casilla);
  });
  document.addEventListener("click", ev => {
    const boton = ev.target.closest(".abrir");
    if (boton) abrirDia(boton.getAttribute("aria-expanded") === "true" ? null : boton.closest(".casilla"));
    else if (!ev.target.closest(".toques")) abrirDia(null);
  });
  function filtrar() {
    if (!vacio) return;
    const palabras = plano(buscar.value).split(" ").filter(Boolean);
    let quedan = 0;
    shows.forEach(s => {
      const va = s.dataset.fecha >= hoy && FILTROS[filtro](s) && palabras.every(p => s.dataset.texto.includes(p));
      s.hidden = !va;
      quedan += va;
    });
    casillas.forEach(c => c.classList.toggle("con-shows", !!c.querySelector("[data-texto]:not([hidden])")));
    $$(".bloque").forEach(b => { b.hidden = !b.querySelector("[data-texto]:not([hidden])"); });
    $$("[data-filtro]").forEach(x => x.setAttribute("aria-pressed", x.dataset.filtro === filtro));
    abrirDia(null);
    recordar();
    vacio.hidden = quedan > 0;
    vacio.textContent = palabras.length ? `Nada para "${buscar.value.trim()}". O es muy kvlt, o no viene.` : VACIO[filtro];
  }
  $$("[data-filtro]").forEach(b => b.addEventListener("click", () => {
    filtro = b.dataset.filtro;
    filtrar();
  }));
  buscar?.addEventListener("input", filtrar);
  filtrar();

  // --- Menús: uno abierto a la vez, se cierran con Escape o al tocar fuera ---
  const cerrar = menos => $$(".menu[open]").forEach(m => { if (m !== menos) m.open = false; });
  document.addEventListener("click", ev => cerrar(ev.target.closest(".menu")));
  $$("[data-copiar]").forEach(b => b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(b.dataset.copiar); b.textContent = "Copiada"; }
    catch { b.textContent = b.dataset.copiar; }
  }));

  // --- Modos ---
  const salir = document.querySelector(".salir");
  let anterior = raiz.classList.contains("trve") ? "trve" : "normal";
  function poner(modo) {
    raiz.classList.toggle("trve", modo === "trve");
    raiz.classList.toggle("maluli", modo === "maluli");
    $$("[data-modo]").forEach(b => b.setAttribute("aria-pressed", b.dataset.modo === modo));
    if (modo === "maluli") window.maluli?.entrar();
    else {
      anterior = modo;
      // Maluli nunca se guarda: al recargar siempre se vuelve a algo legible.
      try { localStorage.setItem("modo", modo); } catch {}
    }
  }
  $$("[data-modo]").forEach(b => b.addEventListener("click", () => poner(b.dataset.modo)));
  salir?.addEventListener("click", () => { poner(anterior); document.querySelector(`[data-modo=${anterior}]`)?.focus(); });
  document.addEventListener("keydown", ev => {
    if (ev.key !== "Escape") return;
    const abierto = document.querySelector(".menu[open]"), dia = document.querySelector(".casilla.abierta .abrir");
    if (abierto) { abierto.open = false; abierto.querySelector("summary").focus(); }
    else if (dia?.offsetParent) { abrirDia(null); dia.focus(); }
    else if (raiz.classList.contains("maluli")) poner(anterior);
  });
  poner(anterior);
})();
