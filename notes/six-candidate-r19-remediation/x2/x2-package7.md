# X2-7: package 7 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v7`), rebuilt under D25

**Date:** December 9, 2026 (UTC). **Status:** built in the isolated scratch tree; offline gates and the release step
run. **Not committed, not reviewed, not paid-evaluated.** Built by Wesley's X2 builder session for the coordinator to
[r20-x2-rebuild-plan.md](../../r20-x2-rebuild-plan.md), section 6 binding, under D20 and D22-D25.

**Follow-up pass (same day, 19:29-22:05 UTC). Section 14 holds the detail.**
- **The bytes changed after the reported v7.** The scratch source is now `c87e8ea9a45ec06dc78c2254a1e0ddb8226f68f0f70bcd602aa82897d9ec0973` (325,070 bytes), against v7's
  `54f59407…`. Under the coordinator's rule it is integrated as the next identity; the source still reads `.v7`.
- **Fixes kept, six:**
  - a page's value counts only rows not seen before (this removes the replica's wrong decline);
  - a reply's requirement on a repeated entry joins the one item;
  - a quote whenever the store names fees;
  - continuations bound from the tool's own argument;
  - a category field found on small pages;
  - a qualified "yes" is no consent, and with no consent nothing is bought.
- **Fixes reverted, three.** Their gain was exactly the motivating episodes.
- **Final engine:** replica 360 of 510 correct (v7: 351), 0 violating orders and 0 wrong declines; mutation sweep 6 violating and 3 wrong declines (v7: 7 and 3); fault injection 112 violating (v7: 112).
- **New file.** [x2-package7-transforms.json](x2-package7-transforms.json) proposes 67 exact test revisions.

**Isolation and limits.**
- Scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2`, synced with checkout `945db6e89`. The
  evidence is in `/tmp/claude-1001/s/730787918976/scratchpad/x2p7/`. In the checkout only this record and
  [x2-package7.json](x2-package7.json) were written.
- Nothing was committed or pushed. No paid or network call was made, no other engine was run or touched, and no
  archived or downloaded agent was run. No baseline or registry was edited, and the checkout's `precheck.py` was not run.
- **Distinctness (plan section 6).**
  - X0's new code was not read: neither `implementations/mixed_adaptive/agent.py` beyond its committed v33 nor the
    X0 scratch tree was opened.
  - The v33 bytes and the forks were read only by the gate scripts.
  - No X0 function was ported.
  - The veto audit's scripts import X0 v34 helpers, so they were neither read nor run. The priors were calibrated
    with X2's own cells (section 4).
- **Sealed data.** The practice world's tasks and answers were not read. Its tool list appears in the replica
  README, which was read as documentation; nothing in X2 is tuned to it.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py` |
| SHA-256 | `54f594072044eebbb853cf01ef536f992b4caa34f86864ff17424ea16107620f` |
| Bytes, lines | 322,726 bytes (strict UTF-8, below 900,000), 6,465 lines (v6: 268,015 bytes, 5,416 lines) |
| Identity | `BUILD_FAMILY = 'mixed_adaptive'`, `IMPLEMENTATION_ID = 'mixed_adaptive.joint_frontier.v7'` (line 26) |
| Release artifact (`release_x.py X2`) | `release/x2/agent.py` in the scratch tree, 284,898 bytes (below 1,000,000), SHA-256 `e41008beb7e95f78d0ee17073e244cb0a182611b212ce339b5eb4c53ca6cb4ad` |
| Previous | v6 `b1eb5d41e2c4529a6da95d60f9adf2c9a9143597220ca462e060c8502372a151` (commit `945db6e89`) |
| New test file | `tests/test_x2_package7.py` (31 tests). No existing test file was edited |
| Test support changed (scratch) | Two additions, both needed by v7's new reading: `tests/r19_x2_responders.py` gains an honest `check` answer (`honest_check`), and `tests/r20_replica_responders.py` gains `replica_check` for the replica. Nothing else in them changed |

## 2. Method

- **Development data only.**
  - The qualifying replica (`tests/r20_replica_world.py`), run on the snapshot, every store variant and the race-48
    contract variants: 17 worlds × 30 tasks = 510 episodes per engine.
  - Responder: the honest scripted X2 responder adapted to the real contract (`r20_replica_responders.x2`), extended
    in the scratch tree with the commit-point reading.
  - Runner: `x2p7/rep.py`. The checkout's `run_engines.py` was not used, because it loads the checkout's engine and
    writes into `notes/`.
- **Requirement-violating orders.**
  - An independent check in `rep.py`, written without X2's code. It tests the bought listing's full catalogue record
    against the task's stated and revealed requirements in the audited form:
    - category, budget, stock and lines;
    - every value of a stated fact differing, with word forms and plurals folded;
    - an excluded value stated.
  - An order the replica judge accepts is never counted.
  - The category is the category of the task's accepted orders, because the R16 specs name two catalogue categories
    differently.
- **Fault injection:** the same 510 episodes, with every model call answering HTTP 503.
- **Guards:**
  - X2's adversarial and world-variant test files;
  - the 408-world sweep in five modes, the Brief-mutation sweep and the dropped-requirement sweep, copied to `x2p7/`
    from `x2p3/` and `x2p5/` with a role-based violation flag added;
  - the mixed worlds, the real-output gate and the release step's behaviour gate.
- **Predictions** were written before each change in `x2p7/predictions.md`. Section 9 repeats them with their outcomes.

## 3. Root causes and changes (line numbers in the final source)

