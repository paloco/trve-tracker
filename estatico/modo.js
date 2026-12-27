// Va antes de pintar la página, para que el modo Trve no parpadee en blanco.
document.documentElement.classList.add("js");
try { if (localStorage.getItem("modo") === "trve") document.documentElement.classList.add("trve"); } catch {}
