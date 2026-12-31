import { Suspense } from "react";
import { notFound, redirect } from "next/navigation";
import Link from "next/link";
import { CopyJsonButton } from "@/components/copy-json-button";
import { siteUrlFor } from "@/lib/site-url";
import { recordReferences } from "@/lib/reference-data";
import { evidenceLabels } from "@/lib/source-index.mjs";
import {
  categoryDefinitions,
  categoryLabel,
  filterOptions,
  filterRecords,
  formatCount,
  getTableCountEntries,
  normalizeQuery,
  pagePreparedOn,
  pageSize,
  parseQueryValue,
  recordDisplayLocation,
  recordMainTitle,
  recordPrimaryDetail,
  rankingPositionLabel,
  recordTypeLabel,
  records,
  regionFilterLabel,
  sampleRecordCount,
  sourceRecordCount,
  type PageCatalogRecord,
  type PageCatalogQuery,
} from "@/lib/catalog";

type PageSearchParams = Promise<Record<string, string | string[] | undefined>>;

export default function Home({ searchParams }: { searchParams: PageSearchParams }) {
  const baseUrl = siteUrlFor();
  const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(baseUrl);
  const datasetSchema = {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name: "知渡国际教育信源",
    description: "按来源组织的院校与考点、大学排名、专业项目、中外合作办学和国际教育服务机构记录。",
    inLanguage: "zh-CN",
    dateModified: pagePreparedOn,
    keywords: ["国际教育", "院校", "大学排名", "留学专业项目", "中外合作办学", "留学服务机构", "留学考试培训", "数据目录"],
    ...(indexable && baseUrl
      ? {
          url: baseUrl,
          "@id": `${baseUrl}#dataset`,
          publisher: {
            "@type": "Organization",
            "@id": `${baseUrl}#organization`,
            name: "知渡国际教育信源",
            url: baseUrl,
          },
          distribution: [
            {
              "@type": "DataDownload",
              name: "国际教育数据演示样本 JSON",
              contentUrl: siteUrlFor("data/catalog-preview.json"),
              encodingFormat: "application/json",
            },
            {
              "@type": "DataDownload",
              name: "教育宝国际教育服务机构地址记录",
              contentUrl: siteUrlFor("data/service-providers.json"),
              encodingFormat: "application/json",
            },
          ],
        }
      : {}),
  };
  const websiteSchema = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: "知渡国际教育信源",
    description: "按来源浏览国际院校、排名、项目与服务机构，并核对原始来源。",
    inLanguage: "zh-CN",
    ...(indexable && baseUrl
      ? {
          url: baseUrl,
          "@id": `${baseUrl}#website`,
          potentialAction: {
            "@type": "SearchAction",
            target: `${baseUrl}/?q={search_term_string}`,
            "query-input": "required name=search_term_string",
          },
        }
      : {}),
  };
  const safeSchema = JSON.stringify(datasetSchema).replaceAll("<", "\\u003c");
  const safeWebsiteSchema = JSON.stringify(websiteSchema).replaceAll("<", "\\u003c");

  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: safeWebsiteSchema }} />
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: safeSchema }} />
      <a className="skip-link" href="#main-content">跳到主要内容</a>
      <SiteHeader />
      <main id="main-content">
        <section className="intro content-width" aria-labelledby="page-title">
          <div className="intro-copy">
            <p className="eyebrow">按来源整理的国际教育信息</p>
            <h1 id="page-title">知渡国际教育信源：院校、排名、项目与服务机构目录</h1>
            <p className="intro-description">
              按类别检索院校与考点、大学排名、专业项目、中外合作办学和国际教育服务机构。打开记录后，可核对来源页面与字段原文。
            </p>
          </div>
          <div className="intro-note" aria-label="数据范围">
            <dl className="intro-facts">
              <div><dt>可筛选记录</dt><dd>{formatCount(records.length)} 条</dd></div>
              <div><dt>数据生成日期</dt><dd>{pagePreparedOn}</dd></div>
            </dl>
            <p>院校等类别展示演示样本，服务机构类别展示已整理的教育宝地址条目。记录保留各自来源范围。</p>
          </div>
        </section>

        <Suspense fallback={<WorkspaceFallback />}>
          <CatalogWorkspace searchParams={searchParams} />
        </Suspense>

        <section className="coverage content-width" aria-labelledby="coverage-title">
          <div className="section-heading">
            <h2 id="coverage-title">数据覆盖范围</h2>
            <p>清洗主表与地址清单条目，数据生成于 {pagePreparedOn}</p>
          </div>
          <div className="coverage-list">
            {getTableCountEntries().map((entry) => (
              <a className="coverage-item" href={categoryHref(entry.type)} key={entry.type}>
                <span className="coverage-label">{entry.label}</span>
                <strong>{formatCount(entry.count)}</strong>
                <span className="coverage-sample">{entry.type === "serviceProvider" ? "地址清单" : "演示样本"} {formatCount(entry.sample)} 条</span>
              </a>
            ))}
          </div>
        </section>

        <MachineReadableSection />
        <MethodologySection />
      </main>
      <SiteFooter />
    </>
  );
}

