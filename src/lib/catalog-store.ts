import { isAbsolute } from "node:path";
import { DatabaseSync, type SQLInputValue, type SQLOutputValue } from "node:sqlite";
import { catalog, records as catalogRecords, type CatalogRecord, type CatalogType, type InstitutionRecord } from "@/lib/catalog";
import verifiedInstitutions from "../../public/data/verified-institutions.json";

type CatalogRow = Record<string, SQLOutputValue>;

export const catalogPageSize = 10;
export const catalogRecordId = /^(?:(?:institution|ranking|program|joint-education)-(?:[0-9a-f]{12}|[0-9a-f]{24})|service-provider-(?:studyAbroad|examTraining)-[a-f0-9]{24})$/;
const publicDataset = "international-education-public-catalog";
const privateDataset = "international-education-private-catalog";
const sampleDataset = "international-education-demo-preview";
const schemaVersion = 2;
const recordTypes = ["institution", "ranking", "program", "jointEducation", "serviceProvider"] as const;
const types = new Set<CatalogType>(["all", ...recordTypes]);
const dimensions = ["source", "region", "facet"] as const;

type Query = {
  type: CatalogType;
  q: string;
  source: string;
  region: string;
  facet: string;
  page: number;
  ids: string[] | null;
};

type FilterValues = Record<(typeof dimensions)[number], string[]>;
type Snapshot = {
  datasetId: string;
  schemaVersion: number;
  preparedOn: string;
  counts: Record<CatalogType, number>;
  sourceCounts: Record<Exclude<CatalogType, "all">, Record<string, number>>;
  filtersByType: Record<CatalogType, FilterValues>;
};
type CatalogScope = "sample" | "private-full" | "published";
type DatabaseConfig = { path: string; scope: Exclude<CatalogScope, "sample"> };
type VerifiedInstitution = InstitutionRecord & {
  nameZh: string;
  nameEn: string;
  nameZhStatus: "source" | "reference";
  nameEnStatus: "source" | "reference";
  nameZhMethod: string;
  nameEnMethod: string;
};
type VerifiedInstitutionSource = {
  id: string;
  recordType: "institution";
  name: string;
  nameZh: string;
  nameZhStatus: "source" | "reference";
  nameZhMethod: string;
  nameEn: string;
  nameEnStatus: "source" | "reference";
  nameEnMethod: string;
  country: string;
  region?: string;
  city?: string;
  entityType: string;
  source: string;
  sourceUrl: string;
  website: string;
  nameEnSourceUrl?: string;
  aliases: string[];
};

const verifiedInstitutionRecords = (verifiedInstitutions.records as VerifiedInstitutionSource[]).map((entry) => ({
  ...entry,
  recordType: "institution" as const,
  nameEnRaw: entry.name,
  aliases: entry.aliases.join("; "),
  region: entry.region || entry.country,
  city: entry.city ?? null,
  address: null,
  phone: null,
  email: null,
  sourceCatalogUrl: null,
  sourceUrlScope: null,
  sourceCountryCode: null,
  reviewStatus: "official-institution-website-verified",
  foundingYear: null,
  externalId: null,
} satisfies VerifiedInstitution));

export class CatalogRequestError extends Error {}

export function parseCatalogParams(params: URLSearchParams): Query {
  const type = (params.get("type") || "all") as CatalogType;
  if (!types.has(type)) throw new CatalogRequestError("数据分类无效。");
  const value = (key: string, limit: number) => {
    const raw = params.get(key) ?? "";
    if (raw.length > limit || raw.includes("\0")) throw new CatalogRequestError("筛选参数过长或无效。");
    return raw.trim();
  };
  const page = params.get("page") ?? "1";
  if (!/^[1-9][0-9]{0,7}$/.test(page)) throw new CatalogRequestError("页码无效。");
  const ids = params.has("ids") ? (params.get("ids") || "").split(",").filter(Boolean) : null;
  if (ids && (ids.length > 100 || ids.some((id) => !catalogRecordId.test(id)))) {
    throw new CatalogRequestError("记录编号无效或超过 100 条。");
  }
  return {
    type,
    q: value("q", 100).normalize("NFKC").toLowerCase().replace(/\s+/gu, " "),
    source: value("source", 300),
    region: value("region", 300),
    facet: value("facet", 300),
    page: Number(page),
    ids,
  };
}

