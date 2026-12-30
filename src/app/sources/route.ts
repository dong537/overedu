import { catalog } from "@/lib/catalog";
import { catalogEvidence, collections, openEducation, policies, rankingMethods, sourceIndex } from "@/lib/reference-data";
import { renderSourcesPage } from "@/lib/render-sources.mjs";
import { siteUrlFor } from "@/lib/site-url";

export function GET() {
  const canonical = process.env.SITE_INDEXABLE === "true"
    // The production export is a static `sources.html` document. Keep the
    // server route's canonical and internal links on that same URL so crawlers
    // do not see two competing versions of the sources page.
    ? siteUrlFor("sources.html")
    : null;

  const html = renderSourcesPage(
    { catalog, policies, evidence: catalogEvidence, methods: rankingMethods, sources: sourceIndex, openEducation, collections },
    { catalogHref: "/", dataBase: "/data/", assetBase: "/zhidu/", canonical },
  );
  return new Response(html, {
    headers: { "Content-Type": "text/html; charset=utf-8", "X-Content-Type-Options": "nosniff" },
  });
}
