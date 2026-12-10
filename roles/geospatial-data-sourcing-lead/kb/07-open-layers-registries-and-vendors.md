# Open layers, registries, knowledge graphs and vendors

_Last verified: 2026-12-10. Covers JD items: major open layers (MS/Google buildings, FSQ OS Places, OpenAddresses, Natural Earth, geoBoundaries, WOF, HIFLD); knowledge graphs (WDQS, GeoNames, DBpedia), QIDs/GeoNames IDs; US sector registries and non-US equivalents; vendors and what each does best; how Google/Apple build maps and where they are weak; green/yellow tier conditions._

## What it is and when the role uses it
Feeds layered on Overture/OSM: open layers, knowledge graphs (IDs, crosswalks), sector registries, vendors where open data runs out. `gsk register add` before anything enters the map.

Tiers (JD appendix): green = FSQ OS, MS/Google buildings, Wikidata, GeoNames, Natural Earth, US federal registries (check third-party parts); yellow = OpenAddresses, DBpedia (BY-SA), city/county portals; red = scraping or tracing Google/Apple/Yelp.

## Key concepts
| Layer | What | License | Get it |
|---|---|---|---|
| Microsoft Global ML Building Footprints | 1.4B polygons + `height`, `confidence` (null if unmeasured; -1 before 2026-11-12) | **CDLA-Permissive-2.0** | `https://bfppub.blob.core.windows.net/%24web/<YYYY-MM-DD>/dataset-links.csv`, tiles by `Location` + zoom-9 `QuadKey` |
| Google Open Buildings v3 | 1.8B polygons, Global South; May 2023 | CC BY 4.0 **or** ODbL v1.0 (pick CC BY) | `gs://open-buildings-data/v3/polygons_s2_level_4_gzip/`; EE `GOOGLE/Research/open-buildings/v3/polygons`; Temporal 2016-2023: `.../open-buildings-temporal/v1` |
| Foursquare OS Places | 100M+ POIs, monthly; places/categories/deltas | Apache-2.0; ship `NOTICE.txt` | `https://places.foursquare.com` portal (token, Iceberg) or gated HF `foursquare/fsq-os-places` |
| OpenAddresses | Address points from thousands of sources | **Per source**; source JSON CC0 | Open metadata `https://batch.openaddresses.io/api/data?source=us/tx/travis`; downloads need login (403) |
| Natural Earth | 1:10m/50m/110m cultural, physical | Public domain | `https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip` |
| geoBoundaries | ADM0-ADM5 per country | **Per boundary** (`boundaryLicense` field); gbOpen = commercial-use OK (PD, CC BY...) | `https://www.geoboundaries.org/api/current/gbOpen/{ISO3\|ALL}/{ADM0..5\|ALL}/` |
| Who's On First | Gazetteer, hierarchy, concordances | Per source; must link WOF license | `github.com/whosonfirst-data`; bundles `https://geocode.earth/data/whosonfirst` |
| HIFLD Open | US infrastructure | US gov | **Public portal removed Aug 2025** (8/25 per archive). Use originating agencies; HIFLD Secure needs DHS GII + DUA. Archive `source.coop/seerai/hifld` |

- **Wikidata**: CC0. `https://query.wikidata.org/sparql`, 60 s timeout, descriptive User-Agent required. P31 instance of, P279 subclass, P625 coords, P131 admin unit, P576 dissolved, P856 website, P402 OSM relation, P1566 GeoNames, P6766 WOF, P1968 Foursquare venue. Items may hold 2+ GeoNames IDs: duplicate rows.
- **GeoNames**: CC BY 4.0. Daily dumps `https://download.geonames.org/export/dump/` (`allCountries.zip`, `cities500.zip`, `alternateNamesV2.zip`, `XX.zip`). Web services `http://api.geonames.org/...?username=<you>`: free tier 10,000 credits/day, 1,000/hour per `username`.
- **DBpedia**: `https://dbpedia.org/sparql`; CC BY-SA 3.0 + GFDL, so share-alike (yellow). Mostly redundant with Wikidata; endpoint is slow at times.