function databaseConfig(): DatabaseConfig | null {
  const publicPath = process.env.OVEREDU_PUBLIC_CATALOG_DB;
  if (publicPath) {
    if (!isAbsolute(publicPath)) throw new Error("OVEREDU_PUBLIC_CATALOG_DB must be an absolute path");
    return { path: publicPath, scope: "published" };
  }
  const localPath = process.env.OVEREDU_LOCAL_FULL_CATALOG_DB;
  if (!localPath) return null;
  if (process.env.NODE_ENV === "production") {
    throw new Error("OVEREDU_LOCAL_FULL_CATALOG_DB is only available outside production");
  }
  if (!isAbsolute(localPath)) throw new Error("OVEREDU_LOCAL_FULL_CATALOG_DB must be an absolute path");
  return { path: localPath, scope: "private-full" };
}

function withDatabase<T>(operation: (db: DatabaseSync, scope: Exclude<CatalogScope, "sample">) => T): T {
  const config = databaseConfig();
  if (!config) throw new Error("A catalog database is not configured");
  const db = new DatabaseSync(config.path, { readOnly: true });
  try {
    return operation(db, config.scope);
  } finally {
    db.close();
  }
}

function parseJson(row: CatalogRow, field: string): unknown {
  const value = row[field];
  if (typeof value !== "string") throw new Error("Catalog contains an invalid JSON column");
  return JSON.parse(value);
}

function metadata(db: DatabaseSync, scope: Exclude<CatalogScope, "sample">): Snapshot {
  const data = Object.fromEntries(db.prepare("SELECT name, value FROM metadata").all().map((row) => [row.name, parseJson(row, "value")])) as Snapshot;
  const expectedDataset = scope === "published" ? publicDataset : privateDataset;
  if (data.datasetId !== expectedDataset || data.schemaVersion !== schemaVersion) {
    throw new Error("Unrecognized catalog snapshot version");
  }
  return data;
}

function recordRegion(record: CatalogRecord): string | null {
  if (record.recordType === "institution" || record.recordType === "ranking") return record.country ?? record.region;
  if (record.recordType === "program") return record.countryId === null ? null : String(record.countryId);
  if (record.recordType === "serviceProvider") return record.city;
  return record.province;
}

function recordFacet(record: CatalogRecord): string | null {
  if (record.recordType === "institution") return record.entityType;
  if (record.recordType === "ranking") return record.year === null ? null : String(record.year);
  if (record.recordType === "program") return record.institutionName;
  if (record.recordType === "serviceProvider") return record.sourceCategoryName;
  return record.kind;
}

function sampleFilter(record: CatalogRecord, query: Query): boolean {
  if (query.type !== "all" && record.recordType !== query.type) return false;
  if (query.source && record.source !== query.source) return false;
  if (query.region && recordRegion(record) !== query.region) return false;
  if (query.facet && recordFacet(record) !== query.facet) return false;
  if (query.ids && !query.ids.includes(record.id)) return false;
  if (!query.q) return true;
  return Object.values(record).some((value) =>
    (typeof value === "string" || typeof value === "number") && String(value).normalize("NFKC").toLowerCase().includes(query.q),
  );
}

function sampleNameMatch(record: CatalogRecord, q: string): boolean {
  if (record.recordType !== "institution") return false;
  return [record.name, record.nameEnRaw].some((name) => name?.normalize("NFKC").toLowerCase() === q);
}

function matchesVerifiedInstitution(record: VerifiedInstitution, query: Query): boolean {
  if (query.type !== "all" && query.type !== "institution") return false;
  if (query.source && record.source !== query.source) return false;
  if (query.region && recordRegion(record) !== query.region) return false;
  if (query.facet && recordFacet(record) !== query.facet) return false;
  if (query.ids && !query.ids.includes(record.id)) return false;
  if (!query.q) return true;

  const searchableText = Object.values(record)
    .filter((value): value is string | number => typeof value === "string" || typeof value === "number")
    .join(" ")
    .normalize("NFKC")
    .toLowerCase();
  const words = query.q.split(/\s+/u).filter(Boolean);
  return words.every((word) => {
    if (/^[a-z0-9]{1,3}$/u.test(word)) {
      return new RegExp(`(?:^|[^a-z0-9])${word}(?:$|[^a-z0-9])`, "u").test(searchableText);
    }
    return searchableText.includes(word);
  });
}

