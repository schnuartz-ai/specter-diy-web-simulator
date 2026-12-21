#!/usr/bin/env python3
"""Read-only smoke test of a metadata-only App token against the test fork."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REPOSITORY = "schnuartz-ai/specter-diy"
APPROVER = "schnuartz-ai"


def main():
    if (os.environ.get("GITHUB_REPOSITORY") != "schnuartz-ai/specter-diy-web-simulator"
            or os.environ.get("GITHUB_REF") != "refs/heads/codex/auto-approval-fork-test"):
        raise SystemExit("Refusing to run outside the isolated fork test branch")
    token = os.environ.get("TEST_PERMISSION_TOKEN")
    if not token:
        raise SystemExit("Test app token is missing")
    request = Request(
        f"https://api.github.com/repos/{REPOSITORY}/collaborators/{APPROVER}/permission",
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
                 "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "specter-fork-app-test"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.load(response)
    except (HTTPError, URLError, ValueError):
        raise SystemExit("GitHub rejected or failed the metadata-only App permission lookup") from None
    if result.get("permission") not in ("write", "admin"):
        raise SystemExit("Test approver does not have the expected write-level permission")
    print("Metadata-only App token successfully read the test fork approver permission.")


if __name__ == "__main__":
    main()
