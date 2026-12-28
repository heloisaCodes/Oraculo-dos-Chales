document.documentElement.classList.add("js");

document.querySelectorAll(".afinidades__barra[style*='--valor']").forEach((barra) => {
  const raw = getComputedStyle(barra).getPropertyValue("--valor").trim();
  const num = parseFloat(raw);
  if (!Number.isNaN(num)) {
    const clamped = Math.max(0, Math.min(100, num));
    barra.style.setProperty("--valor", `${clamped}%`);
  }
});

// Garante que cantos ausentes não deixem espaço fantasma em nenhum chalé
document.querySelectorAll(".canto-ornamento img").forEach((img) => {
  if (img.complete && img.naturalWidth === 0) {
    img.closest(".canto-ornamento").style.display = "none";
  }
});

// Gráficos do perfil: animam quando aparecem na tela
const alvosPerfil = document.querySelectorAll(".radar, .dimensoes");
if ("IntersectionObserver" in window) {
  const observador = new IntersectionObserver((entradas) => {
    entradas.forEach((entrada) => {
      if (entrada.isIntersecting) {
        entrada.target.classList.add("is-visivel");
        observador.unobserve(entrada.target);
      }
    });
  }, { threshold: 0.25 });
  alvosPerfil.forEach((alvo) => observador.observe(alvo));
} else {
  alvosPerfil.forEach((alvo) => alvo.classList.add("is-visivel"));
}