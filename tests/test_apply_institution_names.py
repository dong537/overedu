import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "apply-institution-names.py"
SPEC = importlib.util.spec_from_file_location("apply_institution_names", SCRIPT)
apply_institution_names = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(apply_institution_names)


class ApplyInstitutionNamesTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.database = sqlite3.connect(Path(self.temporary.name) / "catalog.sqlite")
        self.database.execute("""
            CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT
        """)
        self.database.executescript("""
            CREATE TABLE records (
              sequence INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, legacy_id TEXT NOT NULL,
              type TEXT NOT NULL, source TEXT NOT NULL, region TEXT, facet TEXT,
              search_text TEXT NOT NULL, summary TEXT NOT NULL CHECK (json_valid(summary))
            ) STRICT;
            CREATE TABLE record_details (
              id TEXT PRIMARY KEY REFERENCES records(id),
              detail TEXT NOT NULL CHECK (json_valid(detail))
            ) STRICT;
            INSERT INTO metadata VALUES ('datasetId', '"international-education-public-catalog"');
            INSERT INTO records VALUES (
              1, 'institution-111111111111111111111111', 'institution-111111111111111111111111',
              'institution', 'Reviewed school source', 'Australia', NULL,
              'test university the example university',
              '{"id":"institution-111111111111111111111111","recordType":"institution","name":"The Example University","nameEnRaw":"The Example University","source":"Reviewed school source"}'
            );
            INSERT INTO record_details VALUES (
              'institution-111111111111111111111111',
              '{"id":"institution-111111111111111111111111","recordType":"institution","name":"The Example University","nameEnRaw":"The Example University","source":"Reviewed school source"}'
            );
        """)
        self.database.executescript("""
            CREATE VIRTUAL TABLE record_search USING fts5(search_text, content='records', content_rowid='sequence', tokenize='trigram');
            INSERT INTO record_search(record_search) VALUES ('rebuild');
        """)

    def tearDown(self):
        self.database.close()
        self.temporary.cleanup()

    def test_adds_names_to_summaries_details_and_search(self):
        mapping = {
            "institution-111111111111111111111111": {
                "originalName": "The Example University",
                "nameZh": "示例大学",
                "nameZhStatus": "reference",
                "nameZhMethod": "reviewed-reference-translation",
                "nameEn": "The Example University",
                "nameEnStatus": "source",
                "nameEnMethod": "catalog-field",
            },
        }

        self.assertEqual(apply_institution_names.apply_names(self.database, mapping), 1)
        summary = json.loads(self.database.execute("SELECT summary FROM records").fetchone()[0])
        detail = json.loads(self.database.execute("SELECT detail FROM record_details").fetchone()[0])
        search = self.database.execute("SELECT search_text FROM records").fetchone()[0]

        self.assertEqual(summary["nameZh"], "示例大学")
        self.assertEqual(detail["nameEn"], "The Example University")
        self.assertIn("示例大学", search)
        self.assertEqual(self.database.execute("SELECT count(*) FROM record_search WHERE record_search MATCH '示例大学'").fetchone(), (1,))

        apply_institution_names.apply_names(self.database, mapping)
        self.assertEqual(self.database.execute("SELECT search_text FROM records").fetchone()[0].count("示例大学"), 1)

    def test_rejects_mappings_with_a_wrong_original_name(self):
        mapping = {
            "institution-111111111111111111111111": {
                "originalName": "Wrong School",
                "nameZh": "错误校名",
                "nameZhStatus": "reference",
                "nameEn": "Wrong School",
                "nameEnStatus": "source",
            },
        }

        with self.assertRaisesRegex(ValueError, "Original name changed"):
            apply_institution_names.apply_names(self.database, mapping)

    def test_rejects_name_without_chinese_or_provenance(self):
        with self.assertRaisesRegex(ValueError, "Invalid nameZh"):
            apply_institution_names.name_fields({
                "originalName": "Example University",
                "nameZh": "Example University",
                "nameZhStatus": "unknown",
                "nameEn": "Example University",
                "nameEnStatus": "source",
            })


if __name__ == "__main__":
    unittest.main()
