# Spatial SQL and spatial indexing

_Last verified: 2026-12-10. Covers JD items: PostgreSQL with PostGIS (required), DuckDB with the spatial extension (required), BigQuery GIS / Snowflake geospatial / Apache Sedona / Databricks (familiarity), Uber H3 and Google S2 (required), geohash / quadkeys / R-trees (familiarity), geometric matching and spatial blocking for entity resolution, strong SQL for pipelines._

## What it is and when the role uses it
Spatial SQL is where sources are loaded, compared and blocked for matching. DuckDB: ad-hoc and batch work on files (GeoParquet, Overture, vendor drops). PostGIS: canonical store, osm2pgsql imports, anything served or edited. H3/S2 cells: join, blocking and scorecard keys. Match scoring is in `10-conflation-and-entity-resolution.md`.

## Key concepts
- **geometry vs geography (PostGIS)**: `geometry` is planar (SRID 4326 distances are degrees); `geography` is on the WGS 84 spheroid, meters. Store `geometry(Point,4326)`; measure in `geography` or UTM.
- **GiST index**: PostGIS's R-tree. Used by `ST_DWithin`, `ST_Intersects`, `&&`, `<->`.
- **KNN `<->`**: index-assisted only in `ORDER BY a <-> b LIMIT k` with one side constant per row (`LATERAL`). Geography: sphere meters.
- **ST_ClusterDBSCAN** (PostGIS and DuckDB): window function; `eps` is in CRS units, so project first.
- **DuckDB spatial**: core extension; `GEOMETRY` is a built-in, CRS-tagged type (`geometry('ogc:crs84')` from GeoParquet). `RTREE` index; a Spatial Join operator for planar predicates (`ST_Intersects`, `ST_DWithin`).
- **H3**: hexagonal hierarchical grid, res 0 to 15; 64-bit ID (int or 15-char hex).
- **S2**: quad-tree on a sphere-projected cube, levels 0 to 30, exact nesting; native in BigQuery. Tokens are hex.
- **Geohash**: base-32 Z-order string; prefix = containment; cells narrow toward the poles. **Quadkey**: Web Mercator tile address; length = zoom; prefix = parent.

### Cell size cheat sheet (averages; real cells vary with location)
| H3 res | edge | area | S2 level | ~side | area |
|---|---|---|---|---|---|
| 7 | 1,406 m | 5.16 km² | 13 | 1.1 km | 1.27 km² |
| 8 | 531 m | 0.737 km² | 14 | 563 m | 0.317 km² |
| 9 | 201 m | 0.105 km² | 15 | 281 m | 79,200 m² |
| 10 | 76 m | 15,050 m² | 16 | 141 m | 19,800 m² |
| 11 | 29 m | 2,150 m² | 18 | 35 m | 1,240 m² |
| 12 | 11 m | 307 m² | 20 | 9 m | 77 m² |

Geohash at the equator: 5 chars ≈ 4.9 × 4.9 km, 6 ≈ 1.2 × 0.61 km, 7 ≈ 153 × 153 m, 8 ≈ 38 × 19 m. Quadkey tile width at the equator = 40,075 km / 2^z (z16 ≈ 611 m, z18 ≈ 153 m).

## Procedures and commands
### DuckDB: pull an area from Overture on S3 and find duplicate candidates
```sql
INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;
INSTALL h3 FROM community; LOAD h3;
SET geometry_always_xy = true;                 -- needs LOAD spatial first
CREATE SECRET (TYPE s3, REGION 'us-west-2');   -- SET s3_region is deprecated
CREATE TABLE sf AS
SELECT id, names.primary AS name, basic_category, taxonomy.primary AS tax, confidence, geometry
FROM read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/*',
                  hive_partitioning = 1)
WHERE bbox.xmin BETWEEN -122.43 AND -122.40 AND bbox.ymin BETWEEN 37.76 AND 37.79;  -- bbox filter prunes row groups
-- Self-match: within 30 m and similar names
SELECT a.id, b.id, a.name, b.name, round(ST_Distance_Spheroid(a.geometry, b.geometry), 1) AS m
FROM sf a JOIN sf b ON a.id < b.id
 AND ST_DWithin_Spheroid(a.geometry, b.geometry, 30)
 AND jaro_winkler_similarity(lower(a.name), lower(b.name)) > 0.9;
```
Release path and columns change monthly (`06-overture-maps.md`); 2026-11-18.0 places has `basic_category`/`taxonomy`/`operating_status`, no `categories`.

