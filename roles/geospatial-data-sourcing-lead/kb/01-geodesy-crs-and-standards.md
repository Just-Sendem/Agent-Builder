# Geodesy, CRSs and geospatial standards

_Last verified: 2026-12-10. Covers JD items: datums and CRSs (WGS 84, NAD83, ETRS89, ITRF, EPSG codes), Web Mercator (EPSG:3857) and its distortions, datum shifts and their size in meters, GCJ-02 and BD-09, PROJ, OGC (WMS, WMTS, WFS, OGC API Features/Tiles, GeoPackage, GML, KML, CityGML), ISO/TC 211 (19115, 19157, 19111, 19160), FGDC metadata, Census TIGER/Line, degree coursework in projections and datums._

## What it is and when the role uses it
Sources arrive in some CRS, often mislabeled. Before conflating, check datum, axis order and epoch, transform with the best available operation, and record the CRS in the catalog. A 1 to 2 m datum error rarely breaks POI matching (50 to 150 m radii) but breaks footprint/address-point conflation and positional audits; old datums and GCJ-02 (tens to hundreds of m) break everything. OGC and ISO specs govern government service pulls and the metadata we capture.

## Key concepts
- **Datum vs CRS**: a datum ties coordinates to the Earth; a CRS adds axes (lat/lon or projected x/y). EPSG codes both: EPSG:6326 is the WGS 84 datum ensemble, EPSG:4326 the CRS.
- **Datum ensemble**: EPSG:4326 groups all WGS 84 realizations with `ENSEMBLEACCURACY[2.0]`: "WGS 84" without a realization is good to only about 2 m. Current realization: WGS 84 (G2296), aligned to ITRF2020, in use since 2024-01-07.
- **Dynamic vs static CRS**: ITRF20xx and WGS 84 are not plate-fixed, so coordinates need an epoch; NAD83(2011), ETRS89, GDA2020 are plate-fixed. The two diverge over time.
- **NAD83**: US datum (EPSG:4269), current realization NAD83(2011), epoch 2010.00. Its replacement, NATRF2022 (NSRS modernization), entered a 6-month public beta on 2026-09-15; adoption is expected no earlier than Q2 2027 (verify).
- **ETRS89**: Europe, fixed to the Eurasian plate at 1989.0. EPSG now also lists national realizations (e.g. `ETRS89-NLD [AGRS2010]`: EPSG:11037 2D, 11035 geocentric).
- **Axis order**: EPSG:4326 is officially lat, lon. `OGC:CRS84` is lon, lat. GeoJSON (RFC 7946), KML and GeoParquet's default are lon, lat. WMS 1.3.0 and WFS 2.0 with EPSG:4326 use lat, lon.
- **Web Mercator (EPSG:3857, "WGS 84 / Pseudo-Mercator")**: WGS 84 lat/lon projected as if on a sphere (R = 6378137 m), so not conformal on the ellipsoid. Scale is 1/cos(lat): ×2 at 60° (area ×4). Cut off at ±85.05112878°. Mixing it with ellipsoidal Mercator (EPSG:3395) or other WGS 84 data can cause errors up to 40 km (NGA 2014 advisory). Use it for display tiles only.
- **GCJ-02 ("Mars coordinates")**: China's mandated obfuscation of WGS 84, a nonlinear offset of roughly 100 to 700 m (often over 500 m). AutoNavi/Amap, Tencent and the road map of Google Maps in mainland China use it. **BD-09** is Baidu's further offset applied on top of GCJ-02. Neither is in EPSG or PROJ.
- **WKT2 / PROJJSON**: lossless CRS encodings (WKT2 = ISO 19162:2019). Shapefile `.prj` is WKT1 and often loses the datum.

