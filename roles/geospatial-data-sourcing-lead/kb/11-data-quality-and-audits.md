# Data quality, ground truth and audits

_Last verified: 2026-12-10. Covers JD items: ISO 19157 quality (completeness, positional, attribute, temporal currency, logical consistency), monthly scorecards by region and category, ground truth (stratified audits, field/phone/web verification, head-to-head where terms allow), audit sampling design, precision/recall for place data, dbt and Great Expectations (familiarity), "shipped a dataset with measured quality", work-sample quality report, "more complete, current and accurate than Google/Apple"._

## What it is and when the role uses it
Every "better map" claim needs a number with a confidence interval, a stated scope and a reproducible method. The role designs the sample, runs ground truth (field, phone, web), computes ISO 19157 measures per region x category, publishes a monthly scorecard, and puts automated checks (dbt, GX, SQL) in every pipeline so regressions fail before release.

## Key concepts
ISO 19157-1:2023 (replaces ISO 19157:2013) elements (clause 8.3; class names as in the ISO/TC 211 `dqc` 1.0.0 JSON schema):
| Element | Sub-elements | Place-data measure we use |
|---|---|---|
| Completeness | Commission, Omission | commission = records that should not exist (closed, fake, duplicate) / records; omission = real places missing / real places (1 - recall) |
| Logical consistency | Conceptual, Domain, Format, Topological | schema rules, category in taxonomy, valid hours/phone syntax, valid geometry, point inside its declared country/admin |
| Positional accuracy | Absolute (external), Relative (internal), Gridded data | distance to surveyed entrance/rooftop: median, P90, RMSE, % within 25/50 m |
| Thematic quality | Classification correctness, Non-quantitative attribute correctness, Quantitative attribute accuracy | category correct; name/address/phone/website/hours correct per attribute |
| Temporal quality | Accuracy of a time measurement, Temporal consistency, Temporal validity | status correct at audit date; closure-detection lag; share verified in last 12 months |
| Metaquality | Confidence, Representativity, Homogeneity | CI width, sample coverage of strata, variance across strata |
- **"Temporal currency" and "usability" are not 19157-1:2023 element names.** Currency maps to temporal validity / status correctness. The 2013 usability element is gone (clause 8.3 lists only the five elements above plus metaquality); report fitness-for-use as a user-defined measure (9.3). Annex I covers backward compatibility with 2013.
- **Descriptors to report**: data quality unit (scope, e.g. "places, Lisbon, food & drink"), measure reference, evaluation method (`FullInspection`, `SampleBasedInspection`, `IndirectEvaluation`, `AggregationDerivation`), result (quantitative, conformance, descriptive or coverage), date. Measures come from the ISO register governed by ISO 19157-3:2026 (Ed. 1, dated 2026-12-01; replaces the old Annex D list); user-defined measures are allowed. Sampling guidance: Annex E.
- **Precision** (list frame): of records sampled from our map, share that are real, operating (or status correctly flagged) and within the position tolerance. **Recall** (area frame): of places enumerated on the ground in sampled cells, share present in our map. Recall needs ground truth independent of every source we ingest.
- **Positional accuracy, US practice**: NSSDA (FGDC-STD-007.3-1998): Accuracy_r = 1.7308 x RMSE_r at 95%, min 20 checkpoints. ASPRS Edition 2 (2023; Version 2 2024) reports RMSE only (95% statistic dropped), minimum 30 checkpoints (was 20), max 120 for large projects. For POIs, report median and P90 too; errors are skewed.
- **Wilson interval** for a proportion p from n: centre (p + z²/2n)/(1 + z²/n), half-width z/(1 + z²/n) * sqrt(p(1-p)/n + z²/4n²). Beats the normal approximation near 0/1 and at small n. Example: 184/200 → 92.0% [87.4, 95.0].