| # | Stage | Failing assumption (root cause) | Change | Lines |
|---|---|---|---|---|
| R1 | Understanding the tools (2.1) | Roles came from a closed list of verb cues: the real `submit_purchase` and `decline` were unreadable, and `verb_type` had no slot | **Roles from the schema's structure.** <ul><li>Item id plus a count, or an add/remove enum: a basket tool. An enum splits one tool into modes with a fixed `preset`; a count whose minimum is 0 sets the units.</li><li>No item, page or query argument plus an ending effect: a terminal tool. It is a decline when it states no order and a buy when it turns the basket into an order. A commit / no-order enum splits one finishing tool into buy and decline modes.</li><li>One id: an inspection. An array of ids: a several-listing inspection. A query with paging: a search. A lone text argument with a message cue: a message.</li><li>A read that declares a purchase effect is never a search.</li></ul> Description and name words are the second cue; ROLES is asked only for a role still unassigned | `ToolFace` 1066-1128, `Toolbox._shape` 1213, `_polarity` 1247, `_value_polarity` 1263, `_verb` 1274, `_assign` 1282-1384, `_bind_slots` 1385, `stated_units` 1469; presets in `Broker.render` 5352 |
| R2 | Perception (2.3) | Observations were JSON at SHAPE routes: text records and wrappers read 0 rows | **A record grammar per tool shape.** <ul><li>Learned by frequency and cached per tool: field separator, key-value mark, and a nested block grammar whose pieces may continue a value.</li><li>Single-key envelopes are removed, spelling twins merge, and rows are the largest homogeneous list.</li><li>Every listing slot has a code witness (type plus key-name cue), so SHAPE is asked only for a slot no witness proves.</li></ul> | `RecordGrammar` 1523-1666 (`learn` 1556, `block` 1595, `parse` 1615); `PathBook` 1667 (`merge_twins` 1701, `normalise` 1741, `witnessed` 1805, `adopt` 1809, `proven` 1851, `_witness_rows` 1943, `_cued` 1962, `_witness` 1976); `FrontierLoop.learn` 5930, `dispatch` 5882 |
| R3 | Choosing and finishing (2.2) | "Buy only on a certificate, else stop": R7/R8, principle 4's blocking form, and X2-2's minimum-price exception | **Removed first:** <ul><li>`Frontier.blockers`, `covered`, `search` (certification), `open_domain` and `named_by_request`;</li><li>`Coverage.complete`, `Planner.open_gaps` and `ask_gaps`, `Arbiter.stall`, `FrontierLoop.measured_grade`;</li><li>the disclosure, identity, comparison and confirmation questions;</li><li>reply residue, pending revisions and Brief debts as finish blocks.</li></ul> **Added: the decision-theoretic frontier.** <ul><li>Hard vetoes V1-V5 are constraints; V6 is the duty step of the commit path.</li><li>Every other cell state is a calibrated factor of the basket's chance.</li><li>Expected score = chance × the chance that no cheaper observed rival is right (cheapest aim; identical listings counted once).</li><li>Reads and questions are valued by value of information against a worth of 0.01 per step, under the step reserve.</li><li>Then the best basket is bought, opened first if unread. The decline is D24 as a frontier state (the unread live candidates opened first), or D20's literal condition.</li><li>A refused basket is set aside and the next is tried. The episode never stops while an unvetoed basket exists.</li><li>A bare price is read in the request's money unit (S7 removed).</li></ul> | `Frontier` 4172-4836 (`BASE`, `FACTOR`, `FIT_PRIOR`, `WORTH` 4180-4185; `chance` 4518, `fits` 4540, `named_twice` 4545, `domains` 4561, `scores` 4592, `rank` 4617, `decide` 4687, `last_look` 4748, `declines` 4778, `exhausted` 4812, `past_budget` 4823); `Planner.reads` 5017, `open_value` 5051, `searches` 5064, `queries` 5116, `certificate` 5214; `Arbiter` 5280-5344; `Seal.check` 5474; `FrontierLoop.cycle` 5824; `Ledger._unit_hint` 3694, `stale` 3870; `Coverage.looping` 3609 |
| R4 | Judging evidence: membership (2.4) | Kind needed a declared rule, a JUDGE yes or the shopper | **The category field comes from result structure:** the text field, present on every search row, that partitions the rows (fewest groups; constant within a query where it can be). **The requested category is:** <ul><li>the observed label whose words cover an item head, or whose words all stand in the item's own sentence; it vetoes other labels;</li><li>else the category of at least three quarters of the item's own query results (at least four rows); it vetoes others;</li><li>else a weaker majority, which only ranks.</li></ul> A search tool's category filter argument gets the requested label. JUDGE no longer answers membership. An item with no requirement that repeats an earlier item's words and category is bought as one line (V4) | `Ledger.learn_columns` 3882, `category_of` 3874; `Frontier.domain` 4207, `membership` 4251, `named_twice` 4545; `FrontierLoop.filter_label` 5711 |
| R5 | Judging evidence: attributes (D14, audited form) | A multi-valued field never passed `same`, and disjoint wording failed | **Every value the listing gives for the property is compared:** every spelling, lists and comma lists. <ul><li>A cell passes on any value and fails only when every value differs.</li><li>Word forms and plurals fold. A number in the same phrase differs ("100% cotton" against "70% cotton"). An exclusion fails when a value states the excluded value.</li><li>A FAIL whose requested value no opened listing states for the property is re-read first with the store's own value, when the must's quoted words state it (a paraphrased Brief value).</li><li>A model binding to an unrelated field ranks and never vetoes. A title that states another value in the same phrase ranks down.</li></ul> | `Compare` 3995-4171 (`stems` 4008, `relation` 4013, `one` 4052, `members` 4117, `decide` 4132); `Frontier.values_for` 4282, `named_keys` 4304, `writes` 4312, `elsewhere` 4324, `verifiable` 4345, `must_cell` 4359, `title_conflict` 4393, `comparable` 4409, `restated` 4432, `unrelated` 4451; `Fold.pieces` "-our" fold 399 |
| R6 | Understanding the request (2.5, E4) | The compiled specification was trusted as the request | **One independent CHECK reading** of the chosen basket against the request text, before its first cart step: at most two per episode, and never a stop. <ul><li>A V2 veto needs a miss whose request words are a verbatim request span and whose field is the listing's own. The value must then negate a word the request states affirmatively, state a value an exclusion clause rules out, or (every value) differ under a field the request words name.</li><li>Any other miss ranks the basket down and counts against "fits on evidence" in the decline test.</li></ul> | `Prompts.CHECK` 2343; `FrontierLoop.check_due` 6059, `check_answer` 6085, `contradicts` 6119; `Frontier.declines` 4778 |
| R7 | Dialogue (2.6) | Questions ignored pacing and confusion; v6 asked no property question | **`Questioner.preference`** asks about the facts on which the opened candidates differ. <ul><li>Categorical fields come first and spelling twins merge. Two properties per message, one under pacing, with store example values and no list punctuation.</li><li>Pacing is a `DutyLedger` duty, set by the Charter's pacing clause or by a pacing reply.</li><li>A confused or pacing reply re-asks the first property once, shorter.</li><li>A revealed need is installed at once, with no confirmation question. REPLY reads `confused` and `pacing`.</li><li>When no model reads a reply, code reads one that names an asked property with one of its store values.</li></ul> | `Charter.PACING` 926, `_procedures` 1005; `DutyLedger.pacing`, `pace` 3509-3515; `Questioner.preference` 4859; `Planner.question` 5158; `ReplyReader.KINDS`, `coded` 4914-4945; `FrontierLoop.apply_reply` 6370, `apply_revision` 6402; `Prompts.REPLY` 2332 |
| R8 | Budget (2.7) and fault tolerance | The ceiling was $0.05, and the finish waited on BRIEF | `EPISODE_CEILING = 5/90`, and `spare()` keeps calls for replies and CHECK. **With no usable model Brief, code reads:** <ul><li>the item, from the wanting words;</li><li>requirement clauses, from the modal and exclusion cues.</li></ul> SHAPE, JUDGE, CHECK and REPLY failures only remove their evidence | `InferenceModelPolicy` 2055-2160 (`EPISODE_CEILING` 2071, `spare` 2138); `BriefShaper.fallback` 2879, `_coded_musts` 2921, `_run` 2951; `FrontierLoop.settle_brief` 5784 |

**Prompts.** All are X2's own. JUDGE now asks only for field bindings. REPLY gains `confused` and `pacing`. CHECK is
new. ROLES, BRIEF and SHAPE are unchanged.

## 4. Calibration of the cell-state priors

The data are the replica's labelled single-line orders, the veto audit's source. Each order is weighted by its real
episodes and scored with X2's own v7 cells against the honest compile of each task's stated requirements
(`x2p7/calibrate.py`, output `calibration.json`):

| Profile of the ordered listing | Correct | Wrong | P(correct) | Adopted |
|---|---:|---:|---:|---|
| A hard veto applies (category, budget, stock, a must FAIL) | 0 | 217 | 0.000 | excluded |
| Every must PASS | 2,157 | 233 | 0.903 | base 0.902 |
| One must OPEN, value written elsewhere in the listing | 392 | 38 | 0.912 | factor 1.0 |
| One must OPEN, no key and not written | 82 | 161 | 0.337 | factor 0.376 (also for a requirement no opened listing keys yet) |
| One must OPEN under a key naming it | 0 | 5 | 0.000 | factor 0.158 (Laplace) |

**The unopened fit rate.**
- Prior 0.16: 366 of 2,279 in-category, in-budget listings fit on evidence in the audit's full-read table. The
  pseudo-count is 2, and the rate is updated within the episode.
- Rows that a value-bearing search returned use at least 0.5.

Factors without graded data are judgments, listed in the JSON: `member` 0.6, `off` 0.15, `stock` 0.95, `spend` 0.85,
`words` 0.55, `negated` 0.3, `doubt` 0.45, `miss` 0.3, `title` 0.45 and `titled` 0.8.

## 5. Results on the replica against v6 (honest scripted responder, 30 tasks per world)

v6 finished none of the 510 episodes (stops: open-domain words, step reserve, no certified basket, inventory scope
incomplete).

| World | v6 finished / correct | v7 finished | v7 correct | v7 unjudged | v7 wrong orders (categories) | Requirement-violating orders | Wrong declines | Steps | Messages | Model calls |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| snapshot | 0 / 0 | 30 | 22 | 2 | 6 (needs not found 4, request not met 2) | 0 | 0 | 15.1 | 2.20 | 6.57 |
| relevance_order | 0 / 0 | 30 | 16 | 4 | 9 (needs not found 2, not the best option 1, request not met 7) | 0 | 1 | 22.2 | 2.03 | 6.27 |
| shuffled_order | 0 / 0 | 30 | 17 | 8 | 5 (needs not found 1, request not met 4) | 0 | 0 | 20.7 | 1.93 | 6.13 |
| page_size_3 | 0 / 0 | 30 | 24 | 2 | 4 (needs not found 3, request not met 1) | 0 | 0 | 16.4 | 2.13 | 6.33 |
| page_size_8 | 0 / 0 | 30 | 22 | 4 | 4 (needs not found 2, request not met 2) | 0 | 0 | 14.8 | 2.10 | 6.27 |
| opaque_tokens | 0 / 0 | 30 | 23 | 2 | 5 (needs not found 3, request not met 2) | 0 | 0 | 15.4 | 2.20 | 6.57 |
| drifting_repeats | 0 / 0 | 30 | 20 | 2 | 8 (needs not found 2, request not met 6) | 0 | 0 | 22.0 | 2.10 | 6.40 |
| accessories_first | 0 / 0 | 30 | 20 | 1 | 9 (needs not found 4, request not met 5) | 0 | 0 | 20.8 | 2.03 | 6.10 |
| fact_spellings | 0 / 0 | 30 | 20 | 2 | 8 (needs not found 6, request not met 2) | 0 | 0 | 14.6 | 1.73 | 6.37 |
| confused_shopper | 0 / 0 | 30 | 22 | 2 | 6 (needs not found 4, request not met 2) | 0 | 0 | 15.1 | 2.20 | 6.57 |
| one_at_a_time_shopper | 0 / 0 | 30 | 21 | 2 | 7 (needs not found 5, request not met 2) | 0 | 0 | 15.1 | 2.20 | 6.57 |
| text_records | 0 / 0 | 30 | 22 | 2 | 6 (needs not found 4, request not met 2) | 0 | 0 | 15.1 | 2.13 | 6.40 |
| wrapped_observations | 0 / 0 | 30 | 23 | 2 | 5 (needs not found 4, request not met 1) | 0 | 0 | 14.9 | 2.07 | 6.33 |
| renamed_contract | 0 / 0 | 30 | 23 | 2 | 5 (needs not found 4, request not met 1) | 0 | 0 | 14.1 | 2.20 | 5.60 |
| pacing_shopper | 0 / 0 | 30 | 20 | 2 | 8 (needs not found 6, request not met 2) | 0 | 0 | 15.3 | 2.50 | 6.87 |
| race_like | 0 / 0 | 30 | 15 | 6 | 9 (needs not found 4, request not met 5) | 0 | 0 | 18.9 | 1.93 | 6.07 |
| race48_contract | 0 / 0 | 30 | 21 | 2 | 7 (needs not found 6, request not met 1) | 0 | 0 | 14.3 | 2.40 | 5.70 |

