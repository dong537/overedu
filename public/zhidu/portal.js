const demo = "13800000000";
const dbKey = "zd-portal-3";
const makeId = () => crypto.randomUUID();
const day = (delta = 0) => {
  let d = new Date();
  d.setDate(d.getDate() + delta);
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
};
const stamp = () =>
  new Date().toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
const base = { owner: demo, shop: "1-0", target: "0-80" };
const loadDB = () =>
  JSON.parse(localStorage.getItem(dbKey)) || {
    users: {
      [demo]: { name: "林知夏", dest: "英国", stage: "硕士", city: "北京" },
    },
    applications: {},
    edits: {},
    additions: [],
    chats: [
      {
        ...base,
        id: "demo-chat",
        messages: [
          {
            msg: "我想申请英国硕士，第一次咨询需要准备哪些材料？",
            time: "示例消息",
          },
          {
            msg: "可以先整理成绩单、目标专业和计划入学时间。你比较关注哪些院校？",
            agent: true,
            time: "示例回复",
          },
        ],
        unread: "user",
      },
    ],
    bookings: [
      {
        ...base,
        id: "example",
        date: day(2),
        slot: "14:00",
        mode: "电话咨询",
        notes: "想了解跨专业申请",
        status: "待确认",
      },
      {
        ...base,
        id: "done",
        target: "0-81",
        date: day(-3),
        slot: "10:00",
        mode: "到访面谈",
        campus: "国贸网点",
        status: "已完成",
      },
    ],
    reviews: [],
  };
let db = loadDB(),
  uid = localStorage.getItem("zdSession"),
  pending = null,
  otp = null,
  filterStatus = "",
  activeRating = 5;
const persist = () => localStorage.setItem(dbKey, JSON.stringify(db));
if (!localStorage.getItem(dbKey)) persist();
function hydrateCatalog() {
  for (const addition of db.additions) {
    const r = { ...addition, ...db.edits[addition.localId] };
    if (r.type === 1) catalog.agencies[r.url] = r;
    else (r.type === 2 ? catalog.people : catalog.services).push(r);
  }
  [catalog.services, Object.values(catalog.agencies), catalog.people].forEach(
    (group, t) =>
      group.forEach((r, i) =>
        Object.assign(r, db.edits[r.localId || t + "-" + i] || {}),
      ),
  );
}
const ownerOf = (r) =>
  r.type === 1 ? r : r.agency || catalog.agencies[r.org] || r;
const me = () => db.users[uid];
const personName = (k) => db.users[k]?.name || "学员";
const titleOf = (r) => esc(r.title || r.name);
const mine = (key, admin = false) =>
  db[key].filter((o) => (admin ? o.shop === shopId() : o.owner === uid));
const shopId = () =>
  byId(state.shop)?.type === 1 || byId(state.shop)?.type === 2
    ? state.shop
    : localStorage.getItem("zdShop-" + uid) || "1-0";
const adminView = () => state.view.startsWith("manage");
const toView = (view, ref = "", shop = "") => {
  filterStatus = "";
  update({ view, ref, shop }, true);
};
const userMenu = {
  center: ["LayoutDashboard", "个人中心"],
  messages: ["MessagesSquare", "在线咨询"],
  appointments: ["CalendarDays", "我的预约"],
  feedback: ["Star", "我的评价"],
  answers: ["CircleHelp", "我的问答"],
  library: ["Bookmark", "我的收藏"],
  recent: ["History", "浏览记录"],
  settings: ["Settings", "个人资料"],
};
const adminMenu = {
  manage: ["LayoutDashboard", "工作台"],
  manageChat: ["MessagesSquare", "咨询接待"],
  manageBookings: ["CalendarDays", "预约管理"],
  manageFeedback: ["Star", "评价管理"],
  manageService: ["GraduationCap", "服务管理"],
  manageTeam: ["Users", "顾问管理"],
  manageShop: ["Store", "机构资料"],
};
const screens = {
  ...userMenu,
  ...adminMenu,
  join: ["Building2", "机构入驻"],
  login: ["UserRound", "登录"],
  signup: ["UserRound", "注册"],
};
const goBtn = (key, text, cls = "") =>
  button("view", key, text || screens[key][1], cls);
const smallEmpty = (s = "暂无记录") =>
  `<div class="blank">${I.Inbox}<p>${esc(s)}</p>${button("tab", 0, "浏览留学服务", "blue")}</div>`;
const screenCard = (title, body, action = "") =>
  `<section class="sheet panel"><div class="sheetTitle"><h2>${title}</h2>${action}</div>${body}</section>`;
const field = (name, label, value = "", placeholder = "", attrs = "") =>
  `<label class="fld">${label}<input name="${name}" value="${esc(value)}" placeholder="${esc(placeholder)}" maxlength="60" ${attrs}></label>`;
const area = (name, label, val = "", ph = "", attrs = "") =>
  `<label class="fld">${label}<textarea name="${name}" maxlength="1000" placeholder="${esc(ph)}" ${attrs}>${esc(val)}</textarea></label>`;
