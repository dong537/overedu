import catalogJson from "@/data/catalog-preview.json";

export type CatalogType = "all" | "institution" | "ranking" | "program" | "jointEducation";

export type InstitutionRecord = {
  recordType: "institution";
  id: string;
  name: string | null;
  nameEnRaw: string | null;
  entityType: string | null;
  country: string | null;
  region: string | null;
  city: string | null;
  address: string | null;
  phone: string | null;
  email: string | null;
  sourceFile?: string | null;
  sourceRecordNumber?: string | null;
  sourceRecordKey?: string | null;
  sourceCatalogUrl: string | null;
  sourceUrlScope: string | null;
  sourceCountryCode: string | null;
  reviewStatus: string | null;
  source: string | null;
  website: string | null;
  foundingYear: number | null;
  externalId: string | null;
  sourceUrl: string | null;
};

export type RankingRecord = {
  recordType: "ranking";
  id: string;
  name: string;
  nameEnRaw: string | null;
  source: string | null;
  board: string | null;
  year: number | null;
  rank: number | null;
  rankRaw: string | null;
  country: string | null;
  region: string | null;
  score: number | null;
  scoreRaw: string | null;
  subject: string | null;
  externalId: string | null;
  sourceUrl: string;
};

export type ProgramRecord = {
  recordType: "program";
  id: string;
  slug: string | null;
  name: string;
  institutionName: string | null;
  source: string | null;
  countryId: number | null;
  majorId: number | null;
  programProfileRaw: string | null;
  greRequirementRaw: string | null;
  languageRequirementRaw: string | null;
  applicationOpenRaw: string | null;
  applicationDeadlineRaw: string | null;
  officialProgramUrl: string | null;
  title: string | null;
  keywords: string | null;
  sourceUrl: string;
};

export type JointEducationRecord = {
  recordType: "jointEducation";
  id: string;
  name: string;
  source: string | null;
  sourceId: string | null;
  province: string | null;
  kind: string | null;
  attribute: string | null;
  address: string | null;
  legalRepresentative: string | null;
  principal: string | null;
  sourceCatalogUrl: string | null;
  partnersRaw: string | null;
  educationLevelRaw: string | null;
  durationRaw: string | null;
  enrollmentScaleRaw: string | null;
  projectIntakePerCohortRaw: string | null;
  projectEnrollmentCountRaw: string | null;
  projectEnrollmentCapacityRaw: string | null;
  enrollmentYearsRaw: string | null;
  enrollmentMethodRaw: string | null;
  majorsRaw: string | null;
  certificatesRaw: string | null;
  approvalAuthority: string | null;
  licenseNumber: string | null;
  licenseType: string | null;
  licenseValidUntilRaw: string | null;
  httpStatus?: number | null;
  approvalDocumentNumber: string | null;
  approvalDocumentValidUntilRaw: string | null;
  officialIndexName: string | null;
  officialIndexListCode: string | null;
  officialIndexStatusRaw: string | null;
  retrievedAtUtc: string | null;
  sourceFieldLabelsRaw?: Record<string, string> | null;
  sourceFieldsRaw?: Record<string, string> | null;
  sourceUrl: string;
};

export type CatalogRecord =
  | InstitutionRecord
  | RankingRecord
  | ProgramRecord
  | JointEducationRecord;

export type CatalogQuery = {
  type: CatalogType;
  q: string;
  source: string;
  region: string;
  page: number;
  record: string;
};

type TableCount = { table: string; count: number };

type CatalogPreview = {
  schemaVersion: string;
  preparedOn: string;
  filterScope: string;
  sourceRecordCounts: {
    institutions: TableCount;
    rankings: TableCount;
    programs: TableCount;
    jointEducation: TableCount;
  };
  demoSampleCounts: Record<string, number>;
  records: CatalogRecord[];
};

export const catalog = catalogJson as unknown as CatalogPreview;
export const records = catalog.records;
export const pageSize = 10;

