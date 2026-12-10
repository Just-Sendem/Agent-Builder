"""Wayback Machine CDX and Availability APIs: list captures of a URL, find status
changes (e.g. 200 -> 404) to date a closure, and find the capture closest to a date.
One request per call. Archived content stays copyrighted: use it to date facts."""
from __future__ import annotations

import json
import re
import urllib.parse

from .http import Fetch, FetchError, call, default_fetch

CDX_ENDPOINT = "https://web.archive.org/cdx/search/cdx"
AVAILABLE_ENDPOINT = "https://archive.org/wayback/available"
FIELDS = "timestamp,original,statuscode,digest,mimetype"


def _check_date(v: str | None, name: str) -> None:
    if v is not None and not re.fullmatch(r"\d{4}(\d{2}){0,5}", str(v)):
        raise ValueError(f"{name} must be YYYY, YYYYMM, YYYYMMDD ... (got {v!r})")


def cdx_url(url: str, from_: str | None = None, to: str | None = None, limit: int | None = 1000,
            collapse: str | None = None, fl: str = FIELDS) -> str:
    _check_date(from_, "from")
    _check_date(to, "to")
    params = [("url", url), ("output", "json"), ("fl", fl)]
    if from_:
        params.append(("from", str(from_)))
    if to:
        params.append(("to", str(to)))
    if limit:
        params.append(("limit", str(int(limit))))
    if collapse:
        params.append(("collapse", collapse))
    return CDX_ENDPOINT + "?" + urllib.parse.urlencode(params)


def archive_url(timestamp: str, original: str) -> str:
    return f"https://web.archive.org/web/{timestamp}/{original}"


def _iso(ts: str) -> str:
    ts = (ts + "00000000000000")[:14]
    return f"{ts[0:4]}-{ts[4:6]}-{ts[6:8]}T{ts[8:10]}:{ts[10:12]}:{ts[12:14]}Z"


def parse_cdx(text: str) -> list[dict]:
    if not text or not text.strip():
        return []
    rows = json.loads(text)
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    out = []
    for r in body:
        d = dict(zip(header, r))
        if "timestamp" in d and "original" in d:
            d["date"] = _iso(d["timestamp"])
            d["archive_url"] = archive_url(d["timestamp"], d["original"])
        out.append(d)
    return out


def analyse(snaps: list[dict]) -> dict:
    """Status changes, content changes, last 200 and first failure after it."""
    changes, prev, digests, last_ok = [], None, 0, None
    prev_digest = None
    for s in snaps:
        code = s.get("statuscode")
        if code in (None, "-", ""):
            continue
        if prev is not None and code != prev["statuscode"]:
            changes.append({"from": prev["statuscode"], "to": code,
                            "last_before": prev["timestamp"], "first_after": s["timestamp"],
                            "first_after_date": s["date"], "archive_url": s["archive_url"]})
        if code == "200":
            last_ok = s
            if s.get("digest") and s["digest"] != prev_digest:
                digests += 1
                prev_digest = s["digest"]
        prev = s
    first_fail_after_ok = None
    if last_ok:
        later = [s for s in snaps if s["timestamp"] > last_ok["timestamp"]
                 and s.get("statuscode") not in (None, "-", "", "200")]
        first_fail_after_ok = later[0] if later else None
    hint = None
    if first_fail_after_ok:
        hint = (f"Page last returned 200 on {last_ok['date'][:10]} and returned "
                f"{first_fail_after_ok['statuscode']} by {first_fail_after_ok['date'][:10]}: the change "
                f"(closure, move or site rebuild) happened in that window. Triangulate before concluding.")
    elif last_ok and snaps and snaps[-1] is last_ok:
        hint = f"Last capture ({last_ok['date'][:10]}) returned 200."
    return {"status_changes": changes, "distinct_200_versions": digests,
            "last_200": last_ok, "first_non_200_after_last_200": first_fail_after_ok, "hint": hint}


def snapshots(url: str, from_: str | None = None, to: str | None = None, limit: int = 1000,
              collapse: str | None = None, fetch: Fetch | None = None) -> dict:
    q = cdx_url(url, from_, to, limit, collapse)
    try:
        status, text = call(q, fetch or default_fetch)  # module-level name: tests patch it
    except FetchError as e:
        return {"ok": False, "query_url": q, "error": str(e)}
    if status >= 400:
        return {"ok": False, "query_url": q, "error": f"HTTP {status}: {text[:200]}"}
    try:
        snaps = parse_cdx(text)
    except (json.JSONDecodeError, TypeError) as e:
        return {"ok": False, "query_url": q, "error": f"unparseable CDX response: {e}"}
    res = {"ok": True, "url": url, "query_url": q, "count": len(snaps),
           "truncated": bool(limit and len(snaps) >= limit),
           "first": snaps[0] if snaps else None, "last": snaps[-1] if snaps else None}
    res.update(analyse(snaps))
    res["snapshots"] = snaps
    res["note"] = ("Archived pages are evidence for dating facts; their text and images are still "
                   "copyrighted. Record source, capture date and method.")
    return res


def closest_url(url: str, date: str) -> str:
    _check_date(date, "date")
    return AVAILABLE_ENDPOINT + "?" + urllib.parse.urlencode([("url", url), ("timestamp", date)])


def closest(url: str, date: str, fetch: Fetch | None = None) -> dict:
    q = closest_url(url, date)
    try:
        status, text = call(q, fetch or default_fetch)  # module-level name: tests patch it
    except FetchError as e:
        return {"ok": False, "query_url": q, "error": str(e)}
    if status >= 400:
        return {"ok": False, "query_url": q, "error": f"HTTP {status}: {text[:200]}"}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return {"ok": False, "query_url": q, "error": f"not JSON: {e}"}
    if data.get("error"):
        return {"ok": False, "query_url": q, "error": data["error"]}
    c = (data.get("archived_snapshots") or {}).get("closest")
    if not c:
        return {"ok": True, "query_url": q, "found": False, "closest": None}
    c = dict(c)
    if c.get("timestamp"):
        c["date"] = _iso(c["timestamp"])
    return {"ok": True, "query_url": q, "found": bool(c.get("available")), "closest": c}


__all__ = ["cdx_url", "parse_cdx", "snapshots", "closest", "closest_url", "archive_url", "FetchError"]
