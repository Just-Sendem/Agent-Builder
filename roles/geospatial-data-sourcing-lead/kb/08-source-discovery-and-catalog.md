# Source discovery, the source catalog and data deals

_Last verified: 2026-12-10. Covers JD items: global source catalog (coverage, freshness, cadence, schema, license, cost, legal risk); hidden sources by country and city; portal sweeps (data.gov, ArcGIS Hub, Socrata, EU portal, statistics offices, FeatureServer/MapServer); regulatory records; corporate and chain data (SoS, OpenCorporates, FDDs, SEC, press releases); brand feeds; ISO 19115/FGDC metadata; license negotiation; first-party programs; documenting source, date, method, license; licensed-data budget._

## What it is and when the role uses it
Every source starts as a catalog row: found by a sweep, described with ISO 19115 fields, then sent to intake (`source-intake-review`, kb/15) before use. Registries and vendors: kb/07.

## Key concepts
- **Catalog vs register**: the catalog holds every candidate, rejected ones too (with the reason). The register (`gsk register`) holds sources in intake: tier, obligations, sign-off.
- **Catalog row**: `id, publisher, url, terms_url+snapshot, place_types, coverage (ISO 3166-2, bbox), record_count, completeness, last_updated, cadence, access_method (download|api|partner-feed|crawl), format, crs, schema_url, id_field, license (SPDX), attribution, share_alike, personal_data, cost, risk_tier, status (candidate|intake|approved|rejected|retired), checked_at`.
- **ISO 19115-1:2014 (+Amd 1:2018, Amd 2:2020)** to capture: `MD_DataIdentification` (citation, abstract, pointOfContact), `EX_Extent`, `MD_MaintenanceInformation.maintenanceAndUpdateFrequency` (`MD_MaintenanceFrequencyCode`: continual, daily … asNeeded, irregular, notPlanned, unknown), `MD_LegalConstraints` (useLimitation, useConstraints, otherConstraints = license), `LI_Lineage` (statement, source, processStep), `referenceSystemInfo`, `MD_Distribution`, `dataQualityInfo` (kb/11). XML: ISO 19115-3:2023. A 19115-1 second edition is expected about 2027 (verify).
- **Portal dialects**: DCAT-US 3.0 (data.gov still harvests 1.1), DCAT-AP (EU), FGDC CSDGM (legacy: `update`→frequency, `bounding`→extent, `useconst`→legal constraints, `lineage`), ArcGIS `licenseInfo`/`accessInformation`. Map all to the row.
- **Find the regulator first**: food → health inspections (city/county portal; UK FSA FHRS). Bars, liquor stores → state ABC licences. Openings → building, occupancy, sign permits. Closures → expired licences, "out of business" inspections. Fire inspections and sales-tax/seller's-permit lookups confirm a business operates (single lookups; read terms). Clinicians → NPPES, state boards. Towers, utilities → FCC and utility-commission filings (verify per state). Transit → GTFS (Mobility Database). Tourism boards, chambers, associations → member lists under site terms: ask for a feed. Base data → mapping and cadastral agencies (e.g. IGN BD TOPO, free under Licence Ouverte since 2021 (verify)).
- **Corporate and chain data**: SoS records give entity, status and a registered-agent address (not a trading location). FDD Item 20 lists current franchisees with each outlet's address and phone (16 CFR 436.5(t)(4)), or only the state's outlets (topped up from nearby states to 100), so many FDDs are partial. Last-year leavers: name, city/state, phone only ((t)(5)). 10-Ks give store counts; press releases date openings and closures (kb/12).

