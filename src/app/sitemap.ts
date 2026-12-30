import type { MetadataRoute } from "next";
import { siteUrlFor } from "@/lib/site-url";

export default function sitemap(): MetadataRoute.Sitemap {
  if (process.env.SITE_INDEXABLE !== "true" || !siteUrlFor()) return [];

  return [siteUrlFor(), siteUrlFor("sources")]
    .filter((url): url is string => Boolean(url))
    .map((url) => ({ url }));
}
