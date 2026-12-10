# Acceptance: Geospatial Data Sourcing Lead (Magellan)

Tasks taken from the target JD's responsibilities (T) and its hiring process. Each is traced to the skills, KB files and tools that cover it. Tool names: `gsk-mcp.*` / `gsk …` = the built kit; `duckdb`, `postgres`, `fetch`, `openstreetmap`, `wikidata`, `github` = default MCP servers in `.mcp.json`; optional servers are in `.mcp.optional.json`; CLI tools run via Bash (`tools/tool-map.md`).

| # | Task from the JD | Skill | KB | Tools | Covered? |
|---|---|---|---|---|---|
| 1 | Build and maintain the global source catalog (coverage, freshness, cadence, schema, license, cost, legal risk); find authoritative and hidden sources country by country: mapping agencies, parcels, corporate registries, health and liquor licensing, permits, transit, tourism boards (T, Source discovery) | source-discovery-sweep | 08, 07, 01 | `gsk-mcp.portal_ckan/portal_socrata/portal_arcgis`, `license_classify`, `register_add`, `match_candidates`; `fetch`; `wikidata.execute_sparql`; curl (Hub search, EDGAR, OpenCorporates, NPPES) | Partly: procedures and endpoints are US/EU-heavy; other countries use the "non-US equivalents" pattern only, with no per-country source lists or local-language search. OpenCorporates and data.gov API keys are not provisioned |
| 2 | Negotiate and manage data licenses with agencies, vendors (HERE, TomTom, Foursquare, SafeGraph/Advan, Precisely, D&B) and direct partners (chains, franchises, hotels, EV networks) (T) | vendor-and-partner-data-deals, license-and-tos-review | 08 (Deal checklist), 07 (vendor table), 15 | `gsk-mcp.quality_score`, `register_add/check/sign_off`; `fetch`; Atlassian/Drive/Notion connectors for memos | Partly: the agent proves the gap, fills the deal checklist, drafts redlines and the counsel memo; contacting vendors, negotiating, budget and signing are people's work. No vendor samples or accounts in the build environment |
| 3 | Design first-party data programs: owner claim/edit flows, partner submission API, multi-location brand feeds, targeted field collection (T) | vendor-and-partner-data-deals | 08 (First-party programs), 11, 09, 15 (privacy) | `gsk-mcp.quality_sample` (target low-scoring strata), `register_add` | Partly: design, schema (schema.org `LocalBusiness` with dated status) and verification rules only; no claim app or partner API is built, and field collection needs people |
| 4 | Start from open base layers, Overture model: pull Overture and OSM for an area, pinned to a release or extract date (T, The role) | base-layer-extract | 06, 05, 02, 03 | `overturemaps download/releases`, `duckdb.execute_query`, `osmium`, `osm2pgsql`, `openstreetmap` MCP, `gsk-mcp.register_*` | Yes |
| 5 | Add imagery-derived and government-derived features (footprints, construction, signage) to the map (T, The role; "create map data from raw sources") | base-layer-extract, change-detection-and-confidence, source-intake-review | 13, 07, 02, 04 | `stac-mcp` (optional), `pystac-client`, `earthengine`, Mapillary Graph API via curl, `gdalwarp`, Rasterio, `qgis_process` | Partly: KB covers licensed imagery, tracing rights and detection libraries (torchgeo, segment-geospatial), but no skill runs feature extraction end to end and no model or GPU is set up. Tracing is done by people in QGIS/JOSM |
| 6 | Design conflation that merges duplicates across sources into one canonical entity with a stable, GERS-style ID (T, Conflation) | conflation-and-entity-resolution | 10, 06, 03, 09 | `gsk-mcp.match_candidates`, `quality_score`; Splink, RapidFuzz; `duckdb`, `postgres.execute_sql`; `hoot conflate` | Yes. Pair labels (~200 per run) need a person |
| 7 | Set source precedence by attribute and region (permit for address, brand feed for hours, imagery for footprint) (T) | source-precedence-rules | 10 (steps 6, 7), 14, 11 | `gsk-mcp.register_list`, `quality_score`; `postgres.execute_sql`; `dbt seed/test` | Yes |
| 8 | Define and measure quality against ISO 19157 (completeness, positional, attribute, temporal, logical consistency); publish monthly scorecards by region and category (T) | quality-audit-and-scorecard | 11, 03, 14 (routing snap checks) | `gsk-mcp.quality_sample_size/quality_sample/quality_score`; `postgres`, `duckdb`; `dbt test`; OSRM/Valhalla `/nearest` via Docker | Partly: measures, SQL and scorecard layout are covered; publishing to a shared space is a person's step; routing-based misplacement checks are KB-only (no skill invokes them) |
| 9 | Run ground-truth programs: stratified sample audits, field, phone and web verification, head-to-head comparisons against competing maps where terms allow (T) | quality-audit-and-scorecard, place-status-investigation | 11, 12, 15 | `gsk-mcp.quality_sample`, `jsonld_extract`, `wayback_snapshots`, `quality_score`; H3 recall cells in `duckdb` | Partly: sample design, web checks and scoring by the agent; field visits and phone calls need people; Google/Apple head-to-head only as manual lookups after counsel signs off |
| 10 | Detect closures, openings, relocations and rebrands faster than competitors; combine permits, license lapses, web/social activity, review velocity and imagery change into a per-place confidence score (T) | change-detection-and-confidence, place-status-investigation | 12, 06 (changelog), 13, 08 | `overturemaps changelog`, `gsk-mcp.wayback_snapshots/jsonld_extract/quality_score`; `duckdb`; `postgres`; `pystac-client`; Mapillary API | Partly: signal weights are starting priors until refit on audits; social activity has no approved tool, and review velocity is usable only from official APIs under their terms (yellow), never in the base map |
| 11 | Write and maintain Python/SQL ingestion pipelines that pull, normalize, geocode, dedupe and version each source on its cadence, with provenance for every attribute (source, version, time, license, attribution duty) (T, Pipelines) | source-ingestion-pipeline, conflation-and-entity-resolution | 14, 02, 04, 01, 09, 10 | `gsk-mcp.register_check/match_candidates`; `ogr2ogr`, `projinfo`; `postgres`, `duckdb`; `github`; Dagster+/Airflow, dbt, AWS/GCS MCPs (optional); Docker | Partly: procedures, commands and the release-gate query are complete, but no self-hosted Pelias/Nominatim, scheduler or bucket is provisioned; deploying to a shared scheduler needs a person |
| 12 | Normalize schemas and taxonomies: map source categories to our category system, NAICS, OSM tags and Overture categories (T) | category-taxonomy-mapping | 09, 06, 05 | `duckdb.execute_query`, `wikidata.execute_sparql/get_statements`, `fetch`; `git` | Yes. Our own taxonomy file comes from its owner; new codes need their approval |
| 13 | Own the source compliance register; review ToS, licenses and data-protection impact before a source enters the map; escalate edge cases to counsel with a written risk memo (T, Legal) | source-intake-review, license-and-tos-review | 15, 08, 06 (per-record licenses) | `gsk-mcp.license_classify`, `register_add/check/sign_off`, `wayback_snapshots`; `fetch` | Yes. Counsel review and sign-off are human; the agent never signs for anyone |
| 14 | Meet attribution, share-alike and other license obligations in the product, tiles and APIs (T) | attribution-and-license-obligations | 15, 05, 06, 14 | `gsk-mcp.register_attribution/register_check`; `postgres` (release gate); `tippecanoe -A`, `pmtiles show` | Partly: every surface is checked and ATTRIBUTION.md generated, but the ODbL strategy (collective vs derivative database) is leadership's decision; until made, ODbL layers stay separate |
| 15 | Train engineers and contractors on what may and may not be collected, scraped, traced or copied (T) | collection-rules-briefing | 15, 12, 13, 05 | `gsk-mcp.register_list`, `license_classify`; `fetch` | Yes. A person delivers the session and records attendance |
| 16 | Take-home work sample: for a small city and three sources, conflate them, report quality, and write a one-page legal-risk note on two more candidate sources (hiring step 2) | base-layer-extract, source-ingestion-pipeline, conflation-and-entity-resolution, quality-audit-and-scorecard, source-intake-review, license-and-tos-review | 10 (work-sample rule), 11 (one-page quality report), 15 (risk memo), 06, 05, 02 | `overturemaps`, `osmium`, `ogr2ogr`; `gsk-mcp.match_candidates`, `quality_sample/quality_score`, `license_classify`, `register_add/check`; Splink; `duckdb`; `fetch` | Partly: conflation, entities, xwalk, provenance and the legal note are fully covered; the quality report's ground truth is limited to web checks and human-labelled pairs unless a person does field or phone verification |
| 17 | Sleuthing session (60 min, live): find the current status of ten places with messy histories and show sources (hiring step 3) | place-status-investigation | 12 (Sleuthing a place, Evidence log), 08, 07, 13 | `gsk-mcp.wayback_snapshots/wayback_closest/jsonld_extract`; `fetch`; `openstreetmap`; `duckdb`; `postgres`; `wikidata`; curl (headers, Common Crawl, NPPES, Mapillary); web search | Yes, within ~6 min per place. Mapillary needs `MLY_TOKEN`; phone calls are left to a person; places needing paid registries stay "unverified" |
| 18 | Licensing review (45 min): walk through a real license and a real ToS and say what we can and cannot do with the data (hiring step 4) | license-and-tos-review | 15 (can/cannot table, risk memo), 05 (ODbL), 06, 13 | `fetch`, `gsk-mcp.license_classify`, `wayback_snapshots` | Yes. Marked as a working briefing, not legal advice |