### Datum shift sizes (horizontal, order of magnitude)
| Pair | Size | Note |
|---|---|---|
| NAD27 to NAD83 | 10 to 100 m in CONUS | Use NADCON/NADCON5 grids, never a null shift |
| NAD83(2011) to WGS 84 (G2296) | about 1 to 2 m in CONUS | EPSG has a null-shift option "for many purposes" |
| ETRS89 to WGS 84/ITRF | about 0.9 m in 2026, growing 2.5 cm/yr | OS rate since 1989.0 |
| GDA94 to GDA2020 | about 1.8 m north-east | Australia moves about 7 cm/yr |
| OSGB36 to WGS 84 | about 90 to 130 m | Computed from OS Helmert parameters; use OSTN15 (Helmert: 3.5 m, 95%) |
| Tokyo Datum to JGD2000 | about 400 to 450 m | Varies by place; use the TKY2JGD grid (`tky2jgd.gsb`) |
| GCJ-02 to WGS 84 | 100 to 700 m | Algorithmic; see below |

## Procedures and commands
```bash
# Inspect a CRS; list candidate operations (best first) for an area
projinfo EPSG:4326 -o WKT2:2019,PROJJSON
projinfo -s EPSG:4267 -t EPSG:4269 --area "USA - Missouri" --summary --spatial-test intersects
# Get missing grids: on demand from cdn.proj.org, or prefetch for a region
export PROJ_NETWORK=ON
projsync --bbox -125,24,-66,50 --dry-run      # then rerun without --dry-run
# Transform a point. cs2cs honors CRS axis order: EPSG:4267/4269 expect lat lon
echo "38.6 -90.2" | cs2cs --only-best -d 8 EPSG:4267 EPSG:4269
# Dynamic CRS: always give an epoch (PROJ 9.9 cs2cs warns if missing)
echo "52.1 5.1 0" | cs2cs --s_epoch 2026.9 EPSG:9989 EPSG:4937   # ITRF2020 3D -> ETRS89 3D
# Reproject a vector file; find the source CRS first
ogrinfo -so in.shp in            # read "Layer SRS WKT"
ogr2ogr -s_srs EPSG:4267 -t_srs EPSG:4326 out.gpkg in.shp
```
`--only-best` (PROJ 9.2+) fails instead of silently using a "ballpark" null shift (no grid: NAD27 = NAD83, tens of m wrong).

```python
from pyproj.transformer import TransformerGroup
tg = TransformerGroup("EPSG:4267", "EPSG:4269", always_xy=True)
assert tg.best_available, tg.unavailable_operations   # grid missing -> tg.download_grids()
lon, lat = tg.transformers[0].transform(-90.2, 38.6)  # always_xy: x=lon, y=lat
# Metric work: local UTM via GeoPandas
utm = gdf.estimate_utm_crs(); gdf_m = gdf.to_crs(utm)
```

```python
# GCJ-02 / BD-09 to WGS 84 (pip install eviltransform; 1.0.0; args are lat, lng)
import eviltransform as et
lat, lng = et.gcj2wgs_exact(gcj_lat, gcj_lng)   # iterative, < 0.5 m
lat, lng = et.bd2wgs(bd_lat, bd_lng)
```

OGC service requests (also usable as GDAL inputs):
```text
WMS 1.3.0   ?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetCapabilities
WMTS 1.0.0  ?SERVICE=WMTS&VERSION=1.0.0&REQUEST=GetTile&LAYER=l&STYLE=default&TILEMATRIXSET=s&TILEMATRIX=z&TILEROW=y&TILECOL=x&FORMAT=image/png
WFS 2.0.2   ?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ns:layer&COUNT=1000&STARTINDEX=0&SRSNAME=EPSG:4326
OGC API Features  /collections  /collections/{id}/items?bbox=w,s,e,n&limit=1000&f=json
   Part 2 CRS:    &crs=http://www.opengis.net/def/crs/EPSG/0/3857&bbox-crs=...  (response header Content-Crs)
   Part 3 filter: &filter=<CQL2 text>&filter-lang=cql2-text
OGC API Tiles     /collections/{id}/tiles/WebMercatorQuad/{tileMatrix}/{tileRow}/{tileCol}
```
```bash
ogrinfo OAPIF:https://ogc-api.nrw.de/inspire-us-feuerwehr governmentalservice -al -so
ogr2ogr -f GPKG out.gpkg OAPIF:https://host/ogcapi collection_id -oo PREFERRED_CRS=EPSG:4326
ogr2ogr -f GPKG out.gpkg WFS:"https://host/wfs" ns:layer
```