## Procedures and commands
data.gov (CKAN `/api/3/action/*` on catalog.data.gov: 404 on 2026-12-10; docs call it read-only legacy; use v4):
```bash
curl -s -H "X-Api-Key: $DATAGOV_KEY" "https://api.gsa.gov/technology/datagov/v4/search?q=liquor+license&per_page=50"
# DEMO_KEY: 30/h; cursor paging: &after=<"after"> until absent; org_slug=, keyword=, spatial_filter|geometry|within
curl -s "https://catalog.data.gov/search?q=food+inspections&per_page=20"   # keyless today, undocumented
gsk portal ckan catalog.data.gov "food inspections"
```
CKAN portals and the EU portal:
```bash
curl -sG https://open.canada.ca/data/api/3/action/package_search --data-urlencode 'q=restaurant' \
  --data-urlencode 'fq=res_format:"ESRI REST"' -d rows=50   # also data.gov.au/data
curl -s "https://data.europa.eu/api/hub/search/search?q=building%20permits&filter=dataset&limit=50"
```
Socrata Discovery API (offset+limit ≤ 10000; beyond that use `scroll_id` deep scrolling):
```bash
curl -s "https://api.us.socrata.com/api/catalog/v1?q=liquor%20license&only=dataset&limit=100&order=updatedAt"
curl -s "https://api.us.socrata.com/api/catalog/v1?q=inspections&domains=data.ny.gov&only=dataset"  # EU: api.eu.socrata.com
curl -s "https://data.ny.gov/api/views/9s3h-dpkz.json" | jq '{license,attribution,rowsUpdatedAt}'
curl -s "https://data.ny.gov/resource/9s3h-dpkz.json?\$limit=5"        # SODA 2.x, anonymous
curl -s -H "X-App-Token: $SOCRATA_TOKEN" "https://data.ny.gov/api/v3/views/9s3h-dpkz/query.json?query=SELECT%20*%20LIMIT%205"
gsk portal socrata "food inspections" --domain data.ny.gov
```
ArcGIS (Hub search is OGC API Records; follow `rel=next`):
```bash
curl -s "https://hub.arcgis.com/api/search/v1/collections/dataset/items?q=food%20inspections&type=Feature%20Service&limit=100"
curl -sG https://www.arcgis.com/sharing/rest/search --data-urlencode 'q=title:"building permits" AND type:"Feature Service"' -d num=100 -d f=json
L=https://services.arcgis.com/<org>/arcgis/rest/services/<Name>/FeatureServer/0
curl -s "$L?f=json" | jq '{maxRecordCount,copyrightText,dataLast:.editingInfo.dataLastEditDate,paging:.advancedQueryCapabilities.supportsPagination}'
curl -s "$L/query?where=1%3D1&returnCountOnly=true&f=json"
curl -s "$L/query?where=1%3D1&outFields=*&outSR=4326&orderByFields=OBJECTID&resultOffset=0&resultRecordCount=1000&f=geojson"
# page <= maxRecordCount; loop while "exceededTransferLimit": true. GDAL pages itself if no resultOffset:
ogr2ogr -f GeoJSONSeq out.geojsonl "$L/query?where=1%3D1&outFields=*&outSR=4326&orderByFields=OBJECTID+ASC&f=json"
gsk portal arcgis https://services.arcgis.com/<org>/arcgis/rest/services
```
Web search: `inurl:"/arcgis/rest/services" FeatureServer permits` (or MapServer).