export const categoryDefinitions: Array<{
  value: CatalogType;
  label: string;
  description: string;
}> = [
  { value: "all", label: "全部数据", description: "全部演示样本" },
  { value: "institution", label: "院校与考点", description: "学校与考试中心" },
  { value: "ranking", label: "大学排名", description: "保留原榜单口径" },
  { value: "program", label: "专业项目", description: "申请与语言要求" },
  { value: "jointEducation", label: "中外合作办学", description: "许可与办学信息" },
];

const categoryCounts: Record<Exclude<CatalogType, "all">, number> = {
  institution: catalog.sourceRecordCounts.institutions.count,
  ranking: catalog.sourceRecordCounts.rankings.count,
  program: catalog.sourceRecordCounts.programs.count,
  jointEducation: catalog.sourceRecordCounts.jointEducation.count,
};

const categorySampleCounts: Record<Exclude<CatalogType, "all">, number> = {
  institution: catalog.demoSampleCounts.institution ?? 0,
  ranking: catalog.demoSampleCounts.ranking ?? 0,
  program: catalog.demoSampleCounts.program ?? 0,
  jointEducation: catalog.demoSampleCounts.jointEducation ?? 0,
};

export function parseQueryValue(value: string | string[] | undefined): string {
  if (Array.isArray(value)) return value[0] ?? "";
  return value ?? "";
}

export function normalizeQuery(raw: Record<string, string | string[] | undefined>): CatalogQuery {
  const requestedType = parseQueryValue(raw.type);
  const allowedTypes: CatalogType[] = ["all", "institution", "ranking", "program", "jointEducation"];
  const requestedPage = Number.parseInt(parseQueryValue(raw.page), 10);

  return {
    type: allowedTypes.includes(requestedType as CatalogType) ? requestedType as CatalogType : "all",
    q: parseQueryValue(raw.q).trim(),
    source: parseQueryValue(raw.source),
    region: parseQueryValue(raw.region),
    page: Number.isFinite(requestedPage) && requestedPage > 0 ? requestedPage : 1,
    record: parseQueryValue(raw.record),
  };
}

export function categoryLabel(type: CatalogType): string {
  return categoryDefinitions.find((category) => category.value === type)?.label ?? "全部数据";
}

export function sourceRecordCount(type: CatalogType): number {
  if (type === "all") return Object.values(categoryCounts).reduce((total, count) => total + count, 0);
  return categoryCounts[type];
}

export function sampleRecordCount(type: CatalogType): number {
  if (type === "all") return records.length;
  return categorySampleCounts[type];
}

export function recordTypeLabel(record: CatalogRecord): string {
  if (record.recordType === "institution") return record.entityType ?? "院校或考点";
  if (record.recordType === "ranking") return `${record.source ?? "榜单"} · ${record.board ?? "排名"}`;
  if (record.recordType === "program") return "专业项目";
  return record.kind ?? "合作办学";
}

export function regionFilterLabel(type: CatalogType): string {
  if (type === "jointEducation") return "所在省份";
  if (type === "program") return "目的地 ID（来源值）";
  if (type === "all") return "国家 / 省份 / 来源 ID";
  return "国家或地区";
}

export function regionValue(record: CatalogRecord): string {
  if (record.recordType === "institution") return record.country ?? record.region ?? "";
  if (record.recordType === "ranking") return record.country ?? record.region ?? "";
  if (record.recordType === "program") return record.countryId === null ? "" : String(record.countryId);
  return record.province ?? "";
}

export function regionOptionLabel(record: CatalogRecord): string {
  if (record.recordType === "program") return `来源 ID ${record.countryId}`;
  return regionValue(record);
}

export function recordTypeMatches(record: CatalogRecord, type: CatalogType): boolean {
  return type === "all" || record.recordType === type;
}

