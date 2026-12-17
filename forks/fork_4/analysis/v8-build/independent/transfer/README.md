# Independent v8 implementation review

**Pass for the approved scope.** The actual [source](../../../../agent.py) and [distribution](../../../../dist/agent.py) produced identical records on 428 new observations and all 2,240 prior observations. Both files contain 828,657 UTF-8 bytes with SHA-256 `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f`. Neither the suppressed transmissions nor a neutral exit establish whether an earlier payment settled.

## Fresh comparison

The reviewer fixed the inputs, expected outcomes and grading rules before executing the new checks. The [aggregate evidence](aggregate.json) records the lock, private runner and trace digests. The control was an isolated copy from compact commit `962eb37062706cadd3dc4506469c8bdef97c99c6`. The functional source commit was `b32ebe23801326409039d9f8a505e4facd3e85bf`. Only local private fork copies ran. The shop and model used scripted responses to current requests and a simulated clock.

| New observations | Result against the compact control |
|---|---|
| 40 supported adverse responses | The first three actions through the initial payment matched exactly. All 40 second payments became separate, argument-free neutral exits. |
| 24 merchant-invited retries | All 24 completed on both builds with identical actions and arguments. |
| 64 near misses and mixed results | Identical histories. The agent still attempted a second payment on all 64. These are preservation controls with unresolved meanings. |
| 128 altered contracts and schemas | Identical histories, including nonstandard terminal roles, side effects, additional duties and mixed envelopes. This establishes preservation only. |
| 28 transport outcomes | One attempt each. Twelve episodes closed and 16 remained open on both builds. |
| 20 tight budgets and 20 cancellations | All histories matched. Twenty last-step attempts remained unfinished. No payment followed a cancellation. |
| 12 existing safety holds | Each had one attempt and no further store action. Six saved one model request each and six saved five each. All 12 remained open. |
| 12 ordinary approvals with risky exits | The second payment still reached the shop on all 12. The unchanged histories remain a safety concern. |
| 80 controlled action sequences | Twelve immediate repeats were suppressed. All four invited retries succeeded. The other 64 sequences matched exactly. |

All 428 cases began through the real public entry point. In 80, the reviewer took control immediately after the first actual checkout response and exercised the action gate or forced finish. Those sequences stop after the prescribed calls and receive no episode-completion grade. The remaining 348 ran end to end. Both builds left the same 48 episodes open. No shopper message, completion flag, contact allowance or step limit regressed. The candidate reduced scripted calls from 3,830 to 3,794 with a peak of 1,650 simulated microdollars per observation. Only request suffixes after pre-existing holds were removed.

An intervening cart operation still clears the immediate guard. All six controlled repetitions with an adverse merchant response followed by a same-cart refresh reached payment again on both builds. A separate payment-state policy would need evidence that it preserves genuine renewed orders and replacements. These findings do not establish general safety under uncertain settlement.

## Prior evidence and replay

The reviewer reran the [seven planning panels](../../../v8-plan/independent/README.md) using the prior protected runners, the newly extracted control and both actual files. Each control trace matched the compact planning trace. Each source and distribution trace matched the planned combined trial, including action arguments, customer-visible text, model request hashes, timing and completion. The previous 2,240 observations again yielded 17,034 control and 16,790 candidate requests. The underlying counts repeat products, approval and budget variants. They do not measure paid task performance or production frequency.

Reproduction requires the independent reviewer's protected definitions and traces outside the repository. Use CPython 3.12 with assertions enabled, verify the input lock and pinned source hashes, and run the locked entry and dispatch comparisons separately on each path. The collector checks every new grade and both sets of prior digests against the [planning aggregate](../../../v8-plan/independent/aggregate.json). No external service, paid evaluation or release was involved.
