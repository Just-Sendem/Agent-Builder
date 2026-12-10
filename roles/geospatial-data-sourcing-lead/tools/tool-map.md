# Tool map: Geospatial Data Sourcing Lead

_Checked 2026-12-10. Tiers from the JD: **Req** = "Required (hands-on)" column or a standard/tradecraft item the JD says you must have; **Fam** = "Familiarity expected"; **Impl** = not named, but a duty needs it. Releases and activity were read from GitHub, PyPI and npm on the check date._

Classes: Library · Local CLI · Local server · SaaS/API · GUI-only · Process/format.
Decisions: **Use MCP** · **CLI via Bash** · **Built** (`mcp/geo-sourcing-kit`, CLI `gsk`, MCP `gsk-mcp`) · **Skip**.

## Default servers (`.mcp.json`)

| Server | Why every session needs it | Guardrail |
|---|---|---|
| `gsk-mcp` (built) | license tiers, compliance register, Wayback dating, portal sweeps, JSON-LD, candidate matching, audit scoring | read-only network GETs with request caps; writes only the register and `--out` files |
| `duckdb` = `mcp-server-motherduck` (official, MotherDuck; 1.1.1, 2026-11-11) | Overture GeoParquet over S3, quick spatial SQL on any file | in-memory DB; it can read local files, so do not expose it to third parties |
| `postgres` = Google MCP Toolbox `--prebuilt=postgres` (official, googleapis/mcp-toolbox; 1.19.0, 2026-12-04) | PostGIS queries, schema, `get_query_plan`, index and table stats | `execute_sql` has no read-only switch: point it at a SELECT-only role (default user `gsl_agent_ro`); load data with ogr2ogr/osm2pgsql via Bash |
| `fetch` = `mcp-server-fetch` (reference server; 2026.12.5) | read a license, ToS, portal page or press release and save a dated copy | obeys robots.txt for model requests, refuses private addresses, 5 MiB cap. Never pass `--ignore-robots-txt` |
| `openstreetmap` = `@cyanheads/openstreetmap-mcp-server` (community, Apache-2.0; 0.7.4, 2026-11-23) | Overpass by tag/bbox/boundary, raw Overpass QL, Nominatim lookups | spaces Nominatim calls 1.05 s apart, one Overpass query per endpoint, returns ODbL attribution. Single lookups only: no bulk geocoding on public Nominatim |
| `wikidata` = WMDE Wikidata MCP (official, Wikimedia Deutschland; hosted `https://wd-mcp.wmcloud.org/mcp`, server 1.15.0, probed 2026-12-10) | QID/PID search, statements (`get_statement_values` adds qualifiers and references), SPARQL (`execute_sparql`, K rows) | keyless and read-only; hosted on Wikimedia Cloud VPS, so expect occasional downtime. Fallback is `curl` to WDQS |
| `github` (official remote) | pipeline repos, OpenAddresses/Overture issue history, PRs | PAT in `${GITHUB_PAT}`; use `https://api.githubcopilot.com/mcp/readonly` for research-only sessions |

## Tools that get an MCP server, a CLI or a built tool

