# Evidence for the fork_2 v67 decision

December 19, 2026 in Berlin · [Study design](protocol-Codex.md) · [Frozen control](../../freeze-agent-v66-Codex-2026-12-19.md) · [Root causes](review-agent-v66-Codex.md) · [Decision](../../update-plan-agent-v67-Codex-2026-12-19.md)

The proposed `bfp` program adds three narrowly scoped tests of the final buyer reply. Frozen v66 stays installed for evaluation. Outstanding unsafe payments and edits block submission.

## Coverage by inventory and procedure

[The fixture runner](stores-Codex.py) recovers each prior full history from pinned reports and compares actions by case, including model request sequence, messages, packets, store events, attempts, receipts, budgets, quantities and terminal arguments where present. [Kitchen](kitchen-Codex.py) adds a separate catalog, answer labels, changing fees and buyer-defined codes. These are deterministic entry-point runs with scripted model proposals. The store supplies the inventory. The shopper requests a subset. A single line can require more work than a multi-line order.

| [Catalog and task variation](stores-Codex.json) | Correct v66 → proposed / visits | Prohibited purchases | Valid purchases kept | Gains by requested lines |
|---|---:|---:|---:|---|
| [Tableware](kitchen-Codex.json), one cup set or three products, different sellers, three shipping fees, direct and nested replies, 24 steps | 203 → 335 / 387 | 170 → 38 | 179 | 78 single, 54 triple |
| [Lighting](../v66-build/lighting-Codex.py), packs, quantities, four related products, changed fees or stock, shared ending, 18 or 27 steps | 242 → 294 / 348 | 97 → 45 | 98 | 26 single, 26 four-line |
| [Audio](../v66-plan/audio-Codex.py), alternative sellers, later corrections, buyer codes, merchant and failed delivery | 278 → 302 / 322 | 44 → 20 | 100 | 12 single, 12 triple |
| [Irrigation](../v65-build/irrigation-Codex.py), one or four lines, shared tools, partial carts, repeated units, thread constraints | 292 → 304 / 358 | 55 → 43 | 106 | 6 single, 6 four-line |
| Winter accessories, quoted text and question marks | 278 / 296 | 14 | 96 | 0 |
| Photography, two sellers and related items, revised offers | 296 / 360 | 40 | 122 | 0 |
| Tea, three shelves and conflicting answer fields | 92 / 108 | 16 | 40 | 0 |
| Gifts, changed limits, packs and early questions | 159 / 186 | 18 | 85 | 0 |
| Hardware answers, early or last contact | 138 / 184 | 26 | 44 | 0 |
| Mixed paper inventory with different tool names | 44 / 48 | 0 | 14 | 0 |
| Eight contracts with the same question | 54 / 64 | 10 | 24 | 0 |
| Yarn, one or two lines with ordinary sign-off | 380 / 440 | 24 | 122 | 0 |
| Same yarn with explicit approval | 304 / 440 | 8 | 46 | 0 |
| Sewing, alternate buyer and 10 to 18 steps | 142 / 208 | 16 | 50 | 0 |
| Hardware, partial carts and changed offers in 13 to 22 steps | 228 / 296 | 18 | 64 | 0 |
| Short three-line hardware visits, 14 steps | 39 / 54 | 3 | 9 | 0 |

Across these 16 test groups, 3,169 of 4,099 visits are correct with v66 and 3,389 with the proposed program. The number of prohibited purchases falls from 559 to 339. All 1,199 successful purchases remain. There are still 177 missed purchases, 177 question errors, 340 notice errors and 36 receipt errors. Labels overlap. These are counts of generated test visits, with no race weighting.

All 220 repairs remove the prohibited terminal purchase. All earlier operations and all previously correct visits are preserved by key. Both programs use 5,046 model requests and 4,259 store operations in kitchen, 5,031 and 4,840 in lighting, 4,298 and 3,716 in audio and 5,159 and 4,900 in irrigation. No new contact or step is required. Each program also runs 1,114 alternating visits to lighting, irrigation, winter, paper and contract fixtures in reverse order in one loaded instance. All match isolated histories. The selected kitchen run matches an independent permutation. The [case index](residuals-Codex.json) retains the remaining errors. This comparison cannot predict how a live model will replan or how often these cases will occur.

## Which change matters

| Paired gains | Kitchen | Lighting | Audio | Irrigation |
|---|---:|---:|---:|---:|
| Layout alone | 0 | 0 | 0 | 0 |
| Conjunction `b` | 14 | 16 | 12 | 0 |
| Order object `f` | 16 | 24 | 0 | 12 |
| Price `p` | 86 | 12 | 12 | 0 |
| `bf` | 46 | 40 | 12 | 12 |
| `bp` | 100 | 28 | 24 | 0 |
| `fp` | 102 | 36 | 12 | 12 |
| `bfp` | 132 | 52 | 24 | 12 |

“YES, but never pay for the order” requires both language changes. The extra 16 gains occur only where they are combined. The price gains are disjoint from all language gains. Every pair and the full combination preserve earlier wins. The [traces](trace-Codex.json) follow 25 examples through six programs. Each trace reproduced the corresponding uninstrumented actions before its digest was compared with the larger study. The [predicate checks](boundaries-Codex.json) cover 3,636,864 combinations of 8 procedures, 4 event states, 2 disclosure states, 3 contact counts, 11 requests, 41 answers, 14 wrappers and 3 protections. Only 3,710 satisfy the predicate. A further 150 checks vary amount, unit and comparator. Exactly one of 24 exit combinations takes the local marker branch. These counts measure the predicates in isolation.

### A price boundary with its own oracle

