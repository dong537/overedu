import { catalog } from "@/lib/catalog";

// Read only the curated directory. The full source CSVs are never served.
export function GET() {
  return Response.json(catalog, {
    headers: {
      "Cache-Control": "public, max-age=300, stale-while-revalidate=3600",
      "X-Robots-Tag": "noindex, nofollow",
    },
  });
}
