#!/usr/bin/env python3
"""Build the public education dataset from reviewed offline EU source snapshots."""

import argparse
import hashlib
import json
import re
import tempfile
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
ERASMUS_URL = "https://www.eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en"
ERASMUS_PUBLISHER = "European Education and Culture Executive Agency (EACEA)"
EUROPE_URL = "https://education.ec.europa.eu/study-in-europe/country-profiles"
EUROPE_PUBLISHER = "European Commission, European Education Area"
LICENSE = {
    "name": "CC BY 4.0",
    "url": "https://creativecommons.org/licenses/by/4.0/",
    "noticeUrl": "https://commission.europa.eu/legal-notice_en",
}
ERASMUS_RECORDS = "erasmus_mundus_catalogue.jsonl"
EUROPE_RECORDS = "country-pages.jsonl"
PORTAL_TYPES = {
    "education_agency", "government_information", "higher_education_authority",
    "higher_education_register", "national_study_portal", "qualifications_register",
}
ERASMUS_OBSERVATION_BASES = {
    "request_start_utc": "requestTime",
    "saved_response_file_utc_mtime": "savedResponseFileTime",
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_records(path, checksum):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError(f"{path.name} differs from the archived manifest")
    return [json.loads(line) for line in raw.decode("utf-8").splitlines()]


def nonempty_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing source text")
    return value


def web_url(value):
    if not isinstance(value, str) or re.search(r"[\s\x00-\x1f\x7f\\]", value):
        raise ValueError("Invalid source URL")
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise ValueError("Invalid source URL")
    return value


def observed_time(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None or "T" not in value:
        raise ValueError("Missing observation time or time zone")
    return value


def source_date(value):
    if value is not None and date.fromisoformat(value).isoformat() != value:
        raise ValueError("Invalid source update date")
    return value


def erasmus_record(row):
    project_id = row["project_id"]
    if not re.fullmatch(r"[0-9]+", project_id):
        raise ValueError("Invalid Erasmus project ID")
    if (
        row["record_type"] != "erasmus_mundus_joint_master"
        or row["source_catalogue_url"] != ERASMUS_URL
        or row["source_publisher"] != ERASMUS_PUBLISHER
        or row["http_status"] != 200
        or row["access_time_basis"] not in ERASMUS_OBSERVATION_BASES
    ):
        raise ValueError(f"Unverified Erasmus catalogue record {project_id}")
    official_url = web_url(row["official_project_url"])
    overview = rf"https://erasmus-plus\.ec\.europa\.eu/projects/search/details/{project_id}(?:-[A-Z0-9]+)*"
    funding_tenders = (
        r"https://ec\.europa\.eu/info/funding-tenders/opportunities/portal/screen/"
        rf"opportunities/projects-details/[0-9]+/{project_id}/ERASMUS2027"
    )
    if not (re.fullmatch(overview, official_url) or re.fullmatch(funding_tenders, official_url)):
        raise ValueError(f"Official Erasmus URL does not identify project {project_id}")
    website_url = row["project_website_url"]
    return {
        "id": project_id,
        "name": nonempty_text(row["project_name"]),
        "sourceUrl": official_url,
        "observedAt": observed_time(row["accessed_at_utc"]),
        "observedAtBasis": ERASMUS_OBSERVATION_BASES[row["access_time_basis"]],
        "sourceUpdatedOn": None,
        "websiteUrl": None if website_url is None else web_url(website_url),
    }


def country_record(row):
    match = re.fullmatch(r"ec-study-in-europe:([a-z]+(?:-[a-z]+)*)", row["id"])
    if not match or row["official_page_url"] not in (
        f"{EUROPE_URL}/{match[1]}", f"{EUROPE_URL}/all-country-profiles/{match[1]}",
    ):
        raise ValueError("Official Study in Europe URL does not identify the country record")
    if row["source_index_url"] != EUROPE_URL or row["source_http_status"] != 200:
        raise ValueError(f"Unverified Study in Europe country profile {row['id']}")
    link = row["education_portal_link"]
    portal = None
    if link is not None:
        if link["type"] not in PORTAL_TYPES:
            raise ValueError(f"Unexpected education portal link type for {row['id']}")
        portal = {
            "url": web_url(link["url"]),
            "type": link["type"],
            "anchorText": nonempty_text(link["anchor_text"]),
        }
    return {
        "id": row["id"],
        "name": nonempty_text(row["country_name"]),
        "sourceUrl": row["official_page_url"],
        "observedAt": observed_time(row["source_accessed_at_utc"]),
        "observedAtBasis": "requestTime",
        "sourceUpdatedOn": source_date(row["source_last_updated_on"]),
        "portalLink": portal,
    }


def check_coverage(records, expected_counts, source):
    count = len(records)
    if not count or any(expected != count for expected in expected_counts):
        raise ValueError(f"{source} record count does not match the archived collection scope")
    for field in ("id", "sourceUrl"):
        if len({record[field] for record in records}) != count:
            raise ValueError(f"{source} returned duplicate {field} values")


def erasmus_dataset(folder):
    manifest = read_json(folder / "manifest.json")
    if manifest["legal_notice_url"] != LICENSE["noticeUrl"] or manifest["reuse_notice_observed"] is not True:
        raise ValueError("Missing the archived Erasmus reuse notice")
    [archive] = [file for file in manifest["files"] if file["path"] == ERASMUS_RECORDS]
    raw = read_records(folder / ERASMUS_RECORDS, archive["sha256"])
    records = [erasmus_record(row) for row in raw]
    check_coverage(records, (manifest["records_extracted"], manifest["unique_project_ids"],
                             manifest["catalogue_heading_total"]), "Erasmus Mundus")
    pages = manifest["page_counts"]
    page_numbers = {page["page"] for page in pages}
    if len(page_numbers) != len(pages) or page_numbers != {row["source_page"] for row in raw}:
        raise ValueError("Erasmus catalogue pages do not match the archived collection scope")
    for page in pages:
        positions = sorted(row["source_card_position"] for row in raw if row["source_page"] == page["page"])
        if page["http_status"] != 200 or positions != list(range(1, page["records"] + 1)):
            raise ValueError(f"Erasmus catalogue page {page['page']} does not match the saved coverage")
    if sum(page["records"] for page in pages) != len(records):
        raise ValueError("Erasmus catalogue page totals do not match the projected record count")
    observed_on = max(row["observedAt"][:10] for row in records)
    return {
        "id": "erasmus-mundus",
        "title": "Erasmus Mundus 联合硕士目录",
        "publisher": ERASMUS_PUBLISHER,
        "sourceUrl": ERASMUS_URL,
        "license": LICENSE,
        "attribution": f"{ERASMUS_PUBLISHER}, Erasmus Mundus Catalogue.",
        "modificationNote": "从目录卡片提取项目名称和链接并转换为结构化字段。许可适用于欧盟拥有的内容。",
        "coverageNote": (
            f"{observed_on} 档案中的 {len(records)} 个公开目录卡片，用于查找联合硕士项目及其出处。"
            "记录时间为原始请求时间或原件保存时间。申请资格、截止日期以及最新项目变动需查项目官网。"
        ),
        "records": records,
    }


def europe_dataset(folder):
    manifest = read_json(folder / "country-pages.json")
    if manifest["reuse_terms_url"] != LICENSE["noticeUrl"] or LICENSE["name"] not in manifest["reuse_terms"]:
        raise ValueError("Missing the archived Study in Europe reuse notice")
    raw = read_records(folder / EUROPE_RECORDS, manifest["output_sha256"][EUROPE_RECORDS])
    records = [country_record(row) for row in raw]
    check_coverage(records, (manifest["index_country_count"], manifest["detail_pages_http_200"],
                             manifest["unique_ids"], manifest["unique_page_urls"]), "Study in Europe")
    portal_count = sum(record["portalLink"] is not None for record in records)
    country_names = {record["name"] for record in records}
    if (portal_count != manifest["records_with_referenced_education_portal"]
            or len(country_names) != len(records) or len(country_names) != manifest["unique_country_names"]):
        raise ValueError("Study in Europe country names or portal coverage differ from the archived manifest")
    observed_on = max(row["observedAt"][:10] for row in records)
    return {
        "id": "study-in-europe",
        "title": "Study in Europe 国家概况",
        "publisher": EUROPE_PUBLISHER,
        "sourceUrl": EUROPE_URL,
        "license": LICENSE,
        "attribution": f"{EUROPE_PUBLISHER}, Study in Europe country profiles.",
        "modificationNote": "从国家概况页提取国家名称、来源更新日期和引用链接并转换为结构化字段。许可适用于欧盟拥有的内容。",
        "coverageNote": (
            f"{observed_on} 档案中的 {len(records)} 个国家概况，其中 {portal_count} 个引用教育信息或登记系统入口。"
            "外部链接来自欧委会原页，目标内容未逐一核验。最新入学要求及变动请查相关官方页面。"
        ),
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="Folder containing both archived source directories")
    parser.add_argument("--output", type=Path, default=ROOT / "public" / "data" / "open-education.json")
    args = parser.parse_args()
    try:
        datasets = [erasmus_dataset(args.source_root / "Erasmus-Mundus"),
                    europe_dataset(args.source_root / "48-study-in-europe")]
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Open education export blocked: {error}\n")
    content = json.dumps({"schemaVersion": 1, "datasets": datasets}, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", delete=False,
                                     dir=args.output.resolve().parent) as target:
        staged = Path(target.name)
        target.write(content)
    try:
        staged.replace(args.output)
    finally:
        staged.unlink(missing_ok=True)
    for dataset in datasets:
        print(f"{dataset['id']}: {len(dataset['records'])} records")


if __name__ == "__main__":
    main()