const choose = (name, label, options, val) =>
  `<label class="fld">${label}<select name="${name}">${options.map((o) => `<option ${o === val ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></label>`;
const act = (k, v, title, cls = "outline") => button(k, v, title, cls);
const submit = (title) =>
  `<div class="error" role="alert"></div><button type="submit" class="primary">${title}</button>`;
const formBox = (type, content, title, ref = "") =>
  `<form class="workform" data-flow="${type}" data-ref="${esc(ref)}">${content}${submit(title)}</form>`;
const utilBtn = (icon, key, name) => goBtn(key, I[icon] + name);
function utility() {
  const unread = uid
    ? mine("chats").filter((c) => c.unread === "user").length
    : 0;
  $("#utility").innerHTML =
    `<div class="wrap">${utilBtn("MessagesSquare", "messages", "在线咨询" + (unread ? " · " + unread : ""))}${utilBtn("CalendarDays", "appointments", "我的预约")}<span></span>${goBtn("join", "机构入驻")}${goBtn("manage", "机构后台")}<u></u>${me() ? utilBtn("UserRound", "center", esc(me().name)) + button("logout", 1, "退出") : goBtn("login", "登录", "blue") + goBtn("signup", "免费注册")}</div>`;
}
function requireUser(fn, role = false) {
  if (me()) return fn();
  pending = fn;
  auth(false, role);
}
function switchUser(id) {
  uid = id;
  if (id) localStorage.setItem("zdSession", id);
  else localStorage.removeItem("zdSession");
  stars = read("stars", []);
  seen = read("seen", []);
  drafts = read("drafts", {});
  compare = [];
}
function enter(id, role) {
  const next = pending;
  pending = null;
  switchUser(id);
  modal.close();
  if (next) {
    render();
    next();
  } else toView(role ? "manage" : "center");
}
function auth(reg = false, role = false) {
  otp = null;
  box(
    reg ? "创建知渡账号" : role ? "机构登录" : "学员登录",
    `<div class="auth"><div class="switch">${button("auth", "student", "学员登录", !role && !reg ? "active" : "")}${button("auth", "org", "机构登录", role && !reg ? "active" : "")}${button("auth", "register", "免费注册", reg ? "active" : "")}</div>
<h2>${reg ? "开启你的留学计划" : role ? "进入机构工作台" : "欢迎回来"}</h2>
${formBox(reg ? "register" : "signin", field("mobile", "手机号码", "", "请输入 11 位模拟手机号", 'inputmode="numeric" pattern="1[0-9]{10}" required') + `<div class="pin">${field("code", "验证码", "", "6 位数字", 'required inputmode="numeric" pattern="[0-9]{6}"')}<button type="button" data-code="1">获取验证码</button></div><small class="hint">演示模式，请使用虚构资料。验证码仅在本页面显示。</small>` + (reg ? field("name", "昵称", "", "如何称呼你？", "required") + `<label class="accept"><input type="checkbox" required>我了解这是本地原型，数据只保存在当前浏览器。</label>` : ""), reg ? "注册并登录" : "登录", role ? "org" : "student")}
${button("demo", role ? "org" : "student", role ? "一键体验机构后台" : "一键体验学员账号", "outline")}${role ? goBtn("join", "还没有店铺？申请入驻", "blue") : ""}</div>`,
  );
}
function portalRender() {
  utility();
  if (state.view !== "schools") $("nav .on")?.classList.toggle("on", !state.view);
  const page = state.view,
    desk = $("#desk"),
    on = Object.hasOwn(screens, page) && !state.id;
  desk.hidden = !on;
  $("#tray").hidden = on;
  if (!on) {
    pending = null;
    desk.innerHTML = "";
    return false;
  }
  $("#profile").hidden =
    $("#directory").hidden =
    $("#main-content > .hero").hidden =
      true;
  $("#profile").innerHTML = "";
  const admin = adminView();
  document.title = screens[page][1] + " · 知渡留学";
  const login = ["signup", "login"].includes(page);
  if (!me() || login) {
    desk.innerHTML = `<div class="gate panel"><h1>${page === "join" ? "让更多学生找到你的机构" : admin ? "知渡机构工作台" : "欢迎来到知渡留学"}</h1><p>${admin ? "集中接待咨询、管理预约与维护店铺。" : page === "join" ? "提交机构资料，开通展示主页和管理后台。" : "登录后可查看咨询记录、安排预约和管理评价。"}</p>${button("auth", page === "signup" ? "register" : admin ? "org" : "student", page === "signup" ? "注册" : "登录", "primary")}${button("demo", admin ? "org" : "student", "一键体验", "outline")}</div>`;
    pending = login ? null : () => render();
    auth(page === "signup", admin);
    return true;
  }
  const sid = shopId(),
    org = byId(sid) || orgs[0];
  const choices = unique([
    ...mine("chats").map((r) => r.shop),
    ...mine("bookings").map((r) => r.shop),
    ...orgs.map((o) => o.id),
    ...catalog.people.filter((p) => !p.org).map((p) => p.id),
  ]);
  const menu = admin ? adminMenu : userMenu;
  const left = `<div class="deskleft panel"><div class="identity">${admin ? mark(org) : `<span class="avatar">${esc(me().name[0])}</span>`}<div><strong>${admin ? "机构管理后台" : esc(me().name)}</strong><small>${admin ? "本机演示店铺" : "学员账号 · " + uid.slice(-4)}</small></div></div>
${admin ? `<select id="shopPicker" aria-label="切换演示店铺">${choices.map((id) => `<option value="${id}" ${sid === id ? "selected" : ""}>${esc(byId(id).name)}</option>`).join("")}</select>` : ""}
<div class="sidemenu">${Object.entries(menu)
    .map(([k, [ico, label]]) =>
      goBtn(k, I[ico] + label, k === page ? "active" : ""),
    )
    .join(
      "",
    )}${admin ? button("open", sid, I.ExternalLink + "查看主页") : button("tab", 7, I.FileText + "咨询草稿") + button("schoolbook", 1, I.GraduationCap + "学校收藏")}${goBtn(admin ? "center" : "manage", I.ArrowUpRight + (admin ? "切换至学员端" : "机构工作台"))}</div></div>`;
  desk.innerHTML = `<div class="crumb">${button("tab", 0, "首页")}${I.ChevronRight}${admin ? "机构后台" : "个人中心"}${page === "center" ? "" : I.ChevronRight + screens[page][1]}</div><div class="deskgrid">${left}<div class="workspace">${workspace(page, admin, org)}</div></div><footer>本地交互演示 · 不会向真实机构发送消息、资料或预约</footer>`;
  const selected = $(".sidemenu .active");
  if (selected && innerWidth <= 800)
    selected.parentElement.scrollLeft = selected.offsetLeft - 30;
  const feed = $(".feed");
  if (feed) feed.scrollTop = feed.scrollHeight;
  return true;
}
function workspace(page, admin, org) {
  switch (page) {
    case "join":
      return joinPage();
    case "settings":
      return screenCard(
        "个人资料",
        formBox(
          "settings",
          field("name", "昵称", me().name, "", "required") +
            field("city", "所在城市", me().city) +
            field("dest", "意向目的地", me().dest) +
            choose(
              "stage",
              "申请阶段",
              ["未确定", ...Object.keys(stages)],
              me().stage,
            ),
          "保存修改",
        ),
      );
    case "answers":
      return screenCard(
        "我的回答",
        rows
          .filter((r) => r.type === 3 && read("answer-" + r.id, ""))
          .map(
            (r) =>
              `<div class="ticket">${button("open", r.id, titleOf(r) + I.ChevronRight, "blue")}<p>${esc(read("answer-" + r.id, ""))}</p></div>`,
          )
          .join("") || smallEmpty("暂无回答"),
        button("tab", 3, "去回答问题 ›", "blue"),
      );
    case "library":
    case "recent":
      return screenCard(
        screens[page][1],
        `<div class="twins">${(page === "library" ? stars : seen).map(byId).filter(Boolean).map(brief).join("") || smallEmpty()}</div>`,
        page === "recent"
          ? button("wipe", 1, "清空记录", "blue")
          : button("tab", 5, "管理收藏", "blue"),
      );
    case "messages":
    case "manageChat":
      return conversations(admin);
    case "appointments":
    case "manageBookings":
      return bookingPage(admin);
    case "feedback":
    case "manageFeedback":
      return feedbackPage(admin);
    case "manageShop":
    case "manageService":
    case "manageTeam":
      return shopTools(org, page);
    default:
      return overview(admin, org);
  }
}
function overview(admin, org) {
  const chats = mine("chats", admin),
    book = mine("bookings", admin),
    rev = mine("reviews", admin);
  const pendingBook = book.filter((o) => o.status === "待确认");
  const metrics = admin
    ? [
        [
          "manageChat",
          "待回复",
          chats.filter((c) => c.unread === "agent").length,
        ],
        ["manageBookings", "待确认", pendingBook.length],
        ["manageFeedback", "待回评", rev.filter((o) => !o.reply).length],
        ["manageService", "在架服务", org.offers?.length || 0],
      ]
    : [
        ["messages", "我的咨询", chats.length],
        ["appointments", "我的预约", book.length],
        ["feedback", "我的评价", rev.length],
        ["library", "我的收藏", stars.length],
      ];
  const cards = metrics
    .map(([k, t, n]) =>
      goBtn(k, `<span>${I[screens[k][0]]}${t}</span><strong>${n}</strong>`),
    )
    .join("");
  return (
    `<section class="welcome panel"><h2>${admin ? esc(org.name) : "你好，" + esc(me().name)}</h2><p>${admin ? "机构工作台 · " + day() : (me().dest || "探索全球留学目的地") + " · " + (me().stage || "完善你的留学计划")}</p>${admin ? button("open", org.id, "查看机构主页 " + I.MoveRight, "blue") : goBtn("settings", "编辑个人资料 " + I.Pencil, "blue")}</section><div class="metrics">${cards}</div>` +
    screenCard(
      admin ? "待处理预约" : "近期预约",
      book
        .filter((o) => ["待确认", "已确认"].includes(o.status))
        .slice(0, 3)
        .map((o) => bookingRow(o, admin))
        .join("") || smallEmpty("暂无待办预约"),
      goBtn(admin ? "manageBookings" : "appointments", "全部预约 ›", "blue"),
    ) +
    screenCard(
      "最近咨询",
      chats
        .slice(0, 3)
        .map((c) => chatPreview(c, admin))
        .join("") || smallEmpty("暂无咨询"),
      goBtn(admin ? "manageChat" : "messages", "查看全部 ›", "blue"),
    )
  );
}

function startConsult(r, text = "") {
  requireUser(() => {
    const shop = ownerOf(r).id;
    let c = mine("chats").find((c) => c.target === r.id);
    if (!c) {
      c = {
        id: makeId(),
        target: r.id,
        owner: uid,
        shop,
        messages: [
          {
            agent: true,
            msg: "你好，这里是知渡演示接待台。请告诉我你的意向专业、目标入学时间或想了解的服务。",
            time: stamp(),
          },
        ],
      };
      db.chats.unshift(c);
      persist();
    }
    localStorage.setItem("zdShop-" + uid, shop);
    toView("messages", c.id);
    $("#chattext").value = text || drafts[r.id] || "";
    $("#chattext").focus();
  });
}
const chatPeer = (c, admin) =>
  admin ? esc(personName(c.owner)) : esc(byId(c.shop).name);
function chatPreview(c, admin) {
  const other = chatPeer(c, admin);
  return button(
    "conversation",
    c.id,
    `<span class="avatar">${esc((admin ? personName(c.owner) : byId(c.shop).name)[0])}</span><span><strong>${other}</strong><small>${esc(c.messages.at(-1).msg)}</small></span>${c.unread === (admin ? "agent" : "user") ? "<em>新</em>" : ""}`,
    `chatlink ${c.id === state.ref ? "active" : ""}`,
  );
}
function conversations(admin) {
  const list = mine("chats", admin);
  if (!list.length)
    return screenCard(
      admin ? "咨询接待" : "在线咨询",
      smallEmpty("暂无咨询会话"),
    );
  const c = list.find((c) => c.id === state.ref) || list[0],
    r = byId(c.target);
  if (c.unread === (admin ? "agent" : "user")) {
    c.unread = "";
    persist();
    utility();
  }
  return `<section class="chatroom panel"><div class="threads"><h2>${admin ? "咨询接待" : "在线咨询"}</h2>${list.map((o) => chatPreview(o, admin)).join("")}</div>
<div class="conversation"><div class="rowline"><strong>${chatPeer(c, admin)}</strong>${admin ? act("view", "manageBookings", "预约管理") : act("book", r.id, "立即预约")}</div>
${button("open", r.id, I.BookOpen + titleOf(r) + I.ChevronRight, "blue targetline")}
<div class="feed">${c.messages.map((m) => `<div class="bubble ${!!m.agent === admin ? "own" : ""}"><small>${esc(m.time)}</small><p>${esc(m.msg)}</p></div>`).join("")}</div>
<div class="fast">${(admin ? ["方便说下你的申请方向吗？", "已收到，我会整理材料清单。", "可以预约一次详细沟通。"] : ["服务怎么收费？", "需要准备哪些材料？", "可以预约面谈吗？"]).map((s) => button("phrase", s, s)).join("")}</div>
<form class="composer" data-flow="send" data-ref="${c.id}"><textarea id="chattext" aria-label="输入消息" required maxlength="1500" placeholder="输入消息，回车发送"></textarea><div class="rowline"><small>本地模拟会话</small>${admin ? "" : act("stash", r.id, "存为草稿", "blue")}<button type="submit" class="primary">${I.Send}发送</button></div></form>
</div></section>${!admin ? button("workchat", c.id, "切换至机构端回复 " + I.MoveRight, "switchlink") : c.owner === uid ? button("userchat", c.id, "返回学员端查看 " + I.MoveRight, "switchlink") : ""}`;
}
function startBooking(r, mode = "电话咨询", campus = 0, prev = null) {
  requireUser(() => {
    const org = ownerOf(r),
      sites = (org.campus || "与机构确认地点").split("|");
    const adviser = org.type === 1 ? staff(org) : [org];
    box(
      prev ? "改约时间" : "预约咨询",
      `<h2>${titleOf(r)}</h2><p>${esc(org.name)} · ${esc(r.city)}</p>` +
        formBox(
          "booking",
          choose(
            "mode",
            "咨询方式",
            ["电话咨询", "到访面谈", "微信沟通", "线上视频"],
            prev?.mode || mode,
          ) +
            choose(
              "advisor",
              "接待顾问",
              r.type === 2
                ? [r.name]
                : ["机构安排", ...adviser.map((a) => a.name)],
              prev?.advisor,
            ) +
            `<div class="dates">${field("date", "预约日期", prev?.date >= day() ? prev.date : day(1), "", 'type="date" required min="' + day() + '"')}${choose("slot", "时间段", ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00", "17:00", "19:00"], prev?.slot || "14:00")}</div>` +
            `<div id="site" ${(prev?.mode || mode) === "到访面谈" ? "" : "hidden"}>${choose("campus", "意向校区", sites, prev?.campus || sites[campus])}</div>` +
            area(
              "notes",
              "希望沟通的问题",
              prev?.notes || "",
              "意向专业、申请阶段、入学年份等",
            ) +
            `<small>以 ${esc(me().name)} 的身份模拟预约，仅保存在本机。无需填写真实联系方式。</small><input type="hidden" name="old" value="${prev?.id || ""}">`,
          prev ? "提交改约" : "提交预约",
          r.id,
        ),
    );
  });
}
function bookingRow(o, admin) {
  const r = byId(o.target),
    open = ["待确认", "已确认"].includes(o.status);
  const review = db.reviews.find((v) => v.order === o.id);
  return `<div class="ticket"><div class="rowline">${button("open", r.id, titleOf(r) + I.ChevronRight)}<i>${o.status}</i></div>
<div class="when">${I.CalendarDays}${esc(o.date)}　${esc(o.slot)} · ${esc(o.mode)}</div><small>${esc(admin ? personName(o.owner) : byId(o.shop).name)}${o.advisor ? " · " + esc(o.advisor) : ""} ${o.campus ? " · " + esc(o.campus) : ""}</small>${o.notes ? `<p>${esc(o.notes)}</p>` : ""}
<div class="ops">${admin ? (o.status === "待确认" ? act("confirmbook", o.id, "确认预约", "primary") : o.status === "已确认" ? act("finish", o.id, "标记完成", "primary") : "") : open ? act("changebook", o.id, "改约") : ""}
${open ? act("cancelbook", o.id, "取消预约", "muted") : ""}${!admin && o.status === "已完成" ? (review ? goBtn("feedback", "查看评价", "blue") : act("rate", o.id, "写评价", "primary")) : ""}
${!admin ? act("ask", r.id, "在线咨询", "blue") : ""}</div></div>`;
}
function bookingPage(admin) {
  const list = mine("bookings", admin);
  return screenCard(
    admin ? "预约管理" : "我的预约",
    `<div class="chips filtersmall">${["", "待确认", "已确认", "已完成", "已取消"].map((s) => button("status", s, s || "全部", s === filterStatus ? "active" : "")).join("")}</div>` +
      (list
        .filter((o) => !filterStatus || o.status === filterStatus)
        .map((o) => bookingRow(o, admin))
        .join("") || smallEmpty("暂无相关预约")),
    admin ? "" : button("tab", 0, "预约新服务 ›", "blue"),
  );
}
function starPicker() {
  return (
    Array.from({ length: 5 }, (_, i) =>
      button(
        "score",
        i + 1,
        I.Star,
        i < activeRating ? "lit" : "",
        `${i + 1}星`,
      ),
    ).join("") + `<b>${activeRating} 分</b>`
  );
}
function rate(r, order = "", prev = null) {
  requireUser(() => {
    activeRating = prev?.score || 5;
    box(
      prev ? "编辑评价" : "写评价",
      `<h2>${titleOf(r)}</h2><div id="rating">${starPicker()}</div>` +
        formBox(
          "review",
          area(
            "text",
            "体验评价",
            prev?.text || "",
            "请描述实际体验，不要填写个人隐私信息",
            'required minlength="5"',
          ) +
            `<label class="accept"><input type="checkbox" name="anon" ${prev?.anon ? "checked" : ""}>匿名展示</label><input type="hidden" name="old" value="${prev?.id || ""}"><input type="hidden" name="order" value="${order}"><small>评价仅在本地原型中展示，不会发布到外部平台。</small>`,
          "保存评价",
          r.id,
        ),
    );
  });
}
function reviewRow(o, mode) {
  const r = byId(o.target);
  return `<div class="ticket"><div class="rowline"><strong>${esc(o.anon ? "匿名学员" : personName(o.owner))}</strong><span class="gold">${"★".repeat(o.score)}${"☆".repeat(5 - o.score)}</span></div><small>${esc(o.time)} · ${titleOf(r)}${o.order ? " · 预约后评价" : ""}</small><p>${esc(o.text)}</p>${o.reply ? `<div class="response"><b>机构回复</b>　${esc(o.reply)}</div>` : ""}
<div class="ops">${mode === "agency" ? act("reply", o.id, o.reply ? "修改回复" : "回复评价") : mode === "mine" ? button("open", o.target, "查看详情", "blue") + act("editreview", o.id, "编辑") + act("removereview", o.id, "删除", "muted") : ""}</div></div>`;
}
function publicReviews(r) {
  const list = db.reviews.filter((o) =>
    r.type === 1 ? o.shop === r.id : o.target === r.id,
  );
  return `<section class="panel block" id="reviews"><div class="rowline"><h2>用户评价 · ${list.length} 条</h2>${act("review", r.id, I.Pencil + "写评价")}</div>${list.length ? `<strong class="gold">★ ${(list.reduce((s, x) => s + x.score, 0) / list.length).toFixed(1)} / 5</strong>` + list.map((o) => reviewRow(o, "public")).join("") : "<p>还没有本地评价，欢迎分享咨询体验。</p>"}</section>`;
}
function feedbackPage(admin) {
  const todo = admin
    ? []
    : mine("bookings").filter(
        (o) =>
          o.status === "已完成" && !db.reviews.some((v) => v.order === o.id),
      );
  return (
    (todo.length
      ? screenCard("待评价", todo.map((o) => bookingRow(o, false)).join(""))
      : "") +
    screenCard(
      admin ? "评价管理" : "我的评价",
      mine("reviews", admin)
        .map((o) => reviewRow(o, admin ? "agency" : "mine"))
        .join("") || smallEmpty("暂无评价"),
    )
  );
}

