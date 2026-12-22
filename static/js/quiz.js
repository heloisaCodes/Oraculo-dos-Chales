/* Apenas interação visual; o Flask continua validando e salvando. */
(() => {
  const form = document.querySelector('[data-quiz-form]');
  if (!form) return;

  const grupos = [...form.querySelectorAll('[data-grupo]')];
  const continuar = form.querySelector('[data-continuar]');

  if (!continuar || !grupos.length) return;

  function atualizar() {
    continuar.disabled = !grupos.every(grupo =>
      grupo.querySelector('input[type="radio"]:checked')
    );
  }

  form.addEventListener('change', atualizar);
  window.addEventListener('pageshow', atualizar);

  atualizar();
})();