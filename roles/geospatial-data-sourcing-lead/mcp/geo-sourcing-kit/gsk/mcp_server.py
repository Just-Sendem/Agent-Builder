"""MCP server over the same core functions as the gsk CLI.

Run: gsk-mcp   (stdio). Works with the MCP Python SDK 2.x (MCPServer) and 1.x (FastMCP).
Network tools make single GETs to public APIs (Wayback, ArcGIS REST, Socrata, CKAN,
one web page + its robots.txt). Writes only the register file and explicit `out` files.
"""
from __future__ import annotations

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .core import jsonld, licenses, match, portals, quality, register, wayback

server = _Server(
    "geo-sourcing-kit",
    instructions=(
        "Map-data sourcing tools: classify licenses into green/yellow/red tiers, keep the source "
        "compliance register (7 intake questions, sign-off: sourcing lead for green, counsel for "
        "yellow, red never used) and generate ATTRIBUTION.md, date openings/closures from Wayback "
        "captures, sweep ArcGIS/Socrata/CKAN portal metadata, extract schema.org LocalBusiness facts "
        "from one page (robots.txt checked), find candidate place matches between two point files, "
        "and design/score ISO 19157 quality audits. Register a source before collecting from it."
    ),
)


@server.tool()
def license_classify(license_string: str) -> dict:
    """Classify a license string or SPDX id (e.g. "CC BY-NC 4.0", "ODbL-1.0", "Open Government
    Licence v3.0", "terms of service") into tier green/yellow/red with commercial_use,
    share_alike, attribution_required and notes. Unknown -> yellow, needs review."""
    return licenses.classify(license_string)


@server.tool()
def register_add(id: str, name: str, license: str, url: str | None = None, terms_url: str | None = None,
                 method: str | None = None, method_allowed: str = "unknown", personal_data: str = "unknown",
                 lawful_basis: str | None = None, region: str | None = None, country_rules: str | None = None,
                 coverage: str | None = None, cadence: str | None = None, cost: str | None = None,
                 notes: str | None = None, license_copy_path: str | None = None,
                 attribution: str | None = None, checked_at: str | None = None, replace: bool = False,
                 register_path: str = register.DEFAULT_REGISTER) -> dict:
    """Add a source to the compliance register. method: download|api|partner-feed|crawl;
    personal_data and method_allowed: yes|no|unknown. Computes tier (crawl bumps green to yellow;
    personal data yes/unknown -> at least yellow; terms forbid method -> red), the sign-off path and
    the 7 intake answers (null where a human must answer)."""
    return register.add(register_path, id=id, name=name, license=license, url=url, terms_url=terms_url,
                        method=method, method_allowed=method_allowed, personal_data=personal_data,
                        lawful_basis=lawful_basis, region=region, country_rules=country_rules,
                        coverage=coverage, cadence=cadence, cost=cost, notes=notes,
                        license_copy_path=license_copy_path, attribution=attribution,
                        checked_at=checked_at, replace=replace)


@server.tool()
def register_list(tier: str | None = None, open_only: bool = False,
                  register_path: str = register.DEFAULT_REGISTER) -> dict:
    """List register entries, optionally by tier (green|yellow|red) or only those awaiting sign-off."""
    return register.list_sources(register_path, tier, open_only)


@server.tool()
def register_check(id: str | None = None, register_path: str = register.DEFAULT_REGISTER) -> dict:
    """Find entries with unanswered intake questions, no saved license copy, red tier, or no sign-off."""
    return register.check(register_path, id)


@server.tool()
def register_attribution(fmt: str = "md", out: str | None = None, approved_only: bool = False,
                         register_path: str = register.DEFAULT_REGISTER) -> dict:
    """Build ATTRIBUTION.md text grouped by license with required credits and share-alike warnings.
    Writes a file only when out is given."""
    return register.attribution(register_path, fmt, out, approved_only)


@server.tool()
def register_sign_off(id: str, by: str, role: str, date: str | None = None, note: str | None = None,
                      register_path: str = register.DEFAULT_REGISTER) -> dict:
    """Record sign-off (role: sourcing-lead|counsel). Refuses red sources, refuses sourcing-lead on
    yellow, and refuses while intake questions are unanswered. Only call when that person agreed."""
    return register.sign_off(register_path, id, by, role, date, note)


