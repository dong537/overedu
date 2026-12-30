import json
import os
import shutil
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from scripts import institution_articles as articles


def png_chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))


def one_pixel_png(scanline=b"\x00\xff\x00\x00\xff"):
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", zlib.compress(scanline))
        + png_chunk(b"IEND", b"")
    )


def png_with_compressed_data(compressed_data):
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", compressed_data)
        + png_chunk(b"IEND", b"")
    )


class InstitutionArticleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = articles.load_directory(articles.ROOT)

    def test_exact_institution_name_and_region_use_authoritative_id(self):
        institution = articles.match_institution(
            self.directory, "Massachusetts Institute of Technology", ["美国"]
        )
        self.assertEqual(institution.id, "institution-e49d1f6d100ab44c0ae95536")

    def test_json_schema_matches_runtime_article_fields(self):
        schema_path = articles.ROOT / "public/data/institution-article.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(set(schema["required"]), articles.ARTICLE_FIELDS)
        self.assertEqual(set(schema["properties"]), articles.CLASSIFIED_ARTICLE_FIELDS)
        self.assertEqual(set(schema["properties"]["category"]["enum"]), articles.ARTICLE_CATEGORIES)
        self.assertEqual(schema["allOf"][0]["then"]["required"], ["category"])
        self.assertEqual(
            schema["$defs"]["institution"]["properties"]["regions"]["$ref"],
            "#/$defs/snapshotRegions",
        )

    def test_multiple_matching_institutions_require_stable_id(self):
        directory = {
            "institution-one": articles.Institution(
                "institution-one", ("Example College",), ("Canada", "Ontario"),
                "institution", "institution-one", "official catalog"
            ),
            "institution-two": articles.Institution(
                "institution-two", ("Example College",), ("Canada", "Ontario"),
                "institution", "institution-two", "official catalog"
            ),
        }
        with self.assertRaises(articles.MatchError) as error:
            articles.match_institution(directory, "Example College", ["Canada", "Ontario"])
        self.assertIn("institution-one", str(error.exception))
        self.assertIn("institution-two", str(error.exception))
        matched = articles.match_institution(
            directory, "Example College", ["Canada", "Ontario"], "institution-two"
        )
        self.assertEqual(matched.id, "institution-two")

    def test_no_match_does_not_invent_an_institution(self):
        with self.assertRaises(articles.MatchError):
            articles.match_institution(self.directory, "Imaginary College", ["Ontario"])

    def test_name_and_region_both_must_match_even_with_id(self):
        with self.assertRaises(articles.MatchError):
            articles.match_institution(
                self.directory, "Massachusetts Institute of Technology", ["United Kingdom"],
                "institution-e49d1f6d100ab44c0ae95536"
            )

    def test_png_content_is_decoded_and_corruption_is_rejected(self):
        self.assertTrue(articles.png_image(one_pixel_png()))
        self.assertFalse(articles.png_image(one_pixel_png(b"invalid image scanline")))
        self.assertFalse(articles.png_image(one_pixel_png()[:-1]))

        valid_pixels = zlib.compress(b"\x00\xff\x00\x00\xff")
        self.assertFalse(articles.png_image(png_with_compressed_data(valid_pixels[:-1])))
        self.assertFalse(articles.png_image(png_with_compressed_data(valid_pixels + b"trailing data")))

        invalid_filter = zlib.compress(b"\xff\xff\x00\x00\xff")
        self.assertFalse(articles.png_image(png_with_compressed_data(invalid_filter)))

    def test_safe_draft_creates_one_article_and_matching_image(self):
        institution = articles.match_institution(
            self.directory, "Massachusetts Institute of Technology", ["美国"]
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "portrait.png").write_bytes(one_pixel_png())
            draft = {
                "title": "Introduction to research",
                "body": "First paragraph.\n\nSecond paragraph <script>alert(1)</script>.",
                "author": "Editorial team",
                "category": "science",
                "institutionName": "Massachusetts Institute of Technology",
                "region": "美国",
                "images": [{"file": "portrait.png", "alt": "Campus portrait"}],
            }
            draft_path = root / "draft.json"
            draft_path.write_text(json.dumps(draft), encoding="utf-8")
            article, files = articles.prepare_article(draft_path, self.directory)
            self.assertEqual(article["institutionId"], institution.id)
            self.assertEqual(article["schemaVersion"], 2)
            self.assertEqual(article["category"], "science")
            article_files = [path for path in files if path.endswith(".json")]
            image_files = [path for path in files if path.endswith(".png")]
            self.assertEqual(article_files, [articles.article_path(article)])
            self.assertEqual(image_files, [
                f"public/zhidu/images/articles/science/{institution.id}/{article['slug']}/01.png"
            ])
            self.assertEqual(files[image_files[0]], one_pixel_png())
            self.assertIn(article["title"], files[article_files[0]].decode())

    def test_image_path_traversal_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            draft_path = root / "draft.json"
            draft_path.write_text(json.dumps({
                "title": "Article",
                "body": "Body",
                "author": "Author",
                "category": "consultation",
                "institutionName": "Massachusetts Institute of Technology",
                "region": ["美国"],
                "images": [{"file": "../outside.png", "alt": "Campus"}],
            }), encoding="utf-8")
            with self.assertRaises(articles.ArticleError):
                articles.prepare_article(draft_path, self.directory)

    def test_ai_category_is_required_and_rejects_unknown_values(self):
        base = {
            "title": "Education guidance",
            "body": "A clear explanation.",
            "author": "Editorial team",
            "institutionName": "Massachusetts Institute of Technology",
            "region": ["美国"],
        }
        with tempfile.TemporaryDirectory() as folder:
            draft_path = Path(folder) / "draft.json"
            draft_path.write_text(json.dumps(base), encoding="utf-8")
            with self.assertRaisesRegex(articles.ArticleError, "缺少 category"):
                articles.read_draft(draft_path)
            base["category"] = "other"
            draft_path.write_text(json.dumps(base), encoding="utf-8")
            with self.assertRaisesRegex(articles.ArticleError, "category 必须"):
                articles.read_draft(draft_path)

    def test_merchant_article_requires_a_commercial_or_service_provider_record(self):
        with tempfile.TemporaryDirectory() as folder:
            draft_path = Path(folder) / "draft.json"
            draft_path.write_text(json.dumps({
                "title": "Service overview",
                "body": "Description of a service.",
                "author": "Editorial team",
                "category": "merchant",
                "institutionName": "Massachusetts Institute of Technology",
                "region": ["美国"],
            }), encoding="utf-8")
            with self.assertRaisesRegex(articles.ArticleError, "商家文章必须绑定"):
                articles.prepare_article(draft_path, self.directory)

    def test_static_export_keeps_binding_and_escapes_article_text(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for relative in articles.CATALOG_FILES:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(articles.ROOT / relative, destination)
            article = {
                "schemaVersion": 1,
                "institutionId": "institution-e49d1f6d100ab44c0ae95536",
                "institutionName": "Massachusetts Institute of Technology",
                "region": ["美国"],
                "institution": {
                    "id": "institution-e49d1f6d100ab44c0ae95536",
                    "name": "Massachusetts Institute of Technology",
                    "names": ["Massachusetts Institute of Technology", "麻省理工学院", "MIT", "麻省理工"],
                    "regions": ["美国", "剑桥（马萨诸塞州）"],
                    "source": "院校官网",
                    "sourceUrl": "https://web.mit.edu/",
                    "address": None,
                    "kind": "institution",
                },
                "slug": "research-at-mit",
                "title": "Research <script>alert(1)</script>",
                "body": "Paragraph <script>alert(2)</script>.",
                "author": "Editorial team",
                "publishedAt": "2026-12-20T10:15:00Z",
                "images": [],
            }
            path = root / articles.article_path(article)
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(article, ensure_ascii=False), encoding="utf-8")
            target = root / "out"
            articles.export_articles(root, [target])
            index = json.loads(
                (target / "institution-articles" / "index.json").read_text(encoding="utf-8")
            )
            [entry] = index["institutions"][article["institutionId"]]
            self.assertEqual(entry["path"], f'{article["institutionId"]}/{article["slug"]}/index.html')
            page = target / "institution-articles" / entry["path"]
            document = page.read_text(encoding="utf-8")
            self.assertIn(f'<meta name="overedu:institution-id" content="{article["institutionId"]}">', document)
            self.assertIn("&lt;script&gt;", document)
            self.assertNotIn("<script>alert(1)", document)
            expected_robots = "index,follow" if os.environ.get("SITE_INDEXABLE") == "true" else "noindex,follow"
            self.assertIn(f'<meta name="robots" content="{expected_robots}">', document)
            self.assertIn('"@type":"Article"', document)
            self.assertIn('"@type":"BreadcrumbList"', document)
            self.assertIn('"@graph":[', document)
            self.assertIn('"logo":{"@type":"ImageObject"', document)
            self.assertIn('"articleBody":"', document)
            self.assertRegex(document, r'"wordCount":\d+')
            self.assertIn('property="og:type" content="article"', document)
            self.assertIn('property="article:modified_time"', document)
            self.assertIn('name="author"', document)

    def test_classified_article_exports_under_its_category_with_category_label(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for relative in articles.CATALOG_FILES:
                destination = root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(articles.ROOT / relative, destination)
            institution = articles.match_institution(
                self.directory, "Massachusetts Institute of Technology", ["美国"]
            )
            article = {
                "schemaVersion": 2,
                "category": "science",
                "institutionId": institution.id,
                "institutionName": "Massachusetts Institute of Technology",
                "region": ["美国"],
                "institution": {
                    "id": institution.id, "name": institution.names[0],
                    "names": list(institution.names), "regions": list(institution.regions),
                    "source": institution.source, "sourceUrl": institution.url,
                    "address": institution.address, "kind": institution.kind,
                },
                "slug": "admissions-guide", "title": "Admissions guide", "body": "Guide body.",
                "author": "Editorial team", "publishedAt": "2026-12-20T10:15:00Z",
                "images": [{"file": "01.png", "alt": "Campus"}],
            }
            path = root / articles.article_path(article)
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(article, ensure_ascii=False), encoding="utf-8")
            image = root / articles.media_directory(article) / "01.png"
            image.parent.mkdir(parents=True)
            image.write_bytes(one_pixel_png())
            target = root / "out"
            articles.export_articles(root, [target])
            index = json.loads((target / "institution-articles" / "index.json").read_text(encoding="utf-8"))
            [entry] = index["institutions"][institution.id]
            self.assertEqual(entry["category"], "science")
            self.assertEqual(entry["path"], f"science/{institution.id}/admissions-guide/index.html")
            expected_image = f"images/articles/science/{institution.id}/admissions-guide/01.png"
            self.assertEqual(entry["images"], [expected_image])
            page = target / "institution-articles" / entry["path"]
            page_text = page.read_text(encoding="utf-8")
            self.assertIn("科普文章", page_text)
            self.assertIn(f"../../../../{expected_image}", page_text)
            expected_robots = "index,follow" if os.environ.get("SITE_INDEXABLE") == "true" else "noindex,follow"
            self.assertIn(f'name="robots" content="{expected_robots}"', page_text)
            self.assertIn('"@type":"Article"', page_text)
            self.assertIn('alt="Campus"', page_text)


if __name__ == "__main__":
    unittest.main()
