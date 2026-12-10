# OpenStreetMap: data, tooling and ODbL in practice

_Last verified: 2026-12-10. Covers JD items: JOSM, iD, Overpass API/Turbo, osmium-tool, osm2pgsql, Pyosmium (Osmose, OSMCha, MapRoulette, Imposm familiarity), OSM PBF, OSM tagging scheme, OSM IDs, OSM governance (OSMF, ODbL, community guidelines, import and organised-editing policies), ODbL derivative/collective/produced work, attribution and share-alike in product/tiles/APIs, ODbL strategy decision, green-tier OSM conditions, visible OSM record._

## What it is and when the role uses it
OSM is the largest open map (weekly planet PBF 90 GB, Dec 2026), volunteer-edited, ODbL 1.0. The OSMF (UK non-profit, member-elected board) runs it; its Data Working Group (DWG) handles disputes and bad imports, the Licensing WG the licence. Tags are conventions: wiki Map Features, proposals, taginfo usage. The role pulls it as a base layer (directly or via Overture), mines POIs, addresses and closure signals, contributes fixes, and decides how OSM may mix with our data without share-alike.

## Key concepts
- **Elements**: node, way (≤2,000 nodes), relation (≤32,000 members); areas = closed ways with area tags or `type=multipolygon` relations. API 0.6, ≤10,000 changes per changeset.
- **IDs**: per-type integers (`n123`, `w123`, `r123`); splits, merges and redraws change them. Not entity IDs; keep `type+id+version` as source reference.
- **Tags**: free-form `key=value`. POI keys: `amenity`, `shop`, `tourism`, `office`, `craft`, `healthcare`, `leisure`; plus `name`, `brand`, `brand:wikidata`, `addr:*`, `opening_hours`, `phone`, `website`, `check_date` (3.8 M uses).
- **Lifecycle prefixes**: `disused:shop=*` (closed, premises intact), `was:`, `abandoned:`, `demolished:`, `construction:`: closure signals, never open POIs.
- **Replication**: minutely/hourly/daily `.osc.gz` diffs plus `state.txt`. Attic data (history) exists from 2012-09-12.
- **ODbL terms**: *Derivative Database* = based on OSM, incl. alterations; *Collective Database* = unmodified OSM among independent databases (the others stay yours, s4.5); *Produced Work* = image/text made from the data (s4.3 notice). Use within entities you control (>50% or direction) is not "Public".
- **s4.6**: public use of a Derivative Database, or a Produced Work from one, requires offering the whole Derivative Database **or** a file of alterations (or the algorithm), free online. s4.7: no DRM unless an unrestricted parallel copy exists.

## Procedures and commands
Get data (production path, not Overpass):
```bash
# Geofabrik: take paths from the index, don't guess
curl -s https://download.geofabrik.de/index-v1-nogeom.json | jq -r '.features[].properties|select(.id=="us/texas").urls'
curl -LO https://download.geofabrik.de/north-america/us/texas/texas-latest.osm.pbf
curl -LO https://planet.openstreetmap.org/pbf/planet-latest.osm.pbf   # 90 GB, weekly
osmium fileinfo -e texas-latest.osm.pbf   # bbox, counts, last timestamp
```
osmium-tool 1.19:
```bash
osmium extract -p city.geojson texas-latest.osm.pbf -o city.osm.pbf   # or -b minlon,minlat,maxlon,maxlat
osmium tags-filter city.osm.pbf nwr/amenity nwr/shop nwr/tourism nwr/office nwr/craft nwr/healthcare -o pois.osm.pbf
osmium tags-filter city.osm.pbf nwr/disused:shop nwr/was:shop -o closed.osm.pbf
osmium export pois.osm.pbf -f geojsonseq -u type_id -a id,version,timestamp -o pois.geojsonseq
osmium getid -r texas-latest.osm.pbf r<RELATION_ID> -o boundary.osm   # with members
osmium derive-changes old.osm.pbf new.osm.pbf -o delta.osc
```
Keep a file fresh (pyosmium 4.4): `pyosmium-up-to-date texas-latest.osm.pbf` (≈1 GB per run, `--size` to raise; exit 0 = current, 1 = more pending, loop). Change files: `pyosmium-get-changes -O base.osm.pbf -f seq.state`, then `pyosmium-get-changes -f seq.state -o new.osc.gz` (exit 3 = nothing new).

