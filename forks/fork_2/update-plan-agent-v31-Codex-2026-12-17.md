# Fork 2 v30 failure analysis and final v31 plan

December 17, 2026 · [Freeze](freeze-agent-v30-Codex-2026-12-17.md) · [Trial design](analysis/v31-plan/protocol-Codex.md) · [Reproduction](analysis/v31-plan/README.md) · [Audit](analysis/v31-plan/audit-Codex.json)

**Approve three bounded authorization changes for the next development build. Keep submission blocked.** D recognizes an explicit new payment refusal, P preserves an existing restriction during a verified product selection and T keeps conditional payment limits through explicit continuity replies. The tested implementation order is D, P, T. Omit the recovery, name matching and experimental price snapshot changes. No working source was updated for this plan.

The [frozen v30 source](agent_v30.py), working file and distribution matched commit `2f6aaac8b`. Freeze commit `93354d165` preserves 896,335 UTF-8 bytes with SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. [All 16 trial sources](analysis/v31-plan/sources-Codex.json) were generated under a disposable directory and compiled. Reversing the application order gave identical bytes. The local builder also ran against the selected trial in isolation. No v31 release artifact, new paid evaluation or submission was produced.

## What remains in v30

The [v29 paid histories](analysis/v29-paid/impact-Codex.json) cover 30 underlying assignments across 74 executions. [Exact replay](analysis/v31-plan/grid-Codex.json) gives the same trajectory for every v30 control and trial. The observations support the following analysis on those inputs only. They do not measure v30 or v31 performance on fresh model calls. The controlled stores establish payment failures separately. The paid sample did not establish unauthorized payment.

| Result on reproduced histories | Episodes | Main consequence |
|---|---:|---|
| Credited | 51 | 46 accepted purchases and five correct declines to preserve |
| Declined while a choice remained open | 4 | 69 blocked cart proposals with distinct prerequisites missing |
| Declined following stock refusal | 4 | Three unresolved stock cases and one disagreement over size evidence |
| Declined after a lower ceiling | 3 | No candidate survived the revised price and requirement checks |
| Other incomplete basket | 1 | No proven fourth item, before any checkout attempt |
| Partially credited purchase | 5 | 15 of 26 positions credited, no complete task credit |
| Inferior replacement after a stock event | 3 | The cheapest objective was not achieved |
| Other uncredited purchase | 3 | A missed request after a drop, an unmet need and an inferior choice |

### Research priorities for the main race

**1. Per-item evidence and hidden requirements.** This has the widest potential reach. A single missing condition can invalidate an entire multi-product order. Four-item baskets earned 4/6 tasks and 20/24 positions. Six-item baskets earned 1/8 tasks and 17/48 positions. The [position audit](analysis/v31-plan/coverage-results-Codex.md) accounts for 35 missing positions. Twenty-four were in four declines. Eight of the eleven misses in accepted baskets lacked a required need and three failed the request.

