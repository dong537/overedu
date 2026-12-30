#!/usr/bin/env python3
"""Match and atomically publish an institution article to overedu/master."""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OWNER = "dong537"
REPOSITORY = "overedu"
BRANCH = "master"
REPOSITORY_NAME = f"{OWNER}/{REPOSITORY}"
API_ROOT = "https://api.github.com"
PUBLIC_SITE = "https://124.223.86.157/overedu/"
PUBLIC_CATALOG_API = PUBLIC_SITE + "api/catalog"
PUBLIC_CATALOG_DATASET = "international-education-public-catalog"
PUBLIC_CATALOG_PAGE_LIMIT = 100

sys.path.insert(0, str(Path(__file__).resolve().parent))
import institution_articles as articles  # noqa: E402


class PublishError(RuntimeError):
    pass


class GitHubError(PublishError):
    def __init__(self, status, message, rate_limit_remaining=None, secret=None):
        self.status = status
        self.rate_limit_remaining = rate_limit_remaining
        message = redact_secrets(message, secret)
        super().__init__(message)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def redact_secrets(value, *secrets):
    for secret in secrets:
        if isinstance(secret, str) and secret:
            value = value.replace(secret, "[redacted]")
    return re.sub(r"(?:github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,})", "[redacted]", value)


class GitHubClient:
    """Small GitHub REST/GraphQL client that never prints or redirects credentials."""

    def __init__(self, token=None, opener=None):
        self.token = token
        self.opener = opener or urllib.request.build_opener(NoRedirect())
        self.last_response_headers = {}

    def request(self, method, path, payload=None):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "overedu-institution-article-publisher",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if data is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
        request = urllib.request.Request(API_ROOT + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=45) as response:
                raw = response.read()
                response_headers = response.headers
                status = response.status
        except urllib.error.HTTPError as error:
            raw = error.read()
            response_headers = error.headers
            status = error.code
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            reason = getattr(error, "reason", None)
            detail = type(reason).__name__ if reason is not None else type(error).__name__
            raise PublishError(f"GitHub 网络请求失败（{detail}）。请检查网络后重试。") from None

        self.last_response_headers = dict(response_headers.items())

        try:
            document = json.loads(raw) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            document = {}
        if status < 200 or status >= 300:
            message = document.get("message") if isinstance(document, dict) else None
            if not isinstance(message, str) or not message:
                message = f"GitHub API 返回 HTTP {status}。"
            raise GitHubError(status, message, response_headers.get("X-RateLimit-Remaining"), self.token)
        return document


def explain_github_error(error):
    if error.status == 401:
        return "GitHub 认证失败。请确认当前进程 GH_TOKEN 是有效的个人访问令牌。"
    if error.status == 403 and error.rate_limit_remaining == "0":
        return "GitHub API 限流。等待限流窗口恢复后再重试。"
    if error.status == 403:
        return (
            "GitHub 拒绝写入。仓库所有者可使用仅授权 dong537/overedu、Contents: Read and write 的 fine-grained PAT。"
            "普通协作者需使用 scope 恰好为 public_repo 的 classic PAT，并已接受仓库邀请、拥有 push 权限。"
            "请检查 token 类型、scope、邀请状态和仓库权限。此次没有报告为成功。"
        )
    if error.status == 404:
        return "当前 token 无法访问目标仓库或其目标分支。请确认账号已接受仓库邀请且 GH_TOKEN 可访问 dong537/overedu。"
    return f"GitHub API 失败（HTTP {error.status}）：{error}"


def git_blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def require_personal_github_token():
    token = os.environ.get("GH_TOKEN", "")
    if not token:
        raise PublishError("未设置当前进程的 GH_TOKEN。请使用 Read-Host -AsSecureString 安全输入，不要把 token 放进命令行参数。")
    if not token.startswith(("github_pat_", "ghp_")):
        raise PublishError("GH_TOKEN 格式不受支持。所有者使用 github_pat_ fine-grained PAT，普通协作者使用 ghp_ classic PAT。")
    return token


