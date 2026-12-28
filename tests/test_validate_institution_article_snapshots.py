import importlib.util
import io
import json
import urllib.error
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate-institution-article-snapshots.py"
SPEC = importlib.util.spec_from_file_location("validate_institution_article_snapshots", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


API_ID = "institution-1234567890abcdef12345678"
LOCAL_ID = "institution-222222222222222222222222"


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit):
        return self.payload


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.requests = []

    def open(self, request, timeout):
        self.requests.append((request, timeout))
        if self.error:
            raise self.error
        return self.response


def catalog_document(record, *, scope="published", dataset=None):
    return {
        "scope": scope,
        "datasetId": dataset or validator.EXPECTED_DATASET,
        "record": record,
    }


def api_record(institution_id=API_ID):
    return {
        "id": institution_id,
        "recordType": "institution",
        "name": "Example University",
        "nameEn": "Example University",
        "nameZh": "示例大学",
        "aliases": ["Example U", "Example University"],
        "country": "Canada",
        "region": "Ontario",
        "city": "Toronto",
        "source": "Official directory",
        "sourceUrl": "https://example.edu/directory",
        "address": "1 University Avenue",
    }


def article_entry(institution_id, snapshot, *, kind="institution"):
    return (
        {"institution": snapshot},
        SimpleNamespace(id=institution_id, kind=kind),
    )


class ValidateInstitutionArticleSnapshotsTests(unittest.TestCase):
    def test_catalog_api_requires_https_and_expected_route_without_credentials(self):
        invalid = (
            "http://catalog.example/api/catalog",
            "https://user:pass@catalog.example/api/catalog",
            "https://catalog.example/api/catalog?token=value",
            "https://catalog.example/catalog",
            "https://catalog.example:bad/api/catalog",
        )
        for address in invalid:
            with self.subTest(address=address), self.assertRaises(validator.CatalogError):
                validator.checked_api_base(address)

        self.assertEqual(
            validator.checked_api_base("https://catalog.example/api/catalog/"),
            "https://catalog.example/api/catalog",
        )

    def test_fetches_expected_published_record_without_credentials(self):
        record = api_record()
        opener = FakeOpener(FakeResponse(json.dumps(catalog_document(record)).encode("utf-8")))

        found = validator.fetch_catalog_record("https://catalog.example/api/catalog", API_ID, opener)

        self.assertEqual(found, record)
        request, timeout = opener.requests[0]
        self.assertEqual(request.full_url, f"https://catalog.example/api/catalog/{API_ID}")
        self.assertNotIn("Authorization", request.headers)
        self.assertEqual(timeout, 20)

    def test_rejects_wrong_scope_dataset_record_id_and_record_type(self):
        cases = (
            (catalog_document(api_record(), scope="sample"), "expected published dataset"),
            (catalog_document(api_record(), dataset="another-dataset"), "expected published dataset"),
            (catalog_document(api_record("institution-999999999999999999999999")), "unexpected institution record"),
            (catalog_document({**api_record(), "recordType": "program"}), "unexpected institution record"),
        )
        for document, message in cases:
            with self.subTest(document=document), patch.object(
                validator.urllib.request, "build_opener", return_value=FakeOpener(
                    FakeResponse(json.dumps(document).encode("utf-8"))
                )
            ), self.assertRaisesRegex(validator.CatalogError, message):
                validator.fetch_catalog_record("https://catalog.example/api/catalog", API_ID)

    def test_translates_http_404_and_network_failure_to_clear_catalog_errors(self):
        not_found = urllib.error.HTTPError(
            "https://catalog.example/api/catalog/example", 404, "Not Found", {}, io.BytesIO(b"{}")
        )
        with self.assertRaises(validator.CatalogRecordNotFound):
            validator.fetch_catalog_record(
                "https://catalog.example/api/catalog", "example", FakeOpener(error=not_found)
            )

        with self.assertRaisesRegex(validator.CatalogError, "request failed"):
            validator.fetch_catalog_record(
                "https://catalog.example/api/catalog", API_ID,
                FakeOpener(error=urllib.error.URLError(TimeoutError("private detail"))),
            )

    def test_repository_authority_is_checked_locally_without_catalog_api_request(self):
        entries = [article_entry(LOCAL_ID, {"minimal": "accepted by load_articles"})]
        with ExitStack() as stack:
            stack.enter_context(patch.object(validator.articles, "load_directory", return_value={}))
            stack.enter_context(patch.object(validator.articles, "load_articles", return_value=entries))
            stack.enter_context(patch.object(validator, "read_verified_ids", return_value={LOCAL_ID}))
            stack.enter_context(patch.object(
                validator, "fetch_catalog_record", side_effect=AssertionError("API must not be called")
            ))
            result = validator.validate_article_snapshots(Path("."), "https://catalog.example/api/catalog")

        self.assertEqual(result, {
            "articles": 1,
            "institutions": 1,
            "apiValidated": 0,
            "repositoryValidated": 1,
        })

    def test_api_snapshot_matches_all_published_fields(self):
        record = api_record()
        snapshot = validator.api_snapshot(record)
        entries = [article_entry(API_ID, snapshot)]
        with ExitStack() as stack:
            stack.enter_context(patch.object(validator.articles, "load_directory", return_value={}))
            stack.enter_context(patch.object(validator.articles, "load_articles", return_value=entries))
            stack.enter_context(patch.object(validator, "read_verified_ids", return_value=set()))
            result = validator.validate_article_snapshots(
                Path("."), "https://catalog.example/api/catalog", fetcher=lambda *_args: record
            )

        self.assertEqual(result, {
            "articles": 1,
            "institutions": 1,
            "apiValidated": 1,
            "repositoryValidated": 0,
        })
        self.assertEqual(snapshot["names"], ["Example University", "示例大学", "Example U"])
        self.assertEqual(snapshot["regions"], ["Canada", "Ontario", "Toronto"])

    def test_api_snapshot_mismatch_stops_validation(self):
        record = api_record()
        snapshot = validator.api_snapshot(record)
        entries = [article_entry(API_ID, {**snapshot, "sourceUrl": "https://attacker.invalid/"})]
        with ExitStack() as stack:
            stack.enter_context(patch.object(validator.articles, "load_directory", return_value={}))
            stack.enter_context(patch.object(validator.articles, "load_articles", return_value=entries))
            stack.enter_context(patch.object(validator, "read_verified_ids", return_value=set()))
            stack.enter_context(self.assertRaisesRegex(validator.CatalogError, "snapshot differs"))
            validator.validate_article_snapshots(
                Path("."), "https://catalog.example/api/catalog", fetcher=lambda *_args: record
            )

    def test_api_record_identity_mismatch_stops_validation(self):
        record = api_record("institution-999999999999999999999999")
        entries = [article_entry(API_ID, validator.api_snapshot(record))]
        with ExitStack() as stack:
            stack.enter_context(patch.object(validator.articles, "load_directory", return_value={}))
            stack.enter_context(patch.object(validator.articles, "load_articles", return_value=entries))
            stack.enter_context(patch.object(validator, "read_verified_ids", return_value=set()))
            stack.enter_context(self.assertRaisesRegex(validator.CatalogError, "identity differs"))
            validator.validate_article_snapshots(
                Path("."), "https://catalog.example/api/catalog", fetcher=lambda *_args: record
            )


if __name__ == "__main__":
    unittest.main()
