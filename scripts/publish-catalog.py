#!/usr/bin/env python3
"""Publish a SQLite catalog projection from explicitly reviewed source rules."""

import argparse
import hashlib
import ipaddress
import json
import os
import re
import sqlite3
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit


DATASET_ID = "international-education-public-catalog"
SCHEMA_VERSION = 2
PROJECT = Path(__file__).resolve().parents[1]
BASE_FIELDS = frozenset({"id", "recordType", "name", "source", "sourceUrl"})
TYPE_FIELDS = {
    "institution": frozenset({
        "nameEnRaw", "entityType", "country", "region", "city", "address",
        "website", "foundingYear", "externalId", "sourceCatalogUrl", "sourceUrlScope",
        "sourceCountryCode", "reviewStatus",
    }),
    "ranking": frozenset({
        "nameEnRaw", "board", "year", "rank", "rankRaw", "score", "scoreRaw",
        "country", "region", "subject", "externalId",
    }),
    "program": frozenset({
        "slug", "institutionName", "countryId", "majorId", "programProfileRaw", "greRequirementRaw",
        "languageRequirementRaw", "applicationOpenRaw", "applicationDeadlineRaw", "officialProgramUrl",
        "title", "keywords",
    }),
    "jointEducation": frozenset({
        "sourceId", "province", "kind", "attribute", "address", "sourceCatalogUrl", "partnersRaw", "externalInstitutionName",
        "educationLevelRaw", "durationRaw", "enrollmentScaleRaw", "projectIntakePerCohortRaw",
        "projectEnrollmentCountRaw", "projectEnrollmentCapacityRaw", "enrollmentYearsRaw",
        "enrollmentMethodRaw", "majorsRaw", "certificatesRaw", "approvalAuthority", "licenseNumber",
        "licenseType", "licenseValidUntilRaw", "approvalDocumentNumber", "approvalDocumentValidUntilRaw",
        "officialIndexName", "officialIndexListCode", "officialIndexStatusRaw",
        "retrievedAtUtc",
    }),
}
TYPES = tuple(TYPE_FIELDS)

