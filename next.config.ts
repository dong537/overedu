import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async headers() {
    const indexable = process.env.SITE_INDEXABLE === "true" && Boolean(process.env.NEXT_PUBLIC_SITE_URL);
    if (indexable) return [];
    return [
      {
        source: "/data/:path*",
        headers: [{ key: "X-Robots-Tag", value: "noindex, nofollow" }],
      },
    ];
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
