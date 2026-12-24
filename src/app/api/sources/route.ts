import { connection } from "next/server";
import { catalogJson } from "@/lib/catalog-http";
import { catalogEvidence, collections, openEducation, policies, rankingMethods, sourceIndex } from "@/lib/reference-data";

const datasets = {
  index: sourceIndex,
  policies,
  evidence: catalogEvidence,
  methods: rankingMethods,
  "open-education": openEducation,
  collections,
};

export async function GET(request: Request) {
  await connection();
  const section = new URL(request.url).searchParams.get("section") ?? "index";
  if (!Object.hasOwn(datasets, section)) return catalogJson({ error: "未知信源分类。" }, 400);
  return catalogJson(datasets[section as keyof typeof datasets]);
}
