"""Validate an Overedu static release locally or against its public HTTPS URL."""

import argparse
from datetime import datetime
from html.parser import HTMLParser
import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen


SAFE_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,159}\Z")
SAFE_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ARTICLE_CATEGORIES = {"merchant", "science", "consultation"}
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
MAX_DOCUMENT_BYTES = 8 * 1024 * 1024
MAX_IMAGE_BYTES = 32 * 1024 * 1024


class PageMetadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.institution_id = None
        self.image_sources = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("name") == "overedu:institution-id":
            self.institution_id = values.get("content")
        if tag == "img" and values.get("src"):
            self.image_sources.append(values["src"])


def fail(message):
    raise ValueError(message)


def safe_relative_path(value):
    if not isinstance(value, str) or not value or "\\" in value or "?" in value or "#" in value:
        fail("article or image path must be a clean relative URL path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in value.split("/")):
        fail("article or image path escapes the published site")
    return path


def is_regular_file(root, relative):
    path = root.joinpath(*relative.parts)
    if path.is_symlink() or not path.is_file():
        return False
    try:
        path.resolve(strict=True).relative_to(root.resolve(strict=True))
    except (OSError, ValueError):
        return False
    return True


def read_index(root, label):
    path = root / label / "institution-articles" / "index.json"
    if not path.is_file() or path.is_symlink():
        fail(f"missing article index: {label}/institution-articles/index.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("schemaVersion") != 1:
        fail(f"unsupported article index in {label}")
    institutions = document.get("institutions")
    if not isinstance(institutions, dict):
        fail(f"article index institutions must be an object in {label}")
    return document


def parse_article(root, institution_id, article):
    if not SAFE_COMPONENT.fullmatch(institution_id):
        fail("institution identifier contains an unsupported path character")
    if not isinstance(article, dict):
        fail(f"article entry for {institution_id} must be an object")
    for field in ("title", "author", "publishedAt"):
        if not isinstance(article.get(field), str) or not article[field].strip():
            fail(f"article for {institution_id} is missing {field}")
    try:
        datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
    except ValueError:
        fail(f"article for {institution_id} has an invalid publishedAt")

    relative = safe_relative_path(article.get("path"))
    category = article.get("category")
    classified = isinstance(category, str) and category in ARTICLE_CATEGORIES
    if classified:
        valid_path = (
            len(relative.parts) == 4 and relative.parts[0] == category
            and relative.parts[1] == institution_id
            and SAFE_SLUG.fullmatch(relative.parts[2]) and relative.parts[3] == "index.html"
        )
    else:
        valid_path = (
            category in (None, "institution") and len(relative.parts) == 3
            and relative.parts[0] == institution_id
            and SAFE_SLUG.fullmatch(relative.parts[1]) and relative.parts[2] == "index.html"
        )
    if not valid_path:
        fail(f"article path does not match its stable institution ID: {article.get('path')}")
    if not is_regular_file(root, relative):
        fail(f"article file is missing or unsafe: {relative.as_posix()}")

    article_path = root.joinpath(*relative.parts)
    if article_path.stat().st_size > MAX_DOCUMENT_BYTES:
        fail(f"article file exceeds the size limit: {relative.as_posix()}")
    metadata = PageMetadata()
    metadata.feed(article_path.read_text(encoding="utf-8"))
    if metadata.institution_id != institution_id:
        fail(f"article HTML is not bound to institution {institution_id}: {relative.as_posix()}")

    images = article.get("images")
    if not isinstance(images, list) or any(not isinstance(image, str) for image in images):
        fail(f"article images must be a list for {relative.as_posix()}")
    if len(set(images)) != len(images):
        fail(f"article contains duplicate image references: {relative.as_posix()}")
    normalized_images = []
    for image in images:
        image_path = safe_relative_path(image)
        if classified:
            valid_image_path = (
                len(image_path.parts) == 6 and image_path.parts[:2] == ("images", "articles")
                and image_path.parts[2] == category and image_path.parts[3] == institution_id
                and image_path.parts[4] == relative.parts[2]
            )
        else:
            valid_image_path = (
                len(image_path.parts) == 5 and image_path.parts[:2] == ("images", "institution-articles")
                and image_path.parts[2] == institution_id and image_path.parts[3] == relative.parts[1]
            )
        if (not valid_image_path
                or image_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif")):
            fail(f"image path does not match its article: {image}")
        if not is_regular_file(root, image_path):
            fail(f"article image file is missing or unsafe: {image}")
        if root.joinpath(*image_path.parts).stat().st_size > MAX_IMAGE_BYTES:
            fail(f"article image exceeds the size limit: {image}")
        normalized_images.append(image_path.as_posix())

    if set(metadata.image_sources) != set(normalized_images):
        fail(f"article image references do not match its index: {relative.as_posix()}")
    return relative.as_posix(), normalized_images


def validate_local(root, commit, institution_id=None):
    if not COMMIT.fullmatch(commit):
        fail("release commit must be a full 40-character SHA")
    marker_path = root / "release.json"
    if not marker_path.is_file() or marker_path.is_symlink():
        fail("release marker is missing or unsafe")
    marker = json.loads(marker_path.read_text(encoding="utf-8"))
    if marker != {"commit": commit}:
        fail("release marker does not match the requested commit")

    first = read_index(root, "")
    second = read_index(root, "zhidu")
    if first != second:
        fail("root and zhidu article indexes differ")
    institutions = first["institutions"]
    if institution_id is not None and institution_id not in institutions:
        fail(f"institution is missing from the published article index: {institution_id}")

    totals = 0
    selected = institutions.items() if institution_id is None else [(institution_id, institutions[institution_id])]
    seen_paths = set()
    for key, articles in selected:
        if not SAFE_COMPONENT.fullmatch(key):
            fail("article index contains an unsupported institution identifier")
        if not isinstance(articles, list):
            fail(f"articles must be a list for institution {key}")
        for article in articles:
            path, _ = parse_article(root, key, article)
            if path in seen_paths:
                fail(f"article path is listed more than once: {path}")
            seen_paths.add(path)
            totals += 1
    return {"institutions": len(institutions), "articles": totals}


def fetch(base_url, relative, expected_type=None):
    address = urljoin(base_url, relative)
    if urlsplit(address).hostname != urlsplit(base_url).hostname:
        fail(f"public asset points outside the configured site: {relative}")
    request = Request(address, headers={"User-Agent": "overedu-release-check/1.0"})
    try:
        with urlopen(request, timeout=15) as response:
            content_type = response.headers.get_content_type()
            limit = MAX_IMAGE_BYTES if expected_type == "image" else MAX_DOCUMENT_BYTES
            payload = response.read(limit + 1)
            if len(payload) > limit:
                fail(f"public response exceeds the size limit: {relative}")
            if expected_type == "image" and not content_type.startswith("image/"):
                fail(f"public image returned {content_type}: {relative}")
            return payload, content_type
    except (HTTPError, URLError, TimeoutError) as error:
        fail(f"public release check failed for {relative}: {error.__class__.__name__}")


def validate_online(base_url, commit, institution_id=None, article_path=None):
    if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
        fail("release commit must be a full 40-character SHA")
    if not isinstance(base_url, str):
        fail("public base URL must be an HTTPS URL")
    base = base_url.rstrip("/") + "/"
    if urlsplit(base).scheme != "https" or not urlsplit(base).hostname:
        fail("public base URL must be an HTTPS URL")
    if institution_id is not None and (
            not isinstance(institution_id, str) or not SAFE_COMPONENT.fullmatch(institution_id)):
        fail("institution identifier contains an unsupported path character")
    requested_path = None
    if article_path is not None:
        if institution_id is None:
            fail("an institution ID is required when checking one article")
        requested = safe_relative_path(article_path)
        legacy_path = (
            len(requested.parts) == 3 and requested.parts[0] == institution_id
            and SAFE_SLUG.fullmatch(requested.parts[1]) and requested.parts[2] == "index.html"
        )
        classified_path = (
            len(requested.parts) == 4 and requested.parts[0] in ARTICLE_CATEGORIES
            and requested.parts[1] == institution_id
            and SAFE_SLUG.fullmatch(requested.parts[2]) and requested.parts[3] == "index.html"
        )
        if not (legacy_path or classified_path):
            fail("article path must be {institutionId}/{slug}/index.html for the requested institution")
        requested_path = requested.as_posix()
    marker_payload, _ = fetch(base, "release.json")
    if json.loads(marker_payload.decode("utf-8")) != {"commit": commit}:
        fail("live release marker does not match the requested commit")
    first_payload, _ = fetch(base, "institution-articles/index.json")
    second_payload, _ = fetch(base, "zhidu/institution-articles/index.json")
    first = json.loads(first_payload.decode("utf-8"))
    second = json.loads(second_payload.decode("utf-8"))
    if first != second:
        fail("live root and zhidu article indexes differ")

    if not isinstance(first, dict):
        fail("live article index has an invalid shape")
    institutions = first.get("institutions")
    if first.get("schemaVersion") != 1 or not isinstance(institutions, dict):
        fail("live article index has an invalid shape")
    if institution_id is not None and institution_id not in institutions:
        fail(f"institution is missing from the live article index: {institution_id}")
    selected = institutions.items() if institution_id is None else [(institution_id, institutions[institution_id])]
    totals = 0
    requested_found = False
    for key, articles in selected:
        if not isinstance(articles, list):
            fail(f"live article index has an invalid list for institution {key}")
        for article in articles:
            relative, images = parse_remote_article_shape(key, article)
            for field in ("title", "author", "publishedAt"):
                if not isinstance(article.get(field), str) or not article[field].strip():
                    fail(f"live article index entry is missing {field}: {relative}")
            try:
                datetime.fromisoformat(article["publishedAt"].replace("Z", "+00:00"))
            except ValueError:
                fail(f"live article index entry has an invalid publishedAt: {relative}")
            if requested_path is not None and relative != requested_path:
                continue
            if requested_path is not None:
                if requested_found:
                    fail(f"live article index lists the requested article more than once: {relative}")
                requested_found = True
            page_payload, content_type = fetch(base, "institution-articles/" + relative)
            if content_type != "text/html":
                fail(f"public article did not return HTML: {relative}")
            metadata = PageMetadata()
            metadata.feed(page_payload.decode("utf-8"))
            if metadata.institution_id != key:
                fail(f"public article is bound to the wrong institution: {relative}")
            if set(metadata.image_sources) != set(images):
                fail(f"public article image references disagree with its index: {relative}")
            for image in images:
                fetch(base, image, expected_type="image")
            totals += 1
    if requested_path is not None and not requested_found:
        fail(f"article is missing from the live institution index: {requested_path}")
    return {"institutions": len(institutions), "articles": totals}


def verify_online(base_url, commit, institution_id=None, article_path=None):
    """Return an empty list on success or safe, actionable validation errors.

    ``article_path`` is the path stored in ``institution-articles/index.json``,
    in the form ``{institutionId}/{slug}/index.html``. When provided, the check
    confirms the release marker, institution index entry, rendered HTML binding,
    and every referenced public image for that exact article.
    """
    try:
        validate_online(base_url, commit, institution_id, article_path)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        return [str(error)]
    return []


def parse_remote_article_shape(institution_id, article):
    if not SAFE_COMPONENT.fullmatch(institution_id) or not isinstance(article, dict):
        fail("live article index has an invalid institution or article")
    relative = safe_relative_path(article.get("path"))
    category = article.get("category")
    classified = isinstance(category, str) and category in ARTICLE_CATEGORIES
    if classified:
        valid_path = (
            len(relative.parts) == 4 and relative.parts[0] == category
            and relative.parts[1] == institution_id and SAFE_SLUG.fullmatch(relative.parts[2])
            and relative.parts[3] == "index.html"
        )
    else:
        valid_path = (
            category in (None, "institution") and len(relative.parts) == 3
            and relative.parts[0] == institution_id and SAFE_SLUG.fullmatch(relative.parts[1])
            and relative.parts[2] == "index.html"
        )
    if not valid_path:
        fail(f"live article path does not match its stable institution ID: {article.get('path')}")
    image_values = article.get("images")
    if not isinstance(image_values, list) or any(not isinstance(image, str) for image in image_values):
        fail(f"live article images must be a list: {relative.as_posix()}")
    if len(set(image_values)) != len(image_values):
        fail(f"live article images contain duplicates: {relative.as_posix()}")
    images = []
    for image in image_values:
        image_path = safe_relative_path(image)
        if classified:
            valid_image_path = (
                len(image_path.parts) == 6 and image_path.parts[:2] == ("images", "articles")
                and image_path.parts[2] == category and image_path.parts[3] == institution_id
                and image_path.parts[4] == relative.parts[2]
            )
        else:
            valid_image_path = (
                len(image_path.parts) == 5 and image_path.parts[:2] == ("images", "institution-articles")
                and image_path.parts[2] == institution_id and image_path.parts[3] == relative.parts[1]
            )
        if (not valid_image_path
                or image_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif")):
            fail(f"live image path does not match its article: {image}")
        images.append(image_path.as_posix())
    return relative.as_posix(), images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    marker = subparsers.add_parser("mark", help="write the immutable release SHA into static output")
    marker.add_argument("--root", type=Path, required=True)
    marker.add_argument("--commit", required=True)
    local = subparsers.add_parser("check", help="validate an output directory or a public deployment")
    target = local.add_mutually_exclusive_group(required=True)
    target.add_argument("--root", type=Path)
    target.add_argument("--base-url")
    local.add_argument("--commit", required=True)
    local.add_argument("--institution-id")
    args = parser.parse_args()
    try:
        if args.action == "mark":
            if not COMMIT.fullmatch(args.commit) or not args.root.is_dir():
                fail("release marker needs a built output directory and a full SHA")
            (args.root / "release.json").write_text(
                json.dumps({"commit": args.commit}, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            result = validate_local(args.root, args.commit)
        elif args.root:
            result = validate_local(args.root, args.commit, args.institution_id)
        else:
            result = validate_online(args.base_url, args.commit, args.institution_id)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        print(f"Release validation failed: {error}", file=sys.stderr)
        return 1
    print(f"Release validated: {result['articles']} article(s), {result['institutions']} institution(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
