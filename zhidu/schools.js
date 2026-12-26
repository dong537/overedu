const schoolModule = (() => {
  const pageSize = 10;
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
    recordType: "记录类型",
    id: "稳定记录 ID",
    name: "名称",
    nameEnRaw: "英文名称",
    country: "国家或地区",
    region: "地区",
    city: "城市",
    address: "地址",
    entityType: "类型",
    source: "数据来源",
    website: "官方网站",
    phone: "联系电话",
    email: "联系邮箱",
    sourceFile: "来源文件标识（本地追溯）",
    sourceRecordNumber: "来源记录序号（本地追溯）",
    sourceRecordKey: "来源记录键（本地追溯）",
    sourceRecordId: "来源数据记录 ID",
    sourceRecordType: "来源记录类型",
    sourceSession: "来源届次",
    foundingYear: "创办年份",
    externalId: "来源记录编号",
    sourceCatalogUrl: "来源目录",
    sourceUrlScope: "来源链接范围",
    sourceCountryCode: "来源国家代码",
    reviewStatus: "数据复核状态",
    sourceStatus: "来源状态",
    sourceStatusRaw: "来源状态（原始值）",
    snapshotDate: "数据快照日期",
    sourceWorkbook: "来源工作簿",
    sourceWorksheet: "来源工作表",
    sourceUrl: "来源页面",
    postalCode: "邮政编码",
    schoolCode: "学校代码",
    sourceInstitutionCode: "来源院校代码",
    sourceInstitutionWebPages: "院校来源网页",
    institutionCapacityRaw: "院校规模（来源原文）",
    tradingNameRaw: "常用或商业名称（来源原文）",
    legalStatusRaw: "法律或注册状态（来源原文）",
    sectorRaw: "院校所属类别（来源原文）",
    cricosCode: "CRICOS 注册代码",
    registrationDescription: "注册说明",
    registrationRenewalDate: "注册续期日期",
    registrationStatus: "注册状态",
    selfAccreditation: "自主认证资格",
    academicYear: "学年",
    ownershipType: "公私立属性",
    educationLevelRaw: "教育层级或办学层次（来源原文）",
    board: "榜单",
    year: "年份",
    rank: "标准化名次",
    rankRaw: "排名",
    score: "标准化得分",
    scoreRaw: "得分",
    subject: "学科",
    institutionName: "开设院校",
    disciplineRaw: "学科（来源原文）",
    fieldOfStudyRaw: "研究领域（来源原文）",
    locationRaw: "培养地点（来源原文）",
    teachingModeRaw: "教学方式（来源原文）",
    accreditation: "认证信息",
    accreditationDate: "认证日期",
    accreditationStatus: "认证状态",
    accreditationStatusDate: "认证状态日期",
    courseId: "课程编号",
    courseYears: "课程年限",
    institutionId: "院校编号",
    institutionUai: "法国院校 UAI 代码",
    languageOtherThanEnglish: "英语以外的授课语言",
    acceptedCandidateCount: "已确认申请人数",
    accessRatePercent: "入围率（来源定义，%）",
    admissionsCapacity: "招生容量",
    admissionsYear: "招生年份",
    applicantCount: "申请人数",
    offeredCandidateCount: "获得录取通知人数",
    programCode: "项目代码",
    selectivity: "选拔程度",
    sourceDataUpdatedAt: "来源数据更新时间",
    cipCode: "CIP 学科分类代码",
    cipTitleEnglish: "CIP 学科名称（英文）",
    cipTitleFrench: "CIP 学科名称（法文）",
    dli: "加拿大指定学习机构编号（DLI）",
    providerCode: "提供方代码",
    tuitionFeeRaw: "学费（来源原文）",
    countryId: "目的地编号（来源值）",
    majorId: "专业编号（来源值）",
    programProfileRaw: "项目概况",
    greRequirementRaw: "GRE 要求",
    languageRequirementRaw: "语言要求",
    applicationOpenRaw: "开放申请",
    applicationDeadlineRaw: "申请截止",
    officialProgramUrl: "项目官网",
    slug: "项目标识",
    title: "项目标题（来源原文）",
    keywords: "检索关键词（来源原文）",
    province: "省份",
    sourceId: "来源记录编号",
    kind: "办学类别",
    attribute: "机构属性",
    legalRepresentative: "法定代表人",
    principal: "负责人",
    partnersRaw: "合作方",
    externalInstitutionName: "外方院校",
    durationRaw: "学制",
    enrollmentScaleRaw: "招生规模",
    projectIntakePerCohortRaw: "每期招生人数（原始文本）",
    projectEnrollmentCountRaw: "项目招生人数（来源值）",
    projectEnrollmentCapacityRaw: "项目招生规模（来源值）",
    enrollmentYearsRaw: "招生年份",
    enrollmentMethodRaw: "招生方式",
    majorsRaw: "开设专业",
    certificatesRaw: "颁发证书",
    approvalAuthority: "审批机关",
    licenseNumber: "许可证编号",
    licenseType: "证照类型",
    licenseValidUntilRaw: "有效期",
    httpStatus: "来源页面 HTTP 状态",
    approvalDocumentNumber: "批准书编号",
    approvalDocumentValidUntilRaw: "批准书有效期（原始文本）",
    officialIndexName: "官方名录名称",
    officialIndexListCode: "官方名录编号",
    officialIndexStatusRaw: "官方名录状态",
    retrievedAtUtc: "采集时间（UTC）",
    sourceFieldLabelsRaw: "来源字段标签（原始 JSON）",
    sourceFieldsRaw: "来源原始字段（JSON）",
  };
  const evidenceFields = {
    campus: "校区",
    qualification: "办学资质",
    admissionRequirement: "申请要求",
    applicationDeadline: "申请截止",
  };
  const methodologyScopes = {
    edition: "已核验当版方法",
    series: "已核验榜单通用说明",
    unverified: "适用方法待核验",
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
  const configuredSource = document.querySelector('meta[name="overedu-source"]')?.content;
  const sourceUrl = configuredSource ? new URL(configuredSource, location.href) : null;
  const catalogApi = /\/api\/catalog$/.test(sourceUrl?.pathname || "") ? sourceUrl.href : null;
  const catalogRequests = new Map();
  const catalogResults = new Map();
  const isOnlineCatalog = () => Boolean(catalogApi) && typeof offlineSchools === "undefined";
  const formatCount = (number) => Number(number).toLocaleString("zh-CN");
  function dataFile(name) {
    if (isOnlineCatalog()) return new URL(`../data/${name}`, catalogApi).href;
    return new URL(name, new URL(configuredSource || "data/catalog-preview.json", location.href)).href;
  }

  function invalidateCatalog() {
    for (const request of catalogRequests.values()) request.controller.abort();
    catalogRequests.clear();
    catalogResults.clear();
  }

  function catalogResult(slot, path, onSettled) {
    const cached = catalogResults.get(slot);
    const previous = catalogRequests.get(slot);
    if (previous?.path === path) return null;
    previous?.controller.abort();
    catalogRequests.delete(slot);
    if (cached?.path === path) return cached;
    const controller = new AbortController();
    const active = { path, controller };
    catalogRequests.set(slot, active);
    fetch(path, {
      credentials: "omit",
      cache: "no-store",
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(30000)]),
    }).then(async (response) => {
      if (!response.ok) return { status: response.status };
      return { data: await response.json() };
    }).catch(() => ({ status: 503 })).then((result) => {
      if (catalogRequests.get(slot) !== active) return;
      catalogRequests.delete(slot);
      catalogResults.set(slot, { path, ...result });
      if (onSettled) {
        onSettled();
        return;
      }
      if (state.view !== "schools") return;
      const previousInput = $("#schoolfind input");
      const activeSearch = previousInput && document.activeElement === previousInput;
      render();
      const input = $("#schoolfind input");
      if (activeSearch && input) {
        input.value = previousInput.value;
        input.focus({ preventScroll: true });
      }
    });
    return null;
  }

  function catalogList(slot, params) {
    return catalogResult(slot, `${catalogApi}?${new URLSearchParams(params)}`);
  }

  function catalogStatus(result, label) {
    const message = result?.status === 404 ? "未找到这条目录记录。"
      : result?.status === 400 ? "查询条件无效，请重置筛选后重试。"
      : result?.status === 401 || result?.status === 403 ? `公开目录暂时拒绝请求（HTTP ${result.status}），请稍后重试。`
      : result?.status ? "公开目录暂时不可用，请检查网络后重试。" : label;
    const retry = result?.status && result.status !== 404 && result.status !== 400 ? button("screload", 1, "重试", "blue") : "";
    return `<div class="blank" role="status"><p>${message}</p>${retry}</div>`;
  }

  function adapt(r, isDatabaseCatalog = false) {
    const [alias, country, photo, city] = Object.hasOwn(colleges, r.name)
      ? colleges[r.name]
      : [];
    const kind = r.recordType,
      region =
        kind === "program"
          ? isDatabaseCatalog ? r.country || (r.countryId != null ? `来源 ID ${r.countryId}` : null) : places[r.countryId]
          : kind === "jointEducation"
            ? r.province
            : country || places[r.country] || r.country || r.region;
    const name = (kind === "ranking" && alias ? alias : r.name) || r.nameEnRaw || "名称未收录";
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
        ? r.rankRaw && "排名 " + r.rankRaw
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
  function catalogScopeLabel(scope) {
    if (scope === "published") return "公开目录快照";
    if (scope === "private-full") return "本地完整采集快照（私有）";
    return "演示样本快照";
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
      !["international-education-demo-preview", "international-education-private-catalog", "international-education-public-catalog"].includes(d.datasetId) ||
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
        try {
          next = await request(configuredSource || sourceRepo);
          origin = configuredSource ? "overedu 数据目录" : "overedu · GitHub";
        } catch {
          next = await request(dataFile("catalog-preview.json"));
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

  function referenceFile(record) {
    if (record.recordType === "ranking") return "ranking-methods.json";
    if (["institution", "program", "jointEducation"].includes(record.recordType)) {
      return "catalog-evidence.json";
    }
    return null;
  }

  function referencePanel(record, references) {
    if (record.recordType === "ranking") {
      const method = references.rankingMethod;
      const original = (value) => esc(value == null || value === "" ? "未收录" : value);
      const methodRows = method
        ? `<div><dt>榜单版本</dt><dd>${esc(method.edition)}</dd></div>
          <div><dt>学科范围</dt><dd>${esc(method.subjectScope)}</dd></div>
          <div><dt>计分方式</dt><dd>${esc(method.scoreNote)}</dd></div>
          <div><dt>方法核验</dt><dd>${esc(methodologyScopes[method.methodologyScope] || "未收录")}${method.verifiedOn ? ` · <time datetime="${esc(method.verifiedOn)}">${esc(method.verifiedOn)}</time>` : ""}</dd></div>`
        : `<div><dt>榜单版本</dt><dd>${original(record.year)}</dd></div>`;
      return panel("排名来源与方法", `<dl>${methodRows}
        ${record.subject ? `<div><dt>记录学科</dt><dd>${esc(record.subject)}</dd></div>` : ""}
        <div><dt>名次原文</dt><dd>${original(record.rankRaw)}</dd></div>
        <div><dt>评分原文</dt><dd>${original(record.scoreRaw)}</dd></div></dl>
        ${method?.methodologyUrl ? urlLink(method.methodologyUrl, "查看官方方法说明") : method ? "" : '<p>暂无此榜单版本的官方方法记录。</p>'}
        ${urlLink(dataFile("ranking-methods.json"), "榜单方法 JSON")}`);
    }
    const evidence = references.evidence ?? [];
    if (!evidence.length) {
      return panel("官方字段与出处", "<p>该记录暂无已核验的补充字段。</p>");
    }
    const items = evidence.map((item) => `<article class="field-evidence">
      <h3>${esc(evidenceFields[item.field] || item.field)}</h3>
      <dl>
        <div><dt>原始值</dt><dd class="field-quote">${esc(item.valueRaw)}</dd></div>
        <div><dt>适用范围</dt><dd>${esc(item.applicability)}</dd></div>
        <div><dt>官方出处</dt><dd>${urlLink(item.sourceUrl, item.sourceTitle)}</dd></div>
        ${item.sourceLocator ? `<div><dt>原文位置</dt><dd>${esc(item.sourceLocator)}</dd></div>` : ""}
        <div><dt>字段复核</dt><dd>${item.reviewStatus === "sourceChecked" ? "已对照官方原文" : "复核状态未收录"} · <time datetime="${esc(item.verifiedOn)}">${esc(item.verifiedOn)}</time></dd></div>
      </dl></article>`).join("");
    return panel("官方字段与出处", items + urlLink(dataFile("catalog-evidence.json"), "字段证据 JSON"));
  }

  function refreshLocalReferences() {
    const panel = $("#record-references[data-static]");
    const record = records.find(({ r }) => r.id === panel?.dataset.recordId)?.r;
    if (record) panel.innerHTML = localReferences(record);
  }

  function localReferences(record) {
    const file = referenceFile(record);
    if (!file) return "";
    const title = record.recordType === "ranking" ? "排名来源与方法" : "官方字段与出处";
    if (location.protocol === "file:") {
      return panel(title, "<p>通过网站访问可读取关联来源。</p>");
    }
    const result = catalogResult(file, dataFile(file), refreshLocalReferences);
    if (!result) return panel(title, '<p role="status">正在加载关联来源…</p>');
    if (result.data?.schemaVersion !== 1 || !Array.isArray(result.data.records)) {
      return panel(title, `<p role="status">关联来源暂时无法读取。</p>${button("screload", 1, "重试", "blue")}`);
    }
    const entries = result.data.records;
    if (record.recordType === "ranking") {
      const method = Object.hasOwn(record, "year") && entries.find((entry) =>
        entry.source === record.source && entry.board === record.board && entry.year === record.year,
      );
      return referencePanel(record, { rankingMethod: method });
    }
    return referencePanel(record, { evidence: entries.filter((entry) =>
      entry.recordId === record.id && entry.recordType === record.recordType && entry.recordName === record.name,
    ) });
  }

  function showDetails(x, preparedOn = data?.preparedOn, scope = data?.scope || "sample", references) {
    const r = x.r;
    const related = scope === "sample" ? records : [];
    const same = related.filter(
      (i) =>
        i !== x &&
        (i.name === x.name ||
          (i.r.institutionName && i.r.institutionName === r.institutionName) ||
          i.r.institutionName === x.name ||
          r.institutionName === i.name),
    );
    const group = same.length
      ? same
      : related.filter(
          (i) => i !== x && x.kind === i.kind && x.region === i.region,
        );
    const rows = Object.entries(r)
      .map(([key, value]) => {
        const missing = value == null || value === "";
        const display = missing
          ? "当前记录未收录"
          : ["website", "officialProgramUrl", "sourceCatalogUrl", "sourceUrl"].includes(key)
            ? urlLink(value, "打开链接")
            : esc(typeof value === "object" ? JSON.stringify(value) : value);
        const label = fields[key] || `未映射字段（${key}）`;
        return `<div><dt>${esc(label)}</dt><dd${missing ? ' class="missing-value"' : ""}>${display}</dd></div>`;
      })
      .join("");
    const main = `<section class="panel block"><div class="rowline">${badgeRow(x)}${fave(x)}</div><h1>${esc(x.name)}</h1><p>${esc(x.extra)}</p>${x.photo ? thumb(x) : ""}<div class="ops">${r.sourceUrl ? urlLink(r.sourceUrl, "查看原始出处") : ""}${button("schooljson", r.id, "下载记录", "outline")}</div><p class="field-count">已展示 ${Object.keys(r).length} 个字段，空值标记为“当前记录未收录”</p><dl>${rows}</dl><details><summary>全部收录字段（JSON）</summary>${button("schoolcopy", r.id, "复制 JSON", "blue")}<pre>${esc(JSON.stringify(r, null, 2))}</pre></details></section>`;
    const sidebar =
      panel(
        "数据来源",
         `<b>${esc(x.source || "来源未标注")}</b><p>${catalogScopeLabel(scope)} ${esc(preparedOn || "日期未标注")}。排名年份、申请条件和办学许可请以来源页面为准。</p>`,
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
    const supplemental = referenceFile(r) ? `<div id="record-references" data-record-id="${esc(r.id)}"${references ? "" : ' data-static aria-live="polite" tabindex="-1"'}>${references ? referencePanel(r, references) : localReferences(r)}</div>` : "";
    return `<div class="wrap"><div class="crumb">${button("schoolback", 1, I.ChevronLeft + "返回列表")}${button("schools", 1, "学校查询")}${I.ChevronRight}${labels[x.kind]}</div>${layout(main + supplemental, sidebar)}</div>`;
  }
  function render(loaded = false) {
    const box = $("#sch");
    document.title = "国际教育信源目录 · 知渡留学";
    const isRemote = isOnlineCatalog();
    if (!isRemote && !data) {
      box.innerHTML = `<div class="wrap panel blank">${I.GraduationCap}<p>${esc(origin || "正在加载公开信源目录…")}</p>${loaded ? button("screload", 1, "重新加载", "blue") : ""}</div>`;
      if (!loading && !loaded) load();
      return;
    }
    if (isRemote && state.record) {
      const detail = catalogResult("detail", `${catalogApi}/${encodeURIComponent(state.record)}`);
      if (detail?.data) {
        const row = adapt(detail.data.record, detail.data.scope !== "sample");
        document.title = row.name + " · 国际教育信源目录";
        box.innerHTML = showDetails(row, detail.data.preparedOn, detail.data.scope, detail.data);
      } else if (detail?.status === 404 && records.some((i) => i.r.id === state.record)) {
        const sample = records.find((i) => i.r.id === state.record);
        box.innerHTML = sample ? showDetails(sample) : `<div class="wrap panel">${catalogStatus(detail, "正在读取公开记录…")}</div>`;
      } else {
        box.innerHTML = `<div class="wrap panel">${catalogStatus(detail, "正在读取公开记录…")}${button("schoolback", 1, "返回目录", "blue")}</div>`;
      }
      return;
    }
    const x = records.find((i) => i.r.id === state.record);
    if (x) {
      document.title = x.name + " · 国际教育信源目录";
      box.innerHTML = showDetails(x);
      return;
    }
    const ids = saved();
    const full = isRemote ? catalogList("list", {
      type: state.kind || "all",
      q: state.q,
      region: state.region,
      source: state.source,
      facet: state.facet,
      page: state.page,
      ...(state.saved ? { ids: ids.slice(0, 100).join(",") } : {}),
    }) : null;
    const remote = full?.data;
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
    const pages = isRemote ? remote?.pageCount ?? 0 : Math.ceil(matches.length / pageSize),
      page = isRemote ? remote?.page ?? state.page : Math.min(state.page, pages || 1);
    const filterData = remote || catalogResults.get("list")?.data;
    const categories = ["", ...Object.keys(labels)]
      .map((k) => {
        const count = isRemote ? filterData?.counts?.[k || "all"] : base.filter((i) => !k || i.kind === k).length;
        return button(
          "sckind",
          k,
          (labels[k] || "全部数据") +
            (count == null ? "" : ` <span>${formatCount(count)}</span>`),
          k === state.kind ? "active" : "",
        );
      })
      .join("");
    const hero = `<section class="hero"><div class="wrap"><h1>国际教育信源，<em>一站检索</em></h1><form id="schoolfind">${I.Search}<input aria-label="搜索公开信源" type="search" maxlength="100" placeholder="搜索院校、排名、专业、合作项目或来源" value="${esc(state.q)}"><button class="primary">搜索</button></form><div class="hot">热门查询${["剑桥大学", "牛津大学", "金融", "同济大学"].map((t) => button("schot", t, t)).join("")}</div></div></section>`;
    const facets = (k, t, n) => {
      if (!isRemote) return filter(k, t, unique(scope.map((i) => i[k])), n);
      const options = filterData?.filters[k] || [];
      const values = ["", ...unique([...options, state[k]])];
      const label = (value) => k === "region" && value ? /^\d+$/.test(value) ? `来源 ID ${value}` : places[value] || value : value || "全部";
      return `<div class="filter"><strong>${t}</strong><div>${values.map((value, index) => (more[k] || index <= n || value === state[k] ? button(k, value, esc(label(value)), state[k] === value ? "active" : "") : "")).join("")}</div>${options.length > n ? button("more", k, (more[k] ? "收起" : "更多") + I.ChevronDown, "more") : ""}</div>`;
    };
    const filters = `<section class="panel filters"><div class="filter kinds"><strong>数据分类</strong><div>${categories}</div></div>${facets("region", state.kind === "jointEducation" ? "所在省市" : state.kind ? "国家/地区" : "国家/省市", 8)}${facets("source", "数据来源", 7)}${state.kind ? facets("facet", { institution: "院校类型", ranking: "榜单年份", program: "开设院校", jointEducation: "办学类别" }[state.kind], 5) : ""}${button("screset", 1, I.RotateCcw + "重置筛选", "reset")}</section>`;
    const pageRecords = isRemote ? (remote?.records ?? []).map((row) => adapt(row, remote.scope !== "sample")) : matches.slice((page - 1) * pageSize, page * pageSize);
    const list = pageRecords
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
    const total = isRemote ? remote?.total : matches.length;
    const emptyList = `<div class="blank"><p>${state.saved && !ids.length ? "还没有收藏记录" : "没有匹配的信源记录"}</p>${button("schools", 1, "浏览全部数据", "blue")}</div>`;
    const remoteNotice = isRemote && !remote ? catalogStatus(full, "正在查询公开信源目录…") : "";
    const body = `<section class="panel results" id="schoolresults"><div class="heading"><h2>${state.saved ? "记录收藏" : "查询结果"}</h2>${total == null ? "" : `<small>共 <b>${formatCount(total)}</b> 条</small>`}${button("schoolbook", 1, state.saved ? "查看全部" : I.Star + "收藏 " + ids.length, "blue")}</div>${state.q ? button("scq", "", esc(state.q) + I.X, "query") : ""}${remoteNotice || list || emptyList}${paging}</section>`;
    const recentIds = read("schoolRecent", []).slice(0, 5);
    const recentResult = isRemote && recentIds.length ? catalogList("recent", { ids: recentIds.join(",") })?.data : null;
    const recent = recentResult ? recentResult.records.map((row) => adapt(row, recentResult.scope !== "sample")) : records;
    const publicScope = remote?.scope || filterData?.scope || data?.scope;
    const scopeName = publicScope ? catalogScopeLabel(publicScope) : "公开目录";
    const currentQuery = isRemote ? `${catalogApi}?${new URLSearchParams({
      type: state.kind || "all", q: state.q, region: state.region, source: state.source,
      facet: state.facet, page: String(page), ...(state.saved ? { ids: ids.slice(0, 100).join(",") } : {}),
    })}` : dataFile("catalog-preview.json");
    const manifest = publicScope === "published" ? "catalog-public-manifest.json" : "manifest.json";
    const schema = publicScope === "published" ? "catalog-public.schema.json" : "catalog.schema.json";
    const dataSourceInfo = filterData ? `${scopeName}共 ${formatCount(filterData.counts?.all ?? filterData.total)} 条。` : data ? `${scopeName}共 ${formatCount(records.length)} 条。` : "";
    const preparedInfo = filterData ? `<p>整理日期　${esc(filterData.preparedOn)}</p>` : data ? `<p>${esc(data.preparedOn)}<br>${esc(origin)}</p>` : "";
    const refresh = isRemote ? button("screload", 1, I.RotateCcw + "重新查询", "blue") : typeof offlineSchools === "undefined" ? button("screload", 1, loading ? "正在更新…" : I.RotateCcw + "更新数据", "blue") : "";
    const catalogLink = isRemote ? (publicScope ? `当前${scopeName} JSON` : "目录查询 JSON") : "演示样本 JSON";
    const dataInfo = `<p>${dataSourceInfo}分类、名称、来源与原文链接均保留在机器可读数据中。</p>${preparedInfo}${refresh}<nav class="data-links" aria-label="机器可读数据"><a href="${esc(currentQuery)}" target="_blank" rel="noopener">${catalogLink}</a>${publicScope || !isRemote ? `<a href="${esc(dataFile(manifest))}" target="_blank" rel="noopener">数据清单</a><a href="${esc(dataFile(schema))}" target="_blank" rel="noopener">JSON Schema</a>` : ""}</nav>`;
    box.innerHTML =
      hero +
      `<div class="wrap schoolbody">${filters}<div class="columns">${body}<div><section class="panel info"><h2>${I.BookOpen} 数据说明</h2>${dataInfo}<p>更新时间、排名与项目条件请以原始信源页面为准。</p></section><section class="panel info"><h2>最近浏览</h2>${
        recentIds
          .map((id) => recent.find((i) => i.r.id === id))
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
    const publicDetail = catalogResults.get("detail")?.data?.record;
    const row = publicDetail?.id === v ? publicDetail : records.find((i) => i.r.id === v)?.r;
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
        $("#schoolresults")?.scrollIntoView();
        break;
      case "more":
        more[v] = !more[v];
        render();
        break;
      case "schot":
        update({ view: "schools", q: v }, true);
        $("#schoolresults")?.scrollIntoView();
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
        if (!ids.includes(v) && ids.length >= 100) {
          notice("最多收藏 100 条信源记录，请移除一条后再添加。");
          break;
        }
        save(
          "schoolStars",
          ids.includes(v) ? ids.filter((id) => id !== v) : [v, ...ids],
        );
        render();
        notice(ids.includes(v) ? "已取消收藏" : "已加入学校收藏");
        break;
      }
      case "schoolcopy":
        if (!row) break;
        navigator.clipboard
          ?.writeText(JSON.stringify(row, null, 2))
          .then(() => notice("已复制 JSON"))
          .catch(() => notice("请选中原始字段手动复制"));
        break;
      case "schooljson": {
        if (v === "all" ? !data || isOnlineCatalog() : !row) break;
        const a = document.createElement("a");
        a.href = URL.createObjectURL(
          new Blob([JSON.stringify(v === "all" ? data : row, null, 2)], {
            type: "application/json",
          }),
        );
        a.download = (v === "all" ? "catalog-preview" : v) + ".json";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        break;
      }
      case "screload": {
        const references = $("#record-references[data-static]");
        if (references) {
          invalidateCatalog();
          refreshLocalReferences();
          references.focus({ preventScroll: true });
        } else if (isOnlineCatalog()) {
          invalidateCatalog();
          render();
        } else if (!loading) {
          load();
          render();
        }
        break;
      }
      default:
        return false;
    }
    return true;
  }
  return { act, render };
})();
window.overeduSchools = schoolModule;