Census TIGER/Line (US federal work, public domain; GCS NAD83, EPSG:4269):
```bash
curl -O https://www2.census.gov/geo/tiger/TIGER2026/STATE/tl_2026_us_state.zip
# per-county address ranges: TIGER2026/ADDRFEAT/tl_2026_<statefips><countyfips>_addrfeat.zip
# GeoPackage per state: https://www2.census.gov/geo/tiger/TGRGPKG26/tlgpkg_2026_<fips>_<st>.gpkg.zip
```
TIGER gives boundaries, roads and address *ranges*, not address points; accuracy varies by county, so it is not positional ground truth.

## Decision rules
- Store canonical geometry in EPSG:4326 with lon, lat order (OGC:CRS84 semantics). Record the source CRS, realization and epoch in provenance.
- Measure distances with PostGIS `geography`, a local UTM zone (EPSG:326zz north / 327zz south) or an equal-area CRS (EPSG:5070 CONUS, EPSG:3035 Europe, EPSG:6933 global). Never measure distance or area in EPSG:3857.
- Near-constant offset of tens to hundreds of m: suspect a datum (NAD27, OSGB36, ED50, Tokyo, local). Varying 100 to 700 m offset in China data: suspect GCJ-02/BD-09. Swapped x/y: axis order. Test against control points before ingesting.
- Use grid-based transformations (`--only-best`, `PROJ_NETWORK=ON`). Accept ballpark or Helmert shifts only when the tolerance is over 5 m and you write that down.
- China data: GCJ-02/BD-09 conversion and precise mapping of China are a legal question first (licensed local partner, kb/15), not only math.
- Metadata: capture ISO 19115-1 core fields for every source (title, responsible party, dates, extent, reference system, lineage, maintenance frequency, legal constraints and license, distribution). Map FGDC CSDGM records to them (kb/08).
- Quality vocabulary: ISO 19157-1:2023 (kb/11). Address models: ISO 19160, FGDC-STD-016-2011 (kb/09).

## Pitfalls
- **Silent null shift**: without grids PROJ/GDAL may treat NAD27 = NAD83. Check `projinfo ... --summary` or `TransformerGroup.best_available`.
- **Swapped coordinates**: points land in Antarctica or the Indian Ocean. Use `always_xy=True` in pyproj; check WFS/WMS 1.3.0 lat, lon output.
- **Missing .prj, or "WGS84" that is really NAD83**: 1 to 2 m error. Ask the publisher or check a control point.
- **Web Mercator buffers**: a 100 m EPSG:3857 buffer at 60° N is 50 m on the ground.
- **ETRS89 regressions**: PROJ 9.8.0 picked suboptimal ETRS89 transformations (NL, BE, AT, RO, RS, Catalonia); 9.8.1 reverted the EPSG content. Pin PROJ; re-test when EPSG changes.
- **GCJ-02 libraries** use a rough "in China" bounding box; check Hong Kong, Macau, Taiwan and border points.
- **OGC API Features Part 4 (CRUD, 20-002r1)** and Part 5 (Schemas) are still drafts. Do not build partner submission APIs on Part 4.
- WMS/WMTS imagery is not licensed for tracing by default; check terms (kb/13, kb/15).

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| PROJ | 9.9.0 (2026-09-15; EPSG v13.102); 9.9.1RC1 (2026-12-10; EPSG v13.108) | 2026-12-10 |
| pyproj | 3.8.0 (2026-09-05) | 2026-12-10 |
| WGS 84 realization | G2296 (EPSG datum 1383), since 2024-01-07 | 2026-12-10 |
| ITRF | ITRF2020, with ITRF2020-u2023/-u2024 updates (successor: verify) | 2026-12-10 |
| NAD83 / NATRF2022 | NAD83(2011) official; NATRF2022 in beta since 2026-09-15 | 2026-12-10 |
| OGC API Features | Part 1 Core 1.0.1 (17-069r4); Part 2 CRS 1.0.1 (18-058r1); Part 3 Filtering 1.0 (19-079r2) + CQL2 1.0 | 2026-12-10 |
| OGC API Tiles / Maps | Tiles Part 1 1.0 (20-057, approved 2022-08-26); Maps Part 1 1.0 (20-058, approved 2024-06-12) | 2026-12-10 |
| WMS / WMTS / WFS | 1.3.0 / 1.0.0 / 2.0.2 (OGC 09-025r2) | 2026-12-10 |
| GeoPackage | 1.4.0 (approved 2023-12-05) | 2026-12-10 |
| GML / KML / CityGML | GML 3.2.2 (ISO 19136-1:2020) / KML 2.3 (12-007r2) / CityGML 3.0 (20-010, 21-006r2) | 2026-12-10 |
| ISO 19115 | 19115-1:2014 + Amd 1:2018, Amd 2:2020; XML 19115-3:2023 | 2026-12-10 |
| ISO 19111 | 2019 + Amd 1:2021, Amd 2:2023; edition 4 is an approved work item (ISO/AWI) | 2026-12-10 |
| ISO 19157 / 19160 | 19157-1:2023 / 19160-1:2015, -2:2023, -3:2020, -4:2023 | 2026-12-10 |
| FGDC metadata | CSDGM FGDC-STD-001-1998 (legacy); ISO 191xx endorsed; Data.gov: DCAT-US 1.1, 3.0 successor (adoption: verify) | 2026-12-10 |
| TIGER/Line | 2026 release (shapefile; GeoPackage `TGRGPKG26`; GDB `TGRGDB26`) | 2026-12-10 |

