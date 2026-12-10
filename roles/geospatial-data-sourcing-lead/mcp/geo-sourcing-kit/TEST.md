# TEST.md

## Plan
- Licenses: table of 23 license strings/SPDX ids -> spdx + tier; fuzzy inputs ("cc by 3.0", "Open Database
  License", "Licence Ouverte / Open Licence 2.0", "dl-de/by-2-0"); NC -> red, ND -> yellow, SA -> yellow;
  proprietary / terms of service / unknown / none / empty -> yellow "unrecognised; needs review";
  red-flag phrases (non-commercial, scraped, leaked, Google Maps) including "CC BY 4.0 (scraped)".
- Register (tmp files): add with all 7 intake questions; green -> sourcing-lead; crawl bumps green -> yellow;
  personal data unknown/yes -> yellow with GDPR note; terms forbid method -> red; region CN -> yellow, "stores in
  Ohio" not flagged; duplicate id refused, `replace` works; sign-off refusals (red, sourcing-lead on yellow,
  unanswered intake, unknown id); check flags (missing answers, no license copy, unsigned, unknown method
  allowance); attribution text (OSM, Overture, OGL UK statement, share-alike warning, red excluded, pending
  marker, approved-only, file written only with `out`).
- Wayback: exact CDX and Availability URL construction, date validation, canned CDX JSON -> first/last, a
  200 -> 404 status change with archive URL and hint, distinct content versions; empty and error responses;
  closest capture and its error shape. One request per call asserted.
- Portals (canned JSON, unknown URLs return 404 so URLs are checked exactly): ArcGIS directory -> folder ->
  MapServer and FeatureServer, group layers, non-feature services, record counts via returnCountOnly,
  copyrightText/licenseInfo flags, request cap and truncation, single-layer URL, depth 0, token error;
  Socrata URL and parsing; CKAN generic, data.europa.eu (multilingual titles, bracketed access_url) and the new
  catalog.data.gov search API.
- JSON-LD: HTML fixture with @graph, a Restaurant with PostalAddress/GeoCoordinates/opening hours, an
  Organization accepted on name+address, a nested Store/Florist with a trailing comma, a non-LD script ignored,
  a broken block reported; robots.txt disallow (page never fetched), 403 robots = disallow, 404 robots = allow.
- Match (GeoJSON written per test): true match with phone + domain agreement, near-but-different names
  rejected, legal suffix normalisation, radius boundary (149 m in, 151 m out, in again at 200 m), CSV input
  with missing coordinates, deterministic output, both difflib and rapidfuzz scorers.
- Quality: sample-size 0.9/0.03/95 % = 385, 0.5/0.05 = 385, FPC with N=1000 = 278; proportional (12/6/2),
  equal (7/7/6), Neyman with stratum p (14/4/2), caps with redistribution, two strata fields with a minimum
  per stratum, seed determinism, audit template; Wilson intervals against hand values (90/100 ->
  [0.8256, 0.9448], 17/20 -> [0.6396, 0.9476], 0/10 upper = z^2/(n+z^2)); score: precision, commission,
  recall/omission from reference rows, attribute accuracy and ISO labels, positional mean/median/p90/RMSE/CE90,
  temporal validity, per-stratum blocks.
- CLI: Click runner for `--json`, human output, exit 1 on failed checks and errors, exit 2 on usage errors,
  Wayback with the fetcher monkeypatched.
- MCP: server imports and registers all 16 tools with descriptions. Stdio round trip run manually with an MCP
  client script (outside the repo): list tools, call `license_classify` and `quality_sample_size`.

## Not covered here (needs the network)
- Live endpoints. Checked by hand on 2026-12-10 with single requests: `portal ckan https://data.europa.eu`,
  `portal ckan https://catalog.data.gov`, `portal socrata "building permits"`, `wayback snapshots example.com`,
  `portal arcgis https://sampleserver6.arcgisonline.com/arcgis/rest/services --max-requests 8 --depth 0`.
  All parsed correctly. Re-check when a portal changes its API (catalog.data.gov already did once).
- `jsonld` against a live business site (deliberately not exercised: register the site first).

## Review regressions (independent review, 2026-12-10)
- CC strings with a non-commercial qualifier ("CC BY 4.0, not for commercial use", "research use only") -> red.
- CDLA-Permissive-2.0: green, attribution_required false (notice duty: include the license text).
- Region matching: "Indiana", "US-IN", "Chinatown", "Koreatown" not flagged; "IN-MH", "CN-BJ", "South Korea" flagged.
- Match grid: pairs across the antimeridian and within 0.001 deg of a pole are found; a randomised check
  (400 points incl. poles and the dateline, 500 m) finds every pair within the radius.
- Name normalisation keeps the last token ("Co" stays "co").
- robots.txt 5xx -> disallow, page never fetched (RFC 9309).
- Network failures (fetch raises OSError) -> `ok: false` for Socrata, CKAN, ArcGIS, Wayback snapshots/closest.
- CKAN base URL variants (`/api`, `/api/3`, `/api/3/action`, `.../package_search`) -> one package_search URL.
- CLI `match` / `quality sample` on a missing file -> JSON error, exit 1 (no traceback).

## Results (2026-12-10, Python 3.15.2, click 8.5.1, rapidfuzz 3.14.7, pytest 9.2.0)
- mcp 2.3.0 (MCPServer): 78 passed in 0.6s, also with sockets blocked (no network in tests). Stdio round
  trip: 16 tools listed; `license_classify("CC BY-NC 4.0")` -> CC-BY-NC-4.0 red;
  `quality_sample_size(0.9, 0.03, 0.95)` -> 385.
- mcp 1.30.0 (FastMCP), separate venv: server imports, 16 tools registered, same stdio round trip result.
