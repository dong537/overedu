import catalog from "../../public/data/catalog-preview.json";
import catalogEvidence from "../../public/data/catalog-evidence.json";
import commercialDiscovery from "../../public/data/commercial-source-discovery.json";
import collections from "../../public/data/collections.json";
import openEducation from "../../public/data/open-education.json";
import policies from "../../public/data/policies.json";
import rankingMethods from "../../public/data/ranking-methods.json";
import { getSourceIndex, rankingMethodFor } from "./source-index.mjs";

export { catalogEvidence, collections, openEducation, policies, rankingMethods };
export const sourceIndex = getSourceIndex(catalog, policies, catalogEvidence, rankingMethods, openEducation, commercialDiscovery);

export function recordReferences(record: unknown, sampleId?: string) {
  if (!record || typeof record !== "object" || !("id" in record) || !("recordType" in record) || !("name" in record)) {
    return { evidence: [], rankingMethod: null };
  }
  return {
    evidence: catalogEvidence.records.filter((item) =>
      item.recordId === (sampleId ?? record.id) && item.recordType === record.recordType && item.recordName === record.name,
    ),
    rankingMethod: rankingMethodFor(record, rankingMethods),
  };
}