## Procedures and commands
Sample size per stratum (95%, worst case p = 0.5): n0 = 1.96² x 0.25 / e² → ±5% needs 385, ±3% needs 1,068, ±2% needs 2,401 (round up). Finite population: n = n0 / (1 + (n0 - 1)/N) (N = 2,000 → 323).
```python
from statsmodels.stats.proportion import proportion_confint, samplesize_confint_proportion
n = samplesize_confint_proportion(0.5, 0.05)              # 384.1 -> round up to 385
lo, hi = proportion_confint(184, 200, alpha=0.05, method="wilson")
```
Design (bundle tool; flags per `gsk quality sample --help`):
```bash
gsk quality sample        # stratified design, allocation, draw
gsk quality score audit.csv   # precision/recall/positional accuracy with Wilson intervals
```
1. Strata: region x category group x source-mix x confidence band. Minimum 100 per reported cell, otherwise merge cells or mark "insufficient n". Oversample small high-value strata; weight back by W_h = N_h/N. Stratified variance = Σ W_h² p_h(1-p_h)/n_h.
2. Precision frame: random records from the release snapshot (freeze the version ID). Recall frame: random H3 cells (res 9 ≈ 0.105 km² urban, res 8 ≈ 0.737 km² rural), walk and enumerate every place, then match to our map with the production matcher plus human review.
3. Audit record (one row per sampled item): `sample_id, frame, stratum, release, entity_id, method(field|phone|web), auditor, audit_ts, exists, status(open|temp_closed|closed|moved|rebranded|duplicate|not_found|unreachable), truth_lat, truth_lon, dist_m, name_ok, addr_ok, phone_ok, web_ok, hours_ok, category_ok, evidence_url_or_photo, notes`.
4. Double-code 10% with a second auditor; target Cohen's kappa ≥ 0.8 on status, retrain if lower.

Field protocol: GPS fix ≤ 10 m accuracy (QField/ODK/KoboToolbox) at the main public entrance, storefront photo with faces and plates blurred before storage, timestamp, status code. Never enter private premises or photograph inside without consent.
Phone protocol: a human dials (no autodialer or prerecorded voice); identify the company truthfully; confirm name, address, hours; no recording unless all parties consent (several US states require it). Three attempts at different times/days before `unreachable`; unreachable is not closed.
Web protocol: the business's own site and social pages only, manually or via `gsk jsonld <url>` (checks robots.txt); record URL, date seen, and a Wayback snapshot (`gsk wayback snapshots <url>`) as dated evidence. No review sites or competitor maps as evidence.

Automated checks, PostGIS (run per release; failing rows go to a quarantine table):
```sql
SELECT id, ST_IsValidReason(geom) FROM places WHERE NOT ST_IsValid(geom);           -- topological
SELECT id FROM places WHERE ST_SRID(geom) <> 4326 OR ST_IsEmpty(geom)
   OR (ST_X(geom) = 0 AND ST_Y(geom) = 0);                                             -- format / null island
SELECT p.id FROM places p JOIN admin0 a ON a.iso_a2 = p.country
 WHERE NOT ST_Intersects(p.geom, a.geom);                                              -- domain: wrong country / swapped lat-lon
SELECT a.id, b.id FROM places a JOIN places b ON a.id < b.id
 AND ST_DWithin(a.geom::geography, b.geom::geography, 15) AND a.name_norm = b.name_norm; -- residual duplicates
```
dbt (generic test returns failing rows; `arguments:` needs dbt ≥ 1.10.5):
```sql
-- tests/generic/valid_geometry.sql
{% test valid_geometry(model, column_name) %}
select * from {{ model }} where not ST_IsValid({{ column_name }})
{% endtest %}
```
```yaml
models:
  - name: places
    columns:
      - name: geom
        data_tests: [valid_geometry]
      - name: category
        data_tests:
          - relationships:
              arguments: {to: ref('taxonomy'), field: category}
              config: {severity: error}
      - name: phone
        data_tests:
          - not_null:
              config: {severity: warn, warn_if: ">1000"}
```
Great Expectations Core 1.x has no built-in geometry expectations; use SQL:
```python
import great_expectations as gx
exp = gx.expectations.UnexpectedRowsExpectation(
    unexpected_rows_query="SELECT * FROM {batch} WHERE NOT ST_IsValid(geom)",
    description="All geometries valid")
batch.validate(exp)   # batch from context.data_sources...get_batch()
```
Monthly scorecard (one row per region x category, current and previous release): n, precision [CI], recall [CI], commission rate, median/P90 position error, per-attribute correctness, status correctness, closure-detection lag (median days from verified closure date to our flag), % verified within 12 months, consistency-test pass rate, duplicate rate, and a competitor column only where the comparison was approved. Publish with the method, release ID, sample dates and every "insufficient n" flag.
Work-sample / one-off quality report (1 page): scope (area, categories, release), sources and licenses, method (frames, n, tolerance, evaluation method per ISO 19157-1), results table with 95% CIs, known biases, and what was not measured.

