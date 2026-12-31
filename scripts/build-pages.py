"""Export the interactive site with the same public data used by overedu."""
import json
from hashlib import sha256
import os
import sys
from html import escape
from pathlib import Path
from shutil import copyfile, copytree
from subprocess import run
from urllib.parse import quote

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
api_meta = '<meta name="overedu-source" content="/api/catalog">'
provider_counts = json.loads((data / "service-providers.json").read_text(encoding="utf-8"))["sourceRecordCounts"]
provider_count = provider_counts["total"]
providers_meta = '<meta name="overedu-service-providers" content="../data/service-providers.json">'
commercial_meta = '<meta name="overedu-commercial-directory" content="../data/commercial-directory/index.json">'
assert all(meta in index for meta in (api_meta, providers_meta, commercial_meta))
site_url = os.environ.get("NEXT_PUBLIC_SITE_URL", "").rstrip("/")
canonical_base = (os.environ.get("NEXT_PUBLIC_CANONICAL_URL", "").rstrip("/") or site_url)
indexable = os.environ.get("SITE_INDEXABLE") == "true" and bool(canonical_base)
catalog_api = f"{canonical_base}/api/catalog" if indexable else "/api/catalog"
robots = '<meta name="robots" content="index,follow" />' if indexable else '<meta name="robots" content="noindex,follow" />'
canonical_url = canonical_base if indexable else ""
canonical = f'<link rel="canonical" href="{escape(canonical_url, quote=True)}" />' if canonical_url else ""

