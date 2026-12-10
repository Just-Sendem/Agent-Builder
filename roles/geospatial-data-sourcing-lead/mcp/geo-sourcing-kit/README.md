# geo-sourcing-kit (`gsk` CLI + `gsk-mcp` server)

Built because no maintained MCP covered these map-data sourcing jobs (checked 2026-12-10 by web search of
MCP directories, PyPI and npm):

| Gap | What exists, and why it misses the job |
|---|---|
| License string -> green/yellow/red tier with ODbL/CC/OGL/CDLA obligations | Nothing found. GIS MCPs (mcp-geo, geospatial-mcp-server, Overpass, Overture/PlaceRoot servers) serve data; none classify licenses |
| Source compliance register: 7 intake questions, sign-off path, ATTRIBUTION.md | Nothing found |
| Wayback CDX with status-change detection to date a closure | Wayback MCPs exist (mcp-wayback-machine, mcp-server-wayback, waybackmcp.com) and list captures, but none flag 200 -> 404 windows; one of them is CC BY-NC-SA, which we cannot use commercially |
| ArcGIS REST directory sweep (any server: services, layers, fields, counts, copyrightText) | Only per-city ArcGIS MCPs (DC, Seattle, Sacramento ...) that query one portal's datasets |
| Socrata / CKAN search | Socrata MCPs exist (opengov-mcp-server, @cyanheads/socrata-mcp-server); one Boston-only CKAN server. Kept here so one tool covers all three portal kinds and data.europa.eu / new catalog.data.gov |
| Place matching between two point files (blocking, name/phone/domain scoring) | Nothing found |
| ISO 19157-1 audit design and scoring with Wilson intervals | Nothing found |

Design follows the CLI-Anything method: Click CLI first, human output by default and `--json` for agents,
non-zero exit on failure, tests on synthetic data with HTTP mocked, then a thin MCP layer over the same core
functions, and a `SKILL.md` so agents can discover it.

## Install

```bash
pip install -e .                 # or: pipx install .
pip install -e '.[match]'        # optional: rapidfuzz for name similarity (difflib fallback otherwise)
gsk --help
gsk-mcp                          # stdio MCP server (SDK 2.x MCPServer or 1.x FastMCP)
```

Claude Code: `claude mcp add geo-sourcing-kit -- gsk-mcp`. Python >= 3.10. Dependencies: click, mcp.
No GDAL or GeoPandas: GeoJSON and CSV are read with the stdlib. Environment variables: none.

## Commands

| CLI | MCP tool | Notes |
|---|---|---|
| `gsk license classify "<license or SPDX id>"` | `license_classify` | tier, commercial_use, share_alike, attribution_required, notes |
| `gsk register add --id --name --license [--url --terms-url --method --method-allowed --personal-data --lawful-basis --region --country-rules --coverage --cadence --cost --notes --license-copy --attribution --checked-at --replace]` | `register_add` | default file `sources/register.json` (`--register` to change) |
| `gsk register list [--tier] [--open]` | `register_list` | `--open` = awaiting sign-off |
| `gsk register check [ID]` | `register_check` | exit 1 when any issue |
| `gsk register attribution [--format md\|json] [--out ATTRIBUTION.md] [--approved-only]` | `register_attribution` | writes only with `--out` |
| `gsk register sign-off ID --by NAME --role sourcing-lead\|counsel` | `register_sign_off` | refuses red, sourcing-lead on yellow, unanswered intake |
| `gsk wayback snapshots URL [--from --to --limit --collapse]` | `wayback_snapshots` | one CDX request |
| `gsk wayback closest URL --date YYYYMMDD` | `wayback_closest` | Availability API |
| `gsk portal arcgis SERVICES_URL [--depth 2 --max-requests 60 --no-count]` | `portal_arcgis` | directory, folder, service or layer URL |
| `gsk portal socrata QUERY [--domain D --limit 20]` | `portal_socrata` | Discovery API |
| `gsk portal ckan BASE_URL QUERY [--rows 20]` | `portal_ckan` | see endpoints below |
| `gsk jsonld FILE_OR_URL [--types A,B]` | `jsonld_extract` | robots.txt checked for URLs; MCP also takes `html` |
| `gsk match A B [--radius-m 150 --min-score 0.6 --name-field name --out pairs.csv]` | `match_candidates` | GeoJSON points or CSV with lat/lon |
| `gsk quality sample INPUT --strata-field F --n N [--seed 7 --allocation proportional\|equal\|neyman --expected-p 0.9 --stratum-p K=P --out audit.csv]` | `quality_sample` | `--out` writes an audit CSV template |
| `gsk quality sample-size --p 0.9 --margin 0.03 --confidence 0.95 [--population N]` | `quality_sample_size` | 0.9 / 0.03 / 95 % -> 385 |
| `gsk quality score AUDIT.csv` | `quality_score` | per stratum and overall |

## Rules the tool enforces

