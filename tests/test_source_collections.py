import gzip
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build-source-collections.py"


def write_json(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")


def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SourceCollectionsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.source_root = self.root / "source"
        self.data_dir = self.root / "public" / "data"
        self.make_sources()

    def tearDown(self):
        self.temporary.cleanup()

    def make_sources(self):
        monmaster = self.source_root / "FR-MONMASTER"
        monmaster_rows = [
            {
                "record_id": "fr-monmaster-2026-1",
                "source_id": "fr-monmaster",
                "normalized": {"session": "2026", "institution_name": "Université A"},
                "values": ["2026", "Université A"],
                "provenance": {"source_url": "https://data.example.org/monmaster.csv"},
            },
        ]
        run_dir = monmaster / "run"
        write_jsonl(run_dir / "records.jsonl", monmaster_rows)
        raw_path = run_dir / "source.csv"
        raw_path.write_bytes(b"source snapshot")
        raw_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        write_json(monmaster / "dataset.json", {
            "id": "fr-monmaster", "title": "MonMaster", "sourceUrl": "https://data.example.org/monmaster",
            "snapshotDate": "2026-11-24", "recordCount": 1, "license": "Licence Ouverte 2.0", "runDirectory": "run",
        })
        write_json(run_dir / "quality-report.json", {
            "recordCount": 1, "wrong_jsonl_array_width_count": 0, "unique_record_id_count": 1,
            "jsonl_array_width": 2, "rawFile": "source.csv", "rawSha256": raw_hash,
            "observedAt": "2026-12-23T12:00:00Z",
        })
        write_json(run_dir / "field-dictionary.json", {"fields": [
            {"field": "Session", "ordinal": 1}, {"field": "Établissement", "ordinal": 2},
        ]})

        mesr = self.source_root / "FR-MESR-MAIN-HEI"
        mesr_rows = [{
            "record_id": "fr-mesr-v1", "source_id": "FR-MESR-MAIN-HEI",
            "normalized": {"name_fr": "Université A", "website": "https://univ.example.org", "telephone": "+33123456789"},
            "fields": {"Numéro de téléphone": "+33123456789"},
        }]
        mesr_hash = write_jsonl(mesr / "records.jsonl", mesr_rows)
        write_json(mesr / "dataset.json", {
            "source_id": "FR-MESR-MAIN-HEI", "record_count": 1, "field_count": 99,
            "records_file": "records.jsonl", "source_url": "https://data.example.org/mesr",
            "observed_at": "2026-12-23T12:00:00Z",
        })
        write_json(mesr / "quality-report.json", {
            "record_count": 1, "missing_required_ids": 0, "duplicate_source_ids": 0,
            "record_file_sha256": mesr_hash, "source_metadata_modified_at": "2025-02-26T13:10:40+00:00",
            "license_url": "https://license.example.org/lo-v2", "publisher": "French Ministry",
            "observed_at": "2026-12-23T12:00:00Z",
        })
        write_json(mesr / "field-dictionary.json", {"field_count": 99})

        cricos = self.source_root / "AU-CRICOS-BULK-2026"
        cricos_rows = [{
            "id": "au-cricos-institution-00001K", "source_id": "AU-CRICOS-BULK-2026",
            "record_type": "institution", "fields": {"Institution Name": " Example College ", "Phone": ""},
        }]
        cricos_hash = write_jsonl(cricos / "records.jsonl", cricos_rows)
        write_json(cricos / "quality-report.json", {
            "dataset_id": "au-cricos-bulk-2026", "license": {
                "title": "Creative Commons Attribution 2.5 Australia", "status": "metadata_verified_at_collection",
            },
            "source_url": "https://data.example.org/cricos", "observed_at": "2026-12-23T12:00:00Z",
            "publisher": "Australian Government",
            "records_sha256": cricos_hash, "combined_records": 1, "record_type_counts": {"institution": 1},
        })

    def run_builder(self):
        return subprocess.run(
            [sys.executable, SCRIPT, "--source-root", self.source_root, "--data-dir", self.data_dir],
            capture_output=True, text=True,
        )

    def test_builds_compressed_readable_snapshots_and_manifest(self):
        result = self.run_builder()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads((self.data_dir / "collections.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["recordCount"], 3)
        self.assertEqual([item["id"] for item in manifest["collections"]], [
            "fr-monmaster", "fr-mesr-main-hei", "au-cricos-bulk-2026",
        ])
        records_by_collection = {}
        for item in manifest["collections"]:
            file = self.data_dir / item["downloadUrl"].removeprefix("/data/")
            self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), item["sha256"])
            with gzip.open(file, "rt", encoding="utf-8") as stream:
                records_by_collection[item["id"]] = [json.loads(line) for line in stream]
        self.assertEqual(records_by_collection["fr-monmaster"][0]["fields"], {"Session": "2026", "Établissement": "Université A"})
        self.assertNotIn("sourceValues", records_by_collection["fr-monmaster"][0])
        dictionary_path = self.data_dir / "collections" / "fr-monmaster.fields.json"
        dictionary = json.loads(dictionary_path.read_text(encoding="utf-8"))
        self.assertEqual([field["name"] for field in dictionary["fields"]], ["Session", "Établissement"])
        mesr_record = records_by_collection["fr-mesr-main-hei"][0]
        mesr_collection = next(item for item in manifest["collections"] if item["id"] == "fr-mesr-main-hei")
        self.assertEqual(mesr_collection["snapshotDate"], "2026-12-23")
        self.assertEqual(mesr_collection["sourceMetadataModifiedAt"], "2025-02-26T13:10:40Z")
        self.assertNotIn("telephone", mesr_record["normalized"])
        self.assertNotIn("fields", mesr_record)
        cricos_record = records_by_collection["au-cricos-bulk-2026"][0]
        self.assertEqual(cricos_record["fields"], {"Institution Name": "Example College", "Phone": None})

    def test_rejects_input_hash_mismatch_without_publishing_manifest(self):
        quality_path = self.source_root / "FR-MONMASTER" / "run" / "quality-report.json"
        quality = json.loads(quality_path.read_text(encoding="utf-8"))
        quality["rawSha256"] = "0" * 64
        write_json(quality_path, quality)
        result = self.run_builder()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("hash differs", result.stderr)
        self.assertFalse((self.data_dir / "collections.json").exists())


if __name__ == "__main__":
    unittest.main()
