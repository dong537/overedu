import { isAbsolute } from "node:path";
import { DatabaseSync, type SQLInputValue, type SQLOutputValue } from "node:sqlite";
import { catalog, type CatalogRecord, type CatalogType } from "@/lib/catalog";

type CatalogRow = Record<string, SQLOutputValue>;

export const catalogPageSize = 10;
export const catalogRecordId = /^(?:institution|ranking|program|joint-education)-(?:[0-9a-f]{12}|[0-9a-f]{24})$/;
const publicDataset = "international-education-public-catalog";
const privateDataset = "international-education-private-catalog";
const sampleDataset = "international-education-demo-preview";
const schemaVersion = 2;
const recordTypes = ["institution", "ranking", "program", "jointEducation"] as const;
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
    q: value("q", 100).normalize("NFKC").toLowerCase(),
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
  return record.province;
}

function recordFacet(record: CatalogRecord): string | null {
  if (record.recordType === "institution") return record.entityType;
  if (record.recordType === "ranking") return record.year === null ? null : String(record.year);
  if (record.recordType === "program") return record.institutionName;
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

function sampleFilters(type: CatalogType): FilterValues {
  const eligible = catalog.records.filter((record) => type === "all" || record.recordType === type);
  return {
    source: Array.from(new Set(eligible.map((record) => record.source).filter((value): value is string => Boolean(value)))).sort(),
    region: Array.from(new Set(eligible.map(recordRegion).filter((value): value is string => Boolean(value)))).sort(),
    facet: Array.from(new Set(eligible.map(recordFacet).filter((value): value is string => Boolean(value)))).sort(),
  };
}

function sampleCounts(): Record<CatalogType, number> {
  return {
    all: catalog.records.length,
    institution: catalog.records.filter((record) => record.recordType === "institution").length,
    ranking: catalog.records.filter((record) => record.recordType === "ranking").length,
    program: catalog.records.filter((record) => record.recordType === "program").length,
    jointEducation: catalog.records.filter((record) => record.recordType === "jointEducation").length,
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
    if (ftsWords.length) {
      conditions.push("sequence IN (SELECT rowid FROM record_search WHERE record_search MATCH ?)");
      values.push(ftsWords.map((word) => `"${word.replaceAll('"', '""')}"`).join(" AND "));
    }
    for (const word of words) {
      conditions.push("instr(search_text, ?) > 0");
      values.push(word);
    }
    const where = conditions.join(" AND ");
    const total = conditions.length === 1
      ? data.counts[query.type]
      : Number(db.prepare(`SELECT COUNT(*) AS total FROM records WHERE ${where}`).get(...values)?.total ?? 0);
    const pageCount = Math.ceil(total / catalogPageSize);
    const page = Math.min(query.page, pageCount || 1);
    const records = db.prepare(`SELECT summary FROM records WHERE ${where} ORDER BY sequence LIMIT ? OFFSET ?`)
      .all(...values, catalogPageSize, (page - 1) * catalogPageSize)
      .map((row) => parseJson(row, "summary"));
    return {
      datasetId: data.datasetId,
      scope: catalogScope,
      preparedOn: data.preparedOn,
      counts: data.counts,
      page,
      pageSize: catalogPageSize,
      pageCount,
      total,
      filters: filtersByType[query.type],
      records,
    };
  });
}

export function listCatalog(query: Query) {
  if (databaseConfig()) return listDatabaseCatalog(query);
  const filtered = catalog.records.filter((record) => sampleFilter(record, query));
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
      return null;
    });
  }
  const record = catalog.records.find((item) => item.id === id);
  return record ? { scope: "sample" as const, preparedOn: catalog.preparedOn, record } : null;
}
