# Addresses, geocoding, identifiers and category taxonomies

_Last verified: 2026-12-10. Covers JD items: libpostal, Pelias/Nominatim, OpenAddresses, Photon, Placekey, USPS CASS and Publication 28; ISO 19160; FGDC address standard; normalize/geocode pipeline step; category mapping to NAICS, ISIC, OSM tags, Overture categories, schema.org LocalBusiness; identifiers GERS, OSM IDs, QIDs, GeoNames IDs, Open Location Code, ISO 3166; OpenAddresses yellow tier; rural addressing._

## What it is and when the role uses it
Before conflation (kb/10) every record is parsed, normalized, geocoded if it lacks coordinates, tagged with external IDs and mapped to our taxonomy. Use this file for that pipeline step, geocoder choice and category crosswalks.

## Key concepts
- **libpostal** (MIT): C address parser/normalizer trained on every inhabited country; `parse_address` returns `(value, label)` pairs (20 labels, e.g. `house`, `house_number`, `road`, `unit`, `po_box`, `postcode`, `city`, `state`, `country`). `expand_address` gives normalized variants (60+ languages) for matching. Model ~1.8 GB (Senzing alt. ~2.2 GB: `MODEL=senzing`).
- **Geocoders** (self-hosted): **Nominatim** (PostGIS, structured search, no autocomplete); **Pelias** (Elasticsearch; OSM, OA, WOF, GeoNames, CSV; autocomplete; libpostal service :4400); **Photon** (Java 21+, OpenSearch, typo-tolerant; weekly GraphHopper 1.x planet dump ~64 GB, en/de/fr/local names, no structured search).
- **OpenAddresses**: aggregator of mostly government data; source JSON (schema 2) `layers.addresses|parcels|buildings|centerlines[]`, each with `license` {`url`, `text`, `attribution`, `attribution name`, `share-alike`, `presumed`} (legacy: bare string). Data keeps each source's license (repo BSD-3, source JSON CC0).
- **USPS Publication 28** (Oct 2024): US postal addressing standard; App. C1 street suffixes, C2 unit designators. **CASS**: USPS certification of address-matching software (Cycle O, to 2028-07-31; ZIP+4, DPV, LACSLink, SuiteLink). Web Tools retired 2026-01-25; USPS APIs (developers.usps.com) use OAuth 2.0 client credentials (`POST https://apis.usps.com/oauth2/v3/token`, needs CRID/MID), then `GET https://apis.usps.com/addresses/v3/address?streetAddress=&city=&state=` (Bearer).
- **FGDC-STD-016-2011**: US Thoroughfare, Landmark, and Postal Address Data Standard (parts: content, classification, quality, transfer). Thoroughfare, landmark and postal classes; postal addresses (PO Box, rural route) are not locations.
- **ISO 19160**: -1:2015 conceptual model; -2 assigning and maintaining addresses (2023, verify); -3:2020 address data quality; -4:2017 postal address components and template language.
- **Placekey**: `what@where`, e.g. `222-227@5vg-7gq-5mk`. *Where* = H3 resolution-10 cell; *what* = address/POI part, only from the Placekey API (needs an address). Coordinates give `@where` offline.
- **Open Location Code / Plus Codes** (Apache 2.0): 10-char code ≈ 14 × 14 m at the equator, 11 chars ≈ 3 m. Short codes (`CWC8+R9 Mountain View`) need a reference point. Useful where streets are unnamed.
- **Identifiers**: **GERS ID** = 128-bit random UUID since release 2025-06-25.0 (older H3-encoded hex IDs do not resolve); only registry types (place, building, division*, segment, connector) have one. **OSM IDs**: per type (`n/w/r` + integer), unstable. **QID** `Q…`: stable, merged items redirect. **GeoNames** integer `geonameid`, feature class+code (e.g. `S.HTL`), CC BY 4.0. **ISO 3166-1** alpha-2/-3/numeric; **3166-2** subdivisions (`US-TX`).
- **Category systems**: **NAICS 2022** (20 sectors, 1,012 six-digit industries; classifies establishment activity). **NAICS 2027**: OMB proposal FR 2026-07-13; final notice not yet seen. **ISIC Rev.5** (UN Statistical Commission, 2023; Rev.4-Rev.5 correspondence (verify)). **OSM tags** (`amenity=`, `shop=`, `cuisine=`, `brand:wikidata=`). **Overture taxonomy** (since Dec 2025): `taxonomy.primary`, `.hierarchy` (L0→primary), `.alternates`, plus `basic_category` (298 labels in 2026-10-21.0, for icons/filters); 13 L0 classes, 2,302 categories. Old `categories` removed in the September 2026 release. **schema.org LocalBusiness** (v30.1, Organization + Place): `naics`, `isicV4`, `address`, `geo`, `openingHoursSpecification`, `sameAs`, `parentOrganization`.

