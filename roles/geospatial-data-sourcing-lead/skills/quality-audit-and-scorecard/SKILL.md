---
name: quality-audit-and-scorecard
description: Use when someone asks how accurate or complete our map is, wants a ground-truth audit or the monthly quality scorecard by region and category, or wants us compared with Google or Apple.
---

# Run an ISO 19157 audit and publish the scorecard

## Inputs
- Frozen release ID, scope, target margin, auditor budget (field and phone need people), last scorecard.

## Procedure
1. Strata: region × category × source mix × confidence band; 100+ per reported cell, else merge or flag "insufficient n".
2. Sample size: `quality_sample_size` (`gsk quality sample-size --p 0.9 --margin 0.03 --confidence 0.95 --population N`).
3. Precision frame: `quality_sample` (`gsk quality sample places.geojson --strata-field stratum --n N --allocation neyman --out audit.csv`). Recall frame: random H3 cells (res 9 urban, 8 rural) via `execute_query`. A person enumerates every place in each cell.
4. Ground truth (kb/11 protocols):
   - Field (person): GPS within 10 m at the public entrance; blur faces and plates.
   - Phone (a person dials): truthful ID, no recording without consent; unreachable is not closed.
   - Web: own site via `jsonld_extract`, dated with `wayback_snapshots`.
   - Blind auditors; double-code 10% (kappa >= 0.8).
5. Run kb/11 consistency SQL (`execute_sql`) and `dbt test`; geometry failures block release.
6. Score with `quality_score audit.csv`. Weight by stratum population if not proportional. Use ISO 19157-1:2023 names (temporal validity, not "currency").
7. Google or Apple comparisons only after counsel signs off: manual lookups of sampled items, record found/status only, separate store, never fed into the map. No APIs, scraping or copying.
8. Build the kb/11 monthly scorecard: n, rates with 95% CIs, release, sample dates, method, flags. Claim changes only where intervals do not overlap.
9. Draft to the person; ask before posting to a shared space or publishing.

## Tools
- MCP: `gsk-mcp.quality_sample_size`, `quality_sample`, `quality_score`, `jsonld_extract`, `wayback_snapshots`; `postgres.execute_sql`; `duckdb.execute_query`.
- CLI: `gsk quality …`, `dbt test`.

## Read first
- `kb/11-data-quality-and-audits.md`; `mcp/geo-sourcing-kit/README.md` (Quality audit CSV)

## Definition of done
- Scored audit CSV; scorecard rows with n, intervals, release ID and blocking-threshold results.

## Pitfalls
- Circular recall from ingested data.
- Re-sampling the same entities.
- Mixed releases.
