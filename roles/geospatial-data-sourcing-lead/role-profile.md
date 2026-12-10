# Role profile: Geospatial Data Sourcing Lead (Digital Cartographer)

_Source: the target posting (internal JD "Geospatial Data Sourcing Lead (Digital Cartographer)", Maps / Data Platform, dated 2026-12-10, including its internal legal appendix) plus 8 comparison postings for map/places data sourcing, licensing and conflation roles, found by web search on 2026-12-10. Tiering follows the jd-to-agent spec: the target counts as "required" for everything it lists in its responsibilities, Required tools column, "must have" standards, OSINT tradecraft, legal expertise and required experience; its "Familiarity" column and "Nice to have" list count as preferred._

## Postings used
| Code | Title | Company | URL | Date | How read |
|---|---|---|---|---|---|
| T | Geospatial Data Sourcing Lead (Digital Cartographer) | target (internal) | internal JD, not published | 2026-12-10 | full text |
| RAD | Director of Maps Data and Partnerships | Radar | https://simplify.jobs/p/081d8c13-ae78-4e28-85d7-79259e60ce76/Director-of-Maps-Data-and-Partnerships | posted 2024-11-09, marked inactive; seen 2026-12-10 | full text |
| HERE | Data Acquisition Manager (Japan, remote/hybrid) | HERE Technologies | https://www.builtinnyc.com/job/data-acquisition-manager/9882102 | removed 2026-07-28; seen 2026-12-10 | full text |
| AL | Senior Maps Data Licensing Manager (Cupertino / Culver City) | Apple | https://www.themuse.com/jobs/apple/senior-maps-data-licensing-manager (also careers.swe.org/job/senior-maps-data-licensing-manager/80990215; jobs.apple.com role 200607634, now closed) | Cupertino listing posted 2025-11-10; seen 2026-12-10 | search-engine summaries only (pages return 403 or closed) |
| AP | Places Data and ML Director | Apple | https://jobs.anitab.org/companies/apple/jobs/91384345-places-data-and-ml-director (Apple role 200679879-0836) | posted 2026-08-27; seen 2026-12-10 | full text |
| MPM | Senior Product Manager, POIs & Addresses | Mapbox | https://www.builtinsf.com/job/product/senior-product-manager-pois-addresses/8726 | date not shown, now 404; seen 2026-12-10 | search-engine summaries only |
| MDE | Senior Data Engineer, Geodata | Mapbox | https://wellfound.com/jobs/957999-senior-data-engineer-geodata | about 557 days old per aggregator (around mid-2025); seen 2026-12-10 | search-engine summaries only |
| TT | Specialist I, Geospatial Data Operations (country versions: Japan, Denmark, Finland, Sydney) | TomTom | https://jobs.eu.lever.co/tomtom/3489811e-a6d2-404c-8eb5-2d83bbb1653a (+ jobs.spacetalent.org/companies/tomtom/jobs/62365570, 48426749, 48789435) | closed; seen 2026-12-10 | search-engine summaries only |
| RV | Senior Geospatial Data Science Engineer | Rivian and Volkswagen Group Technologies | https://freehire.me/jobs/senior-geospatial-data-science-engineer-rivian-and-volkswagen-group-technologies-meadorcg | posted 2026-12-04, closed 2026-12-10 | full text |

Looked at and left out: TSMG "Mapping City/Country Expert" (contract, 1 to 3 years, transit QA), Mapbox "RAVE I" Data Enrichment and Map Quality roles (entry-level OSM editing and annotation), TomTom "Geospatial Data Engineer" Lodz (map specifications, no sourcing), Apple "Partnership Strategy and Licensing Manager, Apple Maps" (closed, no text). No live Meta, Microsoft, Amazon, Esri, Foursquare, Uber, Lyft or Google posting for this kind of role could be found or read; many relevant postings from 2025 to 2026 are closed.

**Role reading:** a senior, hands-on individual-contributor lead who owns the place-data supply chain end to end: finds and vets sources, decides whether each one is lawful and worth paying for, negotiates and manages the licenses, then personally builds the pipelines that ingest, normalize, conflate and quality-score them into one map with stable IDs, and keeps it current. The comparison postings split the job in two: five are sourcing, licensing and partnership roles (RAD, HERE, AL, MPM, TT) and three are data engineering or ML roles on places data (AP, MDE, RV). No comparison posting combines both, and none asks for the target's OSINT tradecraft or legal depth. This is not a disagreement about what the role is. The target posting is explicit that it wants the hybrid, so the bundle follows the target and uses the comparisons to weight the sourcing/licensing half (majority of postings) and the conflation/pipeline half (all engineering postings) equally. Legal work is first-line spotting and briefing counsel, not giving legal opinions. Seniority: the target asks for 6+ years (3+ in sourcing, licensing or conflation); the others range from 2+ (TT) to 15+ (AP), with most at 5 to 10+.

