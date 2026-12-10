# File formats, GDAL/OGR and PROJ

_Last verified: 2026-12-10. Covers JD items: file formats (GeoParquet, GeoJSON, GeoPackage, Shapefile, FlatGeobuf, OSM PBF, CSV/WKT, COG; KML, GML, CityGML, LAS/LAZ, GTFS), standards (GeoJSON RFC 7946, GeoParquet, Cloud-Optimized GeoTIFF), data conversion (GDAL/OGR ogr2ogr, gdalwarp, PROJ; FME), desktop GIS (QGIS, ArcGIS Pro; Global Mapper, FME), "load a file without an engineer", normalize step of ingestion pipelines._

## What it is and when the role uses it
First step of intake and of every pipeline: inspect the source (layers, CRS, geometry type, field types, encoding, feature count), then convert to the working format (GeoParquet for analytics and exchange, GeoPackage for desktop editing, PostGIS for joins) in EPSG:4326 or a stated projected CRS. GDAL/OGR does this from the shell, PROJ runs datum transformations; QGIS, ArcGIS Pro, FME and Global Mapper are GUIs with scriptable equivalents. CRS theory: `01-geodesy-crs-and-standards.md`.

## Key concepts
- **GeoParquet**: columnar Parquet with geometry as WKB. 1.1.0 (Jun 2024) adds optional GeoArrow encoding and a `bbox` covering struct column for row-group pruning. **2.0.0 (tagged 5 Nov 2026)** requires Parquet's native `GEOMETRY`/`GEOGRAPHY` logical types (Parquet format 2.11, Mar 2025), drops GeoArrow encodings, makes bbox covering optional (row-group geo statistics replace it); CRS lives on the Parquet type (`geo` metadata `crs` = PROJJSON or null). Missing CRS = OGC:CRS84 lon/lat. Use extension `.parquet`, not `.geoparquet`.
- **GeoJSON (RFC 7946)**: WGS 84 lon/lat only, no `crs` member, exterior rings counterclockwise (right-hand rule), split geometries at the antimeridian, ~6-7 decimals is enough. Pre-2016 "GeoJSON 2008" files may carry a `crs`. Line-delimited variant: GeoJSONSeq (RFC 8142).
- **GeoPackage (OGC 12-128r19, v1.4.0, published 2024-02-06)**: one SQLite file, many layers, R-tree index, defaults `geom` / `fid`. One geometry column per table. GDAL ≥3.11 writes 1.4 by default. Avoid concurrent writers and network shares.
- **Shapefile**: .shp/.shx/.dbf/.prj (+.cpg encoding). Keep .shp and .dbf under 2 GB (GDAL hard cap 4 GB for .shp); field names 10 chars (truncated, deduped as `name_1`); types only Integer, Integer64, Real, String (≤255 bytes), Date (no time); no lists; weak null support (verify); one geometry type per layer; ~255 fields (verify).
- **FlatGeobuf (.fgb)**: FlatBuffers row format with optional packed Hilbert R-tree; streamable, bbox reads over HTTP range requests; no random writes; one layer per file; NULL geometries not allowed with `SPATIAL_INDEX=YES` (the default).
- **OSM PBF**: protobuf blocks of nodes/ways/relations with tags; not a simple-features file. GDAL exposes layers `points`, `lines`, `multilinestrings`, `multipolygons`, `other_relations`, with unmapped tags in `other_tags` (hstore, or JSON via `-oo TAGS_FORMAT=JSON`, GDAL ≥3.7). For real extraction use osmium/osm2pgsql (`05-openstreetmap.md`).
- **CSV/WKT**: points as lat/lon columns or geometry as WKT/hex WKB/GeoJSON text; CRS lives outside the file, so always record and assign it. Watch decimal commas and leading-zero IDs (ZIP, FIPS).
- **COG (OGC 21-026, v1.0, published 2023-07-14)**: tiled GeoTIFF with overviews and header first, so clients read windows by HTTP range. GDAL COG driver defaults: 512 px blocks, LZW, CUBIC overview resampling (NEAREST if paletted).
- **Pointers**: KML (OGC KML 2.3; always WGS 84; LIBKML/KML drivers). GML 3.2 (ISO 19136) and CityGML 3.0: schema-heavy XML, read with GDAL GMLAS driver or FME. LAS 1.4 (1.5 in draft (verify)) / LAZ (compressed) / COPC: lidar points, use PDAL not GDAL. GTFS: zip of CSV `.txt`; GDAL GTFS driver (≥3.7) gives `stops` points, `trips` lines (from stop_times), `shapes_geom` lines (if shapes.txt).
- **GDAL `gdal` CLI (3.11+)**: `gdal vector|raster <verb>` (`info`, `convert`, `reproject`, `clip`, `filter`, `sql`, `pipeline`) and `gdal driver cog validate` / `gdal driver gpkg validate`. Docs: "provisionally provided" until a future major release; classic tools remain.

