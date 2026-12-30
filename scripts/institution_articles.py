"""Institution directory matching and static article export for overedu."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import os
import re
import struct
import unicodedata
import zlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict


ROOT = Path(__file__).resolve().parents[1]
ARTICLE_DIR = "content/articles"
LEGACY_ARTICLE_DIR = "content/institution-articles"
MEDIA_DIR = "public/zhidu/images/articles"
LEGACY_MEDIA_DIR = "public/zhidu/images/institution-articles"
ARTICLE_CATEGORIES = {"merchant", "science", "consultation"}
ARTICLE_CATEGORY_LABELS = {
    "merchant": "商家文章",
    "science": "科普文章",
    "consultation": "咨询文章",
}
CATALOG_FILES = tuple("public/data/" + name for name in (
    "verified-institutions.json",
    "service-providers.json",
    "commercial-institutions-manifest.json",
    "commercial-institutions-source-records.jsonl.gz",
    "commercial-institutions-name-index.jsonl.gz",
))
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
CREDENTIAL = re.compile(r"(?:github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,})")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff]")
WINDOWS_DEVICE = re.compile(r"(?i)(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?")
MAX_IMAGES = 3
MAX_IMAGE_BYTES = 2 * 1024 * 1024
MAX_IMAGE_PIXELS = 8_000_000
MAX_DRAFT_BYTES = 300 * 1024
ARTICLE_FIELDS = {
    "schemaVersion", "institutionId", "institutionName", "region", "slug",
    "institution", "title", "body", "author", "publishedAt", "images",
}
CLASSIFIED_ARTICLE_FIELDS = ARTICLE_FIELDS | {"category"}


class ArticleError(ValueError):
    pass


class MatchError(ArticleError):
    def __init__(self, message, candidates=()):
        self.candidates = [item.candidate() for item in candidates]
        super().__init__(message + (
            "\n权威目录候选\n" + json.dumps(self.candidates, ensure_ascii=False, indent=2)
            if self.candidates else ""
        ))


@dataclass(frozen=True)
class Institution:
    id: str
    names: tuple[str, ...]
    regions: tuple[str, ...]
    kind: str
    route_id: str
    source: str
    address: str | None = None
    url: str | None = None

    def candidate(self):
        return {
            "institutionId": self.id, "names": self.names, "regions": self.regions,
            "source": self.source, "address": self.address, "sourceUrl": self.url,
            "regionStatus": "record-source" if self.regions else "not-published",
        }


Directory = Dict[str, Institution]


def read_json(payload):
    def check_keys(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ArticleError("JSON 含重复字段。")
        return result

    try:
        return json.loads(payload, object_pairs_hook=check_keys)
    except (UnicodeError, json.JSONDecodeError):
        raise ArticleError("JSON 编码或格式不正确。") from None


def repo_path(root, relative):
    """Reject links even if they currently resolve inside the checkout."""
    path = root
    for part in relative.split("/"):
        path = path / part
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise ArticleError(f"文章或目录路径不能使用链接：{relative}")
    return path


def load_directory(root: Path) -> Directory:
    verified, providers, manifest, raw_records, raw_names = [
        repo_path(root, path) for path in CATALOG_FILES
    ]
    files = read_json(manifest.read_bytes())["files"]

    def rows(file, file_key):
        content = file.read_bytes()
        meta = files[file_key]
        if (hashlib.sha256(content).hexdigest() != meta["sha256"]
                or len(content) != meta["downloadBytes"]):
            raise ArticleError("商业机构公开文件与清单不一致。")
        decoded = gzip.decompress(content)
        lines = decoded.splitlines()
        if len(decoded) != meta["uncompressedBytes"] or len(lines) != meta["recordCount"]:
            raise ArticleError("商业机构公开文件记录数或长度与清单不一致。")
        return (read_json(line) for line in lines)

    groups = {}
    for group in rows(raw_names, "nameIndex"):
        for record_id in group["sourceRecordIds"]:
            if record_id in groups or not ID.fullmatch(group["organizationId"]):
                raise ArticleError("商业机构名称索引绑定异常。")
            groups[record_id] = group

    def values(record, *keys):
        return tuple(dict.fromkeys(
            record[key].strip() for key in keys if isinstance(record.get(key), str) and record[key].strip()
        ))

    directory = {}

    def add(record):
        if not ID.fullmatch(record.id) or record.id in directory or not record.names:
            raise ArticleError("权威目录包含无效或冲突的机构标识。")
        directory[record.id] = record

    for row in rows(raw_records, "sourceRecords"):
        record_id = row["recordId"]
        if record_id not in groups:
            raise ArticleError("商业机构缺少详情路由。")
        group = groups.pop(record_id)
        record_regions = values(row, "country", "countryEn", "province", "city", "sourceRegionLabel")
        if not record_regions and group["sourceRecordCount"] == 1:
            record_regions = tuple(dict.fromkeys(
                value.strip()
                for field in ("countries", "cities")
                for value in group.get(field, [])
                if isinstance(value, str) and value.strip()
            ))
        add(Institution(
            record_id, values(row, "organizationNameRaw", "sourceLegalName"),
            record_regions,
            "commercialInstitution", group["organizationId"], row["sourceId"],
            url=row.get("sourceUrl"),
        ))
    if groups:
        raise ArticleError("商业机构索引含找不到的来源记录。")

    for row in read_json(providers.read_bytes())["records"]:
        add(Institution(
            row["id"], values(row, "name"), values(row, "province", "city"),
            "serviceProvider", row["id"], row["source"], row.get("addressRaw"), row.get("sourceUrl"),
        ))

    verified_rows = read_json(verified.read_bytes())["records"]
    verified_ids = {row["id"] for row in verified_rows}
    if len(verified_ids) != len(verified_rows):
        raise ArticleError("官网核验目录包含重复标识。")
    for row in verified_rows:
        if row["recordType"] != "institution":
            continue
        aliases = tuple(alias for alias in row.get("aliases") or [] if isinstance(alias, str) and alias.strip())
        add(Institution(
            row["id"], values(row, "name", "nameZh", "nameEn", "nameEnRaw", "nameZhRaw") + aliases,
            values(row, "country", "region", "province", "city"), "institution", row["id"],
            row.get("source", ""), row.get("address"), row.get("sourceUrl"),
        ))
    return directory


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def checked_text(value, field, limit, *, multiline=False):
    if not isinstance(value, str):
        raise ArticleError(f"{field} 必须为文本。")
    value = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not value or len(value) > limit or CONTROL.search(value) or (not multiline and "\n" in value):
        raise ArticleError(f"{field} 为空、过长或含非法字符。")
    if CREDENTIAL.search(value):
        raise ArticleError(f"{field} 疑似含 GitHub 凭证。")
    return value


def checked_region(region):
    if isinstance(region, str):
        region = [region]
    if not isinstance(region, list) or not 1 <= len(region) <= 4:
        raise ArticleError("region 必须为地区名称或 1 至 4 个地区名称。")
    parts = [checked_text(part, "region", 100) for part in region]
    if len(set(map(normalized, parts))) != len(parts):
        raise ArticleError("region 含重复地区。")
    return parts


def match_institution(directory, name, region, institution_id=None):
    name = normalized(checked_text(name, "institutionName", 350))
    regions = set(map(normalized, checked_region(region)))
    named = [
        item for item in directory.values()
        if any(name == normalized(alias) for alias in item.names)
    ]
    if institution_id is not None:
        if not isinstance(institution_id, str) or not ID.fullmatch(institution_id):
            raise MatchError("机构 ID 格式无效。")
        named_for_match = [item for item in named if item.id == institution_id]
    else:
        named_for_match = named
    matching = [item for item in named_for_match if regions <= set(map(normalized, item.regions))]
    if len(matching) == 1:
        return matching[0]
    candidates = matching or named
    if institution_id in directory and directory[institution_id] not in candidates:
        candidates = [directory[institution_id], *candidates]
    if len(matching) > 1:
        raise MatchError("机构名称和地区有多个匹配。核对候选后填写其 institutionId，再运行发布。", candidates)
    raise MatchError("无符合名称和地区的机构。请核对目录原始地区和值；地区未收录的记录不能发布。", candidates)


def checked_slug(value):
    value = checked_text(value, "slug", 80)
    if not SLUG.fullmatch(value) or WINDOWS_DEVICE.fullmatch(value):
        raise ArticleError("slug 仅支持小写英文字母、数字和连接用的连字符。")
    return value


def checked_time(value):
    value = checked_text(value, "publishedAt", 20)
    if not UTC.fullmatch(value):
        raise ArticleError("publishedAt 必须使用 YYYY-MM-DDTHH:MM:SSZ。")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ArticleError("publishedAt 日期无效。") from None
    return value


def article_path(article):
    if article.get("schemaVersion") == 2:
        category = checked_category(article.get("category"))
        return f'{ARTICLE_DIR}/{category}/{article["institutionId"]}/{article["slug"]}.json'
    return f'{LEGACY_ARTICLE_DIR}/{article["institutionId"]}/{article["slug"]}.json'


def article_fingerprint(article):
    key = [article["institutionId"], normalized(article["title"]), normalized(article["body"])]
    return hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest()


def media_directory(article):
    if article.get("schemaVersion") == 2:
        category = checked_category(article.get("category"))
        return f'{MEDIA_DIR}/{category}/{article["institutionId"]}/{article["slug"]}'
    return f'{LEGACY_MEDIA_DIR}/{article["institutionId"]}/{article["slug"]}'


def checked_category(value):
    if not isinstance(value, str) or value not in ARTICLE_CATEGORIES:
        raise ArticleError("category 必须是 merchant、science 或 consultation。")
    return value


def content_roots(root):
    return (repo_path(root, ARTICLE_DIR), repo_path(root, LEGACY_ARTICLE_DIR))


def media_roots(root):
    return (repo_path(root, MEDIA_DIR), repo_path(root, LEGACY_MEDIA_DIR))


def validate_institution_snapshot(article, directory):
    snapshot = article["institution"]
    expected_keys = {"id", "name", "names", "regions", "source", "sourceUrl", "address", "kind"}
    if not isinstance(snapshot, dict) or set(snapshot) != expected_keys:
        raise ArticleError("机构匹配快照字段不符合 schema。")
    if snapshot["id"] != article["institutionId"]:
        raise ArticleError("文章机构 ID 与匹配快照不一致。")
    names = snapshot["names"]
    if (not isinstance(names, list) or not names or len(names) > 100
            or any(not isinstance(name, str) for name in names)):
        raise ArticleError("机构匹配快照名称列表无效。")
    names = [checked_text(name, "机构目录名称", 350) for name in names]
    if snapshot["name"] != names[0] or len(set(map(normalized, names))) != len(names):
        raise ArticleError("机构匹配快照的标准名称或别名有重复、错误。")
    region_values = snapshot["regions"]
    if not isinstance(region_values, list) or not 1 <= len(region_values) <= 8:
        raise ArticleError("机构匹配快照地区列表无效。")
    regions = [checked_text(region, "机构目录地区", 100) for region in region_values]
    if (len(set(map(normalized, regions))) != len(regions)
            or not set(map(normalized, article["region"])) <= set(map(normalized, regions))):
        raise ArticleError("文章提交地区不包含在机构匹配快照的权威地区中。")
    if not any(normalized(article["institutionName"]) == normalized(name) for name in names):
        raise ArticleError("文章机构名称不属于匹配快照的名称或别名。")
    if snapshot["kind"] not in {"institution", "serviceProvider", "commercialInstitution"}:
        raise ArticleError("机构匹配快照类型无效。")
    source = checked_text(snapshot["source"], "机构来源", 200)
    for key in ("sourceUrl", "address"):
        if snapshot[key] is not None and not isinstance(snapshot[key], str):
            raise ArticleError(f"机构匹配快照 {key} 类型无效。")
        if isinstance(snapshot[key], str) and CONTROL.search(snapshot[key]):
            raise ArticleError(f"机构匹配快照 {key} 含非法字符。")
    known = directory.get(snapshot["id"])
    if known is not None:
        expected = {
            "id": known.id, "name": known.names[0], "names": list(known.names),
            "regions": list(known.regions), "source": known.source,
            "sourceUrl": known.url, "address": known.address, "kind": known.kind,
        }
        if snapshot != expected:
            raise ArticleError("机构匹配快照与仓库中的权威目录不一致。")
        return known
    if snapshot["kind"] != "institution" or not re.fullmatch(r"institution-(?:[0-9a-f]{12}|[0-9a-f]{24})", snapshot["id"]):
        raise ArticleError("机构 ID 不存在于已发布目录或本地权威文件。")
    return Institution(
        snapshot["id"], tuple(names), tuple(regions), snapshot["kind"], snapshot["id"],
        source, snapshot["address"], snapshot["sourceUrl"],
    )


def validate_article(article, directory):
    if (not isinstance(article, dict) or type(article.get("schemaVersion")) is not int
            or article.get("schemaVersion") not in {1, 2}):
        raise ArticleError("文章字段不符合 schema。")
    expected_fields = ARTICLE_FIELDS if article["schemaVersion"] == 1 else CLASSIFIED_ARTICLE_FIELDS
    if set(article) != expected_fields:
        raise ArticleError("文章字段不符合 schema。")
    if article["schemaVersion"] == 2:
        checked_category(article["category"])
    if not isinstance(article["institutionId"], str):
        raise ArticleError("文章缺少稳定机构 ID。")
    institution = validate_institution_snapshot(article, directory)
    if institution.id in directory:
        institution = match_institution(directory, article["institutionName"], article["region"], article["institutionId"])
    if (article.get("category") == "merchant"
            and institution.kind not in {"commercialInstitution", "serviceProvider"}):
        raise ArticleError("商家文章必须绑定到权威目录中的商业机构或服务机构。")
    canonical = {
        "institutionName": checked_text(article["institutionName"], "institutionName", 350),
        "region": checked_region(article["region"]),
        "slug": checked_slug(article["slug"]),
        "title": checked_text(article["title"], "title", 180),
        "body": checked_text(article["body"], "body", 50000, multiline=True),
        "author": checked_text(article["author"], "author", 120),
        "publishedAt": checked_time(article["publishedAt"]),
    }
    if any(article[key] != value for key, value in canonical.items()):
        raise ArticleError("文章字段格式未规范化。")
    images = article["images"]
    if not isinstance(images, list) or len(images) > MAX_IMAGES:
        raise ArticleError(f"每篇文章最多可附 {MAX_IMAGES} 张图片。")
    for number, item in enumerate(images, 1):
        if (not isinstance(item, dict) or set(item) != {"file", "alt"} or not isinstance(item["file"], str)
                or not re.fullmatch(rf"{number:02d}\.(png|jpg|webp)", item["file"])):
            raise ArticleError("图片引用必须使用发布工具生成的顺序文件名。")
        if item["alt"] != checked_text(item["alt"], "图片说明", 250):
            raise ArticleError("图片说明格式未规范化。")
    return institution


def png_image(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    offset = 8
    header = None
    idat_chunks = []
    idat_started = False
    idat_finished = False
    palette_seen = False
    while offset + 12 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, offset)
        end = offset + 12 + size
        if end > len(data):
            return False
        if zlib.crc32(data[offset + 4:end - 4]) != int.from_bytes(data[end - 4:end], "big"):
            return False
        if offset == 8:
            if kind != b"IHDR" or size != 13:
                return False
            header = struct.unpack_from(">IIBBBBB", data, offset + 8)
            width, height, bit_depth, color_type, compression, filtering, interlace = header
            depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                      4: (8, 16), 6: (8, 16)}
            if (not valid_dimensions(width, height) or color_type not in depths
                    or bit_depth not in depths[color_type] or compression != 0
                    or filtering != 0 or interlace not in (0, 1)):
                return False
        if kind == b"PLTE":
            if header is None or idat_started or not 0 < size <= 768 or size % 3:
                return False
            palette_seen = True
        if kind == b"IDAT":
            if header is None or idat_finished or (header[3] == 3 and not palette_seen):
                return False
            idat_started = True
            if size:
                idat_chunks.append(data[offset + 8:end - 4])
        elif idat_started and kind != b"IEND":
            idat_finished = True
        if kind == b"acTL":
            return False
        if kind == b"IEND":
            if not idat_chunks or size != 0 or end != len(data) or header is None:
                return False
            width, height, bit_depth, color_type, _compression, _filtering, interlace = header
            channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
            passes = ((0, 0, 1, 1),) if interlace == 0 else (
                (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
                (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2),
            )
            rows = []
            scanline_bytes = 0
            for start_x, start_y, step_x, step_y in passes:
                pass_width = max(0, (width - start_x + step_x - 1) // step_x)
                pass_height = max(0, (height - start_y + step_y - 1) // step_y)
                if pass_width and pass_height:
                    row_bytes = (pass_width * channels * bit_depth + 7) // 8
                    rows.append((row_bytes, pass_height))
                    scanline_bytes += pass_height * (row_bytes + 1)
            if scanline_bytes > MAX_IMAGE_PIXELS * 8 + height:
                return False
            try:
                decoder = zlib.decompressobj()
                pixels = decoder.decompress(b"".join(idat_chunks), scanline_bytes + 1)
                if (len(pixels) != scanline_bytes or not decoder.eof
                        or decoder.unused_data or decoder.unconsumed_tail):
                    return False
            except zlib.error:
                return False
            cursor = 0
            for row_bytes, row_count in rows:
                for _ in range(row_count):
                    if pixels[cursor] > 4:
                        return False
                    cursor += row_bytes + 1
            return cursor == len(pixels)
        offset = end
    return False


def valid_dimensions(width, height):
    return 0 < width <= 8192 and 0 < height <= 8192 and width * height <= MAX_IMAGE_PIXELS


def jpeg_image(data):
    if not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        return False
    offset = 2
    has_frame = False
    while offset + 4 <= len(data):
        if data[offset] != 255:
            return False
        offset += 1
        while offset < len(data) and data[offset] == 255:
            offset += 1
        if offset + 2 >= len(data):
            return False
        marker = data[offset]
        offset += 1
        size = int.from_bytes(data[offset:offset + 2], "big")
        end = offset + size
        if size < 2 or end >= len(data):
            return False
        if marker in (0xc0, 0xc1, 0xc2):
            if size < 8:
                return False
            height, width = struct.unpack_from(">HH", data, offset + 3)
            has_frame = valid_dimensions(width, height)
        if marker == 0xda:
            return has_frame and size >= 6 and end < len(data) - 2
        offset = end
    return False


def webp_image(data):
    if len(data) < 26 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return False
    if int.from_bytes(data[4:8], "little") != len(data) - 8:
        return False
    offset = 12
    frame = False
    while offset + 8 <= len(data):
        kind = data[offset:offset + 4]
        size = int.from_bytes(data[offset + 4:offset + 8], "little")
        begin = offset + 8
        end = begin + size + size % 2
        if end > len(data) or kind in (b"ANIM", b"ANMF"):
            return False
        if kind == b"VP8 " and size > 10 and data[begin + 3:begin + 6] == b"\x9d\x01\x2a":
            width, height = struct.unpack_from("<HH", data, begin + 6)
            frame = valid_dimensions(width & 0x3fff, height & 0x3fff)
        if kind == b"VP8L" and size > 5 and data[begin] == 0x2f:
            lengths = int.from_bytes(data[begin + 1:begin + 5], "little")
            frame = valid_dimensions(1 + (lengths & 0x3fff), 1 + ((lengths >> 14) & 0x3fff))
        if kind == b"VP8X":
            if size != 10 or data[begin] & 0x02:
                return False
            width = 1 + int.from_bytes(data[begin + 4:begin + 7], "little")
            height = 1 + int.from_bytes(data[begin + 7:begin + 10], "little")
            if not valid_dimensions(width, height):
                return False
        offset = end
    return frame and offset == len(data)


def check_image(data, extension):
    validators = {".png": png_image, ".jpg": jpeg_image, ".webp": webp_image}
    if extension not in validators:
        raise ArticleError("图片只支持 PNG、JPEG 和静态 WebP。")
    if not 0 < len(data) <= MAX_IMAGE_BYTES:
        raise ArticleError("每张图片必须小于或等于 2 MiB。")
    if not validators[extension](data):
        raise ArticleError("图片内容、尺寸或扩展名校验失败。")


def bounded_file(path, limit, label):
    if not path.is_file() or path.stat().st_size > limit:
        raise ArticleError(f"{label}不存在、格式错误或超过大小限制。")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ArticleError(f"{label}超过大小限制。")
    return data


def read_draft(draft_path):
    draft = read_json(bounded_file(draft_path, MAX_DRAFT_BYTES, "草稿"))
    required = {"title", "body", "author", "institutionName", "region"}
    allowed = required | {"category", "institutionId", "slug", "publishedAt", "images"}
    if not isinstance(draft, dict) or not required <= draft.keys() or not draft.keys() <= allowed:
        raise ArticleError("草稿缺少必填字段或包含未知字段。")
    if "category" not in draft:
        raise ArticleError("草稿缺少 category。AI 需先按内容分类为 merchant、science 或 consultation。")
    checked_category(draft["category"])
    return draft


def prepare_article(draft_path: Path, directory: Directory):
    draft = read_draft(draft_path)
    name = checked_text(draft["institutionName"], "institutionName", 350)
    region = checked_region(draft["region"])
    institution = match_institution(directory, name, region, draft.get("institutionId"))
    category = checked_category(draft["category"])
    if category == "merchant" and institution.kind not in {"commercialInstitution", "serviceProvider"}:
        raise ArticleError("商家文章必须绑定到权威目录中的商业机构或服务机构。")
    title = checked_text(draft["title"], "title", 180)
    title_hash = hashlib.sha256(normalized(title).encode()).hexdigest()[:20]
    article = {
        "schemaVersion": 2, "category": category,
        "institutionId": institution.id, "institutionName": name,
        "region": region,
        "institution": {
            "id": institution.id, "name": institution.names[0], "names": list(institution.names),
            "regions": list(institution.regions), "source": institution.source,
            "sourceUrl": institution.url, "address": institution.address, "kind": institution.kind,
        },
        "slug": draft.get("slug", "article-" + title_hash), "title": title,
        "body": checked_text(draft["body"], "body", 50000, multiline=True),
        "author": checked_text(draft["author"], "author", 120),
        "publishedAt": draft.get("publishedAt", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")),
        "images": [],
    }
    checked_slug(article["slug"])
    images = draft.get("images", [])
    if not isinstance(images, list) or len(images) > MAX_IMAGES:
        raise ArticleError(f"每篇文章最多可附 {MAX_IMAGES} 张图片。")
    files = {}
    for number, item in enumerate(images, 1):
        if not isinstance(item, dict) or set(item) != {"file", "alt"}:
            raise ArticleError("每张图片均需本地文件名和说明。")
        file = checked_text(item["file"], "图片文件名", 150)
        if (file != item["file"] or file in {".", ".."} or file.endswith(".")
                or re.search(r'[/\\:<>"|?*\t]', file) or WINDOWS_DEVICE.fullmatch(file)):
            raise ArticleError("图片文件必须与草稿放在同一目录，并使用安全文件名。")
        path = repo_path(draft_path.parent, file)
        extension = path.suffix.lower()
        if extension == ".jpeg":
            extension = ".jpg"
        data = bounded_file(path, MAX_IMAGE_BYTES, "图片")
        check_image(data, extension)
        name = f"{number:02d}{extension}"
        article["images"].append({"file": name, "alt": checked_text(item["alt"], "图片说明", 250)})
        files[media_directory(article) + "/" + name] = data
    validate_article(article, directory)
    files[article_path(article)] = (json.dumps(article, ensure_ascii=False, indent=2) + "\n").encode()
    return article, files


def tracked_files(path):
    if not path.exists():
        return set()
    if not path.is_dir():
        raise ArticleError("文章或图片根路径必须是目录。")
    files = set()
    for entry in path.iterdir():
        relative = repo_path(path, entry.name)
        if relative.is_dir():
            files.update(tracked_files(relative))
        elif relative.is_file():
            files.add(relative)
        else:
            raise ArticleError("文章或图片目录包含非普通文件。")
    return files


def load_articles(root: Path, directory: Directory):
    contents = content_roots(root)
    media_directories = media_roots(root)
    actual_media = set().union(*(tracked_files(path) for path in media_directories))
    entries = []
    required_media = set()
    fingerprints = set()
    for path in sorted(set().union(*(tracked_files(path) for path in contents))):
        article = read_json(bounded_file(path, MAX_DRAFT_BYTES, "文章"))
        institution = validate_article(article, directory)
        if path.relative_to(root).as_posix() != article_path(article):
            raise ArticleError("文章路径与机构 ID 或 slug 不一致。")
        fingerprint = article_fingerprint(article)
        if fingerprint in fingerprints:
            raise ArticleError("机构目录下出现重复文章。")
        fingerprints.add(fingerprint)
        for image in article["images"]:
            image_path = repo_path(root, media_directory(article) + "/" + image["file"])
            if image_path not in actual_media:
                raise ArticleError("文章引用的图片不存在。")
            check_image(bounded_file(image_path, MAX_IMAGE_BYTES, "图片"), image_path.suffix)
            required_media.add(image_path)
        entries.append((article, institution))
    if actual_media != required_media:
        raise ArticleError("文章图片目录存在未被引用的文件。")
    return entries


def render_page(article, institution, images, canonical=None):
    title, author, published = (html.escape(article[key]) for key in ("title", "author", "publishedAt"))
    identity = html.escape(institution.id)
    route = f"#kind={institution.kind}&amp;record={institution.route_id}&amp;view=schools"
    organization = html.escape(institution.names[0])
    category = ARTICLE_CATEGORY_LABELS.get(article.get("category"), "机构文章")
    category_label = html.escape(category)
    root_prefix = "../" * (4 if article.get("schemaVersion") == 2 else 3)
    canonical_tag = f'<link rel="canonical" href="{html.escape(canonical, quote=True)}">\n' if canonical else ""
    description = f'{article["title"]}｜{institution.names[0]}的{category}'
    image_urls = []
    if canonical:
        site_root = canonical.split("/institution-articles/", 1)[0]
        image_urls = [f"{site_root}/{path.lstrip('/')}" for path in images]
    article_schema = {
        "@type": "Article",
        "headline": article["title"],
        "description": description,
        "inLanguage": "zh-CN",
        "articleSection": category,
        "datePublished": article["publishedAt"],
        "dateModified": article["publishedAt"],
        "articleBody": article["body"],
        "wordCount": len(re.findall(r"\S+", article["body"])),
        "author": {"@type": "Person", "name": article["author"]},
        "publisher": {
            "@type": "Organization",
            "name": "知渡国际教育信源",
            "logo": {"@type": "ImageObject", "url": f"{root_prefix}zhidu/world.webp"},
        },
        "about": {"@type": "EducationalOrganization", "name": institution.names[0]},
    }
    breadcrumb_items = [
        {"@type": "ListItem", "position": 1, "name": "国际教育信源"},
        {"@type": "ListItem", "position": 2, "name": institution.names[0]},
        {"@type": "ListItem", "position": 3, "name": article["title"]},
    ]
    if canonical:
        site_root = canonical.split("/institution-articles/", 1)[0]
        article_schema["publisher"]["url"] = site_root
        article_schema["publisher"]["@id"] = f"{site_root}#organization"
        article_schema["publisher"]["logo"] = {
            "@type": "ImageObject",
            "url": f"{site_root}/zhidu/world.webp",
        }
        article_schema["mainEntityOfPage"] = {"@type": "WebPage", "@id": canonical}
        article_schema["url"] = canonical
        article_schema["@id"] = f"{canonical}#article"
        breadcrumb_items[0]["item"] = site_root
        breadcrumb_items[1]["item"] = canonical
        breadcrumb_items[2]["item"] = canonical
    breadcrumb_schema = {
        "@type": "BreadcrumbList",
        "itemListElement": breadcrumb_items,
    }
    if canonical:
        breadcrumb_schema["@id"] = f"{canonical}#breadcrumb"
    if image_urls:
        article_schema["image"] = image_urls
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": [article_schema, breadcrumb_schema]},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    social_lines = [
        '<meta property="og:type" content="article">',
        '<meta property="og:locale" content="zh_CN">',
        '<meta property="og:site_name" content="知渡国际教育信源">',
        f'<meta property="og:title" content="{html.escape(article["title"], quote=True)}">',
        f'<meta property="og:description" content="{html.escape(description, quote=True)}">',
        f'<meta property="article:published_time" content="{published}">',
        f'<meta property="article:modified_time" content="{published}">',
        f'<meta property="article:author" content="{author}">',
        f'<meta property="article:section" content="{category_label}">',
        f'<meta name="author" content="{author}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{html.escape(article["title"], quote=True)}">',
        f'<meta name="twitter:description" content="{html.escape(description, quote=True)}">',
    ]
    if canonical:
        social_lines.append(f'<meta property="og:url" content="{html.escape(canonical, quote=True)}">')
    if image_urls:
        social_lines.extend([
            f'<meta property="og:image" content="{html.escape(image_urls[0], quote=True)}">',
            f'<meta property="og:image:alt" content="{html.escape(article["title"], quote=True)}">',
            f'<meta name="twitter:image" content="{html.escape(image_urls[0], quote=True)}">',
            f'<meta name="twitter:image:alt" content="{html.escape(article["title"], quote=True)}">',
        ])
    social_meta = "\n".join(social_lines)
    body = "".join(
        "<p>" + html.escape(paragraph).replace("\n", "<br>\n") + "</p>\n"
        for paragraph in re.split(r"\n[ \t]*\n+", article["body"])
    )
    for image_path, image in zip(images, article["images"]):
        alt = html.escape(image["alt"])
        body += f'<figure><img src="{root_prefix}{image_path}" alt="{alt}" loading="lazy"><figcaption>{alt}</figcaption></figure>\n'
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="overedu:institution-id" content="{identity}">
<title>{title} | {organization}</title>
{canonical_tag}<meta name="description" content="{html.escape(description, quote=True)}">
<meta name="robots" content="{"index,follow" if canonical else "noindex,follow"}">
{social_meta}<script type="application/ld+json">{schema}</script>
<link rel="stylesheet" href="{root_prefix}style.css">
</head>
<body>
<main class="institution-article-page">
<nav aria-label="面包屑"><a href="{root_prefix}index.html">国际教育信源</a> / <a href="{root_prefix}index.html{route}">{organization}</a> / <span aria-current="page">{category_label}</span></nav>
<article>
<header><p>{category_label}</p><h1>{title}</h1><p>{author} · <time datetime="{published}">{published}</time></p></header>
{body}</article>
</main>
</body>
</html>
"""