def oauth_scopes(client):
    headers = getattr(client, "last_response_headers", {})
    value = next(
        (header_value for name, header_value in headers.items() if name.casefold() == "x-oauth-scopes"),
        None,
    )
    if not isinstance(value, str):
        raise PublishError("GitHub 没有返回 classic PAT 的 OAuth scope，已停止写入。请确认使用 classic PAT。")
    return {scope.strip() for scope in value.split(",") if scope.strip()}


def verify_actor_and_repository(client):
    actor = client.request("GET", "/user")
    login = actor.get("login") if isinstance(actor, dict) else None
    if not isinstance(login, str) or not login:
        raise PublishError("GitHub 没有返回当前认证账号身份，已停止。")

    token = getattr(client, "token", None)
    classic_token = isinstance(token, str) and token.startswith("ghp_")
    if classic_token and oauth_scopes(client) != {"public_repo"}:
        raise PublishError("协作者 classic PAT 的 scope 必须恰好为 public_repo。请撤销带其他 scope 的 token 并重建。")

    repository = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}")
    if not isinstance(repository, dict):
        raise PublishError("GitHub 返回的目标仓库对象格式错误，已停止。")
    full_name = repository.get("full_name")
    if not isinstance(full_name, str) or full_name.casefold() != REPOSITORY_NAME.casefold():
        raise PublishError("GitHub 返回的仓库身份与固定目标仓库不一致，已停止。")
    owner = repository.get("owner") if isinstance(repository.get("owner"), dict) else {}
    owner_type = owner.get("type")
    owner_login = owner.get("login")
    if owner_type not in {"User", "Organization"} or not isinstance(owner_login, str):
        raise PublishError("GitHub 没有返回可识别的仓库所有者类型，已停止写入。")
    if repository.get("archived") or repository.get("disabled"):
        raise PublishError("目标仓库已归档或停用，已停止写入。")
    permissions = repository.get("permissions") if isinstance(repository.get("permissions"), dict) else {}
    if permissions.get("push") is not True:
        raise PublishError("当前账号没有目标仓库的 push 权限，已停止写入。")

    if owner_type == "User" and login.casefold() != owner_login.casefold():
        if not classic_token:
            raise PublishError(
                f"当前 GitHub 账号是 {login}，目标是个人仓库 {REPOSITORY_NAME}。普通协作者需使用 scope 恰好为 "
                "public_repo 的 classic PAT。fine-grained PAT 不能向个人仓库协作者身份推送。未尝试写入。"
            )
    return login, repository


def public_catalog_query(name, page=1, base_url=PUBLIC_CATALOG_API, opener=None):
    """Read one verified production-catalog page without using GH_TOKEN."""
    parameters = urllib.parse.urlencode({"type": "institution", "q": name, "page": page})
    request = urllib.request.Request(
        f"{base_url}?{parameters}",
        headers={"Accept": "application/json", "User-Agent": "overedu-institution-article-publisher"},
    )
    transport = opener or urllib.request.build_opener(NoRedirect())
    try:
        with transport.open(request, timeout=30) as response:
            if response.status < 200 or response.status >= 300:
                raise PublishError(f"公开院校目录返回 HTTP {response.status}，机构匹配已停止。")
            document = json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise PublishError(f"公开院校目录返回 HTTP {error.code}，机构匹配已停止。") from None
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", None)
        detail = type(reason).__name__ if reason is not None else type(error).__name__
        raise PublishError(f"无法读取公开院校目录（{detail}），机构匹配已停止。") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PublishError("公开院校目录返回了无效 JSON，机构匹配已停止。") from None
    return document


def configured_catalog_api():
    candidate = os.environ.get("OVEREDU_CATALOG_API", PUBLIC_CATALOG_API).strip()
    try:
        parsed = urllib.parse.urlsplit(candidate)
        parsed.port
    except ValueError:
        raise PublishError("OVEREDU_CATALOG_API 不是有效 HTTPS 地址。") from None
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or not parsed.path.rstrip("/").endswith("/api/catalog")):
        raise PublishError("OVEREDU_CATALOG_API 必须是通过 TLS 校验的 HTTPS /api/catalog 地址。")
    return candidate.rstrip("/")


