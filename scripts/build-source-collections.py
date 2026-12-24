#!/usr/bin/env python3
"""Build reviewed, machine-readable data releases from local source archives."""

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit


PROJECT = Path(__file__).resolve().parents[1]
MESR_PUBLIC_FIELDS = (
    "source_institution_id", "name_fr", "short_name", "acronym", "name_en",
    "institution_type_raw", "sector_raw", "website", "uai", "ror_id", "country",
    "region_raw", "department_raw", "city_raw", "legal_status_raw",
)
CRICOS_RECORD_TYPES = {
    "institution": "institution",
    "course": "course",
    "location": "location",
    "course_location": "courseLocation",
}


class CollectionError(ValueError):
    """An archived source snapshot failed its publication checks."""


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        raise CollectionError(f"Cannot read {path.name}: {error}") from error


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def rows(path):
    try:
        with path.open(encoding="utf-8-sig") as source:
            for line_number, line in enumerate(source, 1):
                if not line.strip():
                    raise CollectionError(f"Blank JSONL line in {path.name} at line {line_number}")
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as error:
                    raise CollectionError(f"Invalid JSONL in {path.name} at line {line_number}") from error
                if not isinstance(record, dict):
                    raise CollectionError(f"JSONL record in {path.name} at line {line_number} is not an object")
                yield record
    except OSError as error:
        raise CollectionError(f"Cannot read {path.name}: {error}") from error


def scalar(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, (int, float, bool)):
        return value
    raise CollectionError("Published record fields must contain scalar values only")


def safe_http_url(value, label):
    if not isinstance(value, str):
        raise CollectionError(f"{label} must be an HTTP(S) URL")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise CollectionError(f"{label} must be an HTTP(S) URL")
    return value


def iso_datetime(value, label):
    if not isinstance(value, str):
        raise CollectionError(f"{label} must be a timestamp")
    normalized = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as error:
        raise CollectionError(f"{label} must be a valid timestamp") from error
    if parsed.tzinfo is None:
        raise CollectionError(f"{label} must include a timezone")
    return parsed.isoformat(timespec="seconds").replace("+00:00", "Z")


def clean_monmaster(source_root):
    folder = source_root / "FR-MONMASTER"
    dataset = read_json(folder / "dataset.json")
    run_name = dataset.get("runDirectory")
    if not isinstance(run_name, str) or Path(run_name).name != run_name:
        raise CollectionError("MonMaster dataset does not identify a safe active run directory")
    run_folder = folder / run_name
    quality = read_json(run_folder / "quality-report.json")
    dictionary = read_json(run_folder / "field-dictionary.json")
    input_path = run_folder / "records.jsonl"
    raw_path = run_folder / quality.get("rawFile", "")
    expected_count = dataset.get("recordCount")
    fields = dictionary.get("fields")
    if not isinstance(fields, list) or len(fields) != quality.get("jsonl_array_width"):
        raise CollectionError("MonMaster field dictionary width differs from its quality report")
    fields = sorted(fields, key=lambda field: field.get("ordinal", 0))
    ordinals = [field.get("ordinal") for field in fields]
    labels = [field.get("field") for field in fields]
    if ordinals != list(range(1, len(fields) + 1)) or len(labels) != len(set(labels)) or any(not label for label in labels):
        raise CollectionError("MonMaster field labels or ordinals are invalid")
    if (
        dataset.get("id") != "fr-monmaster" or dataset.get("license") != "Licence Ouverte 2.0"
        or quality.get("recordCount") != expected_count or quality.get("wrong_jsonl_array_width_count") != 0
        or quality.get("unique_record_id_count") != expected_count
        or quality.get("jsonl_array_width") != len(fields)
    ):
        raise CollectionError("MonMaster archived quality checks do not pass")
    if digest(raw_path) != quality.get("rawSha256"):
        raise CollectionError("MonMaster source CSV hash differs from its archived quality report")

    source_url = safe_http_url(dataset.get("sourceUrl"), "MonMaster source URL")
    observed_at = iso_datetime(quality.get("observedAt"), "MonMaster observedAt")
    seen_ids = set()
    count = 0
    for record in rows(input_path):
        record_id = record.get("record_id")
        values = record.get("values")
        normalized = record.get("normalized")
        if not isinstance(record_id, str) or not record_id.strip() or record_id in seen_ids:
            raise CollectionError("MonMaster record IDs must be present and unique")
        if not isinstance(values, list) or len(values) != len(labels) or not isinstance(normalized, dict):
            raise CollectionError("MonMaster record fields do not match the reviewed dictionary")
        if record.get("source_id") != dataset["id"]:
            raise CollectionError("MonMaster record source ID differs from its dataset")
        per_record_source = safe_http_url(record.get("provenance", {}).get("source_url"), "MonMaster record source URL")
        seen_ids.add(record_id)
        count += 1
        yield {
            "id": record_id,
            "recordType": "masterApplicationOutcomeStatistics",
            "sourceId": "FR-MONMASTER",
            "sourceUrl": per_record_source,
            "observedAt": observed_at,
            "snapshotDate": dataset["snapshotDate"],
            "normalized": {key: scalar(value) for key, value in normalized.items()},
            "fields": {label: scalar(value) for label, value in zip(labels, values, strict=True)},
        }
    if count != expected_count:
        raise CollectionError(f"MonMaster expected {expected_count} rows, found {count}")


