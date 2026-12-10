---
name: collection-rules-briefing
description: Use when someone asks "can we scrape, trace or copy this?" or when onboarding engineers or contractors who will collect place data.
---

# Brief engineers and contractors on collection rules

## Inputs
- Audience (engineers, field contractors, OSM editors), the sources and regions they will touch; for a one-off question, the URL and intended method.

## Procedure
1. `gsk-mcp.register_list` (approved, then `open_only`). Unregistered sources are not collected: send them to `source-intake-review`.
2. One-off question: `license_classify` the license, `fetch.fetch` the terms and save a dated copy; answer with tier and the one allowed method. Red is "no", with the reason.
3. Write a one-page brief from `kb/15` and `kb/12` Decision rules:
   - **May**: facts (name, address, phone, hours) from approved sources by the approved method; Wayback/Common Crawl to date facts, not to copy content; trace only NAIP, USGS, Landsat, Sentinel or contract-licensed imagery (`kb/13` Decision rules).
   - **Never**: scrape or cache Google/Apple/Bing Maps, Yelp, TripAdvisor; keep Places API data beyond place IDs; trace Google/Apple/Bing/Esri imagery or Street View; copy text, photos, reviews or competitor maps; bypass logins, CAPTCHAs, rate limits or paywalls; rotate IPs; use leaked or NC data.
   - **Approved crawls** (yellow, counsel signed): Scrapy `ROBOTSTXT_OBEY = True`, `AUTOTHROTTLE_ENABLED = True`, `DOWNLOAD_DELAY >= 1`, honest User-Agent; Playwright needs a manual robots.txt check.
   - **Personal data**: no owner names or home addresses; blur faces and plates (`kb/15` GDPR).
   - **OSM**: people edit, never the agent, under the Import and Organised Editing Guidelines (`kb/05`).
   - **Traps**: a feature only one commercial map has means copying: stop, purge (`kb/12` Pitfalls).
4. Add five scenario questions with answers and the escalation path: stop, risk memo (`license-and-tos-review`), counsel.
5. Give the draft to the person; they send it or run the session. Record date and attendees.

## Tools
- MCP: `gsk-mcp.register_list`, `license_classify`; `fetch.fetch`. CLI: `gsk --json register list`.

## Read first
- `kb/15-licensing-and-data-law.md`, `kb/12-change-detection-and-osint.md`, `kb/13-imagery-and-street-level.md` (Decision rules each)

## Definition of done
- Brief and quiz saved; every source named maps to a register tier; the person has the draft.

## Pitfalls
- "It's public" does not cancel ToS, database right or GDPR; *hiQ* lost on contract.
- robots.txt allowing a path does not override terms; OSM-editor imagery permissions don't cover our layers.
