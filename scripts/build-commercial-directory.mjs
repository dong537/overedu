#!/usr/bin/env node

import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { fileURLToPath } from "node:url";
import { gzipSync, gunzipSync } from "node:zlib";

const publicData = fileURLToPath(new URL("../public/data/", import.meta.url));

const sourceNames = {
  P03: "留学315",
  P04: "中国教育在线",
  P05: "ICEF",
  P06: "AIRC",
  P07: "教育宝 · 留学背景提升",
  P08: "教育宝 · 艺术留学及机构专题",
  P09: "塔斯马尼亚州政府国际教育部门",
  P10: "澳大利亚首都领地政府教育局",
  P11: "莫纳什大学",
  P12: "坎特伯雷大学",
  P13: "奥塔哥理工学院",
  P14: "奥塔哥大学",
  P15: "普利茅斯大学",
  P16: "纽卡斯尔大学",
  P17: "圣安德鲁斯大学",
  P18: "莱斯特大学",
  P19: "RRC Polytech",
  P20: "加拿大皇家路大学",
  P21: "温哥华岛大学",
  P22: "English UK",
  P23: "教育部自费出国留学中介名单（存档）",
  P24: "英国文化教育协会",
  P25: "Go Overseas",
  P26: "中国国际教育展",
  P27: "FOBISIA 学校供应商目录（存档）",
  P28: "国际教育网",
  P29: "BOSSA / COSSA",
};

function readJson(file) {
  return JSON.parse(readFileSync(join(publicData, file), "utf8"));
}

function readPublishedRows(manifestEntry) {
  const file = manifestEntry.downloadUrl.split("/").at(-1);
  const payload = readFileSync(join(publicData, file));
  if (createHash("sha256").update(payload).digest("hex") !== manifestEntry.sha256) {
    throw new Error(`${file} does not match its published checksum`);
  }
  const records = gunzipSync(payload).toString("utf8").trimEnd().split("\n").map((line) => JSON.parse(line));
  if (records.length !== manifestEntry.recordCount) {
    throw new Error(`${file} does not match its published row count`);
  }
  return records;
}

function createDirectory() {
  const manifest = readJson("commercial-institutions-manifest.json");
  const discovery = readJson("commercial-source-discovery.json");
  const sourceRecords = readPublishedRows(manifest.files.sourceRecords);
  const names = readPublishedRows(manifest.files.nameIndex);
  const { exactNameCount, sourceRecordCount, sourceCount, nameMatchingRule } = manifest;
  const sourceUrls = Object.fromEntries(discovery.sources.map(({ sourceId, sourceUrl }) => [sourceId, sourceUrl]));
  if (names.length !== exactNameCount || sourceRecords.length !== sourceRecordCount ||
      Object.keys(sourceNames).length !== sourceCount || Object.keys(sourceUrls).length !== sourceCount ||
      Object.keys(sourceNames).some((sourceId) => !sourceUrls[sourceId])) {
    throw new Error("The commercial directory inputs do not match the manifest totals");
  }

  const rowsById = new Map(sourceRecords.map((row) => [row.recordId, row]));
  if (rowsById.size !== sourceRecordCount) {
    throw new Error("The commercial directory contains duplicate source record IDs");
  }

  const groups = new Set();
  const shards = new Map();
  const records = names.map((name) => {
    const { organizationId, organizationNameRaw, sourceRecordCount, sourceRecordIds, sourceIds, entityTypes, countries, cities } = name;
    const hashPrefix = /^commercial-name-([0-9a-f]{2})[0-9a-f]{22}$/.exec(organizationId)?.[1];
    if (!hashPrefix || groups.has(organizationId) || sourceRecordIds.length !== sourceRecordCount) {
      throw new Error(`Invalid commercial name index row ${organizationId}`);
    }
    groups.add(organizationId);

    const rows = sourceRecordIds.map((id) => {
      const row = rowsById.get(id);
      if (!row || row.organizationNameRaw !== organizationNameRaw || !sourceNames[row.sourceId]) {
        throw new Error(`Invalid source record reference ${id} in ${organizationId}`);
      }
      rowsById.delete(id);
      return row;
    });

    if (!shards.has(hashPrefix)) shards.set(hashPrefix, {});
    shards.get(hashPrefix)[organizationId] = rows;

    const record = { organizationId, organizationNameRaw, sourceRecordCount, sourceIds, entityTypes, countries, cities };
    const provinces = [...new Set(rows.map((row) => row.province).filter(Boolean))].sort();
    if (provinces.length > 0) record.provinces = provinces;

    if (rows.length > 1) {
      const facets = new Map();
      for (const row of rows) {
        const values = [row.sourceId, row.entityType, row.country ?? "", row.province ?? "", row.city ?? ""];
        facets.set(JSON.stringify(values), values);
      }
      if (facets.size > 1) record.facets = [...facets.values()];
    }
    return record;
  });

  if (rowsById.size > 0) {
    throw new Error("Some published source records have no commercial directory name group");
  }

  const index = { schemaVersion: 1, exactNameCount, sourceRecordCount, sourceCount, nameMatchingRule, sources: sourceNames, sourceUrls, records };
  const version = createHash("sha256")
    .update(JSON.stringify(index))
    .update(manifest.files.sourceRecords.sha256)
    .digest("hex").slice(0, 12);
  return { index: { ...index, version }, shards };
}

const { values } = parseArgs({ options: { "output-dir": { type: "string" } } });
const output = resolve(values["output-dir"] ?? join(publicData, "commercial-directory"));
const { index, shards } = createDirectory();
const detailDirectory = join(output, "details");
mkdirSync(detailDirectory, { recursive: true });
for (const [hashPrefix, group] of shards) {
  writeFileSync(join(detailDirectory, `${hashPrefix}.json`), JSON.stringify(group));
}
const serializedIndex = JSON.stringify(index);
writeFileSync(join(output, "index.json"), serializedIndex);
writeFileSync(join(output, "index.json.gz"), gzipSync(serializedIndex));
