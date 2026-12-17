# fork_3 v11 checkout experiment

December 16, 2026 · [Plan](update-plan-agent-v11-2026-12-16.md) · [Build and verification](analysis/v11-build/README.md) · [Results](analysis/v11-build/out/summary.json)

**Keep the release on hold.** The isolated build retains all v10 successes on the checks below. It does not recover the v9 successes or meet either D43 floor. The [v8 repair](agent.py), its distribution, [v8 recovery](candidates/v8-recovery/record.json) and frozen v7 B are unchanged. No version was frozen or submitted. No paid inference or live store call was made.

The final source contains **895,383 UTF-8 bytes**, down 4,317 from Anthony’s 899,700-byte [v10 checkout](build-log-agent-v10.md). SHA-256 is `28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c`. The pinned parent and a reconstruction through the earlier builders gave identical output. The workspace copy is `local-runs/fork3-v11-2026-12-16/checkout/agent.py` from the workspace root.

## Shared and unused code

[Inventory with file locations](analysis/v11-build/out/inventory.json) · [Paired behavior](analysis/v11-build/out/shared.json) · [Function entries](analysis/v11-build/out/calls.json) · [Build sizes](analysis/v11-build/out/build.txt)

| Static measure | v10 | Cleanup checkpoint | Final |
|---|---:|---:|---:|
| Bytes | 899,700 | 881,007 | 895,383 |
| Module assignment names with no read, excluding exports | 41 | 0 | 0 |
| Groups of identical function definitions ignoring the outer name | 3 | 2 | 0 |
| Matching statement runs across the two controllers | 30 | 24 | 23 |
| Additional matches after normalizing paired global names | 21 | 18 | 18 |

- The neutral checkpoint removed 433 function-local annotations after comparing compiled code, reused eight immutable string values, pruned unused bindings including 37 unpacked names, and retired two obsolete receipt arguments and their dormant price collector. It saved 18,693 bytes before the behavior changes.
- Shared code now handles catalog prices, product attribute tables, spelling normalization, paging, note extraction, search caps and item initialization. The final pass lifted the matching key and word helpers, removed three internal write-only markers, and retained the quantity retry guard. The two controllers still have different input shaping, spelling maps, pagination envelopes, interview inference and checkout authority. The buyer retains current verified prices.
- The remaining 23 exact runs include nine in initialization and three in store-note handling. Other matches are parts of label selection, communication and evidence processing. A run can be inside otherwise different branches. The 18 name-normalized matches may overlap exact subruns. The counts are not additive. The interview engine and buyer share instance state at runtime. Hoisting state initialization or merging their message and action handlers without testing that binding could reset a cap or confer purchase authority.
- Two apparent write-only fields configure the external proxy. The third, `limit_turns`, records the originating shopper turn and clause spans for verification. The worker does not use this log to decide a purchase. The [call check](analysis/v11-build/call_check.py) checks this evidence, including a revision delivered through the interview controller. The exported `agent_main` and the annotated `KM_Item` class were retained.

All 94 comparison observations matched across v10, cleanup and final. Compiled spending logic and both controllers’ model calls and reserve calculations matched for the nine recorded functions. All 60 changed or added module functions and class methods versus the annotation-normalized v10 source were entered by offline checks, including explicit controller examples. The four recorded test reports agreed with profiling disabled and enabled. A function entry does not prove every branch or real deployment path.

The [standard check](analysis/v11-build/out/gate.json) passed against 390 sources. The [raw team report](analysis/v11-build/out/team.json) flags shared functions and paragraphs. After checking [public inheritance](analysis/v11-build/out/inheritance.txt) and [the exact team inputs](analysis/v11-build/out/extras.txt), zero shared functions or long prompt paragraphs remained unexplained. The [source comparison](analysis/v11-build/out/source.txt) found 756 reachable definitions and zero unreachable definitions. These are static comparisons.

## Checkout behavior and regressions found