def clean_mesr(source_root):
    folder = source_root / "FR-MESR-MAIN-HEI"
    dataset = read_json(folder / "dataset.json")
    quality = read_json(folder / "quality-report.json")
    dictionary = read_json(folder / "field-dictionary.json")
    input_path = folder / dataset["records_file"]
    expected_count = dataset.get("record_count")
    if (
        dataset.get("source_id") != "FR-MESR-MAIN-HEI"
        or quality.get("record_count") != expected_count
        or quality.get("missing_required_ids") != 0
        or quality.get("duplicate_source_ids") != 0
        or dictionary.get("field_count") != dataset.get("field_count")
        or digest(input_path) != quality.get("record_file_sha256")
    ):
        raise CollectionError("French MESR archived quality checks do not pass")
    source_url = safe_http_url(dataset.get("source_url"), "French MESR source URL")
    observed_at = iso_datetime(dataset.get("observed_at"), "French MESR observed_at")
    seen_ids = set()
    count = 0
    for record in rows(input_path):
        record_id = record.get("record_id")
        normalized = record.get("normalized")
        if not isinstance(record_id, str) or not record_id.strip() or record_id in seen_ids:
            raise CollectionError("French MESR record IDs must be present and unique")
        if record.get("source_id") != dataset["source_id"] or not isinstance(normalized, dict):
            raise CollectionError("French MESR record source or normalized values are invalid")
        name = normalized.get("name_fr")
        if not isinstance(name, str) or not name.strip():
            raise CollectionError("French MESR institution name is missing")
        seen_ids.add(record_id)
        count += 1
        yield {
            "id": record_id,
            "recordType": "higherEducationInstitution",
            "sourceId": "FR-MESR-MAIN-HEI",
            "sourceUrl": source_url,
            "observedAt": observed_at,
            "normalized": {key: scalar(normalized.get(key)) for key in MESR_PUBLIC_FIELDS},
        }
    if count != expected_count:
        raise CollectionError(f"French MESR expected {expected_count} rows, found {count}")


def clean_cricos(source_root):
    folder = source_root / "AU-CRICOS-BULK-2026"
    quality = read_json(folder / "quality-report.json")
    input_path = folder / "records.jsonl"
    counts_expected = quality.get("record_type_counts")
    if (
        quality.get("dataset_id") != "au-cricos-bulk-2026"
        or quality.get("license", {}).get("title") != "Creative Commons Attribution 2.5 Australia"
        or quality.get("license", {}).get("status") != "metadata_verified_at_collection"
        or digest(input_path) != quality.get("records_sha256")
    ):
        raise CollectionError("CRICOS archived quality or license checks do not pass")
    source_url = safe_http_url(quality.get("source_url"), "CRICOS source URL")
    observed_at = iso_datetime(quality.get("observed_at"), "CRICOS observed_at")
    seen_ids = set()
    counts = Counter()
    for record in rows(input_path):
        record_id = record.get("id")
        record_type = record.get("record_type")
        fields = record.get("fields")
        if not isinstance(record_id, str) or not record_id.strip() or record_id in seen_ids:
            raise CollectionError("CRICOS record IDs must be present and unique")
        if record.get("source_id") != "AU-CRICOS-BULK-2026" or record_type not in CRICOS_RECORD_TYPES:
            raise CollectionError("CRICOS record source or record type is invalid")
        if not isinstance(fields, dict):
            raise CollectionError("CRICOS record fields must be an object")
        seen_ids.add(record_id)
        counts[record_type] += 1
        yield {
            "id": record_id,
            "recordType": CRICOS_RECORD_TYPES[record_type],
            "sourceId": "AU-CRICOS-BULK-2026",
            "sourceUrl": source_url,
            "observedAt": observed_at,
            "snapshotDate": "2026-12-01",
            "fields": {key: scalar(value) for key, value in fields.items()},
        }
    if dict(counts) != counts_expected or sum(counts.values()) != quality.get("combined_records"):
        raise CollectionError("CRICOS record type counts do not match its archived quality report")


