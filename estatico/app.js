(() => {
  const raiz = document.documentElement;
  const $$ = (s, en = document) => [...en.querySelectorAll(s)];
  const hoy = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago" }).format(new Date());
  const sumar = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const plano = s => s.normalize("NFKD").replace(/[\u0300-\u036f'’`´]/g, "").toLowerCase().replace(/\$/g, "s").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, " ").trim();

  // Lo que solo sirve con JavaScript aparece recién aquí.
  $$(".modos, .filtros, [data-copiar]").forEach(x => { x.hidden = false; });

  // --- Lista ---
  const shows = $$(".show");
  $$("[data-nuevo-hasta]").forEach(s => {
    if (s.dataset.nuevoHasta < hoy) s.remove();
    else s.closest(".show")?.setAttribute("data-nuevo", "");
  });
  $$(".sellos").forEach(s => { if (!s.children.length) s.remove(); });
  shows.forEach(s => {
    if (s.dataset.fecha !== hoy) return;
    s.classList.add("hoy");
    s.querySelector(".dia span").textContent = "HOY";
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
  let filtro = "todo";
  function filtrar() {
    if (!vacio) return;
    const palabras = plano(buscar.value).split(" ").filter(Boolean);
    let quedan = 0;
    shows.forEach(s => {
      const va = s.dataset.fecha >= hoy && FILTROS[filtro](s) && palabras.every(p => s.dataset.texto.includes(p));
      s.hidden = !va;
      quedan += va;
    });
    $$(".bloque").forEach(b => { b.hidden = !b.querySelector(".show:not([hidden])"); });
    vacio.hidden = quedan > 0;
    vacio.textContent = palabras.length ? `Nada para "${buscar.value.trim()}". O es muy kvlt, o no viene.` : VACIO[filtro];
  }
  $$("[data-filtro]").forEach(b => b.addEventListener("click", () => {
    filtro = b.dataset.filtro;
    $$("[data-filtro]").forEach(x => x.setAttribute("aria-pressed", x === b));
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
    const abierto = document.querySelector(".menu[open]");
    if (abierto) { abierto.open = false; abierto.querySelector("summary").focus(); }
    else if (raiz.classList.contains("maluli")) poner(anterior);
  });
  poner(anterior);
})();
