---
name: source-precedence-rules
description: Use when someone asks which source we should trust for an address, hours, name, category or footprint in a region, wants the precedence table set or changed, or asks how confident we are in a place's attributes.
---

# Set attribute-by-region source precedence and confidence

## Inputs
- Scope (attributes, regions, categories); current rules table `(attribute, region, category, rank, source, max_age_days)`; latest audit results.

## Procedure
1. List candidate sources with `register_list`. Rank only approved sources: never red, yellow only with counsel sign-off. Share-alike sources feed only layers the ODbL decision allows (kb/15).
2. Measure each source with `execute_sql` on `attr_provenance` (kb/14): fill rate, freshness, disagreement rate. Add audited accuracy (`*_ok` via `quality_score`).
3. Draft the rules from the defaults in kb/10 step 6. A regional registry may go first. Reorder only when audit intervals do not overlap; mark ranks without audits "unaudited".
4. Count sources that share lineage as one vote (Overture places include Meta and Foursquare; vendors repackage OSM).
5. Confidence: use the existence formula in kb/10 step 7 (r = audited reliability, h = half-life per source). Overture `confidence` is not a probability (kb/06).
6. Dry run: apply the rules to the last release in a scratch table and diff the selected values. Web-check ~50 changed values; a person makes any phone calls.
7. Show the person rules, evidence and diff; after approval, commit as a dbt seed.
8. Release gate: the kb/14 query must return 0 rows.

## Tools
- MCP: `gsk-mcp.register_list`, `gsk-mcp.quality_score`, `postgres.execute_sql`.
- CLI: `dbt seed`, `dbt test`.

## Read first
- `kb/10-conflation-and-entity-resolution.md` (steps 6, 7); `kb/14-pipelines-tiles-routing-provenance.md` (provenance); `kb/11-data-quality-and-audits.md` (Decision rules)

## Definition of done
- A versioned rules table: every attribute × region has an approved source and cited or "unaudited" ranks; diff reviewed; gate returns 0 rows.

## Pitfalls
- Unverified owner claims (spam, hijacks).
- Brand feeds missing temporary closures.
- `max_age_days` ignored, so stale values win.
- Rules finer than audits support.
