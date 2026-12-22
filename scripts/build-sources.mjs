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
const sources = getSourceIndex(catalog, policies, evidence, methods);
const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;
const canonical = process.env.SITE_INDEXABLE === "true" && siteUrl
  ? `${siteUrl.replace(/\/+$/, "")}/sources.html`
  : null;

writeFileSync(new URL("data/source-index.json", out), JSON.stringify(sources, null, 2) + "\n");
writeFileSync(new URL("sources.html", out), renderSourcesPage(
  { catalog, policies, evidence, methods, sources },
  { catalogHref: "index.html", dataBase: "data/", assetBase: "./", canonical },
));
