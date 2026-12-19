# Offline evidence for the fork_2 v58 decision

December 19, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Frozen control](../../freeze-agent-v57-Codex-2026-12-19.md) · [Causal review](review-agent-v57-Codex.md) · [Decision](../../update-plan-agent-v58-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Coverage and limits

The paired comparisons use frozen v57 at commit `8978e546349113e4500f3c1d310bdba6f8ab7904`. B isolates numerical extraction during preparation. C preserves a limit across an explicit approval followed by a payment command. T accepts a time qualifier on self-payment. A broadens the shared scope reader. [Exact changes](trials-Codex.py) and [identities](sources-Codex.json) define every trial. BCT is selected. All trial programs stayed outside the working and frozen agents.

The store, customer and tool scripts stay fixed within each comparison. A correct outcome can be an appropriate refusal. A valid purchase requires the correct items, quantities and amount within authority. Reported violations can overlap. The sets share fixtures, requirements and failure mechanisms. Their counts do not estimate the frequency of a task, a model error or a race win.

### Store outcomes through agent_main

| Store and task variation | Correct v57 → BCT | Gains / lost successes | Valid purchases retained | Remaining charge errors / prohibited writes / missed orders |
|---|---:|---:|---:|---:|
| Office, two tool vocabularies | 170 → 170 / 200 | 0 / 0 | 90 | 30 / 30 / 0 |
| Garden, repeated units and fees | 230 → 230 / 240 | 0 / 0 | 90 | 10 / 10 / 0 |
| Travel goods and changed labels | 185 → 185 / 200 | 0 / 0 | 85 | 15 / 5 / 0 |
| Existing cart, absent, partial and repeated reads | 42 → 42 / 60 | 0 / 0 | 12 | 0 / 15 / 6 |
| Workshop, opaque gauges, sets and joint requests | 256 → 256 / 300 | 0 / 0 | 106 | 10 / 20 / 30 |
| Clothing, reordered instructions and reused identifiers | 226 → 241 / 300 | 15 / 0 | 106 | 22 / 30 / 30 |
| Musical instruments, six-piece packs, fixed and additional fees | 280 → 310 / 360 | 30 / 0 | 130 | 10 / 20 / 36 |
| [Seven established sets](legacy-Codex.json) | **1,389 → 1,434 / 1,660** | **45 / 0** | **619** | **97 / 130 / 102** |
| [New studio inventory](paths-Codex.json), filters, tripods and releases | 92 → 134 / 180 | 42 / 0 | 89 | 17 / 20 / 24 |
| Musical goods interleaved with studio goods | 15 → 42 / 45 | 27 / 0 | 12 | 0 / 0 / 3 |

The last two rows form a separate 225-history comparison. Reversing the store and task order with reused identifiers produced identical keyed histories on both sources. A single stocked category, one requested item in mixed inventory, five repeated packs, two and three lines, empty, complete and partial carts were all represented. All 69 changes were also produced by T alone. BC left the 225 histories unchanged. All 114 changed endings across these two studies gave the neutral statement “No order placed.” No previously valid charge was lost. Earlier eligibility mistakes and omitted orders remain.

### Isolating the price mechanisms

| [Trial](bills-Codex.json) | Correct prepared paths / 360 | Correct full approval paths / 144 | [Dialogue](dialogue-Codex.json) / 672 | Revisions / 144 |
|---|---:|---:|---:|---:|
| Frozen v57 | 264 | 84 | 480 | 96 |
| B | 284 | 84 | 504 | 96 |
| C | 268 | 88 | 480 | 112 |
| T | 264 | 84 | 480 | 96 |
| BC and selected BCT | 288 | 88 | 504 | 112 |
| A | 336 | 88 | 504 | 96 |
| ABCT | 352 | 96 | 528 | 112 |

* The prepared experiment crosses 15 instructions, two verbs, three amounts, two line counts and two cart/ending arrangements. The comparison pairs an empty cart and direct completion with a filled cart and a short fallback. Those last factors are confounded. All 160 valid purchases survived, with 1,512 total calls on both versions. BCT still allowed 72 prohibited charges.
* The separate full entry point tests both approval wordings, two opening forms, equality and one-cent differences, withdrawals, reductions and raised ceilings. Step count and fee vary together here. The selected trial reduced prohibited purchases from twelve to eight, retained 32 valid purchases, missed 48 valid orders and kept 912 store calls and 1,872 scripted model requests.
* The [256 resource controls](reserve-Codex.json) vary step count, fee, allowance for one or two messages, a scheduled duty or its absence, approval answer and preparation independently. The selected trial retained the baseline 16 complete successes, 32 unauthorized charges, 112 misses, 3,504 model and 1,320 store calls. This deliberately demanding test requires the specific checkout question and an exact prepared cart even on refusal. Of 256 histories, 128 lacked that question and 192 failed its cart criterion. These labels include procedural failures and cannot all be treated as payment errors.
* The [reader checks](boundaries-Codex.json) went from 32 to 44 correct out of 48, with no change to the scope result. The remaining four need the broader reader or a different design. Across 2,592 timed clause checks the earlier 432 mismatches disappeared. These checks cover eight time phrases, three order forms, both clause orders, contact, grant, receipt, quoted and conditional controls. The 1,116 previous clause checks also passed.

### Why the larger change was rejected

A teaches `request_scope` to accept another spelling of the price condition. This changes `mandate` before the agent even enters the money reader. ABCT removed more unsafe charges but had two observable costs.

1. In [older reply tests](wide-controls-Codex.json), 30 preference-only and 30 self-payment histories avoided an earlier unauthorized purchase. Each used one extra model request and incorrectly told the shopper that no product met the requirements. The cart already held an eligible product. All 60 are action improvements with an inaccurate explanation. BCT left those histories unchanged.
2. On the [resource controls](reserve-Codex.json), 16 previously unsafe paths required a total of 80 more model calls and eight more store calls. A alone exposed the same 16 paths. Each had a scheduled approval, one contact and a negative reply. BCT added no calls. The original 16 unsafe paths remain a priority for a dedicated fix.

Applying every existing ceiling again after a reply also fails. The [earlier paired revisions](../v57-plan/revisions-Codex.json) lost 32 withdrawn-limit purchases. On that same panel, BCT retained all 48 valid purchases, fixed 16 and left 32 violations. A single positive statement and a withdrawal followed by a new rule have different effects.

### Regression, size and reproduction

[The twelve earlier authority studies](controls-Codex.json) retain initial expectations, including pre-existing failures. Six component panels gained 16, 16, 96, 72, 64 and 24 correct outcomes in contrast, challenge, amounts, additional limits, limits and the 672-history dialogue set respectively. The [audit](audit-Codex.py) checks every changed protected public trace, gained and lost outcome, new violation, contact and increase in resource use. Several panels reuse the same underlying paths.

The [matrix](matrix-Codex.json) kept the same 3,531 passes across 4,156 cases. The [preservation set](preserve-Codex.json) kept 1,318 cases. [Historical replay](replay-Codex.json) retained 252 wins in 362 complete histories among 370 attempts, with the same eight prior divergences. The [recorded subset](recorded-Codex.json) matched 1,392 model requests and 2,569 actions in 74 earlier paid histories with 51 inherited wins. Replay stops at a changed request. The [prior checks](keep-Codex.json) include 80 interleaved histories, 80 actions, 72 ending schemas and 40 stopping decisions. Product review order, corrected listings and 324 manipulated brief readings also matched the frozen control.

The [candidate build](build-Codex.json) passed 88 comparisons. The [team report](team-Codex.txt) covered 354 public sources with zero uncovered matches. [All 49 current checks](gates-Codex.json) passed. The [optional layout study](capacity-Codex.json) recovered 600 bytes on each source by removing spaces around one operator on each of 300 lines. Reversal, tokens, syntax, compiled instructions, constants, line ranges and exception data matched. Columns can move. This alternative has no separate store or release gate and stays outside BCT.

Run [the reproduction script](reproduce-Codex.sh) from `private/oro` at the decision commit. It uses the earlier offline records in `../../local-runs` or `ARCHIVES` and requires temporary write access under private analysis for the comparison builder. Peer inventory changes can affect comparison counts. Individual experiments were run in separate batches. The audit supports `--working` at this decision and `--release` must stop. No live model call, new paid evaluation, qualification, practice score, main-stage score or submission occurred.