def validate_catalog_page(document, requested_name, expected_page, previous=None):
    if not isinstance(document, dict):
        raise PublishError("公开院校目录响应格式错误，机构匹配已停止。")
    if document.get("scope") != "published" or document.get("datasetId") != PUBLIC_CATALOG_DATASET:
        raise PublishError("公开院校目录未处于 published 范围，或数据集标识不匹配，机构匹配已停止。")
    if (type(document.get("page")) is not int or document.get("page") != expected_page
            or type(document.get("pageSize")) is not int or document.get("pageSize") != 10):
        raise PublishError("公开院校目录分页参数不一致，机构匹配已停止。")
    total = document.get("total")
    page_count = document.get("pageCount")
    records = document.get("records")
    if (type(total) is not int or total < 0 or type(page_count) is not int or page_count < 0
            or page_count != (total + 9) // 10 or not isinstance(records, list)
            or page_count > PUBLIC_CATALOG_PAGE_LIMIT):
        raise PublishError("公开院校目录分页总数无效或超过安全查询上限，机构匹配已停止。")
    expected_records = min(10, total - (expected_page - 1) * 10)
    if expected_records < 0 or len(records) != expected_records:
        raise PublishError("公开院校目录分页结果缺失或不完整，机构匹配已停止。")
    prepared_on = document.get("preparedOn")
    if not isinstance(prepared_on, str) or not prepared_on:
        raise PublishError("公开院校目录版本时间无效，机构匹配已停止。")
    stable_values = (document.get("datasetId"), document.get("scope"), prepared_on, total, page_count)
    if previous is not None:
        prior_values = (previous.get("datasetId"), previous.get("scope"), previous.get("preparedOn"), previous.get("total"), previous.get("pageCount"))
        if stable_values != prior_values:
            raise PublishError("公开院校目录在分页期间发生变化，机构匹配已停止。请重新尝试。")
    return records


def api_record_institution(record):
    if not isinstance(record, dict) or record.get("recordType") != "institution":
        raise PublishError("公开院校目录包含无效记录类型，机构匹配已停止。")
    identifier = record.get("id")
    if not isinstance(identifier, str) or not articles.ID.fullmatch(identifier):
        raise PublishError("公开院校目录包含无效稳定机构 ID，机构匹配已停止。")
    names = []
    for key in ("name", "nameZh", "nameEn", "nameEnRaw", "nameZhRaw"):
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            names.append(value.strip())
    aliases = record.get("aliases", [])
    if isinstance(aliases, str):
        aliases = aliases.split(";")
    if isinstance(aliases, list):
        names.extend(alias.strip() for alias in aliases if isinstance(alias, str) and alias.strip())
    names = tuple(dict.fromkeys(names))
    if not names:
        raise PublishError("公开院校目录包含缺少名称的记录，机构匹配已停止。")
    regions = tuple(dict.fromkeys(
        record[key].strip() for key in ("country", "region", "province", "city")
        if isinstance(record.get(key), str) and record[key].strip()
    ))
    if not regions:
        raise PublishError("公开院校目录包含缺少地区的记录，机构匹配已停止。")
    return articles.Institution(
        id=identifier,
        names=names,
        regions=regions,
        kind="institution",
        route_id=identifier,
        source=record.get("source") if isinstance(record.get("source"), str) else "",
        address=record.get("address") if isinstance(record.get("address"), str) else None,
        url=record.get("sourceUrl") if isinstance(record.get("sourceUrl"), str) else None,
    )


def exact_institution_name(institution, name):
    expected = articles.normalized(name)
    return any(articles.normalized(alias) == expected for alias in institution.names)


