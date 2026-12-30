import { readFileSync, writeFileSync } from "node:fs";
import { getSourceIndex } from "../src/lib/source-index.mjs";
import { renderSourcesPage } from "../src/lib/render-sources.mjs";

const dataDir = new URL("../public/data/", import.meta.url);
const out = new URL("../out/", import.meta.url);
const read = (file) => JSON.parse(readFileSync(new URL(file, dataDir), "utf-8"));
const catalog = read("catalog-preview.json");
const policies = read("policies.json");
const evidence = read("catalog-evidence.json");
const methods = read("ranking-methods.json");
const openEducation = read("open-education.json");
const commercialDiscovery = read("commercial-source-discovery.json");
const collections = read("collections.json");
const sources = getSourceIndex(catalog, policies, evidence, methods, openEducation, commercialDiscovery);
const canonicalBase = process.env.NEXT_PUBLIC_CANONICAL_URL || process.env.NEXT_PUBLIC_SITE_URL;
const canonical = process.env.SITE_INDEXABLE === "true" && canonicalBase
  ? `${canonicalBase.replace(/\/+$/, "")}/sources.html`
  : null;

writeFileSync(new URL("data/source-index.json", out), JSON.stringify(sources, null, 2) + "\n");
writeFileSync(new URL("sources.html", out), renderSourcesPage(
  { catalog, policies, evidence, methods, sources, openEducation, collections },
  { catalogHref: "index.html", dataBase: "data/", assetBase: "./", canonical },
));
