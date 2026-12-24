"""Export the interactive site with the same public data used by overedu."""
import json
import os
from html import escape
from pathlib import Path
from shutil import copyfile, copytree, rmtree
from subprocess import run

root = Path(__file__).resolve().parents[1]
frontend = root / "public" / "zhidu"
data = root / "public" / "data"
out = root / "out"
catalog = json.loads((data / "catalog-preview.json").read_text(encoding="utf-8"))
assert catalog["records"], "No school records found"
retired_portal_files = {"data.js", "details.js", "editorial.js", "portal.js"}
retired_assets = {"portraits.json", "photos.txt", "school-photos.txt", "images"}
ignored = {".zhidu-generated", "data", *retired_portal_files, *retired_assets}
copytree(frontend, out, dirs_exist_ok=True, ignore=lambda path, names: ignored.intersection(names))
zhidu_out = out / "zhidu"
copytree(frontend, zhidu_out, dirs_exist_ok=True, ignore=lambda path, names: ignored.intersection(names))
for target in (out, zhidu_out):
    for name in retired_portal_files | retired_assets:
        path = target / name
        if path.is_dir():
            rmtree(path)
        else:
            path.unlink(missing_ok=True)
    image_dir = target / "images"
    image_dir.mkdir(exist_ok=True)
    for image_name in ("cam2.jpg", "mit7.jpg", "oxford12.jpg", "harvard4.jpg"):
        copyfile(frontend / "images" / image_name, image_dir / image_name)
(out / "data").mkdir(exist_ok=True)
for name in (
    "catalog-preview.json", "catalog.schema.json", "manifest.json", "manifest.schema.json",
    "policies.json", "policies.schema.json", "catalog-evidence.json", "catalog-evidence.schema.json",
    "ranking-methods.json", "ranking-methods.schema.json", "source-index.schema.json",
    "open-education.json", "open-education.schema.json", "collections.json", "collections.schema.json",
):
    copyfile(data / name, out / "data" / name)
copytree(data / "collections", out / "data" / "collections", dirs_exist_ok=True)
index = (frontend / "index.html").read_text(encoding="utf-8")
assert 'content="/api/catalog"' in index
site_url = os.environ.get("NEXT_PUBLIC_SITE_URL", "").rstrip("/")
indexable = os.environ.get("SITE_INDEXABLE") == "true" and bool(site_url)
robots = '<meta name="robots" content="index,follow" />' if indexable else '<meta name="robots" content="noindex,nofollow" />'
canonical = f'<link rel="canonical" href="{escape(site_url + "/", quote=True)}" />' if indexable else ""
def static_index(snapshot_path, sources_path):
    html = index.replace('content="/api/catalog"', f'content="{snapshot_path}"')
    html = html.replace('href="/sources"', f'href="{sources_path}"')
    metadata = "\n".join(line for line in (robots, canonical) if line)
    return html.replace("</head>", f"    {metadata}\n  </head>")


(out / "index.html").write_text(static_index("data/catalog-preview.json", "sources.html"), encoding="utf-8")
(zhidu_out / "index.html").write_text(static_index("../data/catalog-preview.json", "../sources.html"), encoding="utf-8")
run(["node", str(root / "scripts" / "build-sources.mjs")], check=True)
llms = (root / "public" / "llms.txt").read_text(encoding="utf-8")
llms = llms.replace("/api/sources", "data/source-index.json").replace("/sources#", "sources.html#").replace("(/sources)", "(sources.html)").replace("(/data/", "(data/").replace("(/)", "(index.html)")
llms = "\n".join(line for line in llms.splitlines() if "(/api/" not in line)
(out / "llms.txt").write_text(llms + "\n", encoding="utf-8")
(out / ".nojekyll").touch()
