import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "publish-catalog.py"
SPEC = importlib.util.spec_from_file_location("publish_catalog", SCRIPT)
publish_catalog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(publish_catalog)


def add_private_row(database, sequence, record_id, legacy_id, record_type, source, detail):
    region, facet = publish_catalog.dimension_values(record_type, detail)
    database.execute(
        "INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (sequence, record_id, legacy_id, record_type, source, region, facet, "private source text", "{}"),
    )
    database.execute("INSERT INTO record_details VALUES (?, ?)", (record_id, json.dumps(detail)))


class PublishCatalogTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.source = self.root / "private.sqlite"
        self.rules_path = self.root / "reviewed-rules.json"
        self.output = self.root / "public.sqlite"
        database = sqlite3.connect(self.source)
        database.executescript(publish_catalog.PUBLIC_SCHEMA)
        database.execute("CREATE TABLE private_only (secret TEXT)")
        database.execute("INSERT INTO metadata VALUES (?, ?)", ("datasetId", json.dumps("international-education-private-catalog")))
        database.execute("INSERT INTO metadata VALUES (?, ?)", ("schemaVersion", json.dumps(2)))
        database.execute("INSERT INTO private_only VALUES (?)", ("sensitive source data",))
        add_private_row(database, 1, "institution-111111111111111111111111", "institution-111111111111", "institution", "Reviewed school source", {
            "id": "institution-111111111111111111111111", "recordType": "institution",
            "name": "Sample University", "source": "Reviewed school source",
            "sourceUrl": "https://schools.example.org/records/1", "sourceUrlScope": "individual_record",
            "country": "Exampleland", "email": "person@example.org", "legalRep": "Person A",
        })
        add_private_row(database, 2, "institution-222222222222222222222222", "institution-222222222222", "institution", "Reviewed school source", {
            "id": "institution-222222222222222222222222", "recordType": "institution",
            "name": "Directory-linked University", "source": "Reviewed school source",
            "sourceUrl": "https://schools.example.org/directory", "sourceUrlScope": "institution_catalog",
            "country": "Exampleland",
        })
        add_private_row(database, 3, "institution-333333333333333333333333", "institution-333333333333", "institution", "Reviewed school source", {
            "id": "institution-333333333333333333333333", "recordType": "institution",
            "name": "Host-mismatched School", "source": "Reviewed school source",
            "sourceUrl": "https://schools.example.org.evil.test/record", "sourceUrlScope": "individual_record",
            "country": "Otherland",
        })
        add_private_row(database, 4, "institution-444444444444444444444444", "institution-444444444444", "institution", "Unreviewed source", {
            "id": "institution-444444444444444444444444", "recordType": "institution",
            "name": "Unreviewed School", "source": "Unreviewed source",
            "sourceUrl": "https://unreviewed.example.net/record", "country": "Elsewhere",
        })
        add_private_row(database, 5, "ranking-555555555555555555555555", "ranking-555555555555", "ranking", "Reviewed ranking source", {
            "id": "ranking-555555555555555555555555", "recordType": "ranking",
            "name": " ", "source": "Reviewed ranking source",
            "sourceUrl": "https://rankings.example.com/2026/item", "board": "Global Board",
        })
        database.commit()
        database.close()
        self.rules = {
            "version": 1,
            "rules": [
                {
                    "recordType": "institution", "source": "Reviewed school source",
                    "host": "schools.example.org", "reviewBasis": "Reviewed public record attribution policy",
                    "fields": ["name", "sourceUrl", "country"],
                },
                {
                    "recordType": "ranking", "source": "Reviewed ranking source",
                    "host": "rankings.example.com", "reviewBasis": "Reviewed public ranking attribution policy",
                    "fields": ["name", "sourceUrl", "board"],
                },
            ],
        }
        self.write_rules(self.rules)

    def tearDown(self):
        self.temporary.cleanup()

    def write_rules(self, rules):
        self.rules_path.write_text(json.dumps(rules), encoding="utf-8")

    def test_publishes_only_reviewed_matching_public_fields(self):
        report = publish_catalog.build_projection(self.source, self.output, publish_catalog.load_rules(self.rules_path))
        self.assertEqual(report["datasetId"], "international-education-public-catalog")
        self.assertEqual(report["published"], 1)
        self.assertEqual(report["skipped"], {
            "catalog_scope": 1,
            "source_host_mismatch": 1,
            "source_not_reviewed": 1,
            "missing_name": 1,
        })

        database = sqlite3.connect(self.output)
        metadata = {row[0]: json.loads(row[1]) for row in database.execute("SELECT name, value FROM metadata")}
        public = json.loads(database.execute("SELECT detail FROM record_details").fetchone()[0])
        tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertEqual(metadata["counts"], {"all": 1, "institution": 1, "ranking": 0, "program": 0, "jointEducation": 0})
        self.assertEqual(metadata["filtersByType"]["all"]["region"], ["Exampleland"])
        self.assertEqual(public["id"], "institution-111111111111111111111111")
        self.assertEqual(public["country"], "Exampleland")
        self.assertNotIn("email", public)
        self.assertNotIn("legalRep", public)
        self.assertNotIn("private_only", tables)
        self.assertNotIn("reviewBasis", metadata)
        self.assertIsNotNone(database.execute("SELECT rowid FROM record_search WHERE record_search MATCH ?", ('"university"',)).fetchone())
        self.assertIsNone(database.execute("SELECT rowid FROM record_search WHERE record_search MATCH ?", ('"example\\.org"',)).fetchone())
        database.close()

    def test_empty_rules_publish_an_explicit_empty_projection(self):
        self.write_rules({"version": 1, "rules": []})
        report = publish_catalog.build_projection(self.source, self.output, publish_catalog.load_rules(self.rules_path))
        self.assertEqual(report["published"], 0)
        database = sqlite3.connect(self.output)
        metadata = {row[0]: json.loads(row[1]) for row in database.execute("SELECT name, value FROM metadata")}
        self.assertEqual(metadata["counts"]["all"], 0)
        self.assertEqual(database.execute("SELECT COUNT(*) FROM records").fetchone()[0], 0)
        self.assertEqual(metadata["filtersByType"]["all"], {"source": [], "region": [], "facet": []})
        database.close()

    def test_rejects_unapproved_fields_and_invalid_hosts(self):
        for key, value in (("fields", ["name", "sourceUrl", "email"]), ("host", "*.example.org")):
            rules = json.loads(json.dumps(self.rules))
            rules["rules"][0][key] = value
            self.write_rules(rules)
            with self.assertRaises(publish_catalog.PublicationError):
                publish_catalog.load_rules(self.rules_path)

    def test_never_replaces_the_private_database(self):
        with self.assertRaises(publish_catalog.PublicationError):
            publish_catalog.build_projection(self.source, self.source, publish_catalog.load_rules(self.rules_path))
        database = sqlite3.connect(self.source)
        self.assertEqual(database.execute("SELECT secret FROM private_only").fetchone()[0], "sensitive source data")
        database.close()


if __name__ == "__main__":
    unittest.main()