function searchableValues(record: CatalogRecord): string[] {
  if (record.recordType === "institution") {
    return [record.name, record.nameEnRaw, record.entityType, record.country, record.region, record.city, record.address, record.phone, record.email, record.source]
      .filter((value): value is string => Boolean(value));
  }
  if (record.recordType === "ranking") {
    return [record.name, record.nameEnRaw, record.source, record.board, record.country, record.region, record.subject, record.rankRaw, record.scoreRaw]
      .filter((value): value is string => Boolean(value));
  }
  if (record.recordType === "program") {
    return [record.name, record.slug, record.title, record.keywords, record.institutionName, record.source, record.programProfileRaw, record.languageRequirementRaw]
      .filter((value): value is string => Boolean(value));
  }
  return [record.name, record.source, record.province, record.address, record.legalRepresentative, record.principal, record.partnersRaw, record.educationLevelRaw, record.majorsRaw,
    record.projectIntakePerCohortRaw, record.approvalDocumentNumber]
    .filter((value): value is string => Boolean(value));
}

export function filterRecords(query: CatalogQuery): CatalogRecord[] {
  const normalizedSearch = query.q.toLocaleLowerCase("zh-CN");

  return records.filter((record) => {
    if (!recordTypeMatches(record, query.type)) return false;
    if (query.source && record.source !== query.source) return false;
    if (query.region && regionValue(record) !== query.region) return false;
    if (!normalizedSearch) return true;
    return searchableValues(record).some((value) => value.toLocaleLowerCase("zh-CN").includes(normalizedSearch));
  });
}

export function filterOptions(type: CatalogType): { sources: string[]; regions: Array<{ value: string; label: string }> } {
  const eligible = records.filter((record) => recordTypeMatches(record, type));
  const sources = Array.from(new Set(eligible.map((record) => record.source).filter((source): source is string => Boolean(source))))
    .sort((a, b) => a.localeCompare(b, "zh-CN"));

  const regionRecords = new Map<string, CatalogRecord>();
  for (const record of eligible) {
    const value = regionValue(record);
    if (value && !regionRecords.has(value)) regionRecords.set(value, record);
  }

  const regions = Array.from(regionRecords.entries())
    .map(([value, record]) => ({ value, label: regionOptionLabel(record) }))
    .sort((a, b) => a.label.localeCompare(b.label, "zh-CN"));

  return { sources, regions };
}

export function formatCount(value: number): string {
  return new Intl.NumberFormat("zh-CN").format(value);
}

export function recordDisplayLocation(record: CatalogRecord): string {
  if (record.recordType === "institution") {
    return [record.country, record.region, record.city].filter(Boolean).join("，") || "地点未收录";
  }
  if (record.recordType === "ranking") return [record.country, record.region].filter(Boolean).join("，") || "地点未收录";
  if (record.recordType === "program") return record.countryId === null ? "来源未提供目的地 ID" : `来源国家/地区 ID ${record.countryId}`;
  return record.province ?? "省份未收录";
}

export function recordPrimaryDetail(record: CatalogRecord): string {
  if (record.recordType === "institution") return record.entityType ?? "院校或考点";
  if (record.recordType === "ranking") {
    const board = [record.source, record.board, record.year].filter((value) => value !== null && value !== undefined && value !== "").join(" · ");
    const position = rankingPositionLabel(record);
    return board ? `${board} · ${position}` : position;
  }
  if (record.recordType === "program") return record.institutionName ?? "开设院校未收录";
  return record.educationLevelRaw ?? record.kind ?? "办学层次未收录";
}

export function rankingPositionLabel(record: RankingRecord): string {
  if (record.rankRaw?.startsWith("=")) return record.rankRaw;
  if (record.rank === null) return record.rankRaw ?? "名次未收录";
  return `#${formatCount(record.rank)}`;
}

export function recordMainTitle(record: CatalogRecord): string {
  return record.name ?? `名称未收录 · ${record.id}`;
}

export function getTableCountEntries(): Array<{ type: Exclude<CatalogType, "all">; label: string; count: number; sample: number }> {
  return categoryDefinitions
    .filter((category): category is typeof category & { value: Exclude<CatalogType, "all"> } => category.value !== "all")
    .map((category) => ({
      type: category.value,
      label: category.label,
      count: categoryCounts[category.value],
      sample: categorySampleCounts[category.value],
    }));
}
