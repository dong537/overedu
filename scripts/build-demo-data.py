#!/usr/bin/env python3
"""Build a small, source-traceable preview from the cleaned CSV tables."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlparse


PROJECT_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIR = PROJECT_DIR.parent
OUTPUT_FILE = PROJECT_DIR / "src" / "data" / "catalog-preview.json"
PUBLIC_DATA_DIR = PROJECT_DIR / "public" / "data"
SAMPLE_LIMIT = 24


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing cleaned data file: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as source_file:
        reader = csv.DictReader(source_file)
        if not reader.fieldnames:
            raise ValueError(f"CSV has no header: {path}")
        return list(reader)


def require_columns(rows: list[dict[str, str]], required: set[str], path: Path) -> None:
    if not rows:
        raise ValueError(f"CSV is empty: {path}")
    missing = required - rows[0].keys()
    if missing:
        raise ValueError(f"CSV is missing required columns in {path.name}: {sorted(missing)}")


def text(value: str | None) -> str | None:
    normalized = (value or "").strip()
    return normalized or None


def number(value: str | None, *, integer: bool = False) -> int | float | None:
    normalized = text(value)
    if normalized is None:
        return None
    try:
        return int(normalized) if integer else float(normalized)
    except ValueError:
        return None


def ranking_position(value: str | None) -> int | None:
    normalized = text(value)
    if normalized is None:
        return None
    if normalized.startswith("="):
        normalized = normalized[1:].strip()
    return number(normalized, integer=True)


def valid_url(value: str | None) -> bool:
    normalized = text(value)
    if normalized is None:
        return False
    parsed = urlparse(normalized)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def record_id(record_type: str, identity: str) -> str:
    fingerprint = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12]
    return f"{record_type}-{fingerprint}"


def balanced_sample(
    rows: list[dict[str, str]],
    group_by: Callable[[dict[str, str]], tuple[str, ...]],
    make_record: Callable[[dict[str, str]], dict[str, Any]],
    limit: int = SAMPLE_LIMIT,
    per_group: int = 2,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[group_by(row)].append(row)

    selected: list[dict[str, Any]] = []
    for group in sorted(grouped):
        added = 0
        for row in grouped[group]:
            record = make_record(row)
            if not record.get("sourceUrl") or not valid_url(record["sourceUrl"]):
                continue
            if not record.get("name"):
                continue
            selected.append(record)
            added += 1
            if added >= per_group or len(selected) >= limit:
                break
        if len(selected) >= limit:
            break
    return selected


def institution_record(row: dict[str, str]) -> dict[str, Any]:
    identity = "|".join((row["source"], row["name"], row["source_url"]))
    return {
        "recordType": "institution",
        "id": record_id("institution", identity),
        "name": text(row["name"]),
        "nameEnRaw": text(row["name_en"]),
        "entityType": text(row["entity_type"]),
        "country": text(row["country"]),
        "region": text(row["region"]),
        "city": text(row["city"]),
        "address": text(row.get("address")),
        "phone": None,
        "email": None,
        "sourceCatalogUrl": text(row.get("source_catalog_url")),
        "sourceUrlScope": text(row.get("source_url_scope")),
        "sourceCountryCode": text(row.get("source_country_code")),
        "reviewStatus": text(row.get("review_status")),
        "source": text(row["source"]),
        "website": text(row["website"]),
        "foundingYear": number(row["founding_year"], integer=True),
        "externalId": text(row["external_id"]),
        "sourceUrl": text(row["source_url"]),
    }


def ranking_record(row: dict[str, str]) -> dict[str, Any]:
    identity = "|".join((row["source"], row["board"], row["year"], row["rank"], row["name_en"], row["source_url"]))
    return {
        "recordType": "ranking",
        "id": record_id("ranking", identity),
        "name": text(row["name"]) or text(row["name_en"]),
        "nameEnRaw": text(row["name_en"]),
        "source": text(row["source"]),
        "board": text(row["board"]),
        "year": number(row["year"], integer=True),
        "rank": ranking_position(row["rank"]),
        "rankRaw": text(row["rank"]),
        "country": text(row["country"]),
        "region": text(row["region"]),
        "score": number(row["score"]),
        "scoreRaw": text(row["score"]),
        "subject": text(row["subject"]),
        "externalId": text(row["external_id"]),
        "sourceUrl": text(row["source_url"]),
    }


def program_record(row: dict[str, str]) -> dict[str, Any]:
    identity = "|".join((row["slug"], row["univ_name"], row["major_name"], row["url"]))
    return {
        "recordType": "program",
        "id": record_id("program", identity),
        "slug": text(row["slug"]),
        "name": text(row["major_name"]),
        "institutionName": text(row["univ_name"]),
        "source": text(row["source"]),
        "countryId": number(row["country_id"], integer=True),
        "majorId": number(row["major_id"], integer=True),
        "programProfileRaw": text(row["major_field"]),
        "greRequirementRaw": text(row["gre_require"]),
        "languageRequirementRaw": text(row["lang_scores"]),
        "applicationOpenRaw": text(row["apply_open"]),
        "applicationDeadlineRaw": text(row["apply_deadline"]),
        "officialProgramUrl": text(row["program_url"]),
        "title": text(row.get("title")),
        "keywords": text(row.get("keywords")),
        "sourceUrl": text(row["url"]),
    }


def joint_education_record(row: dict[str, str]) -> dict[str, Any]:
    identity = "|".join((row["name"], row["license_no"], row["source_url"]))
    extra_fields: dict[str, str | None] = {
        "projectIntakePerCohortRaw": None,
        "projectEnrollmentCountRaw": None,
        "projectEnrollmentCapacityRaw": None,
        "approvalDocumentNumber": None,
        "approvalDocumentValidUntilRaw": None,
        "sourceCatalogUrl": None,
        "officialIndexName": None,
        "officialIndexListCode": None,
        "officialIndexStatusRaw": None,
    }
    extra_raw = text(row.get("extra_json"))
    if extra_raw:
        parsed_extra = json.loads(extra_raw)
        if isinstance(parsed_extra, dict):
            catalog_url = text(parsed_extra.get("平台首页"))
            extra_fields = {
                "projectIntakePerCohortRaw": text(parsed_extra.get("每期招生人数")),
                "projectEnrollmentCountRaw": text(parsed_extra.get("项目招生人数")),
                "projectEnrollmentCapacityRaw": text(parsed_extra.get("项目招生规模")),
                "approvalDocumentNumber": text(parsed_extra.get("批准书编号")),
                "approvalDocumentValidUntilRaw": text(parsed_extra.get("批准书有效期")),
                "sourceCatalogUrl": catalog_url if valid_url(catalog_url) else None,
                "officialIndexName": text(parsed_extra.get("官方名录名称")),
                "officialIndexListCode": text(parsed_extra.get("官方名录编号")),
                "officialIndexStatusRaw": text(parsed_extra.get("官方名录状态")),
            }
    return {
        "recordType": "jointEducation",
        "id": record_id("joint-education", identity),
        "name": text(row["name"]),
        "source": text(row["source"]),
        "sourceId": text(row.get("source_id")),
        "province": text(row["province"]),
        "kind": text(row["kind"]),
        "attribute": text(row["attribute"]),
        "address": text(row["address"]),
        "legalRepresentative": None,
        "principal": None,
        **extra_fields,
        "partnersRaw": text(row["partners"]),
        "educationLevelRaw": text(row["level"]),
        "durationRaw": text(row["duration"]),
        "enrollmentScaleRaw": text(row["scale"]),
        "externalInstitutionName": text(row.get("external_institution_name")),
        "enrollmentYearsRaw": text(row["enroll_years"]),
        "enrollmentMethodRaw": text(row["enroll_method"]),
        "majorsRaw": text(row["majors"]),
        "certificatesRaw": text(row["certificate"]),
        "approvalAuthority": text(row["approval_authority"]),
        "licenseNumber": text(row["license_no"]),
        "licenseType": text(row["license_type"]),
        "licenseValidUntilRaw": text(row["license_valid"]),
        "retrievedAtUtc": text(row.get("retrieved_at_utc")),
        "sourceUrl": text(row["source_url"]),
    }


def check_record_types(records: Iterable[dict[str, Any]]) -> None:
    for record in records:
        if not record["name"] or not valid_url(record["sourceUrl"]):
            raise ValueError(f"Record cannot be traced to a valid source URL: {record['id']}")


def main() -> None:
    institutions_path = SOURCE_DIR / "all_institutions.csv"
    rankings_path = SOURCE_DIR / "all_rankings.csv"
    programs_path = SOURCE_DIR / "compassedu_majors_clean.csv"
    joint_path = SOURCE_DIR / "crs_detail_clean.csv"
    summary_path = SOURCE_DIR / "_clean_summary.json"

    institutions = read_csv(institutions_path)
    rankings = read_csv(rankings_path)
    programs = read_csv(programs_path)
    joint_education = read_csv(joint_path)
    for rows, required, path in [
        (institutions, {"source", "name", "source_url"}, institutions_path),
        (rankings, {"source", "board", "year", "rank", "name_en", "source_url"}, rankings_path),
        (programs, {"source", "slug", "univ_name", "major_name", "country_id", "major_id", "url"}, programs_path),
        (joint_education, {"source", "name", "source_url", "license_no"}, joint_path),
    ]:
        require_columns(rows, required, path)

    selected = []
    selected.extend(
        balanced_sample(
            institutions,
            lambda row: (row["source"],),
            institution_record,
            per_group=2,
        )
    )
    selected.extend(
        balanced_sample(
            rankings,
            lambda row: (row["source"], row["board"], row["year"]),
            ranking_record,
            per_group=2,
        )
    )
    selected.extend(
        balanced_sample(
            programs,
            lambda row: (row["country_id"],),
            program_record,
            per_group=3,
        )
    )
    selected.extend(
        balanced_sample(
            joint_education,
            lambda row: (row["province"], row["kind"]),
            joint_education_record,
            per_group=2,
        )
    )
    check_record_types(selected)

    if not summary_path.exists():
        raise FileNotFoundError(f"Missing cleaned data summary: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    source_counts = {
        "institutions": {
            "table": institutions_path.name,
            "count": summary["统一院校主表行数"],
        },
        "rankings": {
            "table": rankings_path.name,
            "count": summary["统一排名主表行数"],
        },
        "programs": {
            "table": programs_path.name,
            "count": summary["指南者专业表行数"],
        },
        "jointEducation": {
            "table": joint_path.name,
            "count": summary["CRS详情展开行数"],
        },
    }
    sample_counts: dict[str, int] = defaultdict(int)
    for record in selected:
        sample_counts[record["recordType"]] += 1

    dataset = {
        "$schema": "/data/catalog.schema.json",
        "schemaVersion": "1.1.0",
        "datasetId": "international-education-demo-preview",
        "language": "zh-CN",
        "preparedOn": summary["生成时间"],
        "dataStatus": "curated-demo-sample",
        "filterScope": "demo-sample-only",
        "sourceRecordCounts": source_counts,
        "demoSampleCounts": dict(sample_counts),
        "records": selected,
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    PUBLIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    serialized_dataset = json.dumps(dataset, ensure_ascii=False, indent=2) + "\n"
    OUTPUT_FILE.write_text(serialized_dataset, encoding="utf-8")
    (PUBLIC_DATA_DIR / "catalog-preview.json").write_text(serialized_dataset, encoding="utf-8")

    manifest = {
        "$schema": "/data/manifest.schema.json",
        "datasetId": dataset["datasetId"],
        "schemaVersion": dataset["schemaVersion"],
        "language": dataset["language"],
        "preparedOn": dataset["preparedOn"],
        "dataStatus": dataset["dataStatus"],
        "filterScope": dataset["filterScope"],
        "redistributionReview": "not-reviewed",
        "files": {
            "records": "/data/catalog-preview.json",
            "schema": "/data/catalog.schema.json",
            "manifestSchema": "/data/manifest.schema.json",
        },
        "sourceRecordCounts": source_counts,
        "demoSampleCounts": dict(sample_counts),
    }
    (PUBLIC_DATA_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(selected)} source-traceable preview records to {OUTPUT_FILE}")
    for record_type, count in sorted(sample_counts.items()):
        print(f"  {record_type}: {count}")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, KeyError, ValueError) as error:
        print(f"Demo data build failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
