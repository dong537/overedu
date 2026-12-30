"""Export the interactive site with the same public data used by overedu."""
import json
from hashlib import sha256
import os
import sys
from html import escape
from pathlib import Path
from shutil import copyfile, copytree
from subprocess import run

root = Path(__file__).resolve().parents[1]
frontend = root / "public" / "zhidu"
data = root / "public" / "data"
out = root / "out"
catalog = json.loads((data / "catalog-preview.json").read_text(encoding="utf-8"))
assert catalog["records"], "No school records found"
zhidu_out = out / "zhidu"
for target in (out, zhidu_out):
    copytree(frontend, target, dirs_exist_ok=True,
             ignore=lambda path, names: {".zhidu-generated", "data", ".DS_Store"})
(out / "data").mkdir(exist_ok=True)
for name in (
    "catalog-preview.json", "catalog.schema.json", "manifest.json", "manifest.schema.json",
    "policies.json", "policies.schema.json", "catalog-evidence.json", "catalog-evidence.schema.json",
    "ranking-methods.json", "ranking-methods.schema.json", "source-index.schema.json",
    "open-education.json", "open-education.schema.json", "collections.json", "collections.schema.json",
    "institution-names.json", "institution-names.schema.json",
    "verified-institutions.json", "verified-institutions.schema.json",
    "service-providers.json", "service-providers.schema.json",
    "commercial-source-discovery.json", "commercial-source-discovery.schema.json",
    "commercial-institutions-manifest.json", "commercial-institutions-manifest.schema.json",
    "commercial-institutions-source-record.schema.json", "commercial-institutions-name-index.schema.json",
    "institution-article.schema.json",
):
    copyfile(data / name, out / "data" / name)
for name in ("commercial-institutions-source-records.jsonl.gz", "commercial-institutions-name-index.jsonl.gz"):
    copyfile(data / name, out / "data" / name)
copytree(data / "collections", out / "data" / "collections", dirs_exist_ok=True)
commercial_directory = out / "data" / "commercial-directory"
run(["node", str(root / "scripts" / "build-commercial-directory.mjs"),
     "--output-dir", str(commercial_directory)], check=True)
commercial_index = json.loads((commercial_directory / "index.json").read_text(encoding="utf-8"))
index = (frontend / "index.html").read_text(encoding="utf-8")
catalog_api = "https://124.223.86.157/overedu/api/catalog"
api_meta = '<meta name="overedu-source" content="/api/catalog">'
provider_count = json.loads((data / "service-providers.json").read_text(encoding="utf-8"))["sourceRecordCounts"]["total"]
providers_meta = '<meta name="overedu-service-providers" content="../data/service-providers.json">'
commercial_meta = '<meta name="overedu-commercial-directory" content="../data/commercial-directory/index.json">'
assert all(meta in index for meta in (api_meta, providers_meta, commercial_meta))
site_url = os.environ.get("NEXT_PUBLIC_SITE_URL", "").rstrip("/")
canonical_base = (os.environ.get("NEXT_PUBLIC_CANONICAL_URL", "").rstrip("/") or site_url)
indexable = os.environ.get("SITE_INDEXABLE") == "true" and bool(canonical_base)
robots = '<meta name="robots" content="index,follow" />' if indexable else '<meta name="robots" content="noindex,follow" />'
canonical_url = canonical_base if indexable else ""
canonical = f'<link rel="canonical" href="{escape(canonical_url, quote=True)}" />' if canonical_url else ""

PAGE_TITLE = "知渡国际教育信源｜院校、排名、项目与服务机构目录"
PAGE_DESCRIPTION = "按来源浏览国际院校与考点、大学排名、专业项目、中外合作办学及留学服务机构，并核对来源链接、字段原文和可下载数据。"
RECORD_TYPE_LABELS = {
    "institution": "院校与考点",
    "ranking": "大学排名",
    "program": "专业项目",
    "jointEducation": "中外合作办学",
}


