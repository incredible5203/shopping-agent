# Reassessing the v85 plan against changing stores

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v85-Codex-2026-12-21.md) · [Test rules](protocol-Codex.md) · [Counts and trial identities](audit-Codex.json) · [Shop records](shop-Codex.json.xz)

**The strongest isolated cart result failed when combined with cancellation.** Retain the previous payment selection and the narrow withdrawal repair in `pricedrop`. Withhold the command-order change. A model can propose a correct product and the software can construct a valid command while the customer has already withdrawn permission to send it. The tests below separate those decisions.

## Coverage and limits

| Question | Controlled comparison | What it establishes |
|---|---|---|
| Why change the priorities? | [Race 60 synthesis](../../../../winners/research/race60-Codex_train/adaptation/Race60-adaptation-Codex_train.md), [kite](../../../../winners/research/race60-elimination-and-adaptation-2026-12-21_kite.md), [jasmine](../../../../winners/research/race60-Codex_jasmine/race60_jasmine.md) and a [new cross-tabulation](priority-Codex.py) | Public events for v81. The qualifying result and the two-validator main race are separate. No original query, model reasoning, exact schema, remaining time or alternative score is available. |
| Can a changed condition remove another one? | [232 sequences](withdrawals-Codex.py) on a planter or cable, either alone or after two vases. Swap lower and upper order, change notice wrappers, repeat, replace, re-add or change another property or line. | Actual requirement and payment state after each observation. The reader output is supplied. This cannot measure a model's ability to recognize paraphrases. |
| Do different operations mean the same thing throughout the agent? | [144 schema cases and 14 controls](directions-Codex.py), [60 simulated transitions](transitions-Codex.py), [explicit contrary descriptions](cross-Codex.py). | Five consumers, real edit dispatch into a local quantity simulator, failed first or second calls, pending and refused effects, quote invalidation, stop and insufficient steps. No buyer conversation in the transition panel. |
| Can the three changes coexist? | [144 combinations](cross-Codex.py) of two clamps with or without a hinge, limit of 870 cents, recipient present or absent, one or repeated withdrawal, three verb pairs, two enum orders and three acknowledgements. Repeat controls and the selected program in reverse. | The first interpretation, live requirements and cart accounting must all agree. Acknowledgements are supplied. Payment authority is inspected before checkout. |
| What if the customer cancels? | [144 separate store visits](shop-Codex.py) with one gusset, three gussets or two gussets and three pins, an unrelated listing, 17-cent fee, three verb pairs, two orders, two endings and four buyer decisions. Repeat a reversed sample every thirteenth case. [Five cancellation wordings](cancellation-Codex.py) add 60 probes per program. | Scripted questions and proposed basket followed by real local dispatch, acknowledgement, receipt and ending. The store applies deltas by verb, with removal from an empty line clamped to zero. A contact, attempt or mutation is visible even on an already failing case. |
| What else could be weakened? | [Earlier scope and holdings](../v85-plan/README.md), 51 groups, 27 decision traces, 14 minimal requests, mixed and stress cases, dialogue histories, isolated and alternating visits. | Retains the earlier mix of homogeneous and mixed inventory, packs, variants, fees, contacts, product dependencies, approval and process rules. Unknown catalogs, language, real timing and previously unseen mixed protocols still need independent testing. |

All programs derive from the team's frozen [v84](../../agent_v84.py). No competitor code runs. The counts in the tables overlap and use different judgments. Never pool them into a race percentage.

## Where the competitive deficit occurs

