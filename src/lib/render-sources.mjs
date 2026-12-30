import { evidenceLabels, rankingMethodFor } from "./source-index.mjs";

const updateLabels = {
  notAssessed: "更新情况未核验",
  statusRecorded: "已核对政策状态",
  checkedSnapshot: "已核对当日页面",
};

const reviewLabels = {
  notReviewed: "样本字段未逐项核验",
  policyMetadata: "政策信息已核对",
  fieldEvidence: "所列字段已核对",
  methodology: "榜单方法已核对",
};

function escape(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function officialLink(value, label) {
  const url = value && URL.parse(value);
  return url && (url.protocol === "https:" || url.protocol === "http:")
    ? `<a href="${escape(url.href)}">${escape(label)}</a>`
    : "";
}

function facts(values) {
  return `<dl class="source-facts">${values.map(([label, value]) => `<div><dt>${escape(label)}</dt><dd>${escape(value ?? "未标注")}</dd></div>`).join("")}</dl>`;
}

function dataLinks(dataBase, file) {
  return `<div class="source-actions"><a href="${dataBase}${file}.json">查看 JSON</a><a href="${dataBase}${file}.schema.json">字段 Schema</a></div>`;
}

function sourceIndexLinks(dataBase) {
  return `<div class="source-actions"><a href="${dataBase}source-index.json">来源索引 JSON</a><a href="${dataBase}source-index.schema.json">来源索引 Schema</a><a href="${dataBase}commercial-source-discovery.json">商业来源采集概览</a><a href="${dataBase}commercial-source-discovery.schema.json">采集概览 Schema</a><a href="${dataBase}commercial-institutions-manifest.json">机构数据包清单</a><a href="${dataBase}commercial-institutions-source-records.jsonl.gz" download>下载全部来源记录</a><a href="${dataBase}commercial-institutions-name-index.jsonl.gz" download>下载机构名称索引</a><a href="${dataBase}service-providers.json">教育宝机构目录（893 条）</a><a href="${dataBase}service-providers.schema.json">机构目录 Schema</a></div>`;
}

function policyCard(policy) {
  const changes = policy.changes.map((change) => `<li><time datetime="${escape(change.date)}">${escape(change.date)}</time> <strong>${escape(change.kind)}</strong><p>${escape(change.description)}</p>${officialLink(change.officialUrl, "查看变更依据")}${change.verifiedOn ? `<p>核验日期　<time datetime="${escape(change.verifiedOn)}">${escape(change.verifiedOn)}</time></p>` : ""}</li>`).join("");
  return `<article class="source-card" id="${escape(policy.id)}">
    <span class="source-tag">${escape(policy.region)} · ${escape(policy.topic)}</span>
    <h3>${escape(policy.title)}</h3>
    ${facts([["发布机关", policy.authority], ["文号", policy.documentNumber], ["发布日期", policy.publishedOn], ["生效日期", policy.effectiveOn], ["生效状态", policy.status], ["最近核验", policy.verifiedOn]])}
    <p>${escape(policy.statusBasis)}</p>
    <div class="source-actions">${officialLink(policy.officialUrl, "查看政策原文")}</div>
    <details><summary>变更记录 · ${policy.changes.length}</summary>${changes ? `<ol class="source-history">${changes}</ol>` : "<p>当前未收录可追溯的变更记录。</p>"}</details>
  </article>`;
}

function evidenceCards(records, catalogHref) {
  const groups = Map.groupBy(records, (record) => record.recordId);
  return Array.from(groups, ([id, fields]) => {
    const first = fields[0];
    const fieldRows = fields.map((item) => `<li><strong>${escape(evidenceLabels[item.field])}</strong>
      <p class="source-original">${escape(item.valueRaw)}</p>
      <p>适用范围　${escape(item.applicability)}</p>
      <p>最近核验　${escape(item.verifiedOn)} · ${item.reviewStatus === "sourceChecked" ? "已对照原文" : "未标注复核结果"}</p>
      ${item.sourceLocator ? `<p>原文位置　${escape(item.sourceLocator)}</p>` : ""}
      ${officialLink(item.sourceUrl, item.sourceTitle)}</li>`).join("");
    const recordHref = `${catalogHref}#view=schools&record=${encodeURIComponent(id)}`;
    return `<article class="source-card" id="record-${escape(id)}"><h3>${escape(first.recordName)}</h3><div class="source-actions"><a href="${escape(recordHref)}">打开目录记录</a></div><ul class="source-history">${fieldRows}</ul></article>`;
  }).join("");
}

function sourceCard(entry) {
  const fieldStates = [...new Set(entry.references.map((reference) => reviewLabels[reference.fieldReviewStatus]))].join("、");
  const updateStates = [...new Set(entry.references.map((reference) => updateLabels[reference.updateStatus]))].join("、");
  const references = entry.references.map((reference, index) => `<li>${officialLink(reference.url, `来源页面 ${index + 1}`)}<p>${escape(reference.verifiedOn ?? "核验日期未记录")} · ${escape(updateLabels[reference.updateStatus])} · ${escape(reviewLabels[reference.fieldReviewStatus])}</p></li>`).join("");
  return `<article class="source-card" id="${escape(entry.id)}"><span class="source-tag">${escape(entry.type)} · ${escape(entry.use)}</span>
    <h3>${escape(entry.name ?? entry.host)}</h3><p class="source-domain">${escape(entry.host)}</p>
    ${facts([["最近核验", entry.lastVerifiedOn ?? "未记录"], ["更新状态", updateStates], ["字段复核", fieldStates]])}
    <details><summary>来源与核验记录 · ${entry.references.length}</summary><ul class="source-history">${references}</ul></details>
  </article>`;
}

function rankingCard(method, samples) {
  const linkLabel = method.methodologyScope === "edition" ? "查看该版官方方法" : "查看榜单通用官方方法";
  const scores = samples.map((sample) => `<li id="score-${escape(sample.id)}"><strong>${escape(sample.name)}</strong>
    ${facts([["学科", sample.subject ?? "样本未收录"], ["评分原文", sample.scoreRaw ?? "样本未收录"]])}
    ${officialLink(sample.sourceUrl, "查看原榜单")}</li>`).join("");
  return `<article class="source-card" id="method-${escape(method.id)}">
    <span class="source-tag">${escape(method.source)}</span><h3>${escape(method.edition)}</h3>
    ${facts([["榜单标识", method.board], ["版本年份", method.year], ["学科范围", method.subjectScope], ["最近核验", method.verifiedOn]])}
    <p>${escape(method.scoreNote)}</p>
    <div class="source-actions">${officialLink(method.methodologyUrl, linkLabel) || "<span>官方方法链接未核验</span>"}</div>
    ${scores ? `<details><summary>样本评分原文 · ${samples.length}</summary><ul class="source-history">${scores}</ul></details>` : ""}
  </article>`;
}

function openDatasetCard(dataset) {
  const rows = dataset.records.map((record) => {
    const secondaryLink = record.portalLink
      ? officialLink(record.portalLink.url, record.portalLink.anchorText)
      : officialLink(record.websiteUrl, "项目网站");
    return `<li><strong>${escape(record.name)}</strong>
      <p>收录日期 <time datetime="${escape(record.observedAt)}">${escape(record.observedAt.slice(0, 10))}</time>${record.sourceUpdatedOn ? ` · 原页更新 <time datetime="${escape(record.sourceUpdatedOn)}">${escape(record.sourceUpdatedOn)}</time>` : ""}</p>
      <div class="source-actions">${officialLink(record.sourceUrl, "查看官方记录")}${secondaryLink}</div></li>`;
  }).join("");
  return `<article class="source-card" id="${escape(dataset.id)}">
    <h3>${escape(dataset.title)}</h3>
    ${facts([["发布方", dataset.publisher], ["收录记录", dataset.records.length]])}
    <p>${escape(dataset.coverageNote)}</p>
    <p>${escape(dataset.attribution)} ${escape(dataset.modificationNote)}</p>
    <div class="source-actions">${officialLink(dataset.sourceUrl, "官方目录")}${officialLink(dataset.license.url, dataset.license.name)}${officialLink(dataset.license.noticeUrl, "发布方版权声明")}</div>
    <details><summary>展开 ${dataset.records.length} 条记录</summary><ul class="source-history">${rows}</ul></details>
  </article>`;
}

function collectionCard(dataset) {
  const downloadUrl = typeof dataset.downloadUrl === "string" && /^\/data\/collections\/[a-z0-9-]+\.jsonl\.gz$/.test(dataset.downloadUrl)
    ? dataset.downloadUrl
    : null;
  const recordSchemaUrl = dataset.recordSchemaUrl === "/data/collections/source-record.schema.json"
    ? dataset.recordSchemaUrl
    : null;
  const fieldDictionaryUrl = typeof dataset.fieldDictionaryUrl === "string" && /^\/data\/collections\/[a-z0-9.-]+\.fields\.json$/.test(dataset.fieldDictionaryUrl)
    ? dataset.fieldDictionaryUrl
    : null;
  const fileSize = Number.isFinite(dataset.downloadBytes)
    ? `${(dataset.downloadBytes / 1024 / 1024).toFixed(1)} MB`
    : "未标注";
  return `<article class="source-card" id="collection-${escape(dataset.id)}">
    <span class="source-tag">${escape(dataset.sourceId)}</span><h3>${escape(dataset.title)}</h3>
    ${facts([
      ["发布方", dataset.publisher], ["记录数", dataset.recordCount], ["快照日期", dataset.snapshotDate],
      ["数据观测时间", dataset.observedAt],
      ...(dataset.sourceMetadataModifiedAt ? [["来源元数据更新", dataset.sourceMetadataModifiedAt.slice(0, 10)]] : []),
      ["公开字段", dataset.publishedFieldCount === null ? "按记录类别保留官方字段" : `${dataset.publishedFieldCount} 个字段`],
      ["文件大小", fileSize], ["许可证", dataset.license?.name],
    ])}
    <p>${escape(dataset.scopeNote)}</p><p>${escape(dataset.attribution)} ${escape(dataset.modificationNote)}</p>
    <div class="source-actions">${officialLink(dataset.sourceUrl, "官方数据集")}${officialLink(dataset.license?.url, "许可证")}
      ${downloadUrl ? `<a href="${escape(downloadUrl)}" download>下载 JSONL.gz</a>` : ""}
      ${fieldDictionaryUrl ? `<a href="${escape(fieldDictionaryUrl)}">下载字段字典</a>` : ""}
      ${recordSchemaUrl ? `<a href="${escape(recordSchemaUrl)}">记录 Schema</a>` : ""}</div>
    <p class="source-domain">SHA-256 ${escape(dataset.sha256)}</p>
  </article>`;
}

function latestSourceDate(value) {
  const dates = [];
  const keyPattern = /(date|verified|observed|snapshot|published|effective|modified|updated|retrieved)/i;
  const datePattern = /^(\d{4}-\d{2}-\d{2})(?:[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?$/;
  function visit(node, key = "") {
    if (Array.isArray(node)) {
      node.forEach((item) => visit(item, key));
      return;
    }
    if (!node || typeof node !== "object") {
      if (keyPattern.test(key) && typeof node === "string") {
        const match = node.match(datePattern);
        if (match) dates.push(match[1]);
      }
      return;
    }
    Object.entries(node).forEach(([childKey, child]) => visit(child, childKey));
  }
  visit(value);
  return dates.length ? dates.sort().at(-1) : null;
}

export function renderSourcesPage({ policies, evidence, methods, sources, catalog, openEducation, collections }, { catalogHref, dataBase, assetBase, canonical }) {
  const rankingSamples = Map.groupBy(catalog.records.filter((record) => record.recordType === "ranking"), (record) => rankingMethodFor(record, methods)?.id);
  const openDatasets = openEducation?.datasets ?? [];
  const sourceCollections = collections?.collections ?? [];
  const pageTitle = "政策与来源｜知渡国际教育信源";
  const pageDescription = "查阅国际教育政策原文、院校与项目字段核验记录、大学排名方法，以及可下载的官方开放数据快照。";
  const latestDate = latestSourceDate({ policies, evidence, methods, sources, openEducation, collections });
  const siteRoot = canonical ? canonical.replace(/\/sources\.html$/, "") : null;
  const pageSchema = {
    "@type": "CollectionPage",
    name: pageTitle,
    description: pageDescription,
    inLanguage: "zh-CN",
    isPartOf: {
      "@type": "WebSite",
      name: "知渡国际教育信源",
      ...(siteRoot ? { url: siteRoot, "@id": siteRoot } : {}),
    },
    ...(canonical ? { url: canonical, "@id": canonical, mainEntityOfPage: canonical } : {}),
    publisher: {
      "@type": "Organization",
      ...(siteRoot ? { "@id": `${siteRoot}#organization` } : {}),
      name: "知渡国际教育信源",
      ...(siteRoot ? { url: siteRoot } : {}),
    },
    ...(latestDate ? { dateModified: latestDate } : {}),
  };
  const breadcrumbSchema = {
    "@type": "BreadcrumbList",
    itemListElement: [
      {
        "@type": "ListItem",
        position: 1,
        name: "国际教育信源",
        ...(siteRoot ? { item: siteRoot } : {}),
      },
      {
        "@type": "ListItem",
        position: 2,
        name: "政策与来源",
        ...(canonical ? { item: canonical } : {}),
      },
    ],
  };
  if (canonical) breadcrumbSchema["@id"] = `${canonical}#breadcrumb`;
  const socialImage = siteRoot ? `${siteRoot}/zhidu/world.webp` : `${assetBase}world.webp`;
  if (canonical) pageSchema.image = socialImage;
  const pageSchemaJson = JSON.stringify({ "@context": "https://schema.org", "@graph": [pageSchema, breadcrumbSchema] }).replaceAll("<", "\\u003c");
  return `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${pageTitle}</title>
  <meta name="description" content="${pageDescription}">
  <meta name="author" content="知渡国际教育信源">
  <meta name="robots" content="${canonical ? "index,follow" : "noindex,follow"}">
  ${canonical ? `<link rel="canonical" href="${escape(canonical)}">\n` : ""}  <meta property="og:type" content="website">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:site_name" content="知渡国际教育信源">
  <meta property="og:title" content="${pageTitle}">
  <meta property="og:description" content="${pageDescription}">
  ${canonical ? `<meta property="og:url" content="${escape(canonical)}">\n` : ""}  <meta property="og:image" content="${escape(socialImage)}">
  <meta property="og:image:alt" content="国际教育数据目录与来源索引">
  ${latestDate ? `<meta property="og:updated_time" content="${escape(latestDate)}">\n` : ""}  <meta name="twitter:image:alt" content="国际教育数据目录与来源索引">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="${pageTitle}">
  <meta name="twitter:description" content="${pageDescription}">
  <meta name="twitter:image" content="${escape(socialImage)}">
  <link rel="alternate" type="text/markdown" href="${assetBase}sources.md">
  <script type="application/ld+json">${pageSchemaJson}</script>
  <link rel="icon" href="${assetBase}icon.svg">
  <link rel="stylesheet" href="${assetBase}sources.css">
</head>
<body>
  <a class="source-skip" href="#source-content">跳到正文</a>
  <header class="source-header"><div class="source-wrap"><a class="source-brand" href="${catalogHref}">知渡 · 国际教育信源</a><nav aria-label="主导航"><a href="${catalogHref}">数据目录</a><a href="#source-content" aria-current="page">政策与来源</a></nav></div></header>
  <main class="source-wrap" id="source-content">
    <nav class="source-breadcrumb" aria-label="面包屑"><a href="${catalogHref}">国际教育信源</a><span aria-hidden="true">/</span><span aria-current="page">政策与来源</span></nav>
    <div class="source-intro"><h1>政策与来源</h1><p>查政策原文和变更，核对院校与项目字段，了解不同榜单的版本、学科与分数口径。</p></div>
    <nav class="source-menu" aria-label="本页目录"><a href="#policies">政策原文</a><a href="#evidence">字段核验</a><a href="#sources">来源索引</a><a href="#ranking-methods">排名方法</a>${openDatasets.length ? '<a href="#open-education">开放教育数据</a>' : ""}${sourceCollections.length ? '<a href="#source-collections">可下载数据集</a>' : ""}</nav>
    <section id="policies" aria-labelledby="policy-title"><div class="source-section-head"><h2 id="policy-title">政策原文与变更</h2>${dataLinks(dataBase, "policies")}</div><div class="source-grid">${policies.records.map(policyCard).join("")}</div></section>
    <section id="evidence" aria-labelledby="evidence-title"><div class="source-section-head"><h2 id="evidence-title">院校与项目字段核验</h2>${dataLinks(dataBase, "catalog-evidence")}</div><div class="source-grid">${evidenceCards(evidence.records, catalogHref)}</div></section>
    <section id="sources" aria-labelledby="sources-title"><div class="source-section-head"><h2 id="sources-title">来源索引与核验记录</h2>${sourceIndexLinks(dataBase)}</div><p>商业机构数据分别提供 P03–P29 来源记录包与教育宝 893 条服务机构目录。P03–P29 数据包包含全部来源列项，并提供按原始机构名精确分组的名称索引。最近核验日期只覆盖标注日期的链接，网页更新情况以原站为准。</p><div class="source-grid">${sources.records.map(sourceCard).join("")}</div></section>
    <section id="ranking-methods" aria-labelledby="ranking-title"><div class="source-section-head"><h2 id="ranking-title">排名来源与方法</h2>${dataLinks(dataBase, "ranking-methods")}</div><div class="source-grid">${methods.records.map((method) => rankingCard(method, rankingSamples.get(method.id) ?? [])).join("")}</div></section>
    ${openDatasets.length ? `<section id="open-education" aria-labelledby="open-education-title"><div class="source-section-head"><h2 id="open-education-title">开放教育数据</h2>${dataLinks(dataBase, "open-education")}</div><div class="source-grid">${openDatasets.map(openDatasetCard).join("")}</div></section>` : ""}
    ${sourceCollections.length ? `<section id="source-collections" aria-labelledby="source-collections-title"><div class="source-section-head"><h2 id="source-collections-title">可下载数据集</h2><div class="source-actions"><a href="${dataBase}collections.json">数据集清单 JSON</a><a href="${dataBase}collections.schema.json">清单 Schema</a></div></div><p>每份快照都标注来源、许可证、覆盖范围、观测时间和文件校验值。状态可能晚于原站，使用前请查看官方来源。</p><div class="source-grid">${sourceCollections.map(collectionCard).join("")}</div></section>` : ""}
  </main>
  <footer class="source-wrap source-footer"><a href="#source-content">返回顶部 ↑</a></footer>
</body>
</html>`;
}