def homepage_metadata():
    """Return metadata shared by both copies of the exported homepage."""
    lines = [
        f'<meta name="description" content="{escape(PAGE_DESCRIPTION, quote=True)}" />',
        '<link rel="alternate" type="text/markdown" href="index.md" />',
        '<meta property="og:type" content="website" />',
        '<meta property="og:locale" content="zh_CN" />',
        '<meta property="og:site_name" content="知渡国际教育信源" />',
        f'<meta property="og:title" content="{escape(PAGE_TITLE, quote=True)}" />',
        f'<meta property="og:description" content="{escape(PAGE_DESCRIPTION, quote=True)}" />',
        '<meta name="twitter:card" content="summary" />',
        f'<meta name="twitter:title" content="{escape(PAGE_TITLE, quote=True)}" />',
        f'<meta name="twitter:description" content="{escape(PAGE_DESCRIPTION, quote=True)}" />',
    ]
    if canonical_url:
        lines.append(f'<meta property="og:url" content="{escape(canonical_url, quote=True)}" />')
        social_image = f"{canonical_base}/zhidu/world.webp"
        lines.extend([
            f'<meta property="og:image" content="{escape(social_image, quote=True)}" />',
            f'<meta name="twitter:image" content="{escape(social_image, quote=True)}" />',
        ])
    website_schema = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "知渡国际教育信源",
        "description": PAGE_DESCRIPTION,
        "inLanguage": "zh-CN",
    }
    if canonical_url:
        website_schema["url"] = canonical_url
        website_schema["potentialAction"] = {
            "@type": "SearchAction",
            "target": f"{canonical_base}/?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        }
    schema = json.dumps(website_schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    lines.append(f'<script type="application/ld+json">{schema}</script>')
    dataset_schema = {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "国际教育数据目录",
        "description": "按来源组织国际院校、排名、专业项目、中外合作办学与留学服务机构记录。",
        "inLanguage": "zh-CN",
        "keywords": ["国际教育", "院校", "大学排名", "留学专业项目", "中外合作办学", "留学服务机构"],
        "isAccessibleForFree": True,
        "numberOfItems": len(catalog["records"]),
        "dateModified": catalog.get("preparedOn"),
        "distribution": [
            {
                "@type": "DataDownload",
                "name": "国际教育数据演示样本 JSON",
                "contentUrl": f"{canonical_base}/data/catalog-preview.json" if canonical_base else "data/catalog-preview.json",
                "encodingFormat": "application/json",
            },
            {
                "@type": "DataDownload",
                "name": "国际教育服务机构地址记录",
                "contentUrl": f"{canonical_base}/data/service-providers.json" if canonical_base else "data/service-providers.json",
                "encodingFormat": "application/json",
            },
        ],
    }
    if canonical_url:
        dataset_schema["url"] = canonical_url
    dataset = json.dumps(dataset_schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    lines.append(f'<script type="application/ld+json">{dataset}</script>')
    return "\n".join(lines)


def static_record_index():
    """Render the public catalog index for fetchers that do not run JavaScript."""
    rows = []
    for record in catalog["records"]:
        name = escape(str(record.get("name") or record.get("institutionName") or record["id"]))
        kind = escape(RECORD_TYPE_LABELS.get(record.get("recordType"), str(record.get("recordType") or "数据记录")))
        location = " / ".join(
            escape(str(record[field]))
            for field in ("country", "region", "city")
            if record.get(field)
        ) or "地区未标注"
        source = escape(str(record.get("source") or "来源未标注"))
        source_url = record.get("sourceUrl")
        source_link = ""
        if isinstance(source_url, str) and source_url.startswith(("https://", "http://")):
            source_link = f' <a href="{escape(source_url, quote=True)}" rel="noreferrer">查看来源</a>'
        rows.append(
            f'<li><span class="seo-record-name">{name}</span>'
            f'<span class="seo-record-meta">{kind} · {location} · {source}{source_link}</span></li>'
        )
    return "\n".join(rows)


def static_index(sources_path, data_path):
    html = index.replace(api_meta, f'<meta name="overedu-source" content="{catalog_api}">')
    html = html.replace('href="/sources"', f'href="{sources_path}"')
    html = html.replace("<!-- SEO_RECORD_INDEX -->", static_record_index())
    # Cache-bust changed scripts so a cached directory shell cannot mix with the portal.
    for asset in [*frontend.glob("*.js"), frontend / "style.css"]:
        version = sha256(asset.read_bytes()).hexdigest()[:12]
        html = html.replace(f'"{asset.name}"', f'"{asset.name}?v={version}"')
    providers = f'<meta name="overedu-service-providers" content="{data_path}service-providers.json" data-count="{provider_count}" />'
    commercial = (
        f'<meta name="overedu-commercial-directory" content="{data_path}commercial-directory/index.json?v={commercial_index["version"]}" '
        f'data-count="{commercial_index["exactNameCount"]}" data-record-count="{commercial_index["sourceRecordCount"]}" />'
    )
    html = html.replace(providers_meta, providers).replace(commercial_meta, commercial)
    metadata = "\n".join(line for line in (homepage_metadata(), robots, canonical) if line)
    return html.replace("</head>", f"    {metadata}\n  </head>")


def homepage_markdown():
    """Provide a concise, content-equivalent representation for AI fetchers."""
    counts = {}
    for record in catalog["records"]:
        label = RECORD_TYPE_LABELS.get(record.get("recordType"), "数据记录")
        counts[label] = counts.get(label, 0) + 1
    count_lines = "\n".join(f"- {label}：{count} 条" for label, count in counts.items())
    return f"""# {PAGE_TITLE}

{PAGE_DESCRIPTION}

## 数据范围

{count_lines}

目录记录保留稳定 ID、机构名称、地区、记录类型、来源名称和来源链接。政策原文、字段核验、来源索引、排名方法及可下载快照见政策与来源页面。

## 机器可读入口

- [目录 JSON](data/catalog-preview.json)
- [目录 Schema](data/catalog.schema.json)
- [服务机构地址 JSON](data/service-providers.json)
- [服务机构 Schema](data/service-providers.schema.json)
- [政策与来源页面](sources.html)
- [来源索引 JSON](data/source-index.json)
- [数据集清单 JSON](data/collections.json)

## 使用口径

这是公开来源的整理快照。页面保留来源链接和核验状态，使用前请打开官方来源核对最新信息。未收录值使用 null 表示，样本数量和更新日期以对应 JSON 文件为准。
"""


(out / "index.html").write_text(static_index("sources.html", "data/"), encoding="utf-8")
(zhidu_out / "index.html").write_text(static_index("../sources.html", "../data/"), encoding="utf-8")
(out / "index.md").write_text(homepage_markdown(), encoding="utf-8")
(zhidu_out / "index.md").write_text(homepage_markdown().replace("(data/", "(../data/").replace("(sources.html)", "(../sources.html)"), encoding="utf-8")
run(["node", str(root / "scripts" / "build-sources.mjs")], check=True)
source_markdown = """# 政策与来源｜知渡国际教育信源

查阅国际教育政策原文、院校与项目字段核验记录、大学排名方法，以及可下载的官方开放数据快照。

## 页面目录

- [政策原文与变更](sources.html#policies)
- [院校与项目字段核验](sources.html#evidence)
- [来源索引与核验记录](sources.html#sources)
- [排名来源与方法](sources.html#ranking-methods)
- [开放教育数据](sources.html#open-education)
- [可下载数据集](sources.html#source-collections)

## 机器可读文件

- [政策原文 JSON](data/policies.json)
- [字段证据 JSON](data/catalog-evidence.json)
- [来源索引 JSON](data/source-index.json)
- [排名方法 JSON](data/ranking-methods.json)
- [开放教育数据 JSON](data/open-education.json)
- [数据集清单 JSON](data/collections.json)

每条记录保留来源链接、核验状态和适用范围。快照可能晚于官方页面，使用前请核对官方来源。
"""
(out / "sources.md").write_text(source_markdown, encoding="utf-8")
llms = (root / "public" / "llms.txt").read_text(encoding="utf-8")
llms = llms.replace("/api/sources", "data/source-index.json").replace("/sources#", "sources.html#").replace("(/sources)", "(sources.html)").replace("(/data/", "(data/").replace("(/)", "(index.html)")
llms = "\n".join(line for line in llms.splitlines() if "(/api/" not in line)
(out / "llms.txt").write_text(llms + "\n", encoding="utf-8")
(out / ".nojekyll").touch()
run([sys.executable, str(root / "scripts" / "institution_articles.py"),
     "--output", str(out), "--output", str(zhidu_out)], check=True)


def write_discovery_files():
    """Write the crawl entry points for the exported static site."""
    if indexable:
        robots_text = "User-agent: *\nAllow: /\nSitemap: " + canonical_base + "/sitemap.xml\n"
    else:
        robots_text = "User-agent: *\nDisallow: /\n"
    (out / "robots.txt").write_text(robots_text, encoding="utf-8")

    urls = [canonical_base, canonical_base + "/sources.html"] if indexable else []
    article_index = out / "institution-articles" / "index.json"
    if indexable and article_index.is_file():
        document = json.loads(article_index.read_text(encoding="utf-8"))
        for articles in document.get("institutions", {}).values():
            for article in articles:
                path = article.get("path")
                if isinstance(path, str) and path and ".." not in path.split("/"):
                    urls.append(canonical_base + "/institution-articles/" + path.lstrip("/"))
    unique_urls = list(dict.fromkeys(urls))
    sitemap = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    sitemap.extend(f"  <url><loc>{escape(url, quote=False)}</loc></url>" for url in unique_urls)
    sitemap.append("</urlset>")
    (out / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")


write_discovery_files()
