import gzip
import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "public" / "data"


class CommercialPublicProjectionTests(unittest.TestCase):
    def test_manifest_matches_published_packages_and_excludes_private_fields(self):
        manifest = json.loads((DATA / "commercial-institutions-manifest.json").read_text(encoding="utf-8"))
        records_file = DATA / "commercial-institutions-source-records.jsonl.gz"
        names_file = DATA / "commercial-institutions-name-index.jsonl.gz"
        records_bytes = records_file.read_bytes()
        names_bytes = names_file.read_bytes()
        records = [json.loads(line) for line in gzip.decompress(records_bytes).decode("utf-8").splitlines()]
        names = [json.loads(line) for line in gzip.decompress(names_bytes).decode("utf-8").splitlines()]

        self.assertEqual(manifest["sourceCount"], 27)
        self.assertEqual(len(records), manifest["sourceRecordCount"])
        self.assertEqual(len(names), manifest["exactNameCount"])
        self.assertEqual(len(records), 10973)
        self.assertEqual(len(names), 9581)
        self.assertEqual(len({record["sourceId"] for record in records}), 27)
        self.assertEqual(sum(manifest["recordCountsBySource"].values()), len(records))
        self.assertEqual({record["organizationNameRaw"] for record in records},
                         {record["organizationNameRaw"] for record in names})
        self.assertTrue(all(isinstance(record["sourceYear"], int)
                            for record in records if "sourceYear" in record))
        self.assertEqual(manifest["files"]["sourceRecords"]["sha256"], hashlib.sha256(records_bytes).hexdigest())
        self.assertEqual(manifest["files"]["nameIndex"]["sha256"], hashlib.sha256(names_bytes).hexdigest())
        self.assertEqual(manifest["sourceTermsStatus"], "not_reviewed_per_source")

        excluded = set(manifest["privacyProjection"]["excludedFields"])
        for record in records:
            self.assertFalse(excluded.intersection(record))
            self.assertTrue(all(not isinstance(value, (dict, list)) for value in record.values()))

    def test_separate_educationbao_provider_dataset_is_complete(self):
        providers = json.loads((DATA / "service-providers.json").read_text(encoding="utf-8"))
        self.assertEqual(providers["sourceRecordCounts"]["total"], len(providers["records"]))
        self.assertEqual(providers["sourceRecordCounts"]["studyAbroad"], 722)
        self.assertEqual(providers["sourceRecordCounts"]["examTraining"], 171)
        self.assertEqual(len(providers["records"]), 893)


if __name__ == "__main__":
    unittest.main()
