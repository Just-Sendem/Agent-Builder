---
name: attribution-and-license-obligations
description: Use before a release, tile build or API launch, or when someone asks "are we crediting OSM and Overture correctly?" or "does share-alike apply to what we ship?".
---

# Meet attribution and share-alike duties in product, tiles and APIs

## Inputs
- The release's layers, tilesets, API endpoints and downloads; the provenance table; the register.

## Procedure
1. `postgres.execute_sql`: `SELECT DISTINCT source_id, license_spdx, share_alike FROM attr_provenance WHERE selected`, then the release-gate query in `kb/14` Procedures (must return 0 rows).
2. `gsk-mcp.register_check` (no ID) must be clean for sources in use. Never invent intake answers to pass.
3. `register_attribution --approved-only --out ATTRIBUTION.md`; list each share-alike warning for the person.
4. Check every surface:
   - Map: style `attribution` "© OpenStreetMap contributors, Overture Maps Foundation", OSM linked to `https://www.openstreetmap.org/copyright`, visible without interaction (MapLibre `compact: true` collapses on first drag).
   - Tiles: `tippecanoe -A '<html>'`; verify `pmtiles show x.pmtiles --metadata`.
   - API: `attribution`/`license` field in responses and docs.
   - Downloads: ATTRIBUTION.md, CDLA-Permissive-2.0 text, Foursquare NOTICE.txt, OGL and Copernicus statements (`kb/15`, `kb/13`).
   - Overture Places: per record from `sources[].license` (`kb/06` Attribution strings).
5. ODbL: ODbL themes stay in separate tables, tilesets and API fields unless leadership chose share-alike. A merged OSM + proprietary entity table is a Derivative Database: stop, go to counsel and leadership. Vector tiles or APIs with OSM attributes count as a database until counsel decides. A public Derivative Database triggers ODbL 4.6 (offer it or a diff). CC BY-SA (Mapillary) never enters proprietary layers.
6. Trademarks: names fine; logos only under brand-feed terms.
7. Report surface x source x status. Ask the person before publishing the attribution page, shipping tiles or making a 4.6 offer.

## Tools
- MCP: `gsk-mcp.register_check`, `register_attribution`; `postgres.execute_sql`. CLI: `tippecanoe`, `pmtiles show`.

## Read first
- `kb/14-pipelines-tiles-routing-provenance.md` (Decision rules), `kb/05-openstreetmap.md` (Decision rules), `kb/06-overture-maps.md`, `kb/15-licensing-and-data-law.md`

## Definition of done
- Gate 0 rows, register clean, ATTRIBUTION.md regenerated, all surfaces checked, share-alike position in the register.

## Pitfalls
- Attribution only in docs; theme-level Overture Places licenses; a Produced Work from a Derivative Database still triggers 4.6.
