// Press and hold the dialer's delete key: it keeps deleting, faster as it stays held.
(() => {
  const DELAY_MS = 400; // hold this long before it repeats
  const START_MS = 140; // wait between deletes at the start
  const FAST_MS = 40; // shortest wait, when held long
  const STEP_MS = 10; // each delete waits this much less
  let hold = null;
  let swallow = 0; // the release click of a hold already deleted: ignored until this time

  const stop = () => {
    if (!hold) return;
    clearTimeout(hold.timer);
    if (hold.ran) swallow = performance.now() + 500;
    hold = null;
  };

  document.addEventListener('pointerdown', (ev) => {
    const key = ev.target.closest?.('[data-key="number-delete"]');
    if (!key || ev.button !== 0) return;
    stop();
    swallow = 0;
    try {
      key.setPointerCapture(ev.pointerId);
    } catch {} // a synthetic pointer has nothing to capture
    const state = { key, wait: START_MS, ran: false, timer: 0 };
    hold = state;
    const tick = () => {
      if (hold !== state) return;
      state.ran = true;
      state.key.click();
      state.wait = Math.max(FAST_MS, state.wait - STEP_MS);
      state.timer = setTimeout(tick, state.wait);
    };
    state.timer = setTimeout(tick, DELAY_MS);
  });

  document.addEventListener('pointerup', stop);
  document.addEventListener('pointercancel', stop);
  window.addEventListener('blur', stop);

  document.addEventListener(
    'click',
    (ev) => {
      if (!ev.isTrusted || performance.now() > swallow) return;
      swallow = 0;
      if (ev.target.closest?.('[data-key="number-delete"]')) ev.stopPropagation();
    },
    true,
  );
})();
