#!/usr/bin/env python3
"""Build the public, source-traceable projection of the commercial directory batch."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RECORDS = ROOT / "data" / "acquisition" / "commercial" / "commercial-p03-p29.jsonl"
DEFAULT_STATUS = ROOT / "data" / "acquisition" / "commercial" / "commercial-p03-p29-status.json"
DEFAULT_OUTPUT_DIR = ROOT / "public" / "data"

STRING_FIELDS = (
    "sourceRecordId",
    "sourceLegalName",
    "country",
    "countryEn",
    "province",
    "city",
    "regionCode",
    "relationTarget",
    "recordStatus",
    "observedAt",
    "checkedAt",
    "sourceCheckedAt",
    "sourceObservedAt",
    "sourcePublishedAt",
    "sourcePublicationDate",
    "rosterAsOf",
    "archiveCapturedAt",
    "archiveSnapshotDate",
    "archiveSnapshotTimestampUtc",
    "directorySection",
    "sourceCategoryRaw",
    "sourceRegionLabel",
    "sourceRowType",
    "currentMembershipStatus",
    "operatorRelation",
    "qualificationStatusRaw",
    "qualificationCertificateNumberRaw",
    "qualificationCertificateExpiryRaw",
    "firstCertificateIssueDateRaw",
    "certificateStatusCategoryRaw",
    "sourcePageDisplayedDate",
    "schoolNameRaw",
    "schoolTypeRaw",
)
URL_FIELDS = (
    "website",
    "sourceUrl",
    "sourceOfficialListUrl",
    "sourceOfficialDetailUrl",
    "sourceDetailUrl",
    "originalOfficialUrl",
    "ieoSchoolUrl",
    "crossCheckArchiveUrl",
)
INTEGER_FIELDS = (
    "sourceYear",
    "sourceListPosition",
    "sourcePosition",
    "sourcePositionOnPage",
    "sourcePageNumber",
)
EXCLUDED_FIELDS = (
    "legalRepresentativeRaw",
    "addressRaw",
    "schoolAddressRaw",
    "sourceListedLocationRaw",
    "headquartersOrServiceArea",
    "sourceFieldsRaw",
    "sourceRecordRaw",
    "evidenceSummary",
    "evidenceExcerpt",
    "evidenceExcerptRaw",
    "detailEvidence",
    "alternativeSourceEvidence",
    "feeEvidence",
    "sourceStatusNoteRaw",
)
RECORD_SCHEMA_NAME = "commercial-institutions-source-record.schema.json"
NAME_SCHEMA_NAME = "commercial-institutions-name-index.schema.json"
MANIFEST_SCHEMA_NAME = "commercial-institutions-manifest.schema.json"
RECORDS_FILE = "commercial-institutions-source-records.jsonl.gz"
NAME_INDEX_FILE = "commercial-institutions-name-index.jsonl.gz"
MANIFEST_FILE = "commercial-institutions-manifest.json"


def public_url(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username:
        return None
    return value


def project_record(record: dict) -> dict:
    name = record.get("organizationNameRaw")
    source_url = public_url(record.get("sourceUrl"))
    record_id = record.get("recordId")
    source_id = record.get("sourceId")
    entity_type = record.get("entityType")
    status = record.get("recordStatus")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Source row is missing organizationNameRaw")
    if not all(isinstance(value, str) and value for value in (record_id, source_id, entity_type, status)):
        raise ValueError(f"Source row for {name!r} is missing a required identifier or status")
    if not source_url:
        raise ValueError(f"Source row for {name!r} is missing a public HTTP source URL")

    result = {
        "recordId": record_id,
        "sourceId": source_id,
        "entityType": entity_type,
        "organizationNameRaw": name.strip(),
        "sourceUrl": source_url,
        "recordStatus": status,
    }
    for field in STRING_FIELDS:
        value = record.get(field)
        if isinstance(value, str) and value.strip():
            result[field] = value.strip()
    for field in URL_FIELDS:
        value = public_url(record.get(field))
        if value:
            result[field] = value
    for field in INTEGER_FIELDS:
        value = record.get(field)
        if isinstance(value, int) and not isinstance(value, bool):
            result[field] = value
    return result


def read_source_records(path: Path) -> list[dict]:
    records = []
    seen_ids = set()
    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number} is not a JSON object")
            projected = project_record(record)
            if projected["recordId"] in seen_ids:
                raise ValueError(f"Duplicate recordId at {path}:{line_number}")
            seen_ids.add(projected["recordId"])
            records.append(projected)
    if not records:
        raise ValueError(f"No source records in {path}")
    return records


def build_name_index(records: list[dict]) -> list[dict]:
    grouped = defaultdict(list)
    for record in records:
        grouped[record["organizationNameRaw"]].append(record)

    index = []
    for name, matches in sorted(grouped.items(), key=lambda item: item[0].casefold()):
        digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:24]
        index.append({
            "organizationId": f"commercial-name-{digest}",
            "organizationNameRaw": name,
            "matchingRule": "exact_trimmed_raw_name",
            "sourceRecordCount": len(matches),
            "sourceIds": sorted({item["sourceId"] for item in matches}),
            "entityTypes": sorted({item["entityType"] for item in matches}),
            "countries": sorted({item["country"] for item in matches if item.get("country")}),
            "cities": sorted({item["city"] for item in matches if item.get("city")}),
            "websites": sorted({item["website"] for item in matches if item.get("website")}),
            "sourceRecordIds": sorted(item["recordId"] for item in matches),
            "entityResolutionStatus": "not_resolved",
        })
    return index


def encode_jsonl(records: list[dict]) -> bytes:
    text = "".join(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n" for record in records)
    return text.encode("utf-8")


def write_gzip(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with temporary_path.open("wb") as target:
            with gzip.GzipFile(filename="", mode="wb", fileobj=target, compresslevel=9, mtime=0) as compressed:
                compressed.write(payload)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def file_metadata(output_dir: Path, filename: str, schema: str, records: list[dict], payload: bytes) -> dict:
    path = output_dir / filename
    compressed = path.read_bytes()
    return {
        "downloadUrl": f"/data/{filename}",
        "schemaUrl": f"/data/{schema}",
        "format": "JSON Lines UTF-8，gzip 压缩",
        "recordCount": len(records),
        "downloadBytes": len(compressed),
        "uncompressedBytes": len(payload),
        "sha256": hashlib.sha256(compressed).hexdigest(),
    }


def build(records_path: Path, status_path: Path, output_dir: Path) -> dict:
    records = read_source_records(records_path)
    status_payload = json.loads(status_path.read_text(encoding="utf-8"))
    if len(status_payload.get("sources", {})) != 27:
        raise ValueError("Expected P03-P29 source coverage in the acquisition status")
    source_ids = {record["sourceId"] for record in records}
    status_ids = set(status_payload["sources"])
    if source_ids != status_ids:
        raise ValueError("Record sources do not match the 27-source status manifest")

    name_index = build_name_index(records)
    records_payload = encode_jsonl(records)
    name_payload = encode_jsonl(name_index)
    write_gzip(output_dir / RECORDS_FILE, records_payload)
    write_gzip(output_dir / NAME_INDEX_FILE, name_payload)

    record_counts = Counter(item["sourceId"] for item in records)
    if any(record_counts[source_id] != status["sourceRecordCount"] for source_id, status in status_payload["sources"].items()):
        raise ValueError("Source counts do not reconcile with the acquisition status")
    entity_type_counts = Counter(item["entityType"] for item in records)
    manifest = {
        "$schema": f"/data/{MANIFEST_SCHEMA_NAME}",
        "datasetId": "international-education-commercial-institutions",
        "schemaVersion": 1,
        "preparedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "sourceRecordCount": len(records),
        "exactNameCount": len(name_index),
        "sourceCount": len(source_ids),
        "recordCountsBySource": dict(sorted(record_counts.items())),
        "recordCountsByEntityType": dict(sorted(entity_type_counts.items())),
        "nameMatchingRule": "exact_trimmed_raw_name",
        "scopeNote": f"包含 P03-P29 来源目录中的全部 {len(records):,} 条列项。{len(name_index):,} 是按去除首尾空白后的原始机构名精确分组数，不等于独立法人数量。记录可指向同一机构、品牌、分支、历史条目或代理关系。",
        "statusNote": "来源列项不证明当前经营、行政资质或代理授权仍有效。应按 sourceUrl 回查对应来源及其日期。",
        "sourceTermsStatus": "not_reviewed_per_source",
        "privacyProjection": {
            "excludedFields": list(EXCLUDED_FIELDS),
            "freeTextEvidenceAndNestedSourcePayloadsExcluded": True,
            "note": "未公开法定代表人、地址和原始证据摘录字段。",
        },
        "files": {
            "sourceRecords": file_metadata(output_dir, RECORDS_FILE, RECORD_SCHEMA_NAME, records, records_payload),
            "nameIndex": file_metadata(output_dir, NAME_INDEX_FILE, NAME_SCHEMA_NAME, name_index, name_payload),
        },
    }
    (output_dir / MANIFEST_FILE).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=DEFAULT_RECORDS)
    parser.add_argument("--status", type=Path, default=DEFAULT_STATUS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    manifest = build(args.records, args.status, args.output_dir)
    print(json.dumps({
        "sourceRecordCount": manifest["sourceRecordCount"],
        "exactNameCount": manifest["exactNameCount"],
        "sourceCount": manifest["sourceCount"],
    }, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