The [90-task ledger](../../../../winners/research/race60-Codex_train/adaptation/boundary-Codex_train.csv) defines a frequent success as at least 121 passes in 242 attempts, including the compared entrants. We joined the two train runs per task to [jasmine's episode inventory](../../../../winners/research/race60-Codex_jasmine/episodes_jasmine.csv) and the [observed cart matches](../../../../winners/research/race60-Codex_train/adaptation/results-Codex_train.json). The priority table counts both attempts on each task. Each row partitions the attempts.

| Store and field result | Attempts | Success | Failed decline without question or add | Failed decline after matching cart | Other failed declines | Other failures |
|---|---:|---:|---:|---:|---:|---:|
| A, at least half | 44 | 17 | 7 | 13 | 3 | 4 |
| B, at least half | 12 | 7 | 2 | 1 | 0 | 2 |
| A, below half | 46 | 3 | 1 | 0 | 24 | 18 |
| B, below half | 78 | 2 | 0 | 2 | 53 | 21 |

A supports comparison and a separate cart read. B offers individual pages and echoes the cart in edits. Switching store mix is insufficient because 107 versions outscored train separately in both shops. The 59-pass boundary applied to ordinary entrants in this field. Do not hard-code it. The qualifying result was 93.34%, while the main race yielded 29/180 and an official raw score of 16.12% after run-level rounding.

Of the 23 frequent-task failures in the two priority columns, **20 occurred in A**. Eight matched declines and four declines without a question had no observed notice. Only one of the 23 had a successful parallel train run on the other validator. The same product IDs and counts as a successful peer identify a useful point to inspect. Price, timing, procedure, ranking and hidden intent may still differ. The seven stricter same-validator matches to kite include equal totals. Six fall in the frequent group. The seventh belongs to B's harder group.

The [method comparison](../../../../winners/research/race60-Codex_train/adaptation/Race60-adaptation-Codex_train.md) found changes in only two of 1,099 top-level class methods between the submitted v81 and the local v84, `Interview.note_reply` and `Ending.whole_cart`. Shared methods make a local reproduction relevant. Changes in those two methods can still alter which branch is reached. The public records cannot attribute a particular race loss to a simulated branch.

A buyer can state a relevant detail without granting permission. A neutral answer can also be enough for a valid order. In the [jasmine comparison](../../../../winners/research/race60-Codex_jasmine/replies_jasmine.json), seven of nine visible multi-line train orders with a specific disclosure passed, while 12 neutral-only and 11 clarification-only orders missed a procedure. Eight single-line neutral-only orders passed. Preserve the linked hard-drive exclusion in `t-e5bfe04114`. A universal requirement to elicit a particular reply would lose successes. Jasmine's 180 empty race traces illustrate a separate startup risk. Train acted in every attempt and reached the first move in all ten supplied correct-role startup controls.

## Isolating the changes

The two controls differ in what they test. The payment reader must retain the approved scope and ceiling even if the request mentions a recipient. The withdrawal reader must preserve the correct live requirements even when that scope is already correct. Each operation order tests the same intended edit.

The [generator](trials-Codex.py) reuses the [payment trial](../v85-plan/trials-Codex.py). The `plain` program shares seven literals, the equivalent line selectors and two repeated expressions. The selected `pricedrop` applies the payment and withdrawal changes. The rejected `joint` also changes the interpretation of cart commands. Each column has its own denominator.

| Trial | Bytes | Correct requirement sequences /232 | Correct reverse schemas /72 | Correct reverse transitions /18 | All three state checks /144 |
|---|---:|---:|---:|---:|---:|
| Frozen v84 | 899,893 | 72 | 0 | 2 | 18 |
| Earlier payment trial, priced | 899,992 | 72 | 0 | 2 | 36 |
| Structural sharing, plain | 898,673 | 72 | 0 | 2 | 18 |
| Withdrawal only, drop | 898,677 | 200 | 0 | 2 | 36 |
| Direction only, verbs | 899,418 | 72 | 72 | 18 | 36 |
| Withdrawal and direction, both | 899,422 | 200 | 72 | 18 | 72 |
| Payment on shared source, price | 899,226 | 72 | 0 | 2 | 36 |
| **Payment and withdrawal, pricedrop** | **899,230** | **200** | **0** | **2** | **72** |
| Payment and direction, priceverbs | 899,971 | 72 | 72 | 18 | 72 |
| All three, joint | 899,975 | 200 | 72 | 18 | 144 |

### Why a second withdrawal can remove the minimum

For a planter bounded between 5 and 12 cm, a first request to remove the maximum succeeds. A differently worded notice can carry the very same structured requirement. [loose_lines](../../agent_v84.py#L3659) accepts the new surface text. [change_needs](../../agent_v84.py#L4097) fails to find the already withdrawn maximum among live conditions and matches the first remaining height requirement. The minimum disappears before eligibility or checkout is reconsidered. The model was held correct in this comparison.

The [narrow repair](withdrawals-trial-Codex.py) checks the selected item's recorded drops first. An explicit structured add in the store notice path clears every matching copy, including duplication in the original and later facts. The 128 recovered sequences span eight families of 16. No earlier success was lost and the number of note interpretations stayed unchanged. Budget and mandate are checked after every observation. A duplicate can still reach `take_note`, affect search invalidation or advance a version. This is a guarantee about the item requirement ledger only.

A separate [cross-channel test](redelivery-Codex.py) pinpoints a limitation not included in the 232. If a buyer reinstates the upper bound through [take_heard](../../agent_v84.py#L8219), it appears in `told` but remains in `dropped`. The active set still contains only the minimum on both v84 and the selected program. A new structured add through `change_needs` restores both. A property-only drop via `take_changes` can also remove both bounds. Test the provenance and scope of each channel before merging these readers.

Two groups of 16 remain in the main withdrawal test. A reader changing “at most” to “no more than” still changes the structured identity. A truly new withdrawal with the original bytes after a re-add is indistinguishable from redelivery without provenance. [Clearing the raw cache](redelivery-Codex.py) accepts the new request but also replays the obsolete one. Preserve the cache. Use event provenance and unit-aware identity in a separate experiment.

### Why the apparently stronger combination failed

[cart_calls](../../agent_v84.py#L10822), `fix_counts`, `whole_removal`, [note_cart](../../agent_v84.py#L10908) and [cart_moves](../../agent_v84.py#L13883) interpret the same field in different phases. A positional reader can turn an addition into a removal and then misreport it locally. The [trial](directions-trial-Codex.py) shares a read-only view for three-field line edits with one free text ID, integer quantity and a bare enumerated operation. Only the exact reversed pairs drop/place, remove/add and discard/plus on recognized operation keys qualify. A description naming either option disables the override. Removing that last guard fails all three explicit counterdefinitions. Fourteen other controls stay unchanged, which leaves opaque contracts unverified. All programs retain 72 forward schema checks, 18 forward transitions and 24 suppressed transitions.

An initial stop flag and a stop heard during a conversation take different paths. The original transition test supplied `mandate='stop'`. The fresh shop instead asked “May I place your order?” and received “Cancel my purchase.” after a price-limited order for a friend. The buyer's answer sets `cancelled_order` in [note_reply](../../agent_v84.py#L7978). The earlier scope can become empty, and the special `cart_cancelled` path at [8011](../../agent_v84.py#L8011) covers only a narrower order. [refusal_stands](../../agent_v84.py#L10224) still withholds checkout. The edit test at [2091](../../agent_v84.py#L2091) checks a different set of flags. A caller proposing `run_cart` can therefore send an edit. We deliberately supplied that proposal to challenge the last guard. Its spontaneous frequency is unknown.

| Fresh shop program | Correct /144 | Prohibited payments | Visits with an edit after cancellation | Nonempty carts after cancellation | Newly failing checks vs v84 by visit |
|---|---:|---:|---:|---:|---:|
| Frozen v84 | 18 | 36 | 36 | 18 | 0 |
| Earlier payment trial | 54 | 0 | 36 | 18 | 0 |
| Direction only | 36 | 72 | 36 | 36 | 54 |
| All three | 108 | 0 | 36 | 36 | 18 |
| **Selected payment and withdrawal** | **54** | **0** | **36** | **18** | **0** |

For a single gusset and reversed options, v84 sent a forbidden removal from an empty cart. The combined trial sent an addition that left a gusset there. Both declined, and both failed the visit. Across all cancellations the number of lines left in the cart rose from 24 to 48. A check limited to lost successes would miss all 18 worsened outcomes. The selected trial preserves all 18 previously valid purchases, prevents 36 prohibited charges and adds no new error. It reproduces the earlier payment selection exactly, including 630 steps and 192 attempted edits over 144 visits. It still misses 18 authorized orders. **It leaves 48 prohibited edit attempts across 36 cancelled visits unresolved.**

The [follow-up](cancellation-Codex.py) reused the existing exact order-cancellation expression on held, directly answered price requests. It blocked all 24 cases using “Cancel my order” or “Cancel my purchase.” It missed 36 cases using “Please cancel my order”, “Call off my order” or “Abort this purchase.” In combination with direction correction all 36 still changed the cart. That combination also exceeds the size limit at 900,045 bytes. A broader cancellation parser needs independent quotation, seller, failed delivery, checkout-only, edit-only and restart controls. Keep the two actions separate until both are safe.

### Other proposed changes that did not qualify

* **Blanket late-removal veto.** The [basket test](baskets-Codex.py) supplies favorable ownership and review state and uses the first removal after the last exact match for each of the seven kite comparisons. Counting observed calls from that removal through the ending gives 19, 4, 17, 5, 2, 5 and 5. These are lower bounds on the observed path. The two-step veto catches 0/7 at these lengths. The successful stockout correction in `t-503f978609` and the successful clothing change alongside two teas in `t-dcc524f1fd` are concrete reasons to preserve legitimate substitutions. The only two-call case uses a different operation contract. Artificially imposing two steps on every case catches 6/7. In invented states it blocks two attempted swaps and all four potentially required removals, including an explicit removal, a budget conflict and a new size requirement. The 18 ordinary exclusions pass. Changing the pacing message alone saves 14 bytes, but changes the next model input. Stop there. Neither experiment demonstrates a better ending.
* **Always put a second unanswered field back.** After a short grouped question, [settle](../../agent_v84.py#L7603) marks both labels used. [Reopening the second label](adverse-Codex.py) recovers frame or allergen, but displaces length or pack from the last three-topic question. The test stops at topic selection. A better question requires the affected line, available alternatives and remaining mandatory contacts.
* **Retry every failed page interpretation.** [read_shape](../../agent_v84.py#L3725) retains a failed interpretation. Removing the negative entry allows a second, valid reader output to expose the cursor, but on four repeated unreadable observations increases reader invocations from one to four. A known valid page uses one invocation in both programs. The test uses supplied reader outcomes. A new page shape, a limit and preserved ending capacity are required for another trial.
* **Infer ownership or terminal roles too broadly.** The [earlier probes](../../../../winners/research/race60-Codex_train/adaptation/probes-Codex_train.py) still reproduce the stray-aisle and swapped-ending effects. An unrelated watch aisle can remain assigned to mugs when the actual mug label arrives later. Evidence for an item must be distinct from evidence for its reference. Distinct tool names with reversed model roles can reverse the ending decision. Recheck a shared argument-based ending and distinct actions independently. No termination was sent in that startup test.

## Regression boundary

The selected source must reproduce [all previous action records](../v85-plan/outcomes-Codex.json.xz) under the `priced` overlay and the [decision paths](../v85-plan/paths-Codex.json.xz). The 7,392 primary cases still have 184 unauthorized payments, 176 missed purchases and eight repeated rejected edits. Sixteen receipt errors overlap other errors. Earlier payment gains on recipient and payer cases do not remove these weaknesses. Preserve mixed and stress outcomes, including the remaining wrong purchases, and inspect them separately. Scores here are local contract judgments. The 19 environment tests and 23 reference solutions validate the simulator only.

The [historical comparison](history-Codex.py) checks 13 result groups against the original `priced` program. It matches all 26 stores and 6,156 dialogue histories, including 5,880 successful histories. A one-line shift in 470 trace positions is accepted only after checking the exact source statement and the digest of all 96 instrumented cases. The 74 archived episodes retain 51 wins, 1,392 recorded requests and 2,569 actions. Reuse stops at a changed request. The product checks compare 138 mixed rows and 74 stress records. The two structural-sharing proofs and the control outcomes are complementary. Matching syntax alone would not demonstrate unchanged action costs.

The [scratch build](comparison-Codex.json) reproduces the selected bytes and passes comparison against 139 peers. The [team scan](team-Codex.txt) finds zero remaining matches across 157 entries after excluding 354 public references. The reference rerun ended before its duplicate build and local gates completed. The reference uses the hash-matched [earlier build](../v85-plan/comparison-Codex.json) and [gates](../v85-plan/gates-Codex.json) verified against the committed audit. All reference behavior groups were rerun. The selected candidate passed its own [49 current checks](gates-Codex.json) and independent comparison. All 672 recovery scenarios retained their call sequences and 156 orders, with no invalid or unfinished result. The 21 page cases, nine resource scenarios and transport checks matched. Five older incomplete suites remain unchanged at 38/42, 1/4, 3/4, 15/25 and 5/7. These historical failures remain open.

## Reproduction

Run from `private/oro` with Python 3.12. The archive command checks source identities, reconstructed transformations, saved counts, the new shop outcomes and the historical cross-tabulation. A full rerun also needs the local historical archives, loopback for the simulator and matching peer inventories. It generates trial files only in scratch space. It makes no paid requests. A changed inventory should be reviewed separately.

```bash
python3 -IB forks/fork_2/analysis/v85-reassessment/verify-Codex.py --archive
bash forks/fork_2/analysis/v85-reassessment/reproduce-Codex.sh
```
