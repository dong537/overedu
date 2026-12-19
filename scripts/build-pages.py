"""Export the interactive site with the same public data used by overedu."""
import json
from pathlib import Path
from shutil import copyfile, copytree

root = Path(__file__).resolve().parents[1]
frontend = root / "public" / "zhidu"
data = root / "public" / "data"
out = root / "out"
catalog = json.loads((data / "catalog-preview.json").read_text(encoding="utf-8"))
assert catalog["records"], "No school records found"
copytree(frontend, out, dirs_exist_ok=True, ignore=lambda path, names: {".zhidu-generated", "data"})
for name in ("catalog-preview.json", "catalog.schema.json", "manifest.json", "manifest.schema.json"):
    (out / "data").mkdir(exist_ok=True)
    copyfile(data / name, out / "data" / name)
index = (frontend / "index.html").read_text(encoding="utf-8")
assert 'content="/api/schools"' in index
(out / "index.html").write_text(
    index.replace('content="/api/schools"', 'content="data/catalog-preview.json"'),
    encoding="utf-8",
)
(out / ".nojekyll").touch()
