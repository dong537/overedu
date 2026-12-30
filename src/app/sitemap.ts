import type { MetadataRoute } from "next";
import { siteUrlFor } from "@/lib/site-url";

export default function sitemap(): MetadataRoute.Sitemap {
  if (process.env.SITE_INDEXABLE !== "true" || !siteUrlFor()) return [];

  // Match the static export written by scripts/build-pages.py. This avoids
  // listing `/sources` while the page itself canonicals to `sources.html`.
  return [siteUrlFor(), siteUrlFor("sources.html")]
    .filter((url): url is string => Boolean(url))
    .map((url) => ({ url }));
}
