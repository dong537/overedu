import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(process.env.NEXT_PUBLIC_SITE_URL);
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;

  return {
    rules: { userAgent: "*", allow: "/" },
    ...(indexable && siteUrl ? { sitemap: new URL("/sitemap.xml", siteUrl).toString() } : {}),
  };
}
