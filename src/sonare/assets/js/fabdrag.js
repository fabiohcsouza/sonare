// The round phone button: drag it anywhere; on drop, sends its place as a share of the free area.
(() => {
  const SLACK = 5; // px: below it the press is a click
  const EDGE = 8; // px kept free around the window, as in dialer.css
  const share = (at, grip, size, window_) =>
    Math.min(1, Math.max(0, (at - grip - EDGE) / Math.max(1, window_ - size - 2 * EDGE)));
  let drag = null;
  let dropped = false; // the click that ends a drag does not open the phone

  window.addEventListener('pointerdown', (ev) => {
    dropped = false;
    const el = ev.button === 0 && ev.target.closest?.('.ui-fab');
    if (!el) return;
    const box = el.getBoundingClientRect();
    drag = { el, x: ev.clientX, y: ev.clientY, dx: ev.clientX - box.left, dy: ev.clientY - box.top, to: null };
  });

  window.addEventListener('pointermove', (ev) => {
    if (!drag || (!drag.to && Math.hypot(ev.clientX - drag.x, ev.clientY - drag.y) < SLACK)) return;
    const { el, dx, dy } = drag;
    if (!drag.to) el.setPointerCapture(ev.pointerId);
    drag.to = [
      share(ev.clientX, dx, el.offsetWidth, window.innerWidth),
      share(ev.clientY, dy, el.offsetHeight, window.innerHeight),
    ];
    el.classList.add('dragging');
    el.style.setProperty('--fab-x', drag.to[0]);
    el.style.setProperty('--fab-y', drag.to[1]);
  });

  const end = () => {
    if (drag?.to) {
      dropped = true;
      drag.el.classList.remove('dragging');
      UI.emit(drag.el._node.id, 'place', JSON.stringify(drag.to));
    }
    drag = null;
  };
  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);
  window.addEventListener('click', (ev) => {
    if (!dropped) return;
    dropped = false;
    ev.stopImmediatePropagation();
    ev.preventDefault();
  }, true);
})();
