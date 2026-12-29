// Home Customize: drag cards between the two columns, or a card's corner to resize it.
(() => {
  const grid = () => document.querySelector('[data-key="home-grid"].home-editing');
  const name = (card) => card.dataset.key.slice('home-card-'.length);
  let dragged = null;
  let origin = null; // where the card was: the renderer must find its nodes where it left them

  document.addEventListener('dragstart', (ev) => {
    const card = ev.target.closest?.('[data-key^="home-card-"]');
    if (!card || !grid()?.contains(card)) return;
    dragged = card;
    origin = { parent: card.parentNode, next: card.nextSibling };
    card.classList.add('dragging');
    ev.dataTransfer.effectAllowed = 'move';
    ev.dataTransfer.setData('text/plain', name(card));
  });

  document.addEventListener('dragover', (ev) => {
    const col = ev.target.closest?.('[data-key^="home-col-"]');
    if (!dragged || !col || !grid()?.contains(col)) return;
    ev.preventDefault();
    const after = [...col.querySelectorAll(':scope > [data-key^="home-card-"]:not(.dragging)')]
      .find((card) => ev.clientY < card.getBoundingClientRect().top + card.offsetHeight / 2);
    if (after) col.insertBefore(dragged, after);
    else col.append(dragged);
  });

  document.addEventListener('dragend', () => {
    const g = grid();
    if (!dragged || !g) return;
    dragged.classList.remove('dragging');
    const cols = [...g.querySelectorAll(':scope > [data-key^="home-col-"]')].map((col) =>
      [...col.querySelectorAll(':scope > [data-key^="home-card-"]')].map(name));
    // Put the card back: the new order arrives from the state, and a node moved behind the
    // renderer's back ends up duplicated or in the wrong column.
    origin.parent.insertBefore(dragged, origin.next?.parentNode === origin.parent ? origin.next : null);
    dragged = null;
    UI.emit(Number(g.dataset.id), 'arrange', JSON.stringify(cols));
  });

  // The corner grip of a card. Sideways toggles wide; up or down sets the height.
  const CORNER = 20; // px of the corner that resizes
  const SIDE = 80; // px sideways to change the width
  const corner = (ev) => {
    const card = ev.target.closest?.('[data-key^="home-card-"]');
    if (!card || !grid()?.contains(card)) return null;
    const box = card.getBoundingClientRect();
    return box.right - ev.clientX < CORNER && box.bottom - ev.clientY < CORNER ? card : null;
  };
  const send = (card, height, side) =>
    UI.emit(Number(grid().dataset.id), 'sizing', JSON.stringify([name(card), height, side]));
  document.addEventListener('pointermove', (ev) => {
    if (grid() && !ev.buttons) document.body.style.cursor = corner(ev) ? 'nwse-resize' : '';
  });
  document.addEventListener('dblclick', (ev) => {
    const card = corner(ev);
    if (card) send(card, 0, null);
  });
  document.addEventListener('mousedown', (ev) => {
    const card = ev.button === 0 && corner(ev);
    if (!card) return;
    ev.preventDefault(); // no card drag or text selection from the corner
    const body = card.querySelector(':scope > .ui-card');
    const start = { x: ev.clientX, y: ev.clientY, height: card.offsetHeight, style: body.style.cssText };
    const move = (e) => {
      body.style.height = `${start.height + e.clientY - start.y}px`;
      body.style.maxHeight = 'none';
      body.style.overflowY = 'auto';
    };
    const stop = (e) => {
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseup', stop);
      body.style.cssText = start.style; // the size arrives from the state
      const dx = e.clientX - start.x;
      const dy = e.clientY - start.y;
      if (Math.abs(dx) > SIDE && Math.abs(dx) > Math.abs(dy)) send(card, null, card.classList.contains('wide') ? 'normal' : 'wide'); // either way
      else if (Math.abs(dy) > 4) send(card, Math.round(start.height + dy), null);
    };
    document.addEventListener('mousemove', move);
    document.addEventListener('mouseup', stop);
  });

  new MutationObserver(() => {
    const g = grid();
    document.querySelectorAll('[data-key^="home-card-"]').forEach((card) => {
      card.draggable = Boolean(g?.contains(card));
    });
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
})();
