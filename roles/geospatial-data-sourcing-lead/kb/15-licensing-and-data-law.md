# Licensing and data law for map sources

_Last verified: 2026-12-10. Covers JD items: copyright in facts and maps (Feist), EU/UK database right, ToS/API terms (Google Maps Platform, Apple MapKit, Yelp) incl. caching and competitor bans, CFAA/Van Buren, hiQ, Meta v. Bright Data, trespass to chattels, DMCA anti-circumvention, Ryanair, open licenses (ODbL, CC BY/BY-SA, CC0, CDLA-Permissive-2.0, UK OGL, OGL Canada, NC clauses), GDPR Art. 14, UK GDPR, CCPA/CPRA, sole traders/faces/plates/practitioners, national mapping laws (China, Korea, India, disputed borders), trademarks, compliance register, risk memos to counsel, collection-rules training, licensing interview, legal-risk note, appendix tiers and intake checklist, ODbL strategy._

## What it is and when the role uses it
The legal filter every source passes: intake, can/cannot tables, risk memos, attribution in tiles and APIs, collection rules. A working briefing, not legal advice; counsel confirms anything yellow or novel.

## Key concepts
- **Facts vs expression (US)**: *Feist v. Rural Telephone*, 499 U.S. 340 (1991): facts (name, address, hours, coordinates) are not copyrightable; original selection/arrangement of a compilation is, thinly. Maps, imagery, photos, review text and descriptions are protected (maps: *Mason v. Montgomery Data*, 967 F.2d 135 (5th Cir. 1992)); copied errors and trap streets prove copying.
- **EU sui generis database right**: Directive 96/9/EC Art. 7: substantial investment in obtaining, verifying or presenting contents is protected against extraction/re-use of a substantial part (or repeated insubstantial parts); 15 years (Art. 10), renewable. Investment in *creating* the data does not count (*BHB v William Hill*, C-203/02, 2004). Infringement needs risk to the investment (*CV-Online Latvia v Melons*, C-762/19, 2021). Data Act (Reg. 2023/2854) Art. 43: no sui generis right in connected-product data (from 12 Sep 2025).
- **UK database right**: SI 1997/3032, 15 years. For databases made from 1 Jan 2021, UK and EU no longer protect each other's makers.
- **Contract beats "public"**: *Ryanair v PR Aviation*, C-30/14 (15 Jan 2015): a database with neither copyright nor sui generis protection is outside the Directive, so contract may restrict its use.
- **CFAA (18 U.S.C. 1030)**: *Van Buren v. United States*, 593 U.S. 374 (2021): "exceeds authorized access" is gates-up-or-down, not purpose. *hiQ v. LinkedIn*, 31 F.4th 1180 (9th Cir. 2022): public pages likely not "without authorization"; but hiQ was held in breach of LinkedIn's User Agreement (4 Nov 2022); consent judgment (8 Dec 2022): $500,000, permanent injunction, deletion of data and code.
- ***Meta v. Bright Data*** (N.D. Cal. 23-cv-00077, Judge Chen, 23 Jan 2024): Meta's terms did not bar logged-out scraping of public data; Meta dropped the case Feb 2024. *X Corp. v. Bright Data* (N.D. Cal., May 2024): contract claims held preempted by copyright law; appeal (verify).
- **Trespass to chattels**: server-burdening bots (*eBay v. Bidder's Edge*, 2000); needs actual harm (*Intel v. Hamidi*, Cal. 2003).
- **DMCA 1201 (17 U.S.C. 1201)**: bans circumventing access controls and trafficking in tools; now pleaded against anti-bot evasion: *Google v. SerpApi* (N.D. Cal., filed Dec 2025; case number and 2026 rulings (verify)); *Reddit v. SerpApi et al.* (S.D.N.Y., filed Oct 2025; status of DMCA claims (verify)).
- **ODbL 1.0**: §4.4 share-alike: a Derivative Database that is Publicly Used must be ODbL (or compatible). §4.5: a Collective Database (ODbL data as an independent part), a Produced Work (tiles, images) and internal use do not trigger it. §4.4(c): publicly using a Produced Work makes the Derivative Database behind it Publicly Used; §4.6: offer that database or a diff. §4.3 notice on produced works ("Contains information from …, made available under the ODbL"). Edge cases: OSMF Community Guidelines (kb/05).
- **CC 4.0**: BY = credit, link, mark changes; BY-SA = adaptations under BY-SA; ND = no adaptations (conflation is one); NC = no commercial use. 4.0 licenses the sui generis right (§4); earlier unported versions generally did not. **CC0** = waiver plus fallback license.
- **CDLA-Permissive-2.0**: use, modify, share; include the license text when sharing data; no duties on Results (§3.1).
- **UK OGL v3.0**: commercial reuse; "Contains public sector information licensed under the Open Government Licence v3.0."; excludes personal data, logos, third-party rights. **OGL – Canada 2.0**: "Contains information licensed under the Open Government Licence – Canada."
- **Common sources** (kb/05-07, 13): OSM ODbL 1.0. Overture base/buildings/divisions/transportation ODbL; places per record (CDLA-P-2.0, Foursquare Apache-2.0, AllThePlaces CC0); addresses per source. FSQ OS Places Apache-2.0 + NOTICE. MS footprints CDLA-P-2.0 direct (ODbL in Overture). Google Open Buildings CC BY 4.0 or ODbL. Mapillary CC BY-SA 4.0 (yellow).
- **US federal works**: no copyright (17 U.S.C. 105); contractor parts and state/local data may carry terms.
- **GDPR**: a record identifying a person (sole trader, doctor, home business, face, plate) is personal data. Need an Art. 6 basis (usually legitimate interests, written LIA). Art. 14: data from other sources needs notice within a month (14(3)(a)); the 14(5)(b) disproportionate-effort exception is narrow: Poland fined Bisnode (2019, PLN 943,470) for not notifying sole traders taken from public registers; Polish courts later upheld the duty (verify). UK GDPR + DPA 2018, amended by the Data (Use and Access) Act 2025.
- **CCPA/CPRA**: covers California residents incl. B2B contacts (since 1 Jan 2023); "publicly available" info is excluded (Cal. Civ. Code 1798.140(v)(2)). Selling personal info on people we have no relationship with makes us a data broker: register by 31 Jan each year and, since 1 Aug 2026, process DROP deletion requests at least every 45 days (every 30 days from 1 Jan 2027, AB 883). Other states similar (verify per state).
- **National mapping law**: China: surveying needs a state license, foreign entities need approval and a Chinese joint-venture partner (Surveying and Mapping Law, rev. 2017); internet map data stored in China (Map Management Regulations 2015); published maps need review (verify); GCJ-02. South Korea: export of 1:5,000 base map data needs government approval; Google got it conditionally on 27 Feb 2026 (imagery security processing, limited coordinate display, domestic servers, pre-export government check, revocable). India: DST Guidelines of 15 Feb 2021 deregulated mapping for Indian entities; foreign entities may not create or own data finer than the threshold (1 m horizontal / 3 m vertical (verify)); maps must show official borders (penalties under the Criminal Law Amendment Act 1961 (verify)).
- **Trademarks**: naming a brand to identify a place is nominative use (*New Kids on the Block v. News America*, 971 F.2d 302 (9th Cir. 1992); EUTMR 2017/1001 Art. 14(1)(c)). Logos or "official" badges imply endorsement (15 U.S.C. 1125(a)); logos only under brand-feed terms.

## Procedures and commands
Intake, 7 appendix questions: (1) creator, license/terms, dated copies; (2) commercial use, storage, modification, redistribution? (3) duties: attribution, share-alike, notice; (4) method (download/API/partner-feed/crawl) allowed? (5) personal data, basis, notice; (6) country rules; (7) register and sign-off.
```bash
gsk license classify "CC BY-NC 4.0"     # tier, commercial use, share-alike
gsk register add --id sf-permits --name "SF permits" --license "terms-of-service" \
  --url <url> --terms-url <terms-url> --method api --method-allowed unknown \
  --personal-data yes --lawful-basis "LIA; Art.14 notice" --region US-CA \
  --country-rules "none known" --license-copy terms/sf-2026-12-10.pdf
gsk register check sf-permits    # exit 1: missing answers/copy, red, unsigned
gsk register sign-off sf-permits --by "J. Doe" --role counsel --note "memo"
gsk register attribution --approved-only --out ATTRIBUTION.md
```
Data-protection impact (Q5): personal data needs a written LIA; large-scale or systematic processing (street-level imagery, sole-trader or practitioner registers, field capture) needs a DPIA (GDPR Art. 35) owned by the DPO or counsel; note its reference in the register.

Save a dated PDF of every license/ToS page; `gsk wayback snapshots <terms-url>` shows its history.

Can/cannot table (licensing interview, work sample) rows: store, cache period, modify/merge, display, redistribute (API/tiles), resale/sublicense, build/compare a map, ML training, attribution, share-alike, purge on termination, audit, governing law. Cite the clause per cell.

Risk memo to counsel (one page): source, fields, method; clauses quoted with capture date; personal data and basis; jurisdictions; proposed use; ranked risks; mitigations; the question; recommendation.

## Decision rules
- Tiers per JD appendix. Green: Sourcing Lead signs. Yellow: counsel. Red: never.
- Never use as map input: Google Maps Platform content (ToS §3.2.3: no scraping incl. saving business names, addresses or reviews; no caching; no creating content incl. tracing and ML training; no re-creating Google products; no non-Google maps; EEA accounts: EEA terms. Cacheable: `place_id`; Places/Geocoding lat/lng 30 days; Geocoding indefinite cache (SST 6.3.2) is per end user only). Apple Maps (DPLA Attachment 6 §§2.2–2.5): no derived database, no using or comparing data to improve or create another mapping service, temporary cache only. Yelp Places API (ex-Fusion) terms §5: cache ≤24 h, IDs only for back-end matching, no building our own listings database, no commercial use without consent; §9: no GenAI training.
- Head-to-head comparisons: manual lookups only where consumer terms allow, never via their API (Apple §2.3); store our verdicts, not their data.
- ODbL plus proprietary places: default to a Collective Database (OSM layers kept and served separately, combined only in Produced Works). Merging into one entity table makes a Derivative Database: leadership decides.
- CC BY-SA or ND: keep as evidence or a separate layer. NC, research-only, or "personal use": red unless a commercial license is signed.
- EU/UK directory or brand site: systematic extraction can hit database right or terms; prefer a feed.
- Personal data: record a basis, plan Art. 14 notice, minimise (no owner names or home addresses, blur faces and plates), honour opt-outs.
- China, Korea, India above national limits: licensed local partner only; disputed borders per viewer country where required.
- Never bypass a login, CAPTCHA, rate limit, paywall or block, or continue after a cease-and-desist.
- Collection-rules training: MAY take facts from approved sources by the approved method, verify with archives, trace imagery licensed for tracing. MAY NOT scrape red-tier sites, copy text/photos/reviews, trace Google/Apple imagery, use leaked data, or ignore robots.txt.

## Pitfalls
- "It's public" does not cancel ToS, database right or GDPR.
- Treating Overture Places as one license (since Sep 2025 it is per record): read `sources[].license` (kb/06).
- OpenAddresses: license per source; filter before ingest.
- Attribution in docs only, not on map, tiles and API.
- Citing *hiQ* as "scraping is legal": it lost on contract.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| GMP ToS | last modified 26 Aug 2026; EEA terms from 8 Jul 2025 | 2026-12-10 |
| GMP Service Specific Terms | last modified 9 Dec 2026 | 2026-12-10 |
| Yelp API Terms of Use | last updated 22 Sep 2026; 24 h cache | 2026-12-10 |
| ODbL / CC / CDLA-P / OGL UK / OGL-CA | 1.0 / 4.0 / 2.0 / v3.0 / 2.0 | 2026-12-10 |

## Sources
- GMP Terms: https://cloud.google.com/maps-platform/terms ; Service Specific Terms: https://cloud.google.com/maps-platform/terms/maps-service-terms
- Apple DPLA: https://developer.apple.com/support/terms/apple-developer-program-license-agreement/
- Yelp API terms: https://terms.yelp.com/developers/api_terms/
- ODbL 1.0: https://opendatacommons.org/licenses/odbl/1-0/ ; CDLA-P-2.0: https://cdla.dev/permissive-2-0/ ; OGL v3: https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/
- Overture: https://docs.overturemaps.org/attribution/ ; https://docs.overturemaps.org/blog/2025/09/24/release-notes/
- UK database right: https://www.gov.uk/guidance/sui-generis-database-rights-from-1-january-2021
- hiQ settlement: https://newmedialaw.proskauer.com/2022/12/08/hiq-and-linkedin-reach-proposed-settlement-in-landmark-scraping-case/
- CPPA DROP: https://privacy.ca.gov/drop-for-data-brokers/
- CC BY 4.0: https://creativecommons.org/licenses/by/4.0/legalcode.en ; OGL-CA: https://open.canada.ca/en/open-government-licence-canada
- India DST guidelines page: https://dst.gov.in/guidelines-geospatial-data
- Korea/China: https://en.wikipedia.org/wiki/Restrictions_on_geographic_data_in_South_Korea (and …_in_China)
