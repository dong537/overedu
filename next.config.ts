import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false,
  async redirects() {
    return [
      {
        source: "/",
        missing: ["type", "q", "source", "region", "page", "record", "catalog"].map(
          (key) => ({ type: "query" as const, key }),
        ),
        destination: "/zhidu/index.html",
        permanent: false,
      },
      { source: "/zhidu", destination: "/zhidu/index.html", permanent: false },
    ];
  },
  async headers() {
    const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(
      process.env.NEXT_PUBLIC_CANONICAL_URL || process.env.NEXT_PUBLIC_SITE_URL,
    );
    const cacheableAssets = [
      "world.webp",
      "icon.svg",
      "style.css",
      "sources.css",
      "app.js",
      "data.js",
      "editorial.js",
      "details.js",
      "portal.js",
      "schools.js",
      "icons.js",
    ];
    const headers = [
      ...cacheableAssets.map((asset) => ({
        source: `/zhidu/${asset}`,
        headers: [{ key: "Cache-Control", value: "public, max-age=86400, stale-while-revalidate=604800" }],
      })),
      {
        source: "/zhidu/images/:path*",
        headers: [{ key: "Cache-Control", value: "public, max-age=86400, stale-while-revalidate=604800" }],
      },
      {
        source: "/data/:path*",
        headers: [{ key: "Cache-Control", value: "public, max-age=300, stale-while-revalidate=3600" }],
      },
    ];
    if (!indexable) {
      headers.push(
        {
          source: "/zhidu/:path*",
          headers: [{ key: "X-Robots-Tag", value: "noindex, follow" }],
        },
        {
          source: "/data/:path*",
          headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
        },
      );
    }
    return headers;
  },
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
