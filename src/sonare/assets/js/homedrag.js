// Home Customize: drag cards between the two columns, or a card's corner to resize it.
(() => {
  const grid = () => document.querySelector('[data-key="home-grid"].home-editing');
  const name = (card) => card.dataset.key.slice('home-card-'.length);
  let dragged = null;
  let origin = null; // where the card was: the renderer must find its nodes where it left them
  let resizing = null;

  // The column of a card: its column wrapper, or the home-side class of a wide card (a row of its own).
  const sideOf = (card) => {
    const col = card.closest('.home-col');
    if (col) return col.classList.contains('home-col-1') ? 1 : 0;
    return card.classList.contains('home-side-1') ? 1 : 0;
  };
  const setSide = (card, side) => {
    card.classList.toggle('home-side-0', side === 0);
    card.classList.toggle('home-side-1', side === 1);
  };

  document.addEventListener('dragstart', (ev) => {
    if (resizing) return ev.preventDefault(); // an edge pull is not a card move
    const card = ev.target.closest?.('[data-key^="home-card-"]');
    if (!card || !grid()?.contains(card)) return;
    dragged = card;
    const edge = card.classList.contains('home-side-1') ? 1 : card.classList.contains('home-side-0') ? 0 : null;
    origin = { parent: card.parentNode, next: card.nextSibling, edge };
    card.classList.add('dragging');
    ev.dataTransfer.effectAllowed = 'move';
    ev.dataTransfer.setData('text/plain', name(card));
  });

  document.addEventListener('dragover', (ev) => {
    const g = grid();
    if (!dragged || !g) return;
    const col = ev.target.closest?.('.home-col');
    if (col && g.contains(col)) {
      ev.preventDefault();
      const after = [...col.querySelectorAll(':scope > [data-key^="home-card-"]:not(.dragging)')]
        .find((card) => ev.clientY < card.getBoundingClientRect().top + card.offsetHeight / 2);
      if (after) col.insertBefore(dragged, after);
      else col.append(dragged);
      return;
    }
    // A wide card is its own row: drop above or below it, in the same column.
    const wide = ev.target.closest?.('[data-key^="home-card-"]');
    if (!wide || wide === dragged || wide.parentElement !== g) return;
    ev.preventDefault();
    const box = wide.getBoundingClientRect();
    g.insertBefore(dragged, ev.clientY > box.top + box.height / 2 ? wide.nextSibling : wide);
    setSide(dragged, sideOf(wide));
  });

  document.addEventListener('dragend', () => {
    const g = grid();
    if (!dragged || !g) return;
    dragged.classList.remove('dragging');
    const cols = [[], []];
    g.querySelectorAll('[data-key^="home-card-"]').forEach((card) => cols[sideOf(card)].push(name(card)));
    // Put the card back: the new order arrives from the state, and a node moved behind the
    // renderer's back ends up duplicated or in the wrong column.
    dragged.classList.remove('home-side-0', 'home-side-1');
    if (origin.edge !== null) dragged.classList.add(`home-side-${origin.edge}`);
    origin.parent.insertBefore(dragged, origin.next?.parentNode === origin.parent ? origin.next : null);
    dragged = null;
    UI.emit(Number(g.dataset.id), 'arrange', JSON.stringify(cols));
  });

  // Every edge and corner resizes a card. Up/down changes the height live; sideways toggles
  // between wide and normal live (the state reflows the bands, pushing the neighbours down).
  const EDGE = 12; // px from a border that grabs it
  const TOGGLE = 10; // px sideways to switch wide/normal
  const MIN_H = 144;
  const MAX_H = 1200; // same limits as layout.HEIGHTS
  let hover = null;
  const cardOf = (target) => {
    const card = target.closest?.('[data-key^="home-card-"]');
    return card && grid()?.contains(card) ? card : null;
  };
  const interactive = (target) =>
    Boolean(target.closest?.('button, a, input, select, textarea, [role="button"], [role="switch"]'));
  const edgeAt = (card, ev) => {
    if (interactive(ev.target)) return null;
    const box = card.getBoundingClientRect();
    const x = ev.clientX - box.left;
    const y = ev.clientY - box.top;
    if (x < 0 || y < 0 || x > box.width || y > box.height) return null;
    const w = x <= EDGE;
    const e = box.width - x <= EDGE;
    const n = y <= EDGE;
    const s = box.height - y <= EDGE;
    if (!w && !e && !n && !s) return null;
    const bands = Boolean(grid()?.classList.contains('home-bands'));
    const vertical = n ? 'n' : s ? 's' : '';
    const horizontal = bands ? (w ? 'w' : e ? 'e' : '') : '';
    return vertical + horizontal || null;
  };
  const CURSORS = {
    n: 'ns-resize', s: 'ns-resize', e: 'ew-resize', w: 'ew-resize',
    ne: 'nesw-resize', sw: 'nesw-resize', nw: 'nwse-resize', se: 'nwse-resize',
  }; // fmt: skip
  const mark = (card, edge, on) => {
    if (!card) return;
    for (const name of Object.keys(CURSORS)) card.classList.toggle(`home-resize-${name}`, on && edge === name);
  };
  const send = (card, height, side) =>
    UI.emit(
      Number(grid()?.dataset.id),
      'sizing',
      JSON.stringify([typeof card === 'string' ? card : name(card), height, side]),
    );
  const liveCard = (key) => document.querySelector(`[data-key="home-card-${key}"]`);

  document.addEventListener('pointermove', (ev) => {
    if (resizing) return;
    const card = cardOf(ev.target);
    const edge = card ? edgeAt(card, ev) : null;
    if (hover && hover.card === card && hover.edge === edge) return;
    if (hover) mark(hover.card, hover.edge, false);
    hover = edge ? { card, edge } : null;
    if (hover) mark(card, edge, true);
  });

  document.addEventListener('dblclick', (ev) => {
    const card = cardOf(ev.target);
    if (card && edgeAt(card, ev)) send(card, 0, null);
  });

  document.addEventListener('pointerdown', (ev) => {
    if (ev.button !== 0 || resizing) return;
    const card = cardOf(ev.target);
    const edge = card && edgeAt(card, ev);
    if (!edge) return;
    ev.preventDefault();
    if (hover) mark(hover.card, hover.edge, false);
    hover = null;
    const box = card.getBoundingClientRect();
    const key = name(card);
    const start = {
      x: ev.clientX, y: ev.clientY, edge, key,
      height: Math.round(box.height),
      wide: card.classList.contains('wide'),
      initialSide: card.classList.contains('wide') ? 'wide' : 'normal',
      sentSide: card.classList.contains('wide') ? 'wide' : 'normal',
      currentHeight: null,
      heightChanged: false,
      style: card.getAttribute('style') ?? '',
      classes: card.className,
    };
    resizing = start;
    mark(card, edge, true);
    document.body.style.cursor = CURSORS[edge];
    document.body.style.userSelect = 'none';
    card.classList.add('home-resizing');
    const applyHeight = () => {
      if (!resizing || resizing.currentHeight === null) return;
      const el = liveCard(start.key);
      if (!el) return;
      el.classList.add('sized', 'home-resizing');
      el.style.height = `${resizing.currentHeight}px`;
    };
    const keepHeight = () => {
      if (start.heightChanged) return start.currentHeight;
      return start.height >= MIN_H ? start.height : null;
    };
    const setSide = (size) => {
      if (size === start.sentSide) return;
      start.sentSide = size;
      Promise.resolve(send(start.key, keepHeight(), size)).then(() => {
        if (!resizing) return;
        applyHeight();
        setTimeout(applyHeight, 60); // the server's re-render can land after the send resolves
      });
    };
    const move = (e) => {
      if (!resizing) return;
      const dx = e.clientX - start.x;
      const dy = e.clientY - start.y;
      const bands = Boolean(grid()?.classList.contains('home-bands'));
      if (bands) {
        const wide = start.sentSide === 'wide';
        let size = null;
        if (start.edge.includes('e')) {
          if (!wide && dx > TOGGLE) size = 'wide';
          else if (wide && dx < -TOGGLE) size = 'normal';
        } else if (start.edge.includes('w')) {
          if (!wide && dx < -TOGGLE) size = 'wide';
          else if (wide && dx > TOGGLE) size = 'normal';
        }
        if (size) setSide(size);
      }
      if (start.edge.includes('n') || start.edge.includes('s')) {
        const raw = start.height + (start.edge.includes('s') ? dy : -dy);
        const next = Math.max(MIN_H, Math.min(MAX_H, Math.round(raw)));
        if (next !== start.height || start.heightChanged) {
          start.heightChanged = true;
          start.currentHeight = next;
          applyHeight();
        }
      }
    };
    const stop = (e) => {
      if (!resizing) return;
      resizing = null;
      document.removeEventListener('pointermove', move);
      document.removeEventListener('pointerup', stop);
      document.removeEventListener('pointercancel', stop);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      const sideChanged = start.sentSide !== start.initialSide;
      const height = start.heightChanged || sideChanged ? keepHeight() : null;
      if (height !== null || sideChanged) {
        send(start.key, height, sideChanged ? start.sentSide : null);
      } else {
        const el = liveCard(start.key);
        if (el) {
          el.className = start.classes;
          el.setAttribute('style', start.style);
        }
      }
      const el = liveCard(start.key);
      if (el) {
        el.classList.remove('home-resizing');
        mark(el, start.edge, false);
      }
    };
    document.addEventListener('pointermove', move);
    document.addEventListener('pointerup', stop);
    document.addEventListener('pointercancel', stop);
  });

  new MutationObserver(() => {
    const g = grid();
    document.querySelectorAll('[data-key^="home-card-"]').forEach((card) => {
      card.draggable = Boolean(g?.contains(card));
    });
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
})();
