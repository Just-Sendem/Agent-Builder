# Pipelines, versioning, provenance, tiles and routing

_Last verified: 2026-12-10. Covers JD items: ingestion pipelines (pull, normalize, geocode, dedupe, version per cadence); provenance for every attribute (source, version, time, license, attribution duty); documenting findings with source, date, method, license; attribution and share-alike in product, tiles and APIs; Git, Airflow/Dagster, Docker, S3/GCS; dbt, Great Expectations, Delta Lake/Iceberg; Tippecanoe, PMTiles, MapLibre GL, Kepler.gl, Martin/tileserver-gl, Felt, deck.gl; Mapbox Vector Tile spec; Valhalla/OSRM, GraphHopper, OpenTripPlanner; provenance standards; appendix ODbL produced work vs derivative database._

## What it is and when the role uses it
Each source gets a repeatable pipeline: pull, snapshot raw, normalize, geocode, match, version, publish. Every published attribute carries provenance back to a dated, licensed record. Output ships as tiles and APIs with attribution; routing checks reachability. Skills `source-ingestion-pipeline`, `attribution-and-license-obligations`; see kb/02, kb/10, kb/11, kb/15.

## Key concepts
- **Stage layout**: `raw/<source_id>/<YYYY-MM-DD>/` (untouched download, dated terms copy, headers, sha256) → `norm/` (GeoParquet, EPSG:4326, our schema) → `matched/` → `release/<YYYY-MM-DD.N>/`. Raw is write-once (bucket versioning or Object Lock).
- **Cadence per source**: registry daily/weekly, Overture monthly (kb/06), OSM minutely diffs or weekly extracts (kb/05): a partitioned asset (Dagster) or Asset-scheduled DAG (Airflow 3).
- **Table versioning**: Delta Lake/Iceberg give time travel on object storage; dbt snapshots give SCD2 history (`dbt_valid_from`/`dbt_valid_to`). Iceberg spec v3 adds `geometry(C)`/`geography(C, A)` types (default CRS `OGC:CRS84`); engine support varies (verify).
- **Attribute provenance**: one row per (entity, attribute, source, source version). Mirror Overture's `sources[]` item: `property` (JSON Pointer, the only required field), `dataset`, `license` (SPDX when available), `record_id`, `update_time`, `confidence`, `provider`, `resource`, `version`, `between`. Maps onto W3C PROV-O and ISO 19115 lineage (kb/01).
- **Produced Work vs database (ODbL)**: per OSMF, PNG/JPG/PDF/SVG and raster images are usually Produced Works; output "intended for the extraction of the original data" is a database. OSMF does not classify vector tiles: treat full-attribute ones as a database until counsel decides. A public Produced Work from a Derivative Database triggers ODbL 4.6 (offer that database or a diff).
- **MVT**: Mapbox Vector Tile spec 2.1 (protobuf). **PMTiles v3**: single-file archive read by HTTP range requests; no tile server.
- **Routing**: OSRM (CH or MLD, Lua profiles, fastest), Valhalla (per-request costing, isochrones, map matching, `/locate`), GraphHopper (custom models), OpenTripPlanner (GTFS + OSM transit); both need Java 25+. OSMF routing safe harbour: credit OSM in the engine and any app using it; instructions need no attached attribution unless they form a Derivative Database.
- **Git**: code, dbt, register and styles in Git; data in the object store. Tag each release; store the SHA in provenance.

## Procedures and commands
Pull and snapshot (in Docker; GDAL image `ghcr.io/osgeo/gdal:ubuntu-small-latest`):
```bash
SRC=us-ca-sf-business-reg; D=$(date -u +%F); P=raw/$SRC/$D
mkdir -p $P && curl -sSfL -D $P/headers.txt -o $P/data.csv "$URL"
curl -sSfL -o $P/terms.html "$TERMS_URL"   # intake Q1
shasum -a 256 $P/* > $P/SHA256SUMS
gsk register check $SRC   # exits 1 on missing intake/license/sign-off
aws s3 sync raw/$SRC/$D s3://our-geo-raw/raw/$SRC/$D/   # GCS: gcloud storage cp -r
```
Dagster asset per source (local UI: `dg dev`):
```python
import dagster as dg
weekly = dg.WeeklyPartitionsDefinition(start_date="2026-01-05")
@dg.asset(partitions_def=weekly, group_name="sf_business_reg")
def sf_reg_norm(context: dg.AssetExecutionContext) -> None:
    d = context.partition_key   # read raw/<d>, write norm/<d>.parquet + provenance cols
```
Airflow 3: `from airflow.sdk import dag, task, Asset`; producer `outlets=[Asset("s3://our-geo/norm/sf_reg")]`, consumer DAG `schedule=[Asset(...)]`.