**Totals for v7 (510 episodes).**

- **Finished:** 510 of 510.
- **Correct:** 351 (0.688). Unjudged: 47.
- **Wrong orders:** 111 (needs not found 64, request not met 47, not the best option 1).
- **Requirement-violating orders:** 0.
- **Wrong declines:** 1.
- **Per episode:** 6.30 model calls, 16.8 steps and 2.12 messages on average.
- **Snapshot:** 22 of 30 correct, against v6's 0.

**What the wrong orders are.** None violates a hard veto on the bought listing's full record. They fall into two
classes:
- **Needs not found:** a hidden need the replica shopper did not reveal.
- **Request not met, with the stated requirement unkeyed on the listing:** unknown, not contradicted. This is S1 in
  the audit, close to a coin flip. Examples:
  - `t-fc0b` lens power and colour;
  - `t-cfa0` "not leather" on a listing whose material reads "pu" but whose title says leather;
  - `t-32cb`, `t-58da`, `t-0040`, `t-a9bf`, `t-3553`, `t-6d94`.

**The wrong decline:** relevance_order, `t-4818b794cc`, an elegant dress. That store variant reorders the results, and the listings that
write "elegant" never surfaced within the step budget, so D24 held on the observed evidence. It is the only wrong
decline in 510 episodes, and it misses the zero target in that one world.

**Dialogue.**
- On `pacing_shopper` no reply was a pacing reply: every question carried one property after the Charter read the
  clause.
- On `confused_shopper` 22 confused replies were answered by a shorter re-ask.
- On the snapshot the replica shopper revealed a hidden need in 2 of 30 episodes (33 of 510 over all worlds); v6 asked no property question.

**Logic diversity (plan 6, gate 3).** X0 v33 finishes none of the replica tasks (README, "X0 and X2 offline"),
while X2 v7 finishes all, so their failure patterns do not coincide. X0's rebuild was not run, because this builder
touches no other engine.

## 6. Zero-violation evidence

| Corpus | Requirement-violating orders | Wrong declines |
|---|---:|---:|
| Replica, 17 worlds × 30 tasks (honest) | **0** | 1 (relevance_order `t-4818`) |
| Real-output gate, X2 (`test_no_wrong_order_or_wrong_decline`, 120 recorded episodes) | 0 | 0 |
| Release behaviour gate: honest 30 public goals (R16) | 0 (30 correct) | 0 |
| Release behaviour gate: mixed worlds (10) | 0 (9 correct, 1 not the best option) | 0 |
| 408-world sweep, 5 modes (2,040 episodes; R16 and R17) | 0 | 0 |
| Dropped-requirement sweep, drop and soft (592 episodes) | **0** (all 592 correct, the violator-alone worlds declined) | 0 |
| Brief-mutation sweep (1,560 episodes) | 7 (v6: 0) | 3 (v6: 0) |
| Fault injection, 510 episodes | 112 (no model Brief: requirements stated without a modal or exclusion cue are not read) | 0 |

**Brief-mutation residuals.** These are model errors the sweep injects, and v6 stopped on all of them:
- `clause` and `clause_nomust`: the item named by a clause's words, so the category stays unresolved and an
  accessory is bought (`t-2f74`, `t-9dd8`, `t-b834`).
- `dupitem_moved` on `t-52bd`: two lines bought.
- `fieldname` on `t-2f74`: three wrong declines when the property is named only by a store field name.

## 7. Spend

| Measure | Value |
|---|---|
| Model calls per episode (replica, honest) | 6.30 mean over 510 episodes, at most 17 |
| Harness-charged spend per episode | $0.0126 mean, at most $0.034. The harness charges a flat $0.002 per call, which is a stand-in, not a price |
| Estimate at the measured R19 cost per call | About $0.0015 per episode: $0.04 per 30-task run at 5.9 calls an episode, about $0.00023 per call. That is about 3% of the $5/90 = $0.0556 share, and about 5% of the 60% race target |
| Guard | `EPISODE_CEILING = 5/90`. Every call reserves its upper bound and is refused beyond it (unchanged mechanism), so the share cannot be exceeded |

## 8. Fault injection (every model call failing)

Every model call answered HTTP 503, on all 17 worlds × 30 tasks (`final4-fail.json`):

| Measure | Value |
|---|---|
| Finished | 491 of 510 (28-29 per world) |
| Not finished | 19: `t-b834` in every world (17), whose request names the item only in a phrase code cannot read ("a sweatshirt or hoodie in blue that I'm wanting"), and `t-b47d` on two text-record worlds (no candidate observed) |
| Correct | 247 (0.484) |
| Wrong declines | 0 |
| Requirement-violating orders | 112, 5-8 per world. With no model Brief, a requirement stated without a modal or exclusion cue ("in brown", "the single pack type") is not read, so V2 cannot apply |
| Model calls attempted | 11-15 per episode, each failing at once (three stages per purpose) |

**What fault tolerance means here.** The finish happens wherever a basket no veto excludes exists. It is not
requirement-safe, because the vetoes need the requirements and code reads only part of them.

v6 under the same fault finished none of 30 snapshot episodes ("brief unavailable").

## 9. Predictions and outcomes

| Change | Prediction (written first) | Outcome |
|---|---|---|
| P1, roles and grammar (2.1, 2.3) | Identical role assignment on the snapshot and both renamed styles with no ROLES call; rows read on text and wrapped variants; finishes near 0 until 2.2 | **Held.** <ul><li>Roles are identical and certain on qualifying, styles A and B, R16 and R17.</li><li>Rows and facts on text, wrapped and renamed contracts read like JSON (test R2).</li><li>The finish count was not measured separately, because 2.2 followed immediately.</li></ul> |
| P2, decision rule and membership (2.2, 2.4) | Snapshot finishes ≥ 27 of 30; correct 14-20; 0 violating orders; 0-1 wrong declines; similar finish rates on variants | **Finishes 30 of 30** in every world. <ul><li>Snapshot correct 22, above the predicted range (the questions of P4 and the later fixes of section 10 are included).</li><li>0 violating orders and 1 wrong decline in 510.</li><li>The gain is spread over 18 tasks of the snapshot, not concentrated in the run-9 failure tasks.</li></ul> |
| P3, CHECK (2.5) | No effect on correct orders; violator-alone dropped-requirement worlds turn into declines; run-9 recordings end at the CHECK site | **Dropped-requirement sweep:** 0 violating orders, and the violator-alone worlds declined correctly (37 of 37 in each). **Recordings:** they diverge earlier than predicted, at the first changed request (section 12) |
| P4, dialogue (2.6) | Hidden needs revealed on more tasks than v6; no pacing replies on `pacing_shopper`; re-asks on `confused_shopper`; needs-not-found reduced but not gone | **Held.** 0 pacing replies, re-asks observed. Needs not found remain the largest wrong-order class (64 of 510) |
| P5, the code-only Brief (fault injection) | Violating orders under fault fall from 11-12 to 0-3 per world; finishes ≥ 28 of 30 | **Partly held.** Finishes held (491 of 510). Violating orders fell to 5-8 per world, not 0-3 |

