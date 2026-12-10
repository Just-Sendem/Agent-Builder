# Imagery and street-level imagery

_Last verified: 2026-12-10. Covers JD items: Sentinel-2, Landsat, NAIP, STAC catalogs and APIs; Planet/Maxar pointer, Google Earth Engine, Planetary Computer, object detection on imagery; Mapillary API and detections; KartaView, Panoramax; rio-tiler; COG; remote-sensing fundamentals; imagery as footprint precedence source; imagery change and imagery dates as signals; reading roofs, parking, signage, construction; ML feature extraction; faces and plates; appendix rows NAIP/Landsat/Sentinel (green), CC BY-SA Mapillary (yellow), no tracing from Google/Apple imagery (red)._

## What it is and when the role uses it
Uses: (1) trace or check footprints, (2) date and corroborate openings, closures and construction, (3) read street-level signage to verify a place. Register every imagery source before anyone traces from it. Vendors (Vantor ex-Maxar, Planet, Nearmap) kb/07; signals kb/12; law kb/15.

## Key concepts
- **GSD**: ground sample distance (pixel size). Sentinel-2 10 m (B02 blue, B03 green, B04 red, B08 NIR), 20 m red-edge/SWIR; Landsat 8/9 30 m multispectral, 15 m pan; NAIP 60 cm, 30 cm in a growing number of states (seen since 2021). Storefronts need < 0.5 m or street-level.
- **Sentinel-2**: 2C (launched 2024-09-05) and 2B nominal; 2A extension campaign to 2026-12-31. L2A = surface reflectance plus `SCL` scene classes. MGRS tiles (e.g. `T14RPU`).
- **Landsat Collection 2**: 8 and 9 operating (8-day combined revisit); 7 decommissioned 2025-06-04. Level-2 (`SR_B*`, `ST_B10`) from 1982; Level-1 back to 1972.
- **NAIP**: USDA FSA leaf-on aerial, 4 bands (R,G,B,NIR), each state at least every 3 years. File names carry the date: `m_3009742_se_14_060_20220608` = 60 cm, 2022-06-08. Native CRS is NAD83 UTM (e.g. EPSG:26914), not WGS 84.
- **STAC**: Catalog / Collection / Item / Asset JSON plus `POST /search` (`collections`, `bbox`, `datetime`, `query`, `sortby`). **COG**: tiled GeoTIFF with overviews, read by HTTP range requests.
- **Requester pays**: `s3://usgs-landsat`, `s3://naip-analytic`; GDAL needs `AWS_REQUEST_PAYER=requester`.
- **Interpretation cues**: new roof or slab between dates = construction; graded soil = site prep; lot empty across several dates = likely closed; sign blank or replaced = closure or rebrand; cars and lit sign recently = open. Compare same season.
- **Mapillary** (Meta): API v4 `https://graph.mapillary.com`. Images CC BY-SA 4.0 (Terms s.3(b); some datasets may carry other licenses, e.g. CC BY-NC-SA). **Detections** = per-image segmentations; **map features** = triangulated objects with `first_seen_at`/`last_seen_at`. Faces and plates auto-blurred.
- **KartaView** (ex-OpenStreetCam; Telenav, to Grab Dec 2019): images CC BY-SA 4.0; no batch download (verify current API and terms).
- **Panoramax**: federated open-source street-level platform; IGN and OSM France run the main instances; STAC 1.1.0 API; meta-catalog `api.panoramax.xyz` harvests public instances. License **per instance**: most CC-BY-SA-4.0, IGN `etalab-2.0`, `vee` CC0-1.0, `foxel` CC-BY-NC-SA-4.0 (red for us). OSM France allows non-photo derivatives under CC BY or ODbL. Blurring of faces/plates (verify per instance).
- **Tracing permission**: granted per provider and purpose. Esri lets users "trace features and validate edits" on World Imagery for OSM; other use stays under Esri's terms.

## Procedures and commands
Endpoints (checked live 2026-12-10):
| Catalog | STAC root | Useful collections |
|---|---|---|
| Earth Search (Element 84, AWS) | `https://earth-search.aws.element84.com/v1` | `sentinel-2-c1-l2a` (COG), `landsat-c2-l2`, `naip` (items to 2023), `cop-dem-glo-30` |
| Planetary Computer | `https://planetarycomputer.microsoft.com/api/stac/v1` | `naip` (to 2025), `sentinel-2-l2a`, `landsat-c2-l2`; assets need signing |
| Copernicus Data Space (CDSE) | `https://stac.dataspace.copernicus.eu/v1` | `sentinel-2-l2a`, `sentinel-2-l1c` (JP2 in `s3://eodata`, login needed) |
| USGS LandsatLook | `https://landsatlook.usgs.gov/stac-server` | `landsat-c2l2-sr`, `landsat-c2l1` |
| Panoramax | `https://api.panoramax.xyz/api` | `/search?bbox=...`, instance list `/api/instances` |

