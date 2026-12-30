function asset(key) {
  return typeof photos === "undefined" ? `images/${key}.jpg` : photos[key];
}
function portrait(r, cls = "avatar") {
  return r.photo
    ? `<img class="${cls}" src="${asset(r.photo)}" alt="" loading="lazy" decoding="async">`
    : `<span class="${cls}">${esc(r.name[0])}</span>`;
}
function isXT(r) {
  return r.url?.includes("/bjxtjy/");
}
function mark(r) {
  return isXT(r)
    ? `<img class="mark" alt="" src="${asset("xt")}" loading="lazy" decoding="async">`
    : `<span class="mark">${esc(r.name.replace(r.city, "").slice(0, 2))}</span>`;
}
function panel(title, body, id = "") {
  return `<section class="panel block" ${id ? `id="${id}"` : ""}><h2>${title}</h2>${body}</section>`;
}
function brief(r) {
  return button(
    "open",
    r.id,
    (r.type === 2 ? portrait(r) : r.type === 1 ? mark(r) : picture(r)) +
      `<span><strong>${esc(r.title || r.name)}</strong><small>${esc(r.type === 1 ? r.city + " · " + r.offers.length + " 项服务" : r.desc)}</small></span>`,
    "brief",
  );
}
function topicMatches(r, t, limit = 3) {
  const keywords = unique([
    ...(r.dest || []),
    ...(r.stage || []),
    r.topic,
    r.name.includes("作品集") ? "艺术" : "",
    ...[
      "美国",
      "英国",
      "香港",
      "日本",
      "艺术",
      "本科",
      "硕士",
      "申请",
      "选校",
      "机构",
      "留学预科",
    ].filter((x) => (r.name + r.desc).includes(x)),
  ]);
  const score = (s) =>
    keywords.reduce(
      (n, k) => n + ((s.name + s.desc + s.topic).includes(k) ? 1 : 0),
      0,
    );
  return rows
    .filter((s) => s.type === t && s !== r && !s.offline)
    .sort((a, b) => score(b) - score(a))
    .slice(0, limit);
}
function suggested(r, t, label) {
  const group = topicMatches(r, t);
  return panel(label, t < 3 ? group.map(brief).join("") : related(group));
}
function controls(r) {
  return `<div class="ctl">${r.type < 3 ? button("ask", r.id, I.MessageCircle + (r.type === 0 ? "咨询费用" : r.type === 1 ? "咨询机构" : "立即咨询"), "primary") : ""}${r.type < 3 ? button("book", r.id, I.CalendarDays + "立即预约", "outline") + button("jump", "reviews", "用户评价", "blue") : ""}${r.type <= 1 ? button("compare", r.id, compare.includes(r.id) ? "已加入对比" : "＋ 加入对比", "outline") : ""}${star(r)}${iconBtn("share", 1, "ExternalLink", "复制页面链接")}</div>`;
}
function syncCompare() {
  const el = $("#profile .ctl [data-compare]");
  if (el)
    el.textContent = compare.includes(el.dataset.compare)
      ? "已加入对比"
      : "＋ 加入对比";
}
function jumpBar(items) {
  return `<div class="jump panel">${Object.entries(items)
    .map(([key, s]) => button("jump", key, s))
    .join("")}</div>`;
}
function layout(main, right) {
  return `<div class="split"><div>${main}</div><div class="rail">${right}</div></div>`;
}
function campuses(r, owner = r) {
  const addresses = ["东三环中路乙10号艾维克大厦23层", "丹棱街6号丹棱SOHO十层"];
  return panel(
    "校区信息",
    r.campus
      ? r.campus
          .split("|")
          .filter(Boolean)
          .map(
            (c, i) =>
              `<div class="branch">${I.MapPin}<div><strong>${esc(c)}</strong><small>${esc(r.city)}${isXT(r) && ["国贸网点", "中关村网点"].includes(c) ? " · " + addresses[c === "国贸网点" ? 0 : 1] : ""}</small></div>${button("campus", i, "预约到访", "outline")}</div>`,
          )
          .join("")
      : `<p>尚未收录${esc(r.city)}的详细网点地址。可向机构确认接待地点和到访时间。</p>${button("ask", owner.id, "咨询地址", "blue")}`,
    "campus",
  );
}
function staff(org) {
  return catalog.people.filter((p) => p.org === org.url && !p.offline);
}
function team(org) {
  const list = staff(org);
  return list.length
    ? panel(
        "顾问团队",
        `<div class="twins">${list.map(brief).join("")}</div>`,
        "team",
      )
    : "";
}
function offeringCards(org, filter = "") {
  const choices = org.offers.filter(
    (s) => !filter || [...s.stage, ...s.dest].includes(filter),
  );
  return `<div class="twins">${choices.map((s) => button("open", s.id, picture(s) + `<span><strong>${esc(s.title)}</strong><small>${esc(s.stage.join(" · ") || s.dest.join(" · ") || "留学服务")}</small><em>了解详情 ›</em></span>`, "brief")).join("")}</div>`;
}
function agency(r) {
  const { city, offers, dest, stage } = r;
  const intro =
    r.customIntro ||
    (isXT(r)
      ? "新通教育成立于 1996 年。北京团队提供语言学习、海外升学规划和申请辅导，在国贸和中关村设有网点。"
      : r.url.includes("/youlin/")
        ? "云南有邻教育位于昆明，服务涵盖海外升学、语言培训与艺术作品集指导。"
        : `${r.name}位于${city}。本站收录了该机构的${offers
            .slice(0, 3)
            .map((s) => s.title)
            .join("、")}${offers.length > 3 ? "等" : ""}服务。`);
  const choices = unique([...stage, ...dest]);
  const info = `<div class="profilehead panel orghead">${mark(r)}<div><div class="eyeline">${I.MapPin}${esc(city)} · 留学机构</div><h1>${esc(r.name)}</h1><div class="stats"><span><b>${offers.length}</b> 项服务</span>${dest.length ? `<span><b>${dest.length}</b> 个目的地</span>` : ""}${r.campus ? `<span><b>${r.campus.split("|").length}</b> 个校区</span>` : ""}</div>${controls(r)}</div></div>`;
  return (
    info +
    layout(
      jumpBar({
        overview: "机构简介",
        offers: "全部服务",
        ...(staff(r).length ? { team: "顾问团队" } : {}),
        campus: "校区信息",
      }) +
        panel(
          "机构简介",
          `<p>${esc(intro)}</p><div class="chips">${stage.map((x) => `<i>${esc(x)}</i>`).join("")}</div>${link(r)}`,
          "overview",
        ) +
        panel(
          `留学服务 <small>（${offers.length}）</small>`,
          (choices.length > 1
            ? `<div class="chips filtersmall">${["", ...choices].map((s) => button("offer", s, s || "全部", s ? "" : "active")).join("")}</div>`
            : "") + `<div id="offerlist">${offeringCards(r)}</div>`,
          "offers",
        ) +
        team(r) +
        campuses(r),
      panel(
        "咨询前准备",
        `<p>说明意向国家、当前学历和入学年份，请机构分别列出申请范围、服务人员和费用明细。</p>${button("ask", r.id, "填写咨询需求", "primary")}`,
      ) +
        suggested(r, 3, "机构选择问答") +
        suggested(r, 1, "其他留学机构"),
    )
  );
}
function service(r) {
  const org = r.agency;
  const focus = r.stage.includes("艺术留学")
    ? "作品集项目数量、导师评审频率、原创性和提交格式"
    : r.stage.includes("博士")
      ? "研究方向、导师匹配、研究计划和经费来源"
      : r.stage.includes("硕士")
        ? "本科课程匹配度、跨专业限制、推荐信和申请轮次"
        : r.stage.includes("本科")
          ? "高中课程体系、成绩证明、活动经历和申请批次"
          : r.stage.includes("签证服务")
            ? "材料清单、翻译范围、递交安排和官方费用"
            : r.stage.includes("高中及以下")
              ? "入学年级、语言支持、住宿和监护安排"
              : "申请条件、准备周期、材料清单和后续支持";
  const points = [
    [
      "梳理个人背景",
      `整理已有成绩和经历，说明自己为什么考虑${r.title}，以及希望入学的时间。`,
    ],
    [
      "核对服务内容",
      `重点询问${focus}。确认哪些事项由顾问负责，哪些需要自己完成。`,
    ],
    [
      "确认费用和时间",
      "请机构按项目列出服务费与第三方费用，确认每个阶段的交付内容和截止时间。",
    ],
  ];
  return (
    `<div class="profilehead panel servicehead">${picture(r)}<div><div class="eyeline">${I.MapPin}${esc(r.city)} · 出国留学服务</div><h1>${esc(r.title)}</h1>${button("open", org.id, I.Building2 + esc(org.name) + I.ChevronRight, "blue")}${badges(r)}<div class="price">服务费用 <strong>${esc(r.fee || "请询价")}</strong></div>${controls(r)}</div></div>` +
    layout(
      jumpBar({
        intro: "服务详情",
        prepare: "咨询准备",
        campus: "服务校区",
        faq: "常见问题",
      }) +
        panel(
          "服务详情",
          `<p>${esc(r.description || "")}</p><p>${esc(org.name)}在${esc(r.city)}提供「${esc(r.name)}」。${r.dest.length ? "意向目的地为" + esc(r.dest.join("、")) + "。" : ""}如需评估是否适合自己的申请计划，可先了解${focus}。</p>${facts({ 服务类别: r.stage.join(" / ") || "出国留学", 服务形式: r.style || "需向机构确认", 机构网点: org.campus?.replaceAll("|", "、"), 服务城市: r.city })}${link(r)}`,
          "intro",
        ) +
        panel(
          "咨询准备",
          points
            .map(
              ([k, v], i) =>
                `<div class="step"><b>0${i + 1}</b><div><h3>${k}</h3><p>${esc(v)}</p></div></div>`,
            )
            .join(""),
          "prepare",
        ) +
        campuses(org, r) +
        panel("常见问题", related(topicMatches(r, 3)), "faq"),
      panel(
        "服务机构",
        brief(org) +
          button("open", org.id, "进入机构主页" + I.ChevronRight, "outline"),
      ) +
        (staff(org).length
          ? panel("机构顾问", staff(org).map(brief).join(""))
          : suggested(r, 2, "平台顾问")) +
        suggested(r, 0, "相似服务"),
    )
  );
}
function advisor(r) {
  const org = catalog.agencies[r.org];
  const directions = unique(r.areas.split(/[、，,]/));
  const options = ["文字答疑", "电话咨询", "微信沟通", "到访面谈"];
  return (
    `<div class="profilehead panel personhead">${portrait(r, "face")}<div><div class="eyeline">${I.MapPin}${esc(r.city)} · 留学顾问</div><h1>${esc(r.name)}</h1>${org ? button("open", org.id, I.Building2 + esc(org.name) + I.ChevronRight, "blue") : ""}<p>${esc(r.areas)}</p>${controls(r)}</div></div>` +
    layout(
      panel(
        "个人简介",
        `<p>${esc(r.bio || `${r.name}的服务城市为${r.city}，公开资料列出的咨询方向包括${r.areas}。`)}</p><div class="chips">${directions.map((x) => `<i>${esc(x)}</i>`).join("")}</div>${link(r)}`,
      ) +
        panel(
          "选择咨询方式",
          `<div class="methods">${options.map((s, i) => button("method", s, [I.MessageCircle, I.History, I.Users, I.MapPin][i] + `<span>${s}<small>${["整理具体问题", "留下方便通话的时段", "说明沟通需求", "确认网点与时间"][i]}</small></span>`)).join("")}</div><small>本地模拟咨询与预约，不会联系真实顾问。</small>`,
        ) +
        panel("相关留学问答", related(topicMatches(r, 3))) +
        suggested(r, 4, "推荐阅读"),
      (org
        ? panel("所属机构", brief(org)) +
          panel("机构服务", org.offers.slice(0, 4).map(brief).join(""))
        : suggested(r, 0, "相关留学服务")) + suggested(r, 2, "其他顾问"),
    )
  );
}

