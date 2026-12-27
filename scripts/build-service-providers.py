#!/usr/bin/env python3
"""Build the public service-provider dataset from two Jiaoyubao CSV exports."""

import argparse
import csv
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit


DATASET_ID = "international-education-service-providers"
SCHEMA_VERSION = "1.0.0"
SOURCE_NAME = "教育宝"

CATEGORIES = (
    {
        "key": "studyAbroad",
        "name": "出国留学机构",
    },
    {
        "key": "examTraining",
        "name": "留学考试培训",
    },
)
REQUIRED_COLUMNS = {
    "cid",
    "name",
    "city",
    "city_sub",
    "address",
    "campus_name",
    "source_url",
    "first_page",
}


def stable_id(category_key, source_record_id):
    identity = json.dumps(
        [SOURCE_NAME, category_key, source_record_id],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    return f"service-provider-{category_key}-{digest}"


def validate_url(value, field_name, path, line_number):
    try:
        parsed = urlsplit(value)
    except ValueError as error:
        raise ValueError(f"Invalid {field_name} in {path.name} at line {line_number}") from error
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Invalid {field_name} in {path.name} at line {line_number}")
    if parsed.username or parsed.password or any(character.isspace() for character in value):
        raise ValueError(f"Invalid {field_name} in {path.name} at line {line_number}")
    return value


def read_category(path, category):
    if not path.is_file():
        raise FileNotFoundError(path)

    records = []
    seen_ids = set()
    csv.field_size_limit(16 * 1024 * 1024)
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        missing_columns = REQUIRED_COLUMNS.difference(headers)
        if missing_columns or len(headers) != len(set(headers)):
            missing = ", ".join(sorted(missing_columns)) or "duplicate header"
            raise ValueError(f"Invalid header in {path.name}: {missing}")

        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row in {path.name} at line {reader.line_num}")

            source_record_id = row["cid"]
            if not source_record_id.strip():
                raise ValueError(f"Missing cid in {path.name} at line {reader.line_num}")
            identity_value = source_record_id.strip()
            if identity_value in seen_ids:
                raise ValueError(
                    f"Duplicate cid {identity_value!r} in {path.name} at line {reader.line_num}"
                )
            seen_ids.add(identity_value)

            if not row["name"].strip():
                raise ValueError(f"Missing name in {path.name} at line {reader.line_num}")
            if not row["city"].strip():
                raise ValueError(f"Missing city in {path.name} at line {reader.line_num}")
            if not row["address"].strip():
                raise ValueError(f"Missing address in {path.name} at line {reader.line_num}")

            detail_url = validate_url(row["source_url"], "source_url", path, reader.line_num)
            catalog_url = validate_url(row["first_page"], "first_page", path, reader.line_num)
            campus_name = row["campus_name"] if row["campus_name"].strip() else None
            records.append(
                {
                    "recordType": "serviceProvider",
                    "id": stable_id(category["key"], identity_value),
                    "source": SOURCE_NAME,
                    "sourceCategory": category["key"],
                    "sourceCategoryName": category["name"],
                    "name": row["name"],
                    "city": row["city"],
                    "citySub": row["city_sub"],
                    "addressRaw": row["address"],
                    "campusName": campus_name,
                    "sourceUrl": detail_url,
                    "sourceCatalogUrl": catalog_url,
                    "sourceFile": path.name,
                    "sourceRecordId": source_record_id,
                    "verificationStatus": "unverified",
                    "sourceObservedAt": None,
                    "addressSemanticStatus": "unverified",
                }
            )

    if not records:
        raise ValueError(f"No records in {path.name}")
    return records


def build(study_abroad_csv, exam_training_csv, output):
    input_paths = (study_abroad_csv, exam_training_csv)
    if output.resolve() in {path.resolve() for path in input_paths}:
        raise ValueError("Output path must not replace an input CSV")

    records_by_category = {
        category["key"]: read_category(path, category)
        for path, category in zip(input_paths, CATEGORIES)
    }
    records = [
        record
        for category in CATEGORIES
        for record in records_by_category[category["key"]]
    ]
    payload = {
        "$schema": "./service-providers.schema.json",
        "datasetId": DATASET_ID,
        "schemaVersion": SCHEMA_VERSION,
        "language": "zh-CN",
        "preparedOn": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "sourceRecordCounts": {
            "studyAbroad": len(records_by_category["studyAbroad"]),
            "examTraining": len(records_by_category["examTraining"]),
            "total": len(records),
        },
        "records": records,
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output.name}.", suffix=".tmp", dir=output.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return payload["sourceRecordCounts"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-abroad-csv", required=True, type=Path)
    parser.add_argument("--exam-training-csv", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        counts = build(args.study_abroad_csv, args.exam_training_csv, args.output)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Service-provider build failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(counts, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
