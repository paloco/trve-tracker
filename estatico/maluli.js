// Convierte los nombres en logos de black metal: simétricos, con ramas, púas y raíces.
// El texto real sigue en la página para lectores de pantalla y para agendar.
window.maluli = (() => {
  const NS = "http://www.w3.org/2000/svg", ANCHO = 600, ALTO = 210, CENTRO = ANCHO / 2;

  // Azar con semilla: la misma banda siempre tiene el mismo logo.
  function azar(semilla) {
    let h = 2166136261;
    for (const c of semilla) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return () => {
      h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16;
      return (h >>> 0) / 4294967296;
    };
  }

  function dibujar(nombre) {
    const r = azar(nombre), trazos = [];
    const pua = (x, y, ang, largo, grosor) => {
      const nx = Math.cos(ang + Math.PI / 2) * grosor, ny = Math.sin(ang + Math.PI / 2) * grosor;
      const fx = x + Math.cos(ang) * largo, fy = y + Math.sin(ang) * largo;
      trazos.push(`M${(x + nx).toFixed(1)} ${(y + ny).toFixed(1)}L${fx.toFixed(1)} ${fy.toFixed(1)}L${(x - nx).toFixed(1)} ${(y - ny).toFixed(1)}z`);
      return [fx, fy];
    };
    const rama = (x, y, ang, largo, grosor, nivel) => {
      pua(x, y, ang, largo, grosor);
      if (!nivel) return;
      const hijas = 2 + Math.floor(r() * 3);
      for (let i = 1; i <= hijas; i++) {
        const t = i / (hijas + 1), lado = r() < .5 ? -1 : 1;
        rama(x + Math.cos(ang) * largo * t, y + Math.sin(ang) * largo * t, ang + lado * (.45 + r() * .7), largo * (.35 + r() * .3), grosor * .55, nivel - 1);
      }
    };
    // Solo se dibuja la mitad izquierda; la otra es su reflejo.
    for (let i = 0; i < 6; i++) rama(70 + r() * 60, 70 + r() * 75, Math.PI + (r() - .5) * 1.5, 70 + r() * 55, 4.5, 2);
    for (let i = 0; i < 9; i++) rama(80 + i * 25, 62 + r() * 18, -Math.PI / 2 - r() * .5, 25 + r() * 45, 3.6, 1);
    for (let i = 0; i < 10; i++) rama(75 + i * 23, 135 + r() * 14, Math.PI / 2 + (r() - .3) * .5, 28 + r() * 50, 3.4, 1);
    for (let i = 0; i < 16; i++) pua(70 + r() * 230, 60 + r() * 80, r() * 6.28, 25 + r() * 40, 2.6);
    rama(CENTRO, 60, -Math.PI / 2, 58, 6, 2);
    rama(CENTRO, 140, Math.PI / 2, 68, 7, 2);
    return trazos.join("");
  }

  function crear(etiqueta, atributos, ...hijos) {
    const n = document.createElementNS(NS, etiqueta);
    for (const [k, v] of Object.entries(atributos)) n.setAttribute(k, v);
    n.append(...hijos);
    return n;
  }

  function logo(nombre) {
    const mitad = dibujar(nombre);
    const letras = { x: CENTRO, y: 136, "text-anchor": "middle", "font-family": "Unifraktur, fantasy", "font-size": 104, textLength: Math.min(450, 130 + nombre.length * 34), lengthAdjust: "spacingAndGlyphs" };
    return crear("svg", { class: "ilegible", viewBox: `0 0 ${ANCHO} ${ALTO}`, "aria-hidden": "true", focusable: "false" },
      crear("g", { fill: "#fff", stroke: "#fff", "stroke-width": 1.2, filter: "url(#desgarro)" },
        crear("text", { ...letras, "stroke-width": 3 }, nombre),
        // El mismo nombre al revés, encima: ahí se pierde la última esperanza.
        crear("text", { ...letras, opacity: .85, transform: `translate(${ANCHO} 0) scale(-1 1)`, "stroke-width": 0 }, nombre)),
      crear("path", { d: mitad, fill: "#fff" }),
      crear("path", { d: mitad, fill: "#fff", transform: `translate(${ANCHO} 0) scale(-1 1)` }));
  }

  function filtro(id, frecuencia, escala, semilla) {
    return crear("filter", { id, x: "-5%", y: "-15%", width: "110%", height: "130%" },
      crear("feTurbulence", { type: "turbulence", baseFrequency: frecuencia, numOctaves: 2, seed: semilla, result: "ruido" }),
      crear("feDisplacementMap", { in: "SourceGraphic", in2: "ruido", scale: escala, xChannelSelector: "R", yChannelSelector: "G" }));
  }

  let listo = false;
  return {
    entrar() {
      if (listo) return;
      listo = true;
      document.body.append(crear("svg", { width: 0, height: 0, "aria-hidden": "true", style: "position:absolute" },
        filtro("podrido", ".05 .11", 13, 6), filtro("desgarro", ".02 .07", 30, 13)));
      document.querySelectorAll(".show h3 a, .grande h1, .marca").forEach(n => {
        const nombre = n.textContent, texto = document.createElement("span");
        texto.className = "texto";
        texto.textContent = nombre;
        n.classList.add("con-logo");
        n.replaceChildren(texto, logo(nombre));
      });
    },
  };
})();
