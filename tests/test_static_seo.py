import os
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILD_SCRIPT = ROOT / "scripts" / "build-pages.py"


class StaticSeoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        environment = os.environ.copy()
        environment.update({
            "NEXT_PUBLIC_SITE_URL": "https://guojijiaoyu.cn/overedu",
            "NEXT_PUBLIC_CANONICAL_URL": "https://guojijiaoyu.cn",
            "SITE_INDEXABLE": "true",
        })
        result = subprocess.run(
            ["python", "-B", str(BUILD_SCRIPT)], cwd=ROOT, env=environment,
            capture_output=True, text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr or result.stdout)
        cls.output = ROOT / "out"

    def test_homepage_metadata_points_to_formal_domain(self):
        html = (self.output / "index.html").read_text(encoding="utf-8")
        self.assertIn('<link rel="canonical" href="https://guojijiaoyu.cn" />', html)
        self.assertIn('<link rel="alternate" type="text/markdown" href="index.md" />', html)
        self.assertIn('<meta property="og:url" content="https://guojijiaoyu.cn" />', html)
        self.assertIn('<meta name="description"', html)
        self.assertIn('<meta property="og:image" content="https://guojijiaoyu.cn/zhidu/world.webp" />', html)
        self.assertIn('<meta property="og:image:alt" content="国际教育数据目录" />', html)
        self.assertIn('<meta name="twitter:image:alt" content="国际教育数据目录" />', html)
        self.assertIn('"@type":"SearchAction"', html)
        self.assertIn('"@type":"Dataset"', html)
        self.assertIn('"@id":"https://guojijiaoyu.cn#website"', html)
        self.assertIn('"@id":"https://guojijiaoyu.cn#dataset"', html)
        self.assertIn('<meta name="overedu-source" content="https://guojijiaoyu.cn/api/catalog">', html)
        self.assertIn('href="records/institution-', html)
        self.assertNotIn('canonical" href="https://124.223.86.157', html)
        self.assertNotIn('overedu-source" content="https://124.223.86.157', html)

    def test_discovery_files_use_formal_domain(self):
        robots = (self.output / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertIn("Sitemap: https://guojijiaoyu.cn/sitemap.xml", robots)
        sitemap = (self.output / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("<loc>https://guojijiaoyu.cn</loc>", sitemap)
        self.assertIn("<loc>https://guojijiaoyu.cn/sources.html</loc>", sitemap)
        self.assertIn("<loc>https://guojijiaoyu.cn/records/institution-", sitemap)
        self.assertNotIn("124.223.86.157", sitemap)

    def test_sources_and_llms_keep_static_paths(self):
        sources = (self.output / "sources.html").read_text(encoding="utf-8")
        self.assertIn('rel="canonical" href="https://guojijiaoyu.cn/sources.html"', sources)
        llms = (self.output / "llms.txt").read_text(encoding="utf-8")
        self.assertNotIn("(/api/", llms)
        self.assertIn("data/source-index.json", llms)

    def test_zhidu_shell_keeps_root_data_links(self):
        # The compatibility copy at /zhidu/index.html is also crawlable. Its
        # shared shell must link to root-level data and sources files instead
        # of resolving them below the /zhidu/ directory.
        html = (self.output / "zhidu" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/data/catalog-preview.json"', html)
        self.assertIn('href="/data/service-providers.json"', html)
        self.assertIn('href="/sources.html"', html)
        self.assertIn('href="/llms.txt"', html)

    def test_record_pages_are_crawlable_and_keep_data_links(self):
        record_id = "institution-daada26d6f79"
        page = (self.output / "records" / f"{record_id}.html").read_text(encoding="utf-8")
        self.assertIn(f'<link rel="canonical" href="https://guojijiaoyu.cn/records/{record_id}.html">', page)
        self.assertIn('"@type":"WebPage"', page)
        self.assertIn('"@type":"Dataset"', page)
        self.assertIn("全部字段", page)
        compatibility_page = (self.output / "zhidu" / "records" / f"{record_id}.html").read_text(encoding="utf-8")
        self.assertIn('href="../../data/catalog-preview.json"', compatibility_page)

    def test_markdown_homepage_contains_machine_readable_links(self):
        markdown = (self.output / "index.md").read_text(encoding="utf-8")
        self.assertIn("# 知渡国际教育信源", markdown)
        self.assertIn("data/catalog-preview.json", markdown)
        self.assertIn("sources.html", markdown)

    def test_non_indexable_build_disallows_crawling(self):
        environment = os.environ.copy()
        environment.update({
            "NEXT_PUBLIC_SITE_URL": "https://preview.example/overedu",
            "NEXT_PUBLIC_CANONICAL_URL": "https://preview.example",
            "SITE_INDEXABLE": "false",
        })
        result = subprocess.run(
            ["python", "-B", str(BUILD_SCRIPT)], cwd=ROOT, env=environment,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        robots = (self.output / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Disallow: /", robots)
        sitemap = (self.output / "sitemap.xml").read_text(encoding="utf-8")
        self.assertNotIn("preview.example", sitemap)
        environment.update({
            "NEXT_PUBLIC_SITE_URL": "https://guojijiaoyu.cn/overedu",
            "NEXT_PUBLIC_CANONICAL_URL": "https://guojijiaoyu.cn",
            "SITE_INDEXABLE": "true",
        })
        result = subprocess.run(
            ["python", "-B", str(BUILD_SCRIPT)], cwd=ROOT, env=environment,
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