## Frequency table and tiers
Count = number of the 9 postings that name the item. Core = required in T, or in at least 5 of 9. Supporting = in 2+ postings or required somewhere. Edge = one posting, preferred only.

### Duties and domain capabilities
| Item | Count | Which | Tier | KB |
|---|---|---|---|---|
| Find, evaluate and catalog new data sources (coverage, freshness, cadence, schema, license, cost, risk) | 5 | T, RAD, HERE, MPM, TT | Core | 08, 07 |
| Negotiate and manage data licenses and partnerships (vendors, government, brands, partners) | 6 | T, RAD, HERE, AL, MPM, TT | Core | 08, 15 |
| Understand data licenses and contracts; work with legal, finance and compliance | 5 | T, HERE, AL, TT, RAD | Core | 15, 08 |
| Engage government agencies and local authorities as data suppliers | 4 | T, HERE, TT, RAD | Core | 08, 07 |
| First-party data programs and partner data integration (claim/edit, partner submission API, brand feeds, field collection) | 2 | T, AL | Core | 08 |
| Contract terms and deal structure (storage, display, derivatives, resale, term, purge) | 2 | T, AL | Core | 08, 15 |
| Conflate multiple sources into canonical layers | 4 | T, MPM, MDE, RV | Core | 10 |
| Entity resolution and deduplication; blocking; Fellegi-Sunter | 3 | T, MDE, RV | Core | 10 |
| Stable entity IDs (GERS-style) and ID lifecycle | 2 | T, RV | Core | 10, 06 |
| Attribute-by-region source precedence and confidence scoring | 1 | T | Core | 10 |
| Define and measure data quality (ISO 19157 elements, coverage and quality metrics, scorecards) | 4 | T, MPM, AP, RV | Core | 11 |
| Ground truth: stratified audits, field/phone/web verification, human validators | 2 | T, AP | Core | 11 |
| Sampling design and precision/recall reporting | 1 | T | Core | 11 |
| Freshness: detect openings, closures, relocations, rebrands | 2 | T, AP | Core | 12 |
| Create map data from raw sources (imagery, government data, the web) | 3 | T, RAD, AP | Core | 13, 12, 07 |
| Ingestion pipelines: pull, normalize, geocode, dedupe, version on a cadence | 4 | T, MDE, RV, AP | Core | 14 |
| Schema and taxonomy normalization (source categories to our taxonomy, NAICS, OSM tags, Overture) | 3 | T, MDE, RV | Core | 09 |
| Per-attribute provenance and lineage | 2 | T, RV | Core | 14 |
| Own the source compliance register; ToS/license review; risk memos to counsel | 3 | T, HERE, AL | Core | 15, 08 |
| Meet attribution and share-alike obligations in product, tiles and APIs | 1 | T | Core | 15, 05, 06, 14 |
| Train engineers and contractors on collection rules | 1 | T | Core | 15, 12 |
| Data-market and vendor research (who sells what, what each does best) | 3 | T, HERE, MPM | Core | 07 |
| How Google and Apple build their maps and where they are weak | 2 | T, AL | Core | 07 |
| Written memos, quality reports and licensing briefs for legal/business readers | 4 | T, HERE, AL, AP | Core | 15, 11, 08 |
| Shipped a multi-source place/address/building dataset with measured quality | 1 | T | Core | 11 |
| Licensed-data budget, cost/benefit, data P&L | 2 | T, AL | Supporting | 08 |
| Open map community work (OSM, Overture, MapLibre contribution) | 2 | RAD (req), T (nice) | Supporting | 05, 06 |
| ML for feature extraction, CV/NLP on web data, LLM-assisted matching | 3 | T (nice), AP, RAD | Supporting | 13, 10 |
| Second language and that country's official data systems; local mapping regulations | 3 | HERE (req), TT (req), T (nice) | Supporting | 07, 08, 15 |
| Reseller/customer partner program | 1 | RAD | Edge | none (out of scope) |
| Automotive map standards (NDS, ADASIS, Lanelet2, OpenDRIVE) | 1 | RV (pref) | Edge | none (out of scope) |