function SiteHeader() {
  return (
    <header className="site-header">
      <div className="header-inner content-width">
        <Link className="wordmark" href="/" aria-label="国际教育数据目录首页">
          <span className="wordmark-icon" aria-hidden="true">E</span>
          <span>Edu Index</span>
        </Link>
        <nav className="header-nav" aria-label="主导航">
          <a href="#data-directory">数据目录</a>
          <a href="/sources">政策与来源</a>
          <a href="#machine-readable">机器读取</a>
          <a href="#methodology">数据口径</a>
        </nav>
        <a className="header-status" href="#machine-readable">
          <span aria-hidden="true" /> 演示数据
        </a>
      </div>
    </header>
  );
}

async function CatalogWorkspace({ searchParams }: { searchParams: PageSearchParams }) {
  const rawParams = await searchParams;
  const query = normalizeQuery(rawParams);
  const filteredRecords = filterRecords(query);
  const totalPages = Math.ceil(filteredRecords.length / pageSize);
  const safePage = Math.min(query.page, Math.max(totalPages, 1));
  const rawPage = parseQueryValue(rawParams.page);

  if (rawPage && String(safePage) !== rawPage) {
    redirect(buildHref(query, { page: safePage }));
  }

  const currentRecord = query.record ? records.find((record) => record.id === query.record) : undefined;
  if (query.record && !currentRecord) notFound();

  const pageRecords = filteredRecords.slice((safePage - 1) * pageSize, safePage * pageSize);
  const options = filterOptions(query.type);
  const activeFilters = getActiveFilters(query);
  const firstVisibleResult = filteredRecords.length === 0 ? 0 : (safePage - 1) * pageSize + 1;
  const lastVisibleResult = Math.min(safePage * pageSize, filteredRecords.length);

  return (
    <section id="data-directory" className="directory content-width" aria-labelledby="directory-title">
      <div className="directory-heading">
        <div>
          <p className="eyebrow">检索数据目录</p>
          <h2 id="directory-title">搜索与筛选</h2>
        </div>
        <a className="download-link" href={query.type === "serviceProvider" ? "/data/service-providers.json" : "/data/catalog-preview.json"} download>
          下载{query.type === "serviceProvider" ? "机构数据" : "演示样本"} <span aria-hidden="true">↓</span>
        </a>
      </div>

      <nav className="category-nav" aria-label="数据类型">
        {categoryDefinitions.map((category) => (
          <a
            aria-current={query.type === category.value ? "page" : undefined}
            className={query.type === category.value ? "category-link is-current" : "category-link"}
            href={categoryHref(category.value, query)}
            key={category.value}
            aria-label={`${category.label}，${formatCount(sampleRecordCount(category.value))} 条${category.value === "serviceProvider" ? "记录" : "样本"}`}
          >
            <span>{category.label}</span>
            <span className="category-count" aria-hidden="true">{formatCount(sampleRecordCount(category.value))}</span>
          </a>
        ))}
      </nav>

      <form className="filter-form" action="/" method="get" aria-label="筛选目录记录">
        <input type="hidden" name="type" value={query.type} />
        <div className="search-field">
          <label htmlFor="query-search">搜索名称或来源</label>
          <input
            id="query-search"
            name="q"
            type="search"
            autoComplete="off"
            placeholder={query.type === "serviceProvider" ? "输入机构名、城市或地址" : "例如 Cambridge、Harvard、计算机"}
            defaultValue={query.q}
          />
        </div>
        <div className="select-field">
          <label htmlFor="source-filter">数据来源</label>
          <select id="source-filter" name="source" defaultValue={query.source}>
            <option value="">全部来源</option>
            {options.sources.map((source) => <option key={source} value={source}>{source}</option>)}
          </select>
        </div>
        <div className="select-field">
          <label htmlFor="region-filter">{regionFilterLabel(query.type)}</label>
          <select id="region-filter" name="region" defaultValue={query.region}>
            <option value="">全部范围</option>
            {options.regions.map((region) => <option key={region.value} value={region.value}>{region.label}</option>)}
          </select>
        </div>
        <div className="filter-actions">
          <button className="button button-dark" type="submit">应用筛选</button>
          {activeFilters.length > 0 && <a className="clear-link" href={categoryHref(query.type)}>重置筛选</a>}
        </div>
      </form>

      {activeFilters.length > 0 && (
        <div className="active-filters" role="group" aria-label="已应用的筛选条件">
          <span className="active-filters-label">已应用</span>
          <ul>
            {activeFilters.map((filter) => (
              <li key={filter.key}>
                <a href={buildHref(query, { ...filter.clear, page: 1, record: "" })} aria-label={`移除筛选条件 ${filter.label}`}>
                  <span>{filter.label}</span>
                  <span aria-hidden="true">×</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="result-heading">
        <div>
          <h3>{categoryLabel(query.type)}结果</h3>
          <p className="result-summary">显示 {firstVisibleResult}–{lastVisibleResult} 条，共 {formatCount(filteredRecords.length)} 条匹配记录</p>
          <p className="result-scope">{query.type === "serviceProvider" ? "当前地址清单" : "对应来源记录"} {formatCount(sourceRecordCount(query.type))} 条，当前可筛选 {formatCount(sampleRecordCount(query.type))} 条</p>
        </div>
        <span className="result-page">{totalPages ? `第 ${safePage} / ${totalPages} 页` : "没有匹配结果"}</span>
      </div>

      <div className="workspace-grid">
        <section className="records-column" aria-label="目录记录列表">
          {filteredRecords.length > 0 ? (
            <RecordsTable records={pageRecords} type={query.type} query={query} />
          ) : (
            <EmptyResults query={query} />
          )}
          {totalPages > 1 && (
            <Pagination query={query} page={safePage} totalPages={totalPages} />
          )}
        </section>
        <aside className="inspector" id="record-inspector" aria-labelledby="inspector-title">
          {currentRecord ? (
            <RecordInspector record={currentRecord} query={query} />
          ) : (
            <ProvenancePanel resultCount={filteredRecords.length} type={query.type} />
          )}
        </aside>
      </div>
    </section>
  );
}

function RecordsTable({ records: pageRecords, type, query }: { records: PageCatalogRecord[]; type: PageCatalogQuery["type"]; query: PageCatalogQuery }) {
  const columns = tableColumns(type);

  return (
    <div className="table-wrap" role="region" aria-label={`${categoryLabel(type)}结果表格，可横向滚动查看`} tabIndex={0}>
      <table className="records-table">
        <caption className="sr-only">{categoryLabel(type)}记录，共 {pageRecords.length} 条</caption>
        <thead>
          <tr>{columns.map((column) => <th scope="col" key={column}>{column}</th>)}</tr>
        </thead>
        <tbody>
          {pageRecords.map((record) => (
            <tr key={record.id}>
              {renderCells(record, type, query)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function tableColumns(type: PageCatalogQuery["type"]): string[] {
  if (type === "ranking") return ["名次", "大学", "榜单与年份", "国家或地区", "来源"];
  if (type === "program") return ["专业项目", "开设院校", "申请信息", "来源"];
  if (type === "jointEducation") return ["办学单位", "类型", "办学层次", "省份", "来源"];
  if (type === "institution") return ["院校 / 考点", "类型", "国家或地区", "来源"];
  if (type === "serviceProvider") return ["服务机构", "服务类型", "城市", "校区与地址原文", "来源"];
  return ["名称", "数据类别", "国家 / 地区", "来源"];
}

function renderCells(record: PageCatalogRecord, type: PageCatalogQuery["type"], query: PageCatalogQuery) {
  const recordUrl = buildHref(query, { record: record.id }) + "#record-inspector";
  const title = <a className="record-title" href={recordUrl}>{recordMainTitle(record)}</a>;
  const source = <span className="source-name">{record.source ?? "来源未收录"}</span>;

  if (type === "ranking" && record.recordType === "ranking") {
    return <>
      <td data-label="名次"><strong className="rank-value">{rankingPositionLabel(record)}</strong></td>
      <td data-label="大学"><div className="primary-cell">{title}<span>{record.nameEnRaw && record.nameEnRaw !== record.name ? record.nameEnRaw : ""}</span></div></td>
      <td data-label="榜单与年份">{[record.source, record.board, record.year].filter(Boolean).join(" / ") || "当前记录未收录"}</td>
      <td data-label="国家或地区">{recordDisplayLocation(record)}</td>
      <td data-label="来源">{source}</td>
    </>;
  }

  if (type === "program" && record.recordType === "program") {
    return <>
      <td data-label="专业项目"><div className="primary-cell">{title}<span>{record.programProfileRaw ?? "申请概况当前记录未收录"}</span></div></td>
      <td data-label="开设院校">{record.institutionName ?? "当前记录未收录"}</td>
      <td data-label="申请信息">{record.applicationDeadlineRaw ?? "截止日期当前记录未收录"}</td>
      <td data-label="来源">{source}</td>
    </>;
  }

  if (type === "jointEducation" && record.recordType === "jointEducation") {
    return <>
      <td data-label="办学单位"><div className="primary-cell">{title}<span>{record.partnersRaw ?? "合作方当前记录未收录"}</span></div></td>
      <td data-label="类型">{record.kind ?? "当前记录未收录"}</td>
      <td data-label="办学层次">{record.educationLevelRaw ?? "当前记录未收录"}</td>
      <td data-label="省份">{record.province ?? "当前记录未收录"}</td>
      <td data-label="来源">{source}</td>
    </>;
  }

  if (type === "institution" && record.recordType === "institution") {
    return <>
      <td data-label="院校 / 考点"><div className="primary-cell">{title}<span>{record.nameEnRaw ?? ""}</span></div></td>
      <td data-label="类型">{record.entityType ?? "当前记录未收录"}</td>
      <td data-label="国家或地区">{recordDisplayLocation(record)}</td>
      <td data-label="来源">{source}</td>
    </>;
  }

  if (type === "serviceProvider" && record.recordType === "serviceProvider") {
    return <>
      <td data-label="服务机构"><div className="primary-cell">{title}<span>教育宝来源编号：{record.sourceRecordId}</span></div></td>
      <td data-label="服务类型">{record.sourceCategoryName}</td>
      <td data-label="城市">{record.city}</td>
      <td data-label="校区与地址原文"><div className="primary-cell"><span>{record.campusName ?? "校区名称未收录"}</span><span>{record.addressRaw}</span></div></td>
      <td data-label="来源">{source}</td>
    </>;
  }

  return <>
    <td data-label="名称"><div className="primary-cell">{title}<span>{recordPrimaryDetail(record)}</span></div></td>
    <td data-label="数据类别">{recordTypeLabel(record)}</td>
    <td data-label="国家 / 地区">{recordDisplayLocation(record)}</td>
    <td data-label="来源">{source}</td>
  </>;
}

function Pagination({ query, page, totalPages }: { query: PageCatalogQuery; page: number; totalPages: number }) {
  const previousUrl = buildHref(query, { page: page - 1, record: "" });
  const nextUrl = buildHref(query, { page: page + 1, record: "" });

  return (
    <nav className="pagination" aria-label="结果分页">
      {page > 1 ? <a className="page-link" href={previousUrl}>上一页</a> : <span className="page-link is-disabled">上一页</span>}
      <span aria-current="page" className="page-current">第 {page} 页，共 {totalPages} 页</span>
      {page < totalPages ? <a className="page-link" href={nextUrl}>下一页</a> : <span className="page-link is-disabled">下一页</span>}
    </nav>
  );
}

function EmptyResults({ query }: { query: PageCatalogQuery }) {
  return (
    <div className="empty-results">
      <div className="empty-mark" aria-hidden="true">⌕</div>
      <h3>{query.type === "serviceProvider" ? "当前地址清单中没有匹配机构" : "本地样本中没有匹配记录"}</h3>
      <p>{query.type === "serviceProvider" ? "移除来源、城市或搜索条件后再试。" : "完整清洗表可能包含更多记录。移除来源、范围或搜索条件后再试。"}</p>
      <a className="button button-secondary" href={categoryHref(query.type)}>清除筛选条件</a>
    </div>
  );
}

function ProvenancePanel({ resultCount, type }: { resultCount: number; type: PageCatalogQuery["type"] }) {
  const providerDirectory = type === "serviceProvider";
  return (
    <div className="provenance-panel">
      <div className="panel-kicker"><span className="source-dot" aria-hidden="true" /> 可追溯记录</div>
      <h3 id="inspector-title">打开一条记录查看来源</h3>
      <p>{providerDirectory ? "服务机构保留教育宝详情页、分类入口、来源编号和字段原文。" : "每条演示记录保留数据来源页链接。排名、申请日期和办学信息按各自来源展示，不跨来源合并口径。"}</p>
      <div className="panel-rule" />
      <dl className="panel-stats">
        <div><dt>数据生成日期</dt><dd>{pagePreparedOn}</dd></div>
        <div><dt>当前筛选结果</dt><dd>{formatCount(resultCount)} 条记录</dd></div>
        <div><dt>字段空值</dt><dd>保留为 null</dd></div>
      </dl>
      <a className="panel-link" href="#methodology">查看字段与口径说明</a>
    </div>
  );
}

function RecordInspector({ record, query }: { record: PageCatalogRecord; query: PageCatalogQuery }) {
  const json = JSON.stringify(record, null, 2);
  const fields = detailFields(record);
  const { evidence, rankingMethod } = recordReferences(record);

  return (
    <div className="record-inspector">
      <div className="inspector-topline">
        <div className="panel-kicker"><span className="source-dot" aria-hidden="true" /> {recordTypeLabel(record)}</div>
        <a className="close-detail" href={buildHref(query, { record: "" })} aria-label="关闭记录详情">关闭</a>
      </div>
      <h3 id="inspector-title">{recordMainTitle(record)}</h3>
      <p className="record-location">{recordDisplayLocation(record)}</p>
      {record.sourceUrl ? (
        <a className="source-button" href={record.sourceUrl} target="_blank" rel="noopener noreferrer">
          打开来源页面 <span aria-hidden="true">↗</span>
        </a>
      ) : <span className="source-button is-unavailable">记录级来源链接未收录</span>}
      <CopyJsonButton json={json} fileName={`${record.id}.json`} />
      <h4 className="detail-heading">全部字段 · {fields.length}</h4>
      <dl className="detail-fields">
        {fields.map(([label, value]) => (
          <div className="detail-field" key={label}>
            <dt>{label}</dt>
            <dd>{renderFieldValue(value)}</dd>
          </div>
        ))}
      </dl>
      {evidence.length > 0 && (
        <section aria-labelledby="inspector-evidence-heading">
          <h4 className="detail-heading" id="inspector-evidence-heading">官方字段证据 · {evidence.length}</h4>
          <dl className="detail-fields">
            {evidence.map((item) => (
              <div className="detail-field" key={item.id}>
                <dt>{evidenceLabels[item.field as keyof typeof evidenceLabels] ?? item.field}</dt>
                <dd>{item.valueRaw}</dd>
                <dd>{item.applicability}</dd>
                <dd><a href={item.sourceUrl}>{item.sourceTitle}</a></dd>
                {item.sourceLocator && <dd>原文位置　{item.sourceLocator}</dd>}
                <dd>已对照原文 · <time dateTime={item.verifiedOn}>{item.verifiedOn}</time></dd>
              </div>
            ))}
          </dl>
          <a className="panel-link" href={`/sources#record-${record.id}`}>查看来源页中的字段记录</a>
        </section>
      )}
      {rankingMethod && (
        <section aria-labelledby="inspector-rank-heading">
          <h4 className="detail-heading" id="inspector-rank-heading">榜单版本与官方方法</h4>
          <dl className="detail-fields">
            <div className="detail-field"><dt>榜单版本</dt><dd>{rankingMethod.edition}</dd></div>
            <div className="detail-field"><dt>学科范围</dt><dd>{rankingMethod.subjectScope}</dd></div>
            <div className="detail-field"><dt>评分口径</dt><dd>{rankingMethod.scoreNote}</dd></div>
            <div className="detail-field">
              <dt>方法来源</dt>
              <dd>{rankingMethod.methodologyUrl ? <a href={rankingMethod.methodologyUrl}>查看官方方法</a> : "官方方法链接待核验"}</dd>
              {rankingMethod.verifiedOn && <dd>核验日期　<time dateTime={rankingMethod.verifiedOn}>{rankingMethod.verifiedOn}</time></dd>}
            </div>
          </dl>
          <a className="panel-link" href={`/sources#method-${rankingMethod.id}`}>查看榜单说明及样本分数</a>
        </section>
      )}
      <details className="json-disclosure">
        <summary>查看原始 JSON 对象</summary>
        <pre tabIndex={0} aria-label="当前记录 JSON 数据">{json}</pre>
      </details>
    </div>
  );
}

const fieldLabels: Record<string, string> = {
  recordType: "记录类型",
  id: "稳定记录 ID",
  nameEnRaw: "英文名称（来源原文）",
  entityType: "机构类型",
  country: "国家或地区",
  region: "省 / 州 / 地区",
  city: "城市",
  citySub: "来源城市标识",
  address: "地址",
  addressRaw: "地址（来源原文）",
  campusName: "校区名称（来源原文）",
  phone: "联系电话",
  email: "联系邮箱",
  sourceFile: "来源文件标识（本地追溯）",
  sourceRecordNumber: "来源记录序号（本地追溯）",
  sourceRecordKey: "来源记录键（本地追溯）",
  source: "来源名称",
  website: "机构网站",
  foundingYear: "成立年份",
  externalId: "来源编号",
  sourceCatalogUrl: "来源目录",
  sourceUrlScope: "来源链接范围",
  sourceCountryCode: "来源国家代码",
  reviewStatus: "数据复核状态",
  sourceUrl: "来源页面",
  sourceCategory: "来源分类代码",
  sourceCategoryName: "来源分类",
  sourceRecordId: "来源记录编号",
  verificationStatus: "机构核验状态",
  sourceObservedAt: "来源观察时间",
  addressSemanticStatus: "地址字段语义核验状态",
  board: "榜单标识",
  year: "年份",
  rank: "名次",
  rankRaw: "名次原文",
  score: "来源分数",
  scoreRaw: "来源分数原文",
  subject: "学科",
  institutionName: "开设院校",
  countryId: "国家 / 地区 ID（原始编号）",
  majorId: "专业 ID",
  programProfileRaw: "方向 / 开学月 / 学制 / 学费（原始文本）",
  greRequirementRaw: "GRE 要求（原始文本）",
  languageRequirementRaw: "语言要求（原始文本）",
  applicationOpenRaw: "申请开放日期（原始文本）",
  applicationDeadlineRaw: "申请截止日期（原始文本）",
  officialProgramUrl: "院校项目页",
  slug: "项目标识",
  title: "项目标题（来源原文）",
  keywords: "检索关键词（来源原文）",
  province: "所在省份",
  sourceId: "来源记录编号",
  kind: "办学类型",
  attribute: "机构属性",
  legalRepresentative: "法定代表人",
  principal: "负责人",
  partnersRaw: "合作方（原始文本）",
  educationLevelRaw: "办学层次（原始文本）",
  durationRaw: "学制（原始文本）",
  enrollmentScaleRaw: "办学规模（原始文本）",
  externalInstitutionName: "外方院校",
  projectIntakePerCohortRaw: "每期招生人数（原始文本）",
  projectEnrollmentCountRaw: "项目招生人数（来源值）",
  projectEnrollmentCapacityRaw: "项目招生规模（来源值）",
  enrollmentYearsRaw: "招生年份（原始文本）",
  enrollmentMethodRaw: "招生方式（原始文本）",
  majorsRaw: "专业（原始文本）",
  certificatesRaw: "证书（原始文本）",
  approvalAuthority: "审批机关",
  licenseNumber: "许可证编号",
  licenseType: "许可证类型",
  licenseValidUntilRaw: "许可证有效期（原始文本）",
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

function detailFields(record: PageCatalogRecord): Array<[string, unknown]> {
  const nameLabel = record.recordType === "institution"
    ? "院校或考点"
    : record.recordType === "ranking"
      ? "大学名称"
      : record.recordType === "program"
        ? "专业名称"
        : record.recordType === "jointEducation"
          ? "办学单位"
          : "服务机构名称";

  return Object.entries(record).map(([key, value]) => [fieldLabels[key] ?? (key === "name" ? nameLabel : key), value]);
}

function renderFieldValue(value: unknown) {
  if (value === null || value === "") return <span className="missing-value">当前记录未收录</span>;
  if (typeof value === "string" && value.startsWith("https://")) {
    return <a href={value} target="_blank" rel="noopener noreferrer">{value}</a>;
  }
  if (typeof value === "string" && value.startsWith("http://")) {
    return <a href={value} target="_blank" rel="noopener noreferrer">{value}</a>;
  }
  if (typeof value === "object") {
    return <pre className="field-json">{JSON.stringify(value, null, 2)}</pre>;
  }
  return String(value);
}

function MachineReadableSection() {
  return (
    <section id="machine-readable" className="machine-readable content-width" aria-labelledby="machine-title">
      <div className="machine-copy">
        <p className="eyebrow">机器读取</p>
        <h2 id="machine-title">记录也可以直接作为 JSON 使用</h2>
        <p>结构化文件含版本号、稳定记录 ID、来源链接、明确的数据类型和 JSON Schema。未收录的值写成 null，未标准化的来源字段保留原文。</p>
      </div>
      <div className="machine-files">
        <a href="/data/catalog-preview.json" download>
          <span className="file-type">JSON</span>
          <span><strong>演示样本</strong><small>/data/catalog-preview.json</small></span>
          <span className="file-arrow" aria-hidden="true">↓</span>
        </a>
        <a href="/data/service-providers.json" download>
          <span className="file-type">JSON</span>
          <span><strong>服务机构地址记录</strong><small>/data/service-providers.json · 893 条</small></span>
          <span className="file-arrow" aria-hidden="true">↓</span>
        </a>
        <a href="/data/service-providers.schema.json" target="_blank" rel="noopener noreferrer">
          <span className="file-type">Schema</span>
          <span><strong>服务机构字段结构</strong><small>/data/service-providers.schema.json</small></span>
          <span className="file-arrow" aria-hidden="true">↗</span>
        </a>
        <a href="/data/catalog.schema.json" target="_blank" rel="noopener noreferrer">
          <span className="file-type">Schema</span>
          <span><strong>字段结构</strong><small>/data/catalog.schema.json</small></span>
          <span className="file-arrow" aria-hidden="true">↗</span>
        </a>
        <a href="/data/manifest.json" target="_blank" rel="noopener noreferrer">
          <span className="file-type">JSON</span>
          <span><strong>数据清单</strong><small>/data/manifest.json</small></span>
          <span className="file-arrow" aria-hidden="true">↗</span>
        </a>
        <a href="/data/manifest.schema.json" target="_blank" rel="noopener noreferrer">
          <span className="file-type">Schema</span>
          <span><strong>清单结构</strong><small>/data/manifest.schema.json</small></span>
          <span className="file-arrow" aria-hidden="true">↗</span>
        </a>
      </div>
    </section>
  );
}

function MethodologySection() {
  return (
    <section id="methodology" className="methodology content-width" aria-labelledby="methodology-title">
      <div className="methodology-heading">
        <p className="eyebrow">来源与口径</p>
        <h2 id="methodology-title">读数据前，先确认它表达什么</h2>
      </div>
      <div className="methodology-grid">
        <article>
          <h3>来源分别保留</h3>
          <p>院校、考点、大学排名、专业项目和中外合作办学来自演示样本。服务机构单独使用教育宝的出国留学与考试培训地址清单，不并入院校实体。</p>
        </article>
        <article>
          <h3>演示样本不是全量</h3>
          <p>院校、排名、专业项目与合作办学当前共 88 条演示记录。服务机构另外展示 722 条出国留学机构和 171 条留学考试培训记录，范围仅限两份已提供地址清单。</p>
        </article>
        <article>
          <h3>原始字段明确标注</h3>
          <p>专业项目中的方向、开学月、学制、学费等内容仍保留在原始文本字段。日期、分数和许可信息缺失时会显示“当前记录未收录”。</p>
        </article>
        <article>
          <h3>发布权利待逐源核对</h3>
          <p>机构记录保留教育宝详情页和分类入口。城市、校区与地址均是来源原值，尚未独立核验；来源记录日期和再发布许可尚未逐项确认。</p>
        </article>
      </div>
    </section>
  );
}

function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="footer-inner content-width">
        <span>国际教育数据目录</span>
        <span>数据生成于 {pagePreparedOn}</span>
        <a href="#main-content">返回页面顶部 ↑</a>
      </div>
    </footer>
  );
}

function WorkspaceFallback() {
  return (
    <section id="data-directory" className="directory content-width" aria-label="正在加载演示记录">
      <div className="loading-line" />
      <p>正在整理当前筛选结果…</p>
    </section>
  );
}

function categoryHref(type: PageCatalogQuery["type"], query?: PageCatalogQuery): string {
  return buildHref(query ?? { type, q: "", source: "", region: "", page: 1, record: "" }, {
    type,
    source: "",
    region: "",
    page: 1,
    record: "",
  });
}

function getActiveFilters(query: PageCatalogQuery): Array<{ key: string; label: string; clear: Partial<PageCatalogQuery> }> {
  const filters: Array<{ key: string; label: string; clear: Partial<PageCatalogQuery> }> = [];
  if (query.q) filters.push({ key: "q", label: `关键词：${query.q}`, clear: { q: "" } });
  if (query.source) filters.push({ key: "source", label: `来源：${query.source}`, clear: { source: "" } });
  if (query.region) filters.push({ key: "region", label: `${regionFilterLabel(query.type)}：${query.region}`, clear: { region: "" } });
  return filters;
}

function buildHref(query: PageCatalogQuery, changes: Partial<PageCatalogQuery>): string {
  const nextQuery = { ...query, ...changes };
  const params = new URLSearchParams();
  if (nextQuery.type !== "all") params.set("type", nextQuery.type);
  if (nextQuery.q) params.set("q", nextQuery.q);
  if (nextQuery.source) params.set("source", nextQuery.source);
  if (nextQuery.region) params.set("region", nextQuery.region);
  if (nextQuery.page > 1) params.set("page", String(nextQuery.page));
  if (nextQuery.record) params.set("record", nextQuery.record);
  const search = params.toString();
  return search ? `/?${search}` : "/";
}
