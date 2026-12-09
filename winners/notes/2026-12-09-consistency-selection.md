# Consistent miners after the race-48 change: selection, analysis and a combination plan (December 9, 2026)

Written by Wesley's fork session at the user's request: find miners that score well consistently rather than in one
kind of store, analyse three, recommend one, and say how to combine the other two and our own agents' strengths.
Data: public API, unauthenticated GETs, 15:00 UTC. No archived or downloaded agent was executed.

| Data | Where |
|---|---|
| Race details 30-48 (every qualifier, raw score, rank, three-race window), race-48 run summaries | [raw/races-2026-12-09/](../raw/races-2026-12-09/) |
| Consistency tables, race-48 per-episode table (VENUS v10, Marklatte v2, sasu_v8, love), the script that rebuilds them | [research/consistency-2026-12-09/](../research/consistency-2026-12-09/) |
| Downloaded sources (original bytes, metadata, SHA-256; never executed) | [research/consistency-2026-12-09/sources/](../research/consistency-2026-12-09/sources/): Sasu v1, Marklatte v1 and v2, love v37 and v42, Lecoo v6, K3 v7 |

## 1. What changed in race 48

- **Two generated worlds per race** (`w-3cf4…`, `w-a0fd…`, 45 tasks each) instead of one `world` family.
- **A different store contract.**
  - Listings arrive as pipe-delimited strings: `"sku_code: p-… | title: … | price: 68 | in_stock: True | product_department: … | details: age group=kids; clothing_material=lace"` (or `traits_table: color=black; …`).
  - Observations can be wrapped under a random key (`{"pefe": {"matches": [...]}}`).
  - Tool and argument names change per world (`sift_listings{group_name,cost_cap}`, `LookupItems{Words,PagenoNum}`, `SetToCart{ChosenListingId,AmountTotal}`).
- **Harder requests.** Several products per request (for example dressers and nightstands), mixed-category catalogues, part and compatibility references ("Compatible with: ROR-5220. See part RO3139").
- **Shopper behaviour.**
  - Pacing demands ("Ask me singly, please") appear in 12-18 of 90 episodes per miner.
  - Confused replies to questions ("Jargon has me in the ditch, so kindly pull me out with a clearer version") appear in 24-30 of 90.
- **Field-wide collapse.** The median raw score fell from 0.367 (race 47) to 0.128, and the top from 0.445 to 0.195. Rank correlation with each miner's previous five races was only 0.17 (Spearman, 170 miners).
- **Race 42 was an earlier shock** (median 0.017): most of the field scored near zero, a few kept working.

## 2. How races are ranked now: consistency is the score

Each qualifier's `weighted_score` equals the current race's anchor plus the mean of its last three deltas
(`raw - anchor`). This was checked on all 173 race-48 qualifiers with no mismatch. The anchor sits near the top-50 level, about the
20th percentile. ORO1 won race 48 on its window while ranking 46th on that race's raw score. A miner wins by beating the
anchor in every race, not by peaking in one.

## 3. Selection

Over races 40-48 (both shocks included), 168 miners raced at least 6 times. Percentile = rank / qualifiers (lower is
better). The full table is in `consistency-40-48.json`.

| Line (lineage) | Races | Mean pct | Worst pct | Top-quarter share | Race 42 | Race 48 | Mean delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Sasu / sasu_v8** (independent) | 9 | **0.15** | 0.50 | **0.89** | 0.02 | 0.05 | +0.035 |
| **Marklatte** (fork of REIGN v2, structural 0.92) | 6 | 0.16 | 0.63 | 0.83 | - | 0.02 | +0.013 |
| **love** (independent) | 9 | 0.18 | **0.33** | 0.56 | 0.11 | 0.21 | +0.021 |
| Lecoo (fork of Ken v8, 0.92) | 9 | 0.20 | 0.53 | 0.78 | 0.14 | 0.21 | +0.012 |
| K3 (REIGN lineage, 0.5) | 9 | 0.22 | 0.67 | 0.78 | 0.04 | 0.13 | +0.029 |

The three chosen lines are the three best by mean percentile and come from three different lineages.
- Sasu has the best consistency: in the top quarter in 8 of 9 races and in the top 5% in both shocks.
- Marklatte's race-48 version is public and finished in the top 2% of that race.
- love has the best worst case: it was never below the top third.

**Race 48 in detail** (one run each, 90 episodes; `race48-episodes.json`):

| Miner | Passed | Steps/ep | Props per first question | Episodes with a confused reply (passed) | Without (passed) | Main failure categories |
|---|---:|---:|---:|---|---|---|
| VENUS v10 | 6 | 38.6 | 4.7 | 26 (0) | 62 (6) | process 30, request 29, did not finish 20 |
| Marklatte v2 | 16 | 39.1 | 2.6 | 24 (2) | 66 (14) | request 33, process 32, not best 7 |
| sasu_v8 | 16 | 49.5 | 1.9 | 25 (1) | 65 (15) | request 34, process 30, not best 10 |
| love | 14 | 40.5 | 1.9 | 30 (2) | 60 (12) | process 38, request 32 |