PAGE_TITLE = "知渡国际教育信源：院校、排名、项目与服务机构目录"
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
            '<meta property="og:image:alt" content="国际教育数据目录" />',
            f'<meta name="twitter:image" content="{escape(social_image, quote=True)}" />',
            '<meta name="twitter:image:alt" content="国际教育数据目录" />',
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
        website_schema["@id"] = f"{canonical_url}#website"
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
        dataset_schema["@id"] = f"{canonical_url}#dataset"
        dataset_schema["publisher"] = {
            "@type": "Organization",
            "@id": f"{canonical_base}#organization",
            "name": "知渡国际教育信源",
            "url": canonical_base,
        }
    dataset = json.dumps(dataset_schema, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    lines.append(f'<script type="application/ld+json">{dataset}</script>')
    return "\n".join(lines)


def static_record_index():
    """Render the public catalog index for fetchers that do not run JavaScript."""
    groups = {}
    for record in catalog["records"]:
        record_id = str(record["id"])
        name = escape(str(record.get("name") or record.get("institutionName") or record_id))
        raw_kind = str(record.get("recordType") or "数据记录")
        kind = escape(RECORD_TYPE_LABELS.get(raw_kind, raw_kind))
        record_href = f'records/{quote(record_id, safe="")}.html'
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
        row = (
            f'<li><a class="seo-record-name" href="{escape(record_href, quote=True)}">{name}</a>'
            f'<span class="seo-record-meta">{kind} · {location} · {source}{source_link}</span></li>'
        )
        groups.setdefault((raw_kind, kind), []).append(row)
    return "\n".join(
        f'<section class="seo-record-index-group"><h3>{kind}（{len(rows)} 条）</h3>'
        f'<ul>{"".join(rows)}</ul></section>'
        for (_, kind), rows in groups.items()
    )


def _record_value(value):
    """Render a catalog value as escaped, readable HTML without trusting input."""
    if value is None or value == "":
        return "<span class=\"missing-value\">当前记录未收录</span>"
    if isinstance(value, (dict, list)):
        serialized = json.dumps(value, ensure_ascii=False, indent=2)
        return f"<pre>{escape(serialized)}</pre>"
    text = str(value)
    if text.startswith(("https://", "http://")):
        href = escape(text, quote=True)
        return f'<a href="{href}" rel="noreferrer">{escape(text)}</a>'
    return escape(text)


def _record_page(record, relative_root="../"):
    """Build a crawlable, text-first page for one curated catalog record."""
    record_id = str(record["id"])
    kind = RECORD_TYPE_LABELS.get(record.get("recordType"), "数据记录")
    name = str(record.get("name") or record.get("institutionName") or record_id)
    location = " / ".join(str(record[field]) for field in ("country", "region", "city") if record.get(field))
    description_parts = [name, kind]
    if location:
        description_parts.append(location)
    if record.get("source"):
        description_parts.append(f'来源：{record["source"]}')
    description = "，".join(description_parts) + "。查看该记录的字段原文、来源链接和机器可读目录。"
    page_url = f"{canonical_base}/records/{quote(record_id, safe='')}.html" if canonical_base else None
    rows = []
    for key, value in record.items():
        label = {
            "recordType": "记录类型",
            "id": "稳定记录 ID",
            "name": "名称",
            "institutionName": "院校名称",
            "country": "国家或地区",
            "region": "省 / 州 / 地区",
            "city": "城市",
            "source": "来源名称",
            "sourceUrl": "来源页面",
            "website": "机构网站",
        }.get(key, key)
        rows.append(f"<div><dt>{escape(label)}</dt><dd>{_record_value(value)}</dd></div>")
    canonical_tag = f'<link rel="canonical" href="{escape(page_url, quote=True)}">' if page_url else ""
    robots_tag = "index,follow" if indexable else "noindex,follow"
    social_image = f"{canonical_base}/zhidu/world.webp" if canonical_base else None
    meta_lines = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f"<title>{escape(name)}｜{escape(kind)}｜知渡国际教育信源</title>",
        f'<meta name="description" content="{escape(description, quote=True)}">',
        f'<meta name="robots" content="{robots_tag}">',
        canonical_tag,
        '<meta property="og:type" content="article">',
        f'<meta property="og:title" content="{escape(name, quote=True)}｜{escape(kind, quote=True)}">',
        f'<meta property="og:description" content="{escape(description, quote=True)}">',
        '<meta property="og:locale" content="zh_CN">',
        '<meta name="twitter:card" content="summary">',
    ]
    if page_url:
        meta_lines.append(f'<meta property="og:url" content="{escape(page_url, quote=True)}">')
    if social_image:
        meta_lines.extend([
            f'<meta property="og:image" content="{escape(social_image, quote=True)}">',
            '<meta property="og:image:alt" content="国际教育数据目录">',
            f'<meta name="twitter:image" content="{escape(social_image, quote=True)}">',
            '<meta name="twitter:image:alt" content="国际教育数据目录">',
        ])
    schema_id = f"{page_url}#webpage" if page_url else None
    dataset_id = f"{page_url}#record" if page_url else None
    webpage = {
        "@type": "WebPage",
        "name": f"{name}｜{kind}",
        "description": description,
        "inLanguage": "zh-CN",
        "dateModified": catalog.get("preparedOn"),
        "isPartOf": {"@type": "WebSite", "name": "知渡国际教育信源", **({"url": canonical_base, "@id": f"{canonical_base}#website"} if canonical_base else {})},
    }
    record_dataset = {
        "@type": "Dataset",
        "name": name,
        "description": description,
        "identifier": record_id,
        "inLanguage": "zh-CN",
        "dateModified": catalog.get("preparedOn"),
        "isAccessibleForFree": True,
        "keywords": [kind, *(str(record[field]) for field in ("country", "region", "city") if record.get(field))],
    }
    if page_url:
        webpage["@id"] = schema_id
        webpage["url"] = page_url
        webpage["mainEntity"] = {"@id": dataset_id}
        record_dataset["@id"] = dataset_id
        record_dataset["url"] = page_url
    if isinstance(record.get("sourceUrl"), str) and record["sourceUrl"].startswith(("https://", "http://")):
        record_dataset["isBasedOn"] = record["sourceUrl"]
    schema = json.dumps({"@context": "https://schema.org", "@graph": [webpage, record_dataset]}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    source_link = ""
    source_url = record.get("sourceUrl")
    if isinstance(source_url, str) and source_url.startswith(("https://", "http://")):
        source_link = f'<p><a class="source-link" href="{escape(source_url, quote=True)}" rel="noreferrer">打开官方或原始来源页面 ↗</a></p>'
    return f'''<!doctype html>
<html lang="zh-CN"><head>{"".join(meta_lines)}
<script type="application/ld+json">{schema}</script>
<style>body{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;max-width:960px;margin:0 auto;padding:32px;color:#172033;line-height:1.65}}a{{color:#075985}}h1{{line-height:1.25}}.meta{{color:#526173}}dl{{border-top:1px solid #dbe2ea}}dl div{{display:grid;grid-template-columns:minmax(9rem,18rem) 1fr;gap:20px;padding:12px 0;border-bottom:1px solid #dbe2ea}}dt{{font-weight:650}}dd{{margin:0;overflow-wrap:anywhere}}pre{{white-space:pre-wrap;margin:0}}.missing-value{{color:#788597}}.source-link{{font-weight:650}}</style></head>
<body><nav aria-label="面包屑"><a href="{escape(relative_root)}index.html">国际教育信源</a> / <span aria-current="page">{escape(name)}</span></nav>
<main><p class="meta">{escape(kind)}{f" · {escape(location)}" if location else ""}</p><h1>{escape(name)}</h1><p>{escape(description)}</p>{source_link}<p><a href="{escape(relative_root)}data/catalog-preview.json">下载完整目录 JSON</a> · 稳定记录 ID：<code>{escape(record_id)}</code></p><h2>全部字段</h2><dl>{"".join(rows)}</dl></main></body></html>'''


def write_record_pages(target, relative_root="../"):
    records_dir = target / "records"
    records_dir.mkdir(parents=True, exist_ok=True)
    for record in catalog["records"]:
        record_id = str(record["id"])
        (records_dir / f"{record_id}.html").write_text(_record_page(record, relative_root), encoding="utf-8")


def homepage_examples():
    """Use the same snapshot as the linked record pages and address downloads."""
    counts = catalog["demoSampleCounts"]
    scope = "、".join(f"{label} {counts[kind]} 条" for kind, label in RECORD_TYPE_LABELS.items())
    mit = next((
        record for record in catalog["records"]
        if record.get("recordType") == "ranking"
        and record.get("name") == "Massachusetts Institute of Technology"
        and record.get("source") == "THE"
        and record.get("board") == "world-university-rankings"
        and all(record.get(field) for field in ("year", "rankRaw", "scoreRaw", "sourceUrl"))
    ), None)
    ranking = ""
    if mit and mit["sourceUrl"].startswith("https://"):
        record_path = f'records/{quote(mit["id"], safe="")}.html'
        source = escape(mit["sourceUrl"], quote=True)
        ranking = (
            f'例如，<a href="{record_path}">麻省理工学院（Massachusetts Institute of Technology）</a>'
            f'在<a href="{source}" rel="noreferrer">泰晤士高等教育（THE）{escape(str(mit["year"]))} 年世界大学排名</a>'
            f'中位列第 {escape(str(mit["rankRaw"]))} 名，总分为 {escape(str(mit["scoreRaw"]))} 分。'
        )
    return {
        "SAMPLE_SCOPE": f"共 {len(catalog['records'])} 条演示样本，包括{scope}。",
        "RANKING_EXAMPLE": ranking,
        "ADDRESS_SCOPE": f"其中出国留学机构地址 {provider_counts['studyAbroad']} 条，留学考试培训地址 {provider_counts['examTraining']} 条。",
    }


def static_index(sources_path, data_path):
    html = index.replace(api_meta, f'<meta name="overedu-source" content="{catalog_api}">')
    html = html.replace('href="/sources"', f'href="{sources_path}"')
    about_href = sources_path.replace("sources.html", "about.html")
    links = (
        f'<a href="{about_href}">关于本站</a>　'
        f'<a href="{about_href}#corrections-title">联系与纠错</a>'
    )
    html = html.replace("<!-- ABOUT_LINKS -->", links)
    html = html.replace("<!-- SEO_RECORD_INDEX -->", static_record_index())
    for key, value in homepage_examples().items():
        html = html.replace(f"<!-- {key} -->", value)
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
- [关于目录与纠错联系](about.html)
- [来源索引 JSON](data/source-index.json)
- [数据集清单 JSON](data/collections.json)

## 使用口径

这是公开来源的整理快照。页面保留来源链接和核验状态，使用前请打开官方来源核对最新信息。未收录值使用 null 表示，样本数量和更新日期以对应 JSON 文件为准。
"""


(out / "index.html").write_text(static_index("sources.html", "data/"), encoding="utf-8")
(zhidu_out / "index.html").write_text(static_index("../sources.html", "../data/"), encoding="utf-8")


write_record_pages(out, "../")
# The compatibility copy lives one directory deeper than the root export.
# Keep its record-page links rooted at the published `/data` and `/index.html`
# files instead of creating broken `/zhidu/data` URLs.
write_record_pages(zhidu_out, "../../")
(out / "index.md").write_text(homepage_markdown(), encoding="utf-8")
(zhidu_out / "index.md").write_text(
    homepage_markdown().replace("(data/", "(../data/").replace("(sources.html)", "(../sources.html)")
    .replace("(about.html)", "(../about.html)"), encoding="utf-8"
)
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


def write_about_page():
    """Publish truthful site scope and a working public correction channel."""
    canonical = f'<link rel="canonical" href="{escape(canonical_base + "/about.html", quote=True)}">' if indexable else ""
    robots_tag = "index,follow" if indexable else "noindex,follow"
    issue_url = "https://github.com/dong537/overedu/issues/new"
    html = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>关于与联系｜知渡国际教育信源</title>
  <meta name="description" content="了解知渡国际教育信源的目录范围、数据来源口径和公开纠错方式。">
  <meta name="robots" content="{robots_tag}">
  {canonical}
  <style>
    :root {{ color-scheme: light; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color: #172b3e; background: #f5f7f8; }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; line-height: 1.7; }}
    header, main {{ width: min(100% - 40px, 860px); margin-inline: auto; }}
    header {{ padding: 24px 0; border-bottom: 1px solid #dce3e8; }}
    header nav {{ display: flex; flex-wrap: wrap; gap: 20px; }}
    a {{ color: #075985; text-underline-offset: 3px; }}
    main {{ padding: 48px 0 72px; }}
    h1 {{ max-width: 700px; font-size: clamp(2rem, 5vw, 3.4rem); line-height: 1.16; letter-spacing: -.035em; }}
    h2 {{ margin-top: 42px; font-size: 1.25rem; }}
    p {{ max-width: 72ch; color: #43586b; }}
    .contact {{ margin-top: 20px; padding: 20px 24px; border: 1px solid #cbd8e1; border-radius: 14px; background: white; }}
    .contact a {{ display: inline-block; margin-top: 8px; font-weight: 650; }}
    footer {{ padding: 20px 0; border-top: 1px solid #dce3e8; color: #5b6c7b; font-size: .9rem; }}
  </style>
</head>
<body>
  <header><nav aria-label="页面导航"><a href="index.html">国际教育信源首页</a><a href="sources.html">政策与来源</a></nav></header>
  <main>
    <p>知渡国际教育信源</p>
    <h1>关于本目录与数据联系</h1>
    <p>本网站按公开来源整理国际院校与考点、大学排名、专业项目、中外合作办学和国际教育服务机构信息，提供可检索页面、来源索引和机器可读文件。</p>
    <section aria-labelledby="scope-title">
      <h2 id="scope-title">数据范围与使用口径</h2>
      <p>目录中的不同类别来自各自的来源和快照。当前院校、排名、专业项目与中外合作办学页面包含演示样本；服务机构地址清单覆盖所提供的出国留学机构与留学考试培训资料。数据数量和字段范围见首页与对应 JSON 清单。</p>
      <p>页面保留来源名称、链接和可用的原始字段。来源页面可能更新，空值表示当前记录未收录。请在作出申请、选校或服务决定前核对原始发布方的信息。更多来源、核验状态与方法见<a href="sources.html">政策与来源目录</a>。</p>
    </section>
    <section aria-labelledby="corrections-title">
      <h2 id="corrections-title">纠错与联系</h2>
      <p>如发现记录错误、来源链接失效或页面功能问题，可在项目公开仓库提交反馈。请提供页面链接、记录名称和可核对的来源依据，方便维护者复查。</p>
      <div class="contact"><strong>公开问题反馈</strong><br><a href="{issue_url}" target="_blank" rel="noopener noreferrer">在 GitHub 提交纠错或网站问题 ↗</a><p>反馈内容会在 GitHub 公开显示，请勿提交个人敏感信息、登录凭证或未经授权的材料。</p></div>
    </section>
  </main>
  <footer><div>国际教育信源目录 · 数据快照请以原始来源为准</div></footer>
</body>
</html>
'''
    (out / "about.html").write_text(html, encoding="utf-8")


write_about_page()


def write_discovery_files():
    """Write the crawl entry points for the exported static site."""
    if indexable:
        robots_text = "User-agent: *\nAllow: /\nSitemap: " + canonical_base + "/sitemap.xml\n"
    else:
        robots_text = "User-agent: *\nDisallow: /\n"
    (out / "robots.txt").write_text(robots_text, encoding="utf-8")

    urls = [canonical_base, canonical_base + "/sources.html", canonical_base + "/about.html"] if indexable else []
    if indexable:
        urls.extend(
            canonical_base + "/records/" + quote(str(record["id"]), safe="") + ".html"
            for record in catalog["records"]
        )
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
