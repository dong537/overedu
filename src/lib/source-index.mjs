import { createHash } from "node:crypto";

const sourceTypes = {
  Cambridge: "考试机构",
  "Common App": "申请平台",
  Edarabia: "教育信息平台",
  TABS: "学校协会",
  启德教育: "教育信息平台",
  国际教育在线: "教育信息平台",
  国际教育网: "教育信息平台",
  指南者留学: "教育信息平台",
  远播国际教育: "教育信息平台",
  QS: "榜单发布方",
  THE: "榜单发布方",
  软科: "榜单发布方",
  软科GRAS: "榜单发布方",
  CRS中外合作办学监管平台: "监管名录",
};

/** @param {{datasets: Array<{ publisher: string, sourceUrl: string, title: string }>}} [openEducation] */
export function getSourceIndex(catalog, policies, evidence, methods, openEducation, commercialDiscovery) {
  const entries = new Map();
  function add(name, type, url, use, verifiedOn, updateStatus, fieldReviewStatus) {
    const parsedUrl = url && URL.parse(url);
    if (!parsedUrl || !["http:", "https:"].includes(parsedUrl.protocol)) return;
    const host = parsedUrl.hostname;
    const key = JSON.stringify([name, host, use]);
    if (!entries.has(key)) {
      const id = "source-" + createHash("sha256").update(key).digest("hex").slice(0, 20);
      entries.set(key, { id, name, type, host, use, references: new Map() });
    }
    const { references } = entries.get(key);
    const previous = references.get(parsedUrl.href);
    if (!previous || (verifiedOn ?? "") > (previous.verifiedOn ?? "")) {
      references.set(parsedUrl.href, {
        url,
        verifiedOn: verifiedOn ?? null,
        updateStatus: verifiedOn ? updateStatus : "notAssessed",
        fieldReviewStatus: verifiedOn ? fieldReviewStatus : "notReviewed",
      });
    }
  }

  for (const record of catalog.records) {
    const label = { institution: "院校与考点", ranking: "大学排名", program: "专业项目", jointEducation: "中外合作办学" }[record.recordType];
    add(record.source, sourceTypes[record.source] ?? "目录来源", record.sourceUrl, label, null, "notAssessed", "notReviewed");
  }
  for (const policy of policies.records) {
    add(policy.authority, "政策发布机关", policy.officialUrl, "政策原文", policy.verifiedOn ?? null, "statusRecorded", "policyMetadata");
    for (const change of policy.changes) {
      add(change.authority ?? policy.authority, "政府政策来源", change.officialUrl, "政策变更依据", change.verifiedOn ?? null, "statusRecorded", "policyMetadata");
    }
  }
  for (const item of evidence.records) {
    add(item.publisher ?? null, "字段原始来源", item.sourceUrl, "字段核验", item.verifiedOn, "checkedSnapshot", "fieldEvidence");
  }
  for (const method of methods.records) {
    add(method.source, "榜单发布方", method.methodologyUrl, "榜单方法", method.verifiedOn, "checkedSnapshot", "methodology");
  }
  for (const dataset of openEducation?.datasets ?? []) {
    add(dataset.publisher, "官方开放数据", dataset.sourceUrl, dataset.title, null, "notAssessed", "notReviewed");
  }
  for (const source of commercialDiscovery?.sources ?? []) {
    add(
      source.sourceId,
      "国际教育机构目录来源",
      source.sourceUrl,
      `本批来源记录（${source.localRowCount} 条，详情见数据包）`,
      source.lastCheckedOn,
      "statusRecorded",
      "notReviewed",
    );
  }

  const records = Array.from(entries.values(), ({ references, ...entry }) => {
    const links = Array.from(references.values());
    return {
      ...entry,
      lastVerifiedOn: links.map(({ verifiedOn }) => verifiedOn).filter(Boolean).sort().at(-1) ?? null,
      references: links,
    };
  });
  return { schemaVersion: 1, scope: "bundled-catalog-and-source-guide", records };
}

export function rankingMethodFor(record, methods) {
  if (record.recordType !== "ranking" || !Object.hasOwn(record, "year")) return null;
  return methods.records.find((method) =>
    method.source === record.source && method.board === record.board && method.year === record.year,
  ) ?? null;
}

export const evidenceLabels = {
  campus: "校区",
  qualification: "办学资质",
  admissionRequirement: "申请要求",
  applicationDeadline: "申请截止",
};
