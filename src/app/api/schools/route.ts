import { catalog } from "@/lib/catalog";

// Read only the curated directory. The full source CSVs are never served.
export function GET() {
  return Response.json(catalog, {
    headers: {
      "Cache-Control": "no-cache",
      "X-Robots-Tag": "noindex, nofollow",
    },
  });
}