In all four miners together:
- Episodes with a confused reply passed 5 of 105 times.
- Episodes with a pacing reply were graded "process requirement missed" in 21 of 42.
- Missed process steps are the largest failure class for every miner.

Race goal texts are not public, so the process requirements behind those grades cannot be read directly. They are
inferred from the interactions only.

## 4. The three miners (static code reviews)

Line numbers refer to the archived files. Each review read the code and never ran it.

### Sasu v1 (`06b0b206…`, 698,490 bytes, public since 2026-12-03; raced 36-45; race 48 ran sasu_v8, still hidden)

- **Control.** A Haiku tool-calling loop proposes the calls. Code vetoes or holds each call, runs the interviewer,
  pages, opens listings and forces the finish (`call_reply` 11928-12062, `end_episode` 12329, `bare_finish` 12421).
- **Strengths.**
  1. Format-agnostic parsing. Pipe strings, `k=v; k=v` blocks, tables, HTML and key-spelling twins are all
     normalised before any logic reads them (`_restore` 528-561, `_records_text` 356-418, `_attr_block` 316-341).
  2. Every call is shaped against its schema, and bad calls cost no step (`_shape` 970-1036).
  3. A guaranteed finish with step reserves and a narrowing tool menu.
  4. Layered gates before an order or a decline. Examples: a cheaper hunt, wider coverage, stock re-reads, an
     audit, and a decline held until the category was read to its end (3978-4025, 12064-12132).
  5. Questions are planned from the attribute keys observed on opened listings. Approval messages are reserved.
- **Weaknesses.**
  1. Price, stock and paging keys are learned only from a top-level list (2983-3001). A wrapped observation
     switches off the price logic.
  2. A pacing request in the original message is ignored. The first question asks about 2-3 properties.
  3. There is no rephrase after confusion (7265).
  4. Duties due before choosing are never run.
  5. The category-key heuristic is fragile, and the budget check is hedged at 10× the budget.

### Marklatte v2 (`06b12b94…`, 855,889 bytes, public since 2026-12-09 12:59 UTC; the exact race-48 version)

- REIGN v2 plus 697 lines; it removes nothing. The race-48 format handling (pipe strings, `k=v` blocks, rows found
  six levels deep under any wrapper key, schema-checked arguments) is inherited from REIGN.
- **What Marklatte adds.**
  - A spend governor that estimates worst-case cost before each call (1212-1943).
  - Proxy clients and memories scoped to each episode, where REIGN built them at import time.
  - Compare-batch size learning that ignores "too big" verdicts from busy or rate-limit replies.
  - Part-code wording made general.
  - At the order gate, `ChoiceCheck` swaps a carted line for a cheaper verified listing (12992-13345).
- **Weaknesses.**
  1. The finish is not guaranteed: it needs the model to have identified the buy tool.
  2. Most wrong-order holds fire at most twice, then the order goes through. The model's cart check accepts a
     missing verdict.
  3. The category key ignores key names.
  4. Pacing is learned only after a reply complains.
  5. The 300 s clock and the "cents" default are fixed.

### love v42 (`06b123ad…`, 620,110 bytes, identical to v37; public since 2026-12-04/09; race 48 ran a hidden later version)

- **Control.** A hybrid like Sasu's. `first_moves`, the interviewer and `run_calls` (9742-10240) can veto, rewrite or
  replace each model call.
- **Strengths.**
  1. One normaliser for strings, `k=v` blocks, tables and wrappers (`_restore` 553, `absorb` 3414).
  2. Step economy:
     - repeated or cached reads are refused at no step cost (9842-9870);
     - parallel opens are merged into one compare call;
     - step conflicts are resynced.
  3. It learns how the store behaves: whether search matches any or all words, whether the price cap filters, how
     many listings the compare tool shows, and which tool shows attributes (1092-1146, 4394, 1313).
  4. It turns a would-be decline into a purchase when a fit was read (`proven_basket` 7866).
  5. Compatibility and part-code parsing, and a re-ask after a non-answer ("apart from …", 5724-5742).
- **Weaknesses.**
  1. Pacing is reactive only, and two properties are asked per message by default.
  2. Only the largest attribute block is used as proof, and there is no unit conversion.
  3. Price, stock and paging keys depend on one cached model reading, and pages are found only two levels deep.
  4. The forced finish buys without line checks.
  5. Duties due before choosing cannot be done.

## 5. Recommendation: Sasu

**Sasu is the recommended line.**

