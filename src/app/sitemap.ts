import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(process.env.NEXT_PUBLIC_SITE_URL);
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL;
  if (!indexable || !siteUrl) return [];

  return ["/", "/sources"].map((path) => ({ url: new URL(path, siteUrl).toString() }));
}