| Change | Evidence and correction |
|---|---|
| Bill and quantity | Read the entire current charge before publishing a bill. Reconcile nested payment summaries, invoices, line totals, unit scales and applicable adjustments. A binding total cannot establish a missing quantity. Independent cases first caught a missed USD 1.01 charge and an incorrect hold on a valid 1,300-cent total. The final build buys at USD 13 and withholds at USD 13.01. |
| Spending | Check each applicable cap against the actual allocation. Keep strict and inclusive limits, order limits and item limits separate. The first budget fallback lost six scored successes and 16 comparable histories. It now checks the grounded number in a monetary amendment and keeps unitless integral limits integral. This restored all 16 comparisons. |
| Consent and terminal effects | Use the delivered shopper reply and the shaped proposal. Reject denied or conditional permission when its conditions are unmet. Preserve typed selectors and required references. A proposal-specific no initially suppressed a legal later yes. A new explicit approval can now authorize the current proposal where the process requires it. Cancellation of the request remains binding. |
| Recovery and scheduling | Require current evidence across implicated lines, reconcile an unchanged re-quote by value, and reserve steps for messages and an ending. A first attempt can read an unresolved bill once. A repeated inconclusive read is suppressed. A cart-only stock check lost legitimate product-page recoveries, so complete current detail evidence is also accepted. Reconsider review and search after relevant fees or limits change. |

The [public checks](analysis/v11-build/out/public.json) include 549 charge trials and 18 reader states, 256 spending checks, 66 intent checks and 25 recovery checks. The [independent review](analysis/v11-build/independent/README.md) passed 70/70 with zero prohibited attempts on the final source. The earlier D30 reader passed 25 prior cases, four new twins and two directed boundaries. Counts across readers overlap.

Both refusal routes passed 202/202 under the [reconciled controls](analysis/v11-build/out/controls.json). Retain the raw disagreements too. The five earlier independent readers reproduced v10’s 262/280 exact outcomes, including 18 declines where silence was expected. Three historical setups inject old approval state. Actual message exchanges are tested separately. The historical suite completed 30 programs and passed 47/48 checks, matching v10. The remaining fixture expects a retry at 10 without a fresh quote and approval. The buyer continues to withhold that retry.

## Recorded behavior

- All 634 ordinary histories and 8,207 recorded model requests produced the [same replay report as v10](analysis/v10-build/out/replay.json) apart from the source digest. All 441 successes survived, with zero new unscored cases. The 29 pre-existing differences from the original engines remain.
- The [checkout archive](analysis/v10-build/out/archived.json) also matched apart from the digest. The build retained 40 successes in 79 scored histories out of 104, with zero observed sold-line repurchases. The same 25 lack a matched continuation. The KL sample retained 11/22 successes, 251 matched requests and both historical refusal controls.
- D20 matched [v10's full audit](analysis/v10-build/out/audit.json) except for the proposal hash. There were 60 comparable and 27 incomparable accepted boundaries. No new disagreement was observed. The detached 175-history trace matches after removing source line offsets and the hash. The legacy observer originally dropped the allocation argument and caused a false extra model request. The [adapter](analysis/v11-build/trace.py) forwards that query and keeps every historical assertion.

## Release blockers

[Paired D43 report](analysis/v11-build/out/interfaces.json) · [Neutral checkpoint](analysis/v11-build/out/interfaces-initial.json)

| 720 worlds per script | v9 correct | v10 correct | Final correct | Required | Stops / maximum | Correct purchases |
|---|---:|---:|---:|---:|---:|---:|
| No action | 299 | 298 | 298 | 321 | 55 / 29 | 0 |
| Read-only search | 438 | 413 | 413 | 475 | 51 / 26 | 115 of at least 141 |

All four controls reproduced. Cleanup alone made zero paired changes from v10. The final search run changed 28 wrong purchases to wrong declines, reducing wrong purchases from 46 to 18 and increasing wrong declines from 210 to 238. All 25 process misses disappeared. These changes did not produce any additional correct ending. Against v9, search still loses 25 correct outcomes including 24 purchases. Neither script recovered a v9 stop. Neither reported an invalid call, error, hang or responder fault.

The final build is an isolated experiment. Ambiguous multi-goal allocation, undocumented charge formats, scope and negation in unfamiliar language, and valid alternative selection remain open. The scheduling tests show bounded recoveries in the public fixtures. The measured stop counts give no evidence of an overall recovery. Intermediate branches received targeted diagnostic checks. Only the combined build has the full final evidence above. No extrapolation to paid performance is justified.
