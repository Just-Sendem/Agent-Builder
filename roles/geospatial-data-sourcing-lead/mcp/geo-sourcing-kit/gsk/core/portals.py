"""Read-only metadata sweeps of open-data portals: ArcGIS REST services directories,
the Socrata Discovery API and CKAN package_search (plus the 2025+ catalog.data.gov
search API). Never downloads data; every call is capped."""
from __future__ import annotations

import re
import urllib.parse

from .http import Fetch, FetchError, get_json

TERMS_REMINDER = ("copyrightText / licenseInfo / description are flagged where present. Read the "
                  "layer's and the portal's terms and record them in the register before using any data.")
SOCRATA_ENDPOINT = "https://api.us.socrata.com/api/catalog/v1"


def _short(text, n=400):
    if not text:
        return None
    text = re.sub(r"<[^>]+>", " ", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:n] + ("…" if len(text) > n else "") if text else None


class _Budget:
    def __init__(self, max_requests: int, fetch: Fetch | None):
        self.max, self.used, self.fetch, self.skipped = max_requests, 0, fetch, []

    def get(self, url: str):
        if self.used >= self.max:
            self.skipped.append(url)
            return None
        self.used += 1
        return get_json(url, self.fetch)


def _with_f(url: str, extra: str = "") -> str:
    return f"{url}?f=json{extra}"


def arcgis(services_url: str, depth: int = 2, max_requests: int = 60, count: bool = True,
           fetch: Fetch | None = None) -> dict:
    """Walk an ArcGIS REST services directory, a folder, a FeatureServer/MapServer, or a layer."""
    root = services_url.split("?")[0].rstrip("/")
    b = _Budget(max_requests, fetch)
    out = {"ok": True, "root": root, "folders": [], "services": [], "other_services": [],
           "errors": [], "terms_flags": []}

    def flag(where, d):
        found = {k: _short(d.get(k), 600) for k in ("copyrightText", "licenseInfo", "description",
                                                    "serviceDescription") if d.get(k)}
        if found.get("copyrightText") or found.get("licenseInfo"):
            out["terms_flags"].append({"where": where, **found})
        return found

    def layer(svc_url, lid, summary):
        url = f"{svc_url}/{lid}"
        rec = {"id": lid, "name": summary.get("name"), "url": url}
        try:
            d = b.get(_with_f(url))
        except FetchError as e:
            out["errors"].append({"url": url, "error": str(e)})
            return rec
        if d is None:
            rec["skipped"] = "request cap reached"
            return rec
        if "error" in d:
            out["errors"].append({"url": url, "error": d["error"]})
            return rec
        rec.update({"name": d.get("name", rec["name"]), "type": d.get("type"),
                    "geometryType": d.get("geometryType"), "maxRecordCount": d.get("maxRecordCount"),
                    "fields": [{"name": f.get("name"), "type": f.get("type")} for f in d.get("fields") or []]})
        rec.update(flag(url, d))
        if count and d.get("type") in ("Feature Layer", "Table", None) and d.get("fields") is not None:
            try:
                c = b.get(f"{url}/query?where=1%3D1&returnCountOnly=true&f=json")
                if c is None:
                    rec["record_count"] = None
                    rec["count_skipped"] = "request cap reached"
                elif "error" in c:
                    out["errors"].append({"url": url + "/query", "error": c["error"]})
                else:
                    rec["record_count"] = c.get("count")
            except FetchError as e:
                out["errors"].append({"url": url + "/query", "error": str(e)})
        return rec

    def service(svc_url, name, stype, d=None):
        rec = {"name": name, "type": stype, "url": svc_url, "layers": []}
        try:
            d = d if d is not None else b.get(_with_f(svc_url))
        except FetchError as e:
            out["errors"].append({"url": svc_url, "error": str(e)})
            out["services"].append(rec)
            return
        if d is None:
            rec["skipped"] = "request cap reached"
            out["services"].append(rec)
            return
        if "error" in d:
            out["errors"].append({"url": svc_url, "error": d["error"]})
            out["services"].append(rec)
            return
        rec.update(flag(svc_url, d))
        for lyr in (d.get("layers") or []) + (d.get("tables") or []):
            if lyr.get("subLayerIds"):
                rec["layers"].append({"id": lyr.get("id"), "name": lyr.get("name"), "type": "Group Layer"})
                continue
            rec["layers"].append(layer(svc_url, lyr.get("id"), lyr))
        out["services"].append(rec)

    def directory(url, level, d=None):
        try:
            d = d if d is not None else b.get(_with_f(url))
        except FetchError as e:
            out["errors"].append({"url": url, "error": str(e)})
            return
        if d is None:
            return
        if "error" in d:
            out["errors"].append({"url": url, "error": d["error"]})
            return
        base = re.sub(r"/rest/services/.*$", "/rest/services", url) if "/rest/services" in url else url
        for svc in d.get("services") or []:
            sname, stype = svc.get("name", ""), svc.get("type", "")
            surl = svc.get("url") or f"{base}/{sname}/{stype}"
            if stype in ("FeatureServer", "MapServer"):
                service(surl, sname, stype)
            else:
                out["other_services"].append({"name": sname, "type": stype, "url": surl})
        for folder in d.get("folders") or []:
            furl = f"{base}/{folder}"
            out["folders"].append(furl)
            if level < depth:
                directory(furl, level + 1)

    m = re.search(r"/(FeatureServer|MapServer)(/(\d+))?$", root)
    if m and m.group(3) is not None:
        svc_url = root[: m.start(2)]
        rec = {"name": svc_url.rsplit("/", 2)[-2], "type": m.group(1), "url": svc_url,
               "layers": [layer(svc_url, int(m.group(3)), {})]}
        out["services"].append(rec)
    elif m:
        service(root, root.rsplit("/", 2)[-2], m.group(1))
    else:
        directory(root, 0)
    out.update(requests_used=b.used, max_requests=max_requests, truncated=bool(b.skipped),
               skipped_requests=len(b.skipped), terms_reminder=TERMS_REMINDER,
               layer_count=sum(len(s["layers"]) for s in out["services"]))
    if out["errors"] and not out["services"]:
        out["ok"] = False
    return out


