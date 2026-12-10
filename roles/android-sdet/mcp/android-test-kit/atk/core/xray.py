"""Xray (Jira test management) result import.

Xray Cloud: POST https://xray.cloud.getxray.app/api/v2/authenticate with
client_id/client_secret returns a bearer token; then
POST /api/v2/import/execution/junit?projectKey=KEY[&testPlanKey=..&testExecKey=..]
with the JUnit XML body creates or updates a Test Execution.

Xray Server/DC: POST {JIRA}/rest/raven/1.0/import/execution/junit with a
Jira personal access token. Set XRAY_SERVER_URL and JIRA_PAT for that path.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

CLOUD = os.environ.get("XRAY_CLOUD_URL", "https://xray.cloud.getxray.app")


def _post(url: str, data: bytes, headers: dict, timeout: int = 60) -> tuple[int, str]:
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def _query(project_key: str, test_plan: str | None, test_exec: str | None,
           test_env: str | None, revision: str | None) -> str:
    q = {"projectKey": project_key}
    if test_plan:
        q["testPlanKey"] = test_plan
    if test_exec:
        q["testExecKey"] = test_exec
    if test_env:
        q["testEnvironments"] = test_env
    if revision:
        q["revision"] = revision
    return urllib.parse.urlencode(q)


def import_junit(file: str, project_key: str, test_plan: str | None = None,
                 test_exec: str | None = None, test_env: str | None = None,
                 revision: str | None = None, dry_run: bool = True) -> dict:
    qs = _query(project_key, test_plan, test_exec, test_env, revision)
    server = os.environ.get("XRAY_SERVER_URL")
    url = (f"{server.rstrip('/')}/rest/raven/1.0/import/execution/junit?{qs}" if server
           else f"{CLOUD}/api/v2/import/execution/junit?{qs}")
    if dry_run:
        return {"dry_run": True, "url": url, "file": file,
                "note": "pass dry_run=False (CLI: --yes) to create the Test Execution"}
    with open(file, "rb") as fh:
        body = fh.read()
    if server:
        pat = os.environ.get("JIRA_PAT")
        if not pat:
            return {"ok": False, "error": "JIRA_PAT is not set"}
        token = pat
    else:
        cid, secret = os.environ.get("XRAY_CLIENT_ID"), os.environ.get("XRAY_CLIENT_SECRET")
        if not (cid and secret):
            return {"ok": False, "error": "XRAY_CLIENT_ID and XRAY_CLIENT_SECRET are not set"}
        code, text = _post(f"{CLOUD}/api/v2/authenticate",
                           json.dumps({"client_id": cid, "client_secret": secret}).encode(),
                           {"Content-Type": "application/json"})
        if code != 200:
            return {"ok": False, "stage": "authenticate", "status": code, "body": text[:500]}
        token = text.strip().strip('"')
    code, text = _post(url, body, {"Content-Type": "text/xml",
                                   "Authorization": f"Bearer {token}"})
    out = {"ok": 200 <= code < 300, "status": code, "url": url}
    try:
        out["response"] = json.loads(text)
    except json.JSONDecodeError:
        out["response"] = text[:1000]
    return out