@server.tool()
def wayback_snapshots(url: str, from_date: str | None = None, to_date: str | None = None,
                      limit: int = 1000, collapse: str | None = None) -> dict:
    """List Wayback Machine captures of a URL (CDX API, one request). Returns first/last capture,
    archive URLs, status changes (e.g. 200 -> 404) and a hint for dating a closure. Dates YYYY[MMDD];
    collapse e.g. "digest" or "timestamp:8"."""
    try:
        return wayback.snapshots(url, from_date, to_date, limit, collapse)
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@server.tool()
def wayback_closest(url: str, date: str) -> dict:
    """Capture of a URL closest to a date (YYYYMMDD) via the Wayback Availability API."""
    try:
        return wayback.closest(url, date)
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@server.tool()
def portal_arcgis(services_url: str, depth: int = 2, max_requests: int = 60, count: bool = True) -> dict:
    """Walk an ArcGIS REST services directory (or one FeatureServer/MapServer/layer): services,
    layers, geometry type, fields, maxRecordCount, record counts, and flags copyrightText /
    licenseInfo to read. Metadata only, capped at max_requests."""
    return portals.arcgis(services_url, depth, max_requests, count)


@server.tool()
def portal_socrata(query: str, domain: str | None = None, limit: int = 20) -> dict:
    """Search Socrata open-data portals (Discovery API) for datasets; returns name, domain, id,
    link, updatedAt, license and column names."""
    return portals.socrata(query, domain, limit)


@server.tool()
def portal_ckan(base_url: str, query: str, rows: int = 20) -> dict:
    """Search a CKAN catalog with package_search (e.g. https://data.europa.eu, any CKAN base URL;
    catalog.data.gov uses its newer /search API). Returns title, org, license, modified, resources."""
    return portals.ckan(base_url, query, rows)


@server.tool()
def jsonld_extract(source: str | None = None, html: str | None = None,
                   types: list[str] | None = None) -> dict:
    """Extract schema.org LocalBusiness (and subtypes) facts from JSON-LD: name, address, geo,
    telephone, url, opening hours, sameAs. source = HTML file path or one URL (robots.txt is checked
    first; refused if disallowed), or pass html directly. Record the site in the register first."""
    return jsonld.extract_from_source(source, types, html)


@server.tool()
def match_candidates(a_path: str, b_path: str, radius_m: float = 150.0, min_score: float = 0.6,
                     name_field: str = "name", b_name_field: str | None = None, out: str | None = None,
                     max_pairs: int | None = 200) -> dict:
    """Candidate matches between two point files (GeoJSON FeatureCollection or CSV with lat/lon):
    grid blocking within radius_m, haversine distance, name similarity, phone/domain agreement.
    Returns scored pairs and unmatched counts; out writes all pairs to CSV."""
    return match.match(a_path, b_path, radius_m, min_score, name_field, b_name_field, "auto", out, max_pairs)


@server.tool()
def quality_sample(input_path: str, strata_fields: list[str], n: int, seed: int = 7,
                   allocation: str = "proportional", expected_p: float = 0.9,
                   stratum_p: dict[str, float] | None = None, min_per_stratum: int = 0,
                   out: str | None = None) -> dict:
    """Stratified random audit sample (proportional|equal|neyman), deterministic for a seed.
    out writes an audit CSV template ready for `quality_score`."""
    return quality.sample(input_path, strata_fields, n, seed, allocation, expected_p, stratum_p,
                          min_per_stratum, out)


@server.tool()
def quality_sample_size(p: float = 0.9, margin: float = 0.03, confidence: float = 0.95,
                        population: int | None = None) -> dict:
    """Sample size to estimate a proportion p within +/- margin (normal approximation, optional
    finite population correction). p=0.9, margin=0.03, 95% -> 385."""
    return quality.sample_size(p, margin, confidence, population)


@server.tool()
def quality_score(audit_csv: str, confidence: float = 0.95) -> dict:
    """Score an audit CSV per stratum and overall: precision (commission), recall (omission, from
    in_reference rows), *_ok attribute accuracy, positional accuracy (mean, median, p90, CE90, RMSE)
    and temporal validity (current), each with Wilson intervals and ISO 19157-1 labels."""
    return quality.score(audit_csv, confidence)


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
