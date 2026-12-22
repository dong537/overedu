const $ = (selector) => document.querySelector(selector);
const I = icons;
const unique = (values) => [...new Set(values.filter(Boolean))];
const more = {};
const key = (name) => name;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

function read(name, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key(name))) ?? fallback;
  } catch {
    return fallback;
  }
}

function save(name, value) {
  localStorage.setItem(key(name), JSON.stringify(value));
}

function button(action, value, label, className = "", title = "") {
  return `<button data-${action}="${esc(value)}" class="${className}" ${title ? `aria-label="${esc(title)}" title="${esc(title)}"` : ""}>${label}</button>`;
}

function iconBtn(name, value, icon, title, className = "") {
  return button(name, value, I[icon], className, title);
}

function filter(name, label, options, limit = 8) {
  const values = ["", ...options];
  return `<div class="filter"><strong>${esc(label)}</strong><div>${values
    .map((value, index) => {
      if (!more[name] && index > limit) return "";
      return button(name, value, esc(value || "全部"));
    })
    .join("")}</div>${options.length > limit ? button("more", name, (more[name] ? "收起" : "更多") + I.ChevronDown, "more") : ""}</div>`;
}

function panel(title, content, id = "") {
  return `<section class="panel block"${id ? ` id="${esc(id)}"` : ""}><h2>${title}</h2>${content}</section>`;
}

function layout(main, sidebar) {
  return `<div class="split"><div>${main}</div><div class="rail">${sidebar}</div></div>`;
}

function asset(name) {
  return `images/${encodeURIComponent(name)}.jpg`;
}

let state;
const empty = {
  kind: "",
  region: "",
  source: "",
  facet: "",
  saved: "",
  record: "",
  view: "schools",
  tab: 0,
  q: "",
  dest: "",
  stage: "",
  city: "",
  topic: "",
  page: 1,
  id: "",
};

Object.assign(window, {
  unique,
  read,
  save,
  esc,
  button,
  iconBtn,
  filter,
  panel,
  layout,
  asset,
  update,
  notice,
});
Object.defineProperty(window, "state", {
  configurable: true,
  get: () => state,
  set: (value) => {
    state = value;
  },
});

function parseRoute() {
  const params = new URLSearchParams(location.hash.slice(1));
  const route = { ...empty };
  for (const name of Object.keys(route)) {
    if (params.has(name)) route[name] = params.get(name);
  }
  route.view = "schools";
  route.page = Math.max(1, Number.parseInt(route.page, 10) || 1);
  return route;
}

function render() {
  state = parseRoute();
  $("#sch").hidden = false;
  renderSchools();
}

function update(patch, reset = false) {
  state = { ...(reset ? empty : state), page: 1, id: "", ...patch, view: "schools" };
  const params = new URLSearchParams(
    Object.entries(state).filter(([name, value]) => value !== empty[name]),
  );
  params.set("view", "schools");
  history.pushState({}, "", `#${params}`);
  render();
}

function notice(message) {
  const status = $("#notice");
  status.textContent = message;
  clearTimeout(notice.timer);
  notice.timer = setTimeout(() => {
    status.textContent = "";
  }, 2200);
}

const renderSchools = window.overeduSchools.render;
const schoolClick = window.overeduSchools.act;

document.addEventListener("click", (event) => {
  const control = event.target.closest("button[data-schoolitem], button[data-schools], button[data-schoolback], button[data-schoolbook], button[data-schoolstar], button[data-schoolcopy], button[data-schooljson], button[data-screload], button[data-schot], button[data-screset], button[data-scpage], button[data-scq], button[data-more], button[data-sckind], button[data-region], button[data-source], button[data-facet]");
  if (!control) return;
  const [action, value] = Object.entries(control.dataset)[0];
  schoolClick(action, value);
});

function normalizePublicRoute() {
  state = parseRoute();
  $("#sch").hidden = false;
  renderSchools();
}

window.addEventListener("popstate", normalizePublicRoute);
window.addEventListener("hashchange", normalizePublicRoute);

if (!location.hash) {
  history.replaceState({}, "", `${location.pathname}${location.search}#view=schools`);
}
state = parseRoute();
renderSchools();
