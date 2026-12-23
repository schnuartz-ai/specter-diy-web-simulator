#!/usr/bin/env python3
"""Verify the fork test App's actual permissions without exposing its key."""
import base64
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
from urllib.request import Request, urlopen

if (os.environ.get("GITHUB_REPOSITORY") != "schnuartz-ai/specter-diy-web-simulator" or
        os.environ.get("GITHUB_REF") != "refs/heads/codex/auto-approval-fork-test"):
    raise SystemExit("Refusing to run outside the isolated fork test")

def encoded(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=")

now = int(time.time())
header = encoded(b'{"alg":"RS256","typ":"JWT"}')
claims = encoded(json.dumps({"iat": now - 60, "exp": now + 540,
                             "iss": os.environ["APP_CLIENT_ID"]}).encode())
message = header + b"." + claims
with TemporaryDirectory() as temporary:
    key = Path(temporary) / "key.pem"
    with key.open("x", encoding="utf-8") as stream:
        os.chmod(key, 0o600)
        stream.write(os.environ["APP_PRIVATE_KEY"])
    signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key)],
                               input=message, capture_output=True, check=True).stdout
jwt = (message + b"." + encoded(signature)).decode()

def get(path):
    request = Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + jwt, "Accept": "application/vnd.github+json",
        "User-Agent": "specter-fork-reader-test", "X-GitHub-Api-Version": "2022-11-28"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)

app = get("/app")
if app.get("permissions") != {"metadata": "read"}:
    raise SystemExit("The test App has permissions beyond metadata read")
installations = get("/app/installations")
if (len(installations) != 1 or installations[0].get("account", {}).get("login", "").lower() != "schnuartz-ai" or
        installations[0].get("repository_selection") != "selected"):
    raise SystemExit("The test App must have one selected-repository fork installation")
print("Verified: metadata-only App with a selected-repository fork installation.")