| | Sasu | Marklatte | love |
|---|---|---|---|
| Consistency (mean percentile, races 40-48) | **0.15** (9 races) | 0.16 (6 races) | 0.18 (9 races) |
| Shock races | top 2% (race 42), top 5% (race 48) | top 2% (race 48); race 42 not raced | top 11% / 21% |
| Finish | guaranteed | not guaranteed | near-guaranteed, unchecked forced buy |
| Wrong-order guards | layered | expire after two holds | forced buy skips them |
| Lineage | independent | REIGN, which is widely forked | independent |

Its mechanisms are general: format-agnostic parsing, schema-shaped calls, layered gates and a forced finish. They
are what a store change does not break. It shares the field-wide gaps, confusion and pacing, which the combination
plan below addresses. **Caveat:** the public base is v1. The race-48 code (sasu_v8) is hidden until about five days
after its submission (around December 13). When it is released, check it and re-base if it carries the race-48
robustness.

## 6. Combination plan (a fork of Sasu, built under the fork rules)

The plan is ordered by expected effect on the race score. Each step is stated as a general design change, and none
targets an analysed task. Team code is re-implemented in the fork's own structure, never copied (fork rule 10). Code
from public agents may be used, but similarity and the size limit are measured after every package: Sasu is 698,490
bytes, which leaves about 200 KB under the 900,000-byte limit, so removing weak paths comes first.

1. **Dialogue that survives confusion and pacing** (all four miners fail here: 5 passes in 105 confusion episodes).
   - Read pacing rules in the request as a procedural duty. From the start, ask one property per message.
   - Name properties in everyday words with two or three example values taken from the store's own values. Never
     use raw attribute keys such as "fa pattern", "kid years" or "backset".
   - After a confused reply, re-ask the *same* property once, shorter and with examples. Use love's related-key
     fallback only if the second answer is empty, and keep a message for it.
   - Sources: this is the field-wide gap. Re-implement fork_1's single and plain retry, its store-value answer
     reading, and its pool-wide property ranking.
2. **Process duties with timing.** Duties due before search, after search, before order and before end, including
   the cases Sasu and love cannot run (before choosing). Sources: fork_1's duty timing and composed content duties;
   Sasu's gate keeps the order-time checks.
3. **Observation robustness everywhere.** Keep Sasu's parser. Add Marklatte's row lifting under any wrapper key, so
   that price, stock and paging keys are learned from wrapped lists too (Sasu weakness 1).
4. **Code-owned evidence** (from fork_1 R5.1 and X0):
   - Structured needs and calibrated verdicts (stated, contradicted, unstated, uncheckable). They were checked against
     120 graded qualifying episodes: 85 of 86 passed purchases were eligible.
   - Limit typing from the request's own wording, and grounding needs in the store's vocabulary.
   - X0's membership proof with plural and conjunction folding of category labels, refusing accessory aisles.
   - X's 129-episode adversarial actor corpus as a zero-wrong-order gate for every finish-path change.
5. **Best option and coverage.**
   - Marklatte's `ChoiceCheck`: a cheaper verified listing replaces the carted one.
   - love's store-behaviour learning: match mode, price-cap filter, compare size.
   - fork_1's category sweep and price-ordered verification.
6. **Finishing and budgets.**
   - Keep Sasu's guaranteed finish.
   - X0's F2 terminal act: at a stop, buy the best fully verified listing, else decline only on proven
     infeasibility. It measured +8 recorded episodes with 0 wrong orders after the latent-defect fix.
   - love's free refusal of repeated reads.
   - Marklatte's spend governor and per-episode clients.
   - Remove the 10×-budget hedge.

**What not to take.**
- X's stacked proof obligations: they refused correct finishes 247 times against 29 wrong ones
  ([R19 analysis](../../notes/r19-overrestriction-analysis/README.md)).
- Marklatte's guards that expire after two holds.
- love's forced buy without line checks.

## 7. Immediate consequence for our current lines

- **fork_1 (cruz v0 and v2) cannot read race-48 listings.** Its parser read 0 listings in 1,522 race-48 observations
  that carry string records. In such worlds its fit table, sweep and gates have nothing to work on, and only the
  model sees the raw text. The root cause is general: "listing records serialised as text". The next fork_1
  version should add a general text-record normaliser (re-implemented) before any other change, together with
  item 1 above.
- **X family:** the same contract check is due in the X build session (string records, wrapper keys, pacing and
  confusion). It is the X build session's line, so it is only flagged here.

## 8. Limits

- One race of the new kind. Race goal texts are hidden, so process failures are inferred from interactions.
- The code reviews are static.
- The newest versions of Sasu and love are hidden, so their race-48 behaviour is known only from episodes, not code.
- Weighted scores come from the public API and are not a guarantee of future rules.
