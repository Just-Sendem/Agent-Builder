# Python geospatial stack

_Last verified: 2026-12-10. Covers JD items: Python geospatial stack (GeoPandas, Shapely, Pyproj, Rasterio, Fiona, PyArrow; Xarray, Dask-GeoPandas, Rio-tiler), ingestion pipelines in Python (pull, normalize, dedupe, version), load a file without an engineer, GeoParquet and COG I/O, R-trees, datum shifts in practice, spatial analysis._

## What it is and when the role uses it
The in-process toolkit for loading a source, fixing CRS and geometry, matching it against other sources and writing versioned GeoParquet. Handles a few million features on one machine.

## Key concepts
- **GeoPandas 1.x**: pandas DataFrame with a Shapely 2 geometry column. I/O engine defaults to **pyogrio** (Fiona optional since 1.0). `rtree`/PyGEOS removed; `gdf.sindex` is Shapely's STRtree.
- **Shapely 2**: vectorized GEOS functions on NumPy arrays (`shapely.points`, `shapely.distance`); immutable geometries. 2.2 adds `coverage_clean`, `minimum_width`, `split`, `get_segments`.
- **R-tree (STRtree)**: packed R-tree of bounding boxes; `query` finds bbox candidates, then tests the predicate exactly. Build once, query in bulk.
- **pyproj**: `CRS`, `Transformer`, `TransformerGroup` (candidate operations, missing grids), `Geod` (ellipsoidal distance/area).
- **pyogrio vs Fiona**: both wrap GDAL/OGR. pyogrio reads whole layers into arrays (fastest with `use_arrow=True`, not the default); Fiona streams feature by feature (`fiona.open`, `fio` CLI).
- **Rasterio**: GDAL raster I/O with NumPy (windows, warping, masking, vectorizing); reads COGs over HTTP/S3 with range requests. **rioxarray** adds `.rio` to Xarray for chunked rasters.
- **PyArrow / GeoArrow**: `gdf.to_arrow()` / `GeoDataFrame.from_arrow()` hand data to DuckDB or Polars cheaply; `import geoarrow.pyarrow` registers GeoArrow extension types.
- **GeoParquet versions**: 1.1 (bbox "covering" column, optional GeoArrow encoding); 2.0 (2026-11-05) uses Parquet's native `GEOMETRY`/`GEOGRAPHY` types with row-group stats, WKB only. GeoPandas writes 1.1.0 by default.
- **Dask-GeoPandas**: partitioned GeoDataFrames; `spatial_shuffle(by="hilbert")` lets `sjoin` skip partitions.

## Procedures and commands
Environment (Python >= 3.13 for the full set; wheels bundle GDAL/PROJ, conda-forge shares one GDAL):
```bash
python -m pip install "geopandas>=1.2" pyarrow rasterio pyproj shapely rioxarray dask-geopandas rio-tiler
python -c "import geopandas; geopandas.show_versions()"  # GDAL/PROJ/GEOS actually loaded
pyproj sync --bbox=-125,24,-66,50 --list-files  # grids for an area; '=' needed (negative)
```
Load anything GDAL reads, filtered at read time:
```python
import geopandas as gpd, pyogrio
pyogrio.list_layers("parcels.gpkg")  # layer names + geometry types
gdf = gpd.read_file("parcels.gpkg", layer="parcels", columns=["apn", "situs_addr"],
                    bbox=(-122.52, 37.70, -122.35, 37.83), where="land_use = 'COM'",
                    use_arrow=True)  # bbox is in the layer's CRS
gdf = gpd.read_file("https://example.org/f.fgb")  # HTTP via /vsicurl/
# CSV with lon/lat or WKT columns: build geometry explicitly
import pandas as pd
df = pd.read_csv("registry.csv")
pts = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs="EPSG:4326")
wkt = gpd.GeoDataFrame(df, geometry=gpd.GeoSeries.from_wkt(df.wkt), crs="EPSG:4326")
```
Normalize CRS and geometry (run on every source):
```python
assert gdf.crs is not None, "no CRS: find it in metadata, never guess"
gdf = gdf.to_crs(4326)  # storage CRS
print(gdf.is_valid_reason()[~gdf.is_valid].head())  # log what was broken
gdf["geometry"] = gdf.make_valid()  # fix self-intersections
gdf = gdf[~gdf.is_empty & gdf.geometry.notna()]
utm = gdf.estimate_utm_crs()  # local metric CRS for distances/areas
```
Explicit transformations; check which one PROJ used:
```python
from pyproj import Transformer, Geod
from pyproj.transformer import TransformerGroup  # not exported at top level
t = Transformer.from_crs("EPSG:4267", "EPSG:4326", always_xy=True, only_best=True)
x, y = t.transform(-122.4, 37.8, errcheck=True)  # raises ProjError if best grid missing
tg = TransformerGroup("EPSG:4267", "EPSG:4326", always_xy=True)
print(tg.best_available, [o.description for o in tg.transformers][:3], tg.unavailable_operations)
tg.download_grids(verbose=True)  # or: export PROJ_NETWORK=ON
geod = Geod(ellps="WGS84")
az12, az21, meters = geod.inv(lon1, lat1, lon2, lat2)  # vectorized over arrays
area_m2, perim_m = geod.geometry_area_perimeter(polygon)  # signed: CCW positive
```
Candidate matching between sources (conflation blocking, kb/10):
```python
a = src_a.to_crs(utm); b = src_b.to_crs(utm)
pairs = gpd.sjoin_nearest(a, b, how="left", max_distance=150, distance_col="dist_m",
                          lsuffix="a", rsuffix="b")
pairs = pairs.sort_values("dist_m").loc[lambda d: ~d.index.duplicated()]  # ties give >1 row
# all candidates within a radius:
cand = gpd.sjoin(a, b, predicate="dwithin", distance=150)
# duplicates inside one source:
left_idx, right_idx = a.sindex.query(a.geometry, predicate="dwithin", distance=25)
dups = [(i, j) for i, j in zip(left_idx, right_idx) if i < j]
# point-in-polygon (admin area, parcel):
pts = gpd.sjoin(pts, admin[["iso_3166_2", "geometry"]], predicate="within", how="left")
```
Same with the bundle tool: `gsk match a.geojson b.geojson --radius-m 150` (pairs plus name similarity).

