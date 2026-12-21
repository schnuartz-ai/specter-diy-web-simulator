#!/usr/bin/env python3
"""Validate the existing fork-only machine user without printing its token."""
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from report_preview import verify_machine_user

if (os.environ.get("GITHUB_REPOSITORY") != "schnuartz-ai/specter-diy-web-simulator"
        or os.environ.get("GITHUB_REF") != "refs/heads/codex/auto-approval-fork-test"):
    raise SystemExit("Refusing to run outside the isolated test branch")
try:
    login = verify_machine_user(os.environ.get("SPECTER_PREVIEW_BOT_TOKEN", ""),
                                os.environ.get("SPECTER_PREVIEW_BOT_LOGIN", ""))
except HTTPError as exc:
    raise SystemExit(f"GitHub rejected fork machine-user authentication (HTTP {exc.code})") from None
except (URLError, ValueError):
    raise SystemExit("Fork machine-user connection failed or token and login do not match") from None
if login.lower() != "specter-preview-bot":
    raise SystemExit("Unexpected fork machine user")
print("Fork machine-user identity validated.")
