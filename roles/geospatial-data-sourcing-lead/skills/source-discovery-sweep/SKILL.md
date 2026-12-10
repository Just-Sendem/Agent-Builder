---
name: source-discovery-sweep
description: Use when someone asks what data exists for a category in a place, wants new sources for a region, or asks to sweep open-data portals and add what turns up to the source catalog.
---

# Find candidate sources and catalog them

## Inputs
- Region (ISO 3166-2 or city), place types, and the gap (completeness vs Census CBP, freshness). Ask if missing.
- The catalog (ask where; columns per `kb/08` "Catalog row") and `sources/register.json`.

## Procedure
1. List regulators and registries per place type (`kb/08` "Find the regulator first"; `kb/07` Key concepts).
2. Sweep national, state, county/city, regulators, corporate/chain, vendors (`kb/08` Decision rules):
   `gsk-mcp.portal_ckan` (`catalog.data.gov`, `https://data.europa.eu`), `gsk-mcp.portal_socrata` with `domain`, `gsk-mcp.portal_arcgis` on `.../rest/services`; Hub, EDGAR, OpenCorporates curls in `kb/08`; web search `inurl:"/arcgis/rest/services" FeatureServer <topic>`; `wikidata.execute_sparql` (P31, P131, P856).
3. Per hit: freshness from the data (`dataLastEditDate`, `rowsUpdatedAt`), not the portal date; count (`returnCountOnly`); license (`copyrightText`, `licenseInfo`); terms page via `fetch.fetch`.
4. `gsk-mcp.license_classify`. Red (NC, research-only, Google/Apple/Yelp content): catalog as rejected with the reason. No license: US federal is public domain, the rest yellow.
5. Write the catalog row (status `candidate`); for promising ones `gsk-mcp.register_add` and hand off to `source-intake-review`.
6. Test value on a sample (`ogr2ogr`, `resultRecordCount=200`), then `gsk-mcp.match_candidates` against our map. Stop a branch under 1% new entities.

## Tools
- MCP: `gsk-mcp.portal_ckan|portal_socrata|portal_arcgis|license_classify|register_add|match_candidates`, `fetch.fetch`, `wikidata.execute_sparql`. CLI: `curl`, `ogr2ogr`, `gsk --json portal …`.

## Read first
- `kb/08-source-discovery-and-catalog.md` (Key concepts, Procedures, Decision rules); `kb/07-open-layers-registries-and-vendors.md`; `kb/15-licensing-and-data-law.md` (tiers)

## Definition of done
- Catalog rows with coverage, count, freshness, cadence, license, cost, tier, status; register entries for promising ones; a report of top sources and remaining gaps.

## Pitfalls
- Bulk downloads before intake; raising `max_requests` to crawl a portal.
- Scraping Google, Apple, Bing, Yelp or TripAdvisor to find places: never.
- Re-hosted data: the originator sets the license. Registered-agent addresses are not storefronts.
- Asking agencies, vendors or chambers for a feed: draft it; a person sends it.
