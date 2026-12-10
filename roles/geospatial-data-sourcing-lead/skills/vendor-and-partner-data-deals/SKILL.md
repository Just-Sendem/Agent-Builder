---
name: vendor-and-partner-data-deals
description: Use when we are considering licensing data from a vendor, agency or brand partner, reviewing a data contract, or designing a claim-and-edit flow, partner API, brand feed or field-collection program.
---

# Vendor, agency and partner deals; first-party programs

## Inputs
- The gap (region, category, latest audit), the candidate, the draft contract or terms, the budget owner. Ask for what is missing.

## Procedure
1. Prove the need: `gsk-mcp.quality_score` on the latest audit, completeness vs CBP or FDD Item 20, and whether open data, registries or a partner feed already close it (`kb/08` Decision rules, `kb/07` vendor table). Record price and gap in the catalog row.
2. Samples only under a signed evaluation license; never use a vendor connector to fill our map.
3. Fill the `kb/08` Deal checklist row by row (grant, display, derivatives, resale, attribution, updates, term, audit, purge, warranties/DPA, benchmarking): met, missing or conflict, citing the clause. Flag ODbL parts (TomTom Orbis) and device-derived data (Advan).
4. `register_add --method partner-feed --license proprietary --license-copy <dated pdf>`, `register_check`. Yellow: redlines plus a risk memo for counsel (`license-and-tos-review`).
5. Agencies: ask for an open licence or MOU; FOIA for one-offs, reuse terms recorded.
6. First-party programs (`kb/08` First-party programs): claim/edit with owner verification, owners win hours/phone/website, address needs evidence; partner API on schema.org `LocalBusiness` with dated `status` and deltas; brand feeds reconciled to 10-K and Item 20, alert on >2% unexplained drop; field collection on low-scoring strata from `quality_sample`, with blurring and IP assignment.
7. After counsel and the signer agree: `register_sign_off --role counsel` naming them; set renewal and purge dates.

## Where a person is needed
Contacting vendors (draft only, ask first), negotiation, budget, signing, field visits, phone verification.

## Tools
- MCP: `gsk-mcp.quality_score`, `quality_sample`, `register_add`, `register_check`, `register_sign_off`; `fetch.fetch`.

## Read first
- `kb/08-source-discovery-and-catalog.md` (Deal checklist, First-party programs), `kb/07-open-layers-registries-and-vendors.md`, `kb/15-licensing-and-data-law.md`

## Definition of done
- Checklist, redlines and memo exist; register entry awaits counsel or is signed.

## Pitfalls
- Purge clauses reaching derived data and IDs; competing-product bans in display terms; D&B/SoS addresses are offices, not storefronts.
