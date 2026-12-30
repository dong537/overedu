import json
import re
import subprocess
import unittest
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "public" / "data"

RENDER_SCRIPT = """
import { readFileSync } from 'node:fs';
import { getSourceIndex, rankingMethodFor } from './src/lib/source-index.mjs';
import { renderSourcesPage } from './src/lib/render-sources.mjs';

const read = (file) => JSON.parse(readFileSync(`public/data/${file}.json`, 'utf8'));
const catalog = read('catalog-preview');
const policies = read('policies');
const evidence = read('catalog-evidence');
const methods = read('ranking-methods');
const openEducation = read('open-education');
const commercialDiscovery = read('commercial-source-discovery');
const collections = read('collections');
const sources = getSourceIndex(catalog, policies, evidence, methods, openEducation, commercialDiscovery);
const options = { catalogHref: '/zhidu/index.html', dataBase: '/data/', assetBase: '/zhidu/' };
const html = renderSourcesPage({ catalog, policies, evidence, methods, sources, openEducation, collections }, options);
const affiliations = catalog.records.map((record) => [record.id, rankingMethodFor(record, methods)?.id ?? null]);
const unknownEdition = rankingMethodFor({ recordType: 'ranking', source: 'QS', board: 'QS World University Rankings', year: 2099 }, methods);
const missingEdition = rankingMethodFor({ recordType: 'ranking', source: 'QS', board: 'QS World University Rankings' }, methods);

const unsafeText = `<mark title="a">a & b's</mark>`;
const unsafeUrl = 'javascript:unsafeSourceTest()';
const dedupeUrl = 'https://sources.example.org/review?one=1&two=2';
const testPolicies = { records: [{
  ...policies.records[0], title: unsafeText, officialUrl: unsafeUrl, changes: [],
}] };
const testEvidence = { records: [
  { ...evidence.records[0], publisher: 'Source test', valueRaw: unsafeText, sourceUrl: dedupeUrl, verifiedOn: '2024-01-02' },
  { ...evidence.records[0], publisher: 'Source test', sourceUrl: dedupeUrl, verifiedOn: '2024-09-10' },
  { ...evidence.records[0], publisher: 'Source test', sourceUrl: dedupeUrl, verifiedOn: '2024-06-07' },
] };
const testMethods = { records: [{
  ...methods.records[0], edition: unsafeText, methodologyUrl: unsafeUrl,
}] };
const emptyCatalog = { records: [] };
const testSources = getSourceIndex(emptyCatalog, testPolicies, testEvidence, testMethods);
const reversedSources = getSourceIndex(emptyCatalog, testPolicies, { records: [...testEvidence.records].reverse() }, testMethods);
const testHtml = renderSourcesPage({ catalog: emptyCatalog, policies: testPolicies, evidence: testEvidence, methods: testMethods, sources: testSources }, options);
process.stdout.write(JSON.stringify({ sources, html, affiliations, unknownEdition, missingEdition, testSources, reversedSources, testHtml }));
"""


def load_data(stem):
    return json.loads((DATA / (stem + ".json")).read_text(encoding="utf-8"))


class SourceReferencesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_data("catalog-preview")
        cls.policies = load_data("policies")["records"]
        cls.evidence = load_data("catalog-evidence")["records"]
        cls.methods = load_data("ranking-methods")["records"]
        cls.open_datasets = load_data("open-education")["datasets"]
        cls.commercial_discovery = load_data("commercial-source-discovery")
        result = subprocess.run(
            ["node", "--input-type=module", "-"], cwd=ROOT, input=RENDER_SCRIPT,
            encoding="utf-8", capture_output=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        cls.rendered = json.loads(result.stdout)

    def test_policies_and_changes_retain_official_metadata(self):
        self.assertTrue(self.policies)
        self.assertTrue(any(policy["changes"] for policy in self.policies))
        self.assertEqual(len({policy["id"] for policy in self.policies}), len(self.policies))
        for policy in self.policies:
            with self.subTest(policy=policy["id"]):
                for field in ("authority", "title", "status", "statusBasis"):
                    self.assertTrue(policy[field])
                self.assertIn("documentNumber", policy)
                for field in ("publishedOn", "effectiveOn", "verifiedOn"):
                    if policy[field] is not None:
                        date.fromisoformat(policy[field])
                self.assertEqual(urlsplit(policy["officialUrl"]).scheme, "https")
                for change in policy["changes"]:
                    self.assertTrue(change["description"])
                    self.assertTrue(change["kind"])
                    date.fromisoformat(change["date"])
                    self.assertEqual(urlsplit(change["officialUrl"]).scheme, "https")

    def test_extended_field_evidence_references_sample_records(self):
        self.assertEqual({item["field"] for item in self.evidence}, {
            "campus", "qualification", "admissionRequirement", "applicationDeadline",
        })
        self.assertEqual(len({item["id"] for item in self.evidence}), len(self.evidence))
        catalog_by_id = {record["id"]: record for record in self.catalog["records"]}
        for item in self.evidence:
            with self.subTest(evidence=item["id"]):
                record = catalog_by_id[item["recordId"]]
                self.assertEqual((item["recordType"], item["recordName"]), (record["recordType"], record["name"]))
                self.assertIn(item["recordType"], {"institution", "program"})
                self.assertTrue(item["valueRaw"].strip())
                self.assertTrue(item["applicability"].strip())
                self.assertEqual(urlsplit(item["sourceUrl"]).scheme, "https")
                self.assertEqual(item["reviewStatus"], "sourceChecked")
                date.fromisoformat(item["verifiedOn"])

    def test_index_preserves_use_status_and_latest_verification(self):
        index = self.rendered["sources"]
        self.assertEqual(index["schemaVersion"], 1)
        self.assertEqual(index["scope"], "bundled-catalog-and-source-guide")
        keys, ids, references = set(), set(), set()
        for entry in index["records"]:
            key = (entry["name"], entry["host"], entry["use"])
            self.assertNotIn(key, keys)
            keys.add(key)
            self.assertRegex(entry["id"], r"^source-[0-9a-f]{20}$")
            self.assertNotIn(entry["id"], ids)
            ids.add(entry["id"])
            self.assertTrue(entry["type"])
            urls, dates = set(), []
            for reference in entry["references"]:
                address = urlsplit(reference["url"])
                self.assertEqual(address.hostname, entry["host"])
                self.assertIn(address.scheme, {"http", "https"})
                self.assertNotIn(reference["url"], urls)
                urls.add(reference["url"])
                if reference["verifiedOn"] is not None:
                    dates.append(date.fromisoformat(reference["verifiedOn"]))
                references.add((reference["url"], entry["use"], reference["verifiedOn"],
                                reference["updateStatus"], reference["fieldReviewStatus"]))
            self.assertTrue(urls)
            self.assertEqual(entry["lastVerifiedOn"], max(dates).isoformat() if dates else None)

        uses = {"institution": "院校与考点", "ranking": "大学排名", "program": "专业项目", "jointEducation": "中外合作办学"}
        expected = set()
        for record in self.catalog["records"]:
            url = record.get("sourceUrl")
            if url and urlsplit(url).scheme in {"http", "https"}:
                expected.add((url, uses[record["recordType"]], None, "notAssessed", "notReviewed"))
        for policy in self.policies:
            expected.add((policy["officialUrl"], "政策原文", policy["verifiedOn"], "statusRecorded", "policyMetadata"))
            for change in policy["changes"]:
                expected.add((change["officialUrl"], "政策变更依据", change["verifiedOn"], "statusRecorded", "policyMetadata"))
        for item in self.evidence:
            expected.add((item["sourceUrl"], "字段核验", item["verifiedOn"], "checkedSnapshot", "fieldEvidence"))
        for method in self.methods:
            if method["methodologyUrl"]:
                expected.add((method["methodologyUrl"], "榜单方法", method["verifiedOn"], "checkedSnapshot", "methodology"))
        for dataset in self.open_datasets:
            expected.add((dataset["sourceUrl"], dataset["title"], None, "notAssessed", "notReviewed"))
        for source in self.commercial_discovery["sources"]:
            expected.add((source["sourceUrl"],
                          f"本批来源记录（{source['localRowCount']} 条，详情见数据包）",
                          source["lastCheckedOn"], "statusRecorded", "notReviewed"))
        self.assertEqual(references, expected)

        self.assertEqual(len(self.commercial_discovery["sources"]), 27)
        self.assertEqual(sum(source["localRowCount"] for source in self.commercial_discovery["sources"]),
                         self.commercial_discovery["localRecordCount"])
        self.assertTrue(all(source["reuseStatus"] == "not_reviewed"
                            for source in self.commercial_discovery["sources"]))

        entries = self.rendered["testSources"]["records"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["lastVerifiedOn"], "2024-09-10")
        self.assertEqual(len(entries[0]["references"]), 1)
        self.assertEqual(entries[0]["references"][0]["verifiedOn"], "2024-09-10")
        self.assertEqual(entries, self.rendered["reversedSources"]["records"])

    def test_ranking_samples_match_exact_edition_and_display_raw_scores(self):
        methods = {(item["source"], item["board"], item["year"]): item for item in self.methods}
        self.assertEqual(len(methods), len(self.methods))
        self.assertIsNone(self.rendered["unknownEdition"])
        self.assertIsNone(self.rendered["missingEdition"])
        affiliations = dict(self.rendered["affiliations"])
        self.assertTrue(all(affiliations[item["id"]] is None for item in self.catalog["records"] if item["recordType"] != "ranking"))
        rankings = [record for record in self.catalog["records"] if record["recordType"] == "ranking"]
        self.assertGreaterEqual(len(rankings), 22)
        self.assertEqual(len(rankings), self.catalog["demoSampleCounts"]["ranking"])
        undated_count = 0
        for record in rankings:
            with self.subTest(ranking=record["id"]):
                method = methods[(record["source"], record["board"], record["year"])]
                self.assertEqual(affiliations[record["id"]], method["id"])
                self.assertTrue(method["subjectScope"])
                self.assertTrue(method["scoreNote"])
                html = self.rendered["html"]
                method_block = html.split(f'id="method-{method["id"]}"', 1)[1].split("</article>", 1)[0]
                score_row = unescape(method_block.split(f'id="score-{record["id"]}"', 1)[1].split("</li>", 1)[0])
                self.assertIn(record["name"], score_row)
                self.assertIn(f'<dt>评分原文</dt><dd>{record["scoreRaw"] or "样本未收录"}</dd>', score_row)
                if record["subject"]:
                    self.assertIn(f'<dt>学科</dt><dd>{record["subject"]}</dd>', score_row)
                if record["year"] is None:
                    undated_count += 1
                    self.assertIsNone(record["scoreRaw"])
                    self.assertIsNone(method["methodologyUrl"])
                    self.assertIsNone(method["verifiedOn"])
                    self.assertEqual(method["methodologyScope"], "unverified")
                    self.assertIn("官方方法链接未核验", method_block)
                else:
                    self.assertEqual(urlsplit(method["methodologyUrl"]).scheme, "https")
                    date.fromisoformat(method["verifiedOn"])
        self.assertGreaterEqual(undated_count, 2)

    def test_sources_page_links_to_machine_readable_datasets(self):
        html = self.rendered["html"]
        self.assertIn('"@type":"CollectionPage"', html)
        self.assertIn('"@type":"BreadcrumbList"', html)
        self.assertIn('"@graph":[', html)
        self.assertRegex(html, r'"dateModified":"\d{4}-\d{2}-\d{2}"')
        self.assertIn('"@type":"Organization"', html)
        self.assertIn('property="og:title"', html)
        self.assertIn('property="og:image"', html)
        self.assertIn('property="og:image:alt"', html)
        self.assertIn('name="twitter:card"', html)
        self.assertIn('rel="alternate" type="text/markdown" href="/zhidu/sources.md"', html)
        for anchor, data, heading in (
            ("policies", "policies", "政策原文与变更"),
            ("evidence", "catalog-evidence", "院校与项目字段核验"),
            ("sources", "source-index", "来源索引与核验记录"),
            ("ranking-methods", "ranking-methods", "排名来源与方法"),
            ("open-education", "open-education", "开放教育数据"),
            ("source-collections", "collections", "可下载数据集"),
        ):
            with self.subTest(section=anchor):
                self.assertIn(f'href="#{anchor}"', html)
                section = re.search(fr'<section id="{anchor}"(.*?)</section>', html, re.DOTALL)
                self.assertIsNotNone(section)
                self.assertIn(heading, section[1])
                self.assertIn(f'href="/data/{data}.json"', section[1])
                self.assertIn(f'href="/data/{data}.schema.json"', section[1])
                self.assertIn("<article ", section[1])
        self.assertIn("/data/commercial-source-discovery.json", html)
        self.assertIn("/data/commercial-source-discovery.schema.json", html)
        self.assertIn("/data/commercial-institutions-manifest.json", html)
        self.assertIn("/data/commercial-institutions-source-records.jsonl.gz", html)
        self.assertIn("/data/commercial-institutions-name-index.jsonl.gz", html)
        self.assertIn("/data/service-providers.json", html)
        visible_html = unescape(html)
        for item in self.evidence:
            self.assertIn(item["valueRaw"], visible_html)
            self.assertIn(f'#view=schools&record={item["recordId"]}', visible_html)
        open_section = visible_html.split('id="open-education"', 1)[1].split("</section>", 1)[0]
        for dataset in self.open_datasets:
            self.assertIn(dataset["attribution"], open_section)
            self.assertIn(dataset["license"]["noticeUrl"], open_section)
            self.assertIn(dataset["coverageNote"], open_section)
            for record in dataset["records"]:
                self.assertIn(record["name"], open_section)
                self.assertIn(record["sourceUrl"], open_section)

    def test_downloadable_collections_keep_license_scope_and_checksums(self):
        collections = load_data("collections")
        self.assertEqual(collections["scope"], "licensed-public-data-snapshots")
        self.assertEqual(collections["recordCount"], sum(item["recordCount"] for item in collections["collections"]))
        self.assertEqual({item["id"] for item in collections["collections"]}, {
            "fr-monmaster", "fr-mesr-main-hei", "au-cricos-bulk-2026",
        })
        visible_html = unescape(self.rendered["html"])
        for dataset in collections["collections"]:
            with self.subTest(dataset=dataset["id"]):
                self.assertRegex(dataset["sha256"], r"^[0-9a-f]{64}$")
                self.assertEqual(dataset["recordSchemaUrl"], "/data/collections/source-record.schema.json")
                self.assertIn(dataset["downloadUrl"], visible_html)
                self.assertIn(dataset["license"]["url"], visible_html)
                self.assertIn(dataset["scopeNote"], visible_html)
                self.assertIn(dataset["observedAt"], visible_html)
                self.assertIn(dataset["sha256"], visible_html)
                if dataset.get("fieldDictionaryUrl"):
                    self.assertIn(dataset["fieldDictionaryUrl"], visible_html)
        cricos = next(item for item in collections["collections"] if item["id"] == "au-cricos-bulk-2026")
        self.assertIn("不代表实时 CRICOS 状态", cricos["scopeNote"])
        mesr = next(item for item in collections["collections"] if item["id"] == "fr-mesr-main-hei")
        self.assertEqual(mesr["snapshotDate"], "2026-12-23")
        self.assertEqual(mesr["sourceMetadataModifiedAt"], "2025-02-26T13:10:40Z")
        self.assertIn("来源元数据更新", visible_html)

    def test_sources_page_escapes_text_and_filters_non_http_urls(self):
        html = self.rendered["testHtml"]
        self.assertNotIn('<mark title="a">', html)
        self.assertEqual(html.count("&lt;mark title=&quot;a&quot;&gt;a &amp; b&#39;s&lt;/mark&gt;"), 3)
        self.assertNotIn("javascript:unsafeSourceTest()", html)
        self.assertIn('href="https://sources.example.org/review?one=1&amp;two=2"', html)