Corporate, regulatory and statistics sources:
```bash
UA="YourCo research ops@yourco.example"   # SEC: declared User-Agent, max 10 req/s
curl -s -A "$UA" "https://efts.sec.gov/LATEST/search-index?q=%22store%20closures%22&forms=10-K&dateRange=custom&startdt=2026-01-01&enddt=2026-12-10"
curl -s -A "$UA" "https://data.sec.gov/submissions/CIK0000320187.json"      # 10-digit CIK
curl -s "https://api.opencorporates.com/v0.4/companies/search?q=acme&jurisdiction_code=us_wa&per_page=100&api_token=$OC_TOKEN"
curl -s "https://data.colorado.gov/resource/4ykn-tg5h.json?\$limit=5"        # Colorado SoS entities
curl -s -H "x-api-version: 2" "https://api.ratings.food.gov.uk/Establishments?name=greggs&pageSize=100"
curl -s "https://recherche-entreprises.api.gouv.fr/search?q=boulangerie&code_postal=75011&per_page=25"  # SIRENE, keyless
curl -s "https://api.census.gov/data/2023/cbp?get=ESTAB,NAME&for=county:031&in=state:17&NAICS2017=722511&key=$CENSUS_KEY"
```
CBP counts are the completeness denominator by county and NAICS. No federal FDD database: use California DFPI Docqnet (https://docqnet.dfpi.ca.gov/), Wisconsin DFI, Minnesota CARDS or NASAA EFD (https://www.nasaaefd.org/) (verify the last three: they block scripted fetches). Geocode Item 20 outlets and match to the brand feed (kb/10).

Record a candidate (`gsk register add --help`):
```bash
gsk register add --id us-ny-sla-active --name "NY SLA active licenses" --license "none stated" \
  --url https://data.ny.gov/d/9s3h-dpkz --method api --personal-data unknown --cadence daily
```

## Decision rules
- Sweep order: national portal → state/province → county/city → regulators by place type → corporate and chain → vendors. Stop a branch when a test match adds under 1% new entities (kb/10).
- Freshness comes from the data (`dataLastEditDate`, `rowsUpdatedAt`, max record date), not the portal "modified" date (moves on metadata edits).
- No license stated: US federal is presumed public domain (17 U.S.C. 105; record it). State, local or non-US data is yellow until terms or a written answer settle it.
- Prefer regulators that publish status and dates (issue, expiry, inspection) over directories; they feed the change model (kb/12).
- Chamber, association and brand sites: ask for a feed or written permission first; crawling is a last resort and goes to counsel (yellow).
- OpenCorporates free access is ODbL share-alike, for "Permitted Users" only (journalists, NGOs, academics; not corporations). Commercial use needs a paid non-share-alike licence.
- Buy vendor data only where the measured gap (completeness vs CBP or Item 20, freshness) is worth the price; record both in the row.

### Deal checklist (vendors, agencies, partners)
| Term | We need |
|---|---|
| Grant | Commercial use; storage, no forced cache expiry; modification; merging into our database |
| Display | Web, mobile, tiles, API, print; all territories |
| Derivatives | We own derived data and IDs; they survive termination |
| Resale/sublicense | To API customers and end users; no competing-product ban |
| Attribution | Exact text and placement; workable in tiles and APIs |
| Updates | Cadence, deltas, closure flags, SLA, corrections channel |
| Term | Length, renewal, price caps, change of control |
| Audit | Scope, notice, frequency, who pays |
| Termination/purge | What is deleted by when; carve-out for derived and commingled data |
| Warranties | Lawful collection, non-infringement, DPA with controller/processor roles |
| Benchmarking | Right to measure and publish quality comparisons |

Agencies: ask for an open licence or MOU; FOIA suits one-off pulls (record reuse terms).

### First-party programs
- **Claim and edit**: verify the owner (domain email, phone/postcard code, documents) before their edits outrank other sources. Owners win hours, phone, website; address and location need evidence (permit, imagery). Log who, when, what evidence. Watch for hijacks and keyword-stuffed names.
- **Partner API**: schema.org `LocalBusiness` fields, partner store ID, explicit `status` with dates; snapshot plus deltas; a signed grant covering the checklist; per-record validation errors returned.
- **Brand feeds**: JSON/CSV on a fixed cadence; reconcile counts with 10-K and Item 20; alert on unexplained drops over 2%.
- **Direct partners**: chains and franchisors (store list + status vs Item 20), hotel groups (property lists; OpenTravel Alliance feeds Overture), EV charging networks (OCPI `locations` module with live EVSE status; OCPI 2.3.0, 2.2.1 still common (verify); cross-check NREL AFDC, kb/07).
- **Field collection**: target low-scoring strata (kb/11); capture photo, GPS fix and accuracy, time, collector ID; blur faces and plates; contractors assign IP to us.

## Pitfalls
- License metadata can contradict itself (CC BY link beside a CC0 badge): get the publisher's answer in writing.
- Registered-agent and HQ addresses geocode as fake places: keep SoS/SEC addresses out of POI candidates.
- Silent failures: SODA3 403s without an app token; Census 302-redirects keyless calls to `missing_key.html` (empty body in `curl -s`); `maxRecordCount` truncates unpaged ArcGIS queries; an org directory can return `"services":[]` to anonymous users while layers are public (verify per org).
- Portals re-host others' data (OSM extracts, vendor data): license is set by the originator.
- Sole-trader registry rows are personal data. France masks non-diffusible persons; many registries do not. Run the privacy check (kb/15).

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| data.gov Catalog API | v4 (api.gsa.gov/technology/datagov/v4); CKAN path 404 on catalog.data.gov | 2026-12-10 |
| DCAT-US | 3.0 | 2026-12-10 |
| ISO 19115-1 / 19115-3 | 2014 + Amd 1, 2 / 2023 | 2026-12-10 |
| OpenCorporates API | v0.4 (docs 0.4.8), `api_token` required | 2026-12-10 |
| Census CBP on API | 2023 latest vintage (NAICS2017), key required | 2026-12-10 |

## Sources
- data.gov Catalog API: https://resources.data.gov/catalog-api/
- DCAT-US 3.0: https://resources.data.gov/resources/dcat-us3/
- Socrata Discovery API: https://dev.socrata.com/docs/other/discovery
- ArcGIS query: https://developers.arcgis.com/rest/services-reference/enterprise/query-feature-service-layer/
- GDAL ESRIJSON (paging): https://gdal.org/en/stable/drivers/vector/esrijson.html
- SEC EDGAR access: https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data
- 16 CFR 436.5: https://www.law.cornell.edu/cfr/text/16/436.5
- OpenCorporates: https://api.opencorporates.com/documentation/API-Reference, https://opencorporates.com/terms-of-use-2/
- ISO 19115 codelists: https://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml
- https://hub.arcgis.com/api/search/v1/conformance, https://api.census.gov/data.json; all curls run live 2026-12-10