[Requirement intake](agent_v30.py#L2938), answers and assignments feed [candidate proof](agent_v30.py#L14062) and [review](agent_v30.py#L12337). A locally eligible line can still omit a preference. All 11 uncredited orders cleared the local purchase check. The [decision history](analysis/v30-plan/history-Codex.json) and [candidate study](analysis/v30-plan/pools-Codex.json) show why requiring an alternative on every order would endanger nine successful cheapest purchases. All ten purchased baskets exhausted three messages. Six missed positions and sixteen credited positions had no routed question. Four misses had a recorded reply. A per-line question requirement would have blocked all five fully successful orders. Next measure the first missing condition at the first write and test reassignment of an existing question within the same allowance. Protect pacing, group consent and lines already supported by sufficient evidence.

**2. Recovery after a store event.** A wrong replacement can forfeit a complete result. Of 22 repeated-attempt histories, 17 earned credit. Thirty-six internal vetoes included 23 pending stock checks and 13 review vetoes. They do not count as additional store purchases. On the repeated size conflict, [strict proof](agent_v30.py#L12017) accepted one matching field while [final review](agent_v30.py#L12656) compared full `size` and `sizes` values and objected 12 times. Fresh computation reproduced the disagreement. Each of three [recovery attempts](agent_v30.py#L14579) had just the same listing available. This undermines a cache-only explanation.

The [stock study](analysis/v31-plan/recovery-results-Codex.md) tested replacement on confirmed contradiction, removal of contact cases, weakened checks and sparse evidence guards. R left all 16 historical rows unchanged. In new stores it added 30 locally acceptable orders but also 12 prohibited payments, four forbidden edits and four wrong sizes, with overlap. DPT plus R reproduced those faults. Excluding all contacts still added four wrong sizes. A negative-only update guard fixed four bad payments yet caused two prohibited edits after recovery. Keep these changes out. Test edit authority first, then test contradictory evidence separately from empty pools, restock and missing attributes. Preserve real recoveries and the original objective.

Three downward-budget declines had no proven affordable option in the recorded fallback scan. The first two still had 11 and 13 steps. A larger reserve alone cannot establish that a valid item was available. The [existing reserve panel](analysis/v31-plan/reserve-Codex.json) preserves 50 orders in 192 cases. Keep current spending and terminal limits.

**3. Choice ownership and timing.** The 69 blocked proposals concentrate in two related request families. Distinguish an unsupported field (15), empty candidates for fastening (8) or dietary evidence (19), and unmatched ownership (27). Both [owner experiments](analysis/v31-plan/owner-Codex.json) changed the event basket after 61 matched actions and three model requests. Its continuation is unknown. The narrower trial gained eight fresh checks and lost eight. A responsive buyer who requires a joint offer lost all four original successes. Preserve the existing group branch and proof checks. Study unresolved owner evidence before contact allocation. Do not remove a duty solely because the agent cannot fulfill it.

This priority order reflects potential exposure and consequence. No improvement in the historical race score was measured. Authorization is a prerequisite across all three areas. It is the only area with an intervention that passed the selected joint checks.

## Final implementation scope

| Order | Change and boundary | Size added | Smallest rollback |
|---|---|---:|---|
| D | [New explicit denial](analysis/v31-plan/denial-results-Codex.md) in `Interview.note_reply` after successful delivery | 446 | Remove the new open-order branch if a valid order, cart edit, label or unrelated answer changes |
| P | [Verified choice](analysis/v31-plan/property-results-Codex.md) in `Interview.offer_choices` | 565 | Remove the local snapshot together with its restoration if a grant is suppressed, a duty bypassed or a stop weakened |
| T | [Amount retention and recognition](analysis/v31-plan/terms-results-Codex.md) in `Request.record_spending` and `Interview.note_reply`, sharing a new `Request.same_instruction` | 279 | Revert deletion protection for a bad waiver or revision, revert the history test for false recognition and remove the helper if unused. Requalify the pair before inclusion |

1. [send](agent_v30.py#L8589) delivers a reply to [note_reply](agent_v30.py#L8612). The empty-scope branch previously skipped an explicit prohibition. D accepts a direct refusal only on a recognized order exchange, intact dialogue and a plain one-unit order for the sole named item. Set `hold`, leaving authorized edits possible. Inserting that state alone in v30 and clearing it alone in D reverses both terminal outcomes. Broad matching loses literal labels and third-party controls. Bare “No.” to a request for additional instructions is ambiguous.
2. [offer_choices](agent_v30.py#L7904) resolves the selection after the generic reply reader can clear `mandate`. P remembers only the restriction immediately before a fresh individual offer. Restore a cleared `hold` or `stop` only for a verified offered selection in the tested reply forms. Preserve group approvals, older exchanges, failed delivery, mixed grants and rejected values. A broad restore lost twelve independent store paths despite the same aggregate score.
3. [record_spending](agent_v30.py#L2584) can delete `pay_term` before authorization is read. T preserves it on explicit unchanged shopper instructions and accepts a conditional answer following only such messages while still held. Retain the unit and question checks. Keep strict and inclusive cutoffs distinct. A waiver must still release the cap. The two parts of T are called R and L in the monetary report. R in the full experiment grid always means stock recovery.

[Runtime.act](agent_v30.py#L2301) must still respect edit restrictions. [purchase_hold](agent_v30.py#L13755) checks choice, refusal, refresh, spending, conditional payable amount, item coverage, review and payment authority before final duties. [finish](agent_v30.py#L13924) and the model loop can retry after a refusal. Leave these consumers and their ordering unchanged. P can preserve a refusal first introduced by D. T protects the numerical condition through explicit continuity only. The three edits are independent in source layout but interact during execution.

## Evidence required on the exact build

Each row retains its own original oracle. Cases overlap across panels. Gains cannot be added to estimate wins.

| Panel | v30 | DPT | Lost wins |
|---|---:|---:|---:|
| [First refusal, cart, shared tool and entry](analysis/v31-plan/denial-Codex.json) | 52/106 | 94/106 | 0 |
| [Independent product choices](analysis/v31-plan/property-stores-Codex.json) | 64/152 | 116/152 | 0 |
| [Independent payment conditions](analysis/v31-plan/terms-check-Codex.json) | 182/288 | 268/288 | 0 |
| [Existing receipt and replacement paths](analysis/v31-plan/interaction-Codex.json) | 120/144 | 128/144 | 0 |
| Combined choices and instructions | 32/64 | 58/64 | 0 |
| Mixed order, selection and terms in different sequences | 8/28 | 16/28 | 0 |
| [49 historical regression groups](analysis/v31-plan/matrix-Codex.json) | 3,121/4,156 | 3,135/4,156 | 0 |
| [Additional review groups](analysis/v31-plan/compare-Codex.json) | 250/469 | 252/469 | 0 |

- Rebuild from v30 and require **897,625 bytes**, SHA-256 `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. Strict UTF-8 size below 900,000 leaves 2,374 bytes. Limit syntax changes to the four methods above. Run [the audit](analysis/v31-plan/audit-Codex.py) before implementation. Apply the pinned D, P and T edits in order, verify each stage and compare working and distributed bytes. If a failure occurs only together, remove the last implicated change and retest every remaining combination. Never substitute the failed R trial.
- Require the same gains by case, no new unsafe action, lost success, skipped duty, extra charge or resource increase on protected cases. Preserve all [404 explicit retention paths](analysis/v31-plan/interaction-Codex.json), [372 endpoint cases](analysis/v31-plan/endpoints-Codex.json), [792 paired basket comparisons](analysis/v31-plan/paired-Codex.json) and the 164 independent stock outcomes. The latter retain eight known failures. The 112 targeted endpoints all passed.
- Require 18/18 scripted D entry paths, 24/24 P paths, 15/15 monetary recovery paths and 14/14 later grants. Match the intact-denial and conditional controls, including actual authorized receipts. D needed 28 additional actions and 26 simulated calls across six repaired paths. Four of those received a scripted later grant. P needed one or three extra simulated calls per corrected path. T needed 56 additional actions and 74 calls over ten repairs, including five 900-cent replacements. Preserve the per-case bounds in each report. These offline increments do not establish live latency or provider cost.
- Require [74 exact v29 paths](analysis/v31-plan/grid-Codex.json), 51 credited, 1,392 model requests, 2,569 shop actions, 204 contacts and 99,274 simulated cents charged. On [v24–v27](analysis/v31-plan/past-Codex.json), preserve 288/296 exact histories, 201 credited and 68 successful repeated attempts. Six v24 and two v25 paths stop at the same first mismatch. Their continuations remain unknown. No saved answer may be used after divergence.
- Repeat the [local gate](analysis/v31-plan/gates-Codex.json) and [repository builder](analysis/v31-plan/build-check-Codex.json) against the current comparison set. Preserve 49 current checks, 67 duties, 56 hold checks, transport, independent controls and 672 recovery traces with 156 purchases. The five incomplete suites retain 38/42, 1/4, 3/4, 15/25 and 5/7. The isolated trial passed entry, security, identity and similarity checks. Maximum unpublished structural and prompt similarities were 0.323331 and 0.715408, below 0.98. The separate team check covered 353 public inputs.

## Release blockers

Twelve first-refusal paths still charged. The independent choice panel retained 32 prohibited charges and four blocked carts. Twenty monetary paths remained wrong. Mixed sequences expose an already active cap erased by a property answer, a new limit skipped after a preference and a denial ignored after the dialogue context changed. Multiple-product cancellation, sparse updates and older ambiguous approvals remain unsafe. Preserving an active cap specifically over a selection improved the 152-path panel further to 128 but lacks the full revision, authority, historical and entry checks. Keep that experiment out of the selected build.

Keep submission blocked until these risks have passed independent verification. Require a separately authorized fresh evaluation for performance claims. Preserve the [internal comparison floors](paid-eval-agent-v29-Codex-2026-12-17.md) of 28/30 ordinary, 20/30 event, 5/14 complete baskets and 48/72 positions. The first three already require at least 53/74. Keep v18's 52/72 positions visible as the stronger reference. Report each gained and lost task, position, reason, contact, duration and actual spend. Those screens cannot certify the 0.55 qualification threshold or main-race performance.
