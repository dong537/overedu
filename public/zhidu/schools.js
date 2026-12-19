const schoolModule = (() => {
  const places = {
    Albania: "阿尔巴尼亚",
    "United States of America": "美国",
    "United States": "美国",
    Ireland: "爱尔兰",
    UAE: "阿联酋",
    Chile: "智利",
    "Hong Kong SAR China": "中国香港",
    Argentina: "阿根廷",
    "United Kingdom": "英国",
    Australia: "澳大利亚",
    Norway: "挪威",
    France: "法国",
    10: "新加坡",
    11: "中国香港",
    12: "美国",
    1205: "中国内地",
    1253: "马来西亚",
    13: "中国澳门",
    14: "法国",
    15: "瑞士",
    中国: "中国内地",
  };
  const colleges = {
    剑桥大学: ["University of Cambridge", "英国", "cam2", "剑桥"],
    麻省理工学院: [
      "Massachusetts Institute of Technology",
      "美国",
      "mit7",
      "剑桥市",
    ],
    "University of Oxford": ["牛津大学", "英国", "oxford12", "牛津"],
    "Harvard University": ["哈佛大学", "美国", "harvard4", "剑桥市"],
    "Massachusetts Institute of Technology": [
      "麻省理工学院",
      "美国",
      "mit7",
      "剑桥市",
    ],
    "Stanford University": ["斯坦福大学", "美国"],
    "Tsinghua University": ["清华大学", "中国内地"],
    "Peking University": ["北京大学", "中国内地"],
    "Princeton University": ["普林斯顿大学", "美国"],
    伦敦政治经济学院: [
      "London School of Economics and Political Science",
      "英国",
    ],
    圣安德鲁斯大学: ["University of St Andrews", "英国"],
  };
  const labels = {
    institution: "院校与考点",
    ranking: "大学排名",
    program: "专业项目",
    jointEducation: "中外合作办学",
  };
  const fields = {
    name: "名称",
    nameEnRaw: "英文名称",
    country: "国家或地区",
    region: "地区",
    city: "城市",
    entityType: "类型",
    source: "数据来源",
    website: "官方网站",
    foundingYear: "创办年份",
    board: "榜单",
    year: "年份",
    rankRaw: "排名",
    scoreRaw: "得分",
    subject: "学科",
    institutionName: "开设院校",
    programProfileRaw: "项目概况",
    greRequirementRaw: "GRE 要求",
    languageRequirementRaw: "语言要求",
    applicationOpenRaw: "开放申请",
    applicationDeadlineRaw: "申请截止",
    officialProgramUrl: "项目官网",
    province: "省份",
    kind: "办学类别",
    attribute: "机构属性",
    address: "地址",
    partnersRaw: "合作方",
    educationLevelRaw: "办学层次",
    durationRaw: "学制",
    enrollmentScaleRaw: "招生规模",
    enrollmentYearsRaw: "招生年份",
    enrollmentMethodRaw: "招生方式",
    majorsRaw: "开设专业",
    certificatesRaw: "颁发证书",
    approvalAuthority: "审批机关",
    licenseNumber: "许可证编号",
    licenseType: "证照类型",
    licenseValidUntilRaw: "有效期",
  };

  Object.assign(colleges, {
    "The Education University of Hong Kong": ["香港教育大学", "中国香港"],
    "Deakin University": ["迪肯大学", "澳大利亚"],
    "Paris-Saclay University": ["巴黎萨克雷大学", "法国"],
    "Norwegian School of Sport Sciences": ["挪威体育学院", "挪威"],
  });
  const sourceRepo =
    "https://raw.githubusercontent.com/dong537/overedu/master/public/data/catalog-preview.json";
  let records = [],
    data,
    origin = "",
    loading = false;
  function adapt(r) {
    const [alias, country, photo, city] = Object.hasOwn(colleges, r.name)
      ? colleges[r.name]
      : [];
    const kind = r.recordType,
      region =
        kind === "program"
          ? places[r.countryId]
          : kind === "jointEducation"
            ? r.province
            : country || places[r.country] || r.country;
    const name = kind === "ranking" && alias ? alias : r.name;
    const extra =
      kind === "institution"
        ? alias || r.nameEnRaw || r.entityType
        : kind === "program"
          ? r.institutionName
          : kind === "ranking"
            ? [r.year, r.source, r.board, r.subject].filter(Boolean).join(" · ")
            : r.educationLevelRaw;
    const facet =
      kind === "ranking"
        ? String(r.year || "年份未收录")
        : kind === "institution"
          ? r.entityType
          : kind === "program"
            ? r.institutionName
            : r.kind;
    const badge =
      kind === "ranking"
        ? "排名 " + r.rankRaw
        : kind === "program"
          ? r.programProfileRaw?.split("|")[0]?.trim()
          : facet;
    const terms = [
      r.name === "麻省理工学院" || alias === "麻省理工学院" ? "MIT" : "",
      name,
      extra,
      labels[kind],
      region,
      city,
      facet,
      badge,
      ...Object.values(r),
    ]
      .join(" ")
      .toLowerCase();
    return {
      r,
      kind,
      name,
      region,
      photo,
      city,
      extra,
      facet,
      badge,
      terms,
      source: r.source,
    };
  }
  async function request(url) {
    const response = await fetch(url, {
      signal: AbortSignal.timeout(5000),
      cache: "no-cache",
      credentials: "omit",
    });
    if (!response.ok) throw Error("目录不可用");
    const d = await response.json();
    if (
      d.datasetId !== "international-education-demo-preview" ||
      !Array.isArray(d.records) ||
      !d.records.length ||
      !d.records.every(
        (r) =>
          Object.hasOwn(labels, r.recordType) &&
          typeof r.name === "string" &&
          typeof r.id === "string",
      ) ||
      new Set(d.records.map((r) => r.id)).size !== d.records.length
    )
      throw Error("目录格式不匹配");
    return d;
  }
  async function load() {
    loading = true;
    try {
      let next;
      if (typeof offlineSchools !== "undefined") {
        next = offlineSchools;
        origin = "离线快照";
      } else {
        const configured = document.querySelector(
          'meta[name="overedu-source"]',
        )?.content;
        try {
          next = await request(configured || sourceRepo);
          origin = configured ? "overedu 数据目录" : "overedu · GitHub";
        } catch {
          next = await request(configured === "/api/schools" ? "/data/catalog-preview.json" : "data/catalog-preview.json");
          origin = "随站快照（在线源暂不可用）";
        }
      }
      const priority = [
        "剑桥大学",
        "麻省理工学院",
        "牛津大学",
        "哈佛大学",
        "伦敦政治经济学院",
        "圣安德鲁斯大学",
      ];
      const weight = (x) =>
        x.kind === "institution"
          ? priority.includes(x.name)
            ? priority.indexOf(x.name)
            : 10
          : x.kind === "ranking"
            ? 20
            : x.kind === "program"
              ? 30
              : 40;
      records = next.records
        .map(adapt)
        .sort(
          (a, b) => weight(a) - weight(b) || (b.r.year || 0) - (a.r.year || 0),
        );
      data = next;
    } catch {
      origin = data
        ? "更新失败，沿用上次数据"
        : location.protocol === "file:"
          ? "请打开知渡留学.html 单文件版。"
          : "数据加载失败，请重试。";
    } finally {
      loading = false;
      if (state.view === "schools") render(true);
    }
  }
  const saved = () => read("schoolStars", []);
  const fave = (x) => {
    const yes = saved().includes(x.r.id);
    return iconBtn(
      "schoolstar",
      x.r.id,
      "Star",
      yes ? "取消学校收藏" : "收藏此记录",
      yes ? "saved" : "star",
    );
  };
  const urlLink = (v, t) =>
    /^https?:\/\/[^\s]+$/i.test(v)
      ? `<a href="${esc(v)}" target="_blank" rel="noopener noreferrer">${esc(t)}${I.ExternalLink}</a>`
      : esc(v);
  const badgeRow = (x) =>
    `<span class="badges"><i>${labels[x.kind]}</i>${x.badge ? `<i>${esc(x.badge)}</i>` : ""}</span>`;
  function thumb(x) {
    const pic = x.photo ? asset(x.photo) : null;
    return `<span class="pic ${x.kind}" ${pic ? `style="background-image:url(${pic})"` : ""}>${pic ? "" : I[{ ranking: "LineChart", institution: "Building2", program: "GraduationCap", jointEducation: "BookOpen" }[x.kind]]}</span>`;
  }
  function showDetails(x) {
    const r = x.r;
    const same = records.filter(
      (i) =>
        i !== x &&
        (i.name === x.name ||
          (i.r.institutionName && i.r.institutionName === r.institutionName) ||
          i.r.institutionName === x.name ||
          r.institutionName === i.name),
    );
    const group = same.length
      ? same
      : records.filter(
          (i) => i !== x && x.kind === i.kind && x.region === i.region,
        );
    const rows = Object.entries(fields)
      .filter(([key]) => r[key] != null && r[key] !== "")
      .map(
        ([key, title]) =>
          `<div><dt>${title}</dt><dd>${["website", "officialProgramUrl"].includes(key) ? urlLink(r[key], "打开官网") : esc(r[key])}</dd></div>`,
      )
      .join("");
    const main = `<section class="panel block"><div class="rowline">${badgeRow(x)}${fave(x)}</div><h1>${esc(x.name)}</h1><p>${esc(x.extra)}</p>${x.photo ? thumb(x) : ""}<div class="ops">${urlLink(r.sourceUrl, "查看原始出处")}${button("schooljson", r.id, "下载记录", "outline")}</div><dl>${rows}</dl><details><summary>全部原始字段</summary>${button("schoolcopy", r.id, "复制 JSON", "blue")}<pre>${esc(JSON.stringify(r, null, 2))}</pre></details></section>`;
    const sidebar =
      panel(
        "数据来源",
        `<b>${esc(x.source)}</b><p>样本整理于 ${esc(data.preparedOn)}。排名年份、申请条件和办学许可请以来源页面为准。</p>`,
      ) +
      (group.length
        ? panel(
            same.length ? "同校记录" : "同地区记录",
            group
              .slice(0, 6)
              .map((i) =>
                button(
                  "schoolitem",
                  i.r.id,
                  `<span>${esc(i.name)}<small>${esc(i.extra)}</small></span>${I.ChevronRight}`,
                  "related",
                ),
              )
              .join(""),
          )
        : "");
    return `<div class="wrap"><div class="crumb">${button("schoolback", 1, I.ChevronLeft + "返回列表")}${button("schools", 1, "学校查询")}${I.ChevronRight}${labels[x.kind]}</div>${layout(main, sidebar)}</div>`;
  }
  function render(loaded = false) {
    const box = $("#sch");
    document.title = "学校查询 · 知渡留学";
    if (!data) {
      box.innerHTML = `<div class="wrap panel blank">${I.GraduationCap}<p>${esc(origin || "正在加载学校数据…")}</p>${loaded ? button("screload", 1, "重新加载", "blue") : ""}</div>`;
      if (!loading && !loaded) load();
      return;
    }
    const x = records.find((i) => i.r.id === state.record);
    if (x) {
      document.title = x.name + " · 学校查询";
      box.innerHTML = showDetails(x);
      return;
    }
    const ids = saved();
    const base = state.saved
      ? records.filter((i) => ids.includes(i.r.id))
      : records;
    const scope = base.filter((i) => !state.kind || i.kind === state.kind);
    const words = state.q.trim().toLowerCase().split(/\s+/);
    const matches = scope.filter(
      (i) =>
        ["source", "region", "facet"].every(
          (k) => !state[k] || state[k] === i[k],
        ) && words.every((w) => i.terms.includes(w)),
    );
    const pages = Math.ceil(matches.length / 8),
      page = Math.min(state.page, pages || 1);
    const categories = ["", ...Object.keys(labels)]
      .map((k) =>
        button(
          "sckind",
          k,
          (labels[k] || "全部数据") +
            ` <span>${base.filter((i) => !k || i.kind === k).length}</span>`,
          k === state.kind ? "active" : "",
        ),
      )
      .join("");
    const hero = `<section class="hero"><div class="wrap"><h1>学校查询，<em>一站检索</em></h1><form id="schoolfind">${I.Search}<input aria-label="搜索学校" type="search" maxlength="100" placeholder="搜索中英文校名、专业、排名或合作项目" value="${esc(state.q)}"><button class="primary">搜索</button></form><div class="hot">热门查询${["剑桥大学", "牛津大学", "金融", "同济大学"].map((t) => button("schot", t, t)).join("")}</div></div></section>`;
    const facets = (k, t, n) => filter(k, t, unique(scope.map((i) => i[k])), n);
    const filters = `<section class="panel filters"><div class="filter kinds"><strong>数据分类</strong><div>${categories}</div></div>${facets("region", state.kind === "jointEducation" ? "所在省市" : state.kind ? "国家/地区" : "国家/省市", 8)}${facets("source", "数据来源", 7)}${state.kind ? facets("facet", { institution: "院校类型", ranking: "榜单年份", program: "开设院校", jointEducation: "办学类别" }[state.kind], 5) : ""}${button("screset", 1, I.RotateCcw + "重置筛选", "reset")}</section>`;
    const list = matches
      .slice((page - 1) * 8, page * 8)
      .map(
        (i) =>
          `<article>${button("schoolitem", i.r.id, thumb(i) + `<span class="body"><strong>${esc(i.name)}</strong><small>${esc(i.extra)}</small>${badgeRow(i)}<span class="meta">${I.MapPin}${esc([i.region, i.city].filter(Boolean).join(" · ") || "未标注")}<u></u>${esc(i.source)}</span></span>`, "entry")}${fave(i)}${button("schoolitem", i.r.id, "查看详情" + I.ChevronRight, "view")}</article>`,
      )
      .join("");
    const paging =
      pages > 1
        ? `<div class="pages">${page > 1 ? button("scpage", page - 1, I.ChevronLeft) : ""}${unique(
            [1, page - 1, page, page + 1, pages],
          )
            .filter((n) => n > 0 && n <= pages)
            .map(
              (n, j, a) =>
                (n - a[j - 1] > 1 ? "…" : "") +
                button("scpage", n, n, n === page ? "primary" : ""),
            )
            .join(
              "",
            )}${page < pages ? button("scpage", page + 1, I.ChevronRight) : ""}</div>`
        : "";
    const body = `<section class="panel results" id="schoolresults"><div class="heading"><h2>${state.saved ? "学校收藏" : "查询结果"}</h2><small>共 <b>${matches.length}</b> 条</small>${button("schoolbook", 1, state.saved ? "查看全部" : I.Star + "学校收藏 " + ids.length, "blue")}</div>${state.q ? button("scq", "", esc(state.q) + I.X, "query") : ""}${list || `<div class="blank"><p>${state.saved && !ids.length ? "还没有收藏学校记录" : "没有匹配的记录"}</p>${button("schools", 1, "浏览全部数据", "blue")}</div>`}${paging}</section>`;
    box.innerHTML =
      hero +
      `<div class="wrap schoolbody">${filters}<div class="columns">${body}<div><section class="panel info"><h2>${I.BookOpen} 数据说明</h2><p>当前收录 ${records.length} 条演示样本。同一学校的不同年份和榜单分别列出。</p><p>整理日期　${esc(data.preparedOn)}<br>${esc(origin)}</p>${typeof offlineSchools === "undefined" ? button("screload", 1, loading ? "正在更新…" : I.RotateCcw + "更新数据", "blue") : ""}${button("schooljson", "all", "下载样本 JSON", "blue")}</section><section class="panel info"><h2>最近浏览</h2>${
        read("schoolRecent", [])
          .map((id) => records.find((i) => i.r.id === id))
          .filter(Boolean)
          .slice(0, 5)
          .map((i) =>
            button("schoolitem", i.r.id, esc(i.name) + I.ChevronRight),
          )
          .join("") || "<p>打开记录后会显示在这里。</p>"
      }</section></div></div></div>`;
    $("#schoolfind").onsubmit = (e) => {
      e.preventDefault();
      change({ q: $("#schoolfind input").value.trim() });
    };
  }

  function change(patch) {
    update({ view: "schools", ...patch });
    $("#sch .filters")?.scrollIntoView();
  }
  function act(k, v) {
    if (k === "schools") {
      update({ view: "schools" }, true);
      return true;
    }
    if (k === "schoolbook") {
      update(
        {
          view: "schools",
          saved: state.view === "schools" && state.saved ? "" : "1",
        },
        true,
      );
      return true;
    }
    if (state.view !== "schools") return false;
    const row = records.find((i) => i.r.id === v);
    switch (k) {
      case "sckind":
        more = {};
        change({ kind: v, source: "", region: "", facet: "" });
        break;
      case "source":
      case "region":
      case "facet":
        change({ [k]: v });
        break;
      case "scq":
        change({ q: "" });
        break;
      case "screset":
        update({ view: "schools", saved: state.saved }, true);
        break;
      case "scpage":
        update({ page: +v });
        $("#schoolresults").scrollIntoView();
        break;
      case "more":
        more[v] = !more[v];
        render();
        break;
      case "schot":
        update({ view: "schools", q: v }, true);
        $("#schoolresults").scrollIntoView();
        break;
      case "schoolitem":
        save(
          "schoolRecent",
          unique([v, ...read("schoolRecent", [])]).slice(0, 12),
        );
        update({ record: v, page: state.page });
        break;
      case "schoolback":
        update({ record: "", page: state.page });
        $("#schoolresults")?.scrollIntoView();
        break;
      case "schoolstar": {
        const ids = saved();
        save(
          "schoolStars",
          ids.includes(v) ? ids.filter((id) => id !== v) : [v, ...ids],
        );
        render();
        notice(ids.includes(v) ? "已取消收藏" : "已加入学校收藏");
        break;
      }
      case "schoolcopy":
        navigator.clipboard
          ?.writeText(JSON.stringify(row.r, null, 2))
          .then(() => notice("已复制 JSON"))
          .catch(() => notice("请选中原始字段手动复制"));
        break;
      case "schooljson": {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(
          new Blob([JSON.stringify(v === "all" ? data : row.r, null, 2)], {
            type: "application/json",
          }),
        );
        a.download = (v === "all" ? "catalog-preview" : v) + ".json";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        break;
      }
      case "screload":
        if (!loading) {
          load();
          render();
        }
        break;
      default:
        return false;
    }
    return true;
  }
  return { act, render };
})();
const renderSchools = schoolModule.render,
  schoolClick = schoolModule.act;