function articleHead(r) {
  return `<div class="eyeline">${r.type === 3 ? I.CircleHelp : I.BookOpen}${tabs[r.type]} <span> / </span>${r.topic}</div><h1>${esc(r.name)}</h1>`;
}
function vote(key) {
  const active = read("votes", []).includes(key);
  return button(
    "vote",
    key,
    (active ? I.Check : "") + (active ? "已赞同 · 1" : "赞同"),
    active ? "outline voted" : "outline",
  );
}
const examples = [
  "可以这样追问：“如果我只剩八周准备，第一周需要交给你什么？哪一天能拿到第一版选校清单？”把三家机构的回答记在同一张表上，更容易发现分工和时间安排的差异。",
  "例如从经济学转申数据科学，先查项目对数学和编程的具体要求，再将学过的统计、线性代数、编程课程及学分列出来。无法判断某门课是否被认可时，附上课程大纲询问项目方。",
  "如果你还没有确定学习平面设计还是材料设计，可以看看预科是否有跨方向的工作坊。如果已经选定专业，也完成了几个独立项目，先对照目标院校的作品集要求找出缺口。",
  "把同一所学校的两条路径画在时间轴上，标出考试和材料寄送节点。如果选择某条路径会错过一轮申请，也要把额外等待的时间算进去。",
  "举例来说，一份报价按学校数量计算，另一份按专业数量计算。同一所学校投两个专业，可能占用不同数量的申请名额。询价时把具体选校方案发给两家机构重新确认。",
  "与其只写“担任社团负责人”，可以说明一件具体的事，例如发现新成员常常缺席，于是重新排练习时间，并用连续几周的出勤记录观察变化。数字只用自己能核实的。",
  "如果申请三个项目，不妨把共用材料放进一个文件夹，再为每个项目分别建立文书和补充材料目录。推荐人需要收到各自对应的链接与截止时间。",
  "比如一个海报项目，可以先呈现调研发现，再展示两版构图、一次试印和最终方案。每一步用一两句话指出改动理由，让老师看到你的判断。",
];
function question(r) {
  const answer = read("answer-" + r.id, "");
  return layout(
    `<section class="panel block reading">${articleHead(r)}<div class="rowline">${button("respond", r.id, I.MessageCircle + (answer ? "修改回答" : "我来回答"), "primary")}${controls(r)}</div></section>` +
      panel(
        `${answer ? 2 : 1} 条回答`,
        `<div class="reply"><h3><span class="avatar">知</span>知渡编辑部</h3><p>${esc(r.desc)}</p><p>${examples[+r.id.slice(2)]}</p>${vote(r.id)}</div>` +
          (answer
            ? `<div class="reply"><h3>我的回答 <small>仅本机可见</small></h3><p>${esc(answer)}</p>${button("respond", r.id, "修改", "blue")}${button("removeanswer", r.id, "删除", "muted")}</div>`
            : ""),
      ) +
      suggested(r, 3, "相关问题"),
    panel(
      "向顾问提问",
      topicMatches(r, 2)
        .map(
          (person) =>
            brief(person) +
            button("followup", person.id, "带着这个问题咨询", "blue"),
        )
        .join(""),
    ) + suggested(r, 4, "延伸阅读"),
  );
}
const guideNotes = [
  [
    "表格每行只写一个项目，用不同列区分申请开放、奖学金、材料补交和最终截止时间。遇到不同的时区，把当地时间和自己所在城市的时间并排写下。",
    "把任务按负责人区分。需要老师、教务处或考试机构配合的事项先启动，自己可以独立完成的简历和文书留出两轮修改时间。",
    "把各校确认邮件按项目归档。在申请表上记录提交日期和下一次查看进度的日期，避免重复提交。",
  ],
  [
    "把同一份成绩单交给顾问，请对方指出两个适合的项目，再解释一个不建议申请的项目。这样更容易看出对方是否理解你的课程背景。",
    "请顾问用一次文书修改举例，说明从初稿到提交要经过哪些人、每轮反馈如何留存。",
    "假设你临时多申请两个项目，请三家机构分别列出增项报价。把变化后的总价填回表格再比较。",
  ],
  [
    "选一个日常观察作为起点。例如为新生改善校园指引，先记录迷路的地点和原因，再决定用地图、标识还是数字界面。",
    "把两次方案并排展示，标记导致改变的用户反馈。合作项目要写清个人负责的部分。",
    "按学校要求分别导出文件，重新打开检查字号和链接，再用另一台设备确认图片和视频能正常显示。",
  ],
  [
    "挑一门你最期待的高年级课，反向查看先修课和开放限制，确认自己能否按预期修读。",
    "试着从宿舍出发规划一天，计算到教室、食堂、图书馆的时间，再查周末和假期的交通。",
    "按同一种货币换算全年总支出。把确定的资助和仍在申请的资助分开，以便了解预算缺口。",
  ],
  [
    "例如，描述一次课程研究时，先说明要验证的假设，再说你如何选择样本和解释结果。",
    "用遇到的实际限制引出学习需求。例如数据不足以回答原问题，因此希望系统学习研究设计。",
    "把每一段与课程大纲对应，删掉可用于任意学校的空泛描述。最后再次核对项目名称和字数限制。",
  ],
  [
    "把录取条件逐条改写成任务，记录证明文件、负责联系人和预计完成时间。",
    "给每项因素设置权重。试着调高费用或课程的权重，观察首选是否改变，找出真正影响选择的因素。",
    "把最后两个项目放在一起，分别写下选择它会放弃什么。如果决定取决于某个未确认条件，先向学校核实。",
  ],
];
function guide(r) {
  const idx = +r.id.split("-")[1],
    next = rows.find((s) => s.id === "4-" + ((idx + 1) % guides.length));
  const parts = r.parts.map((s) => s.split("｜"));
  const checked = read("tasks-" + r.id, []);
  return (
    `<div id="meter"></div>` +
    layout(
      `<section class="panel block reading" id="story">${articleHead(r)}<div class="rowline"><small>知渡编辑部 · ${parts.length} 个步骤</small>${controls(r)}</div><p class="lead">${esc(r.desc)}</p><img class="banner" alt="" src="${asset(["教室", "新加坡", "设计", "美国", "英国", "香港"][idx])}" loading="lazy" decoding="async">${parts.map(([title, text], i) => `<div id="part${i}" class="chapter"><h2><em>0${i + 1}</em>${title}</h2><p>${text}</p><p>${guideNotes[idx][i]}</p></div>`).join("")}<div class="rowline">${vote(r.id)}${button("open", next.id, "下一篇" + I.ChevronRight, "blue")}</div></section>` +
        panel(
          "我的行动清单",
          parts
            .map(
              ([t], i) =>
                `<label class="task"><input type="checkbox" value="${i}" ${checked.includes(i) ? "checked" : ""}>${t}</label>`,
            )
            .join("") + "<small>勾选状态保存在本机。</small>",
          "tasks",
        ),
      panel(
        "文章目录",
        parts
          .map(([t], i) =>
            button("jump", "part" + i, `0${i + 1}　${t}`, "related"),
          )
          .join("") + button("jump", "tasks", "我的行动清单", "related"),
        "toc",
      ) +
        suggested(r, 4, "推荐攻略") +
        suggested(r, 3, "相关问答"),
    )
  );
}
function meter() {
  const story = $("#story");
  if (!story) return;
  const top = story.getBoundingClientRect().top;
  $("#meter").style.width =
    Math.max(
      0,
      Math.min(100, ((innerHeight - top) / story.offsetHeight) * 100),
    ) + "%";
}
window.addEventListener("scroll", meter, { passive: true });
document.addEventListener("change", (e) => {
  if (e.target.matches(".task input"))
    save(
      "tasks-" + state.id,
      [...document.querySelectorAll(".task input:checked")].map(
        (el) => +el.value,
      ),
    );
});
function detail(r) {
  $("#profile").innerHTML =
    `<div class="crumb">${button("back", r.id, I.ChevronLeft + "返回")}${button("tab", 0, "首页")}${I.ChevronRight}${button("tab", r.type, tabs[r.type])}${I.ChevronRight}<span>${esc(r.title || r.name)}</span></div>` +
    (r.offline
      ? panel("暂未开放", "该条目已下架。")
      : [service, agency, advisor, question, guide][r.type](r)) +
    (r.type < 3 ? publicReviews(r) : "") +
    `<footer>知渡留学 · ${r.type < 3 ? "资料整理自教育宝，服务内容和接待安排以机构确认为准。" : "编辑内容仅供参考。"}${button("tab", 7, "咨询草稿")}</footer>`;
  meter();
}
function detailClick(k, v, b) {
  const r = byId(state.id);
  switch (k) {
    case "back":
      if (history.state?.id) history.back();
      else update({ tab: r.type }, true);
      break;
    case "followup":
      startConsult(byId(v), "我还想请教：" + r.name);
      break;
    case "jump":
      document
        .querySelectorAll(".jump button")
        .forEach((el) => el.classList.toggle("selected", el === b));
      document.getElementById(v)?.scrollIntoView({ behavior: "smooth" });
      break;
    case "method":
      if (v === "文字答疑") startConsult(r);
      else startBooking(r, v);
      break;
    case "campus":
      startBooking(r, "到访面谈", +v);
      break;
    case "offer":
      $("#offerlist").innerHTML = offeringCards(r, v);
      document
        .querySelectorAll("[data-offer]")
        .forEach((el) => el.classList.toggle("active", el === b));
      break;
    case "vote": {
      const vs = read("votes", []);
      save("votes", vs.includes(v) ? vs.filter((x) => x !== v) : [...vs, v]);
      b.outerHTML = vote(v);
      break;
    }
    case "share": {
      const url = location.href.split("#")[0] + "#id=" + r.id;
      const fallback = () => {
        box("页面链接", `<textarea readonly>${esc(url)}</textarea>`);
        $("dialog textarea").select();
      };
      if (navigator.clipboard)
        navigator.clipboard
          .writeText(url)
          .then(() => notice("链接已复制"))
          .catch(fallback);
      else fallback();
      break;
    }
    case "respond":
      box(
        "我来回答",
        `<h2>${esc(r.name)}</h2><textarea maxlength="2000" aria-label="我的回答" placeholder="分享你的经验与建议">${esc(read("answer-" + r.id, ""))}</textarea><p>原型体验，回答只保存在本机。</p>${button("post", v, "保存回答", "primary")}<div role="status"></div>`,
      );
      break;
    case "post": {
      const text = $("dialog textarea").value.trim();
      if (!text) {
        $("dialog [role=status]").textContent = "请输入回答内容";
        break;
      }
      save("answer-" + v, text);
      modal.close();
      detail(r);
      notice("回答已保存在本机");
      break;
    }
    case "removeanswer":
      box(
        "删除我的回答",
        `<p>确认删除保存在本机的这条回答？</p>${button("confirmremove", v, "确认删除", "primary")}`,
      );
      break;
    case "confirmremove":
      save("answer-" + v, "");
      modal.close();
      detail(r);
      break;
    default:
      return false;
  }
  return true;
}