## Procedures and commands
MS footprints for an area (DuckDB 2.0.1, tested):
```sql
INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs;
SET VARIABLE urls = (SELECT list(Url) FROM read_csv(
  'https://bfppub.blob.core.windows.net/%24web/2026-11-12/dataset-links.csv', types={'QuadKey':'VARCHAR'})
  WHERE Location='UnitedStates' AND QuadKey LIKE '02313012%');   -- Austin z9=023130120; 8-char prefix = 4 tiles
COPY (SELECT properties.height AS height, properties.confidence AS confidence, ST_GeomFromGeoJSON(geometry) AS geom
      FROM read_json(getvariable('urls'), format='newline_delimited', compression='gzip'))
TO 'ms_buildings.parquet' (FORMAT parquet);
```
FSQ OS Places from Hugging Face (accept the gate, `hf auth login`):
```sql
CREATE SECRET hf_token (TYPE huggingface, PROVIDER credential_chain);
SELECT fsq_place_id, name, latitude, longitude, fsq_category_labels, date_refreshed
FROM 'hf://datasets/foursquare/fsq-os-places/release/dt=2026-11-17/places/parquet/*.parquet'
WHERE date_closed IS NULL AND CAST(date_refreshed AS DATE) >= current_date - INTERVAL 365 DAY AND region='TX';
```
Wikidata (tested): places within 1 km; ID crosswalk:
```sparql
SELECT ?place ?placeLabel ?type ?dist WHERE {
  SERVICE wikibase:around { ?place wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point(-97.7431 30.2672)"^^geo:wktLiteral ; wikibase:radius "1" ; wikibase:distance ?dist . }
  ?place wdt:P31 ?type .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } } ORDER BY ?dist LIMIT 50
```
```sparql
SELECT ?item ?osm ?gn ?wof ?fsq ?site WHERE { VALUES ?item { wd:Q16559 } OPTIONAL{?item wdt:P402 ?osm}
  OPTIONAL{?item wdt:P1566 ?gn} OPTIONAL{?item wdt:P6766 ?wof} OPTIONAL{?item wdt:P1968 ?fsq} OPTIONAL{?item wdt:P856 ?site} }
```
Run: `curl -G https://query.wikidata.org/sparql -H 'User-Agent: magellan/1.0 (ops@example.com)' -H 'Accept: text/csv' --data-urlencode query@q.rq`. `wdt:P31/wdt:P279*` inside `wikibase:around` times out.

US sector registries (tested 2026-12-10):
| Registry | Pull | Notes |
|---|---|---|
| NPPES NPI (CMS) | `https://npiregistry.cms.hhs.gov/api/?version=2.1&enumeration_type=NPI-2&taxonomy_description=pharmacy&city=Austin&state=TX&limit=200&skip=0` | `limit`≤200; `state` alone rejected. Bulk `NPPES_Data_Dissemination_<Month>_<YYYY>_V2.zip` + weekly (`https://download.cms.gov/nppes/NPI_Files.html`, ~1.1 GB). NPI-2 = orgs |
| CMS Provider Data | `https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0?limit=500` | `xubh-q36u` = Hospital General Information; `limit`≤1500, page with `offset` |
| FDIC BankFind | `https://api.fdic.gov/banks/locations?filters=STALP:TX%20AND%20CITY:Austin&fields=NAME,OFFNAME,ADDRESS,CITY,ZIP,LATITUDE,LONGITUDE,UNINUM,CERT,ESTYMD,SERVTYPE&limit=10000` | `limit`≤10000; old `banks.data.fdic.gov` 301s here; `UNINUM` = branch ID, `CERT` = bank |
| NREL/NLR AFDC | `https://developer.nlr.gov/api/alt-fuel-stations/v1.json?api_key=KEY&fuel_type=ELEC&state=TX`; `.../v1/nearest.json?latitude=&longitude=&radius=` | NREL is now National Laboratory of the Rockies; `developer.nrel.gov` retired 2026-05-29, same keys. Freshness: `date_last_confirmed` |
| NCES EDGE schools | `https://nces.ed.gov/opengis/rest/services/K12_School_Locations/EDGE_GEOCODE_PUBLICSCH_2425/MapServer/0/query?where=STATE='TX'&outFields=*&f=geojson` | Per school year (`_2425`); 2,000 rows/page, use `resultOffset`. `gsk portal arcgis https://nces.ed.gov/opengis/rest/services` |
| IMLS public libraries | `https://www.imls.gov/sites/default/files/2026-06/pls_fy2024_csv.zip` | Annual, ~2-year lag; `pls_fy24_outlet_pud24i.csv` has `LATITUDE`/`LONGITUD` |
| FAA airports | NASR 28-day cycle `https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/` (next 2026-12-24); `https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/US_Airport/FeatureServer/0/query` | 1,000 rows/page |
| ATF FFL | `https://www.atf.gov/firearms/listing-federal-firearms-licensees` monthly TXT/XLSX (`MMYY-ffl-list...`, verify) | 403s scripts: download by hand, never spoof. Many are individuals at home |

Non-US method: list the country's regulators (health, food, banking, EV, schools, aviation, alcohol/firearms); search `site:<gov domain> register OR "open data" <sector>`, the national portal and `https://data.europa.eu/api/hub/search/search?q=<term>`; read the license. Examples: UK FSA hygiene `https://api.ratings.food.gov.uk/Establishments?name=pret&pageSize=100` (header `x-api-version: 2` required; OGL v3, verify), GIAS, NHS ODS, Companies House; Canada StatCan LODE (ODHF health, ODEF education, ODCAF culture; OGL-Canada); Germany BNetzA Ladesäulenregister (CC BY 4.0, credit "Bundesnetzagentur.de"). Then `gsk license classify "<string>"`.

