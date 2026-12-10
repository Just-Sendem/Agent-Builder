# Overture Maps

_Last verified: 2026-12-10. Covers JD items: Overture model (open base + conflation + stable IDs), GeoParquet releases on S3 and Azure, overturemaps Python CLI, GERS IDs and change logs, schema docs and bridge files, how Overture is built (themes, monthly releases, GERS, license per theme), Overture categories (pointer kb/09), per-attribute provenance, attribution duties, appendix green-tier "Overture Maps releases" row._

## What it is and when the role uses it
Overture Maps Foundation (a Linux Foundation project) publishes a conflated open world map as monthly GeoParquet with stable GERS IDs. Our base layer: pull a region, conflate our feeds onto it, keep GERS IDs as join keys, diff releases via the changelog. Skill `base-layer-extract`. OSM kb/05, matching kb/10, law kb/15.

## Key concepts
- **Themes / types** (listed under `s3://overturemaps-us-west-2/release/2026-11-18.0/`; licenses from the attribution page):
  | Theme | Types | Theme license |
  |---|---|---|
  | addresses | address | varies per source/country (CC BY 4.0, CC0, government open licences) |
  | base | bathymetry, infrastructure, land, land_cover, land_use, water | ODbL (plus ESA WorldCover CC BY 4.0, ETOPO1 PDDL, GLOBathy CC0) |
  | buildings | building, building_part | ODbL (OSM; Microsoft ML footprints as redistributed here, CDLA-P-2.0 direct from Microsoft, kb/07); Esri Community Maps, Google Open Buildings, IGN Spain CC BY 4.0; Vancouver OGL |
  | divisions | division, division_area, division_boundary | ODbL; geoBoundaries, Esri, LINZ CC BY 4.0 |
  | places | place | no OSM. Per source: CDLA-Permissive-2.0 (Meta, Microsoft, BrightQuery, Uberall, PinMeTo, 5 more, "Overture", "Overture-signals"), Apache-2.0 (Foursquare), CC0-1.0 (AllThePlaces) |
  | transportation | connector, segment | ODbL (OSM; TomTom contributes) |
- **Release ID**: `YYYY-MM-DD.N`; patches bump `.N` (`2026-09-23.1`). Schema is semver, now **v2.0.0**.
- **Cadence**: monthly since Oct 2023. Breaking schema changes only in Mar/Jun/Sep/Dec releases. Next: `2026-12-16.0` (a reserved breaking-change slot), then `2027-01-20.0`, `2027-02-24.0`.
- **Retention**: releases are deleted after at most 60 days / two releases (GDPR erasure). Live on 2026-12-10: `2026-10-21.0`, `2026-11-18.0`. `changelog/` (from 2024-06) and `bridgefiles/` (from 2025-03) were still listed; no documented guarantee.
- **GERS ID**: 128-bit random UUID, meaningless inside. Only registry IDs carry the stability promise (same ID, same real-world entity, every release): building, division, division_area, division_boundary, place, segment, connector. Not `base`, `building_part`, or addresses (pending addresses GA).
- **ID lifecycle**: on a split at most one piece keeps the ID; merges get new IDs; retired IDs show `removed` with no successor. IDs change when matching fails (building moved ~10 m, place moved > a few hundred m, place/division renamed). All IDs became UUIDs in `2025-06-25.0`; older H3-hex IDs resolve only via Overture's one-off migration mapping.
- **Registry** `s3://overturemaps-us-west-2/registry/*.parquet` (not versioned, overwritten each release): `id, version, first_seen, last_seen, last_changed, path, bbox`. `path` null = in GERS, not in current release. ~127 GiB; for one ID use `overturemaps gers <id>` (~18 s).
- **Changelog** `s3://overturemaps-us-west-2/changelog/<REL>/theme=*/type=*/change_type=*/`: `id, bbox, columns_changed` (only on `data_changed`) + partition `change_type` in `added | removed | data_changed | unchanged`. `sources` and `confidence` are never compared: changes to them show as `unchanged`.
- **Bridge files** `s3://overturemaps-us-west-2/bridgefiles/<REL>/provider=<p>/theme=*/type=*/`: map source `record_id` to GERS `id` (also `dataset, provider, resource, version, update_time, between`). Only buildings/building, divisions/division + division_area, places/place, transportation/segment. 19 providers in 2026-11-18.0 (osm, meta, microsoft, foursquare, esri, alltheplaces, brightquery, linz...; no osm places). `provider=` partition since 2026-08 (was `dataset=`). OSM `record_id` has a version suffix; strip it to join.
- **Place fields** (schema v2.0.0): `id, geometry (Point), confidence (0-1 existence score), operating_status (open | temporarily_closed | permanently_closed | null), basic_category (~280 labels), taxonomy {primary, hierarchy[], alternates[]}, names, brand {names, wikidata}, addresses[], websites[], phones[], emails[], socials[], sources[]`. `categories` was **removed** in 2026-09-23.0.
- **`sources[]`**: per-property provenance (`property, dataset, license, record_id, update_time, confidence, provider, resource, version, between`); copy into our provenance (kb/14).

