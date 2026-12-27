import gzip
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "public" / "data"


def read_public_rows(filename):
    with gzip.open(DATA / filename, "rt", encoding="utf-8") as published:
        return [json.loads(line) for line in published]


class CommercialDirectoryTests(unittest.TestCase):
    def test_every_published_group_and_record_round_trips_through_the_browser_files(self):
        names = read_public_rows("commercial-institutions-name-index.jsonl.gz")
        rows_by_id = {row["recordId"]: row for row in read_public_rows("commercial-institutions-source-records.jsonl.gz")}
        manifest = json.loads((DATA / "commercial-institutions-manifest.json").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            subprocess.run([
                "node", str(ROOT / "scripts" / "build-commercial-directory.mjs"), "--output-dir", directory,
            ], check=True, cwd=ROOT)
            index = json.loads((output / "index.json").read_text(encoding="utf-8"))
            with gzip.open(output / "index.json.gz", "rt", encoding="utf-8") as compressed:
                self.assertEqual(json.load(compressed), index)
            self.assertEqual(index["exactNameCount"], manifest["exactNameCount"])
            self.assertEqual(index["sourceRecordCount"], manifest["sourceRecordCount"])
            self.assertEqual(index["sourceCount"], manifest["sourceCount"])
            self.assertEqual(set(index["sources"]), set(manifest["recordCountsBySource"]))
            self.assertEqual(set(index["sources"]), set(index["sourceUrls"]))
            self.assertEqual(len(index["records"]), len(names))

            shards = {
                path.stem: json.loads(path.read_text(encoding="utf-8"))
                for path in (output / "details").glob("*.json")
            }
            self.assertEqual(sum(len(shard) for shard in shards.values()), len(names))
            listed_records = 0
            for record, name in zip(index["records"], names):
                for field in ("organizationId", "organizationNameRaw", "sourceRecordCount",
                              "sourceIds", "entityTypes", "countries", "cities"):
                    self.assertEqual(record[field], name[field])

                name_id = name["organizationId"]
                prefix = name_id[len("commercial-name-"):][:2]
                rows = shards[prefix][name_id]
                self.assertEqual(rows, [rows_by_id[record_id] for record_id in name["sourceRecordIds"]])
                self.assertEqual(set(record.get("provinces", [])), {row["province"] for row in rows if row.get("province")})
                facets = {
                    (row["sourceId"], row["entityType"], row.get("country", ""), row.get("province", ""), row.get("city", ""))
                    for row in rows
                }
                if len(facets) > 1:
                    self.assertEqual({tuple(values) for values in record["facets"]}, facets)
                else:
                    self.assertNotIn("facets", record)
                listed_records += len(rows)
            self.assertEqual(listed_records, len(rows_by_id))


if __name__ == "__main__":
    unittest.main()
