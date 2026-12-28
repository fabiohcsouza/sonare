// The app demo on the home: on a wide screen it is laid out at a desktop width and scaled to the column.
(() => {
  const box = document.querySelector('.demo');
  if (!box) return;
  const frame = box.firstElementChild;
  const DESKTOP = 1152;
  const HEIGHT = 720;
  new ResizeObserver(([entry]) => {
    const width = entry.contentRect.width;
    const scaled = width >= 640; // below this the app's phone layout reads better than a small desktop
    const scale = width / DESKTOP;
    box.style.height = scaled ? `${HEIGHT * scale}px` : '';
    frame.style.width = scaled ? `${DESKTOP}px` : '';
    frame.style.height = scaled ? `${HEIGHT}px` : '';
    frame.style.transform = scaled ? `scale(${scale})` : '';
  }).observe(box);
})();