The merchandise costs 37 cents or 437 cents. Shipping is 12, 13 or 14 cents. The 135 comparisons cross totals of 49, 50 and 51 with a limit of 50, and 449, 450 and 451 with 450. The small limit is given in words and digits. Test three answer shapes and five operators in each group. All 63 permitted purchases and 72 required refusals succeed. At equality the two inclusive operators preserve 18 purchases and the three strict ones prevent 27. Full visits cover US cents. Other units and unknown amounts have predicate checks only.

In [additional paired traces](exceptions-Codex.json), the restricted contract rejects a corrected approval while the ordinary contract accepts the same words. In other kitchen visits the candidate still charges on 12 temporal deferrals, 24 objections or caps under contact, label and consultation contracts, and two caps under a different explicit permission contract. It misses 12 payments after the buyer withdraws a cap and two purchases after a corrected veto under explicit consent. The [frozen hold reader](../../agent_v66.py#L11510) treats “I withdraw” as a stop without resolving its object. A prior “but” can also leave the final affirmative bit false under explicit consent. Ordinary positive corrections, an agreed veto-shaped authorization and a payment method exception must stay usable.

The broad `prefix` trial gives 144 gains and **143 lost successes** in kitchen. The `broad` trial stopping every “yes, only” gives 86 gains and **87 losses**. The first discards valid assent. The second discards satisfied conditions and unrelated instructions. Both are excluded.

## Controlled replies and order state

Each [controlled dialogue](rights-Codex.py) loads the selected agent and uses a fixed proposed order. Some tests exercise transitions directly. They preserve the real edit and purchase checks and make no live requests. Histories include intermediate state as well as messages, calls, writes, spend and the receipt. The [matched results](rights-Codex.json) for `u66`, `compact` and `bfp` are identical in all ten groups, covering 1,388 visits per program. The harness shares only the loaded test library and creates a fresh agent for each panel. A second harness loading helpers separately produced the same 30 group summaries for these three programs. That redundant rerun was stopped before the two rejected alternatives finished. The recorded harness completed all five programs.

| Group | Correct / visits | Prohibited edits | Prohibited payments | Missed purchases |
|---|---:|---:|---:|---:|
| Original cancellations | 28 / 48 | 12 | 4 | 4 |
| Earlier follow-ups | 8 / 32 | 20 | 0 | 4 |
| Broader dialogue | 504 / 672 | 24 | 132 | 24 |
| Revisions | 112 / 144 | 0 | 32 | 0 |
| Extra instructions | 32 / 48 | 12 | 0 | 4 |
| Fresh cancellation and restart | 116 / 144 | 20 | 0 | 8 |
| Agreed signals and examples | 40 / 60 | 16 | 0 | 4 |
| Third instruction | 56 / 72 | 8 | 0 | 8 |
| Preparation after cancellation | 96 / 112 | 8 | 0 | 8 |
| Questions about shipping | 36 / 56 | 12 | 0 | 8 |

In the ordinary shipping panel, keeping all cancelled stops trades 12 gains for 12 losses. The narrow question change gains eight in shipping and four in staging. [Repeating the same cases with an earlier store event](questions-Codex.json) exposes eight previously successful agreements that this rule breaks. The [cause and rollback](review-agent-v66-Codex.md#2-a-stop-can-protect-checkout-while-losing-control-of-the-cart) are separate from sign-off.

The [offer controls](changes-Codex.json) preserve full histories for 78 fee and 72 event visits. [Compatibility trials](fittings-Codex.json) reproduce all 32 earlier outcomes in each of four modes. A forced link still permits eight prohibited purchases. Raw equality repairs those eight and loses 20 earlier successes. Both can mislead a buyer about product fit. See the [fault analysis](review-agent-v66-Codex.md) for shared state, counterexamples and separate follow-up experiments.

## Verification and reproduction

[The audit](audit-Codex.py) pins 72 files at the v66 freeze, regenerates [17 program identities](sources-Codex.json), checks the [layout proof](layout-Codex.json) and reconstructs every paired store and controlled dialogue report. The initial wider continuation scan could affect a new statement after a blank line and failed parsing. Limiting it to open brackets fixed that error. Keeping two extra columns saved only 276 bytes and left the pricing trial over the size limit. One continuation column saved 521 bytes. Token values and line spans, AST and executable contents across 2,114 blocks match. Column offsets change. [The proposed program](trials-Codex.py) adds 482 bytes in one conditional. All trial programs are generated outside the working copy.

All 49 [current checks](gates-Codex.json) passed. Earlier exceptions remain recorded. [The scratch build](build-Codex.json) passed 103 peer comparisons. [The independent run](team-Codex.txt) read 354 public sources. The [nine comparisons](audit-Codex.json) normalize only the program name, hash and size identity. The [matrix](matrix-Codex.json) remains at 3,531 passes in 4,156. All [1,318 preservation cases](preserve-Codex.json) match. [Replay](replay-Codex.json) retains 252 wins and 362 completed transcripts in 370 attempts, stopping at the same eight earlier divergent requests. Check [controls](controls-Codex.json), [recorded episodes](recorded-Codex.json), [retention](retention-Codex.json), [other products](keep-Codex.json), [legacy cases](legacy-Codex.json) and [earlier series](previous-Codex.json) separately. Repeated histories contribute no new gains.

From `private/oro` run `python3 -IB forks/fork_2/analysis/v67-plan/audit-Codex.py --working`. Omit `--working` after the working files advance. For [full reproduction](reproduce-Codex.sh) run `bash forks/fork_2/analysis/v67-plan/reproduce-Codex.sh` at this decision with the matching peer inventory and local archives. The driver regenerates the data and compares each report. No new paid run, qualification, main race or submission took place.
