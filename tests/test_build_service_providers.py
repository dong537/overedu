import csv
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-service-providers.py"
SPEC = importlib.util.spec_from_file_location("build_service_providers", SCRIPT)
build_service_providers = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_service_providers)

HEADERS = [
    "cid",
    "name",
    "city",
    "city_sub",
    "address",
    "campus_name",
    "source_url",
    "first_page",
]


class BuildServiceProvidersTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.study_abroad = self.root / "study-abroad.csv"
        self.exam_training = self.root / "exam-training.csv"
        self.output = self.root / "service-providers.json"
        self.write_csv(
            self.study_abroad,
            [
                [
                    "492225",
                    " 同名机构 ",
                    "杭州",
                    "hz",
                    "原始地址 A",
                    "",
                    "https://hz.jiaoyubao.cn/edu/one/",
                    "https://hz.jiaoyubao.cn/liuxue/",
                ],
                [
                    "622716",
                    "同名机构",
                    "沈阳",
                    "sy",
                    "原始地址 B",
                    "总校区",
                    "https://sy.jiaoyubao.cn/edu/two/",
                    "https://sy.jiaoyubao.cn/liuxue/",
                ],
            ],
        )
        self.write_csv(
            self.exam_training,
            [
                [
                    "714905",
                    "同名机构",
                    "广州",
                    "gz",
                    "考试培训地址",
                    "广州校区",
                    "https://gz.jiaoyubao.cn/edu/three/",
                    "https://gz.jiaoyubao.cn/yasi/",
                ]
            ],
        )

    def tearDown(self):
        self.temporary.cleanup()

    @staticmethod
    def write_csv(path, rows):
        with path.open("w", encoding="utf-8-sig", newline="") as target:
            writer = csv.writer(target)
            writer.writerow(HEADERS)
            writer.writerows(rows)

    def build_payload(self):
        counts = build_service_providers.build(
            self.study_abroad, self.exam_training, self.output
        )
        return counts, json.loads(self.output.read_text(encoding="utf-8"))

    def test_counts_raw_fields_and_duplicate_names_are_preserved(self):
        counts, payload = self.build_payload()

        self.assertEqual(counts, {"studyAbroad": 2, "examTraining": 1, "total": 3})
        self.assertEqual(payload["sourceRecordCounts"], counts)
        self.assertEqual(len(payload["records"]), 3)
        self.assertEqual(
            [record["name"] for record in payload["records"]],
            [" 同名机构 ", "同名机构", "同名机构"],
        )
        self.assertEqual(payload["records"][0]["addressRaw"], "原始地址 A")
        self.assertEqual(payload["records"][0]["citySub"], "hz")
        self.assertEqual(payload["records"][0]["sourceRecordId"], "492225")
        self.assertEqual(payload["records"][0]["sourceCategory"], "studyAbroad")
        self.assertEqual(payload["records"][2]["sourceCategory"], "examTraining")

    def test_empty_campus_is_null_and_verification_state_is_explicit(self):
        _, payload = self.build_payload()
        record = payload["records"][0]

        self.assertIsNone(record["campusName"])
        self.assertEqual(record["verificationStatus"], "unverified")
        self.assertIsNone(record["sourceObservedAt"])
        self.assertEqual(record["addressSemanticStatus"], "unverified")

    def test_urls_and_stable_ids_are_preserved(self):
        _, payload = self.build_payload()
        record = payload["records"][0]
        expected_id = build_service_providers.stable_id("studyAbroad", "492225")

        self.assertEqual(record["id"], expected_id)
        self.assertEqual(record["sourceUrl"], "https://hz.jiaoyubao.cn/edu/one/")
        self.assertEqual(record["sourceCatalogUrl"], "https://hz.jiaoyubao.cn/liuxue/")
        self.assertEqual(record["sourceFile"], "study-abroad.csv")
        self.assertEqual(len({item["id"] for item in payload["records"]}), 3)

    def test_duplicate_cid_is_rejected(self):
        self.write_csv(
            self.study_abroad,
            [
                ["same", "甲", "北京", "bj", "地址一", "", "https://a.example/1", "https://a.example/"],
                ["same", "乙", "北京", "bj", "地址二", "", "https://a.example/2", "https://a.example/"],
            ],
        )

        with self.assertRaisesRegex(ValueError, "Duplicate cid"):
            build_service_providers.build(self.study_abroad, self.exam_training, self.output)

    def test_empty_address_is_rejected(self):
        self.write_csv(
            self.exam_training,
            [["1", "机构", "上海", "sh", "  ", "", "https://a.example/1", "https://a.example/"]],
        )

        with self.assertRaisesRegex(ValueError, "Missing address"):
            build_service_providers.build(self.study_abroad, self.exam_training, self.output)


if __name__ == "__main__":
    unittest.main()