### Tools
| Item | Count | Which | Tier | KB |
|---|---|---|---|---|
| Python | 5 | T, MDE, RV, AP, TT (nice) | Core | 04 |
| SQL | 4 | T, AP, RV, TT (nice) | Core | 03 |
| PostgreSQL + PostGIS | 2 | T, RV | Core | 03 |
| DuckDB with spatial extension | 1 | T | Core | 03 |
| QGIS, ArcGIS Pro | 2 | T, TT | Core | 02 |
| GDAL/OGR (ogr2ogr, gdalwarp), PROJ | 2 | T, RV | Core | 02, 01 |
| GeoPandas, Shapely, pyproj, Rasterio, Fiona, PyArrow | 2 | T, RV | Core | 04 |
| Formats: GeoParquet, GeoJSON, GeoPackage, Shapefile, FlatGeobuf, OSM PBF, CSV/WKT, COG | 2 | T, RV | Core | 02 |
| OpenStreetMap tooling: JOSM, iD, Overpass API/Turbo, osmium-tool, osm2pgsql, pyosmium | 3 | T, RAD, RV | Core | 05 |
| Overture releases on S3/Azure, overturemaps CLI, GERS IDs, changelogs | 3 | T, RAD, RV | Core | 06 |
| libpostal; Pelias or Nominatim; OpenAddresses | 3 | T, RAD (addresses), MPM (addresses) | Core | 09, 07 |
| H3 and S2 | 2 | T, RV (pref) | Core | 03 |
| Splink or Dedupe, RapidFuzz, embedding-based matching | 1 | T | Core | 10 |
| Valhalla or OSRM | 1 | T | Core | 14 |
| Tippecanoe, PMTiles, MapLibre GL, Kepler.gl (vector tiles / MVT) | 3 | T, RAD (MapLibre), RV (MVT) | Core | 14 |
| Sentinel-2, Landsat, NAIP, STAC catalogs and APIs | 2 | T, RAD (satellite imagery) | Core | 13 |
| Mapillary API and detections | 1 | T | Core | 13 |
| Wikidata Query Service (SPARQL), GeoNames | 1 | T | Core | 07 |
| Web research: search operators, Wayback Machine + CDX API, Common Crawl, schema.org JSON-LD, sitemaps | 3 | T, AP (web data), RAD (web data) | Core | 12 |
| Git, Airflow or Dagster, Docker, S3 or GCS | 3 | T, MDE (Airflow), RV (orchestration, cloud) | Core | 14 |
| Spark / Databricks / Sedona, BigQuery GIS, Snowflake geospatial | 3 | T (fam), MDE, RV | Supporting | 03, 14 |
| dbt, Great Expectations, Delta Lake or Iceberg | 2 | T (fam), RV (Delta) | Supporting | 14, 11 |
| FME, Global Mapper | 2 | T (fam), TT | Supporting | 02 |
| Geohash, quadkeys, R-trees/GiST | 2 | T (fam), RV | Supporting | 03 |
| Overture schema docs and bridge files | 2 | T (fam), RV (pref) | Supporting | 06 |
| Planet, Maxar, Earth Engine, Planetary Computer, object detection on imagery | 2 | T (fam), AP (CV) | Supporting | 13 |
| Zingg, record-linkage libraries, LLM-assisted matching with human review | 2 | T (fam), AP | Supporting | 10 |
| Hootenanny | 1 | T (fam) | Edge | 10 |
| Xarray, Dask-GeoPandas, rio-tiler | 1 | T (fam) | Edge | 04, 13 |
| KML, GML, CityGML, LAS/LAZ, GTFS as files to process | 1 | T (fam) | Edge | 02 |
| Osmose, OSMCha, MapRoulette, Imposm | 1 | T (fam) | Edge | 05 |
| Photon, Placekey API, CASS-certified software | 1 | T (fam) | Edge | 09 |
| GraphHopper, OpenTripPlanner | 1 | T (fam) | Edge | 14 |
| Martin or tileserver-gl, Felt, deck.gl | 1 | T (fam) | Edge | 14 |
| KartaView, Panoramax | 1 | T (fam) | Edge | 13 |
| DBpedia, Who's On First as a query source | 1 | T (fam) | Edge | 07 |
| Playwright or Scrapy, only within approved sources | 1 | T (fam) | Edge | 12, 15 |
| Excel/PowerPoint | 1 | HERE | Edge | none |

