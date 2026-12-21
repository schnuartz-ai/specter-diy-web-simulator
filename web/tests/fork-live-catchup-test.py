#!/usr/bin/env python3
"""Exercise real PR/comment and App permission reads; dispatch is simulated."""
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import auto_mode
from validate_preview_request import validate_request

BASE = "schnuartz-ai/specter-diy"
SERVICE = "schnuartz-ai/specter-diy-web-simulator"
PR = 18
COMMENT = 7909734106

if (os.environ.get("GITHUB_REPOSITORY") != SERVICE or
        os.environ.get("GITHUB_REF") != "refs/heads/codex/auto-approval-fork-test"):
    raise SystemExit("Refusing to run outside the isolated test branch")
token = os.environ.get("TEST_PERMISSION_TOKEN")
if not token:
    raise SystemExit("Missing test App token")

original_api = auto_mode.api
dispatches = []


def fork_api(method, path, credential, data=None):
    if path == "/graphql":
        data = dict(data)
        data["query"] = data["query"].replace('owner:"cryptoadvance"', 'owner:"schnuartz-ai"')
    if method == "POST" and path.endswith("/actions/workflows/preview.yml/dispatches"):
        if credential != "test-dispatch-only":
            raise ValueError("unexpected dispatch credential")
        dispatches.append(data)
        return None
    return original_api(method, path, credential, data)


def fork_validation(request, _simulator, credential, pull_fetcher):
    return validate_request(request, SERVICE, credential, pull_fetcher)


try:
    auto_mode.TARGET_REPOSITORY = BASE
    auto_mode.validate_request = fork_validation
    comment = original_api("GET", f"/repos/{BASE}/issues/comments/{COMMENT}", token)
    if comment.get("body") != "/build-auto" or (comment.get("user") or {}).get("login") != "schnuartz-ai":
        raise ValueError("test approval comment changed")
    with TemporaryDirectory() as temporary:
        pages = Path(temporary)
        path = pages / ".preview-state" / "pr" / f"{PR}.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"comment_state": {"approval": {"active": True,
                        "comment_id": COMMENT, "created_at": comment["created_at"]}}}))
        result = auto_mode.catch_up(PR, COMMENT, "0" * 40, pages, token, "test-dispatch-only",
                                    "123456", "1", fork_api, permission_token=token)
    if result != "dispatched" or len(dispatches) != 1:
        raise ValueError("catch-up did not produce exactly one dispatch")
    if dispatches[0]["inputs"]["base_repository"] != BASE:
        raise ValueError("unexpected test target")
    print("Live fork approval and App permission accepted; dispatch was simulated.")
except Exception as exc:
    raise SystemExit(f"Live catch-up fixture failed: {type(exc).__name__}") from None