Attribute provenance table (PostGIS; same columns in DuckDB/Iceberg):
```sql
CREATE TABLE attr_provenance (
  entity_id text NOT NULL,  -- ours; keep gers_id too
  property text NOT NULL,  -- JSON Pointer '/names/primary'
  value jsonb, source_id text NOT NULL,  -- register key
  source_record_id text, source_version text NOT NULL,
  observed_at timestamptz, ingested_at timestamptz DEFAULT now(),
  license_spdx text NOT NULL, attribution text, share_alike boolean NOT NULL,
  method text,  -- download|api|partner_feed|field|derived
  confidence real, run_id text NOT NULL, selected boolean DEFAULT false,
  PRIMARY KEY (entity_id, property, source_id, source_version));
-- release gate: must return 0 rows
SELECT p.source_id FROM attr_provenance p WHERE p.selected
  AND p.source_id NOT IN (SELECT source_id FROM source_register WHERE status='approved');
```
dbt history and freshness (dbt-core 1.12): snapshot YAML `strategy: timestamp`, `unique_key: entity_id`, `updated_at: observed_at`, `hard_deletes: new_record`; run `dbt snapshot`. Freshness under `config:` (`freshness: {warn_after: {count: 8, period: day}}`, `loaded_at_field: ingested_at`), run `dbt freshness`. Data tests and Great Expectations: kb/11.

Delta time travel (`deltalake`): `write_deltalake(uri, df, mode="append", partition_by=["country"])`; `DeltaTable(uri, version=12)`, `dt.load_as_version(datetime)`, `dt.history()`.

Tiles: DuckDB → GeoJSONSeq → Tippecanoe → PMTiles (DuckDB 2.0.1 tested):
```bash
duckdb -c "LOAD spatial; SET geometry_always_xy = true; COPY (SELECT entity_id, name, category, geom FROM read_parquet('release/places.parquet'))
  TO 'places.geojsonseq' WITH (FORMAT GDAL, DRIVER 'GeoJSONSeq');"
tippecanoe -o places.pmtiles -l places -zg --drop-densest-as-needed --extend-zooms-if-still-dropping \
  -P -y entity_id -y name -y category --force \
  -A '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a> | Overture Maps Foundation | <ours>' places.geojsonseq
pmtiles show places.pmtiles --metadata   # check attribution, layers
pmtiles verify places.pmtiles
pmtiles upload places.pmtiles places.pmtiles --bucket=s3://our-tiles   # bucket needs CORS + Range
pmtiles extract https://host/planet.pmtiles city.pmtiles --bbox=-122.52,37.70,-122.35,37.83 --maxzoom=14
```
MapLibre GL JS 6.x (ESM only: `import * as maplibregl from 'maplibre-gl'`), pmtiles npm 4.x:
```js
import { Protocol } from "pmtiles";
maplibregl.addProtocol("pmtiles", new Protocol().tile);
// style source: {"type":"vector","url":"pmtiles://https://tiles.example.com/places.pmtiles",
//                "attribution":"© OpenStreetMap contributors, Overture Maps Foundation"}
new maplibregl.Map({ container: "map", style, attributionControl: { compact: true } });
```
Servers: `martin postgres://ro@db/geo /data/tiles/` (`:3000`, `/catalog`, `/{source}/{z}/{x}/{y}`; image `ghcr.io/maplibre/martin`; bulk `martin cp --output-file t.mbtiles --max-zoom 10 --source s <conn>`). `docker run --rm -it -v $(pwd):/data -p 8080:8080 maptiler/tileserver-gl:latest --file x.mbtiles` (also PMTiles; renders raster).

Review maps: Kepler.gl (web or `keplergl` Jupyter), deck.gl (`MVTLayer`, `H3HexagonLayer`); Felt for shared maps (third-party host: license check first).

Routing (Docker):
```bash
docker run -t -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/region.osm.pbf
docker run -t -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-partition /data/region.osrm
docker run -t -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-customize /data/region.osrm
docker run -t -p 5000:5000 -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-routed --algorithm mld /data/region.osrm
curl "http://127.0.0.1:5000/nearest/v1/driving/-122.4194,37.7749?number=1"     # snap a place to the network
docker run -dt --name valhalla -p 8002:8002 -v $PWD/custom_files:/custom_files \
  -e tile_urls=https://download.geofabrik.de/north-america/us/california-latest.osm.pbf ghcr.io/valhalla/valhalla-scripted:latest
curl -G localhost:8002/route --data-urlencode 'json={"locations":[{"lat":37.77,"lon":-122.42},{"lat":37.80,"lon":-122.27}],"costing":"auto"}'
java -D"dw.graphhopper.datareader.file=region.osm.pbf" -jar graphhopper-web-11.1.jar server config-example.yml   # :8989
java -Xmx2G -jar otp-shaded-2.10.0.jar --build --save . && java -Xmx2G -jar otp-shaded-2.10.0.jar --load .     # OSM .pbf + *gtfs*.zip; :8080
```