function joinPage() {
  const app = db.applications[uid] || {};
  const stage = app.id ? 4 : app.submitted ? 3 : app.name ? 2 : 1;
  const steps = `<div class="joinhead"><h2>机构入驻</h2><p>创建机构主页，展示服务与顾问，统一接待咨询和预约。</p></div><div class="stepline">${["机构信息", "确认资料", "模拟审核", "开通店铺"].map((v, i) => `<span class="${stage > i ? "blue" : ""}">0${i + 1} ${v}</span>`).join("")}</div>`;
  return (
    `<section class="panel sheet">${steps}` +
    (stage === 1
      ? formBox(
          "join",
          field("name", "机构名称", "", "请输入机构全称", "required") +
            field("city", "服务城市", me().city, "所在城市", "required") +
            field("contact", "负责人", me().name, "使用模拟姓名", "required") +
            choose("category", "主营方向", [
              "综合留学申请",
              "艺术留学",
              "国际升学规划",
              "语言与预科",
            ]) +
            field("campus", "网点名称", "", "如有多个，请用顿号分隔") +
            area(
              "intro",
              "机构简介",
              "",
              "介绍机构特色与服务对象",
              "required",
            ) +
            `<small>本地演示，不需上传证件或真实资料。</small>`,
          "下一步 · 核对资料",
        )
      : facts({
          机构名称: app.name,
          城市: app.city,
          负责人: app.contact,
          主营方向: app.category,
          网点: app.campus,
          机构简介: app.intro,
        }) +
        `<div class="ops">${stage === 2 ? act("joinedit", 1, "修改资料") + act("apply", 1, "提交入驻申请", "primary") : stage === 3 ? act("joinedit", 1, "撤回修改") + act("approve", 1, "模拟审核通过", "primary") : act("shop", app.id, "进入机构后台", "primary") + act("open", app.id, "查看机构主页")}</div>`) +
    "</section>"
  );
}
function shopTools(org, page) {
  if (org.type !== 1)
    return screenCard(
      "独立顾问",
      `<p>此顾问没有关联机构，支持管理咨询、预约与评价。</p>${goBtn("manage", "返回工作台", "blue")}`,
    );
  if (page === "manageShop")
    return screenCard(
      "机构资料",
      formBox(
        "editOrg",
        field("name", "机构名称", org.name, "", "required") +
          field("city", "所在城市", org.city, "", "required") +
          field(
            "campus",
            "校区名称",
            org.campus?.replaceAll("|", "、"),
            "多个校区用顿号分隔",
          ) +
          area("customIntro", "机构介绍", org.customIntro, "填写新的主页介绍") +
          "<small>只修改本地展示内容，保存后可在前台查看。</small>",
        "保存资料",
        org.id,
      ),
    );
  const type = page === "manageService" ? 0 : 2,
    label = type ? "顾问" : "服务";
  const group = rows.filter((r) => r.type === type && r.org === org.url);
  return screenCard(
    label + "管理",
    `<input id="manageSearch" class="searchbox" placeholder="搜索${label}名称" aria-label="搜索${label}名称"><div id="products">${group.map((r) => `<div class="product"><div><strong>${titleOf(r)}</strong><small>${r.offline ? "已下架" : "展示中"} · ${esc(type ? r.areas : r.fee || "请询价")}</small></div><div class="ops">${!r.offline ? button("open", r.id, "预览", "blue") : ""}${act("modify", r.id, "编辑")}${act("toggleitem", r.id, r.offline ? "上架" : "下架", "muted")}</div></div>`).join("") || "<p>还没有内容，请先新增。</p>"}</div>`,
    act("newitem", type, I.Plus + "新增" + label, "primary"),
  );
}
function itemEditor(type, r = {}) {
  box(
    (r.id ? "编辑" : "新增") + (type ? "顾问" : "服务"),
    formBox(
      type ? "advisor" : "service",
      field(
        "name",
        type ? "顾问姓名" : "服务名称",
        r.title || r.name,
        "",
        "required",
      ) +
        (type
          ? field(
              "areas",
              "擅长方向",
              r.areas,
              "例如英国留学、硕士申请",
              "required",
            ) + area("bio", "个人介绍", r.bio)
          : field("fee", "费用说明", r.fee, "请询价") +
            field("style", "服务形式", r.style, "线上或线下") +
            area("description", "服务介绍", r.description)),
      "保存并更新",
      r.id,
    ),
  );
}
function refreshCatalog() {
  persist();
  location.reload();
}
function systemSwitch(shop, view = "manage", ref = "") {
  if (!byId(shop)) return;
  localStorage.setItem("zdShop-" + uid, shop);
  toView(view, ref, shop);
}
function portalClick(k, v, b) {
  const r = byId(v),
    o = db.bookings.find((a) => a.id === v),
    review = db.reviews.find((a) => a.id === v);
  switch (k) {
    case "view":
      if (v === "join" && modal.open && !me()) {
        pending = () => toView("join");
        auth(true);
        break;
      }
      toView(v);
      break;
    case "auth":
      if (v === "org" && !adminView()) pending = null;
      auth(v === "register", v === "org");
      break;
    case "logout":
      pending = null;
      switchUser(null);
      update({}, true);
      break;
    case "demo":
      enter(demo, v === "org");
      break;
    case "code": {
      const f = b.closest("form"),
        mobile = f.elements.mobile;
      if (!mobile.reportValidity()) break;
      otp = {
        phone: mobile.value,
        code: String(Math.floor(100000 + Math.random() * 900000)),
      };
      $(".hint").textContent = "模拟验证码 " + otp.code + "，无需接收短信";
      f.elements.code.focus();
      break;
    }
    case "wipe":
      seen = [];
      save("seen", []);
      render();
      break;
    case "ask":
      startConsult(r);
      break;
    case "senddraft":
      startConsult(r, $("dialog textarea").value);
      break;
    case "book":
      startBooking(r);
      break;
    case "conversation":
      toView(state.view, v, adminView() ? shopId() : "");
      break;
    case "phrase":
      $("#chattext").value = v;
      $("#chattext").focus();
      break;
    case "stash":
      if ($("#chattext").value.trim()) {
        drafts[v] = $("#chattext").value;
        save("drafts", drafts);
        notice("已保存草稿");
      } else notice("请先输入咨询内容");
      break;
    case "workchat":
      systemSwitch(db.chats.find((c) => c.id === v).shop, "manageChat", v);
      break;
    case "userchat":
      toView("messages", v);
      break;
    case "status":
      filterStatus = v;
      render();
      break;
    case "changebook":
      startBooking(byId(o.target), o.mode, 0, o);
      break;
    case "cancelbook":
    case "finish":
    case "confirmbook": {
      const cmd = {
        cancelbook: "取消预约",
        finish: "标记完成",
        confirmbook: "确认预约",
      }[k];
      box(
        cmd,
        `<h2>${titleOf(byId(o.target))}</h2><p>${esc(o.date)} · ${o.slot} · ${o.mode}</p>${act("commitbook", v + "|" + k, "确定" + cmd, "primary")}`,
      );
      break;
    }
    case "commitbook": {
      const [key, cmd] = v.split("|"),
        record = db.bookings.find((o) => o.id === key);
      record.status = {
        cancelbook: "已取消",
        finish: "已完成",
        confirmbook: "已确认",
      }[cmd];
      persist();
      filterStatus = "";
      render();
      notice("预约" + record.status);
      break;
    }
    case "review":
      rate(r);
      break;
    case "rate":
      rate(byId(o.target), v);
      break;
    case "score":
      activeRating = +v;
      $("#rating").innerHTML = starPicker();
      break;
    case "editreview":
      rate(byId(review.target), review.order, review);
      break;
    case "removereview":
      box(
        "删除评价",
        "<p>同时删除这条评价的机构回复？</p>" +
          act("dropreview", v, "确认删除", "primary"),
      );
      break;
    case "dropreview":
      db.reviews = db.reviews.filter((x) => x !== review);
      persist();
      render();
      break;
    case "reply":
      box(
        "回复评价",
        `<p>${esc(review.text)}</p>` +
          formBox(
            "reply",
            area("reply", "机构回复", review.reply, "输入回复", "required"),
            "提交回复",
            v,
          ),
      );
      break;
    case "joinedit": {
      const app = db.applications[uid];
      delete db.applications[uid];
      persist();
      render();
      for (const [key, value] of Object.entries(app)) {
        const input = $('#desk [name="' + key + '"]');
        if (input) input.value = value;
      }
      break;
    }
    case "apply":
      db.applications[uid].submitted = true;
      persist();
      render();
      break;
    case "approve": {
      const a = db.applications[uid];
      if (!a?.submitted || a.id) break;
      a.id = "org-" + makeId();
      db.additions.push({
        type: 1,
        localId: a.id,
        url: "local/" + a.id,
        name: a.name,
        city: a.city,
        customIntro: a.intro,
        campus: a.campus.replaceAll("、", "|"),
      });
      localStorage.setItem("zdShop-" + uid, a.id);
      refreshCatalog();
      break;
    }
    case "shop":
      systemSwitch(v);
      break;
    case "newitem":
      itemEditor(+v);
      break;
    case "modify":
      itemEditor(r.type, r);
      break;
    case "toggleitem":
      db.edits[v] = { ...db.edits[v], offline: !r.offline };
      refreshCatalog();
      break;
    default:
      return false;
  }
  return true;
}
document.addEventListener("submit", (e) => {
  const f = e.target,
    key = f.dataset.flow;
  if (!key) return;
  e.preventDefault();
  const ref = f.dataset.ref;
  const data = Object.fromEntries(
    [...new FormData(f)].map(([k, v]) => [k, v.trim()]),
  );
  const error = (msg) => {
    const el = f.querySelector(".error");
    if (el) el.textContent = msg;
    else notice(msg);
  };
  if ([...f.querySelectorAll("[required]")].some((x) => !x.value.trim()))
    return error("请填写必填项");
  switch (key) {
    case "signin":
    case "register": {
      if (!otp || otp.code !== data.code || otp.phone !== data.mobile)
        return error("请获取并填写本页显示的验证码");
      if (key === "register") {
        if (db.users[data.mobile]) return error("该手机号已注册，请直接登录");
        db.users[data.mobile] = { name: data.name };
        persist();
      } else if (!db.users[data.mobile])
        return error("该账号尚未注册，请先免费注册");
      otp = null;
      enter(data.mobile, ref === "org");
      break;
    }
    case "settings":
      Object.assign(me(), data);
      persist();
      render();
      notice("资料已更新");
      break;
    case "send": {
      const c = db.chats.find((c) => c.id === ref),
        msg = $("#chattext").value.trim();
      if (!msg) return error("请输入消息");
      c.messages.push({ msg, time: stamp(), agent: adminView() });
      c.unread = adminView() ? "user" : "agent";
      db.chats = [c, ...db.chats.filter((x) => x !== c)];
      persist();
      render();
      $("#chattext").focus();
      break;
    }
    case "booking": {
      const r = byId(ref),
        shop = ownerOf(r).id;
      if (new Date(data.date + "T" + data.slot) <= new Date())
        return error("请选择未来的时间段");
      if (
        db.bookings.some(
          (x) =>
            x.id !== data.old &&
            ["已确认", "待确认"].includes(x.status) &&
            x.date === data.date &&
            x.slot === data.slot &&
            (x.owner === uid ||
              (x.shop === shop && x.advisor === data.advisor)),
        )
      )
        return error("该时间段已被预约，请选择其他时间");
      const id = data.old || makeId();
      const item = {
        ...data,
        id,
        shop,
        target: ref,
        owner: uid,
        status: "待确认",
        campus: data.mode === "到访面谈" ? data.campus : "",
      };
      db.bookings = [item, ...db.bookings.filter((o) => o.id !== id)];
      localStorage.setItem("zdShop-" + uid, shop);
      persist();
      toView("appointments");
      notice("预约已保存，等待模拟确认");
      break;
    }
    case "review": {
      const old = db.reviews.find((x) => x.id === data.old),
        shop = ownerOf(byId(ref)).id;
      if (data.text.length < 5) return error("请至少输入 5 个字");
      const item = {
        ...old,
        id: data.old || makeId(),
        owner: uid,
        target: ref,
        shop,
        time: stamp(),
        score: activeRating,
        anon: !!data.anon,
        text: data.text,
        order: data.order,
      };
      db.reviews = [item, ...db.reviews.filter((x) => x.id !== item.id)];
      localStorage.setItem("zdShop-" + uid, shop);
      persist();
      render();
      if (state.id) $("#reviews").scrollIntoView();
      notice("评价已保存到本机");
      break;
    }
    case "reply":
      db.reviews.find((x) => x.id === ref).reply = data.reply;
      persist();
      render();
      break;
    case "join":
      db.applications[uid] = data;
      persist();
      render();
      window.scrollTo(0, 0);
      break;
    case "editOrg":
      data.campus = data.campus.replaceAll("、", "|");
      db.edits[ref] = { ...db.edits[ref], ...data };
      refreshCatalog();
      break;
    case "service":
    case "advisor": {
      const org = byId(shopId()),
        type = key === "service" ? 0 : 2;
      if (type === 0) data.customTitle = data.name;
      if (ref) db.edits[ref] = { ...db.edits[ref], ...data };
      else
        db.additions.push({
          ...data,
          localId: "entry-" + makeId(),
          type,
          city: org.city,
          url: "local/" + makeId(),
          org: org.url,
        });
      refreshCatalog();
      break;
    }
  }
});
document.addEventListener("change", (e) => {
  const el = e.target;
  if (el.id === "shopPicker") systemSwitch(el.value, state.view);
  if (el.name === "mode" && $("#site"))
    $("#site").hidden = el.value !== "到访面谈";
});
document.addEventListener("input", (e) => {
  if (e.target.id === "manageSearch")
    document
      .querySelectorAll(".product")
      .forEach(
        (p) =>
          (p.hidden = !p.textContent
            .toLowerCase()
            .includes(e.target.value.trim().toLowerCase())),
      );
});
document.addEventListener("keydown", (e) => {
  if (
    e.target.id === "chattext" &&
    e.key === "Enter" &&
    !e.shiftKey &&
    !e.isComposing
  ) {
    e.preventDefault();
    e.target.form.requestSubmit();
  }
});
window.addEventListener("storage", (e) => {
  if (e.key === "zdSession" && e.newValue !== uid) return location.reload();
  if (e.key === dbKey) {
    db = loadDB();
    if (db.additions.some((a) => !byId(a.localId))) return location.reload();
    utility();
    if (
      [
        "center",
        "manage",
        "manageBookings",
        "appointments",
        "feedback",
        "manageFeedback",
        "messages",
        "manageChat",
      ].includes(state.view) &&
      !modal.open
    ) {
      const text = $("#chattext")?.value;
      render();
      if (text && $("#chattext")) $("#chattext").value = text;
    }
  }
});
