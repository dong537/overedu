#!/usr/bin/env python3
"""Build the private catalog database from four local cleaned tables."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import tempfile
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


DATASET_ID = "international-education-private-catalog"
SCHEMA_VERSION = 2
PROJECT = Path(__file__).resolve().parents[1]

INSTITUTION = {
    "name": "name", "nameEnRaw": "name_en", "entityType": "entity_type",
    "country": "country", "region": "region", "city": "city", "address": "address",
    "phone": "phone", "email": "email",
    "sourceFile": "source_file", "sourceRecordNumber": "source_record_number",
    "sourceRecordKey": "source_record_key",
    "source": "source", "website": "website", "foundingYear": "founding_year",
    "externalId": "external_id", "sourceUrl": "source_url", "sourceCatalogUrl": "source_catalog_url",
    "sourceUrlScope": "source_url_scope", "sourceCountryCode": "source_country_code",
    "reviewStatus": "review_status",
}
RANKING = {
    "name": "name", "nameEnRaw": "name_en", "source": "source", "board": "board",
    "year": "year", "rankRaw": "rank", "country": "country", "region": "region", "scoreRaw": "score",
    "subject": "subject", "externalId": "external_id", "sourceUrl": "source_url",
}
PROGRAM = {
    "name": "major_name", "slug": "slug", "institutionName": "univ_name", "source": "source",
    "countryId": "country_id", "majorId": "major_id", "programProfileRaw": "major_field",
    "greRequirementRaw": "gre_require", "languageRequirementRaw": "lang_scores",
    "applicationOpenRaw": "apply_open", "applicationDeadlineRaw": "apply_deadline",
    "officialProgramUrl": "program_url", "title": "title", "keywords": "keywords", "sourceUrl": "url",
}
JOINT = {
    "name": "name", "source": "source", "sourceId": "source_id", "province": "province", "kind": "kind",
    "attribute": "attribute", "address": "address", "legalRepresentative": "legal_rep", "principal": "principal",
    "partnersRaw": "partners",
    "externalInstitutionName": "external_institution_name", "educationLevelRaw": "level",
    "durationRaw": "duration", "enrollmentScaleRaw": "scale", "projectIntakePerCohortRaw": "project_intake_per_cohort",
    "projectEnrollmentCountRaw": "project_enrollment_count_source",
    "projectEnrollmentCapacityRaw": "project_enrollment_capacity_source", "enrollmentYearsRaw": "enroll_years",
    "enrollmentMethodRaw": "enroll_method", "majorsRaw": "majors", "certificatesRaw": "certificate",
    "approvalAuthority": "approval_authority", "licenseNumber": "license_no", "licenseType": "license_type",
    "licenseValidUntilRaw": "license_valid", "approvalDocumentNumber": "approval_document_no",
    "approvalDocumentValidUntilRaw": "approval_document_valid", "officialIndexName": "official_index_name",
    "officialIndexListCode": "official_index_list_code", "officialIndexStatusRaw": "official_index_status_marks",
    "retrievedAtUtc": "retrieved_at_utc", "httpStatus": "http_status", "sourceUrl": "source_url",
}

TABLES = {
    "institution": ("复核修订/all_institutions_revised.csv", INSTITUTION, ("source_record_key",), ("source", "name", "source_url")),
    "ranking": ("清洗后数据/all_rankings.csv", RANKING,
                ("source", "board", "year", "subject", "external_id", "name_en", "name", "rank", "source_url"),
                ("source", "board", "year", "rank", "name_en", "source_url")),
    "program": ("清洗后数据/compassedu_majors_clean.csv", PROGRAM, ("source", "slug", "url"),
                ("slug", "univ_name", "major_name", "url")),
    "jointEducation": (None, JOINT, ("source_id",), ("name", "license_no", "source_url")),
}

SQL = """
CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE records (
    sequence INTEGER PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    legacy_id TEXT NOT NULL,
    type TEXT NOT NULL,
    source TEXT,
    region TEXT,
    facet TEXT,
    search_text TEXT NOT NULL,
    summary TEXT NOT NULL CHECK (json_valid(summary))
) STRICT;
CREATE TABLE record_details (
    id TEXT PRIMARY KEY REFERENCES records(id),
    detail TEXT NOT NULL CHECK (json_valid(detail))
) STRICT;
"""

INDEXES = """
CREATE INDEX records_legacy ON records(legacy_id);
CREATE INDEX records_type ON records(type);
CREATE INDEX records_source ON records(type, source);
CREATE INDEX records_region ON records(type, region);
CREATE INDEX records_facet ON records(type, facet);
CREATE VIRTUAL TABLE record_search USING fts5(search_text, content='records', content_rowid='sequence', tokenize='trigram');
INSERT INTO record_search(record_search) VALUES ('rebuild');
"""


def clean(value):
    return (value or "").strip() or None


def integer(value):
    return int(value) if value and re.fullmatch(r"[+-]?[0-9]{1,12}", value) else None


def decimal(value):
    if not value or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", value):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def url(value):
    if not value or re.search(r"[\s\x00-\x1f\x7f\\]", value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password:
            return value
    except ValueError:
        pass
    return None


def fingerprint(value, length):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:length]


def encoded(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def crs_input(source_root):
    directory = source_root / "补采CRS"
    candidates = []
    for path in directory.glob("crs_detail_combined_*.csv"):
        match = re.fullmatch(r"crs_detail_combined_([1-9][0-9]*)", path.stem)
        sidecar = path.with_name(f"{path.stem}_validation.json")
        if match and sidecar.is_file():
            candidates.append((int(match[1]), path, sidecar))
    if not candidates:
        raise ValueError("No CRS combined CSV with a validation file was found")
    count, path, sidecar = max(candidates)
    validation = json.loads(sidecar.read_text(encoding="utf-8-sig"))
    expected_hash = validation.get("output_sha256", {}).get(path.name)
    with path.open("rb") as source:
        actual_hash = hashlib.file_digest(source, "sha256").hexdigest()
    if validation.get("combined_unique_detail_ids") != count or expected_hash != actual_hash:
        raise ValueError(f"CRS snapshot validation failed: {path.name}")
    return path, count


def record_data(kind, mapping, row, identity, legacy, occurrences):
    detail = {key: clean(row[column]) for key, column in mapping.items()}
    if kind == "jointEducation":
        for field, column in (("sourceFieldLabelsRaw", "source_field_labels"), ("sourceFieldsRaw", "source_fields_json")):
            raw = clean(row.get(column))
            if raw is None:
                detail[field] = None
                continue
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid {column} JSON in jointEducation") from error
            if not isinstance(parsed, dict):
                raise ValueError(f"{column} must contain a JSON object")
            detail[field] = parsed
    stable_key = encoded([clean(row[key]) for key in identity])
    if kind in ("institution", "jointEducation") and not clean(row[identity[0]]):
        raise ValueError(f"Missing authoritative identifier in {kind}")
    occurrences[stable_key] += 1
    if occurrences[stable_key] > 1 and kind in ("institution", "jointEducation"):
        raise ValueError(f"Duplicate authoritative identifier in {kind}")
    prefix = "joint-education" if kind == "jointEducation" else kind
    detail["recordType"] = kind
    detail["id"] = f"{prefix}-{fingerprint(encoded([stable_key, occurrences[stable_key]]), 24)}"
    legacy_id = f"{prefix}-{fingerprint('|'.join(row[key] for key in legacy), 12)}"
    for field in ("sourceUrl", "sourceCatalogUrl", "officialProgramUrl", "website"):
        if field in detail:
            detail[field] = url(detail[field])

    region = detail.get("country") or detail.get("region")
    if kind == "institution":
        detail["foundingYear"] = integer(detail["foundingYear"])
        facet = detail["entityType"]
    elif kind == "ranking":
        detail["name"] = detail["name"] or detail["nameEnRaw"]
        detail["year"] = integer(detail["year"])
        detail["rank"] = integer((detail["rankRaw"] or "").removeprefix("=").strip())
        detail["score"] = decimal(detail["scoreRaw"])
        facet = str(detail["year"]) if detail["year"] is not None else "年份未收录"
    elif kind == "program":
        detail["countryId"] = integer(detail["countryId"])
        detail["majorId"] = integer(detail["majorId"])
        region = str(detail["countryId"]) if detail["countryId"] is not None else None
        facet = detail["institutionName"]
    else:
        region = detail["province"]
        facet = detail["kind"]
        detail["httpStatus"] = integer(detail["httpStatus"])

    common = ("recordType", "id", "name", "source")
    primary = {
        "institution": ("nameEnRaw", "entityType", "country", "region", "city"),
        "ranking": ("nameEnRaw", "year", "board", "subject", "country", "region", "rankRaw"),
        "program": ("institutionName", "countryId", "programProfileRaw"),
        "jointEducation": ("province", "kind", "educationLevelRaw"),
    }
    summary = {key: detail[key] for key in (*common, *primary[kind])}
    private_tracking_fields = {"sourceFile", "sourceRecordNumber", "sourceRecordKey"}
    searchable = " ".join(
        str(value)
        for key, value in detail.items()
        if value is not None and key not in private_tracking_fields and not key.lower().endswith("url")
    )
    searchable = unicodedata.normalize("NFKC", searchable).lower()
    return detail["id"], legacy_id, kind, detail["source"], region, facet, searchable, encoded(summary), encoded(detail)


def import_table(database, kind, path, mapping, identity, legacy):
    count = 0
    occurrences = Counter()
    sources = Counter()
    dimensions = {"source": set(), "region": set(), "facet": set()}
    insert_record = "INSERT INTO records (id, legacy_id, type, source, region, facet, search_text, summary) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    csv.field_size_limit(16 * 1024 * 1024)
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        header = reader.fieldnames or []
        missing = set(mapping.values()) | set(identity) | set(legacy)
        missing.difference_update(header)
        if missing or len(set(header)) != len(header):
            raise ValueError(f"Invalid header in {path.name}: missing {', '.join(sorted(missing)) or 'none'}, check duplicate columns")

        cursor = database.cursor()
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row in {path.name} at line {reader.line_num}")
            item = record_data(kind, mapping, row, identity, legacy, occurrences)
            count += 1
            if item[3] is not None:
                sources[item[3]] += 1
            for dimension, value in zip(dimensions.values(), item[3:6]):
                if value is not None and len(value) <= 300 and "\0" not in value:
                    dimension.add(value)
            cursor.execute(insert_record, item[:-1])
            cursor.execute("INSERT INTO record_details VALUES (?, ?)", (item[0], item[-1]))
    if count == 0:
        raise ValueError(f"No records in {path.name}")
    return count, dict(sources), {key: sorted(values) for key, values in dimensions.items()}


def build(source_root, output):
    crs, crs_count = crs_input(source_root)
    inputs = {kind: source_root / table[0] if table[0] else crs for kind, table in TABLES.items()}
    for path in inputs.values():
        if not path.is_file():
            raise FileNotFoundError(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    counts = {}
    sources = {}
    facets = {}
    try:
        connection = sqlite3.connect(temporary)
        try:
            connection.executescript(SQL)
            with connection:
                for kind, (_, mapping, identity, legacy) in TABLES.items():
                    counts[kind], sources[kind], facets[kind] = import_table(connection, kind, inputs[kind], mapping, identity, legacy)
                if counts["jointEducation"] != crs_count:
                    raise ValueError(f"Expected {crs_count} CRS rows, found {counts['jointEducation']}")
                facets["all"] = {
                    "source": sorted({value for options in facets.values() for value in options["source"]}),
                    "region": sorted({value for options in facets.values() for value in options["region"]}),
                    "facet": [],
                }
                metadata = {
                    "datasetId": DATASET_ID, "schemaVersion": SCHEMA_VERSION,
                    "preparedOn": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "counts": {"all": sum(counts.values()), **counts}, "sourceCounts": sources, "filtersByType": facets,
                }
                connection.executemany("INSERT INTO metadata VALUES (?, ?)", [(key, encoded(value)) for key, value in metadata.items()])
            connection.executescript(INDEXES)
            if connection.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise ValueError("Catalog failed SQLite integrity check")
        finally:
            connection.close()
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--database", required=True, type=Path)
    args = parser.parse_args()
    if not args.database.is_absolute():
        parser.error("--database must be an absolute path")
    output = args.database.resolve()
    if output.is_relative_to(PROJECT):
        parser.error("--database must be outside the site project")
    if output.suffix.lower() not in {".sqlite", ".sqlite3", ".db"}:
        parser.error("--database must end in .sqlite, .sqlite3 or .db")
    try:
        counts = build(args.source_root.resolve(), output)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as error:
        print(f"Catalog import failed: {error}", file=sys.stderr)
        return 1
    print(encoded({"database": str(output), "total": sum(counts.values()), "counts": counts}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