| Tool / system | Tier | Class | Decision | Server / CLI | Install / connect | Covers duties |
|---|---|---|---|---|---|---|
| DuckDB + spatial, httpfs | Req | Local engine | **Use MCP** + Bash | `mcp-server-motherduck` (official) | `uvx mcp-server-motherduck --db-path :memory: --read-write --allow-switch-databases`; `duckdb` CLI for scripts | Overture/GeoParquet queries, quick joins, H3 via `h3` community extension |
| PostgreSQL + PostGIS | Req | Local server | **Use MCP** + Bash | MCP Toolbox prebuilt `postgres` (official) | `npx -y @toolbox-sdk/server --prebuilt=postgres --stdio`; env `POSTGRES_HOST/PORT/DATABASE/USER/PASSWORD` | spatial SQL, KNN, clustering, explain plans; `psql`, `ogr2ogr -f PostgreSQL`, `osm2pgsql` via Bash for loads |
| Postgres MCP Pro (alternative) | Req | Local server | Optional | `crystaldba/postgres-mcp` (MIT, 3.5k stars) | `uvx postgres-mcp --access-mode=restricted`, env `DATABASE_URI` | real read-only mode and index tuning; but last release v0.3.0 is from 2025-05-16, so not the default |
| Supabase (if PostGIS is hosted there) | Impl | SaaS | **Use MCP** (Claude connector, already connected in this account) | Supabase (official) | connector | same PostGIS work on a Supabase project |
| BigQuery GIS | Fam | SaaS | **Use MCP** (Claude connector available) | BigQuery remote MCP (official) `https://bigquery.googleapis.com/mcp`; in Claude Code use MCP Toolbox `--prebuilt=bigquery` (`.mcp.optional.json`) | connector: OAuth, roles `mcp.toolUser`, `bigquery.jobUser`, `bigquery.dataViewer`, prefer `execute_sql_readonly`. Toolbox: ADC (`gcloud auth application-default login`), env `BIGQUERY_PROJECT`, cap cost with `BIGQUERY_MAXIMUM_BYTES_BILLED` | Overture/Open Buildings public datasets, ST_ functions at scale |
| Snowflake geospatial | Fam | SaaS | **Use MCP** | MCP Toolbox `--prebuilt=snowflake` (official Google); Snowflake's managed MCP server for Cortex. `Snowflake-Labs/mcp` was archived 2026-05 | `npx -y @toolbox-sdk/server --prebuilt=snowflake --stdio`; env `SNOWFLAKE_ACCOUNT/USER/PASSWORD/DATABASE/SCHEMA/WAREHOUSE/ROLE` | vendor data shares (e.g. Overture, Foursquare on Marketplace) |
| Databricks / Apache Sedona | Fam | SaaS / Library | **Use MCP** (Databricks) / Library (Sedona) | Databricks managed MCP (official, preview): `https://<workspace>/api/2.0/mcp/sql` (Databricks now points new work to `system.ai.dbsql`) | workspace admin enables Managed MCP; OAuth `sql` scope | Spark-scale spatial joins |
| GDAL/OGR, PROJ | Req | Local CLI | **CLI via Bash** | `ogr2ogr`, `ogrinfo`, `gdalwarp`, `gdal vector …` (3.11+), `projinfo`, `cs2cs` | `brew install gdal` / conda-forge | every format conversion and reprojection |
| QGIS | Req | GUI + CLI | **CLI via Bash** + optional MCP | `qgis_process run <alg> -- …`; live sessions: `nkarasiak/qgis-mcp` (GPL-2.0, active 2026-12-10, QGIS 3.28 to 4.x, 126 tools). CLI-Hub has `cli-anything-qgis` 1.0.0 | MCP: install the "QGIS MCP" plugin in QGIS, start its server, then `uvx --from https://github.com/nkarasiak/qgis-mcp/archive/refs/heads/main.zip qgis-mcp-server`; set `QGIS_MCP_AUTO_CONFIRM=0` | processing algorithms, styling and layouts, visual QA |
| ArcGIS Pro | Req | GUI-only (Windows) | **CLI via Bash** (ArcPy on Windows); Skip MCP on macOS | `propy.bat script.py`; CLI-Hub `arcgis-pro` 0.1.0 (third-party, Windows, live-Pro MCP bridge needs .NET 8) | `pip install git+https://github.com/Jasper0122/CLI-Anything-Arcgis-Pro.git@v0.1.0` | geoprocessing, file geodatabases, Esri-format deliveries |
| ArcGIS Online / Location Services | Fam | SaaS | Optional **Use MCP** | MCP for ArcGIS Location Services (official, beta) `https://location-services-mcp.arcgis.com/beta/mcp`; ArcGIS developer docs MCP `https://developers-mcp.arcgis.com/mcp` (no auth) | Bearer token in `${ARCGIS_TOKEN}` | geocode, routing, enrichment. Storing geocodes needs the paid "Geocode (stored)" privilege: treat results as licensed vendor data |
| ArcGIS REST / Hub, Socrata, CKAN portals | Req | SaaS/API | **Built** | `gsk portal arcgis|socrata|ckan` / `portal_*` | bundled | portal sweeps, FeatureServer/MapServer discovery, record counts, license text |
| FME, Global Mapper | Fam | GUI (FME also has `fme` CLI) | **Skip** | run saved FME workspaces headless with `fme <workspace>.fmw --<PUBLISHED_PARAM> <value>` when licensed | vendor installer | conversions the team already built in FME |
| Hootenanny | Fam | Local CLI (Docker) | **CLI via Bash** | `hoot conflate …` | per github.com/ngageoint/hootenanny install docs (verify) | reference conflation baseline |
| OSM Overpass, Nominatim | Req | SaaS/API | **Use MCP** + Bash | `openstreetmap` (cyanheads) | `npx -y @cyanheads/openstreetmap-mcp-server`; env `OSM_USER_AGENT` | tag queries, boundaries, object lookups; bulk pulls go to Geofabrik extracts, not Overpass |
| osmium-tool, osm2pgsql (flex), Imposm, pyosmium | Req | Local CLI / Library | **CLI via Bash** | `osmium extract/tags-filter/diff`, `osm2pgsql -O flex -S style.lua` | `brew install osmium-tool osm2pgsql` | PBF extracts, history, loading PostGIS |
| Osmose, OSMCha, MapRoulette | Fam | SaaS/API | **CLI via Bash** (curl, read-only) | public JSON APIs | none | QA signals, changeset review. The agent never edits OSM |
| Overture releases (S3/Azure), `overturemaps` CLI, GERS, changelog | Req | Local CLI + object store | **CLI via Bash** + `duckdb` MCP | `overturemaps download --bbox=… -f geoparquet --type=place -o out.parquet`; `overturemaps gers`, `overturemaps changelog` (2.1.1, 2026-11-10) | `pip install overturemaps` or `uvx overturemaps` | base-layer pulls pinned to a release, GERS lookups, change logs |
| Wikidata (WDQS) | Req | SaaS/API | **Use MCP** | WMDE Wikidata MCP (official) | `{"type":"http","url":"https://wd-mcp.wmcloud.org/mcp"}` | QIDs, identifiers, SPARQL place pulls |
| GeoNames, DBpedia, Who's On First | Req / Fam | SaaS/API, dumps | **CLI via Bash** | GeoNames API (`username=` param) and dumps; WOF bundles | curl | identifiers, alt names, hierarchies |
| Web pages, ToS, licenses, sitemaps | Req | Web | **Use MCP** | `fetch` (reference) | `uvx mcp-server-fetch` | read and save dated copies of terms; sitemap XML |
| schema.org JSON-LD extraction | Req | Web | **Built** | `gsk jsonld` / `jsonld_extract` | bundled | LocalBusiness facts from one page, robots.txt checked first |
| Wayback Machine + CDX API | Req | SaaS/API | **Built** | `gsk wayback snapshots|closest` / `wayback_*` | bundled | dating openings/closures, status changes |
| Common Crawl index | Req | SaaS/API | **CLI via Bash** | `curl "https://index.commoncrawl.org/<CC-MAIN-…>-index?url=…&output=json"` | none | evidence that a page existed; never copy content |
| Advanced search operators | Req | Process | Built-in web search tool | n/a | n/a | finding hidden sources, press releases |
| Playwright, Scrapy | Fam | Library / Local server | Optional **Use MCP** | `@playwright/mcp` (official Microsoft; 0.0.86) | `npx @playwright/mcp@latest --headless --isolated` | JS-rendered pages of **approved** sources only (yellow tier needs counsel sign-off first) |
| Source catalog + compliance register, license tiers, ATTRIBUTION.md | Impl (core duty) | Process | **Built** | `gsk register …`, `gsk license classify` | bundled | 7-question intake, tiers, sign-off, attribution |
| Conflation candidate pairs | Req | Library | **Built** + libraries | `gsk match` / `match_candidates`; Splink/Dedupe/RapidFuzz for full linkage | bundled; `pip install splink rapidfuzz` | blocking, pairwise scores, review queues |
| ISO 19157 audits, sample design | Req | Process | **Built** | `gsk quality sample|sample-size|score` | bundled | stratified samples, precision/recall with Wilson intervals |
| Geocoders: Pelias, Nominatim (self-hosted), Photon; libpostal | Req / Fam | Local server / Library | **CLI via Bash** | HTTP to local instance; `pypostal` | Docker images; libpostal build | bulk geocoding on our own instances only |
| Imagery via STAC (Sentinel-2 / CDSE, Landsat C2, NAIP, Planetary Computer, Earth Search) | Req | SaaS/API | Optional **Use MCP** + library | `stac-mcp` (BnJam, MIT; 6.5.0, 2026-08-07) | `uvx stac-mcp` (PyPI) | scene search by bbox/date; pystac-client in pipelines. Has PySTAC write tools: read-only use only |
| Planet | Fam | SaaS | Optional **Use MCP** | `planet-mcp` (official Planet Labs; 0.4.0, 2026-09-09, pre-1.0) | `pip install planet-mcp`; `planet auth login` | scene search. Ordering imagery costs money: confirm every order with a person |
| Google Earth Engine | Fam | SaaS | **CLI via Bash** | `earthengine` CLI, `ee` Python API | `pip install earthengine-api` | change detection at scale |
| Mapillary API v4 (images, detections, map features) | Req | SaaS/API | **CLI via Bash** | `curl "https://graph.mapillary.com/images?access_token=$MLY_TOKEN&bbox=…&fields=id,captured_at,geometry"`; `mapillary` SDK 1.0.17 | token in `MLY_TOKEN` | dated street-level evidence; CC BY-SA, so yellow tier |
| KartaView, Panoramax | Fam | SaaS/API | **CLI via Bash** | public APIs | curl | extra street-level dates |
| Git | Req | Local CLI | **CLI via Bash** | `git` | preinstalled | versioned pipelines and source snapshots |
| GitHub | Impl | SaaS | **Use MCP** | GitHub MCP (official) | `https://api.githubcopilot.com/mcp/` with `Bearer ${GITHUB_PAT}` | PRs, issues, Actions |
| Airflow | Req (or Dagster) | Local server | Optional **Use MCP** | `astro-airflow-mcp` (official Astronomer; 0.9.2, 2026-11-20) | `uvx astro-airflow-mcp --transport stdio`; env `AIRFLOW_API_URL`, `AIRFLOW_AUTH_TOKEN`, `AF_READ_ONLY=true` | DAG runs, task logs, failures |
| Dagster | Req (or Airflow) | Local server / SaaS | Optional **Use MCP** (Dagster+) / **CLI via Bash** (OSS) | Dagster+ MCP (official, beta) `https://mcp.agent.dagster.cloud/mcp`; OSS: `dg` CLI | Claude Code: `claude mcp add --transport http dagster-plus https://mcp.agent.dagster.cloud/mcp` (OAuth) | asset materializations, backfills |
| Docker | Req | Local CLI | **CLI via Bash** | `docker` | Docker Desktop | Pelias, Valhalla, Martin, Hootenanny |
| S3 (Overture, Foursquare OS Places, footprints) | Req | Object store | **CLI via Bash** | `aws s3 ls --no-sign-request s3://overturemaps-us-west-2/release/`; DuckDB `httpfs` | AWS CLI | public bucket reads; our own buckets |
| AWS API (our buckets, Athena) | Impl | SaaS | Optional **Use MCP** | `awslabs.aws-api-mcp-server` (official; 1.6.1) | `uvx awslabs.aws-api-mcp-server@latest`; env `AWS_API_MCP_PROFILE_NAME`, `READ_OPERATIONS_ONLY=true` | listing, Athena queries over releases |
| GCS | Req (S3 or GCS) | Object store | **CLI via Bash** + optional MCP | `gcloud storage ls`; `@google-cloud/storage-mcp` (official; 0.6.0) | `npx -y @google-cloud/storage-mcp` | bucket reads, versioned snapshots |
| dbt | Fam | Local CLI | Optional **Use MCP** | `dbt-mcp` (official dbt Labs; 2.10.4) | `uvx dbt-mcp`; env `DBT_PROJECT_DIR`, `DBT_PATH` | model runs, tests, lineage |
| Great Expectations, Delta Lake, Iceberg | Fam | Library | KB only | `gx`, `deltalake`, `pyiceberg`; DuckDB `delta`/`iceberg` extensions | pip | data tests, table versioning |
| Routing: Valhalla, OSRM, GraphHopper, OpenTripPlanner | Req / Fam | Local server | **CLI via Bash** | `osrm-extract/partition/customize/routed`; Valhalla HTTP `/route` | Docker images | network checks, access validation |
| Tiles: Tippecanoe, PMTiles, Martin, tileserver-gl | Req / Fam | Local CLI / server | **CLI via Bash** | `tippecanoe -o out.pmtiles -zg …`, `pmtiles show/extract`, `martin` | brew / Docker | shipping layers; checking attribution in tile metadata |
| Felt | Fam | SaaS | Optional **Use MCP** (Claude connector available) | Felt (official) `https://felt.com/mcp` | connector | share review maps |
| Risk memos, source memos, quality reports | Impl | SaaS | Optional **Use MCP** (Claude connectors available) | Atlassian Rovo (official) `https://mcp.atlassian.com/v2/mcp`; Google Drive (connected in this account); Notion `https://mcp.notion.com/mcp` | connector | memos for counsel, tickets for source intake |
| NPPES NPI registry | Req (sector registry) | SaaS/API | Optional **Use MCP** (Claude connector available) or curl | NPI Registry (Claude healthcare connector) | connector; or `curl "https://npiregistry.cms.hhs.gov/api/?version=2.1&postal_code=…"` | healthcare provider locations |
| Other US registries (FDIC, NREL AFDC, NCES, IMLS, FAA, ATF FFL, CMS), Census TIGER/Line + geocoder | Req | SaaS/API, downloads | **CLI via Bash** | curl / downloads per kb/07 | AFDC needs a free `api.data.gov` key | sector layers, boundaries |
| OpenCorporates, SEC EDGAR full-text search, Secretary of State sites | Req | SaaS/API | **CLI via Bash** | OpenCorporates API (key); `https://efts.sec.gov/LATEST/search-index?q=…` with a declared User-Agent | curl | chains, franchise locations, openings/closures |
| Placekey | Fam | SaaS/API | **CLI via Bash** | `placekey` Python library (API key) | pip | joining to Placekey-keyed vendor data |
| Commercial vendors (HERE, TomTom, Foursquare, Precisely, SafeGraph/Advan, D&B, Maxar/Vantor, Nearmap) | Req (knowledge) | SaaS | **Skip** MCP by default | vendor deliveries land in S3/Snowflake and go through the register | contract | TomTom has a Claude connector: use it only under a signed license for evaluation, never to fill our map |

