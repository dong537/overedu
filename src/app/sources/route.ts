import { catalog } from "@/lib/catalog";
import { catalogEvidence, collections, openEducation, policies, rankingMethods, sourceIndex } from "@/lib/reference-data";
import { renderSourcesPage } from "@/lib/render-sources.mjs";

export function GET() {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;
  const canonical = process.env.SITE_INDEXABLE === "true" && siteUrl
    ? new URL("/sources", siteUrl).href
    : null;

  const html = renderSourcesPage(
    { catalog, policies, evidence: catalogEvidence, methods: rankingMethods, sources: sourceIndex, openEducation, collections },
    { catalogHref: "/zhidu/index.html", dataBase: "/data/", assetBase: "/zhidu/", canonical },
  );
  return new Response(html, {
    headers: { "Content-Type": "text/html; charset=utf-8", "X-Content-Type-Options": "nosniff" },
  });
}
