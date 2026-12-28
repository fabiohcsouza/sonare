// Ardor's ⓘ bubble is `absolute` inside its pane, which clips it at the edge (pyardor 0.0.70). Hand its
// text to the page tooltip (top layer) instead; shell.css hides the clipped one. Capture: runs first.
(() => {
  const hand = (ev) => {
    const btn = ev.target.closest?.('.ui-label-info-btn');
    if (btn) btn.dataset.hint = btn.getAttribute('aria-label');
  };
  document.addEventListener('pointerover', hand, true);
  document.addEventListener('focusin', hand, true);
})();
