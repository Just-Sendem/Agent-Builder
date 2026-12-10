---
name: place-status-investigation
description: Use when someone asks "is this place still open?", "where did this business move?" or "what is it called now?", or hands over places with messy histories to sleuth.
---

# Establish a place's current status

## Inputs
- The place: our ID, or name and address, plus GERS/OSM ID, phone, website if known. Budget about 6 minutes per place in a 10-place session.
- An evidence log CSV with the `kb/12` "Evidence log" columns.

## Procedure
1. Our side: record and `attr_provenance` (`postgres.execute_sql`); Overture `operating_status`/`confidence` (`duckdb`, `kb/06`); OSM `disused:*`, `was:*`, `end_date`, `check_date` via an Overpass query in the `openstreetmap` MCP.
2. First-party: `curl -sI` for headers, then `gsk-mcp.jsonld_extract <url>`, which checks robots.txt (if refused, stop). Read pages with `fetch`.
3. Date it: `gsk-mcp.wayback_snapshots` (collapse `timestamp:8`), then `wayback_closest` for the claimed date; Common Crawl index as a second archive (`kb/12`).
4. Regulator: license, permit, inspection, corporate status (`kb/08`); NPPES, FDIC, AFDC (`kb/07`). OpenCorporates under its terms only; no ingesting without a paid license.
5. Dated search `"<name>" "<city>" after:YYYY-MM-DD`: local news, press releases, the business's own social posts, GTFS/GBFS.
6. Licensed imagery only: Mapillary within 50 m by newest `captured_at`, NAIP/Sentinel-2 (`kb/13`).
7. Conclude: status, event type, window [last seen open, first seen changed], confidence, agreeing independent sources. A closure needs two independent sources or one first-party; a dead site alone is "unverified".
8. Unresolved: keep status, lower confidence, hand to a person for a phone call (human dial, truthful ID, no recording without consent) or field visit (`kb/11`).
9. Ask first before Wayback Save Page Now, contacting the business, or an OSM edit or note.

## Tools
- MCP: `gsk-mcp.jsonld_extract`, `wayback_snapshots`, `wayback_closest`; `openstreetmap`; `duckdb`; `postgres.execute_sql`; `fetch`; `wikidata`.
- CLI: `curl` (headers, Common Crawl, NPPES, Mapillary), web search.

## Read first
- `kb/12-change-detection-and-osint.md` (Sleuthing a place, Decision rules); `kb/11-data-quality-and-audits.md` (protocols); `kb/15-licensing-and-data-law.md` (Decision rules)

## Definition of done
- Each place has status, window, confidence and log rows (URL, observed_at, method, license) a lawyer could reproduce.

## Pitfalls
- Never use Google/Apple/Yelp/TripAdvisor or the Places API as evidence, log in, bypass CAPTCHAs or rate limits, copy archived text or images, or trace Street View. Seasonal closures get marked permanent. Omit sole traders' home details.