## Decision rules
- Buildings: Overture first (already conflates OSM + ML footprints); raw MS/Google only for fresher tiles or `height`/`confidence`. ML ranks below OSM/municipal.
- Places: registries beat aggregators in their category (FDIC, AFDC, NPI-2 + CMS). FSQ OS for breadth: drop `date_closed` rows, weight by `date_refreshed`, check `unresolved_flags`.
- NPPES/ATF: keep business locations; drop NPI-1 and home addresses unless counsel approves (personal data).
- OpenAddresses: ingest per source; keep share-alike and NC sources out of the proprietary layer.
- geoBoundaries: gbOpen only, and read each `boundaryLicense`; treat other releases as red until checked (verify). Natural Earth for small scales only.
- Buy vendor data only where open + registry + partner feeds miss targets; contract must allow storage, display, derivatives, resale.

| Vendor | Best at | Watch |
|---|---|---|
| HERE | Automotive-grade roads, nav attributes, global POIs | Derivative terms |
| TomTom | Orbis Maps: Overture/OSM + proprietary; traffic | ODbL parts are share-alike |
| Foursquare | Places Pro/API: attributes beyond the open set | Open vs Pro fields |
| Precisely | World POI Premium, PreciselyID, addresses, parcels (counts: verify) | Coverage varies by country |
| SafeGraph | SG Places, monthly, with building polygons (count, ownership: verify) | No foot traffic now |
| Advan | Foot-traffic Patterns (took over SafeGraph's, verify year) | Device-derived: privacy diligence |
| Dun & Bradstreet | D-U-N-S, firmographics, corporate trees | Registered addresses, not storefronts |
| Esri | Living Atlas, World Imagery, ArcGIS Places (SafeGraph-based) | Per-layer terms |
| Vantor (ex-Maxar Intelligence, Oct 2025) | 30 cm satellite archive, WorldView Legion | Tracing rights in contract |
| Planet | Near-daily PlanetScope (~3 m), SkySat (~50 cm): change detection | Too coarse for storefronts |
| Nearmap | Repeat aerial (~5-7 cm), US/AU/CA/NZ metros (verify) | Urban only |

Google/Apple: licensed base data, own survey (Street View; Apple vans/Look Around since 2018 rebuild), imagery ML, user edits, owner self-service (Google Business Profile, Apple Business Connect), licensed POI feeds (Apple credits Yelp, Foursquare, Tripadvisor, Booking.com, OSM). Weak: fast closures, informal businesses, indoor, rural addresses, new builds: registries and change signals win.

## Pitfalls
- MS global footprints are CDLA-Permissive-2.0 from Microsoft's repo; the copy inside Overture buildings carries the theme's ODbL. Pull direct to avoid share-alike.
- Moved or gone: `minedbuildings...` (2026-07-24), `developer.nrel.gov`, `banks.data.fdic.gov`, FSQ public S3 (`release/` empty), HIFLD Open.
- NCES and FAA layers are NAD83 (EPSG:4269): transform to WGS 84, don't relabel.
- NPPES silently clamps `limit` to 200 and `skip` to 1000, returning the same page again (tested): paging loops never end. Use bulk files.
- ML footprints have false positives (~1% per MS): filter on `confidence` and area; null height = unknown.
- Wikidata coordinates are often approximate: not a POI position alone.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| MS Global footprints | dataset-links 2026-11-12 | 2026-12-10 |
| FSQ OS Places | release dt=2026-11-17 | 2026-12-10 |
| Natural Earth | v5.1.2 (master 5.2.0-pre) | 2026-12-10 |
| geoBoundaries | v6.0.0 (2023); API buildDate Nov 06, 2026 | 2026-12-10 |
| NPPES file | November 2026 V2 | 2026-12-10 |

## Sources
- Buildings: https://github.com/microsoft/GlobalMLBuildingFootprints , https://sites.research.google/open-buildings/
- FSQ: https://docs.foursquare.com/data-products/docs/access-fsq-os-places ; geoBoundaries: https://www.geoboundaries.org/api.html
- HIFLD: https://www.dhs.gov/gmo/hifld , https://source.coop/seerai/hifld ; NLR: https://developer.nlr.gov/docs/nlr-domain-transition/
- Registries (endpoints live-tested): https://npiregistry.cms.hhs.gov/api-page , https://api.fdic.gov/banks/docs/
- Licenses: https://www.geonames.org/export/ , https://github.com/openaddresses/openaddresses#license , https://whosonfirst.org/docs/licenses/ , https://www.naturalearthdata.com/about/terms-of-use/
- WDQS: https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual ; Apple: https://gspe21-ssl.ls.apple.com/html/attribution.html