def query_public_institutions(name, query_page=None):
    """Search exact name variants against every complete page of the live catalog."""
    if query_page is None:
        base_url = configured_catalog_api()
        query_page = lambda query, page: public_catalog_query(query, page, base_url=base_url)
    full_query = " ".join(name.split())
    queries = [full_query] if len(full_query) <= 100 else []
    terms = sorted(
        (word for word in full_query.split() if len(word) >= 3 and len(word) <= 100),
        key=lambda word: (-len(word), articles.normalized(word)),
    )
    queries.extend(terms)
    if not queries:
        raise PublishError("院校名称过长，无法在生产院校目录中安全检索。")
    queries = list(dict.fromkeys(queries))
    exact_records = {}
    incomplete_queries = []
    completed_queries = []
    for query in queries:
        try:
            first = query_page(query, 1)
            first_records = validate_catalog_page(first, query, 1)
        except PublishError as error:
            if "安全查询上限" in str(error):
                incomplete_queries.append(query)
                continue
            raise
        documents = [first]
        records = list(first_records)
        for page in range(2, first["pageCount"] + 1):
            document = query_page(query, page)
            records.extend(validate_catalog_page(document, query, page, first))
            documents.append(document)
        if len(records) != first["total"]:
            raise PublishError("公开院校目录的记录总数与分页不一致，机构匹配已停止。")
        completed_queries.append(query)
        for record in records:
            institution = api_record_institution(record)
            if exact_institution_name(institution, name):
                exact_records[institution.id] = institution
        if exact_records:
            break
    if not exact_records and incomplete_queries and not completed_queries:
        raise PublishError(
            "公开院校目录查询结果过多，未能完整检查所有可能的精确名称记录。请先提供可在官方目录中精确识别的更完整校名，或由管理员调整目录搜索接口。"
        )
    return exact_records


def authoritative_directory(name, region):
    """Use production catalog plus repository-verified and provider directories."""
    local = articles.load_directory(ROOT)
    verified_document = articles.read_json((ROOT / "public/data/verified-institutions.json").read_bytes())
    verified_ids = {row["id"] for row in verified_document["records"]}
    directory = {
        identifier: institution for identifier, institution in local.items()
        if institution.kind != "institution" or identifier in verified_ids
    }
    submitted_name = articles.normalized(name)
    submitted_regions = set(map(articles.normalized, articles.checked_region(region)))
    if any(
        any(articles.normalized(alias) == submitted_name for alias in institution.names)
        and submitted_regions <= set(map(articles.normalized, institution.regions))
        for institution in directory.values()
    ):
        return directory
    for institution in query_public_institutions(name).values():
        existing = directory.get(institution.id)
        if existing is not None and existing.kind != "institution":
            raise PublishError("公开院校 ID 与另一机构目录 ID 冲突，机构匹配已停止。")
        directory[institution.id] = institution
    return directory


def read_branch_tree(client):
    branch = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/git/ref/heads/{BRANCH}")
    head = branch.get("object", {}).get("sha")
    if not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}", head):
        raise PublishError("GitHub 没有返回有效的发布分支提交 ID。")
    tree = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/git/trees/{head}?recursive=1")
    entries = tree.get("tree")
    if tree.get("truncated") is True or not isinstance(entries, list):
        raise PublishError("GitHub 返回的仓库文件树不完整，已停止，避免遗漏路径冲突。")
    result = {}
    for entry in entries:
        path = entry.get("path")
        if isinstance(path, str):
            result[path] = entry
    return head, result


def verify_authority_snapshot(tree):
    for relative in articles.CATALOG_FILES:
        entry = tree.get(relative)
        if not entry or entry.get("type") != "blob" or entry.get("mode") not in {"100644", "100755"}:
            raise PublishError(f"远端权威目录缺少普通文件 {relative}，已停止。")
        path = ROOT / Path(*relative.split("/"))
        try:
            local_data = path.read_bytes()
        except OSError:
            raise PublishError(f"本机缺少权威目录文件 {relative}，已停止。") from None
        if git_blob_sha(local_data) != entry.get("sha"):
            raise PublishError(
                f"本机权威目录与 master 上的 {relative} 不一致。请先同步仓库，再重新匹配和发布。"
            )


