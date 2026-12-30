import { catalog } from "@/lib/catalog";
import { catalogEvidence, collections, openEducation, policies, rankingMethods, sourceIndex } from "@/lib/reference-data";
import { renderSourcesPage } from "@/lib/render-sources.mjs";
import { siteUrlFor } from "@/lib/site-url";

export function GET() {
  const canonical = process.env.SITE_INDEXABLE === "true"
    ? siteUrlFor("sources")
    : null;

  const html = renderSourcesPage(
    { catalog, policies, evidence: catalogEvidence, methods: rankingMethods, sources: sourceIndex, openEducation, collections },
    { catalogHref: "/zhidu/index.html", dataBase: "/data/", assetBase: "/zhidu/", canonical },
  );
  return new Response(html, {
    headers: { "Content-Type": "text/html; charset=utf-8", "X-Content-Type-Options": "nosniff" },
  });
}