Vectorized operations and analysis (no `.apply` over rows):
```python
import shapely
by_area = pts.dissolve("iso_3166_2", aggfunc={"name": "count"})  # counts per admin area
inside = gpd.overlay(parcels, zones, how="intersection", keep_geom_type=True)
gdf["x"], gdf["y"] = gdf.geometry.x, gdf.geometry.y
gdf["geometry"] = gdf.set_precision(1e-7)  # ~1 cm at the equator in degrees
tree = shapely.STRtree(b.geometry.values)
idx, dist = tree.query_nearest(a.geometry.values, max_distance=150, return_distance=True)  # idx: 2xN (a_i, b_j)
```
Write versioned outputs with provenance columns:
```python
gdf = gdf.assign(source_id="us-ca-sf-business-reg", source_version="2026-12-01",
                 retrieved_at=pd.Timestamp.now(tz="UTC"), license=reg_license)  # from gsk register
gdf.to_parquet("out/sf_reg_2026-12-01.parquet", write_covering_bbox=True)  # GeoParquet 1.1
gdf.to_parquet("out/x_v2.parquet", schema_version="2.0.0")  # GeoParquet 2.0, pyarrow>=21
back = gpd.read_parquet("out/sf_reg_2026-12-01.parquet", bbox=aoi.total_bounds, columns=["source_id", "geometry"])
gdf.to_file("out/review.gpkg", layer="sf_reg", driver="GPKG")  # for QGIS review
```
Overture: `overturemaps download --bbox=-122.52,37.70,-122.35,37.83 -f geoparquet --type=place -o sf.parquet`, then `gpd.read_parquet("sf.parquet")` (kb/06).
DuckDB to GeoPandas (`LOAD spatial` first; SQL in kb/03). DuckDB 2.0 returns BLOBs as `bytearray`, which `from_wkb` rejects; the Arrow path yields `geoarrow.wkb` without CRS:
```python
import duckdb
df = duckdb.sql("SELECT id, ST_AsWKB(geom) AS wkb FROM t").df()
gdf = gpd.GeoDataFrame(df.drop(columns="wkb"), geometry=gpd.GeoSeries.from_wkb(df.wkb.map(bytes)), crs=4326)
gdf = gpd.GeoDataFrame.from_arrow(duckdb.sql("SELECT id, geom FROM t").arrow()).set_crs(4326)
```
Rasters and COGs:
```python
import rasterio
from rasterio.windows import from_bounds
from rasterio.features import shapes
with rasterio.Env(AWS_NO_SIGN_REQUEST="YES", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open("s3://bucket/path/scene_cog.tif") as src:
        win = from_bounds(*aoi.to_crs(src.crs).total_bounds, transform=src.transform)
        arr = src.read(1, window=win)
        vals = list(src.sample(zip(pts.to_crs(src.crs).geometry.x, pts.to_crs(src.crs).geometry.y)))
        polys = list(shapes(arr, mask=arr > 0, transform=src.window_transform(win)))  # (geojson, value)
```
```python
import rioxarray
da = rioxarray.open_rasterio("scene_cog.tif", chunks=True)  # lazy, Dask-backed
clip = da.rio.clip(aoi.to_crs(da.rio.crs).geometry, drop=True).rio.reproject("EPSG:4326")
from rio_tiler.io import Reader
with Reader("scene_cog.tif") as r: img = r.tile(x, y, z)  # web-mercator tile for QA views
```
Larger than memory:
```python
import dask_geopandas as dgpd
d = dgpd.read_parquet("s3://bucket/places/*.parquet").spatial_shuffle(by="hilbert")
joined = dgpd.sjoin(d, admin, predicate="within").compute()
```

