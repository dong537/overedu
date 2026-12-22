import { connection } from "next/server";
import { catalogError, catalogJson } from "@/lib/catalog-http";
import { listCatalog, parseCatalogParams } from "@/lib/catalog-store";

export async function GET(request: Request) {
  await connection();
  try {
    return catalogJson(listCatalog(parseCatalogParams(new URL(request.url).searchParams)));
  } catch (error) {
    return catalogError(error);
  }
}