### DuckDB: fast cross-source join (projected) and H3 blocking
```sql
-- Project once (local UTM) so ST_DWithin is in meters and uses the Spatial Join
CREATE TABLE a2 AS SELECT id, name, ST_Transform(geometry, 'EPSG:4326', 'EPSG:32610') g FROM src_a;
CREATE TABLE b2 AS SELECT id, name, ST_Transform(geometry, 'EPSG:4326', 'EPSG:32610') g FROM src_b;
SELECT a2.id, b2.id, ST_Distance(a2.g, b2.g) m FROM a2 JOIN b2 ON ST_DWithin(a2.g, b2.g, 150);
-- H3 blocking: key A on its cell, key B on its cell plus ring 1, then exact distance
WITH ah AS (SELECT id, geometry, h3_latlng_to_cell(ST_Y(geometry), ST_X(geometry), 9) c FROM src_a),
     bh AS (SELECT id, geometry, unnest(h3_grid_disk(h3_latlng_to_cell(ST_Y(geometry), ST_X(geometry), 9), 1)) c FROM src_b)
SELECT ah.id, bh.id FROM ah JOIN bh USING (c) WHERE ST_Distance_Spheroid(ah.geometry, bh.geometry) <= 150;
-- Nearest neighbour (no KNN operator)
SELECT a2.id, n.id, n.d FROM a2, LATERAL (SELECT b2.id, ST_Distance(a2.g, b2.g) d FROM b2 ORDER BY d LIMIT 1) n;
SELECT id, ST_ClusterDBSCAN(g, 25, 2) OVER () AS cid FROM a2;
CREATE INDEX a2_rtree ON a2 USING RTREE (g);       -- helps constant-box filters, not joins
COPY (SELECT id, ST_SetCRS(g, 'EPSG:32610') g FROM a2) TO 'a2.parquet' (FORMAT parquet);  -- GeoParquet 'geo' metadata
```
Also: `ST_GeomFromText(h3_cell_to_boundary_wkt(c))`, `ST_QuadKey(geom, 16)`, `ST_Hilbert(geom)`. No geohash function in DuckDB.

### PostGIS: canonical store, matching queries, indexes
```sql
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS h3; CREATE EXTENSION IF NOT EXISTS h3_postgis;
CREATE TABLE place (
  id text PRIMARY KEY, src text NOT NULL, name text,
  geom geometry(Point, 4326) NOT NULL,
  geog geography(Point, 4326) GENERATED ALWAYS AS (geom::geography) STORED,
  h3_9 h3index GENERATED ALWAYS AS (h3_latlng_to_cell(geom, 9)) STORED);   -- h3_postgis fns are IMMUTABLE
CREATE INDEX place_geog_gix ON place USING GIST (geog);
CREATE INDEX place_h3_9 ON place (h3_9);
ANALYZE place;
-- Candidate pairs: within 150 m, name trigram similarity
SELECT a.id, b.id, ST_Distance(a.geog, b.geog) AS m, similarity(lower(a.name), lower(b.name)) AS sim
FROM place a JOIN place b ON b.src = 'vendor' AND ST_DWithin(a.geog, b.geog, 150)
WHERE a.src = 'osm' AND similarity(lower(a.name), lower(b.name)) > 0.4;
-- Top 3 nearest per record (index KNN)
SELECT a.id, n.id, n.m FROM place a CROSS JOIN LATERAL (
  SELECT b.id, a.geog <-> b.geog AS m FROM place b
  WHERE b.src = 'vendor' ORDER BY a.geog <-> b.geog LIMIT 3) n
WHERE a.src = 'osm';
-- DBSCAN in meters: project to UTM first
SELECT id, ST_ClusterDBSCAN(ST_Transform(geom, 32618), eps := 25, minpoints := 2) OVER () AS cid FROM place;
-- Point in polygon vs big admin polygons: subdivide once
CREATE TABLE admin_sub AS SELECT gid, ST_Subdivide(geom, 256) AS geom FROM admin;
CREATE INDEX ON admin_sub USING GIST (geom);
SELECT p.id, s.gid FROM place p JOIN admin_sub s ON ST_Intersects(p.geom, s.geom);
```
Also `ST_GeoHash(geom, 7)`, `h3_cell_to_boundary_geometry(h3_9)`. No SQL: `gsk match a.geojson b.geojson --radius-m 150`.