PUBLIC_SCHEMA = """
CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
CREATE TABLE records (
    sequence INTEGER PRIMARY KEY,
    id TEXT NOT NULL UNIQUE,
    legacy_id TEXT NOT NULL,
    type TEXT NOT NULL,
    source TEXT NOT NULL,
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

PUBLIC_INDEXES = """
CREATE INDEX records_legacy ON records(legacy_id);
CREATE INDEX records_type ON records(type);
CREATE INDEX records_source ON records(type, source);
CREATE INDEX records_region ON records(type, region);
CREATE INDEX records_facet ON records(type, facet);
CREATE VIRTUAL TABLE record_search USING fts5(search_text, content='records', content_rowid='sequence', tokenize='trigram');
INSERT INTO record_search(record_search) VALUES ('rebuild');
"""


class PublicationError(ValueError):
    """A review rule or private snapshot does not meet publication requirements."""


def encoded(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def normalize_host(value):
    if not isinstance(value, str):
        raise PublicationError("Every reviewed rule requires an exact DNS host.")
    host = value.strip().rstrip(".").lower()
    if not host or any(character in host for character in "/:@?#*\\"):
        raise PublicationError("Source hosts must be DNS names without a URL, port, path or wildcard.")
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise PublicationError("Source host is not a valid DNS name.") from error
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise PublicationError("Reviewed source hosts must be DNS names, not IP addresses.")
    labels = host.split(".")
    if len(labels) < 2 or any(
        not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
        or re.fullmatch(r"[a-z0-9-]+", label) is None
        for label in labels
    ):
        raise PublicationError("Source host is not a valid DNS name.")
    return host


def load_rules(path):
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise PublicationError(f"Cannot read reviewed source rules: {error}") from error
    if not isinstance(document, dict) or document.get("version") != 1 or not isinstance(document.get("rules"), list):
        raise PublicationError("Rules must contain version 1 and an explicit rules array.")

    rules = {}
    for rule in document["rules"]:
        if not isinstance(rule, dict):
            raise PublicationError("Every source rule must be a JSON object.")
        record_type = rule.get("recordType")
        source = rule.get("source")
        basis = rule.get("reviewBasis")
        fields = rule.get("fields")
        if record_type not in TYPE_FIELDS or not isinstance(source, str) or not source.strip():
            raise PublicationError("Each rule requires an allowed recordType and exact nonempty source string.")
        if not isinstance(basis, str) or len(basis.strip()) < 12:
            raise PublicationError("Each source rule requires a reviewBasis with at least 12 characters.")
        if not isinstance(fields, list) or any(not isinstance(field, str) for field in fields):
            raise PublicationError("Each rule requires an explicit array of public fields.")
        if len(fields) != len(set(fields)) or not {"name", "sourceUrl"}.issubset(fields):
            raise PublicationError("Each rule must select name and sourceUrl once, with no duplicate fields.")
        unknown = set(fields) - BASE_FIELDS - TYPE_FIELDS[record_type]
        if unknown:
            raise PublicationError(f"Rule for {record_type} selects unapproved fields: {', '.join(sorted(unknown))}")
        normalized_source = source.strip()
        key = (record_type, normalized_source)
        if key in rules:
            raise PublicationError(f"Duplicate reviewed source rule for {record_type}: {normalized_source}")
        rules[key] = {"host": normalize_host(rule.get("host")), "fields": tuple(fields)}
    return rules


def record_host(value):
    if not isinstance(value, str) or re.search(r"[\s\x00-\x20\x7f\\]", value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            return None
        return parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower()
    except (UnicodeError, ValueError):
        return None


def reviewed_host_matches(url, expected_host):
    actual = record_host(url)
    return actual == expected_host


def catalog_scoped(record_type, detail):
    if record_type != "institution":
        return False
    scope = detail.get("sourceUrlScope")
    if not isinstance(scope, str):
        return False
    normalized = unicodedata.normalize("NFKC", scope).casefold().strip()
    return any(marker in normalized for marker in ("catalog", "directory", "listing", "目录", "非记录", "非条目"))


def dimension_values(record_type, detail):
    if record_type in {"institution", "ranking"}:
        return detail.get("country") or detail.get("region"), (
            detail.get("entityType") if record_type == "institution" else
            str(detail["year"]) if detail.get("year") is not None else "年份未收录"
        )
    if record_type == "program":
        country_id = detail.get("countryId")
        return str(country_id) if country_id is not None else None, detail.get("institutionName")
    return detail.get("province"), detail.get("kind")


def read_private_snapshot(path):
    connection = sqlite3.connect(f"file:{quote(str(path.resolve()))}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA query_only = ON")
        metadata_rows = connection.execute("SELECT name, value FROM metadata").fetchall()
        private_metadata = {row["name"]: json.loads(row["value"]) for row in metadata_rows}
        if private_metadata.get("datasetId") != "international-education-private-catalog" or private_metadata.get("schemaVersion") != SCHEMA_VERSION:
            raise PublicationError("Source database must be a schema-version 2 private catalog.")
        rows = connection.execute("""
            SELECT r.id, r.legacy_id, r.type, r.source, d.detail
            FROM records AS r JOIN record_details AS d ON d.id = r.id ORDER BY r.sequence
        """).fetchall()
        return rows
    except (sqlite3.Error, json.JSONDecodeError) as error:
        raise PublicationError(f"Cannot read private catalog: {error}") from error
    finally:
        connection.close()


def filtered_record(row, rules):
    rule = rules.get((row["type"], row["source"]))
    if rule is None:
        return None, "source_not_reviewed"
    try:
        detail = json.loads(row["detail"])
    except json.JSONDecodeError:
        return None, "invalid_record"
    if (
        not isinstance(detail, dict)
        or detail.get("id") != row["id"]
        or detail.get("recordType") != row["type"]
        or detail.get("source") != row["source"]
    ):
        return None, "invalid_record"
    name = detail.get("name")
    if not isinstance(name, str) or not name.strip():
        return None, "missing_name"
    if catalog_scoped(row["type"], detail):
        return None, "catalog_scope"
    if not reviewed_host_matches(detail.get("sourceUrl"), rule["host"]):
        return None, "source_host_mismatch"

    public = {"id": row["id"], "recordType": row["type"]}
    public["name"] = name.strip()
    public["source"] = row["source"]
    public["sourceUrl"] = detail["sourceUrl"].strip()
    for field in rule["fields"]:
        if field in BASE_FIELDS:
            continue
        value = detail.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        if isinstance(value, (str, int, float, bool)):
            public[field] = value.strip() if isinstance(value, str) else value
    return public, "published"


def build_projection(source_path, output_path, rules):
    source = source_path.resolve(strict=True)
    output = output_path.resolve()
    if source == output:
        raise PublicationError("The public database path must be distinct from its private input.")
    try:
        output.relative_to(PROJECT)
    except ValueError:
        pass
    else:
        raise PublicationError("The public database must be stored outside the site project.")
    rows = read_private_snapshot(source)
    records = []
    skipped = {}
    counts = {record_type: 0 for record_type in TYPES}
    filter_values = {
        record_type: {"source": set(), "region": set(), "facet": set()} for record_type in TYPES
    }
    aliases = {}
    seen_ids = set()
    for row in rows:
        public, reason = filtered_record(row, rules)
        if public is None:
            skipped[reason] = skipped.get(reason, 0) + 1
            continue
        if public["id"] in seen_ids:
            raise PublicationError("The private source contains a duplicate public record ID.")
        seen_ids.add(public["id"])
        records.append((row["id"], row["legacy_id"], row["type"], row["source"], public))
        counts[row["type"]] += 1
        if row["legacy_id"]:
            aliases[row["legacy_id"]] = aliases.get(row["legacy_id"], 0) + 1
        region, facet = dimension_values(row["type"], public)
        for key, value in (("source", row["source"]), ("region", region), ("facet", facet)):
            if isinstance(value, str) and value.strip() and len(value) <= 300 and "\0" not in value:
                filter_values[row["type"]][key].add(value)

    all_values = {
        key: sorted({value for record_type in TYPES for value in filter_values[record_type][key]})
        for key in ("source", "region")
    }
    metadata = {
        "datasetId": DATASET_ID,
        "schemaVersion": SCHEMA_VERSION,
        "language": "zh-CN",
        "preparedOn": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "counts": {"all": len(records), **counts},
        "sourceCounts": {
            record_type: {source: sum(1 for row in records if row[2] == record_type and row[3] == source)
                          for source in sorted({row[3] for row in records if row[2] == record_type})}
            for record_type in TYPES
        },
        "filtersByType": {
            **{
                record_type: {key: sorted(values) for key, values in filter_values[record_type].items()}
                for record_type in TYPES
            },
            "all": {"source": all_values["source"], "region": all_values["region"], "facet": []},
        },
        "fieldPolicy": "explicit-reviewed-public-fields-v1",
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        database = sqlite3.connect(temporary)
        try:
            database.executescript(PUBLIC_SCHEMA)
            with database:
                for sequence, (record_id, legacy_id, record_type, source_name, public) in enumerate(records, 1):
                    region, facet = dimension_values(record_type, public)
                    searchable = unicodedata.normalize(
                        "NFKC", " ".join(str(value) for value in public.values() if value is not None and not isinstance(value, bool))
                    ).lower()
                    summary = encoded(public)
                    database.execute(
                        "INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (sequence, record_id, legacy_id, record_type, source_name, region, facet, searchable, summary),
                    )
                    database.execute("INSERT INTO record_details VALUES (?, ?)", (record_id, summary))
                database.executemany(
                    "INSERT INTO metadata VALUES (?, ?)",
                    ((key, encoded(value)) for key, value in metadata.items()),
                )
            database.executescript(PUBLIC_INDEXES)
            if database.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise PublicationError("Generated public database failed SQLite integrity check.")
            public_rows = database.execute("SELECT COUNT(*) FROM records").fetchone()[0]
            if public_rows != metadata["counts"]["all"]:
                raise PublicationError("Public count metadata does not match projected records.")
        finally:
            database.close()
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return {
        "database": str(output),
        "datasetId": DATASET_ID,
        "published": len(records),
        "counts": metadata["counts"],
        "skipped": skipped,
        "ambiguousLegacyIds": sum(amount > 1 for amount in aliases.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-db", required=True, type=Path, help="Path to a schema-version 2 private catalog")
    parser.add_argument("--rules", required=True, type=Path, help="Explicitly reviewed JSON publication rules")
    parser.add_argument("--database", required=True, type=Path, help="New public SQLite path outside the site project")
    arguments = parser.parse_args()
    if not arguments.source_db.is_file():
        parser.error("--source-db must be an existing SQLite file")
    if not arguments.database.is_absolute():
        parser.error("--database must be an absolute path outside the site project")
    try:
        rules = load_rules(arguments.rules)
        if arguments.database.resolve() == arguments.rules.resolve(strict=True):
            raise PublicationError("The public database path must be distinct from the reviewed rules file.")
        report = build_projection(arguments.source_db, arguments.database, rules)
    except (OSError, PublicationError, sqlite3.Error) as error:
        print(f"Public catalog generation failed: {error}", file=sys.stderr)
        return 1
    print(encoded(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