function matchesVerifiedInstitutionNameExactly(record: VerifiedInstitution, query: string): boolean {
  if (!query) return false;
  const normalizeName = (value: string) => value.normalize("NFKC").toLowerCase().replace(/\s+/gu, " ").trim();
  const exactNames = [record.name, record.nameZh, record.nameEn, record.nameEnRaw, ...(record.aliases ?? "").split(";")];
  return exactNames.some((name) => typeof name === "string" && normalizeName(name) === query);
}

function shortTokenGlob(word: string): string[] {
  return [
    word,
    `${word}[^a-z0-9]*`,
    `*[^a-z0-9]${word}`,
    `*[^a-z0-9]${word}[^a-z0-9]*`,
  ];
}

function fullTextCandidate(words: string[]) {
  const boundaryConditions: string[] = [];
  const values = [words.map((word) => `"${word.replaceAll('"', '""')}"`).join(" AND ")];
  for (const word of words.filter((value) => /^[a-z0-9]{3}$/u.test(value))) {
    const patterns = shortTokenGlob(word);
    boundaryConditions.push(`(${patterns.map(() => "search_text GLOB ?").join(" OR ")})`);
    values.push(...patterns);
  }
  const boundaries = boundaryConditions.length ? ` AND ${boundaryConditions.join(" AND ")}` : "";
  return {
    predicate: `sequence IN (SELECT rowid FROM record_search WHERE record_search MATCH ?${boundaries})`,
    values,
  };
}

function sampleFilters(type: CatalogType): FilterValues {
  const eligible = catalogRecords.filter((record) => type === "all" || record.recordType === type);
  return {
    source: Array.from(new Set(eligible.map((record) => record.source).filter((value): value is string => Boolean(value)))).sort(),
    region: Array.from(new Set(eligible.map(recordRegion).filter((value): value is string => Boolean(value)))).sort(),
    facet: Array.from(new Set(eligible.map(recordFacet).filter((value): value is string => Boolean(value)))).sort(),
  };
}

const serviceProviderRecords = catalogRecords.filter((record) => record.recordType === "serviceProvider");
const serviceProviderFilters = sampleFilters("serviceProvider");

function sampleCounts(): Record<CatalogType, number> {
  const count = (type: Exclude<CatalogType, "all">) =>
    catalogRecords.filter((record) => record.recordType === type).length;
  return {
    all: catalogRecords.length,
    institution: count("institution"),
    ranking: count("ranking"),
    program: count("program"),
    jointEducation: count("jointEducation"),
    serviceProvider: count("serviceProvider"),
  };
}

function paginate<T>(items: T[], requestedPage: number, counts: Record<CatalogType, number>, filters: FilterValues, preparedOn: string, scope: CatalogScope) {
  const total = items.length;
  const pageCount = Math.ceil(total / catalogPageSize);
  const page = Math.min(requestedPage, pageCount || 1);
  return {
    datasetId: scope === "sample" ? sampleDataset : scope === "published" ? publicDataset : privateDataset,
    scope,
    preparedOn,
    counts,
    page,
    pageSize: catalogPageSize,
    pageCount,
    total,
    filters,
    records: items.slice((page - 1) * catalogPageSize, page * catalogPageSize),
  };
}

