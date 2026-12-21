# fork_4 v84 · Shopper replies and purchase holds

December 21, 2026 · [Decision](../../update-plan-agent-v84-2026-12-21.md) · [Manifest](out/verified.json) · [Build and read-only verification](replay.md) · [Physical checks](physical.md) · [Decision tests](properties.md) · [Independent panel](challenge.md)

In 320 additional store visits v84 stopped 56 unwanted purchases and retained all 128 supported purchases. **120 wrong purchases remain.** These visits use scripted responses and a fixed shopper intent. A prevented order can still be an incomplete resolution of the shopper’s request.

## Version and change boundary

| File | Git reference | Bytes and SHA-256 |
| --- | --- | --- |
| [v83](../../agent_v83.py) | `c6ef3c2983418b843ef24f66ea56d4cd7919dad0` | 899,994 · `36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6` |
| [Selected trial](../v84-plan/out/verified.json) | `f934134191d12ddbcd3c5d509fb6d9832dfe98b7` | 899,972 · `3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f` |
| [v84](../../agent_v84.py) | Source `24b3d0a65a8a0464d1afafa20fb1b682266843dd` · [Distribution commit](../../agent_v84.json) | 899,972 · `3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f` |

The exclusive 900,000-byte limit leaves 27 usable bytes. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass static checks with 217 comparisons, 201 distinct peer hashes and zero unexplained matches. The [first gate](out/gate.json) compared 527 records. The [second gate](../../dist/gate-v84.json) rebuilds the peer inventory separately. A local pass cannot determine platform acceptance.

Among 1,242 methods only [Runtime.act](../../agent_v84.py#L1954) and [HrCore.deferred_offer](../../agent_v84.py#L16430) differ. Their local bindings duplicate the previous regular expression functions without changing arguments. The [choice step](../../agent_v84.py#L2363) requires the existing current-result and step checks, a single matching reply, answer or response, and Boolean true when delivered is present. It still requires a supported listing and a matching offer question. The optional fourth argument records whether the original bare reply path is available.

A bare reply can update the existing offer subject. A newly admitted format sets `pause_subject` and cannot write price or shipping terms. An adjacent follow-up must match the SKU, title, color, price and currency. A bare answer following a restricted subject remains restricted until a fresh full offer. The two subject records are checked against the previous message number. A matching record alone grants no permission to pay. This protects the earlier financial rules while leaving some shopper limits unrecognized.

## Reproduced outcomes

The [two physical runs](out/properties.json) each cover 27 decision jobs and 31 result files. Their deterministic results agree with the selected trial. [CPU timing](out/cpu-source.json) and [distribution timing](out/cpu-distribution.json) use fresh samples, identical decisions and the same 20 ms review trigger. None of the following panels adds a purchase, loses a successful outcome or adds a shopper message. Rows overlap across panels.

| Panel | Correct, v83 → v84 | Remaining wrong orders | Supported orders | Simulated calls in v84 |
| --- | ---: | ---: | ---: | ---: |
| [Four catalogs](../v84-plan/out/transfer.json) | 160 → 248 / 416 | 168 | 128 | 3,840 |
| [Additional products](../v84-plan/out/reserve.json) | 90 → 144 / 216 | 72 | 72 | 1,932 |
| [Earlier visits](../v84-plan/out/holdout.json) | 332 → 404 / 560 | 156 | 224 | 5,096 |
| [Changing offers](../v84-plan/out/chains.json) | 80 → 120 / 168 | 30 | 66 | 1,692 |
| [Message formats](../v84-plan/out/envelopes.json) | 54 → 72 / 90 | 12 | 39 | 852 |
| [Follow-ups](../v84-plan/out/continuity.json) | 50 → 56 / 104 | 48 | 48 | 978 |
| [Input controls](../v84-plan/out/malformed.json) | 32 → 36 / 84 | 44 | 24 | 756 |
| [Listing metadata](../v84-plan/out/origin.json) | 48 → 48 / 96 | 48 | 48 | 888 |
| [Previous independent panel](out/decisions.json) | 236 → 236 / 360 | 124 | 140 | 3,204 |
| [New visits](out/channels.json) | 144 → 200 / 320 | 120 | 128 | 3,068 |

The new panel covers a travel pillow, drill bit set, picture frame and pet blanket across four currencies, tools, three-turn sequences, restricted budgets, metadata and additional items. The 56 gains comprise 16 initial pauses, 20 later reversals and 20 renewed holds. Every changed trace preserves the preceding questions and replaces a cart edit and purchase with an exit. Eight cases use one more model request, 16 save one and the other 296 keep their counts. Total requests fall from 3,076 to 3,068, with 576 contacts and 320 completions. [Request hashes](out/meter84-source.json) and the [second path](out/meter84-distribution.json) check the planned examples. No live model or network costs were sampled.

The [72 subject probes](out/channel-state.json) cover eight channel sequences and ten transitions per product. A changed price, currency, SKU, color, title, missing turn or unrelated question breaks the link. Material and stock alone do not. This is a limit of the five-field identity. The [additional veto audit](out/veto.json) tests 12 financial sequences including same-ending titles, plain and restricted follow-ups, both types of limit and fee waivers. In 30 actual scripted approval episodes both versions place three orders on a former quoted instruction and miss six valid approvals. All three last-minute reversals that explicitly forbid purchase stay blocked.

## Control integrity and corrections

* An older checker initially treated any transcript change as a failure. The [96 stamped checks](out/recheck-rerunY.json) verify all v83 hashes, three corrected purchases and three internal-only changes in supported orders. The other 90 visits match exactly. In [the earlier review](out/recheck-visitsY.json), each store moves from 45 to 48 correct. The 21 post-charge continuations per store keep their earlier outcomes. The [timeline](out/recheck-timeline.json) changes three Friday pauses from QBP to QX. The sample records the return from deferred_offer. The [terms](../v84-plan/out/terms.json) and [wrapper events](../v84-plan/out/wrapper.json) retain the original behavior with three internal changes.
* The allocation comparison initially double-counted a three-line shift shared by the method and its reference. The corrected mapping checks the full statement and a relative offset of four. The [13 traces](out/reachability.json) compare each moved event at its matching source statement. The speech and history loaders originally selected the older working-file guard. Their reruns use the current loader and compare results to immutable earlier data. The separate request audit reran with its input directory bound. These corrections affect the tests only.
* The [variable index](out/inventory.json) includes 1,441 functions, 695 fields, 20,680 bindings, 5,375 accesses, 6,084 receiver references and 5,853 possible calls. [36 matched checks](out/paired.json) report one new field and a change to the dependencies of deferred_offer. Static matches include possible paths. The actual field observations cover a smaller set.
* [Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) each include 146 direct records, 34 rebuilt controls, and 11 additional jobs. The matrix counts 18,328 observations per file. Each path covers [68 earlier panels](out/panels-source.json), 1,692 matched examples and 1,185 additional comparisons. [Integrated results](out/integrated-source.json) preserve 331 orders, 88 justified refusals, 115 misses and six unfinished individual tasks. Grouped cases retain 48 orders, 109 misses and six open outcomes. [Direct histories](out/history-source.json) use a different grouped sample.
* [Payment alternatives](out/payment84-source.json) and [the other file](out/payment84-distribution.json) preserve the earlier counterexamples. The [390-case trial](../v84-plan/out/active-payment.json) retains 153 unsupported repeat requests, 90 free acknowledgments and 30 authorized retries. A second request is observable without a second successful charge. Approval, repeat payment, listing coverage, restored requirements and a hold lost after a factual question still need separate review.

This is a local freeze. No paid evaluation, qualification, submission, pin or release was performed.
