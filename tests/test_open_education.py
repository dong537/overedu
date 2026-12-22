import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build-open-education.py"
DATA = ROOT / "public" / "data" / "open-education.json"
ERASMUS_RECORDS = "erasmus_mundus_catalogue.jsonl"
EUROPE_RECORDS = "country-pages.jsonl"


class OpenEducationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(DATA.read_text(encoding="utf-8"))
        cls.erasmus, cls.europe = cls.payload["datasets"]

    def test_published_snapshot_uses_reviewed_fields_and_preserves_source_values(self):
        self.assertEqual(self.payload["schemaVersion"], 1)
        self.assertEqual([self.erasmus["id"], self.europe["id"]], ["erasmus-mundus", "study-in-europe"])
        self.assertEqual(len(self.erasmus["records"]), 200)
        self.assertEqual(len(self.europe["records"]), 33)

        common_keys = {"id", "name", "sourceUrl", "observedAt", "observedAtBasis", "sourceUpdatedOn"}
        for dataset, extra_key in [(self.erasmus, "websiteUrl"), (self.europe, "portalLink")]:
            self.assertEqual(dataset["license"]["name"], "CC BY 4.0")
            self.assertEqual(dataset["license"]["noticeUrl"], "https://commission.europa.eu/legal-notice_en")
            self.assertTrue(dataset["attribution"] and dataset["modificationNote"] and dataset["coverageNote"])
            records = dataset["records"]
            self.assertEqual(len({record["id"] for record in records}), len(records))
            self.assertEqual(len({record["sourceUrl"] for record in records}), len(records))
            for record in records:
                self.assertEqual(set(record), common_keys | {extra_key})
                self.assertTrue(record["name"].strip())
                observed = datetime.fromisoformat(record["observedAt"].replace("Z", "+00:00"))
                self.assertIsNotNone(observed.utcoffset())
                if dataset is self.erasmus:
                    self.assertIn(record["id"], urlsplit(record["sourceUrl"]).path.split("/", 1)[-1])
                    self.assertIsNone(record["sourceUpdatedOn"])
                else:
                    self.assertEqual(record["sourceUrl"].rsplit("/", 1)[1], record["id"].split(":", 1)[1])
                    self.assertEqual(date.fromisoformat(record["sourceUpdatedOn"]).isoformat(), record["sourceUpdatedOn"])
                    self.assertEqual(record["observedAtBasis"], "requestTime")

        bases = [record["observedAtBasis"] for record in self.erasmus["records"]]
        self.assertEqual(bases.count("savedResponseFileTime"), 20)
        self.assertEqual(bases.count("requestTime"), 180)
        self.assertEqual(sum(record["portalLink"] is not None for record in self.europe["records"]), 31)
        self.assertIsNone(next(record for record in self.europe["records"] if record["id"].endswith(":belgium"))["portalLink"])

    def test_export_rejects_inconsistent_archived_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            erasmus_dir = root / "Erasmus-Mundus"
            europe_dir = root / "48-study-in-europe"
            erasmus_dir.mkdir()
            europe_dir.mkdir()
            output = root / "public.json"
            program = self.erasmus["records"][0]
            country = next(record for record in self.europe["records"] if record["portalLink"] is None)
            erasmus_row = {
                "project_id": program["id"], "project_name": program["name"],
                "official_project_url": program["sourceUrl"], "project_website_url": program["websiteUrl"],
                "accessed_at_utc": program["observedAt"], "record_type": "erasmus_mundus_joint_master",
                "source_catalogue_url": self.erasmus["sourceUrl"], "source_publisher": self.erasmus["publisher"],
                "http_status": 200, "source_page": 1, "source_card_position": 1,
                "access_time_basis": "saved_response_file_utc_mtime",
                "source_original_file": "internal-only.html",
            }
            country_row = {
                "id": country["id"], "country_name": country["name"], "official_page_url": country["sourceUrl"],
                "source_accessed_at_utc": country["observedAt"], "source_last_updated_on": country["sourceUpdatedOn"],
                "source_index_url": self.europe["sourceUrl"], "source_http_status": 200, "education_portal_link": None,
                "source_original_file": "internal-only.html",
            }
            erasmus_manifest = {
                "catalogue_heading_total": 1, "records_extracted": 1, "unique_project_ids": 1,
                "legal_notice_url": self.erasmus["license"]["noticeUrl"], "reuse_notice_observed": True,
                "page_counts": [{"page": 1, "http_status": 200, "records": 1}],
            }
            country_manifest = {
                "index_country_count": 1, "detail_pages_http_200": 1, "unique_ids": 1,
                "unique_page_urls": 1, "unique_country_names": 1, "records_with_referenced_education_portal": 0,
                "reuse_terms_url": self.europe["license"]["noticeUrl"], "reuse_terms": "CC BY 4.0",
            }

            def write_fixture(folder, records_file, *rows):
                serialized = "".join(json.dumps(row) + "\n" for row in rows).encode("utf-8")
                (folder / records_file).write_bytes(serialized)
                return hashlib.sha256(serialized).hexdigest()

            def write_erasmus_manifest(checksum):
                erasmus_manifest["files"] = [{"path": ERASMUS_RECORDS, "sha256": checksum}]
                (erasmus_dir / "manifest.json").write_text(json.dumps(erasmus_manifest), encoding="utf-8")

            def write_country_manifest(checksum):
                country_manifest["output_sha256"] = {EUROPE_RECORDS: checksum}
                (europe_dir / "country-pages.json").write_text(json.dumps(country_manifest), encoding="utf-8")

            erasmus_checksum = write_fixture(erasmus_dir, ERASMUS_RECORDS, erasmus_row)
            write_erasmus_manifest(erasmus_checksum)
            write_country_manifest(write_fixture(europe_dir, EUROPE_RECORDS, country_row))
            command = [sys.executable, SCRIPT, "--source-root", root, "--output", output]
            subprocess.run(command, check=True, capture_output=True)
            published = output.read_bytes()
            datasets = json.loads(published)["datasets"]
            self.assertEqual(datasets[0]["records"], [program])
            self.assertEqual(datasets[1]["records"], [country])

            def assert_rejected(reason):
                result = subprocess.run(command, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)
                self.assertEqual(output.read_bytes(), published)

            with self.subTest("manifest lists a page absent from the archive"):
                erasmus_manifest["page_counts"].append({"page": 2, "http_status": 200, "records": 0})
                write_erasmus_manifest(erasmus_checksum)
                assert_rejected(b"catalogue pages do not match")
                erasmus_manifest["page_counts"].pop()
                write_erasmus_manifest(erasmus_checksum)

            with self.subTest("two country profiles have the same name"):
                duplicate_name = {
                    **country_row,
                    "id": "ec-study-in-europe:example",
                    "official_page_url": f'{self.europe["sourceUrl"]}/example',
                }
                two_countries = write_fixture(europe_dir, EUROPE_RECORDS, country_row, duplicate_name)
                count_fields = ("index_country_count", "detail_pages_http_200", "unique_ids", "unique_page_urls")
                country_manifest.update(dict.fromkeys(count_fields, 2))
                write_country_manifest(two_countries)
                assert_rejected(b"country names or portal coverage differ")
                country_manifest.update(dict.fromkeys(count_fields, 1))
                write_country_manifest(write_fixture(europe_dir, EUROPE_RECORDS, country_row))

            erasmus_row["official_project_url"] += "1"
            checksum = write_fixture(erasmus_dir, ERASMUS_RECORDS, erasmus_row)
            assert_rejected(b"archived manifest")

            write_erasmus_manifest(checksum)
            assert_rejected(b"does not identify project")


if __name__ == "__main__":
    unittest.main()