### Standards, OSINT and law (all "must have" in T)
| Item | Count | Which | Tier | KB |
|---|---|---|---|---|
| Datums and CRSs: WGS 84, NAD83, ETRS89, ITRF, EPSG, Web Mercator distortion, datum-shift sizes | 2 | T, TT (geomatics degree) | Core | 01 |
| GCJ-02 and BD-09 obfuscated coordinates | 1 | T | Core | 01 |
| OGC: WMS, WMTS, WFS, OGC API Features/Tiles, GeoPackage, GML, KML, CityGML | 1 | T | Core | 01 |
| ISO/TC 211: 19115, 19157, 19111, 19160; FGDC metadata; TIGER/Line | 1 | T | Core | 01, 08, 11, 09 |
| GeoJSON RFC 7946, GeoParquet, STAC, COG, Mapbox Vector Tile spec, GTFS/GTFS-RT, GBFS | 2 | T, RV (GeoParquet, MVT) | Core | 02, 13, 14, 12 |
| Address standards: FGDC address standard, USPS Publication 28 | 1 | T | Core | 09 |
| Classifications: NAICS, ISIC, OSM tags, Overture categories, schema.org LocalBusiness | 2 | T, RV (OSM tags to Overture) | Core | 09 |
| Identifiers: GERS, OSM IDs, Wikidata QIDs, GeoNames IDs, Placekey, Plus Codes, ISO 3166 | 2 | T, RV (GERS) | Core | 09 |
| Overture themes, monthly releases, per-theme licenses | 2 | T, RV | Core | 06 |
| OSM governance: OSMF, ODbL, community, import and organised-editing guidelines | 1 | T | Core | 05 |
| Open layers: MS/Google buildings, Foursquare OS Places, OpenAddresses, Natural Earth, geoBoundaries, Who's On First, HIFLD | 1 | T | Core | 07 |
| Commercial vendors: HERE, TomTom, Foursquare, Precisely, SafeGraph/Advan, D&B, Esri, Maxar, Planet, Nearmap | 3 | T, HERE (supplier segmentation), MPM (commercial sources) | Core | 07 |
| Portal sweeps: data.gov, ArcGIS Hub, Socrata, EU portal, statistics offices, FeatureServer/MapServer | 1 | T | Core | 08 |
| Regulatory records: inspections, liquor/tobacco and business licenses, permits, professional boards | 1 | T | Core | 08, 12 |
| US sector registries: NPPES NPI, FDIC, NREL AFDC, NCES, IMLS, FAA, ATF FFL, CMS; non-US equivalents | 1 | T | Core | 07 |
| Corporate and chain data: Secretary of State, OpenCorporates, FDDs, SEC filings, press releases | 1 | T | Core | 08 |
| Dating facts and cross-source triangulation | 1 | T | Core | 12 |
| Imagery interpretation and change between dates | 2 | T, RAD | Core | 13, 12 |
| Trap streets and paper towns | 1 | T | Core | 12, 15 |
| Documentation discipline (source, date, method, license) | 1 | T | Core | 12 |
| Copyright in facts and maps (Feist); EU/UK sui generis database right | 1 | T | Core | 15 |
| ToS and API terms (Google Maps Platform, Apple MapKit, Yelp Fusion): caching limits, competing-product bans | 1 | T | Core | 15 |
| CFAA after Van Buren, hiQ v. LinkedIn, Meta v. Bright Data, trespass to chattels, DMCA 1201, Ryanair v. PR Aviation | 1 | T | Core | 15 |
| Open licenses: ODbL, CC BY, CC BY-SA, CC0, CDLA-Permissive-2.0, OGL UK, OGL Canada, NC clauses | 2 | T, TT (data licenses) | Core | 15, 05, 06 |
| Privacy: GDPR incl. Art. 14, UK GDPR, CCPA/CPRA; sole traders, home businesses, faces and plates | 1 | T | Core | 15 |
| National mapping law: China, South Korea, India 2021 guidelines, disputed borders | 2 | T, TT (local mapping regulations) | Core | 15, 01 |
| Trademarks on maps | 1 | T | Core | 15 |
| Source risk tiers and the 7-question intake checklist (JD appendix) | 1 | T | Core | 15, 08 |

