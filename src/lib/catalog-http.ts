import { CatalogRequestError } from "@/lib/catalog-store";

export function catalogJson(body: unknown, status = 200): Response {
  const scope = typeof body === "object" && body !== null && "scope" in body ? body.scope : null;
  return Response.json(body, {
    status,
    headers: {
      "Cache-Control": status >= 400 || scope === "private-full" ? "private, no-store" : "public, max-age=60, stale-while-revalidate=300",
      "X-Robots-Tag": "noindex, nofollow",
      "X-Content-Type-Options": "nosniff",
      "Access-Control-Allow-Origin": "https://dong537.github.io",
    },
  });
}

export function catalogError(error: unknown): Response {
  if (error instanceof CatalogRequestError) return catalogJson({ error: error.message }, 400);
  console.error("Public catalog request failed", error instanceof Error ? error.name : "Unknown error");
  return catalogJson({ error: "目录暂时不可用，请稍后重试。" }, 503);
}
