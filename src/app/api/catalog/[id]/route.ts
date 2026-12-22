import { connection } from "next/server";
import { catalogError, catalogJson } from "@/lib/catalog-http";
import { catalogRecordId, readCatalogRecord } from "@/lib/catalog-store";
import { recordReferences } from "@/lib/reference-data";

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  await connection();
  const { id } = await params;
  try {
    const detail = catalogRecordId.test(id) ? readCatalogRecord(id) : null;
    if (!detail) return catalogJson({ error: "未找到这条目录记录。" }, 404);
    const { scope, preparedOn, record } = detail;
    return catalogJson({ scope, preparedOn, record, ...recordReferences(record, "sampleId" in detail ? detail.sampleId : undefined) });
  } catch (error) {
    return catalogError(error);
  }
}
