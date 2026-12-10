---
name: source-ingestion-pipeline
description: Use when someone asks to build, schedule or fix a repeatable pipeline that pulls one source and normalizes, geocodes, dedupes and versions it.
---

# Build a repeatable ingestion pipeline for one source

## Inputs
- Register id, URL/API, cadence, a sample file, target schema. No register entry: run `source-intake-review` first.

## Procedure
1. Gate: `gsk-mcp.register_check <id>`. Stop on red, open intake or no sign-off (green: sourcing lead; yellow: counsel). The pull method must be one the terms allow; never bypass logins, CAPTCHAs or rate limits.
2. Pull and snapshot to `raw/<id>/<YYYY-MM-DD>/`: data, headers, dated terms copy, `SHA256SUMS`; raw is write-once (kb/14 Procedures).
3. Normalize: `ogr2ogr -f Parquet … -t_srs EPSG:4326 -makevalid` (kb/02). Assign the source CRS, never guess (`projinfo`; GCJ-02/BD-09 data does not align, kb/01). Keep native fields; map categories with `category-taxonomy-mapping`.
4. Geocode missing coordinates on self-hosted Pelias or Nominatim; parse with libpostal. Record geocoder, version, match level (kb/09). Never public Nominatim in bulk; never Google or other APIs that forbid storing results.
5. Dedupe: `gsk-mcp.match_candidates` as baseline, Splink for production (kb/10 steps 1-3). Do not auto-merge; hand clusters to `conflation-and-entity-resolution`.
6. Provenance: write `attr_provenance` rows (license SPDX, share_alike, source_version, run_id) and typed IDs (`gers_id`, OSM type+id+version).
7. Version and schedule: a Dagster partitioned asset or Airflow asset schedule at the source's cadence; dbt snapshot for history; Git tag per release.
8. Test: release-gate query (kb/14) via `postgres.execute_sql` returns 0 rows; `dbt test`, `dbt freshness`; flag count swings vs the previous run.

## Tools
- MCP: `gsk-mcp.register_check|match_candidates`, `duckdb.execute_query`, `postgres.execute_sql|list_tables`, `github.*`.
- CLI: `curl`, `ogr2ogr`, `projinfo`, `aws s3`/`gcloud storage`, `dg`, `dbt`, `docker`.

## Read first
- `kb/14-pipelines-tiles-routing-provenance.md`, `kb/02-formats-and-gdal.md`, `kb/09-…` (Decision rules), `kb/10-…` (Procedures)

## Definition of done
- One run end to end from raw snapshot to versioned table, tests green, provenance on every attribute.

## Pitfalls
- Ask before deploying to shared schedulers, writing production buckets or contacting the data owner.
- Personal data (sole traders, practitioner names, OSM user names): only with the register's lawful basis; else drop.
- Overwriting raw loses that day's evidence and license.