## Decision rules
- Never report a percentage without n and a 95% interval; differences between months or maps count only when intervals do not overlap, or after a two-proportion test.
- If recall must be estimated cheaply, use an authoritative registry as a partial ground truth (FDIC branches, AFDC chargers, NPPES; see kb/07) and label it "registry recall", not recall.
- Position tolerance by category: 50 m default; 25 m dense urban; parcel/building match for rural addresses. State it in the scorecard.
- Head-to-head comparisons against Google/Apple: Google's Maps terms (Jan 27, 2026) bar using Google Maps "to create or augment any other mapping-related dataset" and bulk copying. So: compare both maps against our independent ground truth, a human checks only sampled items, record only found/not found and status, keep results in a separate audit store, never feed them back into the map, and get counsel sign-off (yellow tier). Check vendor contracts for benchmarking clauses before publishing.
- Thresholds that block a release: any topological/format failure in shipped geometry; precision drop > 3 points in a stratum with non-overlapping CIs; new unlicensed source in provenance.

## Pitfalls
- Recall measured against data we ingested is circular; it always looks high.
- Sampling only from conflated records hides omission; you need the area frame.
- Auditors who see our record first anchor on it; blind the attributes where possible.
- Phone "no answer" or a dead website counted as closed inflates commission; require a second independent signal (kb/12).
- Re-sampling the same entities monthly measures the fix, not the map; draw fresh samples, keep a separate fixed panel for trend.
- Mixed release versions in one audit; pin the release ID.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| ISO 19157-1 | 2023 (Ed. 1) | 2026-12-10 |
| ISO 19157-3 measures register | 2026 (Ed. 1, 2026-12-01) | 2026-12-10 |
| ASPRS Positional Accuracy Standards | Edition 2, Version 2 (2024) | 2026-12-10 |
| great-expectations (GX Core) | 1.25.0 | 2026-12-10 |
| dbt-core | 1.12.8 | 2026-12-10 |
| metaplane/dbt_expectations | 0.10.10 | 2026-12-10 |
| statsmodels | 0.15.0 | 2026-12-10 |
| h3 (Python) | 4.5.1 | 2026-12-10 |

## Sources
- ISO 19157-1:2023: https://www.iso.org/standard/78900.html (ToC via DIN preview: Annex E sampling, Annex I 2013 compatibility)
- ISO/TC 211 schemas (19157-1 dqc JSON): https://schemas.isotc211.org/19157/
- ISO 19157-3: https://www.iso.org/standard/87032.html (date per TC 211 project list)
- NSSDA: https://www.fgdc.gov/standards/projects/accuracy/part3 (1.7308 x RMSE_r; min 20 points)
- ASPRS Ed. 2: https://asprs.org/?p=27154 ; changes: https://www.fgdc.gov/ngac/meetings/april-2024/asprs-positional-accuracy-standard-ngac-apr-2024.pdf
- statsmodels: https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.proportion_confint.html (and samplesize_confint_proportion)
- H3 resolution table: https://h3geo.org/docs/core-library/restable/
- dbt data tests and configs: https://docs.getdbt.com/reference/resource-properties/data-tests , https://docs.getdbt.com/reference/data-test-configs
- Versions: PyPI JSON API; hub.getdbt.com (dbt_expectations)
- GX SQL expectations: https://docs.greatexpectations.io/docs/core/customize_expectations/use_sql_to_define_a_custom_expectation
- Google Maps/Earth Additional Terms: https://www.google.com/help/terms_maps/