## Procedures and commands
libpostal + Python bindings:
```bash
git clone https://github.com/openvenues/libpostal && cd libpostal && ./bootstrap.sh
./configure --datadir=/data/libpostal   # add --disable-sse2 on Apple Silicon
make -j8 && sudo make install && sudo ldconfig   # ldconfig on Linux only
pip install postal==1.1.11
```
```python
from postal.parser import parse_address
from postal.expand import expand_address
parse_address("Suite 300, 1543 Mission St, San Francisco CA 94103")
expand_address("1543 Mission St Ste 300")   # normalized variants = match keys
```
Nominatim 5.3.3 (self-host):
```bash
pip install nominatim-db nominatim-api
mkdir ~/nominatim-project && cd ~/nominatim-project
nominatim import --osm-file texas-latest.osm.pbf 2>&1 | tee setup.log
nominatim serve                                  # test only; http://localhost:8088/status
curl "http://localhost:8088/search?street=1100+Congress+Ave&city=Austin&countrycodes=us&format=jsonv2&addressdetails=1"
```
Public nominatim.openstreetmap.org: max 1 req/s, identifying User-Agent, cache, ODbL attribution; no autocomplete, grid/systematic queries or resale; recurring or >1-day scripts max 4 req/min; LLM-written code must follow the policy. Pipelines self-host.

Pelias (docker; API :4000):
```bash
pelias compose pull && pelias elastic start && pelias elastic wait && pelias elastic create
pelias download all && pelias prepare all && pelias import all && pelias compose up
curl "http://localhost:4000/v1/search?text=1100+Congress+Ave+Austin&boundary.country=USA&sources=oa,osm&size=5"
curl "http://localhost:4000/v1/search/structured?address=1100+Congress+Ave&locality=Austin&region=TX"
```
Also `/v1/reverse?point.lat=&point.lon=`, `/v1/autocomplete`, `/v1/place?ids=openstreetmap:venue:way/5013364` (`source:layer:id`). Sources: `osm`, `oa`, `wof`, `gn`.

Photon 1.3.0 (port 2322):
```bash
wget -O - https://download1.graphhopper.com/public/photon-db-planet-1.0-latest.tar.bz2 | pbzip2 -cd | tar x
java -jar photon-1.3.0.jar serve   # run from the dir holding photon_data/
curl "http://localhost:2322/api?q=Congress+Ave+Austin&countrycode=US&limit=5"
```
OpenAddresses: filter by license before ingest.
```bash
jq -r '.layers.addresses[]?|[.name,(.license|tojson)]|@tsv' sources/us/tx/*.json   # null or string = unknown
gsk license classify "Public Domain Dedication and License (PDDL) v1.0"
gsk register add   # one row per OA source used, not one for "OpenAddresses"
```
Placekey and Plus Codes:
```python
import placekey as pk                       # placekey 0.0.36
pk.geo_to_placekey(30.2747, -97.7404)       # '@8t2-fj4-r6k' (where-part only)
pk.placekey_to_h3('@8t2-fj4-r6k')           # '8a489e342d67fff' (res 10)
# API: POST https://api.placekey.io/v1/placekey (bulk /v1/placekeys, <=100/batch), header `apikey`
from openlocationcode import openlocationcode as olc
olc.encode(30.2747, -97.7404)               # '862477F5+VR'; olc.shorten(), olc.recoverNearest(), olc.decode()
```
Overture taxonomy and crosswalk files:
```bash
B=https://labs.overturemaps.org/web-tools/taxonomy-explorer/taxonomy/2026-10-21.0
curl -O $B/taxonomy.csv -O $B/basic_categories.csv -O $B/taxonomy_to_legacy_categories.csv
```
```sql
-- DuckDB: category profile of an area
SELECT taxonomy.primary AS cat, basic_category, count(*) n
FROM read_parquet('s3://overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/*', hive_partitioning=1)
WHERE bbox.xmin BETWEEN -97.80 AND -97.65 AND bbox.ymin BETWEEN 30.20 AND 30.35
GROUP BY ALL ORDER BY n DESC;
```
Wikidata as a crosswalk seed (P1282 = OSM tag or key, P3224 = NAICS code, P1796 = ISIC Rev.4):
```sparql
SELECT ?cls ?clsLabel ?osm ?naics WHERE {
  ?cls wdt:P1282 ?osm . OPTIONAL { ?cls wdt:P3224 ?naics }
  FILTER(STRSTARTS(?osm,"amenity=") || STRSTARTS(?osm,"shop="))
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }
```
Other IDs: P402/P10689/P11693 OSM relation/way/node, P1566 GeoNames, P6766 WOF, P297/P300 ISO 3166-1/-2, P8253 NSI.

