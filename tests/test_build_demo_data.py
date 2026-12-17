import importlib.util
from pathlib import Path
import unittest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build-demo-data.py"
SPEC = importlib.util.spec_from_file_location("demo_data_builder", SCRIPT_PATH)
BUILDER = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(BUILDER)


class RankingRecordTests(unittest.TestCase):
    def make_row(self, rank: str, score: str = "") -> dict[str, str]:
        return {
            "source": "Example ranking source",
            "board": "world-ranking",
            "year": "2024",
            "rank": rank,
            "name": "Example University",
            "name_en": "Example University",
            "score": score,
            "country": "Example country",
            "region": "",
            "subject": "",
            "external_id": "example-1",
            "source_url": "https://example.com/ranking",
        }

    def test_tied_numeric_rank_keeps_source_notation_and_numeric_position(self) -> None:
        record = BUILDER.ranking_record(self.make_row("=530", "87.4"))

        self.assertEqual(record["rank"], 530)
        self.assertEqual(record["rankRaw"], "=530")
        self.assertEqual(record["score"], 87.4)
        self.assertEqual(record["scoreRaw"], "87.4")

    def test_rank_band_stays_raw_without_an_invented_single_position(self) -> None:
        record = BUILDER.ranking_record(self.make_row("501–600", "10.4–18.3"))

        self.assertIsNone(record["rank"])
        self.assertEqual(record["rankRaw"], "501–600")
        self.assertIsNone(record["score"])
        self.assertEqual(record["scoreRaw"], "10.4–18.3")


if __name__ == "__main__":
    unittest.main()
