// The home page's small behaviours. Every page is complete without this file.
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)');

  // Name the visitor's system on the download button, when it is one Sonare has a build for.
  const download = document.querySelector('[data-download]');
  if (download) {
    const ua = navigator.userAgent;
    const os = /Android|iPhone|iPad/.test(ua) ? null
      : /Windows/.test(ua) ? 'Windows'
      : /Mac OS X/.test(ua) ? 'macOS'
      : /Linux/.test(ua) ? 'Linux' : null;
    if (os) download.querySelector('span').textContent = download.dataset.download.replace('{os}', os);
  }

  const copy = document.querySelector('[data-copy]');
  if (copy && navigator.clipboard) {
    copy.hidden = false;
    copy.addEventListener('click', async () => {
      const status = copy.parentElement.querySelector('[role=status]');
      try {
        await navigator.clipboard.writeText(document.querySelector('[data-cmd]').textContent);
      } catch {
        return; // refused by the browser: the command stays on screen to be selected
      }
      copy.classList.add('is-done');
      status.textContent = copy.dataset.done;
      setTimeout(() => {
        copy.classList.remove('is-done');
        status.textContent = '';
      }, 1600);
    });
  }

  // The theme's search box is in English only: give it the word of its button, in the page's language.
  document.addEventListener('focusin', ({ target }) => {
    const input = target.shadowRoot?.querySelector('input[name=search]');
    const word = document.querySelector('.md-search__button')?.textContent.trim();
    if (!input || !word) return;
    input.placeholder = word;
    input.setAttribute('aria-label', word);
  });

  // The app window's tabs. With room to spare the section is a track: scrolling it walks the screens.
  const road = document.querySelector('.track');
  const tabs = road?.querySelector('[role=tablist]');
  if (tabs) {
    const all = [...tabs.querySelectorAll('[role=tab]')];
    const stick = road.querySelector('.track__stick');
    const roomy = matchMedia('(min-width: 44em) and (min-height: 30em) and (prefers-reduced-motion: no-preference)');
    let track = false;
    const panels = all.map((tab) => document.getElementById(tab.getAttribute('aria-controls')));
    let wanted = 0;
    const select = async (tab) => {
      const i = all.indexOf(tab);
      wanted = i;
      for (const other of all) {
        const on = other === tab;
        other.setAttribute('aria-selected', on);
        other.tabIndex = on ? 0 : -1;
      }
      tabs.style.setProperty('--i', i);
      // Phones: the chosen tab comes into view inside the bar, and the page stays where it is.
      tabs.scrollTo({ left: tab.offsetLeft - (tabs.clientWidth - tab.offsetWidth) / 2, behavior: 'smooth' });
      for (const panel of [panels[i - 1], panels[i], panels[i + 1]]) panel?.classList.add('is-seen');
      const picture = [...panels[i].querySelectorAll('img')].find((img) => getComputedStyle(img).display !== 'none');
      // No blank frame: the screen on show stays until the next picture is ready.
      if (picture && !picture.complete) await picture.decode().catch(() => {});
      if (wanted === i) panels.forEach((panel, n) => panel.classList.toggle('is-on', n === i));
    };
    // The page position where the track starts, and how far it runs.
    const span = () => ({
      from: scrollY + road.getBoundingClientRect().top - parseFloat(getComputedStyle(stick).top),
      run: road.offsetHeight - stick.offsetHeight,
    });
    const follow = () => {
      if (!track) return;
      const { from, run } = span();
      const at = Math.min(Math.max((scrollY - from) / run, 0), 1) * all.length;
      const i = Math.min(Math.floor(at), all.length - 1);
      if (all[i].getAttribute('aria-selected') !== 'true') select(all[i]);
      tabs.style.setProperty('--p', at - i);
    };
    // On the track the scroll position picks the screen, so a tab only scrolls there.
    const open = (tab) => {
      if (!track) return select(tab);
      const { from, run } = span();
      // 2px inside the share, so rounding cannot land on the screen before.
      scrollTo({ top: from + (run * all.indexOf(tab)) / all.length + 2, behavior: 'smooth' });
    };

    tabs.hidden = false;
    panels[1]?.classList.add('is-seen');
    tabs.addEventListener('click', (event) => {
      const tab = event.target.closest('[role=tab]');
      if (tab) open(tab);
    });
    tabs.addEventListener('keydown', (event) => {
      const at = all.indexOf(event.target);
      const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: all.length - 1 }[event.key];
      if (to === undefined) return;
      event.preventDefault();
      const tab = all[(to + all.length) % all.length];
      tab.focus();
      open(tab);
    });

    let frame = 0;
    const onScroll = () => {
      frame ||= requestAnimationFrame(() => {
        frame = 0;
        follow();
      });
    };
    new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) addEventListener('scroll', onScroll, { passive: true });
      else removeEventListener('scroll', onScroll);
      onScroll();
    }).observe(road);
    const layout = () => {
      track = roomy.matches;
      road.classList.toggle('is-live', track);
      follow();
    };
    roomy.addEventListener('change', layout);
    addEventListener('resize', onScroll);
    layout();
  }

  // Sections below the fold fade in once.
  if (!still.matches && 'IntersectionObserver' in window) {
    const seen = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.remove('is-below');
        seen.unobserve(entry.target);
      }
    }, { rootMargin: '0px 0px -40px' });
    for (const section of document.querySelectorAll('[data-reveal]')) {
      if (section.getBoundingClientRect().top < innerHeight) continue;
      section.classList.add('is-below');
      seen.observe(section);
    }
  }
})();
