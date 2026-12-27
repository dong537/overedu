import catalogJson from "@/data/catalog-preview.json";
import serviceProviderJson from "../../public/data/service-providers.json";

export type CatalogType = "all" | "institution" | "ranking" | "program" | "jointEducation" | "serviceProvider";
export type PageCatalogType = CatalogType;

export type InstitutionRecord = {
  recordType: "institution";
  id: string;
  name: string | null;
  nameEnRaw: string | null;
  nameEn?: string | null;
  nameZh?: string | null;
  nameEnStatus?: "source" | "reference" | null;
  nameZhStatus?: "source" | "reference" | null;
  nameEnMethod?: string | null;
  nameZhMethod?: string | null;
  nameEnSourceUrl?: string | null;
  nameZhSourceUrl?: string | null;
  aliases?: string;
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

export type ServiceProviderRecord = {
  recordType: "serviceProvider";
  id: string;
  name: string;
  sourceCategory: "studyAbroad" | "examTraining";
  sourceCategoryName: string;
  city: string;
  citySub: string;
  addressRaw: string;
  campusName: string | null;
  source: string;
  sourceRecordId: string;
  sourceUrl: string;
  sourceCatalogUrl: string;
  sourceFile: string;
  verificationStatus: "unverified";
  sourceObservedAt: null;
  addressSemanticStatus: "unverified";
};

export type CatalogRecord =
  | InstitutionRecord
  | RankingRecord
  | ProgramRecord
  | JointEducationRecord
  | ServiceProviderRecord;

export type PageCatalogRecord = CatalogRecord | ServiceProviderRecord;

export type CatalogQuery = {
  type: CatalogType;
  q: string;
  source: string;
  region: string;
  page: number;
  record: string;
};

export type PageCatalogQuery = Omit<CatalogQuery, "type"> & { type: PageCatalogType };

type ServiceProviderDataset = {
  preparedOn: string;
  sourceRecordCounts: { studyAbroad: number; examTraining: number; total: number };
  records: ServiceProviderRecord[];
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
const serviceProviderCatalog = serviceProviderJson as unknown as ServiceProviderDataset;
export const records: PageCatalogRecord[] = [...catalog.records, ...serviceProviderCatalog.records];
export const pagePreparedOn = serviceProviderCatalog.preparedOn > catalog.preparedOn
  ? serviceProviderCatalog.preparedOn
  : catalog.preparedOn;
export const pageSize = 10;

export const categoryDefinitions: Array<{
  value: PageCatalogType;
  label: string;
  description: string;
}> = [
  { value: "all", label: "全部数据", description: "跨类别浏览目录记录" },
  { value: "institution", label: "院校与考点", description: "学校与考试中心" },
  { value: "ranking", label: "大学排名", description: "保留原榜单口径" },
  { value: "program", label: "专业项目", description: "申请与语言要求" },
  { value: "jointEducation", label: "中外合作办学", description: "许可与办学信息" },
  { value: "serviceProvider", label: "服务机构", description: "留学申请与考试培训机构" },
];

const categoryCounts: Record<Exclude<PageCatalogType, "all">, number> = {
  institution: catalog.sourceRecordCounts.institutions.count,
  ranking: catalog.sourceRecordCounts.rankings.count,
  program: catalog.sourceRecordCounts.programs.count,
  jointEducation: catalog.sourceRecordCounts.jointEducation.count,
  serviceProvider: serviceProviderCatalog.sourceRecordCounts.total,
};

const categorySampleCounts: Record<Exclude<PageCatalogType, "all">, number> = {
  institution: catalog.demoSampleCounts.institution ?? 0,
  ranking: catalog.demoSampleCounts.ranking ?? 0,
  program: catalog.demoSampleCounts.program ?? 0,
  jointEducation: catalog.demoSampleCounts.jointEducation ?? 0,
  serviceProvider: serviceProviderCatalog.records.length,
};

export function parseQueryValue(value: string | string[] | undefined): string {
  if (Array.isArray(value)) return value[0] ?? "";
  return value ?? "";
}

export function normalizeQuery(raw: Record<string, string | string[] | undefined>): PageCatalogQuery {
  const requestedType = parseQueryValue(raw.type);
  const allowedTypes: PageCatalogType[] = ["all", "institution", "ranking", "program", "jointEducation", "serviceProvider"];
  const requestedPage = Number.parseInt(parseQueryValue(raw.page), 10);

  return {
    type: allowedTypes.includes(requestedType as PageCatalogType) ? requestedType as PageCatalogType : "all",
    q: parseQueryValue(raw.q).trim(),
    source: parseQueryValue(raw.source),
    region: parseQueryValue(raw.region),
    page: Number.isFinite(requestedPage) && requestedPage > 0 ? requestedPage : 1,
    record: parseQueryValue(raw.record),
  };
}

export function categoryLabel(type: PageCatalogType): string {
  return categoryDefinitions.find((category) => category.value === type)?.label ?? "全部数据";
}

export function sourceRecordCount(type: PageCatalogType): number {
  if (type === "all") return Object.values(categoryCounts).reduce((total, count) => total + count, 0);
  return categoryCounts[type];
}

export function sampleRecordCount(type: PageCatalogType): number {
  if (type === "all") return records.length;
  return categorySampleCounts[type];
}

export function recordTypeLabel(record: PageCatalogRecord): string {
  if (record.recordType === "institution") return record.entityType ?? "院校或考点";
  if (record.recordType === "ranking") return `${record.source ?? "榜单"} · ${record.board ?? "排名"}`;
  if (record.recordType === "program") return "专业项目";
  if (record.recordType === "jointEducation") return record.kind ?? "合作办学";
  return record.sourceCategoryName;
}

export function regionFilterLabel(type: PageCatalogType): string {
  if (type === "serviceProvider") return "城市";
  if (type === "jointEducation") return "所在省份";
  if (type === "program") return "目的地 ID（来源值）";
  if (type === "all") return "国家 / 省份 / 来源 ID";
  return "国家或地区";
}

export function regionValue(record: PageCatalogRecord): string {
  if (record.recordType === "institution") return record.country ?? record.region ?? "";
  if (record.recordType === "ranking") return record.country ?? record.region ?? "";
  if (record.recordType === "program") return record.countryId === null ? "" : String(record.countryId);
  if (record.recordType === "jointEducation") return record.province ?? "";
  return record.city;
}

export function regionOptionLabel(record: PageCatalogRecord): string {
  if (record.recordType === "program") return `来源 ID ${record.countryId}`;
  return regionValue(record);
}

export function recordTypeMatches(record: PageCatalogRecord, type: PageCatalogType): boolean {
  return type === "all" || record.recordType === type;
}

function searchableValues(record: PageCatalogRecord): string[] {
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
  if (record.recordType === "jointEducation") {
    return [record.name, record.source, record.province, record.address, record.legalRepresentative, record.principal, record.partnersRaw, record.educationLevelRaw, record.majorsRaw,
      record.projectIntakePerCohortRaw, record.approvalDocumentNumber]
      .filter((value): value is string => Boolean(value));
  }
  return [record.name, record.sourceCategoryName, record.city, record.citySub, record.addressRaw, record.campusName, record.source, record.sourceCategory, record.sourceRecordId]
    .filter((value): value is string => Boolean(value));
}

export function filterRecords(query: PageCatalogQuery): PageCatalogRecord[] {
  const normalizedSearch = query.q.toLocaleLowerCase("zh-CN");

  return records.filter((record) => {
    if (!recordTypeMatches(record, query.type)) return false;
    if (query.source && record.source !== query.source) return false;
    if (query.region && regionValue(record) !== query.region) return false;
    if (!normalizedSearch) return true;
    return searchableValues(record).some((value) => value.toLocaleLowerCase("zh-CN").includes(normalizedSearch));
  });
}

export function filterOptions(type: PageCatalogType): { sources: string[]; regions: Array<{ value: string; label: string }> } {
  const eligible = records.filter((record) => recordTypeMatches(record, type));
  const sources = Array.from(new Set(eligible.map((record) => record.source).filter((source): source is string => Boolean(source))))
    .sort((a, b) => a.localeCompare(b, "zh-CN"));

  const regionRecords = new Map<string, PageCatalogRecord>();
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

export function recordDisplayLocation(record: PageCatalogRecord): string {
  if (record.recordType === "institution") {
    return [record.country, record.region, record.city].filter(Boolean).join("，") || "地点未收录";
  }
  if (record.recordType === "ranking") return [record.country, record.region].filter(Boolean).join("，") || "地点未收录";
  if (record.recordType === "program") return record.countryId === null ? "来源未提供目的地 ID" : `来源国家/地区 ID ${record.countryId}`;
  if (record.recordType === "jointEducation") return record.province ?? "省份未收录";
  return record.city || "城市未收录";
}

export function recordPrimaryDetail(record: PageCatalogRecord): string {
  if (record.recordType === "institution") return record.entityType ?? "院校或考点";
  if (record.recordType === "ranking") {
    const board = [record.source, record.board, record.year].filter((value) => value !== null && value !== undefined && value !== "").join(" · ");
    const position = rankingPositionLabel(record);
    return board ? `${board} · ${position}` : position;
  }
  if (record.recordType === "program") return record.institutionName ?? "开设院校未收录";
  if (record.recordType === "jointEducation") return record.educationLevelRaw ?? record.kind ?? "办学层次未收录";
  return record.sourceCategoryName;
}

export function rankingPositionLabel(record: RankingRecord): string {
  if (record.rankRaw?.startsWith("=")) return record.rankRaw;
  if (record.rank === null) return record.rankRaw ?? "名次未收录";
  return `#${formatCount(record.rank)}`;
}

export function recordMainTitle(record: PageCatalogRecord): string {
  return record.name ?? `名称未收录 · ${record.id}`;
}

export function getTableCountEntries(): Array<{ type: Exclude<PageCatalogType, "all">; label: string; count: number; sample: number }> {
  return categoryDefinitions
    .filter((category): category is typeof category & { value: Exclude<PageCatalogType, "all"> } => category.value !== "all")
    .map((category) => ({
      type: category.value,
      label: category.label,
      count: categoryCounts[category.value],
      sample: categorySampleCounts[category.value],
    }));
}
