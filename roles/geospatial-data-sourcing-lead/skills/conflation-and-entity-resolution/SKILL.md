---
name: conflation-and-entity-resolution
description: Use when someone asks to merge, dedupe or conflate place data from several sources into one set of canonical places with stable IDs, or to explain why two records were or were not merged.
---

# Conflate sources into canonical entities with stable IDs

## Inputs
- Normalized source tables pinned to a version; last run's `xwalk` and `entity` tables (none on a first run).

## Procedure
1. Gate: `register_check` each source. Stop on red or unsigned yellow. Never input Google, Apple, Bing, Yelp or TripAdvisor content, or anything scraped or traced from them. Merging OSM with proprietary places into one table needs the leadership ODbL decision and counsel first (kb/05, kb/15 Decision rules).
2. Normalize as in kb/10 step 1. For Overture, join via bridge files before matching (kb/06 Decision rules).
3. Baseline: `match_candidates` (`gsk match a.geojson b.geojson --radius-m 150 --out pairs.csv --json`).
4. Production: Splink 5 per kb/10 step 3 (`python conflate.py`), two EM passes. Check blocking recall against an exact `ST_DWithin` join on a sample.
5. Gray zone (0.5 to 0.95): embeddings or an LLM judge (kb/10 step 4). A person labels ~200 pairs by score band plus every model-vs-LLM disagreement. No personal data to an LLM without a DPA.
6. Choose the cluster threshold for precision >= 0.98, cluster, then split oversized clusters (food courts, malls).
7. Stable IDs: run the votes/inherit SQL until nothing changes (kb/10 step 5). Log merges, splits and retirements. Never reuse an ID. GERS IDs are foreign keys only.
8. Choose attributes with `source-precedence-rules`; write `attr_provenance` rows (kb/14).
9. Score the labels with `quality_score`. Report pairwise and cluster precision/recall with Wilson intervals, entity count and ID events.

## Tools
- MCP: `gsk-mcp.register_check`, `gsk-mcp.match_candidates`, `gsk-mcp.quality_score`, `duckdb.execute_query`, `postgres.execute_sql`.
- CLI: `gsk match`, `python` (splink, rapidfuzz), `hoot conflate` (footprints, roads), `ogr2ogr`.

## Read first
- `kb/10-conflation-and-entity-resolution.md` (Procedures, Decision rules); `kb/06-overture-maps.md` (GERS); `kb/14-pipelines-tiles-routing-provenance.md` (provenance)

## Definition of done
- Entities, `xwalk`, event log and provenance for pinned approved sources, plus a match report with intervals.

## Pitfalls
- Phone or domain alone merging chain branches.
- Shared-lineage sources counted as independent.
- Per-dump IDs breaking stability.
- No H3 neighbour rings.
- LLM-only merges.
