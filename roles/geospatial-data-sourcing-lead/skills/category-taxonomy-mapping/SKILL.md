---
name: category-taxonomy-mapping
description: Use when someone asks to map a source's categories to our taxonomy, NAICS, OSM tags or Overture categories, or to update a crosswalk after a taxonomy release.
---

# Map source categories to our taxonomy and the standards

## Inputs
- Source dataset and its category field; our taxonomy file and version (ask the taxonomy owner if missing); targets (NAICS 2022, OSM tags, Overture `taxonomy`, schema.org).

## Procedure
1. Profile: `duckdb.execute_query` for distinct source categories with counts and 3 sample names each. OSM: taginfo `/api/4/key/values?key=shop&…&page=1` (kb/05).
2. Fetch pinned references: Overture `taxonomy.csv`, `basic_categories.csv`, `taxonomy_to_legacy_categories.csv` (kb/09 Procedures); NAICS 2022 codes from census.gov/naics.
3. Seed: `wikidata.execute_sparql` with the kb/09 P1282 (OSM tag) / P3224 (NAICS) query; check items with `wikidata.get_statements`.
4. Map each code with a SKOS relation (`exact|broader|narrower|related`); columns `source_system, source_code, our_code, relation, confidence, reviewed_by, date, taxonomy_version`. Hand-map codes above 0.5% of records; LLM suggestions stay `unreviewed` until a person checks them.
5. Store three codes per record: our code, NAICS 6-digit only when activity is clear, native code (kept forever).
6. Test with `duckdb.execute_query` anti-joins: every source code above N records mapped; every target code exists.
7. Save as versioned CSV in Git; on an Overture taxonomy release or NAICS 2027, diff and remap, never edit codes in place.

## Tools
- MCP: `duckdb.execute_query`, `wikidata.execute_sparql|search_items|get_statements`, `fetch` (save dated copies of reference lists).
- CLI: `curl`, `jq`, `git`.

## Read first
- `kb/09-addresses-geocoding-and-taxonomies.md` (Key concepts; Crosswalk method; Pitfalls), `kb/06-overture-maps.md` (Place fields), `kb/05-openstreetmap.md` (Tags; lifecycle prefixes)

## Definition of done
- Reviewed crosswalk CSV, coverage report (% records mapped, exact vs broader), unmapped list, tests pass.

## Pitfalls
- Never categorize by looking places up in Google, Apple or Yelp, and never copy a proprietary taxonomy (vendor or directory) without a license that allows it.
- New codes in our taxonomy need the owner's approval.
- `disused:`/`was:` OSM prefixes are closures, not categories. Registry NAICS is primary activity, not storefront.
- `categories` was removed in Overture 2026-09-23.0; use `taxonomy`.