function listDatabaseCatalog(query: Query) {
  return withDatabase((db, catalogScope) => {
    const { filtersByType, ...data } = metadata(db, catalogScope);
    const publishedVerifiedIds = catalogScope === "published"
      ? db.prepare(`SELECT id FROM records WHERE id IN (${verifiedInstitutionRecords.map(() => "?").join(", ")})`)
        .all(...verifiedInstitutionRecords.map((record) => record.id))
        .map((row) => row.id)
      : [];
    const publishedVerifiedIdSet = new Set(publishedVerifiedIds);
    const availableVerifiedRecords = catalogScope === "published"
      ? verifiedInstitutionRecords.filter((record) => !publishedVerifiedIdSet.has(record.id))
      : [];
    const matchingVerifiedRecords = availableVerifiedRecords.filter((record) => matchesVerifiedInstitution(record, query));
    const matchingServiceProviderRecords = query.type === "all" || query.type === "serviceProvider"
      ? serviceProviderRecords.filter((record) => sampleFilter(record, query))
      : [];
    const additionalRecords = [...matchingVerifiedRecords, ...matchingServiceProviderRecords];
    const counts = { ...data.counts };
    counts.all += availableVerifiedRecords.length + serviceProviderRecords.length;
    counts.institution += availableVerifiedRecords.length;
    counts.serviceProvider = serviceProviderRecords.length;
    const typeScope = query.type === "all" ? [] : [query.type];
    const conditions = [typeScope.length ? "type = ?" : "1 = 1"];
    const values: SQLInputValue[] = [...typeScope];
    for (const dimension of dimensions) {
      if (!query[dimension]) continue;
      conditions.push(`${dimension} = ?`);
      values.push(query[dimension]);
    }
    if (query.ids) {
      conditions.push(query.ids.length ? `id IN (${query.ids.map(() => "?").join(", ")})` : "0 = 1");
      values.push(...query.ids);
    }
    const words = query.q.split(/\s+/u).filter(Boolean);
    const ftsWords = words.filter((word) => [...word].length >= 3);
    const exactCandidatePredicates: string[] = [];
    const exactCandidateValues: string[] = [];
    if (ftsWords.length) {
      const candidate = fullTextCandidate(ftsWords);
      exactCandidatePredicates.push(candidate.predicate);
      exactCandidateValues.push(...candidate.values);
    }
    for (const word of words.filter((value) => /^[a-z0-9]{1,2}$/u.test(value))) {
      const patterns = shortTokenGlob(word);
      exactCandidatePredicates.push(`(${patterns.map(() => "search_text GLOB ?").join(" OR ")})`);
      exactCandidateValues.push(...patterns);
    }
    const exactSchoolPredicate = `lower(json_extract(summary, '$.name')) = ?
      OR lower(json_extract(summary, '$.nameZh')) = ?
      OR lower(json_extract(summary, '$.nameEn')) = ?
      OR lower(json_extract(summary, '$.nameEnRaw')) = ?
      OR instr(';' || replace(lower(coalesce(json_extract(summary, '$.aliases'), '')), ' ', ''),
        ';' || replace(?, ' ', '') || ';') > 0`;
    const exactSchoolValues = Array(5).fill(query.q) as string[];
    const hasExactVerifiedSchool = matchingVerifiedRecords.some((record) => matchesVerifiedInstitutionNameExactly(record, query.q));
    const hasExactDatabaseSchool = Boolean(query.q) && db.prepare(
      `SELECT 1 FROM records WHERE type = 'institution' AND (${exactSchoolPredicate})${exactCandidatePredicates.length ? ` AND (${exactCandidatePredicates.join(" AND ")})` : ""} LIMIT 1`,
    ).get(...exactSchoolValues, ...exactCandidateValues);
    const hasExactSchool = hasExactVerifiedSchool || hasExactDatabaseSchool;
    if (hasExactSchool) {
      conditions.push(`type = 'institution' AND (${exactSchoolPredicate})`);
      values.push(...exactSchoolValues);
    }
    if (ftsWords.length) {
      const candidate = fullTextCandidate(ftsWords);
      conditions.push(candidate.predicate);
      values.push(...candidate.values);
    }
    for (const word of words) {
      if (/^[a-z0-9]{1,2}$/u.test(word)) {
        const patterns = shortTokenGlob(word);
        conditions.push(`(${patterns.map(() => "search_text GLOB ?").join(" OR ")})`);
        values.push(...patterns);
      } else if (/^[a-z0-9]{3}$/u.test(word)) {
        continue;
      } else {
        conditions.push("instr(search_text, ?) > 0");
        values.push(word);
      }
    }
    const where = conditions.join(" AND ");
    const databaseTotal = query.type === "serviceProvider"
      ? 0
      : conditions.length === 1
      ? data.counts[query.type]
      : Number(db.prepare(`SELECT COUNT(*) AS total FROM records WHERE ${where}`).get(...values)?.total ?? 0);
    const total = databaseTotal + additionalRecords.length;
    const pageCount = Math.ceil(total / catalogPageSize);
    const page = Math.min(query.page, pageCount || 1);
    const offset = (page - 1) * catalogPageSize;
    const databasePageSize = Math.min(catalogPageSize, Math.max(0, databaseTotal - offset));
    const databaseRecords = databasePageSize
      ? db.prepare(`SELECT summary FROM records WHERE ${where} ORDER BY sequence LIMIT ? OFFSET ?`)
        .all(...values, databasePageSize, offset)
        .map((row) => parseJson(row, "summary"))
      : [];
    const additionalOffset = Math.max(0, offset - databaseTotal);
    const records = [...databaseRecords, ...additionalRecords.slice(additionalOffset, additionalOffset + catalogPageSize - databaseRecords.length)];
    const filterData = filtersByType[query.type] ?? { source: [], region: [], facet: [] };
    const filters = { ...filterData };
    if (query.type === "all" || query.type === "serviceProvider") {
      for (const dimension of dimensions) {
        filters[dimension] = Array.from(new Set([...filters[dimension], ...serviceProviderFilters[dimension]])).sort();
      }
    }
    if (query.type === "all" || query.type === "institution") {
      for (const record of availableVerifiedRecords) {
        filters.source = Array.from(new Set([...filters.source, record.source ?? ""])).filter(Boolean).sort();
        filters.region = Array.from(new Set([...filters.region, record.country ?? ""])).filter(Boolean).sort();
        filters.facet = Array.from(new Set([...filters.facet, record.entityType ?? ""])).filter(Boolean).sort();
      }
    }
    return {
      datasetId: data.datasetId,
      scope: catalogScope,
      preparedOn: data.preparedOn,
      counts,
      page,
      pageSize: catalogPageSize,
      pageCount,
      total,
      filters,
      records,
    };
  });
}