pyosmium streaming (`with_areas()` also yields closed ways again as areas; skip `o.is_way()` to avoid doubles):
```python
import osmium
fp = (osmium.FileProcessor("pois.osm.pbf").with_areas()
      .with_filter(osmium.filter.KeyFilter("amenity", "shop"))
      .with_filter(osmium.filter.GeoInterfaceFilter()))
for o in fp:
    g = o.__geo_interface__["geometry"]; tags = dict(o.tags)
```
osm2pgsql 2.3 flex (2.0.0 deprecated the pgsql output and removed `add_row()`; use `insert()`):
```lua
-- pois.lua
local pois = osm2pgsql.define_table({ name = 'osm_pois',
  ids = { type = 'any', id_column = 'osm_id', type_column = 'osm_type' },
  columns = { { column = 'class', type = 'text' }, { column = 'subclass', type = 'text' },
    { column = 'name', type = 'text' }, { column = 'tags', type = 'jsonb' },
    { column = 'geom', type = 'point', projection = 4326, not_null = true } } })
local KEYS = { 'amenity', 'shop', 'tourism', 'office', 'craft', 'healthcare' }
local function cls(t) for _, k in ipairs(KEYS) do if t[k] then return k, t[k] end end end
local function add(o, g) local c, s = cls(o.tags)
  if c then pois:insert({ class = c, subclass = s, name = o.tags.name, tags = o.tags, geom = g }) end end
function osm2pgsql.process_node(o) add(o, o:as_point()) end
function osm2pgsql.process_way(o) if o.is_closed then add(o, o:as_polygon():centroid()) end end
function osm2pgsql.process_relation(o)
  if o.tags.type == 'multipolygon' then add(o, o:as_multipolygon():centroid()) end end
```
```bash
osm2pgsql -d osm -O flex -S pois.lua --slim -C 4000 texas-latest.osm.pbf  # planet: --flat-nodes /data/nodes.bin
osm2pgsql-replication init -d osm --osm-file texas-latest.osm.pbf
osm2pgsql-replication update -d osm -- -O flex -S pois.lua   # args after -- go to osm2pgsql
```
Overpass QL (ad-hoc checks; overpass-turbo.eu or POST):
```
[out:json][timeout:60];
area["name"="Austin"]["boundary"="administrative"]["admin_level"="8"]->.a;
nwr["amenity"~"^(cafe|restaurant)$"](area.a)(newer:"2026-11-01T00:00:00Z");
out center tags;
```
- Attic `[date:"2024-01-01T00:00:00Z"]`; diffs `[adiff:"t1","t2"]`; relation area id = id + 3600000000 (prefer `map_to_area`). Turbo: `{{geocodeArea:Austin}}`, `{{bbox}}`.
- Tag usage before category mapping: `curl "https://taginfo.openstreetmap.org/api/4/key/values?key=shop&sortname=count&sortorder=desc&rp=50&page=1"` (`page` required).

QA and editing: JOSM for bulk/import work (run its validator), iD for single fixes. Osmose (osmose.openstreetmap.fr): QA issues by area; OSMCha (osmcha.org): changeset review; MapRoulette (maproulette.org): micro-task challenges, e.g. suspected closures. Imposm 0.14.2: mapping-file alternative to osm2pgsql for tile databases.

Register OSM once: `gsk register add` (license `ODbL-1.0`), then `gsk register attribution` for ATTRIBUTION.md.

## Decision rules
- Bulk/recurring pulls: planet or Geofabrik + osmium/osm2pgsql. Main Overpass (overpass-api.de) is "for use by the OSM community only", commercial apps are against policy, guidance is ~10,000 requests and ~1 GB per day; it rate-limits (HTTP 429, verify) and permanently bans heavy clients. One-off checks only; else self-host or buy.
- Substantial Guideline (2014-06-06): insubstantial = <100 features one-off, or an area of ≤1,000 inhabitants. Systematic extraction (all eating places in an area) is substantial; repeated small pulls count as one big one.
- Mixing with our place data (ODbL strategy):
  - Horizontal Map Layers (2014-06-06): OSM roads plus our own restaurants (all OSM restaurants excluded with best reasonable effort) keeps our layer ours. Same feature type from both, or adding "restaurants missing from OSM", makes what you add share-alike.
  - Collective Database Guideline (2016-06-17): per feature type or property, all OSM or no OSM (within a regional cut). Joining by key is allowed (our phone numbers attached to OSM restaurants). Merging and deduplicating a proprietary POI list with OSM is **not** covered and may make a Derivative Database: that is our conflation case, so counsel plus a leadership decision before public use.
  - Regional Cuts (2014-06-06): OSM in one region, other data elsewhere, is fine with a clear country-or-larger boundary, no holes, no cherry-picking.
