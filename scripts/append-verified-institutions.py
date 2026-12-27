#!/usr/bin/env python3
"""Append separately verified official institution records to an approved public snapshot."""

import argparse
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit


DATASET = "international-education-public-catalog"
ALLOWED_FIELDS = {
    "id", "recordType", "name", "nameEnRaw", "entityType", "country", "region",
    "city", "source", "website", "sourceUrl", "nameEn", "nameEnStatus",
    "nameEnMethod", "nameEnSourceUrl", "nameZh", "nameZhStatus", "nameZhMethod",
    "aliases",
}


def validate_records(payload):
    if payload.get("schemaVersion") != 1 or not isinstance(payload.get("records"), list):
        raise ValueError("Unsupported verified-institution snapshot.")
    seen = set()
    records = []
    for entry in payload["records"]:
        if not isinstance(entry, dict) or not {"id", "name", "country", "sourceUrl", "nameZh"}.issubset(entry):
            raise ValueError("A verified institution is missing required fields.")
        if entry["id"] in seen or entry.get("recordType") != "institution":
            raise ValueError("Verified institution IDs must be unique institution records.")
        if any(key not in ALLOWED_FIELDS and key not in {"nameZhStatus", "nameZhMethod", "nameEnSourceUrl"} for key in entry):
            raise ValueError(f"Unapproved fields in verified institution {entry['id']}.")
        for field in ("sourceUrl", "website", "nameEnSourceUrl"):
            value = entry.get(field)
            if value:
                url = urlsplit(value)
                if url.scheme != "https" or not url.hostname or url.username or url.password:
                    raise ValueError(f"Invalid official URL in verified institution {entry['id']}.")
        if entry.get("nameZhStatus") != "reference" or not entry.get("nameZhMethod"):
            raise ValueError(f"Chinese name provenance is missing for {entry['id']}.")
        if entry.get("nameEnStatus") != "source" or not entry.get("nameEnMethod"):
            raise ValueError(f"English name provenance is missing for {entry['id']}.")
        seen.add(entry["id"])
        record = {key: entry[key] for key in ALLOWED_FIELDS if key in entry}
        record["region"] = record.get("region") or record["country"]
        record["nameEnRaw"] = record["name"]
        if isinstance(record.get("aliases"), list):
            record["aliases"] = "; ".join(record["aliases"])
        records.append(record)
    if len(records) != len(payload["records"]):
        raise ValueError("Verified institution count is inconsistent.")
    return records


def append_records(database, records):
    metadata = {
        name: json.loads(value)
        for name, value in database.execute("SELECT name, value FROM metadata")
    }
    if metadata.get("datasetId") != DATASET:
        raise ValueError("Expected an approved public catalog snapshot.")
    existing_ids = {row[0] for row in database.execute("SELECT id FROM records")}
    collisions = existing_ids.intersection(record["id"] for record in records)
    if collisions:
        raise ValueError(f"Verified institution IDs already exist: {', '.join(sorted(collisions))}")
    sequence = database.execute("SELECT COALESCE(MAX(sequence), 0) FROM records").fetchone()[0]
    for record in records:
        sequence += 1
        source = record["source"]
        region = record["country"]
        search_text = " ".join(str(value) for value in record.values() if isinstance(value, (str, int)) and not isinstance(value, bool))
        summary = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        database.execute(
            "INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (sequence, record["id"], record["id"], "institution", source, region, record.get("entityType"), search_text.lower(), summary),
        )
        database.execute("INSERT INTO record_details VALUES (?, ?)", (record["id"], summary))

    database.execute("INSERT INTO record_search(record_search) VALUES ('rebuild')")
    metadata["counts"]["institution"] += len(records)
    metadata["counts"]["all"] += len(records)
    for record in records:
        source_counts = metadata["sourceCounts"]["institution"]
        source_counts[record["source"]] = source_counts.get(record["source"], 0) + 1
    filters = metadata["filtersByType"]
    for record in records:
        for dimension, value in (
            ("source", record["source"]),
            ("region", record["country"]),
            ("facet", record.get("entityType")),
        ):
            if value:
                filters["institution"][dimension] = sorted(set(filters["institution"][dimension]) | {value})
                filters["all"][dimension] = sorted(set(filters["all"][dimension]) | {value})
    for name, value in metadata.items():
        database.execute("UPDATE metadata SET value = ? WHERE name = ?", (json.dumps(value, ensure_ascii=False, separators=(",", ":")), name))
    return len(records)


def build(source, output, records):
    if source == output:
        raise ValueError("Output must be a separate snapshot.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".sqlite", delete=False) as file:
        temporary = Path(file.name)
    try:
        with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as original, closing(sqlite3.connect(temporary)) as database:
            original.backup(database)
            with database:
                count = append_records(database, records)
                if database.execute("PRAGMA quick_check").fetchone() != ("ok",):
                    raise ValueError("SQLite integrity check failed.")
        os.replace(temporary, output)
        return count
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-db", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument(
        "--records",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "public" / "data" / "verified-institutions.json",
    )
    args = parser.parse_args()
    payload = json.loads(args.records.read_text(encoding="utf-8"))
    count = build(args.source_db.resolve(), args.database.resolve(), validate_records(payload))
    print(f"Appended {count} verified official institutions to a separate public snapshot.")


if __name__ == "__main__":
    main()