## Core items coverage
Every Core item in `role-profile.md`. "Tool map" names the row or server in `tools/tool-map.md`.

| Core item | KB | Tool map | Task # |
|---|---|---|---|
| Find, evaluate and catalog sources (coverage, freshness, cadence, schema, license, cost, risk) | 08, 07 | Built: ArcGIS REST/Hub, Socrata, CKAN (`gsk portal`); catalog + register (`gsk register`) | 1 |
| Negotiate and manage licenses and partnerships | 08, 15 | Built: `gsk register`; memos via Atlassian/Drive/Notion | 2 |
| Understand licenses and contracts; work with legal, finance, compliance | 15, 08 | Built: `gsk license classify`; `fetch` | 2, 13, 18 |
| Engage government agencies as data suppliers | 08, 07 | US registries row (curl); `fetch` | 1, 2 |
| First-party programs (claim/edit, partner API, brand feeds, field collection) | 08 | Built: `gsk quality sample` (field targeting) | 3 |
| Contract terms and deal structure (storage, display, derivatives, resale, term, purge) | 08, 15 | Built: `gsk register`; `fetch` | 2 |
| Conflate multiple sources into canonical layers | 10 | Built: `gsk match`; Splink/RapidFuzz (libraries); Hootenanny | 6, 16 |
| Entity resolution, dedupe, blocking, Fellegi-Sunter | 10 | Built: `gsk match`; Splink, Dedupe (libraries) | 6, 11 |
| Stable entity IDs (GERS-style) and ID lifecycle | 10, 06 | `postgres` (Toolbox); Overture CLI (`overturemaps gers`) | 6, 10 |
| Attribute-by-region source precedence and confidence | 10 | `postgres`; dbt (optional MCP); Built: `gsk quality score` | 7 |
| Define and measure quality (ISO 19157, scorecards) | 11 | Built: `gsk quality`; dbt | 8 |
| Ground truth: stratified audits, field/phone/web, human validators | 11 | Built: `gsk quality sample`, `gsk jsonld`, `gsk wayback` | 9 |
| Sampling design and precision/recall reporting | 11 | Built: `gsk quality sample-size/sample/score` | 8, 9, 16 |
| Freshness: openings, closures, relocations, rebrands | 12 | Built: `gsk wayback`; Overture CLI `changelog`; `duckdb` | 10, 17 |
| Create map data from raw sources (imagery, government, web) | 13, 12, 07 | STAC (`stac-mcp`), Earth Engine, Mapillary rows; Built: `gsk jsonld` | 5 |
| Ingestion pipelines (pull, normalize, geocode, dedupe, version) | 14 | GDAL/OGR; Airflow/Dagster; Docker; S3/GCS; Git | 11 |
| Schema and taxonomy normalization | 09 | `duckdb`; `wikidata` | 12 |
| Per-attribute provenance and lineage | 14 | `postgres` (release gate) | 11, 14 |
| Own the compliance register; ToS/license review; risk memos | 15, 08 | Built: `gsk register`, `gsk license`; `fetch` | 13 |
| Attribution and share-alike in product, tiles, APIs | 15, 05, 06, 14 | Built: `gsk register attribution`; Tippecanoe/PMTiles row | 14 |
| Train engineers and contractors on collection rules | 15, 12 | Built: `gsk register list`, `gsk license classify` | 15 |
| Data-market and vendor research | 07 | Commercial vendors row (Skip MCP; deliveries via S3/Snowflake) | 2 |
| How Google and Apple build maps; where they are weak | 07 | Skipped: Google/Apple/Yelp/Mapbox MCPs (red/yellow) | 2, 9 |
| Written memos, quality reports, licensing briefs | 15, 11, 08 | Risk memos row (Atlassian, Drive, Notion) | 13, 16, 18 |
| Shipped a multi-source dataset with measured quality | 11 | Built: `gsk quality score` | 16 |
| Python | 04 | Libraries list; Bash | 11, 6 |
| SQL | 03 | `duckdb`, `postgres` | 6, 11 |
| PostgreSQL + PostGIS | 03 | `postgres` = MCP Toolbox prebuilt (default); Postgres MCP Pro (optional) | 6, 7, 11 |
| DuckDB with spatial | 03 | `duckdb` = mcp-server-motherduck | 4, 12 |
| QGIS, ArcGIS Pro | 02 | QGIS: `qgis_process`, `nkarasiak/qgis-mcp`; ArcGIS Pro: ArcPy `propy.bat` (Windows) | 5, 11 |
| GDAL/OGR, PROJ | 02, 01 | GDAL/OGR, PROJ row (CLI via Bash) | 4, 11 |
| GeoPandas, Shapely, pyproj, Rasterio, Fiona, PyArrow | 04 | Libraries list | 5, 11 |
| Formats (GeoParquet, GeoJSON, GeoPackage, Shapefile, FlatGeobuf, PBF, CSV/WKT, COG) | 02 | Libraries/formats list; GDAL | 4, 11 |
| OSM tooling (JOSM, iD, Overpass/Turbo, osmium, osm2pgsql, pyosmium) | 05 | `openstreetmap` MCP; osmium/osm2pgsql row; JOSM/iD GUI-only | 4, 17 |
| Overture releases, overturemaps CLI, GERS, changelogs | 06 | Overture row (CLI + `duckdb`) | 4, 10 |
| libpostal; Pelias or Nominatim; OpenAddresses | 09, 07 | Geocoders row (self-hosted, CLI via Bash) | 11 |
| H3 and S2 | 03 | Libraries list (h3-py, s2); DuckDB `h3` extension | 6, 9 |
| Splink or Dedupe, RapidFuzz, embedding matching | 10 | Built: `gsk match` + libraries | 6, 16 |
| Valhalla or OSRM | 14 | Routing row (Docker) | 8 |
| Tippecanoe, PMTiles, MapLibre GL, Kepler.gl | 14 | Tiles row; libraries list | 14 |
| Sentinel-2, Landsat, NAIP, STAC | 13 | `stac-mcp` (optional); pystac-client | 5, 10 |
| Mapillary API and detections | 13 | Mapillary row (curl, `MLY_TOKEN`) | 5, 10, 17 |
| Wikidata Query Service, GeoNames | 07 | `wikidata` (WMDE MCP); GeoNames row (curl) | 1, 12, 17 |
| Web research (operators, Wayback CDX, Common Crawl, JSON-LD, sitemaps) | 12 | Built: `gsk wayback`, `gsk jsonld`; Common Crawl row; `fetch`; web search | 10, 17 |
| Git, Airflow or Dagster, Docker, S3 or GCS | 14 | Git, Airflow, Dagster, Docker, S3, GCS rows | 11 |
| Datums and CRSs, EPSG, Web Mercator, datum-shift sizes | 01 | GDAL/OGR, PROJ row (`projinfo`, `cs2cs`) | 11, 5 |
| GCJ-02 and BD-09 | 01 | KB only (`eviltransform` library in kb/01; not in EPSG/PROJ) | 11 |
| OGC: WMS, WMTS, WFS, OGC API, GeoPackage, GML, KML, CityGML | 01, 02 | Standards list; GDAL drivers | 1, 11 |
| ISO/TC 211 (19115, 19157, 19111, 19160); FGDC metadata; TIGER/Line | 01, 08, 11, 09 | Standards list; US registries row (TIGER) | 1, 8, 11 |
| GeoJSON, GeoParquet, STAC, COG, MVT spec, GTFS/GTFS-RT, GBFS | 02, 13, 14, 12 | Formats list; Tiles row | 4, 5, 10, 14 |
| Address standards (FGDC address, USPS Pub 28) | 09 | Standards list | 11 |
| Classifications (NAICS, ISIC, OSM tags, Overture, schema.org) | 09 | `wikidata`; `duckdb` | 12 |
| Identifiers (GERS, OSM IDs, QIDs, GeoNames IDs, Placekey, Plus Codes, ISO 3166) | 09 | `wikidata`; Placekey row | 6, 12 |
| Overture themes, monthly releases, per-theme licenses | 06 | Overture row | 4, 14 |
| OSM governance (OSMF, ODbL, guidelines) | 05 | `openstreetmap` MCP (returns ODbL attribution); JOSM/iD GUI-only note | 4, 14, 15 |
| Open layers (MS/Google buildings, FSQ OS Places, OpenAddresses, Natural Earth, geoBoundaries, WOF, HIFLD) | 07 | S3 row; GeoNames/DBpedia/WOF row | 1, 4, 16 |
| Commercial vendors and what each does best | 07 | Commercial vendors row | 2 |
| Portal sweeps (data.gov, ArcGIS Hub, Socrata, EU portal, statistics offices, FeatureServer/MapServer) | 08 | Built: `gsk portal arcgis/socrata/ckan` | 1 |
| Regulatory records (inspections, liquor/tobacco/business licenses, permits, boards) | 08, 12 | Built: `gsk portal` | 1, 10, 17 |
| US sector registries and non-US equivalents | 07 | NPPES row (connector or curl); Other US registries row | 1, 17 |
| Corporate and chain data (SoS, OpenCorporates, FDDs, SEC, press releases) | 08 | OpenCorporates/EDGAR/SoS row | 1, 3, 17 |
| Dating facts and cross-source triangulation | 12 | Built: `gsk wayback` | 10, 17 |
| Imagery interpretation and change between dates | 13, 12 | STAC, Mapillary, Earth Engine rows | 5, 10 |
| Trap streets and paper towns | 12, 15 | KB only | 6, 15 |
| Documentation discipline (source, date, method, license) | 12 | Built: `gsk register`; `fetch` (dated copies) | 13, 17 |
| Copyright in facts and maps; EU/UK database right | 15 | Built: `gsk license classify` | 13, 18 |
| ToS and API terms (Google, Apple MapKit, Yelp): caching, competing-product bans | 15 | Skipped list (Google/Apple/Yelp MCPs); `fetch` | 9, 13, 18 |
| CFAA/Van Buren, hiQ, Meta v. Bright Data, trespass, DMCA 1201, Ryanair | 15 | KB only; Playwright row (approved sources only) | 15, 18 |
| Open licenses (ODbL, CC BY/BY-SA, CC0, CDLA-P-2.0, OGL UK/Canada, NC) | 15, 05, 06 | Built: `gsk license classify` | 14, 18 |
| Privacy (GDPR Art. 14, UK GDPR, CCPA/CPRA; sole traders, faces, plates) | 15 | Built: `gsk register` (personal-data intake question) | 3, 13, 15 |
| National mapping law (China, Korea, India, disputed borders) | 15, 01 | Built: `gsk register` (region flags CN/KR/IN) | 13 |
| Trademarks on maps | 15 | KB only | 14 |
| Source risk tiers and 7-question intake | 15, 08 | Built: `gsk register`, `gsk license classify` | 13, 16 |
| Degree in a geospatial field (coursework topics) | 01 (projections, datums, CRSs), 03, 11 (statistics), 13 (remote sensing) | n/a | n/a (hiring filter; topics used in 5, 8, 11) |
| 5+ years in the field | none | n/a | n/a (hiring filter; cannot be met by a bundle) |

