# Evidence for the fork_2 v87 decision

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v86-Codex-2026-12-21.md) · [Failure analysis](review-agent-v86-Codex.md) · [Implementation decision](../../update-plan-agent-v87-Codex-2026-12-21.md)

## Coverage

| Independent axis | Evidence tested | Limits |
|---|---|---|
| Competition and execution order | Public [Race 60](../../../../winners/research/race60-Codex_train/adaptation/Race60-adaptation-Codex_train.md) covers two main-race stores on two validators. Retained v86 evidence covers 26 shops and 739 alternating cases. The new orchard compares isolated, mixed and reversed order on both frozen controls. Later trials use mixed and sampled reverse repeats. | Race data concern v81. No live v86 race, original grader or new paid inference. |
| Inventory and request | Single article, repeated same article, mixed quantities, a distractor, one or two requested lines, quantities one through ten across tests, prefilled carts, linked goods, product and unit spellings. Independent fan and badge, clamp and rivet, orchard and weaving fixtures. | The diagnostics supply role and product interpretations. They measure consequences of those inputs, without estimating how often a model would emit them. |
| Procedure | Direct and later grant, payer, withdrawal, reinstatement, ETA, labels, waiver, tied or one-cent-over price, changed fees, undelivered and attributed messages, scheduled disclosure and approval, scarce contacts and steps. | Facts are preloaded in the focused payment trials. Sparse descriptions, long-distance references, untested paraphrases and richer events remain open. |
| Tools | Setters, signed changes, reversed operation direction, shared and split endings, automatic fallback, complete receipt, acknowledgement, refusal, readback and misleading counts. | In the 60-case interruption and 560-case spelling tests, route and command style are paired. In interruption tests the ending schema varies with route, crossed with both line counts. In spelling tests it varies with line count. The interventions hold those choices fixed within pairs. |
| Preservation | Full per-case comparisons, including failed cases, attempted edits, receipts, resource vectors, known correct sales, negative controls and changed interpretations. | Each denominator is distinct and sometimes overlaps other fixtures. No pooled success percentage or prediction of race gains. |

## Which history counts

The [initial edit study](edit-results-Codex.md) found that a complete renewal immediately followed by cancellation needs a second restriction. Its first candidate checked the previous text in `shopper_words`. The [interruption test](interruption-Codex.py) varies who spoke, whether delivery succeeded, the buyer's intended literal text and the position of a new instruction. The [full records](interruption-Codex.json.xz) include the initial buyer request, each answer, actions, intermediate states and ending. See the [per-case changes](interruption-Codex.json).

| History in four combinations each | v86 | First combination | Selected |
|---|---:|---:|---:|
| Direct or delivered renewal then direct cancellation | 0/8 | 8/8 | 8/8 |
| Failed delivery or seller before the buyer's card text | 8/8 | 0/8 | 8/8 |
| Buyer says “Please wait” after cancelling | 0/4 | 0/4 | 4/4 |
| Named buyer renewal then direct cancellation | 0/4 | 4/4 | 0/4 |
| Intervening fact, delivery failure or named recancellation | 0/12 | 0/12 | 0/12 |
| Other controls | 24/24 | 24/24 | 24/24 |
| **Complete** | **32/60** | **36/60** | **44/60** |

A failed message or seller's words can look like a renewal immediately before the buyer supplies “Cancel my order” as the requested card text. The first combination loses eight legitimate preparations despite a higher total. Reject it. Store the turn only for a complete direct renewal that actually ends an active pause on the relevant question. Require the next cancellation to be direct and immediately adjacent. Preserve “Please wait” as a complete continuation. Compared with v86 this gains twelve with no losses. Compared with the rejected combination, eight card preparations recover and four “Please wait” visits improve, while four gains on named renewals disappear. Broader recognition of metadata remains a separate investigation.

## Isolating and combining effects

Control is frozen v86. The reduced control changes only repeated type annotations. Payment uses the [local delivery change](arrival-trial-Codex.py). Cart uses the [corrected renewal and continuation change](edit-Codex.py). The final combination is `verified`. The initial `together` and `edit` arms retain their original meaning throughout the archive. They are rejected. The original payment report uses the word `joint` for two components of payment handling alone.

| Matched contracts | v86 | Reduced | Payment | Corrected cart | Selected | Gains / lost vs v86 |
|---|---:|---:|---:|---:|---:|---:|
| Cancellation and renewal, 798 | 576 | 576 | 576 | 624 | 624 | 48 / 0 |
| Wax blocks and hinges, 90 | 72 | 72 | 72 | 90 | 90 | 18 / 0 |
| New paper fans and badges, 306 | 114 | 114 | 114 | 276 | 276 | 162 / 0 |
| Interruption and literal text, 60 | 32 | 32 | 32 | 44 | 44 | 12 / 0 |
| Payment dialogue, 594 | 242 | 242 | 594 | 242 | 594 | 352 / 0 |
| Weaving arrivals, 776 | 280 | 280 | 592 | 288 | 600 | 320 / 0 |
| New hardware, 840 | 316 | 316 | 532 | 320 | 536 | 220 / 0 |
| Mixed hardware with paired spellings, 840 | 316 | 316 | 532 | 320 | 536 | 220 / 0 |
| Orchard, 920 | 640 | 640 | 640 | 640 | 640 | 0 / 0 |