## Procedures and commands
```bash
# Inspect (summary, all layers; JSON for scripts)
ogrinfo -so -al src.gpkg
gdal vector info --format=json src.gpkg | jq '.layers[] | {name, featureCount}'

# Anything -> GeoParquet in EPSG:4326, fix geometry, multi-promote, ZSTD, spatially sorted
ogr2ogr -f Parquet out.parquet src.shp -t_srs EPSG:4326 -makevalid -nlt PROMOTE_TO_MULTI \
  -lco COMPRESSION=ZSTD -lco SORT_BY_BBOX=YES -lco WRITE_COVERING_BBOX=YES -progress
# Native Parquet geo types (GDAL ≥3.12, libarrow ≥21): add -lco USE_PARQUET_GEO_TYPES=YES (ONLY = no geo metadata)

# CSV with lat/lon columns -> GeoPackage (assign, don't guess, the CRS)
ogr2ogr out.gpkg in.csv -oo X_POSSIBLE_NAMES=lon*,longitude -oo Y_POSSIBLE_NAMES=lat*,latitude \
  -oo KEEP_GEOM_COLUMNS=NO -oo AUTODETECT_TYPE=YES -a_srs EPSG:4326 -nln places
# AUTODETECT_TYPE turns ZIP/FIPS into integers (drops leading zeros): omit it or pin types in a .csvt sidecar
# CSV with a WKT column
ogr2ogr out.gpkg in.csv -oo GEOM_POSSIBLE_NAMES=wkt -a_srs EPSG:4326

# Strict RFC 7946 GeoJSON for delivery
ogr2ogr -f GeoJSON out.geojson src.gpkg -lco RFC7946=YES -lco COORDINATE_PRECISION=6 -lco ID_FIELD=id

# Filter, select, reproject, clip in one pass
ogr2ogr -f GPKG out.gpkg src.gpkg layer -where "status='open'" -select name,addr,phone \
  -spat -122.6 37.6 -122.3 37.9 -spat_srs EPSG:4326 -t_srs EPSG:32610

# Shapefile with legacy encoding -> UTF-8 GeoPackage
ogr2ogr out.gpkg legacy.shp -oo ENCODING=CP1252 -nlt PROMOTE_TO_MULTI

# Load into PostGIS (fast COPY path)
ogr2ogr -f PostgreSQL PG:"dbname=geo" src.parquet -nln staging.src -lco GEOMETRY_NAME=geom \
  -lco SPATIAL_INDEX=GIST --config PG_USE_COPY YES -gt 100000 -overwrite

# Remote/public data without download
AWS_NO_SIGN_REQUEST=YES AWS_REGION=us-west-2 ogrinfo -so /vsis3/<bucket>/<key>.parquet
ogrinfo -so -al /vsizip//vsicurl/https://example.org/data.zip/data.shp

# OSM PBF quick look (small extracts only)
ogr2ogr pois.gpkg region.osm.pbf points -where "other_tags LIKE '%\"amenity\"%'"

# Same tasks with the new CLI (3.11+)
gdal vector reproject --output-crs=EPSG:32632 in.gpkg out.gpkg --overwrite
gdal vector pipeline ! read in.gpkg ! filter --where "pop > 1e6" ! reproject --output-crs=EPSG:4326 ! write out.parquet --overwrite
gdal vector convert feed.zip stops.fgb --layer stops              # GTFS stops

# Rasters: reproject + COG
gdalwarp -t_srs EPSG:3857 -r bilinear -multi -wo NUM_THREADS=ALL_CPUS -of COG -co COMPRESS=DEFLATE in.tif out_cog.tif
gdal_translate in.tif cog.tif -of COG -co COMPRESS=ZSTD -co PREDICTOR=YES -co NUM_THREADS=ALL_CPUS
gdal driver cog validate cog.tif

# PROJ: what transformation will be used, and how accurate
projinfo -s EPSG:4267 -t EPSG:4269 --bbox -95,35,-89,41 --spatial-test intersects --summary
PROJ_NETWORK=ON projinfo -s EPSG:4267 -t EPSG:4269 --area "USA - Missouri" --hide-ballpark
echo 45 2 | cs2cs --only-best EPSG:4326 EPSG:32631  # input LAT LON; --only-best (PROJ ≥9.2): error, not ballpark fallback
```
GUI tools and their scriptable equivalents:
```bash
# QGIS Processing headless (QT_QPA_PLATFORM=offscreen on servers)
qgis_process help native:reprojectlayer
qgis_process run native:reprojectlayer -- INPUT=src.gpkg TARGET_CRS=EPSG:4326 OUTPUT=out.gpkg
```
```python
# ArcGIS Pro (ArcPy); Pro 3.5+ reads Parquet with GeoParquet 1.0/1.1 geometry (single spatial column);
# arcpy.conversion.ExportToParquet(inputs, out_file) writes Parquet (Pro version added: verify)
import arcpy
arcpy.management.Project("C:/data/src.shp", "C:/out/out.gdb/src_wgs84", arcpy.SpatialReference(4326))
arcpy.conversion.ExportFeatures("C:/data/src.gdb/places", "C:/out/out.gdb/places", "STATUS = 'open'")
```
- FME Form headless: `fme workspace.fmw --SourceDataset_SHAPEFILE in.shp --DestDataset_GPKG out.gpkg` (parameter names come from the workspace; copy the exact line from the Workbench log).
- Global Mapper: batch via `.gms` scripts run from the command line, or Python in Global Mapper Pro (since v23) (verify syntax per version).

