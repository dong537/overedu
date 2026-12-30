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
    commercialInstitution: "机构名称索引",
    serviceProvider: "教育宝地址清单",
  };
  const commercialTypes = {
    studyAbroadAgency: "留学机构",
    educationServiceOrganization: "教育服务机构",
    authorizedEducationAgent: "教育代理名录",
    agentRelation: "院校代理关系",
    lead: "机构线索",
    schoolOperator: "办学运营主体",
    historicalDirectoryEntry: "历史名录",
    internationalEducationAgency: "国际教育代理机构",
    usEducationAgent: "美国教育代理机构",
  };
  const commercialFields = {
    recordId: "公开记录 ID",
    sourceId: "来源编号",
    organizationNameRaw: "机构名称原文",
    sourceLegalName: "来源登记名称",
    countryEn: "国家或地区（英文）",
    province: "省州",
    regionCode: "地区代码",
    relationTarget: "关联机构或项目",
    recordStatus: "来源状态原文",
    observedAt: "观察时间",
    checkedAt: "核验时间",
    sourceCheckedAt: "来源核验时间",
    sourceObservedAt: "来源观察时间",
    sourceYear: "来源年份",
    sourcePublishedAt: "来源发布时间",
    sourcePublicationDate: "来源发布日期",
    rosterAsOf: "名录截至日期",
    archiveCapturedAt: "归档时间",
    archiveSnapshotDate: "归档日期",
    archiveSnapshotTimestampUtc: "归档时间（UTC）",
    directorySection: "名录栏目",
    sourceCategoryRaw: "来源分类原文",
    sourceRegionLabel: "来源地区原文",
    sourceRowType: "来源条目类型",
    currentMembershipStatus: "来源会员状态",
    operatorRelation: "办学主体关系",
    qualificationStatusRaw: "资质状态原文",
    qualificationCertificateNumberRaw: "证书编号原文",
    qualificationCertificateExpiryRaw: "证书有效期原文",
    firstCertificateIssueDateRaw: "首次发证日期原文",
    certificateStatusCategoryRaw: "证书状态类别原文",
    sourcePageDisplayedDate: "来源页面显示日期",
    schoolNameRaw: "学校名称原文",
    schoolTypeRaw: "学校类型原文",
    sourceOfficialListUrl: "官方名录链接",
    sourceOfficialDetailUrl: "官方详情链接",
    sourceDetailUrl: "来源详情链接",
    originalOfficialUrl: "原官方链接",
    ieoSchoolUrl: "学校条目链接",
    crossCheckArchiveUrl: "交叉核验归档链接",
    sourceListPosition: "名录顺序",
    sourcePosition: "来源位置",
    sourcePositionOnPage: "页内位置",
    sourcePageNumber: "来源页码",
  };
  const fields = {
    recordType: "记录类型",
    id: "稳定记录 ID",
    name: "名称",
    nameZhRaw: "中文名称原文",
    nameEnRaw: "英文名称原文",
    nameZh: "中文名称",
    nameEn: "英文名称",
    nameZhStatus: "中文名称依据",
    nameEnStatus: "英文名称依据",
    nameZhSourceUrl: "中文名称出处",
    nameEnSourceUrl: "英文名称出处",
    nameZhMethod: "中文名称映射方式",
    nameEnMethod: "英文名称映射方式",
    country: "国家或地区",
    region: "地区",
    city: "城市",
    citySub: "来源城市标识",
    address: "地址",
    addressRaw: "地址（来源原文）",
    campusName: "校区名称（来源原文）",
    entityType: "类型",
    source: "数据来源",
    website: "官方网站",
    phone: "联系电话",
    email: "联系邮箱",
    sourceFile: "来源文件标识（本地追溯）",
    sourceRecordNumber: "来源记录序号（本地追溯）",
    sourceRecordKey: "来源记录键（本地追溯）",
    sourceRecordId: "来源数据记录 ID",
    sourceCategory: "来源分类代码",
    sourceCategoryName: "服务类型",
    verificationStatus: "机构核验状态",
    sourceObservedAt: "来源观察时间",
    addressSemanticStatus: "地址字段语义核验状态",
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
    aliases: "校名别名",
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
  const providerMeta = document.querySelector('meta[name="overedu-service-providers"]');
  const staticProviderUrl = providerMeta?.content && location.protocol !== "file:" ? new URL(providerMeta.content, location.href) : null;
  const staticProviderCount = providerMeta?.dataset.count ? Number(providerMeta.dataset.count) : undefined;
  const isServiceProviderId = (id) => /^service-provider-(studyAbroad|examTraining)-[a-f0-9]{24}$/.test(id);
  let staticProviderDataset, staticProviderRecords = [];
  const commercialMeta = document.querySelector('meta[name="overedu-commercial-directory"]');
  const commercialUrl = commercialMeta?.content && location.protocol !== "file:" ? new URL(commercialMeta.content, location.href) : null;
  const articleIndexUrl = location.protocol === "file:" ? null : new URL("institution-articles/index.json", document.baseURI);
  const isCommercialId = (id) => /^commercial-name-[a-f0-9]{24}$/.test(id);
  const publishedProviderKind = commercialUrl ? "commercialInstitution" : staticProviderUrl ? "serviceProvider" : "";
  let commercialDataset, commercialRecords = [], commercialById = new Map(), commercialOptions;
  const catalogRequests = new Map();
  const catalogResults = new Map();
  const catalogCache = new Map();
  const catalogCacheLimit = 24;
  const catalogCacheMs = 60_000;
  const isOnlineCatalog = () => Boolean(catalogApi) && typeof offlineSchools === "undefined";
  const formatCount = (number) => Number(number).toLocaleString("zh-CN");
  function dataFile(name) {
    if (isOnlineCatalog()) return new URL(`../data/${name}`, catalogApi).href;
    return new URL(name, new URL(configuredSource || "data/catalog-preview.json", location.href)).href;
  }

  function serviceProviderFile(name) {
    return staticProviderUrl ? new URL(name, staticProviderUrl).href : dataFile(name);
  }

  function getStaticProviders() {
    if (!staticProviderUrl) return null;
    const result = catalogResult("serviceProviders", staticProviderUrl.href);
    if (!result) return null;
    const dataset = result.data;
    if (dataset?.datasetId !== "international-education-service-providers" || !Array.isArray(dataset.records)) {
      return { status: 503 };
    }
    if (staticProviderDataset !== dataset) {
      staticProviderDataset = dataset;
      staticProviderRecords = dataset.records.map((record) => adapt(record));
    }
    return { data: dataset };
  }

  const normalize = (value) => value.normalize("NFKC").trim().toLowerCase();
  const commercialRegions = new Map(Object.entries({
    ...places, China: "中国内地", "Hong Kong": "中国香港", Macao: "中国澳门", Macau: "中国澳门",
  }));
  const commercialRegion = (country) => commercialRegions.get(country) || country;
  const commercialSource = (id) => commercialDataset?.sources[id] ? `${id} · ${commercialDataset.sources[id]}` : id;
  const isLocalKind = (kind) => (commercialUrl && kind === "commercialInstitution") ||
    (staticProviderUrl && kind === "serviceProvider");
  const providerKind = (id) => isCommercialId(id) ? "commercialInstitution" : isServiceProviderId(id) ? "serviceProvider" : "";
  const isProviderView = ({ record, kind }) => Boolean(record ? providerKind(record) : isLocalKind(kind));
  const commercialFile = (name) => new URL(`../${name}`, commercialUrl).href;

  function getCommercialDirectory() {
    const indexUrl = new URL(commercialUrl.href);
    if ("DecompressionStream" in window) indexUrl.pathname += ".gz";
    const result = catalogResult("commercialDirectory", indexUrl.href);
    if (!result || result.status) return result;
    const index = result.data;
    if (index?.schemaVersion !== 1 || !Array.isArray(index.records) || !index.sources ||
        !/^[a-f0-9]+$/.test(index.version) || index.exactNameCount !== index.records.length) {
      return { status: 503 };
    }
    if (commercialDataset === index) return result;
    commercialDataset = index;
    const regionCounts = new Map();
    commercialRecords = index.records.map((group) => {
      const { organizationId: id, organizationNameRaw: name, countries, cities, sourceIds, entityTypes } = group;
      const provinces = group.provinces || [];
      const locations = unique([...countries.map(commercialRegion), ...provinces, ...cities.map(commercialRegion)]);
      for (const region of unique([...countries.map(commercialRegion), ...provinces, ...cities.map(commercialRegion)])) {
        regionCounts.set(region, (regionCounts.get(region) || 0) + 1);
      }
      const source = commercialSource(sourceIds[0]) + (sourceIds.length > 1 ? ` 等 ${sourceIds.length} 个来源` : "");
      const terms = normalize([name, ...locations, ...countries, ...sourceIds.map(commercialSource), ...entityTypes.map((type) => commercialTypes[type])].join(" "));
      return {
        r: { id },
        group,
        kind: "commercialInstitution",
        name,
        extra: `${formatCount(group.sourceRecordCount)} 条来源记录 · ${unique(entityTypes.map((type) => commercialTypes[type])).join("、")}`,
        region: locations.slice(0, 3).join(" · "),
        source,
        terms,
      };
    });
    commercialById = new Map(commercialRecords.map((row) => [row.r.id, row]));
    commercialOptions = {
      region: [...regionCounts.keys()].sort((a, b) => regionCounts.get(b) - regionCounts.get(a) || a.localeCompare(b, "zh-CN")),
      source: Object.keys(index.sources).sort(),
      facet: Object.keys(commercialTypes),
    };
    return result;
  }

  function matchesCommercialGroup(group) {
    if (!state.region && !state.source && !state.facet) return true;
    const occurrences = group.facets || [[group.sourceIds[0], group.entityTypes[0], group.countries[0], group.provinces?.[0]]];
    return occurrences.some(([source, type, country, province, city]) =>
      (!state.source || source === state.source) &&
      (!state.facet || type === state.facet) &&
      (!state.region || commercialRegion(country) === state.region || province === state.region || commercialRegion(city) === state.region),
    );
  }

  function invalidateCatalog() {
    for (const request of catalogRequests.values()) request.controller.abort();
    catalogRequests.clear();
    catalogResults.clear();
    catalogCache.clear();
  }

  function catalogResult(slot, path, onSettled) {
    const previous = catalogRequests.get(slot);
    if (previous?.path === path) return null;
    previous?.controller.abort();
    catalogRequests.delete(slot);
    const latest = catalogResults.get(slot);
    if (latest?.path === path && latest.status) return latest;
    const cached = catalogCache.get(path);
    if (cached) {
      catalogCache.delete(path);
      if (cached.expires > Date.now()) {
        catalogCache.set(path, cached);
        catalogResults.set(slot, cached);
        return cached;
      }
    }
    const controller = new AbortController();
    const active = { path, controller };
    catalogRequests.set(slot, active);
    fetch(path, {
      credentials: "omit",
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(30000)]),
    }).then(async (response) => {
      if (!response.ok) return { status: response.status };
      if (new URL(path, location.href).pathname.endsWith(".json.gz")) {
        const stream = new Blob([await response.arrayBuffer()]).stream()
          .pipeThrough(new DecompressionStream("gzip"));
        return { data: await new Response(stream).json() };
      }
      return { data: await response.json() };
    }).catch(() => ({ status: 503 })).then((result) => {
      if (catalogRequests.get(slot) !== active) return;
      catalogRequests.delete(slot);
      const entry = { path, ...result, expires: Date.now() + catalogCacheMs };
      catalogResults.set(slot, entry);
      if (result.data) {
        catalogCache.set(path, entry);
        if (catalogCache.size > catalogCacheLimit) catalogCache.delete(catalogCache.keys().next().value);
      }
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

  function catalogListUrl(params) {
    const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value !== ""));
    if (params.ids === "") query.set("ids", "");
    return `${catalogApi}?${query}`;
  }

  function catalogStatus(result, label) {
    const message = result?.status === 404 ? "未找到这条目录记录。"
      : result?.status === 400 ? "查询条件无效，请重置筛选后重试。"
      : result?.status === 401 || result?.status === 403 ? `公开目录暂时拒绝请求（HTTP ${result.status}），请稍后重试。`
      : result?.status ? "公开目录暂时不可用，请检查网络后重试。" : label;
    const retry = result?.status && result.status !== 404 && result.status !== 400 ? button("screload", 1, "重试", "blue") : "";
    return `<div class="blank" role="status"><p>${message}</p>${retry}</div>`;
  }

  const nameStatus = { source: "来源核对", reference: "参考译名" };
  const containsHan = (value) => /\p{Script=Han}/u.test(value || "");
  function institutionNames(record, alias) {
    const originalIsChinese = containsHan(record.name) && record.country !== "日本";
    const nameZh = record.nameZh || record.nameZhRaw || (originalIsChinese ? record.name : containsHan(alias) ? alias : "");
    const nameEn = record.nameEn || record.nameEnRaw || (originalIsChinese && !containsHan(alias) ? alias : "");
    return {
      nameZh,
      nameEn,
      referenceZh: nameZh && (record.nameZh ? record.nameZhStatus === "reference" : !record.nameZhRaw && !originalIsChinese),
      referenceEn: nameEn && (record.nameEn ? record.nameEnStatus === "reference" : !record.nameEnRaw),
    };
  }

  function nameHeading(x) {
    const lang = x.names?.nameZh ? "zh" : x.names?.nameEn === x.name ? "en" : "";
    const reference = lang === "zh" ? x.names.referenceZh : lang === "en" && x.names.referenceEn;
    return (lang ? `<span lang="${lang}">${esc(x.name)}</span>` : esc(x.name)) +
      (reference ? ' <span class="name-reference">参考译名</span>' : "");
  }

  function nameSubtitle(x) {
    if (!x.names?.nameEn || x.names.nameEn === x.name) return esc(x.extra);
    return `<span lang="en">${esc(x.names.nameEn)}</span>${x.names.referenceEn ? ' <span class="name-reference">参考译名</span>' : ""}`;
  }

  function adapt(r, isDatabaseCatalog = false) {
    const [alias, country, photo, knownCity] = Object.hasOwn(colleges, r.name)
      ? colleges[r.name]
      : [];
    const city = r.city || knownCity;
    const kind = r.recordType,
      region =
        kind === "serviceProvider"
          ? city
          : kind === "program"
            ? isDatabaseCatalog ? r.country || (r.countryId != null ? `来源 ID ${r.countryId}` : null) : places[r.countryId]
            : kind === "jointEducation"
              ? r.province
              : country || places[r.country] || r.country || r.region;
    const names = kind === "institution" ? institutionNames(r, alias) : null;
    const name = names?.nameZh || (kind === "ranking" && alias ? alias : r.name) || names?.nameEn || r.nameEnRaw || "名称未收录";
    const extra =
      kind === "serviceProvider"
        ? r.addressRaw
        : kind === "institution"
          ? (names.nameEn !== name && names.nameEn) || r.entityType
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
            : kind === "serviceProvider"
              ? r.sourceCategoryName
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
      names?.nameEn,
      ...(typeof r.aliases === "string" ? r.aliases.split(";").map((value) => value.trim()) : []),
      extra,
      labels[kind],
      region,
      city,
      facet,
      badge,
      ...Object.values(r),
    ]
      .join(" ")
      .normalize("NFKC")
      .toLowerCase();
    return {
      r,
      kind,
      name,
      names,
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
      // Use the server's short-lived cache headers for repeat visits while
      // allowing a fresh release to replace the snapshot after its TTL.
      cache: "default",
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
      yes ? "取消收藏此记录" : "收藏此记录",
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
    return `<span class="pic ${x.kind}" ${pic ? `style="background-image:url(${pic})"` : ""}>${pic ? "" : I[{ ranking: "LineChart", institution: "Building2", program: "GraduationCap", jointEducation: "BookOpen", serviceProvider: "Building2", commercialInstitution: "Building2" }[x.kind]]}</span>`;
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

  function articleList(recordIds, headingLevel, index) {
    if (index?.schemaVersion !== 1 || !index.institutions) return "";
    const categoryLabels = { merchant: "商家文章", science: "科普文章", consultation: "咨询文章" };
    const items = [];
    for (const id of recordIds) {
      if (!/^[a-zA-Z0-9_-]+$/.test(id) || !Object.hasOwn(index.institutions, id) || !Array.isArray(index.institutions[id])) continue;
      for (const entry of index.institutions[id]) {
        const category = categoryLabels[entry?.category] ? entry.category : "institution";
        if (typeof entry?.path !== "string" ||
            typeof entry.title !== "string" || typeof entry.author !== "string" ||
            typeof entry.publishedAt !== "string") continue;
        const expectedPath = category === "institution"
          ? new RegExp(`^${id}/([a-z0-9]+(?:-[a-z0-9]+)*)/index\\.html$`)
          : new RegExp(`^${category}/${id}/([a-z0-9]+(?:-[a-z0-9]+)*)/index\\.html$`);
        const slug = expectedPath.exec(entry.path)?.[1];
        if (!slug || slug.length > 80) continue;
        const href = new URL(entry.path, articleIndexUrl).href;
        const date = entry.publishedAt.slice(0, 10);
        const label = categoryLabels[category] || "机构文章";
        items.push(`<li><a href="${esc(href)}">${esc(entry.title)}</a><span>${esc(label)} · <time datetime="${esc(entry.publishedAt)}">${esc(date)}</time> · ${esc(entry.author)}</span></li>`);
      }
    }
    if (!items.length) return "";
    return `<section class="institution-articles"><h${headingLevel}>机构文章</h${headingLevel}><ul>${items.join("")}</ul></section>`;
  }

  function refreshInstitutionArticles() {
    const index = catalogResults.get("institutionArticles")?.data;
    for (const mount of document.querySelectorAll("#sch [data-article-records]")) {
      const recordIds = mount.dataset.articleRecords.split(" ");
      const headingLevel = mount.closest(".commercial-record") ? 3 : 2;
      mount.innerHTML = articleList(recordIds, headingLevel, index);
    }
  }

  function institutionArticleMount(ids, headingLevel) {
    const recordIds = unique(ids);
    if (!articleIndexUrl || !recordIds.length) return "";
    const index = catalogResult("institutionArticles", articleIndexUrl.href, refreshInstitutionArticles)?.data;
    return `<div data-article-records="${esc(recordIds.join(" "))}">${articleList(recordIds, headingLevel, index)}</div>`;
  }

  function showDetails(x, preparedOn = data?.preparedOn, scope = data?.scope || "sample", references) {
    const r = x.r;
    const isProvider = r.recordType === "serviceProvider";
    const related = scope === "sample" && !isProvider ? records : [];
    const same = related.filter(
      (i) =>
        i !== x &&
        (i.r.name === r.name ||
          (i.r.institutionName && i.r.institutionName === r.institutionName) ||
          i.r.institutionName === r.name ||
          r.institutionName === i.r.name),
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
          : ["website", "officialProgramUrl", "sourceCatalogUrl", "sourceUrl", "nameZhSourceUrl", "nameEnSourceUrl"].includes(key)
            ? urlLink(value, "打开链接")
            : key === "verificationStatus" && value === "unverified"
              ? "未独立核验"
            : key === "addressSemanticStatus" && value === "unverified"
              ? "地址字段含义未核验"
            : esc(typeof value === "object" ? JSON.stringify(value) : (key === "nameZhStatus" || key === "nameEnStatus") && Object.hasOwn(nameStatus, value) ? nameStatus[value] : value);
        const label = fields[key] || `未映射字段（${key}）`;
        return `<div><dt>${esc(label)}</dt><dd${missing ? ' class="missing-value"' : ""}>${display}</dd></div>`;
      })
      .join("");
    const articles = r.recordType === "institution"
      ? institutionArticleMount([r.id, references?.sampleId, state.record], 2)
      : isProvider ? institutionArticleMount([r.id], 2) : "";
    const main = `<section class="panel block"><div class="rowline">${badgeRow(x)}${fave(x)}</div><h1>${nameHeading(x)}</h1><p>${nameSubtitle(x)}</p>${x.photo ? thumb(x) : ""}<div class="ops">${r.sourceUrl ? urlLink(r.sourceUrl, "查看原始出处") : ""}${button("schooljson", r.id, "下载记录", "outline")}</div>${articles}<p class="field-count">已展示 ${Object.keys(r).length} 个字段，空值标记为“当前记录未收录”</p><dl>${rows}</dl><details><summary>全部收录字段（JSON）</summary>${button("schoolcopy", r.id, "复制 JSON", "blue")}<pre>${esc(JSON.stringify(r, null, 2))}</pre></details></section>`;
    const sidebar =
      panel(
        "数据来源",
        isProvider
          ? `<b>${esc(x.source || "来源未标注")}</b><p>机构、校区与地址来自教育宝地址清单。地址保留来源原文，核验状态见详情。</p>`
          : `<b>${esc(x.source || "来源未标注")}</b><p>${catalogScopeLabel(scope)} ${esc(preparedOn || "日期未标注")}。排名年份、申请条件和办学许可请以来源页面为准。</p>`,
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
                  `<span>${nameHeading(i)}<small>${nameSubtitle(i)}</small></span>${I.ChevronRight}`,
                  "related",
                ),
              )
              .join(""),
          )
        : "");
    const supplemental = referenceFile(r) ? `<div id="record-references" data-record-id="${esc(r.id)}"${references ? "" : ' data-static aria-live="polite" tabindex="-1"'}>${references ? referencePanel(r, references) : localReferences(r)}</div>` : "";
    return `<div class="wrap"><div class="crumb">${button("schoolback", 1, I.ChevronLeft + "返回列表")}${button("schools", 1, "信源目录")}${I.ChevronRight}${labels[x.kind]}</div>${layout(main + supplemental, sidebar)}</div>`;
  }

  function commercialDetails(group, sourceRecords) {
    const id = group.r.id;
    const name = group.name;
    const main = `<section class="panel block"><div class="rowline">${badgeRow(group)}${fave(group)}</div><h1>${esc(name)}</h1>
      <p>${formatCount(sourceRecords.length)} 条来源记录 · ${formatCount(group.group.sourceIds.length)} 个来源</p>
      <div class="ops">${button("schooljson", id, "下载来源记录 JSON", "outline")}</div></section>`;
    const sections = sourceRecords.map((record) => {
      const fieldsList = Object.entries(record).map(([key, value]) => {
        const label = commercialFields[key] || fields[key] || key;
        const text = key === "entityType" ? commercialTypes[value] || value : value;
        const display = typeof text === "string" && /^https?:\/\/[^\s]+$/i.test(text) ? urlLink(text, text) : esc(text);
        return `<div><dt>${esc(label)}</dt><dd>${display}</dd></div>`;
      }).join("");
      return `<section class="panel block commercial-record"><h2>${esc(commercialSource(record.sourceId))}</h2>
        <p>${esc(commercialTypes[record.entityType] || record.entityType)} · ${esc(record.recordStatus)}</p>
        <div class="ops">${urlLink(record.sourceUrl, "查看原始出处")}</div>
        ${institutionArticleMount([record.recordId], 3)}
        <details><summary>查看全部公开字段（${Object.keys(record).length} 项）</summary><dl>${fieldsList}</dl></details></section>`;
    }).join("");
    const sidebar = panel("收录口径", `<p>目录按来源名称原文精确分组，同名条目可能来自不同主体、品牌、分支或历史名录。</p><p>经营、资质及授权的有效状态请回查对应来源。</p><a href="${esc(commercialFile("commercial-institutions-manifest.json"))}">查看公开数据清单</a>`);
    return `<div class="wrap"><div class="crumb">${button("schoolback", 1, I.ChevronLeft + "返回列表")}${I.ChevronRight}${labels.commercialInstitution}</div>
      ${layout(main + sections, sidebar)}</div>`;
  }

  function renderCommercialDetails(box, id, directory) {
    const group = directory?.data && commercialById.get(id);
    const detailPath = group && new URL(`details/${id.split("-").at(-1).slice(0, 2)}.json?v=${directory.data.version}`, commercialUrl);
    const detail = detailPath && catalogResult("commercialDetail", detailPath.href);
    const rows = detail?.data?.[id];
    if (Array.isArray(rows) && rows.length === group.group.sourceRecordCount) {
      document.title = group.name + " · 机构名称索引";
      box.innerHTML = commercialDetails(group, rows);
      return;
    }
    const status = detail?.data ? { status: 503 } : detail || (directory?.data && !group ? { status: 404 } : directory);
    box.innerHTML = `<div class="wrap panel">${catalogStatus(status, "正在读取机构来源记录…")}${button("schoolback", 1, "返回目录", "blue")}</div>`;
  }

  function render(loaded = false) {
    const box = $("#sch");
    document.title = "国际教育信源目录 · 知渡留学";
    const kind = state.record ? providerKind(state.record) : state.kind;
    const useStaticProviders = Boolean(staticProviderUrl) && kind === "serviceProvider";
    const useCommercialDirectory = Boolean(commercialUrl) && kind === "commercialInstitution";
    const isRemote = isOnlineCatalog() && !useStaticProviders && !useCommercialDirectory;
    const commercialResult = useCommercialDirectory ? getCommercialDirectory() : null;
    if (useCommercialDirectory && state.record) {
      renderCommercialDetails(box, state.record, commercialResult);
      return;
    }
    const providerResult = useStaticProviders ? getStaticProviders() : null;
    if (useStaticProviders && state.record) {
      const row = providerResult?.data && staticProviderRecords.find((item) => item.r.id === state.record);
      if (row) {
        document.title = row.name + " · 国际教育信源目录";
        box.innerHTML = showDetails(row);
      } else {
        const status = providerResult?.data ? { status: 404 } : providerResult;
        box.innerHTML = `<div class="wrap panel">${catalogStatus(status, "正在读取机构记录…")}${button("schoolback", 1, "返回目录", "blue")}</div>`;
      }
      return;
    }
    if (!isRemote && !useStaticProviders && !useCommercialDirectory && !data) {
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
    const listParams = {
      type: state.kind || "all",
      q: state.q,
      region: state.region,
      source: state.source,
      facet: state.facet,
      page: state.page,
      ...(state.saved ? { ids: ids.filter((id) => !isCommercialId(id)).slice(0, 100).join(",") } : {}),
    };
    let full = isRemote ? catalogResult("list", catalogListUrl(listParams)) : null;
    if (staticProviderUrl && full?.status === 400 && state.saved && ids.some(isServiceProviderId)) {
      const remoteIds = ids.filter((id) => !providerKind(id)).slice(0, 100).join(",");
      full = catalogResult("legacySaved", catalogListUrl({ ...listParams, ids: remoteIds }));
    }
    const remote = full?.data;
    const localResult = useStaticProviders ? providerResult : commercialResult;
    const availableRecords = useCommercialDirectory ? commercialResult?.data ? commercialRecords : []
      : useStaticProviders ? providerResult?.data ? staticProviderRecords : [] : records;
    const base = state.saved
      ? availableRecords.filter((i) => ids.includes(i.r.id))
      : availableRecords;
    const scope = base.filter((i) => !state.kind || i.kind === state.kind);
    const words = normalize(state.q).split(/\s+/);
    const matches = scope.filter(
      (i) =>
        (useCommercialDirectory ? matchesCommercialGroup(i.group) : ["source", "region", "facet"].every(
          (k) => !state[k] || state[k] === i[k],
        )) && words.every((w) => i.terms.includes(w)),
    );
    const pages = isRemote ? remote?.pageCount ?? 0 : Math.ceil(matches.length / pageSize),
      page = isRemote ? remote?.page ?? state.page : Math.min(state.page, pages || 1);
    const filterData = remote || catalogResults.get("list")?.data;
    const categories = ["", ...Object.keys(labels).filter((k) => k !== "commercialInstitution" || commercialUrl)]
      .map((k) => {
        let count;
        if (k === "commercialInstitution") {
          count = state.saved ? ids.filter(isCommercialId).length : commercialDataset?.exactNameCount ?? commercialMeta.dataset.count;
        } else if (staticProviderUrl && k === "serviceProvider") {
          count = state.saved ? ids.filter(isServiceProviderId).length : staticProviderDataset?.records.length ?? staticProviderCount;
        } else {
          count = isRemote || isLocalKind(state.kind) ? filterData?.counts?.[k || "all"]
            : base.filter((i) => !k || i.kind === k).length;
        }
        return button(
          "sckind",
          k,
          (labels[k] || "全部数据") +
            (count == null ? "" : ` <span>${formatCount(count)}</span>`),
          k === state.kind ? "active" : "",
        );
      })
      .join("");
    const searchPlaceholder = useCommercialDirectory ? "搜索机构名、国家、城市或来源" : state.kind === "serviceProvider"
      ? "搜索机构名、城市、校区或地址" : "搜索中英文校名、缩写、专业或来源";
    const hotSearches = isLocalKind(state.kind) ? "" : `<div class="hot">热门查询${["MIT", "剑桥大学", "牛津大学", "金融"].map((t) => button("schot", t, t)).join("")}</div>`;
    const title = isLocalKind(state.kind) ? labels[state.kind] : "国际教育信源，<em>一站检索</em>";
    const hero = `<section class="hero"><div class="wrap"><h1>${title}</h1><form id="schoolfind">${I.Search}<input aria-label="搜索公开信源" type="search" maxlength="100" placeholder="${searchPlaceholder}" value="${esc(state.q)}"><button class="primary">搜索</button></form>${hotSearches}</div></section>`;
    const facets = (k, t, n) => {
      if (!isRemote && !useCommercialDirectory) return filter(k, t, unique(scope.map((i) => i[k])), n);
      const options = useCommercialDirectory ? commercialResult?.data && commercialOptions[k] || [] : filterData?.filters[k] || [];
      const values = ["", ...unique([...options, state[k]])];
      const label = (value) => {
        if (!value) return "全部";
        if (useCommercialDirectory) return k === "source" ? commercialSource(value) : k === "facet" ? commercialTypes[value] || value : value;
        return k === "region" ? /^\d+$/.test(value) ? `来源 ID ${value}` : places[value] || value : value;
      };
      return `<div class="filter"><strong>${t}</strong><div>${values.map((value, index) => (more[k] || index <= n || value === state[k] ? button(k, value, esc(label(value)), state[k] === value ? "active" : "") : "")).join("")}</div>${options.length > n ? button("more", k, (more[k] ? "收起" : "更多") + I.ChevronDown, "more") : ""}</div>`;
    };
    const regionLabel = useCommercialDirectory ? "国家/省州/城市" : state.kind === "jointEducation"
      ? "所在省市"
      : state.kind === "serviceProvider"
        ? "城市"
        : state.kind
          ? "国家/地区"
          : "国家/省市";
    const facetLabels = {
      institution: "院校类型",
      ranking: "榜单年份",
      program: "开设院校",
      jointEducation: "办学类别",
      serviceProvider: "服务类型",
      commercialInstitution: "机构类型",
    };
    const filters = `<section class="panel filters"><div class="filter kinds"><strong>数据分类</strong><div>${categories}</div></div>${facets("region", regionLabel, 8)}${facets("source", "数据来源", 7)}${state.kind ? facets("facet", facetLabels[state.kind], 5) : ""}${button("screset", 1, I.RotateCcw + "重置筛选", "reset")}</section>`;
    const pageRecords = isRemote ? (remote?.records ?? []).map((row) => adapt(row, remote.scope !== "sample")) : matches.slice((page - 1) * pageSize, page * pageSize);
    const list = pageRecords
      .map(
        (i) =>
          `<article>${button("schoolitem", i.r.id, thumb(i) + `<span class="body"><strong>${nameHeading(i)}</strong><small>${nameSubtitle(i)}</small>${badgeRow(i)}<span class="meta">${I.MapPin}${esc(unique([i.region, i.city]).join(" · ") || "未标注")}<u></u>${esc(i.source)}</span></span>`, "entry")}${fave(i)}${button("schoolitem", i.r.id, "查看详情" + I.ChevronRight, "view")}</article>`,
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
    const total = isRemote ? remote?.total : isLocalKind(state.kind) && !localResult?.data ? undefined : matches.length;
    const emptyAction = state.saved
      ? button("schoolbook", 1, "退出收藏", "blue")
      : isLocalKind(state.kind) ? button("screset", 1, "重置筛选", "blue") : button("schools", 1, "浏览全部数据", "blue");
    const emptyList = `<div class="blank"><p>${state.saved && !ids.length ? "还没有收藏记录" : "没有匹配的信源记录"}</p>${emptyAction}</div>`;
    const status = isLocalKind(state.kind) && !localResult?.data
      ? catalogStatus(localResult, useCommercialDirectory ? "正在读取机构名称索引…" : "正在读取机构地址清单…")
      : isRemote && !remote ? catalogStatus(full, "正在查询公开信源目录…") : "";
    const favoriteCount = isLocalKind(state.kind) ? ids.filter((id) => providerKind(id) === state.kind).length : ids.length;
    const body = `<section class="panel results" id="schoolresults"><div class="heading"><h2>${state.saved ? "记录收藏" : "查询结果"}</h2>${total == null ? "" : `<small>共 <b>${formatCount(total)}</b> ${useCommercialDirectory ? "个名称" : "条"}</small>`}${button("schoolbook", 1, state.saved ? "查看全部" : I.Star + "收藏 " + favoriteCount, "blue")}</div>${state.q ? button("scq", "", esc(state.q) + I.X, "query") : ""}${status || list || emptyList}${paging}</section>`;
    const publicScope = remote?.scope || filterData?.scope || data?.scope;
    const scopeName = publicScope ? catalogScopeLabel(publicScope) : "公开目录";
    const currentQuery = useCommercialDirectory ? commercialUrl.href : useStaticProviders
      ? staticProviderUrl.href
      : isRemote ? catalogListUrl({ ...listParams, page }) : dataFile("catalog-preview.json");
    const manifest = publicScope === "published" ? "catalog-public-manifest.json" : "manifest.json";
    const schema = publicScope === "published" ? "catalog-public.schema.json" : "catalog.schema.json";
    const dataSourceInfo = useStaticProviders && providerResult?.data
      ? `教育宝地址清单共 ${formatCount(staticProviderRecords.length)} 条。`
      : filterData ? `${scopeName}共 ${formatCount(filterData.counts?.all ?? filterData.total)} 条。` : data ? `${scopeName}共 ${formatCount(records.length)} 条。` : "";
    const preparedInfo = useStaticProviders && providerResult?.data
      ? `<p>整理日期　${esc(providerResult.data.preparedOn)}</p>`
      : filterData ? `<p>整理日期　${esc(filterData.preparedOn)}</p>` : data ? `<p>${esc(data.preparedOn)}<br>${esc(origin)}</p>` : "";
    const refresh = isRemote ? button("screload", 1, I.RotateCcw + "重新查询", "blue") : typeof offlineSchools === "undefined" ? button("screload", 1, loading ? "正在更新…" : I.RotateCcw + "更新数据", "blue") : "";
    const catalogLink = useStaticProviders
      ? "服务机构地址 JSON"
      : isRemote ? (publicScope ? `当前${scopeName} JSON` : "目录查询 JSON") : "演示样本 JSON";
    const manifestLink = useStaticProviders ? "" : `<a href="${esc(dataFile(manifest))}" target="_blank" rel="noopener">数据清单</a>`;
    const schemaUrl = useStaticProviders
      ? serviceProviderFile("service-providers.schema.json")
      : dataFile(schema);
    const index = commercialResult?.data;
    const dataInfo = useCommercialDirectory
      ? `<p>${index ? `${formatCount(index.sourceCount)} 个来源 · ${formatCount(index.sourceRecordCount)} 条来源记录 · ${formatCount(index.exactNameCount)} 个名称分组` : ""}</p><p>按来源名称原文精确分组。同名可能对应不同主体，当前经营、资质及授权状态以原始出处为准。</p><nav class="data-links" aria-label="机器可读数据">
        <a href="${esc(currentQuery)}" target="_blank" rel="noopener">名称索引 JSON</a>
        <a href="${esc(commercialFile("commercial-institutions-manifest.json"))}" target="_blank" rel="noopener">数据清单</a>
        <a href="${esc(commercialFile("commercial-institutions-source-records.jsonl.gz"))}" download>下载全量来源记录</a>
        <a href="${esc(commercialFile("commercial-institutions-source-record.schema.json"))}" target="_blank" rel="noopener">来源记录 Schema</a>
      </nav>`
      : `<p>${dataSourceInfo}分类、名称、来源与原文链接均保留在机器可读数据中。</p>${preparedInfo}${refresh}<nav class="data-links" aria-label="机器可读数据"><a href="${esc(currentQuery)}" target="_blank" rel="noopener">${catalogLink}</a>${manifestLink}${useStaticProviders || publicScope || !isRemote ? `<a href="${esc(schemaUrl)}" target="_blank" rel="noopener">JSON Schema</a>` : ""}</nav>`;
    const sourceReminder = useCommercialDirectory ? "" : "<p>更新时间、排名与项目条件请以原始信源页面为准。</p>";
    box.innerHTML =
      hero +
      `<div class="wrap schoolbody">${filters}<div class="columns">${body}<div><section class="panel info"><h2>${I.BookOpen} 数据说明</h2>${dataInfo}${sourceReminder}</section><section class="panel info"><h2>最近浏览</h2><div id="schoolrecent"><p>打开记录后会显示在这里。</p></div></section></div></div></div>`;
    if (!isRemote || remote) renderRecent();
    $("#schoolfind").onsubmit = (e) => {
      e.preventDefault();
      search($("#schoolfind input").value.trim());
    };
  }

  function renderRecent() {
    const panel = $("#schoolrecent");
    const ids = read("schoolRecent", []).slice(0, 5);
    if (!panel || !ids.length) return;
    const hostedIds = ids.filter((id) => !isCommercialId(id) && (!staticProviderUrl || !isServiceProviderId(id)));
    const hasLocal = Boolean(staticProviderUrl && ids.some(isServiceProviderId));
    const hasCommercial = Boolean(commercialUrl && ids.some(isCommercialId));
    const local = hasLocal ? getStaticProviders() : null;
    const commercial = hasCommercial ? getCommercialDirectory() : null;
    const hasRemote = isOnlineCatalog() && hostedIds.length > 0;
    const result = hasRemote ? catalogResult("recent", catalogListUrl({ ids: hostedIds.join(",") }), renderRecent) : null;
    const known = result?.data ? result.data.records.map((row) => adapt(row, result.data.scope !== "sample")) : records;
    const recent = [...known, ...(local?.data ? staticProviderRecords : [])];
    panel.innerHTML = ids
      .map((id) => isCommercialId(id) && commercial?.data ? commercialById.get(id) : recent.find((row) => row.r.id === id))
      .filter(Boolean)
      .map((row) => button("schoolitem", row.r.id, esc(row.name) + I.ChevronRight))
      .join("") || (result?.status || local?.status || commercial?.status ? "<p>暂时无法读取最近浏览。</p>" :
        (hasRemote && !result?.data) || (hasLocal && !local?.data) || (hasCommercial && !commercial?.data) ? "<p>正在读取最近浏览…</p>" : "<p>暂无可显示的浏览记录。</p>");
  }

  function search(q) {
    change(q && !isLocalKind(state.kind) ? { q, region: "", source: "", facet: "" } : { q });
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
          ...(isLocalKind(state.kind) ? { kind: state.kind } : {}),
        },
        true,
      );
      return true;
    }
    if (state.view !== "schools") return false;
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
        update({ view: "schools", saved: state.saved, kind: isLocalKind(state.kind) ? state.kind : "" }, true);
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
        search(v);
        break;
      case "schoolitem":
        save(
          "schoolRecent",
          unique([v, ...read("schoolRecent", [])]).slice(0, 12),
        );
        update({ record: v, page: state.page });
        break;
      case "schoolback": {
        const kind = providerKind(state.record);
        const directory = !state.kind && isLocalKind(kind) ? { kind } : {};
        update({ record: "", page: state.page, ...directory });
        $("#schoolresults")?.scrollIntoView();
        break;
      }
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
        notice(ids.includes(v) ? "已取消收藏" : "已加入收藏");
        break;
      }
      case "schoolcopy": {
        const row = recordForAction(v);
        if (!row) break;
        navigator.clipboard
          ?.writeText(JSON.stringify(row, null, 2))
          .then(() => notice("已复制 JSON"))
          .catch(() => notice("请选中原始字段手动复制"));
        break;
      }
      case "schooljson": {
        const row = recordForAction(v);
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
        } else if (isOnlineCatalog() || isProviderView(state)) {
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

  function recordForAction(id) {
    if (isCommercialId(id)) {
      const sourceRecords = catalogResults.get("commercialDetail")?.data?.[id];
      const group = commercialById.get(id)?.group;
      return group && sourceRecords ? sourceRecords : null;
    }
    const detail = catalogResults.get("detail")?.data?.record;
    if (detail?.id === id) return detail;
    return (staticProviderUrl && isServiceProviderId(id) ? staticProviderRecords : records).find((row) => row.r.id === id)?.r;
  }

  return { act, render, publishedProviderKind };
})();
window.overeduSchools = schoolModule;
