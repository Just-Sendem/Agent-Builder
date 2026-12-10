# Change detection and OSINT tradecraft

_Last verified: 2026-12-10. Covers JD items: detect closures/openings/relocations/rebrands and combine change signals (permits, license lapses, web/social activity, review velocity, imagery) into a per-place confidence score; web research (search operators, Wayback CDX, Common Crawl, JSON-LD, sitemaps, Playwright/Scrapy within approved sources); GTFS/GTFS-RT, GBFS, store locators; dating facts; triangulation; imagery interpretation; trap streets and paper towns; documentation; where clever turns unlawful; sleuthing session; Wayback/Common Crawl yellow tier._

## What it is and when the role uses it
Each place is an investigation: open or not, where, under what name, since when. Use it when sources conflict, when building the change-signal pipeline, and in the live sleuthing session. Output: a dated status, a confidence score, and an evidence log a colleague or lawyer can reproduce.

## Key concepts
- **Event types**: `opened`, `closed_temp`, `closed_perm`, `relocated` (keep ID, move geometry), `rebranded` (same site and operator: keep ID, old name to history), `replaced` (new business at old site, new holder: retire ID, mint new). Overture `operating_status`: `open`, `temporarily_closed`, `permanently_closed` (always `confidence` 0); null by default since 2026-05-20, so blank = unknown.
- **Independent signals**: neither copied the other (a directory that scraped the brand site does not confirm it).
- **Event vs observation date**: capture and imagery dates bound the event ("open on D1, gone by D2"); record both.
- **Trap street / paper town**: a fictitious feature planted to prove copying. Agloe, NY (General Drafting for Esso, first shown 1925); Argleton, Lancashire (Tele Atlas data on Google Maps, reported 2008, gone by May 2010). Ordnance Survey proved AA copying from stylistic fingerprints (e.g. road widths), not planted errors; AA settled in 2001 for £20m. A feature only one commercial map has, and the ground lacks, is a red flag.
- **OSM lifecycle tags**: `disused:shop=*`, `was:amenity=*`, `end_date=*`, `check_date=*` record closures and last survey.