### Education, certifications, experience
| Item | Count | Which | Tier | KB |
|---|---|---|---|---|
| Degree in a geospatial field (geography/GIScience, geomatics, cartography, surveying, remote sensing, GEOINT) or CS with GIS | 2 | T (req), TT (req) | Core | 01 (coursework topics) |
| Master's (GIScience, spatial data science, LIS data curation) | 2 | T (pref), AP (req, in ML/CS) | Supporting | none |
| 5+ years in the field | 6 | T (6+), HERE (8+), AL (10+), AP (15+), RV (5+), RAD (senior) | Core | none (hiring filter) |
| Certifications: GISP, ASPRS, USGIF CGP, GIAC GOSI / SANS SEC497, Esri, IAPP CIPP | 1 | T (pref) | Edge | none |
| Talks or papers (State of the Map, FOSS4G, NACIS, URISA, AAG) | 1 | T (nice) | Edge | none |

## Capability areas
1. Geodesy, reference systems and standards → `kb/01-geodesy-crs-and-standards.md`
2. Formats, conversion and desktop GIS (GDAL/OGR, PROJ, QGIS, ArcGIS Pro, FME) → `kb/02-formats-and-gdal.md`
3. Spatial SQL and spatial indexing (PostGIS, DuckDB, warehouses, H3/S2) → `kb/03-spatial-sql-and-indexing.md`
4. Python geospatial stack → `kb/04-python-geospatial-stack.md`
5. OpenStreetMap data, tools and governance → `kb/05-openstreetmap.md`
6. Overture Maps releases, GERS and per-theme licensing → `kb/06-overture-maps.md`
7. Open layers, registries, knowledge graphs and the commercial vendor landscape → `kb/07-open-layers-registries-and-vendors.md`
8. Source discovery, the source catalog, licensing deals and first-party programs → `kb/08-source-discovery-and-catalog.md`
9. Addresses, geocoding, category taxonomies and identifiers → `kb/09-addresses-geocoding-and-taxonomies.md`
10. Conflation, entity resolution, stable IDs and source precedence → `kb/10-conflation-and-entity-resolution.md`
11. Data quality measurement and audits → `kb/11-data-quality-and-audits.md`
12. Change detection, dating facts and OSINT tradecraft → `kb/12-change-detection-and-osint.md`
13. Imagery and street-level imagery → `kb/13-imagery-and-street-level.md`
14. Pipelines, provenance, tiles and routing → `kb/14-pipelines-tiles-routing-provenance.md`
15. Licensing and data law (risk tiers, intake checklist) → `kb/15-licensing-and-data-law.md`

## Recurring duties → skills
| Duty (from responsibilities) | Skill |
|---|---|
| Find candidate sources for a region or category; sweep portals; add them to the catalog | source-discovery-sweep |
| Run the 7-question intake, classify the risk tier, record in the compliance register, choose the sign-off path | source-intake-review |
| Read a license or ToS; produce a can/cannot table and, for yellow or edge cases, a risk memo for counsel | license-and-tos-review |
| Train engineers and contractors on what may be collected, scraped, traced or copied | collection-rules-briefing |
| Negotiate and manage vendor and government licenses; design claim/edit, partner API, brand feed and field programs | vendor-and-partner-data-deals |
| Pull Overture and OSM base layers for an area | base-layer-extract |
| Write a repeatable pull → normalize → geocode → dedupe → version pipeline for one source | source-ingestion-pipeline |
| Map source categories to our taxonomy, NAICS, OSM tags and Overture categories | category-taxonomy-mapping |
| Merge sources into canonical entities with stable IDs | conflation-and-entity-resolution |
| Set attribute-by-region source precedence and confidence | source-precedence-rules |
| Measure ISO 19157 quality, run stratified audits, publish the monthly scorecard | quality-audit-and-scorecard |
| Detect openings, closures, relocations and rebrands; score confidence per place | change-detection-and-confidence |
| Establish a place's current status with dated, triangulated, lawful sources | place-status-investigation |
| Meet attribution and share-alike obligations in product, tiles and APIs; ODbL strategy | attribution-and-license-obligations |
| Operate the bundle's own tooling (`gsk` CLI, `gsk-mcp`) | geo-sourcing-kit |

## Notes for other phases
- The hiring process in T doubles as acceptance tests: the take-home (conflate three sources for a small city, report quality, write a one-page legal-risk note on two more sources), the live sleuthing session (current status of ten places with sources shown) and the licensing review (walk through a real license and a real ToS).
- Decisions T reserves for leadership, not the agent: ODbL strategy (collective database vs. accept share-alike), the licensed-data budget, and retaining counsel. Skills should prepare these decisions, not make them.
- Red-tier sources in the JD appendix are never used; yellow-tier sources need counsel sign-off. Every skill that touches collection should route through `source-intake-review`.