- Geocoding (Geocoding Guideline, 2017-08-24): individual results may be stored and mixed with proprietary data; a systematic collection used as a general-purpose geodatabase is derivative. Credit OSM in the geocoder and app.
- Tiles: raster/PDF/SVG images are Produced Works (notice only). The Produced Work Guideline (2014-06-06) is silent on vector tiles; output "intended for the extraction of the original data" is a database, so treat vector tiles and APIs returning OSM attributes as databases (confirm with counsel). A Produced Work from a Derivative Database still triggers s4.6.
- Trivial transformations (filtering, reprojection, format conversion, generalization, label placement) add nothing to share; any non-OSM input disqualifies.
- Attribution (Attribution Guidelines, 2021-06-25): "OpenStreetMap" linked to `https://www.openstreetmap.org/copyright`, visible without interaction. Interactive maps: corner credit; may collapse on interaction or after 5 s if an (i) button keeps it reachable. Datasets/APIs: credit plus ODbL text or link in README/metadata. ML models: README or download page; a substantial-extract training set is a Derivative Database.
- Contributing: survey or permitted imagery only, never Google/Apple/commercial maps (the API blocklists Google, HERE, Yandex, Mapy.cz, 2GIS, VWorld imagery). No vendor data without an ODbL-compatible license.
- Team editing: Organised Editing Guidelines (2018-11-15): wiki page under `Organised_Editing/Activities/`, unique changeset hashtag, accounts linked, community told ≥2 weeks ahead, replies within 2 working days.
- Visible OSM record: personal account, sourced changeset comments, a local chapter or HOT Tasking Manager (tasks.hotosm.org).
- OSM is green tier only while attribution ships wherever shown, the share-alike position (separate layers or ODbL on combined data) is in the register, and no OSM/proprietary merge goes public without counsel.
- Imports: Import Guidelines: ODbL-compatible license or written permission, wiki plan, local buy-in, Community Forum review 14 days before upload, `<username>_Import` account, conflation. The DWG stops/reverts violators and can block accounts.

## Pitfalls
- Closed way ≠ area: tags decide. Without node locations (`with_locations()`, `-C`/`--flat-nodes`) ways have no geometry.
- Extract edges: keep `osmium extract`'s default `complete_ways` (or `-s smart` for multipolygons); check `location.valid()`.
- User names/uids (Geofabrik `-internal` files, OSM login) are GDPR personal data; drop them.
- Updates need `--slim` without `--drop`.
- `check_date`, timestamps and lifecycle tags are signals, not truth; coverage is uneven.
- Trivial Transformations page says "proposal stage"; the OSMF index lists it as endorsed. Cite as guidance, not settled policy.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| osmium-tool | 1.19.0 (2026-01-18) | 2026-12-10 |
| osm2pgsql | 2.3.1 (2026-07-05) | 2026-12-10 |
| pyosmium (PyPI `osmium`) | 4.4.0 (2026-12-10) | 2026-12-10 |
| Imposm | 0.14.2 (2025-05-12) | 2026-12-10 |
| iD | 2.43.0 (2026-12-09) | 2026-12-10 |
| JOSM | tested 19700, latest 19729 | 2026-12-10 |
| Overpass API | 0.7.62.11 (2026-03-11) | 2026-12-10 |
| OSM API / ODbL | 0.6 / 1.0 | 2026-12-10 |

## Sources
- ODbL 1.0: https://opendatacommons.org/licenses/odbl/1-0/
- OSMF Community Guidelines: https://osmfoundation.org/wiki/Licence/Community_Guidelines and its sub-pages (Substantial, Horizontal Map Layers, Regional Cuts, Collective Database, Geocoding, Produced Work, Trivial Transformations)
- Attribution Guidelines: https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
- Organised Editing Guidelines: https://osmfoundation.org/wiki/Organised_Editing_Guidelines
- Import Guidelines: https://wiki.openstreetmap.org/wiki/Import/Guidelines
- Overpass: https://wiki.openstreetmap.org/wiki/Overpass_API and `/Overpass_API/Overpass_QL` ; limits: https://dev.overpass-api.de/overpass-doc/en/preface/commons.html ; releases: https://dev.overpass-api.de/releases/
- osmium: https://osmcode.org/osmium-tool/manual.html ; pyosmium: https://docs.osmcode.org/pyosmium/latest/ ; osm2pgsql: https://osm2pgsql.org/doc/manual.html , https://osm2pgsql.org/releases/2-0-0.html
- Geofabrik index: https://download.geofabrik.de/index-v1-nogeom.json ; API limits and imagery blocklist: https://api.openstreetmap.org/api/capabilities
- Versions: GitHub releases (osmcode, osm2pgsql-dev, omniscale/imposm3, openstreetmap/iD), https://josm.openstreetmap.de/latest , /tested, https://pypi.org/project/osmium/
