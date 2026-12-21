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