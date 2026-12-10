---
name: geo-sourcing-kit
description: Use the gsk CLI or gsk-mcp tools to classify data licenses into risk tiers, keep the source compliance register and ATTRIBUTION.md, date place openings and closures from Wayback captures, sweep ArcGIS/Socrata/CKAN portals, extract schema.org business facts from one page, find candidate place matches between two datasets, and design and score ISO 19157 quality audits.
---

# geo-sourcing-kit

Prefer the MCP tools when `geo-sourcing-kit` is connected; otherwise call `gsk --json …` via Bash.
Default register file: `sources/register.json` (pass `register_path` / `--register` to change it).

## Common flows
- New license or ToS string: `license_classify`. Red means never use; yellow means counsel; unknown is yellow.
- New source: `register_add` with method, method_allowed, personal_data, region, country_rules and the path of
  the saved dated license copy. Then `register_check`. Ask the named person before `register_sign_off`; the tool
  refuses red, sourcing-lead on yellow, and unanswered intake questions.
- Before release: `register_check` (must be clean for sources in use), then `register_attribution` with `out`
  to write ATTRIBUTION.md. Read the share-alike warnings: ODbL merging is a leadership decision.
- Did a place close or move? `wayback_snapshots` on its page or store-locator URL; read `status_changes` and
  `hint`, then `wayback_closest` for a specific date. Triangulate with other dated sources before concluding.
- Find candidate sources: `portal_arcgis` on a county/city `.../rest/services` URL (keep `max_requests` low),
  `portal_socrata` with a domain, `portal_ckan` on a CKAN base (data.europa.eu and catalog.data.gov handled).
  Flagged `copyrightText` / `licenseInfo` must be read and recorded before use.
- Business site facts: register the site first (method crawl), then `jsonld_extract` on one URL. It refuses
  when robots.txt disallows. Facts only.
- Conflation candidates: `match_candidates` on two point files (GeoJSON or CSV lat/lon). Review pairs; do not
  auto-merge chains (shared domains) or multi-matched records.
- Audit: `quality_sample_size` (p=0.9, margin 0.03, 95 % -> 385 per stratum), `quality_sample` with strata and
  `out` for the template, fill it, then `quality_score` for precision/recall/attribute/positional accuracy
  with Wilson intervals and ISO 19157-1 labels.

## Limits
- Network calls are single GETs to public APIs; no bulk crawling and no data downloads.
- Not legal advice: tiers are triage. Yellow goes to counsel with a risk memo.
