import base64
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "publish-institution-article.py"
SPEC = importlib.util.spec_from_file_location("publish_institution_article", SCRIPT)
publisher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(publisher)


class FakeClient:
    def __init__(self, responses, token=None, headers=None):
        self.responses = responses
        self.calls = []
        self.token = token
        self.last_response_headers = headers or {}

    def request(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        key = (method, path)
        response = self.responses[key]
        if isinstance(response, Exception):
            raise response
        return response


def api_page(records, page=1, total=None, page_count=None, *, scope="published", dataset=None, prepared="2026-12-28T00:00:00+00:00"):
    if total is None:
        total = len(records)
    if page_count is None:
        page_count = (total + 9) // 10
    return {
        "scope": scope,
        "datasetId": dataset or publisher.PUBLIC_CATALOG_DATASET,
        "preparedOn": prepared,
        "page": page,
        "pageSize": 10,
        "total": total,
        "pageCount": page_count,
        "records": records,
    }


class PublishInstitutionArticleTests(unittest.TestCase):
    def test_github_client_keeps_oauth_scope_response_header(self):
        class Response:
            status = 200
            headers = {"X-OAuth-Scopes": "public_repo"}

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b'{"login":"colleague"}'

        class Opener:
            def open(self, request, timeout):
                return Response()

        client = publisher.GitHubClient(token="ghp_" + "x" * 36, opener=Opener())
        self.assertEqual(client.request("GET", "/user"), {"login": "colleague"})
        self.assertEqual(publisher.oauth_scopes(client), {"public_repo"})

    def test_publication_requires_explicit_interactive_confirmation(self):
        article = {
            "institutionId": "institution-e49d1f6d100ab44c0ae95536",
            "institutionName": "Massachusetts Institute of Technology",
            "region": ["美国"],
            "slug": "research-at-mit",
            "images": [],
        }
        with patch("builtins.input", return_value="PUBLISH"), patch("sys.stdout", io.StringIO()):
            publisher.confirm_publication(article)
        with patch("builtins.input", return_value="yes"), patch("sys.stdout", io.StringIO()):
            with self.assertRaisesRegex(publisher.PublishError, "未输入 PUBLISH"):
                publisher.confirm_publication(article)
        with patch("builtins.input", side_effect=EOFError), patch("sys.stdout", io.StringIO()):
            with self.assertRaisesRegex(publisher.PublishError, "无法确认发布"):
                publisher.confirm_publication(article)
        with patch("builtins.input", side_effect=AssertionError("non-interactive publish prompted")):
            publisher.confirm_publication(article, explicitly_confirmed=True)

    def test_ai_publish_flags_require_explicit_confirmation_and_wait_flag_for_timeout(self):
        with patch.object(publisher, "publish", return_value=0) as publish_call:
            self.assertEqual(publisher.main([
                "publish", "draft.json", "--confirm-publish", "--wait-for-deployment",
                "--deployment-timeout", "45",
            ]), 0)
        publish_call.assert_called_once_with(
            "draft.json", explicitly_confirmed=True, wait_for_deployment=True, deployment_timeout=45
        )
        with patch("sys.stderr", io.StringIO()):
            self.assertEqual(publisher.main(["publish", "draft.json", "--deployment-timeout", "45"]), 2)

    def test_wait_for_workflow_returns_only_after_verified_online_release(self):
        queued = {"status": "in_progress", "commit": "d" * 40}
        online = {"status": "published_online", "commit": "d" * 40}
        with patch.object(publisher, "workflow_status_result", side_effect=[queued, online]), \
                patch.object(publisher.time, "monotonic", side_effect=[0, 1]), \
                patch.object(publisher.time, "sleep") as sleep:
            result = publisher.wait_for_workflow("d" * 40, 30)
        self.assertEqual(result, online)
        sleep.assert_called_once_with(10)

    def test_wait_for_workflow_preserves_commit_and_last_status_on_timeout(self):
        pending = {"status": "queued_or_not_found", "commit": "e" * 40}
        with patch.object(publisher, "workflow_status_result", return_value=pending), \
                patch.object(publisher.time, "monotonic", side_effect=[0, 6]), \
                patch.object(publisher.time, "sleep") as sleep:
            result = publisher.wait_for_workflow("e" * 40, 5)
        self.assertEqual(result, {
            "status": "deployment_timeout", "commit": "e" * 40,
            "lastObserved": pending, "timeoutSeconds": 5,
        })
        sleep.assert_not_called()

    def test_wait_for_workflow_stops_on_failed_deployment(self):
        failed = {"status": "deployment_failed", "commit": "f" * 40}
        with patch.object(publisher, "workflow_status_result", return_value=failed):
            result = publisher.wait_for_workflow("f" * 40, 30)
        self.assertEqual(result, failed)

    def test_publish_keeps_commit_sha_when_deployment_status_lookup_fails(self):
        institution = SimpleNamespace(id="institution-1234567890abcdef12345678")
        article = {
            "institutionId": institution.id,
            "institutionName": "Example University",
            "region": ["Canada"],
            "slug": "example-news",
            "images": [],
        }
        commit_sha = "a" * 40
        client = FakeClient({})
        output = io.StringIO()
        with ExitStack() as stack:
            stack.enter_context(patch.object(publisher.articles, "read_draft", return_value={
                "institutionName": "Example University", "region": ["Canada"],
            }))
            stack.enter_context(patch.object(publisher, "authoritative_directory", return_value={}))
            stack.enter_context(patch.object(publisher.articles, "prepare_article", return_value=(article, {})))
            stack.enter_context(patch.object(publisher.articles, "validate_article", return_value=institution))
            stack.enter_context(patch.object(publisher, "attach_institution_snapshot"))
            stack.enter_context(patch.object(publisher, "confirm_publication"))
            stack.enter_context(patch.object(publisher, "require_personal_github_token", return_value="github_pat_" + "x" * 30))
            stack.enter_context(patch.object(publisher, "GitHubClient", return_value=client))
            stack.enter_context(patch.object(publisher, "verify_actor_and_repository", return_value=("writer", {})))
            stack.enter_context(patch.object(publisher, "reject_credentials"))
            stack.enter_context(patch.object(publisher, "read_branch_tree", return_value=("b" * 40, {})))
            stack.enter_context(patch.object(publisher, "verify_authority_snapshot"))
            stack.enter_context(patch.object(publisher, "check_paths"))
            stack.enter_context(patch.object(publisher, "check_existing_articles"))
            stack.enter_context(patch.object(publisher, "create_commit", return_value={"oid": commit_sha}))
            stack.enter_context(patch.object(
                publisher, "wait_for_workflow", side_effect=publisher.PublishError("temporary status error")
            ))
            stack.enter_context(patch("sys.stdout", output))
            exit_code = publisher.publish("draft.json", explicitly_confirmed=True, wait_for_deployment=True)

        result = json.loads(output.getvalue())
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["commit"], commit_sha)
        self.assertEqual(result["status"], "deployment_status_unavailable")

    def run_status(self, commit_sha, client, *, release_payload=None, verifier_errors=None):
        output = io.StringIO()
        verifier_calls = []

        def verify_online(*args):
            verifier_calls.append(args)
            return verifier_errors or []

        class ReleaseResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, *_args):
                return json.dumps(release_payload or {}).encode("utf-8")

        fake_spec = SimpleNamespace(
            loader=SimpleNamespace(exec_module=lambda module: setattr(module, "verify_online", verify_online))
        )
        with ExitStack() as stack:
            stack.enter_context(patch.object(publisher, "GitHubClient", return_value=client))
            urlopen = stack.enter_context(
                patch.object(publisher.urllib.request, "urlopen", return_value=ReleaseResponse())
            )
            stack.enter_context(patch.object(
                publisher.importlib.util, "spec_from_file_location", return_value=fake_spec
            ))
            stack.enter_context(patch.object(
                publisher.importlib.util, "module_from_spec", return_value=SimpleNamespace()
            ))
            stack.enter_context(patch("sys.stdout", output))
            publisher.workflow_status(commit_sha)
        return json.loads(output.getvalue()), verifier_calls, urlopen

    def test_status_reports_queued_workflow_without_claiming_deployment(self):
        commit_sha = "a" * 40
        run_path = (
            f"/repos/dong537/overedu/actions/workflows/publish.yml/runs"
            f"?head_sha={commit_sha}&branch=master&per_page=20"
        )
        client = FakeClient({("GET", run_path): {"workflow_runs": [{
            "head_sha": commit_sha, "status": "queued", "html_url": "https://github.com/run/1",
        }]}})

        result, verifier_calls, _urlopen = self.run_status(commit_sha, client)

        self.assertEqual(result["status"], "queued")
        self.assertNotIn("conclusion", result)
        self.assertEqual(verifier_calls, [])
        self.assertEqual(len(client.calls), 1)

    def test_status_reports_failed_deployment_steps(self):
        commit_sha = "b" * 40
        run_path = (
            f"/repos/dong537/overedu/actions/workflows/publish.yml/runs"
            f"?head_sha={commit_sha}&branch=master&per_page=20"
        )
        jobs_path = "/repos/dong537/overedu/actions/runs/42/jobs?per_page=100"
        client = FakeClient({
            ("GET", run_path): {"workflow_runs": [{
                "id": 42, "head_sha": commit_sha, "status": "completed", "conclusion": "failure",
                "html_url": "https://github.com/run/42",
            }]},
            ("GET", jobs_path): {"jobs": [{
                "name": "validate-and-publish",
                "steps": [
                    {"name": "Run Python tests", "conclusion": "success"},
                    {"name": "Deploy static release", "conclusion": "failure"},
                ],
            }]},
        })

        result, verifier_calls, _urlopen = self.run_status(commit_sha, client)

        self.assertEqual(result["status"], "deployment_failed")
        self.assertEqual(result["failedSteps"], [{
            "job": "validate-and-publish", "step": "Deploy static release", "conclusion": "failure",
        }])
        self.assertEqual(verifier_calls, [])
        self.assertEqual(len(client.calls), 2)

    def test_status_verifies_release_marker_article_path_and_institution_online(self):
        commit_sha = "c" * 40
        institution_id = "institution-1234567890abcdef12345678"
        article_path = f"content/institution-articles/{institution_id}/campus-life.json"
        run_path = (
            f"/repos/dong537/overedu/actions/workflows/publish.yml/runs"
            f"?head_sha={commit_sha}&branch=master&per_page=20"
        )
        client = FakeClient({
            ("GET", run_path): {"workflow_runs": [{
                "id": 43, "head_sha": commit_sha, "status": "completed", "conclusion": "success",
                "html_url": "https://github.com/run/43",
            }]},
            ("GET", f"/repos/dong537/overedu/commits/{commit_sha}"): {
                "files": [{"filename": article_path}],
            },
        })

        result, verifier_calls, urlopen = self.run_status(
            commit_sha,
            client,
            release_payload={"commit": commit_sha},
        )

        self.assertEqual(result["status"], "published_online")
        self.assertEqual(result["release"], commit_sha)
        self.assertEqual(result["onlineVerificationErrors"], [])
        self.assertEqual(verifier_calls, [(
            publisher.PUBLIC_SITE,
            commit_sha,
            institution_id,
            f"{institution_id}/campus-life/index.html",
        )])
        self.assertEqual(urlopen.call_args.args[0], publisher.PUBLIC_SITE + "release.json")

    def test_status_verifies_classified_article_path_from_commit(self):
        commit_sha = "9" * 40
        institution_id = "institution-1234567890abcdef12345678"
        article_path = f"content/articles/consultation/{institution_id}/application-planning.json"
        run_path = (
            f"/repos/dong537/overedu/actions/workflows/publish.yml/runs"
            f"?head_sha={commit_sha}&branch=master&per_page=20"
        )
        client = FakeClient({
            ("GET", run_path): {"workflow_runs": [{
                "id": 44, "head_sha": commit_sha, "status": "completed", "conclusion": "success",
                "html_url": "https://github.com/run/44",
            }]},
            ("GET", f"/repos/dong537/overedu/commits/{commit_sha}"): {
                "files": [{"filename": article_path}],
            },
        })
        result, verifier_calls, _urlopen = self.run_status(
            commit_sha, client, release_payload={"commit": commit_sha},
        )
        self.assertEqual(result["status"], "published_online")
        self.assertEqual(verifier_calls, [(
            publisher.PUBLIC_SITE,
            commit_sha,
            institution_id,
            f"consultation/{institution_id}/application-planning/index.html",
        )])

    def test_repository_verified_institution_matches_without_public_api_fallback(self):
        with patch.object(publisher, "query_public_institutions", side_effect=AssertionError("unexpected API search")):
            directory = publisher.authoritative_directory(
                "Massachusetts Institute of Technology", ["美国"]
            )
        institution = publisher.articles.match_institution(
            directory, "Massachusetts Institute of Technology", ["美国"]
        )
        self.assertEqual(institution.id, "institution-e49d1f6d100ab44c0ae95536")

    def test_missing_or_unsupported_token_stops_before_api_calls(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(publisher.PublishError, "GH_TOKEN"):
                publisher.require_personal_github_token()
        with patch.dict(os.environ, {"GH_TOKEN": "gho_not-supported"}, clear=True):
            with self.assertRaisesRegex(publisher.PublishError, "格式不受支持"):
                publisher.require_personal_github_token()
        with patch.dict(os.environ, {"GH_TOKEN": "ghp_" + "x" * 36}, clear=True):
            self.assertEqual(publisher.require_personal_github_token(), "ghp_" + "x" * 36)

    def test_collaborator_fine_grained_token_is_rejected_for_personal_repository(self):
        client = FakeClient({
            ("GET", "/user"): {"login": "colleague"},
            ("GET", "/repos/dong537/overedu"): {
                "full_name": "dong537/overedu", "owner": {"type": "User", "login": "dong537"},
                "permissions": {"push": True},
            },
        }, token="github_pat_" + "x" * 30)
        with self.assertRaisesRegex(publisher.PublishError, "fine-grained PAT 不能"):
            publisher.verify_actor_and_repository(client)
        self.assertEqual([call[1] for call in client.calls], ["/user", "/repos/dong537/overedu"])
        self.assertFalse(any("git/ref" in call[1] or call[1] == "/graphql" for call in client.calls))

    def test_collaborator_classic_token_with_public_repo_scope_can_push(self):
        client = FakeClient({
            ("GET", "/user"): {"login": "colleague"},
            ("GET", "/repos/dong537/overedu"): {
                "full_name": "dong537/overedu", "owner": {"type": "User", "login": "dong537"},
                "permissions": {"push": True},
            },
        }, token="ghp_" + "x" * 36, headers={"X-OAuth-Scopes": "public_repo"})
        login, repository = publisher.verify_actor_and_repository(client)
        self.assertEqual(login, "colleague")
        self.assertEqual(repository["full_name"], "dong537/overedu")

    def test_collaborator_classic_token_with_extra_or_missing_scope_is_rejected(self):
        repository = {
            "full_name": "dong537/overedu", "owner": {"type": "User", "login": "dong537"},
            "permissions": {"push": True},
        }
        for scope in ("public_repo, repo", "repo", ""):
            client = FakeClient({
                ("GET", "/user"): {"login": "colleague"},
                ("GET", "/repos/dong537/overedu"): repository,
            }, token="ghp_" + "x" * 36, headers={"X-OAuth-Scopes": scope})
            with self.subTest(scope=scope), self.assertRaisesRegex(publisher.PublishError, "scope 必须恰好为 public_repo"):
                publisher.verify_actor_and_repository(client)
            self.assertEqual([call[1] for call in client.calls], ["/user"])

    def test_owner_account_with_read_only_repository_stops_before_tree_read(self):
        client = FakeClient({
            ("GET", "/user"): {"login": "dong537"},
            ("GET", "/repos/dong537/overedu"): {
                "full_name": "dong537/overedu", "owner": {"type": "User", "login": "dong537"},
                "permissions": {"push": False},
            },
        })
        with self.assertRaisesRegex(publisher.PublishError, "push 权限"):
            publisher.verify_actor_and_repository(client)
        self.assertEqual(len(client.calls), 2)

    def test_organization_member_is_not_blocked_by_personal_repository_rule(self):
        client = FakeClient({
            ("GET", "/user"): {"login": "colleague"},
            ("GET", "/repos/dong537/overedu"): {
                "full_name": "dong537/overedu",
                "owner": {"type": "Organization", "login": "dong537"},
                "permissions": {"push": True},
            },
        })
        login, _ = publisher.verify_actor_and_repository(client)
        self.assertEqual(login, "colleague")

    def test_api_search_reads_all_pages_and_requires_an_exact_name_match(self):
        requested = []
        noise = [{
            "id": f"institution-{index:024x}", "recordType": "institution",
            "name": f"Other Institute {index}", "country": "United States",
        } for index in range(10)]
        desired = {
            "id": "institution-1234567890abcdef12345678", "recordType": "institution",
            "name": "Massachusetts Institute of Technology", "nameEnRaw": "MIT",
            "country": "United States", "region": "Massachusetts", "city": "Cambridge",
            "source": "Official directory", "sourceUrl": "https://example.edu/",
        }

        def query(name, page):
            requested.append((name, page))
            if name == "Massachusetts Institute of Technology":
                return api_page([], page=1, total=0, page_count=0)
            if name == "Massachusetts":
                if page == 1:
                    return api_page(noise, page=1, total=11, page_count=2)
                return api_page([desired], page=2, total=11, page_count=2)
            return api_page([], page=page, total=0, page_count=0)

        matches = publisher.query_public_institutions("Massachusetts Institute of Technology", query_page=query)
        self.assertEqual(list(matches), [desired["id"]])
        self.assertEqual(requested, [
            ("Massachusetts Institute of Technology", 1), ("Massachusetts", 1), ("Massachusetts", 2),
        ])
        self.assertEqual(matches[desired["id"]].regions, ("United States", "Massachusetts", "Cambridge"))

    def test_api_match_fails_closed_for_sample_catalog(self):
        bad_page = api_page([], page=1, total=0, page_count=0, scope="sample")
        with self.assertRaisesRegex(publisher.PublishError, "published"):
            publisher.query_public_institutions("Example University", query_page=lambda *_: bad_page)

    def test_api_match_fails_closed_when_pagination_changes_mid_query(self):
        first_records = [{"id": str(index)} for index in range(10)]
        stable = api_page(first_records, page=1, total=11, page_count=2)
        changed = api_page([{}, {}, {}], page=2, total=13, page_count=2)
        with self.assertRaisesRegex(publisher.PublishError, "发生变化"):
            publisher.query_public_institutions(
                "Example University", query_page=lambda _name, page: stable if page == 1 else changed
            )

    def test_api_query_requires_complete_results_and_caps_page_count(self):
        oversized = api_page([], page=1, total=1001, page_count=101)
        with self.assertRaisesRegex(publisher.PublishError, "结果过多"):
            publisher.query_public_institutions("Example", query_page=lambda *_: oversized)

    def test_catalog_endpoint_override_requires_https_and_the_catalog_route(self):
        with patch.dict(os.environ, {"OVEREDU_CATALOG_API": "http://example.com/api/catalog"}):
            with self.assertRaisesRegex(publisher.PublishError, "HTTPS"):
                publisher.configured_catalog_api()
        with patch.dict(os.environ, {"OVEREDU_CATALOG_API": "https://example.com/catalog"}):
            with self.assertRaisesRegex(publisher.PublishError, "HTTPS"):
                publisher.configured_catalog_api()
        with patch.dict(os.environ, {"OVEREDU_CATALOG_API": "https://example.com/api/catalog"}):
            self.assertEqual(publisher.configured_catalog_api(), "https://example.com/api/catalog")

    def test_non_exact_api_names_are_never_candidates(self):
        record = {
            "id": "institution-1234567890abcdef12345678", "recordType": "institution",
            "name": "Example University of Science", "country": "Canada",
        }
        page = api_page([record])
        self.assertEqual(
            publisher.query_public_institutions("Example University", query_page=lambda *_: page), {}
        )

    def test_authority_snapshot_checks_the_blob_from_remote_master(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tree = {}
            for relative in publisher.articles.CATALOG_FILES:
                path = root.joinpath(*relative.split("/"))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"source")
                tree[relative] = {
                    "type": "blob", "mode": "100644", "sha": publisher.git_blob_sha(b"source"),
                }
            with patch.object(publisher, "ROOT", root):
                publisher.verify_authority_snapshot(tree)
                tree[publisher.articles.CATALOG_FILES[0]]["sha"] = "0" * 40
                with self.assertRaisesRegex(publisher.PublishError, "不一致"):
                    publisher.verify_authority_snapshot(tree)

    def test_github_blob_content_is_verified_against_immutable_tree_sha(self):
        data = b'{"safe":"article"}\n'
        sha = publisher.git_blob_sha(data)
        blob = {"encoding": "base64", "content": base64.b64encode(data).decode("ascii")}
        client = FakeClient({
            ("GET", f"/repos/dong537/overedu/git/blobs/{sha}"): blob,
            ("GET", f"/repos/dong537/overedu/git/blobs/{'0' * 40}"): blob,
        })
        self.assertEqual(publisher.get_blob(client, {"type": "blob", "sha": sha, "size": len(data)}), data)
        with self.assertRaisesRegex(publisher.PublishError, "校验不一致"):
            publisher.get_blob(client, {"type": "blob", "sha": "0" * 40, "size": len(data)})

    def test_atomic_graphql_commit_pins_expected_head_and_adds_all_files(self):
        head = "a" * 40
        oid = "b" * 40
        client = FakeClient({
            ("POST", "/graphql"): {"data": {"createCommitOnBranch": {"commit": {"oid": oid}}}},
        })
        institution = type("InstitutionValue", (), {"id": "institution-id"})()
        article = {"slug": "welcome"}
        files = {"content/institution-articles/institution-id/welcome.json": b"{}\n", "image.png": b"image"}
        commit = publisher.create_commit(client, head, institution, article, files)
        input_data = client.calls[0][2]["variables"]["input"]
        self.assertEqual(commit["oid"], oid)
        self.assertEqual(input_data["branch"], {"repositoryNameWithOwner": "dong537/overedu", "name": "master"})
        self.assertEqual(input_data["expectedHeadOid"], head)
        added = {item["path"]: base64.b64decode(item["contents"]) for item in input_data["fileChanges"]["additions"]}
        self.assertEqual(added, files)

    def test_article_snapshot_contains_canonical_names_and_repository_file_is_rewritten(self):
        institution = publisher.articles.Institution(
            "institution-1234567890abcdef12345678",
            ("Canonical University", "Example U"),
            ("Canada", "Ontario", "Toronto"),
            "institution",
            "institution-1234567890abcdef12345678",
            "Official directory",
            url="https://example.edu/",
        )
        article = {
            "schemaVersion": 1,
            "institutionId": institution.id,
            "institutionName": "Example U",
            "region": ["Canada", "Ontario"],
            "slug": "publication",
            "title": "Article title",
            "body": "Article body",
            "author": "Author",
            "publishedAt": "2026-12-28T00:00:00Z",
            "images": [],
        }
        files = {publisher.articles.article_path(article): b"old serialization"}
        publisher.attach_institution_snapshot(article, institution, files)
        snapshot = article["institution"]
        self.assertEqual(snapshot["name"], "Canonical University")
        self.assertEqual(snapshot["names"], ["Canonical University", "Example U"])
        self.assertEqual(snapshot["regions"], ["Canada", "Ontario", "Toronto"])
        self.assertEqual(json.loads(files[publisher.articles.article_path(article)]) , article)

    def test_path_collision_with_remote_directory_is_refused(self):
        with self.assertRaisesRegex(publisher.PublishError, "远端目录"):
            publisher.check_paths({"content/path.json/child.txt": {"type": "blob"}}, {"content/path.json": b"{}"})

    def test_concurrent_branch_change_is_a_failure_not_a_success(self):
        client = FakeClient({
            ("POST", "/graphql"): {"errors": [{"message": "Expected head oid did not match"}]},
        })
        institution = type("InstitutionValue", (), {"id": "institution-id"})()
        with self.assertRaisesRegex(publisher.PublishError, "又有新提交"):
            publisher.create_commit(client, "a" * 40, institution, {"slug": "welcome"}, {})

    def test_github_write_permission_failure_is_not_reported_as_a_commit(self):
        token = "github_pat_" + "Z" * 60
        client = FakeClient({
            ("POST", "/graphql"): {
                "errors": [{"message": f"Resource not accessible by personal access token {token}"}],
            },
        }, token=token)
        institution = type("InstitutionValue", (), {"id": "institution-id"})()
        with self.assertRaises(publisher.PublishError) as failure:
            publisher.create_commit(client, "a" * 40, institution, {"slug": "welcome"}, {})
        self.assertIn("Contents: Read and write", str(failure.exception))
        self.assertNotIn(token, str(failure.exception))

    def test_credential_text_in_pending_files_is_refused_without_echoing_token(self):
        token = "github_pat_" + "X" * 50
        with self.assertRaises(publisher.PublishError) as failure:
            publisher.reject_credentials({"article.json": b"github_pat_XXXXXXXXXXXXXXXXXXXXXXXXXXXX"}, token)
        self.assertNotIn(token, str(failure.exception))
        self.assertNotIn("github_pat_", str(failure.exception))

    def test_github_error_does_not_relay_a_credential_string(self):
        value = "ghp_" + "Y" * 35
        error = publisher.GitHubError(403, f"secret {value}")
        self.assertNotIn(value, str(error))
        self.assertIn("[redacted]", str(error))

    def test_github_error_redacts_the_exact_process_token_even_without_a_prefix_pattern(self):
        token = "arbitrary-secret-value-used-in-a-test"
        error = publisher.GitHubError(403, f"GitHub echoed {token}", secret=token)
        self.assertNotIn(token, str(error))


if __name__ == "__main__":
    unittest.main()
