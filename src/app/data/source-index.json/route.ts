import { catalogJson } from "@/lib/catalog-http";
import { sourceIndex } from "@/lib/reference-data";

export function GET() {
  return catalogJson(sourceIndex);
}
