import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify-overedu-release.py"
SPEC = importlib.util.spec_from_file_location("verify_overedu_release", SCRIPT)
verify_release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify_release)


COMMIT = "a" * 40
INSTITUTION = "institution-123456789012345678901234"
ARTICLE_PATH = f"{INSTITUTION}/school-intro/index.html"
IMAGE_PATH = f"images/institution-articles/{INSTITUTION}/school-intro/01.png"


def published_documents(article_path=ARTICLE_PATH, category=None):
    parts = article_path.split("/")
    if category:
        slug = parts[2]
        image_path = f"images/articles/{category}/{INSTITUTION}/{slug}/01.png"
    else:
        slug = parts[1]
        image_path = f"images/institution-articles/{INSTITUTION}/{slug}/01.png"
    index = {
        "schemaVersion": 1,
        "institutions": {
            INSTITUTION: [{
                "title": "School introduction",
                "author": "Editorial team",
                "publishedAt": "2026-12-28T10:00:00Z",
                "path": article_path,
                "images": [image_path],
                "category": category or "institution",
            }],
        },
    }
    page = (
        f'<meta name="overedu:institution-id" content="{INSTITUTION}">'
        f'<img src="{image_path}" alt="Campus">'
    ).encode()
    resources = {
        "release.json": (json.dumps({"commit": COMMIT}).encode(), "application/json"),
        "institution-articles/index.json": (json.dumps(index).encode(), "application/json"),
        "zhidu/institution-articles/index.json": (json.dumps(index).encode(), "application/json"),
        "institution-articles/" + article_path: (page, "text/html"),
        image_path: (b"image-bytes", "image/png"),
    }
    return resources


class VerifyOnlineTest(unittest.TestCase):
    def test_verifies_exact_article_binding_and_image(self):
        resources = published_documents()
        calls = []

        def fetch(_base, relative, expected_type=None):
            calls.append((relative, expected_type))
            return resources[relative]

        with patch.object(verify_release, "fetch", side_effect=fetch):
            errors = verify_release.verify_online(
                "https://example.org/", COMMIT, INSTITUTION, ARTICLE_PATH,
            )

        self.assertEqual(errors, [])
        self.assertIn(("institution-articles/" + ARTICLE_PATH, None), calls)
        self.assertIn((IMAGE_PATH, "image"), calls)

    def test_verifies_classified_article_path_and_category_media(self):
        category = "consultation"
        article_path = f"{category}/{INSTITUTION}/application-planning/index.html"
        resources = published_documents(article_path, category)
        image_path = f"images/articles/{category}/{INSTITUTION}/application-planning/01.png"
        with patch.object(
            verify_release, "fetch",
            side_effect=lambda _base, path, expected_type=None: resources[path],
        ):
            errors = verify_release.verify_online(
                "https://example.org/", COMMIT, INSTITUTION, article_path,
            )
        self.assertEqual(errors, [])

    def test_reports_when_requested_article_is_not_listed(self):
        resources = published_documents(f"{INSTITUTION}/different-article/index.html")

        with patch.object(verify_release, "fetch", side_effect=lambda _base, path, expected_type=None: resources[path]):
            errors = verify_release.verify_online(
                "https://example.org/", COMMIT, INSTITUTION, ARTICLE_PATH,
            )

        self.assertEqual(len(errors), 1)
        self.assertIn("missing from the live institution index", errors[0])

    def test_rejects_path_traversal_and_missing_institution(self):
        errors = verify_release.verify_online(
            "https://example.org/", COMMIT, INSTITUTION, f"{INSTITUTION}/../index.html",
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("escapes", errors[0])

        errors = verify_release.verify_online("https://example.org/", COMMIT, None, ARTICLE_PATH)
        self.assertEqual(len(errors), 1)
        self.assertIn("institution ID is required", errors[0])

    def test_reports_release_marker_mismatch(self):
        resources = published_documents()
        resources["release.json"] = (json.dumps({"commit": "b" * 40}).encode(), "application/json")

        with patch.object(verify_release, "fetch", side_effect=lambda _base, path, expected_type=None: resources[path]):
            errors = verify_release.verify_online("https://example.org/", COMMIT)

        self.assertEqual(len(errors), 1)
        self.assertIn("release marker", errors[0])


if __name__ == "__main__":
    unittest.main()
