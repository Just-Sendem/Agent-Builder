# Conflation and entity resolution

_Last verified: 2026-12-10. Covers JD items: conflation into canonical entities with GERS-style stable IDs; source precedence by attribute and region; pipeline dedupe step; Splink or Dedupe, RapidFuzz, embedding matching (required); Zingg, record-linkage libraries, LLM-assisted matching with human review, Hootenanny (familiarity); entity resolution, blocking, Fellegi-Sunter, geometric matching, confidence scoring; GERS IDs, changelogs, bridge files; work sample "conflate three sources"._

## What it is and when the role uses it
Conflation = normalize, block, score pairs, cluster into entities, assign stable IDs, pick attributes by precedence, record provenance. Runs on every refresh (the pipeline's dedupe step). Blocking SQL: kb/03; audits: kb/11.

## Key concepts
- **Fellegi-Sunter**: per comparison level, m = P(agree | match), u = P(agree | non-match). Weight = log2(m/u); prior = log2(λ/(1−λ)), λ = P(random pair matches). w = prior + Σ weights; P(match) = 2^w / (1 + 2^w). Assumes conditional independence: never score one signal twice (name JW + embedding).
- **Term-frequency adjustment**: agreeing on a rare name beats agreeing on "Starbucks"; Splink `.configure(term_frequency_adjustments=True)`.
- **Blocking**: equality rules that generate candidates; recall lost here is lost.
- **Clustering**: connected components on pairs above a threshold (transitive). **Single best links**: at most one record per duplicate-free source.
- **Geometric matching**: points by distance; footprints by IoU (Overture's building matcher keeps an ID at IoU > 0.5); POI-to-building by point-in-polygon; roads by network matching (Hootenanny).
- **GERS** (Overture): 128-bit random UUID since release `2025-06-25.0` (older H3-hex IDs no longer resolve). Splits and merges mint new IDs (in a split at most one piece keeps the old one); changelog shows `removed` + `added`, no old-to-new link. Places keep IDs across moves of a few hundred m; renames can break it. Under `s3://overturemaps-us-west-2/`: `registry/` (building, division*, place, segment, connector; cols `id, version, first_seen, last_seen, last_changed, path, bbox`; null `path` = not live); `changelog/<release>/theme=<t>/type=<t>/change_type=<added|removed|data_changed|unchanged>/`; `bridgefiles/<release>/provider=<p>/theme=<t>/type=<t>/` mapping source `record_id` to GERS `id` (partitioned `dataset=` before the 2026-08 release).

## Procedures and commands
**1. Normalize**: NFKC + casefold names; strip legal suffixes (LLC, GmbH) and store numbers; brand key = `brand:wikidata` QID (OSM, NSI); phone E.164; website registrable domain; libpostal address parts (kb/09); category to our level 1.
```python
import phonenumbers, tldextract
from rapidfuzz import fuzz, process, utils
e164 = phonenumbers.format_number(phonenumbers.parse("(415) 555-0100", "US"), phonenumbers.PhoneNumberFormat.E164)
dom = tldextract.extract("https://www.joespizza.co.uk/menu").top_domain_under_public_suffix  # "joespizza.co.uk"
fuzz.token_set_ratio("Joe's Pizza", "Joes Pizza & Pasta", processor=utils.default_process)  # 81
M = process.cdist(names_a, names_b, scorer=fuzz.token_sort_ratio,
                  processor=utils.default_process, score_cutoff=80, workers=-1)
```
RapidFuzz 3.x has no default processor (`ratio("JOE","joe")` = 0); `cdist` needs numpy. Scorers: `ratio`, `partial_ratio` ("Target" vs "Target Optical" = 100: guard it), `token_sort_ratio`, `token_set_ratio`, `WRatio`, `QRatio`.

**2. Baseline**: `gsk match a.geojson b.geojson --radius-m 150` (blocked pairs + name scores).

**3. Splink 5** (DuckDB; `splink[altair]` for charts; run-tested on 5.0.0). Register inputs with `db.register()`; v4's `Linker(df, settings, db_api=...)` is gone.
```python
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on
db = DuckDBAPI()  # cols used below + unique_id; h3_10_disk = cell + k=1 ring
srcs = [db.register(t, dataset_display_name=n) for t, n in [(osm, "osm"), (vendor, "vendor"), (permits, "permits")]]
settings = SettingsCreator(
    link_type="link_and_dedupe",
    blocking_rules_to_generate_predictions=[
        block_on("phone_e164"), block_on("domain", "h3_6"), block_on("name_key", "h3_7"),
        block_on("h3_10_disk", arrays_to_explode=["h3_10_disk"]),
    ],
    comparisons=[
        cl.JaroWinklerAtThresholds("name_norm", [0.95, 0.88, 0.75]).configure(term_frequency_adjustments=True),
        cl.DistanceInKMAtThresholds("lat", "lon", [0.03, 0.1, 0.3]),
        cl.ExactMatch("phone_e164"), cl.ExactMatch("domain").configure(term_frequency_adjustments=True),
        cl.ExactMatch("house_number"), cl.JaroWinklerAtThresholds("street_norm", [0.9]),
        cl.ExactMatch("cat_l1"),
    ],
    retain_intermediate_calculation_columns=True)
linker = Linker(srcs, settings)
linker.training.estimate_probability_two_random_records_match([block_on("phone_e164", "house_number")], recall=0.7)
linker.training.estimate_u_using_random_sampling(max_pairs=1e7)
linker.training.estimate_parameters_using_expectation_maximisation(block_on("phone_e164"))
linker.training.estimate_parameters_using_expectation_maximisation(block_on("name_key", "h3_7"))
pred = linker.inference.predict(threshold_match_probability=0.5)
clusters = linker.clustering.cluster_pairwise_predictions_at_threshold(pred, threshold_match_probability=0.95)
# or: linker.clustering.cluster_using_single_best_links(pred, duplicate_free_datasets=["vendor"], threshold_match_probability=0.9)
linker.visualisations.waterfall_chart(pred.as_record_list(limit=5))  # explain a score
linker.misc.save_model_to_json("model.json", overwrite=True)
```
EM cannot estimate the columns it blocks on: run two passes. Weight columns are `mw_` (v4: `bf_`); `as_record_dict` is now `as_record_list`. With labels: `linker.evaluation.accuracy_analysis_from_labels_table(labels, output_type="precision_recall")`. New records: `linker.inference.predict_within/predict_between` (experimental).
Dedupe 3.x: `v = dedupe.variables`; `d = dedupe.RecordLink([v.String("name"), v.LatLong("latlon"), v.Exact("phone", has_missing=True)])`; `d.prepare_training(a, b)`; `dedupe.console_label(d)`; `d.train()`; `d.join(a, b, threshold=0.5, constraint="one-to-one")`. Single source: `dedupe.Dedupe(...).partition(data)`. `latlon` is a `(lat, lon)` tuple.

**4. Gray zone (0.5 to 0.95)**: (a) multilingual name embeddings (sentence-transformers) for cross-script names: `cl.CosineSimilarityAtThresholds("name_emb", [0.9, 0.8])` replacing the JW name comparison; (b) LLM judge: both records as JSON, fixed rubric, returns `{same_entity, confidence, reason}`, log model + prompt version; (c) humans review a sample per bucket and every LLM-vs-model disagreement. Labels feed thresholds and `linker.training.estimate_m_from_pairwise_labels`.

**5. Stable IDs** (GERS-style, but we publish lineage). Keep last run's `xwalk(src, rec_id, entity_id)` and `entity(entity_id, first_seen)`; `cur(cluster_id, src, rec_id)`:
```sql
CREATE TABLE votes AS
SELECT c.cluster_id, x.entity_id, count(*) AS n, min(e.first_seen) AS born
FROM cur c JOIN xwalk x USING (src, rec_id) JOIN entity e USING (entity_id) GROUP BY ALL;
CREATE TABLE inherit AS  -- one old ID per cluster, one cluster per old ID
WITH best AS (SELECT * FROM votes QUALIFY row_number() OVER (PARTITION BY entity_id ORDER BY n DESC, cluster_id) = 1)
SELECT * FROM best QUALIFY row_number() OVER (PARTITION BY cluster_id ORDER BY n DESC, born) = 1;
-- clusters with no row in inherit: entity_id = uuid()
```
One greedy pass can orphan an old ID whose best cluster took another; repeat on still-unassigned votes until nothing is added.
Log `entity_event(entity_id, event, other_id, release)`: vote losers → `merged_into` winner; new clusters holding an inherited ID's members → `split_from`; IDs with no members → `retired` (never reused, resolvable 12 months). A returning `(src, rec_id)` reactivates its old ID. Overture input: key on GERS `id`; re-match IDs in `change_type=removed` (or registry `path IS NULL`) each release; bridge files tie them to source `record_id`s you also hold.

**6. Attribute precedence by region** (`source-precedence-rules` skill). Rules table `(attribute, region, category, rank, source, max_age_days)`:
| attribute | default order (a regional registry can be ranked first) |
|---|---|
| address | municipal permit > OpenAddresses > Overture > OSM |
| opening_hours | brand feed (30 d) > owner claim > OSM (365 d) > Overture |
| footprint | our imagery-derived > OSM > MS/Google footprints |
| name, category | owner claim > brand feed > majority of independent sources |
Take the first non-null value within `max_age_days` by rank; store source, version, time, license per attribute (kb/14).

**7. Confidence.** Existence: `1 − Π(1 − r_s · 0.5^(age_days/h_s))` over independent lineages (r = audited reliability, h = half-life). Match confidence = weakest edge in the cluster. Change signals: kb/12.

**Hootenanny** (OSM-schema inputs): `hoot conflate -C ReferenceConflation.conf -C UnifyingAlgorithm.conf ref.osm new.osm out.osm`; swap in `DifferentialConflation.conf` (add only new features) or `AttributeConflation.conf` (tags only); `-D match.creators="BuildingMatchCreator" -D merger.creators="BuildingMergerCreator"` = buildings only. Matchers also cover roads, POI-to-polygon, rivers, railways, power lines. Use it or IoU, not Splink, for linear features and footprints.

## Decision rules
- First look: rules + RapidFuzz. Production: Splink (unsupervised EM, explainable weights, DuckDB to Spark). Dedupe: active learning, one machine. Zingg: Spark active learning, AGPL-3.0 (counsel before network use). `recordlinkage` (last release 2023): teaching only.
- Phone or domain alone never merges chain locations (shared call centers, domains); require location agreement too.
- Set the cluster threshold from labels for precision ≥ 0.98 (false merges hurt more than misses); report pairwise and cluster precision/recall with Wilson CIs (`gsk quality score`).
- Work sample (three sources, one city): steps 1-6, ~200 labels stratified by score band, that report, then entities + xwalk + per-attribute provenance.
- Sources sharing lineage (Overture places include Meta and Foursquare; vendors repackage OSM) count as one vote.
- Conflating OSM POIs with proprietary data into one table needs the leadership ODbL decision first (kb/05, kb/15). Never conflate red-tier data (Google Places content, scraped maps).

## Pitfalls
- Connected components chain places through one bad link (food courts, airports); check `cluster_size`, split large clusters.
- Per-dump source IDs (and name+address hashes) destroy ID stability.
- Cell blocking without neighbor rings loses pairs at cell edges; measure recall against an exact `ST_DWithin` join on a sample.
- Non-Latin scripts break JW: add a transliterated name key (or step 4a).
- LLM judges are third parties: no personal data without a DPA; no unreviewed LLM-only merges.

## Versions and currency
| Component | Current stable | Checked |
|---|---|---|
| Splink | 5.0.0 (2026-09-28; MIT; Python ≥3.10) | 2026-12-10 |
| RapidFuzz | 3.14.7 (2026-12-01; Python ≥3.11) | 2026-12-10 |
| dedupe | 3.0.3 (2024-08-15; MIT; quiet since) | 2026-12-10 |
| Zingg | 0.7.0 (2026-08-10; AGPL-3.0) | 2026-12-10 |
| Hootenanny | v0.2.87 (2025-10-03; GPL-3.0) | 2026-12-10 |
| phonenumbers, tldextract, sentence-transformers, recordlinkage | 9.0.45, 5.4.0, 6.3.0, 0.16 | 2026-12-10 |

## Sources
- Splink docs + changelog: https://moj-analytical-services.github.io/splink/ ; https://github.com/moj-analytical-services/splink/blob/master/CHANGELOG.md
- RapidFuzz: https://rapidfuzz.github.io/RapidFuzz/
- dedupe: https://docs.dedupe.io/en/latest/API-documentation.html ; variables in https://github.com/dedupeio/dedupe/tree/main/dedupe/variables
- Zingg: https://github.com/zinggAI/zingg
- Hootenanny CLI examples: https://github.com/ngageoint/hootenanny/blob/master/docs/user/CommandLineExamples.asciidoc
- GERS: https://docs.overturemaps.org/gers/ (+ `stability/`, `registry/`, `changelog/`, `bridge-files/`); S3 paths checked with `aws s3 ls --no-sign-request`; versions: PyPI JSON, GitHub releases
- Fellegi and Sunter (1969), "A Theory for Record Linkage", JASA 64(328)
