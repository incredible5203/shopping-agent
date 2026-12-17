# Independent v12 planning review

**Select H for repeated financial terms. Keep release on hold.** The comparison starts at frozen [v11](../../../agent_v11.py), freeze commit `84e4b08b0f274b71e7f84118694fc8c52f64e9ee` from source commit `d856dd0fc47d6098dc30b714d0032fd3d8abdbdc`, SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. [The plan-only generator](terms12.py) reproduces the isolated trials. The [aggregate](aggregate.json) records the source, driver, input and trace hashes and the adverse trials.

H alone is 842,253 bytes with SHA-256 `d5b49332fb2cc8c8cf9ab282ef75b3a86b74e67c864a32e927da19dd38fc1534`. The full PDHUBR candidate is 844,626 bytes with SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The evidence below compares their behavior with v11.

## Why the veto expired

The first bad decision occurs after an edit response, before basket reconciliation. A risk declaration can already have passed the original financial, authority and procedure checks. An irregular checkout clock then sets a veto at a particular local action count. A plain receipt for an unchanged edit advances the veto. A repeated disclosure adds a field outside the plain receipt shape. The edit clears the pending basket, the action count passes the veto and the next proposed purchase or exit can be transmitted. A change to settlement classification alone would miss this state transition.

H extends only that edit branch. It requires a live veto, one pending line, the same validated earlier string, an exact next local integer stamp, a recognized receipt, the same currency across the item, active order and cart, and a numeric unit price equal to the one-item total. Single-contact authority and consent must still hold. The original checks on the edit arguments, quantity types, full cart contents and success remain in force. No new approval, payment, refusal or edit is generated. The plain receipt path still uses the original predicate.

## Controlled comparisons

The first 548 cases were locked before running the alternatives. All used public entry. Of these, 144 ran autonomously and 404 continued with prescribed proposals. A further 208 checks were locked after the first findings to examine internal state and independently grade payment evidence. The two sets are development evidence. No protected inputs, traces or driver details are distributed.

| Trial | Finding |
|---|---|
| Accept an arbitrary outer disclosure | Lost 12 of 68 valid recoveries and changed 54 preservation histories. Reject. |
| Drop clock alignment | Withheld all 136 repeats and 14 harmful exits but changed ten preservation histories. Reject. |
| T, exact echo and clock | Withheld 96 repeats and eight harmful exits but changed two histories after currency drift. Reject. |
| M, also compare row and cart currency | Passed the first panel. In the later state checks, two injected empty states raised exceptions and 24 further preservation states changed. Reject. |
| H, also require a live matching purchase and explicit nonempty line | Retained the 104 intended changes. Both positive state controls held, all 80 other state and procedure controls matched. No exception. |

Under H and the integration, all 246 preservation histories and 68 valid recoveries in the first panel matched the repeated control. All 144 autonomous traces matched, including 60 already open episodes. The remaining 40 prohibited payments and six harmful exits follow conflicting action clocks. Removing the clock check fails its controls. Reconciliation of conflicting clocks needs separate evidence.

All 4,112 scripted model requests, customer messages and simulated costs on the 548 checks matched the repeated control. Total cost was 616,800 microdollars, with a peak of 1,650 per trace. The earlier 618 checks used 5,684 requests and 852,600 microdollars per candidate.

Eight prescribed sequences reached an additional same-item, unit-quantity edit when a proposed payment was blocked locally. Each replaced one invalid terminal transmission with the previously prescribed edit. None increased the number of store transmissions or model requests. No autonomous path introduced an edit. These partial continuations have no scored completion. No prevented repeat or withheld exit counts as a successful order.

Two existing autonomous cases exceeded the three-action allowance on both sides. A stale response clock let the order flow reuse the final wire ordinal in the absence of a qualifying prior disclosure. Neither H nor the integration changes this behavior. Treat it as an unresolved transport and budgeting issue. No new step or contact overrun was observed.

## Transfer and independent payment review

| Evidence | Outcome |
|---|---|
| 618 [corrected v11 transfer checks](../../v11-build/independent/transfer/README.md) | All ten remaining prohibited repeats were withheld. All 76 permitted recoveries matched. No new open episode. |
| 30 separate follow-ups | Six more repeated-disclosure attempts were withheld. Six changed-disclosure attempts remain. Eight ordinary and four post-correction recoveries persisted. These checks overlap earlier evidence. |
| 126 further payment checks within the 208 | P, PDH and the full integration each turned three of twelve prohibited repeats into neutral exits. Nine repeats remain. All 48 valid recoveries and 66 preservation controls matched. H alone left the payment checks unchanged. |
| 6,831 prior checks across 22 panels | H alone preserved every prior trace. The combined payment change affects six historical preservation cases. |

A separate 36-case diagnostic crossed category wording and cart evidence. It isolates the nine remaining payment repeats from the 126 checks. Three autonomous histories missed the narrow category grammar in `simple_sale`, so the prior checkout marker was never armed. Six continuations introduced additional terms for the first time on an edit. These causes overlap. Matching category wording alone protected all six direct cases in that comparison. Plain cart receipts plus matching categories protected all six corresponding edits. Earlier classification cannot safely assume that a new disclosure is redundant. P and the integration matched across all 36, suppressing 18 repeats. This diagnostic overlaps the other checks and is excluded from their totals.

The historical six retain their original preservation labels. Each involved a missing clock and affirmative payment evidence. Two observations per evidence family moved from a second checkout to an empty neutral exit while retaining completion. The first checkout, customer traffic and model costs matched. This is an explicit change in prior scope. The separately locked payment review covers those families and recovery obligations. Its three gains are independent observations and do not replace the historical grades.

## Reproduction and fallback

Use the protected material outside Git and CPython with assertions enabled. Check both locks, the [v11 transfer aggregate](../../v11-build/independent/transfer/aggregate.json) and the frozen input. Generate the disposable variants using `apply(text, mode)` with `broad`, `unclocked`, `exact`, `matched` and `current` for H. Recreate each ordered panel from its original generator. Execute against the responsive offline model and store, checking action arguments, first-request divergence, customer text, permitted recovery, charge attempts, ending, simulated costs and budgets. For historical traces the manifest hashes the ordered per-panel digest mapping using the protected serializer.

One initial v11 control differed from the other trials only in the ordering of two concurrent initial scripted requests. A complete repeat of v11, M and PDM reproduced the candidate order. All other fields matched. The aggregate retains both run hashes. Comparisons use the repeated control, with no cross-request transcript substitution.

Roll back H alone by restoring the original edit predicate if any protected state, recovery, contact, action or cost changes on a build. Track payment-clock scope separately and remove P if the changed settlement family fails independent review. Repeat the comparisons on actual source and distribution with a fresh holdout before release. No archived implementation, live service, paid evaluation or submission was used. Repeated variants do not estimate task frequency or main-race score.
