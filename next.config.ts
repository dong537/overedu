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
    if (indexable) return [];
    return [
      {
        source: "/zhidu/:path*",
        headers: [{ key: "X-Robots-Tag", value: "noindex, follow" }],
      },
      {
        source: "/data/:path*",
        headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
      },
    ];
  },
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
