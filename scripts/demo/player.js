// In place of Ardor's transport: an event on a known element mounts the screen recorded for it.
UI.transport = (() => {
  let now = "home";
  // inside the site the demo follows its light or dark theme; opened alone it is dark
  const host = parent.document.body;
  const theme = () => (host.dataset.mdColorScheme === "default" ? "light" : "dark");
  // a part that several screens share is stored once, in DEMO.pool
  const expand = (value) => {
    if (Array.isArray(value)) return value.map(expand);
    if (!value || typeof value !== "object") return value;
    if ("$" in value) return expand(DEMO.pool[value.$]);
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, expand(item)]));
  };
  const show = (name) => {
    // a mount rebuilds the page: the lists keep where they were
    const kept = [...UI.els].filter(([, el]) => el.scrollTop).map(([id, el]) => [id, el.scrollTop]);
    now = name;
    UI.receive({ ...expand(DEMO.screens[name].mount), theme: theme() });
    UI.setTheme(theme()); // the app's appearance panel applies the recorded mode while mounting
    for (const [id, top] of kept) if (UI.els.get(id)) UI.els.get(id).scrollTop = top;
  };
  const follow = new MutationObserver(() => show(now));
  follow.observe(host, { attributeFilter: ["data-md-color-scheme"] });
  // closing a side list is only style (shell.css): no screen of its own
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".list-toggle")) return;
    document.querySelector(".panes")?.classList.toggle("wide");
  });
  return {
    event: (id, name, data) => {
      const to = DEMO.screens[now].on[`${id} ${name} ${JSON.stringify(data ?? null)}`];
      if (to) show(to);
    },
    rows() {},
    upload: async () => ({ ok: false }),
    start: () => show("home"),
  };
})();