def collection_specs(source_root):
    monmaster_dataset = read_json(source_root / "FR-MONMASTER" / "dataset.json")
    monmaster_quality = read_json(source_root / "FR-MONMASTER" / monmaster_dataset["runDirectory"] / "quality-report.json")
    mesr_dataset = read_json(source_root / "FR-MESR-MAIN-HEI" / "dataset.json")
    mesr_quality = read_json(source_root / "FR-MESR-MAIN-HEI" / "quality-report.json")
    cricos_quality = read_json(source_root / "AU-CRICOS-BULK-2026" / "quality-report.json")
    return [
        {
            "id": "fr-monmaster",
            "sourceId": "FR-MONMASTER",
            "title": "法国 MonMaster 硕士申请与录取统计",
            "publisher": "Ministère de l’Enseignement supérieur et de la Recherche / data.gouv.fr",
            "sourceUrl": safe_http_url(monmaster_dataset["sourceUrl"], "MonMaster source URL"),
            "license": {"name": "Licence Ouverte 2.0", "url": "https://www.etalab.gouv.fr/licence-ouverte-open-licence/"},
            "attribution": "来源：法国高等教育与研究部 / data.gouv.fr。依据 Licence Ouverte 2.0 发布。",
            "modificationNote": "将官方 145 列值按字段字典展开为字段名与原始值对应的 fields 对象，空字符串转为 JSON null，常用检索字段另列在 normalized 中。",
            "scopeNote": "涵盖 2024、2025、2026 年申请与院校答复统计，每行对应一个申请项目统计单元。",
            "snapshotDate": monmaster_dataset["snapshotDate"],
            "observedAt": iso_datetime(monmaster_quality["observedAt"], "MonMaster observedAt"),
            "recordCount": monmaster_dataset["recordCount"],
            "recordTypes": {"masterApplicationOutcomeStatistics": monmaster_dataset["recordCount"]},
            "publishedFieldCount": len(read_json(source_root / "FR-MONMASTER" / monmaster_dataset["runDirectory"] / "field-dictionary.json")["fields"]),
            "downloadPath": "collections/fr-monmaster.jsonl.gz",
            "fieldDictionaryPath": "collections/fr-monmaster.fields.json",
            "fieldDictionary": {
                "schemaVersion": 1,
                "id": "fr-monmaster",
                "sourceId": "FR-MONMASTER",
                "valueProperty": "fields",
                "alignment": "fields[name] contains the value from the matching official source column; ordinals start at 1",
                "fields": [
                    {"ordinal": item["ordinal"], "name": item["field"]}
                    for item in sorted(
                        read_json(source_root / "FR-MONMASTER" / monmaster_dataset["runDirectory"] / "field-dictionary.json")["fields"],
                        key=lambda item: item["ordinal"],
                    )
                ],
            },
            "records": clean_monmaster(source_root),
        },
        {
            "id": "fr-mesr-main-hei",
            "sourceId": "FR-MESR-MAIN-HEI",
            "title": "法国高等教育主办院校目录",
            "publisher": quality_publisher(mesr_quality),
            "sourceUrl": safe_http_url(mesr_dataset["source_url"], "French MESR source URL"),
            "license": {"name": "Licence Ouverte v2.0 (Etalab)", "url": safe_http_url(mesr_quality["license_url"], "French MESR license URL")},
            "attribution": "来源：法国高等教育、研究与空间部。依据 Licence Ouverte v2.0 (Etalab) 发布。",
            "modificationNote": "保留来源清单的标准化机构字段，排除未经必要性审查的原始字段与机构电话。空字符串转为 JSON null。",
            "scopeNote": "本批包含 245 所主办高校，来源说明排除实验性公立机构及其组成院校。原目录元数据修改于 2025-02-26。",
            "snapshotDate": iso_datetime(mesr_quality["observed_at"], "French MESR observed_at").split("T", 1)[0],
            "sourceMetadataModifiedAt": iso_datetime(
                mesr_quality["source_metadata_modified_at"], "French MESR source_metadata_modified_at",
            ),
            "observedAt": iso_datetime(mesr_quality["observed_at"], "French MESR observed_at"),
            "recordCount": mesr_dataset["record_count"],
            "recordTypes": {"higherEducationInstitution": mesr_dataset["record_count"]},
            "publishedFieldCount": len(MESR_PUBLIC_FIELDS),
            "downloadPath": "collections/fr-mesr-main-hei.jsonl.gz",
            "records": clean_mesr(source_root),
        },
        {
            "id": "au-cricos-bulk-2026",
            "sourceId": "AU-CRICOS-BULK-2026",
            "title": "澳大利亚 CRICOS 院校、课程与地点快照",
            "publisher": cricos_quality["publisher"],
            "sourceUrl": safe_http_url(cricos_quality["source_url"], "CRICOS source URL"),
            "license": {"name": "Creative Commons Attribution 2.5 Australia", "url": "https://creativecommons.org/licenses/by/2.5/au/"},
            "attribution": "来源：Australian Government Department of Education via data.gov.au。依据 CC BY 2.5 Australia 发布。",
            "modificationNote": "将官方四张表合并为 JSON Lines，保留来源字段名和原始值，空字符串转为 JSON null。",
            "scopeNote": "这是 2026-12-01 官方 ZIP 快照，包含院校、课程、地点与课程地点关系，不代表实时 CRICOS 状态。",
            "snapshotDate": "2026-12-01",
            "observedAt": iso_datetime(cricos_quality["observed_at"], "CRICOS observed_at"),
            "recordCount": cricos_quality["combined_records"],
            "recordTypes": {CRICOS_RECORD_TYPES[key]: value for key, value in cricos_quality["record_type_counts"].items()},
            "publishedFieldCount": None,
            "downloadPath": "collections/au-cricos-bulk-2026.jsonl.gz",
            "records": clean_cricos(source_root),
        },
    ]