Search and read (ran 2026-12-10, pystac-client 0.9.1, rio-tiler 9.6.1):
```python
from pystac_client import Client
import planetary_computer as pc
from rio_tiler.io import Reader, STACReader
bbox = [-97.75, 30.26, -97.73, 30.28]
pcat = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
naip = pcat.search(collections=["naip"], bbox=bbox, sortby="-datetime", max_items=3).item_collection()
with Reader(naip[0].assets["image"].href) as src:          # 4 bands: pick RGB
    img = src.part(bbox, bounds_crs="EPSG:4326", dst_crs="EPSG:4326", max_size=1024, indexes=(1, 2, 3))
    open("naip.png", "wb").write(img.render(img_format="PNG"))
es = Client.open("https://earth-search.aws.element84.com/v1")
s2 = es.search(collections=["sentinel-2-c1-l2a"], bbox=bbox, datetime="2026-01-01/2026-12-10",
               query={"eo:cloud_cover": {"lt": 20}}, sortby="-properties.datetime", max_items=10)
for it in s2.items():
    with STACReader(it.get_self_href()) as st:
        print(it.id, st.point(-97.74, 30.27, assets=["red", "nir"]).data)   # NDVI-style change probe
```
CDSE download (token, then S3 or the OData `alternate.https.href` on the STAC asset):
```bash
TOKEN=$(curl -s -d client_id=cdse-public -d grant_type=password -d username="$CDSE_USER" -d password="$CDSE_PASS" \
  https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" -L -o tci.jp2 "<assets.TCI_10m.alternate.https.href>"
# S3 keys: https://eodata-s3keysmanager.dataspace.copernicus.eu/
AWS_ENDPOINT_URL=https://eodata.dataspace.copernicus.eu/ aws s3 ls s3://eodata/Sentinel-2/MSI/L2A/2026/12/09/
```
GDAL / COG:
```bash
AWS_REQUEST_PAYER=requester gdalinfo /vsis3/usgs-landsat/collection02/level-2/standard/oli-tirs/<YYYY>/<path>/<row>/<ID>/<ID>_SR_B4.TIF
gdal_translate -of COG -co COMPRESS=DEFLATE in.tif out_cog.tif
rio cogeo create in.tif out_cog.tif --cog-profile deflate --web-optimized && rio cogeo validate out_cog.tif --strict
```
Mapillary (client token from https://mapillary.com/dashboard/developers; send `Authorization: OAuth $MLY_TOKEN` or `access_token=`):
```bash
# images within 50 m, newest first (radius max 50 m, limit max 50)
curl -s -H "Authorization: OAuth $MLY_TOKEN" "https://graph.mapillary.com/images?lat=30.2672&lng=-97.7431&radius=50&limit=50&fields=id,captured_at,compass_angle,computed_geometry,thumb_1024_url,creator"
# store/advertisement signs in a bbox (< 0.01 sq deg); `object--sign--store` as map feature (verify)
curl -s -H "Authorization: OAuth $MLY_TOKEN" "https://graph.mapillary.com/map_features?bbox=-97.75,30.26,-97.73,30.28&object_values=object--sign--store,object--sign--advertisement&fields=id,object_value,geometry,first_seen_at,last_seen_at&limit=2000"
# detections: geometry = base64 MVT; divide x,y by 4096, scale by image size
curl -s -H "Authorization: OAuth $MLY_TOKEN" "https://graph.mapillary.com/<image_id>/detections?fields=id,value,geometry,created_at"
# coverage tiles (z14 layer `image`): https://tiles.mapillary.com/maps/vtp/mly1_public/2/{z}/{x}/{y}?access_token=$MLY_TOKEN
```
`captured_at` is ms since epoch. A bbox search stops after checking 15,000 images, so tile the area. Limits per app: 10,000 search calls/min, 60,000 entity calls/min, 50,000 tile calls/day.

Earth Engine IDs: `COPERNICUS/S2_SR_HARMONIZED`, `LANDSAT/LC09/C02/T1_L2`, `USDA/NAIP/DOQQ`.

Register each imagery source:
```bash
gsk license classify "CC-BY-SA-4.0"        # yellow: share-alike
gsk register add --id mapillary --name "Mapillary" --license CC-BY-SA-4.0 --terms-url https://www.mapillary.com/terms \
  --method api --method-allowed yes --personal-data yes --lawful-basis "platform-blurred; no unblurring"
```

## Decision rules
- Trace only from imagery whose license names tracing or derivative vectors for commercial use: US public domain (NAIP, USGS, Landsat), Copernicus Sentinel (credit "Contains modified Copernicus Sentinel data [Year]"), or a vendor contract that says derived vectors are ours. Never Google, Apple, Bing or Esri basemaps for our layers; OSM-editor permissions cover OSM contributions only.
- Use imagery as precedence source for **building geometry**, not for names, addresses or hours.
- Catalog: Earth Search for free COGs; PC for newest NAIP; CDSE for authoritative Sentinel.
- A Mapillary store sign with `last_seen_at` in the last 6 months is one corroborating "open" signal, never proof alone. A capture older than the claimed change date is not evidence about that change.
- Keep CC BY-SA imagery and anything derived from it in a separate layer, or accept share-alike (appendix: yellow). Facts read from an image (sign says "Closed") are usable evidence; keep image ID and capture date; never republish the photo without attribution and CC BY-SA.
- For Panoramax, check `properties.license` on every item; drop NC instances.
- Earth Engine: "Unpaid commercial use is not permitted"; use a commercial project or STAC + COG.
- Object detection: prefer open outputs (Microsoft/Google footprints, Overture buildings) before training; else torchgeo or segment-geospatial on licensed imagery, low-confidence detections to human review.

## Pitfalls
- Sentinel-2 at 10 m shows land clearing, new roofs > ~30 m and parking lots; nothing smaller.
- Cloudy scenes: filter `eo:cloud_cover` and mask with `SCL` (3 cloud shadow, 8/9 cloud medium/high, 10 cirrus).
- CRSs: NAIP UTM NAD83, Sentinel/Landsat UTM WGS 84, Mapillary lon/lat. Reproject before measuring offsets.
- Planetary Computer hrefs expire; sign right before reading. CDSE assets are JP2 in `.SAFE` on `s3://eodata`, not COG.
- Date facts by acquisition `datetime` / `captured_at`, never catalog update time. Collection extents can lag items (Earth Search NAIP).
- Mapillary bbox ≥ 0.01 sq deg errors out; error code 100 when 15,000 images were checked without filling `limit`.
- Mapillary Terms s.12: commercial users need safeguards against re-identification/unblurring and report incidents to Meta's vendor-incident address given in s.12; s.11: no apps that substantially replicate Mapillary; logo + link attribution. Blur our own field capture (faces, plates) before it leaves the capture team.
- `gsk license classify` returns yellow/"unknown" for the Copernicus notice; record it with a manual green sign-off citing the notice.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| STAC spec | 1.1.0 (LandsatLook, Panoramax); Earth Search, PC, CDSE report 1.0.0 | 2026-12-10 |
| pystac-client / pystac | 0.9.1 / 1.16.1 | 2026-12-10 |
| rio-tiler / rio-cogeo / rasterio | 9.6.1 / 7.0.4 / 1.5.2 | 2026-12-10 |
| earthengine-api / torchgeo / segment-geospatial | 1.7.56 / 0.10.1 / 1.6.0 | 2026-12-10 |
| Sentinel-2 | 2B + 2C nominal, 2A extension to end 2026; 2D launch date (verify) | 2026-12-10 |
| Landsat / Mapillary | 8 and 9, Collection 2 / Graph API v4 | 2026-12-10 |

## Sources
- CDSE Token and S3: https://documentation.dataspace.copernicus.eu/APIs/Token.html ; https://documentation.dataspace.copernicus.eu/APIs/S3.html
- Sentinel-2A extension: https://sentinels.copernicus.eu/-/sentinel-2a-extension-campaign-prolonged-until-the-end-of-2026 ; 2C launch: https://en.wikipedia.org/wiki/Sentinel-2
- Sentinel licence: https://ads.atmosphere.copernicus.eu/licences/ec-sentinel
- Landsat 7 decommissioned: https://www.usgs.gov/news/national-news-release/end-era-landsat-7-decommissioned-after-25-years-earth-observation
- Requester pays: https://registry.opendata.aws/naip/ ; https://registry.opendata.aws/usgs-landsat/
- Live STAC roots above; PyPI for versions
- rio-cogeo CLI: https://cogeotiff.github.io/rio-cogeo/CLI/
- Earth Engine access: https://developers.google.com/earth-engine/guides/access
- Mapillary API v4: https://www.mapillary.com/developer/api-documentation ; Terms: https://www.mapillary.com/terms
- Panoramax: https://wiki.openstreetmap.org/wiki/Panoramax ; https://api.panoramax.xyz/api/instances
- KartaView: https://wiki.openstreetmap.org/wiki/KartaView
- Esri World Imagery for OSM: https://wiki.openstreetmap.org/wiki/Esri