## Tools that need only KB and skills (libraries, formats, standards)
GeoPandas, Shapely 2, pyproj, Rasterio, Fiona/pyogrio, PyArrow/GeoArrow, Xarray, Dask-GeoPandas, rio-tiler · Splink, Dedupe, RapidFuzz, Zingg, recordlinkage, sentence-transformers (embedding matching) · h3-py, S2 (s2sphere/s2geometry), geohash, quadkeys (mercantile), R-trees · pystac-client, earthengine-api, mapillary SDK, overturemaps · MapLibre GL, Kepler.gl, deck.gl · GeoParquet, GeoJSON (RFC 7946), GeoPackage, Shapefile, FlatGeobuf, OSM PBF, CSV/WKT, COG, KML, GML, CityGML, LAS/LAZ, GTFS/GTFS-RT, GBFS, Mapbox Vector Tile · OGC (WMS, WMTS, WFS, OGC API Features/Tiles), ISO 19111/19115/19157/19160, FGDC metadata and address standard, USPS Pub 28/CASS, NAICS, ISIC, OSM tags, Overture categories, schema.org LocalBusiness, GERS, QIDs, Plus Codes, ISO 3166.

## Core duties and knowledge items without a dedicated tool
Core items from `role-profile.md` that are methods, standards or law rather than software. The tools they lean on are listed; the substance lives in the KB file named.