def quality_publisher(quality):
    publisher = quality.get("publisher")
    if not isinstance(publisher, str) or not publisher.strip():
        raise CollectionError("French MESR publisher is missing")
    return publisher


def write_gzip_jsonl(records, destination, expected_count):
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    count = 0
    raw_bytes = 0
    try:
        with temporary.open("wb") as raw_file:
            with gzip.GzipFile(fileobj=raw_file, mode="wb", filename="", mtime=0) as compressed:
                for record in records:
                    encoded = (json.dumps(record, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
                    compressed.write(encoded)
                    raw_bytes += len(encoded)
                    count += 1
        if count != expected_count:
            raise CollectionError(f"Expected {expected_count} output records, wrote {count}")
        return temporary, count, raw_bytes, digest(temporary)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def write_json(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(serialized, encoding="utf-8")
    os.replace(temporary, path)


def build(source_root, data_dir):
    source_root = source_root.resolve(strict=True)
    data_dir = data_dir.resolve()
    specs = collection_specs(source_root)
    pending = []
    publications = []
    try:
        for spec in specs:
            temp_path, count, raw_bytes, checksum = write_gzip_jsonl(
                spec.pop("records"), data_dir / spec["downloadPath"], spec["recordCount"],
            )
            pending.append((temp_path, data_dir / spec["downloadPath"]))
            spec["downloadUrl"] = "/data/" + spec.pop("downloadPath").replace("\\", "/")
            field_dictionary = spec.pop("fieldDictionary", None)
            if field_dictionary is not None:
                dictionary_path = data_dir / spec.pop("fieldDictionaryPath")
                write_json(dictionary_path, field_dictionary)
                dictionary_sha256 = digest(dictionary_path)
                spec["fieldDictionaryUrl"] = "/data/" + str(dictionary_path.relative_to(data_dir)).replace("\\", "/")
                spec["fieldDictionarySha256"] = dictionary_sha256
            spec["format"] = "JSON Lines UTF-8，gzip 压缩"
            spec["downloadBytes"] = temp_path.stat().st_size
            spec["uncompressedBytes"] = raw_bytes
            spec["sha256"] = checksum
            spec["recordSchemaUrl"] = "/data/collections/source-record.schema.json"
            publications.append(spec)
        manifest = {
            "$schema": "/data/collections.schema.json",
            "schemaVersion": 1,
            "scope": "licensed-public-data-snapshots",
            "preparedOn": datetime.now().astimezone().date().isoformat(),
            "recordCount": sum(collection["recordCount"] for collection in publications),
            "collections": publications,
        }
        manifest_path = data_dir / "collections.json"
        manifest_temp = manifest_path.with_name(f".{manifest_path.name}.tmp")
        manifest_temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        for temporary, destination in pending:
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.replace(temporary, destination)
        os.replace(manifest_temp, manifest_path)
    finally:
        for temporary, _ in pending:
            temporary.unlink(missing_ok=True)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--data-dir", type=Path, default=PROJECT / "public" / "data")
    arguments = parser.parse_args()
    try:
        manifest = build(arguments.source_root, arguments.data_dir)
    except (CollectionError, OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
        print(f"Public collection build failed: {error}", file=sys.stderr)
        return 1
    summary = {
        "manifest": str((arguments.data_dir / "collections.json").resolve()),
        "recordCount": manifest["recordCount"],
        "collections": [
            {"id": item["id"], "recordCount": item["recordCount"], "downloadBytes": item["downloadBytes"], "sha256": item["sha256"]}
            for item in manifest["collections"]
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
