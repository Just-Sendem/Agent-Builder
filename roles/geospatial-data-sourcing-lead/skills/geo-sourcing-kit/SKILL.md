---
name: geo-sourcing-kit
description: Use when you need to run the bundle's own gsk tool: classify a license, add or check a source in the compliance register, generate ATTRIBUTION.md, date a closure from Wayback captures, sweep an open-data portal, pull business facts from one web page, match two place files, or design and score a quality audit.
---

# Operate the geo-sourcing-kit (`gsk` / `gsk-mcp`)

## Inputs
- The task and its object: a license string, a source (name, URL, terms URL, license, collection method,
  region), a URL to date, a portal URL or search term, a web page, two point files, or a dataset to audit.
- The register path. Default `sources/register.json` in the project; ask if the project keeps it elsewhere.
- Tool availability: `gsk-mcp` connected (see `.mcp.json`), else `gsk` on PATH. If neither, install from
  `mcp/geo-sourcing-kit/` with `pip install -e '.[match]'` (ask first if the environment is shared).

## Procedure
1. Pick the command from the table in `mcp/geo-sourcing-kit/README.md`. Prefer MCP tools; with Bash always use
   `gsk --json …` and check the exit code (1 = failed check or error, 2 = bad arguments).
2. License question: `license_classify "<string>"`. Report tier, commercial use, share-alike, attribution and
   the notes. Unknown or proprietary means yellow: read the actual text before saying more.
3. New source: save a dated copy of the license and terms first, then `register_add` with `method`,
   `method_allowed`, `personal_data`, `lawful_basis` if any, `region`, `country_rules` and `license_copy_path`.
   Run `register_check ID` and answer every `null` intake question. Only call `register_sign_off` after the
   named person (sourcing lead for green, counsel for yellow) has agreed in the conversation.
4. Release or tile build: `register_check` must show no issues for sources in use; then
   `register_attribution --out ATTRIBUTION.md` and surface each share-alike warning to the person.
5. Status sleuthing: `wayback_snapshots URL --collapse timestamp:8` (one per day), read `status_changes` and
   `hint`, then `wayback_closest URL --date YYYYMMDD` for the claimed date. Record URL, capture time and
   method in the evidence log; corroborate with at least one independent dated source.
6. Portal sweep: `portal_arcgis <.../rest/services> --max-requests 60`, `portal_socrata "<query>" --domain d`,
   `portal_ckan <base> "<query>"`. Add promising datasets to the catalog and the register; never bulk download
   from these commands.
7. Business site: confirm the site is in the register (method crawl, counsel sign-off), then `jsonld <url>`.
   If refused by robots.txt, stop and look for a partner feed.
8. Matching: `match a.geojson b.geojson --radius-m 150 --out pairs.csv`; tune radius by category (larger for
   parks and campuses, smaller in dense downtowns) and review the top and borderline pairs by hand.
9. Audit: `quality sample-size`, `quality sample INPUT --strata-field category --strata-field region --n N
   --out audit.csv`, fill the CSV from field/phone/web checks, then `quality score audit.csv`. Report rates
   with their intervals, per stratum.

## Tools
- MCP: `geo-sourcing-kit.license_classify`, `register_add`, `register_list`, `register_check`,
  `register_attribution`, `register_sign_off`, `wayback_snapshots`, `wayback_closest`, `portal_arcgis`,
  `portal_socrata`, `portal_ckan`, `jsonld_extract`, `match_candidates`, `quality_sample`,
  `quality_sample_size`, `quality_score`.
- CLI: `gsk license|register|wayback|portal|quality …`, `gsk jsonld`, `gsk match` (add `--json`).

## Read first
- `kb/15-licensing-and-data-law.md` (risk tiers, intake checklist, open licenses)
- `kb/08-source-discovery-and-catalog.md` (portal sweeps, catalog schema, deal terms)
- `kb/12-change-detection-and-osint.md` (Wayback CDX, dating facts, where clever turns unlawful)
- `kb/10-conflation-and-entity-resolution.md` (blocking, scoring, review)
- `kb/11-data-quality-and-audits.md` (ISO 19157-1, sampling, intervals)
- `mcp/geo-sourcing-kit/README.md` (commands, scoring formula, audit CSV columns, endpoints)

## Definition of done
- The command ran with `ok: true` (or its refusal was reported with the reason), and the result is stated with
  its numbers: tier and obligations, register entry id and status, capture dates, dataset links, match counts,
  or rates with intervals.
- Anything written (register, ATTRIBUTION.md, pairs CSV, audit template) is named by path.
- Yellow items have a counsel step; red items are reported as not usable.

## Pitfalls
- Treating a tier as legal advice. Tiers are triage; yellow needs counsel and a written risk memo.
- Signing off on someone's behalf, or with intake answers made up to clear `null`s.
- Treating a 404 in Wayback as proof of closure: sites get rebuilt. Triangulate.
- Raising `--max-requests` to sweep a whole portal, or looping `jsonld` over many pages: that is crawling and
  needs the register and counsel first.
- Auto-merging match pairs: chains share domains and phone trunks; multi-matched records need review.
- Reporting pooled audit rates from a disproportionate stratified sample without weighting.
