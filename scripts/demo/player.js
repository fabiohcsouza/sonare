// In place of Ardor's transport: an event on a known element mounts the screen recorded for it.
UI.transport = (() => {
  let now = "home"; // the screen on the page
  let phone = null; // the state of the phone drawn over it (DEMO.phone), or null
  let digits = ""; // typed on the keypad: the recorded phone brings its number field empty
  let tree = null; // the tree on the page, to know the node an event came from
  const edits = new Map(); // text typed in a field: kept over the next screen, as in the app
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
  // nodes are {id, t, p, c?, k?, on?}
  const find = (node, test) => {
    if (Array.isArray(node)) return node.reduce((hit, child) => hit || find(child, test), null);
    if (!node || typeof node !== "object") return null;
    if (test(node)) return node;
    return find(node.c, test);
  };
  const each = (node, visit) => {
    if (Array.isArray(node)) node.forEach((child) => each(child, visit));
    else if (node && typeof node === "object") {
      visit(node);
      each(node.c, visit);
    }
  };
  const paint = () => {
    // a mount rebuilds the page: the lists keep where they were
    const kept = [...UI.els].filter(([, el]) => el.scrollTop).map(([id, el]) => [id, el.scrollTop]);
    const mount = expand(DEMO.screens[now].mount);
    if (phone) {
      const part = expand(DEMO.phone[phone]);
      const kids = mount.tree.c;
      const fab = kids.findIndex((child) => child.k === "fab");
      if (fab >= 0) kids[fab] = part.fab;
      if (part.into === "shell") {
        const shell = kids.find((child) => child.t === "app-shell");
        const end = shell.c.findIndex((child) => child.t === "statusbar");
        shell.c.splice(end < 0 ? shell.c.length : end, 0, part.dialer);
      } else if (fab >= 0) {
        kids.splice(fab + 1, 0, part.dialer);
      }
      const number = find(part.dialer, (node) => node.k === "number");
      if (number) number.p.value = digits;
      const message = find(part.dialer, (node) => node.k === "message");
      if (message) message.p.disabled = !digits;
    }
    each(mount.tree, (node) => {
      if (node.t === "input" && edits.has(node.k)) node.p.value = edits.get(node.k);
    });
    tree = mount.tree;
    UI.receive({ ...mount, theme: theme() });
    UI.setTheme(theme()); // the app's appearance panel applies the recorded mode while mounting
    for (const [id, top] of kept) if (UI.els.get(id)) UI.els.get(id).scrollTop = top;
  };
  const show = (name) => {
    now = name; // the phone stays open over the next screen, as in the app
    paint();
  };
  const openPhone = (state) => {
    phone = state;
    if (!state) digits = "";
    paint();
  };
  // digits edit the phone on the page: a remount would flash it at every key
  const typed = () => {
    const panel = document.querySelector(".dialer");
    const number = panel && panel.querySelector('[data-key="number"] input');
    if (number) number.value = digits;
    const message = panel && panel.querySelector('[data-key="message"]');
    if (message) message.disabled = !digits;
  };
  const follow = new MutationObserver(paint);
  follow.observe(host, { attributeFilter: ["data-md-color-scheme"] });
  // closing a side list is only style (shell.css): no screen of its own
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".list-toggle")) return;
    document.querySelector(".panes")?.classList.toggle("wide");
  });
  return {
    event: (id, name, data) => {
      const address = `${id} ${name} ${JSON.stringify(data ?? null)}`;
      const held = phone && DEMO.phone[phone].on[address] !== undefined ? DEMO.phone[phone] : DEMO.screens[now];
      const to = held.on[address];
      if (to !== undefined) {
        if (to === null) openPhone(null);
        else if (to.startsWith("@")) openPhone(to.slice(1));
        else show(to);
        return;
      }
      if (!tree) return;
      const node = find(tree, (item) => item.id === id);
      const key = (node && node.k) || "";
      // text typed in a field stays in it over the next screen, as in the app
      if ((name === "change" || name === "submit") && node && node.t === "input" && key && key !== "number") {
        edits.set(key, String(data ?? ""));
        return;
      }
      // the open phone's number: typed in its field or on the keypad, and erased by delete
      if (!phone) return;
      if ((name === "change" || name === "submit") && key === "number") digits = String(data ?? "");
      else if (name === "click" && /^key-[0-9*#]$/.test(key)) digits += key.slice(4);
      else if (name === "click" && key === "number-delete") digits = digits.slice(0, -1);
      else return;
      typed();
    },
    rows() {},
    upload: async () => ({ ok: false }),
    start: () => show("home"),
  };
})();
