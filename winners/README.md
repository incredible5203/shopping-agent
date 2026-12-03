# ORO winner research — December 3, 2026 snapshot

The new [Korean functional classification](notes/competition-strategy-taxonomy-ko.md)
and [232-race functional index](notes/competition-functional-index-ko.md)
distinguish API-recorded winner status from single-race raw-score first place.
They differ in **114 of 227 completed races**. The original source archive
below preserves the API-recorded winners and former leaders; it must not be
read as a raw-score champion list.

Additional collection covers **277 distinct tied raw-score top versions**:
122 already present, 152 newly downloaded and reviewed, and 3 unreleased by
the public API. The combined archive preserves **333 original source files**.
Use the [raw-score leader source index](RAW_LEADERS.md),
[source manifest](research/raw-leader-source-manifest.json),
[Ken wins and version analysis](notes/ken-lineage-ko.md),
[observed miner version history](notes/miner-version-history-ko.md),
and [selected baselines and shortcomings](notes/baseline-candidates-ko.md).
The [three prepared miner families](../notes/strategy-families-ko.md) and
[registry](../miners/registry.json) connect this evidence to the private code.
The [child v4 question-module audit](notes/child-hidden-needs-ko.md) adds
released race-33 trajectories and a control-flow review. It separates a raw
lead, observed question activity and an unmeasurable hidden-needs conditional
detection rate; zero `needs_not_found` labels do not establish 100% detection.
The [requirements and consolidation analysis](../notes/competition-requirements-and-variants-ko.md)
keeps three families with zero extra miners. Current outputs are experimental
v1-derived candidates with shared `clarification.py` and cost/visibility
guards; their [frozen development bases](../miners/baselines.json) remain
unchanged. Winner sources, including child, are research donors.

This archive covers **232 public race records: 227 completed and 5 cancelled**,
plus **175 top-status events**. All **181 distinct winner/former-top source
versions** were downloaded successfully, preserving their original bytes and
SHA-256 checksums. Of those versions, 170 appear as race winners; the additional
11 preserve leadership history, including the period before races existed.

Start with:

- [Competition types and era-specific task families](notes/competition-types.md)
- [Every race, categorized and linked to its winner](COMPETITIONS.md)
- [Every winner source version and its weakness notes](WINNERS.md)
- [Detailed December 3 REIGN audit](notes/2026-12-03-REIGN.md)
- [child's observed-field questions, partial answers and evidence limits](notes/child-hidden-needs-ko.md)
- [Manual historical case studies](notes/historical-case-studies.md)
- [Sources, definitions and coverage limits](notes/source-methodology.md)
- [Development priorities supported by the findings](notes/development-priorities.md)
- [Private miner store-profile design](../notes/store-strategy.md)

| Competition type | Completed races | Exposed suites |
|---|---:|---|
| Legacy Product / Shop / Voucher shopping | 149 | 3; earlier leader events in 1 and 2 |
| Named capability families, TF1–TF7 | 16 | 140, 142, 144; TF4 absent from the latter two public rosters |
| Composed shopper situations, TF8 | 20 | 146; other composed suite versions expose qualifying rosters without race records |
| Independently generated store worlds | 42 | 160 |

These labels describe the exposed benchmark generation and public task roster.
They do not reconstruct each hidden race's complete task mix. The suite catalog
contains fourteen exposed suites; a suite entry alone is not a completed race.

The recorded current leader is **REIGN v2**,
`06b105ae-7172-74b7-8000-55560959112a`. Its raw race-42 score is `0.4111`;
its pooled Overall score is `0.236`, and the separately recorded qualifying
score is `0.85`. Its latest race completed December 3 in UTC, December 2 at
10:56 PM in America/New_York. This is the leader observed during December 3
collection, not an end-of-day prediction. Race 43 was qualifying and has no
winner in this snapshot.

`agents/{agent_version_id}/agent.py` is downloaded research code. The adjacent
`metadata.json` records identity, release time, source request, hash, byte count,
race associations and top events. `analysis.md` and `analysis.json` provide
source-specific architecture, evidence locations, conditional failure modes
and proposed improvements for every version. Most per-version findings are
automated static triage. Selected `manual-findings.json` supplements and the
focused audit contain deeper control-flow reviews. These scopes are identified
explicitly; the archive does not claim exhaustive manual review of all 70 MB
of source or attribute every losing episode to a static finding.

REIGN's `feedback/` and `feedback-summary.json` additionally preserve all 180
released race-42 feedback projections: two validator observations of each of
90 tasks. They include 74 passes and 106 failures. These are observations of
the historical winner, not measurements of our private miner. The feedback's
query is redacted; visible interactions and coarse categories have limits.

child's [released race-33 feedback](research/child-public/feedback-collection.json)
adds 180 observations of 90 tasks, with 26 passes and 154 failures. Its query
is also redacted. These are historical-source observations, not scores of the
private candidates. The new clarification design keeps exact observed
item/property scopes and preserves old constraints after no-preference replies;
cost evidence and internal eligibility views still require current SKU,
quantity, charges and procedure checks. Neither source review nor local guards
prove future external prices or real benchmark improvement.

`competitions/` has a record for each completed/cancelled race. Repeated wins
link to the same exact-version source review. `competitions.csv`,
`leadership.csv` and `manifest.json` support further analysis without scraping
the Markdown indexes. `raw/` preserves API snapshots and the published schema.

Reproduce the indexes and check the archive locally, without running a winner:

```bash
python3 winners/analyze_winners.py
python3 winners/research/analyze_raw_leaders.py
python3 winners/research/build_miner_lineage.py
python3 winners/verify_archive.py
python3 winners/research/validate_strategy_research.py
python3 verify_strategy_delivery.py
```

To resume collection, run `python3 winners/fetch_winners.py`; successful
downloads and existing snapshots are reused. The downloader uses only the
public API and stays below its documented rate limit. Preserve a dated copy
before using `--refresh`, which replaces snapshot files with current server
state. `python3 winners/fetch_reign_feedback.py` resumes the released REIGN
feedback download and negotiates the gzip encoding that endpoint requires.

No downloaded winner was imported or executed. No submissions, wallet
operations, private validator-pack access or paid inference were performed.
