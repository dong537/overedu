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
indexable = os.environ.get("SITE_INDEXABLE") == "true" and bool(site_url)
robots = '<meta name="robots" content="index,follow" />' if indexable else '<meta name="robots" content="noindex,nofollow" />'
canonical = f'<link rel="canonical" href="{escape(site_url + "/", quote=True)}" />' if indexable else ""
def static_index(sources_path, data_path):
    html = index.replace(api_meta, f'<meta name="overedu-source" content="{catalog_api}">')
    html = html.replace('href="/sources"', f'href="{sources_path}"')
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
    metadata = "\n".join(line for line in (robots, canonical) if line)
    return html.replace("</head>", f"    {metadata}\n  </head>")


(out / "index.html").write_text(static_index("sources.html", "data/"), encoding="utf-8")
(zhidu_out / "index.html").write_text(static_index("../sources.html", "../data/"), encoding="utf-8")
run(["node", str(root / "scripts" / "build-sources.mjs")], check=True)
llms = (root / "public" / "llms.txt").read_text(encoding="utf-8")
llms = llms.replace("/api/sources", "data/source-index.json").replace("/sources#", "sources.html#").replace("(/sources)", "(sources.html)").replace("(/data/", "(data/").replace("(/)", "(index.html)")
llms = "\n".join(line for line in llms.splitlines() if "(/api/" not in line)
(out / "llms.txt").write_text(llms + "\n", encoding="utf-8")
(out / ".nojekyll").touch()
run([sys.executable, str(root / "scripts" / "institution_articles.py"),
     "--output", str(out), "--output", str(zhidu_out)], check=True)