| Core item | Tools used | KB |
|---|---|---|
| Negotiate and manage licenses with vendors, government agencies and partners; deal terms; licensed-data budget | `gsk register` (deal rows, sign-off), `fetch` (dated copies of terms), memo connectors (Atlassian/Drive/Notion). Negotiation and signature are people's work | 08 (Deal checklist), 15 |
| First-party programs (owner claim/edit, partner API, brand feeds, field collection) | `gsk quality sample` (field targets), `gsk jsonld` (check a partner's schema.org output), `postgres` | 08 |
| Regulatory records (inspections, liquor/tobacco/business licences, permits), EU portal, statistics offices | `gsk portal arcgis|socrata|ckan` (data.europa.eu is CKAN-style), `fetch` | 08, 12 |
| Corporate and chain data (SoS, OpenCorporates, FDD Item 20, SEC) | OpenCorporates/EDGAR row (curl), `fetch` for FDD PDFs | 08 |
| Open layers: Natural Earth, geoBoundaries, HIFLD, WOF | downloads via curl/`aws s3`, `ogr2ogr`, `duckdb` | 07 |
| Attribute-by-region source precedence and confidence | `postgres` (rules table), `gsk quality score` (per-source accuracy that sets the order) | 10 |
| Monthly quality scorecards | `gsk quality sample|score`, `duckdb`/`postgres`, dbt tests | 11 |
| Dating facts, triangulation, documentation discipline | `gsk wayback`, `fetch`, Common Crawl row, `gsk register` | 12 |
| How Google and Apple build maps and where they are weak | none (their MCPs are skipped, see Skipped); manual lookups only where terms allow | 07, 15 |
| Training engineers and contractors on collection rules | `gsk register list`, `gsk license classify` (worked examples) | 15, 12 |
| Datum shifts, GCJ-02 / BD-09 | `projinfo`, `cs2cs` (GCJ-02 is not in EPSG/PROJ; `eviltransform` library) | 01 |
| Trap streets and paper towns | none: detected by provenance checks in conflation | 12, 15 |
| Copyright (Feist), EU/UK database right, ToS/API terms, CFAA/Van Buren, hiQ, Meta v. Bright Data, DMCA 1201, Ryanair, GDPR/CCPA, national mapping law (China, Korea, India, disputed borders), trademarks | `gsk license classify`, `gsk register` (intake answers, region flags CN/KR/IN), `fetch` for terms; the rest is KB and counsel | 15 |

## Tools that are GUI-only
- **QGIS desktop**: `qgis_process` for headless algorithms; `nkarasiak/qgis-mcp` when a person has QGIS open and wants the agent to drive it.
- **ArcGIS Pro**: ArcPy scripts via `propy.bat` on Windows; the CLI-Hub `arcgis-pro` harness is v0.1.0 from a single contributor, so try it on a copy of the project first.
- **JOSM, iD**: no automation. The agent never edits OpenStreetMap; imports and organised edits follow the OSMF guidelines and are done by people.
- **Global Mapper, FME Workbench**: Skip; use GDAL/OGR equivalents (kb/02).
- **Overpass Turbo**: replaced by the `openstreetmap` MCP raw query tool or `curl https://overpass-api.de/api/interpreter --data-urlencode data@query.overpassql`.

## Built
| Kit | Fills gap | Tools |
|---|---|---|
| `mcp/geo-sourcing-kit` (`gsk`, `gsk-mcp`) | No maintained MCP covers any of these, and each is a Core duty: license string to risk tier (ODbL/CC/NC/OGL…), the source compliance register with the JD's 7 intake questions and sign-off rules, ATTRIBUTION.md generation, Wayback CDX dating with status-change detection, ArcGIS REST / Socrata / CKAN metadata sweeps with request caps, robots-aware JSON-LD LocalBusiness extraction, spatially blocked candidate matching, ISO 19157 audit sampling and scoring with Wilson intervals | `license_classify`, `register_add/list/check/attribution/sign_off`, `wayback_snapshots/closest`, `portal_arcgis/socrata/ckan`, `jsonld_extract`, `match_candidates`, `quality_sample`, `quality_sample_size`, `quality_score` |

Install: `pipx install ./mcp/geo-sourcing-kit` (or `pip install -e mcp/geo-sourcing-kit`), then `gsk --help`.

## Skipped
- **Community Wayback servers**: `Mearman/mcp-wayback-machine` (most complete, but licensed CC BY-NC-SA 4.0, which is red tier for a commercial team), `mcp-server-wayback` and `wayback-mcp` (small, one maintainer). `gsk wayback` covers CDX and closest-snapshot lookups.
- **`gdal-mcp`** (JordanGunn/Wayfinder-Foundry, last release 2026-02): a dozen GDAL operations behind a justification middleware. ogr2ogr/gdalwarp via Bash do more with less friction.
- **Community PostGIS servers** (`receptopalak/postgis-mcp`, `mcp-postgis`, `postgis_yukon_mcp`): few users; PostGIS is plain SQL through the Toolbox server.
- **Overture MCPs** (`placeroot`, `srivinod1/overture-mcp-server`, `thatapicompany/overture-maps-mcp`): community, low adoption, and they hide the release version. The official `overturemaps` CLI plus DuckDB pin the release, which provenance requires.
- **Other OSM servers** (`jagan-shanmugam/open-streetmap-mcp`, last push 2025-07; `wiseman/osm-mcp`, 2025-03; `GRABOSM/osm-mcp`): stale or less careful about Nominatim and Overpass usage policies.
- **`cyanheads/wikidata-mcp-server`**: good (up to 4,000 SPARQL rows per call); kept in `.mcp.optional.json` for large SPARQL pulls, but WMDE's server is official.
- **Earth Engine MCPs** (Dhenenjay, cameronking4): community, need a service-account private key in env. Use the `ee` API.
- **Mapillary MCPs**: none maintained; hosted third-party proxies want our token. curl the Graph API.
- **OpenCorporates and SEC EDGAR MCPs** (`Gonzih/mcp-opencorporates`, `stefanoamorelli/sec-edgar-mcp`, AGPL-3.0): community wrappers over simple REST APIs; curl is enough.
- **Google Maps, Apple MapKit, Yelp, Mapbox search/geocoding MCPs (incl. the Mapbox and Google connectors)**: red or yellow tier for building our map. Their terms limit caching and ban building competing datasets; facts from them must not enter the map.
- **CARTO, GIS Cloud connectors**: not in the JD; Felt covers shared review maps.
- **`Snowflake-Labs/mcp`**: deprecated and archived (May 2026) in favour of Snowflake's managed server.

## Sources
- MCP registry search (connectors) run 2026-12-10: BigQuery, Snowflake, MotherDuck, Felt, TomTom, Mapbox, Atlassian, Notion, Google Drive, Supabase, Dagster+, AWS, NPI Registry.
- MotherDuck/DuckDB MCP: https://github.com/motherduckdb/mcp-server-motherduck
- MCP Toolbox for Databases: https://github.com/googleapis/mcp-toolbox (prebuilt configs in `internal/prebuiltconfigs/tools/`)
- Postgres MCP Pro: https://github.com/crystaldba/postgres-mcp
- BigQuery remote MCP: https://docs.cloud.google.com/bigquery/docs/use-bigquery-mcp
- Databricks managed MCP: https://docs.databricks.com/aws/en/agents/mcp-tools/databricks-sql
- Fetch server: https://github.com/modelcontextprotocol/servers/tree/main/src/fetch
- OpenStreetMap MCP: https://github.com/cyanheads/openstreetmap-mcp-server
- Wikidata MCP: https://github.com/wmde/WikidataMCP and https://www.wikidata.org/wiki/Wikidata:MCP
- GitHub MCP: https://github.com/github/github-mcp-server (docs/remote-server.md)
- QGIS MCP: https://github.com/nkarasiak/qgis-mcp ; CLI-Hub: https://github.com/HKUDS/CLI-Anything (`public_registry.json`, `QGIS/agent-harness`)
- Esri: https://developers.arcgis.com/ai/mcp-arcgis-location-services/ and https://developers.arcgis.com/ai/arcgis-agentic-developer-toolkit/mcp-server/
- STAC MCP: https://github.com/BnJam/stac-mcp ; Planet MCP: https://github.com/planetlabs/planet-mcp
- Airflow: https://github.com/astronomer/agents/tree/main/astro-airflow-mcp ; Dagster+: https://dagster.io/docs/guides/labs/dagster-mcp ; dbt: https://docs.getdbt.com/docs/dbt-ai/setup-local-mcp
- AWS API MCP: https://github.com/awslabs/mcp/tree/main/src/aws-api-mcp-server ; GCS: https://github.com/googleapis/gcloud-mcp
- Playwright MCP: https://github.com/microsoft/playwright-mcp
- Overture CLI: https://github.com/OvertureMaps/overturemaps-py
- Wayback MCP license: https://github.com/Mearman/mcp-wayback-machine (LICENSE)
- Claude Code env expansion in `.mcp.json`: https://code.claude.com/docs/en/mcp
