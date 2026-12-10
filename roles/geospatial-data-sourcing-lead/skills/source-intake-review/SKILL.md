---
name: source-intake-review
description: Use when someone wants to add a new data source to the map, asks "can we use this source?", or needs a source classified green, yellow or red and recorded in the compliance register.
---

# Run the 7-question intake and record the source

## Inputs
- Name, URL, terms URL, license, method (download, API, partner feed, crawl), fields, region, intended use. Ask if missing.

## Procedure
1. Q1: who created it (portals re-host; the originator's license governs)? `fetch.fetch` the license and terms, save dated copies to `sources/terms/<id>-<YYYY-MM-DD>.md`; `gsk-mcp.wayback_snapshots` on the terms URL for history.
2. `gsk-mcp.license_classify`, then check the appendix tiers (`kb/15` Decision rules). Red (NC, scraping Google/Apple/Bing/Yelp/TripAdvisor, stored Places results, tracing their imagery, leaked data, login or CAPTCHA bypass, China/Korea without a licensed partner): record it, stop. Red is never used.
3. Q2-Q4: commercial use, storage, modification, redistribution; attribution, share-alike, notice; whether the terms allow our method. Unclear or non-standard terms: run `license-and-tos-review`.
4. Q5: personal data (sole traders, home addresses, NPI-1, practitioner names, faces, plates)? Basis, Art. 14 notice and any DPIA (Art. 35, for large-scale or systematic processing, `kb/15` Procedures) come from counsel or the DPO; never make them up.
5. Q6: country rules (CN, KR, IN, disputed borders, EU/UK database right).
6. Q7: `gsk-mcp.register_add` with `method`, `method_allowed`, `personal_data`, `region`, `country_rules`, `license_copy_path`; then `gsk-mcp.register_check`. Fill each `null` from a person.
7. Sign-off: green needs the Sourcing Lead to agree in the conversation, then `gsk-mcp.register_sign_off` (`role=sourcing-lead`); yellow needs a risk memo (`license-and-tos-review`) that a person sends to counsel, and `role=counsel` only after counsel answers. Update the catalog status.

## Tools
- MCP: `gsk-mcp.license_classify|register_add|register_check|register_sign_off|wayback_snapshots`, `fetch.fetch`. CLI: `gsk --json register …`.

## Read first
- `kb/15-licensing-and-data-law.md` (Procedures: intake; Decision rules); `kb/08-source-discovery-and-catalog.md` (Decision rules); `kb/06-overture-maps.md` (per-record licenses)

## Definition of done
- `register_check` passes for the id, or the source is red or waiting on a named person; tier, obligations and sign-off path reported; dated copies on disk.

## Pitfalls
- "It's public" does not cancel terms, database right or GDPR.
- Signing off for someone, or filling a `null` with a guess.
- One license for a mixed source (Overture places, OpenAddresses): check per record or per source.