### Python H3 (h3-py v4 names) and S2
```python
import h3                                   # v4 API; v3 names (geo_to_h3, k_ring) are gone
c = h3.latlng_to_cell(40.70, -74.00, 9)     # '892a1072d6bffff'
h3.cell_to_latlng(c); h3.cell_to_parent(c, 7); h3.grid_disk(c, 1); h3.grid_distance(c, other)
h3.str_to_int(c); h3.average_hexagon_edge_length(9, unit="m")
h3.geo_to_cells(geojson_polygon_dict, 9)    # GeoJSON order (lng, lat)
h3.h3shape_to_cells(h3.LatLngPoly([(lat, lng), ...]), 9)   # LatLngPoly takes (lat, lng)
import s2sphere as s2                       # pure-Python S2
s2.CellId.from_lat_lng(s2.LatLng.from_degrees(40.70, -74.00)).parent(13).to_token()   # '89c25a3c'
```

### Warehouse equivalents (familiarity)
| Engine | Point ctor | Meter-distance filter | Grid functions | Watch out |
|---|---|---|---|---|
| BigQuery | `ST_GEOGPOINT(lng, lat)` | `ST_DWITHIN(g1, g2, m)` | `S2_CELLIDFROMPOINT(g, level => 13)`, `S2_COVERINGCELLIDS(g, ...)`, `ST_GEOHASH`; no native H3: CARTO `carto-un.carto.H3_FROMGEOGPOINT(g, res)` | GEOGRAPHY only; cluster tables on it |
| Snowflake | `ST_MAKEPOINT(lng, lat)` | `ST_DWITHIN(g1, g2, m)` | `H3_LATLNG_TO_CELL(lat, lng, res)`, `H3_POINT_TO_CELL(geog_point, res)`, `ST_GEOHASH` | `ALTER TABLE t ADD SEARCH OPTIMIZATION ON GEO(col)`: GEOGRAPHY only |
| Databricks (DBR 17.1+) | `st_point(lng, lat, 4326)` | `st_dwithin` is Cartesian; meters via `st_distancesphere`/`st_distancespheroid` | `h3_longlatash3(lon, lat, res)`, `h3_polyfillash3`, `h3_coverash3` | GEOMETRY GA, GEOGRAPHY Public Preview |
| Apache Sedona | `ST_Point(lng, lat)` | `ST_DistanceSphere/Spheroid`; `ST_DWithin` joins are partitioned | `ST_H3CellIDs(geom, res, fullCover)`, `ST_S2CellIDs(geom, level)`, `ST_GeoHash(geom, n)` | One city: DuckDB is faster to iterate |

## Decision rules
- Files, one-off or batch → DuckDB. Long-lived, edited, served, osm2pgsql → PostGIS. Beyond one machine → Sedona/warehouse.
- Thresholds in meters. PostGIS: `geography` or UTM. DuckDB: project once, then `ST_DWithin` (Spatial Join); `ST_DWithin_Spheroid` joins run as a nested loop.
- Blocking key: choose an H3 resolution whose edge length is at least the match radius, key one side on its cell and the other on `grid_disk(k=1)`, then filter by exact distance. Check recall vs an exact `ST_DWithin` join on a sample.
- Scorecards and density: H3. Google/BigQuery interop: S2. Tile-aligned work: quadkeys. Legacy partner keys: geohash.
- Never measure in EPSG:3857 meters: scale error is 1/cos(lat), about 1.3x at 40°.
- Long, dense or global polygons: `ST_Subdivide` before point-in-polygon joins.