## Decision rules
- Store in EPSG:4326; measure in `estimate_utm_crs()` (one zone) or with `Geod` (wide areas). Never measure in degrees or Web Mercator (scale error grows as 1/cos(latitude)).
- Use pyogrio for whole-layer loads; Fiona only to stream-filter files too big to load (Fiona 1.9+ features are objects, not dicts): `with fiona.open(p, layer="poi") as src: keep = [f for f in src.filter(bbox=b) if f.properties["class"] == "shop"]`.
- GeoParquet for every intermediate and output, with `write_covering_bbox=True`. Switch to `schema_version="2.0.0"` once every consumer reads native Parquet geometry.
- Over ~5 million features or several GB (whole Overture/OSM extracts, global joins), filter in DuckDB/PostGIS first (kb/03); Dask-GeoPandas only when work must stay in Python.
- For candidate matching use `sjoin(..., predicate="dwithin")` to get all pairs in a radius; `sjoin_nearest` only when exactly one partner is wanted.
- Pin versions per pipeline; store `geopandas.show_versions()` output with each run's provenance.

## Pitfalls
- **Axis order**: EPSG:4326 is officially lat/lon. Raw pyproj without `always_xy=True` swaps coordinates. GeoPandas uses x=lon.
- **Grid fallback**: with a grid missing, PROJ uses a lower-accuracy operation and pyproj only warns (NAD27 to WGS 84 is tens of meters, kb/01). `allow_ballpark=False` does not stop this; `only_best=True` + `errcheck=True` does. Install grids.
- **`set_crs` vs `to_crs`**: `set_crs` only labels, `to_crs` transforms; labeling projected meters as 4326 puts data off the planet. Overriding a CRS via `gdf.crs =` is deprecated.
- **sjoin_nearest** in degrees warns and misranks at high latitude; ties return several rows; `max_distance` is in CRS units.
- **Invalid polygons** break `overlay`, `dissolve`, `sjoin`; run `make_valid` at ingest.
- **GDAL mismatch**: pyogrio 0.13 wheels bundle GDAL 3.12.4, rasterio 1.5.2 GDAL 3.12.2, your `ogrinfo` another; drivers and bugs differ. conda-forge avoids this.
- **pandas 3** (`str` dtype) broke missing values in `from_wkt`/`to_postgis` before GeoPandas 1.1.3; use 1.2.x.
- **`bbox` on `read_parquet`** only prunes if the file has a covering bbox column or is GeoParquet 2.0; otherwise you read everything.
- **Old APIs**: `sjoin(op=)` removed (use `predicate`); `unary_union` -> `union_all()`; `geopandas.datasets` -> `geodatasets`; `buffer(resolution=)` -> `quad_segs` (1.2).

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| geopandas | 1.2.1 (2026-12-02); Python >= 3.11, shapely >= 2.1, pyproj >= 3.7; dev branch adds opt-in geodesic `.area` | 2026-12-10 |
| shapely | 2.2.0 (2026-10-07), wheels with GEOS 3.14 | 2026-12-10 |
| pyproj | 3.8.0 (2026-09-05), wheels with PROJ 9.8.1, Python >= 3.12 | 2026-12-10 |
| pyogrio | 0.13.0 (2026-06-26), wheels GDAL 3.12.4 | 2026-12-10 |
| fiona | 1.10.1 (2024-09-16), no release since | 2026-12-10 |
| rasterio | 1.5.2 (2026-09-30), wheels GDAL 3.12.2, PROJ 9.8.1 | 2026-12-10 |
| pyarrow / geoarrow-pyarrow | 26.0.1 / 0.3.0 | 2026-12-10 |
| xarray / rioxarray / dask-geopandas / rio-tiler | 2026.12.0 / 0.25.2 (Python >= 3.13) / 0.5.0 (2025-06) / 9.6.1 | 2026-12-10 |
| duckdb / overturemaps CLI | 2.0.1 / 2.1.1 | 2026-12-10 |
| GeoParquet spec | 2.0.0 (2026-11-05); GeoPandas default write 1.1.0 | 2026-12-10 |

## Sources
- GeoPandas: https://geopandas.org/en/stable/ (CHANGELOG.md, io/arrow.py at v1.2.1)
- https://shapely.readthedocs.io/ ; https://pyproj4.github.io/pyproj/stable/ ; https://pyogrio.readthedocs.io/ ; https://fiona.readthedocs.io/ ; https://rasterio.readthedocs.io/
- https://corteva.github.io/rioxarray/ ; https://dask-geopandas.readthedocs.io/ ; https://cogeotiff.github.io/rio-tiler/
- GeoParquet: https://github.com/opengeospatial/geoparquet/releases ; GeoArrow: https://github.com/geoarrow/geoarrow-python
- Changelogs on GitHub: pyproj history.rst, rasterio/shapely CHANGES.txt, pyogrio CHANGES.md; versions: https://pypi.org/pypi/<pkg>/json
- Code blocks above were run 2026-12-10 (geopandas 1.2.1, pandas 3.1.2, duckdb 2.0.1, overturemaps 2.1.1)
