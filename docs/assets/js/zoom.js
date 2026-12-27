// Content pictures open large in one native <dialog>. Without JS they are plain pictures.
(() => {
  const pictures = [...document.querySelectorAll('.md-typeset img[src$=".png"], .screen img')]
    .filter((img) => !img.closest('a'));
  if (!pictures.length || !window.HTMLDialogElement) return;
  const words = document.documentElement.lang.startsWith('pt')
    ? { open: 'Abrir imagem', close: 'Fechar', prev: 'Imagem anterior', next: 'Próxima imagem' }
    : { open: 'Open picture', close: 'Close', prev: 'Previous picture', next: 'Next picture' };
  const icon = (d) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  const button = (name, d) => `<button type="button" class="zoom__${name}" aria-label="${words[name]}"${name === 'close' ? ' autofocus' : ''}>${icon(d)}</button>`;
  const dialog = document.body.appendChild(document.createElement('dialog'));
  dialog.className = 'zoom';
  dialog.innerHTML = `<img alt="">${button('prev', 'm15 18-6-6 6-6')}${button('next', 'm9 18 6-6-6-6')}${button('close', 'M18 6 6 18M6 6l12 12')}`;
  const large = dialog.querySelector('img');
  let group = [];
  let at = 0;
  let from;

  const show = (i) => {
    at = (i + group.length) % group.length;
    large.src = group[at].currentSrc || group[at].src;
    large.alt = group[at].alt;
    dialog.setAttribute('aria-label', group[at].alt);
  };
  const open = (img) => {
    from = img;
    // The screenshots of one page go together; a screen of the home window stands alone.
    group = img.closest('.screen') ? [img] : pictures.filter((other) => !other.closest('.screen'));
    dialog.classList.toggle('is-single', group.length < 2);
    show(group.indexOf(img));
    dialog.showModal();
  };

  for (const img of pictures) {
    img.tabIndex = 0;
    img.setAttribute('role', 'button');
    img.setAttribute('aria-label', `${words.open}: ${img.alt}`);
    img.addEventListener('click', () => open(img));
    img.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      open(img);
    });
  }
  dialog.addEventListener('click', (event) => {
    if (event.target.closest('.zoom__prev')) show(at - 1);
    else if (event.target.closest('.zoom__next')) show(at + 1);
    else dialog.close();
  });
  dialog.addEventListener('keydown', (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step || group.length < 2) return;
    event.preventDefault();
    show(at + step);
  });
  dialog.addEventListener('close', () => from.focus({ preventScroll: true }));
})();