def export_articles(root: Path, targets):
    entries = load_articles(root, load_directory(root))
    canonical_base = (os.environ.get("NEXT_PUBLIC_CANONICAL_URL")
                      or os.environ.get("NEXT_PUBLIC_SITE_URL", "")).rstrip("/")
    if os.environ.get("SITE_INDEXABLE") != "true":
        canonical_base = ""
    for target in targets:
        output = target / "institution-articles"
        expected = {output / "index.json"}
        index = {"schemaVersion": 1, "institutions": {}}
        for article, institution in entries:
            if article.get("schemaVersion") == 2:
                relative = f'{article["category"]}/{institution.id}/{article["slug"]}/index.html'
            else:
                relative = f'{institution.id}/{article["slug"]}/index.html'
            page = repo_path(output, relative)
            image_root = "images/articles" if article.get("schemaVersion") == 2 else "images/institution-articles"
            category_prefix = f'{article["category"]}/' if article.get("schemaVersion") == 2 else ""
            images = [f'{image_root}/{category_prefix}{institution.id}/{article["slug"]}/{item["file"]}'
                      for item in article["images"]]
            expected.add(page)
            page.parent.mkdir(parents=True, exist_ok=True)
            canonical = f"{canonical_base}/institution-articles/{relative}" if canonical_base else None
            page.write_text(render_page(article, institution, images, canonical), encoding="utf-8")
            index["institutions"].setdefault(institution.id, []).append({
                "title": article["title"], "author": article["author"],
                "publishedAt": article["publishedAt"], "path": relative, "images": images,
                "category": article.get("category", "institution"),
            })
        for group in index["institutions"].values():
            group.sort(key=lambda item: (item["publishedAt"], item["path"]), reverse=True)
        for path in tracked_files(output) - expected:
            if path.name == ".gitignore":
                continue
            if path.name != "index.html":
                raise ArticleError("文章生成目录包含未知文件。")
            path.unlink()
        output.mkdir(parents=True, exist_ok=True)
        (output / "index.json").write_text(json.dumps(index, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description="校验并导出机构文章。")
    parser.add_argument("--output", type=Path, action="append")
    options = parser.parse_args()
    try:
        if options.output:
            count = export_articles(ROOT, options.output)
        else:
            count = len(load_articles(ROOT, load_directory(ROOT)))
    except (ArticleError, OSError) as error:
        parser.exit(1, f"{error}\n")
    print(f"已验证 {count} 篇机构文章")


if __name__ == "__main__":
    main()
