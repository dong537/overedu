import importlib.util
import json
import sqlite3
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "append-verified-institutions.py"
SPEC = importlib.util.spec_from_file_location("append_verified_institutions", SCRIPT)
append_verified_institutions = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(append_verified_institutions)


class AppendVerifiedInstitutionsTest(unittest.TestCase):
    def setUp(self):
        self.database = sqlite3.connect(":memory:")
        self.database.executescript("""
            CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
            CREATE TABLE records (
              sequence INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, legacy_id TEXT NOT NULL,
              type TEXT NOT NULL, source TEXT NOT NULL, region TEXT, facet TEXT,
              search_text TEXT NOT NULL, summary TEXT NOT NULL CHECK (json_valid(summary))
            ) STRICT;
            CREATE TABLE record_details (
              id TEXT PRIMARY KEY REFERENCES records(id),
              detail TEXT NOT NULL CHECK (json_valid(detail))
            ) STRICT;
            CREATE VIRTUAL TABLE record_search USING fts5(search_text, content='records', content_rowid='sequence', tokenize='trigram');
        """)
        metadata = {
            "datasetId": "international-education-public-catalog",
            "counts": {"all": 1, "institution": 1, "ranking": 0, "program": 0, "jointEducation": 0},
            "sourceCounts": {"institution": {}, "ranking": {}, "program": {}, "jointEducation": {}},
            "filtersByType": {
                kind: {"source": [], "region": [], "facet": []}
                for kind in ("all", "institution", "ranking", "program", "jointEducation")
            },
        }
        self.database.executemany(
            "INSERT INTO metadata VALUES (?, ?)",
            ((name, json.dumps(value)) for name, value in metadata.items()),
        )

    def tearDown(self):
        self.database.close()

    def test_appends_verified_record_and_updates_search_and_filters(self):
        records = append_verified_institutions.validate_records({
            "schemaVersion": 1,
            "records": [{
                "id": "institution-111111111111111111111111",
                "recordType": "institution",
                "name": "Massachusetts Institute of Technology",
                "nameZh": "麻省理工学院",
                "nameZhStatus": "reference",
                "nameZhMethod": "manual-reference-translation",
                "nameEn": "Massachusetts Institute of Technology",
                "nameEnStatus": "source",
                "nameEnMethod": "official-institution-website",
                "country": "美国",
                "source": "院校官网",
                "sourceUrl": "https://web.mit.edu/",
                "website": "https://web.mit.edu/",
                "aliases": ["MIT"],
            }],
        })

        self.assertEqual(append_verified_institutions.append_records(self.database, records), 1)
        summary = json.loads(self.database.execute("SELECT summary FROM records").fetchone()[0])
        self.assertEqual(summary["aliases"], "MIT")
        self.assertEqual(self.database.execute(
            "SELECT count(*) FROM record_search WHERE record_search MATCH 'mit'"
        ).fetchone(), (1,))
        counts = json.loads(self.database.execute(
            "SELECT value FROM metadata WHERE name = 'counts'"
        ).fetchone()[0])
        filters = json.loads(self.database.execute(
            "SELECT value FROM metadata WHERE name = 'filtersByType'"
        ).fetchone()[0])
        self.assertEqual(counts["institution"], 2)
        self.assertIn("美国", filters["institution"]["region"])

    def test_rejects_duplicate_verified_ids(self):
        record = {
            "id": "institution-111111111111111111111111",
            "recordType": "institution",
            "name": "Example University",
            "nameZh": "示例大学",
            "nameZhStatus": "reference",
            "nameZhMethod": "manual-reference-translation",
            "nameEn": "Example University",
            "nameEnStatus": "source",
            "nameEnMethod": "official-institution-website",
            "country": "美国",
            "source": "院校官网",
            "sourceUrl": "https://example.edu/",
            "website": "https://example.edu/",
        }
        records = [record, dict(record)]
        with self.assertRaisesRegex(ValueError, "must be unique"):
            append_verified_institutions.validate_records({"schemaVersion": 1, "records": records})


if __name__ == "__main__":
    unittest.main()