## Decision rules
- Working and exchange format: GeoParquet 1.1 (WKB, ZSTD, bbox covering, sorted) until every consumer (DuckDB, GeoPandas, ArcGIS Pro, BigQuery) reads native Parquet geo types; then move to 2.0 (`USE_PARQUET_GEO_TYPES`).
- Desktop editing or a single-file handoff with several layers: GeoPackage. Web streaming of vectors: FlatGeobuf or PMTiles (`14-pipelines-tiles-routing-provenance.md`). Public API payloads: RFC 7946 GeoJSON.
- Never ship Shapefile as a canonical store; convert on intake.
- Reprojection: always state source CRS explicitly (`-s_srs`) when the file lacks one; never assume EPSG:4326 for agency CSVs. Use `projinfo` to see if a grid-based (sub-meter) or ballpark (meters off) transformation is chosen; for datum shifts like NAD27→NAD83 set `PROJ_NETWORK=ON` (or install the grids) and use `cs2cs --only-best` (`projinfo` has `--hide-ballpark`, not `--only-best`).
- Keep raw downloads untouched (with dated license copy); log GDAL/PROJ versions in provenance.
- Production scripts: classic `ogr2ogr` until the `gdal` CLI is frozen; `gdal vector pipeline` for multi-step one-offs.

