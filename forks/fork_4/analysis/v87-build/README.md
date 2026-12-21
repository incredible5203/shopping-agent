# fork_4 v87 · A current stop beside a past approval

December 21, 2026 · [Decision](../../update-plan-agent-v87-2026-12-21.md) · [Manifest](out/verified.json) · [Reproduction and verification](replay.md) · [Physical checks](properties.md) · [Independent merchant checks](challenge.md)

**v87 prevents 144 wrong orders in 448 new scripted visits. It preserves all 96 supported purchases in that panel.** It still places 128 orders against the fixture requirements and misses 48 valid purchases. The scenarios use deterministic local tools and a scripted model. They do not predict qualification or race score.

## Identity

| Reference | Revision | Size and SHA-256 |
| --- | --- | --- |
| [v86](../../agent_v86.py) | fc18addd33a1292e3e8c85097112451cb7132de3 | 899,911 · 7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356 |
| [Approved ABHCRDS](../v87-plan/out/verified.json) | 26f9cf8a8743cde99426d9526cbba848af524de9 | 899,995 · ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca |
| [Source](../../agent.py) and [distribution](../../dist/agent.py) | Source commit b12919f12a89d217c111bab81bfe3078e1bd09ef | 899,995 · ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca |

The exclusive 900,000-byte limit leaves **four usable bytes**. The [line map](out/line-map.csv) records a single insertion and 18 rewritten lines. All 1,242 methods in the direct class comparison retain their bodies except [CartGate.message_evidence](../../agent.py#L9885). Its two local bindings reuse the dictionary test and the full-match function. They introduce no new persistent state.

The [new check](../../agent.py#L9931) uses the already bounded set of live response values beside a recognized historical field. It requires both a narrow stop and a direct positive before extending the earlier history check. A current contradiction takes the existing pause path. A fresh explicit cancellation can also set `cancel_at`. An ordinary wait sets no permanent cancellation. Calling `grants` a second time to recognize positives would risk writing `pause_quote`. The chosen predicate uses `direct_reply` and keeps the existing final authority check.

## Evidence on the two physical files

Both paths use fresh reads for the selected bytes. [Physical results](out/properties.json) index all 44 jobs per path. Each reproduced 57 deterministic outputs byte for byte. The nine repeated cases execute in separate processes. The [source](out/cpu-source.json) and [distribution](out/cpu-distribution.json) measurements have the planned decision flags and pass the 20 ms median increase limit. The remaining variable report covers the local peer set. The nested actor and history checks initially stopped at a v86 file identity check. The documented v87 loader restored the physical check while preserving every reference result.

| Local panel | Decisions matching the fixture, v86 → v87 | Supported orders retained | Wrong orders left | Simulated calls |
| --- | ---: | ---: | ---: | ---: |
| [Conflicting replies](../v87-plan/out/clashes.json) | 135 → 252 / 360 | 108 | 99 | 2,148 → 2,499 |
| [Competing responses](../v87-plan/out/decision.json) | 102 → 132 / 144 | 36 | 12 | 1,086 → 1,176 |
| [Notices and holds](../v87-plan/out/notices.json) | 108 → 198 / 216 | 108 | 18 | 1,224 → 1,494 |
| [Follow-up with an exit](../v87-plan/out/handoff.json) | 72 → 126 / 144 | 54 | 0 | 942 → 1,095 |
| [Earlier attribution tests](../v87-plan/out/attribution.json) | 288 → 320 / 384 | 128 | 64 | 2,768 → 2,864 |
| [New merchants](out/conflicts.json) | 128 → 272 / 448 | 96 | 128 | 2,736 → 3,168 |

These panels overlap. No pooled success rate is meaningful. The new panel covers a desk tray in PLN, linen apron in DKK, valve stem in HUF and hair comb in PEN. Ordinary, mixed, legacy and three-step runs each gain 36 decisions. The original cart edit, contact, question, inference prefix and closure were preserved on every change. Selecting the exit used three further calls per correction. Earlier actor probes without a continuation prevent 24 and 12 unsupported actions. Those probes remain unfinished.

* [Scope and data flow](out/inventory.json) cover 16,698 lines, 20,699 bindings, 1,441 functions, 695 fields, 5,331 accesses and 5,854 dispatch records. The two [inventories](out/paired.json) agree. Field membership and direct dependency sets match v86 after excluding line locations. The [step list](out/step-alias.csv) has one append through a local alias. The [72 native and instrumented episodes](out/timeline.json) per path agree on all outcomes. Static reachability and observed execution are distinct.
* [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 jobs with 18,328 observations including 34 reconstructed historical controls. [Integrated replay](out/integrated-source.json) matches every logged prefix for 540 single and 163 grouped tasks. There are 115 and 109 missed orders respectively. [Direct replay](out/history-source.json) covers a different 38-group subset. The [payment](out/pay-fresh.json), [ranking](out/rank-fresh.json) and [buyer wording](out/voice-fresh.json) checks preserve their baselines.
* [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed 220 comparisons across 204 distinct peer hashes with zero unexplained matches. The [local build](out/gate.json) and independent archive comparison both passed 530 comparisons. This establishes local eligibility only.

## Remaining failures and release status

[Boundary checks](out/boundary.json) cover 56 additional visits. At the final step an available exit closes all four current holds. With no exit tool, **eight unsafe orders become eight unfinished visits**. These are safety improvements with a completion cost. The ordinary no-exit format consumes six extra simulated calls, and the short format uses three extra. The ordinary model still proposes buying. The one authorized contact has already been used. No empty-model budget threshold is applied to those repeated proposals. A terminal reply causes no subsequent action. No case exceeds the action or contact limit.

* A sole live stop, excessive nesting, a shipping condition, Korean and French holds, and indirect speech account for the 128 remaining wrong orders. A prior stop or cancellation can still dominate an authentic reversal or delegated approval. The three missed forms each affect 16 visits. See the [ordered inputs and complete changes](out/conflicts.json).
* Four visits receive a CAD cart while the question retains the listing unit. Four delayed receipts report a charge on the edit after a pending order. Each of those four traces issues another buy request and the merchant rejects it. A duplicate debit is unproven. Seller and pack changes also pass through checkout. The fixture lacks a mandatory seller or pack constraint, so those eight paths establish an identity risk. Quantity changes stop the order and zero-fee controls retain it.
* [Payment recovery](../v87-plan/out/active-payment.json) still shows 153 unsupported repeat requests, 90 acknowledgment cases and 30 legitimate retries across 390 probes. [Choice](../v87-plan/out/novel.json) still includes 152 wrong orders in 432 runs. Release remains on hold. No paid evaluation, external publication or submission took place.
