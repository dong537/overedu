import type { MetadataRoute } from "next";
import { siteUrlFor } from "@/lib/site-url";

export default function robots(): MetadataRoute.Robots {
  const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(siteUrlFor());

  return {
    rules: indexable ? { userAgent: "*", allow: "/" } : { userAgent: "*", disallow: "/" },
    ...(indexable && siteUrlFor("sitemap.xml") ? { sitemap: siteUrlFor("sitemap.xml") } : {}),
  };
}
