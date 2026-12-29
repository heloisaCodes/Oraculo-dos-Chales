/* Compartilha a imagem da primeira tela do resultado junto com uma frase. */
(() => {
  const botao = document.getElementById("btn-compartilhar");
  const tela = document.querySelector(".tela-revelacao");
  if (!botao || !tela) return;

  const textoOriginal = botao.textContent.trim();
  const frase = `Meu chalé é ${botao.dataset.chale}, venha descobrir o seu também!`;
  const link = `${window.location.origin}/`; // página inicial, não o resultado
  let arquivo = null;

  async function gerarImagem() {
    if (!window.htmlToImage) return; // biblioteca não carregou
    await document.fonts.ready;
    const fundo = getComputedStyle(tela).getPropertyValue("--tema-fundo").trim();
    const opcoes = { pixelRatio: 2, backgroundColor: fundo, style: { margin: "0" } };
    // no computador o desenho de fundo fica atrás da moldura: copiamos para a foto
    const pagina = tela.closest(".resultado");
    const desenho = getComputedStyle(pagina, "::before").backgroundImage;
    const estiloAnterior = tela.style.cssText;
    if (desenho !== "none") {
      tela.style.background = `${desenho} center / cover no-repeat, ${fundo}`;
    }
    let blob;
    try {
      // o Safari costuma deixar imagens de fora na primeira tentativa
      await window.htmlToImage.toBlob(tela, opcoes);
      blob = await window.htmlToImage.toBlob(tela, opcoes);
    } finally {
      tela.style.cssText = estiloAnterior;
    }
    if (blob) arquivo = new File([blob], "meu-chale.png", { type: "image/png" });
  }

  function baixarImagem() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(arquivo);
    a.download = arquivo.name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  botao.addEventListener("click", async () => {
    const mensagem = `${frase} ${link}`;
    try {
      if (arquivo && navigator.canShare?.({ files: [arquivo] })) {
        await navigator.share({ files: [arquivo], text: mensagem });
        return;
      }
      if (!arquivo && navigator.share) {
        await navigator.share({ text: frase, url: link });
        return;
      }
      // computador sem compartilhamento de arquivos: baixa e copia a frase
      if (arquivo) baixarImagem();
      await navigator.clipboard?.writeText(mensagem);
      botao.textContent = arquivo ? "Imagem baixada" : "Frase copiada";
    } catch (erro) {
      if (erro.name !== "AbortError") {
        console.error(erro);
        botao.textContent = "Não deu para compartilhar";
      }
    }
  });

  // a imagem é preparada antes do clique: o celular exige compartilhar na hora
  window.addEventListener("load", async () => {
    botao.disabled = true;
    botao.textContent = "Preparando imagem…";
    try {
      await gerarImagem();
    } catch (erro) {
      console.error(erro);
    }
    botao.disabled = false;
    botao.textContent = textoOriginal;
  });
})();