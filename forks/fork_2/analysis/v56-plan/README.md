# fork_2 v56 decision evidence

December 19, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Frozen source](../../agent_v55.py) · [Root causes](review-agent-v55-Codex.md) · [Model and code decisions](model-or-code-Codex.md) · [Development decision](../../update-plan-agent-v56-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Coverage and limits

The unit of comparison is the same shopper, inventory, proposed evidence and order state on both sources. Different studies reuse controls. Their denominators cannot be added into one performance score. A correct transaction can be a justified abstention. A prohibited purchase in the product tests means that a required condition failed or lacked the proof required by the fixture. The explicit payment and edit columns in the earlier authority tests have a narrower meaning.

| Evidence and variations | Frozen v55 | Selected C | Gains / lost successes |
|---|---:|---:|---:|
| [Office](stores-Codex.json), five inventories, ten instructions, initial state and alternate tools | 170/200 | 170/200 | 0 / 0 |
| Garden, single items through eight units, opaque names, two fee levels | 230/240 | 230/240 | 0 / 0 |
| Travel, altered goods and interfaces, labels, restarts and conditional clauses | 175/200 | 175/200 | 0 / 0 |
| Existing basket, blind, repeated and partial reads | 42/60 | 42/60 | 0 / 0 |
| [Workshop](../v55-build/independent-Codex.json), single, mixed, repeated and compound items with empty, full and partial views | 226/300 | 226/300 | 0 / 0 |
| [Product review](decisions-Codex.json), 14 fact patterns × 4 order shapes × 2 record shapes × 5 review responses | 352/560 | 368/560 | 16 / 0 |
| [Additional properties](transfer-Codex.json), 4 goods × 9 observations × 2 order shapes × 3 votes | 120/216 | 152/216 | 32 / 0 |
| [Combined obligations](mixed-Codex.json), 8 product conditions × 3 order shapes × 6 customer and price states × 3 reviews | 375/432 | 381/432 | 6 / 0 |
| Five matched correction and visibility cases | 3/5 | 4/5 | 1 / 0 |
| [Reading errors](brief-Codex.json), five workshop worlds and deliberately altered or unchanged model interpretations | 115/216 | 115/216 | 0 / 0 |

The first five panels preserved the complete call histories and all 90, 90, 85, 12 and 106 valid purchases respectively. [The store runner](stores-Codex.py) also checks 80 actions, 72 ending arguments, 40 stopping decisions and 80 repeated-identifier histories in isolated, grouped and reversed interleaved sequences. Single-world runs and the mixed sequence share executable oracles. These checks cover sequential reuse. Concurrent clients, unknown language, unseen unit systems, unavailable role descriptions and the distribution of future races remain uncertain.

## What changed by format

* In each of the single tray, three trays, one tray on a mixed shelf and tray plus two hooks groups, C prevented four wrong purchases. The item, recorded attribute and proposed decision were fixed. A named objection already prevented the fifth. In those four histories only the internal evidence label changed. The actual calls stayed identical.
* The transfer panel uses gloves, handles, mats and sensors. It tests material, color, pattern and power, independently and with a second line. Sixteen repairs use the initial explicit contradiction and sixteen use a later contrary observation. Uppercase “Not” and an unrelated field still account for sixteen prohibited purchases each. Thirty-two valid orders are still missed.
* The combined panel improved from 125 to 127 out of 144 in each of the single, repeated and two-line orders. Six previously forbidden purchases disappeared. Twelve other declines reached the item conflict earlier with the same store calls. The stored internal reason changed. There were no extra calls on the corrected paths.
* A previous trial of 378 combined histories excluded the omitted-requirement condition. It found twelve new prohibited purchases under CP. Including the omitted reading adds nine, giving 21 in the 432-history panel. Filter `/omitted/` from the saved keys to recover the earlier comparison. The rejected pilot's shell wrapper ended with an error after its reports were produced during a script revision. The final regression runner completed successfully on a fresh directory. Only the complete final comparisons support this decision.

## Why totals can be misleading

| Alternative | Controlled benefit | Counterexample and decision |
|---|---|---|
| B, veto all unresolved missing proof | 133 gains in 560 | 95 prior successes lost. A sparse record can describe a suitable product. Reject. |
| F, accept a single field as a full product | 92 gains | 36 prior successes lost, including four newly prohibited purchases. It also trusts evidence from an old variant. Reject. |
| N, veto an exact negative in the merged record | 16 product repairs and two revision repairs | The old negative survives a valid variant change and loses one purchase. Reject. |
| C, veto the same negative only in the most recent matching observation | 16 product repairs and one revision repair | The partial update still leaves a wrong purchase. Keep the narrower change for development. |
| L, skip the generic refusal whenever “if” appears | Twelve recoveries in 80 conditional paths | Eleven new prohibited payments. Reject. |
| P, handle an exact numeric prohibition first and retain its ceiling | Six recoveries without a loss in 80 | 27 newly prohibited orders in the combined panel. CP still introduces 21. Reject both. |
| Q, narrow P to a single unconstrained line | Six recoveries in the price-only panel | The new branch also bypasses the existing inclusive veto outside its scope. It introduces 45 unsafe orders in the combined test, 39 with C. Reject. |
| [Restored fallback](fallback-Codex.json), retain all prior logic outside the exception | Six legitimate orders recovered | Six new violations when a real shopper requirement was missing from the model's list. Reject. |

[Per-task records](decisions-Codex.json) store complete frozen rows under `u55` and only differing rows in each alternative. For the product and price studies overlay `changes` by task key. For transfer and combined histories overlay `rows`. An internal change with the same correct action does not earn credit. [The review](model-or-code-Codex.md) separates historical outputs, injected votes, code-only controls and the provisional reading repair.

## Regression and reproduction

[The 4,156-case matrix](matrix-Codex.json) gives the same 3,531 passes for v55, C, P, CP, Q and CQ. The adverse interactions above would have escaped this test alone. [Preservation](preserve-Codex.json) matches all 1,318 cases. All twelve [authority studies](controls-Codex.json) retain the previous outcomes. In 96 debug traces the two inserted lines shifted source locations. After applying that offset the state and public histories agree. [Recorded replay](replay-Codex.json) preserves 252 wins in 362 complete histories out of 370. The eight pre-existing divergences stay separate. [Continuity](continuity-Codex.json) also retains 260 product, 95 measurement, 1,280 question, 320 independent reply, 270 term and 160 operation histories.

[The builder comparison](build-Codex.json) passed against 84 artifacts. Maximum unpublished similarities were 0.316336 for structure and 0.753016 for prompts. The [team report](team-Codex.txt) covers 354 public sources with zero uncovered matches. [Current checks](gates-Codex.json) passed 49 of 49 and the older failures remain visible. These figures do not predict live qualification, main-stage scores, latency or spend.

From `private/oro` at the decision checkout, the first two commands audit the committed evidence. The final command regenerates the comparisons using existing local histories under `../../local-runs` or `ARCHIVES`. It writes temporary trial sources and uses a temporary in-repository builder destination. Use the same peer set for a byte-comparable run. Omit `--working` for a later checkout with another version installed.

```sh
P=forks/fork_2/analysis/v56-plan
python3 -IB "$P/audit-Codex.py" --working
bash "$P/reproduce-Codex.sh"
```

[The runner](reproduce-Codex.sh) invokes [trial generation](trials-Codex.py), [peer checks](peer-Codex.py), [regression](regression-Codex.sh), [authority controls](controls-Codex.py), [controlled decisions](decisions-Codex.py), [mixed histories](mixed-Codex.py), [transfer](transfer-Codex.py) and [continuity](continuity-Codex.py). [The audit](audit-Codex.py) verifies the source identities and individual gains and losses. Its `--release` mode must exit unsuccessfully. No paid inference or external transaction is needed.
