---
name: change-detection-and-confidence
description: Use when someone asks which places opened, closed, moved or rebranded since the last release, wants a freshness sweep for a region or category, or wants a confidence score per place.
---

# Detect place changes and score confidence

## Inputs
- Region (bbox or ISO 3166-2), categories, current and previous release IDs.
- Change sources approved in `gsk-mcp.register_list`. Unregistered ones go to `source-intake-review` first.

## Procedure
1. Overture diff: `overturemaps changelog query --bbox=W,S,E,N --theme=places --type=place`, or the DuckDB query in `kb/06` (Procedures). Flag `removed` GERS IDs on our crosswalk and `data_changed` rows whose `columns_changed` has `operating_status`.
2. Regulator signals from registered portals (`kb/08`, "Find the regulator first"): new permits, lapsed liquor/health/business licenses. Join to our places with `ST_DWithin` 50 m via `postgres.execute_sql`.
3. Registered brand sites only: diff the locator sitemap `loc` monthly; run `gsk-mcp.wayback_snapshots` on dropped URLs for the last-200 window; use `jsonld_extract` only if crawling is approved.
4. Imagery: STAC Sentinel-2/NAIP and Mapillary `map_features` `last_seen_at` (`kb/13`). Never Google/Apple imagery.
5. Score: load `place_signal(place_id, signal, w, tau_days, observed_at, source_id)` with the `kb/12` weights (Signal model); in DuckDB compute `logit(p) = prior + SUM(w * exp(-age_days / tau_days))`. Tag: opened, closed_temp, closed_perm, relocated, rebranded, replaced.
6. Gate: change status only on two independent signals, or one with |w| >= 3. Else lower confidence and queue `place-status-investigation`; a person makes phone or field checks (`kb/11`).
7. IDs: relocated and rebranded keep theirs; replaced retires and mints (`kb/10`, `entity_event`).
8. Report counts by event, region and category, closure-detection lag and the queue. Refit weights quarterly on audits (`gsk-mcp.quality_score`).

## Tools
- MCP: `gsk-mcp.register_list`, `wayback_snapshots`, `jsonld_extract`, `quality_score`; `duckdb`; `postgres.execute_sql`.
- CLI: `overturemaps changelog`, `curl`, `pystac-client`.

## Read first
- `kb/12-change-detection-and-osint.md` (Signal model, Decision rules); `kb/06-overture-maps.md` (Changelog); `kb/13-imagery-and-street-level.md` (Decision rules)

## Definition of done
- Each changed place has an event, a dated window, `p` and evidence rows; gate failures are queued.

## Pitfalls
- Redesigns look like mass closures; echoing directories count once; review counts only via official APIs, never into the base map. Never scrape Google, Apple, Yelp or TripAdvisor. Ask before publishing.