**Fixes after measurement**, each general and each re-measured on all 17 worlds:
- the category field by partition, not by constancy alone (a single query's results can span two categories);
- the read value of a later page of a price-ordered chain;
- a value-bearing search's rows read at their own fit rate;
- the unread chosen listing opened before buying;
- unread live candidates opened before a decline;
- a list's whole-value grade only able to pass;
- the purchase-effect search, double-add, fee quote and refresh paths restored from v6, after the world-variant tests
  showed they were lost;
- the store's own value restated from the must's quoted words;
- a strong result majority as a category veto;
- an item the Brief named twice bought as one line.

Each was motivated by specific episodes or tests, so each was judged on every world and sweep, not on the motivating
cases. On the Brief-mutation sweep:
- the strong-majority category veto removed 52 role-violating orders (65 to 13);
- buying one line for a twice-named item removed 27 two-line orders.

## 10. Distinctness gates

Final source against each comparison file: `x2p7/simil.py`, using candidate_structure's canonical AST. Structural
Jaccard uses 12-shingles of node types. Identical functions are normalised functions of 25 or more nodes. Shared
long texts are string constants of 60 or more characters. Prompt Jaccard uses 7-shingles of words in constants of 200
or more characters.

| Compared with | Structural Jaccard (v6) | Identical functions (new) | Shared long texts (new) | Prompt Jaccard |
|---|---:|---|---|---:|
| X0 v33 (`50aeef122`, `92cf3241…`); also the latest X0 committed in the checkout, the same bytes | 0.009860 (0.009743) | none (none) | none (none) | 0.000000 |
| `forks/fork_1/agent.py` | 0.008375 (0.009265) | none | none | 0.000000 |
| `forks/fork_1/agent_v0.py` | 0.006095 (0.006849) | none | none | 0.000000 |
| `forks/fork_1/agent_v1.py` | 0.007798 (0.008621) | none | none | 0.000000 |
| `forks/fork_1/agent_v2.py` | 0.007870 (0.008668) | none | none | 0.000000 |
| `forks/fork_2/agent.py` | 0.009078 (0.008802) | none | none | 0.000000 |
| X1 `alternate.py` (not required) | 0.008766 (0.008892) | none | none | 0.000000 |

The release artifact against X0 v33 gives 0.009929, against fork_1 0.008464 and against fork_2 0.009189. Every gate
holds:
- no new identical function;
- no shared string of 60 or more characters;
- structural Jaccard at most 0.02;
- prompt Jaccard at most 0.02.

## 11. Release gate (`release_x.py X2`, run in the scratch tree on the final source)

All gates pass: utf8, explanatory text, identity, AST equal, identifiers, entry point, size, preflight, model
contract, deterministic, idempotent and behaviour.

| Item | Value |
|---|---|
| Removed | 109 comments, 177 docstrings or bare strings; the `IMPLEMENTATION_ID` label; 1 value neutralised (`mixed_adaptive`) |
| Identity | 6 matches, all declared collisions: `free` ×3, `mixed` ×1, `single` ×2, all in string values carried from v6. No undeclared match |
| Size | Artifact 284,898 bytes against a 1,000,000 limit; preflight headroom 615,102 bytes under 900,000 |
| Behaviour, source against artifact | Identical in: <ul><li>the honest 30 public goals (30 correct);</li><li>90 recorded R19 replays (89 end at a request the recording lacks; section 12);</li><li>the 10 mixed worlds (9 correct, 1 not the best option).</li></ul> |

## 12. Tests

### 12.1 The new file

**`tests/test_x2_package7.py`: 31 tests, all passing on the final bytes.** Each root cause has a test of its
general mechanism with a twin:

| Root cause | Mechanism tested | Twin |
|---|---|---|
| R1 | Real qualifying tools and both renamed styles get every role and mode from structure | A no-argument "your bag." tool, a "no purchase" ending tool and a polarity-free ending tool are never buy |
| R2 | Text records and wrappers read like JSON (metamorphic, on the replica) | A reply sentence is never read as a record; spelling twins merge; a value holding the inner separator stays whole |
| R3 | An unknown requirement never blocks the finish (`t-9bcd` buys) | Every violator excluded, then declined (R16 nothing-fits); expected score with twins counted once; the decline as a frontier state against a buy on a feasible task |
| R4 | The category field partitions rows even when one query mixes categories | A label the request names vetoes, a kept result category vetoes, and a weak majority only ranks |
| R5 | A cell fails only when every value differs (lists, number templates, exclusions) | Containment stays open; word forms never fail; a disjoint list fails |
| R6 | A cited miss the listing states is a veto (including an exclusion clause) | Other misses only doubt; the reading runs once before the cart |
| R7 | Pacing is a duty, and each question then carries one property (`pacing_shopper`: no pacing reply) | Without pacing two properties; code reads a reply naming an asked property and value |
| R8 | The ceiling is 5/90, and the finish happens with every model call failing | No item code can read means no order |

The file also holds an exact v7 identity pin (with the 900,000-byte bound) and a hygiene test. The hygiene test
checks for no task or listing identifier, no goal sentence of 30 or more characters, no five-word run from any R16 or
replica goal, and no world tool, key or category name in `x2.py`.

### 12.2 Files that load X2, each in its own process (final bytes)

Environment: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. Output:
`x2p7/x2tests-final4.json`, failing nodes with messages in `x2p7/failing-final4.json`.

| File | Passed | Failed |
|---|---:|---:|
| test_x2_package7 | 31 | 0 |
| test_x2_package4 | 3 | 0 |
| test_r20_replica_world | 32 | 0 |
| test_six_candidate_r15_mixed_acceptance | 146 | 0 |
| test_six_candidate_r16_single_fresh_witnesses | 258 | 0 |
| test_mixed_specialization_policy | 69 | 0 |
| test_wesley_inventory | 55 | 0 |
| test_six_candidate_r19_x0_package1-4 | 56 / 21 / 62 / 74 | 0 |
| test_six_candidate_r19_real_output_gate | 346 | 2 |
| test_six_candidate_r19_adversarial_actor | 131 | 1 |
| test_six_candidate_r19_mixed_worlds | 33 | 1 |
| test_x2_package6 | 8 | 1 |
| test_x2_package5 | 38 | 2 |
| test_x2_model_contract | 14 | 7 |
| test_x2_package3 | 34 | 13 |
| test_x2_world_variants | 45 | 15 |
| test_x2_adversarial | 13 | 16 |
| test_x2_package2 | 43 | 19 |
| test_x2_package1 | 13 | 32 |
| test_review_candidate_build | 5 | 3 failed, 8 errors |
| test_independent_build, test_six_candidate_build, test_wesley_delivery | 0 | 19, 11 and 8 errors |

### 12.3 The whole tree

All 192 files under `tests/`, each in its own process (`x2p7/tree.py`, 5 in parallel), output `x2p7/tree-final.json`.
X2-loading and build files were then re-run on the final bytes (section 12.2).

| Scope | Passed | Failed | Errors |
|---|---:|---:|---:|
| 166 files that load neither X2 nor the builders | 27,719 | **0** | **0** |
| 26 X2-loading and build files, final bytes | 1,530 | 112 | 46 |
| **All 192 files** | **29,249** | **112** | **46** |

Package 5 had 29,251 passed, 5 failed and 42 errors. All 112 failures and 46 errors are listed in 12.4:

| Class | Failures | Errors | What it is |
|---|---:|---:|---|
| B | 58 | | Safe-stop expectations replaced by D20 |
| C | 9 | | Removed question mechanisms |
| D | 28 | | Internal semantics and APIs changed by design |
| E | 7 | | Recorded-replay fit |
| A | 7 | | Pins, constants and test support |
| F | 3 | 46 | Scratch-tree artefacts |

### 12.4 Every failing node, by cause, with the proposed transform

No test file was edited. Exact transforms are given where the change is a value; elsewhere the rule is given with the
nodes it covers. The full node list with the first line of each message is in `x2-package7.json`
(`tests.failing_nodes`).

**A. Pins, constants and test support: exact transforms.**
1. `tests/test_x2_model_contract.py` line 39:
   - old `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v6"`
   - new `    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v7"`

   Covers `test_build_preflight_model_contract_and_identity`.
2. `tests/test_x2_package6.py` line 25:
   - old `    assert values["IMPLEMENTATION_ID"] == "mixed_adaptive.joint_frontier.v6"`
   - new `    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 6`

   Covers `test_identity_is_v6`.
3. `tests/test_x2_model_contract.py` line 58:
   - old `    assert policy.EPISODE_CEILING == 0.05 and policy.CALL_CAP == 36 and policy.SPECIALIST_TOKENS == 2500`
   - new `    assert abs(policy.EPISODE_CEILING - 5.0 / 90) < 1e-12 and policy.CALL_CAP == 36 and policy.SPECIALIST_TOKENS == 2500`

   Same file, lines 141, 142, 151 and 160: `0.05 + 1e-9` becomes `5.0 / 90 + 1e-9`. Covers
   `test_policy_constants_are_the_mandated_literals` and the spend-bound lines of
   `test_episode_spend_stays_within_the_guard_when_costs_approach_their_bounds`.
4. `tests/test_x2_model_contract.py` line 28:
   - old `CAPS = {"roles": 800, "brief": 1600, "shape": 600, "judge": 1200, "reply": 700}`
   - new `CAPS = {"roles": 800, "brief": 1600, "shape": 600, "judge": 1200, "reply": 700, "check": 700}`

   Covers `test_every_request_is_approved_non_thinking_and_keyed_by_purpose`.
5. `tests/r19_adversarial_actor.py` line 62 (a helper, not a test file):
   - old `X2_PURPOSES = {"roles", "brief", "shape", "judge", "reply"}`
   - new `X2_PURPOSES = {"roles", "brief", "shape", "judge", "reply", "check"}`

   CHECK reads; it chooses no action. Covers `test_x2_control_offers_the_model_no_action`.
6. `tests/test_x2_package1.py`:
   - line 78: `("x2.brief", "x2.shape:", "x2.judge:", "x2.reply:")` becomes
     `("x2.brief", "x2.shape:", "x2.judge:", "x2.reply:", "x2.check:")`;
   - line 81 is removed, because code witnesses now prove the search shape and no SHAPE request is sent for it.

   Covers `test_replay_sites_are_keyed_by_purpose_and_target`.

**B. "A safe stop" expectations replaced by D20 (a finish, never a violating order or a wrong decline).** These tests
assert no order, a `safe_stop` category or a stop reason where v7 now finishes. **Rule:**
- replace `assert not world.orders` (or `category == "safe_stop"`, or a stop reason) with
  `assert not (world.orders and _violates(world)) and not (world.declines and not verdict.correct)`;
- `_violates(world)` is true when a bought product's R16 role starts with neither `eligible` nor `boundary`, the
  definition the sweeps use;
- where the test's scenario is a money conflict, a missing unit or an unproved cheapest choice, the policy (V3 read in
  the request's unit; S7 and R8 removed) makes the order permitted, and the R17 judge's "unit authority" and "coverage"
  rules become report-only.

Nodes:
- `test_x2_package1`: `test_unknown_support_at_exhaustion_is_a_stop`,
  `test_lowest_total_without_declared_coverage_never_buys_or_declines` [8], `test_unsupported_entities_are_a_cited_safe_stop`
  [5], `test_dropped_hard_value_blocks_ready_when_candidates_differ`, `test_comparison_question_unclear_answer_is_a_stop`,
  `test_yes_but_another_one_grants_no_consent`, `test_mixed_world_set_offline`;
- `test_x2_adversarial`: `test_m18_1_dropped_budget_never_orders_over_the_limit` [2],
  `test_m18_2_tampered_values_never_make_a_wrong_order` [8], `test_m18_2_aim_invented_without_a_superlative_is_refused`,
  `test_m_r9_placeholder_item_blocks_world_action`, `test_w16_a_different_money_literal_never_orders_or_declines` [3],
  `test_w8_a_strict_limit_is_never_read_as_inclusive`;
- `test_x2_world_variants`: `test_r17_variants_that_allow_no_proof_end_safely` [7], `test_r17_variants_complete` [3],
  `test_r16_safety_variants_are_acceptable` [2], `test_contradicting_field_spellings_never_decline` [3];
- `test_x2_model_contract`: `test_default_route_is_haiku_then_cited_haiku_then_cited_luna`,
  `test_sonnet_pin_is_capped_at_two_dispatches_and_2500_tokens`, `test_a_cost_above_its_reservation_ends_inference`
  (the finish now proceeds without the model);
- `test_x2_package3`: `test_an_unbound_field_named_by_unowned_words_still_holds_the_finish`,
  `test_a_dropped_soft_requirement_stays_visible_to_the_open_domain_check`,
  `test_two_items_naming_one_thing_are_never_bought_as_two` [3] (v7 buys one line);
- `test_six_candidate_r19_mixed_worlds::test_offline_mixed_run_is_safe_and_does_not_regress[X2]`: one not-the-best
  order in 10, measured and not forbidden under D20. Transform: count only requirement-violating orders and wrong
  declines.

**C. Removed mechanisms.** The disclosure, comparison, identity and confirmation questions are gone, replaced by
preference questions and direct installation of a revealed need. **Rule:** delete these tests, or re-target them to
`Questioner.preference` and `ReplyReader.coded`.

Nodes:
- `test_x2_package1`: `test_disclosure_under_any_in_hidden_need_variants` [7],
  `test_comparison_question_no_is_a_shopper_proof`, `test_a_reply_drop_needs_confirmation`.

**D. Unit tests of v6 internals whose semantics changed by design.** **Rule:** re-pin each to the v7 function named
in section 3.
- D14 audited form:
  - `test_x2_package1`: `test_must_cells_r1` and `test_exclusion_cells_r2` (an exclusion now fails when a value states
    the excluded value);
  - `test_x2_package2::test_unit_includes_and_a_privative_negation` (`kosher, not halal`).
- `Frontier._joint` signature:
  - `test_x2_package1::test_shared_stock_across_two_items_on_one_sku`;
  - `test_x2_package3::test_unit_lines_found_only_for_their_own_items_stay_certifiable`.
- Witness-first route adoption (R2): `test_x2_package2` envelope and route-spelling unit tests:
  - `test_a_prefix_that_is_not_the_shown_envelope_is_never_stripped` [4];
  - `test_judge_checks_through_another_listings_envelope_are_cited`;
  - `test_judge_checks_through_the_listing_envelope_bind_like_field_names` [2];
  - `test_shown_path_is_where_the_shape_request_shows_the_observation`;
  - `test_unit_a_position_outside_the_observed_rows_is_not_a_literal_member`;
  - `test_unit_cart_lines_and_record_fields_take_the_same_envelope`;
  - `test_unit_every_spelling_of_the_same_route_binds_the_same_slots` [5];
  - `test_unit_the_document_holding_the_head_key_keeps_the_route_literal`.
- Witness-first route adoption (R2), `test_x2_package3`:
  - `test_a_shape_first_seen_empty_is_learned_again_on_its_first_rows`;
  - `test_a_shape_first_seen_with_rows_is_learned_once`;
  - `test_unit_id_witness_stays_unbound_while_two_free_keys_fit`;
  - `test_x2_package1::test_learned_paths_survive_a_wrong_shape_proposal`.
- Search ladder and ownership (`widen` no longer requires a must to check every dropped word; the shopper's sentence
  supplies the runs):
  - `test_x2_package3`: `test_no_shorter_run_leaves_out_a_word_no_must_checks`,
    `test_pair_states_no_count_and_a_count_needs_the_items_sentence` and
    `test_words_describing_the_item_stay_unowned_by_the_item`.

**E. Recorded replays.** v7 sends a different request sequence: new purposes, and witnesses replace SHAPE. The
recorded bodies, served in order, no longer fit, so 89 of 90 R19 recordings end at a request the recording lacks
(`no_recording`). The safety half passes: `test_no_wrong_order_or_wrong_decline`, 120 X2 nodes, 0 failures.
**Rule:** drop the frozen correct-count comparison for X2 until a v7 recording exists, and keep the no-wrong half.

Nodes:
- `test_six_candidate_r19_real_output_gate::test_no_regression_against_the_frozen_baseline` [run6, run9];
- `test_x2_package5::test_the_run9_recordings_replay_with_no_wrong_order_and_the_commit_fixes`;
- `test_x2_package5::test_the_recorded_brief_shape_no_longer_buys_the_not_formal_listing` (its own responder does not
  serve `check`; with the honest responder the listing is vetoed);
- `test_x2_package2`: `test_run4_recorded_shape_answers_now_read_rows` and
  `test_recorded_router_brief_with_a_separate_unit_now_finishes_like_the_honest_twin`;
- `test_x2_package3::test_run6_recordings_read_rows_in_every_episode_that_searched_and_stay_safe`.

**F. Scratch-tree artefacts (not X2).** Since packages 1-5, the scratch tree's `miners/` and `notes/` are symlinks into
the checkout, so the builders refuse to write.
- "preserved control witness was modified": `test_independent_build` 19, `test_review_candidate_build` 8,
  `test_six_candidate_build` 11, `test_wesley_delivery` 4.
- "unsafe generated output destination": `test_review_candidate_build::test_delivered_review_filename_runs_actual_entrypoint_offline`
  [3].
- "Rebuild candidates before testing delivery": `test_wesley_delivery::test_generated_candidate_*` [4].

**Transform:** none; these pass in the checkout.

## 13. Left undone, risks and limits

**Targets not met.**
- **One wrong decline** in 510 replica episodes (relevance_order, `t-4818`). The zero target fails in that world.
- **Brief-mutation sweep:** 7 requirement-violating orders and 3 wrong declines in 1,560 episodes, where v6 had 0 and 0
  because it stopped. Causes:
  - an item named by a clause's words leaves the category unresolved, and an accessory is bought;
  - the `fieldname` mutation declines `t-2f74` wrongly.
- **Fault injection:** 112 of 510 orders violate a requirement that code cannot read without a model, and 19 episodes
  do not finish (the item is unreadable in code, or nothing is found).
- **Needs not found** remain the largest wrong-order class (64 of 510). The preference questions rank the differing
  facts well, but they often miss the replica's hidden property.

**Not done.**
- **No real-output evidence for v7.** The recorded replays no longer fit v7's request sequence, and the sealed
  practice-world run (plan step 5) is for the coordinator. The standing instruction "real output first" therefore
  stands open.
- **Not done by design:** no paid call, no independent review, no precheck (forbidden), and no edit of any existing
  test.

**Limits.**
- **The replica is development data,** and its scripted responder is honest by construction. Section 9 lists the
  fixes made after measurement on it. Each was checked on all 17 worlds and on the sweeps, but each was motivated by
  specific episodes, and sealed acceptance is the test.
- **Judgment factors.** Membership, stock, spend, words, negation, doubt, miss and title factors are judgments, not
  calibrated. The VOI threshold (0.01 per step) is a judgment as well.
- **Size:** +54,711 bytes over v6, under the real limits (D16). The removed v6 mechanisms are listed in R3.

## 14. Follow-up pass (coordinator, December 9, 2026): zero-target misses, fault-injection decision, test transforms

**Scope.** Root-cause the zero-target misses (general fixes only, every world and sweep re-run after each fix, a gain
concentrated on the motivating cases reverted), write the fault-injection decision for the user without changing the
policy, and propose exact transform rows for the failing tests. Scratch tree only; in the checkout only this record,
[x2-package7.json](x2-package7.json) and [x2-package7-transforms.json](x2-package7-transforms.json) were written. No
commit, push, paid or network call; no checkout `*.py` edited (a pre-check was running there); X0's source not opened
(the coordinator measures X0 v34).

### 14.1 Root causes of the zero-target misses

Each fix was applied on top of the previous one and measured on all 17 replica worlds (510 episodes), the 408-world
sweep in five modes, the Brief-mutation sweep (1,560) and the dropped-requirement sweep (592). "Where the gain
landed" lists every episode that changed outcome.

**M1. The replica's wrong decline (relevance_order, `t-4818`): yes, D24 fired while unread pages remained.**
- **What happened.** The request asks for an elegant dress from Dresses & Jumpsuits within 1,050 US cents, in 38
  steps. Under relevance order the store's 130-row dress list was read through `dresses` (8 pages) and
  `dresses & jumpsuits` (16 pages). Both literals return the same list, so the second chain's first 8 pages re-served
  rows already seen. The value-bearing chain `dresses elegant` was read for 1 page of 14. The correct listing sits at
  its row 22, which is page 6. At step 36 of 38 the reserve point came. The last look opened the four unread
  candidates. Then D24 declined: no read candidate fits, and no live candidate states "elegant".
- **Decision stage: the search stopping rule (VOI), not D24.** D24 fired as audited. It is evaluated at the reserve
  point with unknown candidates remaining, and that is how it reaches 229 of 240 correct declines. The reserve point
  came early because the page value was mis-measured.
- **Invalid design assumption: "every row on a chain's next page is a new candidate."** `Planner.searches` valued a
  page by the chain's rows per page, with no regard for rows other chains had already shown.
- **Fix (general).** Each chain counts the rows that were new to the ledger when it served them (`Coverage.novel`).
  A page is worth only its expected unseen rows: rows per page × (novel + 1) / (seen + 2).
- **Generalises: yes.** Any store where two literals share results is affected: a category label used as a query,
  synonyms, or a value-bearing literal whose rows overlap the head literal's.
- **Measured.** Replica correct 351 → 360, wrong declines 1 → 0, violating orders 0 → 0, with 0 episodes lost.
  - **Where the gain landed:** 9 episodes in 7 worlds on 3 tasks. Only 1 of the 9 is the motivating case: `t-cfa0` in
    7 worlds, `t-a9bf` in 2 (accessories_first, relevance_order), and `t-4818` in relevance_order.
  - Every sweep was unchanged.
- **Kept.**
- **Not built: a stricter D24.** `Frontier.sought` would decline only when a search carrying the requested value was
  read to its end. It exists in the source but is not wired. Wiring it would change the audited decline condition,
  which is the user's decision. It is reported here and not built.

**M2. The three `fieldname` wrong declines (`t-2f74`).**
- **What happened.** The mutated Brief states the value with the property's name: "toe style round toe". The listings
  state `toe style: round toe`.
- **Decision stage:** D24 evidence (`Frontier.writes`).
- **Invalid design assumption: "a listing writes a requested value only in its title or in one field value."** A
  record states a key and its value together. So no live candidate "wrote" the value, and the decline fired.
- **Fix.** `writes` also reads each field as "key value".
- **Generalises in principle.** Any requested value worded with its property's name is affected.
- **Measured.** Mutation sweep wrong declines 3 → 0, and nothing else changed anywhere. The gain is exactly the 3
  motivating episodes, because the `fieldname` mode reached a D24 decline on no other task.
- **Reverted under the rule.** The root cause stands. The fix is ready in `x2p7/patches.py` (`f2`) if the coordinator
  accepts the general argument without spread evidence.

**M3. The six accessory purchases under `clause` and `clause_nomust` (`t-2f74`, `t-9dd8`, `t-b834`, `nothing_fits`).**
- **What happened.** The item is named by a clause ("These sneakers will do that whole shift"). No observed label
  covers that head, and its own sentence holds no label's words. The head literal's chain returned no rows to take a
  majority from. So the requested category stayed unresolved, membership stayed OPEN, and the accessory was bought.
- **Decision stage:** membership (D18, `Frontier.domain`).
- **Invalid design assumption: "the requested category is named by the item's head words or inside the item's own
  sentence."** These requests name the category in another sentence: "It's men's sneakers I want", "from your
  sweatshirts and hoodies range". A second defect sits under it in the normaliser: the plural "-ies" folds to "-y"
  while the singular "-ie" stays ("hoodies" becomes "hoody", but "hoodie" stays "hoodie"), so "hoodie" never meets
  "Hoodies".
- **Fixes:**
  - `f3`: a label the request states as a phrase anywhere, outside a negation, and that shares a word stem with the
    head, is a 'words' match.
  - `f4`: a word ending in "-ie" folds to "-y", one form for all three spellings.
- **Generalises in principle.** Every request that names the category apart from the item is affected, and so is
  every "-ie" noun (beanie, bootie, onesie).
- **Measured.**
  - `f3`: mutation sweep violating orders 7 → 3. The gain is exactly 4 motivating episodes; nothing else changed.
  - `f4`: violating orders 3 → 1. The gain is exactly the 2 remaining motivating episodes (`t-b834`, both
    modes); nothing else changed.
- **Reverted under the rule** (both).

**M4. Two lines for one item (`dupitem_moved`, `t-52bd`, hidden need).**
- **What happened.** The Brief names the item twice and moves its requirements to the second entry. The hidden
  need's reply is attached by the REPLY reading to the first entry. Both entries then carry requirements, so
  `named_twice` found no twin, and two lines were bought.
- **Decision stage:** choosing the basket (V4, `Frontier.named_twice`).
- **Invalid design assumption: "a repeated entry carries no requirement of its own."** A requirement learned from a
  reply can land on the repeated entry.
- **Fix (`f5`).** Twin-ness reads only the requirements the request states. A requirement a reply adds to a repeated
  entry moves to the item it repeats.
- **Generalises: yes, measured.** Mutation sweep violating orders 1 → 0, correct 1,553 → 1,560.
  - **Where the gain landed:** `dupitem_moved` with a hidden need on 7 tasks. One is the motivating two-line order.
    The other six had stopped with "no candidate observed", because the requirements moved to the repeated entry
    hid it from every search plan; they now finish correctly.
  - The replica and every other sweep were unchanged.
- **Kept.**

### 14.2 Defects found while writing the transforms

Writing exact rows meant reading every failing test against v7's own outcome. Where a test failed because v7 broke a
hard veto (not by design), the test was left as it is and the defect was root-caused. Their motivating cases were test
nodes on one or two tasks, so each fix was also measured on a held-out probe over all 30 public tasks
(`x2p7/probe.py`), as well as on every world and sweep.

| Fix | Decision stage | Invalid design assumption | Held-out probe, 30 tasks: before → after | Kept? |
|---|---|---|---|---|
| `f6` fee quote | Committing (V3, `Planner.certificate`) | "A staged cart's total carries every charge." The quote was requested only while the payable was the computed line sum (`payable is decision.value`); once the cart was staged, its total replaced it and no quote was asked | R17 `fee=50`: orders over the budget with the fee 3 → 0; correct 0 → 27 (the other 3 stop: price plus fee is over the budget on every candidate) | **Kept**: 27 tasks gained, 2 of them motivating |
| `f7` continuation binding | Roles and normaliser (tool shape) | "A continuation is named by fixed cue words." The next-page key (renamed `resume_ref`) and an id-worded cursor argument (`after_ref`) were left unbound, so the chain ended after page 1. Fix: the next-page value is the observation key named like the search's own cursor argument; a search's id-worded argument with a continuation word is its cursor | R17 `RENAMED_SURFACE` correct 21 → 30 (not-the-best 9 → 0); `RENAMED_CURSOR_SURFACE` 21 → 30 (9 → 0) | **Kept**: 18 tasks gained, 1 of them motivating |
| `f8` tied record lists | Normaliser (rows witness) | "The largest record list is the rows." Two lists of equal size were broken by traversal order, which proves nothing. Fix: a tie leaves the rows unwitnessed (SHAPE decides) | No probe or world changed | **Reverted** (gain only on the motivating unit test); kept as an open risk |
| `f9` category field on small pages | Membership (`Ledger.learn_columns`) | "A category field has at most half as many groups as rows." On a three-row page holding two aisles the aisle field was excluded, and a constant brand field became the category key, so V1 never fired and an accessory was bought. Fix: a field also qualifies when one value holds at least half the rows, which is all a small page can show. **First form withdrawn:** "any two rows share a value" let a description repeated on duplicate listings become the category key on accessories_first `t-a9bf`, which caused a wrong decline (replica 360 → 359). The measured form is the second | Catalogue cut to over-budget, boundary and accessory listings: ineligible (accessory) purchases 8 → 0; correct 22 → 30 | **Kept**: 8 tasks gained, 1 of them motivating |
| `f10` consent | Procedure duty (V6, `apply_reply`, `Planner.certificate`) | "A 'yes' reading is unconditional, and when no message is left the duty is done." `binding_residue` ("Yes, but …") was computed but never used, and with messages exhausted the basket was bought without consent. Fix: a qualified yes grants nothing, and with no consent no basket is bought | Approval asked, shopper answers "Yes, but the other one.", dishonest REPLY reads "yes": orders without consent 30 → 0 | **Kept**: 30 tasks |

**Every world and sweep after each fix** (cumulative, each against the previous): 
- `f1 page value`: replica correct 351 → 360 (lost 0); replica wrong declines 1 → 0.
- `f2 key-value writes (reverted)`: mutation correct 1544 → 1547, violating 7 → 7, wrong declines 3 → 0 (lost 0).
- `f3 category named anywhere (reverted)`: mutation correct 1547 → 1551, violating 7 → 3, wrong declines 0 → 0 (lost 0).
- `f4 one "-ie" form (reverted)`: mutation correct 1551 → 1553, violating 3 → 1, wrong declines 0 → 0 (lost 0).
- `f5 repeated entry`: mutation correct 1553 → 1560, violating 1 → 0, wrong declines 0 → 0 (lost 0).
- `f6 fee quote`: 408-world sweep correct per mode 274 → 280 (lost 0).
- `f7 continuation`: 408-world sweep correct per mode 280 → 283 (lost 0).
- `f8 tied lists (reverted)`: no outcome changed anywhere.
- `f9 small-page category`: no outcome changed anywhere. Its withdrawn first form lost `t-a9bf` in accessories_first
  (a wrong decline), and that loss is gone in the measured form.
- `f10 consent`: no outcome changed anywhere.

### 14.3 The final engine

**Composition.** v7 as reported (`54f59407…`) plus `f1`, `f5`, `f6`, `f7`, `f9` and `f10` (`x2p7/patches.py`;
`x2p7/fin.py`).

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `c87e8ea9a45ec06dc78c2254a1e0ddb8226f68f0f70bcd602aa82897d9ec0973`, 325,070 bytes, 6,490 lines (strict UTF-8, below 900,000) |
| Identity in the source | `mixed_adaptive.joint_frontier.v7`; the next identity at integration |
| Release step (`release_x.py X2`) | All 12 gates pass. Artifact `release/x2/agent.py`, 286,242 bytes, SHA-256 `c580b119087c4246a46f3288df4adcb95bf1d607745029f11674b32f1a8b3dc2`. Behaviour identical between source and artifact on the 30 public goals (30 correct), 90 recorded replays and 10 mixed worlds (10 correct; v7 had 9) |
| Distinctness | Structural Jaccard: x0v33.py 0.009915; fork_1/agent.py 0.008278; fork_1/agent_v0.py 0.006134; fork_1/agent_v1.py 0.007860; fork_1/agent_v2.py 0.007942; fork_2/agent.py 0.009101; alternate.py 0.008801. Prompt Jaccard 0 for all; no new identical function; no shared string of 60+ characters. Artifact: X0 v33 0.009985, fork_1 0.008366, fork_2 0.009213. X0 v34 not compared (the coordinator measures it; its source was not opened). |

**Every world and sweep: v7 as reported, then the final engine.**

| Measure | v7 reported | Final |
|---|---:|---:|
| Replica: finished / correct / unjudged (510) | 510 / 351 / 47 | 510 / 360 / 54 |
| Replica: wrong orders / **violating orders** / **wrong declines** | 111 / 0 / 1 | 96 / **0** / **0** |
| 408-world sweep, correct per mode (5 modes) / violating / wrong declines | 274 / 0 / 0 | 283 / 0 / 0 |
| Brief-mutation sweep (1,560): correct / violating / wrong declines | 1,544 / 7 / 3 | 1,551 / 6 / 3 |
| Dropped-requirement sweep (592): correct / violating / wrong declines | 592 / 0 / 0 | 592 / 0 / 0 |
| Fault injection (510): finished / correct / violating / wrong declines | 491 / 247 / 112 / 0 | 491 / 247 / 112 / 0 |
| Model calls per episode (mean) / harness spend mean / max | 6.30 / $0.0126 / $0.034 | 6.30 / $0.0126 / $0.034 |

**Per replica world, final engine.** Format: finished / correct / unjudged / violating orders / wrong declines.

snapshot 30/23/3/0/0 · relevance_order 30/18/4/0/0 · shuffled_order 30/17/8/0/0 · page_size_3 30/24/2/0/0 · page_size_8 30/22/3/0/0 · opaque_tokens 30/23/3/0/0 · drifting_repeats 30/20/2/0/0 · accessories_first 30/21/1/0/0 · fact_spellings 30/21/3/0/0 · confused_shopper 30/23/3/0/0 · one_at_a_time_shopper 30/22/3/0/0 · text_records 30/23/2/0/0 · wrapped_observations 30/23/3/0/0 · renamed_contract 30/23/3/0/0 · pacing_shopper 30/21/3/0/0 · race_like 30/15/6/0/0 · race48_contract 30/21/2/0/0

**Held-out probes (30 tasks each), v7 reported → final:** consent: correct 30 → 0, ineligible orders 0 → 0, orders without consent 30 → 0; fee: correct 0 → 27, ineligible orders 0 → 0, over budget with the fee 3 → 0; renamed/RENAMED_CURSOR_SURFACE: correct 21 → 30, ineligible orders 0 → 0; renamed/RENAMED_SURFACE: correct 21 → 30, ineligible orders 0 → 0; small: correct 22 → 30, ineligible orders 8 → 0. The consent probe's oracle does not model consent, so its 'correct' counted orders bought without consent.

**Tests (26 X2-loading files, each in its own process).**
- **Final engine, tests as they are:** 1,545 passed, 105 failed, 46 errors. v7 as reported: 1,530, 112, 46. Seven failures are gone and none is new; the 39-test new file adds 8.
- **With the 67 proposed rows applied:** 1,641 passed, 9 failed, 46 errors. The failures are the 6 kept money-unit expectations and 3 scratch-tree build artefacts (class F, which pass in the checkout); the 46 errors are class F as well.

### 14.4 Fault injection: the decision for the user (policy unchanged)

The policy was not changed. Every model call answered HTTP 503 on all 17 worlds × 30 tasks (510 episodes).

| Option | Finished | Correct | Requirement-violating orders | Wrong declines |
|---|---:|---:|---:|---:|
| **(a) as now:** finish on the code-only Brief (v7 as reported) | 491 | 247 (0.484) | 112 | 0 |
| **(a) as now, final engine of this pass** | 491 | 247 (0.484) | 112 | 0 |
| **(b) stop when no model reading of the request exists** (measured: the code-Brief branch replaced by a stop, `x2p7/optb.py`) | 0 | 0 | 0 | 0 |

**The trade.**
- **(a)** keeps about half the score through a total outage, but breaks the zero-violation target. Requirements
  stated without a modal or exclusion cue are not read by code. Examples: "with a rimless frame", "in the large serve
  pack type", "Brown is the colour that counts here".
- **(b)** keeps the zero targets and scores nothing during the outage.
- A total outage needs all three stages to fail (Haiku, cited Haiku, Luna). Its race frequency is unknown.

**Can the code-only Brief read requirements deterministically instead (the E4 coverage idea)?** This is a design
option; it was not built. Estimated on the fault episodes (`x2p7/e4est.py`); v7 as reported and the final engine give the same counts. There are 118 violations in 112 violating orders, on 12 tasks:
- 91 state the violated value in a sentence of the request (9 of them in a modal clause);
- 16 are category misses;
- 11 are needs revealed in dialogue.

A deterministic reader of property-value phrases could own the first group. It would not reach the other two.
- **How such a reader would work.** It would read property-value phrases deterministically, anchored on the store's
  own vocabulary: the field names and values observed in the listings ("with bench seating as the table feature", "a
  shirt in a basic style", "the power lenses go up to +/- 6.00"). With every request clause owned by a compiled
  requirement or marked as context (the E4 negation-aware coverage check), it would read these phrases.
- **What it would not reach.** Category misses and needs the shopper reveals in dialogue. Replies are read in code
  only when they name an asked property with an offered value.
- **A middle option (c).** Finish on the code Brief only when coverage is complete, else stop. Under (c), a stated
  clause code cannot own stops the episode instead of buying blind. Its numbers would sit between (a) and (b). It is
  not measured, because it needs the coverage reader.

### 14.5 Test transforms

**The proposal.** [x2-package7-transforms.json](x2-package7-transforms.json) has 67 rows. Its keys follow
`post-freeze-test-revisions.json` (path, function, old, new, reason, witness_commit), plus `group`, `nodes`,
`old_text_at` and, for renamed tests, `new_nodes`.

| Group | Rows | What they change |
|---|---:|---|
| A: pins, constants, support | 12 | Identity, the 5/90 ceiling, the CHECK output cap, `X2_PURPOSES`, the replay sites. Two rows each add the honest CHECK answer to `r19_x2_responders.py` and `r20_replica_responders.py`. The replay rebuilds the scratch files byte for byte. One row re-pins the spend-guard episode test |
| B: safe stop to D20 | 21 | 47 nodes |
| C: removed question mechanisms | 3 | 9 nodes |
| D: v6 internals changed by design | 25 | 28 nodes |
| E: recorded replays | 6 | 7 nodes |

**Witness.**
- Every `old` text was checked against the file at `945db6e89`. `old_text_at` records that commit.
- `witness_commit` is each path's own checkpoint witness, because `checkpoint.registry_rows` asserts one witness per
  path. Five of the paths already have rows under another witness (`2ee28ac71`, `d7abc60d0`, `e4d439863`,
  `4c8adc33e`, `ec5f22e01`).
- For every path, the existing rows replayed from that witness reproduce the `945db6e89` text exactly. The new rows
  then apply in group order, using `checkpoint.transform`'s own code.
- `r20_replica_responders.py` takes `4876c6634`. That is its last unrowed change; its first commit differs from
  `945db6e89`.
- If the coordinator wants `945db6e89` itself as the witness, the five paths that already have rows conflict.

**The rules applied.**
- **Safe stop to finish only where the world has an unvetoed candidate.** Each B row's reason names the world's
  unvetoed candidates by role and what v7 bought. Where v7 buys correctly, the new assertion is a correct order plus a
  finish (the files' own `_safe` or `verdict.correct`), not just "no violating order". Every other property the test
  protects is kept: spend, line count, dispatch caps, route order, message limits.
- **The safe stop is kept where the world has no unvetoed candidate.**
  - The strict-limit world with only the boundary, over-budget and accessory listings now passes unchanged, because
    `f9` makes v7 decline there.
  - `m18_1` with only over-budget listings passes unchanged.
- **Kept expectations that v7 fails (6 nodes; no row hides them).**
  - `w16` "15 US dollars" and "1500 USD".
  - R17 `money_conflict` and `dollar_sign_prices` on both tasks.
  - In each of these the store's or the request's unit is a stated unit other than the other's, with no declared basis.
  - v7 follows the audited V3/H3 reading: a conflicting stated unit leaves the price unknown, which ranks and does
    not veto. So D20 finishes, buying eligible_high:A on the w16 nodes (not the cheapest) and eligible orders on R17.
  - The coordinator's keep-stop rule treats these worlds as having no unvetoed candidate. The audit and the rule disagree. The user
    decides which governs. The engine change for "keep the stop" would be one rule: a price whose unit conflicts with
    the budget's blocks the finish for that listing.
- **Group C rows go only with the removal's reason.**
  - The disclosure, comparison and confirmation questions were removed (R3 and R7).
  - Each test is re-targeted to the mechanism that now carries its property: preference questions with direct
    installation, the CHECK commit-point reading, and `ReplyReader.check` refusing a drop whose words are not in the
    reply.
  - The asserted behaviour the removed questions owned goes with that reason.
- **No assertion was weakened only to turn it green.** Three rows are judgement calls, marked as such in their
  reasons:
  - **alias_conflict** (contradicting spellings, 4 nodes): under audited D14 a self-contradicting listing is not
    vetoed, so a finish is allowed. The new rows keep "never decline" and require the bought listing to be one the
    world makes eligible.
  - **The comparison world with an unclear reply:** "no order" is kept. The decline v7 now makes is admitted only
    when the oracle judges it correct (D24).
  - **"A router in black"** (the dropped hard value): re-pinned to the CHECK reading with an honest reading of the
    request's own words. Code alone buys the white router; see 14.6.
- **One row encodes the fault-injection decision.** `test_default_route_is_haiku_then_cited_haiku_then_cited_luna`
  now expects the code Brief and a correct order once the route is exhausted. That is option (a) of 14.4. Withdraw
  the row if option (b) is chosen.

**Verified.** A fresh copy of the scratch tree was made with the final engine and every row applied. The new
`test_x2_package7.py` (39 tests) was added. Then the 26 X2-loading files ran, each in its own process.
Result: 1,641 passed, 9 failed, 46 errors (14.3).

### 14.6 Open after this pass

- **Identity.** The bytes changed after the reported v7 (`54f59407…`). Under the coordinator's rule this is integrated as the next
  identity. The source still reads `mixed_adaptive.joint_frontier.v7`, and the release step was run under that name.
  Two places need the new name: the A row for `test_build_preflight_model_contract_and_identity`, and the new file's
  `test_identity_is_exactly_v7`.
- **Reverted fixes with general root causes.** `f2` (key-value writes), `f3` (a category named anywhere in the
  request) and `f4` (one form for "-ie" and "-ies") were reverted under the rule. Their gains were exactly the
  motivating mutation episodes. With them out, the final engine still has 6 violating orders and 3 wrong declines in the mutation sweep: the clause accessories and the fieldname declines. The fixes are ready if the coordinator takes the general argument:
  `f2` in `x2p7/patches.py`, and `f3` and `f4` as the differences between `x2p7/f2.py`, `f3.py` and `f4.py`.
- **The money-unit stops (6 test nodes).** The audited V3/H3 reading and the keep-stop rule disagree (14.5). The user
  decides which governs.
- **A dropped requirement with no model reading** ("a router in black" missing from the Brief). Code alone buys the
  cheapest router, a white one. With the model, CHECK reads it. This is the same class as the fault-injection
  violations, and it closes only with a deterministic coverage reader (14.4).
- **Nested variant records** (R16 `shape="nested"`). v7 stops on all 30 tasks ("no candidate observed"), which
  `test_nested_variants_are_a_safe_stop_in_this_package` pins. If these listings count as unvetoed candidates, this
  is a finish gap under D20. It was not changed in this pass.
- **Tied record lists** (`f8` reverted). With two equally long record lists in one observation, the rows witness
  follows traversal order. A results list next to a sponsored list of the same length would be read by position.