export function listCatalog(query: Query) {
  if (databaseConfig()) return listDatabaseCatalog(query);
  const filtered = catalogRecords.filter((record) => sampleFilter(record, query));
  if (query.q) filtered.sort((a, b) => Number(sampleNameMatch(b, query.q)) - Number(sampleNameMatch(a, query.q)));
  return paginate(filtered, query.page, sampleCounts(), sampleFilters(query.type), catalog.preparedOn, "sample");
}

export function readCatalogRecord(id: string) {
  if (databaseConfig()) {
    return withDatabase((db, catalogScope) => {
      const data = metadata(db, catalogScope);
      const exact = db.prepare(`
        SELECT d.detail,
          CASE WHEN (SELECT count(*) FROM records WHERE legacy_id = r.legacy_id) = 1 THEN r.legacy_id END AS sample_id
        FROM records r JOIN record_details d ON d.id = r.id WHERE r.id = ?
      `).get(id);
      if (exact) {
        return {
          scope: catalogScope,
          preparedOn: data.preparedOn,
          record: parseJson(exact, "detail"),
          sampleId: typeof exact.sample_id === "string" ? exact.sample_id : undefined,
        };
      }
      const aliases = db.prepare("SELECT d.detail FROM records r JOIN record_details d ON d.id = r.id WHERE r.legacy_id = ? LIMIT 2").all(id);
      if (aliases.length === 1) return { scope: catalogScope, preparedOn: data.preparedOn, record: parseJson(aliases[0], "detail"), sampleId: id };
      const publicRecord = catalogRecords.find((record) => record.id === id);
      if (publicRecord) return { scope: catalogScope, preparedOn: data.preparedOn, record: publicRecord };
      if (catalogScope === "published") {
        const verified = verifiedInstitutionRecords.find((record) => record.id === id);
        if (verified) return { scope: catalogScope, preparedOn: data.preparedOn, record: verified };
      }
      return null;
    });
  }
  const record = catalogRecords.find((item) => item.id === id);
  return record ? { scope: "sample" as const, preparedOn: catalog.preparedOn, record } : null;
}
