#!/usr/bin/env python3
"""Apply bilingual names to a separate, already approved public catalog snapshot."""

import argparse
import json
import os
import re
import sqlite3
import tempfile
import unicodedata
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit


DATASET = "international-education-public-catalog"
NAME_FIELDS = ("nameZh", "nameEn")


def name_fields(entry):
    fields = {}
    for key in NAME_FIELDS:
        value = entry.get(key)
        status = entry.get(f"{key}Status")
        if not isinstance(value, str) or not value.strip() or status not in {"source", "reference"}:
            raise ValueError(f"Invalid {key} or provenance for {entry['originalName']}")
        fields[key] = value.strip()
        fields[f"{key}Status"] = status
        method = entry.get(f"{key}Method")
        if method is not None:
            if not isinstance(method, str) or not method.strip():
                raise ValueError(f"Invalid mapping method for {entry['originalName']}")
            fields[f"{key}Method"] = method.strip()
        url = entry.get(f"{key}SourceUrl")
        if url is not None:
            link = urlsplit(url)
            if link.scheme != "https" or not link.hostname or link.username or link.password:
                raise ValueError(f"Invalid source URL for {entry['originalName']}")
            fields[f"{key}SourceUrl"] = url
    if not re.search(r"[\u3400-\u9fff]", fields["nameZh"]) or not re.search(r"[A-Za-z]", fields["nameEn"]):
        raise ValueError(f"Missing Chinese or English text for {entry['originalName']}")
    return fields


def apply_names(db, mapping):
    rows = db.execute("""
        SELECT r.id, r.summary, d.detail, r.search_text
        FROM records r JOIN record_details d USING (id)
        WHERE r.type = 'institution'
    """).fetchall()
    ids = {row[0] for row in rows}
    if not rows or ids != mapping.keys():
        raise ValueError(f"Institution IDs differ (missing {len(ids - mapping.keys())}, extra {len(mapping.keys() - ids)})")
    for record_id, summary, detail, search_text in rows:
        record = json.loads(summary)
        detail = json.loads(detail)
        entry = mapping[record_id]
        if record["name"] != entry.get("originalName") or detail["name"] != record["name"]:
            raise ValueError(f"Original name changed for {record_id}")
        fields = name_fields(entry)
        if isinstance(record.get("nameEnRaw"), str) and record["nameEnRaw"].strip() != fields["nameEn"] and fields["nameEnStatus"] == "source":
            raise ValueError(f"Source English name changed for {record_id}")
        if all(record.get(key) for key in NAME_FIELDS):
            search_text = search_text.removesuffix(search_suffix(record))
        for key in NAME_FIELDS:
            record.pop(f"{key}SourceUrl", None)
            detail.pop(f"{key}SourceUrl", None)
        db.execute("UPDATE records SET summary = ?, search_text = ? WHERE id = ?", (
            json.dumps(record | fields, ensure_ascii=False, separators=(",", ":")), search_text + search_suffix(fields), record_id,
        ))
        db.execute("UPDATE record_details SET detail = ? WHERE id = ?", (
            json.dumps(detail | fields, ensure_ascii=False, separators=(",", ":")), record_id,
        ))
    db.execute("INSERT INTO record_search(record_search) VALUES ('rebuild')")
    return len(rows)


def search_suffix(fields):
    return " " + unicodedata.normalize("NFKC", " ".join(fields[key] for key in NAME_FIELDS)).lower()


def build(source, output, mapping):
    if source == output:
        raise ValueError("Output must be a separate snapshot")
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".sqlite", delete=False) as file:
        temporary = Path(file.name)
    try:
        with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as original, closing(sqlite3.connect(temporary)) as db:
            dataset = original.execute("SELECT value FROM metadata WHERE name = 'datasetId'").fetchone()
            if not dataset or json.loads(dataset[0]) != DATASET:
                raise ValueError("Expected an approved public catalog snapshot")
            original.backup(db)
            with db:
                count = apply_names(db, mapping)
                if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
                    raise ValueError("SQLite integrity check failed")
        os.replace(temporary, output)
        return count
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-db", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--mapping", type=Path, default=Path(__file__).resolve().parents[1] / "public" / "data" / "institution-names.json")
    args = parser.parse_args()
    payload = json.loads(args.mapping.read_text(encoding="utf-8"))
    if payload.get("schemaVersion") != 1 or payload.get("datasetId") != DATASET or payload.get("recordType") != "institution":
        raise ValueError("Unsupported institution name mapping snapshot")
    mapping = payload.get("records")
    if not isinstance(mapping, dict) or payload.get("mappingCount") != len(mapping):
        raise ValueError("Institution name mapping count is invalid")
    count = build(args.source_db.resolve(), args.database.resolve(), mapping)
    print(f"Updated and indexed bilingual names for {count} institutions")


if __name__ == "__main__":
    main()
