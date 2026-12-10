---
name: base-layer-extract
description: Use when someone asks to pull the Overture or OpenStreetMap base layers (places, buildings, roads, boundaries) for a city, region or bounding box.
---

# Pull Overture and OSM base layers for an area

## Inputs
- Area: bbox (`west,south,east,north`) or boundary; layers (Overture theme/type, OSM tags); output format (default GeoParquet, EPSG:4326).

## Procedure
1. Resolve the area once with `openstreetmap.openstreetmap_search_places` (single lookup; never bulk-geocode on public Nominatim). For a boundary use `osmium getid -r <pbf> r<ID>`.
2. Pin a release: `overturemaps releases latest`. Record it; releases vanish after ~60 days, so mirror any release a pipeline depends on (kb/06, Decision rules).
3. Overture: `overturemaps download --bbox=<w,s,e,n> -t <type> -f geoparquet -r <REL> -o <type>.parquet`, or `duckdb.execute_query` with the kb/06 `read_parquet` SQL. Use `taxonomy.primary`, not `categories`. Segments and large polygons: bbox-overlap filter, then `ST_Intersects`.
4. OSM: Geofabrik index → PBF → `osmium extract -b|-p` → `osmium tags-filter` → `osmium export -f geojsonseq` (kb/05), or `osm2pgsql -O flex` into PostGIS. Overpass (`openstreetmap.openstreetmap_query_bbox`/`_query_raw`) is for small one-off checks only.
5. Check: `ogrinfo -so -al`, `osmium fileinfo -e` (data timestamp); compare counts with `duckdb.execute_query`.
6. Register: `gsk-mcp.register_list`; if absent, `register_add` per dataset (OSM `ODbL-1.0`; Overture license per theme; places per `sources[].license`), then `register_check` and `register_attribution`. Sign-off is a person's: sourcing lead for green.
7. Write a manifest per file: release or PBF timestamp, bbox, sha256, license, attribution.

## Tools
- MCP: `duckdb.execute_query`, `openstreetmap.openstreetmap_search_places|query_bbox|query_raw`, `gsk-mcp.register_*`.
- CLI: `overturemaps`, `osmium`, `osm2pgsql`, `ogr2ogr`, `ogrinfo`, `aws s3 ls --no-sign-request`.

## Read first
- `kb/06-overture-maps.md` (Procedures; Decision rules), `kb/05-openstreetmap.md` (Procedures; Decision rules), `kb/02-formats-and-gdal.md`

## Definition of done
- Clipped files with manifests, registered sources, ATTRIBUTION.md updated, counts reported.

## Pitfalls
- ODbL themes merged with our place data: keep them separate until leadership and counsel set the ODbL strategy (kb/15).
- `download` without `--bbox` pulls the world. Public Overpass/Nominatim are not for bulk or commercial pulls.
- Never edit or import into OSM without asking; never trace Google/Apple imagery or copy any commercial map to fill gaps.