## Sources
- PROJ apps and releases: https://proj.org/en/stable/apps/ ; https://github.com/OSGeo/PROJ/releases
- EPSG and WGS 84 (G2296): https://epsg.org/ ; https://lists.igs.org/pipermail/igsmail/2024/008440.html ; https://epsg.io/1383-datum ; https://epsg.io/4326.wkt2 ; https://epsg.io/11035
- NGS new datums and beta: https://geodesy.noaa.gov/datums/newdatums/ ; https://beta.ngs.noaa.gov/
- NGA Web Mercator advisory (2014): https://www.gpsworld.com/nga-issues-advisory-notice-on-web-mercator-for-mission-critical-operations/
- GDA2020: https://www.ga.gov.au/scientific-topics/positioning-navigation/geodesy/datums-projections/gda2020
- OS guide: https://www.ordnancesurvey.co.uk/documents/resources/guide-coordinate-systems-great-britain.pdf
- Tokyo Datum shift: https://unstats.un.org/Unsd/geoinfo/RCC/docs/rcca8/crp/8th_UNRCCA_econf.96_CRP9.pdf
- pyproj TransformerGroup: https://pyproj4.github.io/pyproj/stable/api/transformer.html
- GCJ-02: https://en.wikipedia.org/wiki/Restrictions_on_geographic_data_in_China ; https://github.com/googollee/eviltransform
- OGC API Features (parts and status): https://ogcapi.ogc.org/features/ ; Part 2: https://docs.ogc.org/is/18-058r1/18-058r1.html
- OGC API Tiles / Maps: https://docs.ogc.org/is/20-057/20-057.html ; https://docs.ogc.org/is/20-058/20-058.html ; GeoPackage: https://docs.ogc.org/is/12-128r19/12-128r19.html
- GDAL OAPIF driver: https://gdal.org/en/stable/drivers/vector/oapif.html
- ISO/TC 211 projects: https://committee.iso.org/sites/tc211/home/projects/projects---complete-list.html ; ISO 19160-2: https://www.iso.org/standard/81674.html ; ISO 19111 ed. 4: https://www.iso.org/standard/90328.html
- FGDC metadata guidance: https://www.fgdc.gov/metadata/selecting-a-geospatial-metadata-standard ; DCAT-US: https://resources.data.gov/standards/catalog/dcat-us/
- TIGER/Line: https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html ; files: https://www2.census.gov/geo/tiger/