Crosswalk method:
1. Export distinct source categories with counts and 3 samples each.
2. Map each with a SKOS relation `exact|broader|narrower|related`; columns `source_system, source_code, our_code, relation, confidence, reviewed_by, date, taxonomy_version`.
3. Seed from Overture `taxonomy_to_legacy_categories.csv`, Wikidata P1282/P3224 and Census NAICS concordances; hand-map anything >0.5% of records; LLM-suggest the rest, human-reviewed.
4. Versioned CSV; test that every source code above N records is mapped and every target exists.
5. On a taxonomy release (Overture monthly, NAICS 2027), diff and remap; never edit codes in place.

## Decision rules
- Bulk geocoding: self-hosted Pelias (OA + OSM, interpolation) or Nominatim; never public Nominatim or an API whose terms forbid storing results (Google: red tier, kb/15). Autocomplete or typo tolerance: Photon or Pelias.
- Source has coordinates: keep them, reverse-geocode only to check; for geocoded points record geocoder, version, match level.
- Address matching: overlap of `expand_address` variants plus exact house number; never fuzzy-match house numbers.
- US mail validation (ZIP+4, DPV): CASS-certified vendor or USPS Addresses API, within terms; postal validity does not prove a physical place.
- OpenAddresses and Overture addresses: register and filter each source by its own license; drop NC/unknown, isolate share-alike (yellow tier).
- Store category three ways: our code, NAICS 2022 6-digit (if activity is clear), and the source's native code (keep forever).
- Store external IDs as typed columns (`gers_id`, `osm_type`+`osm_id`+`osm_version`, `wikidata_qid`, `geonames_id`, `placekey`) plus release.

## Pitfalls
- libpostal lowercases and strips punctuation; keep the raw string.
- Rural routes, PO Boxes and landmark addresses do not geocode to a building; record FGDC address class, do not force a point.
- Interpolated points can be 100+ m off: keep match level (`rooftop|parcel|interpolated|street|locality`).
- OSM IDs and pre-2025-06 GERS IDs are not durable joins; re-resolve each release.
- Registry NAICS codes give primary activity (fuel station with shop: 457110 or 445131), not the storefront category.
- `XK` (Kosovo) is user-assigned, not official ISO 3166-1; `UK` is not the code for the United Kingdom (`GB`). 3166-2 changes often: refresh via pycountry; codes are keys, names are display.
- Plus Codes and Placekeys are not addresses; never display them as one.

## Versions and currency
| Component | Current | Checked |
|---|---|---|
| libpostal / pypostal | v1.1.4 (2025-10-18) / postal 1.1.11 | 2026-12-10 |
| Nominatim / Pelias API / Photon | 5.3.3 (2026-10-14) / v7.12.0 (2026-11-30) / 1.3.0 (2026-08-07) | 2026-12-10 |
| placekey / openlocationcode / pycountry | 0.0.36 / 1.0.1 / 26.2.16 | 2026-12-10 |
| Overture schema / taxonomy CSVs / latest release | v2.1.0 (2026-12-03) / 2026-10-21.0 / 2026-11-18.0 | 2026-12-10 |
| NAICS / ISIC / schema.org / Pub 28 / CASS | 2022 (2027 pending) / Rev.5 / 30.1 / Oct 2024 / Cycle O | 2026-12-10 |
| Placekey API rate limits (client: 1000/min single, 10/min bulk), pricing | (verify) | 2026-12-10 |

## Sources
- libpostal: https://github.com/openvenues/libpostal
- Nominatim: https://nominatim.org/release-docs/latest/ ; https://operations.osmfoundation.org/policies/nominatim/
- Pelias: https://github.com/pelias/docker , /documentation ; Photon: https://github.com/komoot/photon , https://download1.graphhopper.com/public/
- OpenAddresses: https://github.com/openaddresses/openaddresses (CONTRIBUTING.md)
- USPS: https://pe.usps.com/text/pub28/ ; https://postalpro.usps.com/certifications/cass ; https://www.usps.com/business/web-tools-apis/ ; github.com/USPS/api-examples
- FGDC: https://fgdc.gov/standards/projects/address-data ; ISO 19160: https://committee.iso.org/sites/tc211/home/standards-in-action/addressing.html
- Placekey: https://docs.placekey.io , placekey-py ; OLC: https://github.com/google/open-location-code ; versions: PyPI/GitHub APIs
- Overture: https://docs.overturemaps.org/guides/places/ , /gers/ ; taxonomy CSVs; S3 listing
- NAICS: https://www.census.gov/naics/ (2022 codes xlsx) ; FR docs 2024-30060, 2026-14086 ; ISIC: https://unstats.un.org/unsd/classifications/Econ/ISIC.cshtml
- https://schema.org/LocalBusiness ; https://download.geonames.org/export/dump/readme.txt ; Wikidata API + https://query.wikidata.org/sparql