## Procedures and commands
Current release (returned `2026-11-18.0` on 2026-12-10):
```bash
curl -s https://stac.overturemaps.org/catalog.json | jq -r '.latest'
overturemaps releases list          # also: releases latest | releases exists <rel> | releases check -o <file>
```
overturemaps CLI 2.1.1 (`pip install overturemaps`, `brew install overturemaps`, or `uvx overturemaps ...`):
```bash
# bbox = west,south,east,north; -f geojson|geojsonseq|geoparquet; -t <type>; -r pins a release
overturemaps download --bbox=-71.068,42.353,-71.058,42.363 -t place -f geoparquet -r 2026-11-18.0 -o boston_places.parquet
overturemaps gers 4428f137-2cec-472e-9490-dde4825a0462 -f geojsonseq
overturemaps changelog summary --theme=places -r 2026-11-18.0
overturemaps changelog query --bbox=-71.068,42.353,-71.058,42.363 --theme=places --type=place
```
`download -o f` writes `f.state`; `releases check -o f` says if `f` is behind latest. GeoParquet needs `-o`. `--no-stac` skips the STAC file pruning.

DuckDB (tested on v2.0.1, 2026-12-10). Use a secret; `SET s3_region` (still in Overture's examples) warns deprecated in 2.x:
```sql
INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;
CREATE OR REPLACE SECRET overture (TYPE s3, PROVIDER config, REGION 'us-west-2');
COPY (
  SELECT id, names.primary AS name, basic_category, taxonomy.primary AS category,
         confidence, operating_status, websites[1] AS website, phones[1] AS phone,
         addresses[1].freeform AS address, brand.names.primary AS brand,
         [s.dataset FOR s IN sources] AS datasets, geometry
  FROM read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/*.parquet', hive_partitioning=1)
  WHERE bbox.xmin BETWEEN -71.068 AND -71.058 AND bbox.ymin BETWEEN 42.353 AND 42.363
    AND confidence >= 0.6
) TO 'boston_places.parquet' (FORMAT parquet);   -- ~3,100 rows in ~15 s
-- GPKG/GeoJSONSeq: DuckDB 2.0 errors unless you first SET geometry_always_xy = true;
-- then TO 'x.gpkg' WITH (FORMAT GDAL, DRIVER 'GPKG')  /  DRIVER 'GeoJSONSeq'
```
Azure mirror (anonymous, tested):
```sql
INSTALL azure; LOAD azure;
CREATE SECRET ov_az (TYPE azure, PROVIDER config, ACCOUNT_NAME 'overturemapswestus2');
SELECT count(*) FROM read_parquet('az://release/2026-11-18.0/theme=divisions/type=division/*.parquet');
-- HTTPS form: https://overturemapswestus2.blob.core.windows.net/release/<REL>/
```
Always-latest views, one per type (needs DuckDB >= 1.2.0 and `LOAD spatial`; not for pinned pipelines):
```sql
LOAD spatial; LOAD httpfs;
ATTACH 'https://stac.overturemaps.org/latest.ddb' AS overture (READ_ONLY);
SELECT count(*) FROM overture.place;
```
Monthly diff for an area (Boston, 2026-11-18.0: 3,559 data_changed, 151 unchanged, 104 added, 58 removed):
```sql
SELECT change_type, count(*) FROM read_parquet(
  's3://overturemaps-us-west-2/changelog/2026-11-18.0/theme=places/type=place/change_type=*/*.parquet', hive_partitioning=1)
WHERE bbox.xmin BETWEEN -71.068 AND -71.058 AND bbox.ymin BETWEEN 42.353 AND 42.363 GROUP BY 1;
```
Skip matching when we already hold a source's IDs (Foursquare fsq_place_id to GERS):
```sql
SELECT b.record_id AS fsq_place_id, b.id AS gers_id
FROM read_parquet('s3://overturemaps-us-west-2/bridgefiles/2026-11-18.0/provider=foursquare/theme=places/type=place/*.parquet') b
JOIN 'boston_places.parquet' p ON p.id = b.id;
```
Is a stored GERS ID still live, and where is it?
```sql
SELECT id, version, first_seen, last_seen, last_changed, path
FROM read_parquet('s3://overturemaps-us-west-2/registry/*.parquet') WHERE id = '<gers-uuid>';
-- then read_parquet('s3://overturemaps-us-west-2/release/<REL>/' || path) WHERE id = ...
```
Register the pull: `gsk register add` (dataset `overture-<theme>-<REL>`, license per table), then `gsk register attribution` to regenerate ATTRIBUTION.md.

Attribution strings (docs.overturemaps.org/attribution) for ATTRIBUTION.md, map footers, API docs:
- ODbL themes: "© OpenStreetMap contributors. Available under the Open Database License." Short map form: "© OpenStreetMap contributors, Overture Maps Foundation".
- Places: "Data from <Source>. Available under CDLA Permissive 2.0." per source (e.g. Meta). Foursquare: "Data from Foursquare. Copyright 2024 Foursquare Labs, Inc. All rights reserved." + Apache 2.0 + its NOTICE.txt.
- CC BY sources (ESA WorldCover, Esri, Google Open Buildings, geoBoundaries, LINZ, IGN): copy each string from that page.
- Optional citation: "Overture Maps Foundation, overturemaps.org" plus access date.

## Decision rules
- Pin `-r <release>` / release paths in every pipeline; record the release per row. STAC `latest` / `latest.ddb` are for exploration only.
- Mirror each release we depend on into our bucket within 60 days; it vanishes upstream and provenance must stay reproducible.
- If we hold a bridge-file provider's IDs (OSM, Foursquare, Meta...), join via bridge files before any matcher.
- GERS IDs are foreign keys, never our primary key. Mint our own stable IDs (kb/10); keep a crosswalk (our ID, `gers_id`, release), as Overture recommends, and re-validate it against registry + changelog monthly. Never publish our IDs as GERS IDs. Fix ODbL-theme gaps in OSM (kb/05); raise GERS issues at github.com/OvertureMaps/map-data-wg. A public place-contribution route is not documented (verify).
- Treat `confidence` as a relative filter, not a probability (Overture's places guide: existence only, not calibrated across providers). Our default: >= 0.6 for candidates, >= 0.9 for display; tune with audits (kb/11).
- Keep ODbL themes (base, buildings, divisions, transportation) in layers separate from places unless leadership chose share-alike (ODbL strategy, kb/05, kb/15).
- Map categories via `taxonomy.primary` / `basic_category`; mapping to NAICS/OSM is in kb/09.

## Pitfalls
- Old code using `categories.primary` breaks on any release from 2026-09-23.0 on. Switch to `taxonomy`.
- DuckDB 2.x rejects `x -> expr` lambdas; use `[s.dataset FOR s IN sources]` or `lambda s: s.dataset`.
- The bbox filter above keeps features whose bbox *starts* in the area; for segments/large polygons test overlap (`bbox.xmin < east AND bbox.xmax > west ...`), then `ST_Intersects`.
- `data_changed` is ~92% of places in the Boston sample; check `columns_changed` before re-reviewing.
- A `removed` ID has no successor: re-match geometry/name to find the new ID; do not drop our entity.
- PMTiles at `https://overturemaps-extras-us-west-2.s3.us-west-2.amazonaws.com/tiles/<REL>/<theme>.pmtiles`: Overture says "Don't use these tiles in production".
- JD appendix says "Places is CDLA-Permissive 2.0"; Foursquare rows are Apache-2.0 (keep NOTICE), AllThePlaces CC0. Read `sources[].license` per row.
- `download` without `--bbox` pulls the whole type (all of Overture is ~400 GB GeoParquet, per the CLI). Always clip.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Overture release | 2026-11-18.0 (next 2026-12-16.0) | 2026-12-10 |
| Overture schema | v2.0.0 | 2026-12-10 |
| overturemaps (PyPI) | 2.1.1 (Python >= 3.11) | 2026-12-10 |
| DuckDB | v2.0.1 (Overture docs: >= 1.1.0; latest.ddb >= 1.2.0) | 2026-12-10 |
| Places count | ~90.3 M (Nov 2026 release notes) | 2026-12-10 |

## Sources
- Cloud sources, PMTiles, latest.ddb: https://docs.overturemaps.org/getting-data/cloud-sources/
- DuckDB guide: https://docs.overturemaps.org/getting-data/duckdb/
- Release calendar: https://docs.overturemaps.org/release-calendar/
- Release notes: https://docs.overturemaps.org/blog/tags/releases/
- Places guide: https://docs.overturemaps.org/guides/places/
- Attribution and licensing: https://docs.overturemaps.org/attribution/
- GERS: https://docs.overturemaps.org/gers/ (+ /stability/, /registry/, /changelog/, /bridge-files/)
- Place schema: https://docs.overturemaps.org/schema/reference/places/place/ (+ /types/operating_status/)
- overturemaps-py: https://github.com/OvertureMaps/overturemaps-py (docs/cli.md)
- STAC (bridge files and changelog not yet in it): https://stac.overturemaps.org/catalog.json
- Local checks 2026-12-10: `aws s3 ls --no-sign-request` of all prefixes, overturemaps 2.1.1 `--help`/source, all SQL above run on DuckDB v2.0.1.