## Gaps
- **ArcGIS Pro is GUI-only and licensed (Windows)**: ArcPy via `propy.bat` and the CLI-Hub `arcgis-pro` 0.1.0 harness are documented but untested here (no Windows/Pro license in the build environment). Fix: run the kb/02 ArcPy snippets once on a licensed Windows machine and record the result; until then default to GDAL and `qgis_process`.
- **Field collection and phone verification need people**: audits, ground truth and the take-home's quality report rely on field visits and calls the agent cannot make. Fix: a contractor or validator pool with the kb/11 protocols, the `gsk quality sample` template as their work list, and a review queue the agent scores with `gsk quality score`.
- **Counsel review and sign-off**: the agent drafts memos and can/cannot tables but cannot give legal opinions, contact counsel or sign yellow sources. Fix: retain IP/data-licensing counsel (a leadership decision in the JD appendix) and book a standing review slot per yellow source.
- **Leadership decisions are only prepared**: ODbL strategy, licensed-data budget and counsel retention. Fix: a decision memo template in `sources/memos/` that `attribution-and-license-obligations` and `vendor-and-partner-data-deals` fill, with leadership as the named approver.
- **Paid vendor data access**: no HERE, TomTom, Foursquare, Advan, Precisely, D&B, Planet or Vantor samples or accounts, so vendor evaluation and head-to-head value tests are paper exercises. Fix: signed evaluation licenses per vendor, deliveries landing in S3/Snowflake and registered via `gsk register add --method partner-feed`.
- **No live test against real accounts or services**: the `gsk` portal and Wayback commands were checked by hand with single requests; `jsonld` against a live site, Mapillary (`MLY_TOKEN`), OpenCorporates, data.gov keys, Planet, BigQuery, Snowflake, Databricks, Dagster+/Airflow and the Postgres role `gsl_agent_ro` were not exercised. Fix: run `setup.sh`, then the smoke steps in `mcp/geo-sourcing-kit/TEST.md` plus one read-only call per configured server on a workstation with credentials.
- **No provisioned infrastructure**: no self-hosted Pelias/Nominatim, OSRM/Valhalla, scheduler, PostGIS instance or bucket. Fix: a `docker compose` stack (PostGIS, Pelias or Nominatim, Valhalla, Martin) and a starter Dagster project, added as a later bundle task.
- **Imagery feature extraction**: no skill or tool runs object detection or footprint extraction end to end (task 5). Fix: add an `imagery-feature-extraction` skill (STAC search, licensed tiles, torchgeo or segment-geospatial, human review of low-confidence detections) and a GPU environment.
- **Non-US source discovery**: country registries beyond the US/UK/EU pattern and local-language search are thin (task 1); the JD lists a second language as nice-to-have. Fix: per-country source packs (registry, portal, mapping-law notes) added to kb/08 as countries come into scope.
- **Social and review-velocity signals** (task 10): no lawful, approved tool. Fix: register official review/social APIs as yellow sources with counsel sign-off, keep them as confidence signals only, never base-map content.
- **Routing used only for QA in KB** (Core: Valhalla or OSRM): no skill calls it. Fix: add the kb/14 `/nearest` snap check (> 50 m flags) as a step in `quality-audit-and-scorecard` once a routing container is provisioned.