## Pitfalls
- DuckDB 2.0 errors on `ST_Transform`, `ST_Distance_Sphere/Spheroid`, `ST_DWithin_Spheroid` until `SET geometry_always_xy = true` (after `LOAD spatial`); default in 2.1. `false` = pre-2.0 lat/lon order.
- `ST_DWithin(geom4326, geom4326, 150)` means 150 degrees: everything matches. Cast to geography.
- h3-pg core `point` is (x = lng, y = lat); the README's `POINT('37.36,-122.05')` lands in the Southern Ocean. Use `h3_postgis` with a geometry; `SET h3.strict = true`.
- Axis order: Snowflake/DuckDB/h3-py H3 take `(lat, lng)`; Databricks `h3_longlatash3(lon, lat)`; every `ST_Point` is `(x=lng, y=lat)`.
- H3 children are not inside their parent exactly; use `cell_to_parent` on the original point, not polygon containment, for rollups.
- Never block on one cell without the ring; cells cut through dense blocks.
- KNN `<->` without `LIMIT` or inside a plain join does a full sort; use `LATERAL`.
- DuckDB 3-arg `ST_Transform` returns an untagged GEOMETRY, and GeoParquet reads a missing CRS as OGC:CRS84. `ST_SetCRS` before `COPY`, or 2-arg `ST_Transform(g, 'EPSG:32610')` on tagged input.
- `ST_Distance(a,b) < 150` skips the index (use `ST_DWithin`); no `ANALYZE` after bulk load can too.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| PostgreSQL | 19.0 (2026-11-19) | 2026-12-10 |
| PostGIS | 3.7.0 (2026-10-29; GEOS 3.10+, PG 14-19; tiger geocoder, address_standardizer split out) | 2026-12-10 |
| h3-pg (`h3`, `h3_postgis`) | 4.5.0 (2026-06-08) | 2026-12-10 |
| DuckDB | 2.0.1 (2.0.0 LTS 2026-10-21) | 2026-12-10 |
| DuckDB `h3` community extension | v2.0.1 | 2026-12-10 |
| H3 core / h3-py | 4.6.0 / 4.5.1 | 2026-12-10 |
| s2sphere | 0.2.5 (2017, unmaintained pure-Python port) | 2026-12-10 |
| Apache Sedona | 1.9.1 | 2026-12-10 |

## Sources
- PostGIS 3.7 manual and release notes: https://postgis.net/docs/manual-3.7/
- h3-pg API: https://github.com/postgis/h3-pg/blob/main/docs/api.md
- DuckDB spatial: https://duckdb.org/docs/stable/core_extensions/spatial/overview , R-tree: https://duckdb.org/docs/2.0/core_extensions/spatial/r-tree_indexes.html ; 2.0 LTS: https://duckdb.org/2026/10/21/announcing-duckdb-200
- H3 cell stats: https://h3geo.org/docs/core-library/restable
- S2 cell stats: https://s2geometry.io/resources/s2cell_statistics
- BigQuery: https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/geography_functions
- Snowflake: https://docs.snowflake.com/en/sql-reference/functions/h3_latlng_to_cell ; https://docs.snowflake.com/en/user-guide/search-optimization/geospatial-queries
- Databricks: https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-st-geospatial-functions ; .../sql-ref-h3-geospatial-functions
- Apache Sedona: https://sedona.apache.org/latest/api/sql/Geometry-Functions/
- CARTO BigQuery H3: https://docs.carto.com/data-and-analysis/analytics-toolbox-for-bigquery/sql-reference/h3
- Versions: https://www.postgresql.org/support/versioning/ , GitHub releases, PyPI; DuckDB SQL above run on 2.0.1