- Tiers: license tier first. `--method crawl` bumps green to yellow. `--personal-data yes|unknown` gives at
  least yellow and adds a GDPR / UK GDPR / CCPA note. `--method-allowed no` (terms forbid the method) gives red.
  Region tokens `CN`, `KR`, `IN` (upper case; in an ISO 3166-2 code only the country part counts, so `IN-MH`
  matches and `US-IN` does not) or the whole words China, Korea, India give at least yellow with a
  national-mapping note. Sign-off: green = sourcing-lead, yellow = counsel, red = blocked.
- Intake answers are filled from the inputs; a question stays `null` when a person must answer it
  (Q5 without lawful basis when personal data is yes/unknown, Q6 without `--country-rules`, Q4 without a method).
  Sign-off is refused until Q1-Q6 are answered.
- Network: single GETs to the public endpoints below, User-Agent `geo-sourcing-kit/0.1`, 30 s timeout.
  `portal arcgis` is capped by `--max-requests`. `jsonld` on a URL makes exactly two requests (robots.txt, page);
  robots.txt 401/403, 429 or 5xx counts as disallow-all (RFC 9309), other 4xx as no rules. Network failures
  (DNS, timeout) come back as `ok: false` with an error, never a traceback.
- Writes: only the register file and explicit `--out` files.

## Endpoints used

- Wayback CDX: `https://web.archive.org/cdx/search/cdx?url=&output=json&fl=timestamp,original,statuscode,digest,mimetype&from=&to=&limit=&collapse=`
- Wayback Availability: `https://archive.org/wayback/available?url=&timestamp=`
- ArcGIS REST: `<dir>?f=json`, `<service>?f=json`, `<layer>?f=json`, `<layer>/query?where=1%3D1&returnCountOnly=true&f=json`
- Socrata Discovery: `https://api.us.socrata.com/api/catalog/v1?q=&domains=&only=dataset&limit=`
- CKAN: `<base>/api/3/action/package_search?q=&rows=`. A base given as the site root or ending in `/api`,
  `/api/3`, `/api/3/action` or `/api/3/action/package_search` gives the same URL; a base ending in `/ckan`
  gets `/package_search` appended directly.
- data.europa.eu: base `https://data.europa.eu` is mapped to its CKAN-compatible endpoint
  `https://data.europa.eu/api/hub/search/ckan/package_search` (titles are multilingual; English is preferred).
- catalog.data.gov: its CKAN action API returned 404 on 2026-12-10. The kit uses the new catalog search API,
  `https://catalog.data.gov/search?q=&per_page=` (DCAT-US records), and links `https://catalog.data.gov/dataset/<slug>`.

## Match scoring

Blocking: a lat/lon grid sized to the radius (cell height `radius / 110000` degrees; cell width from the exact
spherical bound at the poleward edge of the neighbouring rows, one 360-degree cell in rows that reach a pole;
lookups also try lon +/- 360 so pairs across the antimeridian are found), so every pair within the radius is
compared exactly once. Then haversine
distance (sphere radius 6,371,008.8 m); pairs farther than the radius are dropped (equal to the radius is kept).

```
name_similarity = token_set_ratio(normalise(a), normalise(b))   # rapidfuzz, else difflib equivalent; 0..1
normalise       = NFKD, strip accents, lower, & -> and, drop apostrophes, punctuation -> space,
                  drop trailing legal suffixes (inc, llc, ltd, gmbh, corp, co, plc, sa, srl, bv, ag, pty ...)
distance_score  = 1 - distance_m / radius_m
score = clamp01(0.6 * name_similarity + 0.4 * distance_score
                + 0.15 if phones agree (last 10 digits)  - 0.10 if both present and differ
                + 0.10 if website domains agree (host without www))
```

Pairs with `score >= --min-score` are returned, sorted by score, then distance, then ids. Output also gives
`candidate_pairs_within_radius`, `a_unmatched`, `b_unmatched` and `a_multi_matched`. These are candidates
for review, not merges.

## Quality audit CSV

`gsk quality sample --out audit.csv` writes this template; fill it in the field or desk check, then score it.

| Column | Meaning |
|---|---|
| `id`, `stratum` | record id and stratum label |
| `in_reference` | `false` (default) = a sampled record of ours; `true` = a row from a reference (ground-truth) sample |
| `exists` | ours: the place exists as recorded (commission check) |
| `found` | reference rows: we have this place (omission check). `exists` is accepted as a fallback |
| `*_ok` (`name_ok`, `address_ok`, `phone_ok`, `hours_ok`, `category_ok`, `website_ok`, any other) | attribute correct: true / false / blank |
| `position_error_m` | horizontal distance from true position, metres |
| `current` | the record is current (temporal validity) |

Scores, each with a Wilson score interval (default 95 %), labelled with ISO 19157-1 element names:
precision and commission rate (completeness / commission), recall and omission rate (completeness / omission),
attribute accuracy (thematic accuracy / classification correctness for `category_ok`, non-quantitative
attribute correctness for the rest), positional accuracy (absolute or external accuracy: mean, median, p90 =
empirical CE90, RMSE, `ce90_from_rmse = 1.5175 x RMSE` for circular normal errors, `nssda_95 = 1.7308 x RMSE`),
temporal validity (`current`). Overall figures pool all rows: weight by stratum population if the sample was
disproportionate.

## Tests

`pip install -e '.[test,match]' && pytest -q` (62 tests; see TEST.md).