def socrata_url(query: str, domain: str | None = None, limit: int = 20) -> str:
    params = [("q", query)]
    if domain:
        params.append(("domains", domain))
    params += [("only", "dataset"), ("limit", str(int(limit)))]
    return SOCRATA_ENDPOINT + "?" + urllib.parse.urlencode(params)


def socrata(query: str, domain: str | None = None, limit: int = 20, fetch: Fetch | None = None) -> dict:
    q = socrata_url(query, domain, limit)
    try:
        d = get_json(q, fetch) or {}
    except FetchError as e:
        return {"ok": False, "query_url": q, "error": str(e)}
    rows = []
    for r in d.get("results") or []:
        res, meta = r.get("resource") or {}, r.get("metadata") or {}
        rows.append({"name": res.get("name"), "id": res.get("id"), "domain": meta.get("domain"),
                     "link": r.get("link") or r.get("permalink"), "permalink": r.get("permalink"),
                     "updatedAt": res.get("data_updated_at") or res.get("updatedAt"),
                     "description": _short(res.get("description"), 300),
                     "license": meta.get("license") or res.get("license"),
                     "attribution": res.get("attribution"),
                     "columns": (res.get("columns_field_name") or [])[:40]})
    return {"ok": True, "query_url": q, "total": d.get("resultSetSize"), "returned": len(rows),
            "datasets": rows, "terms_reminder": "Check each dataset's license and the portal's terms of use."}


def _pick_lang(v, lang="en"):
    if isinstance(v, dict):
        return v.get(lang) or next(iter(v.values()), None)
    return v


def ckan_url(base_url: str, query: str, rows: int = 20) -> tuple[str, str]:
    """Return (flavor, url). flavor: ckan | datagov."""
    base = base_url.rstrip("/")
    host = urllib.parse.urlparse(base if "://" in base else "https://" + base).netloc
    if host == "catalog.data.gov":
        return "datagov", "https://catalog.data.gov/search?" + urllib.parse.urlencode(
            [("q", query), ("per_page", str(int(rows)))])
    if host == "data.europa.eu" and "/api/" not in base:
        base = "https://data.europa.eu/api/hub/search/ckan"
    base = re.sub(r"/package_search$", "", base)
    if base.endswith("/ckan"):
        action = base + "/package_search"
    else:  # accept the site root or any of .../api, .../api/3, .../api/3/action
        base = re.sub(r"/api(/3(/action)?)?$", "", base)
        action = base + "/api/3/action/package_search"
    return "ckan", action + "?" + urllib.parse.urlencode([("q", query), ("rows", str(int(rows)))])


def _clean_url(u):
    if isinstance(u, list):
        u = u[0] if u else None
    if isinstance(u, str):
        u = u.strip()
        if u.startswith("[") and u.endswith("]"):
            u = u[1:-1].split(",")[0].strip()
    return u


def ckan(base_url: str, query: str, rows: int = 20, fetch: Fetch | None = None) -> dict:
    flavor, q = ckan_url(base_url, query, rows)
    try:
        d = get_json(q, fetch) or {}
    except FetchError as e:
        return {"ok": False, "query_url": q, "error": str(e)}
    out = []
    if flavor == "datagov":
        for r in d.get("results") or []:
            dc = r.get("dcat") or {}
            org = r.get("organization") or {}
            out.append({"title": r.get("title") or dc.get("title"),
                        "organization": org.get("name") if isinstance(org, dict) else org,
                        "publisher": r.get("publisher"),
                        "license_id": dc.get("license"), "license_title": None,
                        "metadata_modified": dc.get("modified"),
                        "link": f"https://catalog.data.gov/dataset/{r['slug']}" if r.get("slug") else None,
                        "resources": [{"format": x.get("format"), "url": x.get("downloadURL") or x.get("accessURL"),
                                       "name": x.get("title")} for x in dc.get("distribution") or []]})
        return {"ok": True, "flavor": flavor, "query_url": q, "total": None, "returned": len(out),
                "datasets": out, "next_after": d.get("after")}
    if not d.get("success", True):
        return {"ok": False, "query_url": q, "error": d.get("error")}
    result = d.get("result") or {}
    base = q.split("/api/3/action/")[0] if "/api/3/action/" in q else None
    for r in result.get("results") or []:
        trans = (r.get("translation") or {})
        title = _pick_lang(r.get("title")) or (_pick_lang(trans) or {}).get("title")
        org = r.get("organization") or {}
        link = (f"{base}/dataset/{r.get('name') or r.get('id')}" if base
                else f"https://data.europa.eu/data/datasets/{r.get('id')}" if "data.europa.eu" in q else None)
        out.append({"title": title,
                    "organization": _pick_lang(org.get("title")) if isinstance(org, dict) else org,
                    "license_id": r.get("license_id"), "license_title": r.get("license_title"),
                    "metadata_modified": r.get("metadata_modified"), "link": link,
                    "resources": [{"format": x.get("format"), "name": _pick_lang(x.get("name")),
                                   "url": _clean_url(x.get("url") or x.get("access_url") or x.get("download_url"))}
                                  for x in r.get("resources") or []]})
    return {"ok": True, "flavor": flavor, "query_url": q, "total": result.get("count"),
            "returned": len(out), "datasets": out}
