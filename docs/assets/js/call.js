// The call in the hero (overrides/partials/ladder.html). One clock drives it; everything is derived from it.
(() => {
  const call = document.querySelector('[data-call]');
  if (!call) return;
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const number = call.querySelector('[data-number]');
  const timers = [...call.querySelectorAll('[data-timer]')];
  const replay = call.querySelector('[data-replay]');
  const rows = [...call.querySelectorAll('[data-msg]')];
  const texts = [...call.querySelectorAll('[data-sip]')];
  const timed = [...call.querySelectorAll('[data-at]')];
  const dialled = number.textContent;
  // ms on the clock
  const STEP = 100, TYPED = 1500, CALLING = 1700, RINGING = 2900, ANSWER = 4600, TALK = 5000, BYE = 11000, END = 12200;
  let now = 0;
  let seen = false;
  let picked = false;
  let tick;

  const show = (i) => {
    rows.forEach((row, n) => row.setAttribute('aria-pressed', n === i));
    texts.forEach((text, n) => {
      if (text.hidden === (n !== i)) return;
      text.hidden = n !== i;
      text.parentElement.scrollTo(0, 0); // a new message starts at its first line
    });
  };

  const paint = () => {
    number.textContent = dialled.slice(0, Math.ceil((dialled.length * Math.min(now, TYPED)) / TYPED));
    call.dataset.state = now < CALLING ? 'dialing' : now < RINGING ? 'calling' : now < ANSWER ? 'ringing'
      : now < BYE + 400 ? 'live' : 'ended';
    const talked = Math.floor((Math.min(Math.max(now, ANSWER), BYE) - ANSWER) / 1000);
    for (const el of timers) el.textContent = `00:${String(talked).padStart(2, '0')}`;
    call.classList.toggle('is-up', now >= TALK && now < BYE);
    for (const el of timed) el.classList.toggle('is-sent', now >= +el.dataset.at);
    if (!picked) show(Math.max(rows.findLastIndex((row) => now >= +row.dataset.at), 0));
  };

  const stop = () => {
    clearInterval(tick);
    tick = 0;
  };
  const play = () => {
    stop();
    now = 0;
    picked = false;
    call.classList.remove('is-playing');
    void call.offsetWidth; // restarts the CSS animations
    call.classList.add('is-playing');
    paint();
    tick = setInterval(() => {
      if (!seen || document.hidden) return;
      now += STEP;
      paint();
      if (now >= END) stop();
    }, STEP);
  };

  const pick = (event) => {
    const row = event.target.closest('[data-msg]');
    if (!row) return;
    picked = true;
    show(+row.dataset.msg);
  };
  for (const row of rows) {
    row.disabled = false;
    row.addEventListener('pointermove', pick); // a row that appears under a resting pointer is not a choice
  }
  call.addEventListener('focusin', pick);
  call.addEventListener('click', pick);

  if (still.matches) return; // the finished call, every row still selectable
  replay.hidden = false;
  replay.addEventListener('click', play);
  play();
  new IntersectionObserver(([entry]) => {
    seen = entry.isIntersecting;
    call.classList.toggle('is-paused', !seen);
  }, { threshold: 0.3 }).observe(call);
})();
