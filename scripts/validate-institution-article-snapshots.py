#!/usr/bin/env python3
"""Validate each stored article institution snapshot against its authority."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_API = "https://124.223.86.157/overedu/api/catalog"
EXPECTED_DATASET = "international-education-public-catalog"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024

sys.path.insert(0, str(Path(__file__).resolve().parent))
import institution_articles as articles  # noqa: E402


class CatalogError(ValueError):
    pass


class CatalogRecordNotFound(CatalogError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def checked_api_base(value):
    try:
        parsed = urllib.parse.urlsplit(value)
        parsed.port
    except (TypeError, ValueError):
        raise CatalogError("catalog API must be a valid HTTPS URL") from None
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or not parsed.path.rstrip("/").endswith("/api/catalog")):
        raise CatalogError("catalog API must use HTTPS and end with /api/catalog")
    return value.rstrip("/")


def fetch_catalog_record(api_base, institution_id, opener=None):
    """Fetch one detail record over verified TLS without credentials or redirects."""
    address = f"{api_base}/{urllib.parse.quote(institution_id, safe='')}"
    request = urllib.request.Request(address, headers={
        "Accept": "application/json",
        "User-Agent": "overedu-institution-article-snapshot-check/1.0",
    })
    transport = opener or urllib.request.build_opener(NoRedirect())
    try:
        with transport.open(request, timeout=20) as response:
            status = response.status
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise CatalogRecordNotFound(f"published institution ID was not found: {institution_id}") from None
        raise CatalogError(f"catalog API returned HTTP {error.code} for {institution_id}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", None)
        detail = type(reason).__name__ if reason is not None else type(error).__name__
        raise CatalogError(f"catalog API request failed for {institution_id} ({detail})") from None
    if status != 200:
        raise CatalogError(f"catalog API returned HTTP {status} for {institution_id}")
    if len(payload) > MAX_RESPONSE_BYTES:
        raise CatalogError(f"catalog API response exceeded the size limit for {institution_id}")
    try:
        document = articles.read_json(payload)
    except articles.ArticleError:
        raise CatalogError(f"catalog API returned invalid JSON for {institution_id}") from None
    if (not isinstance(document, dict) or document.get("scope") != "published"
            or document.get("datasetId") != EXPECTED_DATASET):
        raise CatalogError(f"catalog API did not return the expected published dataset for {institution_id}")
    record = document.get("record")
    if (not isinstance(record, dict) or record.get("id") != institution_id
            or record.get("recordType") != "institution"):
        raise CatalogError(f"catalog API returned an unexpected institution record for {institution_id}")
    return record


def read_verified_ids(root):
    path = Path(root) / "public" / "data" / "verified-institutions.json"
    try:
        document = articles.read_json(path.read_bytes())
    except (OSError, articles.ArticleError):
        raise CatalogError("verified-institutions.json is unreadable") from None
    records = document.get("records") if isinstance(document, dict) else None
    if not isinstance(records, list):
        raise CatalogError("verified-institutions.json has an invalid shape")
    ids = set()
    for record in records:
        if (not isinstance(record, dict) or record.get("recordType") != "institution"
                or not isinstance(record.get("id"), str) or record["id"] in ids):
            raise CatalogError("verified-institutions.json contains an invalid or duplicate institution record")
        ids.add(record["id"])
    return ids


def api_names(record):
    names = []
    for field in ("name", "nameZh", "nameEn", "nameEnRaw", "nameZhRaw"):
        value = record.get(field)
        if value is not None and not isinstance(value, str):
            raise CatalogError(f"published institution record has a non-text {field} field")
        if isinstance(value, str) and value.strip():
            names.append(value.strip())
    aliases = record.get("aliases", [])
    if isinstance(aliases, str):
        aliases = aliases.split(";")
    if not isinstance(aliases, list):
        raise CatalogError("published institution record has an invalid alias list")
    if any(not isinstance(alias, str) for alias in aliases):
        raise CatalogError("published institution record has a non-text alias")
    names.extend(alias.strip() for alias in aliases if alias.strip())
    return list(dict.fromkeys(names))


def api_snapshot(record):
    names = api_names(record)
    if not names:
        raise CatalogError("published institution record has no usable name")
    regions = []
    for field in ("country", "region", "province", "city"):
        value = record.get(field)
        if value is not None and not isinstance(value, str):
            raise CatalogError(f"published institution record has a non-text {field} field")
        if isinstance(value, str) and value.strip() and value.strip() not in regions:
            regions.append(value.strip())
    if not regions:
        raise CatalogError("published institution record has no usable region")
    source = record.get("source")
    if not isinstance(source, str) or not source.strip():
        raise CatalogError("published institution record has no usable source")
    source_url = record.get("sourceUrl")
    address = record.get("address")
    if source_url is not None and not isinstance(source_url, str):
        raise CatalogError("published institution record has an invalid sourceUrl")
    if address is not None and not isinstance(address, str):
        raise CatalogError("published institution record has an invalid address")
    return {
        "id": record.get("id"),
        "name": names[0],
        "names": names,
        "regions": regions,
        "source": source,
        "sourceUrl": source_url,
        "address": address,
        "kind": "institution",
    }


def validate_article_snapshots(root, api_base=None, fetcher=None):
    """Validate local snapshots locally and all other school snapshots via API."""
    root = Path(root)
    selected_api = api_base or os.environ.get("OVEREDU_CATALOG_API", DEFAULT_API)
    selected_api = checked_api_base(selected_api)
    directory = articles.load_directory(root)
    entries = articles.load_articles(root, directory)
    if not entries:
        return {"articles": 0, "institutions": 0, "apiValidated": 0, "repositoryValidated": 0}

    verified_ids = read_verified_ids(root)
    fetch_record = fetcher or fetch_catalog_record
    by_institution = {}
    for article, institution in entries:
        by_institution.setdefault(institution.id, []).append((article, institution))

    api_validated = 0
    repository_validated = 0
    for institution_id, matched_articles in sorted(by_institution.items()):
        _first_article, institution = matched_articles[0]
        local_authority = (
            institution.kind in {"serviceProvider", "commercialInstitution"}
            or institution_id in verified_ids
        )
        if local_authority:
            # load_articles has already compared every snapshot with load_directory.
            repository_validated += 1
            continue

        record = fetch_record(selected_api, institution_id)
        if (record.get("id") != institution_id or record.get("recordType") != "institution"):
            raise CatalogError(f"published institution record identity differs for {institution_id}")
        expected = api_snapshot(record)
        for article, _institution in matched_articles:
            if article.get("institution") != expected:
                raise CatalogError(f"article institution snapshot differs from the published catalog for {institution_id}")
        api_validated += 1

    return {
        "articles": len(entries),
        "institutions": len(by_institution),
        "apiValidated": api_validated,
        "repositoryValidated": repository_validated,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--api-base",
        default=os.environ.get("OVEREDU_CATALOG_API", DEFAULT_API),
        help="public HTTPS catalog API URL, optionally set with OVEREDU_CATALOG_API",
    )
    args = parser.parse_args(argv)
    try:
        result = validate_article_snapshots(args.root, args.api_base)
    except (articles.ArticleError, CatalogError, OSError) as error:
        print(f"Article institution snapshots are invalid: {error}", file=sys.stderr)
        return 1
    print(
        "Article institution snapshots validated: "
        f"{result['articles']} article(s), {result['institutions']} institution(s), "
        f"{result['apiValidated']} via published catalog API, "
        f"{result['repositoryValidated']} via repository authority."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