def get_blob(client, entry):
    if entry.get("type") != "blob":
        raise PublishError("远端文章路径不是普通 Git 文件，已停止。")
    size = entry.get("size")
    if type(size) is not int or size < 0 or size > articles.MAX_DRAFT_BYTES:
        raise PublishError("远端文章文件缺少有效大小或超过文章上限，已停止。")
    document = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/git/blobs/{entry['sha']}")
    if document.get("encoding") != "base64" or not isinstance(document.get("content"), str):
        raise PublishError("无法读取远端文章文件，已停止。")
    try:
        data = base64.b64decode(document["content"], validate=True)
    except (ValueError, base64.binascii.Error):
        raise PublishError("远端 Git blob 编码错误，已停止。") from None
    if git_blob_sha(data) != entry.get("sha"):
        raise PublishError("远端 Git blob 校验不一致，已停止。")
    return data


def check_existing_articles(client, tree, directory, target_article):
    paths = set(tree)
    fingerprints = set()
    target_path = articles.article_path(target_article)
    if target_path in paths:
        raise PublishError(f"文章路径已存在：{target_path}。请更换草稿 slug。")

    def belongs_to_target(path):
        parts = Path(path).parts
        if parts[:2] == Path(articles.ARTICLE_DIR).parts:
            return len(parts) == 5 and parts[2] in articles.ARTICLE_CATEGORIES and parts[3] == target_article["institutionId"]
        if parts[:2] == Path(articles.LEGACY_ARTICLE_DIR).parts:
            return len(parts) == 4 and parts[2] == target_article["institutionId"]
        return False

    for path in sorted(item for item in paths if item.endswith(".json") and belongs_to_target(item)):
        article_document = articles.read_json(get_blob(client, tree[path]))
        institution = articles.validate_article(article_document, directory)
        if path != articles.article_path(article_document):
            raise PublishError(f"master 上已有文章路径与内容不一致：{path}。请先修复仓库文章。")
        fingerprint = articles.article_fingerprint(article_document)
        if fingerprint in fingerprints:
            raise PublishError("master 上已有重复文章，提交已停止。")
        fingerprints.add(fingerprint)
        for image in article_document["images"]:
            image_path = f"{articles.media_directory(article_document)}/{image['file']}"
            image_entry = tree.get(image_path)
            if not image_entry or image_entry.get("type") != "blob":
                raise PublishError(f"master 上现有文章引用了缺失图片：{image_path}。请先修复仓库文章。")
        if fingerprint == articles.article_fingerprint(target_article):
            raise PublishError("该机构已有同标题和正文的文章，已识别为重复稿并停止。")


def check_paths(tree, files):
    for path in files:
        if path in tree:
            raise PublishError(f"提交路径已存在：{path}。已停止以避免覆盖仓库内容。")
        if any(existing.startswith(path + "/") for existing in tree):
            raise PublishError(f"提交路径已是远端目录：{path}。已停止以避免路径冲突。")
        parent = path.rpartition("/")[0]
        while parent:
            if parent in tree and tree[parent].get("type") == "blob":
                raise PublishError(f"提交路径与远端文件冲突：{parent}。已停止。")
            parent = parent.rpartition("/")[0]


def reject_credentials(files, token):
    token_bytes = token.encode("utf-8")
    credential = re.compile(rb"(?:github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,})")
    for path, content in files.items():
        if token_bytes in content or credential.search(content):
            raise PublishError(f"待提交文件 {path} 疑似含 GitHub 凭证，已停止。")


