---
name: license-and-tos-review
description: Use when someone asks what we can and cannot do with a dataset's license or a site's terms of service, wants a can/cannot table, or needs a risk memo for counsel on an unclear source.
---

# Review a license or ToS and brief counsel

## Inputs
- License or ToS (URL or text), proposed use (fields, method; base map, tiles, API, ML training, resale), jurisdictions. Ask if vague.

## Procedure
1. `fetch.fetch` the exact text; note its "last updated" date and linked documents (API, service-specific, attribution terms). Save a dated copy; `gsk-mcp.wayback_snapshots` shows older versions.
2. `gsk-mcp.license_classify` for standard licenses, then read `kb/15` Key concepts (ODbL 4.4-4.6, CC 4.0, CDLA-P-2.0, OGL). Check per-record or per-source licenses (`kb/06`, OpenAddresses).
3. Fill the can/cannot table (`kb/15` Procedures): store, cache period, modify/merge, display, redistribute (API, tiles), resale/sublicense, build/compare a map, trace (imagery), ML training, attribution, share-alike, purge on termination, audit, governing law. Each cell: yes / no / unclear, the clause quoted, capture date.
4. Red lines: competing-map or derived-database bans (Google Maps Platform 3.2.3, Apple DPLA Att. 6, Yelp 5), imagery without tracing rights, NC or research-only, access only by bypassing a login or paywall. Any one is red.
5. Overlays: EU/UK database right on substantial extraction, *Ryanair* contract terms, personal data (GDPR Art. 14), national mapping law.
6. Verdict: green, yellow or red with reasons. For yellow or edge cases write the one-page memo (`kb/15` "Risk memo") to `sources/memos/<id>-<YYYY-MM-DD>.md`: source, fields, method; clauses quoted; personal data; jurisdictions; use; ranked risks; mitigations; the question for counsel; recommendation.
7. Update the register (`gsk-mcp.register_add`, `replace`, `method_allowed`, `notes`). A person sends the memo to counsel; never contact counsel, vendors or publishers yourself.

## Tools
- MCP: `fetch.fetch`, `gsk-mcp.license_classify|wayback_snapshots|register_add|register_check`. CLI: `gsk --json license classify "<string>"`.

## Read first
- `kb/15-licensing-and-data-law.md` (all sections); `kb/05-openstreetmap.md` (ODbL); `kb/13-imagery-and-street-level.md` (Decision rules)

## Definition of done
- Every row filled and cited; tier stated; memo saved for yellow; register updated; marked as a working briefing, not legal advice.

## Pitfalls
- Citing *hiQ* as "scraping is legal": it lost on contract.
- Missing NC or ND buried in a terms page; ND blocks conflation.
- Pre-4.0 CC does not license database rights.
- Deciding ODbL derivative vs collective: prepare it; leadership decides.