## Pitfalls
- Axis order: EPSG:4326 is lat/lon in PROJ/cs2cs, lon/lat in GeoJSON, WKT in most tools and GeoParquet (OGC:CRS84). Points in Antarctica or the Indian Ocean mean swapped axes.
- `-t_srs` on a layer with no CRS fails ("source layer has no coordinate system"); add `-s_srs`.
- Mixed geometry types fail mid-run: `-nlt PROMOTE_TO_MULTI` or `-explodecollections`; with `-skipfailures`, compare counts.
- Shapefile truncation renames fields (`opening_hours` → `opening_ho`); mojibake means a missing or wrong `.cpg`.
- OSM driver `-spat` drops vertices of lines/polygons crossing the edge; use a buffered box then clip, or osmium.
- `SORT_BY_BBOX=YES` writes a temp GeoPackage beside the output (several times output size).
- `gdal_translate -of GTiff -co TILED=YES` is not a COG (overviews must be inside, header first). Validate before publishing.
- ArcGIS Pro reads Parquet via a local cache; publishing to ArcGIS Online copies it into a hosted layer (not live-linked). GeoParquet 2.0 support not documented (verify). GDAL reads and writes File Geodatabase via OpenFileGDB (write since 3.6).

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| GDAL | 3.13.3 (2026-08-18); 3.13.4 RC1 in vote; no 3.14 RC yet | 2026-12-10 |
| PROJ | 9.9.0 (2026-09-15); 9.9.1 RC1 out 2026-12-10 | 2026-12-10 |
| GeoParquet spec | 2.0.0 (tag 5 Nov 2026); 1.1.0 still the safe default | 2026-12-10 |
| GeoPackage | 1.4.0 (OGC 12-128r19) | 2026-12-10 |
| QGIS | 4.4.0 (2026-11-20; next LTR, replaces 3.44 ~Feb 2027); LTR 3.44.16 | 2026-12-10 |
| ArcGIS Pro | 3.8 (Nov 2026, short-term support); 3.7 (May 2026) | 2026-12-10 |
| FME Form | quarterly; 2026.3 (Sep 2026) confirmed; 2026.4 (verify) | 2026-12-10 |
| Global Mapper | 27 (2026-04-15) | 2026-12-10 |

## Sources
- GDAL programs, drivers (Parquet, COG, GeoJSON, CSV, Shapefile, FlatGeobuf, OSM, GPKG, GTFS), VSI: https://gdal.org/en/stable/programs/ , /drivers/ , /user/virtual_file_systems.html
- GeoParquet releases: https://github.com/opengeospatial/geoparquet/releases ; spec https://geoparquet.org/releases/v2.0.0/
- Parquet native geo types: https://parquet.apache.org/blog/2026/02/13/native-geospatial-types-in-apache-parquet/ ; versions https://parquet.apache.org/docs/file-format/versions/
- RFC 7946: https://datatracker.ietf.org/doc/html/rfc7946
- GeoPackage: https://docs.ogc.org/is/12-128r19/12-128r19.html ; COG: https://docs.ogc.org/is/21-026/21-026.html
- FlatGeobuf: https://github.com/flatgeobuf/flatgeobuf
- PROJ apps: https://proj.org/en/stable/apps/projinfo.html , https://proj.org/en/stable/apps/cs2cs.html
- qgis_process: https://docs.qgis.org/latest/en/docs/user_manual/processing/standalone.html
- ArcPy Project / Export Features / Export To Parquet: https://doc.esri.com/en/arcgis-pro/latest/tool-reference/
- ArcGIS Pro Parquet: https://doc.esri.com/en/arcgis-pro/latest/help/data/parquet/parquet-in-arcgis.html
- Releases: https://download.osgeo.org/gdal/ , gdal-dev list, GitHub releases (PROJ, GeoParquet); QGIS https://qgis.org/resources/roadmap/ ; FME https://community.safe.com/product-updates ; Global Mapper https://www.bluemarblegeo.com/newsroom/