def create_commit(client, head, institution, article, files):
    additions = [
        {"path": path, "contents": base64.b64encode(content).decode("ascii")}
        for path, content in sorted(files.items())
    ]
    payload = {
        "query": (
            "mutation($input:CreateCommitOnBranchInput!){"
            "createCommitOnBranch(input:$input){commit{oid url}}}"
        ),
        "variables": {
            "input": {
                "branch": {"repositoryNameWithOwner": REPOSITORY_NAME, "name": BRANCH},
                "message": f"Publish institution article: {institution.id}/{article['slug']}",
                "expectedHeadOid": head,
                "fileChanges": {"additions": additions},
            }
        },
    }
    response = client.request("POST", "/graphql", payload)
    errors = response.get("errors")
    if errors:
        messages = " ".join(str(item.get("message", "")) for item in errors if isinstance(item, dict))
        messages = redact_secrets(messages, getattr(client, "token", None))[:1200]
        if "expected" in messages.casefold() or "head oid" in messages.casefold():
            raise PublishError("master 在校验后又有新提交。没有覆盖该提交，请更新仓库并重新运行发布。")
        if "resource not accessible" in messages.casefold() or "permission" in messages.casefold():
            raise PublishError(
                "GitHub 未授权本次提交。请核对本 token 对目标仓库具有 Contents: Read and write，"
                "保留 Metadata: Read，并检查组织批准或 SSO。此次没有报告为成功。"
            )
        raise PublishError("GitHub 原子提交失败：" + (messages or "API 未返回具体原因。"))
    commit = response.get("data", {}).get("createCommitOnBranch", {}).get("commit")
    if not isinstance(commit, dict) or not re.fullmatch(r"[0-9a-f]{40}", str(commit.get("oid", ""))):
        raise PublishError("GitHub 未返回有效提交 ID，无法确认发布已写入。")
    return commit


def display_match(article):
    print(json.dumps({
        "category": article.get("category"),
        "institutionId": article["institutionId"],
        "institutionName": article["institutionName"],
        "region": article["region"],
        "slug": article["slug"],
        "articlePath": articles.article_path(article),
        "imageCount": len(article["images"]),
    }, ensure_ascii=False, indent=2))


