const { render: renderSchools, act: schoolClick, publishedProviderKind } = window.overeduSchools;
const $ = (s) => document.querySelector(s),
  I = icons,
  modal = $("dialog");
const esc = (s) =>
  String(s ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const unique = (arr) => [...new Set(arr.filter(Boolean))];
const tabs = [
  "留学服务",
  "留学机构",
  "咨询行家",
  "留学问答",
  "留学攻略",
  "我的收藏",
  "浏览记录",
  "咨询草稿",
];
const countries = [
  "英国",
  "美国",
  "日本",
  "澳大利亚",
  "加拿大",
  "新加坡",
  "中国香港",
  "韩国",
  "法国",
  "德国",
  "新西兰",
  "意大利",
  "马来西亚",
  "俄罗斯",
  "西班牙",
  "爱尔兰",
  "中国澳门",
  "瑞士",
  "荷兰",
  "泰国",
  "新加坡",
  "匈牙利",
  "瑞典",
  "波兰",
  "新西兰",
  "阿根廷",
];
const stages = {
  本科: /本科|日本大学|学士/,
  硕士: /硕士|研究生|硕博/,
  博士: /博士|硕博/,
  高中及以下: /高中|小学|初中|低龄|中学/,
  留学预科: /预科/,
  艺术留学: /艺术|作品集|动漫|设计|音乐/,
  背景提升: /背景提升|科研|研学|夏校/,
  签证服务: /签证/,
};
function classify(text) {
  const normal = text
    .replaceAll("澳新", "澳大利亚新西兰")
    .replaceAll("澳洲", "澳大利亚")
    .replaceAll("新家坡", "新加坡")
    .replaceAll("赴日", "日本");
  return {
    dest: unique(
      countries.filter((c) => normal.includes(c.replace("中国", ""))),
    ),
    stage: Object.keys(stages).filter((k) => stages[k].test(normal)),
  };
}
hydrateCatalog();
const orgs = Object.values(catalog.agencies);
const rows = [];
function add(type, list) {
  list.forEach((r, i) => {
    Object.assign(r, { type, id: r.localId || `${type}-${i}` });
    rows.push(r);
  });
}
const services = catalog.services;
add(0, services);
add(1, orgs);
add(2, catalog.people);
for (const [i, list] of [questions, guides].entries())
  add(
    3 + i,
    list.map(([name, topic, desc, ...parts]) => ({ name, topic, desc, parts })),
  );
for (const r of services) {
  Object.assign(r, classify(r.name));
  r.agency = catalog.agencies[r.org];
  if (db.edits[r.agency.id]?.city) r.city = r.agency.city;
  r.title =
    r.customTitle || r.name.split(/[·~]/).pop().replace("新家坡", "新加坡");
  r.desc = r.agency.name;
}
for (const r of orgs) {
  r.offers = services.filter((s) => s.org === r.url && !s.offline);
  for (const k of ["dest", "stage"])
    r[k] = unique(r.offers.flatMap((s) => s[k]));
  r.desc =
    r.campus?.replaceAll("|", " · ") ||
    r.offers.map((s) => s.title).join(" · ");
}
for (const r of catalog.people) {
  Object.assign(r, classify(r.areas));
  if (db.edits[catalog.agencies[r.org]?.id]?.city)
    r.city = catalog.agencies[r.org].city;
  r.desc = r.areas;
}
const preferred = [
  "北京新通留学·英国硕士留学",
  "美国本科申请",
  "日本大学动漫班",
  "广州新通留学·香港硕士留学",
  "新加坡留学申请",
  "澳大利亚留学规划",
  "加拿大研究生申请课程",
  "艺术留学作品集培训",
];
const featured = preferred
  .map((name) => services.find((r) => r.name === name))
  .filter(Boolean);
const all = unique([...featured, ...rows]).filter((r) => !r.offline);
const byId = (id) => rows.find((r) => r.id === id);
const scopedKey = (k) => {
  const a = localStorage.getItem("zdSession");
  return "zhidu-" + (a ? a + "-" : "") + k;
};
const read = (key, fallback) =>
  JSON.parse(localStorage.getItem(scopedKey(key)) || "null") ?? fallback;
const save = (k, v) => localStorage.setItem(scopedKey(k), JSON.stringify(v));
let stars = read("stars", []),
  seen = read("seen", []),
  drafts = read("drafts", {}),
  compare = [],
  grid = false,
  more = {},
  sort = 0;
const empty = {
  kind: "",
  region: "",
  source: "",
  facet: "",
  saved: "",
  record: "",
  view: "",
  ref: "",
  shop: "",
  tab: 0,
  q: "",
  dest: "",
  stage: "",
  city: "",
  topic: "",
  page: 1,
  id: "",
};
function parse() {
  const p = new URLSearchParams(location.hash.slice(1)),
    s = { ...empty };
  for (const k of Object.keys(s)) if (p.has(k)) s[k] = p.get(k);
  if (s.record || (!p.has("view") && s.region)) s.view = "schools";
  s.tab = (+s.tab) in tabs ? +s.tab : 0;
  s.page = Math.max(1, parseInt(s.page) || 1);
  return s;
}
const homepageTitle = document.title;
let state = parse();
function update(patch, reset = false) {
  const old = state;
  history.replaceState({ ...history.state, scroll: window.scrollY }, "");

  if (reset) {
    more = {};
    sort = 0;
  }
  state = { ...(reset ? empty : state), page: 1, id: "", ...patch };
  const p = new URLSearchParams(
    Object.entries(state).filter(([k, v]) => v !== empty[k]),
  );
  history.pushState({ id: state.id }, "", "#" + p);
  render();
  if (state.view || old.view || state.id || old.id) window.scrollTo(0, 0);
  else {
    if (reset && !state.q) window.scrollTo(0, 0);
    else if (patch.page || patch.q !== undefined)
      $("#results").scrollIntoView();
  }
}
history.scrollRestoration = "manual";
window.onpopstate = () => {
  state = parse();
  render();
  window.scrollTo(0, history.state?.scroll || 0);
};
function button(action, val, label, cls = "", title = "") {
  return `<button data-${action}="${esc(val)}" class="${cls}" ${title ? `aria-label="${title}" title="${title}"` : ""}>${label}</button>`;
}
const iconBtn = (key, val, icon, title, cls) =>
  button(key, val, I[icon], cls, title);
function star(r) {
  const on = stars.includes(r.id);
  return iconBtn(
    "star",
    r.id,
    "Star",
    on ? "取消收藏" : "收藏",
    on ? "saved" : "star",
  );
}
function filter(key, name, opts, limit) {
  return `<div class="filter"><strong>${name}</strong><div>${["", ...opts].map((v, i) => (more[key] || i <= limit || v === state[key] ? button(key, v, esc(v || "全部"), state[key] === v ? "active" : "") : "")).join("")}</div>${opts.length > limit ? button("more", key, (more[key] ? "收起" : "更多") + I.ChevronDown, "more") : ""}</div>`;
}
function filterBar() {
  const t = state.tab,
    scope = rows.filter((r) => r.type === t);
  if (t >= 5) return "";
  if (t >= 3)
    return filter("topic", "内容分类", unique(scope.map((r) => r.topic)), 8);
  const options = (k, arr) =>
    unique([...arr, ...scope.flatMap((r) => r[k])]).filter((v) =>
      scope.some((r) => r[k].includes(v)),
    );
  return (
    filter("dest", "留学目的地", options("dest", countries), 7) +
    filter(
      "city",
      "服务城市",
      options("city", [
        "北京",
        "上海",
        "广州",
        "深圳",
        "杭州",
        "南京",
        "成都",
        "武汉",
        "重庆",
        "天津",
        "济南",
      ]),
      10,
    ) +
    (t === 2
      ? ""
      : filter("stage", "服务类别", options("stage", Object.keys(stages)), 9))
  );
}
function match(r) {
  return (
    (!state.dest || r.dest?.includes(state.dest)) &&
    (!state.stage || r.stage?.includes(state.stage)) &&
    (!state.city || state.city === r.city)
  );
}
function results() {
  const t = state.tab;
  const pool =
    t === 5
      ? stars.map(byId)
      : t === 6
        ? seen.map(byId)
        : t === 7
          ? Object.keys(drafts).reverse().map(byId)
          : all.filter((r) => r.type === t);
  const words = state.q
    .toLowerCase()
    .replace(/澳洲/g, "澳大利亚")
    .replace(/(留学|本科|硕士|博士|研究生|申请|预科|作品集)/g, " $1 ")
    .trim()
    .split(/\s+/);
  const res = pool.filter((r) => {
    if (!r || !match(r)) return false;
    const test = (s) =>
      words.every((w) =>
        [
          s.name,
          s.title,
          tabs[s.type],
          s.type === 0 ? "留学" : "",
          s.desc,
          s.city,
          s.topic,
          ...(s.dest || []),
          ...(s.stage || []),
          ...(s.parts || []),
        ]
          .join(" ")
          .toLowerCase()
          .includes(w),
      );
    return r.offers
      ? r.offers.some((s) => match(s) && (test(s) || test(r)))
      : test(r);
  });
  if (sort === 1) res.sort((a, b) => a.name.localeCompare(b.name, "zh"));
  if (sort === 2)
    res.sort(
      (a, b) => Number(stars.includes(b.id)) - Number(stars.includes(a.id)),
    );
  return res;
}
function badges(r) {
  const tags =
    r.type >= 3
      ? [r.topic, tabs[r.type]]
      : r.type === 1
        ? [`${r.offers.length} 项服务`, ...r.dest]
        : [...r.dest, ...r.stage, r.style];
  return `<span class="badges">${(tags.filter(Boolean).length
    ? tags.filter(Boolean)
    : [r.type === 2 ? "留学咨询" : "出国留学"]
  )
    .slice(0, 3)
    .map((v) => `<i>${esc(v)}</i>`)
    .join("")}</span>`;
}
function picture(r) {
  if (r.type === 2) return portrait(r, "pic avatar");
  if (r.type === 3) return `<span class="pic question">${I.CircleHelp}</span>`;
  const dest = r.dest?.[0]?.replace("中国", "");
  const img = [
    "美国",
    "英国",
    "日本",
    "加拿大",
    "新加坡",
    "香港",
    "法国",
    "德国",
    "韩国",
    "澳大利亚",
    "意大利",
  ].includes(dest)
    ? dest
    : r.topic === "艺术留学" || r.stage?.includes("艺术留学")
      ? "设计"
      : "教室";
  return `<span class="pic" style="background-image:url(images/${img}.jpg)"></span>`;
}
function card(r) {
  return `<article>${button("open", r.id, `${picture(r)}<span class="body"><strong>${esc(r.title || r.name)}</strong><small>${esc(state.tab === 7 ? drafts[r.id] : r.desc)}</small>${badges(r)}<span class="meta">${r.city ? I.MapPin + esc(r.city) + "<u></u>" : ""}${r.type === 0 ? I.GraduationCap + "留学服务" : r.type === 1 ? I.Building2 + "留学机构" : r.type === 2 ? I.Users + "留学顾问" : I.BookOpen + "知渡编辑部"}</span></span>`, "entry")}${star(r)}${r.type < 2 ? button("compare", r.id, compare.includes(r.id) ? "已加入对比" : "＋ 对比", "compare") : ""}${button("open", r.id, (r.type === 2 ? "去咨询" : r.type === 3 ? "查看回答" : r.type === 4 ? "阅读攻略" : "查看详情") + I.ChevronRight, "view")}</article>`;
}
function listings() {
  const res = results(),
    pages = Math.ceil(res.length / 8),
    n = Math.min(pages || 1, state.page);
  const heading = `<div class="heading"><h2>${tabs[state.tab]}</h2><small>共 <b>${res.length}</b> 条</small><label><select aria-label="排序">${["综合排序", "名称排序", "收藏优先"].map((s, i) => `<option value="${i}" ${i === sort ? "selected" : ""}>${s}</option>`).join("")}</select>${I.ChevronDown}</label>${iconBtn("grid", 0, "List", "列表视图", !grid ? "blue" : "")}${iconBtn("grid", 1, "LayoutGrid", "网格视图", grid ? "blue" : "")}</div>`;
  const paging = unique([1, n - 1, n, n + 1, pages]).filter(
    (i) => i >= 1 && i <= pages,
  );
  const nav =
    pages > 1
      ? `<div class="pages">${n > 1 ? button("page", n - 1, I.ChevronLeft) : ""}${paging.map((i, j) => (i - paging[j - 1] > 1 ? "…" : "") + button("page", i, i, i === n ? "primary" : "")).join("")}${n < pages ? button("page", n + 1, I.ChevronRight) : ""}</div>`
      : "";
  $("#results").innerHTML =
    heading +
    (state.q ? button("q", "", esc(state.q) + I.X, "query") : "") +
    `<div class="${grid ? "grid" : ""}">${res
      .slice((n - 1) * 8, n * 8)
      .map(card)
      .join("")}</div>` +
    (res.length
      ? nav
      : `<div class="empty">${I.Search}<p>${state.tab >= 5 && !state.q ? "这里还没有记录" : "没有找到匹配的内容"}</p>${button("tab", state.tab >= 5 ? 0 : state.tab, "重新浏览", "blue")}</div>`);
}
function side() {
  return `<section class="panel experts"><h2>${I.Users}咨询留学行家${button("tab", 2, "更多" + I.ChevronRight)}</h2>${catalog.people
    .slice(0, 2)
    .map(
      (r) =>
        `<div>${button("open", r.id, `${portrait(r)}<strong>${esc(r.name)}</strong>`)}${button("ask", r.id, "去咨询", "ask")}<small>${esc(r.desc)}</small></div>`,
    )
    .join(
      "",
    )}${button("tab", 7, I.MessageCircle + "我的咨询草稿（" + Object.keys(drafts).length + "）", "drafts")}</section>
<section class="panel trends"><h2>${I.Flame}热门问答</h2>${rows
    .filter((r) => r.type === 3)
    .slice(0, 5)
    .map((r, i) =>
      button("open", r.id, `<b>${i + 1}</b><span>${esc(r.name)}</span>`),
    )
    .join("")}</section>
<section class="panel info"><h2>热门机构</h2>${orgs
    .slice(0, 5)
    .map((r) => button("open", r.id, esc(r.name) + I.ChevronRight))
    .join("")}</section>`;
}

function box(title, body, r) {
  modal.innerHTML = `<div class="detail"><div class="heading"><b>${title}</b>${r ? star(r) : ""}${iconBtn("close", 1, "X", "关闭")}</div>${body}</div>`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
const link = (r) =>
  !r.url?.startsWith("https://")
    ? ""
    : `<a class="out" target="_blank" rel="noreferrer" href="${esc(r.url)}">查看教育宝原页 ${I.ExternalLink}</a>`;
function facts(data) {
  return `<dl>${Object.entries(data)
    .filter(([, v]) => v)
    .map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`)
    .join("")}</dl>`;
}
function related(arr) {
  return arr
    .map((r) =>
      button("open", r.id, esc(r.title || r.name) + I.ChevronRight, "related"),
    )
    .join("");
}
function ask(r, context = "") {
  const text =
    (drafts[r.id] ||
      `您好，我想了解${r.type === 2 ? "留学申请规划" : r.title || r.name}。\n我的学习背景：\n计划入学时间：\n希望了解：服务流程、费用明细和时间安排。`) +
    (context ? "\n" + context : "");
  box(
    "咨询草稿",
    `<h2>${esc(r.title || r.name)}</h2><p>${esc(r.desc)}</p><textarea aria-label="咨询内容" maxlength="1500">${esc(text)}</textarea><p>仅保存在此浏览器，不会自动发送。可复制内容后前往原页面咨询。</p><div class="actions">${button("save", r.id, "保存草稿", "outline") + button("senddraft", r.id, "在线咨询", "primary")}${button("copy", r.id, "复制内容", "blue")}${drafts[r.id] ? button("delete", r.id, "删除草稿") : ""}</div><div role="status"></div>${link(r)}`,
  );
}
function comparison() {
  const items = compare.map(byId);
  box(
    "对比清单",
    `<div class="comparebox">${items.map((r) => `<section><h3>${esc(r.title || r.name)}</h3>${facts({ 城市: r.city, 机构: r.agency?.name || r.name, 目的地: r.dest.join("、") || "未注明", 服务类别: r.stage.join("、") || "未注明", 校区: (r.agency || r).campus?.replaceAll("|", "、") || "未注明", 服务费用: r.fee || "需向机构确认" })}${button("open", r.id, "查看详情", "blue")}</section>`).join("")}</div>`,
  );
}
function tray() {
  $("#tray").innerHTML = compare.length
    ? `<div class="wrap"><strong>对比 ${compare.length}/3</strong>${compare.map((id) => button("compare", id, `<span>${esc(byId(id).title || byId(id).name)}</span>${I.X}`)).join("")}${button("clear", 1, "清空")}${button("show", 1, "查看对比", "primary")}</div>`
    : "";
}
function render() {
  const r = byId(state.id),
    t = r?.type ?? state.tab;
  const schools = state.view === "schools";
  const providers = schools && (
    state.kind === publishedProviderKind ||
    state.record.startsWith("commercial-name-") ||
    state.record.startsWith("service-provider-")
  );
  modal.close();
  $("#profile").hidden = !r;
  $("#main-content > .hero").hidden = !!r;
  $("#directory").hidden = !!r;
  document.title = !r && t === 0 ? homepageTitle : (r ? r.title || r.name : tabs[t]) + " · 知渡留学";
  if (r) {
    seen = unique([r.id, ...seen]).slice(0, 100);
    save("seen", seen);
  }
  $("nav").innerHTML = tabs
    .slice(0, 5)
    .map((v, i) => i === 1 && publishedProviderKind
      ? button("providers", 1, v, providers ? "on" : "")
      : button("tab", i, v, !schools && i === t ? "on" : ""))
    .join("");
  $(".tools").innerHTML = [5, 6]
    .map((i) =>
      button(
        "tab",
        i,
        (i === 5 ? I.Star : I.History) + tabs[i],
        i === t ? "blue" : "",
      ),
    )
    .join("");
  $("nav").children[0].insertAdjacentHTML(
    "afterend",
    button("schools", 1, "学校查询", schools && !providers ? "on" : ""),
  );
  $("#sch").hidden = !schools;
  if (!schools) $("#sch").innerHTML = "";
  if (portalRender()) return;
  if (schools) {
    $("#directory").hidden =
      $("#main-content > .hero").hidden =
      $("#tray").hidden =
        true;
    $("#profile").innerHTML = "";
    renderSchools();
    return;
  }
  tray();
  if (r) {
    detail(r);
    return;
  }
  $("#profile").innerHTML = "";
  $("#search input").value = state.q;
  $("#search input").placeholder =
    [
      "搜索留学服务、机构或目的地",
      "搜索留学机构或服务",
      "搜索姓名或咨询方向",
      "搜索留学问题",
      "搜索申请攻略",
    ][t] || "搜索当前列表";
  $("#main-content > .hero .hot").innerHTML =
    "热门搜索" +
    ["英国留学", "美国本科", "日本留学", "艺术留学"]
      .map((v) => button("hot", v, v))
      .join("");
  $("#directory .filters").hidden = t >= 5;
  $("#directory .filters").innerHTML =
    filterBar() + button("tab", t, I.RotateCcw + "重置筛选", "reset");
  listings();
  $("aside").innerHTML = side();
}
function closeBox() {
  modal.close();
}
modal.oncancel = (e) => {
  e.preventDefault();
  closeBox();
};
$("#search").insertAdjacentHTML("afterbegin", I.Search);
$("#search").onsubmit = (e) => {
  e.preventDefault();
  update({ q: $("#search input").value.trim() });
};
document.onchange = (e) => {
  if (e.target.matches("#results select")) {
    sort = +e.target.value;
    state.page = 1;
    listings();
  }
};
let timer;
function notice(msg) {
  $("#notice").textContent = msg;
  clearTimeout(timer);
  timer = setTimeout(() => ($("#notice").textContent = ""), 2200);
}
document.onclick = async (e) => {
  if (e.target === modal) return closeBox();
  const b = e.target.closest("button");
  if (!b || !Object.keys(b.dataset).length) return;
  const [k, v] = Object.entries(b.dataset)[0],
    r = byId(v);
  if (schoolClick(k, v)) return;
  if (portalClick(k, v, b)) return;
  if (detailClick(k, v, b)) return;
  switch (k) {
    case "providers":
      update({ view: "schools", kind: publishedProviderKind }, true);
      break;
    case "tab":
      update({ tab: +v }, true);
      window.scrollTo(0, 0);
      break;
    case "hot":
      update(
        v === "艺术留学"
          ? { stage: v }
          : v === "美国本科"
            ? { dest: "美国", stage: "本科" }
            : { dest: v.slice(0, 2) },
        true,
      );
      $("#directory .filters").scrollIntoView();
      break;
    case "more":
      more[v] = !more[v];
      render();
      break;
    case "open":
      if (!state.view && state.tab === 7 && !state.id && drafts[v])
        return ask(r);
      update({ id: v, view: "", ref: "", shop: "", page: state.page });
      break;
    case "close":
      closeBox();
      break;
    case "star":
      stars = stars.includes(v) ? stars.filter((x) => x !== v) : [v, ...stars];
      save("stars", stars);
      listings();
      if (state.id || modal.open) b.outerHTML = star(r);
      notice(stars.includes(v) ? "已加入我的收藏" : "已取消收藏");
      break;
    case "grid":
      grid = !!+v;
      listings();
      break;
    case "page":
      update({ page: +v });
      break;
    case "compare":
      if (compare.includes(v)) compare = compare.filter((x) => x !== v);
      else if (compare.length === 3)
        return notice("最多对比三项，请先移除一项");
      else compare.push(v);
      tray();
      syncCompare();
      listings();
      break;
    case "clear":
      compare = [];
      tray();
      syncCompare();
      listings();
      break;
    case "show":
      comparison();
      break;
    case "ask":
      startConsult(r);
      break;
    case "save":
      if (!$("dialog textarea").value.trim())
        return ($("dialog [role=status]").textContent = "请填写咨询内容");
      drafts[v] = $("dialog textarea").value;
      save("drafts", drafts);
      $("dialog [role=status]").innerHTML =
        "草稿已保存　" + button("tab", 7, "查看全部草稿", "blue");
      $("aside").innerHTML = side();
      listings();
      break;
    case "copy":
      try {
        await navigator.clipboard.writeText($("dialog textarea").value);
        $("dialog [role=status]").textContent = "已复制";
      } catch {
        $("dialog textarea").select();
        $("dialog [role=status]").textContent = "请手动复制选中文本";
      }
      break;
    case "delete":
      delete drafts[v];
      save("drafts", drafts);
      modal.close();
      listings();
      $("aside").innerHTML = side();
      notice("草稿已删除");
      break;
    default:
      update({ [k]: v });
  }
};
render();