## Decision rules
- Dagster for asset/partition lineage; Airflow if the platform runs it. Never both for one source.
- One pinned container image per pipeline; record image digest, Git SHA and `run_id` in provenance.
- No release if any selected attribute lacks an approved registered source (gate query). Build ATTRIBUTION.md from the same register: `gsk register attribution --approved-only --out ATTRIBUTION.md`.
- Keep ODbL-derived layers in separate tables, tilesets and API fields unless leadership chose share-alike for the combined database. Never mix CC BY-SA (Mapillary-derived) attributes into proprietary layers.
- Attribution goes in the map control (style source `attribution`), tile metadata (`-A`), API responses (`attribution`/`license` field) and a public page.
- Raster/image output from OSM: Produced Work (attribution; plus 4.6 if rendered from a Derivative Database). Vector tiles or downloads with OSM attributes: treat as database, escalate to counsel.
- Self-host routing on our extracts; never store commercial routing API output in the map (kb/15).
- Use routing to flag misplaced places (`/nearest` snap > 50 m, wrong side of a divided road), not status.

## Pitfalls
- Overwriting raw files loses the evidence and that day's license.
- Mirror every Overture release a published value depends on; upstream deletes them after ~60 days (kb/06).
- Tippecanoe drops points below basezoom by default (`-r` 2.5) and `-as` drops more; for QA tiles use `-r1 -pk -pf` without `-as` and check counts per zoom.
- DuckDB 2.0 GDAL `COPY` errors without `SET geometry_always_xy = true` (default from 2.1).
- Collapsed attribution: OSMF allows collapse on interaction or after 5 s; the licence must stay findable (e.g. "(i)" button). MapLibre `compact: true` collapses on the first drag.
- MapLibre 6 dropped UMD bundles and WebGL1: old `<script src=maplibre-gl.js>` pages break.
- `.osrm` files are version-specific: rebuild after each image upgrade (OSRM now releases monthly, `v26.x`).
- Kepler.gl npm `latest` tag is a 3.3.0 alpha: pin 3.2.6.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Airflow / Dagster | 3.4.0 / 1.13.33 | 2026-12-10 |
| dbt-core / Great Expectations | 1.12.8 / 1.25.0 | 2026-12-10 |
| delta-spark / deltalake | 4.4.1 / 1.7.0 | 2026-12-10 |
| Iceberg / PyIceberg | 1.12.0 / 0.12.0 | 2026-12-10 |
| Tippecanoe / go-pmtiles / pmtiles npm | 2.79.0 / 1.31.2 / 4.5.0 | 2026-12-10 |
| MapLibre GL JS | 6.22.0 | 2026-12-10 |
| Martin / tileserver-gl | 2.1.0 / 5.7.0 | 2026-12-10 |
| deck.gl / Kepler.gl | 9.4.2 / 3.2.6 | 2026-12-10 |
| OSRM / Valhalla | v26.11.0 / 3.9.3 | 2026-12-10 |
| GraphHopper / OpenTripPlanner | 11.1 / 2.10.0 | 2026-12-10 |

## Sources
- Tiles: github.com/felt/tippecanoe ; docs.protomaps.com/pmtiles/cli ; maplibre-gl-js CHANGELOG ; maplibre.org/martin/using/ and /martin-cp/ ; tileserver.readthedocs.io config ; github.com/mapbox/vector-tile-spec
- OSMF/ODbL: osmfoundation.org/wiki/Licence/Attribution_Guidelines ; .../Community_Guidelines/Produced_Work_-_Guideline ; opendatacommons.org/licenses/odbl/1-0/ (4.6)
- Overture: docs.overturemaps.org/schema/reference/common/source_item/ ; /attribution/ ; /release-calendar/ (60-day retention)
- Pipelines: airflow.apache.org asset-scheduling ; dagster.io/docs partitioning-assets and dg CLI ; docs.getdbt.com snapshots and freshness ; delta-rs python/deltalake/table.py ; iceberg.apache.org/spec/ (v3 types) ; GDAL docker/README.md ; DuckDB 2.0.1 run locally
- Routing: github.com/Project-OSRM/osrm-backend ; valhalla docker/README.md ; graphhopper README ; docs.opentripplanner.org Basic-Tutorial
- Versions: PyPI, npm dist-tags, GitHub releases (read 2026-12-10)