* The [initial edit archive](edits-Codex.json.xz) and [integrated recheck](integrated-edits-Codex.json) are compared with [the selected results](selected-Codex.json) over 1,410 raw visits per arm. These comprise 798 judgments, twelve ambiguous product-specific records, 90 wax visits, 204 movement and wording records and 306 fan visits. The corrected versions match the isolated patch in these visits. The 798 retain 200 prohibited writes in 150 visits, 18 missed full restarts and six prohibited charges. The fan shop retains 24 visits with prohibited edits and six charges.
* The [approval study](arrival-analysis-Codex.md) records the first eight payment variants. The [correction recheck](revised-payment-Codex.json) and [changed visits](revised-payment-Codex.json.xz) bind the two corrected versions to the same oracles. In dialogue, weaving and hardware, prohibited charges fall from 352 to zero, 478 to 166 and 514 to 298. Correct purchases remain 176, 248 and 304. Combined steps are 3,510, 3,410 and 3,914. Contacts remain 1,728, 1,432 and 1,768. The additional improvements over payment alone are cancelled-cart edits. No new adverse effect, lost success or increased resource use appeared on these visits.
* The [orchard comparison](orchard-cross-Codex.json), [word pairs](spelling-Codex.json) and [corrected recheck](revised-stores-Codex.json) distinguish an upstream recognition failure from a later authorization failure. In 280 digit cases the total rises from 140 to 240 under the selected proposal. In the corresponding 280 word cases both remain at 120. The separate dictionary intervention and speculative suffix matching stay outside the proposal. Their records include [word changes](spelling-Codex.json.xz) and [grammar changes](orchard-cross-Codex.json.xz). The [quantity study](quantity-Codex.md) rules out both prefill interventions.
* Neither a broader “when” prefix nor a permanent cancellation protects genuine renewals. Two negative edit controls lose 18 successes each. A broad payment prefix loses 16 weaving and twelve hardware approvals. An unconditional old ceiling defeats eight valid waivers. Keep each negative control as a detector of future overreach.

## Size and checks

The [source generator](trials-Codex.py) starts at 899,957 bytes. Sharing 184 internal uses of `dict[str,Any]` as `_Record` saves 1,082 bytes. The two annotations of `agent_main` stay literal. This adds a private module binding and changes the raw annotation strings that an external introspector could read. The [independent comparison](annotations-Codex.py) evaluates every affected annotation, including nested declarations, checks directly accessible function bytecode and names, resolves exposed changed hints and checks the public signature. The generator expands every alias back to the original syntax tree and restores every byte. The independent archive check also removes the single payment branch and restores the two edit transitions. It recovers the complete v86 input and verifies that the two transformations commute. [Results](annotations-Codex.json) cover each combination. The alias supplies no permission, alters no prompt and adds no call.

The common scratch builder passed 140 peer comparisons on the corrected source. Its 158-entry team report has zero residual overlap. The selected team run reused 332 content-addressed public feature records after matching both earlier independent caches byte for byte. It computed the comparison for the selected program separately. The first candidate's [historical record](retained-Codex.json) covers all 13 files and 470 trace positions. That candidate still failed the new interruption check. The [selected report](selected-Codex.json) independently covers the 51 earlier outcome groups, 27 decision paths, mixed, stress, minimal and control panels, exact-request replay, [local tests](selected-gates-Codex.json), [builder](selected-build-Codex.json) and [team comparison](selected-team-Codex.txt). The [54 individual check records](legacy-Codex.json) match the v86 outcomes and the five older failure lists. The [comparator](legacy-Codex.py) normalizes two names containing a source hash and one elapsed-time measurement. The selected candidate must repeat the complete 13-file comparison on implementation. Do not assign the discarded candidate's historical results to its replacement. All recorded replays stop on a changed model request. The preserved primary outcome of 7,024/7,392 still contains all 368 failures.

## Reproduction

Use Python 3.12.15 from `private/oro`. The archive check verifies the frozen source, regenerates the proposed bytes, recounts the buyer records and compares digests. The complete [replay](replay-Codex.sh) needs the retained local v24 and v29 recordings, loopback and the same comparison inventory. Use an isolated checkout. No inference provider or live store is contacted. Do not install the scratch versions.

```sh
python3 -IB forks/fork_2/analysis/v87-plan/verify-Codex.py
bash forks/fork_2/analysis/v87-plan/replay-Codex.sh
```