## Procedures and commands
Wayback CDX (statuscode `-` = revisit/dedup record):
```bash
# captures of one URL, one row per day
curl -s 'https://web.archive.org/cdx/search/cdx?url=example.com/locations/main-st&output=json&fl=timestamp,original,statuscode,digest,mimetype&from=2023&to=2026&collapse=timestamp:8'
# variants: &collapse=digest (content changes only)  &filter=!statuscode:200  &fastLatest=true&limit=-5
# every URL ever seen under a path
curl -s 'https://web.archive.org/cdx/search/cdx?url=example.com/stores/&matchType=prefix&collapse=urlkey&output=json&fl=original,timestamp'
# closest capture to a date; raw bytes via id_
curl -s 'https://archive.org/wayback/available?url=example.com&timestamp=20240601'
curl -sI 'https://web.archive.org/web/20200101231047id_/https://example.com/'   # shows x-archive-orig-last-modified
gsk wayback snapshots example.com/locations/main-st --from 2023 --to 2026   # adds last-200 / first-failure window
```
Also: `matchType=exact|prefix|host|domain`, `filter=[!]field:regex` (repeatable; Common Crawl's pywb uses `=`/`~` modifiers), `limit=-N`, `showResumeKey=true`/`resumeKey=`, `page=`/`showNumPages=true`. Dates: 1 to 14 digits `yyyyMMddhhmmss`. TimeMap: `https://web.archive.org/web/timemap/link/<url>`.

Common Crawl (roughly monthly crawls):
```bash
curl -s https://index.commoncrawl.org/collinfo.json | jq -r '.[0].id'     # CC-MAIN-2026-47 on 2026-12-10
curl -s 'https://index.commoncrawl.org/CC-MAIN-2026-47-index?url=example.com/stores/*&output=json&filter==status:200&limit=50'
# one record: filename/offset/length from the index row
curl -s -r $OFF-$((OFF+LEN-1)) "https://data.commoncrawl.org/$FILENAME" | gunzip
cdxt --cc --limit 10 --filter '=status:200' iter 'example.com/*'          # pip install cdx_toolkit
```
Index server often 504s (did on 2026-12-10); for bulk use Athena (us-east-1) on `s3://commoncrawl/cc-index/table/cc-main/warc/` (partitions `crawl`, `subset`; columns `url`, `fetch_time`, `fetch_status`, `warc_filename`, `warc_record_offset`, `warc_record_length`).

HTTP freshness, sitemaps, JSON-LD:
```bash
curl -sI https://example.com/stores/123 | grep -iE '^(last-modified|etag|date):'
curl -s -H 'If-None-Match: "abc"' -o /dev/null -w '%{http_code}\n' https://example.com/stores/123   # 304 = unchanged
curl -s https://example.com/robots.txt | grep -i '^sitemap:'
python -c "import advertools as adv; print(adv.sitemap_to_df('https://example.com/sitemap.xml')[['loc','lastmod']])"
gsk jsonld https://example.com/stores/123     # checks robots.txt, returns LocalBusiness fields
python -c "import sys,extruct,requests; U=sys.argv[1]; print(extruct.extract(requests.get(U).text, base_url=U, syntaxes=['json-ld','microdata'], uniform=True))" https://example.com/stores/123
```
schema.org fields: `name`, `address`, `geo`, `telephone`, `openingHoursSpecification`, `specialOpeningHoursSpecification` (`validFrom`/`validThrough`: temporary closures), `branchCode`, `parentOrganization`, `sameAs`, `foundingDate`, `dissolutionDate`. Diff the locator sitemap monthly: new `loc` = candidate opening, dropped `loc` = candidate closure.

Transit and micromobility feeds:
```bash
curl -sL https://files.mobilitydatabase.org/feeds_v2.csv -o feeds.csv        # GTFS/GTFS-RT/GBFS catalog
curl -s https://api.mobilitydatabase.org/v1/tokens -H 'Content-Type: application/json' -d '{"refresh_token":"'$MDB_REFRESH'"}'
curl -s 'https://api.mobilitydatabase.org/v1/gtfs_feeds?country_code=US&subdivision_name=Oregon' -H "Authorization: Bearer $TOKEN"
curl -s https://raw.githubusercontent.com/MobilityData/gbfs/master/systems.csv   # GBFS auto-discovery URLs
```
Access tokens last 1 hour; `/v1/gbfs_feeds` and `/v1/gtfs_rt_feeds` take the same filters. GTFS: `feed_info.txt` `feed_start_date`/`feed_end_date`/`feed_version`; diff stops between datasets (`/v1/gtfs_feeds/{id}/datasets`, checked daily, new dataset only when the feed changes). GTFS-RT Service Alerts announce stop closures. GBFS (v3.1 current, v3.2-RC): `gbfs.json` discovery, `last_updated` on every file. Seasonal shutdown: feeds stay up (no 404), `station_status.json` `is_installed:false`. Permanent: `termination_date` in `system_information.json`, then `410` after 30 days.

Google operators (documented): `"phrase"`, `-word`, `site:`, `filetype:`, `before:`/`after:` (year or YYYY-MM-DD); no space after the colon. `cache:` died Sept 2024; use Wayback. Patterns: `site:<city>.gov "<name>" filetype:pdf` (permits, minutes), `"<old name>" "formerly" after:2025-01-01`, `"<address>" "grand opening"`.

Imagery cues (kb/13): roof added/removed, rooftop units, signage, parking fill and striping, construction fencing, cleared lot. Evidence and tracing only from licensed imagery (Sentinel-2, Landsat, NAIP, Mapillary/Panoramax); never trace or store Google/Apple imagery or Street View.

**Sleuthing a place (~6 min each in a 10-place session)**: (1) our record, Overture `operating_status`/`confidence`, OSM lifecycle tags; (2) brand site JSON-LD, locator sitemap, headers; (3) Wayback CDX last-200/first-change window; (4) regulator: license, permit, inspection, corporate filing; (5) dated search (`after:`), local news, official social; (6) dated licensed imagery; (7) status, window, confidence, which independent sources agreed.

**Evidence log** (row per finding): `place_id, claim, value, source_url, archive_url, source_type, observed_at, event_window, method (manual|cdx|api|feed|imagery|call), license/terms, independent_of, analyst, confidence`. Archive each decisive source (`https://web.archive.org/save/<url>`) or keep a dated screenshot.

**Signal model.** Log-odds the place is open at the listed location, each signal decayed by age:
`logit(p) = prior + Σ wᵢ · exp(-ageᵢ / τᵢ)`; publish `p`, event type and evidence.

| Signal | Direction | Start weight | τ (days) |
|---|---|---|---|
| Owner/brand feed or claim says closed | closed | -4.0 | 365 |
| Govt license lapsed (liquor, health, business) | closed | -2.0 | 180 |
| Page 404/410 or dropped from sitemap after 200s | closed | -1.5 | 120 |
| Phone disconnected | closed | -2.0 | 90 |
| Imagery: signage gone, lot empty, new tenant | closed/replaced | -2.0 | 365 |
| New permit, inspection or license at address | opening/active | +1.5 | 180 |
| Fresh JSON-LD hours, sitemap `lastmod`, social post | active | +1.0 | 60 |
| Review velocity to 0 after steady flow (official API counts) | closed | -1.0 | 90 |
| Field or phone verification "open" | active | +3.0 | 180 |

Weights are starting priors: refit quarterly by logistic regression on audited outcomes (`gsk quality score`) per category and region. Change status only when two independent signals agree, or one with |w| ≥ 3.

## Decision rules
- Closure: needs two independent sources, or one first-party source (owner, brand, regulator). A dead website alone = "unverified".
- Relocation: same operator (license holder, phone, domain or brand store ID) at a new address within the window; otherwise closed + new place.
- Date events as a window `[last seen open, first seen changed]`, never a guessed date.
- Conflicting evidence: keep status, lower confidence, queue field or phone verification.
- Wayback/Common Crawl date facts; never copy their text or images (yellow tier).
- Scrape only if the site is on the approved list, robots.txt allows the path, terms do not forbid it, and you take facts only. Scrapy: `ROBOTSTXT_OBEY = True`, `AUTOTHROTTLE_ENABLED = True`, `DOWNLOAD_DELAY >= 1`, honest `USER_AGENT` with contact. Playwright (JS locators): same rules; it ignores robots.txt, so check it yourself; no stealth plugins.
- Where clever turns unlawful. Never: log in, use others' accounts, solve or bypass CAPTCHAs, rotate IPs or user agents to dodge limits or blocks, scrape Google/Apple/Bing Maps, Yelp or TripAdvisor, keep Google Places content past its caching terms (place IDs may be kept (verify)), trace Google/Apple imagery or Street View, or use leaked data. Public pages can carry binding terms (hiQ lost on contract; Meta v. Bright Data turned on exact terms; Ryanair v PR Aviation). See kb/15; if unsure, stop and write a risk memo.

## Pitfalls
- `Last-Modified` on dynamic pages is often "now"; trust it for static files, PDFs and images only.
- Wayback `-` (revisit) and 3xx rows: follow to the final capture before calling a page dead. A redesign changes every URL and looks like mass closure.
- Sitemap `lastmod` is often regenerated nightly; if all values match, ignore it.
- Aggregators echo: five directories saying "closed" may be one source.
- Temporary closures (renovation, seasonal) get marked permanent.
- A trap feature or competitor typo in our data means copying: find the source, purge, record.
- Sole-trader and home-business findings are personal data; minimize (kb/15).

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Common Crawl latest crawl | CC-MAIN-2026-47 (Nov 2026) | 2026-12-10 |
| GBFS | v3.1 (v3.2-RC) | 2026-12-10 |
| schema.org | 30.1 (2026-09-16) | 2026-12-10 |
| extruct | 0.18.0 | 2026-12-10 |
| advertools | 0.18.0 | 2026-12-10 |
| cdx_toolkit | 0.9.39 | 2026-12-10 |

## Sources
- Wayback CDX: https://github.com/internetarchive/wayback/blob/master/wayback-cdx-server/README.md
- Common Crawl: https://index.commoncrawl.org/ , https://commoncrawl.org/columnar-index , https://github.com/cocrawler/cdx_toolkit
- RFC 9110: https://www.rfc-editor.org/rfc/rfc9110 ; RFC 9309: https://www.rfc-editor.org/rfc/rfc9309 ; sitemaps: https://www.sitemaps.org/protocol.html
- schema.org: https://schema.org/LocalBusiness
- GBFS: https://github.com/MobilityData/gbfs ; Mobility Database API: https://github.com/MobilityData/mobility-feed-api
- Google search operators: https://support.google.com/websearch/answer/2466433
- Overture: https://docs.overturemaps.org/schema/reference/places/place , https://docs.overturemaps.org/blog/2026/05/20/release-notes/
- Trap streets, OS/AA: https://en.wikipedia.org/wiki/Trap_street , https://en.wikipedia.org/wiki/Agloe,_New_York , https://en.wikipedia.org/wiki/Argleton
- `cache:` retired: https://searchengineland.com/google-search-completely-kills-the-cache-feature-446904 ; schema.org releases: https://schema.org/docs/releases.html ; pywb filter syntax: https://github.com/webrecorder/pywb/blob/main/docs/manual/cdxserver_api.rst