def attach_institution_snapshot(article, institution, files):
    snapshot = {
        "id": institution.id,
        "name": institution.names[0],
        "names": list(institution.names),
        "regions": list(institution.regions),
        "source": institution.source,
        "sourceUrl": institution.url,
        "address": institution.address,
        "kind": institution.kind,
    }
    article["institution"] = snapshot
    article_content = (json.dumps(article, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    files[articles.article_path(article)] = article_content


def confirm_publication(article, explicitly_confirmed=False):
    if explicitly_confirmed:
        return
    display_match(article)
    print("请核对上方机构 ID、地区和文章路径。确认后输入 PUBLISH 才会访问 GitHub 并写入仓库。")
    try:
        answer = input("确认发布：")
    except (EOFError, OSError):
        raise PublishError("当前终端无法确认发布，未访问 GitHub，也未写入仓库。") from None
    if answer != "PUBLISH":
        raise PublishError("未输入 PUBLISH，未访问 GitHub，也未写入仓库。")


def publish(
    draft_path,
    *,
    explicitly_confirmed=False,
    wait_for_deployment=False,
    deployment_timeout=900,
):
    draft_path = Path(draft_path).resolve()
    draft = articles.read_draft(draft_path)
    directory = authoritative_directory(draft["institutionName"], draft["region"])
    article, files = articles.prepare_article(draft_path, directory)
    institution = articles.validate_article(article, directory)
    attach_institution_snapshot(article, institution, files)
    articles.validate_article(article, directory)

    confirm_publication(article, explicitly_confirmed=explicitly_confirmed)
    token = require_personal_github_token()
    client = GitHubClient(token)
    login, _ = verify_actor_and_repository(client)
    reject_credentials(files, token)

    head, tree = read_branch_tree(client)
    verify_authority_snapshot(tree)
    check_paths(tree, files)
    check_existing_articles(client, tree, directory, article)
    commit = create_commit(client, head, institution, article, files)
    result = {
        "status": "committed_deployment_pending",
        "account": login,
        "repository": REPOSITORY_NAME,
        "branch": BRANCH,
        "commit": commit["oid"],
        "commitUrl": commit.get("url"),
        "articlePath": articles.article_path(article),
        "category": article.get("category"),
        "institutionId": institution.id,
        "deploymentStatus": "query with: py scripts/publish-institution-article.py status " + commit["oid"],
    }
    if wait_for_deployment:
        try:
            deployment = wait_for_workflow(commit["oid"], deployment_timeout)
        except (GitHubError, PublishError, OSError, urllib.error.URLError, TimeoutError) as error:
            detail = explain_github_error(error) if isinstance(error, GitHubError) else str(error)
            deployment = {
                "status": "deployment_status_unavailable",
                "commit": commit["oid"],
                "error": detail,
            }
        result["deployment"] = deployment
        if deployment["status"] == "published_online":
            result["status"] = "published_online"
        elif deployment["status"] == "deployment_timeout":
            result["status"] = "deployment_timeout"
        else:
            result["status"] = deployment["status"]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] == "deployment_timeout":
        return 3
    if wait_for_deployment and result["status"] != "published_online":
        return 2
    return 0


def match_draft(draft_path):
    draft_path = Path(draft_path).resolve()
    draft = articles.read_draft(draft_path)
    directory = authoritative_directory(draft["institutionName"], draft["region"])
    article, _ = articles.prepare_article(draft_path, directory)
    institution = articles.validate_article(article, directory)
    result = dict(institution.candidate())
    result["category"] = article.get("category")
    result["routeId"] = institution.route_id
    result["articlePath"] = articles.article_path(article)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def workflow_status_result(commit_sha):
    if not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
        raise PublishError("commit 必须是 GitHub 返回的完整 40 位 SHA。")
    client = GitHubClient()
    query = urllib.parse.urlencode({"head_sha": commit_sha, "branch": BRANCH, "per_page": 20})
    try:
        runs = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/actions/workflows/publish.yml/runs?{query}")
    except GitHubError as error:
        if error.status == 404:
            raise PublishError("没有找到 publish.yml 工作流。该提交可能尚未推送到 GitHub，或管理员尚未启用发布工作流。") from None
        raise
    matches = [run for run in runs.get("workflow_runs", []) if run.get("head_sha") == commit_sha]
    if not matches:
        return {"status": "queued_or_not_found", "commit": commit_sha}
    run = matches[0]
    result = {"commit": commit_sha, "runUrl": run.get("html_url"), "status": run.get("status")}
    if run.get("status") != "completed":
        return result
    result["conclusion"] = run.get("conclusion")
    if run.get("conclusion") != "success":
        result["status"] = "deployment_failed"
        try:
            jobs = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/actions/runs/{run['id']}/jobs?per_page=100")
            result["failedSteps"] = [
                {"job": job.get("name"), "step": step.get("name"), "conclusion": step.get("conclusion")}
                for job in jobs.get("jobs", []) for step in job.get("steps", [])
                if step.get("conclusion") == "failure"
            ]
        except GitHubError:
            result["failedSteps"] = []
        return result

    try:
        response = urllib.request.urlopen(PUBLIC_SITE + "release.json", timeout=20)
        with response:
            marker = json.load(response)
        commit = client.request("GET", f"/repos/{OWNER}/{REPOSITORY}/commits/{commit_sha}")
    except (GitHubError, urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        result["status"] = "deployment_succeeded_online_unverified"
        result["releaseUrl"] = PUBLIC_SITE + "release.json"
        return result
    result["release"] = marker.get("commit")
    result["site"] = PUBLIC_SITE
    article_paths = []
    for file in commit.get("files", []):
        filename = file.get("filename", "")
        if filename.endswith(".json") and (
            filename.startswith(articles.ARTICLE_DIR + "/")
            or filename.startswith(articles.LEGACY_ARTICLE_DIR + "/")
        ):
            article_paths.append(filename)
    if len(article_paths) != 1:
        result["status"] = "deployment_succeeded_online_unverified"
        result["reason"] = "The GitHub commit did not identify exactly one article file."
        return result
    relative_parts = Path(article_paths[0]).parts
    if relative_parts[:2] == Path(articles.ARTICLE_DIR).parts and len(relative_parts) == 5:
        institution_id = relative_parts[3]
        verify_path = f"{relative_parts[2]}/{institution_id}/{relative_parts[4][:-5]}/index.html"
    elif relative_parts[:2] == Path(articles.LEGACY_ARTICLE_DIR).parts and len(relative_parts) == 4:
        institution_id = relative_parts[2]
        verify_path = f"{institution_id}/{relative_parts[3][:-5]}/index.html"
    else:
        result["status"] = "deployment_succeeded_online_unverified"
        result["reason"] = "The article file path does not match the repository schema."
        return result
    verifier_path = Path(__file__).resolve().parent / "verify-overedu-release.py"
    if not verifier_path.exists():
        result["status"] = "deployment_succeeded_online_unverified"
        result["reason"] = "Online article verifier is unavailable."
        return result
    spec = importlib.util.spec_from_file_location("overedu_release_verifier", verifier_path)
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    verification_errors = verifier.verify_online(
        PUBLIC_SITE, marker.get("commit", ""), institution_id, verify_path
    )
    result["onlineVerificationErrors"] = verification_errors
    if marker.get("commit") != commit_sha:
        result["status"] = "deployed_but_not_current_release" if not verification_errors else "deployment_succeeded_online_unverified"
    else:
        result["status"] = "published_online" if not verification_errors else "deployment_succeeded_online_unverified"
    return result


def workflow_status(commit_sha):
    result = workflow_status_result(commit_sha)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def wait_for_workflow(commit_sha, timeout_seconds, *, poll_interval_seconds=10):
    started_at = time.monotonic()
    terminal_statuses = {
        "published_online",
        "deployment_failed",
        "deployment_succeeded_online_unverified",
        "deployed_but_not_current_release",
    }
    while True:
        result = workflow_status_result(commit_sha)
        if result.get("status") in terminal_statuses:
            return result
        remaining = timeout_seconds - (time.monotonic() - started_at)
        if remaining <= 0:
            return {
                "status": "deployment_timeout",
                "commit": commit_sha,
                "lastObserved": result,
                "timeoutSeconds": timeout_seconds,
            }
        time.sleep(min(poll_interval_seconds, remaining))


def main(argv=None):
    parser = argparse.ArgumentParser(description="校验分类文章并以当前个人 GitHub 凭证原子提交至 overedu/master。")
    commands = parser.add_subparsers(dest="command", required=True)
    match_command = commands.add_parser("match", help="只在本机目录中匹配机构，不访问 GitHub。")
    match_command.add_argument("draft", help="UTF-8 JSON 草稿路径。图片放在草稿同目录。")
    publish_command = commands.add_parser("publish", help="预校验后原子提交文章和图片。")
    publish_command.add_argument("draft", help="UTF-8 JSON 草稿路径。图片放在草稿同目录。")
    publish_command.add_argument(
        "--confirm-publish",
        action="store_true",
        help="明确授权本次发布并跳过终端输入，适用于 AI 或自动化调用。",
    )
    publish_command.add_argument(
        "--wait-for-deployment",
        action="store_true",
        help="提交后等待 GitHub Actions 部署及线上文章校验结束。",
    )
    publish_command.add_argument(
        "--deployment-timeout",
        type=int,
        default=None,
        help="等待部署的最长秒数，范围为 1 到 3600，默认 900。",
    )
    status_command = commands.add_parser("status", help="匿名查询指定 SHA 的 CI 部署和线上发布标记。")
    status_command.add_argument("commit", help="publish 输出的完整 Git commit SHA。")
    args = parser.parse_args(argv)
    try:
        if args.command == "match":
            match_draft(args.draft)
        elif args.command == "publish":
            if args.deployment_timeout is not None and not args.wait_for_deployment:
                raise PublishError("使用 --deployment-timeout 时也必须指定 --wait-for-deployment。")
            deployment_timeout = args.deployment_timeout if args.deployment_timeout is not None else 900
            if not 1 <= deployment_timeout <= 3600:
                raise PublishError("--deployment-timeout 必须在 1 到 3600 秒之间。")
            return publish(
                args.draft,
                explicitly_confirmed=args.confirm_publish,
                wait_for_deployment=args.wait_for_deployment,
                deployment_timeout=deployment_timeout,
            )
        else:
            result = workflow_status(args.commit)
            if result.get("status") in {
                "deployment_failed",
                "deployment_succeeded_online_unverified",
                "deployed_but_not_current_release",
            }:
                return 2
    except GitHubError as error:
        print(explain_github_error(error), file=sys.stderr)
        return 2
    except (articles.ArticleError, PublishError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
